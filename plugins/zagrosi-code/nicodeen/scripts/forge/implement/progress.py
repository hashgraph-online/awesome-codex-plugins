"""The `implement-progress` command: save a section's step, an outcome that leaves it unproven or an amended contract."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, NamedTuple

from ..checks import compatibility, mutable_inputs, pair_chain
from ..core import models, output, storage
from . import actions, direct, state_first
from . import state as _state

_RESTORE = "restore whichever file was replaced or edited, since nicodeen cannot tell which one is right."
_NEEDS_REASON = "give --reason: one printable line naming the review finding or ruling that changed it."


class Refusal(ValueError):
    """A refusal with the error code it reports."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class _Outcome(NamedTuple):
    """What an amendment run saves: events progress lost of re-anchors and amendments, saved again where they
    happened; the run's own event; the pair to write once they are saved; and a note when the run also binds or
    restores earlier steps."""

    reanchors: list[dict[str, Any]]
    restored: list[dict[str, Any]]
    saved: list[dict[str, Any]]
    pair: dict | None
    note: str | None


def _unchanged(section: str, since: str) -> Refusal:
    return Refusal("amendment-unneeded", f"The contract of {section} is unchanged since {since}; edit the contract first.")


def _unexplained(section: str, since: str) -> Refusal:
    return Refusal("amendment-refused", f"The contract of {section} changed since {since}; {_NEEDS_REASON}")


def _amendment(planning_dir: Path, section: str, reason: str | None) -> dict[str, Any]:
    """The finding behind a contract change made after implementation started, the contract digest admission checks
    and the section's contract as it stands, checked before any lock: the amended plan must pass admission like any
    other, and a section with a pair meets every refusal here first, so a run never waits for a capture's lock only
    to be refused; it checks again under the lock. A rerun that only binds or restores a step an earlier run saved
    needs no finding."""
    reason = (reason or "").strip() or None
    if reason is not None and not pair_chain.is_finding(reason):  # A pair keeps its findings for good.
        raise ValueError("--reason must be one printable line naming the review finding or ruling that changed the "
                         "contract, not a placeholder.")
    _state.plan_section(planning_dir, section)
    events = compatibility.progress_events(planning_dir)  # Unreadable progress fails here, naming the file.
    target = mutable_inputs.target_directory(planning_dir)
    admitted, snapshot = admitted_contract(planning_dir, section, target, "record the amendment")
    if (pair := compatibility.amendable(planning_dir, target, section)) is not None:
        _amendment_record(section, events, {"reason": reason}, pair)
    return {"reason": reason, "admitted": admitted, "snapshot": snapshot}


def admitted_contract(planning_dir: Path, section: str, target: Path, then: str) -> tuple[str, dict]:
    """The section's contract digest and snapshot, once the plan holding the changed contract passes admission like
    any other plan; a contract edited while admission checks it is refused. `then` names what the caller records."""
    from ..plan.admission import plan_admission_report

    admitted = compatibility.contract_digest(planning_dir, section)
    admission = plan_admission_report(planning_dir, profile=actions.implementation_profile(planning_dir), target_dir=target)
    if not admission["success"]:
        gates = ", ".join(admission.get("blocking_gates") or ["plan postflight"])
        raise ValueError(f"The amended plan fails admission ({gates}); repair the contract, then {then}.")
    snapshot = _state.contract_snapshot(planning_dir, section)
    if compatibility.contract_digest(planning_dir, section) != admitted:
        raise ValueError(f"The contract of {section} changed while admission checked it; rerun this command.")
    return admitted, snapshot


