"""How a run reads with --pretty: its sections, evidence, debug case, dependencies, usage and next action."""

from __future__ import annotations

from typing import Any

from . import policy as _policy
from .diagnostics import compatibility_history
from .wording import plain_status, plural, pretty_command


def format_dependency_awareness(result, *, scope: str | None = None) -> list[str]:
    """Render the supplied live projection; do not inspect boards or saved records."""
    awareness = result.get("dependency_awareness") if isinstance(result, dict) else None
    if not isinstance(awareness, dict) or awareness.get("status") not in {"observed", "partial", "unavailable"}:
        return []
    label = f"{scope} dependency awareness" if scope else "Dependency awareness"
    lines = [f"{label}: {awareness['status']} (advisory; declared inputs only)"]
    if awareness["status"] == "unavailable":
        reasons = {"offline": "Offline observation; dependency coverage was not checked.",
                   "protocol-v1": "Protocol v1 does not advertise declared inputs.",
                   "no-session": "No current task was selected for dependency observation."}
        if reason := reasons.get(awareness.get("reason")):
            lines.append(f"  {reason}")
        return lines
    for warning in awareness.get("warnings", []):
        peer = f"{warning['name']} ({warning['session_id']})"
        dependency, write = warning["dependency_path"], warning["write_path"]
        if warning["direction"] == "reads_peer_writes":
            line = f"  This task's input {dependency} overlaps {peer}'s reserved write {write}."
        else:
            line = f"  This task's reserved write {write} overlaps {peer}'s input {dependency}."
        lines.append(line + (" [stale reservation]" if warning["stale"] else ""))
        if warning["basis"] == "local_alias" and warning.get("alias_paths"):
            aliases = warning["alias_paths"]
            lines.append(f"    Local alias overlap: input {aliases['dependency']}; write {aliases['write']}.")
        elif warning["basis"] == "local_inode":
            lines.append("    Local inode match in this checkout.")
    unknown = awareness.get("unknown_sessions")
    if type(unknown) is int and unknown >= 0:
        lines.append(f"  Unknown or partial declarations: {unknown} session(s)")
    omitted = awareness.get("omitted_warnings")
    if type(omitted) is int and omitted > 0:
        lines.append(f"  Omitted warnings: {omitted}")
    issues = awareness.get("alias_issues") or {}
    count = issues.get("count")
    if type(count) is int and count > 0:
        lines.append(f"  Alias observations unavailable: {count}")
        if first := issues.get("first"):
            lines.append(f"    {first['session_id']}: {first['path']}")
        if count > 1:
            lines.append(f"    More alias issues: {count - 1}")
    return lines


def _format_context_attribution(payload: dict[str, Any]) -> list[str]:
    attribution = payload.get("context_attribution")
    if not isinstance(attribution, dict):
        return []
    parts = attribution.get("parts")
    if not isinstance(parts, list) or len(parts) > 5:
        return []
    lines = ["Required context contributors:"]
    for part in parts:
        if not isinstance(part, dict) or type(part.get("words")) is not int or part["words"] < 0:
            continue
        path = part.get("path")
        if path is not None and not isinstance(path, str):
            continue
        location = path if path is not None else "Packet heading"
        span = part.get("lines")
        if isinstance(span, list) and len(span) == 2 and all(type(line) is int for line in span):
            location += f":{span[0]}-{span[1]}"
        reason = part.get("reason")
        reason = f" ({reason.replace('_', ' ')})" if isinstance(reason, str) else ""
        lines.append(f"  - {plural(part['words'], 'word')}: {location}{reason}")
        cause = part.get("cause")
        if isinstance(cause, dict) and all(isinstance(cause.get(key), str) for key in ("origin", "link")):
            anchor = cause.get("anchor")
            selection = "whole file" if anchor is None else f"anchor: {anchor}"
            lines.append(f"    Observed link: {cause['origin']} -> {cause['link']} ({selection})")
    for label, key in (("Other required fragments", "omitted_parts"),
                       ("Other required words", "omitted_words"),
                       ("Reserved source-pointer words", "reserved_source_words")):
        value = attribution.get(key)
        if type(value) is int and value >= 0:
            lines.append(f"  {label}: {value}")
    return lines


