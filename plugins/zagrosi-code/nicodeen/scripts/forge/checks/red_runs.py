"""Red runs: a section's green reruns a captured failure on a changed tree, or the record carries a waiver.

Records with neither `red_run` nor `red_waiver` predate this gate and stay complete.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import shlex
import subprocess
from typing import Any

from ..core import evidence_text, storage
from ..core.managed_path import check_managed_path
from .mutable_inputs import captured_in
from .verification import NO_VERDICT, is_argv, receipt_path

WAIVER_KINDS = ("docs", "config", "refactor", "manual")
MANUAL_SOURCES = ("attestation", "inspection")
DIGEST = re.compile(r"[0-9a-f]{64}")
# Punctuation, symbols and spaces around a REASON, in any script.
EDGES = re.compile(r"^[\W_]+|[\W_]+$")
EARLIEST = datetime.min.replace(tzinfo=timezone.utc)
WAIVER_HELP = ("--red-waiver KIND REASON, KIND docs (prose files outside test folders), config, refactor (needs a "
               "baseline or differential probes) or manual (attestation or inspection green)")
# Folders whose files tests read as data, such as golden files and snapshots, known by the words of their names
# split at case changes, digits and punctuation: a word starting with test or ending in tests, as in `tests`,
# `testdata`, `testsuite`, `unittests` or `MyLib.Tests`, or one of TEST_WORDS; or by a name in TEST_FOLDERS. Stored
# waivers are rechecked at every status, so the rule errs toward test data: prose there takes a manual waiver.
# Singular compounds are listed, since any word ending in test would take latest or contest.
TEST_WORDS = {"fixture", "fixtures", "snapshot", "snapshots", "mock", "mocks", "golden", "goldens", "unittest",
              "integrationtest", "smoketest", "systemtest", "functest", "functionaltest", "acceptancetest",
              "regressiontest", "loadtest", "perftest", "stresstest"}
TEST_FOLDERS = {"spec", "e2e"}
WORDS = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


class RedRunError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _moment(value: Any) -> datetime | None:
    from ..team.group_evidence import utc_time

    try:
        return datetime.fromisoformat(utc_time(value))
    except ValueError:
        return None


def _digest(result: dict) -> str | None:
    snapshot = result.get("snapshot")
    digest = snapshot.get("source_digest") if isinstance(snapshot, dict) else None
    return digest if isinstance(digest, str) and DIGEST.fullmatch(digest) else None


def red_problem(result: Any) -> str | None:
    """Why a receipt is no red run, or None for a captured run that failed on the check's own verdict."""
    if not isinstance(result, dict) or result.get("version") != 1 or result.get("source") != "captured":
        return "only a captured run can fail first"
    if result.get("outcome") != "failed":
        return f"it {result.get('outcome', 'has no outcome')}"
    if result.get("error"):
        return str(result["error"])
    code = result.get("exit_code")
    if type(code) is not int or code in NO_VERDICT:
        return f"exit {code} is no verdict of the check"
    started, finished = _moment(result.get("started_at")), _moment(result.get("finished_at"))
    if not is_argv(result.get("command")) or started is None or finished is None or _digest(result) is None:
        return "the receipt is incomplete"
    if started > finished:
        return "it finishes before it starts, as a clock stepping back mid-run leaves it"
    return None


def saved_path(saved: Any, field: str) -> str | None:
    """A path a record keeps, without letter case, since macOS keeps the one a command was given."""
    path = saved.get(field) if isinstance(saved, dict) else None
    return path.casefold() if isinstance(path, str) else None


def plan_folder(result: dict) -> str | None:
    """The planning folder a result was captured or typed in, the only one a failing run counts in: one copied from a
    teammate's shows nothing about this checkout."""
    folder = captured_in(result)
    return folder.casefold() if folder else None


