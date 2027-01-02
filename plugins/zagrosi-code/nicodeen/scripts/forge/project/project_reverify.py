"""`project-reverify`: list a unit's recorded checks, rerun them once approved, and keep a record for each section."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..checks import mutable_inputs, verification
from ..checks.moved_commands import led
from ..core import output, storage, wording
from ..core.command_args import command
from ..implement import state
from ..implement.status import with_debug
from . import journeys, projects
from .ledger import MODE, project_ledger
from .ledger_steps import failing_step, is_rerunnable, lapsed_step, restore_step
from .ledger_text import APPROVAL, rerun_text
from .unit_evidence import Unit, has_replaceable_record, hashed_files, ledger_folder, read_unit, reverification_path

DIGEST = re.compile(r"[0-9a-f]{64}")  # A listing's checks_sha256.


def _eligible(project_dir: Path, split: str, adopted: bool = False) -> Unit:
    unit = read_unit(project_dir / split, adopted)
    if unit.state == "untracked":
        raise ValueError(f"{split} is a Direct or state-first unit, whose evidence covers the whole tree: rerun its "
                         "checks through its own status.")
    if unit.state not in {"building", "finishing", "done"}:
        detail = f"{unit.state}: {unit.error}" if unit.error else unit.state
        raise ValueError(f"{split} has no section records to re-verify ({detail}).")
    return unit


def _checks(unit_dir: Path, name: str, record: dict[str, Any]) -> list[list[str]]:
    """A section's recorded checks: its completion receipt's captured command, then each acceptance journey it
    recorded, as they run in the checkout that holds the unit. Evidence recorded as attestation or inspection has none."""
    result = record.get("verification_result")
    if not isinstance(result, dict) or result.get("source") != "captured":
        return []
    cases = journeys.for_section(unit_dir, name) if record.get("journeys") else {}
    moved, target = mutable_inputs.recorded_move(unit_dir, record), record["input_snapshot"]["target_dir"]
    checks: list[list[str]] = []
    for argv in (result.get("command"), *(cases.get(case, {}).get("argv") for case in record.get("journeys") or {})):
        if not (isinstance(argv, list) and verification.is_argv(argv)):
            raise ValueError(f"{name}'s record names a check that is not an argument list: {argv!r}")
        argv = led(argv, moved, target)
        if argv not in checks:
            checks.append(argv)
    return checks


def _bound(unit_dir: Path, name: str, record: dict[str, Any]) -> str:
    """The target a rerun checks, in the checkout that holds the unit; only a record that hashed its files names one."""
    if hashed_files(record) is None:
        raise ValueError(f"{name} hashed no files when it was recorded: record it again to bind its evidence.")
    target, sure = mutable_inputs.recorded_target(unit_dir, record)
    if not sure:
        raise ValueError(f"{name} cannot be re-verified here: only its unchanged files show where they are now, so a rerun "
                         "might check others. Record it again to run its checks.")
    return str(target)


def _runs(unit_dir: Path, names: list[str], records: dict[str, Any]) -> list[dict[str, Any]]:
    """What each section's rerun runs, as the listing shows it and its approval digest binds it."""
    return [{"section": name, "record_digest": mutable_inputs.digest(records[name]),
             "target_dir": _bound(unit_dir, name, records[name]), "checks": _checks(unit_dir, name, records[name])}
            for name in names]


