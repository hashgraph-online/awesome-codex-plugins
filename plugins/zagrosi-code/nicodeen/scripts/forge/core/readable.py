"""How each kind of result reads with --pretty: `format_pretty` picks the words by the keys only that kind has."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import policy as _policy
from .diagnostics import format_diagnostics
from .readable_flight import format_flight, format_setup, mutation_lines
from .readable_run import format_direct, format_state_first, format_usage, format_workflow_details
from .wording import plain_status, plural, pretty_command


def format_attestation(payload: dict[str, Any]) -> list[str]:
    lines = [f"{_policy.PRODUCT} ATTESTATION", f"Status: {plain_status(payload.get('success'))}"]
    if payload.get("statement_path"):
        lines += [f"Statement: {payload['statement_path']}", f"Tree: {payload.get('tree')}",
                  f"Sections: {', '.join(payload.get('sections') or [])}"]
    lines.extend(f"Warning: {warning}" for warning in payload.get("warnings") or [])
    reports = payload.get("statements")
    if isinstance(reports, list):
        lines.append(f"Statements: {len(reports) or 'none'}")
        for report in reports:
            checked = "records rechecked" if report.get("records_checked") else "records not rechecked"
            lines.append(f"  [{plain_status(not report.get('errors'))}] {report.get('statement')} ({checked})")
            lines.extend(f"    error: {error}" for error in report.get("errors") or [])
            lines.extend(f"    warning: {warning}" for warning in report.get("warnings") or [])
    return lines


def _next_step_lines(payload: dict[str, Any]) -> list[str]:
    steps = payload.get("next_steps") or []
    return ["Next:", *(f"  - {step}" for step in steps)] if steps else []


def _claude_plugin_line(status: dict[str, Any]) -> str:
    if status.get("registry_error"):
        return f"Claude Code plugin: unreadable registry {status.get('registry_path')}"
    if not status.get("installed"):
        others = len(status.get("other_installs") or [])
        return "Claude Code plugin: not installed" + (f" here ({others} in other projects)" if others else "")
    installs = ", ".join(f"{row.get('version')} ({row.get('scope')})" for row in status.get("installs", []))
    return f"Claude Code plugin: {installs}   Current: {status.get('current')}"


def _quality_heading(payload: dict[str, Any]) -> list[str]:
    lines = [
        f"{_policy.PRODUCT} GATE: {str(payload.get('gate', 'quality')).upper()}",
        f"Status: {plain_status(payload.get('success'))}   Score: {payload.get('score', 'n/a')}   Strict: {payload.get('strict', False)}",
    ]
    if path := next(filter(None, map(payload.get, ("planning_dir", "plugin_root", "path"))), None):
        lines.append(f"Path: {path}")
    return lines


def _mutation_tools(payload: dict[str, Any]) -> list[str]:
    """The mutation tools each package needs."""
    return mutation_lines(payload) or ["No supported source packages found."]


def _reviewers(payload: dict[str, Any]) -> list[str]:
    """Which providers, API reviewers and local reviewers can review here."""
    lines = [f"{_policy.PRODUCT} REVIEWERS"]
    for provider in payload["providers"]:
        available = "available" if provider.get("available") else "unavailable"
        lines.append(f"  {provider['provider']}: {available}; authentication: {provider.get('authentication', 'unknown')}")
        cli = provider.get("cli") or {}
        if cli:
            version = f" ({cli['version']})" if cli.get("version") else ""
            lines.append(f"    CLI: {cli.get('status', 'unchecked')}{version}")
            if cli.get("reason"):
                lines.append(f"    {cli['reason']}")
        if provider.get("login_argv"):
            lines.append(f"    Login: {pretty_command(provider['login_argv'])}")
    for reviewer in payload.get("api_reviewers", []):
        state = "set" if reviewer["credential_configured"] else "unset"
        lines.append(f"  {reviewer['provider']}: {reviewer['credential_env']} {state}; authentication: unchecked")
        if reviewer.get("endpoint_env"):
            setting = "configured" if reviewer["endpoint_configured"] else "missing or invalid"
            lines.append(f"    {reviewer['endpoint_env']}: {setting}")
    for reviewer in payload.get("local_reviewers", []):
        address = reviewer.get("address") or "invalid loopback address"
        lines.append(f"  {reviewer['provider']}: {address}; local server unchecked")
    if payload.get("note"):
        lines.append(payload["note"])
    return lines


def _provider_review(payload: dict[str, Any]) -> list[str]:
    """One provider's review, from its request to its output."""
    transport = payload.get("transport")
    model_default = {"api": "required", "local": "required", "adapter": "adapter default"}.get(transport, "native default")
    lines = [f"{_policy.PRODUCT} PROVIDER REVIEW", f"Request: {plain_status(payload.get('success'))}",
             f"Provider: {payload.get('provider')}",
             f"Requested model: {payload.get('requested_model') or model_default}",
             f"Observed models: {', '.join(payload.get('observed_models') or []) or 'unreported'}",
             f"Model identity: {payload.get('model_identity', 'unreported')}"]
    if transport:
        lines.append(f"Transport: {transport}")
    for key, label in (("failure_kind", "Failure"), ("recovery", "Recovery"), ("provider_error", "Provider error"),
                       ("termination_error", "Process cleanup")):
        if payload.get(key):
            lines.append(f"{label}: {payload[key]}")
    if payload.get("output"):
        lines.append(f"Review: {payload['output']}")
    if payload.get("login_argv"):
        lines.append(f"Login: {pretty_command(payload['login_argv'])}")
    return lines


