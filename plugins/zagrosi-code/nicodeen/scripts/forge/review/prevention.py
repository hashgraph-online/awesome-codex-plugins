"""Link a checked finding to the observed result of the same probe after a fix. No verification credit."""

from __future__ import annotations

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

from ..core import evidence_text, output, storage, wording
from .review_cli import MANUAL, METHODS

NOTES = Path("implementation/code_review/prevention.json")
DETAILS = ("cause", "area", "owner", "gap", "expect_failure")
ERRORS = (ValueError, OSError, RuntimeError, subprocess.SubprocessError)


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _text(value) -> bool:
    from ..core import redaction

    return (evidence_text.substantive(value) and len(value) <= 500 and value.isprintable()
            and value == value.strip() and redaction.redact(value) == value)


def _validate(note: dict) -> None:
    from . import review_findings
    from ..core import redaction
    from ..delivery.attestation_records import EvidenceError

    if not (isinstance(note, dict) and note.get("method") in METHODS and review_findings._report_ok(note.get("report"))
            and ":" not in note["report"] and note["report"].isprintable()
            and isinstance(note.get("finding"), str) and re.fullmatch(r"F[1-9]\d*", note["finding"])):
        raise ValueError("Name a saved review under implementation/code_review, its finding ID and prevention method.")
    for field in DETAILS:
        if not _text(note.get(field)):
            raise ValueError(f"Give a short, specific, single-line --{field.replace('_', '-')} without secrets.")
    failure, passed = note["expect_failure"], note.get("expect_pass")
    if len(failure) < review_findings.MIN_QUOTE or redaction.REDACTED in failure:
        raise ValueError("Identify the failure with a specific output line of at least eight characters.")
    if note["method"] in MANUAL:
        if note.get("section") is not None or passed is not None:
            raise ValueError("Omit --section and --expect-pass for judgement or deferral.")
    elif (not _text(note.get("section")) or not _text(passed) or passed == failure
          or len(passed) < review_findings.MIN_QUOTE or redaction.REDACTED in passed):
        raise EvidenceError("missing-control", "Give --section and a distinct --expect-pass line of eight or more "
                                               "characters for an automated check.")


def _load(planning: Path) -> list[dict]:
    from ..core import managed_path
    from ..delivery.attestation import STATEMENT_LIMIT, load_statement

    path = planning / NOTES
    if not managed_path.check_managed_path(planning, path, single_link=True):
        return []
    try:
        data = load_statement(storage.read_no_follow(str(path), STATEMENT_LIMIT))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Malformed prevention record at {path}: {exc}") from exc
    if not (isinstance(data, dict) and set(data) == {"version", "incidents"} and type(data["version"]) is int
            and data["version"] == 1 and isinstance(data["incidents"], list)):
        raise ValueError(f"Malformed prevention record at {path}.")
    seen = set()
    for note in data["incidents"]:
        _validate(note)
        keys = {*DETAILS, "section", "expect_pass", "method", "finding", "report"}
        hashes = {"identity", "report_sha256", "confirmation_sha256"}
        if note["method"] not in MANUAL:
            keys.add("receipt")
            hashes.add("receipt_sha256")
        if (set(note) != keys | hashes or ("receipt" in note and not isinstance(note["receipt"], str))
                or not all(isinstance(note[key], str) and re.fullmatch("[0-9a-f]{64}", note[key]) for key in hashes)
                or note["identity"] in seen):
            raise ValueError(f"Missing evidence or duplicate incident at {path}.")
        seen.add(note["identity"])
    return data["incidents"]


def _lines(run: dict) -> list[str]:
    return [line.strip() for key in ("stdout_tail", "stderr_tail") for line in (run.get(key) or "").splitlines()]


