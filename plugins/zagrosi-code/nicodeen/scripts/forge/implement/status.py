"""The `status` command: where a plan, a small change or a project stands, and its next step."""

from __future__ import annotations

from typing import Any
from pathlib import Path
import argparse
import os
import shlex
import sys

from ..checks import mutable_inputs as _mutable_inputs
from ..core import models as _models
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..issues import issue_record as _issue_record
from ..parallel import parallel_marker as _parallel_marker
from ..plan import artifacts as _artifacts
from ..plan import planning_contract as _planning_contract
from ..plan import sections as _sections
from ..project import questions as _questions
from . import actions as _actions
from . import debugging as _debugging
from . import resume as _resume
from . import state as _state

START = f"start {_policy.skill_ref('project')} or {_policy.skill_ref('plan')}"


def detached_status(path: Path, implementation_root: Path) -> int:
    """Locate the next authority check without performing recovery."""
    from ..detached import detached_authority as _detached_authority
    from ..detached import detached_contract as _detached_contract

    try:
        _detached_contract.require_detached_host()
        planning_dir = _detached_authority.recover_planning_dir_from_detached_root(str(implementation_root))
    except _models.DetachedImplementationError as exc:
        return _output.print_json(_models.detached_error_payload(exc, path=str(path)), 1)
    except OSError as exc:
        return _output.print_json(_models.detached_io_error_payload(exc, path=str(path)), 1)
    command = shlex.join([
        sys.executable, str(_storage.current_plugin_root() / "scripts/zagrosi_skills.py"),
        "next-section", "--planning-dir", str(planning_dir),
        "--implementation-root", str(implementation_root),
    ])
    return _output.print_json({
        "success": True,
        "mode": "detached-frozen",
        "path": str(path),
        "planning_dir": str(planning_dir),
        "implementation_root": str(implementation_root),
        "readiness_verified": False,
        "next_action": "reopen detached authorities and select the next section",
        "next_command": command,
    })


def status(args: argparse.Namespace) -> int:
    try:
        return _status(args)
    except _models.PlanningDepthError:
        raise
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "path": str(args.path), "error": str(exc)}, 1)


def with_debug(payload: dict[str, Any], planning_dir: Path, own_action: bool) -> dict[str, Any]:
    """Add the saved debug case; it leads where the payload has no next step of its own (no plan or project ledger),
    while its cause is unknown, when fixes must stop, or once damaged, and then the payload's own command goes. Add what
    is known of the GitHub issues behind the plan too: a change nobody has settled leads before all else."""
    try:
        debug = _debugging.view(planning_dir)
    except (OSError, ValueError) as exc:
        path = _debugging.record_path(planning_dir)
        debug = {"path": str(path), "state": "damaged", "error": str(exc),
                 "next_action": f"restore {path}, or move it aside to start a new record"}
    if debug is not None:
        payload["debug"] = debug
        # A damaged record refuses every later entry, and fails traceability with a plan, so its remedy leads.
        if not own_action or debug.get("probe_required") or debug["state"] in {"investigating", "escalate", "damaged"}:
            payload["next_action"] = debug["next_action"]
            payload.pop("next_command", None)
    if issues := _issue_record.note(planning_dir):
        payload["issues"] = issues
        if issues["changed"]:
            payload |= {"next_action": "ask the user about what changed in the issues, before more is built",
                        "next_command": issues["next_command"]}
    return payload


_SAVED_FILES = ("zagrosi_implement_config.json", "zagrosi_implement_state.json", *_policy.PROGRESS_FILES)


def _holds_records(folder: Path) -> bool:
    """Whether an `implementation` folder holds the records of the plan above it. The settings of a detached root name
    that root, and a plan kept in a folder of this name holds no such records itself."""
    config = folder / _SAVED_FILES[0]
    settings = _storage.load_json(config) if _storage.has_record(config) else None
    return not (isinstance(settings, dict) and "implementation_root" in settings) and any(
        os.path.lexists(folder / name) for name in (*_SAVED_FILES, "verification", "code_review"))


