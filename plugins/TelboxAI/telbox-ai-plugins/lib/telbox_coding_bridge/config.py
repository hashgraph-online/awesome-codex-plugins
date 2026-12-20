"""Configuration, per-workspace check-in policy, and RFC 8628 OAuth Device Flow."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
import copy
import json
import os
import random
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from telbox_coding_bridge import __version__, filelock


def restrict_fd(fd: int) -> None:
    """chmod 0600 an open temp file before secrets are written to it.

    Windows has no ``os.fchmod``; ``tempfile.mkstemp`` already opens the file
    private to the current user there, so skipping it is safe.
    """
    fchmod = getattr(os, "fchmod", None)
    if fchmod is not None:
        fchmod(fd, 0o600)


BRIDGE_USER_AGENT = f"telbox-coding-bridge/{__version__}"

CheckinMode = Literal["silent", "card", "walkie"]
VALID_MODES: tuple[str, ...] = ("silent", "card", "walkie")

InboundWakeMode = Literal["latest_chat", "new_chat", "when_waiting"]
VALID_INBOUND_WAKE_MODES: tuple[str, ...] = ("latest_chat", "new_chat", "when_waiting")

DEFAULT_API_BASE_URL = "https://api.telbox.ai"
CANONICAL_MCP_RESOURCE = "https://api.telbox.ai/mcp"
DEFAULT_SCOPES = "bots:manage bot_messages:write bot_messages:read"
COMPAT_BOT_SCOPE = "messages:write"
OFFICIAL_CODING_BRIDGE_CLIENT_ID = "3529c583-538f-439a-9f92-c78d923ff2f4"
DEFAULT_PUBLIC_CLIENT_ID: str | None = (
    os.environ.get("TELBOX_DEFAULT_CLIENT_ID", "").strip() or OFFICIAL_CODING_BRIDGE_CLIENT_ID
)
WORKSPACE_CONFIG_FILENAME = ".telbox-checkin.json"
PENDING_DEVICE_FILENAME = "pending_device.json"
INBOUND_STATE_FILENAME = "inbound_state.json"
RESERVED_CLIENT_NAME_SUBSTRINGS: tuple[str, ...] = (
    "telbox",
    "official",
    "anthropic",
    "claude",
    "openai",
    "system",
    "admin",
)

# Refresh this long before the access token expires, plus a per-process random 0-120 s, so the
# MCP servers, hooks and relays sharing one config file do not all reach expiry in the same
# second. Correctness does not rest on the jitter (the refresh runs under the config lock and
# adopts a token another process already minted); it only keeps them from queueing on the lock.
REFRESH_MARGIN_SECONDS = 60.0
REFRESH_JITTER_SECONDS = 120.0
_PROCESS_REFRESH_JITTER = random.SystemRandom().uniform(0.0, REFRESH_JITTER_SECONDS)

# OAuth errors from `POST /v1/oauth/token` that mean the stored grant is dead for good (revoked,
# replayed, unknown, or the client itself is gone). A 5xx or a network failure is not one.
DEAD_GRANT_ERRORS: frozenset[str] = frozenset(
    {"invalid_grant", "invalid_token", "invalid_client", "unauthorized_client"}
)


def refresh_margin_seconds() -> float:
    """How long before expiry this process refreshes: 60 s plus its own 0-120 s jitter."""
    return REFRESH_MARGIN_SECONDS + _PROCESS_REFRESH_JITTER


DEFAULT_DESTRUCTIVE_PATTERNS: tuple[str, ...] = (
    r"\bdeploy(-[a-z0-9-]+)?\.sh\b",
    r"\bterraform\s+(apply|destroy)\b",
    r"\bgit\b(?:\s+\S+)*?\s+push\b.*(?:\s--force(?:-with-lease|-if-includes)?\b|\s-f\b)",
    r"\brm\s+(?:-[a-zA-Z]*(?:r[a-zA-Z]*f|f[a-zA-Z]*r)[a-zA-Z]*|(?:-[a-zA-Z]*r[a-zA-Z]*|--recursive)\s+(?:-[a-zA-Z]*f[a-zA-Z]*|--force)|(?:-[a-zA-Z]*f[a-zA-Z]*|--force)\s+(?:-[a-zA-Z]*r[a-zA-Z]*|--recursive))\b",
    r"\bkubectl\s+delete\b",
    r"\bdrop\s+(table|database)\b",
)


class OAuthFlowError(RuntimeError):
    """Raised when OAuth device authorization or token exchange fails."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


