"""Review-map inputs: changed lines from Git, line coverage reports and mutation results."""

from __future__ import annotations

import hashlib
from itertools import pairwise
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from typing import Any

from ..checks import mutable_inputs
from ..core import tool_files
from ..core.git_files import GIT_TIMEOUT_SECONDS
from ..team.team_git import _REPOSITORY_ENV

# Command-line options override user config that would reshape the parsed output; hunk bodies are
# parsed line by line, so fused hunks or forced context (diff.interHunkContext, GIT_DIFF_OPTS) still count.
# Without an index refresh, Git lists a file whose stat alone changed but prints no patch for it.
GIT = ("git", "-c", "core.quotePath=false", "-c", "diff.autoRefreshIndex=true")
DIFF = ("diff", "--relative", "-M", "--no-color", "--no-ext-diff", "--no-textconv", "--submodule=short")
HUNK_RE = re.compile(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
PYTEST_PHASE_RE = re.compile(r"\|(?:setup|run|teardown)$")
KINDS = {"A": "added", "C": "copied", "D": "deleted", "R": "renamed", "T": "typechange"}
MAX_TEXT_BYTES = 8 * 1024 * 1024
MAX_REPORT_BYTES = 256 * 1024 * 1024  # parsing JSON this size already takes gigabytes of memory

DETECTED = {"killed", "timeout"}
UNDETECTED = {"survived", "no_coverage"}
IGNORED = {"error", "skipped"}
HAND_WRITTEN = "hand-written"  # a builder's wrong version, not a tool's mutant


class GitError(ValueError):
    def __init__(self, args: tuple[str, ...], returncode: int, stderr: str):
        super().__init__(f"git {args[0]} failed: {stderr or f'exit {returncode}'}")
        self.returncode, self.stderr = returncode, stderr


def _git(target: Path, *args: str) -> str:
    # Repository variables from a calling hook or shell would point Git at another repository.
    env = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV and key != "GIT_DIFF_OPTS"}
    try:
        result = subprocess.run([*GIT, *args], cwd=target, capture_output=True, check=False, env=env,
                                timeout=GIT_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        raise ValueError(f"git {args[0]} did not finish within {GIT_TIMEOUT_SECONDS} seconds.") from None
    except OSError as exc:
        raise ValueError(f"Cannot run git in {target}: {exc.strerror or exc}") from None
    if result.returncode:
        raise GitError(args, result.returncode, result.stderr.decode("utf-8", "replace").strip())
    return result.stdout.decode("utf-8", "surrogateescape")


def resolve_base(target: Path, base: str) -> str:
    """The merge base of `base` and HEAD, so commits that landed on `base` later are not counted."""
    if not base or base.startswith("-"):
        raise ValueError("--base must name a commit.")
    try:
        commit = _git(target, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").strip()
    except GitError as exc:
        if exc.returncode == 1 and not exc.stderr:  # --quiet: the name resolves to no commit
            raise ValueError(f"Unknown base commit: {base}") from None
        raise
    try:
        return _git(target, "merge-base", commit, "HEAD").strip()
    except GitError as exc:
        if exc.returncode == 1 and not exc.stderr:
            raise ValueError(f"No merge base between {base} and HEAD.") from None
        raise


def _lines(text: str) -> list[str]:
    """Lines as Git numbers them: split on newline only, without the line ending."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return [line.removesuffix("\r") for line in lines]


def file_lines(target: Path, path: str) -> list[str] | None:
    """Text lines without endings, or None for binary, unreadable, oversized or non-regular files."""
    full = target / path
    try:
        if full.is_symlink() or not full.is_file() or full.stat().st_size > MAX_TEXT_BYTES:
            return None
        raw = full.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    try:
        return _lines(raw.decode("utf-8-sig"))  # a byte order mark is not part of the first line
    except UnicodeDecodeError:
        return None


def _patch_lines(path: str, text: str) -> tuple[list[int], int, bool]:
    """Added post-image line numbers, the removed-line count and the binary flag of one file's patch."""
    added, removed, binary = [], 0, False
    number = old_left = new_left = 0
    for line in text.split("\n"):
        if old_left > 0 or new_left > 0:
            if line.startswith("+"):
                added.append(number)
                number, new_left = number + 1, new_left - 1
            elif line.startswith("-"):
                removed, old_left = removed + 1, old_left - 1
            elif not line.startswith("\\"):  # context: a space, or nothing under diff.suppressBlankEmpty
                number, old_left, new_left = number + 1, old_left - 1, new_left - 1
        elif line.startswith("@@ "):
            match = HUNK_RE.match(line)
            if match is None:
                raise ValueError(f"Unreadable diff hunk for {path}: {line}")
            old_count, start, new_count = match.groups()
            old_left = 1 if old_count is None else int(old_count)
            new_left = 1 if new_count is None else int(new_count)
            number = int(start)
        elif line.startswith("Binary files "):
            binary = True
    return added, removed, binary


def changed_files(target: Path, base: str, exclude=()) -> tuple[str, list[dict[str, Any]]]:
    """Files changed from base to the working tree, with added post-image lines, attestation statements left out.
    Untracked files count too, except those in cache, dependency or environment folders, which only a tracked copy
    makes part of a change."""
    sha = resolve_base(target, base)
    prefixes = [PurePosixPath(item).as_posix().rstrip("/") for item in exclude]

    def kept(path: str) -> bool:
        return not mutable_inputs.is_statement(path) and not any(
            path == prefix or path.startswith(prefix + "/") for prefix in prefixes)

    fields = _git(target, *DIFF, "--name-status", "-z", sha, "--").split("\0")
    entries: list[dict[str, Any]] = []
    position = 0
    while position < len(fields) and fields[position]:
        status = fields[position]
        if status[0] in "RC":
            entries.append({"kind": KINDS[status[0]], "old_path": fields[position + 1], "path": fields[position + 2]})
            position += 3
        else:
            entries.append({"kind": KINDS.get(status[0], "modified"), "old_path": None, "path": fields[position + 1]})
            position += 2
    patch = _git(target, *DIFF, "--unified=0", "--src-prefix=a/", "--dst-prefix=b/", sha, "--")
    # Both listings come from one diff queue in one order; positions align without parsing quoted paths.
    # A type change, such as a file replaced by a symlink, prints as a deletion and a creation.
    chunks = re.split(r"^diff --git ", patch, flags=re.M)[1:]
    spans = [2 if entry["kind"] == "typechange" else 1 for entry in entries]
    if len(chunks) != sum(spans):
        raise ValueError(f"Cannot align git diff output with its file list: {len(chunks)} patches for "
                         f"{len(entries)} files ({', '.join(sorted({entry['kind'] for entry in entries}))}).")
    files: list[dict[str, Any]] = []
    position = 0
    for entry, span in zip(entries, spans):
        text = "".join(chunks[position:position + span])
        position += span
        if kept(entry["path"]):
            added, removed, binary = _patch_lines(entry["path"], text)
            files.append({**entry, "added": added, "removed": removed, "binary": binary})
    for path in filter(None, _git(target, "ls-files", "--others", "--exclude-standard", "-z").split("\0")):
        if kept(path) and not tool_files.in_tool_folder(path):
            lines = file_lines(target, path)  # unreadable files are not scored; Git has not classified them
            files.append({"kind": "untracked", "old_path": None, "path": path, "removed": 0, "binary": False,
                          "added": list(range(1, len(lines) + 1)) if lines else []})
    return sha, files


def _relative(name: str, root: Path) -> str | None:
    if os.sep == "/" and "\\" in name and not os.path.lexists(root / name):
        name = name.replace("\\", "/")  # a report written on Windows
    path = Path(name)
    try:
        return (path if path.is_absolute() else root / path).resolve().relative_to(root).as_posix()
    except (ValueError, OSError):
        return None


def _entry(files: dict, name, root: Path) -> dict | None:
    path = _relative(str(name), root)
    return None if path is None else files.setdefault(path, {"executed": set(), "missing": set(), "contexts": {}})


def _numbers(values) -> set[int]:
    if not isinstance(values, list) or not all(type(value) is int and value > 0 for value in values):
        raise TypeError(f"line numbers must be positive integers: {values!r:.60}")
    return set(values)


def _coverage_py(data: dict, root: Path) -> dict:
    files = {}
    for name, report in data["files"].items():
        if (entry := _entry(files, name, root)) is None:
            continue
        entry["executed"] |= _numbers(report.get("executed_lines", []))
        # Excluded lines count as missing unless a test ran them: nothing else proves them.
        entry["missing"] |= _numbers(report.get("missing_lines", [])) | _numbers(report.get("excluded_lines", []))
        for line, contexts in report.get("contexts", {}).items():
            if not (isinstance(line, str) and line.isascii() and line.isdigit() and int(line) > 0
                    and isinstance(contexts, list)):
                raise TypeError(f"contexts must map line numbers to lists of test ids: {line!r:.40}")
            # pytest-cov appends the test phase; a static context, such as a platform label, prefixes the test.
            if tests := {PYTEST_PHASE_RE.sub("", context) for context in contexts if context}:
                entry["contexts"].setdefault(int(line), set()).update(tests)
    return files


def _istanbul(data: dict, root: Path) -> dict:
    files = {}
    for name, report in data.items():
        if (entry := _entry(files, report.get("path", name), root)) is None:
            continue
        for key, location in report["statementMap"].items():
            line = location["start"]["line"]
            if type(line) is not int or line < 1:
                raise TypeError(f"statement {key!r:.20} starts on invalid line {line!r:.20}")
            (entry["executed"] if report["s"].get(key, 0) > 0 else entry["missing"]).add(line)
    return files


def _lcov(text: str, root: Path, source: Path) -> dict:
    files, entry, test = {}, None, ""
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if line.startswith("TN:"):
            test = line[3:].strip()
        elif line.startswith("SF:"):
            entry = _entry(files, line[3:].strip(), root)
        elif line.startswith("DA:") and entry is not None:
            try:
                line_number, hits = (int(value) for value in line[3:].split(",")[:2])
                if line_number < 1 or hits < 0:
                    raise ValueError
            except ValueError:
                raise ValueError(f"Malformed lcov line {number} in {source}: {line:.80}") from None
            if hits > 0:
                entry["executed"].add(line_number)
                if test:
                    entry["contexts"].setdefault(line_number, set()).add(test)
            else:
                entry["missing"].add(line_number)
        elif line == "end_of_record":
            entry = None
    return files


def _parse_coverage(text: str, root: Path, source: Path) -> tuple[str, dict] | None:
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict):
        if isinstance(data.get("meta"), dict) and isinstance(data.get("files"), dict):
            return "coverage.py", _coverage_py(data, root)
        if data and all(isinstance(item, dict) and isinstance(item.get("statementMap"), dict)
                        and isinstance(item.get("s"), dict) for item in data.values()):
            return "istanbul", _istanbul(data, root)
    elif data is None and re.search(r"^SF:", text, re.M):
        return "lcov", _lcov(text, root, source)
    return None


def load_coverage(paths, target: Path, *, strict: bool = True) -> tuple[dict[str, dict], list[dict[str, Any]]]:
    """Merge reports, a line staying missing only when no report executes it; also describe each report used."""
    root = target.resolve()
    merged, used = {}, []
    for path in map(Path, paths):
        try:
            if (size := path.stat().st_size) > MAX_REPORT_BYTES:
                raise ValueError(f"Coverage report {path} has {size} bytes, over the {MAX_REPORT_BYTES} the map reads; "
                                 "leave out test contexts or measure fewer files.")
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read coverage report {path}: {exc.strerror or exc}") from None
        try:
            parsed = _parse_coverage(raw.decode("utf-8", "replace"), root, path)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"Malformed coverage report {path}: {type(exc).__name__} {exc}") from None
        if parsed is None:
            if strict:
                raise ValueError(f"Unrecognized coverage report: {path}; use coverage.py JSON, Istanbul JSON or lcov.")
            continue
        used.append({"path": str(path), "format": parsed[0], "files": len(parsed[1]),
                     "sha256": hashlib.sha256(raw).hexdigest()})
        for name, entry in parsed[1].items():
            slot = merged.setdefault(name, {"executed": set(), "missing": set(), "contexts": {}})
            slot["executed"] |= entry["executed"]
            slot["missing"] |= entry["missing"]
            for line, tests in entry["contexts"].items():
                slot["contexts"].setdefault(line, set()).update(tests)
    for slot in merged.values():
        slot["missing"] -= slot["executed"]
    return merged, used