def _update_check(payload: dict[str, Any]) -> list[str]:
    """What `update-check` found of the hosts' copies."""
    lines = [
        f"{_policy.PRODUCT} UPDATE CHECK",
        f"Status: {plain_status(payload.get('success'))}   Restart required: {payload.get('restart_required', False)}",
        f"Host: {payload.get('host')}",
        f"Codex config: {payload.get('config_path')}",
        f"Codex home: {payload.get('codex_home')}",
        f"Plugin root: {payload.get('plugin_root')}",
        f"Network policy: {payload.get('network_policy')}",
    ]
    cache = payload.get("cache") or {}
    if cache:
        lines.append(f"Codex cache: {cache.get('path')}   Current: {cache.get('current')}")
    config = payload.get("config") or {}
    if config:
        lines.append(f"Codex config current: {config.get('current')}")
    if isinstance(payload.get("claude"), dict):
        lines.append(_claude_plugin_line(payload["claude"]))
    lines.extend(_next_step_lines(payload))
    return lines


def _install(payload: dict[str, Any]) -> list[str]:
    """What an install or a self-update changed."""
    lines = [
        f"{_policy.PRODUCT} SELF UPDATE" if payload.get("operation") == "self-update" else f"{_policy.PRODUCT} INSTALL",
        f"Status: {plain_status(payload.get('success'))}   Changed: {payload.get('changed', False)}",
        f"Codex config: {payload.get('config_path')}",
        f"Codex home: {payload.get('codex_home')}",
        f"Plugin root: {payload.get('plugin_root')}",
        f"Plugin: {payload.get('plugin')}",
    ]
    cache = payload.get("cache") or {}
    if cache:
        lines.append(f"Codex cache: {cache.get('path')}   Changed: {cache.get('changed')}")
    verification = payload.get("verification") or {}
    if verification:
        lines.append(f"Verification: {verification.get('status')}")
    if payload.get("backup_path"):
        lines.append(f"Backup: {payload.get('backup_path')}")
    if payload.get("dry_run"):
        lines.append("Mode: dry run")
    lines.extend(_next_step_lines(payload))
    return lines


def _score(payload: dict[str, Any]) -> list[str]:
    """A plan's score."""
    lines = [
        f"{_policy.PRODUCT} SCORE",
        f"Status: {plain_status(payload.get('success'))}   Score: {payload.get('forge_score')}   Grade: {payload.get('grade', 'n/a')}",
        f"Planning dir: {payload.get('planning_dir')}",
    ]
    components = payload.get("components") or {}
    if components:
        lines.append("Components:")
        lines.extend(f"  - {key}: {value}" for key, value in components.items())
    return lines


