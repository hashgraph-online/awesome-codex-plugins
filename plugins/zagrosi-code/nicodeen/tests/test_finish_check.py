"""The finish check runs the project's own command when an agent stops after changing files, and hands a failure back."""

import io
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import git, write

PYTHON = f'"{sys.executable}"' if os.name == "nt" else sys.executable
CHECK = f"{PYTHON} -B check.py"
# Notes each run beside the project, does what src/do.py says, then passes when src/a.txt says so.
SCRIPT_TEXT = """import pathlib, sys
with pathlib.Path("..", "runs").open("a") as runs: runs.write("x")
said = pathlib.Path("src/a.txt").read_text().strip()
print(f"checked {said}")
if (does := pathlib.Path("src/do.py")).exists(): exec(does.read_text())
sys.exit(said == "bad")
"""
OLD = "2026-01-01T00:00:00Z"
GIT = pytest.mark.parametrize("root", ["git"], indirect=True)
SKIPPED = "import pytest\n\n@pytest.mark.skip\ndef test_a():\n    assert 1 + 1 == 2\n"


@pytest.fixture
def forge():
    return load_runtime(SCRIPT)


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


def summary(count, said=""):
    return {"src/do.py": f"print({said + str(count) + ' passed in 0.01s'!r})\n"}


@pytest.fixture(params=["git", "no git"])
def root(request, tmp_path, monkeypatch):
    for name in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
        monkeypatch.delenv(name, raising=False)
    root = (tmp_path / "app").resolve()
    write(root, {"src/a.txt": "good\n", "check.py": SCRIPT_TEXT, "tests/test_a.py": "def test_a():\n    assert 1 + 1 == 2\n"})
    if request.param == "git":
        git(root, "init", "-q")
        with monkeypatch.context() as patch:
            patch.setenv("GIT_COMMITTER_DATE", OLD)
            commit(root, "first")
    return root


@pytest.fixture
def fire(forge, root, monkeypatch, capsys):
    """What an installed hook prints for an event of the session."""
    def run(hook, event, *words):
        capsys.readouterr()
        payload = {"session_id": "s1", "cwd": str(root), **event}
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode())))
        assert forge.entrypoint.main(["hooks", "run", hook, "--host", "claude", "--target-dir", str(root), *words]) == 0
        return capsys.readouterr().out
    return run


@pytest.fixture
def stop(forge, root, fire):
    """What the check answers when the session stops, from the state install leaves."""
    def run(command=CHECK, *, again=False, session="s1", **event):
        commands = [command] if isinstance(command, str) else command
        out = fire("check", {"hook_event_name": "Stop", "session_id": session, "stop_hook_active": again, **event},
                   *(word for command in commands for word in ("--check", command)))
        return json.loads(out) if out else None
    forge.finish_check.start(root, (CHECK,))
    return run


@pytest.fixture
def prompt(fire):
    """A prompt, by the number its host gives the turn it belongs to."""
    def run(number, **event):
        assert fire("check-start", {"hook_event_name": "UserPromptSubmit", "prompt": "go on", "prompt_id": number, **event}) == ""
    return run


def runs(root):
    path = root.parent / "runs"
    return len(path.read_text()) if path.exists() else 0


def kinds(forge, root):
    return [state["kind"] for state in forge.undo_save.read_states(forge.undo_store.find_store(root))["states"]]


def test_the_check_runs_only_after_a_change_to_more_than_docs(root, stop):
    assert stop() is None and runs(root) == 0
    write(root, {"README.md": "new words\n", "docs/guide.rst": "x", ".nicodeen/handover/.gitignore": "*\n"})
    assert stop() is None and runs(root) == 0
    write(root, {"src/a.txt": "fine\n"})
    assert stop() is None and stop() is None and runs(root) == 1
    assert stop(stop_hook_active=True, hook_event_name="SubagentStop") is None


