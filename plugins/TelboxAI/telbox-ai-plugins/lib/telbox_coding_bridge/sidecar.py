"""Sidecar HTTP server + universal multi-host inbound reply & live activity relays."""

from __future__ import annotations

import contextlib
import hmac
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from telbox_coding_bridge import filelock

from telbox_coding_bridge.activity import (
    activity_label,
    classify_inbound_reaction,
    clear_pending_reactions,
    describe_codex_rollout_event,
    load_live_activity,
    record_live_activity,
)
from telbox_coding_bridge.checkin import CheckinCoordinator, _is_rate_limited
from telbox_coding_bridge import rewake, routing
from telbox_coding_bridge.config import (
    default_config_path,
    inbound_state_path,
    load_config,
    restrict_fd,
    save_config,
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


def _load_inbound_state(config_path: Path | None = None) -> dict[str, Any]:
    path = inbound_state_path(config_path)
    try:
        loaded = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        loaded = {}
    cursors = loaded.get("cursors") if isinstance(loaded, dict) else None
    return {"cursors": cursors if isinstance(cursors, dict) else {}}


def _save_inbound_state(state: dict[str, Any], config_path: Path | None = None) -> None:
    path = inbound_state_path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".inbound-", suffix=".tmp", dir=str(path.parent))
    try:
        restrict_fd(fd)
        os.write(fd, encoded)
        os.close(fd)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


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
    """The reply is already consumed on the server, so a delivery that cannot run now
    is held for that same conversation and handed over at its next hook. Never dropped."""
    saved = routing.enqueue_reply(
        host,
        text=text,
        input_kind=input_kind,
        message_id=message_id,
        conversation_id=conversation_id,
        config_path=config_path,
        require_codex_journal=True,
        reply_to_message_id=reply_to_message_id,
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


def _start_codex_turn(
    argv: list[str],
    prompt: str,
    expected_thread: str | None,
    cwd: Path | None,
    spawner: Any,
    timeout: float,
) -> str | None:
    """Return the thread ID after Codex begins responding in the requested chat."""
    with tempfile.TemporaryFile() as stdin:
        stdin.write(prompt.encode("utf-8"))
        stdin.seek(0)
        try:
            proc = spawner(
                argv,
                cwd=str(cwd) if cwd and cwd.is_dir() else None,
                stdin=stdin,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError:
            return None

    started: queue.SimpleQueue[str | None] = queue.SimpleQueue()

    def read_events() -> None:
        thread_id = None
        turn_started = False
        accepted = False
        try:
            with proc.stdout as events:
                for line in events:
                    if accepted:
                        continue  # Drain the pipe until Codex exits.
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(event, dict):
                        continue
                    kind = event.get("type")
                    if kind == "thread.started":
                        thread_id = routing.clean_id(event.get("thread_id"))
                        if expected_thread and thread_id != expected_thread:
                            return
                    elif kind == "turn.started":
                        turn_started = True
                    elif kind == "turn.failed":
                        return
                    elif turn_started and thread_id:
                        item = event.get("item")
                        model_activity = (
                            kind in ("item.started", "item.completed")
                            and isinstance(item, dict)
                            and item.get("type") in (
                                "agent_message", "reasoning", "command_execution", "file_change",
                                "mcp_tool_call", "web_search",
                            )
                        )
                        # Startup emits turn.started even when credentials or model
                        # configuration cause the run to fail before any model response.
                        if kind == "turn.completed" or model_activity:
                            accepted = True
                            started.put(thread_id)
        finally:
            if not accepted:
                started.put(None)
            proc.wait()

    reader = threading.Thread(target=read_events, name="telbox-codex-events", daemon=True)
    reader.start()
    try:
        accepted_thread = started.get(timeout=timeout)
    except queue.Empty:
        # After a timeout, the child may have accepted input just before termination.
        # Keep that reply in the journal as uncertain rather than offering a replay.
        with contextlib.suppress(ProcessLookupError):
            proc.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=1)
        raise TimeoutError("Codex turn did not confirm delivery in time") from None
    if accepted_thread is None and proc.poll() is None:
        with contextlib.suppress(ProcessLookupError):
            proc.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=1)
    return accepted_thread


