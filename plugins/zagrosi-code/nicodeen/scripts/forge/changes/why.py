"""Intent blame: explain a line or a requirement from Forge provenance maps and records.

`why PATH:LINE` follows a line through plain git blame and every provenance map to the section
that wrote it, with the section's requirements, decisions, red and green checks, receipt, tests
and review rulings. `why REQ-ID` lists where a requirement's lines and tests are now. Lines match
by digest, so answers survive squash merges, rebases, moves and edits; each match names its kind
(exact, moved or edited) and a confidence (high, medium or low).
"""

from __future__ import annotations

import argparse
import os
import re
from collections import Counter
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from functools import cached_property
from itertools import pairwise
from pathlib import Path
from typing import Any

from ..checks import verification as _verification
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.policy import PRODUCT, REQ_ID_RE
from ..implement import actions as _actions
from ..implement import state as _state
from ..plan import artifacts as _artifacts
from ..plan import planning_contract as _contract
from . import git_listing as _git_listing
from . import provenance as _provenance

LINE_TARGET = re.compile(r"(?P<path>.+):(?P<line>[1-9][0-9]*)")
# Letters and digits a line needs to count as strong evidence, so lone braces and keywords never match alone.
MIN_WEIGHT = 12
# Rows an edit may add beyond the recorded lines it replaced.
SLACK = 3
# A line marks where to look only where a file holds it at most this often, so common lines never choose.
SEED_LIMIT = 4
MAX_SCAN_FILES = 2000
MAX_SCAN_BYTES = 64 * 1024 * 1024
CONFIDENCE = ("low", "medium", "high")
MATCHES = ("edited", "moved", "exact")
# The context digest at a file's first or last line, which every file has.
EDGE = _provenance.line_digest("")


class _Text:
    """One file's non-blank rows with their line digests, weights and context digests."""

    def __init__(self, path: str, lines: list[str]):
        self.path = path
        self.normalized = [_provenance.normalize(line) for line in lines]
        self.rows = [index for index, text in enumerate(self.normalized) if text]
        self.digests = [_provenance.line_digest(self.normalized[index]) for index in self.rows]
        self.weights = [sum(character.isalnum() for character in self.normalized[index]) for index in self.rows]

    @cached_property
    def positions(self) -> dict[str, list[int]]:
        return _rows_by(self.digests)

    @cached_property
    def above(self) -> list[str]:
        return [_provenance.context(self.normalized, index - 1, -1) for index in self.rows]

    @cached_property
    def below(self) -> list[str]:
        return [_provenance.context(self.normalized, index + 1, 1) for index in self.rows]

    @cached_property
    def full_above(self) -> list[str | None]:
        """Contexts above that may anchor another file's lines: a short one, as near a file's top, is too common."""
        return [digest if row >= _provenance.CONTEXT_LINES else None for row, digest in enumerate(self.above)]

    @cached_property
    def full_below(self) -> list[str | None]:
        last = len(self.rows) - _provenance.CONTEXT_LINES
        return [digest if row < last else None for row, digest in enumerate(self.below)]

    @cached_property
    def strong(self) -> set[str]:
        """Digests of the lines heavy enough to count as evidence alone."""
        return {digest for digest, weight in zip(self.digests, self.weights, strict=True) if weight >= MIN_WEIGHT}

    @cached_property
    def starts(self) -> dict[str, list[int]]:
        """Rows by the context digest above them."""
        return _rows_by(self.above)

    @cached_property
    def ends(self) -> dict[str, list[int]]:
        """Rows by the context digest below them."""
        return _rows_by(self.below)

    def weight(self, start: int, end: int) -> int:
        return sum(self.weights[start:end])

    def line(self, row: int) -> int:
        return self.rows[row] + 1


def _rows_by(digests: list[str]) -> dict[str, list[int]]:
    rows: dict[str, list[int]] = {}
    for row, digest in enumerate(digests):
        rows.setdefault(digest, []).append(row)
    return rows


