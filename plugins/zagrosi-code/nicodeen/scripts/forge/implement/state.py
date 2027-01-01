"""The saved state of a build: which sections are recorded, blocked or disputed, and whether their evidence still holds."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any
import argparse
import hashlib
import json

from ..core import command_args as _command_args
from ..core import evidence_text as _evidence_text
from ..core import policy as _policy
from ..core import quality as _quality
from ..core import quality_profiles as _quality_profiles
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.models import Finding, MutableStateError
from ..plan import sections as _sections

if TYPE_CHECKING:
    from ..checks.moved_commands import Moved


class TargetUnsure(MutableStateError):
    """Only a guess, if anything, tells where the target of a plan from another checkout is now."""

    code = "target-unsure"

    def __init__(self, message: str, guess: Path | None):
        super().__init__(message)
        self.guess = guess


def _state_object(value: Any, path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise MutableStateError(f"Saved state must be an object: {path}")
    return value


def validate_implementation_state(value: Any, path: Path) -> dict[str, Any]:
    state = _state_object(value, path)
    for field in ("completed_sections", "pending_sections"):
        if field in state and not isinstance(state[field], dict):
            raise MutableStateError(f"{field} must be an object: {path}")
    return state


def validate_implementation_progress(value: Any, path: Path) -> dict[str, Any]:
    state = _state_object(value, path)
    if "events" in state and not isinstance(state["events"], list):
        raise MutableStateError(f"Progress events must be a list: {path}")
    return state


def load_implementation_config(planning_dir: Path) -> dict[str, Any]:
    for name in ("zagrosi_implement_config.json", "deep_implement_config.json"):
        path = planning_dir / "implementation" / name
        if _storage.has_record(path):
            config = _state_object(_storage.load_json(path), path)
            target = config.get("target_dir")
            if target is not None and (not isinstance(target, str) or not target.strip()):
                raise MutableStateError(f"target_dir must be a nonempty path string: {path}")
            if "profile" in config and (not isinstance(config["profile"], str) or config["profile"] not in _quality_profiles.QUALITY_PROFILES):
                raise MutableStateError(f"Unknown implementation profile: {path}")
            return config
    return {}


def contract_snapshot(planning_dir: Path, section: str, *, target_dir=None, files=()) -> dict:
    from ..checks.mutable_inputs import contract_snapshot as snapshot

    return snapshot(planning_dir, section, target_dir=target_dir, files=files)


def code_observations_changed(planning_dir: Path, record: dict, target_dir: Path | None = None) -> bool:
    snapshot = record.get("input_snapshot")
    if not isinstance(snapshot, dict):
        return False
    from ..checks.mutable_inputs import code_observations, recorded_target

    try:
        target = target_dir or recorded_target(planning_dir, record)[0]
        return target is None or code_observations(target, snapshot["code"]) != snapshot["code"]
    except (OSError, ValueError, KeyError, TypeError):
        return True


def completed_sections(planning_dir: Path, state: dict[str, Any] | None = None, *, target_dir: Path | None = None) -> set[str]:
    return recorded_sections(planning_dir, state, target_dir=target_dir)[0]


def recorded_sections(planning_dir: Path, state: dict[str, Any] | None = None, *,
                      target_dir: Path | None = None) -> tuple[set[str], dict[str, str]]:
    """The sections whose completion record holds and, for a target, those carried from another checkout, each with the
    planning folder it was recorded in. A carried one lets the sections that depend on it be built, but proves nothing
    here: only the first count at Finish."""
    from . import carried
    from ..checks import mutable_inputs

    state = load_implementation_state(planning_dir) if state is None else validate_implementation_state(state, implementation_state_path(planning_dir))
    recorded = {section: record for section, record in state.get("completed_sections", {}).items()
                if section not in state.get("pending_sections", {})}
    own = {section for section, record in recorded.items()
           if not completion_evidence_findings(planning_dir, section, record, target_dir=target_dir)}
    came = {} if target_dir is None else {
        section: mutable_inputs.made_in(planning_dir, record, moved) for section, record in recorded.items()
        if section not in own and isinstance(record, dict)
        and (moved := carried.came(planning_dir, section, record, target_dir))}
    if came:  # An outcome saved since, while a section was proven here, stands.
        unproven = unproven_sections(planning_dir, came)
        came = {section: home for section, home in came.items() if section not in unproven}
    dependencies = _sections.dependency_graph(planning_dir)
    while stale := {section for section in own | came.keys()
                    if any(dep not in own and dep not in came for dep in dependencies.get(section, []))}:
        own -= stale
        came = {section: home for section, home in came.items() if section not in stale}
    return own, came


UNPROVEN_OUTCOMES = ("blocked", "disputed")
RULING = "amend the contract, supply what is missing, or drop the requirement"
CHANGED_CONTRACT = "stale-completion-contract"
UNREADABLE_CONTRACT = "unreadable-completion-contract"  # A record that no new record settles, only restoring a file.


def unproven_sections(planning_dir: Path, sections) -> dict[str, dict[str, Any]]:
    """Sections whose latest progress event ends them blocked or disputed, with its reason and evidence, and those that
    wait for the user's answer to an open question.

    Only an explicit --stage started or a new outcome follows such an event, so the outcome stands until reopened.
    A completion record outranks an outcome, so status callers pass only unrecorded sections. Unreadable progress
    reads as none here: commands that act on these sections read it with `compatibility.progress_events` first, which
    sends that file for repair, and an unrecorded section never counts complete either way."""
    from ..project import questions

    waiting = questions.waiting(planning_dir, sections)
    try:
        path = _storage.progress_path(planning_dir / "implementation")
        events = validate_implementation_progress(_storage.load_json(path), path).get("events", []) if path.exists() else []
    except (OSError, ValueError):
        return waiting
    latest = {event["section"]: event for event in events if isinstance(event, dict) and isinstance(event.get("section"), str)}
    return {section: {"outcome": event["stage"], "reason": event.get("reason"), "evidence": event.get("evidence")}
            for section in sections if (event := latest.get(section)) and event.get("stage") in UNPROVEN_OUTCOMES} | waiting


def reopen_error(planning_dir: Path, section: str, stage: str | None = None) -> str | None:
    """An unproven section takes no other step, record included, until it is reopened. Only the user's answer reopens
    one that waits for it."""
    from ..project import questions

    if not (entry := unproven_sections(planning_dir, [section]).get(section)):
        return None
    if waits := questions.waiting(planning_dir, [section]):
        return f"{section} is waiting: {waits[section]['reason']}"
    return None if stage == "started" else (
        f"{section} is {entry['outcome']}; once the user rules, reopen it with implement-progress --stage started.")


def plan_section(planning_dir: Path, section: str) -> None:
    """Refuse a section the plan does not list: outcomes and amendments are saved for good."""
    if section not in _sections.check_section_progress(planning_dir).get("sections", []):
        raise ValueError(f"{section} is not a section of this plan.")


def unproven_outcome(planning_dir: Path, section: str, *, reason: str | None, receipt: str | None,
                     requirement: str | None) -> dict[str, Any]:
    """The reason and evidence that end a section blocked or disputed instead of done: this section's current
    captured receipt that failed or timed out against current inputs, a requirement it cannot meet as written, or both."""
    from ..checks import compatibility, mutable_inputs, pair_chain, verification
    from ..plan import context, planning_contract

    reason = (reason or "").strip()
    if not pair_chain.is_finding(reason):  # One check for the lines outcomes and amendments keep.
        raise ValueError("Give --reason: one printable line saying why the section cannot be done as written, "
                         "not a placeholder.")
    if not receipt and not requirement:
        raise ValueError("Cite evidence: --receipt with this section's failing implement-verify receipt, "
                         "--requirement with the REQ it cannot meet as written, or both.")
    plan_section(planning_dir, section)
    target_dir = mutable_inputs.target_directory(planning_dir)
    if section in completed_sections(planning_dir, target_dir=target_dir):
        raise ValueError(f"{section} is recorded complete; a completion record outranks blocked and disputed outcomes.")
    compatibility.require_activation(planning_dir, section)
    evidence: dict[str, Any] = {}
    if requirement:
        named = context.context_requirement_ids(_storage.read_text(planning_dir / "sections" / f"{section}.md"))
        if requirement not in (named or planning_contract.requirements(planning_dir)[0]):
            raise ValueError(f"{requirement} is not a requirement {section} implements.")
        evidence["requirement"] = requirement
    if receipt:
        path, current = _storage.resolve_path(receipt), verification.receipt_path(planning_dir, section).resolve()
        if path != current:
            raise ValueError(f"Cite {section}'s current receipt, {current}; capture it with implement-verify --section {section}.")
        raw = path.read_bytes()
        result = json.loads(raw)
        if error := verification.failing_receipt_error(result, planning_dir, target_dir, section):
            raise ValueError(error)
        evidence["receipt"] = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                               **{key: result.get(key) for key in ("outcome", "command", "exit_code", "seconds")}}
    return {"reason": reason, "evidence": evidence}


def implementation_recording_status(planning_dir: Path, state: dict[str, Any] | None = None, *, target_dir: Path | None = None) -> dict[str, Any]:
    state = load_implementation_state(planning_dir) if state is None else state
    progress = _sections.check_section_progress(planning_dir)
    sections = progress.get("sections", []) if progress.get("state") not in {"invalid_index", "no_index"} else []
    known_sections = set(sections)
    recorded, carried = recorded_sections(planning_dir, state, target_dir=target_dir)
    recorded_known = sorted(recorded & known_sections)
    remaining = [section for section in sections if section not in recorded]
    pending = sorted(state.get("pending_sections", {}))
    raw_completed = state.get("completed_sections", {})
    invalid = sorted(set(raw_completed) - recorded - carried.keys() - set(pending)) if isinstance(raw_completed, dict) else []
    sections_recorded_complete = bool(sections) and not remaining and not pending and progress.get("state") == "complete"
    if sections_recorded_complete:
        recording_state = "complete"
    elif pending:
        recording_state = "pending"
    elif recorded_known:
        recording_state = "partial"
    else:
        recording_state = "not_started"
    return {
        "section_progress": progress,
        "recording_state": recording_state,
        "sections_recorded_complete": sections_recorded_complete,
        "recorded_sections": recorded_known,
        "remaining_sections": remaining,
        **({"carried_sections": shown} if (shown := {section: carried[section] for section in remaining if section in carried})
           else {}),
        "unproven_sections": unproven_sections(planning_dir, remaining),
        "pending_sections": pending,
        "invalid_completed_sections": invalid,
        "unknown_recorded_sections": sorted(recorded - known_sections),
        "legacy_unbound_sections": sorted(section for section in recorded_known
                                           if "input_snapshot" not in raw_completed[section]),
        "changed_code_sections": sorted(section for section in recorded_known
                                         if code_observations_changed(planning_dir, raw_completed[section], target_dir)),
        "verification_sources": {section: (record["verification_result"].get("source")
                                             if isinstance(record.get("verification_result"), dict) else "legacy_unknown")
                                 for section, record in (raw_completed.items() if isinstance(raw_completed, dict) else [])
                                 if isinstance(record, dict)},
    }


def implementation_state_path(planning_dir: Path) -> Path:
    state_path = planning_dir / "implementation" / "zagrosi_implement_state.json"
    legacy_state_path = planning_dir / "implementation" / "deep_implement_state.json"
    if not _storage.has_record(state_path) and _storage.has_record(legacy_state_path):
        return legacy_state_path
    return state_path


def load_implementation_state(planning_dir: Path) -> dict[str, Any]:
    state_path = implementation_state_path(planning_dir)
    if not state_path.exists():
        return {"completed_sections": {}, "created_at": _storage.now_iso()}
    try:
        saved = _storage.load_json(state_path)
    except ValueError as exc:
        raise MutableStateError(f"Cannot read implementation state: {exc}; repair it.") from exc
    return validate_implementation_state(saved, state_path)


def implementation_evidence_by_section(planning_dir: Path) -> dict[str, dict[str, Any]]:
    state = load_implementation_state(planning_dir)
    completed = state.get("completed_sections", {})
    return completed if isinstance(completed, dict) else {}


def compact_section_evidence(record: dict[str, Any]) -> str:
    parts: list[str] = []
    commit = record.get("commit")
    if commit:
        parts.append(f"commit `{commit}`")
    commit_status = record.get("commit_status")
    if commit_status and not commit:
        parts.append(f"commit status `{commit_status}`")
    for key, label in (
        ("files_changed", "files"),
        ("test_files", "tests"),
        ("review_artifacts", "review"),
        ("verification", "verification"),
    ):
        values = _command_args.normalize_repeated(record.get(key, [])) if isinstance(record, dict) else []
        rendered = _wording.compact_values(values, label)
        if rendered:
            parts.append(rendered)
    return "; ".join(parts) if parts else "-"


def review_deferrable(planning_dir: Path) -> bool:
    """Only a lean plan with several sections leaves its section reviews to the whole-change review."""
    from ..plan.artifacts import planning_depth

    return (_policy.is_lean_depth(planning_depth(planning_dir))
            and len(_sections.check_section_progress(planning_dir).get("sections", [])) > 1)


def deferred_sections(state: dict[str, Any]) -> dict[str, Any]:
    """Recorded sections whose fresh review waits for the whole-change review, each with when it was recorded."""
    return {section: record.get("completed_at") for section, record in state.get("completed_sections", {}).items()
            if isinstance(record, dict) and record.get("review_status") == _policy.DEFERRED_REVIEW}


def unreadable_contract(planning_dir: Path, section: str, target_dir: Path | None = None) -> str | None:
    """Why a recorded section's contract cannot be read, if it cannot: restoring it settles that, not a new record."""
    completed = load_implementation_state(planning_dir).get("completed_sections")
    record = completed.get(section) if isinstance(completed, dict) else None
    findings = ([] if record is None else
                completion_evidence_findings(planning_dir, section, record, target_dir=target_dir))
    return next((finding.message for finding in findings if finding.code == UNREADABLE_CONTRACT), None)


