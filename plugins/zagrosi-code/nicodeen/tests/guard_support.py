"""What the guard's tests share: a project of its own for each case, the calls a host sends and the answers it gets."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from runtime_support import load_runtime
from test_compact_plan import make_plan
from test_hooks import posix_command

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def forge():
    # Share only the verified runtime. Each case owns its filesystem, environment and patches.
    runtime = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    # Resolve the interpreter and the file replacement defaults on the real host, before the first case
    # on this worker can change os.name to simulate Windows.
    _ = runtime.command_args, runtime.storage
    runtime.guard_git.GIT_TIMEOUT = 60.0  # A loaded Windows runner once needed more than ten seconds to list Git's commands.
    return runtime


@pytest.fixture
def guard(forge):
    return forge.guardrails


@pytest.fixture
def root(tmp_path, monkeypatch):
    """`R` in tmp_path, with HOME, temp and host config folders beside it so no rule reads the developer's."""
    home, temp = tmp_path / "home", tmp_path / "tmp"
    for folder in (home, temp, tmp_path / "work/repo"):
        folder.mkdir(parents=True)
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(home))
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.setenv(name, str(temp))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    for name in ("DATABASE_URL", "PGHOST", "PGHOSTADDR", "PGSERVICE", "MYSQL_HOST", "KUBECONFIG", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG", "CONTAINER_HOST", "CONTAINER_CONNECTION", "CLICKHOUSE_HOST", "AWS_ENDPOINT_URL",
                 "AWS_PROFILE", "AWS_DEFAULT_PROFILE", "AWS_CONFIG_FILE", "FIRESTORE_EMULATOR_HOST", "FIREBASE_DATABASE_EMULATOR_HOST"):
        monkeypatch.delenv(name, raising=False)  # They name the database, cluster or engine a developer works on.
    return Path(os.path.realpath(tmp_path / "work/repo"))


def event(tool: str, tool_input, cwd, *, session: str = "test-session", name: str = "PreToolUse") -> dict:
    return {"session_id": session, "hook_event_name": name, "tool_name": tool, "tool_input": tool_input,
            "cwd": str(cwd)}


def bash(command: str, cwd) -> dict:
    return event("Bash", {"command": command}, cwd)


def reason(answer: dict | None) -> str:
    """The deny's reason, after checking the answer is a deny and nothing else."""
    assert answer is not None, "expected a deny"
    output = answer["hookSpecificOutput"]
    assert set(answer) == {"hookSpecificOutput"} and output["hookEventName"] == "PreToolUse"
    assert output["permissionDecision"] == "deny" and set(output) == {"hookEventName", "permissionDecision",
                                                                         "permissionDecisionReason"}
    return output["permissionDecisionReason"]


def denied(guard, root, payload, **options) -> str:
    return reason(guard.decide(payload, root, **options))


def write_config(root: Path, document) -> Path:
    path = root / ".nicodeen/guardrails.json"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(document if isinstance(document, bytes) else json.dumps(document).encode("utf-8"))
    return path


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


# Shell reading.

def shells(forge, root: Path, command: str, tool: str = "Bash") -> list:
    # Claude Code's Bash tool runs a POSIX shell everywhere; another host may also run PowerShell on Windows.
    reader = forge.shell_reader.ShellReader(event(tool, {"command": command}, root), root, host="claude")
    dialect = "pwsh" if tool == "PowerShell" else "posix"
    return [shell for shell in reader.commands if shell.dialect == dialect]


def programs(forge, root: Path, command: str, tool: str = "Bash") -> list[str | None]:
    return [shell.program for shell in shells(forge, root, command, tool)]


# Denial logs.

def log_records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def tree(root):
    for folder in ("build", "dist", "sub"):
        (root / folder).mkdir()
    (root.parent / "outside").mkdir()
    return root


def config_hint(root: Path) -> str:
    return os.path.join(root, ".nicodeen", "guardrails.json")


