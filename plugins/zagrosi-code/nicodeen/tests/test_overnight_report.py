from __future__ import annotations

from datetime import datetime
import os

import pytest

from attestation_support import commit, forge, git, read_only_git, run
from test_answers import LOG, answer
from test_overnight_run import AUTH, BILLING, REPORTS, Night, nothing
from test_project_commands import BOUND_BY_PERMISSIONS
from test_project_ledger import SECTION, build_auth, plan_auth, record
from test_questions import ask


@pytest.fixture
def night(tmp_path, monkeypatch):
    return Night(tmp_path, monkeypatch)


def report(night, *options: str):
    code, said = run(forge(), "overnight", "report", "--path", str(night.project), *options)
    assert code == 0, said
    return said


def text(night, capsys) -> str:
    assert forge().cli.main(["--pretty", "overnight", "report", "--path", str(night.project)]) == 0
    return capsys.readouterr().out


def test_the_page_says_what_was_built_what_waits_and_what_was_decided(night, capsys):
    def auth():
        build_auth(night.runtime, night.root, night.project)
        section = night.project / AUTH / "sections" / f"{SECTION}.md"
        # The host refuses some commands only for the way they are written, which nobody can allow.
        denied = [("Bash", "cd src &&\n npm install left-pad"), ("Bash", "npm install left-pad"), ("Bash", "echo 'never closed"),
                  ("Bash", 'pytest "$PWD" | tail; git status'), ("WebFetch", "https://example.com"),
                  ("Bash", "pytest && rm -rf   ~/Documents"), ("Bash", "git commit --amend -m x"), ("Bash", "git push")]
        return {"dollars": 2.5, "tokens": 1200, "denied": denied, "said": section.name}

    def billing():
        ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
        (night.root / "src/billing.py").write_text("HALF = True\n", encoding="utf-8")

    def reports():
        ask(night.project / REPORTS, "report-format", "interface", "--requirement", "REQ-003", question=(
            "--question", "Which format?", "--option", "Reports are CSV files.", "--option", "Reports are PDF files."))
        spec = night.project / REPORTS / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8") + LOG.replace("REQ-002", "REQ-003"), encoding="utf-8")
        return night.build(REPORTS, dollars=None)()

    night.go(auth, billing, reports)
    said = report(night)
    units = {row["unit"]: row for row in said["units"]}
    assert units[AUTH]["requirements"] == [{"id": "REQ-001", "state": "verified", "proof": "proven"}]
    assert units[REPORTS]["requirements"][0]["proof"] == "checked" and units[BILLING]["requirements"][0]["proof"] is None
    assert [question["name"] for question in said["waits_for_you"]] == ["return-shipping"]
    assert said["assumed"][0]["would_build_again"] == [REPORTS]
    assert [(row["id"], row["unit"], row["decision"]) for row in said["decided"]] == [("DEC-007", REPORTS, "Amounts are floats")]
    assert said["refused"] == {"npm install left-pad": 2, "WebFetch https://example.com": 1, "pytest && rm -rf ~/Documents": 1,
                               "git commit --amend -m x": 1, "git push": 1}
    assert said["cost"] == {"sessions": 3, "tokens": 1220, "dollars": 3.5, "silent": 1, "paid_credits": 0, "not_counted_yet": 0,
                            "billed_to": None}
    assert said["run"]["how"] == "waiting"
    page = text(night, capsys)
    assert page.startswith("2 of 3 units built, 1 question for you.\n") and len(page.splitlines()) < 50, page
    for line in ("  return-shipping (money, REQ-002; holds back 02-billing)",
                 "    b  The shop pays return shipping. It needs a carrier account.",
                 "  01-auth: REQ-001 proven", "  02-billing: not started; waits for return-shipping", "  03-reports: REQ-003 checked",
                 "  Proven: a test failed before the change and passes now.",
                 "  report-format: “Reports are CSV files.” until you say otherwise. Another answer builds again: 03-reports.",
                 "  DEC-007 in 03-reports: Amounts are floats (reversible). Quick", "  `npm install left-pad`, 2 times",
                 "  Answer in the chat, such as “return-shipping b”, or run:", "which your plan does not charge",
                 "Next: answer what waits for you, then let it go on."):
        assert line in page, line


