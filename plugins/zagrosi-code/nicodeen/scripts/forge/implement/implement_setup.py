"""Set up the build of an admitted plan and hand out its next section: `implement-setup`."""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable

from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import admission as _admission
from ..plan import flights as _flights
from ..plan import gates as _gates
from ..plan import sections as _sections
from . import actions as _actions
from . import readiness as _readiness
from . import state as _state


def implement_setup(args: argparse.Namespace) -> int:
    if getattr(args, "implementation_root", None):
        if getattr(args, "section", None):
            return _output.print_json({"success": False, "error": "--section activation is only supported by mutable setup."}, 1)
        from ..detached import detached_setup as _detached_setup

        args.profile = args.profile or "solo"
        return _detached_setup.detached_implement_setup(args)
    return with_plan_locked(args, _set_up)


def with_plan_locked(args: argparse.Namespace,
                     operation: Callable[[argparse.Namespace], int | Callable[[], int]]) -> int:
    """Run an operation under the plan's state lock; a follow-up it returns runs once the lock is released."""
    planning_dir = _storage.resolve_path(args.sections_dir).parent
    from . import direct, state_first

    if direct.active(planning_dir):
        return direct.redirect(planning_dir)
    if state_first.active(planning_dir):
        return state_first.redirect(planning_dir)
    try:
        from ..checks import mutable_inputs

        mutable_inputs.prepared_contract(planning_dir, mutable_inputs.target_directory(planning_dir, args.target_dir))
        with _storage.file_lock(planning_dir / "implementation" / ".mutable-state"):
            args.profile = _actions.implementation_profile(planning_dir, args.profile)
            outcome = operation(args)
        return outcome() if callable(outcome) else outcome
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, **_output.error_fields(exc), "planning_dir": str(planning_dir)}, 1)


