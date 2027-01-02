"""Mutation gate over changed lines: Python, Stryker for Vitest, or an existing tool's report.

The plan's verified seal supplies the base commit and threshold, never the gate's command
line. Every run uses a copy of the target, so mutants never touch the real tree; the record
follows the review-map v1 shape (`forge-mutation-results`). Records are local evidence like
other receipts: the final gate, `mutation_gate`, regenerates built-in mutants and checks tool rows
against the current change, but cannot authenticate a forged tool report. `mutation_builtin` makes the
Python mutants, `mutation_reports` runs other tools and `project_copy` holds the copy.
"""

from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

from ..checks import mutable_inputs, verification
from ..core import managed_path, storage
from ..core.policy import PRODUCT
from ..core.throwaway import ThrowawayFolder
from . import mutation_plan, mutation_stryker, sealed, wrong_versions
from .changed_sources import changed_lines, line_ranges
from .mutation_builtin import run_builtin, select_mutants
from .mutation_gate import KIND, PASSING, mutation_receipt_path
from .mutation_reports import run_external
from .mutation_score import AUTOMATIC, DETECTED, UNDETECTED, gate_failure, score_mutants, score_packages, surviving
from .project_copy import check_kept_names, clean_environment, command_in_copy, copy_project, refuse_installed
from .proof_inputs import HAND_WRITTEN
from .sealed import SealError


def _automatic(copy: Path, target: Path, env: dict[str, str], argv: list[str], changed: dict[str, set[int]],
               args, wrong: list[dict], threshold: float) -> dict:
    if not any(Path(name).suffix.lower() in mutation_plan.TYPESCRIPT for name in changed):
        return run_builtin(copy, env, argv, changed, args.timeout, args.estimate, wrong)
    plan = mutation_plan.inspect_project(target, list(changed))
    packages = [row for row in plan["packages"] if row["language"] == "typescript"]
    if args.estimate:
        # No download, node or npm invocation, even if --allow-download is present.
        selection = select_mutants(copy, changed)
        return {**plan, "python_mutants": len(selection.chosen), "wrong_versions": len(wrong),
                "projected_seconds": None}
    mutation_stryker.link_packages(target, copy, packages)
    prepared = mutation_stryker.prepare(copy, packages, env, args.timeout, args.allow_download)
    # Preserve the caller's explicit baseline and the exact Python sample and wrong versions.
    result = run_builtin(copy, env, argv, changed, args.timeout, False, wrong)
    result["tool"] = "python+stryker" if any(name.endswith(".py") for name in changed) else "stryker-vitest"
    result["stryker"] = []
    unmutated = set(result["unmutated"])
    for row in prepared:
        package = Path(row["package"])
        folder = copy / package
        local = {Path(name).relative_to(package).as_posix(): changed[name] for name in row["files"]}
        ranges = [f"{name}:{start}-{end}" for name, lines in local.items() for start, end in line_ranges(lines)]
        for name in row["files"]:
            path = copy / name
            if (not managed_path.check_managed_path(copy, path, single_link=True)
                    or path.read_bytes() != (target / name).read_bytes()):
                raise SealError("mutation-stale", f"{name} changed in the copy before Stryker ran.")
        command, report = mutation_stryker.command(folder, row["command"], ranges)
        try:
            found = run_external(folder, {**env, "PWD": str(folder)}, command, report, local, args.timeout, False,
                                 stryker=True)
        except SealError as exc:
            exc.details["package"] = row["package"]
            raise
        for mutant in found["mutants"]:
            name = (package / mutant["path"]).as_posix()
            if mutant["status"] in DETECTED + UNDETECTED:
                unmutated.discard(name)
            result["mutants"].append({**mutant, "path": name, "id": f"S{len(result['mutants']) + 1:03d}"})
        result["available"] += found["available"]
        result["stryker"].append({key: row[key] for key in (
            "package", "source", "node_version", "vitest_version", "stryker_version", "runner_version")})
    result["unmutated"] = sorted(unmutated)
    return {**result, **score_packages(plan["packages"], result["mutants"], result["unmutated"], threshold)}