def completion_evidence_findings(planning_dir: Path, section: str, record: Any, *, target_dir: Path | None = None,
                                 moved: Moved | None = None) -> list[Finding]:
    """Use the same evidence contract for new records, legacy records, and readiness. Asked about a target, a record
    holds where it was made, or, with `moved`, as it was made where the plan was then."""
    path = implementation_state_path(planning_dir)
    if not _policy.SECTION_RE.fullmatch(section) or not isinstance(record, dict):
        return [_quality.finding("high", "invalid-completion-record", f"{section} completion must be an object.", path)]
    review_path = planning_dir / "implementation" / "code_review" / f"{section}-review.md"
    legacy_review = ""
    if not record.get("review_status") or not record.get("verification"):
        if _storage.has_record(review_path):
            legacy_review = _storage.read_text(review_path)
    status = record.get("review_status")
    if status is None:
        passing_review = _evidence_text.passing_review(legacy_review, allow_legacy=True)
    else:
        passing_review = isinstance(status, str) and status in {"pass", "fixed"}
    from ..checks.verification import result_error

    verification_error = result_error(record.get("verification_result"))
    findings = []
    if status == _policy.DEFERRED_REVIEW:
        if not review_deferrable(planning_dir):
            findings.append(_quality.finding(
                "high", "review-not-deferrable", f"{section}: review status {status} needs a lean plan with more than "
                "one section; review the section in a fresh context and record pass or fixed.", path))
        if record.get("review_model"):
            findings.append(_quality.finding(
                "high", "deferred-review-model", f"{section}: no section reviewer ran for a {status} review, so drop "
                "--review-model; the whole-change rulings name their reviewer's model.", path))
    elif not passing_review:
        findings.append(_quality.finding("high", "missing-review-status", f"{section} lacks a passing review verdict.", path))
    if verification_error:
        findings.append(_quality.finding("high", "missing-verification", f"{section}: {verification_error}", path))
    from ..checks import compatibility, mutable_inputs
    from ..project import journeys

    if target_dir is None:  # A plan cloned or moved since is then judged from the folders its records name.
        moved = mutable_inputs.recorded_move(planning_dir, record)
    section_file = planning_dir / "sections" / f"{section}.md"
    if section_file.is_file():
        try:
            journey_error = journeys.record_error(planning_dir, section, _storage.read_text(section_file),
                                                  record.get("journeys"), elsewhere=moved is not None)
        except (ValueError, OSError) as exc:
            journey_error = str(exc)
        if journey_error:
            findings.append(_quality.finding("high", "invalid-journey-evidence", journey_error, path))
    snapshot = record.get("input_snapshot")
    recorded = target if isinstance(snapshot, dict) and isinstance(target := snapshot.get("target_dir"), str) else None
    if recorded is not None and (moved is not None or target_dir is None):
        made_for, made = Path(recorded), mutable_inputs.evidence_move(planning_dir, record, moved)
    else:
        made_for, made = target_dir if target_dir is not None else _setup_target(planning_dir) or planning_dir, None
    compatibility_error = compatibility.evidence_error(planning_dir, made_for, section, record.get("compatibility"), made)
    if compatibility_error:
        findings.append(_quality.finding("high", "invalid-compatibility-evidence", f"{section}: {compatibility_error}", path))
    from ..checks.red_runs import stored_problem

    if red_problem := stored_problem(record):
        findings.append(_quality.finding("high", "invalid-red-evidence", f"{section}: {red_problem}; record it again "
                                         "after a captured red run, or with a valid --red-waiver.", path))
    if "input_snapshot" in record:
        from ..plan.artifacts import planning_config
        from ..checks.mutable_inputs import contract_inputs

        planning_config(planning_dir)  # Settings it cannot read raise, as everywhere: they may require checks.
        unread = None
        try:
            current, _ = contract_inputs(planning_dir, section, moved)
            fresh = snapshot.get("version") == 1 and snapshot["contract"] == current
        except FileNotFoundError:
            fresh = False
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            fresh, unread = False, exc  # Status still reads the run, and recording stops at the same cause.
        except (ValueError, KeyError, TypeError, AttributeError):
            fresh = False  # A section gone, or a snapshot of another shape.
        if unread is not None:  # Restored unchanged, the record holds again; changed, it reads as stale then.
            findings.append(_quality.finding("high", UNREADABLE_CONTRACT,
                                             f"{section} contract cannot be read: {unread}.", path))
        elif not fresh:
            findings.append(_quality.finding("high", CHANGED_CONTRACT,
                                             f"{section} contract changed after verification; review and record it again.", path))
        # Direct legacy callers may have recorded an explicit target without setup.
        # Compare identity whenever this invocation or the saved config selects one.
        if not (_for_setup_target(planning_dir, recorded, moved) if target_dir is None else
                moved is not None or recorded == str(_storage.real_path(target_dir))):
            findings.append(_quality.finding("high", "stale-completion-target",
                                             f"{section} was verified for another target; review and record it for the selected target.", path))
    return findings