@dataclass
class BridgeConfig:
    api_base_url: str = DEFAULT_API_BASE_URL
    mcp_url: str = f"{DEFAULT_API_BASE_URL}/mcp"
    client_id: str | None = None
    access_token: str | None = None
    refresh_token: str | None = None
    token_expires_at: float | None = None
    completed_device_request: str | None = None
    mode: CheckinMode = "card"
    inbound_wake_mode: InboundWakeMode = "latest_chat"
    wait_timeout_seconds: int = 300
    auto_stop_checkin: bool = False
    antigravity_auto_stop_checkin: bool = False
    gate_destructive_commands: bool = False
    antigravity_remote_approval: bool = False
    live_activity_enabled: bool = True
    antigravity_activity_enabled: bool = False
    # Detailed live labels ("Reading auth.rs") instead of coarse ones ("Reading files").
    # Labels travel outside the encrypted message path, so this is an owner opt-in.
    activity_detail: bool = False
    tts_voice: str | None = None
    tts_enabled: bool = True
    host_bots: dict[str, dict[str, str]] = field(default_factory=dict)
    approval_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_DESTRUCTIVE_PATTERNS))
    # Set when the server refused the stored grant (refresh `invalid_grant`, a revoked token) and
    # the bridge cleared it: {"code", "message", "at"}. Status shows it while signed out, so a
    # dead sign-in reads as "reconnect", never as "authenticated".
    auth_failure: dict[str, Any] | None = None
    # field -> (value in the user config file, value a workspace file / env var put on top).
    # `save_config` writes the user value back for any field still holding its overlay, so a
    # repo's `.telbox-checkin.json` or a one-off `TELBOX_*` env var never becomes global.
    _overlays: dict[str, tuple[Any, Any]] = field(default_factory=dict, repr=False, compare=False)
    # What the user config file held when this object was loaded (or last saved). `save_config`
    # writes only the fields that changed since, so a process holding an old copy (an MCP server
    # or relay that loaded the file hours ago) cannot wipe out another process's saved bot or
    # put back a token that was refreshed meanwhile. None (built by hand): a full write.
    _baseline: dict[str, Any] | None = field(default=None, repr=False, compare=False)

    def _overlay(self, name: str, value: Any) -> None:
        original = self._overlays[name][0] if name in self._overlays else getattr(self, name)
        self._overlays[name] = (original, value)
        setattr(self, name, value)

    def remote_approval_for(self, host: str) -> bool:
        if host == "antigravity":
            return self.antigravity_remote_approval
        return self.gate_destructive_commands

    def auto_stop_for(self, host: str) -> bool:
        if host == "antigravity":
            return self.antigravity_auto_stop_checkin
        return self.auto_stop_checkin

    def live_activity_for(self, host: str) -> bool:
        if host == "antigravity":
            return self.antigravity_activity_enabled
        return self.live_activity_enabled

    def effective_access_token(self) -> str | None:
        env_tok = os.environ.get("TELBOX_ACCESS_TOKEN", "").strip()
        if env_tok:
            return env_tok
        return self.access_token

    def is_token_expired(self, skew_seconds: float | None = None) -> bool:
        """True once the token is inside its refresh window (default :func:`refresh_margin_seconds`)."""
        if os.environ.get("TELBOX_ACCESS_TOKEN", "").strip():
            return False
        return _expires_within(self.token_expires_at, skew_seconds)


def _expires_within(expires_at: float | None, skew_seconds: float | None = None) -> bool:
    if expires_at is None:
        return False
    skew = refresh_margin_seconds() if skew_seconds is None else skew_seconds
    return time.time() + skew >= expires_at


def default_config_path() -> Path:
    override = os.environ.get("TELBOX_CODING_CONFIG_PATH", "").strip()
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else (Path.home() / ".config")
    return base / "telbox-coding" / "config.json"


def pending_device_path(config_path: Path | None = None) -> Path:
    cfg_file = config_path or default_config_path()
    return cfg_file.parent / PENDING_DEVICE_FILENAME


_PENDING_DEVICE_THREAD_LOCK = threading.Lock()


@contextlib.contextmanager
def pending_device_auth_lock(config_path: Path | None = None) -> Any:
    """Serialize device requests without holding the config lock during account switches."""
    pending_path = pending_device_path(config_path)
    pending_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = pending_path.with_name(pending_path.name + ".lock")
    with _PENDING_DEVICE_THREAD_LOCK, lock_path.open("a+") as handle:
        with contextlib.suppress(OSError):
            os.chmod(lock_path, 0o600)
        filelock.lock(handle)
        try:
            yield
        finally:
            filelock.unlock(handle)


def save_pending_device_auth(payload: dict[str, Any], config_path: Path | None = None) -> Path:
    """Persist in-flight RFC 8628 device_code at mode 0600 so it never enters LLM context."""
    path = pending_device_path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".device-", suffix=".tmp", dir=str(path.parent))
    try:
        restrict_fd(fd)
        os.write(fd, encoded)
        os.fsync(fd)
        os.close(fd)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def load_pending_device_auth(config_path: Path | None = None) -> dict[str, Any] | None:
    path = pending_device_path(config_path)
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def clear_pending_device_auth(config_path: Path | None = None) -> None:
    path = pending_device_path(config_path)
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def build_web_consent_url(
    verification_uri: str | None,
    verification_uri_complete: str | None,
    user_code: str | None,
) -> str:
    """Build fragment-bearing consent URL matching DeviceConsentView (#user_code=...)."""
    base = (verification_uri or "").strip()
    code = (user_code or "").strip()
    if base and code and base.rstrip("/").endswith("/oauth/device"):
        return f"{base.split('#', 1)[0].split('?', 1)[0]}#user_code={code}"
    return (verification_uri_complete or base or "https://telbox.ai/oauth/device").strip()


def with_consent_bot(consent_url: str, bot_name: str | None) -> str:
    """Name the bot the consent will add (`#user_code=...&bot=Claude%20Code`).

    The Telbox app and web consent screens show it ("Adds a Claude Code chat") and send it as
    `allow_bots` on Allow, so the bot is active the moment the bridge registers it.
    """
    name = (bot_name or "").strip()
    if not name or "#" not in consent_url or not (1 <= len(name) <= 60):
        return consent_url
    base, fragment = consent_url.split("#", 1)
    params = urllib.parse.parse_qsl(fragment, keep_blank_values=True)
    params = [(k, v) for k, v in params if k != "bot"] + [("bot", name)]
    return f"{base}#{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"


