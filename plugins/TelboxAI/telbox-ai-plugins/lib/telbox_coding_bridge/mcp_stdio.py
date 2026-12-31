"""Stdio JSON-RPC 2.0 MCP server + MCP App UI (ui://) for Antigravity, Claude Code, and Codex."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import queue
import sys
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, BinaryIO, Callable
from urllib.parse import parse_qsl, urlsplit

from telbox_coding_bridge import __version__, routing
from telbox_coding_bridge.assets import resolve_host_brand
from telbox_coding_bridge.checkin import CheckinCoordinator, RequestCancelled, bridge_status_report
from telbox_coding_bridge.config import (
    CANONICAL_MCP_RESOURCE,
    COMPAT_BOT_SCOPE,
    DEFAULT_SCOPES,
    VALID_INBOUND_WAKE_MODES,
    VALID_MODES,
    BridgeConfig,
    OAuthFlowError,
    build_browser_only_consent_url,
    build_web_consent_url,
    check_device_token_once,
    clear_pending_device_auth,
    pending_device_auth_lock,
    load_config,
    load_pending_device_auth,
    refresh_if_expiring,
    register_device_client,
    revoke_oauth_token,
    save_account_change,
    save_config,
    save_pending_device_auth,
    save_workspace_preferences,
    set_tokens,
    start_device_authorization,
    with_consent_bot,
)
from telbox_coding_bridge.mcp_client import RemoteMCPError, TelboxMCPClient

SUPPORTED_PROTOCOL_VERSION = "2025-06-18"
APP_URI = "ui://telbox-ai/app.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"
# As many as a user can weigh in one call.
MAX_APPROVALS = 4
RISK_LEVEL = {"type": "string", "enum": ["medium", "high", "critical"], "default": "high"}

PANE_UI_META: dict[str, Any] = {
    "ui": {
        "resourceUri": APP_URI,
        "visibility": ["model", "app"],
    },
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "Telbox AI"},
            {"type": "global", "title": "Telbox AI"},
        ]
    },
}

INLINE_UI_META: dict[str, Any] = {
    "ui": {
        "resourceUri": APP_URI,
        "visibility": ["model", "app"],
    }
}

APP_ONLY_META: dict[str, Any] = {
    "ui": {
        "visibility": ["app"],
    }
}

UI_EXTENSION_ID = "io.modelcontextprotocol/ui"


def client_renders_app_ui(init_params: dict[str, Any]) -> bool:
    """Did the host say, at `initialize`, that it renders MCP App UIs?

    `visibility: ["app"]` is only a hint that a UI-capable host enforces by hiding the
    tool from the model. A host with no ui:// renderer (Claude Code, Codex) ignores it,
    so the app-only tools (save a token, change preferences, log out) would be handed
    to the model, and a prompt-injected agent could swap in an attacker's account or
    switch the phone-approval gate off. The initialize params come from the host
    process, not from the model, so they are a trustworthy signal.
    """
    caps = init_params.get("capabilities") if isinstance(init_params.get("capabilities"), dict) else {}
    exts = caps.get("extensions") if isinstance(caps.get("extensions"), dict) else {}
    ui_ext = exts.get(UI_EXTENSION_ID)
    if isinstance(ui_ext, dict):
        mimes = ui_ext.get("mimeTypes")
        if isinstance(mimes, list) and APP_MIME_TYPE in mimes:
            return True
    # Antigravity renders the panel through its own `com.google.antigravity/ui` entrypoints.
    if any(isinstance(k, str) and k.startswith("com.google.antigravity") for k in exts):
        return True
    info = init_params.get("clientInfo") if isinstance(init_params.get("clientInfo"), dict) else {}
    return "antigravity" in str(info.get("name") or "").lower()


def _is_app_only(tool: dict[str, Any]) -> bool:
    meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else {}
    ui = meta.get("ui") if isinstance(meta.get("ui"), dict) else {}
    return ui.get("visibility") == ["app"]

LOCAL_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "telbox_status",
        "title": "Telbox AI",
        "description": (
            "Check Telbox AI connection state, active bot identity, current update "
            "mode (silent, card, or walkie), local TTS readiness, and open the Telbox AI panel. "
            "Finishes an existing connection request if the owner has approved it."
        ),
        "_meta": PANE_UI_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "Optional current conversation UUID to bind incoming Telbox replies.",
                },
            },
        },
    },
    {
        "name": "telbox_connect",
        "title": "Connect Telbox AI",
        "description": (
            "Open the interactive Telbox AI connection card (scan QR inside Telbox -> Link a device, "
            "or sign in via browser with Email) when Telbox is not yet authenticated. "
            "Run it again to finish an existing connection request."
        ),
        "_meta": INLINE_UI_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "client_id": {
                    "type": "string",
                    "description": "Optional approved public OAuth client_id override.",
                },
                "open_browser": {
                    "type": "boolean",
                    "description": "Automatically open the Telbox consent page in the default browser.",
                },
                "wait_for_approval": {
                    "type": "boolean",
                    "default": False,
                    "description": "For CLI/TUI hosts without UI cards: wait until the user taps Allow.",
                },
                "wait_timeout_seconds": {
                    "type": "integer",
                    "minimum": 10,
                    "maximum": 600,
                    "default": 180,
                },
            },
        },
    },
    {
        "name": "telbox_configure_checkin",
        "description": (
            "Configure how this coding agent checks in with the user on Telbox: "
            "'silent' (log progress without push buzz), 'card' (milestone summary + text/voice "
            "reply), or 'walkie' (local-TTS spoken audio brief + written card + voice/text reply)."
        ),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": ["silent", "card", "walkie"],
                    "description": "Milestone check-in mode.",
                },
                "inbound_wake_mode": {
                    "type": "string",
                    "enum": ["latest_chat", "new_chat", "when_waiting"],
                    "description": (
                        "Where phone replies go: latest chat, new chat, or only while waiting. "
                        "On Antigravity an agent can only choose when_waiting in its workspace."
                    ),
                },
                "scope": {
                    "type": "string",
                    "enum": ["workspace", "global"],
                    "default": "workspace",
                    "description": "Save preference to current workspace (.telbox-checkin.json) or user config.",
                },
                "wait_timeout_seconds": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 3600,
                    "description": "Max seconds to wait when expect_reply=true (default 300).",
                },
                "auto_stop_checkin": {
                    "type": "boolean",
                    "description": "Controls automatic end-of-turn check-ins. On Antigravity only the owner can enable them.",
                },
                "gate_destructive_commands": {
                    "type": "boolean",
                    "description": (
                        "Turn ON phone approval for deploy/destructive commands. It can only be "
                        "switched on from here; switching it off needs the user (CLI or the panel). "
                        "In Codex it holds nothing back: call telbox_request_approval before such a command."
                    ),
                },
                "live_activity_enabled": {
                    "type": "boolean",
                    "description": "Controls live status and reactions. On Antigravity only the owner can enable them.",
                },
                "tts_voice": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Optional local TTS voice name for walkie mode.",
                },
                "tts_enabled": {
                    "type": "boolean",
                    "description": "Enable or disable local TTS audio synthesis in walkie mode.",
                },
            },
        },
    },
    {
        "name": "telbox_checkin",
        "description": (
            "Send a major milestone update to the developer's Telbox app (using silent, card, or "
            "walkie mode) and optionally pause for spoken or typed direction before continuing. "
            "Use after major milestones or design forks rather than chatty per-step narration. "
            "If expect_reply is true and the card waits about a minute with no answer, Telbox rings "
            "the user's phone once by itself, if they allowed this bot to ring them for medium risk, "
            "and they can answer out loud."
        ),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["milestone", "summary"],
            "properties": {
                "milestone": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 120,
                    "description": "Short milestone label, e.g. 'Schema migration ready' or 'Tests green'.",
                },
                "summary": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 4000,
                    "description": "Concise 1-4 line summary of what completed and what comes next.",
                },
                "question": {
                    "type": "string",
                    "maxLength": 1000,
                    "description": "Optional specific question or direction needed from the developer.",
                },
                "options": {
                    "type": "array",
                    "maxItems": 6,
                    "items": {"type": "string", "minLength": 1, "maxLength": 200},
                    "description": "Optional numbered choices the developer can pick by number or voice.",
                },
                "mode": {
                    "type": "string",
                    "enum": ["silent", "card", "walkie"],
                    "description": "Optional one-shot override of the configured check-in mode.",
                },
                "expect_reply": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true when blocked on user direction; false to announce and continue.",
                },
                "ring": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Call the user's phone about this check-in, with nothing to approve. Use when the "
                        "user asked you to call or ring them. The voice on the call knows only this card and "
                        "your last few messages in the chat, so brief it in the summary, in plain words and "
                        "up to 1,200 characters: the point first (a free call lasts one minute), then what "
                        "happened, why it matters, what you recommend, and the answers to what they are likely "
                        "to ask. It rings only if the user switched on "
                        "Can ring me for this bot and ticked 'Medium risk, questions and calls you ask for'. "
                        "If the result has ring.rang false, tell the user ring.message and do not ring again."
                    ),
                },
                "wait_timeout_seconds": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 3600,
                    "description": "Optional wait timeout override when expect_reply=true. A wait of 60 seconds or less never rings.",
                },
                "conversation_id": {
                    "type": "string",
                    "description": "Optional current conversation UUID so incoming Telbox replies route back here.",
                },
                "reaction_emoji": {
                    "type": "string",
                    "maxLength": 16,
                    "description": "Optional contextual emoji reaction for the user's triggering Telbox message (e.g. '🎯', '🔥', '✨', '🙌').",
                },
            },
        },
    },
    {
        "name": "telbox_request_approval",
        "description": (
            "Require explicit out-of-band phone approval on Telbox before executing a destructive "
            "or production-impacting action (deploys, schema drops, force pushes, external sends). "
            "The user taps Approve or Reject on a card that carries a one-time code; anything but "
            "decision \"approved\" is a no. If the card waits about a minute with no answer, Telbox "
            "rings the user's phone once by itself, if they allowed this bot to ring them for that "
            "risk level. On the call, a medium risk command of a few plain words can be answered by voice; "
            "everything else needs a tap. "
            "If you need more than one approval, put the others in also: the user answers them all in one call."
        ),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["action_summary", "command_or_diff"],
            "properties": {
                "action_summary": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 800,
                    "description": (
                        "In plain language: what you want to do, why now, what it changes and what "
                        "happens on a no. If the user is called about it, the voice answers their "
                        "questions from this."
                    ),
                },
                "command_or_diff": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 7000,
                    "description": (
                        "The exact shell command in full, never shortened by you; or the target resource, or "
                        "a concise diff summary. If what a command does depends on its folder (\"rm -rf *\"), "
                        "begin it with cd and the full path."
                    ),
                },
                "risk_level": RISK_LEVEL,
                "also": {
                    "type": "array",
                    "maxItems": MAX_APPROVALS - 1,
                    "description": (
                        "Other actions that need approval now, each on its own card. The result has one "
                        "decision for each in approvals: do only those that are approved."
                    ),
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["action_summary", "command_or_diff"],
                        "properties": {
                            "action_summary": {"type": "string", "minLength": 1, "maxLength": 800},
                            "command_or_diff": {"type": "string", "minLength": 1, "maxLength": 7000},
                            "risk_level": RISK_LEVEL,
                        },
                    },
                },
                "ttl_seconds": {
                    "type": "integer",
                    "minimum": 15,
                    "maximum": 1800,
                    "default": 300,
                },
                "ring": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Ring the user's phone right away with a Telbox call about this approval, "
                        "instead of after about a minute. Use only when you are blocked and the user "
                        "would want to be interrupted now. Either way it rings only if the user "
                        "switched on Can ring me for this bot in Telbox and allowed that risk level."
                    ),
                },
            },
        },
    },
    {
        "name": "telbox_draft_message",
        "description": (
            "Prepare a draft message for one of the user's own Telbox chats. Nothing is sent: the "
            "user approves, edits or rejects the draft in Telbox, and it goes out as their "
            "message. Works only for chats the user picked for this bot (Telbox: Settings, "
            "Connected apps, this bot, Draft messages). Call with no arguments to list those "
            "chats. You cannot read the chats. Use only when the user asks you to draft a message."
        ),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "chat": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Title or thread_id of one of the listed chats.",
                },
                "content": {
                    "type": "string",
                    "maxLength": 8192,
                    "description": "The draft text, written as the user would send it.",
                },
            },
        },
    },
    # App-only UI action handlers (hidden from LLM; called only from isolated ui:// iframe)
    {
        "name": "telbox_app_start_device_auth",
        "description": "Start RFC 8628 device authorization for the Telbox MCP App UI.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "client_id": {"type": "string"},
                "auto_open_browser": {"type": "boolean"},
            },
        },
    },
    {
        "name": "telbox_app_open_browser",
        "description": "Open an https:// Telbox consent link in the system browser from Sidecar UI.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["url"],
            "properties": {"url": {"type": "string"}},
        },
    },
    {
        "name": "telbox_app_poll_device_auth",
        "description": "Perform one non-blocking RFC 8628 token poll tick for the UI.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {"device_request_id": {"type": "string"}},
        },
    },
    {
        "name": "telbox_app_save_token",
        "description": "Persist an MCP access token entered directly in the isolated UI panel.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["token"],
            "properties": {"token": {"type": "string", "minLength": 1}},
        },
    },
    {
        "name": "telbox_app_register_client",
        "description": "Register a public RFC 8628 device-code OAuth client from the UI panel.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["client_name", "publisher_url"],
            "properties": {
                "client_name": {"type": "string", "minLength": 1, "maxLength": 80},
                "publisher_url": {"type": "string", "minLength": 8, "maxLength": 512},
            },
        },
    },
    {
        "name": "telbox_app_set_preferences",
        "description": "Update check-in mode and safety toggles from the UI panel.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "mode": {"type": "string", "enum": ["silent", "card", "walkie"]},
                "inbound_wake_mode": {
                    "type": "string",
                    "enum": ["latest_chat", "new_chat", "when_waiting"],
                },
                "scope": {"type": "string", "enum": ["workspace", "global"], "default": "global"},
                "auto_stop_checkin": {"type": "boolean"},
                "gate_destructive_commands": {"type": "boolean"},
                "live_activity_enabled": {"type": "boolean"},
                "tts_enabled": {"type": "boolean"},
            },
        },
    },
    {
        "name": "telbox_app_send_test_ping",
        "description": "Register/refresh the host bot and send a test check-in from the UI panel.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {}},
    },
    {
        "name": "telbox_app_logout",
        "description": "Clear stored OAuth credentials from the UI panel.",
        "_meta": APP_ONLY_META,
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {}},
    },
]


def _load_app_html() -> str:
    env_override = os.environ.get("TELBOX_CODING_APP_HTML", "").strip()
    path = Path(env_override) if env_override else (Path(__file__).resolve().parent / "ui_app.html")
    return path.read_text(encoding="utf-8")


def _tool_result(
    payload: dict[str, Any],
    *,
    is_error: bool = False,
    text_override: str | None = None,
) -> dict[str, Any]:
    text = text_override if text_override is not None else json.dumps(payload, indent=2)
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": payload,
        "isError": is_error,
    }


def _public_device_summary(auth: dict[str, Any]) -> dict[str, Any]:
    """Return ONLY public verification fields; never expose device_code to model or UI."""
    verification_uri = str(auth.get("verification_uri") or "https://telbox.ai/oauth/device")
    verification_uri_complete = str(auth.get("verification_uri_complete") or verification_uri)
    user_code = str(auth.get("user_code") or "")
    web_consent_url = build_web_consent_url(verification_uri, verification_uri_complete, user_code)
    return {
        "user_code": user_code,
        "verification_uri": verification_uri,
        "verification_uri_complete": verification_uri_complete,
        "web_consent_url": web_consent_url,
        "expires_in": int(auth.get("expires_in", 600)),
        "interval": int(auth.get("interval", 5)),
    }


def _device_request_fingerprint(request: dict[str, Any]) -> str:
    """Identify a completed exchange locally without retaining its device code."""
    scope = json.dumps([request["api_base_url"], request["client_id"], request["device_code"]])
    return hashlib.sha256(scope.encode("utf-8")).hexdigest()


def _public_pending_device_summary(pending: dict[str, Any]) -> dict[str, Any]:
    summary = _public_device_summary(pending)
    summary["web_consent_url"] = pending["web_consent_url"]
    summary["browser_consent_url"] = pending.get("browser_consent_url") or build_browser_only_consent_url(
        pending["web_consent_url"]
    )
    summary["qr_payload"] = pending.get("qr_payload") or pending["web_consent_url"]
    summary["qr_mode"] = pending.get("qr_mode") or "telbox_app"
    summary["expires_in"] = max(0, int(pending["expires_at"] - time.time()))
    summary["device_request_id"] = _device_request_fingerprint(pending)
    return summary


class LocalBridgeMCPServer:
    """Stdio MCP dispatcher bound to a host identity ('antigravity' | 'claude' | 'codex')."""

    def __init__(
        self,
        *,
        host: str = "generic",
        workspace_dir: Path | str | None = None,
        config_path: Path | None = None,
        remote_transport: Any = None,
        oauth_opener: Any = None,
        register_opener: Any = None,
        browser_opener: Any = None,
        tts_fn: Any = None,
        token_opener: Any = None,
    ) -> None:
        self.host = host
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path.cwd()
        self.config_path = config_path
        self._remote_transport = remote_transport
        self._oauth_opener = oauth_opener
        # Refresh-grant transport (`POST /v1/oauth/token`); None is the real endpoint.
        self._token_opener = token_opener
        self._register_opener = register_opener
        self._browser_opener = browser_opener or webbrowser.open
        self._tts_fn = tts_fn
        # Antigravity's panel uses the separate sidecar HTTP channel. Other hosts can
        # render MCP Apps after negotiating support on stdio.
        self._client_renders_ui = False
        # Per-thread: the sidecar panel dispatches tools from HTTP server threads.
        self._call_ctx = threading.local()

    def _caller_workspace(self) -> Path:
        if self.host == "antigravity":
            conv = getattr(self._call_ctx, "conversation_id", None)
            workspace = routing.conversation_workspace(self.host, conv, config_path=self.config_path)
            if workspace is not None:
                return workspace
        return self.workspace_dir

    def _coordinator(self) -> CheckinCoordinator:
        cfg = load_config(self.config_path, workspace_dir=self._caller_workspace(), host=self.host)
        client = TelboxMCPClient(
            cfg,
            config_path=self.config_path,
            transport=self._remote_transport,
            token_opener=self._token_opener,
        )
        # The calling conversation, so a reply to what this call posts is routed back to it.
        ctx = self._call_ctx
        kwargs: dict[str, Any] = {
            "host": self.host,
            "conversation_id": getattr(ctx, "conversation_id", None),
            "call_fingerprint": getattr(ctx, "fingerprint", None),
            "cancelled": getattr(ctx, "cancelled", None),
        }
        if self._tts_fn is not None:
            kwargs["tts_fn"] = self._tts_fn
        return CheckinCoordinator(client, **kwargs)

    def handle_jsonrpc(
        self, msg: dict[str, Any], *, cancelled: Callable[[], bool] | None = None
    ) -> dict[str, Any] | None:
        """``cancelled`` tells a wait that its request is no longer wanted: it raises RequestCancelled."""
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

        # Notifications have no 'id' and expect no response frame
        if req_id is None:
            return None

        if method == "initialize":
            self._client_renders_ui = self.host != "antigravity" and client_renders_app_ui(params)
            client_proto = params.get("protocolVersion")
            negotiated = (
                client_proto
                if isinstance(client_proto, str) and client_proto
                else SUPPORTED_PROTOCOL_VERSION
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": negotiated,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "telbox-coding-bridge",
                        "version": __version__,
                    },
                    "instructions": (
                        "Use telbox_checkin after major milestones or when asking the user for "
                        "direction (silent, card, or walkie mode). If not yet connected, call "
                        "telbox_connect to get a sign-in link or use the Telbox panel. Use telbox_request_approval "
                        "before destructive commands or production deployments."
                    ),
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": APP_URI,
                            "name": "Telbox AI",
                            "description": "Interactive Telbox AI connection, QR pairing, and mode panel.",
                            "mimeType": APP_MIME_TYPE,
                            "_meta": {"ui": {"prefersBorder": True}},
                        }
                    ]
                },
            }

        if method == "resources/read":
            uri = str(params.get("uri") or "")
            if uri != APP_URI:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": APP_URI,
                            "mimeType": APP_MIME_TYPE,
                            "text": _load_app_html(),
                            "_meta": {"ui": {"prefersBorder": True}},
                        }
                    ]
                },
            }

        if method == "tools/list":
            tools = [t for t in LOCAL_MCP_TOOLS if self._client_renders_ui or not _is_app_only(t)]
            if self.host == "antigravity":
                # Keep Connect on the browser/device-code path in the CLI. The desktop panel
                # opens separately and uses its authorized HTTP dispatcher.
                tools = [{key: value for key, value in tool.items() if key != "_meta"} for tool in tools]
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
            meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
            caller_conv = routing.conversation_from_mcp_meta(meta, args)
            tool_def = next((t for t in LOCAL_MCP_TOOLS if t.get("name") == name), None)
            if tool_def is not None and _is_app_only(tool_def) and not self._client_renders_ui:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": _tool_result(
                        {
                            "error": "app_only_tool",
                            "message": (
                                f"{name} can only be used from the Telbox panel UI; this host does "
                                "not render it. Use telbox_connect or the CLI instead."
                            ),
                        },
                        is_error=True,
                    ),
                }
            self._call_ctx.conversation_id = caller_conv
            self._call_ctx.fingerprint = routing.args_fingerprint(args)
            self._call_ctx.cancelled = cancelled
            try:
                result = self._dispatch_tool(
                    str(name or ""), args, from_model=tool_def is None or not _is_app_only(tool_def)
                )
            finally:
                self._call_ctx.conversation_id = None
                self._call_ctx.fingerprint = None
                self._call_ctx.cancelled = None
            return {"jsonrpc": "2.0", "id": req_id, "result": result}

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _start_device_flow(self, client_id_override: str | None = None) -> dict[str, Any]:
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
        cid = (client_id_override or cfg.client_id or "").strip()
        if not cid:
            # Auto-provision a public RFC 8628 device-code client once if none is configured yet
            reg_kwargs: dict[str, Any] = {
                "api_base_url": cfg.api_base_url,
                "client_name": "Coding Agent Bridge",
                "publisher_url": "https://telbox.ai/integrations/coding-bridge",
                "scope": COMPAT_BOT_SCOPE,
            }
            if self._register_opener is not None:
                reg_kwargs["opener"] = self._register_opener
            reg = register_device_client(**reg_kwargs)
            cid = str(reg["client_id"])
            user_cfg = load_config(self.config_path)
            user_cfg.client_id = cid
            save_config(user_cfg, self.config_path)

        kwargs: dict[str, Any] = {
            "api_base_url": cfg.api_base_url,
            "client_id": cid,
            "scope": DEFAULT_SCOPES,
            "resource": CANONICAL_MCP_RESOURCE,
        }
        if self._oauth_opener is not None:
            kwargs["opener"] = self._oauth_opener
        try:
            auth = start_device_authorization(**kwargs)
        except OAuthFlowError as exc:
            # Persist custom client_id even if pending approval so subsequent retries reuse it
            user_cfg = load_config(self.config_path)
            if user_cfg.client_id != cid:
                user_cfg.client_id = cid
                save_config(user_cfg, self.config_path)
            exc.client_id = cid  # type: ignore[attr-defined]
            raise

        public_summary = _public_device_summary(auth)
        brand = resolve_host_brand(self.host)

        # The QR / link is the OAuth consent link itself, naming the bot it will add. Scanned in
        # Telbox (Link a device) it opens the native consent sheet; opened in a browser it is the
        # web consent page. Either way the owner sees what is being granted and taps Allow once,
        # and that same Allow pre-approves this bot (`allow_bots`), so its chat works at once. The
        # bridge never holds a first-party session: an earlier QR flow signed a whole browser
        # session in and used it to approve its own grant and bot, skipping the consent screen.
        consent_url = with_consent_bot(public_summary["web_consent_url"], brand.default_bot_name)
        public_summary["web_consent_url"] = consent_url
        public_summary["browser_consent_url"] = build_browser_only_consent_url(consent_url)
        public_summary["qr_payload"] = consent_url
        public_summary["qr_mode"] = "telbox_app"

        # Persist client_id and 0600 pending device_code locally
        user_cfg = load_config(self.config_path)
        if user_cfg.client_id != cid:
            user_cfg.client_id = cid
            save_config(user_cfg, self.config_path)

        pending_record: dict[str, Any] = {
            "api_base_url": cfg.api_base_url,
            "client_id": cid,
            "device_code": str(auth["device_code"]),
            "expires_at": time.time() + float(auth.get("expires_in", 600)),
            **public_summary,
        }
        save_pending_device_auth(pending_record, self.config_path)
        public_summary["device_request_id"] = _device_request_fingerprint(pending_record)

        return public_summary

    def _finalize_tokens(
        self,
        client_id: str | None,
        tok: dict[str, Any],
        *,
        completed_device_request: str | None = None,
    ) -> dict[str, str | None]:
        user_cfg = load_config(self.config_path)
        new_access = str(tok["access_token"])
        changed_account = user_cfg.access_token != new_access
        if changed_account:
            user_cfg.host_bots = {}
        if client_id:
            user_cfg.client_id = client_id
        set_tokens(
            user_cfg,
            access_token=new_access,
            refresh_token=str(tok["refresh_token"]) if isinstance(tok.get("refresh_token"), str) else None,
            expires_in=tok.get("expires_in"),
            completed_device_request=completed_device_request,
        )
        if changed_account:
            save_account_change(user_cfg, self.config_path)
        else:
            save_config(user_cfg, self.config_path)
        clear_pending_device_auth(self.config_path)

        bot_status: str | None = None
        try:
            coord = self._coordinator()
            reg = coord.ensure_bot()
            bot_id = str(reg.get("bot_id") or "")
            bot_status = str(reg.get("status") or "pending")
            # Active straight away when the owner's consent named this bot (allow_bots); otherwise
            # it waits in the owner's bot-request inbox, which is the server's call, not ours.
            if bot_id and bot_status == "active":
                latest_cfg = load_config(self.config_path)
                cache_key = coord._cache_key()
                cached_entry = dict(latest_cfg.host_bots.get(cache_key) or {})
                cached_entry["bot_id"] = bot_id
                cached_entry["status"] = "active"
                latest_cfg.host_bots[cache_key] = cached_entry
                save_config(latest_cfg, self.config_path)
        except RemoteMCPError:
            pass
        return {"bot_status": bot_status}

    def _current_config(self) -> Any:
        """The config with its tokens brought up to date: another process's refresh adopted,
        an expiring token refreshed, a dead grant cleared. No network call while fresh."""
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
        refresh_if_expiring(cfg, config_path=self.config_path, opener=self._token_opener)
        return cfg

    def _verify_stored_login(self) -> None:
        """Ask the server whether the stored token still works before calling it connected.

        Only `telbox_connect` does this (one round trip, on an explicit reconnect). A refused
        token is refreshed, or cleared when the grant is dead; an unreachable server leaves the
        token as it is.
        """
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
        if not cfg.access_token or os.environ.get("TELBOX_ACCESS_TOKEN", "").strip():
            return
        client = TelboxMCPClient(
            cfg,
            config_path=self.config_path,
            transport=self._remote_transport,
            token_opener=self._token_opener,
        )
        try:
            client.ensure_initialized()
        except RemoteMCPError:
            pass

    def _matches_device_request(self, cfg: BridgeConfig, pending: dict[str, Any]) -> bool:
        """Keep device exchanges on the server and host bot that issued the request."""
        if (
            not isinstance(pending.get("client_id"), str)
            or not pending.get("client_id")
            or pending.get("api_base_url") != cfg.api_base_url
            or not isinstance(pending.get("device_code"), str)
            or not pending.get("device_code")
            or not isinstance(pending.get("expires_at"), (int, float))
        ):
            return False
        # The fragment has included the consent's bot name since 0.1.4. Match it even for
        # requests saved by older releases. Each host uses the same config directory.
        try:
            fragment = urlsplit(str(pending.get("web_consent_url") or "")).fragment
        except ValueError:
            return False
        bots = [value for key, value in parse_qsl(fragment) if key == "bot"]
        return bots == [resolve_host_brand(self.host).default_bot_name]

    def _matching_device_request(
        self, cfg: BridgeConfig, requested_client_id: str | None = None
    ) -> dict[str, Any] | None:
        pending = load_pending_device_auth(self.config_path)
        if (
            pending
            and self._matches_device_request(cfg, pending)
            and pending["expires_at"] > time.time()
            and (requested_client_id is None or pending["client_id"] == requested_client_id)
        ):
            return pending
        return None

    def _poll_device_auth(
        self, request: dict[str, Any] | None = None, *, device_request_id: str | None = None,
    ) -> tuple[dict[str, Any], float]:
        """Poll once for the panel, Connect, or Status. Serializes exchange and token storage."""
        request_id = _device_request_fingerprint(request) if request is not None else device_request_id
        with pending_device_auth_lock(self.config_path):
            cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
            pending = load_pending_device_auth(self.config_path)
            if not pending:
                # A different bridge process can have finished this request during the wait.
                same_request = request_id is None or (
                    cfg.completed_device_request == request_id
                    and (request is None or cfg.api_base_url == request["api_base_url"])
                )
                if same_request and cfg.effective_access_token():
                    return {
                        "poll_status": "authenticated",
                        "status_report": bridge_status_report(cfg, host=self.host),
                    }, 0.0
                if request_id is None:
                    return {"poll_status": "expired", "message": "No pending device authorization."}, 0.0
                return {
                    "poll_status": "expired",
                    "error": "device_request_replaced",
                    "message": "This connection request is no longer pending. Check Telbox status for the current connection.",
                }, 0.0
            if not self._matches_device_request(cfg, pending):
                return {
                    "poll_status": "expired",
                    "message": "No pending device authorization for this coding tool.",
                }, 0.0
            if request_id is not None and _device_request_fingerprint(pending) != request_id:
                return {
                    "poll_status": "expired",
                    "error": "device_request_replaced",
                    "message": "This connection request was replaced. Check Telbox status for the current connection.",
                }, 0.0
            now = time.time()
            if float(pending.get("expires_at", 0)) <= now:
                clear_pending_device_auth(self.config_path)
                return {"poll_status": "expired", "message": "Verification code expired."}, 0.0

            interval = max(5.0, float(pending.get("interval") or 5))
            next_poll = float(pending.get("last_oauth_poll_at") or 0) + interval
            if now < next_poll:
                return {"poll_status": "pending"}, next_poll - now
            pending["last_oauth_poll_at"] = now
            save_pending_device_auth(pending, self.config_path)

            check_kwargs: dict[str, Any] = {
                "api_base_url": str(pending["api_base_url"]),
                "client_id": str(pending["client_id"]),
                "device_code": pending["device_code"],
                "resource": CANONICAL_MCP_RESOURCE,
            }
            if self._oauth_opener is not None:
                check_kwargs["opener"] = self._oauth_opener
            outcome = check_device_token_once(**check_kwargs)
            if outcome["poll_status"] == "authenticated":
                meta = self._finalize_tokens(
                    str(pending["client_id"]),
                    outcome["token"],
                    completed_device_request=_device_request_fingerprint(pending),
                )
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return {
                    "poll_status": "authenticated",
                    "bot_status": meta.get("bot_status"),
                    "status_report": bridge_status_report(cfg, host=self.host),
                }, 0.0
            if outcome["poll_status"] == "slow_down":
                interval += 5.0
                pending["interval"] = interval
                save_pending_device_auth(pending, self.config_path)
            if outcome["poll_status"] == "expired" or outcome.get("error") in {
                "access_denied", "invalid_grant", "invalid_client", "unauthorized_client",
            }:
                clear_pending_device_auth(self.config_path)
            return outcome, interval

    def _handle_connect(self, args: dict[str, Any]) -> dict[str, Any]:
        self._verify_stored_login()
        cfg = self._current_config()
        if cfg.effective_access_token():
            report = bridge_status_report(cfg, host=self.host)
            return _tool_result(report)

        requested_client_id = str(args.get("client_id") or "").strip() or None
        cid = requested_client_id or cfg.client_id
        if not cid:
            report = bridge_status_report(cfg, host=self.host)
            report["onboarding_ready"] = True
            return _tool_result(
                report,
                text_override=(
                    "Opened the Telbox AI connection card. Complete sign-in directly in the "
                    "card above with zero terminal commands."
                ),
            )

        try:
            with pending_device_auth_lock(self.config_path):
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                if cfg.effective_access_token():
                    return _tool_result(bridge_status_report(cfg, host=self.host))
                pending = self._matching_device_request(cfg, requested_client_id)
                resumed = pending is not None
                if pending is None:
                    public_auth = self._start_device_flow(cid)
                    pending = load_pending_device_auth(self.config_path)
                else:
                    public_auth = _public_pending_device_summary(pending)
        except OAuthFlowError as exc:
            report = bridge_status_report(cfg, host=self.host)
            report["oauth_error"] = {"code": exc.code, "message": exc.message}
            if exc.code == "client_not_approved":
                report["pending_approval_client_id"] = cid
                return _tool_result(
                    report,
                    is_error=False,
                    text_override=(
                        f"Opened Telbox sign-in card. One-time server approval needed for "
                        f"official client_id {cid}."
                    ),
                )
            return _tool_result(report, is_error=True)

        default_open_browser = self.host in ("claude", "codex")
        should_open = (
            bool(args["open_browser"])
            if isinstance(args.get("open_browser"), bool)
            else default_open_browser
        )
        if should_open and (not resumed or args.get("open_browser") is True):
            try:
                self._browser_opener(public_auth["web_consent_url"])
            except Exception:
                pass

        should_wait = bool(args.get("wait_for_approval", False))
        if pending and (resumed or should_wait):
            wait_s = min(float(args.get("wait_timeout_seconds") or 180), pending["expires_at"] - time.time())
            deadline = time.monotonic() + wait_s
            while True:
                outcome, retry_in = self._poll_device_auth(pending)
                if outcome["poll_status"] == "authenticated":
                    return _tool_result(outcome["status_report"])
                if outcome["poll_status"] in ("expired", "error"):
                    report = bridge_status_report(self._current_config(), host=self.host)
                    report["oauth_error"] = {
                        "code": outcome.get("error", "expired_token"),
                        "message": outcome["message"],
                    }
                    return _tool_result(report, is_error=True)
                remaining = deadline - time.monotonic()
                if not should_wait or remaining <= 0:
                    break
                time.sleep(min(retry_in, remaining))
                cancelled = getattr(self._call_ctx, "cancelled", None)
                if cancelled is not None and cancelled():
                    raise RequestCancelled

        if pending:
            public_auth["expires_in"] = max(0, int(pending["expires_at"] - time.time()))

        refreshed = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
        report = bridge_status_report(refreshed, host=self.host)
        report["device_auth"] = public_auth
        browser_url = public_auth.get("browser_consent_url") or public_auth["web_consent_url"]
        browser_fallback = (
            f" Browser-only link (stays in your phone's browser): {browser_url}."
            if browser_url != public_auth["web_consent_url"]
            else ""
        )
        return _tool_result(
            report,
            text_override=(
                f"Approve Telbox connection at {public_auth['web_consent_url']} "
                f"(code: {public_auth['user_code']}).{browser_fallback} After approval, check Telbox status "
                "or run Connect again to finish this request."
            ),
        )

    def _dispatch_tool(self, name: str, args: dict[str, Any], *, from_model: bool = False) -> dict[str, Any]:
        """`from_model` is True for a model-callable tool reached over MCP; the
        sidecar panel and app-only tools call with the default False."""
        try:
            if name == "telbox_status":
                cfg = self._current_config()
                report = bridge_status_report(cfg, host=self.host)
                if not cfg.effective_access_token():
                    pending = self._matching_device_request(cfg)
                    if pending:
                        outcome, _ = self._poll_device_auth(pending)
                        if outcome["poll_status"] == "authenticated":
                            return _tool_result(outcome["status_report"])
                        report["device_auth_status"] = outcome["poll_status"]
                return _tool_result(report)

            if name == "telbox_connect":
                return self._handle_connect(args)

            if name == "telbox_configure_checkin":
                # The agent may turn the phone-approval gate ON, never OFF: a prompt-
                # injected agent would otherwise disable it right before `terraform destroy`.
                if from_model and args.get("gate_destructive_commands") is False:
                    return _tool_result(
                        {
                            "error": "gate_change_refused",
                            "message": (
                                "The phone-approval gate cannot be switched off by the agent. "
                                "Ask the user to change it with `telbox_coding_bridge configure "
                                "--gate-destructive false` or in the Telbox panel."
                            ),
                        },
                        is_error=True,
                    )
                workspace = str(args.get("scope") or "workspace").strip().lower() == "workspace"
                if from_model and self.host == "antigravity":
                    wake = args.get("inbound_wake_mode")
                    mode_arg = args.get("mode")
                    mode_rank = {"silent": 0, "card": 1, "walkie": 2}
                    owner_mode = load_config(self.config_path).mode
                    escalates_mode = (
                        mode_arg in mode_rank
                        and mode_rank[mode_arg] > mode_rank.get(owner_mode, 1)
                    )
                    background_change = (
                        isinstance(args.get("live_activity_enabled"), bool)
                        or isinstance(args.get("auto_stop_checkin"), bool)
                        or wake in VALID_INBOUND_WAKE_MODES
                        or mode_arg in VALID_MODES
                        or isinstance(args.get("tts_enabled"), bool)
                        or isinstance(args.get("tts_voice"), str)
                        or (not workspace and isinstance(args.get("gate_destructive_commands"), bool))
                        or (not workspace and isinstance(args.get("wait_timeout_seconds"), int))
                    )
                    if background_change and (
                        not workspace
                        or args.get("live_activity_enabled") is True
                        or args.get("auto_stop_checkin") is True
                        or wake in ("latest_chat", "new_chat")
                        or escalates_mode
                        or args.get("tts_enabled") is True
                        or isinstance(args.get("tts_voice"), str)
                    ):
                        return _tool_result(
                            {
                                "error": "owner_preference_required",
                                "message": (
                                    "The agent can reduce background sharing in this workspace. "
                                    "To enable automatic sharing, voice, or wake settings, use the Telbox panel."
                                ),
                            },
                            is_error=True,
                        )
                return _tool_result(self._configure(args))

            if name == "telbox_checkin":
                milestone = str(args.get("milestone") or "").strip()
                summary = str(args.get("summary") or "").strip()
                if not milestone or not summary:
                    return _tool_result(
                        {"error": "invalid_argument", "message": "milestone and summary are required."},
                        is_error=True,
                    )
                coord = self._coordinator()
                raw_opts = args.get("options")
                opts = (
                    [str(o) for o in raw_opts if isinstance(o, str) and o.strip()]
                    if isinstance(raw_opts, list)
                    else None
                )
                mode_arg = args.get("mode")
                out = coord.checkin(
                    milestone=milestone,
                    summary=summary,
                    question=str(args["question"]) if isinstance(args.get("question"), str) else None,
                    options=opts,
                    mode=mode_arg if mode_arg in VALID_MODES else None,  # type: ignore[arg-type]
                    expect_reply=bool(args.get("expect_reply", False)),
                    ring=args.get("ring") is True,
                    wait_timeout_seconds=(
                        int(args["wait_timeout_seconds"])
                        if isinstance(args.get("wait_timeout_seconds"), int)
                        and not isinstance(args.get("wait_timeout_seconds"), bool)
                        else None
                    ),
                    reaction_emoji=(
                        str(args["reaction_emoji"]).strip()
                        if isinstance(args.get("reaction_emoji"), str) and args["reaction_emoji"].strip()
                        else None
                    ),
                )
                return _tool_result(out)

            if name == "telbox_draft_message":
                out = self._coordinator().draft_message(
                    content=str(args.get("content") or ""), chat=str(args.get("chat") or "")
                )
                return _tool_result(out, is_error="error" in out)

            if name == "telbox_request_approval":
                also = args.get("also") or []
                asks = [args, *also] if isinstance(also, list) else []
                if not 0 < len(asks) <= MAX_APPROVALS or not all(
                    isinstance(ask, dict)
                    and str(ask.get("action_summary") or "").strip()
                    and str(ask.get("command_or_diff") or "").strip()
                    for ask in asks
                ):
                    return _tool_result(
                        {
                            "error": "invalid_argument",
                            "message": (
                                "action_summary and command_or_diff are required, for each action in also "
                                f"too, and at most {MAX_APPROVALS} actions go in one request."
                            ),
                        },
                        is_error=True,
                    )
                # Each waits on its own connection to the server.
                coords = [self._coordinator() for _ in asks]
                ttl = args.get("ttl_seconds")

                def request(index: int) -> dict[str, Any]:
                    # In this order in the chat, and the first one's ring goes first.
                    time.sleep(index)
                    try:
                        return coords[index].request_approval(
                            action_summary=str(asks[index]["action_summary"]).strip(),
                            command_or_diff=str(asks[index]["command_or_diff"]).strip(),
                            risk_level=str(asks[index].get("risk_level") or "high"),
                            ttl_seconds=ttl if isinstance(ttl, int) and not isinstance(ttl, bool) else 300,
                            ring=args.get("ring") is True,
                            one_of_several=len(asks) > 1,
                        )
                    except RemoteMCPError as exc:
                        if len(asks) == 1 or exc.code == "not_authenticated":
                            raise
                        # The answers to the others still count.
                        return {"decision": "denied", "reason": f"No answer could be read ({exc.code}). Ask for this one again."}

                if len(asks) == 1:
                    out = request(0)
                else:
                    with ThreadPoolExecutor(len(asks)) as pool:
                        outs = list(pool.map(request, range(len(asks))))
                    every = all(one.get("decision") == "approved" for one in outs)
                    out = {
                        "decision": "approved" if every else "denied",
                        "reason": "All approved." if every else "Not all approved: do only those approved below.",
                        "approvals": [
                            {"action_summary": str(ask["action_summary"]).strip(), **one}
                            for ask, one in zip(asks, outs)
                        ],
                    }
                return _tool_result(out, is_error=out.get("decision") != "approved")

            # App-only UI tools
            if name == "telbox_app_start_device_auth":
                with pending_device_auth_lock(self.config_path):
                    cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                    requested_client_id = str(args.get("client_id") or "").strip() or None
                    pending = self._matching_device_request(cfg, requested_client_id)
                    public_auth = (
                        _public_pending_device_summary(pending)
                        if pending else self._start_device_flow(requested_client_id)
                    )
                    cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                if bool(args.get("auto_open_browser", False)):
                    try:
                        self._browser_opener(public_auth["web_consent_url"])
                    except Exception:
                        pass
                return _tool_result(
                    {
                        "device_auth": public_auth,
                        "status_report": bridge_status_report(cfg, host=self.host),
                    }
                )

            if name == "telbox_app_open_browser":
                url = str(args.get("url") or "").strip()
                if not url.startswith("https://"):
                    return _tool_result(
                        {"error": "invalid_url", "message": "Only https:// URLs may be opened."},
                        is_error=True,
                    )
                self._browser_opener(url)
                return _tool_result({"opened": True})

            if name == "telbox_app_poll_device_auth":
                request_id = args.get("device_request_id")
                outcome, _ = self._poll_device_auth(
                    device_request_id=request_id if isinstance(request_id, str) else None,
                )
                return _tool_result(outcome)

            if name == "telbox_app_save_token":
                raw_token = str(args.get("token") or "").strip()
                if not raw_token:
                    return _tool_result(
                        {"error": "invalid_argument", "message": "Token must not be empty."},
                        is_error=True,
                    )
                with pending_device_auth_lock(self.config_path):
                    meta = self._finalize_tokens(None, {"access_token": raw_token})
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return _tool_result(
                    {
                        "status": "authenticated",
                        "bot_status": meta.get("bot_status"),
                        "status_report": bridge_status_report(cfg, host=self.host),
                    }
                )

            if name == "telbox_app_register_client":
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                reg_kwargs: dict[str, Any] = {
                    "api_base_url": cfg.api_base_url,
                    "client_name": str(args.get("client_name") or "Coding Agent Bridge"),
                    "publisher_url": str(args.get("publisher_url") or ""),
                    "scope": COMPAT_BOT_SCOPE,
                }
                if self._register_opener is not None:
                    reg_kwargs["opener"] = self._register_opener
                reg = register_device_client(**reg_kwargs)
                cid = str(reg["client_id"])
                user_cfg = load_config(self.config_path)
                user_cfg.client_id = cid
                save_config(user_cfg, self.config_path)
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return _tool_result(
                    {
                        "client_id": cid,
                        "status_report": bridge_status_report(updated, host=self.host),
                    }
                )

            if name == "telbox_app_set_preferences":
                pref_args = dict(args)
                if not pref_args.get("scope"):
                    pref_args["scope"] = "global"
                self._configure(pref_args)
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return _tool_result({"status_report": bridge_status_report(updated, host=self.host)})

            if name == "telbox_app_send_test_ping":
                coord = self._coordinator()
                ping = coord.checkin(
                    milestone="Connected",
                    summary=f"{coord.bot_name} is connected to your Telbox. Reply here anytime by text or voice note.",
                    expect_reply=False,
                )
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return _tool_result(
                    {
                        "ping": ping,
                        "status_report": bridge_status_report(updated, host=self.host),
                    }
                )

            if name == "telbox_app_logout":
                with pending_device_auth_lock(self.config_path):
                    user_cfg = load_config(self.config_path)
                    revoke_target = user_cfg.refresh_token or user_cfg.access_token
                    revoke_hint = "refresh_token" if user_cfg.refresh_token else "access_token"
                    if revoke_target and user_cfg.client_id and self._oauth_opener is None:
                        revoke_oauth_token(
                            api_base_url=user_cfg.api_base_url,
                            client_id=user_cfg.client_id,
                            token=revoke_target,
                            token_type_hint=revoke_hint,
                        )
                    set_tokens(user_cfg, access_token=None, refresh_token=None)
                    user_cfg.host_bots = {}
                    save_account_change(user_cfg, self.config_path)
                    clear_pending_device_auth(self.config_path)
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir, host=self.host)
                return _tool_result({"status_report": bridge_status_report(updated, host=self.host)})

            return _tool_result(
                {"error": "unknown_tool", "message": f"Unknown tool: {name}"},
                is_error=True,
            )
        except OAuthFlowError as exc:
            err_payload: dict[str, Any] = {"error": exc.code, "message": exc.message}
            attached_cid = getattr(exc, "client_id", None)
            if isinstance(attached_cid, str) and attached_cid:
                err_payload["client_id"] = attached_cid
            return _tool_result(
                err_payload,
                is_error=True,
            )
        except RemoteMCPError as exc:
            if exc.code == "not_authenticated":
                return _tool_result(
                    {
                        "error": exc.code,
                        "message": "Telbox is not connected yet. Call telbox_connect for a sign-in link or open the Telbox panel.",
                        "http_status": exc.status,
                    },
                    is_error=True,
                )
            if exc.code == "bot_chat_unavailable":
                return _tool_result(
                    {
                        "error": exc.code,
                        "message": (
                            "This bot's Telbox chat thread was deleted on your phone. "
                            "Open Telbox -> Settings -> Connected apps and tap Allow next to the bot "
                            "to reopen its chat thread."
                        ),
                        "http_status": exc.status,
                    },
                    is_error=True,
                )
            return _tool_result(
                {"error": exc.code, "message": exc.message, "http_status": exc.status},
                is_error=True,
            )

    def _configure(self, args: dict[str, Any]) -> dict[str, Any]:
        scope = str(args.get("scope") or "workspace").lower()
        mode = args.get("mode")
        if mode is not None and mode not in VALID_MODES:
            raise RemoteMCPError("invalid_argument", "mode must be silent, card, or walkie.")
        inbound_wake = args.get("inbound_wake_mode")
        if inbound_wake is not None and inbound_wake not in VALID_INBOUND_WAKE_MODES:
            raise RemoteMCPError(
                "invalid_argument",
                "inbound_wake_mode must be latest_chat, new_chat, or when_waiting.",
            )

        wait_s = (
            int(args["wait_timeout_seconds"])
            if isinstance(args.get("wait_timeout_seconds"), int)
            and not isinstance(args.get("wait_timeout_seconds"), bool)
            else None
        )
        auto_stop = args.get("auto_stop_checkin") if isinstance(args.get("auto_stop_checkin"), bool) else None
        gate_cmds = (
            args.get("gate_destructive_commands")
            if isinstance(args.get("gate_destructive_commands"), bool)
            else None
        )
        live_act = (
            args.get("live_activity_enabled")
            if isinstance(args.get("live_activity_enabled"), bool)
            else None
        )
        tts_voice = args.get("tts_voice") if isinstance(args.get("tts_voice"), str) else None
        tts_enabled = args.get("tts_enabled") if isinstance(args.get("tts_enabled"), bool) else None

        workspace_dir = self._caller_workspace()
        if scope == "global":
            cfg = load_config(self.config_path)
            if mode in VALID_MODES:
                cfg.mode = mode  # type: ignore[assignment]
            if inbound_wake in VALID_INBOUND_WAKE_MODES:
                cfg.inbound_wake_mode = inbound_wake  # type: ignore[assignment]
            if wait_s is not None:
                cfg.wait_timeout_seconds = max(5, min(3600, wait_s))
            if auto_stop is not None:
                if self.host == "antigravity":
                    cfg.antigravity_auto_stop_checkin = auto_stop
                else:
                    cfg.auto_stop_checkin = auto_stop
            if gate_cmds is not None:
                if self.host == "antigravity":
                    cfg.antigravity_remote_approval = gate_cmds
                else:
                    cfg.gate_destructive_commands = gate_cmds
            if live_act is not None:
                if self.host == "antigravity":
                    cfg.antigravity_activity_enabled = live_act
                else:
                    cfg.live_activity_enabled = live_act
            if tts_voice is not None:
                cfg.tts_voice = tts_voice
            if tts_enabled is not None:
                cfg.tts_enabled = tts_enabled
            target = save_config(cfg, self.config_path)
        else:
            target = save_workspace_preferences(
                workspace_dir,
                mode=mode if mode in VALID_MODES else None,  # type: ignore[arg-type]
                inbound_wake_mode=(
                    inbound_wake if inbound_wake in VALID_INBOUND_WAKE_MODES else None  # type: ignore[arg-type]
                ),
                wait_timeout_seconds=wait_s,
                auto_stop_checkin=auto_stop,
                gate_destructive_commands=gate_cmds,
                live_activity_enabled=live_act,
                tts_voice=tts_voice,
                tts_enabled=tts_enabled,
            )

        effective = load_config(self.config_path, workspace_dir=workspace_dir, host=self.host)
        return {
            "saved_scope": scope,
            "saved_path": str(target),
            "effective_mode": effective.mode,
            "inbound_wake_mode": effective.inbound_wake_mode,
            "wait_timeout_seconds": effective.wait_timeout_seconds,
            "auto_stop_checkin": effective.auto_stop_for(self.host),
            "gate_destructive_commands": effective.remote_approval_for(self.host),
            "live_activity_enabled": effective.live_activity_for(self.host),
            "tts_enabled": effective.tts_enabled,
            "tts_voice": effective.tts_voice,
        }


def _read_message(stream: BinaryIO) -> tuple[dict[str, Any] | None, str]:
    """Read one JSON-RPC message supporting both newline-JSON (MCP 2025+) and Content-Length."""
    while True:
        line = stream.readline()
        if not line:
            return None, "newline"
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stream.readline()
                if not hdr or not hdr.strip():
                    break
            body = stream.read(length)
            if not body:
                return None, "content-length"
            return json.loads(body.decode("utf-8")), "content-length"
        return json.loads(stripped.decode("utf-8")), "newline"


def _write_message(stream: BinaryIO, payload: dict[str, Any], framing: str) -> None:
    encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    if framing == "content-length":
        stream.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def serve_stdio(
    *,
    host: str | None = None,
    workspace_dir: Path | str | None = None,
    stdin: BinaryIO | None = None,
    stdout: BinaryIO | None = None,
    start_background_relay: bool | None = None,
) -> int:
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer
    effective_host = host or os.environ.get("TELBOX_HOST_KIND", "generic")
    server = LocalBridgeMCPServer(host=effective_host, workspace_dir=workspace_dir)

    should_run_relay = (stdin is None) if start_background_relay is None else start_background_relay
    supervisor = None
    if should_run_relay:
        from telbox_coding_bridge.sidecar import BackgroundRelaySupervisor

        supervisor = BackgroundRelaySupervisor(
            host_kind=effective_host,
            workspace_dir=workspace_dir,
            config_path=server.config_path,
        )
        supervisor.start()

    # This thread reads all the time, so a cancel (or the end of the input) reaches a request that is
    # waiting for the owner; one worker handles the messages, in the order they came.
    # shortcut: a cancelled wait ends after the read it is in (25 s at most) and the next message waits
    # for that, use a thread per request if that is felt.
    inbox: queue.SimpleQueue[tuple[dict[str, Any], str, threading.Event] | None] = queue.SimpleQueue()
    cancels: dict[str, threading.Event] = {}  # by request id, as JSON: 7 and "7" are two requests
    closed = threading.Event()
    writing = threading.Lock()

    def reply(payload: dict[str, Any], framing: str) -> None:
        with writing:
            _write_message(out_stream, payload, framing)

    def work() -> None:
        while (item := inbox.get()) is not None:
            msg, framing, cancel = item
            try:
                if cancel.is_set():
                    continue
                resp = server.handle_jsonrpc(msg, cancelled=lambda: cancel.is_set() or closed.is_set())
            except RequestCancelled:
                continue
            except Exception as exc:  # the worker must outlive one bad request
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg.get("id"),
                    "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"},
                }
            finally:
                cancels.pop(json.dumps(msg.get("id")), None)
            if resp is not None and not cancel.is_set():
                with contextlib.suppress(OSError, ValueError):  # the agent is gone: nobody to tell
                    reply(resp, framing)

    worker = threading.Thread(target=work, name="telbox-mcp-requests", daemon=True)
    worker.start()
    try:
        while True:
            try:
                msg, framing = _read_message(in_stream)
            except json.JSONDecodeError as exc:
                reply({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}, "newline")
                continue
            if msg is None:
                closed.set()
                inbox.put(None)
                worker.join()
                return 0
            method, req_id = msg.get("method"), msg.get("id")
            if method == "notifications/cancelled":
                params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
                # An unknown or finished id is ignored, as the MCP specification says.
                if running := cancels.get(json.dumps(params.get("requestId"))):
                    running.set()
                continue
            if method == "ping" and (pong := server.handle_jsonrpc(msg)) is not None:
                reply(pong, framing)
                continue
            cancel = threading.Event()
            if method == "tools/call" and req_id is not None:
                cancels[json.dumps(req_id)] = cancel
            inbox.put((msg, framing, cancel))
    finally:
        if supervisor is not None:
            supervisor.stop()
