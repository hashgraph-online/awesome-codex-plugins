"""Project ledger, as `status` shows it for a project: each requirement with its owning unit, its state and its evidence.

`unit_evidence` judges each unit's records, `ledger_steps` names the next step and `ledger_text` prints them.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import subprocess
from typing import Any

from ..core import evidence_text, models, output, quality, recognize_tests, storage, wording
from ..core.command_args import command
from ..plan import ownership, sections
from . import brief, projects, questions
from .ledger_steps import (evidence_action, is_rerunnable, repair_action, rework_action, settle_action, unit_action,
                           unsaved_action, workable)
from .ledger_text import closing_lines
from .unit_evidence import Unit, read_unit

MODE = "project"
# A covered requirement reads the first of these states that any of its sections reaches.
PRECEDENCE = ("failing", "invalid", "blocked", "pending", "in-progress", "stale", "unproven", "partly-proven", "unchecked", "verified")
NOT_STARTED = {"missing", "unplanned", "planning"}
# What a unit's requirements read before section records can judge them.
UNIT_READS = {"missing": "unplanned", "unplanned": "unplanned", "planning": "planning", "untracked": "untracked",
              "unreadable": "unreadable"}


def _change(change: brief.Change) -> dict[str, Any]:
    return {key: value for key in ("code", "was", "now", "source", "respecified") if (value := getattr(change, key))}


def _affects(project_dir: Path, split: str, entries: list[dict[str, Any]], manifest: projects.Manifest) -> dict[str, list[str]]:
    """What a changed requirement reaches: the files and tests its sections own, and every unit after its own."""
    folder = project_dir / split / "sections"
    owned = sorted({path for entry in entries
                    for path in ownership.extract_section_owned_paths(storage.read_text(folder / f"{entry['section']}.md"))})
    after = {split}
    while more := {name for name, needs in manifest.ownership.dependencies.items() if name not in after and after & set(needs)}:
        after |= more
    return {"files": [path for path in owned if not recognize_tests.is_test_path(path)],
            "tests": [path for path in owned if recognize_tests.is_test_path(path)],
            "units": [name for name in manifest.splits if name in after - {split}]}


def _requirement(req_id: str, split: str, unit: Unit, change: brief.Change | None = None) -> dict[str, Any]:
    entries = [entry for name, entry in unit.sections.items() if req_id in unit.covers[name]]
    if change is not None:
        req_state = "changed"
    elif unit.state in UNIT_READS:
        req_state = UNIT_READS[unit.state]
    elif not entries:
        req_state = "uncovered"
    else:
        req_state = min((entry["state"] for entry in entries), key=PRECEDENCE.index)
    row = {"id": req_id, "unit": split, "state": req_state, "sections": entries}
    if change is not None:
        row["change"] = _change(change)
    if stale := sorted({path for entry in entries for path in entry.get("stale_files", [])}):
        row["stale_files"] = stale
    return row


def _unit_commands(project_dir: Path, split: str, unit: Unit) -> dict[str, list[str]]:
    commands = {}
    if unit.adopted:
        from ..adopt import adopt_ledger

        commands["status"] = adopt_ledger.check_command(project_dir, unit.adopted, split)
    elif unit.state not in {"missing", "unplanned"}:
        commands["status"] = command("status", "--path", str(project_dir / split))
    if any(is_rerunnable(entry) for entry in unit.sections.values()):
        commands["reverify"] = command("project-reverify", "--planning-dir", str(project_dir), "--unit", split)
    return commands


def _unit_row(project_dir: Path, split: str, unit: Unit, manifest: projects.Manifest,
              held: dict[str, set[str]]) -> dict[str, Any]:
    owned = manifest.ownership
    row = {"unit": split, "state": unit.state, "requirements": sorted(owned.requirements.get(split, ())),
           "depends_on": owned.dependencies.get(split, []), "commands": _unit_commands(project_dir, split, unit)}
    if split in owned.adopted:
        row.update({"adopted": True, "odd": unit.odd, **({"state": "waiting", "adopt_command": owned.commands[split]} if unit.state == "missing" else {})})
    if unit.state == "unplanned" and (plan := owned.commands.get(split, "").replace("`", "").strip()):
        row["plan_command"] = plan
    if unit.state == "untracked":
        row["finished"] = unit.finished
    if unit.error:
        row["error"] = unit.error
    left = [name for name, entry in unit.sections.items() if entry["status"] != "recorded"] if held else []
    needs = sections.dependency_graph(project_dir / split) if left else {}
    if waits := questions.holding(held, split, {name: needs.get(name, []) for name in left}):
        row.update(waits_for=waits, begun=len(left) < len(unit.sections))
    return row


def _recheck(project_dir: Path, units: list[tuple[str, Unit, dict[str, Any]]]) -> list[str] | None:
    """What compares the adopted areas with the code, new ways in as well, which reading their records can't show."""
    from ..adopt import adopt_ledger

    target = next((unit.adopted for _, unit, _ in units if unit.adopted), None)
    return adopt_ledger.check_command(project_dir, target) if target else None


