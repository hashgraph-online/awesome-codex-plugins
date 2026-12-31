"""Sidecar HTTP server + universal multi-host inbound reply & live activity relays."""

from __future__ import annotations

import contextlib
import errno
import functools
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from uuid import uuid4

from telbox_coding_bridge import filelock

from telbox_coding_bridge.activity import (
    activity_label,
    classify_inbound_reaction,
    clear_pending_reactions,
    describe_codex_rollout_event,
    load_live_activity,
    record_live_activity,
)
from telbox_coding_bridge.checkin import (
    CARD_WAIT_QUICK_RETRIES,
    CheckinCoordinator,
    _is_rate_limited,
    card_wait_retry_seconds,
)
from telbox_coding_bridge import __version__, rewake, routing
from telbox_coding_bridge.config import (
    default_config_path,
    inbound_state_path,
    load_config,
    restrict_fd,
    save_config,
    write_json_atomic,
)
from telbox_coding_bridge.mcp_client import RemoteMCPError, TelboxMCPClient
from telbox_coding_bridge.mcp_stdio import LocalBridgeMCPServer, _load_app_html



def _resolve_sidecar_token() -> str:
    for key in (
        "ANTIGRAVITY_SIDECAR_UI_TOKEN",
        "ANTIGRAVITY_SIDECAR_AUTH_TOKEN",
        "ANTIGRAVITY_SIDECAR_WEB_TOKEN",
    ):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    return ""


# Antigravity hands the language-server address and CSRF token ONLY to processes it
# launches as a sidecar, never to MCP servers. agentapi refuses without both
# ("ANTIGRAVITY_LS_ADDRESS is not set" / "missing CSRF token").
_AGENTAPI_REQUIRED_ENV = ("ANTIGRAVITY_LS_ADDRESS", "ANTIGRAVITY_CSRF_TOKEN")


def antigravity_agentapi_env_present(env: Any = None) -> bool:
    source = os.environ if env is None else env
    return all(str(source.get(name, "")).strip() for name in _AGENTAPI_REQUIRED_ENV)


def relay_can_lead(host_kind: str, env: Any = None) -> bool:
    """Whether this process can actually deliver phone replies for ``host_kind``.

    A process that cannot deliver must not hold the relay lock: the relay consumes
    messages server-side, so a leader that cannot inject them loses every one.
    """
    if (host_kind or "").strip().lower() == "antigravity":
        return antigravity_agentapi_env_present(env)
    return True


def _build_agentapi_prefix(exe_override: str | None = None) -> list[str] | None:
    """Build argv prefix for agentapi (handles ANTIGRAVITY_AGENTAPI_EXE=.../language_server)."""
    raw = (exe_override or os.environ.get("ANTIGRAVITY_AGENTAPI_EXE", "")).strip()
    if raw and Path(raw).is_file():
        base = Path(raw).name.lower()
        return [raw] if base.startswith("agentapi") else [raw, "agentapi"]
    default_agy = Path.home() / ".gemini" / "antigravity" / "bin" / "agentapi"
    if default_agy.is_file():
        return [str(default_agy)]
    found = shutil.which("agentapi")
    return [found] if found else None


def _find_cli_binary(env_var: str, binary_name: str, extra_paths: list[Path]) -> str | None:
    override = os.environ.get(env_var, "").strip()
    if override and Path(override).is_file():
        return override
    found = shutil.which(binary_name)
    if found:
        return found
    for candidate in extra_paths:
        if candidate.is_file():
            return str(candidate)
    return None


def _agentapi_succeeded(proc: Any) -> bool:
    if getattr(proc, "returncode", 1) != 0:
        return False
    stdout = getattr(proc, "stdout", "") or ""
    if isinstance(stdout, str) and stdout.strip():
        try:
            parsed = json.loads(stdout)
            if isinstance(parsed, dict) and parsed.get("error"):
                return False
        except json.JSONDecodeError:
            pass
    return True


def _build_phone_prompt(text: str, input_kind: str) -> str:
    return (
        f"[Telbox {input_kind} reply from phone]: {text.strip()}\n\n"
        "Please carry out this request and send a concise status/result update back to "
        "Telbox using telbox_checkin when finished."
    )


# The server decides who gets a message: a read moves its position, and what it returned is given to
# nobody else, not to this computer's next read and not to the owner's other computer. A read that is
# cut off can still take messages with it. So this file holds, for each bot, how long a message may
# have been taken by a read whose answer was never saved here: from ``since`` to ``until``.
# ``lost``: the messages found so (``_settle_lost``).
READ_LASTS_SECONDS = 90.0  # the longest wait, and a minute for two clocks that differ
CLOCKS_DIFFER_SECONDS = 60.0  # shortcut: a clock more than a minute off can hide such a message; use the server's time if it ever answers with it
FIRST_READ_LOOKS_BACK_SECONDS = 120.0
ROOM_FOR_A_READ = 2_000_000  # bytes: 20 long messages


