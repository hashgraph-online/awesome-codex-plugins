"""How a preflight, a postflight and the setup of a phase read with --pretty."""

from __future__ import annotations

from typing import Any

from . import policy as _policy
from .wording import plain_status


def summarize_gate(gate: dict[str, Any]) -> str:
    payload = gate.get("payload", {}) if isinstance(gate.get("payload"), dict) else {}
    details: list[str] = []
    for key in ("score", "forge_score"):  # Score gates report both; earlier payloads only forge_score.
        if key in payload:
            details.append(f"score {payload[key]}")
            break
    if payload.get("finding_count"):
        details.append(f"{payload['finding_count']} finding(s)")
    if gate.get("required") is False:
        details.append("advisory")
    detail_text = f" ({', '.join(details)})" if details else ""
    return f"  [{plain_status(gate.get('success'))}] {gate.get('name', 'gate')}{detail_text}"


def mutation_lines(plan, indent=""):
    if plan.get("error"):
        return [f"{indent}Mutation prerequisites unknown: {plan['error']}"]
    return [*(f"{indent}Mutation tools · {row['package']} ({row['language']}) · {row['status']}: "
              f"{row.get('action') or row['tool']}" for row in plan.get("packages", ())),
            *(f"{indent}{warning}" for warning in plan.get("warnings", ()))]


def format_flight(payload: dict[str, Any], indent: str = "") -> list[str]:
    title = f"{_policy.PRODUCT} {payload.get('stage', 'flight').upper()}: {str(payload.get('phase', 'workflow')).upper()}"
    lines = [
        f"{indent}{title}",
        f"{indent}Status: {plain_status(payload.get('success'))}   Mode: {payload.get('mode', 'auto')}",
    ]
    for label, key in (
        ("Planning dir", "planning_dir"),
        ("Target dir", "target_dir"),
        ("Plugin root", "plugin_root"),
    ):
        value = payload.get(key)
        if value:
            lines.append(f"{indent}{label}: {value}")
    warnings = payload.get("warnings") or []
    if warnings:
        lines.append(f"{indent}Warnings:")
        lines.extend(f"{indent}  - {warning}" for warning in warnings)
    lines.extend(mutation_lines(payload.get("mutation_plan", {}), indent))
    gates = payload.get("gates") or []
    if gates:
        lines.append(f"{indent}Gates:")
        lines.extend(f"{indent}{summarize_gate(gate)}" for gate in gates)
    blocking = payload.get("blocking_gates") or []
    if blocking:
        lines.append(f"{indent}Blocking: {', '.join(blocking)}")
    provenance = payload.get("provenance")
    if isinstance(provenance, dict):
        lines.append(f"{indent}Provenance: {_provenance_line(provenance)}")
    return lines


def _provenance_line(result: dict[str, Any]) -> str:
    if not result.get("success"):
        return f"not recorded ({result.get('error')})"
    line = f"{result.get('path')} ({str(result.get('digest', ''))[:12]})"
    return f"{line}; {result['warning']}" if result.get("warning") else line


def format_setup(payload: dict[str, Any]) -> list[str]:
    phase = "workflow"
    if "split_directories" in payload or "specs_complete" in payload:
        phase = "project"
    elif "review_mode" in payload or "section_progress" in payload and "files_found" in payload:
        phase = "plan"
    elif "sections_dir" in payload and "target_dir" in payload:
        phase = "implement"
    status = "BLOCKED" if (payload.get("admission") or {}).get("success") is False else plain_status(payload.get("success"))
    lines = [
        f"{_policy.PRODUCT}: {phase.upper()}",
        f"Status: {status}   Mode: {payload.get('mode', 'n/a')}",
    ]
    for label, key in (
        ("Planning dir", "planning_dir"),
        ("Sections dir", "sections_dir"),
        ("Target dir", "target_dir"),
        ("State dir", "state_dir"),
        ("State file", "state_path"),
        ("Config", "config_path"),
    ):
        value = payload.get(key)
        if value:
            lines.append(f"{label}: {value}")
    if "resume_label" in payload:
        resume_step = payload.get("resume_step")
        suffix = f" (step {resume_step})" if resume_step is not None else ""
        lines.append(f"Resume: {payload.get('resume_label')}{suffix}")
    if "next_section" in payload:
        lines.append(f"Next section: {payload.get('next_section') or 'none'}")
    warnings = payload.get("warnings") or []
    if warnings:
        lines.append("Warnings:")
        lines.extend(f"  - {warning}" for warning in warnings)
    if isinstance(payload.get("preflight"), dict):
        lines.append("")
        lines.extend(format_flight(payload["preflight"]))
    if isinstance(payload.get("postflight"), dict):
        lines.append("")
        lines.extend(format_flight(payload["postflight"]))
    return lines
