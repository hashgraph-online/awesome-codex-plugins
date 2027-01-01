"""Where a phone reply goes: one routing rule shared by every process of a host.

The phone has ONE chat per coding host ("Antigravity", "Claude Code", ...), but the
host runs many conversations at once, subagents included. Every reply from that chat
must reach the conversation the owner is answering, so routing never guesses from
"which conversation fired a hook last" or "which transcript changed last".

The rule, in order:

1. The owner quote-replied to a message (``reply_to_message_id``): it goes to the
   conversation that sent that message, or to the check-in waiting on it. Codex
   keeps an unmatched quote for local recovery instead of choosing a different chat.
2. Otherwise it answers the most recent message the plugin posted. Codex uses the
   time the phone sent its reply when available, so a later post cannot steal it.
3. Nothing was ever posted from a known conversation: the host's default (the last
   top-level conversation that ran), and only with no conversation at all, a new one.

State lives in ``routing.<host>.json`` next to the config and is only changed under an
OS file lock, so the sidecar, the MCP server and hook processes agree. A message is
claimed exactly once (``claim_message``) and saved in the same step, before the read
position moves past it and before it is acted on: two consumers can never both deliver
it, and a crash or a full disk never loses it.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator

from telbox_coding_bridge.config import BridgeConfig, default_config_path, load_config, write_json_atomic

from telbox_coding_bridge import filelock

OUTBOUND_KEEP = 200
SEEN_KEEP = 500
QUEUE_KEEP = 50
# Replies a session has taken whose "read" receipt the relay has not sent yet.
READ_RECEIPTS_KEEP = 200
HINT_TTL_SECONDS = 120.0
# Antigravity requires an actual owner reply. Other hosts also use their outbound
# check-in as a signal. In either case the recent-conversation scope expires.
ENGAGED_TTL_SECONDS = 2 * 3600.0
WAITER_GRACE_SECONDS = 30.0
# What the owner wrote longer ago than this may no longer be what they want: it never starts by itself.
LATE_AFTER_SECONDS = 24 * 3600.0

_THREAD_LOCK = threading.Lock()


def _tag(host: str | None) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "", (host or "").strip().lower())
    return clean or "generic"


def routing_path(host: str, config_path: Path | None = None) -> Path:
    return (config_path or default_config_path()).parent / f"routing.{_tag(host)}.json"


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


def _generation_path(config_path: Path | None) -> Path:
    return routing_path("codex", config_path).with_name("routing.codex.generation.json")


def _read_codex_generation(config_path: Path | None) -> str:
    try:
        return str(json.loads(_generation_path(config_path).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return "initial"


def codex_account_generation(config_path: Path | None = None) -> str:
    """Snapshot the account boundary before asking Telbox for replies."""
    with _locked(routing_path("codex", config_path)):
        return _read_codex_generation(config_path)


def codex_account_config(
    config_path: Path | None, *, workspace_dir: Path | None = None
) -> tuple[str, BridgeConfig]:
    """Read credentials and routing generation together across an account switch."""
    with _locked(routing_path("codex", config_path)):
        return _read_codex_generation(config_path), load_config(config_path, workspace_dir=workspace_dir)


def clear_account_routing(
    config_path: Path | None = None, *, persist_credentials: Callable[[], None] | None = None,
) -> None:
    """Remove account data under the same stable locks used by delivery writers."""
    base_dir = routing_path("codex", config_path).parent
    hosts = {"codex"}
    for entry in base_dir.iterdir():
        if match := re.fullmatch(r"(?:routing|queued_replies)\.([a-z0-9_-]+)\.json", entry.name):
            hosts.add(match[1])
    for host in (*sorted(hosts - {"codex"}), "codex"):
        path = routing_path(host, config_path)
        with _locked(path):
            journal = journal_path(host, config_path)
            paths = [path, base_dir / f"queued_replies.{host}.json", journal, journal.with_suffix(".damaged")]
            if host == "codex":
                write_json_atomic(_generation_path(config_path), secrets.token_hex(16))
            for entry in paths:
                entry.unlink(missing_ok=True)
                for abandoned in base_dir.glob(f".{entry.name}.*.tmp"):
                    abandoned.unlink(missing_ok=True)
            if host == "codex" and persist_credentials is not None:
                persist_credentials()


def _empty_state() -> dict[str, Any]:
    return {
        "outbound": [], "hints": {}, "waiters": {}, "seen": [], "queue": [], "last_conversation": None,
        "engaged": {}, "phone_replied": {}, "workspaces": {}, "surfaces": {}, "rewake": {}, "read_receipts": [],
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


def _timestamp(raw: Any) -> float | None:
    """The server's time of a message (``created_at``) in seconds."""
    if isinstance(raw, str):
        with contextlib.suppress(ValueError, OverflowError):
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                return parsed.timestamp()
    return None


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
        write_json_atomic(path, state)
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
        bound_mids: set[str] = set()
        for entry in state["outbound"]:
            if entry.get("fp") == fingerprint and not entry.get("conv"):
                entry["conv"] = conv
                if mid := clean_id(entry.get("mid")):
                    bound_mids.add(mid)
        if bound_mids:
            for queued in state["queue"]:
                if isinstance(queued, dict) and not queued.get("conv") and queued.get("reply_to") in bound_mids:
                    queued["conv"] = conv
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
            for queued in state["queue"]:
                if isinstance(queued, dict) and not queued.get("conv") and queued.get("reply_to") == mid:
                    queued["conv"] = conv
            state["last_conversation"] = conv
            if engaged:
                _stamp_engaged(state, conv, ts)

    _update(host, config_path, apply)


