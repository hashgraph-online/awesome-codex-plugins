"""Run one verified stable release check for existing nicodeen installations."""

import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from contextlib import chdir, contextmanager, suppress
from datetime import datetime
from pathlib import Path

from .claude_updater import update_claude
from .codex_updater import update_codex
from .common import PLUGIN_ID, is_ahead, latest_release, update_json

# Host CLI responses, release metadata, and per-user settings are external data.
UPDATE_ERRORS = (
    OSError,
    RuntimeError,
    ValueError,
    TypeError,
    AttributeError,
    LookupError,
    subprocess.SubprocessError,
    tarfile.TarError,
)


def _report(outcome, messages, version=None, commit=None, *, error=None):
    result = {
        "success": error is None,
        "outcome": outcome,
        "version": version,
        "commit": commit,
        "messages": messages,
    }
    if error is not None:
        result["error"] = str(error)
    print(json.dumps(result), file=sys.stdout if error is None else sys.stderr, flush=True)
    return 0 if error is None else 1


def _check_release(previous, state, messages):
    clients = []
    for executable, label, update in (
        ("codex", "Codex", update_codex),
        ("claude", "Claude Code", update_claude),
    ):
        if shutil.which(executable):
            clients.append((label, update))
        else:
            messages.append(f"{label}: CLI unavailable, skipped")
    if not clients:
        raise RuntimeError("Neither the Codex nor the Claude Code CLI is available")

    release = latest_release()
    known = previous.get("withdrawn", {}) | {previous["version"]: previous["commit"]} if previous else {}
    if known.get(release.version, release.commit) != release.commit:
        raise ValueError(f"The published tag {release.tag} moved since it was last checked")

    verified = False
    ahead = {}
    errors = []
    for label, update in clients:
        try:
            result = update(release)
            messages.extend(result.messages)
            ahead |= result.ahead
            verified = verified or result.verified
        except UPDATE_ERRORS as err:
            errors.append(f"{label}: {err}")
    if errors:
        raise RuntimeError("\n".join(errors))
    if not verified and not ahead:
        raise RuntimeError(f"No enabled {PLUGIN_ID} installation was verified")

    stamp = {
        "plugin_id": PLUGIN_ID,
        "version": release.version,
        "commit": release.commit,
        "last_success_date": datetime.now().date().isoformat(),
    }
    # A standalone runner from before 0.11.3 may already have installed this version.
    remind = verified and not is_ahead("0.11.3", release.version) and not previous.get("user_testing_reminded")
    if remind:
        stamp["user_testing_reminded"] = True
    # The commits of newer releases withdrawn since, so that none returns on another commit unnoticed.
    withdrawn = {version: commit for version, commit in known.items() if is_ahead(version, release.version)}

    def save(data):
        data.update(stamp, ahead=ahead, withdrawn=withdrawn)
        for key in ("ahead", "withdrawn"):
            if not data[key]:
                del data[key]

    update_json(state, save)
    if verified:
        if remind:
            messages.append("Check AGENTS.md and CLAUDE.md with doc-check. Replace $nicodeen:usertest with "
                            "$nicodeen:user-testing and /nicodeen:usertest with /nicodeen:user-testing.")
        messages.append(f"Verified {PLUGIN_ID} stable release {release.tag} at {release.commit[:7]}.")
    return _report("checked", messages, release.version, release.commit)


def _run_locked(install, scheduled, messages):
    # Only the macOS runner takes this lock. Importing the package on Windows is safe.
    if os.name != "posix":
        raise RuntimeError("The nicodeen LaunchAgent requires macOS")
    import fcntl

    lock_path = install / "run.lock"
    state = install / "last-release.json"
    if install.is_symlink() or lock_path.is_symlink() or state.is_symlink():
        raise RuntimeError("Refusing to follow symlinks in the updater's state")
    install.mkdir(mode=0o700, parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        try:
            flags = fcntl.LOCK_EX if scheduled else fcntl.LOCK_EX | fcntl.LOCK_NB
            fcntl.flock(lock, flags)
        except BlockingIOError:
            return _report("busy", ["Another nicodeen update is already running."])

        previous = json.loads(state.read_bytes()) if state.is_file() else {}
        if scheduled:
            now = datetime.now()
            if (
                previous.get("plugin_id") == PLUGIN_ID
                and previous.get("last_success_date") == now.date().isoformat()
            ):
                return _report(
                    "already_checked",
                    [f"Already checked {PLUGIN_ID} successfully today."],
                    previous["version"],
                    previous["commit"],
                )
            if now.hour < 9:
                return _report("before_schedule", ["Waiting for the 09:00 local check."])
        return _check_release(previous, state, messages)


@contextmanager
def _client_environment():
    """Keep CLI lookup and Git operations independent of the invoking checkout."""
    paths = [path for path in os.get_exec_path() if Path(path).is_absolute()]
    if not paths:
        raise RuntimeError("No absolute executable directories available in PATH")
    overrides = {
        "PATH": os.pathsep.join(paths),
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
    }
    inherited = (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_COMMON_DIR",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    )
    saved = {key: os.environ.get(key) for key in (*overrides, *inherited)}
    try:
        for key in inherited:
            os.environ.pop(key, None)
        os.environ.update(overrides)
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def main(*, scheduled: bool = False) -> int:
    messages = []
    try:
        home = Path.home()
        with chdir(home), _client_environment():
            return _run_locked(home / ".local/share/nicodeen-stable-update", scheduled, messages)
    except UPDATE_ERRORS as err:
        return _report("failed", messages, error=err)


def scheduled_run() -> int:
    """Allow a minute for networking after waking, then notify on repeated failure."""
    if main(scheduled=True) == 0:
        return 0
    print("Check failed. Retrying in 60 seconds.", file=sys.stderr, flush=True)
    time.sleep(60)
    status = main(scheduled=True)
    if status and sys.platform == "darwin":
        notice = (
            'display notification "See ~/Library/Logs/nicodeen/stable-update.log for details." '
            'with title "nicodeen update failed"'
        )
        with suppress(OSError, subprocess.TimeoutExpired):
            subprocess.run(
                ["/usr/bin/osascript", "-e", notice],
                capture_output=True,
                timeout=10,
                check=False,
            )
    return status
