"""Unified Phase 1 check-in coordinator (silent, card, walkie) and phone approval gate."""

from __future__ import annotations

import base64
import contextlib
import functools
import hashlib
import json
import math
import random
import re
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Callable
from uuid import UUID, uuid4

from telbox_coding_bridge import routing
from telbox_coding_bridge.assets import avatar_image_payload, avatar_sha256_short, resolve_host_brand
from telbox_coding_bridge.activity import record_live_activity, take_pending_reactions
from telbox_coding_bridge.config import (
    VALID_MODES,
    BridgeConfig,
    CheckinMode,
    load_config,
    save_config,
)
from telbox_coding_bridge.mcp_client import RemoteMCPError, TelboxMCPClient
from telbox_coding_bridge.walkie import (
    WalkieClip,
    detect_local_tts_backend,
    synthesize_walkie_audio,
)

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_APPROVE_WORDS = frozenset({"approve", "approved", "yes", "y", "allow", "ok", "proceed", "ship"})
_REJECT_WORDS = frozenset({"reject", "rejected", "no", "n", "deny", "stop", "cancel", "abort"})


RATE_LIMIT_WAIT_SECONDS = 15.0
# A check-in or approval the agent is blocked on retries a rate-limited read this many times
# in a row after 2 to 3 s (the read budget refills one call every 10 s) before the wait above.
CARD_WAIT_QUICK_RETRIES = 4
# A card the agent waits on that has had no answer for this long rings the owner's phone, once.
RING_AFTER_SECONDS = 60.0
# An owner on another agent's call, or whose phone is ringing, is tried again this often. Any other
# refusal is final, the owner's call with this agent included: hanging up is not followed by a ring.
RING_RETRY_SECONDS = 30.0
_ON_A_CALL = frozenset({"owner_on_agent_call", "owner_phone_ringing"})
# A bot waiting for the owner's Allow is registered again at most this often.
PENDING_RECHECK_SECONDS = 300.0


def _recently_checked(cached: dict[str, Any]) -> bool:
    try:
        checked = float(cached.get("checked_at") or 0)
    except (TypeError, ValueError):
        return False
    return 0 <= time.time() - checked < PENDING_RECHECK_SECONDS


def _is_rate_limited(err: RemoteMCPError) -> bool:
    return err.code in ("rate_limited", "group_rate_limited") or err.status == 429


def card_wait_retry_seconds(limited: int) -> float:
    """How long a card wait pauses after its ``limited``-th rate limit in a row."""
    return random.uniform(2.0, 3.0) if limited <= CARD_WAIT_QUICK_RETRIES else RATE_LIMIT_WAIT_SECONDS


def cursor_at(when: float) -> str:
    """The server's reading position for a moment, in the form of its own cursors (``app_bots.encode_cursor``)."""
    at = {"t": datetime.fromtimestamp(when, timezone.utc).isoformat(), "i": str(UUID(int=0))}
    return "v1." + base64.urlsafe_b64encode(json.dumps(at).encode()).decode().rstrip("=")


def _is_schema_refusal(err: RemoteMCPError) -> bool:
    """An older server refusing a field it does not know."""
    return err.code in ("-32602", "invalid_argument", "invalid_params") or (
        "Additional properties" in err.message or "unexpected" in err.message
    )


#: What a message can go without, when an older server refuses the field.
_NEWER_SEND_FIELDS = ("silent", "voice_audio", "delivery_notice", "delivery_notice_for")
#: The server refuses a longer card, the lines it writes itself included (`content` of send_bot_message).
CARD_MAX = 8192
#: Room for those lines, or for the ones of the plain card below.
CARD_LINES = 300
#: The most the server takes as ``actions.detail``, where the command travels.
DETAIL_MAX = 7000
#: The voice on a call gets only this much of a command, from its start (BotVoiceTools in both apps).
VOICE_COMMAND_CHARS = 300


_LINE_BREAKS = re.compile("\r\n?|[\v\f\x1c-\x1e\x85\u2028\u2029]")
#: Controls, direction overrides and characters nobody sees. The joiners and the plain direction
#: marks stay (Arabic, Persian and emoji need them). The server has the same two lists (bot_actions.py).
_HIDDEN = re.compile(
    "[\x00-\x08\x0e-\x1f\x7f-\x9f\xad\u180e\u200b\u202a-\u202e\u2060-\u206f\ufeff"
    "\ufff9-\ufffb\U000e0000-\U000e007f\ud800-\udfff]"
)
_BLANK_GLYPHS = re.compile(
    "[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]"
)


class RequestCancelled(Exception):
    """The agent's request was cancelled, or the agent is gone: the wait ends and nothing rings."""


def command_sha256(command: str) -> str:
    """What names a command on its card, in the owner's answer and just before it is allowed."""
    return hashlib.sha256(command.encode("utf-8", "surrogatepass")).hexdigest()


def plain_text(text: str) -> str:
    """An agent's words as text and nothing else: no hidden characters, one kind of line break and no
    open code block, which would swallow the lines of the card that follow."""
    text = _HIDDEN.sub("", _LINE_BREAKS.sub("\n", text)).strip()
    fences = sum(line.lstrip().startswith("```") for line in text.split("\n"))
    return f"{text}\n```" if fences % 2 else text


def one_line(text: str) -> str:
    return " ".join(plain_text(text).split())


def visible(command: str) -> str:
    """A command with every character that draws nothing, or moves others, written out."""
    return "".join(
        ch if ch in "\n\t" or (ch.isprintable() and not _BLANK_GLYPHS.match(ch))
        else ch.encode("unicode_escape").decode("ascii")
        for ch in command
    ).strip()


def fit(text: str, room: int) -> str:
    """``text`` whole. Longer than ``room``: a first line that says how much is not shown, then its beginning
    and its END, so nobody says yes to a command whose dangerous end was dropped without a word."""
    if len(text) <= room:
        return text
    keep = (room - 100) // 2
    missing = f"{len(text) - 2 * keep:,} characters"
    return f"{missing} from the middle are not shown.\n{text[:keep]}\n[{missing} not shown]\n{text[-keep:]}"


