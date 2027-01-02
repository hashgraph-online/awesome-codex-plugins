"""Get a phone reply into an idle Claude Code session that is open in a window.

Claude Code wakes an idle session when a background ``asyncRewake`` hook exits with code 2,
and shows the hook's stderr to the model. The plugin arms one such hook at the end of every
turn of a conversation the owner drives from the phone. It waits for a reply held for that
conversation and hands it over by exiting 2.

Before this (to 0.1.5) an idle session was "woken" with a second, headless
``claude --resume <session> -p``. The Claude desktop app never shows that process, and when
the standalone ``claude`` program was not signed in it answered "Not logged in" and exited,
so the reply was lost (2026-12-02: three of the owner's replies vanished that way).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from telbox_coding_bridge import routing
from telbox_coding_bridge.activity import _is_live as _activity_is_live
from telbox_coding_bridge.activity import _read_activity_state, live_activity_path

# hooks.json gives the background hook this many seconds; Claude Code kills it at that
# timeout and discards its output, so the waiter itself gives up a little earlier.
REWAKE_HOOK_TIMEOUT_SECONDS = 28800
REWAKE_MARGIN_SECONDS = 60
REWAKE_POLL_SECONDS = 2.0

# Surfaces where the open session is in a terminal window that a headless ``--resume`` could
# stand in for. Everything else (the desktop app, an IDE) must be reached in its own window.
_HEADLESS_OK_SURFACES = frozenset({"cli"})

REWAKE_PREFIX = (
    "The owner answered on their phone through Telbox while this session was idle. "
    "Treat what follows as their message to you and act on it now.\n\n"
)


def conversation_is_working(host: str, conversation_id: str | None, config_path: Path | None) -> bool:
    """Whether the host's hooks report ``conversation_id`` mid-turn (active and fresh)."""
    if not conversation_id:
        return False
    state = _read_activity_state(live_activity_path(config_path, host=host))
    rec = state["conversations"].get(conversation_id)
    return isinstance(rec, dict) and _activity_is_live(rec, time.time())


