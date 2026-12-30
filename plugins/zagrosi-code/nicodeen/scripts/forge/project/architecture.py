"""The architecture a project brief settles: each decision, the lines that state it and the rules that enforce it.

The project's `project-architecture.md` holds the decisions, and why no rule can enforce one that has none. Project
postflight's `architecture` gate reads the record against the project's requirements and the target's governing rules.
A project set up before the gate passes without the record, with a warning.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, TypeVar
from urllib.parse import unquote

from ..core import evidence_text as _evidence_text
from ..core import markdown_layout as _markdown_layout
from ..core import models as _models
from ..core import quality as _quality
from ..core import storage as _storage
from ..plan import artifacts as _artifacts
from ..plan import decisions as _decisions
from ..plan import gates as _gates
from ..plan import planning_contract as _planning_contract
from . import projects as _projects
from . import rule_sources as _rule_sources

# Named apart from a repository's own architecture notes, as project-manifest.md is.
RECORD = "project-architecture.md"
# Project setup writes this key in each new session, so a session without it started before the gate.
SESSION_KEY = "architecture_gate"
COLUMNS = {"Decision": {"decision"}, "Brief": {"brief"}, "Rules": {"rules", "rule"}, "Unenforced": {"unenforced"}}
# One brief link as a contract's Source line gives it: any path, which the link must name the brief by.
LINK = re.compile(r"(.+)#L([1-9]\d*)(?:-L([1-9]\d*))?")
# A code span, or a Markdown link whose target sits in angle brackets or holds no space: each read whole, before
# the rest of a Brief cell splits on commas and semicolons.
TOKEN = re.compile(r"`([^`]+)`|\[[^\]]*\]\(\s*(?:<([^<>]*)>|([^\s()<>]*))\s*\)")
# How rule_sources words a rule it skips because an earlier source holds its id.
REPEAT = re.compile(r" repeats the id \S+ of (?P<owner>.+); it is skipped\.$")
MIN_REASON = 8
LABEL_CHARS = 60
NEXT_ACTION = (f"Map each settled decision in {RECORD} to a path-scoped rule nicodeen reads, or say why none can "
               "enforce it, then run project postflight again.")
PRE_GATE = f"pre-gate: no {RECORD}"
T = TypeVar("T")


class _Unreadable(Exception):
    """A file the gate needs that cannot be read, named so its finding points there."""

    def __init__(self, path: Path, error: Exception):
        super().__init__(f"{path} cannot be read: {error}")
        self.path = path


def _attempt(path: Path, read: Callable[[], T]) -> T:
    """What `read` returns; _Unreadable naming the file an OSError names, else `path`."""
    try:
        return read()
    except (OSError, ValueError) as error:
        named = getattr(error, "filename", None)
        raise _Unreadable(Path(named) if isinstance(named, str) else path, error) from error


def _session_file(planning_dir: Path) -> Path:
    """The session file project_sessions reads first and so names in its error: the first that exists. Checking
    never raises, so a folder nicodeen cannot search fails in the read itself."""
    files = [planning_dir / name for name in _artifacts.PROJECT_SESSION_FILES]
    return next((path for path in files if os.path.lexists(path)), files[0])


def started_before(planning_dir: Path) -> bool:
    """Whether the project's session predates the gate; a session nicodeen cannot read never does."""
    try:
        sessions = _artifacts.project_sessions(planning_dir)
    except (OSError, ValueError):
        return False
    return not (sessions and sessions[0][1].get(SESSION_KEY) is True)


def _rows(text: str) -> list[dict[str, str]] | None:
    """The rows of every table whose header names Decision, Brief, Rules and Unenforced; None without one. A Brief
    cell keeps its code spans, which cleaning a cell would strip."""
    found: list[dict[str, str]] | None = None
    for header, rows, _ in _decisions.tables(_markdown_layout.markdown_visible_lines(text)[0]):
        indexes = _decisions.columns(_decisions.header_names(header), COLUMNS)
        if min(indexes.values()) >= 0:
            brief = indexes["Brief"]
            found = (found or []) + [{**_decisions.row_cells(row, indexes),
                                      "Brief": row[brief].strip() if brief < len(row) else ""} for row in rows]
    return found


