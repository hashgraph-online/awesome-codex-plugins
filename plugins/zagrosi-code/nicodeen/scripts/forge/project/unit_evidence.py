"""What a project unit's records prove: each section's state, whether its files still match its evidence, and what a rerun or the unit's integration run covers."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, NamedTuple

from ..checks import mutable_inputs, verification
from ..core import managed_path, markdown, markdown_layout, policy, storage
from ..implement import actions, state, state_first
from ..plan import sections
from . import questions

# What a section without a valid record gives the requirements it covers.
SECTION_READS = {"pending": "pending", "invalid": "invalid", "blocked": "blocked", "disputed": "blocked",
                 questions.WAITING: "blocked", "unrecorded": "in-progress"}
RECEIPT_FIELDS = ("source", "outcome", "command", "run_id", "completed_at")
RERUN_OUTCOMES = ("passed", "failed", "timed_out")  # The outcomes a kept re-verification record holds.
SECOND = timedelta(seconds=1)  # How long a time saved in whole seconds may run on.


class Unit(NamedTuple):
    state: str
    sections: dict[str, dict[str, Any]]  # Each section's entry, in plan order.
    covers: dict[str, set[str]]  # The requirement IDs each section's visible text names.
    error: str | None = None
    finished: bool = False  # A Direct or state-first unit whose own record holds a passing final suite.
    adopted: Path | None = None  # Where an adopted area's code is. Its sections are its requirements.
    odd: int = 0  # Rows of odd behavior in it that wait for the user.


def _receipt(result: Any) -> dict[str, Any] | None:
    return {key: result.get(key) for key in RECEIPT_FIELDS} if isinstance(result, dict) else None


def _recorded(record: dict[str, Any]) -> dict[str, Any]:
    return {"recorded_at": record.get("completed_at"), "commit": record.get("commit"),
            "receipt": _receipt(record.get("verification_result"))}


def hashed_files(record: Any) -> tuple[str, dict[str, Any]] | None:
    """The target and per-file hashes a completion record saved, or None when it hashed no file."""
    snapshot = record.get("input_snapshot") if isinstance(record, dict) else None
    if (isinstance(snapshot, dict) and isinstance(snapshot.get("target_dir"), str)
            and isinstance(snapshot.get("code"), dict) and snapshot["code"]):
        return snapshot["target_dir"], snapshot["code"]
    return None


class _Integration(NamedTuple):
    """The unit's passing integration run: when it started, the source and contract digests of its tree, whether it was
    captured, as only a captured run stands in for the checks of the records it tested, and the target it ran in."""
    started: datetime
    tree: tuple[str, str]
    captured: bool
    target: str | None = None


def _moment(value: Any) -> datetime | None:
    """A saved time with its zone, or None for anything else, which no ordering can trust."""
    try:
        moment = datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return moment if moment is not None and moment.tzinfo is not None else None


def _tree(receipt: Any) -> tuple[str, str] | None:
    snapshot = receipt.get("snapshot") if isinstance(receipt, dict) else None
    if (isinstance(snapshot, dict) and isinstance(snapshot.get("source_digest"), str)
            and isinstance(snapshot.get("contract_digest"), str)):
        return snapshot["source_digest"], snapshot["contract_digest"]
    return None


def _integration(unit_dir: Path) -> _Integration | None:
    """The unit's integration run, from its receipt as the unit's own Finish accepts it. The tree is never hashed
    here: each section answers for the files its record hashed."""
    try:
        receipt = storage.load_json(verification.receipt_path(unit_dir))
        if verification.result_error(receipt) is not None:
            return None
        # A captured run saves its start; evidence given by hand stands for the moment it was recorded.
        started, tree = _moment(receipt.get("started_at")) or _moment(receipt.get("completed_at")), _tree(receipt)
        if started is None or tree is None:
            return None
        if receipt["source"] == "captured":
            environment, declared = verification.integration_command(unit_dir)
            if not verification.runs_declared_command(receipt["command"], declared, environment):
                return None
    except (OSError, ValueError):
        return None
    return _Integration(started, tree, receipt["source"] == "captured", receipt["snapshot"].get("target_dir"))


def _saved_at(record: dict[str, Any]) -> str:
    return str(record.get("completed_at") or "")


def _verified_by(record: dict[str, Any]) -> datetime | None:
    """The latest moment the evidence a record cites could have been taken: its run's finish, which a capture saves to
    the microsecond, else the end of the whole second its receipt, or for evidence given by hand the record, was
    saved in."""
    result = record.get("verification_result")
    result = result if isinstance(result, dict) else {}
    if finished := _moment(result.get("finished_at")):
        return finished
    saved = _moment(result.get("completed_at")) or _moment(record.get("completed_at"))
    return saved + SECOND if saved else None


def _integration_tested(record: dict[str, Any], integration: _Integration | None) -> bool:
    """Whether the unit's passing integration run tested what a valid record verified: it ran on the very tree the
    record's receipt saw, as the run `--integration` shares with a section's capture does, or it started once that
    evidence was taken."""
    if integration is None:
        return False
    if _tree(record.get("verification_result")) == integration.tree:
        return True
    verified = _verified_by(record)
    return verified is not None and verified <= integration.started


def _baselines(records: dict[str, Any], valid: list[str],
               integration: _Integration | None) -> dict[tuple[str, str], tuple[str, Any]]:
    """When the latest valid record the unit's integration run tested hashed each path, and that hash. That run tested
    what such a record saw, so where a later section's record hashed an earlier section's file, its hash holds as
    evidence for both; a file no later record hashed answers to the earlier record alone."""
    latest: dict[tuple[str, str], tuple[str, Any]] = {}
    if integration is None or not integration.captured:  # Evidence given by hand ran no check here.
        return latest
    for name in sorted(valid, key=lambda name: _saved_at(records[name])):
        if _integration_tested(records[name], integration) and (hashed := hashed_files(records[name])):
            target, code = hashed
            latest.update(((target, path), (_saved_at(records[name]), value)) for path, value in code.items())
    return latest


def _one_checkout(records: Iterable[dict[str, Any]], integration: _Integration | None) -> bool:
    """Whether one checkout holds all of a unit's evidence. A unit that went on in another one is finished once that has
    proven each section itself."""
    targets = {snapshot.get("target_dir") for record in records if isinstance(snapshot := record.get("input_snapshot"), dict)}
    return len(targets | ({integration.target} if integration else set())) < 2


def _suite_covers(record: dict[str, Any]) -> bool:
    """Whether the unit's passing integration run stands in for a record's checks, so a later record's hash can hold
    as its evidence: a captured check, which the unit's suite runs, and no acceptance journey, which no suite runs.
    Attested or inspected evidence answers to its section alone."""
    result = record.get("verification_result")
    return isinstance(result, dict) and result.get("source") == "captured" and not record.get("journeys")


def ledger_folder(unit_dir: Path) -> Path:
    """Where re-verification records go: beside the unit's receipts, which its own snapshots never read, in a folder
    Git never lists, so other units' snapshots of a shared work tree never read them either."""
    return verification.receipt_path(unit_dir).parent / "ledger"