@pytest.mark.parametrize("folder", [".nicodeen", "packages/pay/.nicodeen"])
def test_nicodeens_own_files_are_no_change(root, stop, prompt, forge, folder):
    """Such as a handover note: it neither starts the check nor makes the last pass stale."""
    write(root, {"src/a.txt": "fine\n"})
    assert stop() is None and runs(root) == 1
    prompt("one")
    write(root, {f"{folder}/handover/.gitignore": "*.tmp\n", f"{folder}/handover/main.json": "{}", f"{folder}/guardrails.json": "{}"})
    assert stop() is None and runs(root) == 1 and forge.finish_check.proof(root)


@pytest.mark.parametrize("files", [{}, {"dev.log": "GET /\n"}, {"app.tsbuildinfo": "{}"}])
def test_only_what_this_turn_changed_is_checked(root, stop, prompt, files):
    """Not the user's own edits before the prompt, nor what a server logs or Git ignores."""
    write(root, {".gitignore": "*.tsbuildinfo\n", "src/a.txt": "bad\n"})
    prompt("one")
    write(root, files)
    assert stop() is None and runs(root) == 0
    write(root, {"src/b.txt": "more\n"})
    assert stop()["decision"] == "block"


@pytest.mark.parametrize("number, waited, checked", [("one", False, True), ("two", True, True), ("two", False, False)],
                         ids=["a message while it runs", "a background agent's report", "a question after Esc"])
def test_what_belongs_to_the_turn_that_runs(root, stop, prompt, number, waited, checked):
    prompt("one")
    write(root, {"src/a.txt": "bad\n"})
    if waited:
        assert stop(background_tasks=[{"type": "subagent", "status": "running"}]) is None
    prompt(number)
    assert (stop() is not None) is checked and runs(root) == checked


def test_a_message_after_the_answer_belongs_to_a_turn_that_another_hook_keeps_running(root, stop, prompt):
    prompt("one")
    write(root, {"src/a.txt": "fine\n"})
    assert stop() is None and runs(root) == 1
    write(root, {"src/a.txt": "bad\n"})
    prompt("one")
    assert stop()["decision"] == "block"


def test_work_cut_short_is_compared_with_the_files_before_it(root, stop, prompt):
    prompt("one")
    write(root, {"tests/test_a.py": SKIPPED})
    prompt("two")
    assert stop() is None and runs(root) == 0
    prompt("three")
    write(root, {"src/b.txt": "more\n"})
    assert "tests/test_a.py:3 (test-skip)" in stop()["reason"]


def test_a_failure_that_comes_back_as_a_prompt_is_not_forgotten(root, stop, prompt):
    """As Codex hands it back. It calls its turns `turn_id`."""
    prompt(None, turn_id="one")
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block"
    prompt(None, turn_id="two")
    assert stop(again=True) == {"systemMessage": f"nicodeen: `{CHECK}` fails (exit 1)."}
    prompt(None, turn_id="three")
    assert stop() is None and runs(root) == 1


@GIT
@pytest.mark.parametrize("files, made, checked", [({"notes.md": "words\n", ".nicodeen/handover/side.json": "{}"}, False, False), ({"src/a.txt": "bad\n"}, False, True),
                                                  ({"src/a.txt": "bad\n"}, True, True)])
@pytest.mark.parametrize("meanwhile", ["nothing", "a message", "a background agent"])
def test_a_worktree_the_turn_made_is_compared_with_its_commit(root, stop, prompt, tmp_path, files, made, checked, meanwhile):
    prompt("one")
    git(root, "worktree", "add", "-q", str(tmp_path / "tree"), "-b", "side")
    write(tmp_path / "tree", files)
    if made:
        commit(tmp_path / "tree", "made in this turn")
    cwd = str(tmp_path / "tree")
    if meanwhile == "a message":
        prompt("one", cwd=cwd)
    elif meanwhile == "a background agent":
        assert stop(cwd=cwd, background_tasks=[{"type": "subagent"}]) is None
        prompt("two", cwd=cwd)
    assert (stop(cwd=cwd) is not None) is checked and runs(root) == checked


