"""Command-line entrypoint for Telbox Coding Bridge (login, config, MCP, hooks, install)."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from telbox_coding_bridge import routing
from telbox_coding_bridge.checkin import CheckinCoordinator, bridge_status_report
from telbox_coding_bridge.config import (
    CANONICAL_MCP_RESOURCE,
    COMPAT_BOT_SCOPE,
    DEFAULT_SCOPES,
    VALID_MODES,
    BridgeConfig,
    OAuthFlowError,
    build_browser_only_consent_url,
    build_web_consent_url,
    clear_pending_device_auth,
    load_config,
    pending_device_auth_lock,
    poll_device_token,
    refresh_if_expiring,
    register_device_client,
    save_account_change,
    save_config,
    save_workspace_preferences,
    set_tokens,
    start_device_authorization,
)
from telbox_coding_bridge.hooks import handle_hook_event
from telbox_coding_bridge.rewake import REWAKE_HOOK_TIMEOUT_SECONDS
from telbox_coding_bridge.mcp_client import RemoteMCPError, TelboxMCPClient
from telbox_coding_bridge.mcp_stdio import serve_stdio
from telbox_coding_bridge.sidecar import serve_sidecar


def _package_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _cmd_register_client(args: argparse.Namespace) -> int:
    cfg = load_config()
    if args.api_url:
        cfg.api_base_url = args.api_url.rstrip("/")
        cfg.mcp_url = f"{cfg.api_base_url}/mcp"
    try:
        reg = register_device_client(
            api_base_url=cfg.api_base_url,
            client_name=args.name,
            publisher_url=args.publisher_url,
            scope=args.scope,
        )
    except OAuthFlowError as exc:
        print(f"Client registration failed ({exc.code}): {exc.message}", file=sys.stderr)
        return 1

    client_id = str(reg["client_id"])
    cfg.client_id = client_id
    saved = save_config(cfg)
    print(
        json.dumps(
            {
                "status": "pending_approval",
                "client_id": client_id,
                "client_name": reg.get("client_name", args.name),
                "scope": reg.get("scope", args.scope),
                "config_path": str(saved),
                "next_step": (
                    "Approve this client via scripts/admin/oauth_clients.py (or developers@telbox.ai), "
                    "then run 'python3 -m telbox_coding_bridge login'."
                ),
            },
            indent=2,
        )
    )
    return 0


def _cmd_login(args: argparse.Namespace) -> int:
    cfg = load_config()
    previous_access = cfg.access_token
    if args.api_url:
        cfg.api_base_url = args.api_url.rstrip("/")
        cfg.mcp_url = f"{cfg.api_base_url}/mcp"

    if args.token:
        set_tokens(cfg, access_token=args.token.strip(), refresh_token=None)
        saved = _save_cli_login(cfg, previous_access)
        print(json.dumps({"status": "authenticated", "method": "token", "config_path": str(saved)}, indent=2))
        return 0

    client_id = (args.client_id or cfg.client_id or "").strip()
    if not client_id:
        print(
            "Error: pass --client-id <approved-oauth-client-id> (or --token <mcp-oauth-token>).",
            file=sys.stderr,
        )
        return 2

    try:
        auth = start_device_authorization(
            api_base_url=cfg.api_base_url,
            client_id=client_id,
            scope=args.scope,
            resource=CANONICAL_MCP_RESOURCE,
        )
    except OAuthFlowError as exc:
        print(f"Device authorization failed ({exc.code}): {exc.message}", file=sys.stderr)
        return 1

    verify_url = build_web_consent_url(
        auth.get("verification_uri"),
        auth.get("verification_uri_complete"),
        auth.get("user_code"),
    )
    browser_url = build_browser_only_consent_url(verify_url)
    user_code = auth.get("user_code")
    print(f"Open in Telbox app or browser: {verify_url}", file=sys.stderr)
    if browser_url != verify_url:
        print(f"Browser-only fallback:         {browser_url}", file=sys.stderr)
    print(f"Confirm user code:             {user_code}", file=sys.stderr)
    if args.no_wait:
        out = dict(auth)
        out["web_consent_url"] = verify_url
        out["browser_consent_url"] = browser_url
        print(json.dumps(out, indent=2))
        return 0

    try:
        tok = poll_device_token(
            api_base_url=cfg.api_base_url,
            client_id=client_id,
            device_code=str(auth["device_code"]),
            interval=float(auth.get("interval", 5)),
            expires_in=float(auth.get("expires_in", 600)),
            resource=CANONICAL_MCP_RESOURCE,
        )
    except OAuthFlowError as exc:
        print(f"Token polling failed ({exc.code}): {exc.message}", file=sys.stderr)
        return 1

    cfg.client_id = client_id
    set_tokens(
        cfg,
        access_token=str(tok["access_token"]),
        refresh_token=tok["refresh_token"] if isinstance(tok.get("refresh_token"), str) else None,
        expires_in=tok.get("expires_in"),
    )
    saved = _save_cli_login(cfg, previous_access)
    print(json.dumps({"status": "authenticated", "method": "device_code", "config_path": str(saved)}, indent=2))
    return 0


def _save_cli_login(cfg: BridgeConfig, previous_access: str | None) -> Path:
    changed_account = cfg.access_token != previous_access
    if changed_account:
        cfg.host_bots = {}
    with pending_device_auth_lock():
        saved = save_account_change(cfg) if changed_account else save_config(cfg)
        clear_pending_device_auth()
        return saved


def _cmd_logout(_args: argparse.Namespace) -> int:
    with pending_device_auth_lock():
        cfg = load_config()
        set_tokens(cfg, access_token=None, refresh_token=None)
        cfg.host_bots = {}
        saved = save_account_change(cfg)
        clear_pending_device_auth()
    print(json.dumps({"status": "logged_out", "config_path": str(saved)}, indent=2))
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    cfg = load_config(workspace_dir=Path.cwd(), host=args.host)
    refresh_if_expiring(cfg)
    print(json.dumps(bridge_status_report(cfg, host=args.host), indent=2))
    return 0


def _cmd_recover_codex(args: argparse.Namespace) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Open a local terminal to recover saved replies.", file=sys.stderr)
        return 2
    if args.conversation_id and not routing.clean_id(args.conversation_id):
        print("Enter a valid Codex chat ID.", file=sys.stderr)
        return 2
    if args.discard:
        if not routing.discard_saved_codex_reply(args.discard):
            print("No saved reply matches that message ID.", file=sys.stderr)
            return 1
        print("Removed the local recovery copy.")
        return 0
    saved = routing.saved_codex_replies()
    if args.list:
        rows = [{"chat": row.get("conv"), "handoff": row["handoff"]} for row in saved]
    else:
        target = None if args.unaddressed else routing.clean_id(args.conversation_id)
        rows = [
            {"message_id": row.get("message_id"), "handoff": row["handoff"], "reply": row.get("text")}
            for row in saved if row.get("conv") == target
        ]
    print(json.dumps(rows, indent=2))
    return 0


def _cmd_configure(args: argparse.Namespace) -> int:
    if getattr(args, "activity_detail", None) is not None:
        # A privacy choice of the owner, so always account-wide, never per workspace.
        owner_cfg = load_config()
        owner_cfg.activity_detail = args.activity_detail
        save_config(owner_cfg)
    if args.scope == "global":
        cfg = load_config()
        if args.mode:
            cfg.mode = args.mode
        if args.wait_timeout is not None:
            cfg.wait_timeout_seconds = max(5, min(3600, args.wait_timeout))
        if args.auto_stop is not None:
            if args.host == "antigravity":
                cfg.antigravity_auto_stop_checkin = args.auto_stop
            else:
                cfg.auto_stop_checkin = args.auto_stop
        if args.gate_destructive is not None:
            if args.host == "antigravity":
                cfg.antigravity_remote_approval = args.gate_destructive
            else:
                cfg.gate_destructive_commands = args.gate_destructive
        if args.tts_voice is not None:
            cfg.tts_voice = args.tts_voice
        if args.tts_enabled is not None:
            cfg.tts_enabled = args.tts_enabled
        path = save_config(cfg)
    else:
        path = save_workspace_preferences(
            Path.cwd(),
            mode=args.mode,
            wait_timeout_seconds=args.wait_timeout,
            auto_stop_checkin=args.auto_stop,
            gate_destructive_commands=args.gate_destructive,
            tts_voice=args.tts_voice,
            tts_enabled=args.tts_enabled,
        )
    effective = load_config(workspace_dir=Path.cwd(), host=args.host)
    print(
        json.dumps(
            {
                "saved_path": str(path),
                "mode": effective.mode,
                "wait_timeout_seconds": effective.wait_timeout_seconds,
                "auto_stop_checkin": effective.auto_stop_for(args.host),
                "gate_destructive_commands": effective.remote_approval_for(args.host),
                "tts_enabled": effective.tts_enabled,
                "tts_voice": effective.tts_voice,
            },
            indent=2,
        )
    )
    return 0


def _cmd_checkin(args: argparse.Namespace) -> int:
    cfg = load_config(workspace_dir=Path.cwd(), host=args.host)
    client = TelboxMCPClient(cfg)
    coord = CheckinCoordinator(client, host=args.host)
    try:
        out = coord.checkin(
            milestone=args.milestone,
            summary=args.summary,
            question=args.question,
            options=args.option,
            mode=args.mode,
            expect_reply=args.wait,
            wait_timeout_seconds=args.timeout,
        )
    except RemoteMCPError as exc:
        print(json.dumps({"error": exc.code, "message": exc.message}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2))
    return 0


def _cmd_approve(args: argparse.Namespace) -> int:
    cfg = load_config(workspace_dir=Path.cwd(), host=args.host)
    client = TelboxMCPClient(cfg)
    coord = CheckinCoordinator(client, host=args.host)
    try:
        out = coord.request_approval(
            action_summary=args.summary,
            command_or_diff=args.command,
            risk_level=args.risk,
            ttl_seconds=args.ttl,
        )
    except RemoteMCPError as exc:
        print(json.dumps({"error": exc.code, "message": exc.message}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2))
    return 0 if out.get("decision") == "approved" else 2


def _cmd_hook(args: argparse.Namespace) -> int:
    raw = ""
    if args.payload_json:
        raw = args.payload_json
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    payload: dict[str, Any] = {}
    if raw.strip():
        try:
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                payload = loaded
        except json.JSONDecodeError:
            payload = {}
    if getattr(args, "rewake", False):
        # Background (asyncRewake) Stop hook: exit 2 wakes the idle session with a held reply.
        from telbox_coding_bridge.rewake import run_rewake_hook

        return run_rewake_hook(payload)
    resp = handle_hook_event(payload, explicit_host=args.host)
    sys.stdout.write(json.dumps(resp) + "\n")
    sys.stdout.flush()
    return 0


def vendor_bridge_package(plugin_dir: Path, pkg_root: Path | None = None) -> Path:
    """Copy ``telbox_coding_bridge`` into ``<plugin_dir>/lib/telbox_coding_bridge`` for Marketplace portability."""
    root = pkg_root or _package_root()
    src_pkg = root / "telbox_coding_bridge"
    dest_pkg = plugin_dir / "lib" / "telbox_coding_bridge"
    dest_pkg.parent.mkdir(parents=True, exist_ok=True)
    if dest_pkg.exists():
        shutil.rmtree(dest_pkg)
    shutil.copytree(
        src_pkg,
        dest_pkg,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store"),
    )
    return dest_pkg


def render_host_bundle(
    host: str,
    *,
    dest_dir: Path,
    bridge_root: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Materialize a ready-to-load plugin directory with self-contained Marketplace packaging."""
    pkg_root = bridge_root or _package_root()
    templates_root = pkg_root / "hosts"
    py_exe = sys.executable or "python3"

    planned_files: list[str] = []
    if host == "antigravity":
        src = templates_root / "antigravity" / "telbox-ai"
        target = dest_dir / "telbox-ai"
        legacy_target = dest_dir / "telbox-checkin"
        if not dry_run:
            if legacy_target.exists():
                shutil.rmtree(legacy_target)
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(
                src,
                target,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store"),
            )
            vendor_bridge_package(target, pkg_root)
        planned_files.append(str(target))

    elif host == "claude":
        src = templates_root / "claude-code"
        target = dest_dir / "telbox-ai"
        legacy_target = dest_dir / "telbox-checkin"
        if not dry_run:
            if legacy_target.exists():
                shutil.rmtree(legacy_target)
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(src, target)
            mcp_cfg = {
                "mcpServers": {
                    "telbox-ai": {
                        "command": py_exe,
                        "args": ["-m", "telbox_coding_bridge", "mcp", "--host", "claude"],
                        "env": {
                            "PYTHONPATH": str(pkg_root),
                            "TELBOX_HOST_KIND": "claude",
                        },
                    }
                }
            }
            (target / ".mcp.json").write_text(json.dumps(mcp_cfg, indent=2) + "\n", encoding="utf-8")
            hook_cmd = f'PYTHONPATH="{pkg_root}" "{py_exe}" -m telbox_coding_bridge hook --host claude'
            hooks_cfg = {
                "hooks": {
                    "UserPromptSubmit": [
                        {
                            "hooks": [{"type": "command", "command": hook_cmd, "timeout": 5}],
                        }
                    ],
                    "PreToolUse": [
                        {
                            "matcher": "*",
                            "hooks": [{"type": "command", "command": hook_cmd, "timeout": 320}],
                        }
                    ],
                    "Stop": [
                        {
                            "hooks": [
                                {"type": "command", "command": hook_cmd, "timeout": 320},
                                {
                                    "type": "command",
                                    "command": f"{hook_cmd} --rewake",
                                    "asyncRewake": True,
                                    "timeout": REWAKE_HOOK_TIMEOUT_SECONDS,
                                },
                            ],
                        }
                    ],
                }
            }
            (target / "hooks" / "hooks.json").write_text(
                json.dumps(hooks_cfg, indent=2) + "\n",
                encoding="utf-8",
            )
        planned_files.append(str(target))

    elif host == "codex":
        src_skill = templates_root / "codex" / "skills" / "telbox-ai"
        target_skill = dest_dir / "skills" / "telbox-ai"
        legacy_skill = dest_dir / "skills" / "telbox-checkin"
        snippet_path = dest_dir / "telbox-codex-config.toml"
        snippet = "\n".join(
            [
                "# Add to ~/.codex/config.toml:",
                f'notify = ["env", "PYTHONPATH={pkg_root}", "{py_exe}", "-m", "telbox_coding_bridge", "hook", "--host", "codex", "--payload-json"]',
                "",
                "[mcp_servers.telbox_ai]",
                f'command = "{py_exe}"',
                'args = ["-m", "telbox_coding_bridge", "mcp", "--host", "codex"]',
                f'env = {{ PYTHONPATH = "{pkg_root}", TELBOX_HOST_KIND = "codex" }}',
                "",
            ]
        )
        if not dry_run:
            target_skill.parent.mkdir(parents=True, exist_ok=True)
            if legacy_skill.exists():
                shutil.rmtree(legacy_skill)
            if target_skill.exists():
                shutil.rmtree(target_skill)
            shutil.copytree(src_skill, target_skill)
            snippet_path.write_text(snippet, encoding="utf-8")
        planned_files.extend([str(target_skill), str(snippet_path)])

    elif host == "cursor":
        target = dest_dir
        mcp_path = target / "mcp.json"
        hooks_path = target / "hooks.json"
        hook_cmd = f'PYTHONPATH="{pkg_root}" "{py_exe}" -m telbox_coding_bridge hook --host cursor'
        mcp_cfg = {
            "mcpServers": {
                "telbox-ai": {
                    "command": py_exe,
                    "args": ["-m", "telbox_coding_bridge", "mcp", "--host", "cursor"],
                    "env": {
                        "PYTHONPATH": str(pkg_root),
                        "TELBOX_HOST_KIND": "cursor",
                    },
                }
            }
        }
        hooks_cfg = {
            "version": 1,
            "hooks": {
                "beforeSubmitPrompt": [{"command": hook_cmd}],
                "beforeShellExecution": [{"command": hook_cmd}],
                "beforeMCPExecution": [{"command": hook_cmd}],
                "beforeReadFile": [{"command": hook_cmd}],
                "afterFileEdit": [{"command": hook_cmd}],
                "stop": [{"command": hook_cmd}],
            },
        }
        if not dry_run:
            target.mkdir(parents=True, exist_ok=True)
            mcp_path.write_text(json.dumps(mcp_cfg, indent=2) + "\n", encoding="utf-8")
            hooks_path.write_text(json.dumps(hooks_cfg, indent=2) + "\n", encoding="utf-8")
        planned_files.extend([str(mcp_path), str(hooks_path)])

    return {"host": host, "dry_run": dry_run, "paths": planned_files}