class _Repository:
    """One repository's files, each read once, and the history checks answers need."""

    def __init__(self, root: Path, excluded: list[str], unread: list[OSError]):
        self.root = root
        # Why Git could not open the folders its listings leave out; the answer comes from the rest.
        self.unread = unread
        # Planning directories hold records, never moved code.
        self.excluded = excluded
        self.texts: dict[str, _Text | None] = {}
        self.found: dict[tuple[int, str], list[dict[str, Any]]] = {}
        self.statuses: dict[str, str] = {}
        self.commits: dict[str, str | None] = {}
        self.changed: dict[str | None, set[str]] = {}
        # One index and one scan limit serve the whole query, however many maps it searches.
        self.index: dict[str, set[str]] = {}
        self.scanned: set[str] = set()
        self.budget = MAX_SCAN_BYTES
        self.moves: dict[int, list[str]] = {}
        self.gains: dict[tuple[str | None, str], set[int]] = {}
        self.warnings: list[str] = []

    def text(self, path: str) -> _Text | None:
        """A file's rows; None outside the repository, for links, binaries and large files, and when unreadable.

        Map paths are data, so one naming a file outside the repository reads nothing.
        """
        if path not in self.texts:
            lines = None
            try:
                if _storage.real_path(self.root / path).is_relative_to(self.root):
                    lines = _provenance.file_lines(self.root / path)
            except OSError as exc:
                self.warnings.append(f"Cannot read {path}: {exc}")
            self.texts[path] = _Text(path, lines) if lines is not None else None
        return self.texts[path]

    def clusters(self, hunk: dict[str, Any], text: _Text, since: str | None = None) -> list[dict[str, Any]]:
        """Where a hunk's lines are in one file; another file may hold only the lines the recorded file lost.

        `since` is the commit the hunk's map searches from (see `since`).
        """
        key = (id(hunk), text.path)
        if key not in self.found:
            if text.path == hunk["file"]:
                self.found[key] = _clusters(hunk, text)
            else:
                paths = self._changed(since)
                unique = {digest for digest in hunk["line_digests"]
                          if self.index.get(digest, set()) & paths == {text.path}}
                self.found[key] = _clusters(hunk, text, self.placed(hunk), self._gained(since, text), unique)
        return self.found[key]

    def placed(self, hunk: dict[str, Any]) -> set[int]:
        """Hunk lines the recorded file still holds unchanged; the others, edited or gone, may have moved."""
        text = self.text(hunk["file"])
        return {line for cluster in self.clusters(hunk, text) for line in cluster["matched"]} if text else set()

    def since(self, document: dict[str, Any]) -> str | None:
        """The commit a map's moved lines are searched from: its head, else its base once a squash merge or a
        fresh clone dropped the head; None, when the repository holds neither, leaves every file a candidate."""
        for value in (document.get("head"), document.get("base")):
            if isinstance(value, str) and _provenance.COMMIT_RE.fullmatch(value):
                if value not in self.commits:
                    self.commits[value] = _provenance.commit_id(self.root, value)
                if self.commits[value]:
                    return self.commits[value]
        return None

    def commit_status(self, commit: str | None) -> str | None:
        if not commit:
            return None
        if commit not in self.statuses:
            self.statuses[commit] = ("in-history" if _provenance.is_ancestor(self.root, commit, "HEAD")
                                     else "not-in-history")
        return self.statuses[commit]

    def candidates(self, hunk: dict[str, Any], since: str | None) -> list[str]:
        """Files changed since `since` that hold two digests of lines the recorded file lost."""
        if id(hunk) not in self.moves:
            placed = self.placed(hunk)
            lost = {digest for line, digest in enumerate(hunk["line_digests"]) if line not in placed}
            paths = self._changed(since) if lost else set()
            counts = Counter(path for digest in lost for path in self.index.get(digest, ()) if path in paths)
            self.moves[id(hunk)] = sorted(path for path, count in counts.items()
                                          if count >= 2 and path != hunk["file"])
        return self.moves[id(hunk)]

    def elsewhere(self, hunk: dict[str, Any], since: str | None) -> list[_Text]:
        return [text for path in self.candidates(hunk, since) if (text := self.text(path))]

    def _changed(self, since: str | None) -> set[str]:
        """Files moved lines may sit in: those changed since `since` and untracked ones, or every file Git tracks
        or does not ignore without that commit. Each enters the query's index once, within its scan limits."""
        if since not in self.changed:
            changed = (_provenance.git(self.root, "diff", "--name-only", "-z", "--no-renames", since, "--", check=False)
                       if since else None)
            listing = ["ls-files", "-z", "--others", "--exclude-standard"]
            if changed is None:
                listing.insert(2, "--cached")
            listed = _provenance._paths(_provenance.git(self.root, *listing, unread=self.unread))
            # The diff leaves out a file added since then in a folder closed to this user, without a warning.
            self.unread += _git_listing.unseen(self.root, _provenance.tracked_names(self.root)).values()
            paths = sorted(path for path in _provenance._paths(changed) | listed
                           if not any(path == item or path.startswith(item + "/") for item in self.excluded))
            found = self.changed[since] = set()
            for number, path in enumerate(paths):
                if path not in self.scanned:
                    if len(self.scanned) == MAX_SCAN_FILES or self.budget <= 0:
                        self.warnings.append(f"Searched {number} of {_wording.plural(len(paths), 'file')} for moved lines.")
                        break
                    self.scanned.add(path)
                    self._scan(path)
                found.add(path)
        return self.changed[since]

    def _scan(self, path: str) -> None:
        """Index one file's line digests, charging what reading it costs against the query's limit."""
        try:
            # Reading costs the same for a binary: file_lines reads any file up to its cap whole.
            self.budget -= min((self.root / path).lstat().st_size, _provenance.MAX_FILE_BYTES)
            lines = _provenance.file_lines(self.root / path) or []
        except FileNotFoundError:
            return
        except OSError as exc:
            self.warnings.append(f"Cannot read {path}: {exc}")
            return
        for line in lines:
            if text := _provenance.normalize(line):
                self.index.setdefault(_provenance.line_digest(text), set()).add(path)

    def _gained(self, since: str | None, text: _Text) -> set[int]:
        """Rows whose line the file holds more often than at `since`: lines that may have moved in.

        Every row, when that commit is unknown.
        """
        key = (since, text.path)
        if key not in self.gains:
            if since is None:
                self.gains[key] = set(range(len(text.rows)))
            else:
                blob = _provenance.git(self.root, "cat-file", "blob", f"{since}:{text.path}", check=False) or ""
                earlier = Counter(_provenance.line_digest(line) for line in map(_provenance.normalize, blob.split("\n"))
                                  if line)
                self.gains[key] = {row for row, digest in enumerate(text.digests)
                                   if len(text.positions[digest]) > earlier[digest]}
        return self.gains[key]