def reverification_path(unit_dir: Path, section: str) -> Path:
    """A section's latest re-verification record."""
    return ledger_folder(unit_dir) / f"{section}.json"


class _Unreplaceable(ValueError):
    """Something other than a plain file stands where a rerun writes a section's record, so no rerun can replace it."""


def has_replaceable_record(unit_dir: Path, section: str) -> bool:
    """Whether the section's record is there, once nothing but folders and a plain file stand where a rerun archives
    and writes it."""
    path = reverification_path(unit_dir, section)
    try:
        managed_path.check_managed_path(unit_dir, path.parent / "history" / path.stem, directory=True)
        return managed_path.check_managed_path(unit_dir, path)
    except ValueError as exc:
        raise _Unreplaceable(str(exc)) from None


def _reverification(unit_dir: Path, name: str, record: dict[str, Any]) -> dict[str, Any] | None:
    """The latest re-verification of this very record: a new completion record outdates every earlier one."""
    path = reverification_path(unit_dir, name)
    if not has_replaceable_record(unit_dir, name):
        return None
    try:
        managed_path.check_managed_path(unit_dir, path, single_link=True)  # Another link could change it unseen.
        saved = storage.load_json(path)
    except ValueError as exc:
        raise ValueError(f"Re-verification record is unreadable: {path}: {exc}") from None
    if not (isinstance(saved, dict) and saved.get("section") == name and saved.get("outcome") in RERUN_OUTCOMES
            and isinstance(saved.get("code"), dict) and isinstance(saved.get("completed_at"), str)
            and isinstance(saved.get("checks"), list) and all(isinstance(check, dict) for check in saved["checks"])):
        raise ValueError(f"Re-verification record is malformed: {path}")
    return saved if saved.get("record_digest") == mutable_inputs.digest(record) else None