def _spawn_checked_cli(
    argv: list[str],
    cwd: Path | None = None,
    spawner: Any = subprocess.Popen,
    *,
    check_seconds: float = 4.0,
    sleep: Any = time.sleep,
) -> tuple[bool, str | None]:
    """Start a detached CLI run and watch it briefly. A run that exits with an error right
    away (``claude`` not signed in: "Not logged in") is a failed delivery, not a delivered one.

    Returns (started, reason the run failed). Output goes to a private temp file that is
    read only for that reason's first line.
    """
    out_fd, out_name = tempfile.mkstemp(prefix="telbox-resume-", suffix=".log")
    try:
        restrict_fd(out_fd)
        try:
            proc = spawner(
                argv,
                cwd=str(cwd) if cwd and cwd.is_dir() else None,
                stdin=subprocess.DEVNULL,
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
    argv = [exe, "--resume", conversation_id, "-p", prompt] if conversation_id else [exe, "-p", prompt]
    started, failure = _spawn_checked_cli(argv, cwd=workspace_dir, spawner=spawner, check_seconds=spawn_check_seconds)
    if not started:
        return hold("claude_resume_failed", detail=failure)
    return {
        "delivered": True,
        "target": "conversation" if conversation_id else "new_chat",
        "conversation_id": conversation_id,
    }


def deliver_to_codex(
    *,
    text: str,
    input_kind: str,
    conversation_id: str | None,
    config_path: Path | None = None,
    workspace_dir: Path | None = None,
    message_id: str | None = None,
    codex_exe: str | None = None,
    spawner: Any = subprocess.Popen,
    start_timeout: float = 20.0,
    **_unused: Any,
) -> dict[str, Any]:
    """Wake the requested Codex chat, retaining the reply if it cannot start."""
    clean = text.strip()
    if not clean:
        return {"delivered": False, "reason": "empty_message"}
    desktop_codex = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    exe = codex_exe or _find_cli_binary(
        "TELBOX_CODEX_EXE",
        str(desktop_codex) if desktop_codex.is_file() else "codex",
        [
            desktop_codex,
            Path.home() / ".local" / "bin" / "codex",
            Path("/opt/homebrew/bin/codex"),
            Path("/usr/local/bin/codex"),
            Path("/Applications/Codex.app/Contents/Resources/codex"),
        ],
    )
    if exe:
        resume = ["resume", conversation_id] if conversation_id else []
        # --json and '-' are supported in both exec and exec resume. Supply the
        # reply through stdin so it does not appear in the process arguments.
        model = os.environ.get("TELBOX_CODEX_MODEL", "").strip()
        model_args = ["--model", model] if model else []
        argv = [exe, "exec", *resume, "--json", *model_args, "-"]

        def spawn_pending(*args: Any, **kwargs: Any) -> Any:
            if not message_id:
                return spawner(*args, **kwargs)
            with routing.pending_codex_launch(message_id, config_path) as pending:
                if not pending:
                    raise OSError("The pending Codex reply was cleared")
                return spawner(*args, **kwargs)

        try:
            started_thread = _start_codex_turn(
                argv, _build_phone_prompt(clean, input_kind), conversation_id,
                workspace_dir, spawn_pending, start_timeout
            )
        except TimeoutError:
            return {
                "delivered": True, "target": "hook_queue", "reason": "codex_turn_interrupted",
                "conversation_id": conversation_id, "uncertain": True,
            }
        if started_thread:
            return {
                "delivered": True,
                "target": "conversation" if conversation_id else "new_chat",
                "conversation_id": started_thread,
            }
    return _queue_for(
        "codex",
        text=clean,
        input_kind=input_kind,
        message_id=message_id,
        conversation_id=conversation_id,
        config_path=config_path,
        reason="codex_turn_unconfirmed" if exe else "codex_not_found",
    )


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
        return deliver_to_codex(workspace_dir=workspace_dir, **common)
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
                # On initial attach to an existing file, seek to EOF so historical turns aren't replayed
                self._offset = newest.stat().st_size if not self._bootstrapped else 0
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
            elif ev["event"] == "active":
                record_live_activity(
                    state="active",
                    kind=str(ev.get("kind") or "thinking"),
                    status_text=str(ev.get("status_text") or ""),
                    conversation_id=self._session_id,
                    host="codex",
                    config_path=self.config_path,
                )
                count += 1
            elif ev["event"] == "idle":
                record_live_activity(
                    state="idle",
                    conversation_id=self._session_id,
                    host="codex",
                    config_path=self.config_path,
                )
                count += 1
        return count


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
    """Claim one owner message, route it, act on it. Returns None if another process had it.

    Shared by the background relay and by a check-in waiting with no relay running, so a
    reply is routed the same way whoever reads it first.
    """
    mid = str(message.get("message_id") or "").strip()
    kind = str(message.get("content_type") or "text")
    # A voice note still transcribing or an attachment has no text; it is consumed on the
    # server all the same, so it is passed on as a placeholder rather than dropped.
    text = str(message.get("text") or "").strip() or f"[{kind} message from the phone with no text]"
    if not mid:
        return None
    route = None
    codex_reply = None
    start_new_chat = cfg.inbound_wake_mode == "new_chat" and not (
        host_kind in ("codex", "claude") and message.get("reply_to_message_id")
    )
    if host_kind == "codex":
        route = routing.route_inbound(host_kind, message, config_path=config_path)
        target = route.conversation_id
        if route.kind != "waiter" and start_new_chat:
            target = None
        codex_reply = {"message_id": mid, "content_type": kind, "text": text, "conv": target}
    if not routing.claim_message(
        host_kind, mid, config_path=config_path, codex_reply=codex_reply, account_generation=account_generation
    ):
        return None

    conv: str | None = None
    route_kind, route_reason = "error", "routing failed"
    try:
        if route is None:
            route = routing.route_inbound(host_kind, message, config_path=config_path)
        conv, route_kind, route_reason = route.conversation_id, route.kind, route.reason
        wake_mode = cfg.inbound_wake_mode
        if host_kind == "antigravity":
            workspace_dir = routing.conversation_workspace(host_kind, conv, config_path=config_path)
            if workspace_dir is not None:
                cfg = load_config(config_path, workspace_dir=workspace_dir, host=host_kind)
                wake_mode = cfg.inbound_wake_mode
            start_new_chat = wake_mode == "new_chat" and not message.get("reply_to_message_id")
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
                    host_kind,
                    text=text,
                    input_kind=kind,
                    message_id=mid,
                    conversation_id=None,
                    config_path=config_path,
                    reason="claude_origin_unknown",
                    reply_to_message_id=raw_quote,
                )
            else:
                reason = "codex_origin_unknown" if host_kind == "codex" else "antigravity_origin_unknown"
                outcome = {"delivered": True, "target": "hook_queue", "reason": reason}
        elif wake_mode == "when_waiting":
            outcome = _queue_for(
                host_kind,
                text=text,
                input_kind=kind,
                message_id=mid,
                conversation_id=conv,
                config_path=config_path,
                reason="wake_mode_when_waiting",
            )
        elif delivery_fn is not None:
            outcome = delivery_fn(
                text=text,
                input_kind=kind,
                conversation_id=conv,
                config_path=config_path,
                message_id=mid,
            )
        else:
            outcome = deliver_inbound_to_host(
                host_kind=host_kind,
                text=text,
                input_kind=kind,
                conversation_id=conv,
                config_path=config_path,
                workspace_dir=workspace_dir,
                message_id=mid,
            )
    except Exception:
        # The message is claimed and consumed on the server: whatever failed, hold it
        # for its conversation rather than lose it.
        outcome = _queue_for(
            host_kind,
            text=text,
            input_kind=kind,
            message_id=mid,
            conversation_id=conv,
            config_path=config_path,
            reason="delivery_error",
        )
    if account_generation is not None and account_generation != routing.codex_account_generation(config_path):
        return None
    outcome = {"message_id": mid, "text": text, "route": route_kind, "route_reason": route_reason, **outcome}
    if outcome.get("delivered"):
        if reached_session(outcome):
            # Read receipts do not depend on live activity: "read" is the owner's only sign
            # that a reply was taken (2026-12-02: with live activity off, nothing ever said read).
            if host_kind == "codex":
                routing.confirm_codex_reply(mid, config_path=config_path)
            else:
                if host_kind == "antigravity":
                    routing.mark_engaged(host_kind, conv, config_path=config_path)
                routing.owe_read_receipts(host_kind, [mid], config_path=config_path)
        try:
            send_read_receipts(host_kind, coord, bot_id, config_path)
        except Exception:
            pass  # they stay owed; the next read of the chat sends them
        try:
            if outcome.get("reason") == "antigravity_origin_unknown":
                coord._post_silent_receipt(
                    bot_id,
                    "Antigravity could not find the chat that sent this card. "
                    "Ask for a new check-in from that chat, then reply to the new card.",
                )
            else:
                _acknowledge(host_kind, coord, bot_id, cfg, outcome, kind, config_path)
        except Exception:
            pass  # receipts and reactions are cosmetic; the reply itself is already placed
    return outcome