def test_a_project_without_a_run_says_where_it_is(night, capsys):
    said = report(night)
    assert said["run"] is None and said["cost"] is None and said["next_action"].startswith(f"plan unit {AUTH}")
    assert "overnight" not in (said["next_command"] or "")
    assert text(night, capsys).startswith("0 of 3 units built.\n\nBuilt\n  01-auth: not started\n")


def test_what_the_user_has_settled_is_no_longer_decided_for_them(night):
    spec = night.project / BILLING / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + LOG, encoding="utf-8")
    ask(night.project / REPORTS, "report-format", "interface", "--requirement", "REQ-003")
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    said = report(night)
    assert [row["id"] for row in said["decided"]] == ["DEC-007"] and [row["name"] for row in said["assumed"]] == ["report-format"]
    assert said["next_action"].startswith(f"answer what waits for you; the rest can go on without that: plan unit {AUTH}")
    with night.runtime.storage.file_lock(night.folder / "run"):
        assert "after its current session" in answer("report-format", "b", path=night.project)[1]["next_action"]
    assert answer("DEC-007", "Whole", "cents.", path=night.project)[0] == 0
    said = report(night)
    assert not said["decided"] and not said["assumed"] and list(said["answered"]) == ["report-format"]


def test_two_runs_of_one_night_show_what_both_decided_and_nothing_of_the_users(night):
    def logs(unit: str, number: str, requirement: str) -> None:
        spec = night.project / unit / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8") + LOG.replace("DEC-007", number).replace("REQ-002", requirement), encoding="utf-8")

    def session(unit: str, *row: str):
        return lambda: (logs(unit, *row), night.build(unit)())[1]

    night.go(session(AUTH, "DEC-001", "REQ-001"), nothing(how="stopped"))
    night.go(session(BILLING, "DEC-002", "REQ-002"), nothing(how="stopped"))
    logs(REPORTS, "DEC-003", "REQ-003")  # With an agent, the next morning.
    assert [row["id"] for row in report(night)["decided"]] == ["DEC-001", "DEC-002"]


def test_a_run_counts_its_own_commits_only(night):
    night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    said = report(night)
    commit(night.root, "Someone goes on")
    again = report(night)
    git(night.root, "switch", "-q", "-c", "elsewhere", night.state()["from"])
    assert said["run"]["commits"] == again["run"]["commits"] == report(night)["run"]["commits"] == 2
    assert said["next_command"] == again["next_command"] and git(
        night.root, *said["next_command"].split()[1:], "--format=%s").count("chore: keep what the session on ") == 2


def test_what_was_set_aside_and_put_back_is_named_with_the_way_back(night, capsys):
    def nowhere():
        (night.root / "src").mkdir(exist_ok=True)
        for name in ("half", "more"):
            (night.root / f"src/{name}.py").write_text("HALF = True\n", encoding="utf-8")
        (night.project / "requirements.md").write_text("Anything goes.\n", encoding="utf-8")

    def writes_there_too():
        (night.root / "src").mkdir()
        (night.root / "src/half.py").write_text("WHOLE = True\n", encoding="utf-8")
        return night.build(REPORTS)()

    night.go(nowhere, writes_there_too)
    said = report(night)
    assert said["set_aside"][0]["files"] == ["src/half.py", "src/more.py"] and "undo restore" in said["set_aside"][0]["bring_back"]
    page = text(night, capsys)
    assert "  1 file of 01-auth: " in page and "  src/half.py of 01-auth, changed since: " in page and "undo show" in page
    assert "requirements.md changed: " in page


def test_a_run_shows_what_it_does_while_it_goes_on(night, capsys):
    seen = []

    def looks():
        seen.append(report(night))
        seen.append(text(night, capsys))
        assert "takes it in after" in answer("DEC-007", "Whole", "cents.", path=night.project)[1]["next_action"]
        return night.build(AUTH, BILLING, REPORTS)()

    spec = night.project / BILLING / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + LOG, encoding="utf-8")
    commit(night.root, "Decide")
    night.go(looks)
    said, page = seen
    assert (said["run"]["state"], said["run"]["unit"]) == ("going on", AUTH) and "overnight stop" in said["next_command"]
    assert f"The run is going on, with {AUTH} since " in page and "Next: leave it to work, or end it." in page
    assert "The first session is not counted yet." in page
    done = report(night)
    assert done["next_command"].startswith("git log --stat ") and text(night, capsys).startswith("Everything is built.")


