"""Pick up a build after a break, for `next-section` and `status`: what changed since, and what to do next."""

from __future__ import annotations

from pathlib import Path

from ..checks import mutable_inputs as _mutable_inputs
from ..core import output as _output
from ..core import storage as _storage
from ..plan import context as _context
from ..project import questions as _questions
from . import actions as _actions
from . import state as _state


# A `started` section takes start_action, which reads its red run.
NEXT_ACTION = {
    "red": "implement {section} until the recorded regression passes",
    "green": "review {section}",
    "refactor": "rerun targeted regressions for {section}",
    "review": "resolve review findings and verify {section}",
    "verified": "record {section}",
    "recorded": "revalidate {section} before recording completion",
    "amended": "rerun {section}'s checks, and any compatibility candidate, against its amended contract, then review it",
    "reanchored": ("capture {section}'s compatibility baseline on its original source, then its candidate, against "
                   "its re-anchored declaration, then review it"),
    # Saved outcomes stand until the user rules or the section is reopened, even after its inputs change.
    **dict.fromkeys(_state.UNPROVEN_OUTCOMES, (
        "stop: {section} is unproven; report unproven_sections first with their reasons and evidence, claim only "
        "recorded sections done, and ask the user to rule: " + _state.RULING + "; after the ruling, "
        "implement-progress --stage started reopens {section}")),
}


ELSEWHERE = ("runs captured in another checkout do not count here, so capture its check failing again, with --before where its "
             "change is here already, then passing")


def resume_brief(planning_dir: Path, section: str, *, target_dir: Path | None = None) -> dict | None:
    from . import carried, needed_proof

    path = planning_dir / "implementation"
    if waits := _questions.waiting(planning_dir, [section]):
        return {"section": section, "stage": _questions.WAITING, "evidence_current": False, "path": str(path),
                "next_action": f"stop: {section} waits: {waits[section]['reason']}. Never answer for them; report what waits"}
    try:
        path = _storage.progress_path(path)
        target = _mutable_inputs.target_directory(planning_dir, target_dir)
        pending = _state.load_implementation_state(planning_dir).get("pending_sections", {})
        if section in pending:
            record = pending[section]
            report = record.get("failed_postflight", {}) if isinstance(record, dict) else {}
            elsewhere = carried.ran_here(planning_dir, section, target) is False
            return {"section": section, "evidence_current": False, "verification_pending": True,
                    "blocking_gates": report.get("blocking_gates", []) if isinstance(report, dict) else [],
                    "next_action": f"resolve pending verification and retry recording {section} with --flight strict"
                                   + (f"; {ELSEWHERE}" if elsewhere else ""),
                    "path": str(_state.implementation_state_path(planning_dir))}
        if (proof := carried.proof(planning_dir, section, target)) is not None:
            return {"section": section, "recorded_in": proof.place, "evidence_current": False,
                    "next_action": needed_proof.proof_action(planning_dir, target, section, proof),
                    "path": str(_state.implementation_state_path(planning_dir))}
        if (place := carried.without_code(planning_dir, section, target)) is not None:
            return {"section": section, "evidence_current": False,
                    "next_action": f"{section} was recorded in {place}, but its change is not here: bring it, such as by merging "
                                   "its branch or with git submodule update --init, or build it again",
                    "path": str(_state.implementation_state_path(planning_dir))}
        if not _storage.has_record(path):
            return None
        events = _storage.load_json(path).get("events", [])
        if not isinstance(events, list):
            raise ValueError("Progress events must be a list.")
        event = next((item for item in reversed(events) if isinstance(item, dict) and item.get("section") == section), None)
        if event is None:
            return None
        previous = event.get("snapshot")
        current = _state.contract_snapshot(planning_dir, section, target_dir=target_dir)
        fresh = isinstance(previous, dict) and previous == current
        changed = sorted(
            f"{group}:{name}" for group in ("contract", "code")
            for name in set((previous or {}).get(group, {})) | set(current.get(group, {}))
            if (previous or {}).get(group, {}).get(name) != current.get(group, {}).get(name)
        ) if isinstance(previous, dict) else []
        stage = event.get("stage")
        action = (needed_proof.start_action(planning_dir, section, target_dir) if stage == "started" else
                  NEXT_ACTION.get(stage, "revalidate {section} before reusing saved verification").format(section=section))
        # A started section saved no verification to revalidate: its own edits lead on to its red run and green.
        ran_here = carried.ran_here(planning_dir, section, target)
        moved = isinstance(previous, dict) and previous.get("target_dir") != current["target_dir"]
        if (moved or ran_here is False) and stage not in _state.UNPROVEN_OUTCOMES:
            action = needed_proof.start_action(planning_dir, section, target_dir) + ("" if ran_here else f"; {ELSEWHERE}")
        elif not fresh and stage not in {*_state.UNPROVEN_OUTCOMES, "started"}:
            action = (f"revalidate changed inputs for {section}; rerun targeted checks and review" if changed
                      else f"revalidate {section} before reusing saved verification")
        if stage not in _state.UNPROVEN_OUTCOMES:
            from ..checks import compatibility, pair_chain

            try:
                pair = compatibility.amendable(planning_dir, _mutable_inputs.target_directory(planning_dir, target_dir),
                                               section)
            except (OSError, ValueError, TypeError):
                pair = None  # Evidence commands report a malformed pair, naming its file; resume reports progress.
            if pair is not None and (len(pair_chain.step_events(section, events))
                                     > len(pair.superseded_steps) + len(pair.amendments)):
                action = compatibility.UNBOUND_ACTION.format(section=section)
        return {"section": section, "stage": stage, "evidence_current": fresh,
                "changed_inputs": changed, "command": event.get("command"), "result": event.get("result"),
                "notes": event.get("notes"), "next_action": action, "path": str(path)}
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        # A file it cannot read, such as a linked contract or a source it owns, needs repair; else its saved progress.
        action = (f"repair what {section} cannot read, then revalidate it: {exc}" if isinstance(exc, OSError)
                  else f"repair saved progress and revalidate {section}")
        return {"section": section, "evidence_current": False, **_output.error_fields(exc), "next_action": action,
                "path": str(path)}


