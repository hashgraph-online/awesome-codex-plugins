"""The findings and errors of a result, listed once each, and the summary of a failure whose full report goes to a file."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import policy as _policy
from . import session as _session


def pretty_findings(findings: list[dict[str, Any]], limit: int | None = 8) -> list[str]:
    lines: list[str] = []
    for item in findings[:limit]:
        location = f" - {item['path']}" if item.get("path") else ""
        message = f": {item['message']}" if item.get("message") else ""
        lines.append(f"  - {item.get('severity', 'unknown')}: {item.get('code', 'finding')}{message}{location}")
        for key in ("recommendation", "next_action", "next_command", "commands"):
            if item.get(key):
                lines.append(f"    {key}: {item[key]}")
    if limit is not None and len(findings) > limit:
        lines.append(f"  - ... {len(findings) - limit} more finding(s)")
    return lines


def _error_findings(payload: dict[str, Any]) -> list[dict[str, Any]]:
    errors = payload.get("errors", [])
    errors = errors if isinstance(errors, list) else [errors]
    errors = [*errors, payload.get("error")]
    if payload.get("success") is False:
        errors.append(payload.get("message"))
    context = {key: payload[key] for key in ("path", "recommendation", "next_action", "next_command", "commands") if key in payload}
    return [{"severity": "high", "code": payload.get("error_code", "gate-error"), "message": error, **context}
            for error in errors if isinstance(error, str) and error.strip()]


def compatibility_history(payload: dict[str, Any]) -> list[Any]:
    record = payload.get("record")
    compatibility = record.get("compatibility") if isinstance(record, dict) else None
    attempts = compatibility.get("prior_attempts") if isinstance(compatibility, dict) else None
    return attempts if isinstance(attempts, list) else []


def _current_diagnostics(payload: dict[str, Any]) -> dict[str, Any]:
    if not compatibility_history(payload):
        return payload
    record = payload["record"]
    return {**payload, "record": {**record, "compatibility": {
        **record["compatibility"], "prior_attempts": [],
    }}}


def format_diagnostics(payload: dict[str, Any], label: str) -> list[str]:
    """The findings and errors under a label, each once, without what `format_actions` has already said of them."""
    payload = _current_diagnostics(payload)
    pending, findings, errors = [payload], [], []
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            for key in ("findings", "diagnostics"):
                if isinstance(value.get(key), list):
                    findings.extend(value[key])
            errors.extend(_error_findings(value))
            pending.extend(reversed(list(value.values())))
        elif isinstance(value, list):
            pending.extend(reversed(value))
    unique = {json.dumps(item, sort_keys=True): item for item in findings}
    # A plain error can repeat a richer finding, but distinct paths/actions matter.
    contexts = {json.dumps({key: value for key, value in item.items() if key not in ("severity", "code")}, sort_keys=True)
                for item in findings}
    for error in errors:
        context = {key: value for key, value in error.items() if key not in ("severity", "code")}
        if error["code"] != "gate-error" or json.dumps(context, sort_keys=True) not in contexts:
            unique[json.dumps(error, sort_keys=True)] = error

    shown: dict[str, set[str]] = {}
    fields = {"message", "next_action", "next_command", "commands"}
    # A next-step entry or debug record is a dict; an error may name its entry, such as a file, as text.
    entry, debug = (item if isinstance(item := payload.get(key), dict) else {} for key in ("entry", "debug"))
    actions = [(payload, fields), (entry, fields), (debug, fields | {"path"})]
    # format_actions prints only the error from an embedded packet.
    actions.extend((action.get("packet") or {}, {"message"}) for action, _ in list(actions))
    for action, fields in actions:
        for finding in _error_findings({**action, "errors": [], "message": None}):
            shown.setdefault(json.dumps(finding, sort_keys=True), set()).update(fields)
    display = []
    for key, item in unique.items():
        if key in shown:
            item = {field: value for field, value in item.items() if field not in shown[key]}
            if item == {"severity": "high", "code": "gate-error"}:
                continue
        display.append(item)
    if not display:
        return []
    standalone_flight = {"phase", "stage", "gates"}.issubset(payload)
    full_output = (_session._CLI_CONTEXT.get() or {}).get("full_output")
    limit = 8 if payload.get("full_report") and not (standalone_flight or full_output) else None
    return [f"{label}:", *pretty_findings(display, limit=limit)]


def failure_summary(payload: dict[str, Any], *, pretty: bool = False) -> dict[str, Any]:
    """Deduplicate findings only after saving the complete machine report."""
    import tempfile

    report = None
    try:
        descriptor, name = tempfile.mkstemp(prefix=f"{_policy.PRODUCT}-report-", suffix=".json")
        report = Path(name)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
    except OSError:
        if report is not None:
            try:
                report.unlink(missing_ok=True)
            except OSError:
                pass
        return {**payload, "full_report_error": "Could not save the full report; all evidence is included inline."}
    diagnostics, indexes = [], {}

    def remember(finding):
        key = json.dumps(finding, sort_keys=True)
        if key not in indexes:
            indexes[key] = len(diagnostics)
            diagnostics.append(finding)
        return indexes[key]

    def gate_summary(gate):
        if gate.get("success") is not False or not isinstance(gate.get("payload"), dict):
            return gate
        body = gate["payload"]
        # Keep actions and operative scope inline, such as the sealed files to restore or the surviving mutants to
        # kill; derived metrics remain in the report.
        keep = {"error", "error_code", "errors", "message", "recommendation", "path", "files", "owned_paths",
                "content", "next_action", "next_command", "commands", "pending_sections", "unknown_predecessors",
                "incomplete_predecessors", "score", "forge_score", "finding_count", "finding_refs", "output",
                "edited", "extra", "copies", "survivors", "threshold", "unmutated"}
        summary = {key: value for key, value in body.items() if key in keep}
        pending, refs = [body], []
        while pending:
            item = pending.pop()
            if isinstance(item, dict):
                refs.extend(item.get("finding_refs", []))
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
        if refs:
            summary["finding_refs"] = sorted(set(refs))
        # Unknown non-quality failures retain their payload instead of guessing its schema.
        return {**gate, "payload": summary if refs else body}

    def compact(value):
        if isinstance(value, list):
            return [compact(item) for item in value]
        if not isinstance(value, dict):
            return value
        result = {key: compact(item) for key, item in value.items() if key != "findings"}
        if isinstance(value.get("findings"), list):
            result["finding_refs"] = list(dict.fromkeys(remember(finding) for finding in value["findings"]))
        elif "findings" in value:
            result["findings"] = value["findings"]
        for finding in _error_findings(value):
            result.setdefault("finding_refs", []).append(remember(finding))
        if isinstance(result.get("gates"), list):
            result["gates"] = [gate_summary(gate) for gate in result["gates"]]
        return result

    summary = compact(_current_diagnostics(payload) if pretty else payload)
    history = compatibility_history(payload) if pretty else []
    if history:
        # Keep the count/evidence, without promoting historical failures as current.
        summary["record"]["compatibility"]["prior_attempts"] = history
    return {**summary, "diagnostics": diagnostics, "full_report": str(report),
            "output_schema": "forge-flight-summary-v1"}