def _for_setup_target(planning_dir: Path, recorded: str | None, moved: Moved | None) -> bool:
    """Whether a record was made for the target of the plan's last setup, as both name it. Where a setup in another
    checkout followed the record, both targets have to be one folder now."""
    saved = load_implementation_config(planning_dir).get("target_dir")
    if saved is None or recorded == str(saved if moved else _storage.real_path(saved)):
        return True
    now = moved.target if moved else recorded
    if now is None or recorded == saved:
        return False
    target = _setup_target(planning_dir)
    return target is not None and _storage.real_path(now) == _storage.real_path(target)


def _setup_target(planning_dir: Path) -> Path | None:
    """The plan's target now, if only by a guess, for records read without acting on them."""
    from ..checks import mutable_inputs

    try:
        return mutable_inputs.target_directory(planning_dir)
    except TargetUnsure as exc:
        return exc.guess


def implementation_state_analysis(
    planning_dir: Path, state: dict[str, Any] | None = None, *, target_dir: Path | None = None,
) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    progress = _sections.check_section_progress(planning_dir)
    state_path = implementation_state_path(planning_dir)
    if progress["state"] in {"invalid_index", "no_index"}:
        findings.append(_quality.finding("critical", "invalid-sections", "Cannot validate implementation without valid sections/index.md.", planning_dir / "sections" / "index.md"))
        return findings, {}
    try:
        if state is None:
            if not state_path.exists():
                findings.append(_quality.finding("high", "missing-state", "zagrosi_implement_state.json is missing.", state_path))
            state = load_implementation_state(planning_dir)
        else:
            state = validate_implementation_state(state, state_path)
    except (OSError, ValueError) as exc:
        findings.append(_quality.finding("critical", "invalid-state", str(exc), state_path))
        return findings, {"state_path": str(state_path)}
    completed = state.get("completed_sections", {})
    for section in progress["sections"]:
        if section not in completed:
            findings.append(_quality.finding("medium", "section-not-recorded", f"{section} is not recorded complete.", state_path))
            continue
        record = completed[section]
        findings.extend(completion_evidence_findings(planning_dir, section, record, target_dir=target_dir))
        if isinstance(record, dict) and not record.get("completed_at"):
            findings.append(_quality.finding("low", "missing-completed-at", f"{section} has no completed_at timestamp.", state_path))
    pending = sorted(state.get("pending_sections", {}))
    if pending:
        findings.append(_quality.finding("high", "pending-completion", f"Completion checks must be retried for: {', '.join(pending)}.", state_path))
    return findings, {
        "sections_dir": str(planning_dir / "sections"),
        "state_path": str(state_path),
        "completed_sections": sorted(completed),
        "pending_sections": pending,
    }


def lint_implementation_state(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.sections_dir).parent
    findings, extras = implementation_state_analysis(planning_dir)
    return _quality.emit_quality("implementation-state", findings, args, extras)