def _stamp_engaged(state: dict[str, Any], conv: str, ts: float) -> None:
    _stamp_recent(state, "engaged", conv, ts)


def _stamp_recent(state: dict[str, Any], field: str, conv: str, ts: float) -> None:
    recent = {
        key: stamp for key, stamp in state[field].items()
        if isinstance(stamp, (int, float)) and 0 <= ts - float(stamp) < ENGAGED_TTL_SECONDS
    }
    recent[conv] = ts
    state[field] = recent


def mark_engaged(
    host: str, conversation_id: str | None, *, config_path: Path | None = None, now: float | None = None
) -> None:
    """The owner is using ``conversation_id`` from the phone (a reply was routed to it)."""
    conv = clean_id(conversation_id)
    if conv is None:
        return
    ts = time.time() if now is None else now
    field = "phone_replied" if host == "antigravity" else "engaged"
    _update(host, config_path, lambda state: _stamp_recent(state, field, conv, ts))


def is_engaged(
    host: str, conversation_id: str | None, *, config_path: Path | None = None, now: float | None = None
) -> bool:
    """Whether the owner used ``conversation_id`` from the phone within ENGAGED_TTL_SECONDS."""
    conv = clean_id(conversation_id)
    if conv is None:
        return False
    field = "phone_replied" if host == "antigravity" else "engaged"
    stamp = _read(host, config_path)[field].get(conv)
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
    workspace_dir: Path | None = None,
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
        if workspace_dir is not None and workspace_dir.is_absolute():
            workspaces = {
                key: entry for key, entry in state["workspaces"].items()
                if isinstance(entry, dict) and isinstance(entry.get("at"), (int, float))
            }
            workspaces[conv] = {"path": str(workspace_dir), "at": time.time()}
            recent = sorted(workspaces.items(), key=lambda item: item[1]["at"])
            state["workspaces"] = dict(recent[-SURFACES_KEEP:])

    _update(host, config_path, apply)


def conversation_workspace(host: str, conversation_id: str | None, *, config_path: Path | None = None) -> Path | None:
    """Look up the workspace observed by this conversation’s top-level host hook."""
    conv = clean_id(conversation_id)
    if not conv:
        return None
    record = _read(host, config_path)["workspaces"].get(conv)
    path = record.get("path") if isinstance(record, dict) else None
    return Path(path) if isinstance(path, str) and Path(path).is_absolute() else None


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
    return any(_held_for(q, conv) for q in _read(host, config_path)["queue"])


