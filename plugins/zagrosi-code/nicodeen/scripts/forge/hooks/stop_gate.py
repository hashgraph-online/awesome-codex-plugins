"""The Stop gate: why a run cannot stop yet, such as unrecorded sections or stale receipts."""

from __future__ import annotations

import os
from pathlib import Path

from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording


def _gated_plan(planning: Path) -> Path | None:
    """The plan whose implementation the Stop gate checks for a path, the one `status` reads there; None where there is
    none, as in a run of another kind. A path the system cannot follow raises its error."""
    from ..implement import direct, state_first, status
    from ..team import command_guard

    _storage.looked_up(planning)
    if planning.name == "sections" and not os.path.lexists(planning):
        planning = planning.parent  # Moved away, its plan's records may still name unfinished work.
    found = next((part for part in (planning, *planning.parents) if os.path.lexists(part)), planning)
    os.stat(f"{found}/")  # Refuses a file or a link that leads nowhere, as to a volume not mounted now.
    plan = status.planning_folder(str(planning)) if found == planning else None
    # A prepared plan that no longer validates, such as one moved away, cannot be checked either.
    command_guard.prepared_plans([planning, *([plan] if plan else [])])
    if plan is None or status.detached(str(plan)) or direct.active(plan) or state_first.active(plan):
        return None
    if not os.path.lexists(plan / "implementation"):
        return None
    os.stat(f"{plan / 'implementation'}/")
    return plan


def stop_check(planning: Path) -> tuple[str | None, str | None]:
    """Why the run cannot stop yet (sections worked on but unrecorded, stale or missing receipts, or deferred
    reviews no whole-change rulings declare), and a note naming unproven sections. Blocked and disputed sections
    are recorded outcomes waiting for the user's ruling, not unrecorded work, so they never block, unless a contract
    document a recorded one links to cannot be read: as status says, restoring it comes before any ruling."""
    from ..implement import actions, carried, state
    from ..checks import mutable_inputs, verification
    from ..parallel import parallel_marker
    from ..plan import sections
    from ..team import command_guard

    if (planning := _gated_plan(planning)) is None:
        return None, None
    # As status refuses one, in a Debug case's folder too: whatever a record it cannot read holds may be work.
    command_guard.check_records(planning)
    if held := parallel_marker.held(planning, state.load_implementation_config(planning).get("target_dir", "")):
        return parallel_marker.unfinished(planning, held), None
    records = planning / "implementation"
    started = _storage.has_record(state.implementation_state_path(planning))
    progress = _storage.progress_path(records)
    events = (state.validate_implementation_progress(_storage.load_json(progress), progress).get("events", [])
              if _storage.has_record(progress) else [])
    # Only a hand edit saves a section that is not text, such as a list; it names no section.
    worked = {section for event in events
              if isinstance(event, dict) and isinstance(section := event.get("section"), str)}
    receipts = records / "verification"
    if os.path.lexists(_storage.looked_up(receipts)):  # glob takes a folder it cannot list for an empty one.
        worked.update(path.stem for path in receipts.iterdir() if path.match("*.json"))
    index = sections.check_section_progress(planning)
    if not index.get("sections"):
        if not started and not any(map(_policy.SECTION_RE.fullmatch, worked)):  # Such as a Debug case without a plan.
            return None, None
        raise ValueError(f"{planning / 'sections/index.md'} lists no sections: "
                         f"{'; '.join(index.get('errors', ['it is missing or empty']))}.")
    target = mutable_inputs.target_directory(planning)
    recording = state.implementation_recording_status(planning, target_dir=target)
    unproven = recording["unproven_sections"]
    # What another checkout recorded is no work of this one until its proof begins here.
    waiting = {section for section in recording.get("carried_sections", {}) if not carried.ran_here(planning, section, target)}
    note = (f"{_policy.PRODUCT}: unproven sections wait for the user's ruling: "
            + ", ".join(f"{section} ({entry.get('outcome')})" for section, entry in unproven.items()) + "."
            if unproven else None)
    # A recorded section whose contract cannot be read waits for that file, as status says: recorded again, it would stop
    # at the same cause.
    unread = {section: cause.removesuffix(".") for section in sorted(recording["invalid_completed_sections"])
              if (cause := state.unreadable_contract(planning, section, target))}
    # Pending records, completions status no longer counts, progress events and receipts all show work.
    worked.update(recording["pending_sections"], recording["invalid_completed_sections"])
    # Status's remaining sections are the plan's unrecorded ones, so integration or mutation receipts never match.
    unrecorded = sorted(worked.intersection(recording["remaining_sections"]).difference(unproven, unread, waiting))
    stale, missing = [], False
    for section in unrecorded:
        path = verification.receipt_path(planning, section)
        if path.is_file() and verification.receipt_error(_storage.load_json(path), planning, target, section):
            stale.append(section)
    if not unproven:  # The run cannot finish before the user rules, so its integration receipt waits too, unread.
        integration = verification.integration_report(planning, target)
        saved = _storage.has_record(verification.receipt_path(planning)) and not (
            recording.get("carried_sections") and carried.ran_here(planning, None, target) is False)
        missing = recording["sections_recorded_complete"] and integration["outcome"] == "missing" and not saved
        if not integration["success"] and saved:
            # Changed inputs make it stale; any other reason, such as a receipt or source that cannot be read, is named.
            stale.append("integration" if integration["changed_components"] else
                         f"integration ({integration['error']})")
    # As postflight's whole-change-review gate: once every section is recorded, deferred section reviews wait for
    # whole-change rulings that declare each section.
    uncovered = (actions.whole_change_review(planning).get("uncovered_sections") or []
                 if recording["sections_recorded_complete"] else [])
    if not (unread or unrecorded or stale or missing or uncovered):
        return None, note
    found = [*unread.values(), *([f"unrecorded sections: {', '.join(unrecorded)}"] if unrecorded else []),
             *([f"stale receipts: {', '.join(stale)}"] if stale else []),
             *(["no final integration receipt"] if missing else []),
             *([f"whole-change rulings must declare Reviewed: {', '.join(uncovered)}"] if uncovered else [])]
    postflight = actions.postflight_command(planning, target)
    restore = "Restore each file it cannot read, record" if unread else "Record"
    return (f"{_policy.PRODUCT} run {planning} is not finished ({'; '.join(found)}). {restore} each finished section, "
            f"refresh stale receipts, then run postflight: {_wording.shell_command(postflight)}"), note
