"""The short JSON an agent gets from a workflow command: decisions, blocking findings and one next command."""

from __future__ import annotations

import os
from typing import Any

from .wording import relative_paths, shell_command

AGENT_VIEW_COMMANDS = frozenset({"plan-setup", "status", "implement-setup", "next-section", "implement-record-section",
                                 "implement-progress", "implement-reanchor", "implement-verify", "preflight",
                                 "postflight"})
# Inputs the agent already passed, readiness bookkeeping and saved records; --full-output keeps them.
_AGENT_ECHOES = frozenset({
    "artifacts_created", "completed_sections", "config_path", "files", "git", "initial_file",
    "integration_verification", "path", "phase", "plan_artifacts", "plugin_root", "record", "record_inputs",
    "record_options", "resume_step", "section_progress", "sections_dir", "seconds", "source", "stage", "state_dir",
    "state_path", "stderr_bytes", "stderr_truncated", "stdout_bytes", "stdout_truncated", "target_dir"})
_PATH_KEYS = frozenset({"files_found", "integration_receipt_path", "planning_dir", "receipt_path", "reviews"})
_NEXT_COMMANDS = ("retry_context", "activate", "amend", "reanchor", "verify_baseline", "verify_before", "verify_candidate",
                  "verify_section", "verify_integration", "verify_plan", "postflight")
_WORKFLOW_COMMANDS = frozenset({*_NEXT_COMMANDS, "record", "implement_after_pass"})
_FLIGHTS = ("preflight", "postflight", "admission")
_OWN_FORMATS = frozenset({"direct", "state-first", "detached-frozen", "project"})
PACKET_SENT = "sent with the previous setup or record entry; next-section repeats it"


def _omitted(key: str, item: Any, value: dict[str, Any]) -> bool:
    """Echoes, empty values and states that ask nothing of the agent."""
    if key in _AGENT_ECHOES or item is None or item in ("", [], {}):
        return True
    if key in {"stdout_tail", "stderr_tail"}:
        return value.get("outcome") == "passed"
    if key == "ready_sections":
        return isinstance(item, list) and len(item) < 2  # One is next_section; several can run in parallel.
    if key == "compatibility":
        return isinstance(item, dict) and not item.get("stage") and not item.get("error")
    if key == "scaffold":
        return isinstance(item, dict) and not item.get("created") and not item.get("unfinished")
    return False


def _agent_entry(value: dict[str, Any], roots: tuple[str, ...], *, repeat_packet: bool) -> dict[str, Any]:
    view: dict[str, Any] = {}
    for key, item in value.items():
        if _omitted(key, item, value):
            continue
        if key == "commands" and isinstance(item, dict) and set(item) <= _WORKFLOW_COMMANDS:
            chosen = next((name for name in _NEXT_COMMANDS if name in item), None)
            if chosen:
                view["next_command"] = shell_command(item[chosen], roots)
            continue
        if key == "packet" and isinstance(item, dict) and item.get("success") is not False:
            # With one ready section, the setup or record entry before activation already sent this packet.
            sent = repeat_packet and not value.get("resume") and len(value.get("ready_sections") or []) < 2
            item = PACKET_SENT if sent else {"content": item.get("content")}
        elif key in _FLIGHTS and isinstance(item, dict):
            item = _agent_entry(item, roots, repeat_packet=False)
            mutation = item.get("mutation_plan") or {}
            if not mutation.get("ready") and any(map(mutation.get, ("packages", "warnings", "error"))):
                if item.get("success") and not item.get("gates") and not item.get("warnings"):
                    item = {"success": True, "mutation_plan": mutation}
                view[key] = item
                continue
            if (item.get("success") is True and not item.get("gates")
                    and all(warning in (value.get("warnings") or []) for warning in item.get("warnings", []))):
                continue
        elif key == "entry" and isinstance(item, dict):
            item = _agent_entry(item, roots, repeat_packet=False)
        elif key == "gates" and isinstance(item, list):
            item = [gate for gate in item if not isinstance(gate, dict) or gate.get("success") is not True]
            if not item:
                continue
        elif key == "event" and isinstance(item, dict):
            # The event repeats the agent's own progress input; only an unrecognized section is news.
            if not item.get("snapshot_error"):
                continue
            item = {"snapshot_error": item["snapshot_error"]}
        elif key == "files_found" and isinstance(item, dict):
            roles: dict[str, list[str]] = {}
            for name, path in item.items():
                roles.setdefault(path, []).append(name)
            item = {"+".join(names): path for path, names in roles.items()}
        view[key] = relative_paths(item, roots) if key in _PATH_KEYS else item
    return view


def agent_view(payload: dict[str, Any], *, repeat_packet: bool = False) -> dict[str, Any]:
    """Successful workflow JSON for agent hosts: decisions, blocking findings and one next command."""
    commands = payload.get("commands")
    # Direct, state-first, detached, project and team payloads keep the fields their own references document.
    if (payload.get("mode") in _OWN_FORMATS or payload.get("workflow") in _OWN_FORMATS
            or isinstance(commands, dict) and not set(commands) <= _WORKFLOW_COMMANDS):
        return payload
    try:
        cwd = os.getcwd()
    except OSError:  # A deleted working directory leaves every path absolute.
        roots: tuple[str, ...] = ()
    else:
        roots = tuple(dict.fromkeys((cwd, os.path.realpath(cwd))))
    return _agent_entry(payload, roots, repeat_packet=repeat_packet)
