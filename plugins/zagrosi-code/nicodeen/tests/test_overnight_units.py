from __future__ import annotations

from datetime import datetime
import json
import shlex
import sys
import time

import pytest

from attestation_support import commit, git, run
from forge_test_helpers import declare_test_command
from test_answers import answer
from test_compact_plan import make_plan
from test_overnight_run import AUTH, BILLING, REPORTS, Night, nothing
from test_project_ledger import CHECK, SECTION, capture, finish, plan_auth, record, section_record
from test_questions import ask
from test_state_first import cli, ready, write_workspace
from test_state_first_progress import progress

SECOND = "section-02-tokens"


def planned(tmp_path, monkeypatch, *more: str) -> Night:
    """A night on whose first unit a plan is ready: a section whose check exits as a session says, and those of `more`."""
    night = Night(tmp_path, monkeypatch)
    night.unit = plan_auth(night.root, night.project, *more)
    code, said = run(night.runtime, "implement-setup", "--sections-dir", str(night.unit / "sections"), "--target-dir", str(night.root),
                     "--flight", "off")
    assert code == 0, said
    commit(night.root, "Set up")
    return night


@pytest.fixture
def night(tmp_path, monkeypatch):
    return planned(tmp_path, monkeypatch)


def checks(night, *codes, section=("--section", SECTION), **how):
    """A session that runs the check of the section, or of the whole unit, which ends with each of these exit codes."""
    def session():
        for code in codes:
            capture(night.runtime, night.root, night.unit, code, *section)
        return how
    return session


def blocks(night, *before: str, section: str = SECTION):
    """A session that ends a section blocked, after the stages that lead there."""
    def session():
        for stage in (*before, "blocked"):
            why = ("--reason", "The signing key is missing.", "--requirement", "REQ-001") if stage == "blocked" else ()
            code, said = run(night.runtime, "implement-progress", "--planning-dir", str(night.unit), "--section", section,
                             "--stage", stage, *why)
            assert code == 0, said
    return session


def test_the_same_failure_in_two_sessions_leaves_the_unit_to_the_user(night):
    def others():
        asked = night.question(f"{AUTH}-stuck")["question"]
        assert "failed the same way in two sessions in a row: “check exited 1”" in asked
        return night.build(BILLING, REPORTS)()

    end, rounds = night.go(checks(night, 1, how="budget"), checks(night, 1, how="budget"), others, checks(night, 1))
    assert "section-01-normalize last failed" in night.prompts[1] and "check exited 1" in night.prompts[1]
    assert end.how == "waiting" and [entry["unit"] for entry in rounds if "parked" in entry] == [AUTH, AUTH]
    assert f"docs: try {AUTH} again after what other units changed" in night.log()


def test_what_a_second_unit_was_recorded_with_outlasts_one_that_is_stuck(tmp_path, monkeypatch):
    """A session is to build one unit. Where it builds another as well, that has checks of its own."""
    night = planned(tmp_path, monkeypatch, SECOND)
    billing = make_plan(night.project / BILLING)
    for path in (billing / "spec.md", *(billing / "sections").iterdir()):
        path.write_text(path.read_text(encoding="utf-8").replace("REQ-001", "REQ-002"), encoding="utf-8")
    declare_test_command(billing, *CHECK)
    commit(night.root, "A plan for the second unit")

    def builds_another_unit_and_half_a_section():
        night.prove()
        capture(night.runtime, night.root, billing, 1, "--section", SECTION)
        for name in ("src/labels.py", "tests/test_labels.py"):
            (night.root / name).write_text("LABELS = []\n", encoding="utf-8")
        green = capture(night.runtime, night.root, billing, 0, "--section", SECTION)
        section_record(night.runtime, night.root, billing, green["receipt_path"])
        (night.root / "src/half.py").write_text("HALF = (\n", encoding="utf-8")
        blocks(night, section=SECOND)()

    night.go(builds_another_unit_and_half_a_section, nothing(how="stopped"))
    assert [aside["files"] for aside in night.aside[AUTH]] == [["src/half.py"]]
    assert git(night.root, "ls-files", "src/labels.py", "tests/test_labels.py").splitlines() == ["src/labels.py", "tests/test_labels.py"]