def _windows(digests: list[str], text: _Text, before: str | None, after: str | None) -> list[list[int]]:
    """Row ranges where a hunk may survive: around its lines that are rare in the file, and its recorded context."""
    count = len(digests)
    starts: set[int] = set()
    for index, digest in enumerate(digests):
        rows = text.positions.get(digest, [])
        if len(rows) <= SEED_LIMIT:
            starts.update(row - index for row in rows)
    if before is not None:
        starts.update(text.starts.get(before, []))
    if after is not None:
        starts.update(row - count + 1 for row in text.ends.get(after, []))
    windows: list[list[int]] = []
    for start in sorted(starts):
        low, high = max(0, start - SLACK), min(len(text.rows), start + count + SLACK)
        if windows and low <= windows[-1][1]:
            windows[-1][1] = max(windows[-1][1], high)
        elif low < high:
            windows.append([low, high])
    return windows


def _snug(blocks: list[tuple[int, int, int]], text: _Text, above: Sequence[str | None],
          before: str | None) -> list[tuple[int, int, int]]:
    """Blocks (hunk line, row, size) of weak lines moved against the next block where the same lines sit there.

    A matcher takes the earliest copy of a common line, such as a brace far above the code it closed.
    """
    snug = list(blocks)
    for index in range(len(snug) - 2, -1, -1):
        (line, row, size), (following, start, _) = snug[index], snug[index + 1]
        moved = start - (following - line)
        anchored = line == 0 and before is not None and above[row] == before
        if (moved > row and not anchored and max(text.weights[row:row + size]) < MIN_WEIGHT
                and text.digests[moved:moved + size] == text.digests[row:row + size]):
            snug[index] = (line, moved, size)
    return snug


def _grouped(blocks: list[tuple[int, int, int]]) -> list[list[tuple[int, int, int]]]:
    """Matching blocks (hunk line, row, size) split where they lie too far apart to be one edited block."""
    groups: list[list[tuple[int, int, int]]] = []
    for block in blocks:
        last = groups[-1][-1] if groups else None
        # Blocks far apart in the file survive separately; only a short gap is an edit between them.
        if last and block[1] - last[1] - last[2] <= block[0] - last[0] - last[2] + SLACK:
            groups[-1].append(block)
        else:
            groups.append([block])
    return groups


