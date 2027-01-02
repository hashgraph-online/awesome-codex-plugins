"""A unit goes on in the checkout that holds its plan. Sections recorded in another one let the next be built there, and
each is proven there before Finish."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shlex
import shutil
import sys

import pytest

from attestation_support import commit, forge, git, new_repository, run
from carried_support import (PRESERVED, RECORDS, SECOND, SOURCES, THIRD, UNIT, add, build, built, call, capture, check,
                             checkout, declared_pair, finish, follow, forget_start, own, pair_repo, prove, record,
                             says, set_up, shared_repo, started, submit, targets, to_prove, unit_repo, write)
from forge_test_helpers import declare_test_command
from test_compact_plan import SECTION
from test_hooks import run_hook
from test_project_ledger import AUTH, ledger, plan_auth, project_repo


def confirm(runtime, root: Path, section: str) -> dict:
    """Records a section that someone read."""
    return call(runtime, root, "implement-record-section", "--section", section, "--review-status", "pass", "--flight", "off",
                "--verification-source", "inspection", "--verification-outcome", "passed", "--verification", "Read the page aloud",
                "--file", SOURCES[section], "--red-waiver", "manual", "Only a reader can tell")


def unit_state(runtime, root: Path) -> str:
    return ledger(runtime, root / "project")[0]["ledger"]["units"][0]["state"]


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_a_half_built_unit_goes_on_in_another_checkout(tmp_path, kind):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    here = checkout(repo, kind)
    status = call(runtime, here, "status")
    assert (status["next_section"], status["carried_sections"]) == (SECOND, {SECTION: str(repo / UNIT)})
    assert status["remaining_sections"] == [SECTION, SECOND], "the first still has to be recorded here"
    assert f"implement {SECOND}" in status["next_action"]
    reminder, = status["warnings"]
    assert reminder.startswith(f"This plan was last set up in {repo / UNIT}; here it works on {here}. Install the project's dependencies")
    entry = call(runtime, here, "next-section")
    assert entry["next_section"] == SECOND and targets(entry) == {str(here)}

    built = build(runtime, here, SECOND)
    assert (here / SOURCES[SECOND]).is_file() and not (repo / SOURCES[SECOND]).exists()
    assert not (repo / RECORDS / "verification" / f"{SECOND}.json").exists()
    assert (built["next_section"], built["carried_sections"], built["remaining_sections"]) == (
        SECTION, {SECTION: str(repo / UNIT)}, [SECTION])
    assert targets(built["entry"]) == {str(here)}
    entry = to_prove(runtime, here, SECTION)
    assert reminder in entry["warnings"] and "warnings" not in call(runtime, here, "status")
    assert follow(runtime, entry["commands"]["verify_before"])["before"]["changed"] == [SOURCES[SECTION]]


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_finish_waits_until_every_section_is_proven_here(tmp_path, kind):
    """What another checkout ran counts neither at postflight nor in a statement, nor in the project's ledger."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    here = checkout(repo, kind)
    set_up(runtime, here)
    build(runtime, here, SECOND)
    finish(runtime, here, SECTION, SECOND)
    commit(here, "build the second")
    assert unit_state(runtime, here) == "finishing"
    refused = call(runtime, here, "postflight", "--phase", "implement", "--strict", ok=False)
    assert refused["carried_sections"] == {SECTION: str(repo / UNIT)}
    assert f"Another checkout recorded {SECTION}: record each here too" in json.dumps(refused)
    assert refused["remaining_sections"] == [SECTION] and not refused["sections_recorded_complete"]
    refused = call(runtime, here, "attest-build", ok=False)
    assert refused["error_code"] == "incomplete-sections" and refused["carried_sections"] == {SECTION: str(repo / UNIT)}

    prove(runtime, here, SECTION)
    status = call(runtime, here, "status")
    assert status["remaining_sections"] == [] and "carried_sections" not in status
    finish(runtime, here, SECTION, SECOND)
    commit(here, "prove the first")
    call(runtime, here, "attest-build")
    call(runtime, here, "postflight", "--phase", "implement", "--strict")
    assert unit_state(runtime, here) == "done"


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_a_finishing_unit_is_proven_in_another_checkout(tmp_path, kind):
    """With nothing left to build, status and next-section lead to the first section to prove."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    finish(runtime, repo, SECTION, SECOND)
    commit(repo, "finish")
    here = checkout(repo, kind)
    assert unit_state(runtime, here) == "done", "a unit finished in one checkout is done in every other"
    before = {path: path.read_bytes() for path in (repo / UNIT).rglob("*") if path.is_file()}
    status = call(runtime, here, "status")
    assert status["next_section"] == SECTION and list(status["carried_sections"]) == [SECTION, SECOND]
    assert "commands" not in status or targets(status) == {str(here)}
    for section in (SECTION, SECOND):
        prove(runtime, here, section)
    entry = call(runtime, here, "next-section")
    assert entry["next_section"] is None and targets(entry) == {str(here)}
    finish(runtime, here, SECTION, SECOND)
    call(runtime, here, "postflight", "--phase", "implement", "--strict")
    assert before == {path: path.read_bytes() for path in before}, "nothing ran or was saved in the first checkout"


def test_a_suite_run_here_finishes_nothing_recorded_there(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    here = checkout(repo, "clone")
    finish(runtime, here, SECTION, SECOND)
    assert unit_state(runtime, here) == "finishing"


def test_a_copied_run_proves_nothing_here(tmp_path):
    """Neither the receipt of the first checkout nor its failing run stands in for one made here."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    here = checkout(repo, "clone")
    assert "inputs changed" in submit(runtime, here, SECTION, ok=False)["error"]
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    assert submit(runtime, here, SECTION, ok=False)["error_code"] == "missing-red-run"
    assert call(runtime, here, "status")["remaining_sections"] == [SECTION, SECOND]