def _held_for(entry: Any, conv: str | None) -> bool:
    """Held for ``conv``, or for any chat. Never one the owner was told will not start."""
    if not isinstance(entry, dict) or entry.get("told"):
        return False
    if entry.get("conv"):
        return entry["conv"] == conv
    return not entry.get("reply_to") and not entry.get("reply_to_unresolved")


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


def has_waiters(host: str, *, config_path: Path | None = None, now: float | None = None) -> bool:
    """True while a check-in or approval on this host is waiting for the owner."""
    ts = time.time() if now is None else now
    waiters = _read(host, config_path)["waiters"].values()
    return any(isinstance(w, dict) and float(w.get("expires", 0)) > ts for w in waiters)


def attach_waiter_message(
    host: str, waiter_id: str, message_id: str | None, *, config_path: Path | None = None
) -> None:
    mid = clean_id(message_id)

    def apply(state: dict[str, Any]) -> None:
        w = state["waiters"].get(waiter_id)
        if not isinstance(w, dict):
            return
        w["mid"] = mid
        if not mid:
            return
        waiter_conv = w.get("conv")
        promoted: list[dict[str, Any]] = []
        remaining: list[dict[str, Any]] = []
        for q in state["queue"]:
            if (
                isinstance(q, dict)
                and q.get("reply_to") == mid
                and (q.get("conv") is None or waiter_conv is None or q.get("conv") == waiter_conv)
            ):
                promoted.append(q)
            else:
                remaining.append(q)
        if promoted:
            # Out of the journal first, as in ``drain_replies``: it can still be there after a crash.
            journal = _read_journal(host, config_path)
            for q in promoted:
                journal.pop(q.get("message_id"), None)
            write_json_atomic(journal_path(host, config_path), journal)
            state["queue"] = remaining
            inbox = w.setdefault("inbox", [])
            for q in promoted:
                inbox.append(
                    {
                        "message_id": str(q.get("message_id") or ""),
                        "text": str(q.get("text") or ""),
                        "content_type": str(q.get("input_kind") or "text"),
                        "reply_to_message_id": mid,
                        "sender_kind": "owner",
                    }
                )
            _owe_read_receipts(state, [str(q.get("message_id") or "") for q in promoted])

    _update(host, config_path, apply)


def post_to_waiter(
    host: str,
    waiter_id: str,
    message: dict[str, Any],
    *,
    config_path: Path | None = None,
    account_generation: str | None = None,
) -> bool:
    """Hand a reply to a waiter. False if the waiter is gone: the caller delivers it to the
    waiter's conversation instead. Same lock as ``unregister_waiter``, so a reply can
    never land in an inbox that is no longer read. That it was given is on disk first: after a
    crash in between nothing starts the conversation with it too."""
    def apply(state: dict[str, Any]) -> bool:
        if account_generation is not None and account_generation != _read_codex_generation(config_path):
            return False
        w = state["waiters"].get(waiter_id)
        if not isinstance(w, dict):
            return False
        journal = _read_journal(host, config_path)
        if entry := journal.get(str(message.get("message_id"))):
            entry.update(state="handed", conv=w.get("conv"))
            write_json_atomic(journal_path(host, config_path), journal)
        w.setdefault("inbox", []).append(message)
        return True

    return bool(_update(host, config_path, apply))


def take_mailbox(host: str, waiter_id: str, *, config_path: Path | None = None) -> list[dict[str, Any]]:
    """Pop the oldest reply from a waiter's inbox."""
    def apply(state: dict[str, Any]) -> list[dict[str, Any]]:
        w = state["waiters"].get(waiter_id)
        inbox = [m for m in (w.get("inbox") or []) if isinstance(m, dict)] if isinstance(w, dict) else []
        if inbox:
            w["inbox"] = inbox[1:]
        return inbox[:1]

    return list(_update(host, config_path, apply))


