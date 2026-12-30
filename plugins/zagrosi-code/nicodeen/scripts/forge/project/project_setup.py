"""Set up a project from a brief or a requirements file, and create the folder of each split: `project-setup`, `project-create-dirs`."""

from __future__ import annotations

import argparse

from ..core import output as _output
from ..core import plan_blocks as _plan_blocks
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import artifacts as _artifacts
from ..plan import flights as _flights
from ..plan import gates as _gates
from . import architecture as _architecture
from . import projects as _projects


def project_setup(args: argparse.Namespace) -> int:
    project_input, error = _projects.resolve_project_input(args)
    if error or project_input is None:
        return _output.print_json({"success": False, "error": error}, 1)

    input_file = project_input.input_file
    planning_dir = project_input.planning_dir
    try:
        sessions = _artifacts.project_sessions(planning_dir)
    except ValueError as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1)
    state_path, state = sessions[0] if sessions else (planning_dir / _artifacts.PROJECT_SESSION_FILES[0], {})
    state_dir = state_path.parent
    mode = "resume" if sessions else "new"

    if not sessions:
        state = {
            "initial_file": str(input_file) if input_file else None,
            "initial_source": project_input.input_mode,
            "created_at": _storage.now_iso(),
            "depth_mode": args.depth,
            "contract_version": _policy.PROJECT_CONTRACT_VERSION,
            "workflow": "zagrosi-project",
            _architecture.SESSION_KEY: True,
        }
        _storage.write_json(state_path, state)

    warnings: list[str] = list(project_input.warnings)
    if input_file and state.get("initial_file") and state.get("initial_file") != str(input_file):
        warnings.append(f"Session was created for {state.get('initial_file')}, now using {input_file}")
    if state.get("initial_source") and state.get("initial_source") != project_input.input_mode:
        warnings.append(f"Session was created from {state.get('initial_source')}, now using {project_input.input_mode}")

    manifest_path = planning_dir / "project-manifest.md"
    split_dirs, specs = _projects.split_specs(planning_dir)

    if split_dirs and len(specs) == len(split_dirs):
        resume_step = 7
        resume_label = "complete"
    elif split_dirs:
        resume_step = 6
        resume_label = "spec_generation"
    elif manifest_path.exists():
        resume_step = 4
        resume_label = "confirmation_or_directory_creation"
    else:
        resume_step = 2
        resume_label = "split_analysis"

    if _artifacts.interview_artifact(planning_dir, "project"):
        warnings.extend(_projects.interview_warning_messages(planning_dir, "project"))

    payload = {
        "success": True,
        "mode": mode,
        "planning_dir": str(planning_dir),
        "state_dir": str(state_dir),
        "initial_file": str(input_file) if input_file else None,
        "input_mode": project_input.input_mode,
        "generated_requirements_file": str(input_file) if project_input.generated_file and input_file else None,
        "brief_word_count": project_input.brief_word_count,
        "depth_mode": state.get("depth_mode", args.depth),
        "resume_step": resume_step,
        "resume_label": resume_label,
        "split_directories": [str(p) for p in split_dirs],
        "specs_complete": [str(p / "spec.md") for p in specs],
        "warnings": warnings,
    }
    if _gates.effective_flight_mode(args) != "off":
        payload["preflight"] = _flights.project_preflight_report(project_input, args)
        payload["success"] = bool(payload["preflight"]["success"])
    payload["artifacts_created"] = mode == "new"
    return _output.print_json(payload, 0 if payload["success"] else 1)


def create_split_folders(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    try:
        _artifacts.project_sessions(planning_dir)
    except ValueError as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1)
    manifest_path = planning_dir / "project-manifest.md"
    if not _storage.has_record(manifest_path):
        return _output.print_json({"success": False, "error": f"Missing manifest: {manifest_path}"}, 1)

    splits, errors = _plan_blocks.parse_numbered_manifest(_storage.read_text(manifest_path), "SPLIT_MANIFEST", _policy.SPLIT_RE)
    if errors:
        return _output.print_json({"success": False, "errors": errors}, 1)

    created: list[str] = []
    existing: list[str] = []
    missing_specs: list[str] = []
    adopted = _projects.read_manifest(planning_dir, []).ownership.adopted  # `adopt area` makes a folder once an area is taken over.
    for split in (split for split in splits if split not in adopted):
        directory = planning_dir / split
        if _storage.looked_up(directory).exists():
            existing.append(str(directory))
        else:
            directory.mkdir(parents=True)
            created.append(str(directory))
        spec_path = directory / "spec.md"
        if not _storage.looked_up(spec_path).exists() or not _storage.read_text(spec_path).strip():
            missing_specs.append(str(spec_path))

    payload = {
        "success": True,
        "planning_dir": str(planning_dir),
        "splits": splits,
        "created": created,
        "existing": existing,
        "missing_specs": missing_specs,
    }
    if _gates.effective_flight_mode(args) != "off":
        payload["postflight"] = _flights.project_postflight_report(planning_dir, args)
        payload["success"] = bool(payload["postflight"]["success"])
    return _output.print_json(payload, 0 if payload["success"] else 1)