def _cmd_install(args: argparse.Namespace) -> int:
    targets = ["antigravity", "claude", "codex", "cursor"] if args.host == "all" else [args.host]
    results = []
    for h in targets:
        if args.dest:
            dest = Path(args.dest).expanduser()
        elif h == "antigravity":
            dest = Path.home() / ".gemini" / "config" / "plugins"
        elif h == "claude":
            dest = Path.cwd() / ".claude-plugins"
        elif h == "cursor":
            dest = Path.cwd() / ".cursor"
        else:
            dest = Path.cwd() / ".agents"
        results.append(render_host_bundle(h, dest_dir=dest, dry_run=args.dry_run))
    print(json.dumps({"installed": results}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="telbox-coding-bridge")
    sub = p.add_subparsers(dest="subcommand", required=True)

    reg = sub.add_parser(
        "register-client",
        help="Register a public RFC 8628 device-code OAuth client and store its client_id.",
    )
    reg.add_argument(
        "--name",
        default="Coding Agent Bridge",
        help="Public OAuth client display name (must not contain reserved platform names).",
    )
    reg.add_argument(
        "--publisher-url",
        required=True,
        help="Public https:// URL controlled by the publisher (no query or fragment).",
    )
    reg.add_argument("--scope", default=COMPAT_BOT_SCOPE)
    reg.add_argument("--api-url", help="Override Telbox API base URL.")
    reg.set_defaults(func=_cmd_register_client)

    login = sub.add_parser("login", help="Connect Telbox via OAuth Device Code or explicit token.")
    login.add_argument("--client-id", help="Approved Telbox OAuth client_id with device_code grant.")
    login.add_argument("--token", help="Direct MCP-scoped OAuth access token.")
    login.add_argument("--api-url", help="Override Telbox API base URL.")
    login.add_argument("--scope", default=DEFAULT_SCOPES)
    login.add_argument("--no-wait", action="store_true", help="Print device code JSON without polling.")
    login.set_defaults(func=_cmd_login)

    logout = sub.add_parser("logout", help="Clear stored OAuth tokens.")
    logout.set_defaults(func=_cmd_logout)

    status = sub.add_parser("status", help="Show bridge auth, bot, check-in mode, and local TTS readiness.")
    status.add_argument("--host", default="generic")
    status.set_defaults(func=_cmd_status)

    recover = sub.add_parser("recover-codex", help="View saved Codex replies in a local terminal.")
    select = recover.add_mutually_exclusive_group(required=True)
    select.add_argument("--list", action="store_true", help="Show chat IDs and handoff status, without reply text.")
    select.add_argument("--conversation-id", help="Show saved replies for this exact Codex chat ID.")
    select.add_argument("--unaddressed", action="store_true", help="Show saved replies with no chat ID.")
    select.add_argument("--discard", metavar="MESSAGE_ID", help="Remove the selected local recovery copy.")
    recover.set_defaults(func=_cmd_recover_codex)

    cfg = sub.add_parser("configure", help="Update check-in mode (silent, card, walkie) and hook gates.")
    cfg.add_argument("--host", default="generic")
    cfg.add_argument("--mode", choices=list(VALID_MODES))
    cfg.add_argument("--scope", choices=["workspace", "global"], default="workspace")
    cfg.add_argument("--wait-timeout", type=int)
    cfg.add_argument("--auto-stop", type=lambda v: v.lower() in ("1", "true", "yes", "on"))
    cfg.add_argument("--gate-destructive", type=lambda v: v.lower() in ("1", "true", "yes", "on"))
    cfg.add_argument("--tts-voice")
    cfg.add_argument("--tts-enabled", type=lambda v: v.lower() in ("1", "true", "yes", "on"))
    cfg.add_argument(
        "--activity-detail",
        type=lambda v: v.lower() in ("1", "true", "yes", "on"),
        help="Show detailed live labels on the phone ('Reading auth.rs') instead of coarse ones ('Reading files').",
    )
    cfg.set_defaults(func=_cmd_configure)

    chk = sub.add_parser("checkin", help="Send a milestone check-in from the command line.")
    chk.add_argument("--host", default="generic")
    chk.add_argument("--milestone", required=True)
    chk.add_argument("--summary", required=True)
    chk.add_argument("--question")
    chk.add_argument("--option", action="append")
    chk.add_argument("--mode", choices=list(VALID_MODES))
    chk.add_argument("--wait", action="store_true")
    chk.add_argument("--timeout", type=int)
    chk.set_defaults(func=_cmd_checkin)

    app = sub.add_parser("approve", help="Request owner approval on Telbox for a risky command.")
    app.add_argument("--host", default="generic")
    app.add_argument("--summary", required=True)
    app.add_argument("--command", required=True)
    app.add_argument("--risk", choices=["medium", "high", "critical"], default="high")
    app.add_argument("--ttl", type=int, default=300)
    app.set_defaults(func=_cmd_approve)

    mcp = sub.add_parser("mcp", help="Run the Stdio JSON-RPC 2.0 MCP server.")
    mcp.add_argument("--host", default="generic")
    mcp.add_argument("--workspace")
    mcp.set_defaults(func=lambda a: serve_stdio(host=a.host, workspace_dir=a.workspace))

    sidecar = sub.add_parser("sidecar", help="Run the Antigravity UI Extension Sidecar HTTP server.")
    sidecar.add_argument("--host", default="antigravity")
    sidecar.add_argument("--workspace")
    sidecar.set_defaults(func=lambda a: serve_sidecar(host=a.host, workspace_dir=a.workspace))

    hook = sub.add_parser("hook", help="Handle Antigravity, Claude Code, Cursor, or Codex lifecycle hook events.")
    hook.add_argument("--host", default="auto", choices=["auto", "antigravity", "claude", "codex", "cursor"])
    hook.add_argument("--payload-json", help="Hook JSON payload passed via argv (Codex notify style).")
    hook.add_argument(
        "--rewake",
        action="store_true",
        help="Claude Code asyncRewake Stop hook: wait for a phone reply and wake the idle session with it.",
    )
    hook.set_defaults(func=_cmd_hook)

    inst = sub.add_parser("install", help="Render/install host plugin bundle for Antigravity, Claude, Codex, or Cursor.")
    inst.add_argument("--host", choices=["antigravity", "claude", "codex", "cursor", "all"], default="all")
    inst.add_argument("--dest", help="Override target parent directory.")
    inst.add_argument("--dry-run", action="store_true")
    inst.set_defaults(func=_cmd_install)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