@GIT
def test_without_a_note_or_a_commit_everything_counts_as_changed(root, fire):
    git(root, "checkout", "-q", "--orphan", "new")
    assert fire("check-start", {"hook_event_name": "SessionStart"}) == ""  # No prompt, so nothing to note.
    assert fire("check", {"hook_event_name": "Stop"}, "--check", CHECK) == "" and runs(root) == 1


def test_a_check_runs_once_git_dropped_the_noted_files(root, stop, prompt, forge):
    write(root, {"src/b.txt": "in no commit\n"})
    prompt("one")
    for path in (forge.undo_store.find_store(root).folder / "objects").glob("??/*"):  # As its housekeeping does after a day.
        path.chmod(0o666)
        path.unlink()
    write(root, {"src/a.txt": "fine\n", "tests/test_a.py": SKIPPED})
    assert stop() is None and runs(root) == 1  # What the tests held before can't be told any more.
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block"


def test_undos_housekeeping_leaves_what_the_next_answer_needs(root, stop, prompt, forge):
    write(root, {**summary(5), ".gitignore": ".env\n", ".env": "A=1\n"})  # A saved state holds the ignored file too.
    assert stop() is None
    write(root, {"src/a.txt": "bad\n"})
    assert stop() and stop(again=True)["systemMessage"]
    write(root, {"src/b.txt": "the user's own\n"})
    prompt("one")
    forge.undo_store.find_store(root).git("prune")
    write(root, {**summary(3), "src/a.txt": "fine\n", "tests/test_a.py": SKIPPED})
    told = stop()["reason"]
    assert "(test-skip)" in told and "ran 3 tests; when it last passed it ran 5" in told


@GIT
def test_a_check_for_one_package_runs_there(root, fire, forge):
    pay = root / "packages/pay"
    write(root, {"packages/pay/check.py": SCRIPT_TEXT, "packages/pay/src/a.txt": "good\n", "packages/shop/cart.js": "1\n"})
    forge.finish_check.start(pay, (CHECK,))
    write(pay, {"src/a.txt": "fine\n"})
    assert fire("check", {"hook_event_name": "Stop"}, "--target-dir", str(pay), "--check", CHECK) == "" and runs(pay) == 1
    records = {forge.finish_check._project(root / folder).record for folder in ("", "packages/pay", "packages/shop")}
    assert len(records) == 3 and all(forge.undo_store.open_store(root / folder).key in str(records) for folder in ("", "packages/pay"))
    write(root, {"packages/shop/cart.js": "2\n"})  # One package can break another.
    assert fire("check", {"hook_event_name": "Stop"}, "--target-dir", str(pay), "--check", CHECK) == "" and runs(pay) == 2


def test_a_failure_goes_back_to_the_agent_until_it_is_fixed(root, stop, forge):
    write(root, {"src/a.txt": "fine\n"})
    assert stop() is None
    write(root, {"src/a.txt": "bad\n"})
    told = stop()
    assert told["decision"] == "block"
    assert f"`{CHECK}` fails (exit 1), so this isn't finished.\n\nchecked bad\n\nIt passed at 2" in told["reason"]
    assert "not in the test" in told["reason"] and "attempt" not in told["reason"]
    write(root, {"src/a.txt": "better\n"})
    assert stop(again=True) is None and stop() is None
    assert kinds(forge, root) == ["passed", "passed"] and runs(root) == 3


def test_it_says_when_files_changed_before_the_turn_too(root, stop, prompt):
    write(root, {"src/a.txt": "fine\n"})
    assert stop() is None
    write(root, {"src/b.txt": "the user's own\n"})
    prompt("one")
    write(root, {"src/a.txt": "bad\n"})
    assert ("; files also changed between that and this turn, so part of this may not be yours. Changed since this turn began: src/a.txt. "
            "Leave alone what you didn't change yourself.") in stop()["reason"]