@BOUND_BY_PERMISSIONS
def test_the_page_needs_nothing_written_into_gits_folder(night):
    seen = []

    def looks():
        with read_only_git(night.root):
            seen.append(report(night)["run"]["state"])
        return {"how": "stopped"}

    night.go(looks)
    with read_only_git(night.root):
        seen.append(report(night)["run"]["state"])
    assert seen == ["going on", "over"]


def test_a_run_that_was_cut_off_or_waits_says_so(night, capsys):
    seen = []

    def waits():
        state = night.state()
        night.keep({**state, "waiting": {"until": night.now + 3600, "why": "your Claude Code plan's usage ran out", "known": True}})
        seen.extend([report(night)["run"]["state"], text(night, capsys)])
        night.keep(state)
        return {"how": "limit", "resets_at": night.now + 9 * 3600}

    night.go(waits)
    state, page = seen
    assert state == "waiting" and ": your Claude Code plan's usage ran out. So far: 1 session, " in page
    assert "Next: leave it to work, or end it." in page
    night.keep({**night.state(), "ended": None})
    assert report(night)["run"]["state"] == "cut off" and "Start it again, and it goes on where it was." in text(night, capsys)


def test_an_answer_on_its_way_waits_for_nobody(night, capsys):
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    seen = []

    def meanwhile():
        answer("return-shipping", "b", path=night.project)
        seen.extend([report(night), text(night, capsys)])
        return night.build(AUTH)()

    night.go(meanwhile, night.build(BILLING, REPORTS))
    said, page = seen
    assert said["waits_for_you"] == [] and [*said["answered"]] == ["return-shipping"] and not said["complete"]
    assert "Answered. The next session goes by it\n  return-shipping: “The shop pays return shipping.”\n" in page
    assert report(night)["answered"] == {} and report(night)["complete"], report(night)


def test_everything_is_built_only_when_all_of_it_is_committed_and_nothing_is_open(night, capsys):
    hook = night.root / ".git/hooks/pre-commit"

    def refused():
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'no ticket\n number' >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        return night.build(AUTH, BILLING, REPORTS)()

    assert night.go(refused)[0].how == "complete"
    page = text(night, capsys)
    assert page.startswith("Every unit is built, but not all of it is committed.\n") and "\n  no ticket number\n" in page
    assert "Next: commit what is left, then read what changed and merge it.\n  git status\n" in page
    git(night.root, "reset", "-q")
    git(night.root, "add", "src")
    git(night.root, "commit", "-q", "--no-verify", "-m", "The code alone")
    page = text(night, capsys)
    assert page.startswith("Every unit is built, but not all of it is committed.\n") and f"  project/{AUTH}/status.json\n" in page
    hook.unlink()
    commit(night.root, "Mine")
    assert text(night, capsys).startswith("Everything is built.\n") and report(night)["git_refused"] is None
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8") + "REQ-009: Export it.\n", encoding="utf-8")
    commit(night.root, "One more")
    assert text(night, capsys).startswith("Every unit is built, but more is to do.\n")


def test_the_users_own_changes_are_not_the_next_sessions(night, capsys):
    night.go(night.build(AUTH), nothing(how="failed", error="no such model"), nothing(how="failed", error="no such model"))
    (night.root / "mine.py").write_text("MINE = True\n", encoding="utf-8")
    page = text(night, capsys)
    assert "Your own changes, as far as anyone can tell. Commit them before the next run\n  mine.py\n" in page and "Not committed yet" not in page
    assert "Next: commit your own changes first, then let it go on.\n" in page


def test_what_a_run_built_is_looked_for_on_its_own_branch(night, capsys):
    git(night.root, "branch", "other")
    night.go(night.build(AUTH, BILLING, REPORTS))
    git(night.root, "switch", "-q", "other")
    page, said = text(night, capsys), report(night)
    assert page.startswith("What the last run built is on night, and this checkout is on another branch.\nThe run ended at ")
    assert page.endswith("Next: go to night, then ask again.\n  git switch night\n") and "Built" not in page and not said["complete"]
    git(night.root, "merge", "-q", "--squash", "night")
    git(night.root, "commit", "-q", "-m", "feat: the whole night")
    git(night.root, "branch", "-q", "-D", "night")
    assert report(night)["elsewhere"] is None and text(night, capsys).startswith("Everything is built.\n")