@pytest.fixture
def windows(monkeypatch, tmp_path):
    """A simulated Windows host: `H` C:\\Users\\me, temp under it, and `R` C:\\work\\app."""
    monkeypatch.chdir(tmp_path)
    for name in ("HOME", "TMPDIR", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "APPDATA", "HOMEDRIVE", "HOMEPATH"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("USERPROFILE", "C:\\Users\\me")
    for name in ("TEMP", "TMP"):
        monkeypatch.setenv(name, "C:\\Users\\me\\AppData\\Local\\Temp")
    monkeypatch.setattr(os, "name", "nt")
    return "C:\\work\\app"


# Rules push-remote and force-push-default.

ORIGIN = "https://user:tok@GitHub.com:443/acme/app.git"


@pytest.fixture
def repo(tree, monkeypatch):
    """`R` as a Git work tree on `main`, with `origin` holding a token and `origin/HEAD` at `main`."""
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tree / ".." / ".." / "home" / ".gitconfig"))
    git(tree, "-c", "init.defaultBranch=main", "init", "-q")
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false"),
                       ("core.autocrlf", "false")):
        git(tree, "config", key, value)
    (tree / "README.md").write_text("x\n", encoding="utf-8")
    git(tree, "add", "README.md")
    git(tree, "commit", "-qm", "init")
    git(tree, "remote", "add", "origin", ORIGIN)
    git(tree, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(tree, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return tree


def rules_of(text: str) -> list[str]:
    return [line[2:].split(":")[0] for line in text.splitlines() if line.startswith("- ")]


def allow(root: Path, **rules) -> None:
    write_config(root, {"version": 1, "rules": {name.replace("_", "-"): {"allow": entries}
                                                for name, entries in rules.items()}})


# Rule binary-commit.

def media(path: Path, size: int = 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * (size // 256 + 1))


# Rule guard-tamper.

CLAUDE_SETTINGS = '{"permissions": {"allow": []}}\n'
CODEX_CONFIG = 'model = "a"\n\n[features]\nhooks = true\n'


@pytest.fixture
def settings(repo, tmp_path):
    """Both hosts' project and user settings, committed in `R` so Git discards can be checked."""
    home = tmp_path / "home"
    for path, content in ((repo / ".claude/settings.json", CLAUDE_SETTINGS), (repo / ".codex/config.toml", CODEX_CONFIG),
                          (repo / ".codex/hooks.json", '{"hooks": {}}\n'),
                          (home / ".claude/settings.json", '{"hooks": {"Stop": []}}\n'),
                          (home / ".codex/config.toml", CODEX_CONFIG)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git(repo, "add", ".claude", ".codex")
    git(repo, "commit", "-qm", "settings")
    return repo


def tamper_line(text: str) -> str:
    line, = (line for line in text.splitlines() if line.startswith("- guard-tamper: "))
    return line


def patch(*lines: str) -> str:
    return "\n".join(("*** Begin Patch", *lines, "*** End Patch"))


def hooks(forge, capsys, *args: str) -> tuple[int, dict]:
    code = forge.entrypoint.main(["hooks", *args])
    return code, json.loads(capsys.readouterr().out)


def settings_file(root: Path, host: str) -> Path:
    return root / (".claude/settings.json" if host == "claude" else ".codex/hooks.json")


def make_run(folder: Path, target: Path) -> Path:
    """A run the context hooks read."""
    planning = make_plan(folder)
    implementation = planning / "implementation"
    implementation.mkdir()
    (implementation / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(target)}),
                                                                   encoding="utf-8")
    (implementation / "zagrosi_implement_state.json").write_text(json.dumps({"completed_sections": {}}),
                                                                  encoding="utf-8")
    return planning


def project_command(argv: list[str]) -> str:
    """The Codex command of the guard and the rule briefs on this system."""
    return posix_command(argv) if os.name != "nt" else " ".join(
        word if re.fullmatch(r"[\w.-]+", word) else f'"{word}"' for word in argv)


def installed_command(host: str, group: dict) -> list[str] | str:
    """The installed entry as its host starts it."""
    handler, = group["hooks"]
    if host == "claude":
        return [handler["command"], *handler["args"]]
    if os.name == "nt":
        return f'cmd.exe /C "{handler["command"]}"'
    return ["/bin/sh", "-c", handler["command"]]


def run_installed(host: str, group: dict, payload: dict, cwd: Path) -> subprocess.CompletedProcess:
    """The installed entry, run exactly as its host runs it."""
    return subprocess.run(installed_command(host, group), input=json.dumps(payload), capture_output=True, text=True,
                          cwd=cwd, timeout=120)