def format_actions(payload: dict[str, Any]) -> list[str]:
    lines = []
    for label, key in (("Error", "error"), ("Next action", "next_action"), ("Record inputs", "record_inputs")):
        if payload.get(key):
            lines.append(f"{label}: {payload[key]}")
    packet = payload.get("packet") or {}
    error = packet.get("error")
    if error and not (isinstance(error, str) and any(
            isinstance(payload.get(key), str) and error in payload[key] for key in ("error", "next_action"))):
        lines.append(f"Context: {error}")
    lines.extend(_format_context_attribution(payload))
    lines.extend(_format_context_attribution(packet))
    if payload.get("next_command"):
        lines.append(f"Next command: {pretty_command(payload['next_command'])}")
    commands = payload.get("commands")
    if isinstance(commands, dict):
        lines.extend(f"  {name}: {pretty_command(argv)}" for name, argv in commands.items())
    return lines


def format_state_first(payload: dict[str, Any]) -> list[str]:
    lines = [f"{_policy.PRODUCT} STATE-FIRST", f"Status: {plain_status(payload.get('success'))}",
             f"Planning dir: {payload.get('planning_dir')}"]
    if payload.get("goal"):
        lines.append(f"Goal: {payload['goal']}")
    if problems := [*(payload.get("errors") or payload.get("plan_errors") or []),
                    *(f"{name} has no status" for name in payload.get("unsynced_sections") or []),
                    *(f"{name} is no longer in plan.md" for name in payload.get("orphaned_sections") or [])]:
        lines.append("Plan: needs repair")
        lines.extend(f"  - {problem}" for problem in problems)
    for item in payload.get("sections") or []:
        risk = f" (standard evidence: {'; '.join(item['risk'])})" if item.get("risk") else ""
        lines.append(f"  {item['section']}: {item.get('state') or 'no status'}{risk}")
    check = payload.get("last_verification")
    if check:
        unknown = "tree unknown" if "tree" in check else "reported"
        binding = {True: "current tree", False: "stale", None: unknown}[check.get("fresh")]
        lines.append(f"Last verification: {check.get('outcome', 'reported')} ({binding}) {check.get('result') or ''}".rstrip())
    changed = payload.get("changed_since_status") or {}
    if files := [name for key in ("changed", "added", "removed") for name in changed.get(key, [])]:
        lines.append(f"Changed since status: {', '.join(files)}")
    lines.extend(f"Note {note['heading'] or ''}: {note['text']}" for note in payload.get("notes") or [])
    if final := payload.get("final"):
        lines.append(f"Final suite: {final.get('outcome')} {final.get('result') or ''}".rstrip())
    if blocking := (payload.get("postflight") or {}).get("blocking_gates"):
        lines.append(f"Blocking: {', '.join(blocking)}")
    lines.extend(f"Warning: {warning}" for warning in payload.get("warnings") or [])
    return lines


def format_direct(payload: dict[str, Any]) -> list[str]:
    lines = [f"{_policy.PRODUCT} DIRECT", f"Status: {plain_status(payload.get('success'))}",
             f"Planning dir: {payload.get('planning_dir')}"]
    if payload.get("request"):
        lines.append(f"Request: {payload['request']}")
    if scope := payload.get("scope"):
        risky = f"; risk-term paths: {', '.join(scope['risky_paths'])}" if scope.get("risky_paths") else ""
        lines.append(f"Scope: {scope.get('lines')} of {scope.get('limit')} lines in {plural(len(scope.get('files') or []), 'file')}{risky}")
    for name, step in (payload.get("steps") or {}).items():
        if step:
            state = step.get("outcome") or "recorded"
            stale = " (stale)" if step.get("fresh") is False else ""
            lines.append(f"  {name}: {state}{stale} {step.get('result') or step.get('notes') or ''}".rstrip())
    lines.extend(f"Note {note['heading'] or ''}: {note['text']}" for note in payload.get("notes") or [])
    if blocking := (payload.get("postflight") or {}).get("blocking_gates"):
        lines.append(f"Blocking: {', '.join(blocking)}")
    lines.extend(f"Warning: {warning}" for warning in payload.get("warnings") or [])
    return lines