def _posix_relative(name: str) -> bool:
    path = PurePosixPath(name)
    return not (path.is_absolute() or ".." in path.parts or "\\" in name or not path.parts)


def _line_ranges(value) -> dict[str, list[tuple[int, int]]] | None:
    """Per file, the [start, end] ranges of changed lines whose every built-in mutant ran; kept as ranges, so a
    record cannot make the map expand a huge span."""
    if value is None:
        return None
    if not isinstance(value, dict) or not all(
            isinstance(name, str) and _posix_relative(name) and isinstance(spans, list) and all(
                isinstance(span, list) and len(span) == 2 and all(type(number) is int for number in span)
                and 1 <= span[0] <= span[1] for span in spans)
            and all(earlier[1] < later[0] for earlier, later in pairwise(spans)) for name, spans in value.items()):
        raise ValueError("Malformed mutation results: lines must map target-relative paths to ordered, disjoint "
                         "[start, end] line ranges.")
    return {PurePosixPath(name).as_posix(): [(start, end) for start, end in spans] for name, spans in value.items()}


def _mutant(item, index: int) -> dict:
    where = f"Malformed mutation results: mutants[{index}]"
    if not isinstance(item, dict):
        raise ValueError(f"{where} must be an object.")
    for key in ("path", "original", "status"):
        if not isinstance(item.get(key), str):
            raise ValueError(f"{where}.{key} must be a string.")
    for key in ("mutated", "description"):  # some tools describe an edit without giving its text
        if not isinstance(item.get(key), (str, type(None))):
            raise ValueError(f"{where}.{key} must be a string or null.")
    if not _posix_relative(item["path"]):
        raise ValueError(f"{where}.path must be a target-relative POSIX path.")
    path = PurePosixPath(item["path"])
    line, end_line = item.get("line"), item.get("end_line", item.get("line"))
    if type(line) is not int or type(end_line) is not int or not 1 <= line <= end_line:
        raise ValueError(f"{where}.line and end_line must be integers with 1 <= line <= end_line.")
    status = item["status"]
    outcome = "detected" if status in DETECTED else "undetected" if status in UNDETECTED else (
        "ignored" if status in IGNORED else None)
    if outcome is None:
        raise ValueError(f"{where}.status {status!r} is not one of killed, timeout, survived, no_coverage, error, skipped.")
    killed_by = item.get("killed_by") or []
    if not isinstance(killed_by, list) or not all(isinstance(test, str) for test in killed_by):
        raise ValueError(f"{where}.killed_by must be a list of test ids.")
    suite = item.get("suite")
    if suite not in (None, "normal", "sealed"):
        raise ValueError(f"{where}.suite must be normal, sealed or null.")
    origin = item.get("origin")
    if origin not in (None, HAND_WRITTEN):
        raise ValueError(f"{where}.origin must be {HAND_WRITTEN} or null.")
    edited = item.get("edited")  # the lines a wrong version's hunks change, as the gate read them
    if edited is not None and (origin != HAND_WRITTEN or not isinstance(edited, list) or not edited or any(
            type(number) is not int for number in edited) or edited != sorted(set(edited))
            or not line <= edited[0] <= edited[-1] <= end_line):
        raise ValueError(f"{where}.edited must list lines from line to end_line in order, each once, on a "
                         f"{HAND_WRITTEN} row only.")
    return {"id": str(item.get("id") or f"M{index + 1}"), "path": path.as_posix(), "line": line,
            "end_line": end_line, "operator": str(item.get("operator") or ""), "original": item["original"],
            "mutated": item.get("mutated"), "description": item.get("description"), "status": status,
            "outcome": outcome, "suite": suite, "killed_by": killed_by, "origin": origin, "edited": edited}


