"""Where a phone reply goes: one routing rule shared by every process of a host.

The phone has ONE chat per coding host ("Antigravity", "Claude Code", ...), but the
host runs many conversations at once, subagents included. Every reply from that chat
must reach the conversation the owner is answering, so routing never guesses from
"which conversation fired a hook last" or "which transcript changed last".

The rule, in order:

1. The owner quote-replied to a message (``reply_to_message_id``): it goes to the
   conversation that sent that message, or to the check-in waiting on it.
2. Otherwise it answers the most recent message the plugin posted: a check-in still
   waiting for its answer receives it directly; otherwise it goes to the conversation
   that posted that message.
3. Nothing was ever posted from a known conversation: the host's default (the last
   top-level conversation that ran), and only with no conversation at all, a new one.

State lives in ``routing.<host>.json`` next to the config and is only changed under an
OS file lock, so the sidecar, the MCP server and hook processes agree. A message is
claimed exactly once (``claim_message``) before it is acted on, so two consumers can
never both deliver it, and nothing here ever discards an unread message.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator

from telbox_coding_bridge.config import default_config_path, restrict_fd

from telbox_coding_bridge import filelock

OUTBOUND_KEEP = 200
SEEN_KEEP = 500
QUEUE_KEEP = 50
# Replies a session has taken whose "read" receipt the relay has not sent yet.
READ_RECEIPTS_KEEP = 200
HINT_TTL_SECONDS = 120.0
# A conversation the owner is driving from the phone (a reply reached it, or its agent chose to
# message them) gets automatic end-of-turn posts for this long; every other session stays quiet.
ENGAGED_TTL_SECONDS = 2 * 3600.0
WAITER_GRACE_SECONDS = 30.0

_THREAD_LOCK = threading.Lock()


def _tag(host: str | None) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "", (host or "").strip().lower())
    return clean or "generic"


def routing_path(host: str, config_path: Path | None = None) -> Path:
    return (config_path or default_config_path()).parent / f"routing.{_tag(host)}.json"


def _write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".route-", suffix=".tmp", dir=str(path.parent))
    try:
        restrict_fd(fd)
        os.write(fd, encoded)
        os.close(fd)
        os.replace(tmp_name, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.close(fd)
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


@contextlib.contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Exclusive lock across processes (flock / msvcrt) and threads (in-process lock)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with _THREAD_LOCK:
        lock_file = path.with_name(path.name + ".lock")
        fh = lock_file.open("a+")
        try:
            with contextlib.suppress(OSError):
                os.chmod(lock_file, 0o600)
            filelock.lock(fh)
            try:
                yield
            finally:
                filelock.unlock(fh)
        finally:
            fh.close()


def _empty_state() -> dict[str, Any]:
    return {
        "outbound": [], "hints": {}, "waiters": {}, "seen": [], "queue": [], "last_conversation": None,
        "engaged": {}, "surfaces": {}, "rewake": {}, "read_receipts": [],
    }


def _read_state(path: Path) -> dict[str, Any]:
    state = _empty_state()
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = None
        if isinstance(loaded, dict):
            for key, default in state.items():
                value = loaded.get(key)
                if isinstance(value, type(default)) or (default is None and isinstance(value, str)):
                    state[key] = value
    return state


def _reap_expired_waiters(state: dict[str, Any], now: float) -> None:
    """A waiter whose process died (a hook killed at its timeout) never unregisters. Replies
    that reached its inbox are moved to its conversation's queue instead of stranding."""
    for wid, w in list(state["waiters"].items()):
        if not isinstance(w, dict) or float(w.get("expires", 0)) <= now:
            state["waiters"].pop(wid, None)
            for msg in (w.get("inbox") if isinstance(w, dict) else None) or []:
                if isinstance(msg, dict):
                    state["queue"].append(_queue_entry(msg, w.get("conv")))
    state["queue"] = state["queue"][-QUEUE_KEEP:]