def _commands(payload: dict[str, Any]) -> list[str]:
    """The list of commands, by phase."""
    phase_filter = payload.get("phase_filter") or "all"
    lines = [
        f"{_policy.PRODUCT} COMMANDS",
        f"Phase: {phase_filter}",
        *([f"Examples start with: {payload['examples_start_with']}"] if payload.get("examples_start_with") else []),
    ]
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in payload.get("commands", []):
        grouped.setdefault(str(item.get("phase", "utility")), []).append(item)
    for phase in sorted(grouped):
        lines.append("")
        lines.append(phase.upper())
        for item in grouped[phase]:
            aliases = item.get("aliases") or []
            alias_text = f" (aliases: {', '.join(aliases)})" if aliases else ""
            lines.append(f"  - {item.get('name')}{alias_text}: {item.get('summary', '')}")
            lines.extend(f"      {example}" for example in item.get("examples", []))
    return lines


def _gate(payload: dict[str, Any]) -> list[str]:
    """A quality gate, whose findings follow under the workflow's details."""
    lines = _quality_heading(payload)
    if isinstance(payload.get("claude_plugin"), dict):
        lines.extend([f"Host: {payload.get('host')}", _claude_plugin_line(payload["claude_plugin"]),
                      *_next_step_lines(payload)])
    return lines


def _release_check(payload: dict[str, Any]) -> list[str]:
    """What each command of the release check answered."""
    lines = [
        f"{_policy.PRODUCT} RELEASE CHECK",
        f"Status: {plain_status(payload.get('success'))}",
        f"Plugin root: {payload.get('plugin_root')}",
        "Commands:",
    ]
    for result in payload.get("results", []):
        lines.append(f"  [{plain_status(result.get('returncode') == 0)}] {result.get('command')}")
    return lines


def _review_findings(payload: dict[str, Any]) -> list[str]:
    """What `review-findings` checked or confirmed."""
    lines = [f"{_policy.PRODUCT} REVIEW FINDINGS", f"Status: {plain_status(payload.get('success'))}",
             f"Fix loop: {', '.join(payload['fix_loop']) or 'none'}"]
    lines += [f"{status.capitalize()}: {', '.join(payload[status])}" for status in ("supported", "confirmed")
              if isinstance(payload.get(status), list) and payload[status]]
    lines += [f"Unsupported {item['id']}: {', '.join(item['reasons'])}: {item['summary']}"
              for item in payload.get("unsupported") or []]
    if payload.get("finding"):
        lines.append(f"Finding {payload['finding']}: {payload.get('status')} after a check that "
                     f"{payload.get('outcome')} with exit code {payload.get('exit_code')}")
        lines += ["Check output:", *(f"  {line}" for line in payload["output_tail"])] if payload.get("output_tail") else []
    if payload.get("unread_items"):
        lines.append(str(payload["unread_items"]))
    if payload.get("record_path"):
        lines.append(f"Record path: {payload['record_path']}")
    return lines


def _exhibit(payload: dict[str, Any]) -> list[str]:
    """The runtime exhibit that `usertest-exhibit` recorded."""
    item = payload["exhibit"]
    return [f"{_policy.PRODUCT} RUNTIME EXHIBIT", f"Status: {plain_status(payload.get('success'))}",
            (f"Exhibit {item.get('id')}: {item.get('name')} ({item.get('kind')}) for "
             f"{', '.join(item.get('requirements') or [])} at commit {str(item.get('commit'))[:12]}"),
            f"Record path: {payload.get('record_path')}", str(payload.get("note", ""))]


def _review_packet(payload: dict[str, Any]) -> list[str]:
    """The packet that `review-packet` wrote, and its bundle."""
    lines = [f"{_policy.PRODUCT} REVIEW PACKET", f"Status: {plain_status(payload.get('success'))}",
             f"Packet: {payload['packet_path']}"]
    if payload.get("exhibits_not_here"):
        lines.append(f"Exhibits not here: {', '.join(payload['exhibits_not_here'])}")
    if isinstance(bundle := payload.get("bundle"), dict):
        lines += [f"Bundle: {bundle.get('path')} ({plural(len(bundle.get('exhibits') or []), 'exhibit')})",
                  f"Unscanned: {', '.join(bundle.get('unscanned') or []) or 'none'}", str(bundle.get("note", ""))]
    return lines