def _evidence(unit_dir: Path, record: dict[str, Any], baselines: dict[tuple[str, str], tuple[str, Any]], changed: bool,
              rerun: dict[str, Any] | None = None) -> dict[str, Any]:
    """Whether the files a valid record hashed, in the checkout that holds the unit, still match the latest evidence of
    each: the record itself, a later record an integration run followed, or the section's own passing re-verification;
    `changed` is recording status's verdict against the record. They are `gone` when none is left, or when those found
    differ where nothing sure tells their place: a pass there would prove nothing."""
    hashed = hashed_files(record)
    if hashed is None:
        return {"state": "unchecked"}
    target, own = hashed
    code = {}
    for path, value in own.items():
        saved_at, later = baselines.get((target, path), ("", value))
        at, code[path] = (saved_at, later) if saved_at >= _saved_at(record) else (_saved_at(record), value)
        if rerun is not None and rerun["completed_at"] >= at and path in rerun["code"]:
            code[path] = rerun["code"][path]
    if code == own and not changed:
        return {"state": "verified"}
    try:
        place, sure = mutable_inputs.recorded_target(unit_dir, record)
        observed = mutable_inputs.code_observations(place, code) if place else {}
    except (OSError, ValueError) as exc:
        return {"state": "stale", "error": str(exc)}
    stale = sorted(path for path, value in code.items() if observed.get(path, "") != value)
    if not stale:
        return {"state": "verified"}
    gone = not sure or any(own.values()) and not any(observed.values())
    return {"state": "stale", "stale_files": stale, **({"gone": True} if gone else {})}


def _changed_contract(unit_dir: Path, name: str, record: dict[str, Any]) -> list[str]:
    """What a record's saved contract no longer matches, such as `spec` or `section:` and its name."""
    try:
        saved, moved = record["input_snapshot"]["contract"], mutable_inputs.recorded_move(unit_dir, record)
        current, shown = (mutable_inputs.contract_inputs(unit_dir, name, then)[0] for then in (moved, None))
        now = dict(zip(current, shown))  # A document outside the unit shows by its path now.
        return sorted(now.get(key, key) for key in saved.keys() | current.keys() if saved.get(key) != current.get(key))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []  # A section gone, or a snapshot of another shape.


class _Records(NamedTuple):
    """What a unit's section entries are read from."""
    unit_dir: Path
    saved: dict[str, Any]
    recording: dict[str, Any]
    baselines: dict[tuple[str, str], Any]
    graph: dict[str, list[str]]


def _section(name: str, unit: _Records) -> dict[str, Any]:
    recording, record = unit.recording, unit.saved.get("completed_sections", {}).get(name)
    if name in recording["recorded_sections"]:
        entry = {"section": name, "status": "recorded", **_recorded(record)}
        try:
            rerun = _reverification(unit.unit_dir, name, record)
        except _Unreplaceable as exc:
            return {**entry, "state": "stale", "error": str(exc)}  # Repaired by hand: no rerun can write there.
        except (OSError, ValueError) as exc:  # Re-verifying the section replaces the record it cannot read.
            return {**entry, "state": "stale", "reverification": {"error": str(exc)}}
        baselines, changed = unit.baselines if _suite_covers(record) else {}, name in recording["changed_code_sections"]
        if rerun is not None:
            entry["reverification"] = {key: rerun[key] for key in ("outcome", "completed_at")}
            if rerun["outcome"] != "passed":  # Failing until a later rerun passes or the section is recorded again.
                evidence = _evidence(unit.unit_dir, record, baselines, changed)
                if "gone" in evidence or not mutable_inputs.recorded_target(unit.unit_dir, record)[1]:
                    return {**entry, "stale_files": [], **evidence, "state": "stale", "gone": True}  # No rerun settles it.
                failed = [{key: check.get(key) for key in ("command", "outcome", "exit_code")}
                          for check in rerun["checks"] if check.get("outcome") != "passed"]
                entry["reverification"].update(checks=failed, record=str(reverification_path(unit.unit_dir, name)))
                return {**entry, "state": "failing"}
        return {**entry, **_evidence(unit.unit_dir, record, baselines, changed, rerun)}
    findings = (state.completion_evidence_findings(unit.unit_dir, name, record) if isinstance(record, dict) and (
        name in recording["unproven_sections"] or name in recording["invalid_completed_sections"]) else [])
    unread = next((finding.message for finding in findings if finding.code == state.UNREADABLE_CONTRACT), None)
    if name in recording["unproven_sections"] and unread is None:
        # A ruling the user owes outranks the record it stopped, but for one that may hold again once its contract
        # is restored, outranking the ruling in turn.
        status = recording["unproven_sections"][name]["outcome"]
    elif name in recording["pending_sections"]:
        status = "pending"
    elif name in recording["invalid_completed_sections"] or unread is not None:
        status = "invalid"
    else:
        status = "unrecorded"
    entry = {"section": name, "status": status, "state": SECTION_READS[status]}
    if status != "invalid" or not isinstance(record, dict):
        return entry
    entry.update(_recorded(record))
    if any(finding.code == state.CHANGED_CONTRACT for finding in findings):
        entry["changed_contract"] = _changed_contract(unit.unit_dir, name, record)
    waiting = [dependency for dependency in unit.graph.get(name, [])
               if dependency not in recording["recorded_sections"]]
    if waiting and not findings:
        # Its own record holds; it lapses until those earlier sections are recorded, so nothing needs recording again.
        entry.update(state="in-progress", waiting_on=waiting)
    elif unread is not None:
        entry["error"] = unread
    return entry