def in_mailbox(host: str, waiter_id: str, message_id: str, *, config_path: Path | None = None) -> bool:
    w = _read(host, config_path)["waiters"].get(waiter_id) or {}
    return any(m.get("message_id") == message_id for m in w.get("inbox") or [])


def unregister_waiter(
    host: str, waiter_id: str, *, answer_id: str | None = None, config_path: Path | None = None
) -> None:
    """Remove the waiter. The replies it never took are held for its conversation from the same write
    on. Not ``answer_id``: it has that one, and it is no instruction."""
    def apply(state: dict[str, Any]) -> None:
        w = state["waiters"].pop(waiter_id, None) or {}
        left = [m for m in w.get("inbox") or [] if m.get("message_id") != answer_id or not answer_id]
        state["queue"] = (state["queue"] + [_queue_entry(m, w.get("conv")) for m in left])[-QUEUE_KEEP:]

    _update(host, config_path, apply)


# ── claiming: a message is saved here before anything else happens ───────────
#
# The journal holds one entry per message from the moment it is read until a session has it and
# the owner was told. ``state`` says how far it got, so whoever goes on after a crash knows:
#   new      saved, not looked at yet
#   handed   given to a check-in that waits for it: never given a second time
#   ready    (Codex) the chat's worker may give it, in the order of ``seq``
#   given    offered to the session, which has not answered: never sent a second time
#   listed   (Codex) Codex confirmed that it is in its own list for that chat
#   running  (Codex) its turn runs in the worker's own Codex, and stops with it
#   followed (Codex) its turn runs in another Codex window: the worker looks how it ends
# An entry without a state is only kept: for the owner's own recovery, or for a notice (``notice``)
# that Telbox could not take yet.


def journal_path(host: str, config_path: Path | None = None) -> Path:
    # Older bridges rewrite routing.<host>.json with a fixed set of fields. Keep
    # in-flight replies in a separate file under the same routing lock.
    return routing_path(host, config_path).with_suffix(".in-flight.json")


def _read_journal(host: str, config_path: Path | None) -> dict[str, dict[str, Any]]:
    path = journal_path(host, config_path)
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(entries, dict):
            raise ValueError("not a journal")
    except FileNotFoundError:
        return {}
    except ValueError:  # damaged: set aside, so that it neither blocks new messages nor gets lost
        os.replace(path, path.with_suffix(".damaged"))
        return {}
    return {mid: entry for mid, entry in entries.items() if isinstance(entry, dict)}


@contextlib.contextmanager
def _journal(host: str, config_path: Path | None) -> Iterator[dict[str, dict[str, Any]]]:
    """The journal under the routing lock. What the block changes is saved after it."""
    with _locked(routing_path(host, config_path)):
        entries = _read_journal(host, config_path)
        before = json.dumps(entries, sort_keys=True)
        yield entries
        if json.dumps(entries, sort_keys=True) != before:
            write_json_atomic(journal_path(host, config_path), entries)


def _by_seq(entries: Any) -> list[dict[str, Any]]:
    return sorted(entries, key=lambda entry: int(entry.get("seq") or 0))


def _next_seq(state: dict[str, Any], journal: dict[str, dict[str, Any]]) -> int:
    known = [*journal.values(), *(q for q in state["queue"] if isinstance(q, dict))]
    return 1 + max((int(entry.get("seq") or 0) for entry in known), default=0)