def _links(cell: str) -> list[tuple[str, int, int]] | None:
    """A Brief cell's links as (path, first line, last line), or None unless it holds one and every part is one:
    each code span or Markdown link's target, then each part of the rest that commas or semicolons separate."""
    parts, end = [], 0
    for token in TOKEN.finditer(cell):
        parts += re.split(r"[,;]", cell[end:token.start()])
        parts.append(token[1] if token[1] is not None else unquote(token[2] if token[2] is not None else token[3]))
        end = token.end()
    parts += re.split(r"[,;]", cell[end:])
    links = []
    for part in filter(None, (part.strip() for part in parts)):
        if not (match := LINK.fullmatch(part)):
            return None
        links.append((match[1].strip(), int(match[2]), int(match[3] or match[2])))
    return links or None


def _brief_problem(cell: str, planning_dir: Path, source: Path | None, lines: list[str],
                   meaningful: set[int]) -> str | None:
    """Why a Brief cell does not link the brief lines that state a decision, or None; each link reads as a
    contract's Source link does."""
    links = _links(cell)
    if not links:
        return "needs brief links such as requirements.md#L3-L4, separated by commas"
    if source is None:
        return "links a brief, but the project has no requirements file"
    for path, first, last in links:
        if not _planning_contract.links_brief(planning_dir, path, source):
            return f"links {path}, which is not the project's requirements file {source.name}"
        if not first <= last <= len(lines) or not meaningful.intersection(range(first, last + 1)):
            return f"links {path}#L{first}{f'-L{last}' if last != first else ''}, which names no visible brief line"
    return None


def _own(warning: str) -> bool:
    """Whether a rule source warning names nicodeen's own rule folder or a file in it, or skips a rule, such as a
    lesson's, for an id one of those files holds."""
    repeat = REPEAT.search(warning)
    return any(named == _rule_sources.OWN_RULE_FOLDER or named.startswith(f"{_rule_sources.OWN_RULE_FOLDER}/")
               for named in (warning.split(" ", 1)[0], repeat["owner"] if repeat else ""))


def _rule_problem(identifier: str, rule: dict[str, Any] | None, target_dir: Path) -> tuple[str, str] | None:
    """The finding code and message for a named rule that cannot enforce a decision, or None."""
    if rule is None:
        return "architecture-unknown-rule", f"names {identifier}, which no governing rule in {target_dir} has"
    if rule["level"] is None:
        return "architecture-advisory-rule", f"names {identifier}, an advisory rule without a level"
    if rule["root"] is None:
        return ("architecture-unscoped-rule", f"names {identifier}, which has no path globs, so later units select "
                                              "it only by title words")
    return None


