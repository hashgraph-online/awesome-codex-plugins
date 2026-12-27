"""Streamable HTTP JSON-RPC 2.0 client to Telbox's remote ``/mcp`` endpoint."""

from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from telbox_coding_bridge import __version__
from telbox_coding_bridge.config import (
    BRIDGE_USER_AGENT,
    BridgeConfig,
    forget_dead_credentials,
    refresh_access_token,
    refresh_if_expiring,
)

MCP_PROTOCOL_VERSION = "2025-06-18"


class RemoteMCPError(RuntimeError):
    """Raised when a remote Telbox MCP request fails."""

    def __init__(self, code: str, message: str, *, status: int = 0) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(f"{code}: {message}")


def _parse_mcp_http_body(raw_bytes: bytes, content_type: str) -> dict[str, Any]:
    text = raw_bytes.decode("utf-8", errors="replace").strip()
    if not text:
        return {}
    if "text/event-stream" in content_type.lower():
        last_json: dict[str, Any] = {}
        data_lines: list[str] = []
        for line in text.splitlines():
            if line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
            elif not line.strip() and data_lines:
                joined = "\n".join(data_lines)
                data_lines = []
                try:
                    parsed = json.loads(joined)
                    if isinstance(parsed, dict):
                        last_json = parsed
                except json.JSONDecodeError:
                    pass
        if data_lines:
            try:
                parsed = json.loads("\n".join(data_lines))
                if isinstance(parsed, dict):
                    last_json = parsed
            except json.JSONDecodeError:
                pass
        return last_json
    parsed = json.loads(text)
    if isinstance(parsed, list) and parsed and isinstance(parsed[-1], dict):
        return parsed[-1]
    return parsed if isinstance(parsed, dict) else {}