def _elsewhere(planning_dir: Path, target_dir: Path, result: dict) -> str | None:
    """Where else a result comes from, or None for one captured or typed in this plan folder, for this target."""
    if plan_folder(result) != str(storage.real_path(planning_dir)).casefold():
        return "it was captured in another plan folder"
    ran_in = saved_path(result.get("snapshot"), "target_dir")
    return None if ran_in in (None, str(storage.real_path(target_dir)).casefold()) else f"it ran in {result['snapshot']['target_dir']}"


def captured_here(planning_dir: Path, target_dir: Path, result: dict) -> bool:
    return _elsewhere(planning_dir, target_dir, result) is None


def _finished(result: dict) -> str | None:
    """Why a run of a section that another checkout recorded shows nothing of it: what it changed was here already."""
    return "it ran on the finished source: capture one with --before" if result.get("finished") else None


def _problem(planning_dir: Path, target_dir: Path, result: dict) -> str | None:
    """Why a receipt is no red run of this plan and target, or None."""
    return red_problem(result) or _elsewhere(planning_dir, target_dir, result) or _finished(result)


def precedes(red_end: datetime, green_start: datetime, exact: bool) -> bool:
    """Whether a red run that ended at `red_end` came before its green. Captured runs keep microseconds, so they
    compare exactly; manual results and records keep whole seconds, so a manual green compares whole seconds, unless
    `exact` keeps the order of a statement collected before that rule."""
    return (red_end if exact else red_end.replace(microsecond=0)) <= green_start


def load_receipt(planning_dir: Path, path: Path, *, archived: bool = False) -> dict | None:
    """A receipt object, or None when missing. One that cannot be read raises its error: it may be the red run that
    refuses a green. An archived one is named for the hash of the bytes a rerun found, so one that still hashes to its
    name yet holds no receipt was damaged before that rerun: no red run is lost, and no repair could restore it.

    Links anywhere below the planning folder raise ValueError, as the receipt writers refuse them."""
    if not check_managed_path(planning_dir, path):
        return None
    try:
        data = storage.load_json(path)
        if not isinstance(data, dict):
            raise ValueError(f"{path} holds no receipt.")
    except ValueError:  # Not UTF-8, not JSON, or no object.
        if archived and path.stem == hashlib.sha256(path.read_bytes()).hexdigest():
            return None
        raise
    return data


def _receipts(planning_dir: Path, section: str) -> list[dict]:
    """The section's archived receipts and its current one, oldest first."""
    current = receipt_path(planning_dir, section)
    history = current.parent / "history" / section
    paths = storage.entries(history, "*.json") if check_managed_path(planning_dir, history, directory=True) else []
    found = [data for path in [*paths, current]
             if (data := load_receipt(planning_dir, path, archived=path != current)) is not None]
    return sorted(found, key=lambda data: _moment(data.get("finished_at") or data.get("completed_at")) or EARLIEST)


def current_red(planning_dir: Path, section: str, target_dir: Path | None = None) -> list[str] | None:
    """The implement-verify options and `--` argv that rerun the section's current receipt when it is a red run."""
    from .mutable_inputs import target_directory

    try:
        data = load_receipt(planning_dir, receipt_path(planning_dir, section))
        if data is None or _problem(planning_dir, target_directory(planning_dir, target_dir), data) is not None:
            return None
    except (OSError, ValueError):  # Recording refuses it; guidance falls back to placeholders.
        return None
    return rerun(data)


def _baseline(planning_dir: Path, target_dir: Path, result: dict) -> bool:
    """Whether a run of this plan and target passed on other source than a section has now."""
    return _passes(result) and captured_here(planning_dir, target_dir, result) and _finished(result) is None


def before_change(planning_dir: Path, target_dir: Path, section: str, *, failing: bool) -> list[str] | None:
    """The command of the latest run here on a section's source as it was before its change that is a red run or, without
    `failing`, passed."""
    runs = [data["command"] for data in _receipts(planning_dir, section)
            if (_problem(planning_dir, target_dir, data) is None if failing else _baseline(planning_dir, target_dir, data))]
    return runs[-1] if runs else None