def claim_message(
    host: str,
    message_id: str,
    *,
    config_path: Path | None = None,
    message: dict[str, Any] | None = None,
    account_generation: str | None = None,
) -> bool:
    """True once per message ID, and then ``message`` is on disk. A failed write raises: the
    message is not claimed, and must be read from the server again."""
    mid = clean_id(message_id)
    if not mid:
        return False

    def apply(state: dict[str, Any]) -> bool:
        if mid in state["seen"]:
            return False
        if account_generation is not None and account_generation != _read_codex_generation(config_path):
            return False
        journal = _read_journal(host, config_path)
        if mid in journal:
            return False
        if message is not None:
            journal[mid] = {
                **_queue_entry(message, None), "state": "new", "seq": _next_seq(state, journal),
                **({"reply_to_message_id": message["reply_to_message_id"]} if message.get("reply_to_message_id") else {}),
            }
            write_json_atomic(journal_path(host, config_path), journal)
        state["seen"] = (state["seen"] + [mid])[-SEEN_KEEP:]
        return True

    return bool(_update(host, config_path, apply))


def was_claimed(host: str, message_id: str, *, config_path: Path | None = None) -> bool:
    return message_id in _read(host, config_path)["seen"]


def unfinished(host: str, *, config_path: Path | None = None) -> list[dict[str, Any]]:
    """The saved messages that still have a way to go, oldest first. One that is also in the
    queue was already held there: the queue counts.

    Everything that goes on after a crash comes through here. ``claim_message`` makes two writes, so
    a message can be saved and not be in ``seen``: that is put right on disk before any is handed
    out, or it would be taken for a new one when it is read again. A failed write raises."""
    path = routing_path(host, config_path)
    with _locked(path):
        state, journal = _read_state(path), _read_journal(host, config_path)
        if missing := [mid for mid in journal if mid not in state["seen"]]:
            state["seen"] = (state["seen"] + missing)[-SEEN_KEEP:]
            write_json_atomic(path, state)
        held = {q.get("message_id") for q in state["queue"] if isinstance(q, dict)}
        return _by_seq(e for e in journal.values() if e.get("state") and e["message_id"] not in held)


def set_state(
    host: str, message_id: str, state: str | None, *, config_path: Path | None = None, **fields: Any
) -> bool:
    """False: the message is gone (signed out, discarded). ``None``: kept, and nothing starts it."""
    with _journal(host, config_path) as entries:
        entry = entries.get(message_id)
        if entry is None or entry.get("discarded"):
            return False
        entry.update(state=state, **fields)
        return True


def settle(host: str, message_id: str, *, config_path: Path | None = None) -> None:
    """Nothing more happens with this message here. A notice that is still owed stays owed."""
    with _journal(host, config_path) as entries:
        entry = entries.pop(message_id, None)
        if entry and entry.get("notice"):
            entries[message_id] = {"notice": entry["notice"]}


def confirm_reply(host: str, message_id: str, *, running: str | None = None, config_path: Path | None = None) -> None:
    """A session has the message: owe Read before the saved copy goes. ``running``: the state in
    which the entry stays until its turn is over."""
    def apply(state: dict[str, Any]) -> bool:
        if message_id not in _read_journal(host, config_path):
            return False
        _owe_read_receipts(state, [message_id])
        return True

    if _update(host, config_path, apply):
        with _journal(host, config_path) as entries:
            entry = entries.pop(message_id, {})
            if running and entry.get("state"):
                entry.pop("notice", None)
                entries[message_id] = {**entry, "state": running}


@contextlib.contextmanager
def offer_to_codex(message_id: str, conversation_id: str, config_path: Path | None) -> Iterator[bool]:
    """The moment a reply leaves for Codex: that it was offered is on disk first, and sign-out waits
    for the routing lock. False: it is not to be sent any more."""
    with _locked(routing_path("codex", config_path)):
        entries = _read_journal("codex", config_path)
        entry = entries.get(message_id) or {}
        wanted = entry.get("state") == "ready"
        if wanted:
            entry.update(state="given", conv=conversation_id)
            write_json_atomic(journal_path("codex", config_path), entries)
        yield wanted


def codex_chat(entry: dict[str, Any]) -> str:
    """The chat whose worker gives ``entry`` to Codex. With no chat yet: one new chat for all of
    them, or one for each when the owner wants it so."""
    return entry.get("conv") or (entry["message_id"] if entry.get("new_chat") else "new")


