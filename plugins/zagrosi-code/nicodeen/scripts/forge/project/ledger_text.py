"""How `--pretty` shows a project's status and a rerun of its checks."""

from __future__ import annotations

from collections import Counter
from typing import Any

from ..checks import verification
from ..core import readable_run, wording

APPROVAL = "reverify-approval-needed"
TAIL_LINES = 5  # Of each output stream of a check that did not pass, in --pretty.
SHOWN = 2  # Reasons why an adopted requirement is not verified, in --pretty.


def status_text(payload: dict[str, Any]) -> list[str]:
    """`status --pretty` for a project: one line per unit and per requirement, then the next action."""
    ledger = payload["ledger"]
    lines = [f"Project ledger · {payload['planning_dir']}", *(payload.get("issues") or {}).get("says", [])]
    verified = Counter(row["unit"] for row in ledger["requirements"] if row["state"] == "verified")
    for unit in ledger["units"]:
        after = f" · after {', '.join(unit['depends_on'])}" if unit["depends_on"] else ""
        state_text = unit["state"] + (" (final suite passed)" if unit.get("finished") else " (adopted)" if unit.get("adopted") else "")
        if unit.get("adopted") and unit["state"] == "done":  # Its list is, whatever is proven.
            state_text = f"listed, {verified[unit['unit']]} of {len(unit['requirements'])} verified (adopted)"
        if unit.get("odd"):
            state_text += f", odd behavior waits for the user in {wording.plural(unit['odd'], 'row')}"
        lines.append(f"Unit {unit['unit']} · {state_text} · {', '.join(unit['requirements']) or 'no requirements'}{after}")
    for row in ledger["requirements"]:
        errors = [error for entry in row["sections"]
                  if (error := entry.get("error") or entry.get("reverification", {}).get("error"))]
        failed = [f"{entry['section']} {_verdict(check)}" for entry in row["sections"]
                  for check in entry.get("reverification", {}).get("checks", [])]
        why = [reason for entry in row["sections"] for reason in entry.get("why", [])]  # Of an adopted requirement.
        why[SHOWN:] = [f"and {len(why) - SHOWN} more"] if len(why) > SHOWN else []
        changed = [f"changed: {', '.join(row['stale_files'])}"] if row.get("stale_files") and not why else []
        detail = "".join(f" · {part}" for part in ("; ".join(failed), *changed, "; ".join([*errors, *why])) if part)
        if "change" in row:
            affects = row["affects"]
            lines.extend(_reworded(f"{row['id']} · {row['unit']}", row["change"], detail))
            if reached := [*affects["files"], *affects["tests"], *(f"unit {unit}" for unit in affects["units"])]:
                lines.append(f"  affects: {', '.join(reached)}")
            continue
        lines.append(f"{row['id']} · {row['unit'] or 'no unit'} · {row['state']}{detail}")
    for change in ledger.get("brief_changes", []):
        lines.extend(_reworded("No requirement", change))
    lines.extend(f"Finding: {item['severity']} {item['code']} · {item['message']}" for item in ledger["findings"])
    return closing_lines(lines, payload)


def _reworded(what: str, change: dict[str, Any], detail: str = "") -> list[str]:
    state_text = "changed (respecified)" if change.get("respecified") else "changed"
    return [f"{what} · {state_text} · {change['source']} · {change['code']}{detail}",
            *(f"  {key}: {change[key]}" for key in ("was", "now") if key in change)]


def rerun_text(payload: dict[str, Any]) -> list[str]:
    """`project-reverify --pretty`: every check a listing asks to approve, in full, or each section's rerun."""
    approval = payload.get("error_code") == APPROVAL
    lines = [f"Project re-verification · {payload['unit']}" + (" · approval needed" if approval else "")]
    for run in payload.get("runs", []):
        reason = payload.get("reasons", {}).get(run["section"], {})
        files = f": {', '.join(reason['stale_files'])}" if reason.get("stale_files") else ""
        why = f" · {reason['state']}{files}" if reason.get("state") else ""
        lines.append(f"{run['section']}{why} · in {run['target_dir']}" + ("" if run["checks"] else " · nothing reruns"))
        lines.extend(f"  {wording.pretty_command(argv)}" for argv in run["checks"])
    for entry in payload.get("sections", []):
        changed = f" · changed: {', '.join(entry['changed_files'])}" if entry.get("changed_files") else ""
        lines.append(f"{entry['section']} · {entry['outcome']}{changed}")
        if entry.get("record_changed"):
            lines.append("  Its completion record changed during the run.")
        if entry.get("shared_with"):
            lines.append(f"  Its checks ran for {', '.join(entry['shared_with'])} too, whose files moved.")
        if entry.get("error"):
            lines.append(f"  {entry['error']}")
        for check in entry["checks"]:
            lines.append(f"  {wording.pretty_command(check['command'])} · {_verdict(check)}")
            lines.extend(f"    {line}" for key in ("stderr_tail", "stdout_tail")
                         for line in str(check.get(key) or "").splitlines()[-TAIL_LINES:])
        if entry.get("record_path"):
            lines.append(f"  Record: {entry['record_path']}")
    lines.extend(f"{row['id']} · {row['state']}" for row in payload.get("requirements", []))
    if approval:
        lines.append(f"Checks digest: {payload['checks_sha256']}")
    if payload.get("error"):
        lines.append(f"{'Approval' if approval else 'Error'}: {payload['error']}")
    return closing_lines(lines, payload)


def _verdict(check: dict[str, Any]) -> str:
    """A rerun check's outcome as --pretty shows it: a run that is no verdict is named as such."""
    code = check.get("exit_code")
    if check["outcome"] == "passed":
        return "passed"
    if reason := verification.no_verdict(check):
        return f"no verdict (exit {code}: {reason})"
    return check["outcome"] if code is None else f"{check['outcome']} (exit {code})"


def closing_lines(lines: list[str], payload: dict[str, Any]) -> list[str]:
    """The next step and usage, with any line that would not print as itself shown escaped."""
    if payload.get("next_action"):
        lines.append(f"Next action: {payload['next_action']}")
    if payload.get("next_command"):
        lines.append(f"Next command: {payload['next_command']}")
    lines.extend(readable_run.format_usage(payload.get("usage")))
    return wording.printable_lines(lines)