def _amendment_record(section: str, events: list, event: dict[str, Any], pair) -> _Outcome:
    """What a run saves, from progress as read: under its lock, or before any lock to meet refusals early.

    This run binds the steps a stopped run left unbound and saves again, each named in the note, the events progress
    lost of re-anchors and amendments (see `pair_chain.lost_reanchors` and `progress_steps`). Without a pair, a change
    counts once, against the contract the section's last amendment or else its first progress event saw. Only a new
    change needs this run's --reason."""
    if pair is None:
        mine = [item for item in events if isinstance(item, dict) and item.get("section") == section]
        if not mine:
            raise Refusal("amendment-unneeded", f"{section} has no progress yet, and its first event sees the contract "
                          "as it stands, so it needs no amendment.")
        amended = [item for item in mine if item.get("stage") == "amended"]
        seen = (amended[-1] if amended else mine[0]).get("snapshot")
        since = "its last amendment" if amended else "its first progress event"
        if isinstance(seen, dict) and seen.get("contract") == event["snapshot"]["contract"]:
            raise _unchanged(section, since)
        if not event.get("reason"):
            raise _unexplained(section, since)
        return _Outcome([], [], [event], None, None)
    found, reanchors = progress_steps(section, events, pair), pair_chain.lost_reanchors(section, events, pair.pair)
    steps, reached = found.unbound, found.reached
    notes = restored_notes(reanchors, found)
    notes += ["This run bound the amendment a stopped run saved; its event keeps its own finding."] if steps else []
    since = ("its last amendment" if steps or pair.amendments else
             "its re-anchor bound it" if pair.reanchored else "activation bound it")
    saved = []
    if reached != pair.contract:
        if not event.get("reason"):
            raise _unexplained(section, since)
        steps.append({"from": reached, "to": pair.contract, "finding": event["reason"], "amended_at": storage.now_iso()})
        # The event takes its step's time, as one saved again does, so one a hand edit leaves naming no step still
        # reads as the pair's copy of it; the time the run started may be seconds earlier, before it waited for locks.
        saved.append({**event, "timestamp": steps[-1]["amended_at"],
                      "compatibility": {key: steps[-1][key] for key in pair_chain.STEP_FIELDS}})
    elif notes:
        if event.get("reason"):
            notes.append("The contract has not changed since, so this run's --reason was not recorded.")
    else:
        raise _unchanged(section, since)
    return _Outcome(reanchors, found.restored, saved, pair.extended(steps) if steps else None, " ".join(notes) or None)


class ProgressSteps(NamedTuple):
    """Progress checked against a pair's whole chain, amendments its re-anchors superseded included: how many steps
    progress saved, events for the amendments the pair keeps that progress lost, to save again where they happened,
    the steps only progress holds, which a stopped run saved, as amendments to bind, and the contract digest the chain
    reaches with them."""

    count: int
    restored: list[dict[str, Any]]
    unbound: list[dict[str, Any]]
    reached: str


def progress_steps(section: str, events: list, pair) -> ProgressSteps:
    """Progress leads the pair: a run saves its event before it binds the pair, so steps only progress holds come from
    a run stopped between the two writes. Steps only the pair holds mean progress lost their events; the pair keeps
    every finding and time. Unbound steps must continue the chain; any disagreement is refused, since nicodeen cannot
    tell which file is right."""
    chain = [*pair.superseded_steps, *pair.amendments]
    recorded = pair_chain.step_events(section, events)
    for number, (item, entry) in enumerate(zip(recorded, chain), 1):
        if (item["compatibility"].get("from"), item["compatibility"].get("to")) != (entry["from"], entry["to"]):
            raise Refusal("amendment-conflict", f"Progress and the compatibility pair of {section} disagree on its "
                          f"amendment {number}; {_RESTORE}")
    restored = pair_chain.amended_events(section, chain[len(recorded):])
    unbound = [{"from": item["compatibility"].get("from"), "to": item["compatibility"].get("to"),
                "finding": item.get("reason"), "amended_at": item["compatibility"].get("amended_at")}
               for item in recorded[len(chain):]]
    try:
        reached = pair.reach(unbound)
    except ValueError as exc:
        raise Refusal("amendment-conflict", f"The amendments of {section} that only progress holds do not continue its "
                      f"compatibility pair's chain ({exc}); {_RESTORE}") from exc
    return ProgressSteps(len(recorded), restored, unbound, reached)


def restored_notes(reanchors: list[dict[str, Any]], found: ProgressSteps) -> list[str]:
    """A note naming each event a run saves again from the pair: re-anchors, then amendments by their number."""
    return [*(f'Progress lacked the re-anchor of {item["timestamp"]} ("{item["reason"]}"), which its compatibility '
              "pair keeps; this run saved it again." for item in reanchors),
            *(f'Progress lacked amendment {number} ("{item["reason"]}", {item["timestamp"]}), which its '
              "compatibility pair keeps; this run saved it again."
              for number, item in enumerate(found.restored, found.count + 1))]