def _clusters(hunk: dict[str, Any], text: _Text, placed: set[int] | None = None, gained: set[int] | None = None,
              unique: set[str] | None = None) -> list[dict[str, Any]]:
    """Where a recorded hunk survives in one file: runs of matching rows and the rows edited around them.

    Each hunk line goes to one place at most: among copies, the one its recorded context anchors wins, then the
    longer, heavier and nearer one. In the recorded file a run needs both recorded contexts, or a strong line
    and either one context or a second line. Another file may hold only lines the recorded file lost, edited or
    gone (`placed` holds the ones it kept): a run there needs two strong lines among the rows the file gained
    (`gained`), three of them or one no other changed file holds (`unique`), and either a full recorded
    context or half of those lost lines.
    """
    same_file = hunk["file"] == text.path
    total = len(hunk["line_digests"])
    # Hunk lines sought: every one in the recorded file, the lost ones elsewhere.
    sought = [line for line in range(total) if line not in (placed or ())]
    if not sought:
        return []
    digests = [hunk["line_digests"][line] for line in sought]
    count = len(digests)
    # A recorded context sits at the hunk's own ends; another file's short contexts are too common to anchor.
    before = hunk["before"] if sought[0] == 0 else None
    after = hunk["after"] if sought[-1] == total - 1 else None
    above, below = (text.above, text.below) if same_file else (text.full_above, text.full_below)
    candidates = []
    for low, high in _windows(digests, text, before, after):
        matcher = SequenceMatcher(None, digests, text.digests[low:high])
        blocks = [(line, low + row, size) for line, row, size in matcher.get_matching_blocks()[:-1]]
        for group in _grouped(_snug(blocks, text, above, before)):
            first, last = group[0], group[-1]
            anchored = (first[0] == 0 and before is not None and above[first[1]] == before,
                        last[0] + last[2] == count and after is not None and below[last[1] + last[2] - 1] == after)
            matched = sum(size for _, _, size in group)
            strong = [row for _, start, size in group for row in range(start, start + size)
                      if text.weights[row] >= MIN_WEIGHT]
            if same_file:
                # An intact hunk still holds both its contexts; otherwise a run needs a strong line, since common
                # lines such as a neighbour's closing brace can sit against one recorded context.
                kept = all(anchored) or bool(strong and (any(anchored) or matched >= min(2, count)))
            else:
                new = [row for row in strong if gained is None or row in gained]
                kept = (len(new) >= 2 and (len(new) >= 3 or any(text.digests[row] in (unique or ()) for row in new))
                        and (any(anchored) or 2 * matched >= count))
            if kept:
                weight = sum(text.weight(row, row + size) for _, row, size in group)
                distance = abs(text.line(first[1]) - hunk["lines"][0]) if same_file else 0
                candidates.append(((sum(anchored), matched, weight, -distance), group, anchored))
    chosen: list[tuple[list[tuple[int, int, int]], tuple[bool, bool]]] = []
    taken: set[int] = set()
    for _, group, anchored in sorted(candidates, key=lambda item: item[0], reverse=True):
        claimed = {line for start, _, size in group for line in range(start, start + size)}
        if not claimed & taken:
            taken |= claimed
            chosen.append((group, anchored))
    chosen.sort(key=lambda item: item[0][0][0])
    clusters = []
    for position, (group, (held_before, held_after)) in enumerate(chosen):
        first, last = group[0], group[-1]
        end = last[0] + last[2]
        rows: dict[int, tuple[str, int]] = {}
        for _, row, size in group:
            rows.update(dict.fromkeys(range(row, row + size), ("matched", size)))
        for previous, block in pairwise(group):
            # Rows between two runs replaced the hunk lines between them.
            if block[0] > previous[0] + previous[2]:
                rows.update(dict.fromkeys(range(previous[1] + previous[2], block[1]), ("edited", 2)))
        if position == 0 and first[0]:
            rows.update(_edge(before, above, first[1], -1, first[0], same_file))
        if position == len(chosen) - 1 and end < count:
            rows.update(_edge(after, below, last[1] + last[2] - 1, 1, count - end, same_file))
        # Edited rows place nothing: the lines they replaced may have moved, as past a wrapper left behind.
        clusters.append({"rows": rows, "matched": {sought[index] for start, _, size in group
                                                   for index in range(start, start + size)},
                         "before": held_before, "after": held_after,
                         "whole": len(group) == 1 and first[2] == count > 1})
    return clusters or (_rewritten(hunk, text) if same_file else [])


def _edge(recorded: str | None, contexts: Sequence[str | None], start: int, step: int, missing: int,
          one_sided: bool) -> dict[int, tuple[str, int]]:
    """Rows beside a run that replaced the hunk's missing first or last lines.

    Walking away from the run, rows before the recorded context reappears are edits held on both
    sides. Without that context, only in the recorded file, as many rows as lines are missing count,
    held on one side.
    """
    rows: list[int] = []
    row = start
    while recorded is None or contexts[row] != recorded:
        row += step
        if len(rows) == missing + SLACK or not 0 <= row < len(contexts):
            return dict.fromkeys(rows[:missing] if one_sided else [], ("edited", 1))
        rows.append(row)
    return dict.fromkeys(rows, ("edited", 2))


def _rewritten(hunk: dict[str, Any], text: _Text) -> list[dict[str, Any]]:
    """A hunk changed throughout but still between both recorded contexts: each row there is an edit.

    A file edge is no context here, since every file has two.
    """
    if EDGE in (hunk["before"], hunk["after"]):
        return []
    limit = len(hunk["line_digests"]) + SLACK
    clusters = []
    for top in text.starts.get(hunk["before"], []):
        bottom = next((row for row in range(top, min(top + limit, len(text.rows)))
                       if text.below[row] == hunk["after"]), None)
        if bottom is not None:
            clusters.append({"rows": dict.fromkeys(range(top, bottom + 1), ("edited", 2)), "matched": set(),
                             "before": True, "after": True, "whole": False})
    return clusters


