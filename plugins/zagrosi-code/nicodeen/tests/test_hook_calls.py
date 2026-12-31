"""A host's call of a project hook: the event it hands over, and when it last came, which the self-test tells: a host may
skip hooks without a word."""

import io
import json
import sys

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import git, write

EVENTS = {
    "guard": {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "rm -rf ~"}},
    "brief": {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "cat a.txt"}},
    "brief-reset": {"hook_event_name": "SessionStart", "source": "compact"},
    "undo": {"hook_event_name": "UserPromptSubmit", "prompt": "go on"},
    "undo-command": {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}},
    "check-start": {"hook_event_name": "UserPromptSubmit", "prompt": "go on"},
    "check": {"hook_event_name": "Stop"}}


@pytest.fixture
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture(params=["git", "no git"])
def root(request, tmp_path, monkeypatch):
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path / "home"))
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"):
        monkeypatch.delenv(name, raising=False)
    root = (tmp_path / "app").resolve()
    write(root, {"a.txt": "one\n"})
    if request.param == "git":
        git(root, "init", "-q")
    return root


@pytest.mark.parametrize("limit, length", [(100, 101), (100, 2_000), (100, 70_000), *((100_000, length) for length in (
    0, 65_535, 65_536, 65_537, 99_999, 100_000, 100_001, 100_002))])
def test_an_event_is_read_whole_and_one_over_the_limit_can_be_told(forge, tmp_path, monkeypatch, limit, length):
    event = (bytes(range(256)) * 400)[:length]
    (tmp_path / "event").write_bytes(event)
    with (tmp_path / "event").open() as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        assert forge.hook_calls.read_event(limit) == event[:limit + 1]


@pytest.fixture
def hooks(forge, root, capsys):
    def run(action, *more, host="claude", code=0):
        capsys.readouterr()
        assert forge.entrypoint.main(["hooks", action, "--host", host, "--target-dir", str(root), *more]) == code
        return json.loads(capsys.readouterr().out)
    return run


@pytest.fixture
def call(forge, root, monkeypatch, capsys):
    """A host's call of an installed hook, and what the hook prints."""
    def run(hook, session="s1", host="claude"):
        capsys.readouterr()
        event = {"session_id": session, "cwd": str(root), **EVENTS[hook]}
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event).encode())))
        assert forge.entrypoint.main(["hooks", "run", hook, "--host", host, "--target-dir", str(root)]) == 0
        return capsys.readouterr().out
    return run


@pytest.fixture
def called(forge, root):
    return lambda host="claude": {hook for hook in EVENTS if forge.hook_calls.last(root, host, hook)}


def test_each_hook_notes_the_calls_of_its_own_host(forge, root, call, called):
    assert set(EVENTS) == set(forge.hook_table.PROJECT)
    for hook in EVENTS:
        call(hook, session=forge.policy.SELF_TEST_SESSION)
    assert called() == set()
    for hook in EVENTS:
        call(hook)
    assert called() == set(EVENTS) and called("codex") == set()


@pytest.mark.parametrize("root", ["git"], indirect=True)
def test_a_new_entry_starts_without_calls_and_an_unchanged_one_keeps_them(root, hooks, call, called):
    options = ("--undo", "--check", "npm test")
    hooks("install", *options)
    for hook in ("undo", "undo-command", "check-start", "check"):
        call(hook)
    hooks("install", *options)
    hooks("install", "--check", "npm run lint", "--dry-run")
    hooks("uninstall", "--dry-run")
    assert called() == {"undo", "undo-command", "check-start", "check"}
    hooks("install", "--check", "npm run lint")
    assert called() == {"undo", "undo-command", "check-start"}
    hooks("uninstall", "--undo")
    assert called() == {"check-start"}


@pytest.mark.parametrize("host, says", [
    ("codex", "Not called by Codex yet: check. If the agent has worked here since the install, approve them in /hooks."),
    ("claude", "Not called by Claude Code yet: check. If the agent has worked here since the install, see in /hooks that they are on and this folder is trusted.")])
def test_the_self_test_names_the_hooks_that_a_host_skips(forge, host, says):
    def report(hook, called):
        return {"hook": hook, "event": "Stop", "matcher": None, "problems": [], "passed": True, "checks": 1, "last_called": called}

    lines = forge.hook_self_test._self_test_text({"success": True, "host": host, "path": "p", "missing": [], "hooks": [
        report("undo", "2026-01-02T12:00:00+00:00"), report("check", None), report("brief-reset", None),
        {key: value for key, value in report("scope", None).items() if key != "last_called"}]})
    assert lines[3].startswith("[PASS] undo on Stop: 1 check agrees, last called 2026-01-02 ") and lines[-1] == says
    lines = forge.hook_self_test._self_test_text({"success": True, "host": host, "path": "p", "missing": [], "hooks": [
        report("check", forge.storage.now_iso()), report("brief-reset", None)]})
    assert len(lines[3].rpartition("last called ")[2]) == len("12:00") and "yet" not in lines[-1]


@pytest.mark.parametrize("root", ["git"], indirect=True)
@pytest.mark.parametrize("blocked", [".nicodeen", ".nicodeen/hooks", ".nicodeen/hooks/.gitignore"])
def test_no_hook_needs_the_note(root, call, called, blocked):
    write(root, {blocked: "in the way"})
    assert '"permissionDecision": "deny"' in call("guard")
    assert call("undo") == "" and called() == set() and (root / blocked).read_text() == "in the way"


def test_the_notes_are_no_change_to_the_project(forge, root, call):
    call("undo")
    [first] = forge.undo_save.read_states(forge.undo_store.find_store(root))["states"]
    call("guard")
    call("undo")
    assert [state["id"] for state in forge.undo_save.read_states(forge.undo_store.find_store(root))["states"]] == [first["id"]]
    if (root / ".git").exists():
        assert git(root, "status", "--porcelain", "--untracked-files=all").splitlines() == ["?? a.txt"]