def restore(events: list, section: str, restored: list[dict[str, Any]], reanchors: list[dict[str, Any]]) -> None:
    """Put events saved again from the pair back where they happened: re-anchors by their time; amendments after the
    section's saved steps, in chain order, each before the first event saved after its step, so the section's latest
    event stays its latest."""
    _place(events, 0, reanchors)
    _place(events, max((index + 1 for index, item in enumerate(events) if pair_chain.is_step(item, section)),
                       default=0), restored)


def _place(events: list, at: int, restored: list[dict[str, Any]]) -> None:
    """Insert events saved again where they happened, from index `at` on, each before the first event saved after it."""
    for item in restored:
        moment = pair_chain.instant(item["timestamp"])
        while at < len(events) and not _after(events[at], moment):
            at += 1
        events.insert(at, item)
        at += 1


def _after(item, moment) -> bool:
    when = pair_chain.instant(item.get("timestamp")) if isinstance(item, dict) else None
    return when is not None and when > moment


def refused(planning_dir: Path, default: str, exc: Exception) -> int:
    """A refusal under the error's own code, such as origin-missing, which every command gives; else the stage's."""
    code = getattr(exc, "code", None)
    return state_first.failure(planning_dir, code if isinstance(code, str) else default, str(exc))


def _save_amendment(planning_dir: Path, path: Path, event: dict[str, Any], default_state, checked, admitted: str) -> int:
    """Save an amended event, then bind the section's pair to it. For a section with a pair, the verification lock is
    held throughout; the progress lock is held while progress is read and written. Every refusal comes before either
    write."""
    section, found = event["section"], {}

    def record(state: dict[str, Any]) -> None:
        events = checked(state)
        found["outcome"] = outcome = _amendment_record(section, events, event, pair)
        restore(events, section, outcome.restored, outcome.reanchors)
        events.extend(outcome.saved)

    try:
        with compatibility.amending(planning_dir, mutable_inputs.target_directory(planning_dir), section,
                                    admitted) as pair:
            state = storage.update_json_locked(path, default_state, record)
            if found["outcome"].pair is not None:
                try:
                    pair.write(found["outcome"].pair)
                except OSError as exc:
                    return state_first.failure(planning_dir, "amendment-unbound", f"Progress saved the amendment of "
                                               f"{section}, but its compatibility pair was not written ({exc}); rerun "
                                               "this command to bind it.")
    except Refusal as exc:
        return state_first.failure(planning_dir, exc.code, str(exc))
    except compatibility.NothingToAmend as exc:
        return state_first.failure(planning_dir, "amendment-unneeded", str(exc))
    except TimeoutError as exc:
        return state_first.failure(planning_dir, "amendment-busy", f"{exc}. Another command holds that lock (a capture "
                                   "keeps the verification lock until its checks finish); nothing was recorded, so rerun "
                                   "this command once it is free.")
    except ValueError as exc:
        return refused(planning_dir, "amendment-refused", exc)
    except OSError as exc:
        return state_first.failure(planning_dir, "amendment-unsaved", f"Nothing was recorded ({exc}); rerun this "
                                   "command once that file can be read and written.")
    outcome = found["outcome"]
    result = {"success": True, "planning_dir": str(planning_dir), "state_path": str(path),
              "event_count": len(state["events"])}
    # The step this run saved or bound; a run that only saves events again lists those, as its section may have no
    # amendment yet.
    if outcome.saved or outcome.pair is not None:
        result["event"] = [item for item in state["events"] if isinstance(item, dict) and item.get("section") == section
                           and item.get("stage") == "amended"][-1]
    if restored := [*outcome.reanchors, *outcome.restored]:
        result["restored"] = restored
    if outcome.note:
        result["note"] = outcome.note
    return output.print_json(result)