def _classify(hunk: dict[str, Any], text: _Text, cluster: dict[str, Any], row: int) -> tuple[str, str]:
    """Match kind and confidence of one row of a cluster."""
    kind, strength = cluster["rows"][row]
    if kind == "edited":
        return "edited", "medium" if strength == 2 else "low"
    same_file = hunk["file"] == text.path
    run = 2 if strength > 1 else int(text.weights[row] >= MIN_WEIGHT)
    score = run + sum((cluster["whole"], cluster["before"], cluster["after"], same_file))
    return "exact" if same_file else "moved", "high" if score >= 4 else "medium" if score >= 2 else "low"


def _span(hunk: dict[str, Any], text: _Text, cluster: dict[str, Any]) -> dict[str, Any]:
    """A cluster's lines with its weakest match kind and the best confidence of the rows of that kind."""
    rows = sorted(cluster["rows"])
    labels = [_classify(hunk, text, cluster, row) for row in rows]
    match = min((kind for kind, _ in labels), key=MATCHES.index)
    return {"file": text.path, "lines": [text.line(rows[0]), text.line(rows[-1])], "match": match,
            "confidence": max((confidence for kind, confidence in labels if kind == match), key=CONFIDENCE.index)}


def _locate(repository: _Repository, hunk: dict[str, Any], since: str | None) -> dict[str, Any]:
    """Where a recorded hunk's lines are now: present, edited, moved or missing."""
    text = repository.text(hunk["file"])
    found = [(text, cluster) for cluster in repository.clusters(hunk, text)] if text else []
    found += [(other, cluster) for other in repository.elsewhere(hunk, since)
              for cluster in repository.clusters(hunk, other, since)]
    spans = [_span(hunk, text, cluster) for text, cluster in found]
    kinds = {span["match"] for span in spans}
    status = "missing" if not spans else "edited" if "edited" in kinds else "moved" if "moved" in kinds else "present"
    return {"file": hunk["file"], "recorded_lines": hunk["lines"], "status": status, "current": spans}


def _named(value: str) -> Path:
    """A planning directory given by name. One below a folder closed to this user passes: a warning about its map names
    the cause, and the answer still comes from the other maps or Git."""
    try:
        return _storage.resolve_path(value)
    except PermissionError:
        return _storage.real_path(value)


def _sources(root: Path, planning_dirs: list[str] | None,
             unread: list[OSError]) -> tuple[list[dict[str, Any]], list[str]]:
    """Maps in the named planning directories, else every map the repository holds, with their records. `unread` takes
    why Git could not open a folder that may hold more."""
    if planning_dirs:
        directories = list(dict.fromkeys(_named(value) for value in planning_dirs))
    else:
        listed = _provenance.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
                                 f":(glob)**/implementation/{_provenance.MAP_FILE}", unread=unread)
        directories = sorted({(root / name).parent.parent for name in _provenance._paths(listed)})
    sources, warnings = [], []
    for directory in directories:
        path = _provenance.map_path(directory)
        try:
            document, integrity = _provenance.read_map(path)
        except FileNotFoundError:
            warnings.append(f"No provenance map in {directory}; run provenance-record.")
            continue
        except (OSError, ValueError) as exc:
            warnings.append(f"Cannot read {path}: {exc}")
            continue
        if integrity == "modified":
            warnings.append(f"{path} changed after it was recorded; its digest no longer matches.")
        source = {"planning_dir": directory, "path": path, "document": document, "integrity": integrity,
                  "records": {}, "events": [], "requirements": None}
        try:
            source["records"] = _state.load_implementation_state(directory).get("completed_sections", {})
            progress = _storage.progress_path(directory / "implementation")
            if _storage.has_record(progress):
                events = _state.validate_implementation_progress(_storage.load_json(progress), progress).get("events", [])
                source["events"] = [event for event in events if isinstance(event, dict)]
            # Without a brief or plan to compare, a requirement's status is unknown rather than deleted.
            if _artifacts.requirement_source_spec(directory) or _artifacts.implementation_plan_path(directory):
                source["requirements"] = set(_contract.requirements(directory)[0])
        except (OSError, ValueError) as exc:
            warnings.append(f"Cannot read every record in {directory}: {exc}")
        sources.append(source)
    if not sources and not planning_dirs:
        warnings.append("No provenance maps found in the repository; pass --planning-dir.")
    return sources, warnings


def _event(event: dict[str, Any]) -> dict[str, Any]:
    return {key: event[key] for key in ("timestamp", "command", "result") if event.get(key)}