def green_pairing(planning_dir: Path, section: str, target_dir: Path | None = None) -> str | None:
    """How recording would take the section's current receipt when it is a passing capture: "stale" when its inputs
    changed since it ran, "unchanged" when its check also failed on this same tree, which recording refuses whatever
    the waiver, "paired" when it reruns a captured red on another tree; otherwise None."""
    from .mutable_inputs import target_directory
    from .verification import receipt_error

    try:
        green = load_receipt(planning_dir, receipt_path(planning_dir, section))
        if (green is None or not _passes(green) or (tree := _digest(green)) is None
                or _moment(green.get("started_at")) is None):
            return None
        target = target_directory(planning_dir, target_dir)
        pairing = _pairing(planning_dir, target, section, green, {})[2]
        # Rerunning a green with no red run to pair records nothing, so the costly freshness check waits for a pair.
        if not pairing:
            return None
        if receipt_error(green, planning_dir, target, section) is not None:
            return "stale"
    except (OSError, ValueError):  # Recording refuses it with its own reason.
        return None
    return "unchanged" if _on_tree(pairing, tree) else "paired"


def rerun(run: dict) -> list[str]:
    """The implement-verify options and `--` argv that rerun a captured run, keeping its journey."""
    journey = run.get("journey")
    return [*(["--journey", journey] if isinstance(journey, str) and journey else []), "--", *run["command"]]


def _passes(result: dict) -> bool:
    return (result.get("source") == "captured" and result.get("outcome") == "passed" and not result.get("error")
            and result.get("exit_code") == 0 and is_argv(result.get("command")) and _digest(result) is not None)


def _verify_command(planning_dir: Path, target_dir: Path, section: str, run: dict) -> str:
    from ..implement.actions import verify_command

    return shlex.join(verify_command(planning_dir, target_dir, section, *rerun(run)))


def _tree(planning_dir: Path, target_dir: Path, section: str, green: dict) -> str:
    """The green's source digest; manual results without a receipt were checked against the current tree."""
    if digest := _digest(green):
        return digest
    from .mutable_inputs import verification_snapshot

    try:
        return verification_snapshot(planning_dir, target_dir, section)["source_digest"]
    except subprocess.SubprocessError as exc:
        raise ValueError(f"Cannot read the source tree the green ran on: {exc}") from exc


def _pairing(planning_dir: Path, target_dir: Path, section: str, green: dict, record: dict) -> tuple[list[dict], ...]:
    """The section's receipts up to its green, as `stored_problem` orders them, their red runs and the reds of the
    green's check (any captured red, for a manual green)."""
    captured = green.get("source") == "captured"
    start = _green_start(green, record)
    receipts = [data for data in _receipts(planning_dir, section) if start is None or _ends_by(data, start, captured)]
    reds = [data for data in receipts if _problem(planning_dir, target_dir, data) is None]
    return receipts, reds, [red for red in reds if not captured or red["command"] == green["command"]]


def _on_tree(pairing: list[dict], tree: str) -> list[dict]:
    """The paired red runs that failed on the green's own source tree."""
    return [red for red in pairing if _digest(red) == tree]


def _green_start(green: dict, record: dict) -> datetime | None:
    """When a green ran, for the red runs that must end by then: a captured run's start, else the time its manual
    result was saved, or its record's for a result typed at recording; manual times keep whole seconds."""
    if green.get("source") == "captured":
        return _moment(green.get("started_at"))
    return _moment(green.get("completed_at") or record.get("completed_at"))


def _ends_by(data: dict, start: datetime, exact: bool) -> bool:
    """Whether a receipt ended by a green's start; one with no end of its own, such as a manual one, is kept."""
    end = _moment(data.get("finished_at"))
    return end is None or precedes(end, start, exact)