def load_mutations(path: Path) -> dict:
    """Validated mutation results in the format agreed with the mutation gate."""
    try:
        raw = Path(path).read_bytes()
        data = json.loads(raw)
    except OSError as exc:
        raise ValueError(f"Cannot read mutation results {path}: {exc.strerror or exc}") from None
    except ValueError as exc:
        raise ValueError(f"Mutation results are not JSON: {path}: {exc}") from None
    if not isinstance(data, dict) or data.get("version") != 1 or data.get("kind") != "forge-mutation-results":
        raise ValueError(f"Mutation results must be version 1 forge-mutation-results: {path}")
    if not isinstance(data.get("mutants"), list):
        raise ValueError("Malformed mutation results: mutants must be a list.")
    paths = data.get("paths")
    if paths is not None and (not isinstance(paths, list) or not all(isinstance(item, str) for item in paths)):
        raise ValueError("Malformed mutation results: paths must be a list of target-relative paths.")
    snapshot = data.get("snapshot")
    if snapshot is not None and not isinstance(snapshot, dict):
        raise ValueError("Malformed mutation results: snapshot must be an object.")
    digest = (snapshot or {}).get("source_digest")
    if digest is not None and not (isinstance(digest, str) and DIGEST_RE.fullmatch(digest)):
        raise ValueError("Malformed mutation results: snapshot.source_digest must be a SHA-256 hex digest or null.")
    mutants, seen = [], set()
    for index, item in enumerate(data["mutants"]):
        mutants.append(mutant := _mutant(item, index))
        if mutant["id"] in seen:  # survivors and detections are grouped by id
            raise ValueError(f"Malformed mutation results: mutants[{index}].id {mutant['id']!r} repeats an earlier id.")
        seen.add(mutant["id"])
    return {"tool": data.get("tool") if isinstance(data.get("tool"), str) else None,
            "paths": None if paths is None else {PurePosixPath(item).as_posix() for item in paths},
            "lines": _line_ranges(data.get("lines")),
            "snapshot_digest": digest, "sha256": hashlib.sha256(raw).hexdigest(), "mutants": mutants}
