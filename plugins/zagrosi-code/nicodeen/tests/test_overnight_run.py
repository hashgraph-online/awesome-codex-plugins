from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import time
from types import SimpleNamespace

import pytest

from attestation_support import commit, forge, git, run
from test_answers import answer
from test_changed_requirements import edit
from test_compact_plan import make_plan
from test_project_ledger import AUTH, BILLING, SECTION, UNITS, build_auth, finish, project_repo, record
from test_questions import SOURCE, ask

REPORTS = "03-reports"
THREE = (*UNITS, (REPORTS, "REQ-003", "none", "src/reports.py"))


class Night:
    """A run whose sessions are functions. Each does to the project what a session might, and returns how that ended."""

    def __init__(self, tmp_path: Path, monkeypatch, **asked):
        self.runtime, self.patch = forge(), monkeypatch
        self.root, self.project = project_repo(tmp_path, THREE, SOURCE.replace("REQ-004: Report.\n", ""))
        (self.root / ".gitignore").write_text("*.lock\n", encoding="utf-8")
        git(self.root, "switch", "-q", "-c", "night")
        commit(self.root, "Start")
        self.folder = self.runtime.unattended.folder(self.root)
        self.asked = {"project": "project", "branch": "night", "host": "claude", "model": None, "each": "unit", "commands": [["pytest"]],
                      "outside": [], "sandbox": False, "network": False, "hours": 8.0, "until": None, "max_usd": None, "max_tokens": None,
                      "session_usd": 20.0, "decisions": self.runtime.decision_policy.read(self.root), **asked}
        self.sessions, self.prompts, self.commands, self.now = [], [], [], time.time()
        headless, runner = self.runtime.headless, self.runtime.overnight_run
        monkeypatch.setattr(headless, "start", self._start)
        monkeypatch.setattr(headless, "running", lambda folder: False)
        monkeypatch.setattr(headless, "read", lambda folder: self.ending)
        monkeypatch.setattr(headless, "program", lambda host: host)
        monkeypatch.setattr(headless, "installed", lambda host: True)
        monkeypatch.setattr(runner, "time", SimpleNamespace(time=lambda: self.now, sleep=self._sleep, monotonic=time.monotonic))
        go_on = runner.Runner.run

        def kept(running):
            self.runner = running
            return go_on(running)

        monkeypatch.setattr(runner.Runner, "run", kept)

    def _start(self, folder, host, argv, cwd, prompt, env):
        folder.mkdir(parents=True)
        (folder / self.runtime.headless.OUT).write_text("{}\n", encoding="utf-8")
        assert (cwd, env["NICODEEN_UNATTENDED"]) == (self.root, str(self.folder))
        self.prompts.append(prompt)
        self.commands.append(argv)
        self.ending = self.ended(**(self.sessions.pop(0)() or {}))

    def ended(self, **how):
        return self.runtime.headless.Ending(**{"how": "finished", "session": "s", "dollars": 1.0, "tokens": 10, **how})

    def _sleep(self, seconds: float):
        self.now += seconds

    def go(self, *sessions, hours: float = 8):
        """Run it with these sessions, and at most those. Returns how it ended and its rounds."""
        self.sessions = [*sessions, lambda: pytest.fail(f"one session too many: {self.prompts[-1]}")]
        end = self.run(self.now + hours * 3600)
        assert len(self.sessions) == 1, f"{len(self.sessions) - 1} sessions never started: {end.how}: {end.said}"
        return end, self.state()["rounds"]

    def run(self, ends: float):
        return self.runtime.overnight_run.go(self.root, self.project, self.asked, "approval", ends, None,
                                             ["python3", "helper", "overnight", "start"])

    def state(self) -> dict:
        return json.loads((self.folder / "run.json").read_text(encoding="utf-8"))

    def keep(self, state: dict) -> None:
        (self.folder / "run.json").write_text(json.dumps(state), encoding="utf-8")

    @property
    def aside(self) -> dict:
        return self.state()["aside"].get(self.asked["project"], {})

    def build(self, *units: str, **how):
        """A session that builds units the short way, whose own record then holds a passed final suite."""
        def session():
            for unit in units:
                (self.root / f"src/{unit}.py").parent.mkdir(exist_ok=True)
                (self.root / f"src/{unit}.py").write_text("DONE = True\n", encoding="utf-8")
                (self.project / unit / "status.json").write_text(json.dumps({
                    "version": 1, "mode": "state-first", "final": {"source": "captured", "outcome": "passed"}}), encoding="utf-8")
            return how
        return session

    def prove(self, **files) -> None:
        """What a session does that records the first section of its unit's plan. The runner looks while that session goes on."""
        record(self.runtime, self.root, self.unit, **files)
        self.runner.note_check()

    def log(self) -> list[str]:
        return git(self.root, "log", "--reverse", "--format=%s").splitlines()

    def question(self, name: str) -> dict:
        return json.loads((self.project / f".zagrosi-project/questions/{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def night(tmp_path, monkeypatch):
    return Night(tmp_path, monkeypatch)


def nothing(**how):
    return lambda: how


def test_a_fresh_session_builds_each_unit_until_the_project_is_complete(night):
    def auth():
        build_auth(night.runtime, night.root, night.project)
        (night.root / "src/left.py").write_text("LEFT = True\n", encoding="utf-8")
        return {"said": "Built it.\n\nCommit: `feat(auth): sign users in`"}

    end, rounds = night.go(auth, night.build(BILLING), night.build(REPORTS))
    assert end.how == "complete" and end.said.startswith("project complete")
    assert [(entry["unit"], entry["state"]) for entry in rounds] == [(AUTH, "done"), (BILLING, "done"), (REPORTS, "done")]
    assert rounds[0]["recorded"] == ["section-01-normalize"]
    assert night.log()[-3:] == ["feat(auth): sign users in", f"chore: keep what the session on {BILLING} left uncommitted",
                                f"chore: keep what the session on {REPORTS} left uncommitted"]
    assert not git(night.root, "status", "--porcelain")
    assert night.prompts[0].startswith(f"/nicodeen:nicodeen Build unit {AUTH} of the project in project until its ledger counts that unit")
    assert "references/overnight.md first" in night.prompts[0].replace(os.sep, "/") and "`pytest`" in night.prompts[0]
    assert night.commands[0][:2] == ["claude", "-p"] and "20" in night.commands[0]


def test_a_question_holds_back_its_unit_only_and_an_answer_meanwhile_lets_it_go_on(night):
    def asks():
        assert ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")[0] == 0

    def answers():
        night.build(REPORTS)()
        assert "current session" in answer("return-shipping", "b", path=night.project)[1]["next_action"]

    end, rounds = night.go(night.build(AUTH), asks, answers, night.build(BILLING))
    assert end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING, REPORTS, BILLING]
    assert rounds[1]["asked"] == ["return-shipping"] and "parked" not in rounds[1]
    assert "docs: take in the answer to return-shipping" in night.log()
    assert "The shop pays return shipping." in (night.project / BILLING / "spec.md").read_text(encoding="utf-8")


def test_a_run_ends_when_everything_left_waits_for_the_user(night):
    def asks():
        ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")

    end, _ = night.go(night.build(AUTH), asks, night.build(REPORTS))
    assert end.how == "waiting" and end.said.endswith("return-shipping")
    assert night.question("return-shipping")["state"] == "open" and night.state()["ended"]["how"] == "waiting"


def test_a_unit_that_gets_nowhere_is_asked_about_and_its_files_make_room_for_the_next(night):
    def nowhere():
        (night.root / "src/billing.py").write_text("HALF = True\n", encoding="utf-8")
        (night.root / "src/auth.py").write_text("BROKEN = True\n", encoding="utf-8")
        return {"said": "No idea.\n"}

    def builds_reports():
        assert not (night.root / "src/billing.py").exists() and (night.root / "src/auth.py").read_text() == "DONE = True\n"
        return night.build(REPORTS)()

    def auth():
        night.build(AUTH)()
        (night.root / "src/auth.py").write_text("DONE = True\n", encoding="utf-8")

    end, rounds = night.go(auth, nowhere, builds_reports)
    assert end.how == "waiting" and rounds[1]["parked"] == f"{BILLING}-stuck"
    aside, = night.aside[BILLING]
    assert sorted(aside["files"]) == ["src/auth.py", "src/billing.py"]
    stuck = night.question(f"{BILLING}-stuck")
    assert stuck["blocks"] == [BILLING] and "a whole session brought it no further. It said: “No idea.”" in stuck["question"]
    assert f"docs: ask how {BILLING} should go on" in night.log()
    helper = shlex.split(night.runtime.overnight_tree.bring_back(night.root, aside)["command"])
    code, said = run(night.runtime, *helper[helper.index("undo"):])
    assert code == 0, said
    assert (night.root / "src/billing.py").read_text(encoding="utf-8") == "HALF = True\n"
    assert (night.root / f"src/{REPORTS}.py").exists(), "Bringing one unit's files back must leave the units built since alone."


def test_an_answer_lets_a_stuck_unit_start_again_and_reaches_the_next_session(night):
    night.go(night.build(AUTH), nothing(), night.build(REPORTS))
    assert answer(f"{BILLING}-stuck", "Leave", "the", "tax", "out.", path=night.project)[0] == 0
    commit(night.root, "Answer")
    end, rounds = night.go(night.build(BILLING))
    assert end.how == "complete" and [entry["number"] for entry in rounds] == [1]
    assert "Their answer: “Leave the tax out.”" in night.prompts[-1]


@pytest.mark.parametrize("how", ["budget", "cut"])
def test_a_session_that_was_cut_off_is_gone_on_with_once_from_its_files(night, how):
    def half():
        (night.root / "src").mkdir(exist_ok=True)
        (night.root / "src/half.py").write_text("HALF = True\n", encoding="utf-8")
        return {"how": how}

    end, rounds = night.go(half, half, night.build(BILLING, REPORTS))
    assert "unfinished" not in night.prompts[0] and "left unfinished changes here: see `git status`" in night.prompts[1]
    assert "parked" not in rounds[0] and rounds[1]["parked"] == f"{AUTH}-stuck" and end.how == "waiting"


def test_a_usage_limit_is_waited_out(night):
    reset = night.now + 3600
    end, rounds = night.go(nothing(how="limit", resets_at=reset), night.build(AUTH, BILLING), night.build(REPORTS))
    assert end.how == "complete" and night.now >= reset + 60 and rounds[0]["how"] == "limit" and night.state()["waiting"] is None


def test_a_limit_without_a_time_is_tried_again_later_and_later(night):
    start, spent = night.now, nothing(how="limit")
    night.go(spent, spent, spent, night.build(AUTH, BILLING, REPORTS))
    assert 60 + 300 + 900 <= night.now - start < 60 + 300 + 900 + 60


def test_a_limit_that_outlasts_the_run_ends_it(night):
    end, _ = night.go(nothing(how="limit", resets_at=night.now + 9 * 3600))
    assert end.how == "limit" and "your Claude Code plan's usage ran out" in end.said


def test_usage_that_is_paid_beyond_the_plan_is_the_users_to_allow(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch)
    start = night.now
    night.go(night.build(AUTH, extra=True, resets_at=night.now + 3600), night.build(BILLING, REPORTS))
    assert night.now - start >= 3600
    night.asked["decisions"] = {**night.asked["decisions"], "money": "decide"}
    (night.project / BILLING / "status.json").unlink()
    commit(night.root, "Again")
    start = night.now
    night.go(night.build(BILLING, extra=True, resets_at=night.now + 3600))
    assert night.now - start < 60


@pytest.mark.parametrize("asked, sessions, how", [
    ({}, [{"how": "account", "error": "Please run /login"}], "account"),
    ({}, [{"how": "failed", "error": "no such model"}], "failed"),
    ({"max_usd": 1.5}, [{}], "budget"), ({"max_tokens": 10}, [{}], "budget")])
def test_a_run_ends_when_only_the_user_can_help(tmp_path, monkeypatch, asked, sessions, how):
    night = Night(tmp_path, monkeypatch, **asked)
    end, _ = night.go(*(night.build(AUTH, **ended) for ended in sessions))
    assert end.how == how and (sessions[0].get("error") or "you set") in end.said


def test_a_failure_later_on_is_tried_once_more(night):
    broken = {"how": "failed", "error": "it broke"}
    end, rounds = night.go(night.build(AUTH), nothing(**broken), night.build(BILLING), nothing(**broken), nothing(**broken))
    assert end.how == "failed" and [entry["how"] for entry in rounds] == ["finished", "failed", "finished", "failed", "failed"]


def test_the_deadline_and_a_stop_end_a_run_between_sessions(night):
    def long():
        night.now += 8 * 3600 - 300
        return night.build(AUTH)()

    assert night.go(long)[0].how == "deadline"

    def stopped():
        night.build(BILLING)()
        (night.folder / "stop.json").write_text('{"after_session": true}', encoding="utf-8")

    end, _ = night.go(stopped)
    assert end.how == "stopped" and night.go(night.build(REPORTS))[0].how == "complete"


@pytest.mark.parametrize("does, said", [
    (lambda night: git(night.root, "switch", "-q", "-c", "other"), "on other now, not on night"),
    (lambda night: git(night.root, "commit", "-q", "--amend", "-m", "Mine"), "night was rewritten"),
    (lambda night: (night.folder / "approved.json").write_text('{"commands": null}'), "changed what it may do")])
def test_a_checkout_that_is_no_longer_the_runs_is_left_as_it_is(night, does, said):
    def oversteps():
        night.build(AUTH)()
        does(night)
        night.moved = git(night.root, "log", "--all", "--format=%H")

    end, _ = night.go(oversteps)
    assert end.how == "moved" and said in end.said
    assert git(night.root, "log", "--all", "--format=%H") == night.moved and (night.root / f"src/{AUTH}.py").exists()


def test_what_only_the_user_changes_is_put_back(night):
    brief, config = night.project / "requirements.md", night.root / ".nicodeen/config.json"
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    before = brief.read_bytes()

    def oversteps():
        brief.write_text("REQ-001: Anything goes.\n", encoding="utf-8")
        config.parent.mkdir(exist_ok=True)
        config.write_text('{"decisions": {"money": "decide"}}', encoding="utf-8")
        (config.parent / "guardrails.json").write_text('{"rules": {}}', encoding="utf-8")
        path = night.project / ".zagrosi-project/questions/return-shipping.json"
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "state": "answered"}), encoding="utf-8")
        return night.build(AUTH)()

    _, rounds = night.go(oversteps, night.build(REPORTS))
    assert brief.read_bytes() == before and not config.exists() and night.question("return-shipping")["state"] == "open"
    assert len(rounds[0]["put_back"]) == 4 and rounds[0]["put_back"][3] == "the question return-shipping was changed"
    assert not (config.parent / "guardrails.json").exists()
    assert (night.folder / "rounds/0001/changed/requirements.md").read_text(encoding="utf-8") == "REQ-001: Anything goes.\n"


