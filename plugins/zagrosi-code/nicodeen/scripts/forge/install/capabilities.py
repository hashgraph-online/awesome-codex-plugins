"""What this computer offers: local tools, plugins, MCP servers and providers, and which workflow and review fit."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse
import re
import shutil
import tomllib

from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import artifacts as _artifacts
from ..review import provider_http, provider_ollama
from ..review.providers import PROVIDERS
from . import codex_config as _codex_config
from . import hosts as _hosts

SENSITIVE_KEY_RE = re.compile(r"(token|secret|key|password|credential|authorization|bearer)", re.I)

WORKFLOW_AMBIGUITY_TERMS = ["choose", "either", "tradeoff", "unknown", "tbd"]


def local_tool_status(names: list[str] | None = None) -> dict[str, dict[str, Any]]:
    return {
        name: {
            "available": bool(path := shutil.which(name)),
            "path": path,
        }
        for name in (names or _policy.LOCAL_TOOL_NAMES)
    }


def load_toml_config(path: Path | None) -> tuple[dict[str, Any], list[str], str | None]:
    if path is None:
        default = _codex_config.default_codex_config_path()
        path = default if default.exists() else None
    if path is None:
        return {}, ["No Codex config file found."], None
    if not path.exists():
        return {}, [f"Config file not found: {path}"], str(path)
    try:
        data = tomllib.loads(_storage.read_text(path))
    except Exception as exc:  # pragma: no cover - exact parser errors vary by Python version.
        return {}, [f"Config file could not be parsed: {exc.__class__.__name__}"], str(path)
    return data if isinstance(data, dict) else {}, [], str(path)


def summarize_plugins(plugins: Any) -> list[dict[str, Any]]:
    """Codex maps plugin ids to tables with `enabled`; Claude Code maps them to booleans."""
    if not isinstance(plugins, dict):
        return []
    rows: list[dict[str, Any]] = []
    for plugin_id, settings in sorted(plugins.items()):
        enabled = True
        if isinstance(settings, bool):
            enabled = settings
        elif isinstance(settings, dict) and "enabled" in settings:
            enabled = bool(settings.get("enabled"))
        rows.append({"id": str(plugin_id), "enabled": enabled})
    return rows


def mcp_transport(settings: dict[str, Any]) -> str:
    kind = settings.get("type")
    if isinstance(kind, str) and kind in {"stdio", "sse", "http", "ws"}:
        return kind  # Claude Code names its transport; other values are never echoed.
    if settings.get("url"):
        return "http"
    if settings.get("command"):
        return "stdio"
    return "unknown"


def has_sensitive_key(mapping: dict[str, Any]) -> bool:
    return any(SENSITIVE_KEY_RE.search(str(key)) for key in mapping)


def summarize_mcp_servers(servers: Any) -> list[dict[str, Any]]:
    """Report names and booleans only; Codex and Claude Code spell header fields differently."""
    if not isinstance(servers, dict):
        return []
    rows: list[dict[str, Any]] = []
    for name, settings in sorted(servers.items()):
        server = settings if isinstance(settings, dict) else {}
        env = server.get("env", {})
        env_vars = server.get("env_vars", {})
        headers = server.get("http_headers", server.get("headers", {}))
        has_env = isinstance(env, dict) and bool(env)
        has_env_vars = isinstance(env_vars, (dict, list)) and bool(env_vars)
        has_http_headers = isinstance(headers, dict) and bool(headers)
        has_auth = (
            bool(server.get("bearer_token"))
            or bool(server.get("bearer_token_env_var"))
            or bool(server.get("headersHelper"))
            or has_http_headers
            or (isinstance(env, dict) and has_sensitive_key(env))
            or (isinstance(env_vars, dict) and has_sensitive_key(env_vars))
        )
        rows.append(
            {
                "name": str(name),
                "transport": mcp_transport(server),
                "enabled": bool(server.get("enabled", True)),
                "has_env": has_env,
                "has_env_vars": has_env_vars,
                "has_http_headers": has_http_headers,
                "has_auth": has_auth,
            }
        )
    return rows


def load_claude_json(path: Path, warnings: list[str]) -> dict[str, Any]:
    if not path.exists():
        warnings.append(f"No Claude Code file found: {path}")
        return {}
    try:
        data = _storage.load_json(path)
    except (OSError, ValueError) as exc:
        warnings.append(f"Claude Code file could not be parsed: {path} ({exc.__class__.__name__})")
        return {}
    return data if isinstance(data, dict) else {}


def claude_settings_summary() -> dict[str, Any]:
    """User-scope Claude Code plugins and MCP servers; project and managed settings are not read."""
    settings_path, mcp_path = _hosts.claude_config_dir() / "settings.json", _hosts.claude_global_config()
    warnings: list[str] = []
    settings, mcp_config = load_claude_json(settings_path, warnings), load_claude_json(mcp_path, warnings)
    return {
        "settings_path": str(settings_path),
        "mcp_config_path": str(mcp_path),
        "warnings": warnings,
        "plugins": {"configured": summarize_plugins(settings.get("enabledPlugins"))},
        "mcp_servers": {"configured": summarize_mcp_servers(mcp_config.get("mcpServers"))},
    }


def capability_inventory(args: argparse.Namespace) -> int:
    plugin_root = _storage.resolve_path(args.plugin_root or ".")
    config_path = _storage.resolve_path(args.config) if args.config else None
    config, warnings, loaded_config = load_toml_config(config_path)
    tools = local_tool_status()
    plugins = summarize_plugins(config.get("plugins"))
    mcp_servers = summarize_mcp_servers(config.get("mcp_servers"))
    claude = claude_settings_summary()
    recommendations = ["Use the active agent's available tools; this inventory reads user-level Codex and Claude Code "
                       "settings only, not project or managed settings."]
    if any(server["name"] == "context7" and server["enabled"]
           for server in mcp_servers + claude["mcp_servers"]["configured"]):
        recommendations.append("Use Context7 or configured documentation MCP for current library/API documentation when relevant.")
    if tools["gh"]["available"]:
        recommendations.append("GitHub CLI is available for opt-in PR and CI inspection workflows.")
    if any(tools[name]["available"] for name in ("codex", "claude", "gemini")):
        recommendations.append("Detected model CLIs are optional review candidates; run them only with explicit user consent.")
    payload = {
        "success": True,
        "gate": "capability-inventory",
        "plugin_root": str(plugin_root),
        "config_path": loaded_config,
        "config_scope": "codex",
        "warnings": warnings,
        "plugins": {"configured": plugins},
        "mcp_servers": {"configured": mcp_servers},
        "claude": claude,
        "local_tools": tools,
        "recommendations": recommendations,
    }
    return _output.print_json(payload)


def matched_workflow_terms(text: str) -> list[str]:
    haystack = text.lower()
    return [term for term in WORKFLOW_AMBIGUITY_TERMS if re.search(rf"\b{re.escape(term)}\b", haystack)]


def workflow_options(args: argparse.Namespace) -> int:
    brief_parts = [args.brief or ""]
    if args.spec_file:
        spec_path = _storage.resolve_path(args.spec_file)
        if not spec_path.exists():
            return _output.print_json({"success": False, "gate": "workflow-options", "error": f"Spec file not found: {spec_path}"}, 1)
        brief_parts.append(_storage.read_text(spec_path))
    text = "\n".join(part for part in brief_parts if part)
    return _output.print_json(workflow_advice(text, args.depth))


def workflow_advice(text: str, explicit_depth: str | None = None) -> dict[str, Any]:
    """Share the same default depth, risk terms and autonomy rules with project help."""
    matched = matched_workflow_terms(text)
    recommended_depth = explicit_depth or _policy.DEFAULT_DEPTH
    depth_available = [
        {"value": "lean", "description": "Default: compact artifacts, semantic gates, minimal turns."},
        {"value": "standard", "description": "More durable context for complex work."},
        {"value": "deep", "description": "Explicit audit mode with multi-perspective review."},
        {"value": "fast", "description": "Compatibility alias for lean."},
    ]
    depth_rationale = (
        "Advisory terms; ask only about an unresolved decision that changes the work: " + ", ".join(matched)
        if matched
        else "Lean is the default; depth never escalates from generic prose."
    )
    payload = {
        "success": True,
        "gate": "workflow-options",
        "matched_terms": matched,
        "depth": {
            "selected": explicit_depth,
            "recommended": recommended_depth,
            "requires_confirmation": False,
            "available": depth_available,
            "reason": depth_rationale,
        },
        "interview": {
            "required": False,
            "use_structured_input_when_available": True,
            "fallback": "chat",
            "option_sets": [],
        },
        "git_privacy": {
            "planning_artifacts": "local_ignored",
            "shared_plan_contracts": "explicit_reviewed_commit",
            "team_discovery": "tracked_marker",
            "team_execution_state": "private_per_checkout",
            "mention_planning_docs": False,
            "offer_gitignore": True,
            "commit_style": "ask",
        },
        "autonomy": {
            "auto_commit": False,
            "auto_pr": False,
            "ci_watch": False,
            "fix_watch_loop": False,
            "requires_explicit_opt_in": True,
        },
        "recommendations": (
            ["Use existing preferences and authorization; ask only if an unresolved choice changes the work."]
            if matched
            else []
        ),
    }
    return payload


def review_capabilities(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir) if args.planning_dir else None
    config: dict[str, Any] = {}
    warnings: list[str] = []
    config_path = _storage.resolve_path(args.config) if getattr(args, "config", None) else None
    if config_path:
        if config_path.exists():
            try:
                loaded = _storage.load_json(config_path)
                config = loaded if isinstance(loaded, dict) else {}
            except Exception as exc:  # pragma: no cover - exact JSON errors vary by Python version.
                warnings.append(f"Review config could not be parsed: {exc.__class__.__name__}")
        else:
            warnings.append(f"Review config file not found: {config_path}")
    elif planning_dir and _storage.has_record(planning_dir / "zagrosi_plan_config.json"):
        config_path = planning_dir / "zagrosi_plan_config.json"
        config = _artifacts.planning_config(planning_dir)
    configured_mode = config.get("review_mode", "agent_review")
    external = {}
    for provider, login in PROVIDERS.items():
        path = shutil.which(login[0])
        external[provider] = {"available": bool(path), "path": path,
                              "execution": "opt_in" if path else "not_configured"}
    recommendations = ["Use the active agent to review every non-trivial plan and implementation section; no separate model CLI is required."]
    if configured_mode == "skip":
        recommendations.append("Review mode is skip; do not skip review for non-trivial or deep work.")
    api_reviewers = provider_http.status()
    if configured_mode == "external_llm":
        has_candidate = any(item["available"] for item in external.values()) or any(
            row["credential_configured"] and row.get("endpoint_configured", True) for row in api_reviewers
        )
        if has_candidate:
            recommendations.append("External review candidates are opt-in; run them only after explicit user consent.")
        else:
            recommendations.append("No hosted reviewer was detected; use active-agent review or a configured local Ollama server.")
    agent_review = {"available": True, "mandatory": True, "execution": "agent_review"}
    payload = {
        "success": True,
        "gate": "review-capabilities",
        "planning_dir": str(planning_dir) if planning_dir else None,
        "config_path": str(config_path) if config_path else None,
        "configured_mode": configured_mode,
        "warnings": warnings,
        "baseline": {
            "agent_review": agent_review,
            "codex_review": {**agent_review, "alias_for": "agent_review"},
        },
        "external": external,
        "api_reviewers": api_reviewers,
        "local_reviewers": [provider_ollama.status()],
        "recommendations": recommendations,
    }
    return _output.print_json(payload)
