"""Stdio JSON-RPC 2.0 MCP server + MCP App UI (ui://) for Antigravity, Claude Code, and Codex."""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, BinaryIO

from telbox_coding_bridge import __version__, routing
from telbox_coding_bridge.assets import resolve_host_brand
from telbox_coding_bridge.checkin import CheckinCoordinator, bridge_status_report
from telbox_coding_bridge.config import (
    CANONICAL_MCP_RESOURCE,
    COMPAT_BOT_SCOPE,
    DEFAULT_SCOPES,
    VALID_INBOUND_WAKE_MODES,
    VALID_MODES,
    OAuthFlowError,
    build_web_consent_url,
    check_device_token_once,
    clear_pending_device_auth,
    load_config,
    load_pending_device_auth,
    poll_device_token,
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
            "mode (silent, card, or walkie), local TTS readiness, and open the Telbox AI panel."
        ),
        "_meta": PANE_UI_META,
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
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
            "or sign in via browser with Email) when Telbox is not yet authenticated."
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
                        "Where unsolicited phone replies on Telbox go: 'latest_chat' (wake most "
                        "recent active conversation), 'new_chat' (start a new conversation), or "
                        "'when_waiting' (only read replies when awaiting a question/approval)."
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
                    "description": "When true, the Stop hook automatically checks in at the end of turns.",
                },
                "gate_destructive_commands": {
                    "type": "boolean",
                    "description": (
                        "Turn ON phone approval for deploy/destructive commands. It can only be "
                        "switched on from here; switching it off needs the user (CLI or the panel)."
                    ),
                },
                "live_activity_enabled": {
                    "type": "boolean",
                    "description": "When true, sends live receipts, emoji reactions, and ephemeral status updates to Telbox.",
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
            "Use after major milestones or design forks rather than chatty per-step narration."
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
                "wait_timeout_seconds": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 3600,
                    "description": "Optional wait timeout override when expect_reply=true.",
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
            "Mints a 4-character confirmation code; critical actions require the code on voice replies."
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
                    "maxLength": 280,
                    "description": "Plain-language summary of the action requiring approval.",
                },
                "command_or_diff": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2000,
                    "description": "Exact shell command, target resource, or concise diff summary.",
                },
                "risk_level": {
                    "type": "string",
                    "enum": ["medium", "high", "critical"],
                    "default": "high",
                },
                "ttl_seconds": {
                    "type": "integer",
                    "minimum": 15,
                    "maximum": 1800,
                    "default": 300,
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
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {}},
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
        # Antigravity is the panel host (its kind comes from the installed bundle's `--host`, not
        # the model); any other host must declare the MCP Apps UI extension at `initialize`
        # before the app-only tools are listed or callable.
        self._client_renders_ui = host == "antigravity"
        # Per-thread: the sidecar panel dispatches tools from HTTP server threads.
        self._call_ctx = threading.local()

    def _coordinator(self) -> CheckinCoordinator:
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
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
        }
        if self._tts_fn is not None:
            kwargs["tts_fn"] = self._tts_fn
        return CheckinCoordinator(client, **kwargs)

    def handle_jsonrpc(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

        # Notifications have no 'id' and expect no response frame
        if req_id is None:
            return None

        if method == "initialize":
            # Antigravity renders the panel through its own entrypoints; the host kind
            # comes from the installed bundle's `--host`, not from the model.
            self._client_renders_ui = self.host == "antigravity" or client_renders_app_ui(params)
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
                        "telbox_connect to open the Telbox sign-in card. Use telbox_request_approval "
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
            try:
                result = self._dispatch_tool(
                    str(name or ""), args, from_model=tool_def is None or not _is_app_only(tool_def)
                )
            finally:
                self._call_ctx.conversation_id = None
                self._call_ctx.fingerprint = None
            return {"jsonrpc": "2.0", "id": req_id, "result": result}

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _start_device_flow(
        self,
        client_id_override: str | None = None,
        *,
        auto_open_browser: bool = False,
    ) -> dict[str, Any]:
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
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

        if auto_open_browser:
            try:
                self._browser_opener(public_summary["web_consent_url"])
            except Exception:
                pass
        return public_summary

    def _finalize_tokens(
        self,
        client_id: str | None,
        tok: dict[str, Any],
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
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
        refresh_if_expiring(cfg, config_path=self.config_path, opener=self._token_opener)
        return cfg

    def _verify_stored_login(self) -> None:
        """Ask the server whether the stored token still works before calling it connected.

        Only `telbox_connect` does this (one round trip, on an explicit reconnect). A refused
        token is refreshed, or cleared when the grant is dead; an unreachable server leaves the
        token as it is.
        """
        cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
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

    def _handle_connect(self, args: dict[str, Any]) -> dict[str, Any]:
        self._verify_stored_login()
        cfg = self._current_config()
        if cfg.effective_access_token():
            report = bridge_status_report(cfg, host=self.host)
            return _tool_result(report)

        cid = str(args.get("client_id") or cfg.client_id or "").strip()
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
            public_auth = self._start_device_flow(cid)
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
        if should_open:
            try:
                self._browser_opener(public_auth["web_consent_url"])
            except Exception:
                pass

        if bool(args.get("wait_for_approval", False)):
            pending = load_pending_device_auth(self.config_path) or {}
            wait_s = float(args.get("wait_timeout_seconds") or 180)
            poll_kwargs: dict[str, Any] = {
                "api_base_url": cfg.api_base_url,
                "client_id": cid,
                "device_code": str(pending.get("device_code") or ""),
                "interval": float(public_auth.get("interval", 5)),
                "expires_in": min(wait_s, float(public_auth.get("expires_in", 600))),
                "resource": CANONICAL_MCP_RESOURCE,
            }
            if self._oauth_opener is not None:
                poll_kwargs["opener"] = self._oauth_opener
            tok = poll_device_token(**poll_kwargs)
            self._finalize_tokens(cid, tok)
            refreshed = load_config(self.config_path, workspace_dir=self.workspace_dir)
            return _tool_result(bridge_status_report(refreshed, host=self.host))

        refreshed = load_config(self.config_path, workspace_dir=self.workspace_dir)
        report = bridge_status_report(refreshed, host=self.host)
        report["device_auth"] = public_auth
        return _tool_result(
            report,
            text_override=(
                f"Approve Telbox connection at {public_auth['web_consent_url']} "
                f"(code: {public_auth['user_code']})."
            ),
        )

    def _dispatch_tool(self, name: str, args: dict[str, Any], *, from_model: bool = False) -> dict[str, Any]:
        """`from_model` is True for a model-callable tool reached over MCP; the
        sidecar panel and app-only tools call with the default False."""
        try:
            if name == "telbox_status":
                return _tool_result(bridge_status_report(self._current_config(), host=self.host))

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

            if name == "telbox_request_approval":
                action_summary = str(args.get("action_summary") or "").strip()
                command_or_diff = str(args.get("command_or_diff") or "").strip()
                if not action_summary or not command_or_diff:
                    return _tool_result(
                        {
                            "error": "invalid_argument",
                            "message": "action_summary and command_or_diff are required.",
                        },
                        is_error=True,
                    )
                coord = self._coordinator()
                out = coord.request_approval(
                    action_summary=action_summary,
                    command_or_diff=command_or_diff,
                    risk_level=str(args.get("risk_level") or "high"),
                    ttl_seconds=(
                        int(args["ttl_seconds"])
                        if isinstance(args.get("ttl_seconds"), int)
                        and not isinstance(args.get("ttl_seconds"), bool)
                        else 300
                    ),
                )
                return _tool_result(out, is_error=out.get("decision") != "approved")

            # App-only UI tools
            if name == "telbox_app_start_device_auth":
                cid = str(args.get("client_id") or "").strip() or None
                public_auth = self._start_device_flow(
                    cid,
                    auto_open_browser=bool(args.get("auto_open_browser", False)),
                )
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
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
                pending = load_pending_device_auth(self.config_path)
                if not pending or not isinstance(pending.get("device_code"), str):
                    return _tool_result(
                        {"poll_status": "expired", "message": "No pending device authorization."}
                    )
                now = time.time()
                if float(pending.get("expires_at", 0)) <= now:
                    clear_pending_device_auth(self.config_path)
                    return _tool_result(
                        {"poll_status": "expired", "message": "Verification code expired."}
                    )

                api_base = str(pending["api_base_url"])
                client_id = str(pending["client_id"])
                check_kwargs: dict[str, Any] = {
                    "api_base_url": api_base,
                    "client_id": client_id,
                    "device_code": str(pending["device_code"]),
                    "resource": CANONICAL_MCP_RESOURCE,
                }
                if self._oauth_opener is not None:
                    check_kwargs["opener"] = self._oauth_opener

                # RFC 8628: never poll /v1/oauth/token faster than the server's interval.
                interval = max(5.0, float(pending.get("interval") or 5))
                last_oauth_poll = float(pending.get("last_oauth_poll_at") or 0.0)
                if (now - last_oauth_poll) < interval:
                    return _tool_result({"poll_status": "pending"})
                pending["last_oauth_poll_at"] = now
                save_pending_device_auth(pending, self.config_path)

                outcome = check_device_token_once(**check_kwargs)
                if outcome.get("poll_status") == "authenticated":
                    meta = self._finalize_tokens(client_id, outcome["token"])
                    cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
                    return _tool_result(
                        {
                            "poll_status": "authenticated",
                            "bot_status": meta.get("bot_status"),
                            "status_report": bridge_status_report(cfg, host=self.host),
                        }
                    )
                if outcome.get("poll_status") in ("expired", "error"):
                    clear_pending_device_auth(self.config_path)
                return _tool_result(outcome)

            if name == "telbox_app_save_token":
                raw_token = str(args.get("token") or "").strip()
                if not raw_token:
                    return _tool_result(
                        {"error": "invalid_argument", "message": "Token must not be empty."},
                        is_error=True,
                    )
                meta = self._finalize_tokens(None, {"access_token": raw_token})
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
                return _tool_result(
                    {
                        "status": "authenticated",
                        "bot_status": meta.get("bot_status"),
                        "status_report": bridge_status_report(cfg, host=self.host),
                    }
                )

            if name == "telbox_app_register_client":
                cfg = load_config(self.config_path, workspace_dir=self.workspace_dir)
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
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir)
                return _tool_result(
                    {
                        "client_id": cid,
                        "status_report": bridge_status_report(updated, host=self.host),
                    }
                )

            if name == "telbox_app_set_preferences":
                self._configure(args)
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir)
                return _tool_result({"status_report": bridge_status_report(updated, host=self.host)})

            if name == "telbox_app_send_test_ping":
                coord = self._coordinator()
                ping = coord.checkin(
                    milestone="Connected",
                    summary=f"{coord.bot_name} is connected to your Telbox. Reply here anytime by text or voice note.",
                    expect_reply=False,
                )
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir)
                return _tool_result(
                    {
                        "ping": ping,
                        "status_report": bridge_status_report(updated, host=self.host),
                    }
                )

            if name == "telbox_app_logout":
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
                updated = load_config(self.config_path, workspace_dir=self.workspace_dir)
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
                        "message": "Telbox is not connected yet. Call telbox_connect to open the Telbox sign-in card.",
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

        if scope == "global":
            cfg = load_config(self.config_path)
            if mode in VALID_MODES:
                cfg.mode = mode  # type: ignore[assignment]
            if inbound_wake in VALID_INBOUND_WAKE_MODES:
                cfg.inbound_wake_mode = inbound_wake  # type: ignore[assignment]
            if wait_s is not None:
                cfg.wait_timeout_seconds = max(5, min(3600, wait_s))
            if auto_stop is not None:
                cfg.auto_stop_checkin = auto_stop
            if gate_cmds is not None:
                cfg.gate_destructive_commands = gate_cmds
            if live_act is not None:
                cfg.live_activity_enabled = live_act
            if tts_voice is not None:
                cfg.tts_voice = tts_voice
            if tts_enabled is not None:
                cfg.tts_enabled = tts_enabled
            target = save_config(cfg, self.config_path)
        else:
            target = save_workspace_preferences(
                self.workspace_dir,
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

        effective = load_config(self.config_path, workspace_dir=self.workspace_dir)
        return {
            "saved_scope": scope,
            "saved_path": str(target),
            "effective_mode": effective.mode,
            "inbound_wake_mode": effective.inbound_wake_mode,
            "wait_timeout_seconds": effective.wait_timeout_seconds,
            "auto_stop_checkin": effective.auto_stop_checkin,
            "gate_destructive_commands": effective.gate_destructive_commands,
            "live_activity_enabled": effective.live_activity_enabled,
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

    try:
        while True:
            try:
                msg, framing = _read_message(in_stream)
            except json.JSONDecodeError as exc:
                _write_message(
                    out_stream,
                    {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}},
                    "newline",
                )
                continue
            if msg is None:
                return 0
            resp = server.handle_jsonrpc(msg)
            if resp is not None:
                _write_message(out_stream, resp, framing)
    finally:
        if supervisor is not None:
            supervisor.stop()