def planned_unit(unit_dir: Path) -> Unit:
    progress = sections.check_section_progress(unit_dir)
    if progress["state"] == "no_index" and not any((unit_dir / name).is_file() for name in policy.PLAN_CONFIGS):
        return Unit("unplanned", {}, {})
    if progress["state"] == "invalid_index":
        raise ValueError(f"{unit_dir / 'sections/index.md'} is invalid: {'; '.join(progress.get('errors', []))}")
    if not (state.implementation_state_path(unit_dir).is_file() or state.load_implementation_config(unit_dir)):
        return Unit("planning", {}, {})
    saved = state.load_implementation_state(unit_dir)
    recording = state.implementation_recording_status(unit_dir, saved)
    completed, valid = saved.get("completed_sections", {}), recording["recorded_sections"]
    integration = _integration(unit_dir)
    records = _Records(unit_dir, saved, recording, _baselines(completed, valid, integration),
                       sections.dependency_graph(unit_dir, recording["section_progress"]))
    entries: dict[str, dict[str, Any]] = {}
    covers: dict[str, set[str]] = {}
    for name in recording["section_progress"].get("sections", []):
        path = unit_dir / "sections" / f"{name}.md"
        text = storage.read_text(path) if path.is_file() else ""
        covers[name] = set(markdown.requirement_ids(markdown_layout.visible_markdown(text)))
        entries[name] = _section(name, records)
    if not recording["sections_recorded_complete"]:
        return Unit("building", entries, covers)
    # As postflight's whole-change-review gate: deferred section reviews wait for rulings that declare each.
    review = actions.whole_change_review(unit_dir)
    if review["state"] == "unreadable":
        return Unit("unreadable", {}, {}, f"{review['path']}: {review['error']}")
    done = (review["state"] == "done" and not review.get("uncovered_sections")
            and all(_integration_tested(completed[name], integration) for name in valid)
            and _one_checkout((completed[name] for name in valid), integration))
    return Unit("done" if done else "finishing", entries, covers)


def _final_passed(unit_dir: Path, mode: str) -> bool:
    """Whether a Direct or state-first unit's own record holds a captured final suite that passed after every section
    it lists was done and, for Direct, its review. Its tree is not hashed here: the unit's own status says whether that
    suite still matches."""
    try:
        saved = storage.load_json(unit_dir / policy.STATUS_FILE)
    except (OSError, ValueError):
        return False
    final = saved.get("final") if isinstance(saved, dict) else None
    rows = saved.get("sections", {}) if isinstance(saved, dict) else None
    if not (isinstance(final, dict) and final.get("source") == "captured" and final.get("outcome") == "passed"
            and isinstance(rows, dict) and all(isinstance(row, dict) and row.get("state") == "done" for row in rows.values())
            and (mode == "state-first" or isinstance(saved.get("review"), dict))):
        return False
    marks = [row["completed_at"] for row in rows.values() if "completed_at" in row]
    done = [moment for mark in marks if (moment := _moment(mark))]
    started = _moment(final.get("started_at")) or _moment(final.get("at"))
    # A section is marked done in whole seconds: the suite proves it only once that second is over.
    return not marks or (len(done) == len(marks) and started is not None and max(done) + SECOND <= started)


def read_unit(unit_dir: Path, adopted: bool = False) -> Unit:
    """A unit's state and its sections' entries; it reads records and hashes only the paths they recorded. The spec of
    an adopted area says what code does already; without one, it waits to be taken over."""
    try:
        if not storage.looked_up(unit_dir / "spec.md").is_file():
            return Unit("missing", {}, {})
        spec = storage.read_text(unit_dir / "spec.md")  # As the unit's own status does, through its plan.
        from ..adopt import observed

        if adopted or observed.is_observed(spec):
            from ..adopt import adopt_ledger, adopted as areas

            if not adopted:
                return Unit("unreadable", {}, {}, error=areas.astray(unit_dir.name))
            return Unit(**adopt_ledger.unit(unit_dir, areas.sentences(unit_dir.parent))) if observed.is_observed(spec) else Unit("missing", {}, {})
        if mode := state_first.record_mode(unit_dir):  # Its evidence covers the tree, not each requirement.
            return Unit("untracked", {}, {}, finished=_final_passed(unit_dir, mode))
        return planned_unit(unit_dir)
    except (OSError, ValueError) as exc:
        return Unit("unreadable", {}, {}, str(exc))