def test_a_failure_names_what_changed_and_allows_for_what_is_not_the_agents_to_fix(root, stop, prompt):
    """The user or another session may edit files while the agent answers a question, a test may expect what the user asked to
    change, and one written first fails on purpose."""
    prompt("one")
    write(root, {"src/a.txt": "bad\n", **{f"src/b{number}.txt": "x" for number in range(9)}})
    told = stop()["reason"]
    assert "Changed since this turn began: src/a.txt, src/b0.txt, " in told and "src/b6.txt and 2 more. Leave alone" in told
    assert "unless the test still expects what the user asked to change" in told and "isn't yours or should fail for now" in told
    assert stop(again=True)["systemMessage"]
    prompt("two")
    write(root, {"src/b0.txt": "y"})
    assert "Changed since this turn began: src/b0.txt. Leave" in stop()["reason"]
    assert "Changed since the last check: src/b0.txt. Leave" in stop(session="another")["reason"]


def test_an_agent_that_stops_again_without_a_change_gets_through_and_the_user_hears(root, stop):
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block"
    assert stop(again=True) == {"systemMessage": f"nicodeen: `{CHECK}` fails (exit 1)."}
    assert stop() is None and runs(root) == 1
    write(root, {"src/b.txt": "more\n"})
    assert "It also failed when it last ran, before this change" in stop()["reason"]


def test_another_command_installed_since_a_failure_has_its_own_say(root, stop):
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block"
    assert stop(f"{CHECK} --other", again=True)["decision"] == "block" and runs(root) == 2


def test_after_three_failures_in_one_turn_it_lets_go(root, stop):
    reasons = []
    for number in range(4):
        write(root, {"src/b.txt": f"try {number}\n", "src/a.txt": "bad\n"})
        reasons.append(stop(again=number > 0))
    assert [answer.get("decision") for answer in reasons] == ["block", "block", "block", None]
    assert "attempt 3 of 3" in reasons[2]["reason"] and "attempt" not in reasons[1]["reason"]
    assert reasons[3] == {"systemMessage": f"nicodeen: `{CHECK}` fails (exit 1)."}
    write(root, {"src/b.txt": "a new turn\n"})
    assert stop()["decision"] == "block"


def test_a_pass_that_weakens_the_tests_goes_back_once(root, stop):
    write(root, {"src/a.txt": "new\n", "tests/test_a.py": SKIPPED})
    told = stop()["reason"]
    assert "passes, but this change may weaken what it checks:\n- tests/test_a.py:3 (test-skip) @pytest.mark.skip" in told
    assert "It passed" not in told
    assert told.endswith("Undo that and fix the code instead. If it is right as it is, for example because no check is lost or the user "
                         "asked for it, say why in your answer and stop again.")
    assert stop(again=True)["systemMessage"].endswith("the change may weaken tests: tests/test_a.py:3 (test-skip) @pytest.mark.skip")
    assert stop() is None
    (root / "tests/test_a.py").unlink()
    assert "- tests/test_a.py (test-deleted)" in stop()["reason"]


@pytest.mark.parametrize("name, text, blamed", [
    ("src/app.ts", "/* eslint-disable */\n", True), ("coverage/sorter.js", "/* eslint-disable */\n", False),
    ("src/api.gen.ts", "/* eslint-disable */\n", False), ("vendor/assets/javascripts/kit.js", "/* eslint-disable */\n", False),
    ("src/vendor/cart.ts", "/* eslint-disable */\n", True), ("build/steps.ts", "/* eslint-disable */\n", True),
    ("src/schema.ts", "/* eslint-disable */\n// Code generated by schema-tool. DO NOT EDIT.\n", False)])
def test_what_a_tool_writes_weakens_nothing(root, stop, name, text, blamed):
    write(root, {name: text})
    assert (stop() is not None) is blamed


def test_a_changed_test_script_goes_back(root, stop):
    script = '{{\n  "scripts": {{\n    "test": "{}"\n  }}\n}}\n'
    write(root, {"package.json": script.format("node --test")})
    assert stop() is None
    write(root, {"package.json": script.format("node --test || true")})
    assert "- package.json:3 (test-script)" in stop()["reason"]