def implement_progress(args: argparse.Namespace) -> int:
    planning_dir = storage.resolve_path(args.planning_dir)
    if not getattr(args, "implementation_root", None) and direct.active(planning_dir):
        return direct.redirect(planning_dir)
    unproven, amended = args.stage in _state.UNPROVEN_OUTCOMES, args.stage == "amended"
    allowed = ("reason", "receipt", "requirement") if unproven else ("reason",) if amended else ()
    if any(getattr(args, name, None) for name in ("reason", "receipt", "requirement") if name not in allowed):
        return state_first.failure(planning_dir, "outcome-unsupported", "--reason, --receipt and --requirement belong to "
                                   "--stage blocked or disputed; --stage amended takes only --reason.")
    if (unproven or amended) and (getattr(args, "implementation_root", None) or state_first.active(planning_dir)):
        kind = "Contract amendments" if amended else "Blocked and disputed outcomes"
        return state_first.failure(planning_dir, "outcome-unsupported", f"{kind} need an ordinary plan; state-first "
                                   "and detached plans do not record them.")
    if not getattr(args, "implementation_root", None) and state_first.active(planning_dir):
        return state_first.progress(args, planning_dir)
    if state_first.options_used(args):
        return state_first.failure(planning_dir, "state-first-options", "--stage baseline or done, --file, --review-status, "
                                   "--allowance-seconds and a check after -- need a state-first plan (plan-setup --state-first).")
    if getattr(args, "implementation_root", None):
        from ..detached import detached_progress

        return detached_progress.detached_implement_progress(args)
    # Only --stage started reopens an unproven section; even a new outcome waits for the user's ruling.
    if error := _state.reopen_error(planning_dir, args.section, args.stage):
        return state_first.failure(planning_dir, "section-unproven", error)
    state_dir = planning_dir / "implementation"
    try:
        path = storage.progress_path(state_dir)
    except models.AmbiguousProgressError as exc:
        return output.print_json({"success": False, "planning_dir": str(planning_dir), "state_path": str(state_dir),
                                   **output.error_fields(exc)}, 1)
    if not (unproven or amended):  # Outcomes and amendments check activation with the rest of their evidence.
        try:
            compatibility.require_activation(planning_dir, args.section)
        except (OSError, ValueError) as exc:  # Activation refusals carry their codes; other errors keep theirs.
            return output.print_json({"success": False, "planning_dir": str(planning_dir), "state_path": str(path),
                                       **output.error_fields(exc)}, 1)
    try:
        amendment = _amendment(planning_dir, args.section, getattr(args, "reason", None)) if amended else {}
    except Refusal as exc:
        return state_first.failure(planning_dir, exc.code, str(exc))
    except (OSError, ValueError) as exc:
        return refused(planning_dir, "amendment-refused", exc)
    state_dir.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": storage.now_iso(),
        "section": args.section,
        "stage": args.stage,
        "command": args.command,
        "result": args.result,
        "notes": args.notes,
        **({"reason": amendment["reason"]} if amended and amendment["reason"] else {}),
    }
    if unproven:
        try:
            event.update(_state.unproven_outcome(planning_dir, args.section, reason=getattr(args, "reason", None),
                                                 receipt=getattr(args, "receipt", None),
                                                 requirement=getattr(args, "requirement", None)))
        except (OSError, ValueError) as exc:
            return refused(planning_dir, "outcome-evidence", exc)
    try:
        event["snapshot"] = amendment["snapshot"] if amended else _state.contract_snapshot(planning_dir, args.section)
    except (OSError, ValueError) as exc:
        # Old progress-only callers can retain notes, but cannot establish freshness.
        event["snapshot_error"] = str(exc)

    def default_state() -> dict[str, Any]:
        return {"events": [], "created_at": storage.now_iso()}

    def checked(state: dict[str, Any]) -> list:
        _state.validate_implementation_progress(state, path)
        # Checks that read progress run again under its lock, so no concurrent event lands between check and write.
        if error := _state.reopen_error(planning_dir, args.section, args.stage):
            raise Refusal("section-unproven", error)
        return state.setdefault("events", [])

    if amended:
        return _save_amendment(planning_dir, path, event, default_state, checked, amendment["admitted"])
    try:
        state = storage.update_json_locked(path, default_state, lambda state: checked(state).append(event))
    except Refusal as exc:
        return state_first.failure(planning_dir, exc.code, str(exc))
    except (OSError, ValueError) as exc:
        return output.print_json({"success": False, "planning_dir": str(planning_dir), "state_path": str(path), "error": str(exc)}, 1)
    return output.print_json({"success": True, "planning_dir": str(planning_dir), "state_path": str(path), "event": event, "event_count": len(state["events"])})