def _confirmation(planning: Path, target: Path, note: dict) -> tuple[dict, dict]:
    from ..checks import mutable_inputs
    from ..core import managed_path
    from . import review_findings
    from ..delivery.attestation_records import EvidenceError, moment

    report = planning / note["report"]
    path = report.with_name(f"{report.stem}.findings.json")
    for file in (report, path):
        if not managed_path.check_managed_path(planning, file, single_link=True):
            raise ValueError(f"Missing review report or findings record: {file.name}.")
    with review_findings._state_lock(planning, path):
        record, finding = review_findings._current(path, report, note["finding"])
    if record["report"] != note["report"] or sum(item["id"] == note["finding"] for item in record["findings"]) != 1:
        raise ValueError("The finding ID does not identify a unique finding in this report.")
    if not finding["confirmations"]:
        raise EvidenceError("unconfirmed", "Use review-findings confirm to reproduce this finding first.")
    red = finding["confirmations"][-1]
    if red.get("outcome") == "passed":
        raise EvidenceError("survived", "The latest confirmation passed. The counterexample survived this check.")
    target_digest = mutable_inputs.digest(str(target))
    if red.get("target_digest") != target_digest:
        raise EvidenceError("target-mismatch", "Repeat review-findings confirm in this checkout before recording "
                                               "a correction.")
    if (finding["status"] != "confirmed" or not review_findings.confirmed(finding, target_digest)
            or red.get("expect_failure") != note["expect_failure"]
            or moment(red.get("started_at")) > moment(red.get("finished_at"))):
        raise EvidenceError("disputed", "The latest confirmation does not show the expected failure independently "
                                        "of setup errors. Check the downstream input and output.")
    # The same defect reported twice, even under another number, is one incident.
    return red, {"identity": _digest(review_findings._confirmed_finding(finding)),
                 "report_sha256": record["report_sha256"], "confirmation_sha256": _digest(red)}


def _receipt(planning: Path, path: Path, *, archived: bool = False) -> tuple[dict, str]:
    from ..core import managed_path
    from ..delivery.attestation import STATEMENT_LIMIT, load_statement
    from ..delivery.attestation_records import EvidenceError

    if not managed_path.check_managed_path(planning, path, single_link=True):
        raise EvidenceError("missing-control", "Capture the control with implement-verify --section first.")
    raw = storage.read_no_follow(str(path), STATEMENT_LIMIT)
    digest = hashlib.sha256(raw).hexdigest()
    if archived and path.name != f"{digest}.json":
        raise EvidenceError("stale-receipt", "An archived receipt no longer matches its digest.")
    try:
        result = load_statement(raw)
    except RecursionError as exc:
        raise ValueError("Malformed verification receipt.") from exc
    if not isinstance(result, dict):
        raise ValueError("Expected a verification receipt.")
    return result, digest


def _archived_control(planning: Path, current: Path, digest: str) -> tuple[Path, dict]:
    """Only the exact recorded run survives rotation, and only until its own command runs again."""
    from ..delivery.attestation_records import EvidenceError, moment

    history = current.parent / "history" / current.stem
    path = history / f"{digest}.json"
    bound, _ = _receipt(planning, path, archived=True)
    started = moment(bound.get("started_at"))
    for candidate in history.iterdir():
        if candidate == path or candidate.suffix != ".json":
            continue
        other, _ = _receipt(planning, candidate, archived=True)
        if other.get("command") == bound.get("command") and moment(other.get("finished_at")) >= started:
            raise EvidenceError("stale-receipt", "A later run of this command superseded the recorded receipt.")
    return path, bound