# Delivered here means only "held for a session": it is read when that session takes it
# (routing.drain_replies owes the receipt then).
_HELD_TARGETS = frozenset({"hook_queue", "rewake"})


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


def _acknowledge(
    host_kind: str,
    coord: CheckinCoordinator,
    bot_id: str,
    cfg: Any,
    outcome: dict[str, Any],
    kind: str,
    config_path: Path | None,
) -> None:
    mid, text, conv = outcome["message_id"], outcome["text"], outcome.get("conversation_id")
    if cfg.live_activity_for(host_kind):
        arrival_rx, completion_rx = classify_inbound_reaction(text, input_kind=kind)
        coord.react_message(bot_id, mid, emoji=arrival_rx)
        if outcome.get("reason") == "conversation_busy":
            line = f"📥 {coord.bot_name} is working · it reads your note when this step ends"
        elif outcome.get("target") == "rewake":
            line = f"🧭 Got your note · waking {coord.bot_name}..."
        elif outcome.get("reason") == "session_window_idle":
            line = f"📥 Held for {coord.bot_name} · that chat is idle on your Mac and reads it at its next turn"
        elif outcome.get("reason") == "claude_resume_failed":
            why = str(outcome.get("detail") or "").strip()
            line = f"⚠️ Could not wake {coord.bot_name}" + (f" ({why})" if why else "") + " · held for that chat's next turn"
        elif outcome.get("reason") == "codex_origin_unknown":
            line = "📥 Reply saved. Open Telbox’s recovery instructions on the computer running Codex."
        elif outcome.get("reason") in ("codex_turn_unconfirmed", "codex_not_found", "codex_turn_interrupted"):
            line = "📥 Reply saved on the computer running Codex. Open Telbox’s recovery instructions there."
        elif outcome.get("reason") == "claude_origin_unknown":
            line = (
                f"📥 Held for {coord.bot_name} · could not match the chat that sent that card yet "
                "(ask for a new check-in from that chat if it is an older card)"
            )
        elif outcome.get("target") == "hook_queue":
            line = f"📥 Held for {coord.bot_name} · delivered when that chat runs next"
        elif outcome.get("target") == "waiter":
            line = "✦ Processing your reply..."
        elif outcome.get("uncertain"):
            line = f"⚠️ {coord.bot_name} did not confirm it got your note; resend if nothing happens"
        else:
            title = antigravity_conversation_title(conv) if host_kind == "antigravity" else None
            line = f"🧭 Got your note · {title}" if title else f"🧭 Got your note · waking {coord.bot_name}..."
        record_live_activity(
            # With no conversation yet (a new chat, a reply held for later) nothing would
            # ever end a "working" record, and the phone would say "thinking" for 15 min.
            # The conversation's own hooks report its work; only the reaction is pending.
            # A reply handed to a waiting check-in or approval is that conversation's to report
            # (its hooks run once it resumes); recording "working" here would outlive a turn
            # the reply ended ("done"), with nothing left to clear it.
            state="active" if conv and outcome.get("target") not in ("hook_queue", "waiter", "rewake") else "pending_only",
            kind="thinking",
            status_text=line,
            conversation_id=conv,
            pending_inbound_message_id=mid,
            pending_arrival_emoji=arrival_rx,
            pending_completion_emoji=completion_rx,
            host=host_kind,
            config_path=config_path,
        )
    if kind == "voice":
        coord._post_silent_receipt(bot_id, f'Voice command received: "{text[:200]}"')


