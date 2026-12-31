"""The final gate's check of a saved mutation record: it belongs to the seal and to the change as it is now, and passed."""

from __future__ import annotations

import subprocess
from pathlib import Path

from ..checks import mutable_inputs
from ..core import managed_path, storage
from ..plan import gates
from . import mutation_plan, sealed, wrong_versions
from .changed_sources import changed_lines
from .mutants import BUILTIN
from .mutation_builtin import select_mutants, wrong_version_row
from .mutation_score import AUTOMATIC, DETECTED, STATUSES, UNDETECTED, gate_failure, score_mutants, score_packages
from .proof_inputs import HAND_WRITTEN
from .sealed import Archive, SealError

KIND = "forge-mutation-results"
PASSING = frozenset({"passed", "unscored"})


def mutation_receipt_path(planning: Path) -> Path:
    return sealed._receipt_path(planning, "mutation")


def _checked(receipt, record: dict, archive: Archive) -> dict:
    """A record of the review-map v1 shape whose seal binding and score match its mutants."""
    def row(item) -> bool:
        return (isinstance(item, dict) and all(isinstance(item.get(key), str) for key in ("path", "operator", "description"))
                and type(item.get("line")) is int and type(item.get("end_line")) is int and item.get("status") in STATUSES)

    if not isinstance(receipt, dict) or receipt.get("kind") != KIND or receipt.get("version") != 1:
        raise SealError("mutation-record-invalid", "The mutation record is not a forge-mutation-results record.")
    if [receipt.get("commitment"), receipt.get("base_commit"), receipt.get("threshold")] != [
            record["commitment"], archive.base, archive.threshold]:
        raise SealError("mutation-seal-mismatch", "The mutation record does not match the seal's commitment, base or threshold.")
    records, unmutated = receipt.get("mutants"), receipt.get("unmutated")
    if (not isinstance(records, list) or not all(map(row, records)) or not isinstance(receipt.get("tool"), str)
            or not isinstance(unmutated, list) or not all(isinstance(name, str) for name in unmutated)
            or receipt["tool"] not in AUTOMATIC and any(
                receipt.get(key) != value for key, value in score_mutants(records, archive.threshold, unmutated).items())):
        raise SealError("mutation-record-invalid", "The mutation record's mutants, counts, score or outcome do not agree.")
    return receipt


def _identity(path: str, mutant: dict) -> tuple:
    return path, mutant["line"], mutant.get("end_line"), mutant.get("operator"), mutant.get("description"), mutant.get("origin")


