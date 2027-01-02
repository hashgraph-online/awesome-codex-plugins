"""Which agent host runs this helper, and which copies of the plugin Claude Code has installed."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any
import os
import shlex

from ..core import policy as _policy
from ..core import storage as _storage

CLAUDE_INSTALL_STEP = (f"Claude Code: this command configures Codex only; install {_policy.PRODUCT} there with "
                       f"`claude plugin marketplace add {_policy.REPOSITORY}`, then `claude plugin install {_policy.PLUGIN_ID}`.")


def detect_host(environ: Mapping[str, str] | None = None) -> str:
    """Name the agent host running this helper from the markers each host sets for its shell commands."""
    environ = os.environ if environ is None else environ
    claude, codex = environ.get("CLAUDECODE") == "1", bool(environ.get("CODEX_THREAD_ID"))
    # Nested hosts inherit each other's markers, so both together identify neither.
    return "claude" if claude and not codex else "codex" if codex and not claude else "other"


def claude_config_dir() -> Path:
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return _storage.expand_home(configured) if configured else Path.home() / ".claude"


def claude_global_config() -> Path:
    """User-scope MCP servers live in .claude.json, beside the default config directory rather than in it."""
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return _storage.expand_home(configured) / ".claude.json" if configured else Path.home() / ".claude.json"


def claude_plugins_root() -> Path:
    """Claude Code keeps install records, marketplaces and its cache under one plugins root."""
    configured = os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR")
    return _storage.expand_home(configured) if configured else claude_config_dir() / "plugins"


def _applies_here(project: Any) -> bool:
    """User and managed installs apply everywhere; project and local ones only inside their project."""
    if not project:
        return True
    try:
        here, root = Path.cwd().resolve(), Path(project).resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return here == root or here.is_relative_to(root)


def _known_row(row: Any) -> bool:
    project = row.get("projectPath") if isinstance(row, dict) else None
    scope = row.get("scope") if isinstance(row, dict) else None
    return (isinstance(row, dict) and isinstance(row.get("version"), str) and (scope is None or isinstance(scope, str))
            and (project is None or isinstance(project, str) and "\0" not in project))


def _installs(rows: list[Any]) -> dict[bool, list[dict[str, Any]]]:
    """Registry rows as installs, keyed by whether each applies here."""
    installs: dict[bool, list[dict[str, Any]]] = {True: [], False: []}
    for row in rows:
        installs[_applies_here(row.get("projectPath"))].append(
            {"scope": row.get("scope"), "version": row["version"], "install_path": row.get("installPath"),
             **({"project_path": row["projectPath"]} if row.get("projectPath") else {})})
    return installs


def _plugin_command(action: str, plugin_id: str, scope: str, project: str | None) -> str:
    """`claude plugin` acts on user scope by default; a project or local install is changed from its project."""
    command = f"claude plugin {action} {plugin_id}"
    return command if scope == "user" else f"cd {shlex.quote(str(project))} && {command} --scope {scope}"


def _legacy(legacy: list[dict[str, Any]], current: list[dict[str, Any]]) -> dict[str, Any]:
    """DEC-004: exact commands that replace each Forge-era install here in its own scope, leaving Claude Code's
    files untouched. Scopes these commands cannot reach, such as managed settings, are named instead."""
    installed = {(item["scope"], item.get("project_path")) for item in current}
    commands, manual = [], []
    for scope, project in dict.fromkeys((item["scope"], item.get("project_path")) for item in legacy):
        if scope != "user" and not (scope in ("project", "local") and project):
            manual.append(scope)
            continue
        commands.append(_plugin_command("uninstall", _policy.LEGACY_PLUGIN_ID, scope, project))
        if (scope, project) not in installed:
            commands.append(_plugin_command("install", _policy.PLUGIN_ID, scope, project))
    if commands:
        commands.insert(0, f"claude plugin marketplace update {_policy.MARKETPLACE}")
    return {"code": "legacy-plugin-installed", "plugin": _policy.LEGACY_PLUGIN_ID, "installs": legacy,
            "commands": commands, **({"manual_scopes": list(dict.fromkeys(manual))} if manual else {})}


def claude_plugin_status(source_version: str) -> dict[str, Any]:
    """Compare Claude Code installs of nicodeen that apply here with the source release; never guess a format."""
    registry = claude_plugins_root() / "installed_plugins.json"
    status: dict[str, Any] = {"registry_path": str(registry), "source_version": source_version}
    unknown = {**status, "installed": None, "current": None, "installs": [], "other_installs": []}
    try:
        data = _storage.load_json(registry)
    except FileNotFoundError:
        return {**status, "installed": False, "current": None, "installs": [], "other_installs": []}
    except (OSError, ValueError) as exc:
        # Not `error`: pretty output treats any nested `error` string as a failed gate.
        return {**unknown, "registry_error": f"Could not read the Claude Code plugin registry: {exc}"}
    plugins = data.get("plugins") if isinstance(data, dict) else None
    rows = [plugins.get(key, []) for key in (_policy.PLUGIN_ID, _policy.LEGACY_PLUGIN_ID)] if isinstance(plugins, dict) else None
    if rows is None or not all(isinstance(found, list) and all(map(_known_row, found)) for found in rows):
        return {**unknown, "registry_error": "The Claude Code plugin registry has an unrecognized format."}
    installs, legacy = _installs(rows[0]), _installs(rows[1])[True]
    here = installs[True]
    status = {**status, "installed": bool(here), "installs": here, "other_installs": installs[False],
              "current": all(item["version"] == source_version for item in here) if here else None}
    if legacy:
        status["legacy"] = _legacy(legacy, here)
    return status


def claude_plugin_steps(status: dict[str, Any]) -> list[str]:
    """Actions for an unreadable, Forge-era or stale Claude Code install; none when current or absent."""
    if status.get("registry_error"):
        return [f"Claude Code: {status['registry_error']}"]
    steps = []
    legacy = status.get("legacy", {})
    if legacy.get("commands"):
        steps.append(f"Claude Code: the Forge-era plugin {_policy.LEGACY_PLUGIN_ID} is still installed; run "
                     + ", then ".join(f"`{command}`" for command in legacy["commands"])
                     + ", and restart Claude Code. An uninstall that reports the plugin not found means the "
                     "marketplace rename already moved it.")
    for scope in legacy.get("manual_scopes", []):
        steps.append(f"Claude Code: the Forge-era plugin {_policy.LEGACY_PLUGIN_ID} is installed at "
                     f"{f'{scope} scope' if scope else 'an unknown scope'}, which these commands cannot change; "
                     f"ask whoever manages it to replace it with {_policy.PLUGIN_ID}.")
    if status["current"] is False:
        stale = ", ".join(dict.fromkeys(f"{item['version']} ({item['scope']})" for item in status["installs"]
                                        if item["version"] != status["source_version"]))
        steps.append(f"Claude Code: installed {stale} differs from source {status['source_version']}; run "
                     f"`claude plugin marketplace update {_policy.MARKETPLACE}`, then `claude plugin update {_policy.PLUGIN_ID}`, and restart Claude Code.")
    return steps
