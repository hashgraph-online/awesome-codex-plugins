"""Set up a plan or go on with one: its settings, its draft and the next step, as `plan-setup` prints them."""

from __future__ import annotations

import argparse
import os

from ..core import output as _output
from ..core import storage as _storage
from ..core.model_names import check_models
from ..implement import actions as _actions
from ..project import projects as _projects
from . import artifacts as _artifacts
from . import flights as _flights
from . import gates as _gates
from . import sections as _sections


def plan_setup(args: argparse.Namespace) -> int:
    from .planning_contract import create_plan_scaffold, plan_written

    spec_file = _storage.resolve_path(args.file)
    ok, error = _projects.ensure_markdown_file(spec_file, "spec file")
    if not ok:
        return _output.print_json({"success": False, "error": error}, 1)

    planning_dir = spec_file.parent
    from ..adopt import observed
    from ..implement import direct, state_first

    if observed.is_observed(_storage.read_text(spec_file)):
        return _output.print_json({"success": False, "error": (
            f"{planning_dir.name}/{spec_file.name} says what the code does already. Plan a change to that as a unit of its own, "
            "with a row and a spec in the same project.")}, 1)

    if direct.active(planning_dir):
        return direct.redirect(planning_dir)
    state_first_plan = getattr(args, "state_first", False) or state_first.active(planning_dir)
    if (error := check_models(args, "model", recorded=not state_first_plan)) is not None:
        return error
    if state_first_plan:
        return state_first.plan_setup(args, spec_file)
    config_path = planning_dir / "zagrosi_plan_config.json"
    legacy_config_path = planning_dir / "deep_plan_config.json"
    if not config_path.exists() and legacy_config_path.exists():
        config_path = legacy_config_path
    mode = "resume" if config_path.exists() else "new"
    if config_path.exists():
        config = _artifacts.planning_config(planning_dir)
    else:
        config = {
            "initial_file": str(spec_file),
            "planning_dir": str(planning_dir),
            "plugin_root": str(_storage.resolve_path(args.plugin_root)) if args.plugin_root else None,
            "review_mode": args.review_mode,
            "depth_mode": args.depth,
            "workflow": "zagrosi-plan",
            "created_at": _storage.now_iso(),
        }
        # Written only with a new plan: receipts digest this config, so a resumed setup never rewrites it.
        if getattr(args, "model", None):
            config["model"] = args.model
    from ..testing import sealed

    detached, choice = getattr(args, "for_detached", False), getattr(args, "sealed_tests", None)
    # The target or its Git data may be unreadable, so look before writing a draft: a retry would take it for a plan.
    target = _storage.resolve_path(args.target_dir or os.getcwd())
    drafting = not (detached or plan_written(planning_dir))
    policy = None
    if mode == "new" and (drafting or choice in {"on", "off"}):  # Detached and written plans take explicit choices only.
        policy = sealed.default_policy(choice or "auto", config["depth_mode"], target)
    scaffold = create_plan_scaffold(spec_file, config.get("depth_mode", args.depth), detached=detached)
    warnings: list[str] = []
    if mode == "new":
        if scaffold["created"]:
            config["compatibility_policy"] = "declared"
        if policy:
            config["sealed_tests"] = {"policy": policy}
        _storage.write_json(config_path, config)
    elif choice in {"on", "off"}:
        warnings.extend(sealed.change_policy(config_path, config, choice, planning_dir))
    artifacts = _artifacts.plan_artifact_state(planning_dir)
    files = {name: artifacts[name] for name in ("research", "interview", "spec", "plan", "integration_notes")}
    files["plan_tdd"] = artifacts["tdd"]
    reviews = [str(path) for path in _storage.entries(planning_dir / "reviews", "*.md")]
    section_progress = _sections.check_section_progress(planning_dir)

    if scaffold["unfinished"]:
        resume_step = 11
        resume_label = "write_plan"
    elif section_progress["state"] == "complete":
        resume_step = None
        resume_label = "complete"
    elif section_progress["state"] in {"has_index", "partial"}:
        resume_step = 19
        resume_label = "write_sections"
    elif files["plan"] and (reviews or artifacts["review"] or config.get("review_mode") == "skip"):
        resume_step = 18
        resume_label = "create_section_index"
    elif files["plan"]:
        resume_step = 13
        resume_label = "review_plan"
    else:
        resume_step = 11
        resume_label = "write_plan"

    if files["interview"]:
        warnings.extend(_projects.interview_warning_messages(planning_dir, "plan"))

    payload = {
        "success": True,
        "mode": mode,
        "planning_dir": str(planning_dir),
        "config_path": str(config_path),
        "initial_file": str(spec_file),
        "review_mode": config.get("review_mode", args.review_mode),
        "depth_mode": config.get("depth_mode", args.depth),
        "resume_step": resume_step,
        "resume_label": resume_label,
        "files_found": {k: str(v) for k, v in files.items() if v},
        "reviews": reviews,
        "section_progress": section_progress,
        "scaffold": scaffold,
        "sealed_tests": sealed.setup_summary(config),
        "warnings": warnings,
    }
    if _gates.effective_flight_mode(args) != "off":
        payload["preflight"] = _flights.plan_preflight_report(spec_file, args)
        payload["success"] = bool(payload["preflight"]["success"])
    payload["commands"] = _actions.plan_commands(
        planning_dir, config.get("depth_mode", args.depth), target, detached=detached,
    )
    payload["artifacts_created"] = mode == "new" or bool(scaffold["created"])
    return _output.print_json(payload, 0 if payload["success"] else 1)
