"""Read an adopted area as the project ledger sees it: a unit whose sections are its requirements."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..core import wording as _wording
from ..core.command_args import command
from . import code_places as _places
from . import observed as _observed


def _entry(own: str, state: _observed.State, held: dict[str, Any], tests: list[str]) -> dict[str, Any]:
    """A requirement as the ledger lists a section. `rerun` says whether running its tests again can settle it."""
    proof = held.get("proof", {})
    return {"section": own, "status": "pending" if state.state == "pending" else "recorded", "recorded_at": proof.get("at"), "commit": held.get("commit"), "state": state.state, "why": state.why,
            "tests": tests, "rerun": state.rerun and bool(proof), **({"stale_files": state.files} if state.changed else {})}


def unit(folder: Path, said: dict[str, str]) -> dict[str, Any]:
    """The fields of the ledger's unit for an area, read from its spec, its record and the files that these cite; `said`
    holds the brief's sentences. It is `done` once every requirement is recorded."""
    area, saved = _observed.read(folder), _observed.load(folder)
    target = _observed.target_of(folder, saved)
    states = _observed.states(area, saved, _places.Files(target), said)
    entries = {own: _entry(own, state, saved["requirements"].get(own, {}), area.behaviors[own].proof) for own, (state, _) in states.items()}
    done = not area.findings and all(entry["status"] == "recorded" for entry in entries.values())
    return {"state": "done" if done else "building", "sections": entries, "covers": {own: {own} for own in entries}, "adopted": target,
            "odd": sum(odd.ruling == "open" for odd in area.odd)}


def check_command(project: Path, target: Path, area: str | None = None) -> list[str]:
    """What tells how an area, or all of them, stand, as `status` does for a unit with a plan."""
    return command("adopt", "check", "--target-dir", str(target), "--planning-dir", str(project), *(["--area", area] if area else []))


def changed_action(split: str, sections: dict[str, dict[str, Any]], names: list[str]) -> str:
    """The step for requirements whose code or sentence changed, which no rerun can settle."""
    files = sorted({file for name in names for file in sections[name].get("stale_files", [])})
    where = f" in {', '.join(files)}" if files else ""
    untested = [name for name in names if not sections[name]["tests"]]
    again = "record it again with adopt record --req" if untested == names else "prove it again with adopt prove --req"
    apart = f" (adopt record --req for {', '.join(untested)}, which no test covers)" if untested and untested != names else ""
    return f"read what changed behind {split}'s {', '.join(names)}{where}: where the sentence still holds, {again}{apart}; where it doesn't, ask the user which of the two is right"


def status(folder: Path) -> dict[str, Any] | None:
    """What `status` answers for an area's own folder, or None for any other."""
    spec = folder / "spec.md"
    if not spec.is_file() or not _observed.is_observed(spec.read_text(encoding="utf-8")):
        return None
    return {"success": True, "mode": "adopted", "path": str(folder), "planning_dir": str(folder), "next_action": f"{folder.name} is an adopted area: adopt check says how it stands",
            "next_command": _wording.shell_command(check_command(folder.parent, _observed.target_of(folder, _observed.load(folder)), folder.name))}