def _locate(path_text: str) -> tuple[Path, Path, Path | None]:
    raw_path = _storage.absolute_path_no_follow(path_text)
    # Saved implementation files, the debug record included, name their planning directory, even once moved aside.
    debug_record = raw_path == _debugging.record_path(raw_path.parent.parent)
    candidate = raw_path.parent if debug_record or raw_path.name in _SAVED_FILES else raw_path
    mutable_root = candidate.parent if candidate.name == "implementation" and (
        debug_record or _storage.has_record(candidate.parent / "sections/index.md")
        or _storage.has_record(_debugging.record_path(candidate.parent)) or _holds_records(candidate)) else None
    return raw_path, candidate, mutable_root


def _detached(candidate: Path, mutable_root: Path | None) -> bool:
    detached_config = candidate / "zagrosi_implement_config.json"
    return mutable_root is None and (detached_config.exists() or detached_config.is_symlink())


def detached(path_text: str) -> bool:
    return _detached(*_locate(path_text)[1:])


def _status(args: argparse.Namespace) -> int:
    raw_path, candidate, mutable_root = _locate(args.path)
    if _detached(candidate, mutable_root):
        return detached_status(raw_path, candidate)
    payload = status_payload(args.path)
    from ..project import ledger, ledger_text
    from .usage import with_usage

    return _output.print_json(with_usage(payload, Path(payload["planning_dir"])), 0 if payload["success"] else 1,
                              text=ledger_text.status_text if payload.get("mode") == ledger.MODE else None)


def _no_run(planning_dir: Path) -> dict[str, Any]:
    """Why a folder holds no run, such as a repository root whose plans lie deeper."""
    return {"error_code": "no-forge-run",
            "error": (f"No saved {_policy.PRODUCT} run in {planning_dir}." if planning_dir.exists()
                      else f"{planning_dir} does not exist."),
            "next_action": f"pass the folder that holds the saved run, or {START}"}


def planning_folder(path_text: str) -> Path:
    """The folder of the plan that `status` reads for a path: one of the plan's records, or its folder of sections or
    implementation records, names it too."""
    mutable_root = _locate(path_text)[2]
    if mutable_root is not None:
        return _storage.resolve_path(mutable_root)
    path = _storage.resolve_path(path_text)
    if path.is_file():
        path = path.parent
    return path.parent if path.name == "sections" else path


def _target_unsure(planning_dir: Path) -> str | None:
    """How to settle where the plan's target is, when only a guess tells."""
    try:
        _mutable_inputs.target_directory(planning_dir)
    except _state.TargetUnsure as exc:
        return str(exc)
    return None