@GIT
def test_tests_another_branch_lacks_are_not_blamed_on_the_turn(root, stop, prompt, monkeypatch):
    main = git(root, "branch", "--show-current").strip()
    git(root, "switch", "-qc", "side")
    write(root, {"tests/test_a.py": SKIPPED})
    with monkeypatch.context() as patch:
        patch.setenv("GIT_COMMITTER_DATE", OLD)
        commit(root, "skip it")
    git(root, "switch", "-q", main)
    prompt("one")
    git(root, "switch", "-q", "side")
    assert stop() is None and runs(root) == 1
    git(root, "switch", "-q", main)
    prompt("two")
    git(root, "switch", "-q", "side")
    write(root, {"tests/test_a.py": SKIPPED + "\ndef test_b():\n    assert 2\n"})
    told = stop()["reason"]
    assert "may check less than when this turn began:\n- tests/test_a.py:3 (test-skip)" in told
    assert "HEAD moved from" in told and "Undo that" not in told


@GIT
def test_the_turns_own_commits_change_nothing_about_that(root, stop, prompt):
    prompt("one")
    write(root, {"tests/test_a.py": SKIPPED})
    commit(root, "skip it")
    assert "Undo that" in stop()["reason"]


def test_fewer_tests_than_at_the_last_pass_go_back_once(root, stop):
    write(root, summary(5))
    assert stop() is None
    write(root, summary(3))
    said = f"`{CHECK}` ran 3 tests; when it last passed it ran 5. Name the tests that are gone or skipped, and why."
    assert f"may weaken what it checks:\n- {said}" in stop()["reason"]
    assert stop(again=True)["systemMessage"].endswith(said)
    write(root, {"src/b.txt": "more\n"})
    assert stop() is None


@pytest.mark.parametrize("between, blamed", [({"src/b.txt": "more\n"}, True), ({"tests/test_a.py": "\n"}, False),
                                             ({"pytest.ini": "[pytest]\n"}, False)])
def test_fewer_tests_after_the_users_own_edits(root, stop, prompt, between, blamed):
    write(root, summary(5))
    assert stop() is None
    write(root, between)
    prompt("one")
    write(root, summary(3))
    assert (stop() is not None) is blamed


@pytest.mark.parametrize("option, said", [
    ("--changed", ""), ("", "> vitest related src/a.ts\n"), ('--filter "...[origin/main]"', ""), ("", "> app@1.0.0 test\n> jest --ci -o\n")])
def test_a_command_that_picks_its_tests_may_run_fewer(root, stop, option, said):
    for count in (5, 3):
        write(root, summary(count, said))
        assert stop(f"{CHECK} {option}") is None
    write(root, {"src/do.py": f"print({said + 'no tests ran in 0.01s'!r})\n"})
    assert stop(f"{CHECK} {option}") is None  # Nothing it knows of is affected.


@pytest.mark.parametrize("does, saved", [
    ("pathlib.Path('.coverage').write_text('x')", True), ("pathlib.Path('report.xml').write_text('x')", True),
    ("pathlib.Path('coverage').mkdir(); pathlib.Path('coverage/sorter.js').write_text('x')", True),
    ("pathlib.Path('src/app.py').write_text('b = 2')", False), ("pathlib.Path('seed.sql').write_text('x')", False)])
def test_a_pass_is_saved_unless_code_changed_during_it(root, stop, forge, does, saved):
    write(root, {".gitignore": ".coverage\n", "src/app.py": "a = 1\n", "src/do.py": does})
    assert stop() is None
    assert kinds(forge, root) == ["passed"] * saved and bool(forge.finish_check.proof(root)) is saved


def test_a_run_without_tests_proves_nothing(root, stop):
    write(root, {"check.py": "print('no tests ran in 0.01s')"})
    told = stop()
    assert told["decision"] == "block" and "exits 0, but the check ran no tests, so it proves nothing" in told["reason"]


def test_every_command_must_pass(root, stop):
    other = f'{PYTHON} -c "print(1)"'
    write(root, {"src/a.txt": "bad\n"})
    assert stop([other, CHECK])["reason"].startswith(f"`{CHECK}` fails")
    write(root, {"src/a.txt": "good again\n"})
    assert stop([other, CHECK], again=True) is None