def ensure_bootstrapped(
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
    """First read of this bot's chat on this machine: skip its history once (it was
    written before the plugin ran), but route what the owner sent in the last two minutes.
    Returns None when already bootstrapped. The marker is saved only after the fresh
    messages are handled; a crash in between re-runs this, and claim_message keeps
    those messages from being delivered twice."""
    if host_kind == "codex" and account_generation is None:
        account_generation = routing.codex_account_generation(config_path)
    state = _load_inbound_state(config_path)
    cursors: dict[str, str] = state["cursors"]
    if bot_id in cursors:
        return None
    handled = [
        out
        for msg in coord.bootstrap_updates(bot_id)
        if (
            out := _handle_guarded(
                host_kind=host_kind,
                message=msg,
                coord=coord,
                bot_id=bot_id,
                cfg=cfg,
                config_path=config_path,
                workspace_dir=workspace_dir,
                delivery_fn=delivery_fn,
                account_generation=account_generation,
            )
        )
        is not None
    ]
    if account_generation is None or account_generation == routing.codex_account_generation(config_path):
        cursors[bot_id] = "bootstrapped"
        _save_inbound_state({"cursors": cursors}, config_path)
    return handled


def _handle_guarded(**kwargs: Any) -> dict[str, Any] | None:
    """One message must never stop the rest of a batch the server already consumed."""
    try:
        return handle_owner_message(**kwargs)
    except Exception:
        return None


def _relay_lock_path(host_kind: str, config_path: Path | None, role: str) -> Path:
    cfg_file = config_path or default_config_path()
    tag = re.sub(r"[^a-z0-9_-]+", "", (host_kind or "").strip().lower()) or "generic"
    return cfg_file.parent / (f"relay-{tag}.lock" if role == "inbound" else f"relay-{tag}-{role}.lock")


def relay_leader_alive(host_kind: str, config_path: Path | None = None) -> bool:
    """True while some process holds the inbound relay for ``host_kind``."""
    if not filelock.SUPPORTED:
        return False
    path = _relay_lock_path(host_kind, config_path, "inbound")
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

        boot = ensure_bootstrapped(
            host_kind=self.host_kind,
            coord=coord,
            bot_id=bot_id,
            cfg=cfg,
            config_path=self.config_path,
            workspace_dir=self.workspace_dir,
            delivery_fn=self._delivery_fn,
            account_generation=account_generation,
        )
        if boot is not None:
            return boot
        with contextlib.suppress(Exception):
            send_read_receipts(self.host_kind, coord, bot_id, self.config_path)

        try:
            res: dict[str, Any] | None = None
            if self._long_poll_supported:
                # Always wait_for_bot_updates, even for a short poll (timeout 0): unlike
                # get_bot_updates it holds a voice note until its transcription exists, so a
                # spoken reply never reaches the agent as an empty message.
                try:
                    res = client.call_tool(
                        "wait_for_bot_updates",
                        {"bot_id": bot_id, "timeout_seconds": LONG_POLL_SECONDS if use_long_poll else 0, "limit": 20},
                        timeout=LONG_POLL_SECONDS + 8 if use_long_poll else 15.0,
                    )
                except RemoteMCPError as err:
                    if err.code != "unknown_tool":
                        raise
                    self._long_poll_supported = False
            if res is None:  # a server too old to have wait_for_bot_updates
                res = client.call_tool("get_bot_updates", {"bot_id": bot_id, "limit": 20})
        except RemoteMCPError as err:
            if err.code in ("bot_not_found", "bot_revoked", "bot_chat_unavailable"):
                key = f"{cfg.api_base_url}|{coord.brand.key}|{coord.bot_name.lower()}"
                if cfg.host_bots.pop(key, None) is not None:
                    with contextlib.suppress(OSError):
                        save_config(cfg, self.config_path)
                return []
            raise

        handled: list[dict[str, Any]] = []
        for msg in res.get("messages") or []:
            if not isinstance(msg, dict) or msg.get("sender_kind") != "owner":
                continue
            out = _handle_guarded(
                host_kind=self.host_kind,
                message=msg,
                coord=coord,
                bot_id=bot_id,
                cfg=cfg,
                config_path=self.config_path,
                workspace_dir=self.workspace_dir,
                delivery_fn=self._delivery_fn,
                account_generation=account_generation,
            )
            if out is not None:
                handled.append(out)
        return handled

    def _run_loop(self) -> None:
        backoff = RATE_LIMIT_BACKOFF_SECONDS
        while not self._stop.is_set():
            started = time.monotonic()
            delay = self._poll_interval
            try:
                handled = self.poll_once(use_long_poll=True)
            except Exception as error:
                if isinstance(error, RemoteMCPError) and _is_rate_limited(error):
                    delay = max(delay, backoff)
                    backoff = min(60.0, backoff * 2)
            else:
                backoff = RATE_LIMIT_BACKOFF_SECONDS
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
        if not cfg.effective_access_token() or not cfg.live_activity_for(self.host_kind):
            return {"action": "disabled"}
        if self._codex_tailer is not None:
            self._codex_tailer.poll_new_events()

        act = load_live_activity(self.config_path, host=self.host_kind)
        coord = CheckinCoordinator(self._clients.get(cfg), host=self.host_kind)
        bot_id = _cached_bot_id(cfg, coord)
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

        # Only replies their conversation has acted on are done; a held reply keeps its 👀.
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
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._locks: dict[str, Any] = {}
        self._inbound: InboundReplyRelay | None = None
        self._activity: LiveActivityRelay | None = None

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
            with contextlib.suppress(OSError):  # the pid is informational; the lock is held
                fh.seek(0)
                fh.truncate()
                fh.write(f"{os.getpid()}\n")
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

    def _ensure_running(self) -> None:
        if self.try_acquire_activity() and self._activity is None:
            self._activity = LiveActivityRelay(
                host_kind=self.host_kind,
                workspace_dir=self.workspace_dir,
                config_path=self.config_path,
            )
            self._activity.start()
        if self.try_acquire_leadership() and self._inbound is None:
            self._inbound = InboundReplyRelay(
                host_kind=self.host_kind,
                workspace_dir=self.workspace_dir,
                config_path=self.config_path,
            )
            self._inbound.start()

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._ensure_running()
        self._thread = threading.Thread(target=self._watch_loop, name=f"telbox-leader-{self.host_kind}", daemon=True)
        self._thread.start()

    def _watch_loop(self) -> None:
        while not self._stop.wait(4.0):
            self._ensure_running()

    def stop(self) -> None:
        self._stop.set()
        for relay in (self._activity, self._inbound):
            if relay is not None:
                relay.stop()
        self._activity = None
        self._inbound = None
        for fh in self._locks.values():
            filelock.unlock(fh)
            with contextlib.suppress(OSError):
                fh.close()
        self._locks = {}
        if self._thread is not None:
            self._thread.join(timeout=2.0)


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