def take_back(
    host: str, *, conversation_id: str | None = None, since: float | None = None, config_path: Path | None = None
) -> list[dict[str, Any]]:
    """Move held replies from the queue back into the journal, to be handed over now, oldest first:
    those of one chat, or (``since``) those an older plugin parked after that time. What the owner
    was told will not start stays. Each is taken by one process only."""
    path = routing_path(host, config_path)
    with _locked(path):
        state = _read_state(path)
        taken = [
            q for q in state["queue"]
            if isinstance(q, dict) and clean_id(q.get("message_id")) and q.get("conv") and not q.get("told")
            and (q["conv"] == conversation_id if since is None else float(q.get("queued_at") or 0) > since)
        ]
        if taken:
            state["queue"] = [q for q in state["queue"] if q not in taken]
            journal = _read_journal(host, config_path)
            for entry in taken:
                entry["seq"] = entry.get("seq") or _next_seq(state, journal)
                entry["state"] = "ready" if _tag(host) == "codex" else "new"
                entry["again"] = True  # it was held for this chat, and goes nowhere else
                journal[entry["message_id"]] = entry
            write_json_atomic(journal_path(host, config_path), journal)
            write_json_atomic(path, state)
        return _by_seq(taken)


def saved_codex_replies(config_path: Path | None = None) -> list[dict[str, Any]]:
    """Inspect private recovery records locally without consuming or acknowledging them."""
    with _locked(routing_path("codex", config_path)):
        state = _read_state(routing_path("codex", config_path))
        journal = _read_journal("codex", config_path)
        discarded = {mid for mid, entry in journal.items() if entry.get("discarded")}
        replies = {
            mid: {**entry, "handoff": "held" if entry.get("state") in ("new", "ready") else "unconfirmed"}
            for mid, entry in journal.items() if entry.get("text") and entry.get("state") not in ("running", "followed")
        }
        for entry in state["queue"]:
            mid = clean_id(entry.get("message_id")) if isinstance(entry, dict) else None
            if mid and mid not in discarded:
                replies[mid] = {**entry, "handoff": "held"}
        return sorted(replies.values(), key=lambda entry: float(entry.get("queued_at") or 0))


def discard_saved_codex_reply(message_id: str, *, config_path: Path | None = None) -> bool:
    """Discard this explicit local recovery copy, without owing a read receipt."""
    mid = clean_id(message_id)
    if not mid:
        return False
    path = routing_path("codex", config_path)
    with _locked(path):
        state = _read_state(path)
        journal = _read_journal("codex", config_path)
        keep = [entry for entry in state["queue"] if not isinstance(entry, dict) or entry.get("message_id") != mid]
        removed_from_queue = len(keep) != len(state["queue"])
        entry = journal.get(mid) or {}
        removed_from_journal = bool(entry) and not entry.get("discarded")
        if removed_from_queue:  # first: after a crash in between, the saved copy is still there to discard
            state["queue"] = keep
            write_json_atomic(path, state)
        if removed_from_journal:
            # The launch may still fail after the user clears the saved copy.
            # Keep the message ID until its outcome arrives, with no reply text.
            journal[mid] = {"discarded": True}
            write_json_atomic(journal_path("codex", config_path), journal)
        return removed_from_queue or removed_from_journal


# ── words the owner is owed (Telbox was offline or busy) ─────────────────────


def owe_notice(host: str, message_id: str, notice: dict[str, Any], *, config_path: Path | None = None) -> None:
    """``notice``: what ``CheckinCoordinator._post_note`` takes. The newest word about a message counts."""
    with _journal(host, config_path) as entries:
        entries.setdefault(message_id, {})["notice"] = {**notice, "owed_at": time.time()}