class _Ring:
    """The one ring a waiting card gets, ``after`` seconds from now, if the owner allows it."""

    def __init__(self, client: TelboxMCPClient, bot_id: str, card: str, *, after: float) -> None:
        self._client = client
        self._args = {"bot_id": bot_id, "message_id": card}
        self.due = time.monotonic() + after
        self.result: dict[str, Any] | None = None

    def ring(self) -> None:
        try:
            self.result = self._client.call_tool("ring_owner", self._args)
        except Exception as err:  # a refusal or a cut-off reply must never end the wait
            # Not allowed, quiet hours, no calls left, rate limit...: the server's answer stands.
            # The card still waits in the chat and is not rung again.
            self.result = {
                "rang": False,
                "reason": getattr(err, "code", None) or type(err).__name__,
                "message": getattr(err, "message", None) or str(err),
            }
        busy = self.result.get("reason") in _ON_A_CALL
        self.due = time.monotonic() + RING_RETRY_SECONDS if busy else math.inf


def mint_confirmation_code(length: int = 4) -> str:
    """A code that is never an ordinary word: always at least one digit and one letter.

    The code is an ADDRESS (a reply carrying it reaches this approval from any conversation)
    and an approval on its own, so a code like SURE or TEST would let "sure" typed to some
    other question approve a destructive command.
    """
    while True:
        code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))
        if any(ch.isdigit() for ch in code) and any(ch.isalpha() for ch in code):
            return code


def reply_carries_code(tokens: list[str], code: str) -> bool:
    """Whether a reply's tokens carry ``code``. A code minted before codes always had a
    digit (an all-letter one) counts only when written in capitals, as it was shown."""
    want = code.strip().upper()
    if not want:
        return False
    if any(ch.isdigit() for ch in want):
        return any(t.upper() == want for t in tokens)
    return any(t == want for t in tokens)


def format_milestone_card(
    *,
    milestone: str,
    summary: str,
    question: str | None = None,
    options: list[str] | None = None,
) -> str:
    title = one_line(milestone)
    if title.casefold().startswith("approval required"):
        title = f"Check-in: {title}"  # the apps draw "[Approval Required: ...]" as an approval
    lines = [f"[{title}]", plain_text(summary)]
    if question and question.strip():
        lines.append("")
        lines.append(plain_text(question))
    if options:
        lines.append("")
        for idx, opt in enumerate(options, 1):
            lines.append(f"{idx}. {one_line(opt)}")
        lines.append("Reply with an option number or your instructions (text or voice note).")
    return "\n".join(lines)


def match_option_reply(reply_text: str, options: list[str] | None) -> tuple[int | None, str | None]:
    """Match a numbered reply ('1', 'option 2', '2.') or exact option label."""
    if not options:
        return None, None
    cleaned = reply_text.strip()
    m = re.match(r"^(?:option\s+)?(\d{1,2})\b[.):\s-]*$", cleaned, re.IGNORECASE)
    if m:
        idx = int(m.group(1))
        if 1 <= idx <= len(options):
            return idx, options[idx - 1]
    lowered = cleaned.lower()
    for idx, opt in enumerate(options, 1):
        if lowered == opt.strip().lower():
            return idx, opt
    return None, None


def _looks_like_code(token: str, length: int) -> bool:
    return len(token) == length and all(ch in _CODE_ALPHABET for ch in token.upper())


def _names_other_code(tokens: list[str], code: str) -> bool:
    """True when the reply supplies a confirmation code and it is not ``code``.

    A token counts as a code attempt only when it is code-shaped (right length, code
    alphabet) AND written the way codes are shown: in capitals, with a digit, or right
    after the word "code". Ordinary words such as "yes send it" or "ok sure" do not.
    """
    want = code.upper()
    for idx, tok in enumerate(tokens):
        if tok.upper() == want or not _looks_like_code(tok, len(code)):
            continue
        if tok.lower() in _APPROVE_WORDS or tok.lower() in _REJECT_WORDS:
            continue
        after_code_word = idx > 0 and tokens[idx - 1].lower() == "code"
        if tok.isupper() or any(ch.isdigit() for ch in tok) or after_code_word:
            return True
    return False


def parse_approval_reply(
    reply_text: str,
    *,
    code: str,
    is_voice: bool,
    risk_level: str,
) -> tuple[str, str]:
    """Classify an owner reply into
    ('approved' | 'rejected' | 'needs_code' | 'wrong_code' | 'ambiguous', reason).

    Safety invariants:
    - ``critical`` actions NEVER accept voice-only approval unless the spoken
      transcript explicitly includes the 4-character confirmation code, preventing
      background chatter or STT misrecognition from authorizing a destructive command.
    - A reply that names a DIFFERENT code never approves. The code binds the reply to
      one request; "APPROVE ZZZZ" is an approval of something else (often another
      pending request), not of this one.
    """
    tokens = re.findall(r"[A-Za-z0-9]+", reply_text.strip())
    lower_tokens = [t.lower() for t in tokens]
    has_code = reply_carries_code(tokens, code)

    if any(t in _REJECT_WORDS for t in lower_tokens):
        return "rejected", "Owner rejected the action on Telbox."

    if not has_code and _names_other_code(tokens, code):
        return "wrong_code", f"Reply named a code that does not match {code}; action stays blocked."

    has_approve_word = any(t in _APPROVE_WORDS for t in lower_tokens)
    if has_code and (has_approve_word or len(tokens) == 1):
        return "approved", f"Owner confirmed with code {code}."

    if has_approve_word and len(tokens) <= 4:
        if risk_level == "critical" and is_voice and not has_code:
            return (
                "needs_code",
                f"Critical action requires confirmation code {code} when replying by voice.",
            )
        return "approved", "Owner approved on Telbox."

    return "ambiguous", "Reply did not clearly approve or reject."



@functools.lru_cache(maxsize=1)
def _device_label() -> str:
    """This computer's name as its owner knows it, at most 40 characters. On a Mac that is the
    name in System Settings ("Will's MacBook Pro"), not the network host name
    ("Wills-MacBook-Pro-7.local")."""
    import platform
    import subprocess
    import sys

    if sys.platform == "darwin":
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            name = subprocess.run(
                ["scutil", "--get", "ComputerName"], capture_output=True, text=True, timeout=2, check=True
            ).stdout.strip()
            if name:
                return name[:40]
    return platform.node().split(".")[0].replace("-", " ").strip()[:40]