@GIT
@pytest.mark.parametrize("does, shown, hidden", [
    ("print('assert 1 == 2'); print('warning: unused import\\n' * 500, file=sys.stderr)", ["assert 1 == 2", "…\nwarning: unused"], None),
    ("print('a' * 9000 + ' got 3')", ["checked bad\naaa", "aaa … aaa", "aaa got 3"], None),
    ("print(*(f'{number}% done' for number in range(101)), sep='\\r')", ["\n100% done"], "99% done")])
def test_a_failure_shows_the_end_of_both_streams(root, stop, does, shown, hidden):
    write(root, {"src/a.txt": "bad\n", "src/do.py": does})
    told = stop()["reason"]
    assert all(text in told for text in shown) and (hidden is None or hidden not in told) and len(told) < 4000


@GIT
@pytest.mark.parametrize("left, passes", [({"termination_error": "Output pipes remain open"}, True), ({}, False)])
def test_a_check_that_leaves_a_process_behind_has_passed(root, stop, forge, monkeypatch, left, passes):
    """The runner says 125 for it, as `docker run` does for a failure of its own."""
    execute = forge.child_process.execute
    monkeypatch.setattr(forge.child_process, "execute", lambda *args, **more: {**execute(*args, **more), "returncode": 125, **left})
    write(root, {"src/a.txt": "new\n"})
    assert (stop() is None) is passes


@pytest.mark.skipif(os.name != "posix", reason="cmd.exe says 1, as for a failure.")
def test_a_command_that_is_not_there_is_not_blamed_on_the_code(root, stop):
    """As in a new worktree without node_modules."""
    write(root, {"src/a.txt": "new\n"})
    told = stop("no-such-runner run")["reason"]
    assert "can't run here (exit 127), so nothing is checked." in told and "Fix the cause in the code" not in told


def test_an_agent_that_only_plans_is_not_sent_to_fix_what_others_edit(root, stop, prompt):
    prompt("one")
    write(root, {"src/a.txt": "bad\n"})
    assert stop(permission_mode="plan") is None and runs(root) == 0
    prompt("two")
    write(root, {"src/b.txt": "more\n"})
    assert stop(permission_mode="acceptEdits")["decision"] == "block"


def test_what_the_failing_run_wrote_is_no_new_try(root, stop):
    """An agent that runs the tests once more to say what fails renews their report too."""
    write(root, {"src/a.txt": "bad\n", "src/do.py": "import time; pathlib.Path('report.xml').write_text(str(time.time_ns()))"})
    assert stop()["decision"] == "block"
    write(root, {"report.xml": "renewed\n"})
    assert stop(again=True) == {"systemMessage": f"nicodeen: `{CHECK}` fails (exit 1)."} and runs(root) == 2


def test_a_run_that_mends_what_it_complains_about_is_asked_again(root, stop, forge):
    """As pre-commit does: it fails, but the files it leaves pass."""
    write(root, {"src/a.txt": "messy\n", "src/app.py": "a=1\n", "src/do.py": "if said == 'messy': pathlib.Path('src/a.txt').write_text('tidy'); "
                 "pathlib.Path('src/app.py').write_text('a = 1\\n'); sys.exit(1)"})
    assert stop()["decision"] == "block"
    assert stop(again=True) is None and runs(root) == 2 and forge.finish_check.proof(root)


def test_a_known_failure_that_a_later_turn_brings_back_is_told_again(root, stop, prompt):
    prompt("one")
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block" and "fails" in stop(again=True)["systemMessage"]
    write(root, {"src/a.txt": "good\n"})
    prompt("two")
    write(root, {"src/a.txt": "bad\n"})
    assert stop()["decision"] == "block" and "fails" in stop(again=True)["systemMessage"]
    prompt("three")
    assert stop() is None  # This one changed nothing.