def _set_up(args: argparse.Namespace) -> int:
    from ..checks import compatibility, mutable_inputs, reanchor

    sections_dir = _storage.resolve_path(args.sections_dir)
    planning_dir = sections_dir.parent
    target_dir = _storage.looked_up(mutable_inputs.target_directory(planning_dir, args.target_dir))
    if not sections_dir.exists() or not sections_dir.is_dir():
        return _output.print_json({"success": False, "error": f"Sections directory not found: {sections_dir}"}, 1)
    if not target_dir.exists() or not target_dir.is_dir():
        return _output.print_json({"success": False, "error": f"Target directory not found: {target_dir}"}, 1)

    state = _state.load_implementation_state(planning_dir)
    compatibility.progress_events(planning_dir)  # Unreadable progress fails here: it may name disputed sections.
    progress = _sections.check_section_progress(planning_dir)
    if progress["state"] in {"invalid_index", "no_index"}:
        return _output.print_json({"success": False, "section_progress": progress}, 1)

    admission = _admission.plan_admission_report(planning_dir, depth=args.depth, profile=args.profile, target_dir=target_dir)
    if not admission["success"]:
        return _output.print_json({**admission, "error": f"Planning admission failed; finish {_policy.skill_ref('plan')} before implementation."}, 1)

    state_dir = planning_dir / "implementation"
    config_path = state_dir / "zagrosi_implement_config.json"
    state_path = state_dir / "zagrosi_implement_state.json"
    legacy_config_path = state_dir / "deep_implement_config.json"
    legacy_state_path = state_dir / "deep_implement_state.json"
    if not config_path.exists() and legacy_config_path.exists():
        config_path = legacy_config_path
    if not state_path.exists() and legacy_state_path.exists():
        state_path = legacy_state_path
    saved = _state.load_implementation_config(planning_dir)
    warnings = mutable_inputs.target_warnings(planning_dir, target_dir)  # Before this setup settles them.
    place: dict[str, object] = {"sections_dir": str(sections_dir), "target_dir": str(target_dir), "planning_dir": str(planning_dir)}
    if earlier := mutable_inputs.taken_over(planning_dir, target_dir):
        place[mutable_inputs.EARLIER] = earlier
        _storage.write_json(config_path, {**saved, **place})  # First, since it tells how to read what is recorded.
    readiness = _readiness.mutable_admitted_readiness(planning_dir, state=state, profile=args.profile,
                                                progress=progress, admission=admission, target_dir=target_dir)
    readiness.pop("admission")
    selected = getattr(args, "section", None) or readiness["next_section"]
    # An unproven next_section is selected only to return its stop guidance.
    offered = [*readiness["ready_sections"], *readiness.get("carried_sections", {}), readiness["next_section"]]
    if selected and selected not in offered:
        return _output.print_json({"success": False, "error": "Select a known, incomplete section whose predecessors are complete.",
                                   "section": selected, "ready_sections": readiness["ready_sections"]}, 1)

    from ..changes import git_listing, integrity
    from ..project import rule_gate, rule_sources
    from ..testing import sealed

    config = {
        **place,
        "test_command": progress.get("project_config", {}).get("test_command"),
        "runtime": progress.get("project_config", {}).get("runtime"),
        "profile": args.profile,
        "depth_mode": admission["depth_mode"],
        **sealed.pin(planning_dir),
    }
    repo = _storage.git_info(target_dir)
    # The first setup fixes what Finish's integrity scan and rules check compare against: the commit and, since setup
    # allows a dirty tree, snapshots of the edits made before the work, to the files the scan reads and to every
    # file. It also marks the run as one the rules gate holds to recorded verdicts (DEC-010). Resumed runs keep them
    # as saved.
    resumed = config_path.exists()
    if resumed:
        config.update({key: saved[key] for key in ("base_commit", "base_tree", integrity.CHANGE_TREE, rule_gate.CONFIG_KEY)
                       if saved.get(key)})
    elif repo.get("head"):
        config["base_commit"] = repo["head"]
        try:
            # Only this setup snapshots the edits made before the work, so one that passed over a folder closed to this
            # user would have Finish count the edits there as new.
            git_listing.untracked(target_dir, os.environ)
            if not repo.get("working_tree_clean"):
                # Untracked files the rules check reads by path only stay out, so setup never stores their bytes.
                for key, every_file, cap in (("base_tree", False, None),
                                             (integrity.CHANGE_TREE, True, rule_sources.MAX_BYTES)):
                    if tree := integrity.start_snapshot(planning_dir, target_dir, every_file, cap):
                        config[key] = tree
        except (ValueError, integrity.IntegrityError) as exc:
            warnings.append(f"Could not snapshot uncommitted edits ({exc}); Finish's integrity scan and rules "
                            "check will count them as new.")
    elif repo.get("available"):
        warnings.append("No commit to record as base_commit; Finish's integrity scan will need --base.")
    if not resumed:
        config[rule_gate.CONFIG_KEY] = 1
    if repo.get("is_protected_branch"):
        warnings.append(f"Current git branch is protected-looking: {repo.get('branch')}")
    if repo.get("available") and not repo.get("working_tree_clean"):
        warnings.append(f"Working tree has {len(repo.get('dirty_files', []))} uncommitted change(s)")

    payload = {
        "success": True,
        "sections_dir": str(sections_dir),
        "target_dir": str(target_dir),
        "state_dir": str(state_dir),
        "config_path": str(config_path),
        "state_path": str(state_path),
        "section_progress": progress,
        **readiness,
        "warnings": warnings,
    }
    if _gates.effective_flight_mode(args) == "off":
        payload["git"] = repo
    else:
        preflight = _flights.implement_preflight_report(
            sections_dir,
            target_dir,
            args,
            progress=progress,
            admission_payload=admission,
            repo=repo,
        )
        payload["preflight"] = preflight
        payload["success"] = bool(payload["success"] and preflight.get("success"))
    if payload["success"]:
        from ..team import team_workflow

        team = team_workflow.guard(planning_dir, target_dir, selected)
        if team is not None and not team["success"]:
            return _output.print_json({**payload, **team, "team": team}, 1)
        if team is not None:
            payload["team"] = team
        if selected:
            reanchor.activate(planning_dir, target_dir, selected)
        mutable_inputs.prepared_contract(planning_dir, target_dir)
        if not state_path.exists():
            if repo.get("available"):
                # Finish's whole-change review diffs from here (skills/implement/references/finish-review.md).
                state["start"] = {"commit": repo["head"], "branch": repo["branch"], "dirty": repo["dirty_files"]}
            _storage.write_json(state_path, state)
        _storage.write_json(config_path, config)
    if payload["success"] and selected:
        from .resume import section_entry

        entry = section_entry(planning_dir, selected, target_dir=target_dir)
        payload.update(entry)
    elif payload["success"] and not readiness["remaining_sections"]:
        payload.update(_actions.implementation_commands(planning_dir, target_dir=target_dir))
    return _output.print_json(payload, 0 if payload["success"] else 1)
