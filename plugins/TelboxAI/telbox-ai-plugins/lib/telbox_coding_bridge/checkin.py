"""Unified Phase 1 check-in coordinator (silent, card, walkie) and phone approval gate."""

from __future__ import annotations

import contextlib
import functools
import re
import secrets
import time
from typing import Any
from uuid import uuid4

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
    lines = [f"[{milestone.strip()}]", summary.strip()]
    if question and question.strip():
        lines.append("")
        lines.append(question.strip())
    if options:
        lines.append("")
        for idx, opt in enumerate(options, 1):
            lines.append(f"{idx}. {opt.strip()}")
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
    ) -> None:
        self.client = client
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

    def bootstrap_updates(self, bot_id: str, *, fresh_window_seconds: float = 120.0) -> list[dict[str, Any]]:
        """First run on a machine: move past the chat's history, but return owner messages
        sent in the last ``fresh_window_seconds`` (typically the first reply right after
        connecting), so those are routed instead of skipped."""
        from datetime import datetime, timezone

        cutoff = time.time() - max(0.0, fresh_window_seconds)
        fresh: list[dict[str, Any]] = []
        out = self._read_now(bot_id, None)
        hops = 0
        while True:
            for msg in out.get("messages") or []:
                if not isinstance(msg, dict) or msg.get("sender_kind") != "owner":
                    continue
                raw = str(msg.get("created_at") or "").strip()
                try:
                    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                except ValueError:
                    continue
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt.timestamp() >= cutoff:
                    fresh.append(msg)
            cursor = out.get("next_cursor")
            hops += 1
            if out.get("has_more") is not True or not isinstance(cursor, str) or hops >= 20:
                return fresh
            out = self._read_now(bot_id, cursor)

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

    def _finish_waiter(self, waiter_id: str) -> None:
        """Unregister; a reply that reached the mailbox after we stopped reading is held
        for this conversation instead of being lost."""
        for msg in routing.unregister_waiter(self.brand.key, waiter_id, config_path=self.client.config_path):
            routing.enqueue_reply(
                self.brand.key,
                text=str(msg.get("text") or ""),
                input_kind=str(msg.get("content_type") or "text"),
                message_id=str(msg.get("message_id") or "") or None,
                conversation_id=self.conversation_id,
                config_path=self.client.config_path,
            )

    def next_reply(self, bot_id: str, waiter_id: str, *, deadline: float) -> dict[str, Any] | None:
        """The next owner message routed to ``waiter_id``, or None at ``deadline`` (monotonic).

        Normally the host's inbound relay reads the chat and drops our replies into the
        mailbox. With no relay running we read the chat ourselves, and route every message
        with the same rule, so a reply meant for another conversation still reaches it.
        """
        from telbox_coding_bridge.sidecar import (
            _handle_guarded,
            ensure_bootstrapped,
            relay_leader_alive,
            send_read_receipts,
        )

        host = self.brand.key
        cfg_path = self.client.config_path
        bootstrapped = False
        account_generation = routing.codex_account_generation(cfg_path) if host == "codex" else None
        while True:
            if account_generation is not None and account_generation != routing.codex_account_generation(cfg_path):
                return None
            got = routing.take_mailbox(host, waiter_id, config_path=cfg_path)
            if got:
                return got[0]
            remaining = deadline - time.monotonic()
            if remaining <= 0.0:
                return None
            if relay_leader_alive(host, cfg_path):
                time.sleep(min(0.4, remaining))
                continue
            try:
                if not bootstrapped:
                    # Same first-run rule as the relay: history is skipped, never replayed as
                    # instructions.
                    ensure_bootstrapped(
                        host_kind=host,
                        coord=self,
                        bot_id=bot_id,
                        cfg=self.client.config,
                        config_path=cfg_path,
                        workspace_dir=None,
                        account_generation=account_generation,
                    )
                    bootstrapped = True
                    continue
                # With no relay, this loop is the one reader of the chat: it also sends the
                # read receipts owed for replies a session has taken.
                with contextlib.suppress(Exception):
                    send_read_receipts(host, self, bot_id, cfg_path)
                slice_s = round(min(15.0, max(1.0, remaining)), 2)
                try:
                    res = self.client.call_tool(
                        "wait_for_bot_updates",
                        {"bot_id": bot_id, "timeout_seconds": slice_s, "limit": 20},
                        timeout=slice_s + 15.0,
                    )
                except RemoteMCPError as err:
                    if err.code != "unknown_tool":
                        raise
                    time.sleep(min(2.0, remaining))
                    res = self.client.call_tool("get_bot_updates", {"bot_id": bot_id, "limit": 20})
            except RemoteMCPError as err:
                # Several waits reading at once can exceed the read budget; that is a reason
                # to wait longer, never to fail the check-in or approval that is waiting.
                if not _is_rate_limited(err):
                    raise
                time.sleep(min(RATE_LIMIT_WAIT_SECONDS, max(0.0, deadline - time.monotonic())))
                continue
            for msg in res.get("messages") or []:
                if isinstance(msg, dict) and msg.get("sender_kind") == "owner":
                    _handle_guarded(
                        host_kind=host,
                        message=msg,
                        coord=self,
                        bot_id=bot_id,
                        cfg=self.client.config,
                        config_path=cfg_path,
                        workspace_dir=None,
                        account_generation=account_generation,
                    )

    def _send_bot_message_compat(
        self,
        send_args: dict[str, Any],
    ) -> tuple[dict[str, Any], list[str]]:
        """Send via ``send_bot_message``, gracefully stripping Phase-1 fields on older servers."""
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
            phase1_fields = [k for k in ("silent", "voice_audio") if k in payload]
            is_schema_refusal = err.code in ("-32602", "invalid_argument", "invalid_params") or (
                "Additional properties" in err.message or "unexpected" in err.message
            )
            if phase1_fields and is_schema_refusal:
                fallback = {k: v for k, v in payload.items() if k not in ("silent", "voice_audio")}
                return self.client.call_tool("send_bot_message", fallback), phase1_fields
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
    ) -> dict[str, Any]:
        """Send a milestone check-in (`silent`, `card`, or `walkie`) and optionally await direction.

        ``automatic``: posted by a hook, not chosen by the agent; it does not mark the
        conversation as one the owner is using from the phone.
        """
        self._posting_automatically = automatic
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

        bot = self.ensure_bot()
        bot_id = str(bot["bot_id"])
        bot_status = str(bot.get("status") or "pending")
        # The replies this check-in answers (this conversation's, and any never placed).
        answered = take_pending_reactions(
            host=self.brand.key,
            config_path=self.client.config_path,
            conversation_id=self.conversation_id,
        )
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
            spoken_parts = [f"{milestone.strip()}. {summary.strip()}"]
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

        sent, stripped_fields = self._send_bot_message_compat(send_args)
        self._record_sent(sent, waiter_id)
        if bot_status == "active" and cfg.live_activity_for(self.brand.key):
            explicit_rx = (reaction_emoji or "").strip()
            for entry in answered:
                mid = str(entry.get("message_id") or "").strip()
                arrival_emoji = str(entry.get("arrival_emoji") or "👀").strip()
                completion_emoji = entry.get("completion_emoji")
                target_rx = explicit_rx if explicit_rx else (
                    completion_emoji.strip()
                    if isinstance(completion_emoji, str) and completion_emoji.strip()
                    else None
                )
                if mid and target_rx and target_rx != arrival_emoji:
                    self.react_message(bot_id, mid, emoji=target_rx, remove_emoji=arrival_emoji)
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

        if not expect_reply or sent.get("status") == "held":
            if expect_reply and sent.get("status") == "held":
                result["reply_status"] = "bot_pending_owner_allow"
                result["next_step"] = (
                    f"Allow '{self.bot_name}' in the Telbox app (Settings -> Connected apps) first."
                )
            return result

        reply = self.next_reply(bot_id, waiter_id, deadline=time.monotonic() + wait_s) if waiter_id else None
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
            receipt = f"Check-in receipt [{milestone.strip()}]: \"{reply_text[:240]}\"{chosen}"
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
    ) -> dict[str, Any]:
        """Request explicit owner approval on Telbox before a high-blast-radius action."""
        norm_risk = risk_level if risk_level in ("medium", "high", "critical") else "high"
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
        snippet = command_or_diff.strip()
        if len(snippet) > 1200:
            snippet = snippet[:1200] + "\n... (truncated)"

        voice_note = (
            f"Voice replies MUST say '{code}' for critical actions."
            if norm_risk == "critical"
            else f"Reply 'APPROVE {code}' or 'REJECT'."
        )
        card = "\n".join(
            [
                f"[Approval Required: {norm_risk.upper()}]",
                action_summary.strip(),
                "",
                f"Command / Change:\n{snippet}",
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
        if self.client.config.mode == "walkie":
            clip = self._tts_fn(
                f"Approval needed for {norm_risk} risk action: {action_summary.strip()}. "
                f"Reply approve { ' '.join(code) } or reject in Telbox.",
                preferred_voice=self.client.config.tts_voice,
                enabled=self.client.config.tts_enabled,
            )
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
                    self._post_silent_receipt(
                        bot_id,
                        f"Approval receipt [{code}]: {decision.upper()} ({action_summary.strip()[:120]})",
                    )
                    return {
                        "decision": decision,
                        "reason": reason,
                        "confirmation_code": code,
                        "reply_input_kind": "voice" if is_voice else "text",
                        "reply_message_id": reply.get("message_id"),
                    }
                # The reply lacked the code (critical voice), named another code, or was
                # unclear: say so and keep waiting.
                if verdict == "needs_code":
                    self._post_silent_receipt(
                        bot_id,
                        f"Critical action still waiting: reply 'APPROVE {code}' in text (or speak code {code}) or 'REJECT'.",
                    )
                elif verdict == "wrong_code":
                    self._post_silent_receipt(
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
                    self._post_silent_receipt(
                        bot_id,
                        f"Kept your message for {self.bot_name}. Approval [{code}] is still waiting: "
                        f"reply 'APPROVE {code}' or 'REJECT'.",
                    )
        finally:
            self._finish_waiter(waiter_id)

        self._post_silent_receipt(
            bot_id,
            f"Approval receipt [{code}]: EXPIRED after {ttl}s; action stayed blocked.",
        )
        return {
            "decision": "expired",
            "reason": f"Timed out after {ttl}s without owner approval; action blocked.",
            "confirmation_code": code,
        }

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

    def _post_silent_receipt(self, bot_id: str, text: str) -> None:
        try:
            sent, _ = self._send_bot_message_compat(
                {
                    "bot_id": bot_id,
                    "content": text,
                    "silent": True,
                    "client_message_id": f"rcpt-{uuid4().hex[:24]}",
                }
            )
        except RemoteMCPError:
            return
        if self.conversation_id:
            # Quoting a receipt answers the conversation it came from. Without a known
            # conversation it is not recorded, so it cannot become the "newest message".
            routing.record_outbound(
                self.brand.key,
                message_id=str(sent.get("message_id") or "") or None,
                conversation_id=self.conversation_id,
                config_path=self.client.config_path,
            )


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