def test_the_last_check_of_a_unit_is_read_from_either_kind_of_record(night):
    """A state-first build writes to the same file at every stage, so the time of that file says little. When a section was done, it
    says from before its check, and a check of one that was begun again says nothing of when that was."""
    units, moment, later = night.runtime.overnight_units, "2026-12-24T10:00:00+00:00", {"at": "2026-12-24T10:02:00+00:00"}
    record(night.runtime, night.root, night.unit)
    found, written = units.checks(night.project, AUTH)
    assert [*found] == [SECTION] and 0 < time.time() - found[SECTION] < 600 and found[SECTION] <= written <= time.time()
    at = datetime.fromisoformat(moment).timestamp()
    for sections, found in (({"1": {"completed_at": moment}, "2": {"completed_at": None}}, ({"1": at}, at + 1)), ({}, ({}, 0)),
                            ({"1": {"completed_at": moment, "state": "done", "check": later}}, ({"1": at}, at + 121)),
                            ({"1": {"completed_at": moment, "state": "active", "check": later}}, ({"1": at}, at + 1)),
                            ({"1": {"completed_at": "soon"}}, ({}, 0)), ({"1": "done"}, ({}, 0))):
        (night.project / BILLING / "status.json").write_text(json.dumps({"version": 1, "sections": sections}), encoding="utf-8")
        assert units.checks(night.project, BILLING) == found