def _observed(unit_dir: Path, runs: list[dict[str, Any]], records: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Each rerun section's evidence as it stands before anything runs. Evidence that cannot be read, or a record path
    no rerun can write, stops the whole rerun before it starts."""
    before = {}
    for run in runs:
        if not run["checks"]:
            continue
        name = run["section"]
        _, recorded = hashed_files(records[name])
        try:
            has_replaceable_record(unit_dir, name)
            before[name] = mutable_inputs.code_observations(Path(run["target_dir"]), recorded)
        except (OSError, ValueError) as exc:
            raise ValueError(f"{name} cannot be re-verified, so nothing ran: {exc}. Repair that first.") from None
    return before


def _prepare(unit_dir: Path, names: list[str]) -> None:
    """Before any check runs: the ledger folder, which Git never lists, and a copy in history of each record the rerun
    may replace. Whatever stops either stops the rerun before it starts."""
    folder = ledger_folder(unit_dir)
    try:
        storage.ignored_folder(str(folder.parent), folder.name)
        verification.archive_receipts(unit_dir, [reverification_path(unit_dir, name) for name in names])
    except (OSError, ValueError) as exc:
        raise ValueError(f"Re-verification records cannot be kept, so nothing ran: {exc}") from None


def _moved(target: str, before: dict[str, Any]) -> tuple[list[str], str | None]:
    """The files that differ from what they were before the run; every one, with the error, when they cannot be read."""
    try:
        after = mutable_inputs.code_observations(Path(target), before)
    except (OSError, ValueError) as exc:
        return sorted(before), str(exc)
    return sorted(path for path, value in before.items() if after.get(path) != value), None


def _summary(result: dict[str, Any]) -> dict[str, Any]:
    tails = () if result["outcome"] == "passed" else ("stdout_tail", "stderr_tail")
    return {key: result[key] for key in ("command", "outcome", "exit_code", "seconds", "run_id", "tests", *tails) if key in result}


def _outcome(checks: list[dict[str, Any]]) -> str:
    """A rerun's outcome: a timeout or a check's own failure decides it, while a run that is no verdict, such as a
    program that never started or a filter that matches no test, proves nothing either way."""
    for outcome in ("timed_out", "failed"):
        if any(check["outcome"] == outcome and not verification.no_verdict(check) for check in checks):
            return outcome
    return "passed" if all(check["outcome"] == "passed" for check in checks) else "no_verdict"


def _drift(unit_dir: Path, runs: list[dict[str, Any]], before: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each section whose evidence or completion record moved while the checks ran, and how."""
    current = state.load_implementation_state(unit_dir).get("completed_sections", {})
    moved = {}
    for run in runs:
        if run["checks"]:
            files, error = _moved(run["target_dir"], before[run["section"]])
            record_moved = mutable_inputs.digest(current.get(run["section"])) != run["record_digest"]
            if files or record_moved:
                moved[run["section"]] = {"changed_files": files, **({"error": error} if error else {}),
                                         **({"record_changed": True} if record_moved else {})}
    return moved


def _rerun(unit_dir: Path, runs: list[dict[str, Any]], before: dict[str, dict[str, Any]],
           timeout: float) -> list[dict[str, Any]]:
    """Run each distinct check once, then keep a record for each section whose checks ran while every section that
    shares them held its evidence and record still."""
    keys = {run["section"]: [(run["target_dir"], tuple(argv)) for argv in run["checks"]] for run in runs}
    results: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}
    for run in runs:
        for key in keys[run["section"]]:
            if key not in results:
                results[key] = verification.run_check(list(key[1]), Path(key[0]), timeout)
    moved = _drift(unit_dir, runs, before)
    reported = []
    for run in runs:
        name = run["section"]
        if not run["checks"]:
            reported.append({"section": name, "outcome": "manual", "checks": [], "record_path": None})
            continue
        checks = [results[key] for key in keys[name]]
        entry = {"section": name, "checks": [_summary(check) for check in checks], "record_path": None}
        sharers = [other for other in moved
                   if other != name and moved[other]["changed_files"] and set(keys[other]) & set(keys[name])]
        if name in moved or sharers:  # A run another section's moving files fed proves nothing for either.
            files = sorted({path for other in (name, *sharers) for path in moved.get(other, {}).get("changed_files", [])})
            reported.append({**entry, **moved.get(name, {}), "outcome": "changed", "changed_files": files,
                             **({"shared_with": sharers} if sharers else {})})
            continue
        if (outcome := _outcome(checks)) == "no_verdict":
            reported.append({**entry, "outcome": outcome})
            continue
        path = reverification_path(unit_dir, name)  # `_prepare` archived the record it replaces.
        storage.write_json(path, {"version": 1, "section": name, "record_digest": run["record_digest"],
                                  "target_dir": run["target_dir"], "code": before[name], "checks": checks,
                                  "outcome": outcome, "completed_at": storage.now_iso()})
        reported.append({**entry, "outcome": outcome, "record_path": str(path)})
    return reported


def _approval(args, project_dir: Path, unit: Unit, runs: list[dict[str, Any]], digest: str) -> dict[str, Any]:
    """What the rerun would run and why, and the command that approves exactly these checks by their digest."""
    split = args.unit
    argv = command("project-reverify", "--planning-dir", str(project_dir), "--unit", split,
                   *(part for name in dict.fromkeys(args.section) for part in ("--section", name)),
                   "--timeout", f"{args.timeout:g}", "--approve", digest)
    if not args.approve:
        error = "Recorded checks never run unseen: check what these run, then run next_command."
    elif not DIGEST.fullmatch(args.approve.lower()):
        error = "--approve takes a listing's checks_sha256, 64 hex digits: check this listing, then run next_command."
    else:
        error = ("The approved digest does not match these checks: they changed since that listing, or the digest was "
                 "mistyped. Check this listing, then run next_command.")
    reasons = {run["section"]: {key: unit.sections[run["section"]][key] for key in ("state", "stale_files")
                                if key in unit.sections[run["section"]]} for run in runs}
    return {"success": False, "mode": MODE, "error_code": APPROVAL, "error": error, "unit": split,
            "checks_sha256": digest, "runs": runs, "reasons": reasons, "next_command": wording.shell_command(argv)}


