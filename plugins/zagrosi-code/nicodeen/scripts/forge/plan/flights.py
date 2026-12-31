"""Preflight and postflight: the gates before and after the project, plan, implement and release phases."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse
import os

from ..core import models as _models
from ..core import output as _output
from ..core import policy as _policy
from ..core import quality as _quality
from ..core import readable_run as _readable_run
from ..core import session as _session
from ..core import storage as _storage
from ..implement import state as _state
from ..project import architecture as _architecture
from ..project import brief as _brief
from ..project import projects as _projects
from . import artifacts as _artifacts
from . import gates as _gates
from . import scoring as _scoring
from . import traceability as _traceability
from . import validation as _validation
from .admission import plan_admission_report, plan_gate_jobs, plan_postflight_report, run_plan_gates


def project_preflight_report(project_input: _models.ProjectInput, args: argparse.Namespace) -> dict[str, Any]:
    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="project", stage="preflight", mode=mode, gates=[])
    plugin_root = _storage.resolve_path(getattr(args, "plugin_root", None)) if getattr(args, "plugin_root", None) else _storage.current_plugin_root()
    planning_dir = project_input.planning_dir
    input_file = project_input.input_file

    if project_input.input_mode == "chat":
        ok = project_input.brief_word_count > 0 and (
            input_file is None or (input_file.exists() and bool(_storage.read_text(input_file).strip()))
        )
        input_payload = {
            "mode": "chat",
            "planning_dir": str(planning_dir),
            "materialized_file": str(input_file) if input_file else None,
            "brief_word_count": project_input.brief_word_count,
            "generated_file": project_input.generated_file,
            "error": None if ok else "chat brief is empty or could not be materialized",
        }
        input_gate = _gates.direct_gate("chat-brief", ok, input_payload)
    else:
        ok, error = _projects.ensure_markdown_file(input_file, "requirements file") if input_file else (False, "requirements file missing")
        input_gate = _gates.direct_gate(
            "requirements-file",
            ok,
            {"path": str(input_file) if input_file else None, "error": error if error else None},
        )

    jobs = [("doctor", _gates.append_strict(["doctor", "--plugin-root", str(plugin_root)], mode), True)]
    if any((planning_dir / name).exists() for name in _artifacts.PROJECT_SESSION_FILES):  # Else no run to read yet.
        jobs.append(("status", ["status", "--path", str(planning_dir)], False))
    gates = [input_gate, *_gates.run_internal_gate_batch(jobs)]
    return _gates.flight_payload(
        phase="project",
        stage="preflight",
        mode=mode,
        gates=gates,
        extras={
            "planning_dir": str(planning_dir),
            "plugin_root": str(plugin_root),
            "input_mode": project_input.input_mode,
            "input_file": str(input_file) if input_file else None,
        },
    )


def project_postflight_report(planning_dir: Path, args: argparse.Namespace) -> dict[str, Any]:
    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="project", stage="postflight", mode=mode, gates=[])
    jobs: list[tuple[str, list[str], bool]] = []
    if _artifacts.interview_artifact(planning_dir, "project"):
        jobs.append(("lint-interview", _gates.append_strict(["lint-interview", "--phase", "project", "--planning-dir", str(planning_dir)], mode), True))
    jobs.extend(
        [
            ("lint-project-manifest", ["lint-project-manifest", "--planning-dir", str(planning_dir), "--strict"], True),
            ("status", ["status", "--path", str(planning_dir)], False),
        ]
    )
    gates = _gates.run_internal_gate_batch(jobs)
    target_dir = _storage.resolve_path(getattr(args, "target_dir", None) or ".")
    architecture, warnings = _architecture.gate(planning_dir, target_dir)
    gates.append(architecture)
    extras = {"planning_dir": str(planning_dir), **({"warnings": warnings} if warnings else {})}
    return _gates.flight_payload(phase="project", stage="postflight", mode=mode, gates=gates, extras=extras)


def plan_preflight_report(spec_file: Path, args: argparse.Namespace) -> dict[str, Any]:
    from ..testing import mutation_plan

    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="plan", stage="preflight", mode=mode, gates=[])
    plugin_root = _storage.resolve_path(getattr(args, "plugin_root", None)) if getattr(args, "plugin_root", None) else _storage.current_plugin_root()
    planning_dir = spec_file.parent
    target_dir = _storage.resolve_path(getattr(args, "target_dir", None)) if getattr(args, "target_dir", None) else Path.cwd()
    ok, error = _projects.ensure_markdown_file(spec_file, "spec file")
    evidence_command = ["codebase-evidence", "--target-dir", str(target_dir), "--planning-dir", str(planning_dir)]
    if getattr(args, "write_evidence", False):
        evidence_command.append("--write")
    depth = _artifacts.planning_depth(planning_dir, getattr(args, "depth", _policy.DEFAULT_DEPTH) or _policy.DEFAULT_DEPTH)
    jobs: list[tuple[str, list[str], bool]] = [
        ("doctor", _gates.append_strict(["doctor", "--plugin-root", str(plugin_root)], mode), True),
    ]
    if getattr(args, "write_evidence", False) or not _policy.is_lean_depth(depth):
        jobs.insert(1, ("codebase-evidence", evidence_command, False))
    gates = [
        _gates.direct_gate("spec-file", ok, {"path": str(spec_file), "error": error if error else None}),
        *_gates.run_internal_gate_batch(jobs),
    ]
    return _gates.flight_payload(
        phase="plan",
        stage="preflight",
        mode=mode,
        gates=gates,
        extras={"planning_dir": str(planning_dir), "plugin_root": str(plugin_root), "target_dir": str(target_dir),
                "mutation_plan": mutation_plan.preflight(target_dir, [spec_file])},
    )


def implement_preflight_report(
    sections_dir: Path,
    target_dir: Path,
    args: argparse.Namespace,
    *,
    progress: dict[str, Any] | None = None,
    artifact_payload: dict[str, Any] | None = None,
    admission_payload: dict[str, Any] | None = None,
    repo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="implement", stage="preflight", mode=mode, gates=[])
    planning_dir = sections_dir.parent
    depth = _artifacts.planning_depth(planning_dir, getattr(args, "depth", _policy.DEFAULT_DEPTH) or _policy.DEFAULT_DEPTH)
    profile = getattr(args, "profile", "solo")
    strict = mode == "strict"
    repo = repo or (_storage.git_info(target_dir) if target_dir.exists() else {"available": False, "root": None})
    gates = [
        _gates.direct_gate("sections-directory", sections_dir.exists() and sections_dir.is_dir(), {"sections_dir": str(sections_dir)}),
        _gates.direct_gate("target-directory", target_dir.exists() and target_dir.is_dir(), {"target_dir": str(target_dir)}),
    ]
    if not getattr(args, "implementation_root", None):
        admission = admission_payload or plan_admission_report(planning_dir, depth=depth, profile=profile,
                                                               target_dir=target_dir)
        gates.extend(admission["gates"])
    else:
        # Detached v1 admission retains its pinned artifact/readiness contract.
        artifact_payload = artifact_payload or _validation.plan_artifacts_payload(
            planning_dir, argparse.Namespace(profile=profile, strict=True, allow_compact=False),
        )
        gates.append(_gates.direct_gate("lint-plan-artifacts", bool(artifact_payload.get("success")), artifact_payload))
        for name, analyze in (
            ("sections", lambda: _validation.section_analysis(planning_dir, depth, allow_compatibility=False)),
            ("traceability", lambda: _traceability.traceability_analysis(planning_dir)),
            ("implementation-readiness", lambda: _scoring.implementation_readiness_analysis(planning_dir, 8)),
        ):
            findings, extras = analyze()
            payload = _quality.quality_payload(name, findings, extras, profile, strict)
            gates.append(_gates.direct_gate(name if name == "traceability" else f"lint-{name}", payload["success"], payload))
    warnings: list[str] = []
    if repo.get("is_protected_branch"):
        warnings.append(f"Current branch is protected-looking: {repo.get('branch')}")
    if repo.get("available") and not repo.get("working_tree_clean"):
        warnings.append(f"Working tree has {len(repo.get('dirty_files', []))} uncommitted change(s)")
    dirty_files = list(repo.get("dirty_files", []))
    git_payload = {
        key: repo.get(key)
        for key in ("available", "root", "branch", "is_protected_branch", "working_tree_clean")
    }
    git_payload["dirty_file_count"] = len(dirty_files)
    if dirty_files:
        git_payload["dirty_files"] = dirty_files[:12]
    if len(dirty_files) > 12:
        git_payload["dirty_files_truncated"] = True
    extras = {"planning_dir": str(planning_dir), "target_dir": str(target_dir), "git": git_payload, "warnings": warnings}
    if not getattr(args, "implementation_root", None):
        from ..testing import mutation_plan

        extras["mutation_plan"] = mutation_plan.preflight(target_dir, sections_dir.glob("section-*.md"))
    return _gates.flight_payload(
        phase="implement",
        stage="preflight",
        mode=mode,
        gates=gates,
        extras=extras,
    )


def implement_postflight_report(
    planning_dir: Path, args: argparse.Namespace, *, candidate_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    with _session.read_phase():
        return _implement_postflight_report(planning_dir, args, candidate_state=candidate_state)


def _implement_postflight_report(
    planning_dir: Path, args: argparse.Namespace, *, candidate_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    from ..changes import integrity
    from ..project import lessons, rule_gate
    from ..checks import mutable_inputs, verification

    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="implement", stage="postflight", mode=mode, gates=[])
    depth = _artifacts.planning_depth(planning_dir, getattr(args, "depth", _policy.DEFAULT_DEPTH) or _policy.DEFAULT_DEPTH)
    profile = getattr(args, "profile", "solo")
    target_dir = mutable_inputs.target_directory(planning_dir, getattr(args, "target_dir", None))
    recording_status = _state.implementation_recording_status(planning_dir, candidate_state, target_dir=target_dir)
    final_state_gates = recording_status["sections_recorded_complete"]
    plan_args = argparse.Namespace(depth=depth, profile=profile, strict=True, flight_mode="strict", write_report=False)
    jobs = plan_gate_jobs(planning_dir, plan_args)
    if getattr(args, "diff_file", None) or getattr(args, "staged", False):
        command = ["implementation-drift", "--planning-dir", str(planning_dir), "--repo", str(target_dir), "--profile", profile]
        if getattr(args, "diff_file", None):
            command.extend(["--diff-file", str(_storage.resolve_path(args.diff_file))])
        if getattr(args, "staged", False):
            command.append("--staged")
        jobs.append(("implementation-drift", _gates.append_strict(command, mode), True))
    if getattr(args, "section_file", None):
        command = ["patch-scope", "--section-file", str(_storage.resolve_path(args.section_file)), "--repo", str(target_dir), "--profile", profile]
        if getattr(args, "diff_file", None):
            command.extend(["--diff-file", str(_storage.resolve_path(args.diff_file))])
        if getattr(args, "staged", False):
            command.append("--staged")
        jobs.append(("patch-scope", _gates.append_strict(command, mode), True))
    progress_state = recording_status["section_progress"].get("state")
    # Only a section record's own flight passes a candidate; standalone postflight is final.
    final = candidate_state is None
    progress_gates: list[dict[str, Any]] = []
    if progress_state in {"invalid_index", "no_index"}:
        progress_gates.append(_gates.direct_gate(
            "sections-index",
            False,
            {
                "section_progress": recording_status["section_progress"],
                "message": "Implementation postflight requires a valid sections/index.md.",
            },
        ))
    else:
        if final_state_gates or (final and recording_status["invalid_completed_sections"]):
            findings, extras = _state.implementation_state_analysis(planning_dir, candidate_state, target_dir=target_dir)
            state_payload = _quality.quality_payload("implementation-state", findings, extras, profile, mode == "strict")
            progress_gates.append(_gates.direct_gate("lint-implementation-state", state_payload["success"], state_payload))
        if not final_state_gates:
            # State lint blocks unrecorded sections only under --flight strict, so this gate fails final postflight.
            remaining, carried = recording_status["remaining_sections"], recording_status.get("carried_sections", {})
            reason = ({"error": "Final implementation postflight requires every section recorded complete"
                                + (f"; remaining: {', '.join(remaining)}." if remaining else ".")
                                + (f" Another checkout recorded {', '.join(sorted(carried))}: record each here too, with a "
                                   "failing and a passing run of its own, as status directs." if carried else "")} if final
                      else {"deferred_gate": "lint-implementation-state",
                            "message": "Implementation state lint is deferred until all sections are recorded complete."})
            progress_gates.append(_gates.direct_gate(
                "implementation-progress",
                not final,
                {
                    "recording_state": recording_status["recording_state"],
                    "recorded_sections": recording_status["recorded_sections"],
                    "remaining_sections": remaining,
                    **reason,
                },
                required=final,
            ))
    if getattr(args, "write_report", False):
        jobs.append(("report", ["report", "--planning-dir", str(planning_dir), "--depth", depth, "--profile", profile], False))
    gates = [*run_plan_gates(planning_dir, plan_args, jobs), *progress_gates]
    integration = None
    skipped: list[str] = []
    if final and final_state_gates:
        integration = verification.integration_report(planning_dir, target_dir)
        gates.append(_gates.direct_gate("integration-verification", integration["success"], integration))
        if (scan := integrity.postflight_report(planning_dir, target_dir)) is not None:
            gates.append(_gates.direct_gate("test-integrity", scan["success"], scan))
        from ..implement import actions
        from ..checks import differential
        from ..testing import mutation_gate, sealed

        # Every section is recorded here, so none is unproven: this gate and unproven-sections never meet.
        review = actions.whole_change_review(planning_dir)
        if review.get("deferred_sections"):
            # No section review saw these sections, so only whole-change rulings that declare each close them.
            uncovered = review["uncovered_sections"]
            gates.append(_gates.direct_gate("whole-change-review", not uncovered, {
                **{key: review[key] for key in ("state", "deferred_sections", "uncovered_sections", "error") if key in review},
                "message": ("Sections recorded with review status deferred need the latest whole-change rulings, from "
                            "a review that ran after their records, to declare each uncovered section right after the "
                            "model: implement-progress --stage review --notes 'Whole-change rulings: <model>: "
                            "Reviewed: <section>, <section>. <rulings>'. The declaration holds section IDs only; a "
                            "section named elsewhere, or under Not reviewed, stays uncovered."),
            }))

        gates.extend(gate for gate in (sealed.gate(planning_dir, target_dir, final=True),
                                       mutation_gate.gate(planning_dir, target_dir),
                                       differential.gate(planning_dir, target_dir)) if gate)
        if (lessons_report := lessons.check(target_dir)) is not None:
            gates.append(_gates.direct_gate("lessons", lessons_report["success"], lessons_report))
        rules_report = rule_gate.gate_report(planning_dir, target_dir)
        gates.append(_gates.direct_gate("rules", rules_report["success"], rules_report))
        # A passing gate keeps only its state, so these gates' warnings, such as a skipped source or a lesson
        # waiting for the next run, are reported beside them.
        skipped = [*(lessons_report or {}).get("warnings", []), *rules_report.get("warnings", [])]
    if final and recording_status["pending_sections"]:
        gates.append(_gates.direct_gate("pending-completion", False, {
            "pending_sections": recording_status["pending_sections"],
            "message": "Retry completion recording to resolve pending or failed postflight checks.",
        }))
    if final and recording_status["unproven_sections"]:
        progress_path = _storage.progress_path(planning_dir / "implementation")
        gates.append(_gates.direct_gate("unproven-sections", False, {
            "findings": [_quality.finding("high", f"section-{entry['outcome']}", _readable_run.unproven_summary(section, entry),
                                          progress_path, f"Ask the user to rule: {_state.RULING}.").to_dict()
                         for section, entry in recording_status["unproven_sections"].items()],
            "message": "Blocked and disputed sections are unproven: report them first and claim only recorded sections done.",
        }))
        # An unproven plan never reaches Finish, so its recorded work still faces Finish's test-integrity scan.
        if (scan := integrity.postflight_report(planning_dir, target_dir)) is not None:
            gates.append(_gates.direct_gate("test-integrity", scan["success"], scan))
    return _gates.flight_payload(
        phase="implement",
        stage="postflight",
        mode=mode,
        gates=gates,
        extras={"planning_dir": str(planning_dir), "target_dir": str(target_dir), **recording_status,
                "integration_verification": integration,
                **({"warnings": list(dict.fromkeys(skipped))} if skipped else {})},
    )


def release_preflight_report(plugin_root: Path, args: argparse.Namespace) -> dict[str, Any]:
    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="release", stage="preflight", mode=mode, gates=[])
    gates = _gates.run_internal_gate_batch(
        [
            ("doctor", _gates.append_strict(["doctor", "--plugin-root", str(plugin_root)], mode), True),
            ("eval-suite", ["eval-suite", "--examples-dir", str(plugin_root / "examples")], False),
        ]
    )
    return _gates.flight_payload(phase="release", stage="preflight", mode=mode, gates=gates, extras={"plugin_root": str(plugin_root)})


def release_postflight_report(plugin_root: Path, args: argparse.Namespace) -> dict[str, Any]:
    mode = _gates.effective_flight_mode(args)
    if mode == "off":
        return _gates.flight_payload(phase="release", stage="postflight", mode=mode, gates=[])
    command = ["release-check", "--plugin-root", str(plugin_root)]
    if getattr(args, "run_tests", False):
        command.append("--run-tests")
    gates = [_gates.run_internal_gate("release-check", command, timeout_seconds=600)]
    return _gates.flight_payload(phase="release", stage="postflight", mode=mode, gates=gates, extras={"plugin_root": str(plugin_root)})


def preflight(args: argparse.Namespace) -> int:
    if args.phase == "project":
        project_input, error = _projects.resolve_project_input(args, materialize_chat=False)
        if error:
            return _output.print_json({"success": False, "error": error}, 1)
        payload = project_preflight_report(project_input, args)
    elif args.phase == "plan":
        if not args.file:
            return _output.print_json({"success": False, "error": "--file is required for plan preflight"}, 1)
        payload = plan_preflight_report(_storage.resolve_path(args.file), args)
    elif args.phase == "implement":
        if not args.sections_dir:
            return _output.print_json({"success": False, "error": "--sections-dir is required for implement preflight"}, 1)
        payload = implement_preflight_report(_storage.resolve_path(args.sections_dir), _storage.resolve_path(args.target_dir or os.getcwd()), args)
    else:
        payload = release_preflight_report(_storage.resolve_path(args.plugin_root or _storage.current_plugin_root()), args)
    return _output.print_json(payload, 0 if payload["success"] else 1)


def _finished(payload: dict[str, Any]) -> bool:
    """A final postflight that passed with every section recorded, in any mode."""
    return bool(payload["success"] and payload.get("sections_recorded_complete"))


def postflight(args: argparse.Namespace) -> int:
    if args.phase in {"plan", "implement"} and (args.planning_dir or args.sections_dir):
        from ..implement import direct, state_first
        from ..implement.usage import with_usage

        planning_dir = _storage.resolve_path(args.planning_dir or str(_storage.resolve_path(args.sections_dir).parent))
        for workflow in (direct, state_first):
            if workflow.active(planning_dir):
                payload = workflow.postflight_report(planning_dir, args.phase)
                if _finished(payload):
                    with_usage(payload, planning_dir, link=True)
                return _output.print_json(payload, 0 if payload["success"] else 1)
    if args.phase == "project":
        if not args.planning_dir:
            return _output.print_json({"success": False, "error": "--planning-dir is required for project postflight"}, 1)
        planning_dir = _storage.resolve_path(args.planning_dir)
        payload = project_postflight_report(planning_dir, args)
        if payload["gates"] and all(gate["success"] for gate in payload["gates"]):  # Whatever the mode lets pass.
            try:
                _brief.keep(planning_dir, _projects.read_manifest(planning_dir, []))
            except (OSError, ValueError) as exc:  # Such as a unit's record it cannot read.
                return _output.print_json({"success": False, **_output.error_fields(exc)}, 1)
    elif args.phase == "plan":
        if not args.planning_dir:
            return _output.print_json({"success": False, "error": "--planning-dir is required for plan postflight"}, 1)
        payload = plan_postflight_report(_storage.resolve_path(args.planning_dir), args, standalone=True)
    elif args.phase == "implement":
        planning_dir = _storage.resolve_path(args.planning_dir) if args.planning_dir else (_storage.resolve_path(args.sections_dir).parent if args.sections_dir else None)
        if planning_dir is None:
            return _output.print_json({"success": False, "error": "--planning-dir or --sections-dir is required for implement postflight"}, 1)
        try:
            payload = implement_postflight_report(planning_dir, args)
        except _models.PlanningDepthError:
            raise
        except (OSError, ValueError) as exc:
            return _output.print_json({"success": False, "planning_dir": str(planning_dir), "error": str(exc)}, 1)
        if _finished(payload):
            from ..changes import provenance

            # Finish: map each section's surviving hunks while its commits and records are at hand.
            payload["provenance"] = provenance.finish(planning_dir, Path(payload["target_dir"]))
            with_usage(payload, planning_dir, link=True)
    else:
        payload = release_postflight_report(_storage.resolve_path(args.plugin_root or _storage.current_plugin_root()), args)
    return _output.print_json(payload, 0 if payload["success"] else 1)