def section_entry(planning_dir: Path, section: str, *, target_dir: Path | None = None, profile: str | None = None,
                  max_words: int = 2000) -> dict:
    packet = _context.build_context(planning_dir, section, max_words)
    from . import carried, needed_proof
    from ..team import team_workflow

    target = _mutable_inputs.target_directory(planning_dir, target_dir)
    team = team_workflow.guard(planning_dir, target, section) if packet["success"] else None
    if team is not None and not team["success"]:
        return {**team, "packet": packet, "team": team}
    brief = resume_brief(planning_dir, section, target_dir=target_dir)
    action = brief["next_action"] if brief else needed_proof.start_action(planning_dir, section, target_dir)
    if not packet["success"]:
        action = f"repair context for {section}: {packet['error']}"
    payload = {"success": packet["success"], "packet": packet, "resume": brief, "next_action": action}
    if team is not None:
        payload["team"] = team
    if packet["success"]:
        commands = _actions.implementation_commands(planning_dir, section, target_dir=target_dir, profile=profile,
                                                    pending=bool(brief and brief.get("verification_pending")))
        if brief and "recorded_in" in brief and (proof := carried.proof(planning_dir, section, target)) is not None:
            commands.update(commands=needed_proof.proof_commands(planning_dir, target, section, proof, commands["commands"]),
                            next_action=action)
        if brief and brief.get("stage") in (*_state.UNPROVEN_OUTCOMES, _questions.WAITING):
            commands = {"commands": {"postflight": commands["commands"]["postflight"]}}  # It waits for the user's ruling.
        elif commands.get("compatibility", {}).get("stage") == "amend":  # Evidence waits for a rerun to bind its step.
            from ..checks import compatibility

            commands["commands"]["amend"] = _actions.command("implement-progress", "--planning-dir", str(planning_dir),
                                                             "--section", section, "--stage", "amended")
            commands["next_action"] = compatibility.UNBOUND_ACTION.format(section=section)
        payload.update(commands)
    elif packet.get("required_words"):
        payload["commands"] = {"retry_context": _actions.command(
            "next-section", "--planning-dir", str(planning_dir),
            "--target-dir", str(_mutable_inputs.target_directory(planning_dir, target_dir)),
            "--profile", _actions.implementation_profile(planning_dir, profile),
            "--max-words", str(packet["required_words"]))}
    return payload