class CheckinCoordinator:
    """Orchestrates bot setup, milestone check-ins, walkie synthesis, and approvals."""

    def __init__(
        self,
        client: TelboxMCPClient,
        *,
        host: str = "generic",
        bot_name_override: str | None = None,
        tts_fn: Any = synthesize_walkie_audio,
        conversation_id: str | None = None,
        call_fingerprint: str | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        self.client = client
        self._cancelled = cancelled
        self.brand = resolve_host_brand(host)
        self.bot_name = (bot_name_override or "").strip() or self.brand.default_bot_name
        self._tts_fn = tts_fn
        # The conversation this coordinator speaks for (root, never a subagent), so a reply
        # to anything it posts is routed back to it. Unknown for some hosts' MCP calls;
        # then ``call_fingerprint`` lets the host's tool hook bind it (routing.note_tool_call).
        self._conversation_id = routing.clean_id(conversation_id)
        self._conversation_resolved = self._conversation_id is not None
        self.call_fingerprint = call_fingerprint
        self._posting_automatically = False

    @property
    def conversation_id(self) -> str | None:
        """The conversation this coordinator speaks for: given by the host, or bound by the
        host's tool hook through the call's fingerprint (Claude Code MCP calls carry none).
        Without it a waiter's leftovers, idle and enqueue would land on no conversation."""
        if not self._conversation_resolved:
            self._conversation_resolved = True
            self._conversation_id = routing.conversation_for_fingerprint(
                self.brand.key, self.call_fingerprint, config_path=self.client.config_path
            )
        return self._conversation_id

    @conversation_id.setter
    def conversation_id(self, value: str | None) -> None:
        self._conversation_id = routing.clean_id(value)
        self._conversation_resolved = True

    def _stop_if_cancelled(self) -> None:
        if self._cancelled is not None and self._cancelled():
            raise RequestCancelled

    def _cache_key(self) -> str:
        return f"{self.client.config.api_base_url}|{self.brand.key}|{self.bot_name.lower()}"

    def ensure_bot(self) -> dict[str, Any]:
        """Register or refresh this host's named Telbox bot and its avatar."""
        key = self._cache_key()
        cached = self._saved_bot(key)
        current_sha = avatar_sha256_short(self.brand)
        if (
            isinstance(cached, dict)
            and cached.get("bot_id")
            and cached.get("status") == "active"
            and cached.get("avatar_sha") == current_sha
            # A bot cached before the device name existed registers once more to send it.
            and cached.get("device_label") == _device_label()
        ):
            # Known active bot: no register round-trip per check-in. A revoked or deleted
            # bot surfaces on send (bot_revoked / bot_not_found), which drops this cache.
            return {"bot_id": str(cached["bot_id"]), "status": "active", "thread_id": str(cached.get("thread_id") or "")}
        if (
            isinstance(cached, dict)
            and cached.get("bot_id")
            and cached.get("status") == "pending"
            and cached.get("avatar_sha") == current_sha
            and _recently_checked(cached)
        ):
            # Waiting for the owner to allow it: registering again only asks the same question,
            # so re-check at most every PENDING_RECHECK_SECONDS (each call spends rate limit).
            return {"bot_id": str(cached["bot_id"]), "status": "pending", "thread_id": ""}
        img_payload = avatar_image_payload(self.brand)
        reg = self.client.call_tool(
            "register_bot",
            {
                "name": self.bot_name,
                "description": self.brand.description,
                "avatar_image": img_payload,
                "avatar_color": self.brand.avatar_color,
                # Shown beside the bot's name ("Claude Code on Will's MacBook"); a label the
                # server cannot show is dropped there.
                "device_label": _device_label(),
            },
        )
        bot_id = str(reg["bot_id"])
        status = str(reg.get("status") or "pending")
        thread_id = reg.get("thread_id")
        if cached is None or cached.get("avatar_sha") != current_sha:
            try:
                self.client.call_tool(
                    "update_bot",
                    {
                        "bot_id": bot_id,
                        "avatar_image": img_payload,
                        "avatar_color": self.brand.avatar_color,
                    },
                )
            except RemoteMCPError:
                pass
        desired_cache = {
            "bot_id": bot_id,
            "status": status,
            "thread_id": str(thread_id or ""),
            "avatar_sha": current_sha,
            "device_label": _device_label(),
        }
        if status != "active":
            desired_cache["checked_at"] = str(int(time.time()))
        if cached != desired_cache:
            self.client.config.host_bots[key] = desired_cache
            try:
                save_config(self.client.config, self.client.config_path)
            except OSError:
                pass
        return reg

    def _saved_bot(self, key: str) -> Any:
        """This host's saved bot, read from the file rather than this process's copy: another
        process (the relay, another session) may have registered it since this one loaded."""
        try:
            fresh = load_config(self.client.config_path).host_bots.get(key)
        except Exception:  # noqa: BLE001 - an unreadable file falls back to memory
            fresh = None
        if isinstance(fresh, dict) and fresh.get("bot_id"):
            if self.client.config.host_bots.get(key) != fresh:
                self.client.config.host_bots[key] = dict(fresh)
                if self.client.config._baseline is not None:
                    self.client.config._baseline.setdefault("host_bots", {})[key] = dict(fresh)
            return fresh
        return self.client.config.host_bots.get(key)

    def _read_now(self, bot_id: str, cursor: str | None) -> dict[str, Any]:
        """One immediate read. wait_for_bot_updates with timeout 0, not get_bot_updates:
        it holds a voice note until its transcription exists."""
        args: dict[str, Any] = {"bot_id": bot_id, "timeout_seconds": 0, "limit": 50}
        if cursor:
            args["cursor"] = cursor
        try:
            return self.client.call_tool("wait_for_bot_updates", args, timeout=15.0)
        except RemoteMCPError as err:
            if err.code != "unknown_tool":
                raise
            args.pop("timeout_seconds")
            return self.client.call_tool("get_bot_updates", args)

    def updates_since(self, bot_id: str, since: float, *, all_readers: bool = False) -> dict[str, Any]:
        """Everything sent after ``since`` that nobody was given yet; the older rest is passed over.
        ``all_readers``: also what was given to somebody. Such a read may only be looked at, never run.
        ``has_more``: Telbox holds the rest back for now (a voice note without its words)."""
        found: list[dict[str, Any]] = []
        cursor = cursor_at(since) if all_readers else None
        while True:  # without a cursor on every page: naming one also gets what another computer has
            try:
                out = self._read_now(bot_id, cursor if all_readers else None)
            except RemoteMCPError as err:
                if not found:
                    raise
                # Without a status: the pages before this one were taken (see ``_took_nothing``).
                raise RemoteMCPError(err.code, "only a part of the chat was read") from err
            for msg in out.get("messages") or []:
                if isinstance(msg, dict) and (routing._timestamp(msg.get("created_at")) or 0.0) >= since:
                    found.append(msg)
            before, cursor = cursor, out.get("next_cursor") or cursor
            if out.get("has_more") is not True or cursor == before:
                return {"messages": found, "has_more": out.get("has_more") is True}

    def is_settled(self, bot_id: str, message_id: str, owner_id: str) -> bool | None:
        """Whether this bot reacted to the owner's message (some computer has it) or the owner deleted
        it. None: Telbox did not answer that now. Taking away a reaction that was never there changes
        nothing, and the answer lists the others."""
        out = self.react_message(bot_id, message_id, remove_emoji="🫥")
        if not out["supported"]:
            return True if out.get("code") == "message_not_found" else None
        return any(r.get("user_id") != owner_id for r in out.get("reactions") or [])

    def _record_sent(self, sent: dict[str, Any], waiter_id: str | None = None) -> None:
        mid = str(sent.get("message_id") or "").strip() or None
        routing.record_outbound(
            self.brand.key,
            message_id=mid,
            conversation_id=self.conversation_id,
            fingerprint=self.call_fingerprint,
            config_path=self.client.config_path,
            engaged=not self._posting_automatically,
        )
        if waiter_id:
            routing.attach_waiter_message(self.brand.key, waiter_id, mid, config_path=self.client.config_path)

    def _finish_waiter(self, waiter_id: str, answer_id: str | None = None) -> None:
        """Unregister; a reply that reached the mailbox after we stopped reading is held
        for this conversation instead of being lost. ``answer_id`` is the reply the server
        took as a tracked card's answer: it is never handed on as an instruction."""
        host, cfg_path = self.brand.key, self.client.config_path
        if answer_id and routing.claim_message(host, answer_id, config_path=cfg_path):
            # This wait took the answer before the relay read it: the relay now skips it.
            routing.owe_read_receipts(host, [answer_id], config_path=cfg_path)
        elif answer_id:
            # The relay claimed the answer first: let it reach this mailbox before it closes,
            # or the relay would hand it to the conversation.
            until = time.monotonic() + 2.0
            while not routing.in_mailbox(host, waiter_id, answer_id, config_path=cfg_path) and time.monotonic() < until:
                time.sleep(0.05)
        routing.unregister_waiter(host, waiter_id, answer_id=answer_id, config_path=cfg_path)

    def next_reply(
        self, bot_id: str, waiter_id: str, *, deadline: float, ring: _Ring | None = None
    ) -> dict[str, Any] | None:
        """The next owner message routed to ``waiter_id``, or None at ``deadline`` (monotonic).
        ``ring`` rings the owner's phone when it falls due before a reply does.

        Normally the host's inbound relay reads the chat and drops our replies into the
        mailbox. With no relay running we read the chat ourselves, and route every message
        with the same rule, so a reply meant for another conversation still reaches it.
        """
        from telbox_coding_bridge.sidecar import read_chat, relay_leader_alive

        host = self.brand.key
        cfg_path = self.client.config_path
        limited = 0  # rate limits in a row
        account_generation = routing.codex_account_generation(cfg_path) if host == "codex" else None
        while True:
            self._stop_if_cancelled()
            if account_generation is not None and account_generation != routing.codex_account_generation(cfg_path):
                return None
            got = routing.take_mailbox(host, waiter_id, config_path=cfg_path)
            if got:
                return got[0]
            remaining = deadline - time.monotonic()
            if remaining <= 0.0:
                return None
            if ring is not None:
                to_ring = ring.due - time.monotonic()
                if to_ring <= 0:
                    ring.ring()
                    continue
                remaining = min(remaining, to_ring)
            if relay_leader_alive(host, cfg_path):
                time.sleep(min(0.4, remaining))
                continue

            def read(slice_s: float = round(min(15.0, max(1.0, remaining)), 2)) -> dict[str, Any]:
                args: dict[str, Any] = {"bot_id": bot_id, "limit": 20}
                try:
                    return self.client.call_tool(
                        "wait_for_bot_updates", {**args, "timeout_seconds": slice_s}, timeout=slice_s + 15.0
                    )
                except RemoteMCPError as err:
                    if err.code != "unknown_tool":
                        raise
                    time.sleep(min(2.0, slice_s))
                    return self.client.call_tool("get_bot_updates", args)

            try:
                # With no relay, this loop is the one reader of the chat, by the relay's own rules.
                handled = read_chat(
                    read,
                    host_kind=host,
                    coord=self,
                    bot_id=bot_id,
                    cfg=self.client.config,
                    config_path=cfg_path,
                    workspace_dir=None,
                    account_generation=account_generation,
                )
            except RemoteMCPError as err:
                # Several waits reading at once can exceed the read budget; that is a reason
                # to wait, never to fail the check-in or approval that is waiting.
                if not _is_rate_limited(err):
                    raise
                limited += 1
                time.sleep(min(card_wait_retry_seconds(limited), max(0.0, deadline - time.monotonic())))
                continue
            limited = 0
            if handled is None:  # another check-in reads right now, and routes ours to the mailbox
                time.sleep(min(0.4, remaining))

    def _send_bot_message_compat(
        self,
        send_args: dict[str, Any],
    ) -> tuple[dict[str, Any], list[str]]:
        """Send via ``send_bot_message``, without the newer fields when an older server refuses them."""
        payload = dict(send_args)
        if not payload.get("silent"):
            payload.pop("silent", None)
        try:
            return self.client.call_tool("send_bot_message", payload), []
        except RemoteMCPError as err:
            if err.code in ("bot_not_found", "bot_chat_unavailable", "bot_revoked"):
                key = f"{self.client.config.api_base_url}|{self.brand.key}|{self.bot_name.lower()}"
                self.client.config.host_bots.pop(key, None)
                reg = self.ensure_bot()
                refreshed_id = str(reg.get("bot_id") or "")
                if refreshed_id and refreshed_id != payload.get("bot_id"):
                    payload["bot_id"] = refreshed_id
                    return self.client.call_tool("send_bot_message", payload), []
            newer = [k for k in _NEWER_SEND_FIELDS if k in payload]
            if newer and _is_schema_refusal(err):
                fallback = {k: v for k, v in payload.items() if k not in newer}
                return self.client.call_tool("send_bot_message", fallback), newer
            raise

    def checkin(
        self,
        *,
        milestone: str,
        summary: str,
        question: str | None = None,
        options: list[str] | None = None,
        mode: CheckinMode | None = None,
        expect_reply: bool = False,
        wait_timeout_seconds: int | None = None,
        reaction_emoji: str | None = None,
        automatic: bool = False,
        ring: bool = False,
    ) -> dict[str, Any]:
        """Send a milestone check-in (`silent`, `card`, or `walkie`) and optionally await direction.

        ``automatic``: posted by a hook, not chosen by the agent; it does not mark the
        conversation as one the owner is using from the phone.
        ``ring``: call the owner about this check-in at once; nothing to approve.
        """
        self._posting_automatically = automatic
        options = [label for label in map(one_line, options or []) if label]
        cfg = self.client.config
        effective_mode: CheckinMode = (
            mode if mode in VALID_MODES else cfg.mode  # type: ignore[assignment]
        )
        if self.brand.key == "antigravity" and VALID_MODES.index(effective_mode) > VALID_MODES.index(cfg.mode):
            effective_mode = cfg.mode
        upgraded_from_silent = False
        if effective_mode == "silent" and expect_reply:
            # Never leave a coding agent blocked on a silent message that never alerted the user
            effective_mode = "card"
            upgraded_from_silent = True
        if ring:
            effective_mode = "card"  # the call is the voice, and only a card can ring

        bot = self.ensure_bot()
        bot_id = str(bot["bot_id"])
        bot_status = str(bot.get("status") or "pending")
        # The replies this check-in answers (this conversation's, and any never placed) get the reaction
        # the agent chose. Without one they wait for the end of the turn: this is not it.
        answered = take_pending_reactions(
            host=self.brand.key,
            config_path=self.client.config_path,
            conversation_id=self.conversation_id,
        ) if (reaction_emoji or "").strip() else []
        # A check-in means this conversation has paused for the owner: it stops "working".
        record_live_activity(
            state="idle",
            conversation_id=self.conversation_id,
            host=self.brand.key,
            config_path=self.client.config_path,
        )
        card_text = format_milestone_card(
            milestone=milestone,
            summary=summary,
            question=question,
            options=options,
        )

        wait_s = float(wait_timeout_seconds or cfg.wait_timeout_seconds)
        waiter_id: str | None = None
        if expect_reply and bot_status == "active":
            # Registered BEFORE sending, so an instant reply is already ours.
            waiter_id = routing.register_waiter(
                self.brand.key,
                conversation_id=self.conversation_id,
                ttl_seconds=wait_s,
                config_path=self.client.config_path,
            )
        try:
            return self._checkin_send_and_wait(
                bot_id=bot_id,
                bot_status=bot_status,
                waiter_id=waiter_id,
                wait_s=wait_s,
                effective_mode=effective_mode,
                upgraded_from_silent=upgraded_from_silent,
                milestone=milestone,
                summary=summary,
                question=question,
                options=options,
                card_text=card_text,
                expect_reply=expect_reply,
                reaction_emoji=reaction_emoji,
                answered=answered,
                ring=ring,
            )
        finally:
            if waiter_id:
                self._finish_waiter(waiter_id)

    def _checkin_send_and_wait(
        self,
        *,
        bot_id: str,
        bot_status: str,
        waiter_id: str | None,
        wait_s: float,
        effective_mode: CheckinMode,
        upgraded_from_silent: bool,
        milestone: str,
        summary: str,
        question: str | None,
        options: list[str] | None,
        card_text: str,
        expect_reply: bool,
        reaction_emoji: str | None,
        answered: list[dict[str, Any]],
        ring: bool,
    ) -> dict[str, Any]:
        cfg = self.client.config
        send_args: dict[str, Any] = {
            "bot_id": bot_id,
            "content": card_text,
            "client_message_id": f"checkin-{uuid4().hex[:24]}",
        }
        if effective_mode == "silent":
            send_args["silent"] = True

        walkie_degraded_reason: str | None = None
        walkie_backend: str | None = None
        if effective_mode == "walkie" and bot_status == "active":
            spoken_parts = [f"{one_line(milestone)}. {plain_text(summary)}"]
            if question and question.strip():
                spoken_parts.append(question.strip())
            if options:
                opts_spoken = "; ".join(f"Option {i}: {o}" for i, o in enumerate(options, 1))
                spoken_parts.append(opts_spoken)
            clip = self._tts_fn(
                " ".join(spoken_parts),
                preferred_voice=cfg.tts_voice,
                enabled=cfg.tts_enabled,
            )
            if isinstance(clip, WalkieClip):
                send_args["voice_audio"] = clip.to_mcp_voice_audio()
                walkie_backend = clip.backend
            else:
                walkie_degraded_reason = clip.reason

        # A card the server tracks may ring the owner. A hook's own post never does.
        # shortcut: a spoken walkie check-in is not tracked (the server refuses it with
        # voice_audio), so it never rings; upgrade when the server takes both in one message.
        attempts = [send_args]
        asks = waiter_id and not self._posting_automatically and "voice_audio" not in send_args
        if asks or (ring and bot_status == "active"):
            attempts.insert(0, {**send_args, "expect_reply": True})
            if options and waiter_id:
                # The server writes the same numbered lines. As choices the card keeps its buttons
                # when Telbox posts a line under it to say why it did not ring.
                attempts.insert(0, {
                    **send_args,
                    "content": format_milestone_card(milestone=milestone, summary=summary, question=question),
                    "actions": {"type": "choices", "choices": options},
                })
        for attempt in attempts:
            try:
                sent, stripped_fields = self._send_bot_message_compat(attempt)
                break
            except RemoteMCPError as err:
                # An older server, options it cannot track, or a bot not allowed yet: the next shape.
                if attempt is send_args or not (_is_schema_refusal(err) or err.code == "bot_pending"):
                    raise
        self._record_sent(sent, waiter_id)
        bot_id = str(sent.get("bot_id") or bot_id)  # the bot the card was sent as
        if bot_status == "active" and cfg.live_activity_for(self.brand.key):
            for entry in answered:
                mid = str(entry.get("message_id") or "").strip()
                arrival_emoji = str(entry.get("arrival_emoji") or "👀").strip()
                if mid and entry.get("completion_emoji") and reaction_emoji.strip() != arrival_emoji:
                    self.react_message(bot_id, mid, emoji=reaction_emoji.strip(), remove_emoji=arrival_emoji)
        result: dict[str, Any] = {
            "bot_id": bot_id,
            "bot_status": sent.get("status", bot_status),
            "message_id": sent.get("message_id"),
            "thread_id": sent.get("thread_id"),
            "mode_used": effective_mode,
            "silent": effective_mode == "silent" and "silent" not in stripped_fields,
            "audio_delivered": bool(sent.get("audio_delivered", False)),
        }
        if stripped_fields:
            result["server_degraded_fields"] = stripped_fields
        if upgraded_from_silent:
            result["note"] = "Upgraded silent -> card because expect_reply=true."
        if walkie_backend:
            result["walkie_backend"] = walkie_backend
        if walkie_degraded_reason:
            result["walkie_degraded_reason"] = walkie_degraded_reason

        held = sent.get("status") == "held"
        phone = None
        if held and ring:
            result["ring"] = {
                "rang": False,
                "reason": "bot_pending",
                "message": f"Allow '{self.bot_name}' in the Telbox app (Settings > Connected apps) first.",
            }
        elif ring or attempt is not send_args:
            phone = _Ring(self.client, bot_id, str(sent.get("message_id") or ""),
                          after=0.0 if ring else RING_AFTER_SECONDS)
        reply = None
        if waiter_id and not held:
            reply = self.next_reply(bot_id, waiter_id, deadline=time.monotonic() + wait_s, ring=phone)
        elif phone:
            self._stop_if_cancelled()
            phone.ring()  # nobody waits for a reply: one try, and the agent goes on
        if phone and phone.result:
            result["ring"] = phone.result

        if not expect_reply or held:
            if expect_reply and held:
                result["reply_status"] = "bot_pending_owner_allow"
                result["next_step"] = (
                    f"Allow '{self.bot_name}' in the Telbox app (Settings -> Connected apps) first."
                )
            return result

        if reply is None:
            result["reply_status"] = "timed_out"
            return result

        reply_text = str(reply.get("text") or "").strip()
        reply_kind = str(reply.get("content_type") or "text")
        opt_index, opt_value = match_option_reply(reply_text, options)

        result["reply_status"] = "replied"
        result["reply_text"] = reply_text
        result["reply_input_kind"] = reply_kind
        result["reply_message_id"] = reply.get("message_id")
        if opt_index is not None:
            result["selected_option_index"] = opt_index
            result["selected_option"] = opt_value

        # Design guardrail: whenever direction arrives via voice or in walkie mode, post a
        # silent written Check-In Receipt so spoken agreements leave an exact written record.
        if reply_kind == "voice" or effective_mode == "walkie":
            chosen = f" (Option {opt_index}: {opt_value})" if opt_index is not None else ""
            receipt = f"Check-in receipt [{one_line(milestone)}]: \"{reply_text[:240]}\"{chosen}"
            try:
                self._send_bot_message_compat(
                    {
                        "bot_id": bot_id,
                        "content": receipt,
                        "silent": True,
                        "client_message_id": f"receipt-{reply.get('message_id', uuid4().hex)[:24]}",
                    }
                )
                result["receipt_posted"] = True
            except RemoteMCPError:
                result["receipt_posted"] = False

        return result

    def draft_message(self, *, content: str = "", chat: str = "") -> dict[str, Any]:
        """Prepare a draft for one of the chats the owner picked for this bot. Nothing is sent:
        the owner approves, edits or rejects it in Telbox. With no ``chat`` (or one that does
        not match exactly one picked chat) it returns the chats instead."""
        bot = self.ensure_bot()
        bot_id = str(bot["bot_id"])
        if bot.get("status") != "active":
            return {"error": "bot_not_active", "message": f"Telbox bot '{self.bot_name}' is not active yet."}
        bots = self.client.call_tool("list_my_bots", {}).get("bots") or []
        chats = next((b.get("draft_chats") or [] for b in bots if b.get("bot_id") == bot_id), [])
        want = chat.strip()
        picked = [c for c in chats
                  if want and (c.get("thread_id") == want or str(c.get("title", "")).casefold() == want.casefold())]
        if len(picked) != 1 or not content.strip():
            return {
                "draft_chats": chats,
                "message": (
                    "Pass chat (one of these titles or thread_ids) and content."
                    if chats else
                    "The user has not picked any chats for drafts. They choose them in Telbox: "
                    "Settings, Connected apps, this bot, Draft messages."
                ),
            }
        out = self.client.call_tool("send_bot_message", {
            "bot_id": bot_id,
            "content": content,
            "draft_for_thread_id": picked[0]["thread_id"],
            "client_message_id": f"draft-{uuid4().hex[:24]}",
        })
        return {**out, "chat": picked[0].get("title")}

    def request_approval(
        self,
        *,
        action_summary: str,
        command_or_diff: str,
        risk_level: str = "high",
        ttl_seconds: int = 300,
        ring: bool = False,
        one_of_several: bool = False,
    ) -> dict[str, Any]:
        """Request explicit owner approval on Telbox before a high-blast-radius action.
        ``one_of_several``: others wait at the same time, so only a card the server tracks will do.
        A plain "approve" to one of several plain or spoken cards would go to the newest.

        The card shows the command itself, apart from the agent's words, and "approved" comes with
        ``command_sha256``: what was approved is that command, exactly."""
        from telbox_coding_bridge.hooks import matches_destructive_pattern

        self._stop_if_cancelled()  # one of several, cancelled before it was sent
        norm_risk = risk_level if risk_level in ("medium", "high", "critical") else "high"
        if norm_risk == "medium" and matches_destructive_pattern(
            command_or_diff, self.client.config.approval_patterns
        ):
            norm_risk = "high"  # the agent does not get to make the hook's own commands answerable by voice
        ttl = max(15, min(1800, int(ttl_seconds)))
        bot = self.ensure_bot()
        bot_id = str(bot["bot_id"])
        if bot.get("status") != "active":
            return {
                "decision": "denied",
                "reason": f"Telbox bot '{self.bot_name}' is still pending owner allow.",
                "bot_id": bot_id,
            }

        code = mint_confirmation_code(4)
        sha = command_sha256(command_or_diff)
        command = visible(command_or_diff)
        summary = fit(plain_text(action_summary), 800)
        # The server may quote each line of the summary (2 characters) and close a code block (4).
        # Its own lines and the ones of the cards below fit CARD_LINES.
        room = min(DETAIL_MAX, CARD_MAX - CARD_LINES - len(summary) - 2 * summary.count("\n") - 6)
        shown = fit(command, room)
        # The command travels apart from the agent's words, and the server builds the card from both.
        exact = command_or_diff if shown == command and len(command_or_diff) <= room else shown
        # For a server that does not take that yet, the same card in one text: what to know about the
        # command first, then the agent's words in one line that cannot start like a line of the card.
        notes = []
        if shown != command:
            notes.append("Only a part of the command is shown on this card.")
        if len(command) > VOICE_COMMAND_CHARS:
            notes.append(f"The command is {len(command):,} characters long. Read it to the end before you approve.")
        words = f"Request: {one_line(summary)}"
        asked = "\n".join([*notes, words, "", "Command / Change:", shown])
        # That server does not know a part is missing: only a tap may answer such a card.
        tap_risk = "high" if norm_risk == "medium" and shown != command else norm_risk
        clip = None
        if self.client.config.mode == "walkie" and not ring and not one_of_several:
            clip = self._tts_fn(
                f"Approval needed for {norm_risk} risk action: {one_line(fit(summary, 550))}. "
                f"Read the command on the card, then reply approve { ' '.join(code) } or reject in Telbox.",
                preferred_voice=self.client.config.tts_voice,
                enabled=self.client.config.tts_enabled,
            )
        # shortcut: a spoken walkie card is not server-tracked (the server refuses actions with
        # voice_audio), so it never rings; upgrade when the server takes both in one message.
        if not isinstance(clip, WalkieClip):
            actions = {"type": "approval", "risk": norm_risk, "expires_in_seconds": max(30, ttl)}
            for card in (
                {"content": summary, "actions": {**actions, "detail": exact, "detail_sha256": sha}},
                {"content": asked, "actions": {**actions, "risk": tap_risk}},
            ):
                tracked = self._tracked_approval(bot_id, card, ring_after=0.0 if ring else RING_AFTER_SECONDS)
                if tracked is not None:
                    return {**tracked, "command_sha256": sha}
            if one_of_several:
                return {"decision": "denied", "reason": "This Telbox server takes one approval at a time. Ask for this one alone."}

        norm_risk = tap_risk
        voice_note = (
            f"Voice replies MUST say '{code}' for critical actions."
            if norm_risk == "critical"
            else f"Reply 'APPROVE {code}' or 'REJECT'."
        )
        card = "\n".join(
            [
                f"[Approval Required: {norm_risk.upper()}]",
                asked,
                "",
                f"To allow: reply APPROVE {code}",
                "To block: reply REJECT",
                f"Expires in {ttl}s. {voice_note}",
            ]
        )

        send_args: dict[str, Any] = {
            "bot_id": bot_id,
            "content": card,
            "client_message_id": f"approval-{code}-{uuid4().hex[:16]}",
        }
        if isinstance(clip, WalkieClip):
            send_args["voice_audio"] = clip.to_mcp_voice_audio()

        waiter_id = routing.register_waiter(
            self.brand.key,
            conversation_id=self.conversation_id,
            ttl_seconds=float(ttl),
            code=code,
            config_path=self.client.config_path,
        )
        try:
            sent, _ = self._send_bot_message_compat(send_args)
            self._record_sent(sent, waiter_id)
            deadline = time.monotonic() + float(ttl)
            while True:
                reply = self.next_reply(bot_id, waiter_id, deadline=deadline)
                if reply is None:
                    break
                reply_text = str(reply.get("text") or "")
                is_voice = reply.get("content_type") == "voice"
                verdict, reason = parse_approval_reply(
                    reply_text,
                    code=code,
                    is_voice=is_voice,
                    risk_level=norm_risk,
                )
                if verdict in ("approved", "rejected"):
                    decision = "approved" if verdict == "approved" else "denied"
                    self._post_note(
                        bot_id,
                        f"Approval receipt [{code}]: {decision.upper()} ({one_line(fit(action_summary, 300))})",
                    )
                    return {
                        "decision": decision,
                        "reason": reason,
                        "command_sha256": sha,
                        "confirmation_code": code,
                        "reply_input_kind": "voice" if is_voice else "text",
                        "reply_message_id": reply.get("message_id"),
                    }
                # The reply lacked the code (critical voice), named another code, or was
                # unclear: say so and keep waiting.
                if verdict == "needs_code":
                    self._post_note(
                        bot_id,
                        f"Critical action still waiting: reply 'APPROVE {code}' in text (or speak code {code}) or 'REJECT'.",
                    )
                elif verdict == "wrong_code":
                    self._post_note(
                        bot_id,
                        f"That code does not match this request. Still waiting: reply 'APPROVE {code}' or 'REJECT'.",
                    )
                else:
                    # Not an answer to this approval (often a new instruction): keep it for
                    # this conversation, which reads it when it resumes, instead of eating it.
                    routing.enqueue_reply(
                        self.brand.key,
                        text=reply_text,
                        input_kind=str(reply.get("content_type") or "text"),
                        message_id=str(reply.get("message_id") or "") or None,
                        conversation_id=self.conversation_id,
                        config_path=self.client.config_path,
                    )
                    self._post_note(
                        bot_id,
                        f"Kept your message for {self.bot_name}. Approval [{code}] is still waiting: "
                        f"reply 'APPROVE {code}' or 'REJECT'.",
                        delivery_notice="not_started",
                        about=reply.get("message_id"),
                    )
        finally:
            self._finish_waiter(waiter_id)

        self._post_note(
            bot_id,
            f"Approval receipt [{code}]: EXPIRED after {ttl}s; action stayed blocked.",
        )
        return {
            "decision": "expired",
            "reason": f"Timed out after {ttl}s without owner approval; action blocked.",
            "confirmation_code": code,
        }

    def _tracked_approval(
        self, bot_id: str, card: dict[str, Any], *, ring_after: float
    ) -> dict[str, Any] | None:
        """Approval on a card the server tracks: the server mints the code (it never reaches
        this agent), decides the answer and posts the one receipt. ``ring_after`` seconds into
        the wait the owner's phone is rung, once, if the owner allows that for this bot and risk.
        None when the server is too old for this ``card`` (its content and actions): the caller
        sends an older shape."""
        ttl, sha = card["actions"]["expires_in_seconds"], card["actions"].get("detail_sha256")
        waiter_id = routing.register_waiter(
            self.brand.key,
            conversation_id=self.conversation_id,
            ttl_seconds=float(ttl),
            config_path=self.client.config_path,
        )
        answer_id: str | None = None
        try:
            try:
                sent, _ = self._send_bot_message_compat(
                    {
                        "bot_id": bot_id,
                        **card,
                        "client_message_id": f"approval-ring-{uuid4().hex[:16]}",
                    }
                )
            except RemoteMCPError as err:
                if _is_schema_refusal(err):
                    return None
                raise
            # A registered wait with its outbound record: the relay hands the owner's reply to
            # this wait instead of starting a new instruction with it.
            self._record_sent(sent, waiter_id)
            card_id = str(sent.get("message_id") or "")
            bot_id = str(sent.get("bot_id") or bot_id)  # the bot the card was sent as
            # The server settles an unanswered card on a read after its expiry, hence the 5 s.
            deadline = time.monotonic() + float(ttl) + 5
            ring = _Ring(self.client, bot_id, card_id, after=ring_after)
            limited = 0  # rate limits in a row
            while (left := deadline - time.monotonic()) > 0:
                self._stop_if_cancelled()
                to_ring = ring.due - time.monotonic()
                if to_ring <= 0:
                    ring.ring()
                    continue
                hold = max(1, min(25, int(min(left, to_ring))))
                wait = {"bot_id": bot_id, "reply_to_message_id": card_id, "timeout_seconds": hold}
                try:
                    # A hook is killed at its own timeout: a hung read must end soon after the wait.
                    out = self.client.call_tool("wait_for_bot_updates", wait, timeout=hold + 15.0)
                except RemoteMCPError as err:
                    # Other readers on this account can use up the read budget: wait, never fail.
                    if not _is_rate_limited(err):
                        raise
                    limited += 1
                    time.sleep(min(card_wait_retry_seconds(limited), max(0.0, deadline - time.monotonic())))
                    continue
                limited = 0
                if out.get("answered"):
                    answer = out.get("answer")
                    answer = answer if isinstance(answer, dict) else {}
                    answer_id = str(answer.get("reply_message_id") or "") or None
                    decision = {"approved": "approved", "expired": "expired"}.get(
                        str(answer.get("decision")), "denied"
                    )
                    reason = f"Owner answered on Telbox ({answer.get('decision')})."
                    if decision == "approved" and sha and answer.get("detail_sha256") != sha:
                        decision, reason = "denied", "The answer does not name this command. Ask again."
                    return {
                        "decision": decision,
                        "reason": reason,
                        "reply_message_id": answer_id,
                        "message_id": card_id,
                        "ring": ring.result,
                    }
            return {
                "decision": "expired",
                "reason": f"Timed out after {ttl}s without owner approval; action blocked.",
                "message_id": card_id,
                "ring": ring.result,
            }
        finally:
            self._finish_waiter(waiter_id, answer_id)

    def ack_messages(
        self,
        bot_id: str,
        message_ids: list[str],
        *,
        status: str = "read",
    ) -> dict[str, Any]:
        clean = [m.strip() for m in message_ids if isinstance(m, str) and m.strip()]
        if not clean:
            return {"supported": False}
        try:
            out = self.client.call_tool(
                "ack_bot_messages",
                {"bot_id": bot_id, "message_ids": clean[:50], "status": status},
            )
            return {"supported": True, **out}
        except RemoteMCPError as err:
            return {"supported": False, "code": err.code}

    def react_message(
        self,
        bot_id: str,
        message_id: str,
        *,
        emoji: str | None = None,
        remove_emoji: str | None = None,
    ) -> dict[str, Any]:
        mid = message_id.strip()
        if not mid or (not emoji and not remove_emoji):
            return {"supported": False}
        payload: dict[str, Any] = {"bot_id": bot_id, "message_id": mid}
        if emoji:
            payload["emoji"] = emoji
        if remove_emoji:
            payload["remove_emoji"] = remove_emoji
        try:
            out = self.client.call_tool("react_bot_message", payload)
            return {"supported": True, **out}
        except RemoteMCPError as err:
            return {"supported": False, "code": err.code}

    def update_activity(
        self,
        bot_id: str,
        *,
        kind: str,
        status_text: str | None = None,
        status_message_id: str | None = None,
        label: str | None = None,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"bot_id": bot_id, "kind": kind}
        if status_text:
            payload["status_text"] = status_text[:280]
        if status_message_id:
            payload["status_message_id"] = status_message_id
        if label:
            payload["label"] = label[:60]
        if ttl_seconds is not None:
            payload["ttl_seconds"] = int(ttl_seconds)
        try:
            out = self.client.call_tool("set_bot_activity", payload)
            return {"supported": True, **out}
        except RemoteMCPError as err:
            return {"supported": False, "code": err.code}

    def _post_note(
        self, bot_id: str, text: str, *, delivery_notice: str | None = None, about: str | None = None, silent: bool = True
    ) -> str | None:
        """Post words of the plugin's own. Returns the error code if Telbox did not take them.
        ``delivery_notice``: they say what became of the owner's message ``about``. The phone reads
        that state, so on a call they are not taken for the agent's own answer."""
        said_once = hashlib.sha256(f"{about}\n{text}".encode()).hexdigest() if about else uuid4().hex
        args: dict[str, Any] = {
            "bot_id": bot_id,
            "content": text,
            "silent": silent,
            "client_message_id": f"rcpt-{said_once[:24]}",
        }
        if delivery_notice:
            args["delivery_notice"] = delivery_notice
            if about:
                args["delivery_notice_for"] = about
        try:
            sent, _ = self._send_bot_message_compat(args)
        except RemoteMCPError as err:
            return err.code
        if self.conversation_id:
            # Quoting a receipt answers the conversation it came from. Without a known
            # conversation it is not recorded, so it cannot become the "newest message".
            routing.record_outbound(
                self.brand.key,
                message_id=str(sent.get("message_id") or "") or None,
                conversation_id=self.conversation_id,
                config_path=self.client.config_path,
            )
        return None


def bridge_status_report(
    cfg: BridgeConfig,
    *,
    host: str = "generic",
    config_path: Any = None,
) -> dict[str, Any]:
    brand = resolve_host_brand(host)
    tts_backend = detect_local_tts_backend()
    has_token = bool(cfg.effective_access_token())
    key = f"{cfg.api_base_url}|{brand.key}|{brand.default_bot_name.lower()}"
    cached_bot = cfg.host_bots.get(key)
    # Why the bridge signed itself out: the server refused the stored grant and it was cleared.
    auth_error = None if has_token else (cfg.auth_failure if isinstance(cfg.auth_failure, dict) else None)
    if has_token:
        next_step = "Ready to message on Telbox AI."
    elif auth_error:
        next_step = (
            "Your Telbox sign-in expired or was revoked. Call telbox_connect (or open the Telbox AI "
            "panel) to sign in again."
        )
    else:
        next_step = "Call telbox_connect (or open the Telbox AI panel) to connect your Telbox account."
    return {
        "authenticated": has_token,
        "auth_error": auth_error,
        "host": brand.key,
        "bot_name": brand.default_bot_name,
        "cached_bot": cached_bot,
        "client_id": cfg.client_id,
        "api_base_url": cfg.api_base_url,
        "mcp_url": cfg.mcp_url,
        "mode": cfg.mode,
        "inbound_wake_mode": cfg.inbound_wake_mode,
        "reply_fallback_conversation_id": routing.fallback_conversation(brand.key, config_path=config_path),
        "wait_timeout_seconds": cfg.wait_timeout_seconds,
        "auto_stop_checkin": cfg.auto_stop_for(brand.key),
        "gate_destructive_commands": cfg.remote_approval_for(brand.key),
        "live_activity_enabled": cfg.live_activity_for(brand.key),
        "local_tts_backend": tts_backend,
        "tts_enabled": cfg.tts_enabled,
        "next_step": next_step,
    }