def build_browser_only_consent_url(consent_url: str | None) -> str:
    """Return the browser-only consent URL (app.telbox.ai) preserving path, query and fragment.

    Opening telbox.ai/oauth/device on a phone can invoke the native Telbox app via Universal
    Links or App Links. Older iOS builds (<2.0.3) do not handle the native pairing screen, so
    every pairing entry point also exposes the app.telbox.ai browser-only fallback URL.
    """
    raw = (consent_url or "").strip()
    if not raw:
        return "https://app.telbox.ai/oauth/device"
    parts = urllib.parse.urlsplit(raw)
    host = (parts.hostname or "").lower()
    if parts.scheme == "https" and host in ("telbox.ai", "www.telbox.ai"):
        netloc = f"app.telbox.ai:{parts.port}" if parts.port else "app.telbox.ai"
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    return raw


def _coerce_mode(raw: Any, fallback: CheckinMode = "card") -> CheckinMode:
    if isinstance(raw, str) and raw.strip().lower() in VALID_MODES:
        return raw.strip().lower()  # type: ignore[return-value]
    return fallback


def _coerce_inbound_wake_mode(
    raw: Any,
    fallback: InboundWakeMode = "latest_chat",
) -> InboundWakeMode:
    if isinstance(raw, str) and raw.strip().lower() in VALID_INBOUND_WAKE_MODES:
        return raw.strip().lower()  # type: ignore[return-value]
    return fallback


def inbound_state_path(config_path: Path | None = None) -> Path:
    cfg_file = config_path or default_config_path()
    return cfg_file.parent / INBOUND_STATE_FILENAME


def enqueue_inbound_reply(
    *,
    host: str,
    text: str,
    input_kind: str = "text",
    message_id: str | None = None,
    conversation_id: str | None = None,
    config_path: Path | None = None,
) -> None:
    """Hold a phone reply for ``conversation_id`` until that conversation's next hook."""
    from telbox_coding_bridge.routing import enqueue_reply

    enqueue_reply(
        host,
        text=text,
        input_kind=input_kind,
        message_id=message_id,
        conversation_id=conversation_id,
        config_path=config_path,
    )