def test_a_run_that_was_cut_off_lasted_until_its_last_word(night, capsys):
    night.go(night.build(AUTH), nothing(how="stopped"))
    out = night.folder / "rounds/0002/out.jsonl"
    began = datetime.fromisoformat(night.state()["started_at"]).timestamp()
    os.utime(out, (began + 5400, began + 5400))
    night.keep({**night.state(), "ended": None})
    assert ", 1 h 30 min. Start it again" in text(night, capsys)


def test_a_record_that_nobody_can_read_hides_nothing_else(night, capsys):
    def half():
        (night.root / "half.py").write_text("HALF = True\n", encoding="utf-8")

    def breaks():
        (night.project / REPORTS / "status.json").write_bytes(b'{"version": 1, "mode": "sta')

    night.go(half, breaks, nothing())
    page = text(night, capsys)
    assert f"  {REPORTS}: its records cannot be read; waits for {REPORTS}-stuck\n" in page and f"  {AUTH}-stuck (" in page
    assert [row["files"] for row in report(night)["set_aside"]] == [["half.py"]]
    assert night.go()[0].how == "waiting", "The next run begins all the same."


def test_the_next_step_after_a_run_that_could_not_go_on_is_to_settle_why(night, capsys):
    night.go(nothing(how="failed", error="no such model"))
    page = text(night, capsys)
    assert "Claude Code says: no such model. " in page and "Next: settle what ended it, then let it go on.\n  python3 " in page


def test_what_a_copy_or_the_plan_does_not_cover_is_said(night, capsys):
    night.patch.setattr(night.runtime.overnight_copies, "MOST_BYTES", 10)
    (night.root / ".gitignore").write_text("*.lock\ndata/\n", encoding="utf-8")
    (night.root / "data").mkdir()
    (night.root / "data/orders.json").write_text('{"orders": []}', encoding="utf-8")
    commit(night.root, "Ignore the data")
    night.asked["decisions"]["money"] = "decide"
    night.go(night.build(AUTH, extra=True), night.build(BILLING, REPORTS))
    page = text(night, capsys)
    assert "Not in Git and not copied, so look yourself whether they are as they were\n  data/\n" in page
    assert "2 sessions, 20 tokens, 2.00 dollars at list price, 1 session of it partly on paid usage credits.\n" in page


def test_a_unit_whose_last_checks_are_open_says_so(night, capsys):
    record(night.runtime, night.root, plan_auth(night.root, night.project))
    assert "  01-auth: REQ-001 proven; last checks open\n" in text(night, capsys)


def test_an_answer_that_fits_nowhere_is_not_lost(night, capsys):
    brief = night.project / "requirements.md"
    brief.write_text(brief.read_text(encoding="utf-8") + "\n```\nan example whose code block never ends\n", encoding="utf-8")
    commit(night.root, "Leave a block open")

    def asks():
        ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
        assert answer("return-shipping", "b", path=night.project)[0] == 0
        return night.build(AUTH)()

    night.go(asks, night.build(REPORTS))
    said = report(night)
    assert said["not_taken_in"][0]["name"] == "return-shipping" and "Add this line where it belongs" in said["not_taken_in"][0]["error"]
    assert said["waits_for_you"] and "Your answer could not be taken in" in text(night, capsys)
    brief.write_text(brief.read_text(encoding="utf-8") + "```\n", encoding="utf-8")
    assert answer("return-shipping", "b", path=night.project)[0] == 0 and report(night)["not_taken_in"] == []


def test_a_requirement_is_as_proven_as_its_weakest_section(night):
    captured = {"verification_result": {"source": "captured"}}
    records = {"red": {**captured, "red_run": {"id": "1"}}, "green": captured, "said": {"verification_result": {"source": "manual"}}}
    report_module = night.runtime.overnight_report
    night.patch.setattr(report_module._implement_state, "load_implementation_state", lambda folder: {"completed_sections": records})

    def proof(*sections):
        row = {"id": "REQ-001", "unit": AUTH, "state": "verified", "sections": [{"section": name} for name in sections]}
        return report_module._proof(night.project, row, True)

    assert [proof("red"), proof("green", "red"), proof("red", "said", "green")] == ["proven", "checked", "claimed"]
    assert proof("gone") == "claimed"
