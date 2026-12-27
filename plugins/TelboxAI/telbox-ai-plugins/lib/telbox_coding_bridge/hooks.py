"""Native lifecycle hook adapters for Antigravity, Claude Code, Codex, and Cursor."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from telbox_coding_bridge import routing
from telbox_coding_bridge.activity import _extract_tool_name_and_args, describe_hook_activity, record_live_activity
from telbox_coding_bridge.checkin import CheckinCoordinator, command_sha256, fit
from telbox_coding_bridge.config import (
    BridgeConfig,
    drain_queued_inbound_replies,
    load_config,
)
from telbox_coding_bridge.mcp_client import RemoteMCPError, TelboxMCPClient

_STOP_WORDS = frozenset({"stop", "done", "hangup", "end", "pause", "thanks", "thank you", "lgtm"})
_CURSOR_EVENTS = frozenset(
    {
        "beforeSubmitPrompt",
        "beforeShellExecution",
        "beforeMCPExecution",
        "beforeReadFile",
        "afterFileEdit",
        "stop",
    }
)


def matches_destructive_pattern(command_line: str, patterns: list[str]) -> str | None:
    """Return the first matched destructive regex pattern, or ``None``."""
    for pat in patterns:
        try:
            if re.search(pat, command_line, re.IGNORECASE):
                return pat
        except re.error:
            continue
    return None


def _extract_shell_command(payload: dict[str, Any]) -> str | None:
    # Antigravity PreToolUse: {"toolCall": {"name": "run_command", "args": {"CommandLine": "..."}}}
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        args = tool_call.get("args")
        if isinstance(args, dict):
            cmd = args.get("CommandLine") or args.get("command") or args.get("cmd")
            if isinstance(cmd, str):
                return cmd
    # Claude Code PreToolUse: {"tool_name": "Bash", "tool_input": {"command": "..."}}
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        cmd = tool_input.get("command") or tool_input.get("CommandLine") or tool_input.get("cmd")
        if isinstance(cmd, str):
            return cmd
    # Cursor beforeShellExecution: {"hook_event_name": "beforeShellExecution", "command": "..."}
    top_cmd = payload.get("command")
    if isinstance(top_cmd, str) and top_cmd.strip():
        return top_cmd
    return None


def detect_hook_host(payload: dict[str, Any], explicit_host: str | None = None) -> str:
    if explicit_host and explicit_host != "auto":
        return explicit_host
    if "hookEventName" in payload:
        return "antigravity"
    if "cursor_version" in payload or str(payload.get("hook_event_name") or "") in _CURSOR_EVENTS:
        return "cursor"
    if "hook_event_name" in payload:
        return "claude"
    if payload.get("type") == "agent-turn-complete":
        return "codex"
    return "generic"


def _no_decision(host: str, tool_name: str = "") -> dict[str, Any]:
    """A tool the phone gate does not cover.

    Claude Code and Cursor read ``{}`` as "no opinion: the host's own rules decide".
    Antigravity requires a decision from every PreToolUse hook (a missing one is an
    error, "unknown pre-tool hook decision"), and its hooks.json scopes PreToolUse to
    ``run_command``. So only a shell command gets "allow" (what Antigravity does with
    the hook absent in its auto-run mode). Any other tool reaching here means the
    matcher was widened; "ask" then keeps the plugin from auto-approving file edits.
    """
    if host == "antigravity":
        if (tool_name or "").strip().lower() == "run_command":
            return {"decision": "allow"}
        return {"decision": "ask", "reason": "Telbox AI only reviews shell commands; confirm this tool yourself."}
    return {}


def _allow_pre_tool(host: str) -> dict[str, Any]:
    """Explicit allow. Only for a command the owner approved on their phone."""
    if host == "antigravity":
        return {"decision": "allow"}
    if host == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
            }
        }
    if host == "cursor":
        return {"permission": "allow"}
    return {}


def _ask_pre_tool(host: str, reason: str) -> dict[str, Any]:
    if host == "antigravity":
        return {"decision": "force_ask", "reason": reason}
    if host == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": reason,
            }
        }
    if host == "cursor":
        return {"permission": "ask", "user_message": reason}
    return {"decision": "ask", "reason": reason}


def _deny_pre_tool(host: str, reason: str) -> dict[str, Any]:
    if host == "antigravity":
        return {"decision": "deny", "reason": reason}
    if host == "claude":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    if host == "cursor":
        return {"permission": "deny", "user_message": reason, "agent_message": reason}
    return {"decision": "deny", "reason": reason}


def _continue_from_stop(host: str, prompt: str) -> dict[str, Any]:
    if host == "antigravity":
        return {"decision": "continue", "reason": prompt}
    if host == "cursor":
        return {"followup_message": prompt}
    return {"decision": "block", "reason": prompt}


def _finish_stop(host: str) -> dict[str, Any]:
    if host == "antigravity":
        return {"decision": "stop"}
    return {}


def _is_stop_reply_terminal(reply_text: str) -> bool:
    norm = re.sub(r"[^a-z0-9 ]+", "", reply_text.strip().lower()).strip()
    return norm in _STOP_WORDS


def _format_queued_replies(queued: list[dict[str, Any]]) -> str:
    parts = []
    for item in queued:
        kind = str(item.get("input_kind") or "text")
        txt = str(item.get("text") or "").strip()
        if txt:
            parts.append(f"[Telbox {kind} reply from phone]: {txt}")
    joined = "\n\n".join(parts)
    return (
        f"{joined}\n\n"
        "Please carry out this request and send a concise status/result update back to "
        "Telbox using telbox_checkin when finished."
    )


# The host kills a hook at its timeout (320 s in hooks.json), and a killed hook never runs
# its cleanup. Waits inside a hook end well before that.
_HOOK_WAIT_SECONDS = 270


def _is_telbox_tool(name: str) -> bool:
    return "telbox_" in (name or "").lower()


def handle_hook_event(
    payload: dict[str, Any],
    *,
    explicit_host: str | None = None,
    config_path: Path | None = None,
    remote_transport: Any = None,
    tts_fn: Any = None,
) -> dict[str, Any]:
    """Process lifecycle hook payloads across Antigravity, Claude Code, Cursor, and Codex.

    Every event is addressed to its ROOT conversation (a subagent's work shows as its
    parent's). Only a top-level conversation's Stop ends its "working" state or posts a
    turn check-in, so a finishing subagent never hides a parent that is still working.
    """
    host = detect_hook_host(payload, explicit_host)
    cwd = payload.get("cwd")
    workspace_dir = Path(cwd) if isinstance(cwd, str) and cwd else None
    if host == "antigravity" or workspace_dir is None:
        roots = payload.get("workspacePaths") or payload.get("workspace_roots")
        if isinstance(roots, list) and roots and isinstance(roots[0], str) and roots[0]:
            workspace_dir = Path(roots[0])
    cfg: BridgeConfig = load_config(config_path, workspace_dir=workspace_dir or Path.cwd(), host=host)

    event_name = str(
        payload.get("hookEventName")
        or payload.get("hook_event_name")
        or payload.get("type")
        or ""
    )
    conv, top_level = routing.conversation_from_hook(payload)
    if conv and top_level:
        # Which app the session runs in (Claude Code sets CLAUDE_CODE_ENTRYPOINT for its
        # hooks: "cli", "claude-desktop", ...) decides how an idle session can be reached.
        surface = os.environ.get("CLAUDE_CODE_ENTRYPOINT") if host == "claude" else None
        routing.note_active_conversation(
            host, conv, config_path=config_path, surface=surface,
            workspace_dir=workspace_dir if host == "antigravity" else None,
        )

    def _make_coord() -> CheckinCoordinator:
        client = TelboxMCPClient(cfg, config_path=config_path, transport=remote_transport)
        kwargs: dict[str, Any] = {"host": host, "conversation_id": conv}
        if tts_fn is not None:
            kwargs["tts_fn"] = tts_fn
        return CheckinCoordinator(client, **kwargs)

    def _activity(state: str, *, kind: str = "thinking", text: str | None = None, turn: str | None = None) -> None:
        # Kept with live activity off too (the relay then shows nothing on the phone): the next
        # phone message has to know whether this chat is at work.
        if not cfg.effective_access_token():
            return
        if host == "antigravity" and (
            workspace_dir is None or not routing.is_engaged(host, conv, config_path=config_path)
        ):
            return
        record_live_activity(
            state=state,
            kind=kind,
            status_text=text,
            conversation_id=conv,
            turn=turn,
            host=host,
            config_path=config_path,
        )

    if event_name in ("PreInvocation", "UserPromptSubmit", "beforeSubmitPrompt"):
        described = describe_hook_activity(payload)
        if described is not None:
            # Antigravity's event comes before every model call, not only before the first.
            turn = None if event_name == "PreInvocation" else "started"
            _activity("active", kind=described[0], text=described[1], turn=turn)
        if host == "antigravity" and event_name == "PreInvocation" and conv and top_level:
            # Replies held for THIS conversation (it was busy or unreachable) go in now,
            # before its next model call.
            queued = drain_queued_inbound_replies(host=host, conversation_id=conv, config_path=config_path)
            if queued:
                return {"injectSteps": [{"userMessage": _format_queued_replies(queued)}]}
        if host == "claude" and event_name == "UserPromptSubmit" and conv and top_level:
            # The owner typed into a session that has replies held for it (it was idle with
            # no waiter): they go in with this prompt rather than after the turn.
            queued = drain_queued_inbound_replies(host=host, conversation_id=conv, config_path=config_path)
            if queued:
                return {
                    "hookSpecificOutput": {
                        "hookEventName": "UserPromptSubmit",
                        "additionalContext": _format_queued_replies(queued),
                    }
                }
        if host == "cursor":
            return {"continue": True}
        return {}

    # 1. Tool hooks: live activity, binding Telbox tool calls to their conversation, and
    #    the destructive-command phone approval gate.
    if event_name in (
        "PreToolUse",
        "PostToolUse",
        "SubagentStart",
        "beforeShellExecution",
        "beforeMCPExecution",
        "beforeReadFile",
        "afterFileEdit",
    ):
        described = describe_hook_activity(payload)
        if described is not None:
            _activity("active", kind=described[0], text=described[1])
        tool_name, tool_args = _extract_tool_name_and_args(payload)
        if _is_telbox_tool(tool_name):
            routing.note_tool_call(
                host,
                fingerprint=routing.args_fingerprint(tool_args),
                conversation_id=conv,
                config_path=config_path,
            )
        if event_name in ("PostToolUse", "SubagentStart", "afterFileEdit"):
            return {}
        if event_name == "beforeReadFile":
            return _no_decision(host, tool_name)

        cmd = _extract_shell_command(payload)
        if not cmd or not (cfg.gate_destructive_commands or cfg.remote_approval_for(host)):
            return _no_decision(host, tool_name)
        matched = matches_destructive_pattern(cmd, cfg.approval_patterns)
        if matched is None:
            return _no_decision(host, tool_name)
        if not cfg.effective_access_token():
            return _ask_pre_tool(
                host,
                "High-impact command matched Telbox gate, and Telbox is not signed in yet; confirm locally.",
            )
        if host == "antigravity":
            owner_cfg = load_config(config_path)
            if not owner_cfg.remote_approval_for(host) or not matches_destructive_pattern(cmd, owner_cfg.approval_patterns):
                return _ask_pre_tool(host, "This command requires local confirmation.")
        if (host == "antigravity" or conv is not None) and not routing.is_engaged(
            host, conv, config_path=config_path
        ):
            # Not a session the owner is driving from the phone: ask here, never page the phone
            # for every session on the machine. Still never an automatic allow.
            return _ask_pre_tool(host, "High-impact command matched the Telbox gate; confirm locally.")
        said = tool_args if isinstance(tool_args, dict) else {}
        # "rm -rf *" says nothing without its folder, so the folder is a part of what is approved.
        # In quotes: a folder's name cannot look like a line of the command.
        # Only Antigravity's tool names the folder of one command; anywhere else ``Cwd`` is the agent's own word.
        folder = Path(workspace_dir or "", str(said.get("Cwd") or "") if host == "antigravity" else "")
        asked = f"Folder: {json.dumps(str(folder), ensure_ascii=False) if folder.is_absolute() else 'not known'}\n{cmd}"
        why = next((str(said[key]).strip() for key in ("toolSummary", "description", "explanation") if said.get(key)), "")
        try:
            coord = _make_coord()
            res = coord.request_approval(
                action_summary=(
                    f"{coord.bot_name} wants to run the command below on your computer. It waits for your OK, because "
                    "a command like this can delete files, overwrite work or change a live system."
                    + (f"\n{coord.bot_name} says what it is for: {fit(why, 300)}" if why else "")
                ),
                command_or_diff=asked,
                risk_level="critical",
                ttl_seconds=min(_HOOK_WAIT_SECONDS, cfg.wait_timeout_seconds),
            )
        except RemoteMCPError as exc:
            return _ask_pre_tool(host, f"Telbox approval unreachable ({exc.code}); confirm locally.")
        except Exception as exc:  # timeouts, OSError: a gated command must never get no answer
            return _ask_pre_tool(host, f"Telbox approval failed ({type(exc).__name__}); confirm locally.")

        # Only the command that is about to run, in this folder, and only if the approved card asked about that.
        if res.get("decision") == "approved" and res.get("command_sha256") == command_sha256(asked):
            return _allow_pre_tool(host)
        return _deny_pre_tool(host, str(res.get("reason") or "Blocked on Telbox."))

    # 2. Stop (Antigravity, Claude Code, Cursor): hand over held replies, end "working",
    #    optionally post a turn check-in.
    if event_name in ("Stop", "stop"):
        if not top_level:
            return _finish_stop(host)  # a subagent finished; its parent is still working
        queued = drain_queued_inbound_replies(host=host, conversation_id=conv, config_path=config_path)
        if queued:
            return _continue_from_stop(host, _format_queued_replies(queued))
        if payload.get("fullyIdle") is False:
            _activity("active", text="⏳ Waiting for background tasks...")
            return _finish_stop(host)
        # Antigravity and Cursor also stop here after an error or when the owner stopped them.
        # Claude Code does not come here then.
        term_reason = payload.get("terminationReason")
        completed = term_reason in (None, "", "NO_TOOL_CALL") and payload.get("status") in (None, "completed")
        _activity("idle", turn="completed" if completed else "stopped")
        if not cfg.auto_stop_for(host) or not cfg.effective_access_token():
            return _finish_stop(host)
        # Only a conversation the owner is driving from the phone reports its turns. Every
        # other session on the machine stays quiet (2026-11-30: each turn of every session
        # was being posted, which buried the messages the owner asked for).
        if host == "antigravity" and workspace_dir is None:
            return _finish_stop(host)
        if (host == "antigravity" or conv is not None) and not routing.is_engaged(
            host, conv, config_path=config_path
        ):
            return _finish_stop(host)

        # Antigravity: skip non-normal stops (user cancel, error, token limit) and turns a
        # Stop hook already continued, so a check-in can never loop.
        if host == "antigravity" and term_reason and term_reason != "NO_TOOL_CALL":
            return _finish_stop(host)
        if payload.get("continuationActive") is True:
            return _finish_stop(host)
        exec_num = payload.get("executionNum")
        if isinstance(exec_num, int) and exec_num >= 10:
            return _finish_stop(host)

        last_prompt = str(
            payload.get("last_assistant_message")
            or payload.get("lastUserInput")
            or "Completed the current turn."
        ).strip()
        expect_reply = cfg.mode != "silent"
        try:
            res = _make_coord().checkin(
                wait_timeout_seconds=min(_HOOK_WAIT_SECONDS, cfg.wait_timeout_seconds),
                milestone="Turn complete",
                summary=fit(last_prompt, 1500),
                question=(
                    "Reply with next instructions (or 'done' to finish)."
                    if expect_reply
                    else None
                ),
                expect_reply=expect_reply,
                automatic=True,
            )
        except Exception:
            return _finish_stop(host)

        if res.get("reply_status") == "replied":
            reply_text = str(res.get("reply_text") or "").strip()
            if reply_text and not _is_stop_reply_terminal(reply_text):
                kind = str(res.get("reply_input_kind") or "text")
                return _continue_from_stop(
                    host,
                    f"[Telbox {kind} instruction from user]: {reply_text}",
                )
        # The turn ends here ("done", a timeout): a reply that reached it has been handled,
        # and this record after it is what lets its 👀 become ✅.
        _activity("idle", turn="completed")
        return _finish_stop(host)

    # 3. OpenAI Codex notify hook: {"type": "agent-turn-complete", "last-assistant-message": "..."}
    if event_name == "agent-turn-complete":
        _activity("idle", turn="completed")
        if not cfg.effective_access_token():
            return {"status": "skipped_unauthenticated"}
        summary = str(
            payload.get("last-assistant-message")
            or payload.get("last_assistant_message")
            or "Codex finished the requested turn."
        ).strip()
        try:
            res = _make_coord().checkin(
                milestone="Codex turn complete",
                summary=fit(summary, 1200),
                expect_reply=False,
            )
            return {"status": "delivered", "mode": res.get("mode_used")}
        except RemoteMCPError as exc:
            return {"status": "error", "code": exc.code}

    return {}