def test_a_check_that_takes_its_time_does_not_look_like_a_change_after_it(night, capsys, monkeypatch):
    """It ran on what stood when a lean section was done, and its first cache changes the folder of the code long after that."""
    monkeypatch.setenv("CLAUDECODE", "1")
    (night.root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    planning = ready(cli(night.runtime, capsys), write_workspace(night.root))
    commit(night.root, "A lean plan")
    (night.root / "src/labels.py").write_text("def trim(value):\n    return value.strip()\n", encoding="utf-8")
    slow = "import pathlib, time; time.sleep(2.1); pathlib.Path('src/__pycache__').mkdir(); print('3 passed')"
    code, said = progress(cli(night.runtime, capsys), planning, "section-01-trim", "done", "--notes", "Done.", "--", sys.executable, "-c", slow)
    assert code == 0, said
    found, written = night.runtime.overnight_units.checks(planning.parent, planning.name)
    assert max(found.values()) + 2 < written <= time.time()
    assert not night.runtime.overnight_tree.may_have_changed(night.root, "src/labels.py", written)


def test_a_unit_that_got_stuck_on_a_check_is_done_once_other_units_cured_it(night):
    record(night.runtime, night.root, night.unit)
    commit(night.root, "Record")
    end, rounds = night.go(checks(night, 1, section=()), night.build(BILLING, REPORTS),
                           lambda: finish(night.runtime, night.root, night.unit))
    assert rounds[0]["parked"] and end.how == "complete" and [entry["unit"] for entry in rounds] == [AUTH, BILLING, AUTH]
    assert "integration last failed" in night.prompts[2] and not list((night.project / ".zagrosi-project/questions").glob("*.json"))


def test_a_question_of_the_runs_own_replaces_none_of_a_session(night):
    def asks():
        assert ask(night.project / BILLING, f"{AUTH}-stuck", "money", "--requirement", "REQ-002")[0] == 0

    end, rounds = night.go(asks, night.build(REPORTS))
    assert end.how == "waiting" and night.question(f"{AUTH}-stuck")["topic"] == "money"
    assert rounds[0]["parked"] == f"{AUTH}-stuck-run" and night.question(rounds[0]["parked"])["blocks"] == [AUTH]


def test_a_unit_that_got_stuck_twice_or_on_no_check_stays_with_the_user(night):
    units, others = night.runtime.overnight_units, {"unit": REPORTS, "moved": True}
    stuck = {"unit": AUTH, "parked": units.park(night.project, AUTH, "It has no idea.", "session 1")}
    assert units.another_try(night.project, [stuck, others]) == []
    checks(night, 1)()
    assert units.another_try(night.project, [stuck, stuck, others]) == []
    assert units.another_try(night.project, [others, stuck, {**others, "moved": False}]) == []
    assert units.another_try(night.project, [stuck, others]) == [AUTH]


def test_a_check_that_fails_after_it_passed_on_the_same_files_leaves_the_unit_to_the_user(night):
    def others():
        assert "passed and then failed on the very same files" in night.question(f"{AUTH}-stuck")["question"]
        return night.build(BILLING, REPORTS)()

    _, rounds = night.go(checks(night, 1, 0, how="budget"), checks(night, 1), others, nothing())
    assert not rounds[0]["flips"] and "parked" not in rounds[0]  # What it needed may have been installed in between.
    assert rounds[1]["flips"] and rounds[1]["parked"]


@pytest.mark.parametrize("later, same", [
    ("not ok two share (14.2ms)\nok all\nnot ok share_3 (1,003.5ms)\nRangeError [Error]: 0x7f3a at bill.js:91:4\n2 failed in 9s", True),
    ("not ok two share (14.2ms)\nok share_3 (3ms)\nRangeError: 0x1c at bill.js:14:18\n1 failed in 3s", False),
    ("not ok two share (1ms)\nnot ok share_4 (2ms)\nRangeError: 0x1c at bill.js:14:18\n2 failed in 3s", False)])
def test_a_failure_is_the_same_whatever_its_times_and_the_order_of_its_files(night, monkeypatch, later, same):
    def fails(text):
        monkeypatch.setenv("NICODEEN_TEST_SAID", text)
        said = run(night.runtime, "implement-verify", "--planning-dir", str(night.unit), "--target-dir", str(night.root), "--section",
                   SECTION, "--", sys.executable, "-c", "import os, sys; print(os.environ['NICODEEN_TEST_SAID']); sys.exit(1)")[1]
        assert said["exit_code"] == 1, said
        return night.runtime.overnight_units.failing(night.unit, [SECTION])[SECTION]["mark"]

    first = "not ok share_3 (0.37ms)\nnot ok two share (1ms)\nRangeError: 0x1c at bill.js:14:18\n2 failed in 3s"
    assert (fails(first) == fails(later)) is same


def test_a_line_that_a_receipt_cut_in_two_says_nothing(night):
    lines = night.runtime.overnight_units._whole_lines
    receipt = {"stdout_tail": "rror: a (3ms)\n\n  Error: b\n", "stdout_truncated": True, "stderr_tail": "Error: c\n"}
    assert (lines(receipt, "stdout"), lines(receipt, "stderr")) == (["Error: b"], ["Error: c"])


def test_a_blocked_section_is_asked_about_and_a_ruling_that_did_not_help_again(night):
    end, rounds = night.go(blocks(night), night.build(BILLING, REPORTS))
    name = f"{AUTH}-01-normalize"
    assert end.how == "waiting" and rounds[0]["asked"] == [name]
    asked = night.question(name)
    assert asked["blocks"] == [f"{AUTH}/{SECTION}"] and "is blocked: The signing key is missing." in asked["question"]
    assert answer(name, "Use", "a", "test", "key.", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def again():
        night.patch.setattr(night.runtime.storage, "now_iso", lambda: "2001-01-01T00:00:00+00:00")  # The clock is set back.
        return blocks(night, "started")()

    end, rounds = night.go(again)
    assert "“Use a test key.”" in night.prompts[-1]
    assert end.how == "waiting" and night.question(name)["state"] == "open"


def test_a_test_of_a_section_that_waits_does_not_fail_the_units_that_go_on(tmp_path, monkeypatch):
    night = planned(tmp_path, monkeypatch, SECOND)
    section = night.unit / "sections" / f"{SECOND}.md"
    section.write_text(section.read_text(encoding="utf-8").replace("auth.py", "tokens.py"), encoding="utf-8")
    commit(night.root, "The second section owns files of its own")

    def proves_one_and_asks_about_the_other():
        night.prove()
        (night.root / "tests/test_tokens.py").write_text("def test_tokens():\n    assert False\n", encoding="utf-8")
        assert ask(night.unit, "token-life", "security", "--blocks", SECOND, "--requirement", "REQ-001")[0] == 0

    _, rounds = night.go(proves_one_and_asks_about_the_other, night.build(BILLING, REPORTS))
    assert rounds[0]["recorded"] == [SECTION] and "parked" not in rounds[0]
    assert [aside["files"] for aside in night.aside[AUTH]] == [["tests/test_tokens.py"]]
    assert git(night.root, "ls-files", "src/auth.py", "tests").splitlines() == ["src/auth.py", "tests/test_auth.py"]


def test_what_a_blocked_section_left_does_not_fail_the_units_that_go_on(tmp_path, monkeypatch):
    night = planned(tmp_path, monkeypatch, SECOND)

    def proves_one_and_blocks_the_other():
        night.prove()
        (night.root / "tests/test_tokens.py").write_text("def test_tokens():\n    assert False\n", encoding="utf-8")
        blocks(night, section=SECOND)()

    def billing():
        assert (night.root / "src/auth.py").exists() and not (night.root / "tests/test_tokens.py").exists()
        return night.build(BILLING, REPORTS)()

    end, rounds = night.go(proves_one_and_blocks_the_other, billing)
    assert end.how == "waiting" and "parked" not in rounds[0]
    assert [aside["files"] for aside in night.aside[AUTH]] == [["tests/test_tokens.py"]]
    assert git(night.root, "show", "--format=", "--name-only", rounds[0]["to"], "--", "src", "tests").splitlines() == [
        "src/auth.py", "tests/test_auth.py"]
    assert answer(f"{AUTH}-02-tokens", "Tokens", "last", "a", "day.", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def goes_on():
        note = next(line for line in night.prompts[-1].splitlines() if "is set aside" in line)
        helper = shlex.split(note.partition("from it: ")[2])
        assert run(night.runtime, *helper[helper.index("undo"):])[0] == 0
        assert (night.root / "tests/test_tokens.py").exists() and (night.root / f"src/{REPORTS}.py").exists()
        return {"how": "stopped"}

    night.go(goes_on)


def test_a_section_blocked_before_the_run_is_asked_about_and_the_rest_is_built(night):
    blocks(night)()
    commit(night.root, "Blocked")
    end, rounds = night.go(night.build(REPORTS))
    assert end.how == "waiting" and [entry["unit"] for entry in rounds] == [REPORTS], "Billing needs what is blocked."


def test_a_section_blocked_just_before_the_plan_ran_out_is_asked_about(night):
    def spent():
        blocks(night)()
        return {"how": "limit", "resets_at": night.now + 60}

    end, rounds = night.go(spent, night.build(BILLING, REPORTS))
    assert end.how == "waiting" and rounds[0]["asked"] == [f"{AUTH}-01-normalize"]


def test_a_unit_whose_suite_fails_names_the_check(night):
    record(night.runtime, night.root, night.unit)
    commit(night.root, "Record")

    def others():
        asked = night.question(f"{AUTH}-stuck")["question"]
        assert "a whole session brought it no further. `" in asked and "fails: “check exited 1”" in asked
        return {"how": "stopped"}

    night.go(checks(night, 1, section=()), others)


def test_receipts_that_nobody_can_read_leave_their_unit_to_the_user_and_the_rest_goes_on(night):
    def spoils():
        checks(night, 1)()
        for path in (night.unit / "implementation").rglob("*.json"):
            if SECTION in path.name:
                path.write_text('{"half": ', encoding="utf-8")

    end, rounds = night.go(spoils, night.build(BILLING, REPORTS))
    assert end.how == "waiting" and "cannot be read" in night.question(f"{AUTH}-stuck")["question"]
    assert answer(rounds[0]["parked"], "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    assert night.go(nothing())[0].how == "waiting"


def test_a_ruling_is_answered_though_a_session_had_given_its_own_question_that_name(night):
    name = f"{AUTH}-01-normalize"
    assert ask(night.project / BILLING, name, "money", "--requirement", "REQ-002")[0] == 0
    commit(night.root, "Ask")
    _, rounds = night.go(blocks(night), night.build(REPORTS))
    assert rounds[0]["asked"] == [f"{name}-run"] and answer(f"{name}-run", "Use", "a", "test", "key.", path=night.project)[0] == 0
    commit(night.root, "Answer")
    night.go(nothing(how="stopped"))
    assert "“Use a test key.”" in night.prompts[-1]
    assert night.question(f"{name}-run")["state"] == "answered" and night.question(name)["state"] == "open"


def test_a_ruling_that_no_session_got_to_yet_is_not_asked_for_again(night):
    with night.patch.context() as then:
        then.setattr(night.runtime.storage, "now_iso", lambda: "2099-01-01T00:00:00+00:00")  # By a clock that is set back later.
        blocks(night)()
    commit(night.root, "Blocked")
    night.go(night.build(REPORTS))
    name = f"{AUTH}-01-normalize"
    assert answer(name, "Leave", "that", "check", "out.", path=night.project)[0] == 0
    commit(night.root, "Answer")
    _, rounds = night.go(nothing(how="budget"), nothing(how="budget"))
    assert night.question(name)["answer"]["text"] == "Leave that check out." and rounds[1]["parked"] == f"{AUTH}-stuck"


def test_two_sessions_that_got_nowhere_count_though_the_plan_ran_out_in_between(night):
    _, rounds = night.go(nothing(how="budget"), nothing(how="limit", resets_at=night.now + 60), nothing(how="budget"),
                         night.build(REPORTS))
    assert "two sessions in a row brought it no further. It said nothing." in night.question(rounds[2]["parked"])["question"]


def test_ever_more_pages_or_failing_tests_are_no_progress(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch)
    failing = []

    def writes_a_page():
        (night.project / AUTH / f"thoughts-{len(night.prompts)}.md").write_text("Hm.\n", encoding="utf-8")

    def adds_a_failing_test():
        failing.append({"section": "a"})
        (night.project / REPORTS / "status.json").write_text(json.dumps({"version": 1, "mode": "state-first", "reds": failing}),
                                                             encoding="utf-8")

    _, rounds = night.go(writes_a_page, writes_a_page, adds_a_failing_test, adds_a_failing_test, adds_a_failing_test)
    assert [entry.get("parked") for entry in rounds] == [None, f"{AUTH}-stuck", None, None, f"{REPORTS}-stuck"]


def test_units_that_undo_each_other_are_noticed(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch)

    def builds(unit, undoes):
        def session():
            (night.project / undoes / "status.json").unlink(missing_ok=True)
            return night.build(unit)()
        return session

    there, back = builds(AUTH, BILLING), builds(BILLING, AUTH)
    end, rounds = night.go(*[there, back] * 3, there, night.build(REPORTS))
    asked = night.question(rounds[5]["parked"])["question"]
    assert end.how == "waiting" and "the project was in the same place 3 times: what is built here undoes something else" in asked


def test_each_session_can_take_one_step_only(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch, each="section")
    night.unit = night.project / AUTH

    def built():
        night.prove()

    def finished():
        finish(night.runtime, night.root, night.unit)

    end, rounds = night.go(lambda: plan_auth(night.root, night.project) and None, built, finished, night.build(BILLING, REPORTS))
    assert end.how == "complete" and [entry["state"] for entry in rounds] == ["planning", "finishing", "done", "done"]
    assert f"Take unit {AUTH} of the project in project one step further, then stop" in night.prompts[0]


def test_an_assumed_answer_does_not_stop_a_unit(night):
    def assumes():
        code, said = ask(night.project / BILLING, "return-shipping", "interface", "--requirement", "REQ-002", repo=night.root)
        assert code == 0 and said["question"]["state"] == "assumed", said
        return night.build(BILLING, REPORTS)()

    end, rounds = night.go(night.build(AUTH), assumes)
    assert end.how == "complete" and rounds[1]["asked"] == ["return-shipping"]


def test_a_step_of_the_project_itself_that_goes_nowhere_ends_the_run(night):
    manifest = night.project / "project-manifest.md"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace("REQ-003", "REQ-002"), encoding="utf-8")
    commit(night.root, "Two units own REQ-002")
    end, rounds = night.go(lambda: None)
    assert end.how == "yours" and "REQ-002 has multiple split owners" in end.said and rounds[0]["unit"] is None
    assert "Take the next step of the project in project, and only that one" in night.prompts[0]