class Killed(BaseException):
    """What nothing in a run catches, as when its computer goes off."""


def test_a_run_that_was_killed_goes_on_where_it_was(night):
    def killed():
        night.build(AUTH)()
        raise Killed

    with pytest.raises(Killed):
        night.go(killed)
    state = night.state()
    assert not state["ended"] and "ended_at" not in state["rounds"][0]
    night.ending = night.ended()
    end, rounds = night.go(night.build(BILLING), night.build(REPORTS), hours=1)
    assert end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING, REPORTS]
    assert night.state()["ends"] == state["ends"] and rounds[0]["how"] == "finished"


def killed_after(night, *sessions):
    """A night whose computer goes off while the last of these sessions works, and whose session never comes back."""
    *before, last = sessions or [lambda: None]

    def dies():
        last()
        raise Killed

    with pytest.raises(Killed):
        night.go(*before, dies)
    night.ending = night.ended(how="cut", session=None)
    time.sleep(.05)  # What the session changed is older than its last word, and what the user does next is newer.
    (night.folder / f"rounds/{len(before) + 1:04}/out.jsonl").touch()
    time.sleep(.05)


def commit_later(night, message: str) -> None:
    """The user commits what they did after a session's last word. Git tells that in whole seconds only."""
    with night.patch.context() as later:
        later.setenv("GIT_COMMITTER_DATE", f"{int(time.time()) + 2} +0000")
        commit(night.root, message)