def owed_notices(host: str, *, config_path: Path | None = None) -> dict[str, dict[str, Any]]:
    """What is still to be said, by message ID. After a day it is no news any more."""
    with _journal(host, config_path) as entries:
        for mid in [m for m, e in entries.items() if e.get("notice")]:
            if time.time() - float(entries[mid]["notice"].get("owed_at") or 0) > LATE_AFTER_SECONDS:
                _drop_notice(entries, mid)
        return {
            mid: {key: value for key, value in e["notice"].items() if key != "owed_at"}
            for mid, e in entries.items() if e.get("notice")
        }


def notice_sent(host: str, message_id: str, text: str, *, config_path: Path | None = None) -> None:
    with _journal(host, config_path) as entries:
        if (entries.get(message_id) or {}).get("notice", {}).get("text") == text:
            _drop_notice(entries, message_id)


def _drop_notice(entries: dict[str, dict[str, Any]], message_id: str) -> None:
    entries[message_id].pop("notice")
    if not entries[message_id]:
        entries.pop(message_id)


# ── the 24 hour rule ─────────────────────────────────────────────────────────


def _sent_at(entry: dict[str, Any]) -> float:
    """The server's time. An older plugin did not keep it: then the time it was saved here."""
    return _timestamp(entry.get("created_at")) or float(entry.get("queued_at") or time.time())


def is_late(entry: dict[str, Any]) -> bool:
    return time.time() - _sent_at(entry) > LATE_AFTER_SECONDS


def late_words(entry: dict[str, Any]) -> str:
    sent = datetime.fromtimestamp(_sent_at(entry))  # this computer's own clock
    recent = (datetime.now().date() - sent.date()).days < 7
    day = f"{sent:%A}" if recent else f"{sent.day} {sent:%B}"
    return f"You sent this on {day} at {sent:%H:%M}. Send it again if you still want it."


# ── routing ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Route:
    kind: str  # "waiter" | "conversation" | "default" | "held"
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

    reply_reference = message.get("reply_to_message_id")
    quoted = clean_id(reply_reference)
    bound_quote = _tag(host) in ("codex", "antigravity", "claude") and bool(reply_reference)
    tokens = re.findall(r"[A-Za-z0-9]+", str(message.get("text") or ""))
    approvals = {
        wid: w for wid, w in waiters.items()
        if w.get("code") and _carries_code(tokens, str(w["code"]))
    }
    if approvals and not bound_quote:
        wid, w = next(iter(approvals.items()))
        return Route("waiter", "carries this approval's code", waiter_id=wid, conversation_id=w.get("conv"))

    if quoted:
        for wid, w in waiters.items():
            if w.get("mid") == quoted:
                return Route("waiter", "quoted a check-in that is waiting", waiter_id=wid, conversation_id=w.get("conv"))
        entry = by_mid.get(quoted)
        if entry and (origin := entry.get("conv")):
            for wid, w in approvals.items():
                if w.get("conv") == origin:
                    return Route("waiter", "carries its conversation's approval code", waiter_id=wid, conversation_id=origin)
            return Route("conversation", "quoted a message from this conversation", conversation_id=origin)
    if bound_quote:
        return Route("held", "the quoted message has no known originating conversation")

    # A later Codex update must not redirect a reply already sent from the phone.
    reply_at = _timestamp(message.get("created_at")) if _tag(host) == "codex" else None

    # A waiter whose message is still being sent counts as posted at its creation time.
    events: list[tuple[float, str, Any]] = []
    for entry in state["outbound"]:
        if isinstance(entry, dict) and entry.get("mid"):
            events.append((float(entry.get("at", 0)), "outbound", entry))
    for wid, w in waiters.items():
        events.append((float(w.get("created", 0)), "waiter", wid))
    if reply_at is not None and events:
        events = [entry for entry in events if entry[0] <= reply_at]
        if not events:
            return Route("held", "no known Codex message had been sent before the phone reply")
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
        **({"created_at": msg["created_at"]} if msg.get("created_at") else {}),
    }


