"""Record a finished section, once its checks and its review prove it: `implement-record-section`."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from ..core import command_args as _command_args
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core.model_names import check_models
from ..plan import admission as _admission
from ..plan import artifacts as _artifacts
from ..plan import flights as _flights
from ..plan import gates as _gates
from ..plan import sections as _sections
from ..plan import traceability as _traceability
from . import actions as _actions
from . import readiness as _readiness
from . import state as _state
from .implement_setup import with_plan_locked


def record_section(args: argparse.Namespace) -> int:
    detached = bool(getattr(args, "implementation_root", None))
    if (error := check_models(args, "model", "review_model", recorded=not detached)) is not None:
        return error
    if detached:
        from ..detached import detached_record as _detached_record

        if args.red_waiver:
            return _output.print_json({"success": False, "error_code": "invalid-red-waiver",
                                       "error": "Detached records keep their pinned evidence contract; drop --red-waiver."}, 1)
        args.profile = args.profile or "solo"
        return _detached_record.detached_implement_record_section(args)
    return with_plan_locked(args, _record)


def _record(args: argparse.Namespace) -> int | Callable[[], int]:
    from ..checks import compatibility, mutable_inputs, verification as verification_evidence

    sections_dir = _storage.resolve_path(args.sections_dir)
    planning_dir = sections_dir.parent
    state = _state.load_implementation_state(planning_dir)
    target_dir = _storage.looked_up(mutable_inputs.target_directory(planning_dir, getattr(args, "target_dir", None)))
    admission = _admission.plan_admission_report(planning_dir, depth=args.depth, profile=args.profile, target_dir=target_dir)
    if not admission["success"]:
        return _output.print_json({**admission, "error": f"Planning admission failed; finish {_policy.skill_ref('plan')} before recording implementation."}, 1)
    progress = _sections.check_section_progress(planning_dir)
    known = set(progress.get("sections", []))
    if args.section not in known:
        return _output.print_json(
            {
                "success": False,
                "error_code": "unknown-section",
                "error": f"Section is absent from SECTION_MANIFEST: {args.section}",
                "section": args.section,
            },
            1,
        )
    state_path = _state.implementation_state_path(planning_dir)
    dependencies = _sections.dependency_graph(planning_dir, progress)
    unknown_predecessors = sorted(dependency for dependency in dependencies.get(args.section, []) if dependency not in known)
    if unknown_predecessors:
        return _output.print_json(
            {
                "success": False,
                "error_code": "unknown-predecessors",
                "error": f"Section names predecessors absent from SECTION_MANIFEST: {args.section}",
                "section": args.section,
                "unknown_predecessors": unknown_predecessors,
            },
            1,
        )
    completed = state.get("completed_sections", {})
    completed_names, carried = _state.recorded_sections(planning_dir, state, target_dir=target_dir)
    incomplete_predecessors = [dependency for dependency in dependencies.get(args.section, [])
                               if dependency not in completed_names and dependency not in carried]
    if incomplete_predecessors:
        return _output.print_json(
            {
                "success": False,
                "error_code": "incomplete-predecessors",
                "error": f"Section cannot be recorded before every predecessor closes: {args.section}",
                "section": args.section,
                "incomplete_predecessors": incomplete_predecessors,
            },
            1,
        )
    compatibility.progress_events(planning_dir)  # Unreadable progress fails here: it may name this section disputed.
    if error := _state.reopen_error(planning_dir, args.section):
        return _output.print_json({"success": False, "error_code": "section-unproven", "error": error, "section": args.section}, 1)
    depth = _artifacts.planning_depth(planning_dir)
    compact = _policy.is_lean_depth(depth)
    verification = _command_args.normalize_repeated(args.verification)
    verification_result = verification_evidence.section_result(args, planning_dir, target_dir)
    review_status = getattr(args, "review_status", None)
    section_record = {
        "completed_at": _storage.now_iso(),
        "commit": args.commit,
        "notes": args.notes,
        "files_changed": _command_args.normalize_repeated(args.files_changed),
        "test_files": _command_args.normalize_repeated(args.test_files),
        "review_artifacts": _command_args.normalize_repeated(args.review_artifacts),
        "review_status": review_status,
        "evidence_rows": _command_args.normalize_repeated(getattr(args, "evidence_rows", [])),
        "verification": verification,
        "verification_result": verification_result,
        "compatibility": compatibility.completion_evidence(planning_dir, target_dir, args.section),
        "commit_status": args.commit_status or ("recorded" if args.commit else "not_recorded"),
        "input_snapshot": _state.contract_snapshot(
            planning_dir, args.section,
            target_dir=target_dir,
            files=_command_args.normalize_repeated(args.files_changed + args.test_files),
        ),
    }
    section_record.update({key: getattr(args, key) for key in ("model", "review_model") if getattr(args, key, None)})
    from ..project import journeys

    if cases := journeys.completion(planning_dir, target_dir, args.section):
        section_record["journeys"] = cases
    findings = _state.completion_evidence_findings(planning_dir, args.section, section_record, target_dir=target_dir)
    if findings:
        return _output.print_json({
            "success": False,
            "error_code": "incomplete-lean-record" if compact else "incomplete-completion-record",
            "error": "Completion requires a passing review and recorded verification evidence.",
            "section": args.section,
            "findings": [finding.to_dict() for finding in findings],
        }, 1)
    from ..checks import red_runs

    try:
        section_record.update(red_runs.proof(planning_dir, target_dir, args.section, section_record, args.red_waiver))
    except red_runs.RedRunError as exc:
        return _output.print_json({"success": False, "error_code": exc.code, "error": str(exc), "section": args.section}, 1)

    from ..team import team_workflow

    team = team_workflow.guard(planning_dir, target_dir, args.section,
                               required_paths=args.files_changed + args.test_files)
    if team is not None and not team["success"]:
        return _output.print_json({**team, "team": team}, 1)
    completed = dict(completed)
    pending = dict(state.get("pending_sections", {}))
    candidate = {**state, "completed_sections": {**completed, args.section: section_record},
                 "pending_sections": {name: record for name, record in pending.items() if name != args.section}}
    mode = _gates.effective_flight_mode(args)
    if args.section in pending and mode == "off":
        return _output.print_json({
            "success": False,
            "error_code": "pending-completion",
            "error": "Retry pending completion with postflight enabled; its checks have not passed.",
            "section": args.section,
        }, 1)
    postflight = None
    if mode != "off" and (not compact or mode == "strict" or args.section in pending):
        # Publish evidence as pending first: interruptions and failed gates cannot unlock successors.
        state["completed_sections"] = completed
        state["pending_sections"] = {**pending, args.section: section_record}
        mutable_inputs.prepared_contract(planning_dir, target_dir)
        _storage.write_json(state_path, state)
        postflight = _flights.implement_postflight_report(planning_dir, args, candidate_state=candidate)
        if not postflight["success"]:
            state["pending_sections"][args.section] = {**section_record, "failed_postflight": postflight}
        else:
            state = candidate
    else:
        state = candidate
    mutable_inputs.prepared_contract(planning_dir, target_dir)
    _storage.write_json(state_path, state)
    traceability_path = None
    if not compact and not _artifacts.compact_plan_descriptor(planning_dir):
        traceability_path = _traceability.refresh_traceability_matrix(planning_dir)
    readiness = _readiness.mutable_readiness_snapshot(
        progress,
        dependencies,
        *_state.recorded_sections(planning_dir, state, target_dir=target_dir),
        planning_dir=planning_dir,
    )
    payload = {
        "success": postflight is None or postflight["success"],
        "state_path": str(state_path),
        "section": args.section,
        "record": section_record,
        "traceability_matrix": str(traceability_path) if traceability_path else None,
        **readiness,
    }
    if team is not None:
        payload["team"] = team
    if postflight is not None:
        payload["postflight"] = postflight
    payload["recorded"] = payload["success"]
    if payload["recorded"]:
        # The record is committed. A broken successor packet must not invite a duplicate record.
        try:
            if readiness["next_section"]:
                from .resume import section_entry

                payload["entry"] = section_entry(planning_dir, readiness["next_section"],
                                                  target_dir=target_dir, profile=args.profile)
            elif not readiness["remaining_sections"]:
                payload.update(_actions.implementation_commands(planning_dir, target_dir=target_dir, profile=args.profile))
        except (OSError, ValueError) as exc:
            payload["entry"] = {"success": False, "error": str(exc),
                                "next_action": "repair next-section context; the preceding record is already saved",
                                "commands": {"retry_context": _actions.command("next-section", "--planning-dir", str(planning_dir))}}
        from . import usage

        def show() -> int:
            # Only a budget makes a record read transcripts, after the state lock; it warns and never blocks.
            if budget := usage.section_report(planning_dir, target_dir, depth, args.section, link=True):
                payload["usage"] = budget
            return _output.print_json(payload, 0)

        return show
    return _output.print_json(payload, 0 if payload["success"] else 1)
