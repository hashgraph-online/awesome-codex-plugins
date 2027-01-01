"""Which sections of a plan can be built now, which one comes next and what the others wait for."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..checks import mutable_inputs
from ..plan import sections as _sections
from ..plan.admission import plan_admission_report
from . import actions
from .state import (implementation_state_path, load_implementation_state, recorded_sections, unproven_sections,
                    validate_implementation_state)


def mutable_readiness_snapshot(
    progress: dict[str, Any],
    dependencies: dict[str, list[str]],
    completed: set[str],
    carried: dict[str, str],
    *,
    planning_dir: Path,
) -> dict[str, Any]:
    """Unproven sections wait for the user's ruling, so ready_sections never offers them as work. Carried ones still
    have to be recorded here: next_section offers them once nothing else is ready."""
    built = completed | carried.keys()
    ready = _sections.ready_sections(progress, dependencies, built)
    remaining = [section for section in progress["sections"] if section not in completed]
    unproven = unproven_sections(planning_dir, remaining)
    actionable = [section for section in ready if section not in unproven]
    to_prove = [section for section in remaining if section in carried]
    blocked = {
        section: [dependency for dependency in dependencies.get(section, []) if dependency not in built]
        for section in remaining
        if section not in ready and section not in carried
    }
    return {
        # With no other ready work, next_section still names an unproven one so its stop guidance comes back.
        "next_section": (actionable or to_prove or ready or [None])[0],
        "ready_sections": actionable,
        "remaining_sections": remaining,
        **({"carried_sections": {section: carried[section] for section in to_prove}} if to_prove else {}),
        "blocked_sections": blocked,
        "completed_sections": sorted(completed),
        "unproven_sections": unproven,
    }


def mutable_admitted_readiness(planning_dir: Path, *, state=None, profile=None, progress=None, admission=None,
                               target_dir: Path | None = None) -> dict[str, Any]:
    state = load_implementation_state(planning_dir) if state is None else validate_implementation_state(state, implementation_state_path(planning_dir))
    progress = _sections.check_section_progress(planning_dir) if progress is None else progress
    admission = plan_admission_report(planning_dir, profile=actions.implementation_profile(planning_dir, profile),
                                      target_dir=target_dir) if admission is None else admission
    readiness = mutable_readiness_snapshot(
        {**progress, "sections": progress.get("sections", [])},
        _sections.dependency_graph(planning_dir, progress), *recorded_sections(planning_dir, state, target_dir=target_dir),
        planning_dir=planning_dir,
    )
    if not admission["success"]:
        readiness.update(next_section=None, ready_sections=[])
    warnings = mutable_inputs.target_warnings(planning_dir, target_dir, bool(readiness["ready_sections"])) if target_dir else []
    return {"success": bool(admission["success"]), "admission": admission,
            "section_progress": progress, **readiness, **({"warnings": warnings} if warnings else {}),
            "pending_sections": sorted(state.get("pending_sections", {}))}