def _status(payload: dict[str, Any]) -> list[str]:
    """`status`, and any other answer that leads with a next action."""
    lines = [
        f"{_policy.PRODUCT} STATUS",
        f"Status: {plain_status(payload.get('success'))}",
    ]
    if payload.get("planning_dir"):
        lines.append(f"Planning dir: {payload['planning_dir']}")
    progress = payload.get("section_progress", {})
    if progress:
        if payload.get("scaffold_unfinished"):
            lines.extend(["Plan: DRAFT", f"Section files: {progress.get('progress', 'n/a')} present"])
        else:
            lines.append(f"Sections: {progress.get('progress', 'n/a')} ({progress.get('state', 'unknown')})")
    return lines


def _other(payload: dict[str, Any]) -> list[str]:
    """Any other result. A refusal lists what to act on, such as dirty paths or sections still to record."""
    lines = [_policy.PRODUCT, f"Status: {plain_status(payload.get('success', True))}"]
    for key in ("planning_dir", "output", "state_path", "path", "record_path", "paths", "remaining_sections",
                "pending_sections"):
        if value := payload.get(key):
            shown = ", ".join(map(str, value)) if isinstance(value, list) else value
            lines.append(f"{key.replace('_', ' ').title()}: {shown}")
    return lines


# How each kind of result reads, told by the keys only it has; the first that fits.
KINDS: tuple[tuple[Callable[[dict[str, Any]], bool], Callable[[dict[str, Any]], list[str]]], ...] = (
    (lambda result: {"phase", "stage", "gates"}.issubset(result), format_flight),
    (lambda result: "packages" in result and "ready" in result, _mutation_tools),
    (lambda result: isinstance(result.get("providers"), list), _reviewers),
    (lambda result: result.get("schema") == "forge-provider-review-v1", _provider_review),
    (lambda result: result.get("operation") == "update-check", _update_check),
    (lambda result: result.get("operation") in {"install-codex", "self-update"}, _install),
    (lambda result: "forge_score" in result, _score),
    (lambda result: isinstance(result.get("commands"), list), _commands),
    (lambda result: "gate" in result, _gate),
    (lambda result: "results" in result and "plugin_root" in result, _release_check),
    (lambda result: "statement_path" in result or "statements" in result, format_attestation),
    (lambda result: result.get("mode") == "state-first", format_state_first),
    (lambda result: result.get("mode") == "direct", format_direct),
    (lambda result: any(key in result for key in ("preflight", "postflight", "resume_label", "next_section")), format_setup),
    (lambda result: "fix_loop" in result, _review_findings),
    (lambda result: isinstance(result.get("exhibit"), dict), _exhibit),
    (lambda result: "packet_path" in result, _review_packet),
    (lambda result: "next_action" in result, _status),
)


def format_pretty(payload: dict[str, Any]) -> str:
    words = next((words for fits, words in KINDS if fits(payload)), _other)
    lines = words(payload)
    if words is format_attestation:
        # Each statement's problems are listed under it; diagnostics keep only the command's own refusal.
        payload = {key: value for key, value in payload.items() if key != "statements"}
    lines.extend(format_workflow_details(payload))
    lines.extend(format_usage(payload.get("usage")))
    if "required_words" in payload and "max_words" in payload:
        lines.append(f"Context words: {payload['required_words']} required; {payload['max_words']} budget")
    diagnostics = format_diagnostics(payload, "Findings" if words is _gate else "Diagnostics")
    lines.extend(diagnostics or (["Findings: none"] if words is _gate else []))
    if gaps := payload.get("coverage_gaps"):
        lines.append("Missing requirement coverage:")
        lines.extend(f"  - {requirement}: {', '.join(missing)}"
                     for requirement, missing in gaps.items())
    if isinstance(payload.get("content"), str) and payload["content"]:
        lines.extend(["", payload["content"].rstrip()])
    if payload.get("full_report"):
        lines.append(f"Full report: {payload['full_report']}")
    if payload.get("full_report_error"):
        lines.append(payload["full_report_error"])
    return "\n".join(lines)
