"""The `implement-verify` command: run a check of a section or the plan's full suite and keep a receipt of what it showed."""

from __future__ import annotations

import argparse
import shlex
import subprocess
from contextlib import nullcontext
from pathlib import Path

from ..core import command_args, output, storage, wording
from ..core.managed_path import check_managed_path
from ..implement import direct, state_first
from ..project import questions
from . import compatibility, mutable_inputs, run_counts, verification, verification_allowance


def _replaced(planning: Path, path: Path) -> dict:
    """The receipt that a new capture replaces, or an empty one when it cannot be read: archiving keeps its bytes."""
    try:
        receipt = storage.load_json(path) if check_managed_path(planning, path) else None
    except (OSError, ValueError):
        receipt = None
    return receipt if isinstance(receipt, dict) else {}


def _fewer_tests(result: dict, replaced: dict) -> str | None:
    """A note when a check ran fewer tests than its previous capture, as deleted or skipped ones leave it."""
    if not result.get("tests") or not replaced.get("tests") or replaced.get("command") != result["command"]:
        return None
    now, before = run_counts.executed(result["tests"]), run_counts.executed(replaced["tests"])
    return None if now >= before else (f"This check ran {wording.plural(now, 'test')}; its previous capture ran "
                                       f"{before}. Name the tests that are gone or skipped, and why.")


def implement_verify(args) -> int:
    planning = storage.resolve_path(args.planning_dir)

    journey = getattr(args, "journey", None)
    if direct.active(planning):
        return direct.redirect(planning)
    if state_first.active(planning):
        if journey is not None:
            return output.print_json({"success": False, "error": "Named acceptance journeys require a section contract."}, 1)
        return finish_state_first(args, planning)
    target = mutable_inputs.target_directory(planning, getattr(args, "target_dir", None))
    command = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
    try:
        if command and args.command_argv[:1] != ["--"]:
            raise ValueError("Separate the explicit verification command with --.")
        if not 0 < args.timeout <= 86400:
            raise ValueError("Verification timeout must be positive and at most 86400 seconds.")
        if bool(command) == bool(args.source):
            raise ValueError("Provide an explicit command after --, or --source attestation|inspection with --outcome and --evidence.")
        if command and (args.outcome or args.evidence):
            raise ValueError("Captured execution determines its own outcome; omit --outcome and --evidence.")
        if journey is not None and (not args.section or args.integration or args.stage or not command):
            raise ValueError("A journey needs one section and an explicit check command.")
        if getattr(args, "stage", None) and (not args.section or args.integration or not command):
            raise ValueError("Compatibility stages require --section and explicit argv; omit --integration and manual evidence.")
        total = getattr(args, "allowance_seconds", None)
        if total is not None and not command:
            raise ValueError("Verification allowance requires an explicit command; omit it for manual evidence.")
        from ..team import team_workflow

        team = team_workflow.guard(planning, target, None if args.integration else args.section)
        if team is not None and not team["success"]:
            return output.print_json({**team, "team": team}, 1)
        if args.section:
            compatibility.require_activation(planning, args.section)
        commit = getattr(args, "before", None)
        if commit is not None:
            from . import before_runs

            if not args.section or args.integration or journey is not None or not command or args.stage == "candidate":
                raise ValueError("--before needs --section and an explicit check, and goes with no option but --stage baseline.")
            result = before_runs.capture(planning, target, args.section, command, stage=args.stage, commit=commit or None,
                                         timeout=args.timeout, allowance_seconds=total)
            return output.print_json({**result, **({"team": team} if team is not None else {})}, 0 if result["success"] else 1)
        if getattr(args, "stage", None):
            result = compatibility.capture(planning, target, args.section, args.stage, command, args.timeout,
                                           allowance_seconds=total)
            return output.print_json({**result, **({"team": team} if team is not None else {})},
                                     0 if result["success"] else 1)
        with verification.verification_lock(planning):
            before = mutable_inputs.verification_snapshot(planning, target, args.section)
            path = verification.receipt_path(planning, args.section)
            receipts = {path: before}
            identity = {}
            if journey is not None:
                from ..project import journeys

                cases = journeys.for_section(planning, args.section)
                if journey not in cases or cases[journey]["argv"] != command:
                    raise ValueError("Journey ID and explicit command must match the section declaration.")
                receipts[journeys.receipt_path(planning, args.section, journey)] = before
                identity = {"journey": journey, "command": command}
            if command and args.section:
                from ..implement import carried

                if carried.finished(planning, args.section, target):  # So its failure would show nothing.
                    identity["finished"] = True
            if args.integration and args.section:
                receipts[verification.receipt_path(planning)] = {**before, "section": None}
            if command and verification.receipt_path(planning) in receipts:
                environment, declared = verification.integration_command(planning)
                if not verification.runs_declared_command(command, declared, environment):
                    raise ValueError(f"Integration verification must run the declared test_command {shlex.join(declared)}, "
                                     f"not {shlex.join(command)}." + (f" {verification.host_shell_inputs(environment)}" if environment else ""))
            allowance = verification_allowance.Allowance(planning, target, total) if command else None
            timeout = allowance.reserve(args.timeout) if allowance else args.timeout
            replaced = _replaced(planning, path)
            with allowance.preparation() if allowance else nullcontext():
                verification.archive_receipts(planning, receipts)
                for destination, snapshot in receipts.items():
                    storage.write_json(destination, {"version": 1, "source": "captured" if command else args.source,
                                                     "outcome": "pending", "snapshot": snapshot, **identity})
                if command:
                    mutable_inputs.prepared_contract(planning, target)
            if command:
                result = verification.run_check(command, target, timeout)
                try:
                    allowance.settle(result)
                except (OSError, ValueError) as exc:
                    result["error"] = str(exc)
                    if result["outcome"] == "passed":
                        result["outcome"] = "failed"
            else:
                result = {"source": args.source, "outcome": args.outcome,
                          "evidence": command_args.normalize_repeated(args.evidence)}
            result.update(version=1, completed_at=storage.now_iso(), snapshot=before, **identity)
            error, changed = verification.receipt_status(result, planning, target, args.section)
            if command and result["outcome"] == "failed" and not result.get("error"):
                drift, moved = verification.drift_error(result, planning, target, args.section)
                if drift:
                    result["error"], changed = drift, moved
            error = result.get("error") or error
            if error and result["outcome"] == "passed":
                result.update(outcome="failed", error=error)
            for destination, snapshot in receipts.items():
                storage.write_json(destination, {**result, "snapshot": snapshot})
            fewer = _fewer_tests(result, replaced)
        return output.print_json({"success": error is None, "receipt_path": str(path), "error": error,
                                  "changed_components": changed,
                                  "integration_receipt_path": str(verification.receipt_path(planning)) if args.integration or not args.section else None,
                                  "source": result["source"], "outcome": result["outcome"],
                                  **(allowance.report() if allowance else {}),
                                  **({"team": team} if team is not None else {}),
                                  **({"warnings": [fewer]} if fewer else {}),
                                  **verification.check_summary(result)},
                                 0 if error is None else 1)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)


