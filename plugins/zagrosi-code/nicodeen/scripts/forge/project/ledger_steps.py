"""The next step a project's status names: settle changed requirements, rerun stale evidence, repair a unit or start the next one."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..core import wording
from ..core.command_args import command
from ..implement import state, state_first
from . import brief, questions
from .unit_evidence import Unit

# The section states that lead the next action, in the order it takes them.
EVIDENCE_ORDER = ("failing", "stale", "invalid", "blocked")


def is_rerunnable(entry: dict[str, Any]) -> bool:
    """Whether rerunning a section's checks can settle it: they failed, its files changed, or its re-verification
    record cannot be read. Evidence that cannot be read is restored first, and evidence that is gone recorded again.
    An adopted requirement says so itself."""
    if "rerun" in entry:
        return entry["rerun"]
    return entry["state"] == "failing" or (entry["state"] == "stale" and "gone" not in entry and bool(
        entry.get("stale_files") or entry.get("reverification", {}).get("error")))


def failing_step(project_dir: Path, split: str, listed: str) -> str:
    """The step for a failing rerun: a Debug case in the unit's own folder, whose plan holds the requirement."""
    return (f"find why the re-verification of {split}'s {listed} failed with the Debug skill in {project_dir / split}, "
            "fix it, then rerun project-reverify")


def restore_step(split: str, names: list[str], error: str) -> str:
    """The step for evidence no rerun or new record can settle: files it cannot read, or a record path it cannot
    write."""
    return f"repair what {split}'s {', '.join(names)} cannot read or write: {error}"


def lapsed_step(split: str, unit: Unit, names: list[str]) -> str:
    """The step for stale sections no rerun can settle."""
    if unit.adopted:
        from ..adopt import adopt_ledger

        return adopt_ledger.changed_action(split, unit.sections, names)
    if gone := [name for name in names if "gone" in unit.sections[name]]:
        return f"record {split}'s {', '.join(gone)} again: the files hashed as evidence are gone, or may be others"
    return restore_step(split, names, unit.sections[names[0]]["error"])


def settle_action(project_dir: Path, changes: list[brief.Change]) -> tuple[str, list[str] | None] | None:
    """The step for the requirements the brief changed, else for the text no requirement covers."""
    opened = [change for change in changes if not change.respecified]
    if not opened:
        return None
    action, settling = brief.step([change for change in opened if change.id] or opened)
    return action, command("project-settle", "--planning-dir", str(project_dir), *settling) if settling else None


def repair_action(unit: dict[str, Any]) -> tuple[str, list[str] | None]:
    return f"repair unit {unit['unit']}'s records: {unit['error']}", unit["commands"]["status"]


def rework_action(project_dir: Path, splits: list[str],
                  changes: list[brief.Change]) -> tuple[str, list[str] | None] | None:
    """The step for the first of these units that has yet to follow a settled change."""
    for split in splits:
        if owed := [change for change in changes if change.respecified and change.split == split]:
            ids = ", ".join(str(change.id) for change in owed)
            again = " ".join(f"--change {change.code}" for change in owed)
            action = (f"rework {split} for the new {ids}, from its plan or a failing check to its final suite, then settle it "
                      f"again with project-settle {again} --respecified: its own records do not show each requirement"
                      if state_first.record_mode(project_dir / split) else
                      f"revise {split}'s plan for the new {ids}, then build what that changes: the plan is from before the change")
            return action, command("status", "--path", str(project_dir / split))
    return None


def evidence_action(project_dir: Path,
                    units: list[tuple[str, Unit, dict[str, Any]]]) -> tuple[str, list[str] | None] | None:
    """The first step section evidence asks for, across units in manifest order: a failing rerun, changed evidence
    of a done unit, a record that no longer validates, then a section waiting for the user's ruling. A unit still
    building or finishing reaches changed evidence through its own Finish, whose integration run follows its last
    record. One that needs the user's answer first is left alone until then."""
    for wanted in EVIDENCE_ORDER:
        for split, unit, row in units:
            if "waits_for" in row or wanted == "stale" and unit.state != "done":
                continue
            names = [name for name, entry in unit.sections.items()
                     if entry["state"] == wanted and entry["status"] != questions.WAITING]
            if not names:
                continue
            listed = ", ".join(names)
            if wanted == "failing":
                return failing_step(project_dir, split, listed), row["commands"]["reverify"]
            if wanted == "stale":
                if rerun := [name for name in names if is_rerunnable(unit.sections[name])]:
                    files = sorted({path for name in rerun for path in unit.sections[name].get("stale_files", [])})
                    changed = (f"files its evidence hashed changed ({', '.join(files)})" if files
                               else "its re-verification record cannot be read")
                    return f"re-verify {split}: {changed}", row["commands"]["reverify"]
                return lapsed_step(split, unit, names), row["commands"]["status"]
            if wanted == "invalid":
                if unread := [name for name in names if "error" in unit.sections[name]]:
                    return restore_step(split, unread, unit.sections[unread[0]]["error"]), row["commands"]["status"]
                if respecified := [name for name in names if "spec" in unit.sections[name].get("changed_contract", ())]:
                    return (f"revise {split}'s plan for its changed spec.md and build again what that touches in "
                            f"{', '.join(respecified)}, then record {'it' if len(respecified) == 1 else 'them'} again"),\
                        row["commands"]["status"]
                reason = "its record no longer validates" if len(names) == 1 else "their records no longer validate"
                return f"record {split}'s {listed} again: {reason}", row["commands"]["status"]
            for name, found in state.unproven_sections(project_dir / split, names).items():
                if ruling := questions.ruled(project_dir, f"{split}/{name}", found["reason"]):
                    return (f"reopen {split}'s {name} with implement-progress --stage started, and go on by the user's ruling: "
                            f"“{ruling}”"), row["commands"]["status"]
            return f"ask the user to rule on {split}'s blocked or disputed {listed}", row["commands"]["status"]
    return None