def unproven_summary(section: str, entry: dict[str, Any]) -> str:
    """One line: the section, its outcome and reason, then the requirement or failing check it cites."""
    evidence = entry.get("evidence") if isinstance(entry.get("evidence"), dict) else {}
    cited = [str(evidence["requirement"])] if evidence.get("requirement") else []
    receipt = evidence.get("receipt")
    if isinstance(receipt, dict):
        command = receipt.get("command")
        if not (isinstance(command, list) and all(isinstance(part, str) for part in command)):
            command = "check"
        verdict = (f"timed out after {receipt.get('seconds')} s" if receipt.get("outcome") == "timed_out"
                   else f"exited {receipt.get('exit_code')}")
        cited.append(f"`{pretty_command(command)}` {verdict}")
    return f"{section} {entry.get('outcome')}: {entry.get('reason')}" + (f" [{'; '.join(cited)}]" if cited else "")


def format_workflow_details(payload: dict[str, Any]) -> list[str]:
    # Unproven sections lead, so the reader sees what is not done before any progress.
    lines = [f"Unproven: {unproven_summary(section, entry)}" for section, entry in (payload.get("unproven_sections") or {}).items()]
    lines.extend(f"Recorded elsewhere, to prove here: {section} ({home})"
                 for section, home in (payload.get("carried_sections") or {}).items())
    lines.extend((payload.get("issues") or {}).get("says", []))
    if "recorded" in payload:
        lines.append(f"Recorded: {'yes' if payload['recorded'] else 'no'}")
    if payload.get("section"):
        lines.append(f"Section: {payload['section']}")
    history = compatibility_history(payload)
    if history:
        lines.append(f"Compatibility history: {len(history)} prior attempt(s) retained")
    admission = payload.get("admission")
    if isinstance(admission, dict):
        lines.append(f"Admission: {'READY' if admission.get('success') else 'BLOCKED'}")
        if admission.get("blocking_gates"):
            lines.append(f"Blocking: {', '.join(admission['blocking_gates'])}")
    resume = payload.get("resume") or {}
    if resume.get("stage"):
        lines.append(f"Checkpoint: {resume['stage']}")
    for label, key in (("Evidence current", "evidence_current"), ("Verification pending", "verification_pending")):
        if key in resume:
            lines.append(f"{label}: {'yes' if resume[key] else 'no'}")
    for label, key in (("Changed inputs", "changed_inputs"), ("Blocking", "blocking_gates")):
        if resume.get(key):
            lines.append(f"{label}: {', '.join(resume[key])}")
    if resume.get("notes"):
        lines.append(f"Notes: {resume['notes']}")
    lines.extend(format_dependency_awareness(payload.get("team"), scope="Current task"))
    lines.extend(format_actions(payload))
    if isinstance(payload.get("debug"), dict):
        lines.extend(format_debug(payload))
    # Only a next-section entry is a result; a recorded debug or state-first entry has no success of its own.
    entry = payload.get("entry")
    if isinstance(entry, dict) and "success" in entry:
        lines.append(f"Next entry: {'READY' if entry['success'] else 'BLOCKED'}")
        lines.extend(format_dependency_awareness(entry.get("team"), scope="Next entry"))
        lines.extend(format_actions(entry))
    return lines


def format_debug(payload: dict[str, Any]) -> list[str]:
    """The entry just recorded with what its run leaves unproven, the case's symptom and state or why its record is
    unreadable, and its next action unless the payload already leads with it."""
    debug, entry = payload["debug"], payload.get("entry")
    lines = []
    if isinstance(entry, dict) and "id" in entry and "success" not in entry:
        lines.append(f"Recorded: {entry['id']}" + (f" ({entry['outcome']})" if "outcome" in entry else ""))
        if isinstance(run := entry.get("run"), dict):
            lines.append(f"Run: {run.get('outcome')}, exit {run.get('exit_code')}")
        lines.extend(f"Warning: {warning}" for warning in payload.get("warnings") or [])
    symptom = debug.get("symptom") or {}
    lines.append(f"Debug case: {symptom['id']} ({debug['state']}): {symptom['text']}" if symptom
                 else f"Debug case: {debug['state']}")
    if debug.get("error"):
        lines.append(f"Debug record: {debug['error']}")
    if debug["next_action"] != payload.get("next_action"):
        lines.append(f"Debug next: {debug['next_action']}")
    return lines


def format_usage(usage: Any) -> list[str]:
    """Usage lines per stage, then budget warnings and notes on what could not be counted."""
    if not isinstance(usage, dict):
        return []
    rows = [f"{prefix}{item}" for key, prefix in (("lines", ""), ("warnings", "Warning: "), ("notes", "Note: "))
            if isinstance(usage.get(key), list) for item in usage[key]]
    return ["Usage:", *(f"  {row}" for row in rows)] if rows else []