def _import_legacy_queue(host: str, config_path: Path | None, state: dict[str, Any]) -> None:
    """Replies held by the previous plugin version (``queued_replies.<host>.json``)."""
    legacy = (config_path or default_config_path()).parent / f"queued_replies.{_tag(host)}.json"
    if not legacy.is_file():
        return
    try:
        items = json.loads(legacy.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        items = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and str(item.get("text") or "").strip():
            state["queue"].append(
                {
                    "message_id": str(item.get("message_id") or ""),
                    "text": str(item["text"]).strip(),
                    "input_kind": str(item.get("input_kind") or "text"),
                    "conv": None,
                    "queued_at": float(item.get("queued_at") or time.time()),
                }
            )
    with contextlib.suppress(OSError):
        legacy.unlink()


def _update(host: str, config_path: Path | None, fn: Callable[[dict[str, Any]], Any]) -> Any:
    path = routing_path(host, config_path)
    with _locked(path):
        state = _read_state(path)
        _import_legacy_queue(host, config_path, state)
        _reap_expired_waiters(state, time.time())
        result = fn(state)
        _write_json_atomic(path, state)
        return result


def _read(host: str, config_path: Path | None) -> dict[str, Any]:
    path = routing_path(host, config_path)
    with _locked(path):
        return _read_state(path)


# ── conversation identity ────────────────────────────────────────────────────


_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{4,128}$")


def clean_id(raw: Any) -> str | None:
    value = str(raw or "").strip()
    return value if _ID_RE.match(value) else None


def conversation_from_hook(payload: dict[str, Any]) -> tuple[str | None, bool]:
    """(conversation to address, is_top_level) for a hook payload.

    Subagents run as their own conversations under a root. Replies and activity are
    always addressed to the ROOT, the conversation the owner actually sees.
    """
    own = clean_id(
        payload.get("conversationId")
        or payload.get("conversation_id")
        or payload.get("session_id")
        or payload.get("thread-id")
    )
    root = clean_id(payload.get("rootConversationId") or payload.get("root_conversation_id"))
    parent = clean_id(payload.get("parentConversationId") or payload.get("parent_conversation_id"))
    # No id at all (Cursor, some Claude events): nothing marks it a subagent, so it is
    # the top-level conversation. Only an explicit different root/parent makes a subagent.
    top_level = own is None or ((root is None or root == own) and (parent is None or parent == own))
    return (root or own), top_level


def conversation_from_mcp_meta(meta: dict[str, Any], args: dict[str, Any] | None = None) -> str | None:
    """Root conversation of an MCP tool call (Antigravity sends it in ``_meta``)."""
    return clean_id(
        meta.get("antigravity.google/root_conversation_id")
        or meta.get("antigravity.google/conversation_id")
        or (args or {}).get("conversation_id")
    )


def args_fingerprint(args: Any) -> str | None:
    """Stable fingerprint of tool arguments, to pair a hook with the MCP call it saw."""
    if not isinstance(args, dict) or not args:
        return None
    pruned = {k: v for k, v in args.items() if v is not None and k != "conversation_id"}
    try:
        encoded = json.dumps(pruned, sort_keys=True, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:32]


# ── outbound ledger ──────────────────────────────────────────────────────────


def note_tool_call(
    host: str,
    *,
    fingerprint: str | None,
    conversation_id: str | None,
    config_path: Path | None = None,
    now: float | None = None,
) -> None:
    """A hook saw a Telbox tool call from ``conversation_id``.

    Hosts whose MCP calls carry no conversation (Claude Code) bind the message that
    call posts through this: before the call (PreToolUse) it becomes a hint the
    ledger reads at send time; after it (PostToolUse) it binds the posted entry.
    """
    conv = clean_id(conversation_id)
    if not fingerprint or not conv:
        return
    ts = time.time() if now is None else now

    def apply(state: dict[str, Any]) -> None:
        for entry in state["outbound"]:
            if entry.get("fp") == fingerprint and not entry.get("conv"):
                entry["conv"] = conv
        hints = {k: v for k, v in state["hints"].items() if ts - float(v.get("at", 0)) < HINT_TTL_SECONDS}
        hints[fingerprint] = {"conv": conv, "at": ts}
        state["hints"] = dict(list(hints.items())[-50:])

    _update(host, config_path, apply)


def record_outbound(
    host: str,
    *,
    message_id: str | None,
    conversation_id: str | None,
    fingerprint: str | None = None,
    config_path: Path | None = None,
    now: float | None = None,
    engaged: bool = True,
) -> None:
    """Remember that ``message_id`` was posted on behalf of ``conversation_id``.

    ``engaged``: the agent chose to message the owner, so the conversation counts as one the
    owner is using from the phone. Automatic end-of-turn posts pass False.
    """
    mid = clean_id(message_id)
    if not mid:
        return
    ts = time.time() if now is None else now

    def apply(state: dict[str, Any]) -> None:
        conv = clean_id(conversation_id)
        if conv is None and fingerprint:
            hint = state["hints"].get(fingerprint)
            if isinstance(hint, dict) and ts - float(hint.get("at", 0)) < HINT_TTL_SECONDS:
                conv = clean_id(hint.get("conv"))
        outbound = [e for e in state["outbound"] if e.get("mid") != mid]
        outbound.append({"mid": mid, "conv": conv, "fp": fingerprint, "at": ts})
        state["outbound"] = outbound[-OUTBOUND_KEEP:]
        if conv:
            state["last_conversation"] = conv
            if engaged:
                _stamp_engaged(state, conv, ts)

    _update(host, config_path, apply)


def _stamp_engaged(state: dict[str, Any], conv: str, ts: float) -> None:
    engaged = {
        k: v for k, v in state["engaged"].items()
        if isinstance(v, (int, float)) and ts - float(v) < ENGAGED_TTL_SECONDS
    }
    engaged[conv] = ts
    state["engaged"] = engaged


def mark_engaged(
    host: str, conversation_id: str | None, *, config_path: Path | None = None, now: float | None = None
) -> None:
    """The owner is using ``conversation_id`` from the phone (a reply was routed to it)."""
    conv = clean_id(conversation_id)
    if conv is None:
        return
    ts = time.time() if now is None else now
    _update(host, config_path, lambda state: _stamp_engaged(state, conv, ts))


def is_engaged(
    host: str, conversation_id: str | None, *, config_path: Path | None = None, now: float | None = None
) -> bool:
    """Whether the owner used ``conversation_id`` from the phone within ENGAGED_TTL_SECONDS."""
    conv = clean_id(conversation_id)
    if conv is None:
        return False
    stamp = _read(host, config_path)["engaged"].get(conv)
    ts = time.time() if now is None else now
    return isinstance(stamp, (int, float)) and 0 <= ts - float(stamp) < ENGAGED_TTL_SECONDS


def conversation_for_fingerprint(
    host: str, fingerprint: str | None, *, config_path: Path | None = None, now: float | None = None
) -> str | None:
    """The conversation whose tool hook announced this MCP call (``note_tool_call``), if any."""
    if not fingerprint:
        return None
    ts = time.time() if now is None else now
    hint = _read(host, config_path).get("hints", {}).get(fingerprint)
    if isinstance(hint, dict) and ts - float(hint.get("at", 0)) < HINT_TTL_SECONDS:
        return clean_id(hint.get("conv"))
    return None


SURFACES_KEEP = 64


def note_active_conversation(
    host: str,
    conversation_id: str | None,
    *,
    config_path: Path | None = None,
    surface: str | None = None,
) -> None:
    """A top-level conversation ran: the fallback target when nothing was ever posted.

    ``surface`` is the app the conversation runs in (Claude Code's ``CLAUDE_CODE_ENTRYPOINT``:
    ``cli``, ``claude-desktop``, ...). It decides how a phone reply can reach that window.
    """
    conv = clean_id(conversation_id)
    if not conv:
        return
    where = (surface or "").strip().lower()[:40] or None

    def apply(state: dict[str, Any]) -> None:
        state["last_conversation"] = conv
        if where:
            surfaces = {k: v for k, v in state["surfaces"].items() if k != conv and isinstance(v, str)}
            surfaces[conv] = where
            state["surfaces"] = dict(list(surfaces.items())[-SURFACES_KEEP:])

    _update(host, config_path, apply)


def conversation_surface(host: str, conversation_id: str | None, *, config_path: Path | None = None) -> str | None:
    """The app ``conversation_id`` last ran in, as its own hooks reported it (None if unknown)."""
    conv = clean_id(conversation_id)
    if not conv:
        return None
    value = _read(host, config_path)["surfaces"].get(conv)
    return value if isinstance(value, str) and value else None


# ── rewake waiters (a background hook that wakes an idle session for a held reply) ──


def arm_rewake(
    host: str,
    conversation_id: str | None,
    *,
    pid: int,
    until: float,
    config_path: Path | None = None,
) -> str | None:
    """Register the waiter for ``conversation_id``, replacing (and so retiring) any older one."""
    conv = clean_id(conversation_id)
    if conv is None:
        return None
    token = os.urandom(8).hex()

    def apply(state: dict[str, Any]) -> None:
        now = time.time()
        live = {
            k: v for k, v in state["rewake"].items()
            if isinstance(v, dict) and float(v.get("until", 0)) > now and k != conv
        }
        live[conv] = {"token": token, "pid": int(pid), "until": float(until)}
        state["rewake"] = live

    _update(host, config_path, apply)
    return token


def rewake_entry(host: str, conversation_id: str | None, *, config_path: Path | None = None) -> dict[str, Any] | None:
    conv = clean_id(conversation_id)
    if conv is None:
        return None
    entry = _read(host, config_path)["rewake"].get(conv)
    return entry if isinstance(entry, dict) else None


def disarm_rewake(host: str, conversation_id: str | None, token: str | None, *, config_path: Path | None = None) -> None:
    """Remove the waiter registration, only if it is still this waiter's."""
    conv = clean_id(conversation_id)
    if conv is None or not token:
        return

    def apply(state: dict[str, Any]) -> None:
        entry = state["rewake"].get(conv)
        if isinstance(entry, dict) and entry.get("token") == token:
            state["rewake"].pop(conv, None)

    _update(host, config_path, apply)


def has_queued_for(host: str, conversation_id: str | None, *, config_path: Path | None = None) -> bool:
    """Whether a held reply would be handed to ``conversation_id`` (read only)."""
    conv = clean_id(conversation_id)
    queue = _read(host, config_path)["queue"]
    return any(isinstance(q, dict) and (not q.get("conv") or q.get("conv") == conv) for q in queue)


# ── waiters (a check-in or approval blocked on the owner's answer) ──────────


def register_waiter(
    host: str,
    *,
    conversation_id: str | None,
    ttl_seconds: float,
    code: str | None = None,
    config_path: Path | None = None,
    now: float | None = None,
) -> str:
    """A check-in or approval now waits for the owner. ``code`` (an approval's confirmation
    code) addresses it directly: a reply carrying the code reaches it from anywhere."""
    ts = time.time() if now is None else now
    waiter_id = hashlib.sha256(f"{os.getpid()}:{ts}:{threading.get_ident()}:{os.urandom(8).hex()}".encode()).hexdigest()[:24]

    def apply(state: dict[str, Any]) -> None:
        state["waiters"][waiter_id] = {
            "mid": None,
            "conv": clean_id(conversation_id),
            "code": (code or "").strip().upper() or None,
            "created": ts,
            "expires": ts + max(1.0, float(ttl_seconds)) + WAITER_GRACE_SECONDS,
            "inbox": [],
        }

    _update(host, config_path, apply)
    return waiter_id


def attach_waiter_message(
    host: str, waiter_id: str, message_id: str | None, *, config_path: Path | None = None
) -> None:
    mid = clean_id(message_id)

    def apply(state: dict[str, Any]) -> None:
        w = state["waiters"].get(waiter_id)
        if isinstance(w, dict):
            w["mid"] = mid

    _update(host, config_path, apply)


def post_to_waiter(host: str, waiter_id: str, message: dict[str, Any], *, config_path: Path | None = None) -> bool:
    """Hand a reply to a waiter. False if the waiter is gone: the caller delivers it to the
    waiter's conversation instead. Same lock as ``unregister_waiter``, so a reply can
    never land in an inbox that is no longer read."""
    def apply(state: dict[str, Any]) -> bool:
        w = state["waiters"].get(waiter_id)
        if not isinstance(w, dict):
            return False
        w.setdefault("inbox", []).append(message)
        return True

    return bool(_update(host, config_path, apply))


def take_mailbox(
    host: str, waiter_id: str, *, config_path: Path | None = None, take_all: bool = False
) -> list[dict[str, Any]]:
    """Pop the oldest reply (or all of them) from a waiter's inbox."""
    def apply(state: dict[str, Any]) -> list[dict[str, Any]]:
        w = state["waiters"].get(waiter_id)
        inbox = [m for m in (w.get("inbox") or []) if isinstance(m, dict)] if isinstance(w, dict) else []
        if not inbox:
            return []
        taken, rest = (inbox, []) if take_all else (inbox[:1], inbox[1:])
        w["inbox"] = rest
        return taken

    return list(_update(host, config_path, apply))


def unregister_waiter(host: str, waiter_id: str, *, config_path: Path | None = None) -> list[dict[str, Any]]:
    """Remove the waiter and return any replies it never took (the caller holds them)."""
    def apply(state: dict[str, Any]) -> list[dict[str, Any]]:
        w = state["waiters"].pop(waiter_id, None)
        return [m for m in (w.get("inbox") or []) if isinstance(m, dict)] if isinstance(w, dict) else []

    return list(_update(host, config_path, apply))


# ── claiming + routing ───────────────────────────────────────────────────────


def claim_message(host: str, message_id: str, *, config_path: Path | None = None) -> bool:
    """True exactly once per message id across every process of ``host``."""
    mid = clean_id(message_id)
    if not mid:
        return False

    def apply(state: dict[str, Any]) -> bool:
        if mid in state["seen"]:
            return False
        state["seen"] = (state["seen"] + [mid])[-SEEN_KEEP:]
        return True

    return bool(_update(host, config_path, apply))


@dataclass(frozen=True)
class Route:
    kind: str  # "waiter" | "conversation" | "default"
    reason: str
    waiter_id: str | None = None
    conversation_id: str | None = None


def _carries_code(tokens: list[str], code: str) -> bool:
    # Same rule as checkin.reply_carries_code (kept here: routing must not import checkin).
    want = code.strip().upper()
    if any(ch.isdigit() for ch in want):
        return any(t.upper() == want for t in tokens)
    return bool(want) and any(t == want for t in tokens)


def route_inbound(
    host: str,
    message: dict[str, Any],
    *,
    config_path: Path | None = None,
    now: float | None = None,
) -> Route:
    """Decide where one owner message goes (see the module docstring for the rule)."""
    ts = time.time() if now is None else now
    state = _read(host, config_path)
    waiters = {k: v for k, v in state["waiters"].items() if isinstance(v, dict) and float(v.get("expires", 0)) > ts}
    by_mid = {str(e.get("mid")): e for e in state["outbound"] if isinstance(e, dict) and e.get("mid")}

    tokens = re.findall(r"[A-Za-z0-9]+", str(message.get("text") or ""))
    for wid, w in waiters.items():
        if w.get("code") and _carries_code(tokens, str(w["code"])):
            return Route("waiter", "carries this approval's code", waiter_id=wid, conversation_id=w.get("conv"))

    quoted = clean_id(message.get("reply_to_message_id"))
    if quoted:
        for wid, w in waiters.items():
            if w.get("mid") == quoted:
                return Route("waiter", "quoted a check-in that is waiting", waiter_id=wid, conversation_id=w.get("conv"))
        entry = by_mid.get(quoted)
        if entry and entry.get("conv"):
            return Route("conversation", "quoted a message from this conversation", conversation_id=entry["conv"])

    # Unquoted (or quoting something we cannot place): it answers the newest thing posted.
    # A waiter whose message is still being sent counts as posted at its creation time.
    events: list[tuple[float, str, Any]] = []
    for entry in state["outbound"]:
        if isinstance(entry, dict) and entry.get("mid"):
            events.append((float(entry.get("at", 0)), "outbound", entry))
    for wid, w in waiters.items():
        events.append((float(w.get("created", 0)), "waiter", wid))
    events.sort(key=lambda item: item[0])

    if events:
        _, kind, payload = events[-1]
        if kind == "waiter":
            return Route("waiter", "answers the check-in waiting for a reply", waiter_id=payload, conversation_id=waiters[payload].get("conv"))
        for wid, w in waiters.items():
            if w.get("mid") and w.get("mid") == payload.get("mid"):
                return Route("waiter", "answers the check-in waiting for a reply", waiter_id=wid, conversation_id=w.get("conv"))
        if payload.get("conv"):
            # The newest message is from a conversation that is waiting on the owner (a
            # receipt or status bubble posted during the wait): the answer goes to the wait.
            same = sorted(
                ((float(w.get("created", 0)), wid) for wid, w in waiters.items() if w.get("conv") == payload["conv"]),
            )
            if same:
                wid = same[-1][1]
                return Route("waiter", "its conversation is waiting for a reply", waiter_id=wid, conversation_id=payload["conv"])
            return Route("conversation", "answers the last message posted", conversation_id=payload["conv"])
        for _, kind2, payload2 in reversed(events):
            if kind2 == "outbound" and payload2.get("conv"):
                return Route("conversation", "answers the last message from a known conversation", conversation_id=payload2["conv"])

    fallback = clean_id(state.get("last_conversation"))
    return Route("default", "no message to answer; last conversation that ran", conversation_id=fallback)


def fallback_conversation(host: str, *, config_path: Path | None = None) -> str | None:
    """Where an unplaceable reply would go: the last top-level conversation that ran."""
    return clean_id(_read(host, config_path).get("last_conversation"))


# ── per-conversation queue (delivery failed; hand over at that conversation's next hook) ──


def _queue_entry(msg: dict[str, Any], conv: Any) -> dict[str, Any]:
    return {
        "message_id": str(msg.get("message_id") or ""),
        "text": str(msg.get("text") or "").strip(),
        "input_kind": str(msg.get("content_type") or msg.get("input_kind") or "text"),
        "conv": clean_id(conv),
        "queued_at": time.time(),
    }


def enqueue_reply(
    host: str,
    *,
    text: str,
    input_kind: str,
    message_id: str | None,
    conversation_id: str | None,
    config_path: Path | None = None,
) -> None:
    clean = text.strip()
    if not clean:
        return

    def apply(state: dict[str, Any]) -> None:
        state["queue"] = (
            state["queue"]
            + [
                {
                    "message_id": message_id or "",
                    "text": clean,
                    "input_kind": input_kind,
                    "conv": clean_id(conversation_id),
                    "queued_at": time.time(),
                }
            ]
        )[-QUEUE_KEEP:]

    _update(host, config_path, apply)


def drain_replies(
    host: str, *, conversation_id: str | None, config_path: Path | None = None
) -> list[dict[str, Any]]:
    """Take the queued replies addressed to ``conversation_id`` (plus unaddressed ones).

    Replies addressed to a DIFFERENT conversation stay queued for that conversation.
    """
    conv = clean_id(conversation_id)

    def apply(state: dict[str, Any]) -> list[dict[str, Any]]:
        mine = [q for q in state["queue"] if isinstance(q, dict) and (not q.get("conv") or q.get("conv") == conv)]
        state["queue"] = [q for q in state["queue"] if q not in mine]
        # Taking a held reply is the moment the session reads it: its "read" receipt is owed
        # now (the relay sends it), and not before, so a held reply shows only "delivered".
        _owe_read_receipts(state, [str(q.get("message_id") or "") for q in mine])
        return mine

    return list(_update(host, config_path, apply))


# ── read receipts owed for replies a session has taken ──────────────────────


def _owe_read_receipts(state: dict[str, Any], message_ids: list[str]) -> None:
    owed = [m for m in state["read_receipts"] if isinstance(m, str)]
    for mid in message_ids:
        clean = clean_id(mid)
        if clean and clean not in owed:
            owed.append(clean)
    state["read_receipts"] = owed[-READ_RECEIPTS_KEEP:]


def owe_read_receipts(host: str, message_ids: list[str], *, config_path: Path | None = None) -> None:
    """Record that a session took these replies; the relay marks them read on the phone."""
    if any(clean_id(m) for m in message_ids):
        _update(host, config_path, lambda state: _owe_read_receipts(state, message_ids))


def take_read_receipts(host: str, *, config_path: Path | None = None) -> list[str]:
    """Take every owed read receipt (the caller sends them, or owes them again on failure)."""

    def apply(state: dict[str, Any]) -> list[str]:
        owed = [m for m in state["read_receipts"] if isinstance(m, str) and m]
        state["read_receipts"] = []
        return owed

    if not _read(host, config_path)["read_receipts"]:
        return []
    return list(_update(host, config_path, apply))