def enqueue_reply(
    host: str,
    *,
    text: str,
    input_kind: str,
    message_id: str | None,
    conversation_id: str | None,
    config_path: Path | None = None,
    require_codex_journal: bool = False,
    reply_to_message_id: str | None = None,
    told: bool = False,
) -> bool:
    """``told``: the owner hears that this will not start. It stays saved, and nothing starts it later."""
    clean = text.strip()
    if not clean:
        return False

    def apply(state: dict[str, Any]) -> bool:
        saved = _read_journal(host, config_path).get(message_id or "")
        if _tag(host) == "codex" and message_id:
            if (require_codex_journal and saved is None) or (saved and saved.get("discarded")):
                return False
        conv = clean_id(conversation_id)
        raw_reply_to = str(reply_to_message_id or "").strip()
        reply_to = clean_id(raw_reply_to)
        if conv is None and reply_to:
            for out_entry in reversed(state["outbound"]):
                if isinstance(out_entry, dict) and out_entry.get("mid") == reply_to and out_entry.get("conv"):
                    conv = clean_id(out_entry.get("conv"))
                    break
        item: dict[str, Any] = {
            "message_id": message_id or "",
            "text": clean,
            "input_kind": input_kind,
            "conv": conv,
            "queued_at": time.time(),
            # Held again, it keeps its first time and its place.
            **{key: saved[key] for key in ("queued_at", "created_at", "seq") if saved and saved.get(key)},
        }
        if told:
            item["told"] = True
        if reply_to:
            item["reply_to"] = reply_to
        elif raw_reply_to:
            item["reply_to_unresolved"] = True
        state["queue"] = (state["queue"] + [item])[-QUEUE_KEEP:]
        return True

    saved = bool(_update(host, config_path, apply))
    if message_id:
        settle(host, message_id, config_path=config_path)
    return saved


def drain_replies(
    host: str, *, conversation_id: str | None, config_path: Path | None = None
) -> list[dict[str, Any]]:
    """Take the queued replies addressed to ``conversation_id`` (plus unaddressed ones).

    Replies addressed to a DIFFERENT conversation or waiting on an unmapped quoted message
    stay queued for that conversation. One that waited too long stays too, and the owner hears so.
    """
    conv = clean_id(conversation_id)

    def apply(state: dict[str, Any]) -> list[dict[str, Any]]:
        due = [q for q in state["queue"] if _held_for(q, conv)]
        if not due:
            return []
        mine = [q for q in due if not is_late(q)]
        journal = _read_journal(host, config_path)
        for q in due:
            journal.pop(q.get("message_id"), None)  # what was still to be said about it is over
            if q not in mine:
                q["told"] = True
                if mid := clean_id(q.get("message_id")):
                    notice = {"text": late_words(q), "delivery_notice": "not_started", "about": mid}
                    journal[mid] = {"notice": {**notice, "owed_at": time.time()}}
        write_json_atomic(journal_path(host, config_path), journal)
        state["queue"] = [q for q in state["queue"] if q not in mine]
        # Taking a held reply is the moment the session reads it: its "read" receipt is owed
        # now (the relay sends it), and not before, so a held reply shows only "delivered".
        _owe_read_receipts(state, [str(q.get("message_id") or "") for q in mine])
        if host == "antigravity" and conv and any(q.get("conv") == conv for q in mine):
            _stamp_recent(state, "phone_replied", conv, time.time())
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


def owes_read_receipts(host: str, *, config_path: Path | None = None) -> bool:
    return bool(_read(host, config_path)["read_receipts"])


def take_read_receipts(host: str, *, config_path: Path | None = None) -> list[str]:
    """Take every owed read receipt (the caller sends them, or owes them again on failure)."""

    def apply(state: dict[str, Any]) -> list[str]:
        owed = [m for m in state["read_receipts"] if isinstance(m, str) and m]
        state["read_receipts"] = []
        return owed

    if not owes_read_receipts(host, config_path=config_path):
        return []
    return list(_update(host, config_path, apply))
