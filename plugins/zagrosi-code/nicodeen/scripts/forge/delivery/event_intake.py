"""Deduplicate reports and optionally reproduce one against its committed sources."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from ..changes import change_snapshot, git_listing, provenance
from ..checks.mutable_inputs import digest
from ..core import storage
from ..core.throwaway import ThrowawayFolder
from .outcomes import _read, _short

MAX_ATTEMPTS = 2
FINGERPRINT = re.compile("[a-f0-9]{64}")
STATUSES = {"interrupted", "control_failed", "unconfirmed", "timed_out", "reproduced"}


def _head(root: Path) -> str:
    head = provenance.git(root, "rev-parse", "--verify", "HEAD").strip()
    git_listing.refuse_unseen(root)  # Status passes over a folder closed to this user.
    if provenance.git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Use a clean checkout of the affected build to draft a reproduction.")
    return head


def _events(path) -> list[dict]:
    events = _read(path)
    if not isinstance(events, list):
        raise ValueError("Supply an event array.")
    drafts = []
    for index, row in enumerate(events, start=1):
        if not isinstance(row, dict) or row.get("kind") not in ("issue", "alert", "release"):
            raise ValueError("Expected an issue, alert or release.")
        kind, key, revision = row["kind"], row.get("key"), row.get("revision")
        if not _short(key) or not isinstance(revision, str) or not re.fullmatch("[a-f0-9]{40}([a-f0-9]{24})?", revision):
            raise ValueError("Provide a stable event key and full Git revision.")
        # The body, arbitrary commands and delivery permissions never leave the input.
        identity = json.dumps([kind, key.strip(), revision]).encode()
        drafts.append({"row": index, "kind": kind, "fingerprint": sha256(identity).hexdigest(), "revision": revision,
                       "workflow": "user-testing" if kind == "release" else "debug"})
    return drafts


def _intake(args, head: str) -> dict:
    if not 1 <= args.limit <= 25:
        raise ValueError("Choose a draft limit between 1 and 25.")
    handled = _read(args.handled) if args.handled else []
    if not isinstance(handled, list) or not all(
            isinstance(item, str) and FINGERPRINT.fullmatch(item) for item in handled):
        raise ValueError("Supply a JSON array of handled fingerprints.")
    seen = set(handled)
    drafts = []
    duplicates = stale = deferred = 0
    for draft in _events(args.events):
        fingerprint = draft["fingerprint"]
        if fingerprint in seen:
            duplicates += 1
            continue
        seen.add(fingerprint)
        if draft["revision"] != head:
            stale += 1
        elif len(drafts) >= args.limit:
            deferred += 1
        else:
            drafts.append(draft)
    return {"drafts": drafts, "duplicates": duplicates, "stale": stale, "deferred": deferred,
            "next": "Review each source and its scope. Reproduce only in isolation. No work started."}


def _reviewed_driver(args, root: Path, head: str) -> bytes:
    """Check the build and event at each boundary. Only the operator supplies executable bytes."""
    if (_head(root) != head or provenance.git(root, "replace", "-l")
            or not any(row["fingerprint"] == args.fingerprint and row["revision"] == head
                       for row in _events(args.events))):
        raise ValueError("Match a current event to a clean checkout of its original commit without Git replacements.")
    driver = Path(args.driver).absolute()
    if driver.samefile(args.events):
        raise ValueError("Keep the reviewed driver separate from the reported event.")
    return storage.read_no_follow(str(driver), 64 * 1024)


def _receipt(root: Path, fingerprint: str) -> Path:
    common = provenance.git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n")
    path = Path(common) / "nicodeen-reproductions" / f"{fingerprint}.json"
    if any(storage.linked(item) for item in (path.parent, path, path.with_suffix(".json.lock"))):
        raise ValueError("Use regular local reproduction records.")
    return path


def _valid_attempt(run) -> bool:
    return (isinstance(run, dict) and set(run) == {"status", "inputs"}
            and isinstance(run["status"], str) and run["status"] in STATUSES
            and isinstance(run["inputs"], str) and FINGERPRINT.fullmatch(run["inputs"]) is not None)


def _attempts(path: Path, fingerprint: str) -> list[dict]:
    try:
        record = _read(path)
    except FileNotFoundError:
        return []
    runs = record.get("attempts") if isinstance(record, dict) else None
    if (not isinstance(runs, list) or not 1 <= len(runs) <= MAX_ATTEMPTS
            or set(record) != {"fingerprint", "attempts", "digest"}
            or record["fingerprint"] != fingerprint or not all(map(_valid_attempt, runs))
            or any(run["status"] == "reproduced" for run in runs[:-1])
            or record.get("digest") != digest([fingerprint, runs])):
        raise ValueError("Invalid local reproduction receipt. Check its integrity before continuing.")
    return runs


def _save(path: Path, fingerprint: str, runs: list[dict]) -> None:
    storage.write_json(path, {"fingerprint": fingerprint, "attempts": runs, "digest": digest([fingerprint, runs])})


def _observe(args, root: Path, snapshot, driver: bytes) -> str:
    for case, code, label in (("control", 0, "ok"), ("reported", 1, args.expect)):
        with ThrowawayFolder(prefix="nicodeen-reproduce-") as directory:
            folder = Path(directory) / "project"
            snapshot.materialize(folder)
            script = folder.parent / "driver.py"
            script.write_bytes(driver)
            # Keep the operator's script directory out of imports from the committed project.
            result = change_snapshot.probe(folder, [sys.executable, "-P", "-B", str(script), case], args.timeout,
                                           output_limit=1024)
        if driver != _reviewed_driver(args, root, snapshot.revision):
            raise ValueError("The driver changed during reproduction.")
        if result["timed_out"]:
            return "timed_out"
        if (result["returncode"] != code or result.get("termination_error") or result["stderr"]
                or result.get("stdout_truncated") or result["stdout"] not in (label, label + "\n", label + "\r\n")):
            return "control_failed" if case == "control" else "unconfirmed"
    return "reproduced"


def _reproduce(args, root: Path, head: str) -> dict:
    if not FINGERPRINT.fullmatch(args.fingerprint):
        raise ValueError("Select one fingerprint from intake.")
    if not 1 <= args.timeout <= 60:
        raise ValueError("Choose a timeout between 1 and 60 seconds per case.")
    if (not _short(args.proposal) or args.expect == "ok"
            or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,79}", args.expect)):
        raise ValueError("Provide a short public proposal and a distinct failure label.")
    path = _receipt(root, args.fingerprint)
    if args.status and not path.exists():
        raise ValueError("No local reproduction recorded.")
    with storage.file_lock(path):
        driver = _reviewed_driver(args, root, head)
        runs = _attempts(path, args.fingerprint)
        status = runs[-1]["status"] if runs else None
        reuse = args.status or status == "reproduced"
        if not reuse and len(runs) >= MAX_ATTEMPTS:
            return {"revision": head, "fingerprint": args.fingerprint, "status": "stopped",
                    "attempts": len(runs), "remaining": 0}

        snapshot = change_snapshot.read(root, head)
        evidence = {"revision": head, "fingerprint": args.fingerprint, "driver_sha256": sha256(driver).hexdigest(),
                    "snapshot_sha256": snapshot.digest()}
        inputs = digest([evidence, args.expect, args.proposal, args.timeout])
        if reuse:
            if not runs or inputs != runs[-1]["inputs"]:
                raise ValueError("The reproduction inputs differ from the recorded attempt.")
        else:
            # Reserve before starting. An interrupted attempt still counts against this event's limit.
            runs.append({"status": "interrupted", "inputs": inputs})
            _save(path, args.fingerprint, runs)
            status = _observe(args, root, snapshot, driver)
            runs[-1]["status"] = status
            _save(path, args.fingerprint, runs)
    result = {**evidence, "status": status, "attempts": len(runs), "remaining": MAX_ATTEMPTS - len(runs)}
    if status == "reproduced":
        result.update(remaining=0, draft={"control": "ok", "observed": args.expect, "proposal": args.proposal,
                                          "shared": False})
    return result


def run(args) -> dict:
    root = provenance.repo_root(storage.existing_path(args.target_dir))
    head = _head(root)
    return _intake(args, head) if args.action == "intake" else _reproduce(args, root, head)