def check(planning_dir: Path, target_dir: Path) -> tuple[list[_models.Finding], dict[str, Any]]:
    """The gate's findings and its summary. Its `warnings` name what later units meet but project cannot fix: a
    project that started before the gate, and rule sources outside nicodeen's own folder it could not read, which
    fail every later unit's rules gate until the user fixes them."""
    path = planning_dir / RECORD
    extras: dict[str, Any] = {"record": str(path), "target_dir": str(target_dir), "warnings": []}
    findings: list[_models.Finding] = []
    if not path.is_file():
        if started_before(planning_dir):
            return [], {**extras, "record": None, "state": PRE_GATE, "warnings": [PRE_GATE]}
        findings.append(_quality.finding(
            "high", "missing-architecture", f"{RECORD} is missing.", path,
            "List each architectural decision the brief settles, with its brief lines and the rules enforcing it."))
        return findings, {**extras, "state": f"blocked: {RECORD} is missing"}
    try:
        rows = _rows(_attempt(path, partial(_storage.read_text, path)))
        # Each read names its own file, as a decoding error names none.
        _attempt(_session_file(planning_dir), partial(_artifacts.project_sessions, planning_dir))
        source = _attempt(planning_dir / "project-manifest.md", partial(_projects.requirement_source, planning_dir))
        brief = _attempt(source, partial(_storage.read_text, source)) if source else ""
    except _Unreadable as error:
        findings.append(_quality.finding("high", "architecture-unreadable", str(error), error.path))
        return findings, {**extras, "state": f"blocked: {error.path.name} cannot be read",
                          "next_action": f"Fix or restore {error.path}, then run project postflight again."}
    if rows is None:
        findings.append(_quality.finding(
            "high", "architecture-table", f"{RECORD} lacks the Decision, Brief, Rules and Unenforced table.", path))
        return findings, {**extras, "state": "blocked: no decision table"}
    if not target_dir.is_dir():
        findings.append(_quality.finding("high", "architecture-bad-target",
                                         f"The target {target_dir} is not a folder.", path,
                                         "Pass the repository the units build as --target-dir."))
        return findings, {**extras, "state": "blocked: no target"}
    lines = _planning_contract.visible_source(brief)[0]
    meaningful = _planning_contract.meaningful_lines(lines)
    rules, _, unread = _rule_sources.scan(target_dir)
    governing = {rule["id"]: rule for rule in rules if rule["id"] is not None}
    for warning in filter(_own, unread):
        findings.append(_quality.finding(
            "high", "architecture-unread-rules", warning, target_dir,
            "Fix the rule file project wrote, renaming an id another source holds; later units' rules gates fail "
            "closed on this warning."))
    extras["warnings"] = list(dict.fromkeys(warning for warning in unread if not _own(warning)))
    enforced: list[str] = []
    unenforced = 0
    for number, row in enumerate(rows, 1):
        decision = " ".join(row["Decision"].split())
        label = decision if len(decision) <= LABEL_CHARS else decision[:LABEL_CHARS].rstrip() + "…"
        if decision.lower() in _evidence_text.BLANK:
            label = f"Row {number}"
            findings.append(_quality.finding("high", "invalid-architecture-row",
                                             f"{RECORD} row {number} names no decision.", path))
        if problem := _brief_problem(row["Brief"], planning_dir, source, lines, meaningful):
            findings.append(_quality.finding("high", "architecture-brief-link", f"{label} {problem}.", path))
        named = [] if row["Rules"].lower() in _evidence_text.BLANK else [
            identifier for token in re.split(r"[\s,;]+", row["Rules"]) if (identifier := _decisions.clean(token))]
        reason = " ".join(row["Unenforced"].split())
        if not named and (reason.lower() in _evidence_text.BLANK or len(reason) < MIN_REASON):
            findings.append(_quality.finding(
                "high", "architecture-unmapped",
                f"{label} has neither a rule nor a reason of at least {MIN_REASON} characters why none can enforce it.",
                path, "Write a path-scoped rule in .nicodeen/rules/ and name its id, or say why no file can show it."))
        for identifier in named:
            if problem := _rule_problem(identifier, governing.get(identifier), target_dir):
                hint = f"Rule sources skipped: {'; '.join(unread)}" if unread else None
                findings.append(_quality.finding("high", problem[0], f"{label} {problem[1]}.", path, hint))
            else:
                enforced.append(identifier)
        unenforced += not named
    state = (f"{len(rows)} decision{'' if len(rows) == 1 else 's'}: {len(rows) - unenforced} enforced by rules, "
             f"{unenforced} unenforced" if rows else "no settled decisions recorded")
    return findings, {**extras, "decisions": len(rows), "rules": sorted(set(enforced)),
                      "state": f"blocked: {state}" if findings else state}


def gate(planning_dir: Path, target_dir: Path) -> tuple[dict[str, Any], list[str]]:
    """The `architecture` gate, and the warnings project postflight lists beside it, as a passing gate shows only its
    state."""
    findings, extras = check(planning_dir, target_dir)
    warnings = extras.pop("warnings")
    payload = _quality.quality_payload("architecture", findings,
                                       {"next_action": NEXT_ACTION, **extras} if findings else extras, strict=True)
    return _gates.direct_gate("architecture", payload["success"], payload), warnings
