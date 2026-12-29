"""Runtime exhibits: user-test evidence bound to requirements, a commit and a digest. Exhibits verify nothing."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import subprocess

from ..changes import git_listing, provenance
from ..checks import mutable_inputs
from ..core import managed_path, output, policy, redaction, storage
from ..delivery.attestation_records import EvidenceError
from ..implement import actions, state_first
from ..plan import planning_contract, sections
from ..project import lessons
from .review_map import RECORDS

KIND = "nicodeen-runtime-exhibits"
NAME = "exhibits.json"
MAX_BYTES = 64 * 1024 * 1024
KINDS = {**dict.fromkeys((".png", ".jpg", ".jpeg", ".gif", ".webp"), "screenshot"),
         **dict.fromkeys((".mp4", ".webm", ".mov"), "clip"),
         **dict.fromkeys((".txt", ".md", ".log"), "transcript"),
         **dict.fromkeys((".json", ".html", ".xml"), "response")}
TEXT_KINDS = ("transcript", "response")
FIELDS = ("id", "name", "kind", "bytes", "sha256", "requirements", "commit", "dirty", "source_digest", "scanned",
          "evidence_dir", "recorded_at")
SHOWN_LINES = 5  # secret line numbers a refusal names


def record_path(planning: Path) -> Path:
    return planning.joinpath(*RECORDS, NAME)


def home_relative(path: Path) -> str:
    """`path` under the home folder as `~/...`, so committed records need not name the account."""
    try:
        home = Path.home().resolve()
    except RuntimeError:  # No home folder is known.
        return str(path)
    if len(home.parts) < 2:  # A filesystem root is no one's home folder.
        return str(path)
    if path == home:
        return "~"
    return f"~/{path.relative_to(home).as_posix()}" if path.is_relative_to(home) else str(path)


def secret_lines(text: str) -> list[int]:
    """Line numbers holding what the captured-output filter would redact; never the secrets themselves."""
    lines = [number for number, line in enumerate(text.split("\n"), start=1) if redaction.redact(line) != line]
    if lines or (redacted := redaction.redact(text)) == text:
        return lines
    # A secret spanning lines, such as a private key block: name where it starts.
    start = len(os.path.commonprefix([text, redacted]))
    return [text.count("\n", 0, start) + 1]


def text_problem(name: str, data: bytes) -> EvidenceError | None:
    """Why a text exhibit cannot be shared: not UTF-8, or a line that looks like a secret."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return EvidenceError("not-utf8", f"{name} is not UTF-8 text; save the transcript as UTF-8.")
    if lines := secret_lines(text):
        more = f" and {len(lines) - SHOWN_LINES} more" if len(lines) > SHOWN_LINES else ""
        return EvidenceError("exhibit-secret", f"{name} holds what looks like a secret on line "
                                               f"{', '.join(map(str, lines[:SHOWN_LINES]))}{more}; replace each with "
                                               f"{redaction.REDACTED} and record it again.")
    return None


def _named(item: dict) -> bool:
    """The name stays inside its evidence folder on every system and gives the kind; the folder's saved form is
    under `~` or absolute on some system, so a record written on one reads on another."""
    name, folder = item["name"], item["evidence_dir"]
    if not (isinstance(name, str) and isinstance(folder, str) and "\\" not in name):
        return False
    relative = PurePosixPath(name)
    # Windows joins a rooted name such as `C:/x.png` as an absolute path; `a:b.png` has no root and stays inside.
    return (bool(relative.parts) and not relative.is_absolute() and ".." not in relative.parts
            and not PureWindowsPath(name).root and KINDS.get(relative.suffix.lower()) == item["kind"]
            and (folder == "~" or folder.startswith("~/") or PurePosixPath(folder).is_absolute()
                 or PureWindowsPath(folder).is_absolute()))