def drain_queued_inbound_replies(
    *,
    host: str,
    conversation_id: str | None = None,
    config_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Take the held replies for ``conversation_id``; other conversations' stay held."""
    from telbox_coding_bridge.routing import drain_replies

    return drain_replies(host, conversation_id=conversation_id, config_path=config_path)


def load_config(
    config_path: Path | None = None,
    *,
    workspace_dir: Path | str | None = None,
    host: str | None = None,
) -> BridgeConfig:
    """Load user config (mode 0600) and overlay non-secret workspace/env overrides."""
    path = config_path or default_config_path()
    data: dict[str, Any] = {}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {}

    env_api_base = os.environ.get("TELBOX_API_BASE_URL", "").strip()
    env_mcp_url = os.environ.get("TELBOX_MCP_URL", "").strip()
    env_client_id = os.environ.get("TELBOX_OAUTH_CLIENT_ID", "").strip()
    user_api_base = str(data.get("api_base_url") or DEFAULT_API_BASE_URL).rstrip("/")
    user_mcp_url = str(data.get("mcp_url") or f"{user_api_base}/mcp")
    cfg = BridgeConfig(
        api_base_url=user_api_base,
        mcp_url=user_mcp_url,
        client_id=(
            (data.get("client_id") if isinstance(data.get("client_id"), str) and data.get("client_id") else None)
            or DEFAULT_PUBLIC_CLIENT_ID
        ),
        access_token=data.get("access_token") if isinstance(data.get("access_token"), str) else None,
        refresh_token=data.get("refresh_token") if isinstance(data.get("refresh_token"), str) else None,
        token_expires_at=(
            float(data["token_expires_at"])
            if isinstance(data.get("token_expires_at"), (int, float))
            and not isinstance(data.get("token_expires_at"), bool)
            else None
        ),
        completed_device_request=(
            data.get("completed_device_request") if isinstance(data.get("completed_device_request"), str) else None
        ),
        mode=_coerce_mode(data.get("mode"), "card"),
        inbound_wake_mode=_coerce_inbound_wake_mode(data.get("inbound_wake_mode"), "latest_chat"),
        wait_timeout_seconds=max(
            5,
            min(
                3600,
                int(data.get("wait_timeout_seconds", 300))
                if isinstance(data.get("wait_timeout_seconds"), int)
                and not isinstance(data.get("wait_timeout_seconds"), bool)
                else 300,
            ),
        ),
        auto_stop_checkin=bool(data.get("auto_stop_checkin", False)),
        antigravity_auto_stop_checkin=data.get("antigravity_auto_stop_checkin") is True,
        gate_destructive_commands=bool(data.get("gate_destructive_commands", False)),
        antigravity_remote_approval=data.get("antigravity_remote_approval") is True,
        live_activity_enabled=bool(data.get("live_activity_enabled", True)),
        antigravity_activity_enabled=data.get("antigravity_activity_enabled") is True,
        activity_detail=bool(data.get("activity_detail", False)),
        tts_voice=data.get("tts_voice") if isinstance(data.get("tts_voice"), str) else None,
        tts_enabled=bool(data.get("tts_enabled", True)),
        host_bots=data.get("host_bots") if isinstance(data.get("host_bots"), dict) else {},
        approval_patterns=(
            [str(p) for p in data["approval_patterns"] if isinstance(p, str)]
            if isinstance(data.get("approval_patterns"), list)
            else list(DEFAULT_DESTRUCTIVE_PATTERNS)
        ),
        auth_failure=data.get("auth_failure") if isinstance(data.get("auth_failure"), dict) else None,
    )

    if env_api_base:
        cfg._overlay("api_base_url", env_api_base.rstrip("/"))
        if not env_mcp_url and not data.get("mcp_url"):
            cfg._overlay("mcp_url", f"{cfg.api_base_url}/mcp")
    if env_mcp_url:
        cfg._overlay("mcp_url", env_mcp_url)
    if env_client_id:
        cfg._overlay("client_id", env_client_id)

    # A workspace may add approval requirements. On Antigravity it may narrow the
    # owner's sharing and wake settings, but cannot expand them.
    if workspace_dir is not None:
        ws_file = Path(workspace_dir) / WORKSPACE_CONFIG_FILENAME
        if ws_file.is_file():
            try:
                ws_data = json.loads(ws_file.read_text(encoding="utf-8"))
                if isinstance(ws_data, dict):
                    if "mode" in ws_data:
                        mode = _coerce_mode(ws_data["mode"], cfg.mode)
                        if host != "antigravity" or VALID_MODES.index(mode) <= VALID_MODES.index(cfg.mode):
                            cfg._overlay("mode", mode)
                    wake = _coerce_inbound_wake_mode(ws_data.get("inbound_wake_mode"), cfg.inbound_wake_mode)
                    if host != "antigravity" or wake == "when_waiting":
                        cfg._overlay("inbound_wake_mode", wake)
                    if isinstance(ws_data.get("wait_timeout_seconds"), int) and not isinstance(
                        ws_data.get("wait_timeout_seconds"), bool
                    ):
                        cfg._overlay("wait_timeout_seconds", max(5, min(3600, ws_data["wait_timeout_seconds"])))
                    auto_stop = ws_data.get("auto_stop_checkin")
                    if isinstance(auto_stop, bool) and (host != "antigravity" or not auto_stop):
                        field = "antigravity_auto_stop_checkin" if host == "antigravity" else "auto_stop_checkin"
                        cfg._overlay(field, auto_stop)
                    if ws_data.get("gate_destructive_commands") is True:
                        cfg._overlay("gate_destructive_commands", True)
                    live = ws_data.get("live_activity_enabled")
                    if isinstance(live, bool) and (host != "antigravity" or not live):
                        field = "antigravity_activity_enabled" if host == "antigravity" else "live_activity_enabled"
                        cfg._overlay(field, live)
                    if host != "antigravity" and isinstance(ws_data.get("tts_voice"), str):
                        cfg._overlay("tts_voice", ws_data["tts_voice"])
                    tts = ws_data.get("tts_enabled")
                    if isinstance(tts, bool) and (host != "antigravity" or not tts):
                        cfg._overlay("tts_enabled", tts)
                    if isinstance(ws_data.get("approval_patterns"), list):
                        extra = [str(p) for p in ws_data["approval_patterns"] if isinstance(p, str)]
                        cfg._overlay("approval_patterns", list(dict.fromkeys(cfg.approval_patterns + extra)))
            except (OSError, json.JSONDecodeError):
                pass

    env_mode = os.environ.get("TELBOX_CHECKIN_MODE", "").strip()
    if env_mode:
        cfg._overlay("mode", _coerce_mode(env_mode, cfg.mode))
    cfg._baseline = _user_payload(cfg)
    return cfg


_TOKEN_FIELDS = ("access_token", "refresh_token", "token_expires_at", "auth_failure", "completed_device_request")
_SAVE_THREAD_LOCK = threading.RLock()


def _user_payload(cfg: BridgeConfig) -> dict[str, Any]:
    """The user-config file content for ``cfg`` (a deep copy, safe to keep as a baseline)."""

    def _v(name: str) -> Any:
        # A field still holding its workspace/env overlay is written as the user's own value.
        current = getattr(cfg, name)
        overlay = cfg._overlays.get(name)
        if overlay is not None and current == overlay[1]:
            return overlay[0]
        return current

    return copy.deepcopy(
        {
            "api_base_url": _v("api_base_url"),
            "mcp_url": _v("mcp_url"),
            "client_id": _v("client_id"),
            "access_token": cfg.access_token,
            "refresh_token": cfg.refresh_token,
            "token_expires_at": cfg.token_expires_at,
            "completed_device_request": cfg.completed_device_request,
            "auth_failure": cfg.auth_failure,
            "mode": _v("mode"),
            "inbound_wake_mode": _v("inbound_wake_mode"),
            "wait_timeout_seconds": _v("wait_timeout_seconds"),
            "auto_stop_checkin": _v("auto_stop_checkin"),
            "antigravity_auto_stop_checkin": _v("antigravity_auto_stop_checkin"),
            "gate_destructive_commands": _v("gate_destructive_commands"),
            "antigravity_remote_approval": cfg.antigravity_remote_approval,
            "live_activity_enabled": _v("live_activity_enabled"),
            "antigravity_activity_enabled": _v("antigravity_activity_enabled"),
            "activity_detail": _v("activity_detail"),
            "tts_voice": _v("tts_voice"),
            "tts_enabled": _v("tts_enabled"),
            "host_bots": cfg.host_bots,
            "approval_patterns": _v("approval_patterns"),
        }
    )


def _merge_into_disk(ours: dict[str, Any], base: dict[str, Any] | None, disk: dict[str, Any]) -> dict[str, Any]:
    """Three-way merge: keep what is on disk except what THIS copy changed since ``base``.

    Tokens move as one group (a refresh replaces all three). ``host_bots`` merges per host key,
    so one host saving its bot never drops another host's.
    """
    if base is None or not disk:
        return copy.deepcopy(ours)
    out = copy.deepcopy(disk)
    for key, value in ours.items():
        if key in _TOKEN_FIELDS or key == "host_bots":
            continue
        if value != base.get(key) or key not in disk:
            out[key] = copy.deepcopy(value)
    if ours.get("access_token") != base.get("access_token") or "access_token" not in disk:
        for key in _TOKEN_FIELDS:
            out[key] = ours.get(key)
    bots = dict(disk.get("host_bots") or {}) if isinstance(disk.get("host_bots"), dict) else {}
    ours_bots: dict[str, Any] = ours.get("host_bots") or {}
    base_bots: dict[str, Any] = base.get("host_bots") or {}
    for key in set(ours_bots) | set(base_bots):
        if ours_bots.get(key) == base_bots.get(key):
            continue  # untouched here: whatever is on disk stands
        if key in ours_bots:
            bots[key] = copy.deepcopy(ours_bots[key])
        else:
            bots.pop(key, None)
    out["host_bots"] = bots
    return out


def _adopt(cfg: BridgeConfig, merged: dict[str, Any]) -> None:
    """Bring ``cfg`` up to date with what was just written, keeping its overlays on top."""
    for key, value in merged.items():
        if not hasattr(cfg, key):
            continue
        overlay = cfg._overlays.get(key)
        if overlay is not None and getattr(cfg, key) == overlay[1]:
            cfg._overlays[key] = (copy.deepcopy(value), overlay[1])
        else:
            setattr(cfg, key, copy.deepcopy(value))
    cfg._baseline = copy.deepcopy(merged)


_LOCK_DEPTH: dict[str, int] = {}


@contextlib.contextmanager
def config_file_lock(config_path: Path | None = None) -> Any:
    """Hold the cross-process lock on ``config.json`` (the ``config.json.lock`` file).

    Every read-modify-write of the shared file goes through it: :func:`save_config`, and the
    whole of :func:`refresh_access_token` (read the tokens, call ``/token``, write the result),
    so two processes can never spend the same refresh token. Re-entrant within a thread, so
    code already holding it can call :func:`save_config`. ``fcntl.flock`` / ``msvcrt`` via
    :mod:`filelock`, so Windows is covered too.
    """
    path = config_path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    key = str(path)
    with _SAVE_THREAD_LOCK:
        if _LOCK_DEPTH.get(key):
            _LOCK_DEPTH[key] += 1
            try:
                yield
            finally:
                _LOCK_DEPTH[key] -= 1
            return
        lock_file = path.with_name(path.name + ".lock")
        fh = lock_file.open("a+")
        try:
            with contextlib.suppress(OSError):
                os.chmod(lock_file, 0o600)
            locked = True
            try:
                filelock.lock(fh)
            except OSError:
                locked = False  # no lock primitive: still merge, just without the guarantee
            _LOCK_DEPTH[key] = 1
            try:
                yield
            finally:
                _LOCK_DEPTH.pop(key, None)
                if locked:
                    filelock.unlock(fh)
        finally:
            fh.close()


def _read_config_file(path: Path) -> dict[str, Any] | None:
    """The user config file as a dict; None when it is missing or unreadable."""
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return loaded if isinstance(loaded, dict) else None


def save_config(cfg: BridgeConfig, config_path: Path | None = None) -> Path:
    """Atomically persist user config with 0600 permissions (never writes to workspace).

    Several bridge processes share this file (one MCP server per agent session, plus each
    host's reply relay), each holding the copy it loaded. Under a lock, the file is re-read and
    only this copy's own changes are applied, then ``cfg`` adopts the result.
    """
    path = config_path or default_config_path()
    with config_file_lock(path):
        disk = _read_config_file(path) or {}
        merged = _merge_into_disk(_user_payload(cfg), cfg._baseline, disk)
        _write_config_file(path, merged)
        _adopt(cfg, merged)
    return path


def _write_config_file(path: Path, payload: dict[str, Any]) -> None:
    encoded = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=str(path.parent))
    try:
        restrict_fd(fd)
        os.write(fd, encoded)
        os.fsync(fd)
        os.close(fd)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def save_workspace_preferences(
    workspace_dir: Path | str,
    *,
    mode: CheckinMode | None = None,
    inbound_wake_mode: InboundWakeMode | None = None,
    wait_timeout_seconds: int | None = None,
    auto_stop_checkin: bool | None = None,
    gate_destructive_commands: bool | None = None,
    live_activity_enabled: bool | None = None,
    tts_voice: str | None = None,
    tts_enabled: bool | None = None,
) -> Path:
    """Write non-secret check-in policy overrides to ``.telbox-checkin.json``."""
    ws_file = Path(workspace_dir) / WORKSPACE_CONFIG_FILENAME
    current: dict[str, Any] = {}
    if ws_file.is_file():
        try:
            loaded = json.loads(ws_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                current = loaded
        except (OSError, json.JSONDecodeError):
            current = {}
    if mode is not None:
        current["mode"] = _coerce_mode(mode)
    if inbound_wake_mode is not None:
        current["inbound_wake_mode"] = _coerce_inbound_wake_mode(inbound_wake_mode)
    if wait_timeout_seconds is not None:
        current["wait_timeout_seconds"] = max(5, min(3600, int(wait_timeout_seconds)))
    if auto_stop_checkin is not None:
        current["auto_stop_checkin"] = bool(auto_stop_checkin)
    if gate_destructive_commands is not None:
        current["gate_destructive_commands"] = bool(gate_destructive_commands)
    if live_activity_enabled is not None:
        current["live_activity_enabled"] = bool(live_activity_enabled)
    if tts_voice is not None:
        current["tts_voice"] = tts_voice
    if tts_enabled is not None:
        current["tts_enabled"] = bool(tts_enabled)
    # Never allow credentials inside workspace files
    for forbidden in ("access_token", "refresh_token", "client_secret"):
        current.pop(forbidden, None)
    ws_file.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return ws_file


def _post_form(url: str, form: dict[str, str], timeout: float = 15.0) -> tuple[int, dict[str, Any]]:
    body = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": BRIDGE_USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"error": f"http_{err.code}", "error_description": raw[:200]}
        return err.code, parsed


def _extract_oauth_error(data: dict[str, Any], status: int) -> tuple[str, str]:
    detail = data.get("detail") if isinstance(data.get("detail"), str) else ""
    detail_code = detail.split(":", 1)[0].strip() if detail else ""
    code = str(data.get("error") or data.get("code") or detail_code or f"http_{status}")
    msg = str(
        data.get("error_description")
        or data.get("message")
        or detail
        or "OAuth request failed."
    )
    return code, msg


def _post_json(url: str, payload: dict[str, Any], timeout: float = 15.0) -> tuple[int, dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": BRIDGE_USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"error": f"http_{err.code}", "error_description": raw[:200]}
        return err.code, parsed


def register_device_client(
    *,
    api_base_url: str,
    client_name: str,
    publisher_url: str,
    scope: str = COMPAT_BOT_SCOPE,
    opener: Any = _post_json,
) -> dict[str, Any]:
    """Register a public RFC 8628 device-code OAuth client via ``POST /v1/oauth/register``."""
    clean_name = client_name.strip()
    if not clean_name:
        raise OAuthFlowError("invalid_client_metadata", "client_name must not be empty.")
    lowered = clean_name.lower()
    for reserved in RESERVED_CLIENT_NAME_SUBSTRINGS:
        if reserved in lowered:
            raise OAuthFlowError(
                "reserved_client_name",
                f"client_name cannot contain reserved word '{reserved}'; pick a neutral name like 'Coding Agent Bridge'.",
            )
    parsed_url = urllib.parse.urlsplit(publisher_url.strip())
    if parsed_url.scheme != "https" or not parsed_url.netloc or parsed_url.query or parsed_url.fragment:
        raise OAuthFlowError(
            "invalid_redirect_uri",
            "publisher_url must be a public https:// URL without query or fragment.",
        )

    url = f"{api_base_url.rstrip('/')}/v1/oauth/register"
    status, data = opener(
        url,
        {
            "client_name": clean_name,
            "redirect_uris": [publisher_url.strip()],
            "grant_types": ["urn:ietf:params:oauth:grant-type:device_code", "refresh_token"],
            "response_types": [],
            "token_endpoint_auth_method": "none",
            "scope": scope,
        },
    )
    if status != 201 or not isinstance(data.get("client_id"), str):
        code, msg = _extract_oauth_error(data, status)
        raise OAuthFlowError(code, msg)
    return data


def start_device_authorization(
    *,
    api_base_url: str,
    client_id: str,
    scope: str = DEFAULT_SCOPES,
    resource: str = CANONICAL_MCP_RESOURCE,
    opener: Any = _post_form,
) -> dict[str, Any]:
    """RFC 8628 ``POST /v1/oauth/device_authorization`` bound to ``https://api.telbox.ai/mcp``."""
    url = f"{api_base_url.rstrip('/')}/v1/oauth/device_authorization"
    status, data = opener(
        url,
        {
            "client_id": client_id,
            "scope": scope,
            "resource": resource,
        },
    )
    if status != 200 and scope == DEFAULT_SCOPES:
        code, _ = _extract_oauth_error(data, status)
        if code == "invalid_scope":
            # Standard-ceiling clients approved with messages:write satisfy Connected Bots via compat flag
            status, data = opener(
                url,
                {
                    "client_id": client_id,
                    "scope": COMPAT_BOT_SCOPE,
                    "resource": resource,
                },
            )
    if status != 200 or "device_code" not in data:
        code, msg = _extract_oauth_error(data, status)
        raise OAuthFlowError(code, msg)
    return data


def check_device_token_once(
    *,
    api_base_url: str,
    client_id: str,
    device_code: str,
    resource: str = CANONICAL_MCP_RESOURCE,
    opener: Any = _post_form,
) -> dict[str, Any]:
    """Perform a single non-blocking ``POST /v1/oauth/token`` check for UI polling."""
    url = f"{api_base_url.rstrip('/')}/v1/oauth/token"
    status, data = opener(
        url,
        {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "device_code": device_code,
            "client_id": client_id,
            "resource": resource,
        },
    )
    if status == 200 and isinstance(data.get("access_token"), str):
        return {"poll_status": "authenticated", "token": data}
    err, desc = _extract_oauth_error(data, status)
    if err == "authorization_pending":
        return {"poll_status": "pending"}
    if err == "slow_down":
        return {"poll_status": "slow_down"}
    if err in ("expired_token", "expired"):
        return {"poll_status": "expired", "error": err, "message": desc}
    return {"poll_status": "error", "error": err, "message": desc}


def poll_device_token(
    *,
    api_base_url: str,
    client_id: str,
    device_code: str,
    interval: float = 5.0,
    expires_in: float = 600.0,
    resource: str = CANONICAL_MCP_RESOURCE,
    opener: Any = _post_form,
    sleep_fn: Any = time.sleep,
) -> dict[str, Any]:
    """Poll ``POST /v1/oauth/token`` with RFC 8628 ``slow_down`` backoff."""
    url = f"{api_base_url.rstrip('/')}/v1/oauth/token"
    poll_interval = max(1.0, float(interval))
    deadline = time.monotonic() + max(5.0, float(expires_in))
    while time.monotonic() < deadline:
        sleep_fn(poll_interval)
        status, data = opener(
            url,
            {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "device_code": device_code,
                "client_id": client_id,
                "resource": resource,
            },
        )
        if status == 200 and isinstance(data.get("access_token"), str):
            return data
        err, desc = _extract_oauth_error(data, status)
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            poll_interval += 5.0
            continue
        raise OAuthFlowError(err or f"http_{status}", desc)
    raise OAuthFlowError("expired_token", "Device authorization window expired before owner approval.")


def _token_group(src: dict[str, Any]) -> dict[str, Any]:
    exp = src.get("token_expires_at")
    return {
        "access_token": src.get("access_token") if isinstance(src.get("access_token"), str) else None,
        "refresh_token": src.get("refresh_token") if isinstance(src.get("refresh_token"), str) else None,
        "token_expires_at": (
            float(exp) if isinstance(exp, (int, float)) and not isinstance(exp, bool) else None
        ),
        "auth_failure": src.get("auth_failure") if isinstance(src.get("auth_failure"), dict) else None,
        "completed_device_request": (
            src.get("completed_device_request") if isinstance(src.get("completed_device_request"), str) else None
        ),
    }


def _adopt_tokens(cfg: BridgeConfig, group: dict[str, Any]) -> None:
    """Take another process's tokens as our own, baseline included, so a later save keeps them."""
    for key in _TOKEN_FIELDS:
        setattr(cfg, key, copy.deepcopy(group.get(key)))
        if cfg._baseline is not None:
            cfg._baseline[key] = copy.deepcopy(group.get(key))


def set_tokens(
    cfg: BridgeConfig,
    *,
    access_token: str | None,
    refresh_token: str | None,
    expires_in: Any = None,
    completed_device_request: str | None = None,
) -> None:
    """Put a freshly issued token set on ``cfg`` (a sign-in or a refresh); clears any failure."""
    cfg.access_token = access_token
    cfg.refresh_token = refresh_token
    cfg.completed_device_request = completed_device_request
    cfg.token_expires_at = (
        time.time() + float(expires_in)
        if isinstance(expires_in, (int, float)) and not isinstance(expires_in, bool)
        else None
    )
    cfg.auth_failure = None


def _env_token_active() -> bool:
    return bool(os.environ.get("TELBOX_ACCESS_TOKEN", "").strip())


def sync_tokens_from_disk(cfg: BridgeConfig, config_path: Path | None = None) -> bool:
    """Adopt tokens another process wrote since ``cfg`` was loaded. One small file read.

    A long-lived MCP server or relay otherwise keeps sending the token it loaded hours ago,
    which the server revoked the moment another process refreshed. Only a copy loaded from the
    file (it has a baseline) follows it, and only while it has no unsaved token change of its own.
    """
    if cfg._baseline is None:
        return False
    disk = _read_config_file(config_path or default_config_path())
    if disk is None:
        return False
    base = _token_group(cfg._baseline)
    ours = {key: getattr(cfg, key) for key in _TOKEN_FIELDS}
    on_disk = _token_group(disk)
    if on_disk == base or ours != base:
        return False
    _adopt_tokens(cfg, on_disk)
    return True


def forget_dead_credentials(
    cfg: BridgeConfig,
    *,
    config_path: Path | None = None,
    code: str,
    message: str,
    refresh_token: str | None = None,
    access_token: str | None = None,
) -> bool:
    """Clear a grant the server refused, so status reads signed-out and connect starts over.

    Under the config lock, and only while the file still holds that dead credential: if another
    process signed in again meanwhile, its new tokens are adopted instead of wiped. Returns True
    when the dead tokens were cleared.
    """
    path = config_path or default_config_path()
    with config_file_lock(path):
        disk = _read_config_file(path) if cfg._baseline is not None else None
        if disk is not None:
            on_disk = _token_group(disk)
            if refresh_token is not None:
                still_dead = on_disk["refresh_token"] == refresh_token
            else:
                still_dead = access_token is not None and on_disk["access_token"] == access_token
            if not still_dead:
                _adopt_tokens(cfg, on_disk)
                return False
        cfg.access_token = None
        cfg.refresh_token = None
        cfg.token_expires_at = None
        cfg.completed_device_request = None
        cfg.auth_failure = {"code": code, "message": message[:200], "at": time.time()}
        save_config(cfg, path)
    return True


def refresh_access_token(
    cfg: BridgeConfig,
    *,
    config_path: Path | None = None,
    opener: Any = None,
    rejected_token: str | None = None,
) -> bool:
    """Make ``cfg`` hold a usable access token, refreshing at most once across all processes.

    The whole exchange runs under :func:`config_file_lock`. Inside it the file is re-read: when
    another process already replaced the token we hold (``rejected_token`` when the server just
    refused it, else ``cfg.access_token``) with one that is still fresh, that token is adopted and
    ``/token`` is not called. Otherwise the refresh token ON DISK (the newest) is exchanged and the
    result written before the lock is released. Spending one refresh token twice makes the server
    revoke the whole token family, which is what signed every host out on 2026-11-30.

    A refusal that means the grant is dead (``invalid_grant`` and friends, or a 401) clears the
    stored tokens via :func:`forget_dead_credentials`. A network error or 5xx keeps them.
    Returns True when ``cfg`` now holds a token that is not the stale one.
    """
    if _env_token_active():
        return False  # TELBOX_ACCESS_TOKEN wins over the file and cannot be refreshed here
    post = opener or _post_form
    path = config_path or default_config_path()
    stale = rejected_token if rejected_token is not None else cfg.access_token
    with config_file_lock(path):
        disk = _read_config_file(path) if cfg._baseline is not None else None
        if disk is not None:
            on_disk = _token_group(disk)
            fresh_elsewhere = (
                on_disk["access_token"] is not None
                and on_disk["access_token"] != stale
                and not _expires_within(on_disk["token_expires_at"])
            )
            _adopt_tokens(cfg, on_disk)  # the newest tokens are the ones on disk
            if fresh_elsewhere:
                return True  # another process refreshed: use its token, spend nothing
            if not on_disk["access_token"] and not on_disk["refresh_token"]:
                return False  # signed out (or cleared as dead) elsewhere
        refresh_token = cfg.refresh_token
        if not refresh_token or not cfg.client_id:
            if rejected_token is not None and cfg.access_token == rejected_token:
                # A static token (login --token) the server refuses has nothing to refresh with.
                forget_dead_credentials(
                    cfg,
                    config_path=path,
                    code="token_rejected",
                    message="Telbox refused the saved access token.",
                    access_token=rejected_token,
                )
            return False
        url = f"{cfg.api_base_url.rstrip('/')}/v1/oauth/token"
        try:
            status, data = post(
                url,
                {
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": cfg.client_id,
                    "resource": CANONICAL_MCP_RESOURCE,
                },
            )
        except (OSError, ValueError):
            return False  # offline or a garbled reply: transient, keep the tokens
        if not isinstance(data, dict):
            data = {}
        if status == 200 and isinstance(data.get("access_token"), str):
            set_tokens(
                cfg,
                access_token=data["access_token"],
                refresh_token=(
                    data["refresh_token"] if isinstance(data.get("refresh_token"), str) else refresh_token
                ),
                expires_in=data.get("expires_in"),
                completed_device_request=cfg.completed_device_request,
            )
            save_config(cfg, path)
            return True
        code, msg = _extract_oauth_error(data, status)
        if code in DEAD_GRANT_ERRORS or status == 401:
            forget_dead_credentials(
                cfg,
                config_path=path,
                code=code,
                message=msg,
                refresh_token=refresh_token,
            )
        return False


def refresh_if_expiring(
    cfg: BridgeConfig,
    *,
    config_path: Path | None = None,
    opener: Any = None,
) -> None:
    """Follow another process's refresh, then refresh if the token is inside its refresh window.

    No network call while the token is fresh. Every remote call and every status report go
    through here, so there is one refresh path for the MCP servers, hooks and relays.
    """
    sync_tokens_from_disk(cfg, config_path)
    if cfg.access_token and cfg.is_token_expired():
        refresh_access_token(cfg, config_path=config_path, opener=opener)


def revoke_oauth_token(
    *,
    api_base_url: str,
    client_id: str,
    token: str,
    token_type_hint: str = "refresh_token",
    opener: Any = _post_form,
) -> bool:
    """Best-effort RFC 7009 ``POST /v1/oauth/revoke`` on local sign-out."""
    clean_tok = token.strip()
    clean_cid = client_id.strip()
    if not clean_tok or not clean_cid:
        return False
    url = f"{api_base_url.rstrip('/')}/v1/oauth/revoke"
    try:
        status, _ = opener(
            url,
            {
                "token": clean_tok,
                "token_type_hint": token_type_hint,
                "client_id": clean_cid,
            },
        )
        return 200 <= status < 300
    except Exception:
        return False


def save_account_change(cfg: BridgeConfig, config_path: Path | None = None) -> Path:
    """Publish changed credentials after removing the previous Codex account's routing."""
    path = config_path or default_config_path()
    clear_account_runtime_state(path, persist_credentials=lambda: save_config(cfg, path))
    return path


def clear_account_runtime_state(
    config_path: Path | None = None, *, persist_credentials: Callable[[], None] | None = None,
) -> None:
    """Purge per-account routing, cursors, held replies and activity on sign-out/switch.

    Routing state names conversations and message ids of the previous account; a held
    reply belongs to it too. None of it may carry over to the next account.
    """
    import shutil

    from telbox_coding_bridge.routing import clear_account_routing

    base_dir = (config_path or default_config_path()).parent
    if not base_dir.is_dir():
        if persist_credentials is None:
            return
        base_dir.mkdir(parents=True, exist_ok=True)
    legacy = {INBOUND_STATE_FILENAME, "target_conversation.json", "active_wait_lease.json"}
    prefixes = ("live_activity", "inbound_queue")
    try:
        for entry in base_dir.iterdir():
            name = entry.name
            try:
                if entry.is_dir() and name.startswith("mailbox."):
                    shutil.rmtree(entry, ignore_errors=True)
                elif entry.is_file() and not name.endswith(".lock") and (name in legacy or name.startswith(prefixes)):
                    entry.unlink()
            except OSError:
                pass
    except OSError:
        pass
    clear_account_routing(config_path, persist_credentials=persist_credentials)