def test_a_section_whose_contract_or_code_did_not_come_along_is_built_here(tmp_path):
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    add(repo, "once")
    commit(repo, "a file of that name")
    git(repo, "rm", "-q", SOURCES[SECTION])
    commit(repo, "gone before the plan started")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--file", "src")
    git(repo, "add", "project")
    git(repo, "commit", "-q", "-m", "the plan alone")
    here = checkout(repo, "clone")
    source = here / SOURCES[SECTION]
    text = (repo / SOURCES[SECTION]).read_text()
    add(here, "other = 1", to="src/other.py")
    commit(here, "another file in that folder")
    status = call(runtime, here, "status")
    assert status["next_section"] == SECTION and "carried_sections" not in status
    assert SECOND in status["blocked_sections"]
    assert f"was recorded in {repo / UNIT}, but its change is not here" in status["next_action"]
    source.write_text(text + "# changed since, as a merge may\n")
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECTION], "as in the checkout that recorded it"
    contract = here / UNIT / "sections" / f"{SECTION}.md"
    contract.write_text(contract.read_text() + "\nREQ-001 also trims tabs.\n")
    status = call(runtime, here, "status")
    assert status["next_section"] == SECTION and "carried_sections" not in status


def test_a_plan_committed_without_its_code_says_so(tmp_path):
    """Its files are here, but as they were before the plan started."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    write(repo, SECTION)
    (repo / "notes.txt").write_text("owned, but not changed\n")
    commit(repo, "older source")
    set_up(runtime, repo)
    argv = [sys.executable, "-c", f"import sys; sys.exit('new' not in open('{SOURCES[SECTION]}').read())"]
    capture(runtime, repo, SECTION, argv, ok=False)
    (repo / SOURCES[SECTION]).write_text("new = 1\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION, "--file", "notes.txt")
    git(repo, "add", "project")
    git(repo, "commit", "-q", "-m", "the plan alone")
    here = checkout(repo, "clone")
    status = call(runtime, here, "status")
    assert status["next_section"] == SECTION and "carried_sections" not in status
    assert "but its change is not here" in status["next_action"]
    build(runtime, repo, SECOND)
    git(repo, "add", "project", SOURCES[SECOND])
    git(repo, "commit", "-q", "-m", "the second with its code")
    git(here, "pull", "-q", str(repo), "HEAD")
    status = call(runtime, here, "status")
    assert status["next_section"] == SECTION and "carried_sections" not in status, "the second changed nothing of the first"
    commit(repo, "the code")
    git(here, "pull", "-q", str(repo), "HEAD")
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECTION, SECOND]


@pytest.mark.parametrize("option, name", [("--file", "src"), ("--test-file", "tests")])
def test_a_folder_that_did_not_come_along_is_missed(tmp_path, option, name):
    """The section recorded it as a whole, and only the plan was committed."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    own(repo, SECTION, name)
    commit(repo, "the first owns a folder")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, says("one", folder=name), ok=False)
    add(repo, "one", to=f"{name}/test_one.py")
    capture(runtime, repo, SECTION, says("one", folder=name))
    record(runtime, repo, SECTION, option, name)
    git(repo, "add", "project")
    git(repo, "commit", "-q", "-m", "the plan alone")
    status = call(runtime, checkout(repo, "clone"), "status")
    assert "carried_sections" not in status and status["next_section"] == SECTION
    commit(repo, "its code")
    assert list(call(runtime, checkout(repo, "worktree"), "status")["carried_sections"]) == [SECTION]


def test_a_removal_that_did_not_come_along_is_missed(tmp_path):
    """The section only removed a file, and only the plan was committed. One that a later section wrote anew does not matter."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    own(repo, SECOND, SOURCES[SECTION], SOURCES[SECOND])
    add(repo, "older")
    commit(repo, "a file to remove")
    set_up(runtime, repo)
    gone = [sys.executable, "-c", f"import os, sys; sys.exit(os.path.exists({SOURCES[SECTION]!r}))"]
    capture(runtime, repo, SECTION, gone, ok=False)
    (repo / SOURCES[SECTION]).unlink()
    capture(runtime, repo, SECTION, gone)
    submit(runtime, repo, SECTION)
    git(repo, "add", "project")
    git(repo, "commit", "-q", "-m", "the plan alone")
    status = call(runtime, checkout(repo, "clone"), "status")
    assert "carried_sections" not in status and status["next_section"] == SECTION
    commit(repo, "the removal")
    here = checkout(repo, "worktree")
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECTION]
    set_up(runtime, here)
    built(runtime, here, SECOND, "anew", "--file", SOURCES[SECOND])
    commit(here, "the second")
    git(here, "clone", "-q", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", ".", str(tmp_path / "third"))
    assert sorted(call(runtime, tmp_path / "third", "status")["carried_sections"]) == [SECTION, SECOND]


@pytest.mark.parametrize("first, second", [("changes", "changes"), ("changes", "removes"), ("removes", "writes anew")])
@pytest.mark.parametrize("came", ["nothing", "the first", "both"])
def test_what_one_section_changed_does_not_vouch_for_another(tmp_path, first, second, came):
    """Two sections changed one file. All of their records came along, but not all of their code."""
    runtime = forge()
    repo = shared_repo(tmp_path)
    source = repo / SOURCES[SECTION]
    add(repo, "start")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    states = []
    for section, does in ((SECTION, first), (SECOND, second)):
        argv = [sys.executable, "-c", f"import os, sys; sys.exit(os.path.exists({SOURCES[SECTION]!r}))"] if does == "removes" else says(section)
        source.parent.mkdir(exist_ok=True)
        capture(runtime, repo, section, argv, ok=False)
        source.unlink() if does == "removes" else add(repo, section)
        capture(runtime, repo, section, argv)
        submit(runtime, repo, section, "--file", SOURCES[SECTION])
        states.append(source.read_text() if source.exists() else None)
    git(repo, "add", "project")
    git(repo, "commit", "-q", "-m", "the plan alone")
    here = checkout(repo, "clone")
    target = here / SOURCES[SECTION]
    for state in states[:["nothing", "the first", "both"].index(came)]:
        target.parent.mkdir(exist_ok=True)
        target.unlink() if state is None else target.write_text(state)
        commit(here, "its code")
    status = call(runtime, here, "status")
    assert list(status.get("carried_sections", {})) == {"nothing": [], "the first": [SECTION], "both": [SECTION, SECOND]}[came]


@pytest.mark.parametrize("start", ["known", "gone"])
def test_tests_that_came_alone_are_no_sign_of_the_source(tmp_path, start):
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    set_up(runtime, repo)
    if start == "gone":
        forget_start(repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests/test_auth.py").write_text("def test_sign_in(): pass\n")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--test-file", "tests/test_auth.py")
    git(repo, "add", "project", "tests")
    git(repo, "commit", "-q", "-m", "the plan and the tests")
    status = call(runtime, checkout(repo, "clone"), "status")
    assert status["next_section"] == SECTION and "carried_sections" not in status


def test_a_section_that_changed_nothing_is_carried_too(tmp_path):
    """As one that only confirms what is there."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    write(repo, SECTION)
    commit(repo, "older source")
    set_up(runtime, repo)
    confirm(runtime, repo, SECTION)
    commit(repo, "confirm")
    assert list(call(runtime, checkout(repo, "clone"), "status")["carried_sections"]) == [SECTION]