def _well_formed(item) -> bool:
    """One saved exhibit: every field present, each of its type and shape."""
    return (isinstance(item, dict) and set(item) == set(FIELDS) and _named(item)
            and isinstance(item["id"], str) and re.fullmatch(r"E[1-9][0-9]*", item["id"]) is not None
            and isinstance(item["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is not None
            and isinstance(item["commit"], str) and actions.OBJECT_NAME.fullmatch(item["commit"]) is not None
            and type(item["bytes"]) is int and item["bytes"] >= 0
            and isinstance(item["requirements"], list) and bool(item["requirements"])
            and all(isinstance(requirement, str) and policy.REQ_ID_RE.fullmatch(requirement)
                    for requirement in item["requirements"])
            and item["requirements"] == sorted(set(item["requirements"]))
            and (item["dirty"] is None or type(item["dirty"]) is bool)
            and (item["source_digest"] is None or isinstance(item["source_digest"], str))
            and type(item["scanned"]) is bool and isinstance(item["recorded_at"], str))


def _exhibits(saved, path: Path) -> list[dict]:
    """A saved record's exhibits; ValueError when it is malformed, so no reader follows a name out of its folder."""
    exhibits = saved.get("exhibits") if isinstance(saved, dict) else None
    if (not isinstance(saved, dict) or saved.get("version") != 1 or saved.get("kind") != KIND
            or not isinstance(exhibits, list) or not all(map(_well_formed, exhibits))
            or len({item["id"] for item in exhibits}) != len(exhibits)
            or len({(item["evidence_dir"], item["name"]) for item in exhibits}) != len(exhibits)):
        raise ValueError(f"Malformed exhibit record: {path}")
    return exhibits


def load(planning: Path) -> list[dict]:
    """Recorded exhibits, oldest first; ValueError when the record is malformed."""
    path = record_path(planning)
    if not managed_path.check_managed_path(planning, path, single_link=True):
        return []
    return _exhibits(json.loads(path.read_bytes()), path)


def require_plan(planning: Path) -> None:
    """Refuse a folder that holds no plan, such as a mistyped path, before anything is written under it."""
    if not ((planning / "sections" / "index.md").is_file() or state_first.record_mode(planning)):
        raise EvidenceError("missing-plan", f"No plan at {planning}; pass the plan folder that holds sections/index.md "
                                            "or status.json.")


def repository(target: Path) -> Path:
    """The Git work tree holding `target`, or `target` itself outside Git, where every commit is unknown."""
    top = (provenance.git(target, "rev-parse", "--show-toplevel", check=False) or "").strip()
    return Path(top).resolve() if top else target


def read_file(path: Path) -> bytes | None:
    """A regular single-link file's exact bytes, up to one past MAX_BYTES; None for anything else. The descriptor
    read must be the file the path itself named before it was opened, so a link, pipe or alias, or a file swapped
    for one around the open, is never read, even where the system cannot refuse a link at open."""
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            return None
        descriptor = os.open(path, flags)
    except OSError:
        return None
    try:
        if not os.path.samestat(before, os.fstat(descriptor)):
            return None
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            return handle.read(MAX_BYTES + 1)
    finally:
        os.close(descriptor)


def _edited(planning: Path, target: Path, root: Path) -> bool:
    """Whether a source under `target` differs from HEAD. The plan's own records, lessons and attestation statements
    change as work is recorded after testing, so they never count."""
    try:
        git_listing.refuse_unseen(target)  # Status passes over a folder closed to this user.
        listed = provenance.git(target, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    except ValueError as exc:
        raise EvidenceError("unknown-commit", f"git status failed in {target}: {exc}") from exc
    records = mutable_inputs.plan_scope(planning, target)
    for entry in filter(None, listed.split("\0")):
        path = root / entry[3:]  # porcelain paths are relative to the repository root
        if not path.is_relative_to(target):
            continue
        relative = path.relative_to(target).as_posix()
        if not (mutable_inputs.is_statement(relative) or lessons.is_lesson_path(relative)
                or mutable_inputs.covered(path, records)):
            return True
    return False


def _commit(planning: Path, target: Path, root: Path, revision: str) -> tuple[str, bool | None, str | None]:
    """The full commit, whether the work tree's sources differ from it, and their digest, both only for HEAD."""
    commit = None if revision.startswith("-") else provenance.commit_id(target, revision)
    if not commit:
        raise EvidenceError("unknown-commit", f"No commit {revision} in {target}; name the commit the test ran on.")
    if commit != provenance.commit_id(target, "HEAD"):
        return commit, None, None
    names = sections.check_section_progress(planning).get("sections", [])
    # Plans without a section index keep no source digest to compare; any other failure is reported.
    digest = mutable_inputs.verification_snapshot(planning, target)["source_digest"] if names else None
    return commit, _edited(planning, target, root), digest


def _exhibit(evidence: Path, name: str) -> tuple[Path, str, bytes]:
    """The exhibit file, its kind and bytes: a regular single-link file in the evidence folder, never a link."""
    path = Path(os.path.normpath(evidence / name))
    kind = KINDS.get(path.suffix.lower())
    if kind is None:
        raise EvidenceError("unsupported-exhibit", f"Record screenshots, clips, transcripts or responses: "
                                                   f"{', '.join(sorted(KINDS))}.")
    inside = path.is_relative_to(evidence) and path != evidence and storage.real_path(path) == path
    if (data := read_file(path) if inside else None) is None:
        raise EvidenceError("not-a-file", f"{name} is not a regular single-link file inside {evidence}; links, hard "
                                          "links, pipes and folders are refused.")
    if len(data) > MAX_BYTES:
        raise EvidenceError("exhibit-too-large", f"{name} exceeds {MAX_BYTES} bytes; record a shorter clip.")
    return path, kind, data


def record(args) -> int:
    """usertest-exhibit: record one evidence file as a runtime exhibit, leaving the file where it is."""
    try:
        planning = storage.resolve_path(args.planning_dir)
        require_plan(planning)
        target = mutable_inputs.target_directory(planning, getattr(args, "target_dir", None))
        evidence = storage.resolve_path(args.evidence_dir)
        if not evidence.is_dir():
            raise EvidenceError("not-a-folder", f"No evidence folder at {evidence}.")
        root = repository(target)
        if evidence.is_relative_to(root):  # the repository holds the target
            raise EvidenceError("evidence-inside-target", "Keep user-test evidence outside the repository; a "
                                                          "folder inside it stales receipts and may be committed.")
        path, kind, data = _exhibit(evidence, args.exhibit)
        if kind in TEXT_KINDS and (problem := text_problem(args.exhibit, data)):
            raise problem
        known = set(planning_contract.requirements(planning)[0])
        wanted = sorted(set(args.req))
        if unknown := [req for req in wanted if req not in known]:
            raise EvidenceError("unknown-requirement", f"{', '.join(unknown)} is not a requirement of this plan "
                                                       f"({', '.join(sorted(known)) or 'none'}).")
        commit, dirty, digest = _commit(planning, target, root, args.commit)
        entry = {"name": path.relative_to(evidence).as_posix(), "kind": kind, "bytes": len(data),
                 "sha256": hashlib.sha256(data).hexdigest(), "requirements": wanted, "commit": commit, "dirty": dirty,
                 "source_digest": digest, "scanned": kind in TEXT_KINDS, "evidence_dir": home_relative(evidence),
                 "recorded_at": storage.now_iso()}
        destination = record_path(planning)
        managed_path.check_managed_path(planning, destination, single_link=True)

        def add(saved: dict) -> None:
            nonlocal entry
            exhibits = _exhibits(saved, destination)
            same = next((item for item in exhibits
                         if (item["evidence_dir"], item["name"]) == (entry["evidence_dir"], entry["name"])), None)
            entry = {"id": same["id"] if same else f"E{1 + max((int(item['id'][1:]) for item in exhibits), default=0)}",
                     **entry}
            if not _well_formed(entry):  # saved, it would make every reader refuse the whole record
                raise EvidenceError("invalid-name", f"{entry['name']} is a name Windows reads differently, holding a "
                                                    "backslash or starting with a drive such as `C:/`. Rename the file "
                                                    "and record it again.")
            saved["exhibits"] = [entry if item is same else item for item in exhibits] + ([] if same else [entry])

        # Its own lock, not the plan's verification lock: a long capture never holds up recording.
        storage.update_json_locked(destination, lambda: {"version": 1, "kind": KIND, "exhibits": []}, add)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)
    return output.print_json({"success": True, "record_path": str(destination), "exhibit": entry,
                              "note": "Exhibits show what a tester saw and verify nothing: no receipt, record, "
                                      "journey or attestation reads them."})