def _section_answer(repository: _Repository, source: dict[str, Any], name: str) -> dict[str, Any]:
    """The records behind one section: requirements, decisions, checks, receipt, tests and review."""
    document, entry = source["document"], source["document"]["sections"][name]
    record = source["records"].get(name)
    record = record if isinstance(record, dict) else {}
    receipt = record.get("verification_result")
    receipt = receipt if isinstance(receipt, dict) else {}
    events = [event for event in source["events"] if event.get("section") == name]
    rulings = [event["notes"] for event in events if event.get("stage") == "review" and event.get("notes")]
    rulings += [event["notes"] for event in source["events"] if event.get("stage") == "review"
                and str(event.get("notes", "")).startswith(_actions.WHOLE_CHANGE_RULINGS) and event["notes"] not in rulings]
    path = _verification.receipt_path(source["planning_dir"], name)
    try:
        saved = _storage.looked_up(path).is_file()
    except OSError as exc:
        saved = False
        repository.warnings.append(f"Cannot read {path}: {exc}")
    linked = set(entry["requirements"])
    decisions = sorted(set(entry["decisions"]) | {key for key, value in document.get("decisions", {}).items()
                                                  if linked & set(value.get("requirements", []))})
    current = source["requirements"]
    return {
        "section": name, "planning_dir": str(source["planning_dir"]),
        "map": {"path": str(source["path"]), "digest": document.get("digest"), "integrity": source["integrity"]},
        "requirements": [{"id": requirement,
                          "status": "unknown" if current is None else "current" if requirement in current else "deleted",
                          "summary": document.get("requirements", {}).get(requirement, "")}
                         for requirement in entry["requirements"]],
        "decisions": [{"id": key, **document.get("decisions", {}).get(key, {})} for key in decisions],
        "tests": [_locate(repository, hunk, repository.since(document)) for hunk in entry["hunks"] if hunk.get("test")],
        "evidence": {
            "record": "present" if record else "missing",
            "review_status": record.get("review_status"),
            "review_artifacts": record.get("review_artifacts") or [],
            "receipt": {**{key: receipt[key] for key in ("outcome", "source", "command", "completed_at") if key in receipt},
                        **({"path": str(path)} if saved else {})},
            "receipt_matches_map": bool(receipt) and _provenance.evidence_digest(record) == entry.get("evidence"),
            "red": [_event(event) for event in events if event.get("stage") == "red"],
            # The record's own proof that its check failed first, or the waiver standing in for one.
            **{key: record[key] if isinstance(record.get(key), dict) else None for key in ("red_run", "red_waiver")},
            "green": [_event(event) for event in events if event.get("stage") == "green"],
            "rulings": rulings,
        },
    }


