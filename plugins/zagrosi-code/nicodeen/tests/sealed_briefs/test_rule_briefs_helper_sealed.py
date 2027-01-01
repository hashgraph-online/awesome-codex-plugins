"""Acceptance test: an installed rule-brief command refuses a bad call with exit 1, never 2, and keeps nothing."""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

import pytest


REPOSITORY = Path(__file__).resolve().parents[2]
HOSTS = ("claude", "codex")
RUNNERS = ("brief", "brief-reset")
SETTINGS = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json"}
HANDOFF = "src/parcel/handoff.py"
STATEMENT = "Record the revision before assigning a parcel."
LESSON = (
    "## Track manifest revisions\n"
    "id: manifest-revision\n"
    "level: MUST\n"
    "paths: src/parcel/**\n"
    "applies_when: assigning parcels\n"
    "retire_when: manifests are retired\n"
    "\n"
    f"{STATEMENT}\n"
)


def write(root, relative, contents):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents, encoding="utf-8")


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path.resolve() / "home"
    home.mkdir()
    for key, value in {"HOME": home, "USERPROFILE": home, "CLAUDE_CONFIG_DIR": home / "claude",
                       "CODEX_HOME": home / "codex", "XDG_CONFIG_HOME": home / "config"}.items():
        monkeypatch.setenv(key, str(value))
    for key in ("NICODEEN_BRIEF_DEBUG", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID",
                "CLAUDE_PLUGIN_ROOT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    root = tmp_path.resolve() / "parcel project"
    write(root, HANDOFF, "def dispatch():\n    pass\n")
    write(root, ".nicodeen/lessons.md", LESSON)
    return root


@pytest.fixture
def helper(tmp_path):
    """A copy of the helper and its runtime files, so the test can change those without touching the checkout."""
    scripts = tmp_path.resolve() / "plugin" / "scripts"
    shutil.copytree(REPOSITORY / "scripts", scripts, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return scripts / "zagrosi_skills.py"


def run(project, command, payload=None):
    """Run a command as a host does: an argument list without a shell, a string through one."""
    return subprocess.run(command, cwd=project, input="" if payload is None else json.dumps(payload), text=True,
                          capture_output=True, shell=isinstance(command, str), timeout=60)


def words(host, entry):
    return [entry["command"], *entry.get("args", [])] if host == "claude" else shlex.split(entry["command"])


def as_installed(host, entry):
    """The entry exactly as installed: Claude Code runs `command` with `args`, Codex runs `command` in a shell."""
    return [entry["command"], *entry.get("args", [])] if host == "claude" else entry["command"]


def as_host_runs(host, tokens):
    return tokens if host == "claude" else shlex.join(tokens)


def runs(host, entry, runner):
    tokens = words(host, entry)
    return any(tokens[at:at + 3] == ["hooks", "run", runner] for at in range(len(tokens)))


def installed(project, host, runner):
    """The one installed entry that runs `hooks run <runner>`."""
    document = json.loads((project / SETTINGS[host]).read_text(encoding="utf-8"))
    found = [entry for groups in document["hooks"].values() for group in groups for entry in group["hooks"]
             if runs(host, entry, runner)]
    assert len(found) == 1, (runner, document)
    return found[0]


def without_host(tokens, host):
    for at, word in enumerate(tokens):
        if word == "--host" and tokens[at + 1:at + 2] == [host]:
            return tokens[:at] + tokens[at + 2:]
        if word == f"--host={host}":
            return tokens[:at] + tokens[at + 1:]
    raise AssertionError(f"The installed command passes no --host {host}: {tokens}")


def read(project, host, session):
    """A read of the handoff file that succeeded: Claude Code's Read tool, or a shell read, as Codex has no Read."""
    if host == "claude":
        tool, tool_input = "Read", {"file_path": str(project / HANDOFF)}
    else:
        tool, tool_input = "Bash", {"command": f"cat {HANDOFF}"}
    return {"session_id": session, "cwd": str(project), "hook_event_name": "PostToolUse", "tool_name": tool,
            "tool_input": tool_input}


def compaction(project, session):
    return {"session_id": session, "cwd": str(project), "hook_event_name": "SessionStart", "source": "compact"}


def snapshot(project):
    """Every non-empty file in the project: a brief record holds JSON, while an empty lock file holds no brief."""
    return {path.relative_to(project).as_posix(): path.read_bytes()
            for path in sorted(project.rglob("*")) if path.is_file() and path.stat().st_size}


def quoted(result):
    assert result.returncode == 0 and result.stdout.strip(), (result.returncode, result.stdout, result.stderr)
    return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def silent(result):
    assert (result.returncode, result.stdout) == (0, ""), (result.returncode, result.stdout, result.stderr)


def refused(result, project, before, case):
    assert result.returncode == 1, (case, result.returncode, result.stdout, result.stderr)
    assert result.stdout == "", (case, result.stdout)
    assert snapshot(project) == before, case


def change_runtime(helper):
    """Append a comment to each runtime file under scripts/forge/ and return their original bytes."""
    originals = {path: path.read_bytes() for path in sorted((helper.parent / "forge").rglob("*.py"))}
    assert originals, "The copied helper has no runtime files under scripts/forge/."
    for path, data in originals.items():
        path.write_bytes(data + b"\n# Changed after install.\n")
    return originals


# nicodeen-req: REQ-001
@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("runner", RUNNERS)
def test_installed_command_exits_one_with_no_output_or_brief_on_each_invalid_call(project, helper, host, runner):
    result = run(project, ["python3", str(helper), "hooks", "install", "--host", host, "--target-dir", str(project),
                           "--rule-briefs"])
    assert result.returncode == 0, (result.stdout, result.stderr)
    brief, entry = installed(project, host, "brief"), installed(project, host, runner)
    tokens = words(host, entry)
    # The copy installed the entries, so they run the copy, whose runtime files this test may change.
    assert any(str(helper) in word for word in tokens), tokens
    if runner == "brief":
        # Another session already holds a record; the refused calls read in a session that has none.
        assert STATEMENT in quoted(run(project, as_installed(host, brief), read(project, host, "earlier")))
        payload = read(project, host, "delivery")
    else:
        # The session has briefed the file, so its next read stays silent until a reset lets the file be briefed again.
        assert STATEMENT in quoted(run(project, as_installed(host, brief), read(project, host, "delivery")))
        payload = compaction(project, "delivery")
    before = snapshot(project)
    unknown = as_host_runs(host, [*tokens, "--unknown-option"])
    refused(run(project, unknown, payload), project, before, "an unknown option")
    hostless = as_host_runs(host, without_host(tokens, host))
    refused(run(project, hostless, payload), project, before, "no --host")
    originals = change_runtime(helper)
    try:
        refused(run(project, as_installed(host, entry), payload), project, before, "changed runtime files")
    finally:
        for path, data in originals.items():
            path.write_bytes(data)
    # The intact command answers the same event, so each refusal above came from what its call got wrong.
    if runner == "brief":
        assert STATEMENT in quoted(run(project, as_installed(host, entry), payload))
    else:
        silent(run(project, as_installed(host, brief), read(project, host, "delivery")))
        silent(run(project, as_installed(host, entry), payload))
        assert STATEMENT in quoted(run(project, as_installed(host, brief), read(project, host, "delivery")))
# nicodeen-sealed: nicodeen-canary-49da426b8b77858ac0cd686776429de1