def status_payload(path_text: str, *, check_fresh: bool = True) -> dict[str, Any]:
    """The mutable, state-first, Direct or project status of a planning path, or why it has none; the caller rules
    out detached roots. `check_fresh=False` is for callers that show no next action: it leaves the source tree unread, and
    a project's ledger, which reads every unit's records."""
    path, planning_dir = _storage.resolve_path(path_text), planning_folder(path_text)
    from . import direct, state_first

    if direct.active(planning_dir):
        return with_debug(direct.status_payload(planning_dir, check_fresh=check_fresh), planning_dir, True)
    if state_first.active(planning_dir):
        return with_debug(state_first.status_payload(planning_dir, check_fresh=check_fresh), planning_dir, True)
    project_state, legacy_project_state = (planning_dir / name for name in _artifacts.PROJECT_SESSION_FILES)
    if not _storage.looked_up(project_state).exists() and _storage.looked_up(legacy_project_state).exists():
        project_state = legacy_project_state
    plan_config = planning_dir / "zagrosi_plan_config.json"
    legacy_plan_config = planning_dir / "deep_plan_config.json"
    if not plan_config.exists() and legacy_plan_config.exists():
        plan_config = legacy_plan_config
    section_progress = _sections.check_section_progress(planning_dir)
    implementation_state = _state.implementation_state_path(planning_dir)
    files = {
        "project_manifest": (str(planning_dir / "project-manifest.md")
                             if _storage.has_record(planning_dir / "project-manifest.md") else None),
        "zagrosi_project_state": str(project_state) if project_state.exists() else None,
        "zagrosi_plan_config": str(plan_config) if plan_config.exists() else None,
        "implementation_state": str(implementation_state) if implementation_state.exists() else None,
    }
    files = {key: value for key, value in files.items() if value}
    has_plan = plan_config.exists() or section_progress["state"] != "no_index"
    if not (has_plan or files or _storage.has_record(_debugging.record_path(planning_dir))):
        from ..adopt import adopt_ledger

        if adopted := adopt_ledger.status(planning_dir):
            return adopted
        return {"success": False, "path": str(path), "planning_dir": str(planning_dir), **_no_run(planning_dir)}
    if not has_plan and "project_manifest" in files:
        from ..project import ledger

        view = (ledger.project_ledger(planning_dir) if check_fresh
                else {"mode": ledger.MODE, "next_action": "read the project's ledger with status"})
        return with_debug({"success": True, "path": str(path), "planning_dir": str(planning_dir), "files": files,
                            **view, **_parallel_marker.held(planning_dir)}, planning_dir, True)
    plan_artifacts = _artifacts.plan_artifact_state(planning_dir) if has_plan else None
    plan_config_payload = _artifacts.planning_config(planning_dir)
    next_action = START
    details: dict[str, Any] = {}
    if has_plan:
        next_action = _artifacts.next_plan_action(plan_artifacts or {}, section_progress, plan_config_payload)
        if _planning_contract.scaffold_unfinished(planning_dir):
            details["scaffold_unfinished"] = True
            next_action = "complete the draft plan: choose section boundaries, fill the contract, and record review"
        elif section_progress["state"] == "complete" and (unsure := _target_unsure(planning_dir)):
            next_action = unsure
        elif section_progress["state"] == "complete":
            from . import readiness as _readiness

            target = _mutable_inputs.target_directory(planning_dir)
            readiness = _readiness.mutable_admitted_readiness(planning_dir, target_dir=target)
            details.update({key: value for key, value in readiness.items() if key != "success"})
            if not readiness["admission"]["success"]:
                # The checks refuse a plan with a record they cannot open, which is no finding to repair.
                unread = next((gate["payload"]["error"] for gate in readiness["admission"]["gates"]
                               if gate.get("payload", {}).get("error_code") == "planning-unreadable"), None)
                next_action = (f"restore an unreadable record. {unread}" if unread else
                               "repair planning admission findings before implementation")
            else:
                pending = readiness["pending_sections"]
                if pending:
                    brief = _resume.resume_brief(planning_dir, pending[0], target_dir=target)
                    details["resume"] = brief
                    next_action = brief["next_action"] if brief else "recheck pending completion state"
                elif not check_fresh:
                    next_action = "read the next action with status"
                elif readiness["next_section"] and implementation_state.exists():
                    from . import needed_proof as _needed_proof

                    section = readiness["next_section"]
                    brief = _resume.resume_brief(planning_dir, section, target_dir=target)
                    details["resume"] = brief
                    unread = _state.unreadable_contract(planning_dir, section, target)
                    next_action = (f"restore an unreadable record. {unread}" if unread else
                                   brief["next_action"] if brief else
                                   _needed_proof.start_action(planning_dir, section, target))
                elif readiness["remaining_sections"] and not readiness["ready_sections"]:
                    waits = _questions.waiting(planning_dir, readiness["remaining_sections"])
                    brief = _resume.resume_brief(planning_dir, next(iter(waits)), target_dir=target) if waits else None
                    next_action = brief["next_action"] if brief else "resolve blocked section dependencies"
                elif not readiness["remaining_sections"]:
                    details.update(_actions.implementation_commands(planning_dir, target_dir=target))
                    next_action = details["next_action"]
    elif project_state.exists():
        next_action = "finish project manifest/spec generation"

    payload: dict[str, Any] = {
        "success": True,
        "path": str(path),
        "planning_dir": str(planning_dir),
        "files": files,
        "section_progress": section_progress,
        "next_action": next_action,
        **details,
    }
    if plan_artifacts is not None:
        payload["plan_artifacts"] = _artifacts.plan_artifact_payload(plan_artifacts)
    held = _parallel_marker.held(planning_dir, _state.load_implementation_config(planning_dir).get("target_dir", ""))
    return with_debug(payload | held, planning_dir, has_plan)
