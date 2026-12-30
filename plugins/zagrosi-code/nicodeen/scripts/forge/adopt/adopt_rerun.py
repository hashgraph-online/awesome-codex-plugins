"""Run the tests of an adopted area again, as `project-reverify` does for a unit with a plan."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..checks import mutable_inputs as _mutable_inputs
from ..overnight import unattended as _unattended
from ..project import ledger as _ledger
from ..project import project_reverify as _project_reverify
from ..project import unit_evidence as _unit_evidence
from ..testing import sealed as _sealed
from . import adopt_ledger as _adopt_ledger
from . import adopt_proof as _proof
from . import observed as _observed


def _runs(unit: _unit_evidence.Unit, split: str, asked: list[str], saved: dict[str, Any]) -> list[dict[str, Any]]:
    """The recorded test command of each requirement that a rerun can settle, or of those asked for."""
    if unknown := [own for own in asked if own not in unit.sections]:
        raise ValueError(f"{split} has no entry for {', '.join(unknown)}.")
    names = list(dict.fromkeys(asked)) or [own for own, entry in unit.sections.items() if entry["rerun"]]
    if changed := [own for own in names if unit.sections[own]["state"] == "stale" and not unit.sections[own]["rerun"]]:
        raise ValueError(f"No rerun can settle it: {_adopt_ledger.changed_action(split, unit.sections, changed)}.")
    if unproven := [own for own in names if "proof" not in saved["requirements"].get(own, {})]:
        raise ValueError(f"No test command is recorded for {', '.join(unproven)}: name a test as its proof, then run adopt prove.")
    return [{"section": own, "target_dir": str(unit.adopted), "checks": [saved["requirements"][own]["proof"]["argv"]], "keep_env": saved["requirements"][own]["proof"].get("keep_env", [])}
            for own in names]


def _again(project: Path, split: str, runs: list[dict[str, Any]], budget: float) -> tuple[list[dict[str, Any]], str]:
    """Prove each requirement again, those that share a command in one copy, and say what comes next."""
    reported, step = [], ""
    for argv, keep in dict.fromkeys((tuple(run["checks"][0]), tuple(run["keep_env"])) for run in runs):
        _unattended.check_command(list(argv), Path(runs[0]["target_dir"]))  # It comes from a record, which a session can write.
        names = [run["section"] for run in runs if (tuple(run["checks"][0]), tuple(run["keep_env"])) == (argv, keep)]
        try:
            report = _proof.prove(Path(runs[0]["target_dir"]), str(project), split, [], list(argv), budget, list(keep), names)
        except _sealed.SealError as error:
            failed = error.code == "tests-fail-already"
            reported += [{"section": own, "outcome": "failed" if failed else "no_verdict", "checks": [], "error": str(error)} for own in names]
            step = step or ("" if failed else f"{error} Then rerun project-reverify")
            continue
        except _proof.TROUBLE as error:
            reported += [{"section": own, "outcome": "no_verdict", "checks": [], "error": str(error)} for own in names]
            step = step or f"{error} Then rerun project-reverify"
            continue
        rows, left = report["requirements"], report["left"]
        for own in names:
            if (state := rows.get(own, {}).get("state")) in _observed.RAN:
                reported.append({"section": own, "outcome": "passed", "checks": []})
            elif state == "failing":
                reported.append({"section": own, "outcome": "failed", "checks": [], "error": rows[own]["why"][0]})
            elif own in left:  # The ledger says what to do about its changed code.
                reported.append({"section": own, "outcome": "changed", "checks": [], "error": left[own]})
            else:
                reported.append({"section": own, "outcome": "no_verdict", "checks": [], "error": "; ".join(rows[own]["why"]) if own in rows else "the time was up"})
                step = step or report["next_action"].rstrip(".")
    return reported, step


def _area(args: Any, project: Path, unit: _unit_evidence.Unit) -> tuple[dict[str, Any], int]:
    """`project-reverify` for an adopted area: list its recorded test commands, then run them once they are approved."""
    split = args.unit
    runs = _runs(unit, split, args.section, _observed.load(project / split))
    digest = _mutable_inputs.digest({"unit": split, "runs": runs})
    if runs and (args.approve or "").lower() != digest:
        return _project_reverify._approval(args, project, unit, runs, digest), 1
    reported, step = _again(project, split, runs, args.timeout)
    view = _ledger.project_ledger(project)
    unproven = [f"{entry['section']} {entry['outcome']}" for entry in reported if entry["outcome"] != "passed"]
    after = {"next_action": step} if step else {key: view[key] for key in ("next_action", "next_command") if key in view}
    if not runs:
        after["next_action"] = f"nothing to re-verify: no requirement of {split} waits for its tests alone; next, {after['next_action']}"
    return {"success": not unproven, "mode": _ledger.MODE, "planning_dir": str(project), "unit": split, "sections": reported,
            "requirements": [row for row in view["ledger"]["requirements"] if row["unit"] == split],
            **({"error": f"Re-verification of {split} did not pass: {', '.join(unproven)}."} if unproven else {}), **after}, 1 if unproven else 0


def run(args: Any) -> int:
    """`project-reverify`: the ledger reads the unit and reruns a planned one itself."""
    return _project_reverify.reverify(args, _area)