def test_files_that_fail_after_all_are_proved_no_longer(root, stop, forge):
    """As when the check needs something that Git ignores, such as a running database."""
    write(root, {".gitignore": "ready\n", "ready": "", "src/do.py": "assert pathlib.Path('ready').exists()\n"})
    assert stop() is None and forge.finish_check.proof(root)
    (root / "ready").unlink()
    assert stop(session=forge.policy.SELF_TEST_SESSION)["decision"] == "block" and forge.finish_check.proof(root) is None


def test_a_slow_failure_takes_no_newer_pass_away(root, stop, forge, monkeypatch):
    """Another session's work may pass while the check still runs on what came before it."""
    assert stop(session="other") is None
    write(root, {"src/b.txt": "first\n"})
    assert stop(session="other") is None and forge.finish_check.proof(root)
    execute = forge.finish_check._run

    def slow(*args):
        monkeypatch.setattr(forge.finish_check, "_run", execute)
        write(root, {"src/b.txt": "second\n"})
        assert stop(session="other") is None
        return {"failing": True, "says": "It fails.", "then": "", "note": "it fails"}, None

    monkeypatch.setattr(forge.finish_check, "_run", slow)
    assert stop(session=forge.policy.SELF_TEST_SESSION)["decision"] == "block" and forge.finish_check.proof(root)
    write(root, {"src/b.txt": "third\n"})
    monkeypatch.setattr(forge.finish_check, "_run", slow)  # Nor does the failure of another command.
    assert stop("another check")["decision"] == "block" and forge.finish_check.proof(root)["commands"] == [CHECK]


def test_a_failure_the_self_test_saw_is_older_than_the_turn(root, stop, prompt, forge):
    write(root, {"src/a.txt": "bad\n"})
    for number in ("test one", "test two"):  # A second self-test asks again, and answers for no other session.
        prompt(number, session_id=forge.policy.SELF_TEST_SESSION)
        assert stop(session=forge.policy.SELF_TEST_SESSION)["decision"] == "block"
    assert runs(root) == 2 and stop(session="at work")["decision"] == "block"
    prompt("one")
    write(root, {"src/b.txt": "more\n"})
    assert "It also failed when it last ran, before this change, so part of this may not be yours." in stop()["reason"]


def test_a_check_that_takes_too_long_is_reported_and_not_repeated(root, stop, forge, monkeypatch):
    monkeypatch.setattr(forge.finish_check, "SECONDS", 1)
    write(root, {"check.py": "import time; time.sleep(30)"})
    assert "did not finish within" in stop()["systemMessage"]
    assert stop() is None


def test_nothing_runs_while_a_subagent_works(root, stop):
    write(root, {"src/a.txt": "bad\n"})
    assert stop(background_tasks=[{"type": "subagent", "status": "running"}]) is None and runs(root) == 0
    assert stop(background_tasks=[{"type": "shell", "command": "npm run dev"}])["decision"] == "block"


def test_a_session_in_a_linked_worktree_is_checked_there(root, stop, tmp_path):
    if not (root / ".git").is_dir():
        pytest.skip("Worktrees need Git.")
    git(root, "worktree", "add", "-q", str(tmp_path / "tree"), "-b", "side")
    write(tmp_path / "tree", {"src/a.txt": "bad\n"})
    assert "checked bad" in stop(cwd=str(tmp_path / "tree/src"))["reason"]
    assert stop() is None  # The project itself did not change.