class TelboxMCPClient:
    """Session-aware Streamable HTTP client for ``POST /mcp``."""

    def __init__(
        self,
        config: BridgeConfig,
        *,
        config_path: Path | None = None,
        transport: Any = None,
        token_opener: Any = None,
    ) -> None:
        self.config = config
        self.config_path = config_path
        self._transport = transport
        # `POST /v1/oauth/token` transport for refreshes (tests inject a fake endpoint).
        self._token_opener = token_opener
        self._session_id: str | None = None
        self._initialized = False
        self._next_id = 1

    def _not_authenticated(self) -> RemoteMCPError:
        failure = self.config.auth_failure if isinstance(self.config.auth_failure, dict) else None
        if failure:
            message = (
                "Telbox sign-in expired or was revoked "
                f"({failure.get('code') or 'invalid_grant'}). Call telbox_connect to sign in again."
            )
        else:
            message = (
                "Telbox is not connected yet. Run 'python3 -m telbox_coding_bridge login' or set TELBOX_ACCESS_TOKEN."
            )
        return RemoteMCPError("not_authenticated", message, status=401)

    def _ensure_token(self) -> str:
        # One refresh path for every caller (MCP servers, hooks, relays, CLI): follow a refresh
        # another process already made, and refresh under the config lock when inside the window.
        refresh_if_expiring(self.config, config_path=self.config_path, opener=self._token_opener)
        tok = self.config.effective_access_token()
        if not tok:
            raise self._not_authenticated()
        return tok

    def _recover_from_401(self, rejected: str) -> str:
        """The server refused ``rejected``: adopt or mint a replacement, or clear a dead grant.

        Raises ``not_authenticated`` when no usable token is left, so callers stop reporting a
        dead sign-in as connected.
        """
        refresh_access_token(
            self.config,
            config_path=self.config_path,
            opener=self._token_opener,
            rejected_token=rejected,
        )
        tok = self.config.effective_access_token()
        if not tok or tok == rejected:
            raise self._not_authenticated()
        return tok

    def _http_post(
        self,
        payload: dict[str, Any],
        *,
        token: str,
        timeout: float,
    ) -> tuple[int, dict[str, str], dict[str, Any]]:
        if self._transport is not None:
            return self._transport(self.config.mcp_url, payload, token, self._session_id, timeout)

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
            "User-Agent": BRIDGE_USER_AGENT,
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        # Escape `<`, `>`, and `` ` `` as standard RFC 8259 Unicode escapes so Markdown code spans
        # and `<placeholder>` tokens never trip Cloudflare Managed WAF XSS/command-injection rules.
        wire_json = (
            json.dumps(payload)
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("`", "\\u0060")
        )
        req = urllib.request.Request(
            self.config.mcp_url,
            data=wire_json.encode("utf-8"),
            method="POST",
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = _parse_mcp_http_body(resp.read(), resp_headers.get("content-type", ""))
                return resp.status, resp_headers, body
        except urllib.error.HTTPError as err:
            resp_headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
            try:
                raw = err.read()
            except (OSError, http.client.HTTPException):  # cut off half way: the status alone says enough
                raw = b""
            try:
                body = _parse_mcp_http_body(raw, resp_headers.get("content-type", "application/json"))
            except json.JSONDecodeError:
                body = {"error": {"message": raw.decode("utf-8", errors="replace")[:200]}}
            return err.code, resp_headers, body
        # Not only URLError: a read that times out or is cut off half way raises these as they are.
        except (OSError, http.client.HTTPException) as err:
            reason = getattr(err, "reason", None) or err or type(err).__name__
            raise RemoteMCPError("network_error", f"Could not reach Telbox MCP: {reason}") from err

    def _rpc(self, method: str, params: dict[str, Any] | None = None, *, timeout: float = 35.0) -> dict[str, Any]:
        token = self._ensure_token()
        req_id = self._next_id
        self._next_id += 1
        envelope: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            envelope["params"] = params

        status, headers, body = self._http_post(envelope, token=token, timeout=timeout)
        if status == 401 and not os.environ.get("TELBOX_ACCESS_TOKEN", "").strip():
            token = self._recover_from_401(token)
            status, headers, body = self._http_post(envelope, token=token, timeout=timeout)
            if status == 401:
                # A token minted or adopted a moment ago is refused too: the grant itself is
                # gone (client revoked, account signed out). Clear it rather than keep claiming
                # "authenticated" on a token nothing will accept.
                forget_dead_credentials(
                    self.config,
                    config_path=self.config_path,
                    code="token_rejected",
                    message="Telbox refused a freshly refreshed access token.",
                    refresh_token=self.config.refresh_token,
                    access_token=token,
                )
                raise self._not_authenticated()
        if status == 404 and self._session_id is not None and method != "initialize":
            # Expired Streamable HTTP session: re-initialize once
            self._session_id = None
            self._initialized = False
            self.ensure_initialized()
            status, headers, body = self._http_post(envelope, token=token, timeout=timeout)

        sid = headers.get("mcp-session-id")
        if sid:
            self._session_id = sid

        if "error" in body and isinstance(body["error"], dict):
            err = body["error"]
            data = err.get("data") if isinstance(err.get("data"), dict) else {}
            err_code = str(data.get("error_code") or err.get("code") or f"http_{status}")
            raise RemoteMCPError(err_code, str(err.get("message") or "MCP error"), status=status)
        if status >= 400:
            raise RemoteMCPError(f"http_{status}", f"Telbox MCP returned HTTP {status}.", status=status)
        result = body.get("result")
        return result if isinstance(result, dict) else {}

    def ensure_initialized(self) -> None:
        if self._initialized:
            return
        self._rpc(
            "initialize",
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "telbox-coding-bridge", "version": __version__},
            },
            timeout=15.0,
        )
        token = self._ensure_token()
        try:
            self._http_post(
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                token=token,
                timeout=10.0,
            )
        except RemoteMCPError:
            pass
        self._initialized = True

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout: float = 35.0,
    ) -> dict[str, Any]:
        """Call a Telbox MCP tool and unwrap its structured JSON payload."""
        self.ensure_initialized()
        res = self._rpc(
            "tools/call",
            {"name": name, "arguments": arguments or {}},
            timeout=timeout,
        )
        if res.get("isError") is True:
            blocks = res.get("content") if isinstance(res.get("content"), list) else []
            text = blocks[0].get("text", "Tool call failed.") if blocks and isinstance(blocks[0], dict) else "Tool call failed."
            raise RemoteMCPError("tool_error", str(text))
        structured = res.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        blocks = res.get("content") if isinstance(res.get("content"), list) else []
        if blocks and isinstance(blocks[0], dict) and isinstance(blocks[0].get("text"), str):
            try:
                parsed = json.loads(blocks[0]["text"])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return {"text": blocks[0]["text"]}
        return {}