def unsaved_action(project_dir: Path, units: list[dict[str, Any]],
                   unsaved: list[str]) -> tuple[str, list[str] | None] | None:
    """The step for requirements that joined, left or changed units since the last postflight, which needs every spec."""
    if not unsaved:
        return None
    ids = ", ".join(unsaved)
    if missing := next((unit["unit"] for unit in units if unit["state"] == "missing"), None):
        return f"write {missing}/spec.md: project postflight needs it, to take in what the manifest changed about {ids}", None
    return (f"run project postflight from the repository's root, to take in what the manifest changed about {ids}: until then "
            "no change to it in the brief shows"), command("postflight", "--phase", "project", "--planning-dir", str(project_dir), "--strict")


def workable(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The units with work left that can go on. One that needs the user's answer first cannot, and neither can those
    that depend on it while no section of it is built; what an answer changes later is for the changed requirement to say."""
    left = {unit["unit"]: unit for unit in units if unit["state"] != "done" and not unit.get("finished")}
    stopped = {name for name, unit in left.items() if unit.get("waits_for")}
    while more := {name for name, unit in left.items() if name not in stopped and any(
            other in stopped and not left[other].get("begun") for other in unit["depends_on"])}:
        stopped |= more
    return [unit for name, unit in left.items() if name not in stopped]


def unit_action(units: list[dict[str, Any]], requirements: list[dict[str, Any]],
                unchecked: list[str], recheck: list[str] | None = None) -> tuple[str, list[str] | None]:
    """The first unit not done in manifest order. Once every unit is, a requirement no section covers, then one no
    unit owns. A Direct or state-first unit counts as done once its own final suite passed, though its records do not
    prove each requirement; `unchecked` names done units' sections whose records hashed no files. An area that waits to
    be taken over comes after every unit to build, and `recheck` compares those that were with the code."""
    waiting = min(workable(units), key=lambda unit: unit["state"] == "waiting", default=None)
    if waiting is None and (asked := sorted({name for unit in units for name in unit.get("waits_for", ())})):
        return f"ask the user: every unit left waits for the answer to {', '.join(asked)}", None
    if waiting is None:
        if uncovered := [row for row in requirements if row["state"] == "uncovered"]:
            split = uncovered[0]["unit"]
            ids = [row["id"] for row in uncovered if row["unit"] == split]
            owner = next(unit for unit in units if unit["unit"] == split)
            them = "them" if len(ids) > 1 else "it"
            return f"cover {', '.join(ids)} in {split}'s plan: no section names {them}", owner["commands"]["status"]
        if unowned := [row["id"] for row in requirements if row["state"] == "unowned"]:
            return (f"give {', '.join(unowned)} an owning unit in the project manifest's split table: no unit owns "
                    f"{'it' if len(unowned) == 1 else 'them'}"), None
        notes = []
        if untracked := [unit["unit"] for unit in units if unit["state"] == "untracked"]:
            suites = "its own final suite" if len(untracked) == 1 else "their own final suites"
            head = f"project complete: every other unit is done and {', '.join(untracked)} passed {suites}"
            notes.append("Direct and state-first records prove the tree, not each requirement")
        else:
            head = "project complete: every unit is done"
        if unchecked:
            it, rests = ("it", "it rests") if len(unchecked) == 1 else ("them", "they rest")
            notes.append(f"{', '.join(unchecked)} hashed no files, so the ledger cannot see that evidence change: "
                         f"record {it} again with --file for each file {rests} on")
        if unproven := sum(row["state"] in {"unproven", "partly-proven"} for row in requirements):
            notes.append(f"{wording.plural(unproven, 'requirement')} of adopted areas {'is' if unproven == 1 else 'are'} not fully proven")
        if recheck:
            notes.append(f"adopt check names {'what no test notices and ' if unproven else ''}any way in that is new, gone or leads elsewhere")
        return ("; ".join([head, *notes]) if notes else f"{head} and no recorded evidence changed"), recheck
    split, unit_state = waiting["unit"], waiting["state"]
    if unit_state == "waiting":
        weak = list(dict.fromkeys(row["unit"] for row in requirements if row["state"] in {"unproven", "partly-proven"}))
        first = f"write or name tests for what adopt check calls unproven in {', '.join(weak)}, then " if weak else ""
        return f"{first}take over the next area, {split}: {waiting['adopt_command']}", recheck if weak else None
    if unit_state == "missing":
        return f"write {split}/spec.md: the project's unit specs are unfinished", None
    if unit_state == "unplanned":
        plan = waiting.get("plan_command")
        return (f"plan unit {split}: {plan}" if plan else f"plan unit {split} from {split}/spec.md"), None
    if unit_state == "unreadable":
        return repair_action(waiting)
    return f"continue unit {split} ({unit_state}) as its status directs", waiting["commands"]["status"]