def _date(stamp: str, zone: str) -> str | None:
    """A blame author time as the author's calendar date, as git blame shows it; None when it is no date."""
    if not stamp.isdigit():
        return None
    offset = timedelta()
    if re.fullmatch(r"[+-]\d{4}", zone):
        size = timedelta(hours=int(zone[1:3]), minutes=int(zone[3:]))
        # Git stores any four digits; a time zone holds less than a day, so a larger offset reads as UTC.
        if size < timedelta(days=1):
            offset = -size if zone[0] == "-" else size
    try:
        return datetime.fromtimestamp(int(stamp), timezone(offset)).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _blame(root: Path, path: str, line: int) -> dict[str, Any]:
    """Plain git blame for one line: its commit, author, date and summary."""
    try:
        output = _provenance.git(root, *_provenance.BLAME, "-L", f"{line},{line}", "--", path) or ""
    except ValueError as exc:
        if _provenance.git(root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", path, check=False) is None:
            return {"status": "untracked"}
        if _provenance.git(root, "cat-file", "-e", f"HEAD:{path}", check=False) is None:
            return {"status": "uncommitted"}
        return {"status": "unavailable", "error": str(exc)}
    header, *details = output.split("\n")
    commit = header.split(" ", 1)[0]
    if not commit.strip("0"):
        return {"status": "uncommitted"}
    fields = {key: value for key, _, value in (item.partition(" ") for item in details if not item.startswith("\t"))}
    return {"status": "committed", "commit": commit, "author": fields.get("author", ""),
            "date": _date(fields.get("author-time", ""), fields.get("author-tz", "")),
            "summary": fields.get("summary", "")}


def _plain(blame: dict[str, Any]) -> str:
    if blame["status"] == "committed":
        return f"{blame['commit'][:12]} {blame['author']} {blame['date'] or 'unknown date'} \"{blame['summary']}\""
    if blame["status"] == "unavailable":
        return f"unavailable ({blame['error']})"
    return "untracked file" if blame["status"] == "untracked" else "not committed yet"


def explain_line(repository: _Repository, sources: list[dict[str, Any]], path: str, line: int) -> dict[str, Any]:
    query = {"kind": "line", "path": path, "line": line}
    text = repository.text(path)
    if text is None:
        if not os.path.lexists(_storage.looked_up(repository.root / path)):
            raise ValueError(f"{path} does not exist.")
        blame = _blame(repository.root, path, line)
        return {"success": True, "query": query, "provenance": "none", "blame": blame, "answers": [],
                "message": f"no {PRODUCT} provenance (not a text file {PRODUCT} maps); plain git blame: {_plain(blame)}"}
    if not 1 <= line <= len(text.normalized):
        raise ValueError(f"{path} has {_wording.plural(len(text.normalized), 'line')}; line {line} is outside it.")
    blame = _blame(repository.root, path, line)
    row = text.rows.index(line - 1) if text.normalized[line - 1] else None
    answers = [] if row is None else _line_answers(repository, sources, text, row)
    result: dict[str, Any] = {"success": True, "query": query, "provenance": "forge" if answers else "none",
                              "blame": blame, "answers": answers}
    if not answers:
        reason = " (blank line)" if row is None else ""
        result["message"] = f"no {PRODUCT} provenance{reason}; plain git blame: {_plain(blame)}"
    return result


def _line_answers(repository: _Repository, sources: list[dict[str, Any]], text: _Text, row: int) -> list[dict[str, Any]]:
    """Each section whose hunks hold the row, strongest match first.

    A hunk from another file counts only where a requirement query would follow its lost lines: to a file
    changed since its map was recorded that holds two of them, and two strong ones to match.
    """
    best: dict[tuple[str, str], tuple[tuple[int, int, int], dict[str, Any]]] = {}
    for source in sources:
        since = repository.since(source["document"])
        for name, entry in source["document"]["sections"].items():
            for hunk in entry["hunks"]:
                if hunk["file"] != text.path and (
                        sum(digest in text.strong for digest in hunk["line_digests"]) < 2
                        or text.path not in repository.candidates(hunk, since)):
                    continue
                for cluster in repository.clusters(hunk, text, since):
                    if row not in cluster["rows"]:
                        continue
                    match, confidence = _classify(hunk, text, cluster, row)
                    rank = (CONFIDENCE.index(confidence), MATCHES.index(match),
                            _provenance.ATTRIBUTIONS.index(hunk["attribution"]))
                    section = (str(source["path"]), name)
                    if section not in best or rank > best[section][0]:
                        span = _span(hunk, text, cluster)
                        best[section] = rank, {
                            "source": source, "name": name, "match": match, "confidence": confidence,
                            "recorded": {"file": hunk["file"], "lines": hunk["lines"], "attribution": hunk["attribution"],
                                         "commit": hunk.get("commit"),
                                         "commit_status": repository.commit_status(hunk.get("commit"))},
                            "current": {"file": span["file"], "lines": span["lines"]}}
    return [{**_section_answer(repository, found["source"], found["name"]),
             **{field: found[field] for field in ("match", "confidence", "recorded", "current")}}
            for _, found in sorted(best.values(), key=lambda item: item[0], reverse=True)]


def explain_requirement(repository: _Repository, sources: list[dict[str, Any]], requirement: str) -> dict[str, Any]:
    sections = []
    for source in sources:
        for name, entry in source["document"]["sections"].items():
            if requirement in entry["requirements"]:
                answer = _section_answer(repository, source, name)
                answer["lines"] = [_locate(repository, hunk, repository.since(source["document"]))
                                   for hunk in entry["hunks"] if not hunk.get("test")]
                sections.append(answer)
    cited = [item for answer in sections for item in answer["requirements"] if item["id"] == requirement]
    statuses = {item["status"] for item in cited}
    plans = {answer["planning_dir"] for answer in sections}
    status = next((status for status in ("current", "deleted") if status in statuses), "unknown")
    result: dict[str, Any] = {
        "success": True, "query": {"kind": "requirement", "id": requirement},
        "provenance": "forge" if sections else "none",
        "requirement": {"id": requirement, "status": "ambiguous" if len(plans) > 1 else status,
                        "summary": "" if len(plans) > 1 else next((item["summary"] for item in cited if item["summary"]), "")},
        "sections": sections,
    }
    if len(plans) > 1:
        # Each plan numbers its own requirements, so one ID can name different requirements.
        result["warnings"] = [(f"{len(plans)} plans cite {requirement}; each section lists what it means there. "
                               "Pass --planning-dir to choose one.")]
    if not sections:
        result["message"] = f"no {PRODUCT} provenance; no provenance map cites {requirement}."
    return result


def _lines(span: list[int]) -> str:
    return str(span[0]) if span[0] == span[1] else f"{span[0]}-{span[1]}"


def _where(item: dict[str, Any]) -> str:
    spans = ", ".join(f"{'' if span['file'] == item['file'] else span['file'] + ':'}{_lines(span['lines'])} "
                      f"{span['match']} ({span['confidence']})" for span in item["current"])
    return f"{item['file']}:{_lines(item['recorded_lines'])} {item['status']}" + (f" -> {spans}" if spans else "")


def _run_line(label: str, run: dict[str, Any], status: str, time: str) -> str:
    command = run.get("command")
    return (f"    {label}: {status}"
            + (f" `{' '.join(map(str, command)) if isinstance(command, list) else command}`" if command else "")
            + (f" at {run[time]}" if run.get(time) else ""))


def _section_text(answer: dict[str, Any]) -> list[str]:
    evidence = answer["evidence"]
    lines = [f"    {item['id']} ({item['status']}): {item['summary']}" for item in answer["requirements"]]
    lines += [f"    {item['id']}: {item.get('decision', '')}"
              + (f" [{'; '.join(item[key] for key in ('reversibility', 'decided_by') if item.get(key))}]"
                 if item.get("reversibility") or item.get("decided_by") else "") for item in answer["decisions"]]
    for stage in ("red", "green"):
        lines += [f"    {stage}: {' '.join(str(value) for value in event.values())}" for event in evidence[stage]]
    if red_run := evidence["red_run"]:
        lines.append(_run_line("red run", red_run, f"exit {red_run.get('exit_code')}", "finished_at"))
    if waiver := evidence["red_waiver"]:
        lines.append(f"    red waiver: {waiver.get('kind')}" + (f" ({waiver['coverage']})" if waiver.get("coverage") else "")
                     + f": {waiver.get('reason')}")
    if receipt := evidence["receipt"]:
        lines.append(_run_line("receipt", receipt, receipt.get("outcome", "unknown"), "completed_at"))
    lines += [f"    test: {_where(item)}" for item in answer["tests"]]
    lines.append(f"    review: {evidence['review_status'] or 'not recorded'}")
    lines += [f"    ruling: {ruling}" for ruling in evidence["rulings"]]
    lines.append(f"    map: {answer['map']['path']} ({answer['map']['integrity']})")
    return lines


def format_text(result: dict[str, Any]) -> list[str]:
    if not result.get("success"):
        return [f"{PRODUCT} why: {result.get('error')}"]
    query = result["query"]
    if query["kind"] == "line":
        heading = f"{query['path']}:{query['line']}"
        if not result["answers"]:
            lines = [f"{heading}: {result['message']}"]
        else:
            lines = [f"{heading}: {PRODUCT} provenance; plain git blame: {_plain(result['blame'])}"]
            for answer in result["answers"]:
                recorded = answer["recorded"]
                commit = f" {recorded['commit'][:12]} ({recorded['commit_status']})" if recorded.get("commit") else ""
                lines += [f"  {answer['section']}: {answer['match']}, {answer['confidence']} confidence",
                          f"    recorded: {recorded['file']}:{_lines(recorded['lines'])} by {recorded['attribution']}{commit}",
                          *_section_text(answer)]
    else:
        requirement = result["requirement"]
        summary = requirement["summary"] or result.get("message")
        lines = [f"{requirement['id']} ({requirement['status']})" + (f": {summary}" if summary else "")]
        for answer in result["sections"]:
            plan = f" in {answer['planning_dir']}" if requirement["status"] == "ambiguous" else ""
            lines += [f"  {answer['section']}{plan}", *(f"    line: {_where(item)}" for item in answer["lines"]),
                      *_section_text(answer)]
    return lines + [f"Warning: {warning}" for warning in result.get("warnings", [])]


def _emit(result: dict[str, Any], code: int = 0) -> int:
    return _output.print_json(result, code, text=format_text)


def why_command(args: argparse.Namespace) -> int:
    """Answer `why PATH:LINE` or `why REQ-ID` as JSON, or as text with --pretty."""
    try:
        target_dir = _storage.resolve_path(args.target_dir or ".")
        root = _provenance.repo_root(target_dir)
        unread: list[OSError] = []
        sources, warnings = _sources(root, args.planning_dirs, unread)
        repository = _Repository(root, [path for source in sources
                                        if (path := _provenance.relative(str(source["planning_dir"]), root, root))], unread)
        if REQ_ID_RE.fullmatch(args.target):
            result = explain_requirement(repository, sources, args.target)
        elif match := LINE_TARGET.fullmatch(args.target):
            path = _provenance.relative(match["path"], target_dir, root)
            if path is None:
                raise ValueError(f"{match['path']} is outside the repository {root}.")
            result = explain_line(repository, sources, path, int(match["line"]))
        else:
            raise ValueError("Ask about PATH:LINE or a requirement ID such as REQ-12.")
    except (OSError, ValueError) as exc:
        return _emit({"success": False, "error": str(exc)}, 1)
    if result["provenance"] == "none" and sources and not args.planning_dirs:
        warnings.append("Searched only maps in directories Git does not ignore; pass --planning-dir for others.")
    warnings += dict.fromkeys(f"Not searched: {error}" for error in unread)  # Each listing names a folder again.
    if warnings := [*result.get("warnings", []), *warnings, *repository.warnings]:
        result["warnings"] = warnings
    return _emit(result)