def pid_alive(pid: Any) -> bool:
    try:
        pid_int = int(pid)
    except (TypeError, ValueError):
        return False
    if pid_int <= 1:
        return False
    try:
        os.kill(pid_int, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def has_live_rewake(host: str, conversation_id: str | None, *, config_path: Path | None = None) -> bool:
    """Whether a background waiter is ready to wake ``conversation_id`` right now."""
    entry = routing.rewake_entry(host, conversation_id, config_path=config_path)
    if not entry:
        return False
    return float(entry.get("until", 0)) > time.time() + REWAKE_POLL_SECONDS and pid_alive(entry.get("pid"))


# ── which app a Claude Code session runs in ─────────────────────────────────


def _transcripts(conversation_id: str, projects_root: Path | None) -> list[Path]:
    root = projects_root or Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "projects"
    try:
        return list(root.glob(f"*/{conversation_id}.jsonl"))
    except OSError:
        return []


def claude_session_folder(conversation_id: str | None, *, projects_root: Path | None = None) -> Path | None:
    """The folder a Claude Code session belongs to: ``claude --resume`` finds it from there only."""
    first: Path | None = None
    for path in _transcripts(conversation_id, projects_root) if conversation_id else []:
        with contextlib.suppress(OSError), path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"cwd"' not in line:
                    continue
                with contextlib.suppress(ValueError, AttributeError):
                    cwd = str(json.loads(line).get("cwd") or "")
                    # A session may move about; its transcript is filed under the folder it is kept in.
                    if re.sub(r"[^A-Za-z0-9]", "-", cwd) == path.parent.name:
                        return Path(cwd)
                    first = first or (Path(cwd) if cwd else None)
    return first


def _transcript_surface(conversation_id: str, projects_root: Path | None) -> str | None:
    """The ``entrypoint`` Claude Code stamps on transcript lines (``cli``, ``claude-desktop``)."""
    for path in _transcripts(conversation_id, projects_root):
        try:
            with path.open("rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                fh.seek(max(0, size - 65536))
                tail = fh.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        for line in reversed(tail.splitlines()):
            if '"entrypoint"' not in line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            value = entry.get("entrypoint") if isinstance(entry, dict) else None
            if isinstance(value, str) and value.strip():
                return value.strip().lower()
    return None


def claude_session_surface(
    conversation_id: str | None,
    *,
    config_path: Path | None = None,
    projects_root: Path | None = None,
) -> str | None:
    """The app a Claude Code session runs in, from its hooks or else its transcript."""
    if not conversation_id:
        return None
    known = routing.conversation_surface("claude", conversation_id, config_path=config_path)
    if known:
        return known
    return _transcript_surface(conversation_id, projects_root)


def headless_resume_reaches(surface: str | None) -> bool:
    """A headless ``--resume`` is only a fair stand-in for a terminal session (or an unknown one)."""
    return surface is None or surface in _HEADLESS_OK_SURFACES


# ── the waiter ───────────────────────────────────────────────────────────────


def _parent_of(pid: int) -> tuple[int, str] | None:
    try:
        out = subprocess.run(
            ["ps", "-o", "ppid=,comm=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    parts = out.split(None, 1)
    if len(parts) != 2 or not parts[0].isdigit():
        return None
    return int(parts[0]), parts[1].strip()


def find_host_pid(start: int | None = None, *, parent_of: Callable[[int], tuple[int, str] | None] = _parent_of) -> int:
    """The Claude Code process this hook runs under (the closest ``claude`` ancestor).

    The waiter stops when it dies: a reply drained for a closed session would be lost.
    Falls back to the direct parent.
    """
    first = os.getppid() if start is None else start
    pid = first
    for _ in range(8):
        found = parent_of(pid)
        if found is None:
            break
        ppid, comm = found
        if os.path.basename(comm).lower().startswith("claude"):
            return pid
        if ppid <= 1:
            break
        pid = ppid
    return first


def format_rewake(queued: list[dict[str, Any]], formatter: Callable[[list[dict[str, Any]]], str]) -> str:
    return REWAKE_PREFIX + formatter(queued)


def wait_for_reply(
    *,
    host: str,
    conversation_id: str,
    config_path: Path | None,
    formatter: Callable[[list[dict[str, Any]]], str],
    budget_seconds: float = REWAKE_HOOK_TIMEOUT_SECONDS - REWAKE_MARGIN_SECONDS,
    host_pid: int | None = None,
    clock: Callable[[], float] = time.time,
    sleep: Callable[[float], None] = time.sleep,
    poll_seconds: float = REWAKE_POLL_SECONDS,
) -> str | None:
    """Block until a reply is held for ``conversation_id``; return the text to wake it with.

    Returns None when the waiter should end quietly: its budget ran out, a newer turn's
    waiter replaced it, or the Claude Code process it belongs to is gone.
    """
    owner_pid = host_pid if host_pid is not None else find_host_pid()
    deadline = clock() + max(0.0, budget_seconds)
    token = routing.arm_rewake(host, conversation_id, pid=os.getpid(), until=deadline, config_path=config_path)
    if token is None:
        return None
    try:
        while clock() < deadline:
            entry = routing.rewake_entry(host, conversation_id, config_path=config_path)
            if not entry or entry.get("token") != token:
                return None  # a newer turn armed its own waiter
            if not pid_alive(owner_pid):
                return None  # the session closed; leave the reply held for it
            # A session that is working gets the reply from its own Stop hook instead.
            if routing.has_queued_for(host, conversation_id, config_path=config_path) and not (
                conversation_is_working(host, conversation_id, config_path)
            ):
                queued = routing.drain_replies(host, conversation_id=conversation_id, config_path=config_path)
                if queued:
                    return format_rewake(queued, formatter)
            sleep(poll_seconds)
        return None
    finally:
        routing.disarm_rewake(host, conversation_id, token, config_path=config_path)


def run_rewake_hook(
    payload: dict[str, Any],
    *,
    config_path: Path | None = None,
    stderr: Any = None,
    waiter: Callable[..., str | None] = wait_for_reply,
) -> int:
    """Entry point for the ``asyncRewake`` Stop hook. Exit 2 wakes the session; 0 ends quietly."""
    from telbox_coding_bridge.config import load_config
    from telbox_coding_bridge.hooks import _format_queued_replies

    event = str(payload.get("hook_event_name") or payload.get("hookEventName") or "")
    if event != "Stop":
        return 0
    conv, top_level = routing.conversation_from_hook(payload)
    if not conv or not top_level:
        return 0
    cwd = payload.get("cwd")
    cfg = load_config(config_path, workspace_dir=Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd())
    if not cfg.effective_access_token():
        return 0
    # Only a conversation the owner drives from the phone keeps a waiter; other sessions on
    # the machine get their held replies at their next turn as before.
    if not routing.is_engaged("claude", conv, config_path=config_path):
        return 0
    text = waiter(host="claude", conversation_id=conv, config_path=config_path, formatter=_format_queued_replies)
    if not text:
        return 0
    out = stderr if stderr is not None else sys.stderr
    out.write(text + "\n")
    out.flush()
    return 2