def proof(planning_dir: Path, target_dir: Path, section: str, record: dict, waiver: list[str] | None) -> dict:
    """The record field that shows red before green: {"red_run": ...} or {"red_waiver": ...}."""
    green = record["verification_result"]
    receipts, reds, pairing = _pairing(planning_dir, target_dir, section, green, record)
    # Only a paired red run that failed on the green's own tree refuses it, so the tree waits for one: a manual green
    # typed at recording has no receipt, so reading its tree hashes the whole target, under the plan's state lock.
    if pairing and (same := _on_tree(pairing, _tree(planning_dir, target_dir, section, green))):
        rerun = _verify_command(planning_dir, target_dir, section, same[-1])
        raise RedRunError("unchanged-since-red", (
            f"{section}'s check failed on this same source tree at {same[-1]['finished_at']}, so no change made it "
            "pass: the check is flaky or reads something outside the tree, and no --red-waiver excuses that. Only a "
            "changed source tree lifts this: make the change, or make the check independent of that outside state, "
            f"then rerun {rerun} and record again."))
    if waiver is not None:
        field = {"red_waiver": _waiver(planning_dir, target_dir, record, waiver, receipts)}
    elif pairing:
        red = pairing[-1]
        field = {"red_run": {"command": red["command"], "exit_code": red["exit_code"],
                             "finished_at": red["finished_at"], "source_digest": _digest(red)}}
    else:
        raise RedRunError("missing-red-run", _missing(planning_dir, target_dir, section, record, receipts, reds))
    if problem := stored_problem({**record, **field}):
        raise RedRunError("invalid-red-evidence", f"{section}: {problem}")
    return field


def _missing(planning_dir: Path, target_dir: Path, section: str, record: dict, receipts: list[dict],
             reds: list[dict]) -> str:
    from ..implement.actions import verify_command

    if reds:
        latest = _verify_command(planning_dir, target_dir, section, reds[-1])
        return f"The green must rerun a red check after the change: {latest}, then record with that receipt; or pass {WAIVER_HELP}."
    failed = [problem for data in receipts
              if data.get("outcome") == "failed" and (problem := _problem(planning_dir, target_dir, data))]
    note = f" The latest failing run does not count: {failed[-1]}." if failed else ""
    check = shlex.join(verify_command(planning_dir, target_dir, section, "--before", "<commit>", "--", "<check>"))
    source = [path for path in record["files_changed"] if path not in record["test_files"]] or ["<source file>"]
    aside = shlex.join(["git", "-C", str(target_dir), "--literal-pathspecs", "checkout", "--no-overlay", "<commit>", "--",
                        *source])
    return (f"No captured red run precedes this green.{note} Capture the check failing without the change: {check}, naming the "
            "commit before the change, runs it in a copy with the source of that commit. Then rerun the same argv and "
            "record. Where the check cannot run in a copy, set the change aside here but keep its tests, capture the check "
            f"failing and restore the change. One already committed goes with {aside}, which overwrites uncommitted edits to "
            f"those files, and comes back with HEAD as the commit, before you commit anything. Or pass {WAIVER_HELP}.")


def _waiver(planning_dir: Path, target_dir: Path, record: dict, waiver: list[str], receipts: list[dict]) -> dict:
    kind, reason = waiver
    field = {"kind": kind, "reason": reason.strip()}
    if problem := _waiver_problem(field, record):
        raise _refused(problem)
    if kind == "refactor":
        from . import differential

        green = record["verification_result"]
        if (planning_dir / differential.PROBES).exists():
            differential.load_probes(planning_dir)  # Invalid probes are refused with their own reason.
            field["coverage"] = "differential"
        elif green.get("source") == "captured" and any(
                _baseline(planning_dir, target_dir, data) and data["command"] == green["command"]
                and _digest(data) != _digest(green) for data in receipts):
            field["coverage"] = "baseline"
        else:
            raise _refused("a refactor waiver needs coverage; capture the green check passing before the change (a "
                           f"baseline), or declare probes in {planning_dir / differential.PROBES} for the differential check")
    return field


def _refused(problem: str) -> RedRunError:
    return RedRunError("invalid-red-waiver", f"Cannot record --red-waiver: {problem}.")