def with_old_times(path: Path, text: str) -> None:
    """Something of the user's outside the checkout, from long before the run."""
    path.parent.mkdir()
    path.write_text(text, encoding="utf-8")
    for place in (path, path.parent):
        os.utime(place, (time.time() - 60, time.time() - 60))


def test_what_the_user_does_after_a_crash_stays(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    with_old_times(night.root.parent / ".claude/settings.json", "{}\n")
    killed_after(night, night.build(AUTH))
    (night.root.parent / ".claude").rename(night.root / ".claude")
    assert answer("return-shipping", "b", path=night.project)[0] == 0
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8").replace("REQ-003:", "REQ-003, monthly:"), encoding="utf-8")
    commit_later(night, "My answer, and my own edit")
    end, rounds = night.go(night.build(BILLING), night.build(REPORTS))
    assert end.how == "complete" and rounds[0]["put_back"] == []
    assert night.question("return-shipping")["state"] == "answered" and "REQ-003, monthly:" in brief.read_text(encoding="utf-8")
    assert (night.root / ".claude/settings.json").exists()


def test_what_the_user_adds_or_deletes_after_a_crash_is_not_the_sessions(night):
    for name in ("old/unused.py", "drafts/letter.md", "src/there.py"):
        (night.root / name).parent.mkdir()
        (night.root / name).write_text("Before\n", encoding="utf-8")
    commit(night.root, "Before")
    with_old_times(night.root.parent / "assets/logo.svg", "<svg/>\n")
    with_old_times(night.root.parent / "photos/shop.svg", "<svg/>\n")

    def half():
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")
        shutil.rmtree(night.root / "old")

    killed_after(night, half)
    (night.root / "drafts/letter.md").unlink()
    (night.root / "src/mine.py").write_text("MINE = True\n", encoding="utf-8")
    shutil.copytree(night.root.parent / "assets", night.root / "src/assets")  # As `cp -Rp` or `rsync -a` does.
    (night.root.parent / "photos").rename(night.root / "src/photos")  # The file in it has old times only.
    dirty = sorted(night.runtime.overnight_tree.dirty(night.root, night.project))
    mine = ["drafts/letter.md", "src/assets/logo.svg", "src/mine.py", "src/photos/shop.svg"]
    assert dirty == sorted([*mine, "half.py", "old/unused.py"])
    assert night.runtime.overnight_state.of_the_user(night.root, night.folder, night.state(), dirty) == mine


def test_an_answer_that_could_not_be_taken_in_outlasts_a_crash(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    def fails(*_):
        raise OSError("disk full")

    unlink = Path.unlink

    def dies(path, **how):
        unlink(path, **how)
        if path.parent == night.folder / "answers" and path.name.startswith("return-shipping-"):
            raise Killed

    def answers():
        assert answer("return-shipping", "b", path=night.project)[0] == 0

    with night.patch.context() as patch:
        patch.setattr(night.runtime.answers, "take", fails)
        patch.setattr(Path, "unlink", dies)
        with pytest.raises(Killed):
            night.go(answers)
    refused, = night.state()["refused_answers"]
    assert refused["name"] == "return-shipping" and refused["text"].startswith("The shop") and refused["error"] == "disk full"


def test_an_assumption_confirmed_right_before_a_crash_costs_no_proof(night):
    ask(night.project / AUTH, "sign-in-by", "interface", "--requirement", "REQ-001")
    commit(night.root, "Ask")
    unlink = Path.unlink

    def dies(path, **how):
        if path.parent == night.folder / "answers" and path.name.startswith("sign-in-by-"):
            raise Killed
        unlink(path, **how)

    def answers():
        build_auth(night.runtime, night.root, night.project)
        assert answer("sign-in-by", "a", path=night.project)[0] == 0

    with night.patch.context() as patch:
        patch.setattr(Path, "unlink", dies)
        with pytest.raises(Killed):
            night.go(answers)
    assert night.question("sign-in-by")["state"] == "answered" and [*(night.folder / "answers").iterdir()]
    end, rounds = night.go(night.build(BILLING), night.build(REPORTS))
    assert end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING, REPORTS]
    assert not [*(night.folder / "answers").iterdir()]


def test_an_answer_that_found_no_place_is_told_after_a_run_with_other_options_too(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    def answers():
        assert answer("return-shipping", "Each side pays half.", path=night.project)[0] == 0

    killed_after(night, answers)
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8") + "\n```\nan example that nobody closed\n", encoding="utf-8")
    commit_later(night, "My own edit")
    night.runtime.overnight_run.close(night.root, night.folder, night.state())
    night.go(night.build(AUTH), night.build(REPORTS))
    report = night.runtime.overnight_report
    lost, = report.report(night.root, night.project)["not_taken_in"]
    assert lost["name"] == "return-shipping" and lost["text"] == "Each side pays half."


def test_only_one_run_works_on_a_checkout_and_only_that_is_called_so(night, monkeypatch):
    unattended, storage = night.runtime.unattended, night.runtime.storage
    monkeypatch.setattr(unattended, "LOOK", .05)
    night.folder.mkdir(parents=True, exist_ok=True)
    with storage.file_lock(night.folder / "run"), pytest.raises(ValueError, match="is going on already: `overnight report` shows it"):
        night.go()

    def held(*_):
        raise TimeoutError("Timed out waiting for another lock")

    monkeypatch.setattr(unattended, "alone", held)
    with pytest.raises(TimeoutError, match="another lock"):
        night.go()


def test_answers_for_two_projects_with_a_question_of_one_name_both_arrive(night):
    other = night.root / "second"
    shutil.copytree(night.project, other)
    for project in (night.project, other):
        ask(project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    def answers():
        assert answer("return-shipping", "a", path=night.project)[0] == 0
        assert run(forge(), "question", "answer", "return-shipping", "b", "--path", str(other), "--requirement", "REQ-001")[0] == 0
        return {"how": "deadline"}

    night.go(answers)
    said = [json.loads((project / ".zagrosi-project/questions/return-shipping.json").read_text(encoding="utf-8"))
            for project in (night.project, other)]
    assert [question["answer"]["text"].split()[1] for question in said] == ["customer", "shop"]
    assert said[1]["requirements"] == ["REQ-002", "REQ-001"], "what they named with the answer came with it"
    assert "The shop pays" in (other / AUTH / "spec.md").read_text(encoding="utf-8")


def test_an_answer_about_a_plan_of_no_project_arrives_too(night):
    plan = make_plan(night.root / "plans/labels")
    ask(plan, "return-shipping", "money", "--requirement", "REQ-001", repo=night.root)
    commit(night.root, "A plan of its own, and what it asks")

    def answers():
        assert answer("return-shipping", "b", path=plan)[1]["next_action"].startswith("the run takes it in after its current session")
        return night.build(AUTH)()

    night.go(answers, night.build(BILLING, REPORTS))
    assert "The shop pays" in (plan / "spec.md").read_text(encoding="utf-8") and not night.state()["refused_answers"]
    assert not git(night.root, "status", "--porcelain") and "plans/labels/spec.md" in git(
        night.root, "log", "--grep=return-shipping", "--name-only", "--format=")


def test_an_answer_that_comes_in_as_the_run_ends_lets_it_go_on(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    runner = night.runtime.overnight_run.Runner
    over = runner._over

    def meanwhile(self, end):
        if end.how == "waiting":
            assert answer("return-shipping", "b", path=night.project)[0] == 0
        return over(self, end)

    night.patch.setattr(runner, "_over", meanwhile)
    end, rounds = night.go(night.build(AUTH, REPORTS), night.build(BILLING))
    assert end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING]


def test_a_run_stopped_on_another_branch_writes_nothing_there(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    def meanwhile(seconds):
        git(night.root, "switch", "-q", "-c", "day")
        (night.root / "mine.py").write_text("MINE = True\n", encoding="utf-8")
        assert answer("return-shipping", "b", path=night.project)[0] == 0
        (night.folder / "stop.json").write_text('{"after_session": false}', encoding="utf-8")

    night.patch.setattr(night.runtime.overnight_run.time, "sleep", meanwhile)
    assert night.go(nothing(how="limit", resets_at=night.now + 3600))[0].how == "stopped"
    assert git(night.root, "log", "-1", "--format=%s", "day") == "Ask" and night.question("return-shipping")["state"] == "open"
    assert [*(night.folder / "answers").iterdir()], "The answer waits for the next run on the right branch."
    assert night.runtime.overnight_state.of_the_user(night.root, night.folder, night.state(), ["mine.py"]) == ["mine.py"]


def test_a_start_that_is_killed_leaves_the_last_run_as_it_was(night):
    def half():
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")

    night.go(half, night.build(BILLING, REPORTS))
    before = night.state()

    def dies(*_):
        raise Killed

    with night.patch.context() as patch:
        patch.setattr(night.runtime.overnight_copies, "make", dies)
        with pytest.raises(Killed):
            night.run(night.now + 3600)
    assert night.state() == before
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    night.go(night.build(AUTH))
    assert "Bring it back if you want to go on from it" in night.prompts[-1]
    assert json.loads((night.folder / "previous/run.json").read_text(encoding="utf-8")) == before


def test_what_is_set_aside_is_told_until_it_is_back_or_its_unit_done(night):
    def half():
        for name in ("half.py", "rest.py"):
            (night.root / name).write_text("HALF = True\n", encoding="utf-8")

    night.go(half, night.build(BILLING, REPORTS))
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def told(names):
        assert f"is set aside: {names}. Bring it back" in night.prompts[-1] and "undo restore 1 " in night.prompts[-1]

    def cut():
        told("half.py, rest.py")
        return {"how": "cut"}

    def back(name, names):
        def session():
            told(names)
            (night.root / name).write_text("HALF = True\n", encoding="utf-8")
            return {"how": "limit", "resets_at": night.now + 60}
        return session

    def goes_on():
        assert "set aside" not in night.prompts[-1]
        (night.root / "half.py").rename(night.root / "whole.py")
        return {"how": "limit", "resets_at": night.now + 60}

    def builds():
        assert "set aside" not in night.prompts[-1], "What was back once is not missing where a session moves it later."
        return night.build(AUTH)()

    end, _ = night.go(cut, back("half.py", "half.py, rest.py"), back("rest.py", "rest.py"), goes_on, builds)
    assert end.how == "complete" and night.aside == {}


def test_an_answer_during_the_last_session_counts_and_a_later_one_replaces_it(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    kept = []

    def last():
        assert "after its current session" in answer("return-shipping", "b", path=night.project)[1]["next_action"]
        kept.extend((night.folder / "answers").iterdir())
        return {"how": "deadline"}

    assert night.go(last)[0].how == "deadline"
    assert night.question("return-shipping")["answer"]["text"].startswith("The shop") and not [*(night.folder / "answers").iterdir()]
    told, = kept
    (night.folder / "answers" / told.name).write_text("{}", encoding="utf-8")  # As one that a run never took in.
    assert answer("return-shipping", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    assert night.go(night.build(AUTH, BILLING, REPORTS))[0].how == "complete"
    assert night.question("return-shipping")["answer"]["text"].startswith("The customer")


def test_an_answer_to_a_session_that_outlived_its_run_waits_for_the_next_start(night):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    killed_after(night)
    with (night.folder / "rounds/0001/out.jsonl").open("ab") as held:  # As a session does; on Windows this is enough.
        if os.name != "nt":
            import fcntl

            fcntl.flock(held, fcntl.LOCK_EX)
        assert "once you start it again" in answer("return-shipping", "b", path=night.project)[1]["next_action"]
    assert night.question("return-shipping")["state"] == "open"


def test_an_answer_that_has_a_built_unit_built_again_does_not_make_it_look_stuck(night):
    def auth():
        ask(night.project / AUTH, "sign-in-method", "interface", "--requirement", "REQ-001", question=(
            "--question", "How do people sign in?", "--option", "With a link.", "--option", "With a passkey."))
        build_auth(night.runtime, night.root, night.project)

    def billing():
        answer("sign-in-method", "b", path=night.project)
        return night.build(BILLING)()

    def again():
        unit = night.project / AUTH
        edit(unit / "sections" / f"{SECTION}.md", "## Tests first", "Passkeys only.\n\n## Tests first")
        record(night.runtime, night.root, unit, auth="def sign_in():\n    return 'passkey'\n")
        finish(night.runtime, night.root, unit)

    night.runtime.brief.keep(night.project, night.runtime.projects.read_manifest(night.project, []))
    commit(night.root, "Save the wording")
    end, rounds = night.go(auth, billing, again, night.build(REPORTS))
    assert end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING, AUTH, REPORTS]


def test_a_finished_unit_is_committed_however_its_session_ended(night):
    end, rounds = night.go(night.build(AUTH, how="limit", resets_at=night.now + 60), nothing(), night.build(REPORTS))
    assert end.how == "waiting" and rounds[1]["parked"] == f"{BILLING}-stuck"
    assert "left unfinished changes here" not in night.prompts[1] and (night.root / f"src/{AUTH}.py").exists()
    assert git(night.root, "status", "--porcelain") == ""


@pytest.mark.parametrize("how", ["finished", "budget"])
def test_a_unit_that_asked_about_all_of_itself_leaves_nothing_half_done_behind(night, how):
    def asks():
        (night.root / "src").mkdir()
        (night.root / "src/half.py").write_text("def sign_in(:\n", encoding="utf-8")
        ask(night.project / AUTH, "sign-in-by", "security", "--requirement", "REQ-001")
        return {"how": how}

    _, rounds = night.go(asks, night.build(REPORTS))
    assert rounds[1]["unit"] == REPORTS and "src/half.py" not in git(night.root, "ls-files", "src")
    assert night.aside[AUTH][0]["files"] == ["src/half.py"] and not (night.root / "src/half.py").exists()
    assert answer("sign-in-by", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def goes_on():
        assert "What a session left unfinished here is set aside" in night.prompts[-1] and "undo restore" in night.prompts[-1]
        return night.build(AUTH)()

    night.go(goes_on, night.build(BILLING))
    assert not night.aside, "Its next session went on from it, or did not need it."


def test_a_run_killed_while_it_makes_room_still_knows_where_everything_is(night):
    def half():
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")

    def dies(root, names):
        raise Killed

    tree = night.runtime.overnight_tree
    clear = tree.clear
    night.patch.setattr(tree, "clear", dies)
    with pytest.raises(Killed):
        night.go(half)
    night.patch.setattr(tree, "clear", clear)
    end, _ = night.go(night.build(BILLING, REPORTS))
    assert end.how == "waiting" and night.aside[AUTH][0]["files"] == ["half.py"] and not (night.root / "half.py").exists()


def test_a_run_killed_once_it_has_made_room_still_names_the_way_back(night):
    def dies(root, names):
        clear(root, names)
        raise Killed

    tree = night.runtime.overnight_tree
    clear = tree.clear
    with night.patch.context() as patch:
        patch.setattr(tree, "clear", dies)
        with pytest.raises(Killed):
            night.go(lambda: (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8") and None)
    assert night.go(night.build(BILLING, REPORTS))[0].how == "waiting"
    assert night.aside[AUTH][0]["files"] == ["half.py"]


def test_everything_built_is_the_end_though_the_plan_ran_out_with_it(night):
    end, _ = night.go(night.build(AUTH, BILLING, REPORTS, how="limit", resets_at=night.now + 9 * 3600))
    assert end.how == "complete"


def test_a_session_that_failed_after_hours_of_work_is_about_its_unit(night):
    breaks = nothing(how="failed", error="Prompt is too long", worked=True)
    end, rounds = night.go(breaks, breaks, night.build(BILLING, REPORTS))
    assert end.how == "waiting" and [entry["how"] for entry in rounds] == ["cut", "cut", "finished"]
    assert "two sessions in a row brought it no further. It said: “Prompt is too long”" in night.question(f"{AUTH}-stuck")["question"]


def test_a_session_that_never_said_what_it_cost_counts_with_all_it_was_allowed(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch, max_usd=50.0)
    silent = {"how": "hung", "dollars": None, "tokens": 0}
    end, _ = night.go(night.build(AUTH, **silent), night.build(BILLING, **silent), nothing(**silent))
    assert [argv[argv.index("--max-budget-usd") + 1] for argv in night.commands] == ["20", "20", "10"] and end.how == "budget"


def test_a_session_that_never_began_costs_nothing(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch, max_usd=20.0)
    killed_after(night)
    end, rounds = night.go(night.build(AUTH, BILLING, REPORTS))
    assert end.how == "complete" and [entry["dollars"] for entry in rounds] == [0, 1.0]


def test_a_host_that_never_leaves_after_its_last_word_is_ended(night):
    headless, works = night.runtime.headless, {"0001"}

    def session():
        (night.folder / "rounds/0001/out.jsonl").write_text('{"type": "result"}\n', encoding="utf-8")
        night.patch.setattr(headless, "running", lambda folder: folder.name in works)
        return night.build(AUTH, BILLING, REPORTS)()

    night.patch.setattr(headless, "stop", lambda folder: works.remove(folder.name))
    night.patch.setattr(night.runtime.overnight_run, "LINGER", 0)
    end, rounds = night.go(session)
    assert end.how == "complete" and rounds[0]["how"] == "finished"


def test_a_host_that_an_update_takes_away_for_a_moment_is_waited_for(night):
    began, there = night.now, iter([True, False, False, True])
    night.patch.setattr(night.runtime.headless, "installed", lambda host: next(there, True))
    end, rounds = night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert end.how == "complete" and len(rounds) == 2 and night.now - began >= 300 and night.state()["waiting"] is None


def unowned(night) -> None:
    """Have the project's next step be about its records, and no unit: a requirement that none has."""
    night.runtime.brief.keep(night.project, night.runtime.projects.read_manifest(night.project, []))
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8") + "REQ-004: Report by mail.\n", encoding="utf-8")
    commit(night.root, "One more requirement")
    assert night.runtime.overnight_units.choose(night.project).unit is None


def test_a_step_of_the_project_itself_that_a_crash_cut_is_tried_again(night):
    unowned(night)
    killed_after(night)
    end, rounds = night.go(nothing())
    assert end.how == "yours" and [entry["how"] for entry in rounds] == ["cut", "finished"]


def test_a_run_killed_before_its_session_could_speak_tries_that_again(night):
    night.go(night.build(AUTH), night.build(BILLING), night.build(REPORTS))
    state = night.state()
    first = {key: state["rounds"][0][key] for key in (
        "number", "unit", "action", "started_at", "from", "was", "whole", "goes_on", "cap", "told")}
    git(night.root, "reset", "-q", "--hard", first["from"])
    night.keep({**state, "ended": None, "rounds": [first]})
    for later in ("0002", "0003"):
        shutil.rmtree(night.folder / "rounds" / later)
    night.ending = night.runtime.headless.Ending()
    end, rounds = night.go(night.build(AUTH), night.build(BILLING), night.build(REPORTS))
    assert end.how == "complete" and [entry["how"] for entry in rounds] == ["cut", "finished", "finished", "finished"]


def test_a_session_that_never_began_counts_for_nothing(night):
    """The computer went off between the run's note of a session and its start. What the user did since is theirs."""
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")

    def dies(*args):
        raise Killed

    start = night.runtime.headless.start
    night.patch.setattr(night.runtime.headless, "start", dies)
    with pytest.raises(Killed):
        night.go()
    night.patch.setattr(night.runtime.headless, "start", start)
    assert answer("return-shipping", "b", path=night.project)[0] == 0
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8").replace("REQ-003:", "REQ-003, monthly:"), encoding="utf-8")
    commit(night.root, "My answer, and my own edit")
    end, rounds = night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert end.how == "complete" and [entry["put_back"] for entry in rounds] == [[], []]
    assert all(text in brief.read_text(encoding="utf-8") for text in ("REQ-003, monthly", "The shop pays"))


def test_a_second_crash_while_such_a_session_is_dropped_ends_no_run(night):
    work = night.runtime.overnight_work.Work
    save = work.save

    def dies(folder, *args):
        folder.mkdir(parents=True)
        raise Killed

    def dies_once_it_is_dropped(self):
        save(self)
        if not self.rounds:
            raise Killed

    for place, name, instead in ((night.runtime.headless, "start", dies), (work, "save", dies_once_it_is_dropped)):
        with night.patch.context() as off, pytest.raises(Killed):
            off.setattr(place, name, instead)
            night.go()
    end, rounds = night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert end.how == "complete" and len(rounds) == 2


def test_an_answer_to_what_a_killed_run_had_just_asked_stands(night):
    def dies(*args):
        raise Killed

    keep = night.runtime.overnight_run.Runner.keep
    night.patch.setattr(night.runtime.overnight_run.Runner, "keep", dies)
    with pytest.raises(Killed):
        night.go(nothing())
    night.patch.setattr(night.runtime.overnight_run.Runner, "keep", keep)
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    end, rounds = night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert end.how == "complete" and night.question(f"{AUTH}-stuck")["state"] == "answered" and rounds[0]["parked"] == f"{AUTH}-stuck"
    assert "Their answer: “Try again with a fresh session.”" in night.prompts[1]


def test_a_run_that_was_cut_off_is_ended_by_its_own_rules_before_another_begins(night):
    """Else what its last session wrote into the brief would pass for the user's words."""
    brief = night.project / "requirements.md"
    before = brief.read_text(encoding="utf-8")

    def oversteps():
        brief.write_text(before.replace("REQ-003:", "REQ-003, only on request:"), encoding="utf-8")
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")

    killed_after(night, oversteps)
    os.utime(night.folder / "rounds/0001/out.jsonl")  # What stood here at its last word is all its own.
    night.runtime.overnight_run.close(night.root, night.folder, night.state())
    state = night.state()
    assert state["ended"]["said"] == "another run took its place" and brief.read_text(encoding="utf-8") == before
    assert state["rounds"][0]["put_back"][0].startswith("requirements.md changed") and list(state["left"]) == ["half.py"]
    night.asked["hours"] = 4.0
    end, _ = night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert end.how == "complete" and "left unfinished changes here" in night.prompts[1]


@pytest.mark.parametrize("hook", ["exit 1", "if [ -f half.py ]; then echo 'half.py fails' >&2; exit 1; fi",
                                  "if [ ! -f .git/seen ]; then touch .git/seen; echo 'files were formatted' >&2; exit 1; fi"])
def test_an_answer_that_git_does_not_commit_ends_no_night(night, hook):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    path = night.root / ".git/hooks/pre-commit"
    path.parent.mkdir(exist_ok=True)

    def half():
        path.write_text(f"#!/bin/sh\n{hook}\n", encoding="utf-8")
        path.chmod(0o755)
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")
        assert answer("return-shipping", "b", path=night.project)[0] == 0
        return {"how": "budget"}

    def rest():
        (night.root / "half.py").unlink()
        path.unlink()
        return night.build(AUTH)()

    end, _ = night.go(half, rest, night.build(BILLING, REPORTS))
    assert end.how == "complete" and night.state()["git_refused"] is None and not git(night.root, "status", "--porcelain")
    assert "The shop pays return shipping." in git(night.root, "show", "HEAD:project/requirements.md")


def test_a_project_that_is_the_whole_checkout_keeps_its_own_files_apart(tmp_path):
    root, project = project_repo(tmp_path)
    for path in sorted(project.iterdir()):
        git(root, "mv", str(path), str(root / path.name))
    commit(root, "Up")
    for name in ("src/new.py", "01-auth/plan.md", "requirements.md", ".zagrosi-project/questions/q.json"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("new\n", encoding="utf-8")
    tree = forge().overnight_tree
    assert tree.dirty(root, root) == ["src/new.py"]
    assert tree.commit(root, "docs: the project's own", root) is None and git(root, "status", "--porcelain").strip() == "?? src/"


def test_only_one_run_works_on_a_checkout(night):
    def second():
        with pytest.raises(ValueError, match="going on already"):
            night.run(night.now + 3600)
        return night.build(AUTH, BILLING, REPORTS)()

    assert night.go(second)[0].how == "complete"


def test_a_commit_that_git_refuses_is_told_to_the_next_session(night):
    hook = night.root / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'lint: src/01-auth.py needs a docstring' >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)

    def fixes():
        hook.unlink()
        return night.build(BILLING, REPORTS)()

    night.go(night.build(AUTH), fixes)
    assert "needs a docstring" in night.prompts[1] and night.state()["git_refused"] is None
    assert not git(night.root, "status", "--porcelain")
