"""The resume brief: the section, next action, owned files and open rulings of a run, for `resume` and the context hooks."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from ..core import command_args as _command_args
from ..core import output as _output
from ..core import policy as _policy
from ..core import readable_run as _readable_run
from ..core import storage as _storage
from ..core import wording as _wording
from .hook_table import BRIEF_LIMIT


def resume(args: argparse.Namespace) -> int:
    planning = _storage.absolute_path_no_follow(args.planning_dir)
    try:
        view = run_view(planning)
        answer = {"success": True, **view, "brief": brief_text(view)} if view else _no_brief(planning)
    except (OSError, ValueError) as exc:
        answer = {"success": False, "error_code": "resume-failed", "error": str(exc)}
    return _output.print_json(answer, 0 if answer["success"] else 1)


def _no_brief(planning: Path) -> dict[str, Any]:
    """What `resume` answers where `run_view` finds no brief: for a file in a run, `resume` on the run's folder; else
    the `status` command, named only once it has read the run. Where `status` cannot, its refusal is the answer."""
    from ..plan import gates
    from ..team import command_guard

    answer = {"success": False, "error_code": "no-resume-brief", "error": f"No resume brief for {planning}."}
    run = _run_folder(planning)
    command_guard.check_records(run)  # As for a command given the run's folder.
    if run != planning and run_view(run):
        hint, command = "Pass its run's folder.", ["resume", "--planning-dir", str(run)]
    else:
        hint, command = "Read its run with status.", ["status", "--path", str(run)]
        gate = gates.run_internal_gate("status", command)
        if not gate["success"]:
            return answer | gate["payload"]
    return answer | {"error": f"{answer['error']} {hint}",
                     "next_command": _wording.shell_command(_command_args.command(*command))}


def _run_folder(path: Path) -> Path:
    """The folder of the run a file lies in, the nearest one, even where its records cannot be read; else the path."""
    from ..implement import status

    for folder in path.parents if path.is_file() else ():
        try:
            if status.detached(str(folder)):
                return folder
            payload = status.status_payload(str(folder), check_fresh=False)
        except (OSError, ValueError):
            return folder
        if payload.get("error_code") != "no-forge-run":
            return Path(payload["planning_dir"])
    return path


def _section_files(planning: Path, section: str) -> list[str]:
    from ..plan import ownership

    path = planning / "sections" / f"{section}.md"
    return ownership.extract_section_owned_paths(_storage.read_text(path)) if path.is_file() else []


def _open_rulings(payload: dict[str, Any]) -> list[str]:
    from ..implement import actions

    review = payload.get("whole_change_review") or {}
    rulings = [f"whole-change {note}" for note in review.get("notes", [])
               if review.get("state") == "fixing" and note.startswith(actions.WHOLE_CHANGE_FINDINGS)]
    resume = payload.get("resume") or {}
    if resume.get("verification_pending"):
        gates = ", ".join(map(str, resume.get("blocking_gates") or [])) or "none named"
        rulings.append(f"{resume.get('section')}: completion pending verification; blocking gates: {gates}")
    debug = payload.get("debug") or {}
    if debug.get("probe_required") or debug.get("state") in {"escalate", "awaiting_user", "damaged"}:
        rulings.append(f"debug case {debug['state']}: {debug.get('next_action')}")
    rulings.extend(f"unproven {_readable_run.unproven_summary(section, entry)}"
                   for section, entry in (payload.get("unproven_sections") or {}).items())
    return rulings


def run_view(planning: Path, *, check_fresh: bool = True) -> dict[str, Any] | None:
    """Section, next action, owned files, open rulings and warnings as status reads them; None without a Forge run.
    `check_fresh=False` is for a caller that shows no next action, for which status reads the whole source tree."""
    from ..implement import status

    if not planning.is_dir() or status.detached(str(planning)):
        return None
    payload = status.status_payload(str(planning), check_fresh=check_fresh)
    mode = payload.get("mode")
    if mode is None and not payload.get("files") and "debug" not in payload:
        return None
    resume = payload.get("resume") or {}
    section, owned = None, []
    if mode == "state-first":
        section = payload.get("next_section")
        owned = next((row.get("owns") or [] for row in payload.get("sections", []) if row.get("section") == section), [])
    elif mode == "direct":
        owned = list((payload.get("scope") or {}).get("files", []))
    else:
        section = resume.get("section") or (payload.get("next_section")
                                             if payload["files"].get("implementation_state") else None)
        owned = _section_files(Path(payload["planning_dir"]), section) if section else []
    return {"planning_dir": payload["planning_dir"], "mode": mode or "plan", "section": section,
            "stage": resume.get("stage"), "next_action": payload["next_action"], "owned_files": owned,
            "open_rulings": _open_rulings(payload), "unproven_sections": payload.get("unproven_sections") or {},
            "warnings": payload.get("warnings") or []}


def _listed(items: list[str], limit: int) -> str:
    return ", ".join(items[:limit]) + (f", +{len(items) - limit} more" if len(items) > limit else "")


def status_command(planning: Path | str) -> str:
    return _wording.shell_command(_command_args.command("status", "--path", str(planning)))


def brief_text(view: dict[str, Any]) -> str:
    section = view["section"] or ("Direct change" if view["mode"] == "direct" else "none active")
    stage = f" (stage {view['stage']})" if view["stage"] else ""
    rulings = [ruling if len(ruling) <= 600 else ruling[:597] + "..." for ruling in view["open_rulings"][:5]]
    lines = [f"{_policy.PRODUCT} records for {view['planning_dir']} ({view['mode']}):",
             f"- Section: {section}{stage}",
             f"- Next action: {view['next_action']}",
             *(f"- Warning: {warning}" for warning in view["warnings"]),
             f"- Owned files: {_listed(view['owned_files'], 40) or 'none recorded'}",
             f"- Open rulings: {'; '.join(rulings) or 'none recorded'}",
             f"- Full state: {status_command(view['planning_dir'])}"]
    text = "\n".join(lines)
    return text if len(text) <= BRIEF_LIMIT else text[:BRIEF_LIMIT - 3] + "..."


def scope_line(view: dict[str, Any]) -> str | None:
    section = view["section"] or ("Direct change" if view["mode"] == "direct" and view["owned_files"] else None)
    if section is None:
        return None
    owned = _listed(view["owned_files"], 20) or "no files recorded"
    entry = view["unproven_sections"].get(section)
    state = f", {entry.get('outcome')} and unproven until the user rules" if entry else ""
    return f"{_policy.PRODUCT} scope: {section} owns {owned} (run {view['planning_dir']}){state}."