def _read_state(config_path: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    """The chats read before (``cursors``, as every version writes it) and their reads. A damaged file
    counts as none."""
    try:
        state = json.loads(inbound_state_path(config_path).read_text(encoding="utf-8"))
        return dict(state["cursors"]), dict(state.get("reads") or {})
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return {}, {}


def _note_read(config_path: Path | None, bot_id: str, *, known: bool = True, **noted: Any) -> None:
    """The hosts on this computer share the file."""
    path = inbound_state_path(config_path)
    with routing._locked(path):
        cursors, reads = _read_state(config_path)
        if known:
            cursors[bot_id] = "bootstrapped"
        write_json_atomic(path, {"cursors": cursors, "reads": {**reads, bot_id: {**(reads.get(bot_id) or {}), **noted}}})


def _queue_for(
    host: str,
    *,
    text: str,
    input_kind: str,
    message_id: str | None,
    conversation_id: str | None,
    config_path: Path | None,
    reason: str,
    reply_to_message_id: str | None = None,
) -> dict[str, Any]:
    """A delivery that cannot run now is held for that same conversation and handed over at its
    next hook. Never dropped. No hook hands anything to Codex, and a late message waits for the
    owner: there the owner hears that it did not start, so it must not start later either."""
    saved = routing.enqueue_reply(
        host,
        text=text,
        input_kind=input_kind,
        message_id=message_id,
        conversation_id=conversation_id,
        config_path=config_path,
        require_codex_journal=True,
        reply_to_message_id=reply_to_message_id,
        told=host == "codex" or reason == "too_late",
    )
    if not saved:
        return {"delivered": False, "reason": "reply_no_longer_pending", "conversation_id": conversation_id}
    return {"delivered": True, "target": "hook_queue", "reason": reason, "conversation_id": conversation_id}


_TITLE_CACHE: dict[str, str] = {}


def antigravity_conversation_title(
    conversation_id: str | None,
    *,
    agentapi_exe: str | None = None,
    runner: Any = subprocess.run,
    env: Any = None,
) -> str | None:
    """Best-effort title of an Antigravity conversation, to tell the owner where a reply went."""
    if not conversation_id:
        return None
    if conversation_id in _TITLE_CACHE:
        return _TITLE_CACHE[conversation_id]
    prefix = _build_agentapi_prefix(agentapi_exe)
    if not prefix or not antigravity_agentapi_env_present(env):
        return None
    try:
        proc = runner(
            [*prefix, "get-conversation-metadata", conversation_id],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        data = json.loads(getattr(proc, "stdout", "") or "{}")
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        return None

    def find(obj: Any) -> str | None:
        if isinstance(obj, dict):
            for key in ("title", "name", "summary"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
            for val in obj.values():
                hit = find(val)
                if hit:
                    return hit
        return None

    title = find(data)
    if title:
        _TITLE_CACHE[conversation_id] = title[:60]
    return _TITLE_CACHE.get(conversation_id)


def deliver_to_antigravity(
    *,
    text: str,
    input_kind: str,
    conversation_id: str | None,
    config_path: Path | None = None,
    agentapi_exe: str | None = None,
    runner: Any = subprocess.run,
    message_id: str | None = None,
    env: Any = None,
    **_unused: Any,
) -> dict[str, Any]:
    """Send a phone reply into ONE Antigravity conversation via ``agentapi``.

    ``conversation_id`` comes from routing. Only when there is none at all is a new
    conversation started. A failed send is held for that conversation, never redirected.
    """
    clean = text.strip()
    if not clean:
        return {"delivered": False, "reason": "empty_message"}

    def queue(reason: str) -> dict[str, Any]:
        return _queue_for(
            "antigravity",
            text=clean,
            input_kind=input_kind,
            message_id=message_id,
            conversation_id=conversation_id,
            config_path=config_path,
            reason=reason,
        )

    prefix = _build_agentapi_prefix(agentapi_exe)
    if not prefix:
        return queue("agentapi_not_found")
    if not antigravity_agentapi_env_present(env):
        return queue("agentapi_env_missing")

    prompt = _build_phone_prompt(clean, input_kind)
    if conversation_id:
        argv = [*prefix, "send-message", "--title=Telbox Reply", conversation_id, prompt]
        target = "conversation"
    else:
        argv = [*prefix, "new-conversation", f"--title=Telbox: {clean[:48].replace(chr(10), ' ')}", prompt]
        target = "new_chat"
    routing.set_state("antigravity", message_id or "", "given", config_path=config_path)
    try:
        proc = runner(argv, capture_output=True, text=True, timeout=15, check=False)
    except subprocess.TimeoutExpired:
        # It may have been delivered. Holding it too could run the instruction twice, so
        # the owner is told instead ("may not have arrived").
        return {"delivered": True, "target": target, "conversation_id": conversation_id, "uncertain": True}
    except (OSError, subprocess.SubprocessError):
        return queue("agentapi_failed")
    if _agentapi_succeeded(proc):
        return {"delivered": True, "target": target, "conversation_id": conversation_id}
    return queue("agentapi_failed")


def _spawn_checked_cli(
    argv: list[str],
    prompt: str,
    cwd: Path | None = None,
    spawner: Any = subprocess.Popen,
    *,
    check_seconds: float = 4.0,
    sleep: Any = time.sleep,
) -> tuple[bool, str | None]:
    """Start a detached CLI run and watch it briefly. A run that exits with an error right
    away (``claude`` not signed in: "Not logged in") is a failed delivery, not a delivered one.

    Returns (started, reason the run failed). Output goes to a private temp file that is
    read only for that reason's first line. The prompt goes in on stdin, so the owner's words
    never show in the computer's process list.
    """
    out_fd, out_name = tempfile.mkstemp(prefix="telbox-resume-", suffix=".log")
    try:
        restrict_fd(out_fd)
        try:
            with tempfile.TemporaryFile() as stdin:
                stdin.write(prompt.encode("utf-8"))
                stdin.seek(0)
                proc = spawner(
                    argv,
                    cwd=str(cwd) if cwd and cwd.is_dir() else None,
                    stdin=stdin,
                    stdout=out_fd,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
        except OSError as exc:
            return False, type(exc).__name__
        poll = getattr(proc, "poll", None)
        if not callable(poll):
            return True, None
        waited = 0.0
        while waited < check_seconds:
            code = poll()
            if code is not None:
                if code == 0:
                    return True, None
                try:
                    with open(out_name, encoding="utf-8", errors="replace") as fh:
                        first = next((ln.strip() for ln in fh if ln.strip()), "")
                except OSError:
                    first = ""
                detail = re.sub(r"[^\w .,:'/-]+", " ", first).strip()[:80]
                return False, detail or f"exit {code}"
            sleep(0.25)
            waited += 0.25
        return True, None
    finally:
        with contextlib.suppress(OSError):
            os.close(out_fd)
        with contextlib.suppress(OSError):
            os.unlink(out_name)


def conversation_is_working(host: str, conversation_id: str | None, config_path: Path | None) -> bool:
    """Whether the host's hooks report ``conversation_id`` mid-turn (active and fresh)."""
    return rewake.conversation_is_working(host, conversation_id, config_path)


def deliver_to_claude(
    *,
    text: str,
    input_kind: str,
    conversation_id: str | None,
    config_path: Path | None = None,
    workspace_dir: Path | None = None,
    message_id: str | None = None,
    claude_exe: str | None = None,
    spawner: Any = subprocess.Popen,
    surface: str | None = None,
    spawn_check_seconds: float = 4.0,
    **_unused: Any,
) -> dict[str, Any]:
    """Get a phone reply into one Claude Code session, in the window it is open in.

    - Working right now: held for its own Stop hook when the turn ends.
    - Idle with a rewake waiter (armed at the end of its last turn): held, and the waiter
      wakes that window with it at once.
    - Idle in the desktop app (or any non-terminal window) with no waiter: held for its
      next turn. A headless ``--resume`` there would run unseen and, with the standalone
      ``claude`` signed out, fail with "Not logged in" and lose the reply (2026-12-02).
    - Idle in a terminal: woken with ``claude --resume <session> -p``; a run that fails at
      once is held instead and the phone is told why.
    """
    clean = text.strip()
    if not clean:
        return {"delivered": False, "reason": "empty_message"}

    def hold(reason: str, **extra: Any) -> dict[str, Any]:
        out = _queue_for(
            "claude",
            text=clean,
            input_kind=input_kind,
            message_id=message_id,
            conversation_id=conversation_id,
            config_path=config_path,
            reason=reason,
        )
        return {**out, **extra}

    if conversation_is_working("claude", conversation_id, config_path):
        return hold("conversation_busy")
    if conversation_id and rewake.has_live_rewake("claude", conversation_id, config_path=config_path):
        return hold("rewake_waiter", target="rewake")
    where = surface if surface is not None else rewake.claude_session_surface(conversation_id, config_path=config_path)
    if conversation_id and not rewake.headless_resume_reaches(where):
        return hold("session_window_idle", surface=where)
    exe = claude_exe or _find_cli_binary(
        "TELBOX_CLAUDE_EXE",
        "claude",
        [
            Path.home() / ".local" / "bin" / "claude",
            Path("/opt/homebrew/bin/claude"),
            Path("/usr/local/bin/claude"),
        ],
    )
    if not exe:
        return hold("claude_not_found")
    prompt = _build_phone_prompt(clean, input_kind)
    # A new chat gets its ID here: only its own turn may say that the reply is done.
    session = conversation_id or str(uuid4())
    argv = [exe, "--resume" if conversation_id else "--session-id", session, "-p"]
    # Claude Code finds a session only from the folder it belongs to, not from the relay's.
    folder = rewake.claude_session_folder(conversation_id) or workspace_dir
    routing.set_state("claude", message_id or "", "given", config_path=config_path)
    started, failure = _spawn_checked_cli(
        argv, prompt, cwd=folder, spawner=spawner, check_seconds=spawn_check_seconds
    )
    if not started:
        return hold("claude_resume_failed", detail=failure)
    return {
        "delivered": True,
        "target": "conversation" if conversation_id else "new_chat",
        "conversation_id": session,
    }


def codex_worker_lock(chat: str, config_path: Path | None) -> Path:
    return _relay_lock_path("codex", config_path, f"chat-{hashlib.sha256(chat.encode()).hexdigest()[:16]}")


def codex_worker_entries(config_path: Path | None) -> list[dict[str, Any]]:
    """The saved replies that are a worker's to go on with."""
    return [e for e in routing.unfinished("codex", config_path=config_path) if e["state"] not in ("new", "handed")]


def start_codex_workers(config_path: Path | None, spawner: Any = None) -> None:
    """One process for each Codex chat with saved messages (``codex_turn``) gives them to Codex in
    their order. It outlives this one: a turn must not stop because the window that ran the relay
    was closed. A chat whose worker still runs needs none: it looks again before it ends."""
    for chat in dict.fromkeys(routing.codex_chat(entry) for entry in codex_worker_entries(config_path)):
        if not _is_held(codex_worker_lock(chat, config_path)):
            (spawner or subprocess.Popen)(
                [sys.executable, "-m", "telbox_coding_bridge.codex_turn", chat, str(config_path or "")],
                cwd=str(Path(__file__).resolve().parents[1]),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )


def deliver_to_codex(
    *,
    text: str,
    input_kind: str,
    conversation_id: str | None,
    config_path: Path | None = None,
    message_id: str | None = None,
    spawner: Any = None,
) -> dict[str, Any]:
    """Leave the saved reply to its chat's worker, which tells the phone what became of it."""
    if not routing.set_state("codex", message_id or "", "ready", conv=conversation_id, config_path=config_path):
        return {"delivered": False, "reason": "reply_no_longer_pending", "conversation_id": conversation_id}
    try:
        start_codex_workers(config_path, spawner)
    except OSError:
        return _queue_for(
            "codex",
            text=text,
            input_kind=input_kind,
            message_id=message_id,
            conversation_id=conversation_id,
            config_path=config_path,
            reason="codex_not_started",
        )
    return {"delivered": True, "target": "starting", "conversation_id": conversation_id}


def deliver_inbound_to_host(
    *,
    host_kind: str,
    text: str,
    input_kind: str,
    conversation_id: str | None,
    config_path: Path | None = None,
    workspace_dir: Path | None = None,
    message_id: str | None = None,
) -> dict[str, Any]:
    """Deliver one routed phone reply to ``conversation_id`` on ``host_kind``."""
    norm = (host_kind or "generic").strip().lower()
    common: dict[str, Any] = {
        "text": text,
        "input_kind": input_kind,
        "conversation_id": conversation_id,
        "config_path": config_path,
        "message_id": message_id,
    }
    if norm == "antigravity":
        return deliver_to_antigravity(**common)
    if norm == "claude":
        return deliver_to_claude(workspace_dir=workspace_dir, **common)
    if norm == "codex":
        return deliver_to_codex(**common)
    clean = text.strip()
    if not clean:
        return {"delivered": False, "reason": "empty_message"}
    return _queue_for(norm, reason="hook_host", **{**common, "text": clean})


class CodexRolloutTailer:
    """Watches ``~/.codex/sessions/**/*.jsonl`` so Codex streams live steps without PreToolUse hooks."""

    def __init__(
        self,
        *,
        sessions_root: Path | None = None,
        config_path: Path | None = None,
    ) -> None:
        self.sessions_root = sessions_root or (Path.home() / ".codex" / "sessions")
        self.config_path = config_path
        self._active_file: Path | None = None
        self._offset = 0
        self._bootstrapped = False
        self._session_id: str | None = None

    def poll_new_events(self) -> int:
        if not self.sessions_root.is_dir():
            return 0
        now = time.time()
        try:
            recent = [
                p
                for p in self.sessions_root.rglob("*.jsonl")
                if (now - p.stat().st_mtime) <= 90.0
            ]
        except OSError:
            return 0
        if not recent:
            self._bootstrapped = True
            return 0
        recent.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        newest = recent[0]

        if self._active_file != newest:
            self._active_file = newest
            try:
                with newest.open("r", encoding="utf-8", errors="replace") as fh:
                    first = fh.readline()
                if first.strip():
                    meta = describe_codex_rollout_event(json.loads(first))
                    if meta and meta.get("event") == "session_meta":
                        self._session_id = routing.clean_id(meta.get("session_id"))
                        routing.note_active_conversation("codex", self._session_id, config_path=self.config_path)
                # On initial attach to an existing file, seek to EOF so historical turns aren't replayed.
                # An older chat that runs again: only its end (such a file can be over 1 GB).
                size = newest.stat().st_size
                self._offset = size if not self._bootstrapped else max(0, size - 65536)
            except (OSError, json.JSONDecodeError):
                self._offset = 0
            self._bootstrapped = True

        count = 0
        try:
            size = newest.stat().st_size
            if size < self._offset:
                self._offset = 0
            if size == self._offset:
                return 0
            with newest.open("rb") as fh:
                fh.seek(self._offset)
                chunk = fh.read()
                self._offset = fh.tell()
        except OSError:
            return 0

        for raw_line in chunk.decode("utf-8", errors="replace").splitlines():
            if not raw_line.strip():
                continue
            try:
                parsed = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if not isinstance(parsed, dict):
                continue
            ev = describe_codex_rollout_event(parsed)
            if not ev:
                continue
            if ev["event"] == "session_meta":
                self._session_id = routing.clean_id(ev.get("session_id"))
                routing.note_active_conversation("codex", self._session_id, config_path=self.config_path)
            else:
                record_live_activity(
                    state=ev["event"],
                    kind=str(ev.get("kind") or "thinking"),
                    status_text=str(ev.get("status_text") or ""),
                    conversation_id=self._session_id,
                    turn=ev.get("turn"),
                    host="codex",
                    config_path=self.config_path,
                    # When it happened: an older chat's last lines are read again, and the end of
                    # one turn must not count for a reply that the next turn took.
                    now=routing._timestamp(parsed.get("timestamp")),
                )
                count += 1
        return count


def save_message(
    host_kind: str, message: dict[str, Any], config_path: Path | None, account_generation: str | None = None
) -> dict[str, Any] | None:
    """Save one owner message here before anything is done with it. None: another process has it.
    A write that fails raises: the message is then still on the server."""
    kind = str(message.get("content_type") or "text")
    # A voice note still transcribing or an attachment has no text; it is consumed on the
    # server all the same, so it is passed on as a placeholder rather than dropped.
    text = str(message.get("text") or "").strip() or f"[{kind} message from the phone with no text]"
    message = {**message, "content_type": kind, "text": text}
    mid = str(message.get("message_id") or "").strip()
    claimed = routing.claim_message(
        host_kind, mid, config_path=config_path, message=message, account_generation=account_generation
    )
    return message if claimed else None


def handle_owner_message(
    *,
    host_kind: str,
    message: dict[str, Any],
    coord: CheckinCoordinator,
    bot_id: str,
    cfg: Any,
    config_path: Path | None,
    workspace_dir: Path | None,
    delivery_fn: Any = None,
    account_generation: str | None = None,
) -> dict[str, Any] | None:
    """Route one saved message and act on it. Returns None if the owner signed out meanwhile.

    Shared by the background relay and by a check-in waiting with no relay running, so a
    reply is routed the same way whoever reads it first. A write that fails raises: the message
    is then saved here for the next read to go on with.
    """
    mid, kind, text = str(message["message_id"]).strip(), message["content_type"], message["text"]
    start_new_chat = cfg.inbound_wake_mode == "new_chat" and not message.get("again") and not (
        host_kind in ("codex", "claude") and message.get("reply_to_message_id")
    )
    conv: str | None = None
    route_kind, route_reason = "error", "routing failed"
    held = {"text": text, "input_kind": kind, "message_id": mid, "config_path": config_path}
    try:
        if message.get("again"):  # held for its chat before: it goes there, whatever was posted since
            route = routing.Route("conversation", "was held for this conversation", conversation_id=message["conv"])
        else:
            route = routing.route_inbound(host_kind, message, config_path=config_path)
        conv, route_kind, route_reason = route.conversation_id, route.kind, route.reason
        wake_mode = cfg.inbound_wake_mode
        if host_kind == "antigravity":
            workspace_dir = routing.conversation_workspace(host_kind, conv, config_path=config_path)
            if workspace_dir is not None:
                cfg = load_config(config_path, workspace_dir=workspace_dir, host=host_kind)
                wake_mode = cfg.inbound_wake_mode
            start_new_chat = wake_mode == "new_chat" and not (message.get("reply_to_message_id") or message.get("again"))
        else:
            routing.mark_engaged(host_kind, conv, config_path=config_path)
        to_waiter = (
            route.kind == "waiter"
            and route.waiter_id is not None
            and routing.post_to_waiter(
                host_kind, route.waiter_id, message, config_path=config_path, account_generation=account_generation
            )
        )
        if route.kind == "waiter" and not to_waiter:
            route_kind, route_reason = "conversation", "the check-in stopped waiting; its conversation"
        if route_kind != "waiter" and start_new_chat:
            conv = None  # this owner wants every unsolicited reply to start a new chat
        if to_waiter:
            outcome: dict[str, Any] = {"delivered": True, "target": "waiter", "conversation_id": conv}
        elif route_kind == "held":
            if host_kind == "claude":
                raw_quote = str(message.get("reply_to_message_id") or "").strip() or None
                outcome = _queue_for(
                    host_kind, conversation_id=None, reason="claude_origin_unknown", reply_to_message_id=raw_quote, **held
                )
            else:
                reason = "codex_origin_unknown" if host_kind == "codex" else "antigravity_origin_unknown"
                outcome = {"delivered": True, "target": "hook_queue", "reason": reason}
        elif routing.is_late(message):
            outcome = {
                **_queue_for(host_kind, conversation_id=conv, reason="too_late", **held),
                "detail": routing.late_words(message),
            }
        elif wake_mode == "when_waiting":
            outcome = _queue_for(host_kind, conversation_id=conv, reason="wake_mode_when_waiting", **held)
        elif stuck := _hand_over_earlier(
            host_kind=host_kind, conversation_id=conv, coord=coord, bot_id=bot_id, cfg=cfg,
            config_path=config_path, workspace_dir=workspace_dir, delivery_fn=delivery_fn,
        ):
            outcome = _queue_for(host_kind, conversation_id=conv, reason=stuck, **held)
        else:
            if host_kind == "codex":
                routing.set_state(host_kind, mid, "new", conv=conv, new_chat=start_new_chat, config_path=config_path)
            deliver = delivery_fn or functools.partial(
                deliver_inbound_to_host, host_kind=host_kind, workspace_dir=workspace_dir
            )
            outcome = deliver(conversation_id=conv, **held)
    except Exception:
        # Whatever failed, hold the message for its conversation rather than lose it.
        outcome = _queue_for(
            host_kind, conversation_id=conv, reason="codex_not_started" if host_kind == "codex" else "delivery_error", **held
        )
    if account_generation is not None and account_generation != routing.codex_account_generation(config_path):
        return None
    outcome = {"message_id": mid, "text": text, "route": route_kind, "route_reason": route_reason, **outcome}
    if outcome.get("delivered"):
        report_outcome(host_kind, coord, bot_id, cfg, outcome, kind, config_path)
        if kind == "voice" and not message.get("again"):
            with contextlib.suppress(Exception):  # cosmetic; the reply itself is already placed
                coord._post_note(bot_id, f'Voice command received: "{text[:200]}"')
    if outcome.get("reason") == "codex_origin_unknown":
        routing.set_state(host_kind, mid, None, config_path=config_path)
    elif outcome.get("target") != "starting":
        routing.settle(host_kind, mid, config_path=config_path)
    return outcome


def _from_journal(entry: dict[str, Any]) -> dict[str, Any]:
    return {**entry, "content_type": entry["input_kind"]}


def _hand_over_earlier(*, host_kind: str, conversation_id: str | None, config_path: Path | None, **common: Any) -> str | None:
    """A message reaches its chat only after the ones before it: those still held for this chat go
    first. Returns why one is held again: then what follows it waits behind it. (Codex has a worker
    for each chat, which keeps the order.)"""
    stuck: str | None = None
    if host_kind == "codex" or conversation_id is None:
        return None
    for entry in routing.take_back(host_kind, conversation_id=conversation_id, config_path=config_path):
        if stuck:
            _queue_for(
                host_kind, text=entry["text"], input_kind=entry["input_kind"], message_id=entry["message_id"],
                conversation_id=conversation_id, config_path=config_path, reason=stuck,
            )
            continue
        out = handle_owner_message(
            host_kind=host_kind, message=_from_journal(entry), config_path=config_path, **common
        ) or {}
        if out.get("target") in _HELD_TARGETS and out.get("reason") != "too_late":
            stuck = str(out["reason"])
    return stuck


def _go_on(**common: Any) -> list[dict[str, Any]]:
    """What an earlier process saved and did not finish comes before anything newer."""
    host_kind, config_path = common["host_kind"], common["config_path"]
    handled = []
    for entry in routing.unfinished(host_kind, config_path=config_path):
        out = None
        if entry["state"] == "new":
            out = handle_owner_message(message=_from_journal(entry), **common)
        elif host_kind != "codex" or entry["state"] == "handed":  # it was on its way when that process ended
            out = {
                "delivered": True, "uncertain": True, "target": "conversation",
                "message_id": entry["message_id"], "text": entry["text"], "conversation_id": entry["conv"],
            }
            report_outcome(host_kind, common["coord"], common["bot_id"], common["cfg"], out, entry["input_kind"], config_path)
            routing.settle(host_kind, entry["message_id"], config_path=config_path)
        if out is not None:
            handled.append(out)
    if host_kind == "codex":
        with contextlib.suppress(OSError):  # its files were just deleted by an update: the next version starts them
            start_codex_workers(config_path)
    return handled


def report_outcome(
    host_kind: str,
    coord: CheckinCoordinator,
    bot_id: str,
    cfg: Any,
    outcome: dict[str, Any],
    kind: str,
    config_path: Path | None,
) -> None:
    """Tell the phone what became of a reply: "read" once a session has it, plain words when
    nothing will start by itself."""
    if reached_session(outcome):
        # Read receipts do not depend on live activity: "read" is the owner's only sign
        # that a reply was taken (2026-12-02: with live activity off, nothing ever said read).
        if host_kind == "antigravity":
            routing.mark_engaged(host_kind, outcome.get("conversation_id"), config_path=config_path)
        routing.confirm_reply(
            host_kind, outcome["message_id"], running=outcome.get("running"), config_path=config_path
        )
    with contextlib.suppress(Exception):  # they stay owed; the next read of the chat sends them
        send_read_receipts(host_kind, coord, bot_id, config_path)
    with contextlib.suppress(Exception):  # cosmetic; the reply itself is already placed
        _acknowledge(host_kind, coord, bot_id, cfg, outcome, kind, config_path)


# Delivered here means only "held for a session": it is read when that session takes it
# (routing.drain_replies owes the receipt then; for "starting", codex_turn does).
_HELD_TARGETS = frozenset({"hook_queue", "rewake", "starting"})


def reached_session(outcome: dict[str, Any]) -> bool:
    """Whether a session took the reply now (a waiting check-in, a started or sent-to chat)."""
    return (
        bool(outcome.get("delivered"))
        and outcome.get("target") not in _HELD_TARGETS
        and not outcome.get("uncertain")
    )


def _receipt_retryable(code: Any) -> bool:
    """Offline, rate limited or a server error: try again at the next read of the chat."""
    text = str(code or "")
    return text in ("rate_limited", "group_rate_limited", "network_error", "http_429") or text.startswith("http_5")


def send_read_receipts(
    host_kind: str, coord: CheckinCoordinator, bot_id: str, config_path: Path | None
) -> int:
    """Mark every reply a session has taken as read on the phone. Returns how many were sent.

    Receipts that could not be sent (offline, rate limited) stay owed for the next read of the
    chat. One the server refuses for any other reason is dropped, so it cannot repeat forever.
    """
    owed = routing.take_read_receipts(host_kind, config_path=config_path)
    sent = 0
    try:
        for start in range(0, len(owed), 50):
            batch = owed[start : start + 50]
            res = coord.ack_messages(bot_id, batch, status="read")
            if not res.get("supported") and _receipt_retryable(res.get("code")):
                break
            sent = start + len(batch)
    finally:
        if sent < len(owed):
            routing.owe_read_receipts(host_kind, owed[sent:], config_path=config_path)
    return sent


def send_owed_notices(host_kind: str, coord: CheckinCoordinator, bot_id: str, config_path: Path | None) -> bool:
    """Say what Telbox could not take before. The same word sent twice is one message (its id is
    made from what it says). False: Telbox still cannot take it."""
    for mid, notice in routing.owed_notices(host_kind, config_path=config_path).items():
        if _receipt_retryable(coord._post_note(bot_id, **notice)):
            return False
        routing.notice_sent(host_kind, mid, notice["text"], config_path=config_path)
    return True


def _delivery_notice(outcome: dict[str, Any], name: str) -> tuple[str | None, str] | None:
    """When a reply waits for its owner: the state the phone goes by, and the words the owner reads.
    None when it goes on by itself. The states are a contract with the server and both apps
    (tests/fixtures/bot-voice-call/delivery_notice.json); nothing may depend on the words. Words
    without a state are a plain message: what happened is none of the three."""
    if outcome.get("uncertain"):
        return "unsure", f"{name} did not confirm that it got this. If nothing happens, send it again."
    reason = str(outcome.get("reason") or "")
    if reason == "too_late":
        return "not_started", str(outcome["detail"])
    why = re.sub(r"[^\w .,:'/-]+", " ", str(outcome.get("detail") or "")).strip()[:80]
    why = f" ({why})" if why else ""
    words = {
        "session_window_idle": f"Not started yet. That chat is resting on your computer. "
        f"Send anything there and {name} reads this first.",
        "wake_mode_when_waiting": f"Not started. {name} is set to take phone messages only while it waits for your answer.",
        "claude_resume_failed": f"Not started. {name} could not open that chat{why}. "
        "This is saved, and the chat reads it the next time it runs.",
        "codex_not_started": f"Not started. {name} could not open that chat. Open it on your computer and send this there.",
        "codex_waiting": f"Not started yet. {name} takes this when that chat is free. "
        "If the chat is stopped, open it on your computer to go on.",
        "codex_unsure": f"{name} did not confirm that it got this. Look in that chat on your computer, "
        "and send it again if it is not there.",
        "codex_turn_failed": f"{name} stopped before it finished{why}. Open that chat on your computer to go on.",
        "codex_quiet": f"{name} has gone quiet. It may be waiting for your OK on your computer. Open that chat to check.",
        "codex_needs_owner": f"{name} went on without a step that needs your OK. "
        "Open that chat on your computer and ask for it again.",
        **dict.fromkeys(
            ("antigravity_origin_unknown", "claude_origin_unknown", "codex_origin_unknown"),
            f"{name} could not find the chat that sent this card. "
            "Ask for a new check-in from that chat, then reply to the new card.",
        ),
        **dict.fromkeys(
            ("claude_not_found", "agentapi_not_found", "agentapi_env_missing", "agentapi_failed", "delivery_error"),
            f"Not started. {name} could not be reached. This is saved, and the chat reads it the next time it runs.",
        ),
    }.get(reason)
    states = {"codex_unsure": "unsure", "codex_turn_failed": "stopped", "codex_needs_owner": None, "codex_quiet": None}
    return (states.get(reason, "not_started"), words) if words else None


def _acknowledge(
    host_kind: str,
    coord: CheckinCoordinator,
    bot_id: str,
    cfg: Any,
    outcome: dict[str, Any],
    kind: str,
    config_path: Path | None,
) -> None:
    mid, conv, target = outcome["message_id"], outcome.get("conversation_id"), outcome.get("target")
    notice = _delivery_notice(outcome, coord.bot_name)
    if notice:
        # Bad news rings the phone once. That Codex holds the message and will take it is not bad news.
        note = {
            "text": notice[1], "delivery_notice": notice[0], "about": mid, "silent": outcome.get("reason") == "codex_waiting",
        }
        with contextlib.suppress(OSError):  # a full disk: say it all the same
            routing.owe_notice(host_kind, mid, note, config_path=config_path)
        if not _receipt_retryable(coord._post_note(bot_id, **note)):
            routing.notice_sent(host_kind, mid, note["text"], config_path=config_path)
    # Two kinds of held reply go on by themselves: the chat's own hook takes them at once.
    waits = target in _HELD_TARGETS and target != "rewake" and outcome.get("reason") != "conversation_busy"
    if outcome.get("uncertain"):
        return
    if waits and (host_kind == "codex" or not conv):
        return  # no hook will hand it over, so nothing would ever complete it
    if not cfg.live_activity_for(host_kind):
        if conv and target not in (*_HELD_TARGETS, "waiter"):
            # Not shown on the phone, but the next message must know that this chat is at work.
            record_live_activity(state="active", conversation_id=conv, host=host_kind, config_path=config_path)
        return
    arrival_rx, completion_rx = classify_inbound_reaction(outcome["text"], input_kind=kind)
    if not waits:  # a reply no session has yet must not look like work
        coord.react_message(bot_id, mid, emoji=arrival_rx)
    title = antigravity_conversation_title(conv) if host_kind == "antigravity" else None
    record_live_activity(
        # With no conversation yet (a new chat) nothing would ever end a "working" record, and
        # the phone would say "thinking" for 15 min. The conversation's own hooks report its
        # work; only the reaction is pending. A reply handed to a waiting check-in or approval
        # is that conversation's to report (its hooks run once it resumes); recording "working"
        # here would outlive a turn the reply ended ("done"), with nothing left to clear it.
        state="active" if conv and target not in (*_HELD_TARGETS, "waiter") else "pending_only",
        kind="thinking",
        status_text=f"🧭 Got your note · {title}" if title else f"🧭 Got your note · waking {coord.bot_name}...",
        conversation_id=conv,
        pending_inbound_message_id=mid,
        pending_arrival_emoji=arrival_rx,
        pending_completion_emoji=completion_rx,
        host=host_kind,
        config_path=config_path,
    )


@contextlib.contextmanager
def _only_reader(host_kind: str, config_path: Path | None) -> Iterator[bool]:
    """Reading a chat, saving what was read and moving the position belong together: one process of
    a host at a time. False: another one is at it."""
    path = _relay_lock_path(host_kind, config_path, "read")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as fh:
        try:
            filelock.lock(fh, blocking=False)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            filelock.unlock(fh)


def _took_nothing(err: RemoteMCPError) -> bool:
    """The read never reached the server, or the server refused it."""
    return isinstance(err.__cause__, urllib.error.URLError) or 0 < err.status < 500


def _find_lost(
    host_kind: str, coord: CheckinCoordinator, bot_id: str, since: float, until: float, lost: dict[str, str | None],
    config_path: Path | None,
) -> bool:
    """Add to ``lost`` the messages a cut off read may have taken. False: look again later."""
    try:
        out = coord.updates_since(bot_id, since - CLOCKS_DIFFER_SECONDS, all_readers=True)
    except RemoteMCPError:
        return False
    if out["has_more"]:
        return False
    for msg in out["messages"]:
        if (
            msg.get("sender_kind") == "owner" and not msg.get("action_response")
            # Later than that and not a moment old: another computer read it in the usual way.
            and not until < (routing._timestamp(msg.get("created_at")) or until) < time.time() - CLOCKS_DIFFER_SECONDS
            and not routing.was_claimed(host_kind, msg["message_id"], config_path=config_path)
        ):
            lost.setdefault(msg["message_id"], str(msg.get("sender_user_id")))
    return True


def _settle_lost(
    host_kind: str, coord: CheckinCoordinator, bot_id: str, lost: dict[str, str | None], config_path: Path | None
) -> None:
    """Nobody can tell whether the owner's other computer has one of the ``lost`` messages, so none is
    started here. One that it reacted to is in good hands; of all others the owner hears once.

    ``lost``: each message with its sender, and with None once Telbox said that nobody reacted to it.
    Every answer is on disk, so when Telbox stops answering the next read goes on from there."""
    for message_id, owner_id in list(lost.items()):
        if owner_id is None:
            continue
        settled = coord.is_settled(bot_id, message_id, owner_id)
        if settled is None:
            return
        lost[message_id] = None
        if settled:
            del lost[message_id]
        _note_read(config_path, bot_id, lost=lost)
    if lost:
        newest = list(lost)[-1]
        what, them = ("this", "it") if len(lost) == 1 else (f"this and {len(lost) - 1} earlier", "them")
        routing.owe_notice(host_kind, newest, {
            "text": f"{coord.bot_name} did not confirm that it got {what}. "
            f"Look on your other computer, if you have one, before you send {them} again.",
            "delivery_notice": "unsure", "about": newest, "silent": False,
        }, config_path=config_path)
        lost.clear()
        _note_read(config_path, bot_id, lost=lost)


def read_chat(
    read: Callable[[], dict[str, Any]],
    *,
    host_kind: str,
    coord: CheckinCoordinator,
    bot_id: str,
    cfg: Any,
    config_path: Path | None,
    workspace_dir: Path | None,
    delivery_fn: Any = None,
    account_generation: str | None = None,
) -> list[dict[str, Any]] | None:
    """One read of the bot's chat. ``read()`` asks the server for what nobody was given yet.

    That it is being read is on disk before the server is asked, and all messages are saved here
    before anything is done with one. When the answer or its saving fails, a later read looks what
    was in it (``_find_lost``), and the one after that goes on with it (``_settle_lost``).
    Returns what was done with each message, or None while another process reads the chat.
    """
    common: dict[str, Any] = {
        "host_kind": host_kind, "coord": coord, "bot_id": bot_id, "cfg": cfg, "config_path": config_path,
        "workspace_dir": workspace_dir, "delivery_fn": delivery_fn, "account_generation": account_generation,
    }
    with _only_reader(host_kind, config_path) as mine:
        if not mine:
            return None
        handled = _go_on(**common)
        cursors, reads = _read_state(config_path)
        last = reads.get(bot_id) or {}
        lost = dict(last.get("lost") or {})
        with contextlib.suppress(Exception):  # all of it stays owed; the next read of the chat goes on with it
            send_read_receipts(host_kind, coord, bot_id, config_path)
            _settle_lost(host_kind, coord, bot_id, lost, config_path)
            send_owed_notices(host_kind, coord, bot_id, config_path)
        known, now = bot_id in cursors, time.time()
        since = float(last.get("since") or now - (0.0 if known else FIRST_READ_LOOKS_BACK_SECONDS))
        until = last.get("until")
        if shutil.disk_usage(inbound_state_path(config_path).parent).free < ROOM_FOR_A_READ:
            raise OSError(errno.ENOSPC, "No room to save what the phone sends")
        _note_read(config_path, bot_id, known=known, since=since, until=now + READ_LASTS_SECONDS)
        try:
            # The first read on this computer: the chat's history was written before the plugin ran.
            res = read() if known else coord.updates_since(bot_id, since)
        except RemoteMCPError as err:
            if _took_nothing(err):
                _note_read(config_path, bot_id, known=known, until=until)
            raise
        fresh = [
            saved for msg in res.get("messages") or [] if isinstance(msg, dict) and msg.get("sender_kind") == "owner"
            and (saved := save_message(host_kind, msg, config_path, account_generation))
        ]
        if account_generation is None or account_generation == routing.codex_account_generation(config_path):
            more = res.get("has_more")
            if until and until < time.time() and not more:
                found = _find_lost(host_kind, coord, bot_id, since, until, lost, config_path)
                until = None if found else time.time() + READ_LASTS_SECONDS  # a look takes messages too
            # What is still to be read can be lost with the next read.
            _note_read(config_path, bot_id, since=since if until or more else now, until=until, lost=lost)
        for msg in fresh:
            out = handle_owner_message(message=msg, **common)
            if out is not None:
                handled.append(out)
        return handled


def _relay_lock_path(host_kind: str, config_path: Path | None, role: str) -> Path:
    cfg_file = config_path or default_config_path()
    tag = re.sub(r"[^a-z0-9_-]+", "", (host_kind or "").strip().lower()) or "generic"
    return cfg_file.parent / (f"relay-{tag}.lock" if role == "inbound" else f"relay-{tag}-{role}.lock")


def relay_leader_alive(host_kind: str, config_path: Path | None = None) -> bool:
    """True while some process holds the inbound relay for ``host_kind``."""
    return _is_held(_relay_lock_path(host_kind, config_path, "inbound"))


def _version_in(path: Path) -> tuple[int, ...]:
    """The plugin version the last holder wrote into its lock file. Before 0.1.17: none, ``()``."""
    try:
        words = path.read_text(encoding="utf-8").split()
    except OSError:
        return ()
    return _version(words[1]) if len(words) > 1 else ()


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def _is_held(path: Path) -> bool:
    if not filelock.SUPPORTED:
        return False
    if not path.is_file():
        return False
    try:
        with path.open("a+") as fh:
            try:
                filelock.lock(fh, blocking=False)
            except OSError:
                return True
            filelock.unlock(fh)
            return False
    except OSError:
        return False


class _ClientCache:
    """One MCP session per relay: a fresh client per call re-ran initialize every time."""

    def __init__(self, config_path: Path | None, transport: Any) -> None:
        self._config_path = config_path
        self._transport = transport
        self._client: TelboxMCPClient | None = None
        self._token: str | None = None

    def get(self, cfg: Any) -> TelboxMCPClient:
        token = cfg.effective_access_token()
        if self._client is None or token != self._token:
            self._client = TelboxMCPClient(cfg, config_path=self._config_path, transport=self._transport)
            self._token = token
        else:
            self._client.config = cfg
        return self._client


def _cached_bot_id(cfg: Any, coord: CheckinCoordinator) -> str | None:
    """The saved bot id, only while it is ACTIVE. A pending bot has no chat to read; reading
    it failed, dropped the cache, and the next poll registered again, every ~10 s."""
    key = f"{cfg.api_base_url}|{coord.brand.key}|{coord.bot_name.lower()}"
    cached = cfg.host_bots.get(key)
    if isinstance(cached, dict) and cached.get("bot_id") and cached.get("status", "active") == "active":
        return str(cached["bot_id"])
    return None


# The per-app, per-owner read budget refills once per 10 s. Two idle hosts
# sharing it can each hold a request for 24 s. Updates wake it immediately.
LONG_POLL_SECONDS = 24
SHORT_POLL_SECONDS = 10.5


class InboundReplyRelay:
    """The one reader of phone replies for a host: claims, routes and delivers each."""

    def __init__(
        self,
        *,
        host_kind: str = "antigravity",
        workspace_dir: Path | str | None = None,
        config_path: Path | None = None,
        remote_transport: Any = None,
        delivery_fn: Any = None,
        poll_interval_seconds: float = SHORT_POLL_SECONDS,
    ) -> None:
        self.host_kind = host_kind
        self.workspace_dir = Path(workspace_dir) if workspace_dir else None
        self.config_path = config_path
        self._clients = _ClientCache(config_path, remote_transport)
        self._delivery_fn = delivery_fn
        self._poll_interval = poll_interval_seconds
        self._long_poll_supported = True
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run_loop, name="telbox-inbound-relay", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def poll_once(self, *, use_long_poll: bool = False) -> list[dict[str, Any]]:
        """One read of new owner messages; returns what was done with each."""
        account_generation = None
        if self.host_kind == "codex":
            account_generation, cfg = routing.codex_account_config(self.config_path, workspace_dir=self.workspace_dir)
        else:
            cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host_kind)
        if not cfg.effective_access_token():
            return []
        client = self._clients.get(cfg)
        coord = CheckinCoordinator(client, host=self.host_kind)
        bot_id = _cached_bot_id(cfg, coord)
        if not bot_id:
            reg = coord.ensure_bot()
            if reg.get("status") != "active":
                return []
            bot_id = str(reg["bot_id"])

        def read() -> dict[str, Any]:
            args: dict[str, Any] = {"bot_id": bot_id, "limit": 20}
            if self._long_poll_supported:
                # Always wait_for_bot_updates, even for a short poll (timeout 0): unlike
                # get_bot_updates it holds a voice note until its transcription exists, so a
                # spoken reply never reaches the agent as an empty message.
                try:
                    return client.call_tool(
                        "wait_for_bot_updates",
                        {**args, "timeout_seconds": LONG_POLL_SECONDS if use_long_poll else 0},
                        timeout=LONG_POLL_SECONDS + 8 if use_long_poll else 15.0,
                    )
                except RemoteMCPError as err:
                    if err.code != "unknown_tool":
                        raise
                    self._long_poll_supported = False
            return client.call_tool("get_bot_updates", args)  # a server too old to have wait_for_bot_updates

        try:
            return read_chat(
                read,
                host_kind=self.host_kind,
                coord=coord,
                bot_id=bot_id,
                cfg=cfg,
                config_path=self.config_path,
                workspace_dir=self.workspace_dir,
                delivery_fn=self._delivery_fn,
                account_generation=account_generation,
            ) or []
        except RemoteMCPError as err:
            if err.code in ("bot_not_found", "bot_revoked", "bot_chat_unavailable"):
                key = f"{cfg.api_base_url}|{coord.brand.key}|{coord.bot_name.lower()}"
                if cfg.host_bots.pop(key, None) is not None:
                    with contextlib.suppress(OSError):
                        save_config(cfg, self.config_path)
                return []
            raise

    def _card_wait_live(self) -> bool:
        try:
            return routing.has_waiters(self.host_kind, config_path=self.config_path)
        except Exception:
            return False  # the relay loop must outlive an unreadable routing file

    def _run_loop(self) -> None:
        backoff = RATE_LIMIT_BACKOFF_SECONDS
        limited = 0  # rate limits in a row
        while not self._stop.is_set():
            started = time.monotonic()
            delay = self._poll_interval
            try:
                handled = self.poll_once(use_long_poll=True)
            except Exception as error:
                if isinstance(error, RemoteMCPError) and _is_rate_limited(error):
                    limited += 1
                    if limited <= CARD_WAIT_QUICK_RETRIES and self._card_wait_live():
                        # A check-in or approval is blocked on the owner's reply: read again soon.
                        delay = card_wait_retry_seconds(limited)
                    else:
                        delay = max(delay, backoff)
                        backoff = min(60.0, backoff * 2)
            else:
                backoff = RATE_LIMIT_BACKOFF_SECONDS
                limited = 0
                if self._long_poll_supported:
                    # Empty early returns (including signed-out or pending bots)
                    # must not spin. A real reply can be followed by another.
                    delay = 0.4 if handled else max(0.4, delay - (time.monotonic() - started))
            self._stop.wait(delay)


# Live activity is leased presence (docs/architecture/bot-live-activity.md): one call when the
# label changes, a keepalive before the lease lapses, idle when every conversation is done.
# No status bubbles, no heartbeat. The server's activity budget (1,200/h per bot, shared
# with read receipts and reactions) is never approached: <= 720 label changes/h worst case,
# 180 keepalives/h, and nothing at all while idle.
ACTIVITY_LEASE_SECONDS = 60
ACTIVITY_KEEPALIVE_SECONDS = 20.0
ACTIVITY_LABEL_MIN_INTERVAL_SECONDS = 5.0
RATE_LIMIT_BACKOFF_SECONDS = 15.0


class LiveActivityRelay:
    """Mirrors the host's activity onto the phone as a leased presence label ("Running tests"),
    replaced when the step changes and cleared with idle when every conversation stops."""

    def __init__(
        self,
        *,
        host_kind: str = "antigravity",
        config_path: Path | None = None,
        workspace_dir: Path | str | None = None,
        tick_seconds: float = 0.5,
        remote_transport: Any = None,
        codex_sessions_root: Path | None = None,
        clock: Any = time.monotonic,
    ) -> None:
        self.host_kind = host_kind
        self.config_path = config_path
        self.workspace_dir = workspace_dir
        self._tick = tick_seconds
        self._clients = _ClientCache(config_path, remote_transport)
        self._clock = clock
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._was_active = False
        self._last_label: str | None = None
        self._last_sent_at = -1e9
        self._backoff_until = -1e9
        self._codex_tailer = (
            CodexRolloutTailer(sessions_root=codex_sessions_root, config_path=config_path)
            if host_kind.strip().lower() == "codex"
            else None
        )

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run_loop, name="telbox-activity-relay", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _refused(self, out: dict[str, Any], now_m: float) -> dict[str, Any]:
        code = str(out.get("code") or "")
        self._backoff_until = now_m + (60.0 if code == "unknown_tool" else RATE_LIMIT_BACKOFF_SECONDS)
        return {"action": "refused", "code": code}

    def tick_once(self) -> dict[str, Any]:
        now_m = self._clock()
        if now_m < self._backoff_until:
            return {"action": "backoff"}
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host_kind)
        if not cfg.effective_access_token():
            return {"action": "disabled"}
        coord = CheckinCoordinator(self._clients.get(cfg), host=self.host_kind)
        bot_id = _cached_bot_id(cfg, coord)
        # A session took a held reply: say "read" now, not at the end of the relay's long poll.
        if bot_id and routing.owes_read_receipts(self.host_kind, config_path=self.config_path):
            send_read_receipts(self.host_kind, coord, bot_id, self.config_path)
            if routing.owes_read_receipts(self.host_kind, config_path=self.config_path):
                self._backoff_until = now_m + RATE_LIMIT_BACKOFF_SECONDS
        if not cfg.live_activity_for(self.host_kind):
            return {"action": "disabled"}
        if self._codex_tailer is not None:
            self._codex_tailer.poll_new_events()

        act = load_live_activity(self.config_path, host=self.host_kind)
        if not bot_id:
            return {"action": "no_bot"}

        active = act.get("state") == "active"
        if active and self.host_kind == "antigravity":
            conversation = act.get("conversation_id")
            workspace = routing.conversation_workspace(self.host_kind, conversation, config_path=self.config_path)
            active = (
                workspace is not None
                and routing.is_engaged(self.host_kind, conversation, config_path=self.config_path)
                and load_config(self.config_path, workspace_dir=workspace, host=self.host_kind).antigravity_activity_enabled
            )
        if active:
            show_detail = cfg.activity_detail and self.host_kind != "antigravity"
            label = activity_label(act.get("status_text"), detail=show_detail)
            since = now_m - self._last_sent_at
            changed = label != self._last_label
            if not (
                (changed and since >= ACTIVITY_LABEL_MIN_INTERVAL_SECONDS)
                or since >= ACTIVITY_KEEPALIVE_SECONDS
            ):
                return {"action": "throttled"}
            out = coord.update_activity(bot_id, kind="thinking", label=label, ttl_seconds=ACTIVITY_LEASE_SECONDS)
            if not out.get("supported"):
                return self._refused(out, now_m)
            self._was_active = True
            self._last_label = label
            self._last_sent_at = now_m
            return {"action": "updated" if changed else "keepalive", "label": label}

        # Only replies their conversation has acted on are done.
        armed = [p for p in act.get("pending_reactions") or [] if p.get("armed")]
        if not (self._was_active or armed):
            return {"action": "idle"}
        if self._was_active:
            out = coord.update_activity(bot_id, kind="idle")
            if not out.get("supported"):
                return self._refused(out, now_m)
        for entry in armed:
            if self.host_kind == "antigravity":
                workspace = routing.conversation_workspace(
                    self.host_kind, entry.get("conversation_id"), config_path=self.config_path
                )
                if workspace is not None and not load_config(
                    self.config_path, workspace_dir=workspace, host=self.host_kind
                ).antigravity_activity_enabled:
                    continue
            mid = str(entry.get("message_id") or "").strip()
            arrival_rx = str(entry.get("arrival_emoji") or "👀").strip()
            completion_rx = entry.get("completion_emoji")
            if mid and isinstance(completion_rx, str) and completion_rx.strip() and completion_rx.strip() != arrival_rx:
                coord.react_message(bot_id, mid, emoji=completion_rx.strip(), remove_emoji=arrival_rx)
        clear_pending_reactions(
            [str(p.get("message_id")) for p in armed], host=self.host_kind, config_path=self.config_path
        )
        self._was_active = False
        self._last_label = None
        return {"action": "cleared"}

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick_once()
            except Exception:
                pass
            self._stop.wait(self._tick)


class BackgroundRelaySupervisor:
    """Runs the host's relays in exactly one process each.

    Two independent leaders: the ACTIVITY relay needs only the network, so any process of
    the host may run it; the INBOUND relay must be able to deliver (Antigravity hands the
    language-server address only to its sidecar), so only a capable process may hold it.
    Splitting them is what keeps "thinking…" alive even when no capable process runs.

    The newest plugin leads: a newer process holds a second lock (``<role>-next``) for as long
    as it wants the lead, and an older leader that sees it lets go. A leader whose own files a
    plugin update deleted stops for good.
    """

    def __init__(
        self,
        *,
        host_kind: str = "generic",
        workspace_dir: Path | str | None = None,
        config_path: Path | None = None,
    ) -> None:
        self.host_kind = (host_kind or "generic").strip().lower()
        self.workspace_dir = workspace_dir
        self.config_path = config_path
        self._version = __version__
        self._started_at = time.time()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._locks: dict[str, Any] = {}
        self._relays: dict[str, InboundReplyRelay | LiveActivityRelay] = {}

    @property
    def is_leader(self) -> bool:
        return "inbound" in self._locks

    @property
    def runs_activity(self) -> bool:
        return "activity" in self._locks

    def _lock_file_path(self, role: str = "inbound") -> Path:
        return _relay_lock_path(self.host_kind, self.config_path, role)

    def _try_lock(self, role: str) -> bool:
        if role in self._locks:
            return True
        path = self._lock_file_path(role)
        fh = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fh = path.open("a+", encoding="utf-8")
            os.chmod(path, 0o600)
            filelock.lock(fh, blocking=False)
            with contextlib.suppress(OSError):
                fh.seek(0)
                fh.truncate()
                fh.write(f"{os.getpid()} {self._version}\n")
                fh.flush()
            self._locks[role] = fh
            return True
        except OSError:
            if fh is not None:
                with contextlib.suppress(OSError):
                    fh.close()
            return False

    def try_acquire_leadership(self) -> bool:
        """Inbound leadership: only for a process that can deliver for this host."""
        if not relay_can_lead(self.host_kind):
            return False
        return self._try_lock("inbound")

    def try_acquire_activity(self) -> bool:
        return self._try_lock("activity")

    def _let_go(self, role: str) -> None:
        relay = self._relays.pop(role, None)
        if relay is not None:
            relay.stop()
        fh = self._locks.pop(role, None)
        if fh is not None:
            filelock.unlock(fh)
            with contextlib.suppress(OSError):
                fh.close()

    def _newer_wants(self, role: str) -> bool:
        path = self._lock_file_path(f"{role}-next")
        return _version_in(path) > _version(self._version) and _is_held(path)

    def _ensure_running(self) -> None:
        for role, acquire, relay in (
            ("activity", self.try_acquire_activity, LiveActivityRelay),
            ("inbound", self.try_acquire_leadership, InboundReplyRelay),
        ):
            if self._newer_wants(role):
                self._let_go(role)
            elif acquire():
                self._let_go(f"{role}-next")
                if role not in self._relays:
                    self._relays[role] = relay(
                        host_kind=self.host_kind, workspace_dir=self.workspace_dir, config_path=self.config_path
                    )
                    self._relays[role].start()
            elif (role == "activity" or relay_can_lead(self.host_kind)) and (
                _version_in(self._lock_file_path(role)) < _version(self._version)
            ):
                if self._try_lock(f"{role}-next") and role == "inbound":
                    self._pick_up_parked()

    def _pick_up_parked(self) -> None:
        """A relay from before 0.1.17 cannot be asked to let go, and it parks every Codex reply.
        Give Codex the ones parked from now on. Older ones stay parked: their moment has passed."""
        if self.host_kind != "codex" or _version_in(self._lock_file_path("inbound")):
            return
        if load_config(self.config_path, host="codex").inbound_wake_mode == "when_waiting":
            return  # the owner wants replies held
        routing.take_back("codex", since=self._started_at, config_path=self.config_path)
        with contextlib.suppress(OSError):
            start_codex_workers(self.config_path)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._ensure_running()
        self._thread = threading.Thread(target=self._watch_loop, name=f"telbox-leader-{self.host_kind}", daemon=True)
        self._thread.start()

    def _watch_loop(self) -> None:
        while not self._stop.wait(4.0):
            if not Path(__file__).is_file():
                break
            self._ensure_running()
        for role in list(self._locks):
            self._let_go(role)

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=6.0)
        for role in list(self._locks):
            self._let_go(role)


def _script_safe_json(value: Any) -> str:
    """JSON for inlining in a <script> block: `</script>` and `<!--` cannot close it."""
    return (
        json.dumps(value)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_sidecar_html(token: str) -> bytes:
    raw = _load_app_html()
    boot_flags = (
        "<script>"
        "window.__TELBOX_SIDECAR_MODE__=true;"
        f"window.__TELBOX_SIDECAR_TOKEN__={_script_safe_json(token)};"
        "</script>"
    )
    injected = raw.replace("<head>", f"<head>\n  {boot_flags}", 1)
    return injected.encode("utf-8")


_SIDECAR_ALLOWED_TOOLS = frozenset(
    {
        "telbox_status",
        "telbox_app_start_device_auth",
        "telbox_app_poll_device_auth",
        "telbox_app_open_browser",
        "telbox_app_save_token",
        "telbox_app_register_client",
        "telbox_app_set_preferences",
        "telbox_app_send_test_ping",
        "telbox_app_logout",
    }
)
_LOCAL_HOSTNAMES = frozenset({"127.0.0.1", "localhost", "::1", "[::1]"})


def _extract_hostname_from_host_header(raw_host: str) -> str:
    clean = raw_host.strip().lower()
    if not clean:
        return ""
    if clean.startswith("["):
        end = clean.find("]")
        return clean[: end + 1] if end != -1 else clean
    return clean.split(":", 1)[0]


def create_sidecar_http_server(
    *,
    host_kind: str = "antigravity",
    workspace_dir: Path | str | None = None,
    port: int | None = None,
    expected_token: str | None = None,
    bridge_server: LocalBridgeMCPServer | None = None,
) -> ThreadingHTTPServer:
    env_port = os.environ.get("ANTIGRAVITY_SIDECAR_WEB_PORT", "").strip()
    bind_port = port if port is not None else (int(env_port) if env_port.isdigit() else 8000)
    # Never run open: with no host-provided token, mint one for this process. The panel
    # receives it in its own same-origin page load (below); other origins cannot read it.
    auth_tok = (expected_token if expected_token is not None else _resolve_sidecar_token()) or secrets.token_urlsafe(32)
    mcp_srv = bridge_server or LocalBridgeMCPServer(host=host_kind, workspace_dir=workspace_dir)

    class SidecarHandler(BaseHTTPRequestHandler):
        """Loopback-only panel server.

        Threat model: any web page the user opens can send requests to 127.0.0.1, and
        DNS rebinding can make a page's own origin resolve here. Before this, the server
        sent `Access-Control-Allow-Origin: *`, served every request when no token was
        set, and wrote the real token into `GET /` for anyone to read, so a page could
        save its own Telbox account into the bridge and have its messages relayed into
        the IDE. Now: the Host header must be this loopback port (defeats rebinding),
        cross-site requests are refused (Origin / Sec-Fetch-Site), no CORS headers are
        sent (a cross-origin page can neither read a response nor pass a preflight),
        and every state-changing call needs the token plus a JSON body.
        """

        def log_message(self, _format: str, *_args: Any) -> None:
            return

        def _allowed_hosts(self) -> set[str]:
            real_port = self.server.server_address[1]
            return {f"127.0.0.1:{real_port}", f"localhost:{real_port}", f"[::1]:{real_port}"}

        def _host_ok(self) -> bool:
            return (self.headers.get("Host") or "").strip().lower() in self._allowed_hosts()

        def _not_cross_site(self) -> bool:
            site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
            if site in ("cross-site", "same-site"):
                return False
            origin = (self.headers.get("Origin") or "").strip().lower()
            if origin and origin != "null":
                return origin.split("://", 1)[-1] in self._allowed_hosts()
            # Opaque `Origin: null` (sandboxed frame, data: URL) is not this panel.
            return origin != "null"

        def _send(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def _check_local_origin(self) -> bool:
            """Codex's hostname/origin guard, kept as a second layer under `_host_ok`."""
            host_hdr = self.headers.get("Host") or ""
            if host_hdr and _extract_hostname_from_host_header(host_hdr) not in _LOCAL_HOSTNAMES:
                return False
            sec_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
            if sec_site == "cross-site":
                return False
            origin = (self.headers.get("Origin") or "").strip()
            if origin and origin.lower() != "null":
                parsed_origin = urllib.parse.urlsplit(origin)
                if parsed_origin.scheme in ("http", "https") and (
                    (parsed_origin.hostname or "").lower() not in _LOCAL_HOSTNAMES
                ):
                    return False
            return True

        def _token_matches(self, query_params: dict[str, list[str]]) -> bool:
            hdr = (self.headers.get("X-Sidecar-Token") or "").strip()
            q = (query_params.get("token") or [""])[0].strip()
            return any(c and hmac.compare_digest(c, auth_tok) for c in (hdr, q))

        def _authorized(self, query_params: dict[str, list[str]]) -> bool:
            return self._host_ok() and self._not_cross_site() and self._token_matches(query_params)

        def _refuse(self, status: int, code: str) -> None:
            self._send(status, "application/json; charset=utf-8", json.dumps({"error": code}).encode("utf-8"))

        def do_OPTIONS(self) -> None:  # noqa: N802
            # No Access-Control-Allow-* headers: a cross-origin preflight fails.
            self._send(204, "text/plain; charset=utf-8", b"")

        def do_GET(self) -> None:  # noqa: N802
            if not self._host_ok():
                self._refuse(421, "misdirected_host")
                return
            parsed = urllib.parse.urlsplit(self.path)
            if parsed.path in ("/", "/ui.html", "/index.html"):
                if not self._not_cross_site():
                    self._refuse(403, "cross_site")
                    return
                # Only the real token is ever written into the page, never a caller-supplied
                # string (that was a reflected-XSS sink).
                self._send(200, "text/html; charset=utf-8", render_sidecar_html(auth_tok))
                return
            if parsed.path == "/preload.js":
                self._send(200, "application/javascript; charset=utf-8", b"// Telbox AI Sidecar Preload\n")
                return
            if parsed.path == "/healthz":
                self._send(200, "application/json; charset=utf-8", b'{"ok":true}')
                return
            self._send(404, "text/plain; charset=utf-8", b"Not Found")

        def do_POST(self) -> None:  # noqa: N802
            if not self._check_local_origin():
                self._send(403, "application/json; charset=utf-8", b'{"error":"forbidden_origin"}')
                return
            parsed = urllib.parse.urlsplit(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if not self._authorized(qs):
                self._refuse(401, "unauthorized")
                return
            if not parsed.path.endswith("/api/dispatch"):
                self._refuse(404, "not_found")
                return
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json":
                # A form or text/plain POST is what a page can send without a preflight.
                self._refuse(415, "json_required")
                return
            length = min(1024 * 1024, max(0, int(self.headers.get("Content-Length") or "0")))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
                if not isinstance(body, dict):
                    body = {}
            except (json.JSONDecodeError, UnicodeDecodeError):
                body = {}
            tool_name = str(body.get("name") or "")
            if tool_name not in _SIDECAR_ALLOWED_TOOLS:
                self._send(403, "application/json; charset=utf-8", b'{"error":"tool_not_allowed"}')
                return
            tool_args = body.get("arguments") if isinstance(body.get("arguments"), dict) else {}
            res = mcp_srv._dispatch_tool(tool_name, tool_args)
            status = 400 if res.get("isError") else 200
            self._send(status, "application/json; charset=utf-8", json.dumps(res).encode("utf-8"))

    return ThreadingHTTPServer(("127.0.0.1", bind_port), SidecarHandler)


def serve_sidecar(*, host: str = "antigravity", workspace_dir: Path | str | None = None) -> int:
    supervisor = BackgroundRelaySupervisor(host_kind=host, workspace_dir=workspace_dir)
    supervisor.start()
    httpd = create_sidecar_http_server(host_kind=host, workspace_dir=workspace_dir)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        supervisor.stop()
        httpd.server_close()
    return 0