def test_records_of_several_checkouts_each_count_where_they_were_made(tmp_path):
    """The first checkout takes back what another one built on its work."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, sections=(SECTION, SECOND, THIRD))
    here = checkout(repo, "worktree")
    set_up(runtime, here)
    build(runtime, here, SECOND)
    commit(here, "build the second")
    git(repo, "merge", "-q", "--no-edit", git(here, "rev-parse", "HEAD"))
    status = call(runtime, repo, "status")
    assert (status["next_section"], status["carried_sections"]) == (THIRD, {SECOND: str(here / UNIT)})
    first = json.loads((repo / RECORDS / "zagrosi_implement_state.json").read_text())["completed_sections"][SECTION]
    assert runtime.mutable_inputs.recorded_move(repo / UNIT, first) is None, "it is back where it was made"
    third = checkout(repo, "clone")
    status = call(runtime, third, "status")
    assert (status["next_section"], status["carried_sections"]) == (THIRD, {SECTION: str(repo / UNIT), SECOND: str(here / UNIT)})
    git(repo, "worktree", "remove", "--force", str(here))
    assert list(call(runtime, repo, "status")["carried_sections"]) == [SECOND], "its folder may be gone"
    rows = ledger(runtime, third / "project")[1]["REQ-001"]["sections"]
    assert [(row["section"], row["state"]) for row in rows] == [
        (SECTION, "verified"), (SECOND, "verified"), (THIRD, "in-progress")]


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_an_allowance_goes_on_with_what_it_spent(tmp_path, kind):
    runtime = forge()
    repo = started(runtime, tmp_path)
    capture(runtime, repo, SECTION, check("source.py"), "--allowance-seconds", "600")
    commit(repo, "spend")
    path = Path(f"{RECORDS}/verification/allowance.json")
    spent = json.loads((repo / path).read_text())
    here = checkout(repo, kind)
    other = ("--target-dir", str(new_repository(tmp_path / "other")))
    assert "allowance" in capture(runtime, here, SECTION, check("source.py"), *other, ok=False)["error"], "for another target"
    result = capture(runtime, here, SECTION, check("source.py"))
    assert result["allowance"]["limit_seconds"] == 600
    saved = json.loads((here / path).read_text())
    assert (saved["planning_dir"], saved["target_dir"]) == (str(here / UNIT), str(here))
    assert saved["measured_seconds"] > spent["measured_seconds"] > 0
    assert json.loads((repo / path).read_text()) == spent
    (here / path).write_text(json.dumps({**spent, "version": 2}))
    refused = capture(runtime, here, SECTION, check("source.py"), ok=False)
    assert "Malformed or mismatched" in refused["error"], "the place alone goes on"
    (here / path).write_text(json.dumps(saved))
    refused = call(runtime, here, "implement-verify", "--section", SECTION, "--allowance-seconds", "1", "--",
                   *check("source.py"), ok=False)
    assert "cannot decrease" in refused["error"]


def test_a_place_nothing_sure_tells_is_never_run_in(tmp_path):
    """A copy outside Git: only a setup says where its target is."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    here = tmp_path / "copy"
    shutil.copytree(repo, here, ignore=shutil.ignore_patterns(".git"))
    status = call(runtime, here, "status")
    assert "implement-setup" in status["next_action"] and here.as_posix() in status["next_action"], status["next_action"]
    assert str(repo) not in targets(status)
    before = sorted((repo / RECORDS).rglob("*"))
    for command in ("next-section", "implement-verify"):
        argv = ("--section", SECOND, "--", *check(SOURCES[SECOND])) if command == "implement-verify" else ()
        assert "implement-setup" in json.dumps(call(runtime, here, command, *argv, ok=False)), command
    assert sorted((repo / RECORDS).rglob("*")) == before
    path = here / RECORDS / "zagrosi_implement_state.json"
    saved = json.loads(path.read_text())
    older = json.loads(path.read_text())
    del older["completed_sections"][SECTION]["input_snapshot"]  # As in the earliest records.
    path.write_text(json.dumps(older))
    assert unit_state(runtime, here) == "building", "reading runs nothing"
    path.write_text(json.dumps(saved))
    set_up(runtime, here)
    status = call(runtime, here, "status")
    assert (status["next_section"], list(status["carried_sections"])) == (SECOND, [SECTION])