def _docs(path: str) -> bool:
    """Prose by the review map's rule, outside the folders tests read data from. Recording refuses absolute names,
    so folders count from the checkout; either separator splits them."""
    from ..review.review_map import is_prose

    path = path.replace("\\", "/")
    return is_prose(path) and not any(_test_data(folder) for folder in path.split("/")[:-1])


def _test_data(folder: str) -> bool:
    words = [word.lower() for word in WORDS.findall(folder)]
    return folder.lower() in TEST_FOLDERS or any(
        word in TEST_WORDS or word.startswith("test") or word.endswith("tests") for word in words)


def _waiver_problem(waiver: Any, record: dict) -> str | None:
    """Why a waiver cannot stand for this record's green and declared files, or None."""

    if not isinstance(waiver, dict) or waiver.get("kind") not in WAIVER_KINDS:
        return f"the waiver KIND must be one of {', '.join(WAIVER_KINDS)}"
    reason = waiver.get("reason")
    # A placeholder dressed in punctuation, such as `N/A.`, `TBD…` or `— none —`, says nothing either.
    if (not isinstance(reason, str) or not reason.strip().isprintable()
            or not evidence_text.substantive(EDGES.sub("", reason))):
        return "give the waiver a REASON, one printable line saying why no captured check can fail first"
    if waiver["kind"] == "docs":
        listed = [record.get(key) or [] for key in ("files_changed", "test_files")]
        if not all(isinstance(paths, list) and all(isinstance(path, str) for path in paths) for paths in listed):
            return "a docs waiver needs the record's file lists to hold paths"
        files = [path for paths in listed for path in paths]
        if not files:
            return "a docs waiver needs the section's files: pass --file or --test-file for each changed file"
        if code := [path for path in files if not _docs(path)]:
            return (f"a docs waiver covers prose outside test folders; capture a red run for {', '.join(code)}, or "
                    "record prose in a test folder with an inspection green and --red-waiver manual")
    green = record.get("verification_result")
    if waiver["kind"] == "manual" and (not isinstance(green, dict) or green.get("source") not in MANUAL_SOURCES):
        return "a manual waiver is for an attestation or inspection green; capture a red run for a captured check"
    allowed = {"kind", "reason", "coverage"} if waiver["kind"] == "refactor" else {"kind", "reason"}
    if not set(waiver) <= allowed:
        return f"a {waiver['kind']} waiver holds only {', '.join(sorted(allowed))}"
    return None


def stored_problem(record: dict) -> str | None:
    """Why a record's stored red run or waiver contradicts its green, or None; a record with neither is pre-gate."""
    red, waiver = record.get("red_run"), record.get("red_waiver")
    if red is None and waiver is None:
        return None
    if red is not None and waiver is not None:
        return "it stores both a red run and a waiver"
    green = record.get("verification_result")
    green = green if isinstance(green, dict) else {}
    captured = green.get("source") == "captured"
    if waiver is not None:
        if problem := _waiver_problem(waiver, record):
            return problem
        if waiver["kind"] == "refactor" and waiver.get("coverage") not in ("baseline", "differential"):
            return "a refactor waiver names its coverage, baseline or differential"
        return None
    if (not isinstance(red, dict) or set(red) != {"command", "exit_code", "finished_at", "source_digest"}
            or not is_argv(red["command"]) or type(red["exit_code"]) is not int or red["exit_code"] in NO_VERDICT
            or not isinstance(red["source_digest"], str)
            or not DIGEST.fullmatch(red["source_digest"]) or (finished := _moment(red["finished_at"])) is None):
        return "its red run is malformed"
    if captured and red["command"] != green.get("command"):
        return "its red run is not the check its green reruns"
    if red["source_digest"] == _digest(green):
        return "its red run failed on the green's own source tree"
    start = _green_start(green, record)
    if start is None or not precedes(finished, start, captured):
        return "its red run does not precede its green"
    return None