def run(args) -> int:
    def action() -> dict:
        planning, record, target = sealed._context(args)
        argv = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
        if not argv or not all(argv):
            raise ValueError("Pass the explicit test command (or mutation-tool command with --report) after --.")
        if args.report and args.allow_download:
            raise ValueError("--allow-download applies only to automatic Vitest runs, not --report.")
        if not 0 < args.timeout <= 86400:
            raise ValueError("Use a timeout from 1 to 86400 seconds.")
        check_kept_names(args.keep_env)
        started, started_at = time.monotonic(), storage.now_iso()
        with ThrowawayFolder(prefix=f"{PRODUCT}-mutation-") as temporary:
            copy = Path(temporary).resolve() / "target"
            with verification.verification_lock(planning):  # Runs happen in the copy, outside the lock.
                archive = sealed._revealed(planning, target, record)
                changed, generated = changed_lines(planning, target, archive)
                if args.report and wrong_versions.saved(planning):
                    raise SealError("mutation-wrong-version-invalid", "Wrong versions run only in the built-in gate; "
                                    f"drop --report or empty implementation/verification/{wrong_versions.FOLDER}/.",
                                    entry=wrong_versions.FOLDER)
                wrong = [] if args.report else wrong_versions.load(planning, target, changed)
                before = mutable_inputs.verification_snapshot(planning, target)
                notes = [] if args.estimate and args.report else copy_project(target, planning, copy)
            env, dropped, kept = clean_environment(copy, args.keep_env, target)
            command = command_in_copy(argv, copy, target)
            try:
                found = (run_external(copy, env, command, args.report, changed, args.timeout, args.estimate) if args.report
                         else _automatic(copy, target, env, command, changed, args, wrong, archive.threshold))
            except SealError as exc:
                exc.details.update({**({"copy_notes": notes} if notes else {}), **({"dropped_env": dropped} if dropped else {})})
                raise
            finally:  # More pressing than why the tests failed.
                refuse_installed(copy.parent, target)
        listed = {key: value for key, value in (("generated", generated), ("copy_notes", notes), ("dropped_env", dropped))
                  if value}
        if args.estimate:
            return {"success": True, "estimate": True, "base_commit": archive.base, "changed_files": list(changed),
                    **found, **listed}
        score = {} if found["tool"] in AUTOMATIC else score_mutants(found["mutants"], archive.threshold, found["unmutated"])
        receipt: dict = {"version": 1, "kind": KIND, "command": argv, **found, "commitment": record["commitment"],
                         "base_commit": archive.base, "threshold": archive.threshold,
                         **score, "started_at": started_at,
                         "completed_at": storage.now_iso(), "seconds": round(time.monotonic() - started, 3),
                         **({"generated": generated} if generated else {}), **({"kept_env": kept} if kept else {}),
                         "snapshot": before}
        path = mutation_receipt_path(planning)
        with verification.verification_lock(planning):
            if mutable_inputs.verification_snapshot(planning, target) != before:
                raise SealError("mutation-stale", "Code or plan changed during the mutation run; run it again.")
            verification.archive_receipts(planning, [path])
            storage.write_json(path, receipt)
        hand = Counter(row["status"] for row in receipt["mutants"] if row.get("origin") == HAND_WRITTEN)
        summary = {"receipt_path": str(path), **{key: receipt[key] for key in (
            "tool", "outcome", "score", "threshold", "counts", "available", "unmutated")},
            **{key: receipt[key] for key in ("packages", "stryker") if key in receipt},
            **({"hand_written": dict(sorted(hand.items()))} if hand else {}),
            "survivors": surviving(receipt["mutants"]), **listed}
        if receipt["outcome"] not in PASSING:
            failure = gate_failure(receipt)
            return {"success": False, "error_code": failure.code, "error": str(failure), **summary}
        return {"success": True, **summary}

    return sealed._respond(action)