def project_ledger(project_dir: Path) -> dict[str, Any]:
    """The status of a project directory: each requirement's unit, state and evidence, read without writing."""
    findings: list[models.Finding] = []
    units: list[tuple[str, Unit, dict[str, Any]]] = []
    requirements: list[dict[str, Any]] = []
    changes: list[brief.Change] = []
    unsaved: list[str] = []
    if session := projects.session_finding(project_dir):
        findings.append(session)  # As manifest lint, nothing reads past an unreadable session.
    else:
        manifest = projects.read_manifest(project_dir, findings)
        if compared := projects.compare_brief(project_dir, manifest, findings):
            changes, unsaved = compared.changes, compared.unsaved
        changed = {(change.split, change.id): change for change in changes}
        try:
            waiting = questions.holds(project_dir)
        except (OSError, ValueError) as exc:  # It may hold back any of them.
            waiting = {}
            findings.append(quality.finding("high", "invalid-question", str(exc), project_dir / questions.FOLDER))
        for split in manifest.splits:
            unit = read_unit(project_dir / split, split in manifest.ownership.adopted)
            row = _unit_row(project_dir, split, unit, manifest, waiting)
            units.append((split, unit, row))
            for req_id in row["requirements"]:
                requirement = _requirement(req_id, split, unit, changed.get((split, req_id)))
                if "change" in requirement:
                    requirement["affects"] = _affects(project_dir, split, requirement["sections"], manifest)
                requirements.append(requirement)
        requirements.extend({"id": req_id, "unit": None, "state": "unowned", "sections": []}
                            for req_id in manifest.source_ids if req_id not in manifest.ownership.owners)
    rows = [row for _, _, row in units]
    if blocking := [item for item in findings if item.severity in {"critical", "high"}]:
        broken = {"invalid-project-session": "session", "invalid-question": "question"}.get(blocking[0].code, "manifest")
        action, argv = (f"repair the project {broken}: {blocking[0].message}",
                        None if broken == "question" else command("lint-project-manifest", "--planning-dir", str(project_dir)))
    else:
        unchecked = [f"{split}'s {name}" for split, unit, row in units if row["state"] == "done"
                     for name, entry in unit.sections.items() if entry["state"] == "unchecked"]
        # A unit whose records cannot be read is repaired before its change can be settled, and one not started is
        # reworked when its turn comes.
        unread = {split: row for split, unit, row in units if unit.state == "unreadable"}
        held = [repair_action(unread[change.split]) for change in changes if change.split in unread and not change.respecified]
        started = [split for split, unit, row in units if "waits_for" not in row and (
            unit.finished or unit.state not in NOT_STARTED | {"unreadable", "untracked"})]
        turn = [row["unit"] for row in workable(rows) if row["state"] != "waiting"][:1]
        turn = [split for split in turn if split not in unread]
        later = unread.keys() | {row["unit"] for row in rows if "waits_for" in row}
        action, argv = (settle_action(project_dir, [change for change in changes if change.split not in later])
                        or next(iter(held), None) or rework_action(project_dir, started, changes) or evidence_action(project_dir, units)
                        or rework_action(project_dir, turn, changes)
                        or unsaved_action(project_dir, rows, unsaved) or unit_action(rows, requirements, unchecked, _recheck(project_dir, units)))
    loose = [_change(change) for change in changes if change.id is None]
    return {"mode": MODE,
            "ledger": {"requirements": requirements, "units": rows,
                       "summary": dict(Counter(row["state"] for row in requirements)),
                       **({"brief_changes": loose} if loose else {}),
                       "findings": [item.to_dict() for item in findings]},
            "next_action": action, **({"next_command": wording.shell_command(argv)} if argv else {})}


def settle(args) -> int:
    """`project-settle`: take the brief's new wording for the changes named, and give the project's next step."""
    project = storage.resolve_path(args.planning_dir)
    try:
        if not storage.has_record(project / "project-manifest.md"):
            raise ValueError(f"{project} holds no project-manifest.md: project-settle settles changes in a project's brief.")
        if session := projects.session_finding(project):
            raise ValueError(session.message)
        if args.same_meaning is not None and not evidence_text.substantive(args.same_meaning):
            raise ValueError("--same-meaning needs the user's own words: only they can rule that the meaning is the same.")
        if args.same_meaning is not None and args.touches:
            raise ValueError("--touches goes with --respecified: a change that keeps the meaning touches no requirement.")
        settled = brief.settle(project, projects.read_manifest(project, []), args.change, args.same_meaning, args.touches)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:  # The last where Git cannot list a unit's tree.
        return output.print_json({"success": False, "settled": [], **output.error_fields(exc)}, 1)
    view = project_ledger(project)
    return output.print_json({"success": True, "settled": [change.id or change.source for change in settled],
                              **{key: view[key] for key in ("next_action", "next_command") if key in view}},
                             text=lambda view: closing_lines([f"Settled: {', '.join(view['settled'])}"], view))