def finish_state_first(args: argparse.Namespace, planning_dir: Path) -> int:
    """Capture the full suite, then run the structural postflight, in one call."""
    argv = state_first.after_separator(args.command_argv)
    if args.section or args.stage or args.integration or args.source or args.outcome or args.evidence:
        return state_first.failure(planning_dir, "state-first-finish", "State-first plans capture section checks with "
                                   "implement-progress --stage baseline or done; implement-verify takes only the full "
                                   "suite after --.")
    if args.command_argv[:1] != ["--"] or not argv:
        return state_first.failure(planning_dir, "state-first-finish", "Finish needs the full suite after --, e.g. "
                                   f"implement-verify --planning-dir {planning_dir} -- python -m pytest")
    if problem := state_first.timeout_problem(args.timeout):
        return state_first.failure(planning_dir, "state-first-finish", problem)
    if waits := questions.stopping(planning_dir):
        return state_first.failure(planning_dir, "state-first-waiting", f"The final suite waits: {waits}")
    try:
        with verification.verification_lock(planning_dir):
            status = state_first.load_status(planning_dir)
            target = state_first.target_dir(planning_dir, status)
            if args.target_dir and storage.resolve_path(args.target_dir) != target:
                return state_first.failure(planning_dir, "state-first-target",
                                           f"This plan targets {target}; omit --target-dir or pass it.")
            final, tails, tree = state_first.capture(planning_dir, target, argv, args.timeout, args.allowance_seconds)
            status["final"] = final
            state_first.write_status(planning_dir, status, tree)
            state_first.append_note(planning_dir, "plan", "finish", f"Full suite {final['outcome']}: {final['result']}")
    except TimeoutError as exc:
        return state_first.failure(planning_dir, "state-first-busy", state_first.busy_message(exc))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return state_first.failure(planning_dir, "state-first-finish", str(exc))
    report = state_first.postflight_report(planning_dir, "implement")
    success = final["outcome"] == "passed" and report["success"]
    payload = {"success": success, "mode": "state-first", "planning_dir": str(planning_dir), "final": final, **tails,
               "postflight": report}
    if success:
        from ..implement.usage import with_usage

        with_usage(payload, planning_dir, link=True)
    return output.print_json(payload, 0 if success else 1)