def _rerun_action(project_dir: Path, split: str, reported: list[dict[str, Any]],
                  ledger: dict[str, Any]) -> tuple[str, str | None]:
    def named(*outcomes: str) -> list[dict[str, Any]]:
        return [entry for entry in reported if entry["outcome"] in outcomes]

    def listed(entries: list[dict[str, Any]]) -> str:
        return ", ".join(entry["section"] for entry in entries)

    status = wording.shell_command(command("status", "--path", str(project_dir / split)))
    again = wording.shell_command(command("project-reverify", "--planning-dir", str(project_dir), "--unit", split))
    if not reported:
        after = f"; next, {ledger['next_action']}" if ledger.get("next_action") else ""
        return f"nothing to re-verify: no section of {split} is failing or stale{after}", ledger.get("next_command")
    if failed := named("failed", "timed_out"):
        return failing_step(project_dir, split, listed(failed)), again
    if changed := named("changed"):
        files = sorted({path for entry in changed for path in entry["changed_files"]})
        moved = f"files changed while the checks ran ({', '.join(files)})" if files else "their records changed"
        return (f"rerun project-reverify once edits stop: {moved} for {split}'s {listed(changed)}; where a check writes "
                "those files itself, record its section again instead"), again
    if blind := named("no_verdict"):
        reasons = sorted({reason for entry in blind for check in entry["checks"]
                          if check["outcome"] != "passed" and (reason := verification.no_verdict(check))})
        return (f"rerun project-reverify once {split}'s checks can run, or record {listed(blind)} again with checks "
                f"that do: {listed(blind)} gave no verdict ({'; '.join(reasons)})"), again
    if manual := named("manual"):
        record, its = ("it", "its") if len(manual) == 1 else ("them", "their")
        return ((f"inspect {split}'s {listed(manual)} again and record {record}: {its} evidence was attested or "
                 "inspected, so nothing reruns"), status)
    return ledger["next_action"], ledger.get("next_command")


def _reverify(args, again: Callable[..., tuple[dict[str, Any], int]]) -> tuple[dict[str, Any], int]:
    project = storage.resolve_path(args.planning_dir)
    if not 0 < args.timeout <= 86400:
        raise ValueError("Use a timeout from 1 to 86400 seconds.")
    if not storage.has_record(project / "project-manifest.md"):
        raise ValueError(f"{project} holds no project-manifest.md: project-reverify re-verifies a project's units.")
    if session := projects.session_finding(project):
        raise ValueError(session.message)
    manifest = projects.read_manifest(project, [])
    split, unit_dir = args.unit, project / args.unit
    if split not in manifest.splits:
        raise ValueError(f"{split} is not a unit of {manifest.path}; its units: {', '.join(manifest.splits) or 'none'}.")
    # Before the lock, which writes into the unit's implementation folder.
    if (unit := _eligible(project, split, split in manifest.ownership.adopted)).adopted:
        return again(args, project, unit)
    with verification.verification_lock(unit_dir):
        unit = _eligible(project, split)
        recorded = [name for name, entry in unit.sections.items() if entry["status"] == "recorded"]
        for name in args.section:
            if name in recorded:
                continue
            entry = unit.sections.get(name)
            reason = (f"{name} is not a section of {split}" if entry is None else
                      restore_step(split, [name], entry["error"]).removesuffix(".") if "error" in entry else
                      f"{name}'s record no longer validates: record it again" if entry["status"] == "invalid" else
                      f"{name} has no section record yet ({entry['state']})")
            raise ValueError(f"{reason}. Only valid section records re-verify; {split}'s recorded sections: "
                             f"{', '.join(recorded) or 'none'}.")
        names = list(dict.fromkeys(args.section)) or [name for name, entry in unit.sections.items()
                                                      if is_rerunnable(entry)]
        if lapsed := [name for name, entry in unit.sections.items() if entry["state"] == "stale" and (
                "gone" in entry if name in names else not names)]:
            raise ValueError(f"Nothing can re-verify {', '.join(lapsed) if names else split}: {lapsed_step(split, unit, lapsed)}.")
        records = state.load_implementation_state(unit_dir).get("completed_sections", {})
        runs = _runs(unit_dir, names, records)
        before = _observed(unit_dir, runs, records)
        digest = mutable_inputs.digest({"unit": split, "runs": runs})
        if any(run["checks"] for run in runs) and (args.approve or "").lower() != digest:
            return _approval(args, project, unit, runs, digest), 1
        if before:
            _prepare(unit_dir, list(before))
        reported = _rerun(unit_dir, runs, before, args.timeout) if runs else []
    ledger = project_ledger(project)
    action, shown = _rerun_action(project, split, reported, ledger)
    unproven = [f"{entry['section']} {entry['outcome']}" for entry in reported if entry["outcome"] != "passed"]
    payload = {"success": not unproven, "mode": MODE, "planning_dir": str(project), "unit": split,
               "sections": reported, "requirements": [row for row in ledger["ledger"]["requirements"]
                                                      if row["unit"] == split],
               **({"error": f"Re-verification of {split} did not pass: {', '.join(unproven)}."} if unproven else {}),
               "next_action": action, **({"next_command": shown} if shown else {})}
    return with_debug(payload, project, True), 1 if unproven else 0


def reverify(args, again: Callable[..., tuple[dict[str, Any], int]]) -> int:
    """List a unit's recorded checks, then rerun them once their digest comes back approved. `again` does so for an
    adopted area."""
    try:
        payload, code = _reverify(args, again)
    except (OSError, ValueError) as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)
    return output.print_json(payload, code, text=rerun_text)