def _control(planning: Path, target: Path, note: dict, red: dict) -> dict:
    from ..plan import sections
    from ..checks import verification
    from ..delivery.attestation_records import EvidenceError, moment

    section = note["section"]
    if section not in sections.check_section_progress(planning).get("complete", []):
        raise EvidenceError("missing-control", "Choose a section in this plan's index.")
    path = verification.receipt_path(planning, section)
    if "receipt" in note and note["receipt"] != path.relative_to(planning).as_posix():
        raise EvidenceError("stale-receipt", "The recorded section receipt path changed.")
    green, digest = _receipt(planning, path)
    if ("receipt_sha256" in note and green.get("source") == "captured"
            and verification.is_argv(green.get("command")) and green["command"] != red["command"]):
        digest = note["receipt_sha256"]
        path, green = _archived_control(planning, path, digest)
    if green.get("source") != "captured" or green.get("error") or verification.result_error(green):
        raise EvidenceError("missing-control", "The control needs a passing section capture.")
    if green.get("stdout_truncated") or green.get("stderr_truncated"):
        raise EvidenceError("disputed", "Truncated output can hide the failure. Rerun with a focused probe.")
    if (green["command"] != red["command"] or moment(green.get("started_at")) < moment(red["finished_at"])
            or moment(green["started_at"]) > moment(green.get("finished_at"))
            or not all(isinstance(green.get(key), str) for key in ("stdout_tail", "stderr_tail"))
            or note["expect_pass"] not in _lines(green) or note["expect_failure"] in _lines(green)):
        raise EvidenceError("disputed", "Rerun the same check after the failure. It must show the passing control "
                                        "without the failure diagnostic.")
    if error := verification.receipt_error(green, planning, target, section):
        raise EvidenceError("stale-receipt", error)
    return {"receipt": path.relative_to(planning).as_posix(), "receipt_sha256": digest}


def _evidence(planning: Path, target: Path, note: dict) -> dict:
    red, evidence = _confirmation(planning, target, note)
    if note["method"] not in MANUAL:
        evidence.update(_control(planning, target, note, red))
    return evidence


def record(args) -> int:
    from . import exhibits, review_findings
    from ..checks import verification

    try:
        planning, target, report, _ = review_findings._paths(args)
        exhibits.require_plan(planning)
        path = planning / NOTES
        if report == path:
            raise ValueError("Pass the original review, not the prevention record.")
        note = {key: getattr(args, key) for key in (*DETAILS, "section", "expect_pass", "method", "finding")}
        note["report"] = report.relative_to(planning).as_posix()
        _validate(note)
        with verification.verification_lock(planning):
            incidents = _load(planning)
            note.update(_evidence(planning, target, note))
            kept = [item for item in incidents if item["identity"] != note["identity"]]
            storage.write_json(path, {"version": 1, "incidents": [*kept, note]})
    except ERRORS as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)
    return output.print_json({"success": True, "record_path": str(path), "incident": note})


def inspect(planning: Path, target: Path) -> list[dict]:
    """Recheck rather than inheriting a stored status. The caller holds the plan verification lock."""
    notes = _load(planning)
    for note in notes:
        try:
            for field, value in _evidence(planning, target, note).items():
                if field == "receipt":
                    note[field] = value  # Show where the digest-bound control can be inspected now.
                elif note.get(field) != value:
                    raise ValueError(f"The {field.removesuffix('_sha256')} changed after recording.")
            note["state"] = note["method"] if note["method"] in MANUAL else "paired"
        except ERRORS as exc:
            note.update(state="stale", reason=str(exc))
    return notes


def _recurring(notes: list[dict]) -> list[dict]:
    grouped = defaultdict(list)
    for note in notes:
        if note["state"] != "stale":
            grouped[(note["cause"], note["area"])].append(note)
    return [{"cause": cause, "area": area, "count": len(items),
             "owners": sorted({item["owner"] for item in items}),
             "findings": sorted(f"{item['report']}#{item['finding']}" for item in items)}
            for (cause, area), items in sorted(grouped.items()) if len(items) > 1]


def _summary(report: dict) -> list[str]:
    lines = [f"{item['report']}#{item['finding']} ({item['state']}, {item['owner']}): "
             f"{item['cause']}. {item.get('reason', item['gap'])}" for item in report["incidents"]]
    lines += [f"Recurring in {item['area']} ({item['count']}): {item['cause']}. Owners: {', '.join(item['owners'])}"
              for item in report["recurring"]]
    return wording.printable_lines(lines) or ["No prevention notes."]


def status(args) -> int:
    from . import exhibits
    from ..checks import mutable_inputs, verification

    try:
        planning = storage.resolve_path(args.planning_dir)
        exhibits.require_plan(planning)
        target = storage.looked_up(mutable_inputs.target_directory(planning, args.target_dir))
        with verification.verification_lock(planning):
            notes = inspect(planning, target)
    except ERRORS as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)
    return output.print_json({"success": True, "incidents": notes, "recurring": _recurring(notes)}, text=_summary)