def test_a_plan_moved_within_its_checkout_keeps_its_target(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    set_up(runtime, repo)
    assert "earlier_targets" not in json.loads((repo / RECORDS / "zagrosi_implement_config.json").read_text())
    moved = (repo / "project").rename(repo / "plans")
    code, status = run(runtime, "status", "--path", str(moved / AUTH))
    assert code == 0 and not {"carried_sections", "warnings"} & status.keys() and status["remaining_sections"] == [SECOND]
    code, entry = run(runtime, "next-section", "--planning-dir", str(moved / AUTH))
    assert code == 0 and targets(entry) == {str(repo)}


@pytest.mark.skipif(sys.platform != "darwin", reason="needs a file system that ignores letter case")
def test_another_letter_case_is_no_other_checkout(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    code, status = run(runtime, "status", "--path", str(repo).upper() + f"/{UNIT}")
    assert code == 0 and "carried_sections" not in status and status["remaining_sections"] == [SECOND]
    typed = Path(str(checkout(repo, "clone")).upper())
    capture(runtime, typed, SECTION, check(SOURCES[SECTION]), "--before")


def test_a_section_blocked_here_waits_for_the_user(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    here = checkout(repo, "clone")
    (here / SOURCES[SECTION]).unlink()
    capture(runtime, here, SECTION, check(SOURCES[SECTION]), ok=False)
    call(runtime, here, "implement-progress", "--section", SECTION, "--stage", "blocked", "--reason",
         "Its check needs a service only the first machine runs", "--receipt",
         str(here / RECORDS / "verification" / f"{SECTION}.json"))
    status = call(runtime, here, "status")
    assert list(status["unproven_sections"]) == [SECTION] and "carried_sections" not in status
    assert SECOND in status["blocked_sections"] and status["next_action"].startswith(f"stop: {SECTION} is unproven")


def test_a_section_blocked_elsewhere_waits_for_the_user_here(tmp_path):
    """Setup leaves its pair as it is and returns the stop, as it does where the section was blocked."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    call(runtime, repo, "implement-progress", "--section", SECTION, "--stage", "blocked", "--reason",
         "Its check needs a service only the first machine runs", "--receipt", str(repo / RECORDS / "verification" / f"{SECTION}.json"))
    commit(repo, "blocked")
    here = checkout(repo, "clone")
    assert set_up(runtime, here)["next_action"].startswith(f"stop: {SECTION} is unproven")
    assert not git(here, "status", "--porcelain", "--", f"{RECORDS}/verification")


def test_waived_sections_are_proven_as_they_were(tmp_path):
    """Nothing fails first for docs or evidence by hand, and the check of a refactor passes before it too."""
    runtime = forge()
    repo = started(runtime, tmp_path)
    write(repo, SECTION)
    confirm(runtime, repo, SECTION)
    capture(runtime, repo, SECOND, check("source.py"))
    write(repo, SECOND)
    capture(runtime, repo, SECOND, check("source.py"))
    submit(runtime, repo, SECOND, "--red-waiver", "refactor", "Only moves code")
    commit(repo, "build")
    here = checkout(repo, "clone")
    entry = to_prove(runtime, here, SECTION)
    assert "verify_before" not in entry["commands"]
    assert "--red-waiver manual 'Only a reader can tell'" in entry["next_action"]
    confirm(runtime, here, SECTION)
    capture(runtime, here, SECOND, check("source.py"))
    entry = call(runtime, here, "next-section")
    assert entry["next_section"] == SECOND and "with --before" in entry["next_action"], "it ran on the finished source"
    refused = capture(runtime, here, SECOND, check(SOURCES[SECOND]), "--before", ok=False)
    assert f"does not pass without {SECOND}'s change" in refused["error"]
    (here / SOURCES[SECOND]).write_text("# polished here\n")
    result = follow(runtime, entry["commands"]["verify_before"])
    assert (result["outcome"], result["before"]["commit"]) == ("passed", git(repo, "rev-parse", "HEAD^")), "not the last edit alone"
    capture(runtime, here, SECOND, check("source.py"))
    submit(runtime, here, SECOND, "--red-waiver", "refactor", "Only moves code")
    assert call(runtime, here, "status")["remaining_sections"] == []


def test_a_check_leads_into_this_checkout(tmp_path):
    """A program of the first checkout, such as in its `.venv`, never proves a section here."""
    runtime = forge()
    repo = started(runtime, tmp_path)
    argv = [*check(SOURCES[SECTION]), str(repo / SOURCES[SECTION])]
    capture(runtime, repo, SECTION, argv, ok=False)
    write(repo, SECTION)
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION)
    build(runtime, repo, SECOND)
    commit(repo, "build")
    here = checkout(repo, "clone")
    shown = call(runtime, here, "next-section")["commands"]["verify_section"]
    assert shown[shown.index("--") + 1:] == [*check(SOURCES[SECTION]), str(here / SOURCES[SECTION])]


def test_parallel_work_starts_after_carried_sections(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    here = checkout(repo, "clone")
    plan = call(runtime, here, "parallel-plan")
    assert plan["layers"] == [[SECOND]] and list(plan["carried_sections"]) == [SECTION]


def test_the_stop_gate_holds_only_work_done_here(tmp_path, capsys, monkeypatch):
    """A section another checkout recorded may wait for a later session; one whose proof began may not."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    finish(runtime, repo, SECTION, SECOND)
    commit(repo, "finish")
    here = checkout(repo, "clone")

    def stop() -> dict | None:
        return run_hook(runtime, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, here / UNIT)[1]

    assert stop() is None
    capture(runtime, here, SECOND, check(SOURCES[SECOND]), "--before")
    answer = stop()
    assert answer is not None and f"unrecorded sections: {SECOND}" in answer["reason"], answer


def test_a_unit_in_a_package_goes_on_in_that_package(tmp_path):
    """The target is not the root of the repository, and the plan lies beside it."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    (repo / "apps/web").mkdir(parents=True)
    (repo / "apps/web/package.json").write_text("{}\n")
    commit(repo, "package")
    call(runtime, repo, "implement-setup", "--target-dir", str(repo / "apps/web"), "--flight", "off")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo / "apps/web", SECTION)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "worktree")
    entry = call(runtime, here, "next-section")
    assert entry["next_section"] == SECOND and targets(entry) == {str(here / "apps/web")}
    assert entry["carried_sections"] == {SECTION: str(repo / UNIT)}


def test_a_target_outside_the_checkout_of_its_plan_stays(tmp_path):
    """Plans in a repository of their own: their clone works on the same code, so its records count there."""
    runtime = forge()
    repo, app = unit_repo(tmp_path, SECTION, SECOND), new_repository(tmp_path / "app")
    call(runtime, repo, "implement-setup", "--target-dir", str(app), "--flight", "off")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(app, SECTION)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    entry = call(runtime, here, "next-section")
    assert entry["next_section"] == SECOND and targets(entry) == {str(app)}
    assert "carried_sections" not in entry and "warnings" not in entry


def test_a_setup_in_a_clone_leaves_the_records_made_here_alone(tmp_path):
    """Both work on the same code, so the setup that came back from there tells nothing of where these were made."""
    runtime = forge()
    repo, app = unit_repo(tmp_path, SECTION, SECOND, section_1="\n" + declared_pair()), new_repository(tmp_path / "app")
    (app / "callers.py").write_text("import source\nassert source.value\n")
    commit(app, "callers")
    call(runtime, repo, "implement-setup", "--target-dir", str(app), "--flight", "off")
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "baseline")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(app, SECTION)
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "candidate")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    call(runtime, here, "implement-setup", "--target-dir", str(app), "--flight", "off")
    commit(here, "set up")
    git(repo, "pull", "-q", str(here), "HEAD")
    assert ledger(runtime, repo / "project")[1]["REQ-001"]["sections"][0]["state"] == "verified"
    assert runtime.compatibility.status(repo / UNIT, app, SECTION)["stage"] == "complete"
    status = call(runtime, repo, "status")
    assert status["remaining_sections"] == [SECOND] and "carried_sections" not in status


def test_the_ledger_leads_on_with_a_unit_set_up_here(tmp_path):
    """Its records from the first checkout stay readable once a setup names this one."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    here = checkout(repo, "worktree")
    for _ in range(2):
        payload, rows = ledger(runtime, here / "project")
        assert payload["next_action"] == f"continue unit {AUTH} (building) as its status directs"
        assert [entry["state"] for entry in rows["REQ-001"]["sections"]] == ["verified", "in-progress"]
        set_up(runtime, here)
    (here / SOURCES[SECTION]).write_text("changed = True\n")
    assert ledger(runtime, here / "project")[1]["REQ-001"]["sections"][0]["stale_files"] == [SOURCES[SECTION]]


def test_a_begun_section_starts_over_with_runs_made_here(tmp_path):
    """Its failing run came along, but proves nothing here; whatever it changed already has to be set aside first."""
    runtime = forge()
    repo = started(runtime, tmp_path)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    call(runtime, repo, "implement-progress", "--section", SECTION, "--stage", "red", "--command", "check", "--result", "1 failed")
    commit(repo, "a failing check")
    here = checkout(repo, "worktree")
    action = call(runtime, here, "status")["next_action"]
    assert action.startswith(f"implement {SECTION}: capture its check failing first") and "do not count here" in action
    assert call(runtime, repo, "status")["next_action"] == f"implement {SECTION} until the recorded regression passes"
    refused = capture(runtime, here, SECTION, check("source.py"), "--before", ok=False)
    assert "changed nothing yet" in refused["error"]
    refused = capture(runtime, here, SECTION, check("source.py"), "--before", "HEAD", ok=False)
    assert "holds other source than here" in refused["error"]
    write(here, SECTION)
    assert capture(runtime, here, SECTION, check("source.py"), "--before")["outcome"] == "passed", "as for a refactor"
    capture(runtime, here, SECTION, check(SOURCES[SECTION]), "--before")
    assert call(runtime, here, "status")["next_action"] == f"implement {SECTION} until its captured red check passes"
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    submit(runtime, here, SECTION)


def test_outside_git_a_section_is_proven_by_hand(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    here = tmp_path / "copy"
    shutil.copytree(repo, here, ignore=shutil.ignore_patterns(".git"))
    set_up(runtime, here)
    entry = call(runtime, here, "next-section")
    assert "Git, which refuses (" in follow(runtime, entry["commands"]["verify_before"], ok=False)["error"]
    capture(runtime, here, SECTION, [sys.executable, "-c", "raise SystemExit(1)"], ok=False)
    assert "with --before" in call(runtime, here, "status")["next_action"], "a failure on the finished source shows nothing"
    text = (here / SOURCES[SECTION]).read_text()
    (here / SOURCES[SECTION]).unlink()
    capture(runtime, here, SECTION, check(SOURCES[SECTION]), ok=False)
    (here / SOURCES[SECTION]).write_text(text)
    assert "with --before" not in call(runtime, here, "status")["next_action"]
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    submit(runtime, here, SECTION)
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECOND]


def test_a_plan_finished_elsewhere_says_that_nothing_is_left(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    finish(runtime, repo, SECTION, SECOND)
    commit(repo, "finish")
    here = checkout(repo, "clone")
    status = call(runtime, here, "status")
    assert status["next_action"].startswith(f"this plan was finished in {repo / UNIT}, so nothing is left to do; ")
    assert "warnings" not in status, "nothing is to be installed for that"
    set_up(runtime, here)
    assert unit_state(runtime, here) == "done", "a setup alone changes nothing"
    prove(runtime, here, SECTION)
    assert unit_state(runtime, here) == "finishing" and "was finished in" not in call(runtime, here, "status")["next_action"]


def test_a_debug_run_spends_the_allowance_that_came_along(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path)
    capture(runtime, repo, SECTION, check("source.py"), "--allowance-seconds", "600")
    commit(repo, "spend")
    here = checkout(repo, "worktree")
    result = call(runtime, here, "debug-record", "--symptom", "It fails", "--", sys.executable, "-c", "raise SystemExit(3)")
    assert result["entry"]["run"]["target"] == str(here) and result["allowance"]["limit_seconds"] == 600


def test_a_target_outside_the_plan_goes_on_before_anything_is_recorded(tmp_path):
    runtime = forge()
    repo, app = unit_repo(tmp_path, SECTION, SECOND), new_repository(tmp_path / "app")
    call(runtime, repo, "implement-setup", "--target-dir", str(app), "--flight", "off")
    capture(runtime, repo, SECTION, check("source.py"), "--allowance-seconds", "600")
    commit(repo, "set up")
    here = checkout(repo, "clone")
    entry = call(runtime, here, "next-section")
    assert targets(entry) == {str(app)}
    assert capture(runtime, here, SECTION, check("source.py"))["allowance"]["limit_seconds"] == 600
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    call(runtime, repo, "implement-progress", "--section", SECTION, "--stage", "red", "--command", "check", "--result", "1 failed")
    commit(repo, "a failing check")
    assert "do not count here" in call(runtime, checkout(repo, "worktree"), "status")["next_action"]


def test_a_unit_carried_past_a_removed_worktree_goes_on(tmp_path):
    """As once a session's worktree was removed after its half-built unit was merged."""
    runtime = forge()
    repo, _ = project_repo(tmp_path)
    git(repo, "worktree", "add", "-q", "--detach", ".claude/worktrees/first")
    first = repo / ".claude/worktrees/first"
    unit = plan_auth(first, first / "project", SECOND)
    second = unit / "sections" / f"{SECOND}.md"
    second.write_text(second.read_text().replace("src/auth.py", SOURCES[SECOND]))
    declare_test_command(unit, *check(SOURCES[SECTION], SOURCES[SECOND]))
    set_up(runtime, first)
    build(runtime, first, SECTION)
    commit(first, "build")
    git(repo, "merge", "-q", "--no-edit", git(first, "rev-parse", "HEAD"))
    git(repo, "worktree", "remove", "--force", str(first))
    status = call(runtime, repo, "status")
    assert (status["next_section"], status["carried_sections"]) == (SECOND, {SECTION: str(first / UNIT)})
    assert targets(call(runtime, repo, "next-section")) == {str(repo)}
    build(runtime, repo, SECOND)
    commit(repo, "build the second")
    prove(runtime, repo, SECTION)
    assert call(runtime, repo, "status")["remaining_sections"] == []


def test_a_plan_that_left_its_package_before_any_record_names_no_target(tmp_path):
    """The first checkout is gone, and both the root and the package may be the target."""
    runtime = forge()
    repo, _ = project_repo(tmp_path)
    git(repo, "worktree", "add", "-q", "--detach", str(tmp_path / "first"))
    first = tmp_path / "first/apps/web"
    first.mkdir(parents=True)
    (tmp_path / "first/project").rename(first / "project")
    unit = plan_auth(tmp_path / "first", first / "project")
    code, result = run(runtime, "implement-setup", "--sections-dir", str(unit / "sections"), "--target-dir", str(first), "--flight", "off")
    assert code == 0, result
    (first / "package.json").write_text("{}\n")
    commit(tmp_path / "first", "set up")
    git(tmp_path / "first", "mv", "apps/web/project", "project")
    commit(tmp_path / "first", "move the plan to the root")
    git(repo, "merge", "-q", "--no-edit", git(tmp_path / "first", "rev-parse", "HEAD"))
    git(repo, "worktree", "remove", "--force", str(tmp_path / "first"))
    assert "nothing sure tells" in call(runtime, repo, "next-section", ok=False)["error"]


def test_a_project_whose_first_commit_holds_the_plan_goes_on(tmp_path):
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    settings = {key: git(repo, "config", key) for key in ("user.email", "user.name", "commit.gpgsign", "core.autocrlf", "core.longpaths")}
    (repo / ".git").rename(tmp_path / "the history before")
    git(repo, "init", "-q")
    for setting in settings.items():
        git(repo, "config", *setting)
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "first commit")
    here = checkout(repo, "clone")
    build(runtime, here, SECOND)
    prove(runtime, here, SECTION)


def test_a_run_for_the_first_checkout_proves_nothing_here(tmp_path):
    """Up to 0.10.0, status returned such runs: saved with the plan here, for the target there."""
    runtime = forge()
    repo = started(runtime, tmp_path, sections=(SECTION,))
    here = checkout(repo, "worktree")
    capture(runtime, here, SECTION, check(SOURCES[SECTION]), "--target-dir", str(repo), ok=False)
    assert call(runtime, here, "status")["next_action"].startswith(f"implement {SECTION}: capture its check failing first")
    write(here, SECTION)
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    refused = submit(runtime, here, SECTION, ok=False)
    assert refused["error_code"] == "missing-red-run" and f"it ran in {repo}" in refused["error"]
    (here / SOURCES[SECTION]).unlink()
    build(runtime, here, SECTION)
    finish(runtime, here, SECTION)
    commit(here, "finish")
    statement = json.loads(Path(call(runtime, here, "attest-build")["statement_path"]).read_text())
    assert len(statement["predicate"]["sections"][SECTION]["red"]) == 1, "the other tree's run is no evidence"


def test_a_plan_set_up_here_for_the_first_checkout_says_how_to_go_on(tmp_path):
    """Up to 0.10.0, a setup in the next checkout kept the target of the first and anchored pairs there."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND, section_2="\n" + declared_pair())
    (repo / "callers.py").write_text("import source\nassert source.value\n")
    commit(repo, "callers")
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "worktree")
    call(runtime, here, "implement-setup", "--target-dir", str(repo), "--flight", "off")
    capture(runtime, here, SECOND, PRESERVED, "--stage", "baseline", "--allowance-seconds", "600")
    entry = call(runtime, here, "next-section")
    assert targets(entry) == {str(repo)} and "carried_sections" not in entry
    warning, = call(runtime, here, "status")["warnings"]
    assert entry["warnings"] == [warning] and "another checkout that holds the plan too" in warning
    entry = follow(runtime, shlex.split(warning.partition(", run ")[2]))
    assert targets(entry) == {str(here)} and "another checkout that holds" not in json.dumps(entry["warnings"])
    assert (entry["next_section"], entry["carried_sections"]) == (SECOND, {SECTION: str(repo / UNIT)})
    assert entry["compatibility"]["stage"] == "baseline", "the one captured there does not count"
    path = here / RECORDS / "zagrosi_implement_state.json"
    saved = json.loads(path.read_text())
    saved["completed_sections"][SECTION]["verification_result"]["snapshot"]["planning_dir"] = str(here / UNIT)
    path.write_text(json.dumps(saved))
    assert call(runtime, here, "status")["carried_sections"] == {SECTION: str(repo)}, "saved here, but it ran there"
    assert capture(runtime, here, SECOND, PRESERVED, "--stage", "baseline")["allowance"]["limit_seconds"] == 600


def test_a_setup_for_another_target_takes_nothing_over(tmp_path):
    """Both packages hold the same names, so only the place tells them apart."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    for name in ("web", "api"):
        (repo / "apps" / name / "src").mkdir(parents=True)
        (repo / "apps" / name / SOURCES[SECTION]).write_text("start = 1\n")
    commit(repo, "packages")
    call(runtime, repo, "implement-setup", "--target-dir", str(repo / "apps/web"), "--flight", "off")
    capture(runtime, repo, SECTION, check("src/new.py"), ok=False)
    (repo / "apps/web/src/new.py").write_text("new = 1\n")
    capture(runtime, repo, SECTION, check("src/new.py"))
    submit(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    entry = call(runtime, here, "implement-setup", "--target-dir", str(here / "apps/api"), "--flight", "off")
    assert entry["next_section"] == SECTION and "carried_sections" not in entry
    entry = call(runtime, here, "implement-setup", "--target-dir", str(here / "apps/web"), "--flight", "off")
    assert (entry["next_section"], list(entry["carried_sections"])) == (SECOND, [SECTION])


def test_plan_and_code_that_were_both_cloned_go_on(tmp_path):
    """Each has a repository of its own, so only a setup tells where the code is now, and its files that it is the same."""
    runtime = forge()
    repo, app = unit_repo(tmp_path, SECTION, SECOND), new_repository(tmp_path / "app")
    call(runtime, repo, "implement-setup", "--target-dir", str(app), "--flight", "off")
    argv = check(str(app / SOURCES[SECTION]))
    capture(runtime, repo, SECTION, argv, ok=False)
    write(app, SECTION)
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION)
    commit(repo, "build")
    commit(app, "build")
    here, code = checkout(repo, "clone"), tmp_path / "code"
    git(app, "clone", "-q", str(app), str(code))
    there = checkout(repo, "worktree")
    entry = call(runtime, there, "implement-setup", "--target-dir", str(new_repository(tmp_path / "other")), "--flight", "off")
    assert "carried_sections" not in entry, "it holds none of the files"
    git(repo, "worktree", "remove", "--force", str(there))
    for gone in (repo, app):
        gone.rename(tmp_path / f"{gone.name}-gone")
    assert "--target-dir '<target>'" in call(runtime, here, "status")["next_action"]
    entry = call(runtime, here, "implement-setup", "--target-dir", str(code), "--flight", "off")
    assert (entry["next_section"], entry["carried_sections"]) == (SECOND, {SECTION: str(repo / UNIT)})
    assert targets(call(runtime, here, "next-section")) == {str(code)}
    listed = run(runtime, "project-reverify", "--planning-dir", str(here / "project"), "--unit", AUTH, "--section", SECTION)[1]
    assert [run["checks"] for run in listed["runs"]] == [[check(str(code / SOURCES[SECTION]))]]
    build(runtime, here, SECOND, code)
    entry = call(runtime, here, "next-section")
    assert entry["commands"]["verify_section"][-1] == str(code / SOURCES[SECTION])
    follow(runtime, entry["commands"]["verify_before"])


@pytest.mark.parametrize("how", ["moved", "removed"])
@pytest.mark.parametrize("squashed", [True, False])
def test_a_file_that_a_later_section_moved_or_removed_is_not_missed(tmp_path, how, squashed):
    """Also where no commit holds it."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    start = git(repo, "rev-parse", "HEAD")
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "build the first")
    argv = [sys.executable, "-c", f"import os, sys; sys.exit(os.path.exists('{SOURCES[SECTION]}'))"]
    capture(runtime, repo, SECOND, argv, ok=False)
    if how == "moved":
        (repo / "lib").mkdir()
        (repo / SOURCES[SECTION]).rename(repo / "lib/auth.py")
    else:
        (repo / SOURCES[SECTION]).unlink()
    capture(runtime, repo, SECOND, argv)
    submit(runtime, repo, SECOND, "--file", "lib/auth.py" if how == "moved" else SOURCES[SECTION])
    if squashed:
        git(repo, "reset", "-q", "--soft", start)
    commit(repo, "build the second")
    assert list(call(runtime, checkout(repo, "clone"), "status")["carried_sections"]) == [SECTION, SECOND]


@pytest.mark.parametrize("committed", [True, False])
@pytest.mark.parametrize("how", ["moved", "removed"])
def test_a_file_that_came_along_may_be_moved_or_removed_here(tmp_path, how, committed):
    """The carried section added it. The next one goes on although nothing of that is left but the history."""
    runtime = forge()
    repo = shared_repo(tmp_path, SOURCES[SECOND])
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    commit(repo, "the first adds a file")
    here = checkout(repo, "clone")
    set_up(runtime, here)
    gone = [sys.executable, "-c", f"import os, sys; sys.exit(os.path.exists({SOURCES[SECTION]!r}))"]
    capture(runtime, here, SECOND, gone, ok=False)
    git(here, *(("mv", SOURCES[SECTION], SOURCES[SECOND]) if how == "moved" else ("rm", "-q", SOURCES[SECTION])))
    if committed:
        commit(here, "the second, not recorded yet")
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECTION]
    capture(runtime, here, SECOND, gone)
    submit(runtime, here, SECOND, "--file", SOURCES[SECTION])
    assert call(runtime, here, "status")["remaining_sections"] == [SECTION]


def test_a_section_with_a_journey_is_proven_here(tmp_path):
    """Its journey runs again here, before the check that the record takes."""
    runtime = forge()
    argv = [sys.executable, "-c", "import sys; print(sys.argv[1])", "test_session"]
    journey = {"id": "session", "requirement": "REQ-001", "actor": "member", "starting_state": "A signed-out member",
               "action": "Sign in", "expected": "The member is signed in", "check": "test_session", "argv": argv}
    repo = unit_repo(tmp_path, SECTION, SECOND,
                     section_1=f"\n## Acceptance journeys\n\n```json\n{json.dumps([journey])}\n```\n")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    capture(runtime, repo, SECTION, argv, "--journey", "session")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    build(runtime, repo, SECOND)
    commit(repo, "build")
    here = checkout(repo, "clone")
    follow(runtime, to_prove(runtime, here, SECTION)["commands"]["verify_before"])
    assert ": capture each acceptance journey, capture its check passing," in call(runtime, here, "status")["next_action"]
    capture(runtime, here, SECTION, argv, "--journey", "session")
    status = call(runtime, here, "status")
    assert list(status["carried_sections"]) == [SECTION, SECOND] and "capture its check passing" in status["next_action"]
    assert [row["state"] for row in ledger(runtime, here / "project")[1]["REQ-001"]["sections"]] == ["verified", "verified"]
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    submit(runtime, here, SECTION)
    capture(runtime, repo, SECTION, argv, "--journey", "session")
    commit(repo, "run it again")
    status = call(runtime, checkout(repo, "worktree"), "status")
    assert "carried_sections" not in status, "nor does the record hold where it was made"


def test_a_bug_found_in_the_first_checkout_is_fixed_here(tmp_path):
    """Its case goes on, but a fix still needs its check failing here first."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    argv = [sys.executable, "-c", "import sys; sys.exit('fixed' not in open('source.py').read())"]
    call(runtime, repo, "debug-record", "--symptom", "It fails", "--", *argv)
    call(runtime, repo, "debug-record", "--hypothesis", "The word is missing", "--falsifier", "It is there")
    call(runtime, repo, "debug-record", "--evidence", "It is", "--about", "H1", "--verdict", "supports", "--", *argv)
    call(runtime, repo, "debug-record", "--cause", "The word is missing", "--cites", "E1")
    commit(repo, "an open case")
    here = checkout(repo, "worktree")
    assert call(runtime, here, "status")["debug"]["symptom"]["run"]["elsewhere"] and "elsewhere" not in json.dumps(
        call(runtime, repo, "status")["debug"])
    fix = ("--fix", "Add the word", "--req", "REQ-001", "--", *argv)
    assert "Capture the check failing first" in call(runtime, here, "debug-record", *fix, ok=False)["error"]
    call(runtime, here, "debug-record", "--evidence", "It fails here too", "--", *argv)
    (here / "source.py").write_text("value = 1  # fixed\n")
    assert call(runtime, here, "debug-record", *fix)["entry"]["outcome"] == "passed"
    wider = [sys.executable, "-c", "import sys; sys.exit('wide' not in open('source.py').read())"]
    call(runtime, here, "debug-record", "--fix", "It broke a wider check", "--failed")
    call(runtime, here, "debug-record", "--evidence", "A wider check fails", "--", *wider)
    commit(here, "one word")
    there = checkout(here, "clone")
    set_up(runtime, there)
    (there / "source.py").write_text("value = 1  # fixed, wide\n")
    call(runtime, there, "debug-record", "--evidence", "The reproduction passes", "--", *argv)
    commit(there, "both words")
    git(here, "pull", "-q", str(there), "HEAD")
    late = ("--fix", "Add both words", "--req", "REQ-001", "--", *wider)
    assert "Capture the reproduction after the fix" in call(runtime, here, "debug-record", *late, ok=False)["error"]


def test_evidence_that_names_no_folder_is_carried_past_a_setup(tmp_path):
    """Up to 0.9.17, evidence given by hand named only the target it was recorded for."""
    runtime = forge()
    repo = started(runtime, tmp_path)
    write(repo, SECTION)
    confirm(runtime, repo, SECTION)
    path = repo / RECORDS / "zagrosi_implement_state.json"
    saved = json.loads(path.read_text())
    del saved["completed_sections"][SECTION]["verification_result"]["planning_dir"]
    path.write_text(json.dumps(saved))
    commit(repo, "build")
    here = checkout(repo, "clone")
    for _ in range(2):
        assert call(runtime, here, "status")["carried_sections"] == {SECTION: str(repo / UNIT)}
        set_up(runtime, here)


def test_a_record_whose_postflight_failed_elsewhere_needs_runs_made_here(tmp_path):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    path = repo / RECORDS / "zagrosi_implement_state.json"
    saved = json.loads(path.read_text())
    record = saved["completed_sections"].pop(SECOND)
    saved["pending_sections"] = {SECOND: {**record, "failed_postflight": {"success": False, "blocking_gates": ["lint-plan"]}}}
    path.write_text(json.dumps(saved))
    commit(repo, "the second waits")
    assert "do not count here" not in call(runtime, repo, "status")["next_action"]
    assert "do not count here" in call(runtime, checkout(repo, "clone"), "status")["next_action"]


def test_a_plan_that_left_its_package_keeps_its_target(tmp_path):
    """Nothing tells from the plan's new place, but the target never left this checkout."""
    runtime = forge()
    repo, _ = project_repo(tmp_path)
    (repo / "apps/web").mkdir(parents=True)
    (repo / "project").rename(repo / "apps/web/project")
    unit = plan_auth(repo, repo / "apps/web/project")
    code, result = run(runtime, "implement-setup", "--sections-dir", str(unit / "sections"), "--target-dir",
                       str(repo / "apps/web"), "--flight", "off")
    assert code == 0, result
    (repo / "apps/web/project").rename(repo / "project")
    assert targets(call(runtime, repo, "next-section")) == {str(repo / "apps/web")}


def test_a_clone_without_the_sealed_tests_says_how_to_get_them(tmp_path):
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    staged = tmp_path / "staged/tests/sealed"
    staged.mkdir(parents=True)
    (staged / "test_acceptance.py").write_text(
        "import unittest\n\n\nclass Acceptance(unittest.TestCase):\n"
        "    def test_edges(self):  # nicodeen-req: REQ-001\n        self.assertTrue(True)\n")
    code, sealed = run(runtime, "sealed-tests", "seal", "--planning-dir", str(repo / UNIT), "--target-dir", str(repo),
                       "--from", str(tmp_path / "staged"), "--author", "codex:test-model", "--", sys.executable, "-m",
                       "unittest", "discover", "-s", "tests/sealed")
    assert code == 0, sealed
    set_up(runtime, repo)
    commit(repo, "seal")
    here = checkout(repo, "clone")
    hint = re.search(r"git fetch origin refs/\S+:refs/\S+?(?=,)", json.dumps(call(runtime, here, "status")))
    assert hint is not None
    git(here, *shlex.split(hint[0])[1:])
    assert call(runtime, here, "status")["next_section"] == SECTION