def test_going_back_to_the_last_files_that_passed(root, stop, forge, capsys):
    write(root, {"src/a.txt": "passes\n"})
    assert stop() is None
    write(root, {"src/a.txt": "bad\n"})
    forge.undo_save.save(root, "turn", "break it more")
    write(root, {"src/a.txt": "worse\n"})
    capsys.readouterr()
    assert forge.entrypoint.main(["undo", "restore", "--passed", "--target-dir", str(root)]) == 0
    assert json.loads(capsys.readouterr().out)["state"]["label"] == CHECK
    assert (root / "src/a.txt").read_text() == "passes\n"
    write(root, {"src/a.txt": "passes too\n"})
    assert stop() is None  # Two passed: with the newer in place, there is nothing to go back to.
    capsys.readouterr()
    assert forge.entrypoint.main(["undo", "restore", "--passed", "--target-dir", str(root)]) == 1
    assert "as the finish check last passed them" in json.loads(capsys.readouterr().out)["error"]
    assert (root / "src/a.txt").read_text() == "passes too\n"


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_install_test_and_remove(root, forge, capsys, host):
    settings = root / (".claude/settings.json" if host == "claude" else ".codex/hooks.json")

    def hooks(action, *more, code=0):
        capsys.readouterr()
        assert forge.entrypoint.main(["hooks", action, "--host", host, "--target-dir", str(root), *more]) == code
        return json.loads(capsys.readouterr().out)

    if host == "codex" and os.name == "nt":
        assert hooks("install", "--check", CHECK, code=1)["error_code"] == "unquotable-path"
        return
    assert hooks("install", "--check", CHECK, "--dry-run")["checks"] == [CHECK] and not settings.exists()
    installed = hooks("install", "--check", CHECK, "--check", f"{PYTHON} --version")
    assert installed["hooks"] == [{"hook": "check-start", "event": "UserPromptSubmit", "matcher": None},
                                  {"hook": "check", "event": "Stop", "matcher": None}]
    assert "runs the check once" in installed["next_steps"][1]
    assert not hooks("install", "--check", CHECK, "--check", f"{PYTHON} --version")["changes"]
    [start, report] = hooks("self-test")["hooks"]
    assert start["passed"] and report["passed"] and "check_fails_now" not in report and runs(root) == 1
    assert start["last_called"] is report["last_called"] is None
    write(root, {"src/a.txt": "bad\n"})
    forge.hook_calls.note({}, root, host, "check")
    [start, report] = hooks("self-test")["hooks"]
    assert start["passed"] and report["passed"] and report["check_fails_now"] == f"`{CHECK}` fails (exit 1)."
    assert start["last_called"] is None and report["last_called"].endswith("+00:00")
    document = json.loads(settings.read_text())
    settings.write_text(json.dumps({"hooks": {"Stop": document["hooks"]["Stop"]}}))
    report = hooks("self-test", code=1)
    assert report["missing"] == ["check-start"] and "hooks install for this project with --check COMMAND" in report["next_action"]
    settings.write_text(json.dumps(document))
    assert hooks("uninstall", "--check")["removed_entries"] == 2
    assert hooks("install", "--check", "npm test\nrm -rf /", code=1)["error_code"] == "check-not-one-line"


@pytest.mark.parametrize("hook", ["check-start", "check"])
def test_a_broken_event_never_holds_up_a_prompt_or_a_stop(root, forge, monkeypatch, capsys, hook):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"not json")))
    assert forge.entrypoint.main(["hooks", "run", hook, "--target-dir", str(root), "--check", CHECK]) == 1
    out, err = capsys.readouterr()
    assert out == "" and err.startswith(f"nicodeen {hook} hook: ")
    assert forge.entrypoint.main(["hooks", "run", hook, "--no-such-option"]) == 1


@pytest.mark.skipif(os.name != "posix", reason="Windows ends a hook without a signal.")
def test_ending_the_hook_ends_the_check(root, tmp_path):
    marker = tmp_path / "late"
    write(root, {"check.py": f"import pathlib, time\npathlib.Path(r'{tmp_path / 'began'}').touch()\ntime.sleep(3)\npathlib.Path(r'{marker}').touch()\n"})
    hook = subprocess.Popen([sys.executable, str(SCRIPT), "hooks", "run", "check", "--target-dir", str(root), "--check", CHECK],
                            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    hook.stdin.write(json.dumps({"hook_event_name": "Stop", "cwd": str(root)}).encode())
    hook.stdin.close()
    deadline = time.monotonic() + 60
    while not (tmp_path / "began").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    hook.send_signal(signal.SIGTERM)
    assert hook.wait(30) == 143
    time.sleep(3.5)
    assert not marker.exists()