def _bound(receipt: dict, changed: dict[str, set[int]], target: Path, planning: Path) -> None:
    """The record covers the current change: built-in mutants, full files, considered lines and the saved wrong
    versions regenerate; tool rows sit on changed lines, claim no file or line without a mutant and stand in for no
    wrong version."""
    records = receipt["mutants"]
    if receipt["tool"] in AUTOMATIC:
        packages = mutation_plan.inspect_project(target, list(changed))["packages"]
        typescript = {name for row in packages if row["language"] == "typescript" for name in row["files"]}
        rows = [item for item in records if item["path"] in typescript and "origin" not in item]
        others = [item for item in records if item["path"] not in typescript or "origin" in item]
        scored = {item["path"] for item in rows if item["status"] in DETECTED + UNDETECTED}
        missed = sorted(set(receipt["unmutated"]) - typescript)
        expected = score_packages(packages, records, receipt["unmutated"], receipt["threshold"])
        if not typescript or records != others + rows or any(
                not 1 <= item["line"] <= item["end_line"]
                or not changed[item["path"]].intersection(range(item["line"], item["end_line"] + 1)) for item in rows):
            problem = "its TypeScript rows do not match the changed lines"
        elif receipt["unmutated"] != sorted([*missed, *(typescript - scored)]):
            problem = "its untested TypeScript files differ"
        elif any(receipt.get(key) != value for key, value in expected.items()):
            problem = "its per-package scores or outcomes differ"
        else:
            # The Python selection deliberately lists every TypeScript file as unmutated.
            return _bound({**receipt, "tool": BUILTIN, "mutants": others, "unmutated": sorted([*missed, *typescript])},
                          changed, target, planning)
    elif receipt["tool"] == BUILTIN:
        try:
            wrong = [(wrong_version_row(index, version), version["compiles"])
                     for index, version in enumerate(wrong_versions.load(planning, target, changed), 1)]
        except SealError as exc:
            raise SealError("mutation-record-invalid", f"The mutation record cannot match its wrong versions: {exc}",
                            **exc.details) from None
        selection = select_mutants(target, changed)
        hand = [item for item in records if item.get("origin") == HAND_WRITTEN]
        built = records[:len(records) - len(hand)]  # Hand-written rows come last and never change the built-in ones.
        if records[len(built):] != hand or len(hand) != len(wrong) or any(
                {key: item.get(key) for key in row} != row or (item["status"] == "error") == compiles
                for item, (row, compiles) in zip(hand, wrong, strict=True)):
            problem = "its hand-written mutants are not the wrong versions saved now"
        elif [_identity(name, mutant) for name, mutant in selection.chosen] != [
                _identity(item["path"], item) for item in built]:
            problem = "its mutants are not the ones the change gives"
        elif receipt["unmutated"] != selection.unmutated:
            problem = "its unmutated files differ"
        elif receipt.get("paths") != selection.paths:
            problem = "the files it marks mutated in full differ"
        elif receipt.get("lines") != selection.lines:
            problem = "the lines it marks as having every mutant run differ"
        else:
            problem = None
    else:
        problem = ("a tool report cannot stand in for the saved wrong versions" if wrong_versions.saved(planning) else
                   "a tool report claims files or lines without a mutant" if receipt.get("paths") != [] or "lines" in receipt
                   else "it names unmutated files outside the change" if not set(receipt["unmutated"]) <= set(changed)
                   else None if all("origin" not in item and item["path"] in changed and changed[item["path"]].intersection(
                       range(item["line"], item["end_line"] + 1)) for item in records)
                   else "a tool row sits off the changed lines or claims to be hand-written")
    if problem:
        raise SealError("mutation-record-invalid", f"The mutation record does not match the current change: {problem}. "
                        "Run mutation-gate again.")


def gate(planning: Path, target_dir=None) -> dict | None:
    """Final gate: a current mutation record bound to the seal and the change, passing or unscored."""
    try:
        record = sealed._record(planning)
        if record is None:
            return None
        target = sealed._target(planning, target_dir, record)
        archive = sealed._archive(target, record)
        path = mutation_receipt_path(planning)
        if not managed_path.check_managed_path(planning, path):
            raise SealError("mutation-missing", "Run mutation-gate over the changed lines after the sealed run.")
        receipt = _checked(storage.load_json(path), record, archive)
        if receipt.get("snapshot") != mutable_inputs.verification_snapshot(planning, target):
            raise SealError("mutation-stale", "Code or plan changed after the mutation gate; run it again.")
        changed, _ = changed_lines(planning, target, archive)
        if receipt["tool"] == BUILTIN and any(Path(name).suffix.lower() in mutation_plan.TYPESCRIPT for name in changed):
            raise SealError("mutation-stale", "This Python-only record omitted TypeScript. Run mutation-gate again.")
        _bound(receipt, changed, target, planning)
        if receipt["outcome"] not in PASSING:
            raise gate_failure(receipt)
        payload = {"success": True, "outcome": receipt["outcome"], "score": receipt["score"],
                   "threshold": receipt["threshold"], "receipt_path": str(path)}
    except SealError as exc:
        payload = {"success": False, "error_code": exc.code, "error": str(exc), **exc.details}
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        payload = {"success": False, "error_code": "mutation-check-failed", "error": str(exc)}
    return gates.direct_gate("mutation-score", payload["success"], payload)
