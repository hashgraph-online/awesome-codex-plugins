"""Decision logs: triaged choices traced to requirements, with who decided each."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable
from pathlib import Path

from ..core import evidence_text as _evidence_text
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import models as _models
from ..core import policy as _policy
from ..core import quality as _quality

REVERSIBILITY = ("reversible", "costly", "irreversible")
DECIDERS = ("user", "default")
COSTLY = frozenset({"costly", "irreversible"})
DECISION_ID_RE = re.compile(r"DEC-[A-Z0-9][A-Z0-9-]*")
COLUMNS = {
    "ID": {"id", "dec", "dec id", "decision id"},
    "REQ": {"req", "reqs", "req id", "req ids", "requirement", "requirements", "requirement s", "requirement id", "requirement ids"},
    "Decision": {"decision"},
    "Reversibility": {"reversibility"},
    "Decided by": {"decided by"},
    "Rationale": {"rationale", "reason"},
}
LOG_MARKERS = frozenset({"reversibility", "decided by"})
CELL_BORDER_RE = re.compile(r"(?<!\\)\|")
DELIMITER_RE = re.compile(r"\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?")
# Blocks that end a table body besides headings; any other non-blank line is one more row, as GitHub renders it.
BLOCK_START_RE = re.compile(r" {0,3}(?:>|[-+*](?:\s|$)|\d{1,9}[.)](?:\s|$)|<)")


def decision_findings(
    records: Iterable[tuple[Path, str]],
    requirement_ids: Collection[str] | None = None,
) -> list[_models.Finding]:
    """Check every decision log in the records; each ID names one decision across all of them.

    A log is a table whose header names both Reversibility and Decided by, so
    free-form notes, legacy ledgers and other tables stay unchecked. An exact copy
    of a logged row is checked once. Rows must link at least one of
    `requirement_ids` and nothing else; None means the route has no requirement IDs.
    """
    findings: list[_models.Finding] = []
    seen: dict[str, set[tuple[str, ...]]] = {}
    for path, text in records:
        for names, rows, _ in _logs(_markdown_layout.markdown_visible_lines(text)[0]):
            indexes = columns(names)
            missing = [name for name, index in indexes.items() if index < 0]
            if missing:
                findings.append(_quality.finding(
                    "medium", "decision-log-columns",
                    f"{path.name} decision log lacks the columns {', '.join(missing)}.", path,
                    f"Use the decision log from the {_policy.PRODUCT} elicitation reference.",
                ))
            for row in rows:
                cells = row_cells(row, indexes)
                if missing:
                    # A malformed log still surfaces its costly defaults but claims no IDs.
                    findings.extend(item for item in _row_findings(path, cells, {}, requirement_ids) if item.severity == "high")
                else:
                    findings.extend(_row_findings(path, cells, seen, requirement_ids))
    return findings


def logged_rows(records: Iterable[tuple[Path, str]], requirement_ids: Collection[str] | None = None,
                ) -> dict[str, tuple[dict[str, str], list[str]]]:
    """Each DEC-* ID's first logged row by column name, with what the decision-log check reports on any of its rows:
    a log lacking a column, a malformed row, one ID naming two decisions, or, given `requirement_ids`, a row linking
    none of them or another requirement."""
    logged: dict[str, tuple[dict[str, str], list[str]]] = {}
    seen: dict[str, set[tuple[str, ...]]] = {}
    for path, text in records:
        for names, rows, _ in _logs(_markdown_layout.markdown_visible_lines(text)[0]):
            indexes = columns(names)
            missing = [name for name, index in indexes.items() if index < 0]
            for row in rows:
                cells = row_cells(row, indexes)
                if not DECISION_ID_RE.fullmatch(cells["ID"]):
                    continue
                problems = ([f"{path.name} decision log lacks the columns {', '.join(missing)}."] if missing
                            else [finding.message for finding in _row_findings(path, cells, seen, requirement_ids)])
                logged.setdefault(cells["ID"], (cells, []))[1].extend(problems)
    return logged


def logged_only_requirements(text: str) -> set[str]:
    """REQ-* IDs that text names only in decision logs, which cite requirements but never declare them."""
    lines = _markdown_layout.markdown_visible_lines(text)[0]
    logged: set[str] = set()
    for _, _, span in _logs(lines):
        logged.update(_markdown.requirement_ids("\n".join(lines[span])))
        lines[span] = [""] * (span.stop - span.start)
    return logged - set(_markdown.requirement_ids("\n".join(lines)))


def _row_findings(
    path: Path,
    cells: dict[str, str],
    seen: dict[str, set[tuple[str, ...]]],
    requirement_ids: Collection[str] | None,
) -> list[_models.Finding]:
    decision = cells["ID"]
    label = decision or "A decision log row"
    reversibility, decider = cells["Reversibility"].lower(), cells["Decided by"].lower()
    findings = []
    if reversibility in COSTLY and decider == "default":
        findings.append(_quality.finding(
            "high", "costly-default-decision",
            f"{label} is {reversibility} but was decided by default and never put to the user.", path,
            "Ask the user with a recommended answer and its consequence, then log their answer as Decided by: user.",
        ))
    if not DECISION_ID_RE.fullmatch(decision):
        findings.append(_quality.finding("medium", "invalid-decision-row", f"Decision log row needs a DEC-* ID, not {decision!r}.", path))
        return findings
    variants = seen.setdefault(decision, set())
    content = tuple(" ".join(value.split()) for value in cells.values())
    if content in variants:
        return []
    if variants:
        findings.append(_quality.finding("medium", "duplicate-decision", f"{decision} names two different decisions.", path))
    variants.add(content)
    if requirement_ids is not None:
        linked = _markdown.requirement_ids(cells["REQ"])
        unknown = sorted(set(linked) - set(requirement_ids))
        if not linked or unknown:
            message = f"{label} links unknown requirements: {', '.join(unknown)}." if unknown else f"{label} links no REQ-* requirement."
            findings.append(_quality.finding("medium", "decision-traceability-gap", message, path))
    if reversibility not in REVERSIBILITY:
        findings.append(_quality.finding(
            "medium", "invalid-decision-row", f"{label} Reversibility must be {', '.join(REVERSIBILITY)}, not {reversibility!r}.", path))
    if decider not in DECIDERS:
        findings.append(_quality.finding(
            "medium", "invalid-decision-row", f"{label} Decided by must be {' or '.join(DECIDERS)}, not {decider!r}.", path))
    if cells["Decision"].lower() in _evidence_text.BLANK or cells["Rationale"].lower() in _evidence_text.BLANK:
        findings.append(_quality.finding("medium", "invalid-decision-row", f"{label} needs a Decision and a Rationale.", path))
    return findings


def header_names(header: list[str]) -> list[str]:
    """A table header's cells, lowercased, with each run of characters other than letters made one space."""
    return [re.sub(r"[^a-z]+", " ", cell.lower()).strip() for cell in header]


def columns(names: list[str], wanted: dict[str, set[str]] = COLUMNS) -> dict[str, int]:
    """Each wanted column's index in a normalized header, by its aliases, or -1 when the header lacks it."""
    return {name: next((index for index, cell in enumerate(names) if cell in aliases), -1)
            for name, aliases in wanted.items()}


def row_cells(row: list[str], indexes: dict[str, int]) -> dict[str, str]:
    """A row's cleaned cells by column name; a column the header or the row lacks is empty."""
    return {name: clean(row[index]) if 0 <= index < len(row) else "" for name, index in indexes.items()}


def _logs(lines: list[str]) -> list[tuple[list[str], list[list[str]], slice]]:
    """Tables whose header names both Reversibility and Decided by: normalized header, rows and lines spanned."""
    logs: list[tuple[list[str], list[list[str]], slice]] = []
    for header, rows, span in tables(lines):
        names = header_names(header)
        if LOG_MARKERS <= set(names):
            logs.append((names, rows, span))
    return logs


def tables(lines: list[str]) -> list[tuple[list[str], list[list[str]], slice]]:
    """GitHub-style tables in visible lines, with the lines each spans: optional outer pipes, escaped `\\|` in cells.

    Unlike `markdown.markdown_tables`, a row missing an outer pipe or a pipe-less line
    stays in its table, so a log or record cannot hide a row from these checks.
    """
    found: list[tuple[list[str], list[list[str]], slice]] = []
    number = 0
    while number < len(lines) - 1:
        line, delimiter = lines[number], lines[number + 1].strip()
        number += 1
        if "|" not in line or not DELIMITER_RE.fullmatch(delimiter) or len(_cells(line)) != len(_cells(delimiter)):
            continue
        rows = []
        for row in lines[number + 1:]:
            if not row.strip() or _markdown_layout.atx_heading(row) or BLOCK_START_RE.match(row):
                break
            rows.append(_cells(row))
        found.append((_cells(line), rows, slice(number - 1, number + 1 + len(rows))))
        number += 1 + len(rows)
    return found


def _cells(line: str) -> list[str]:
    cells = CELL_BORDER_RE.split(line.strip())
    if len(cells) > 1 and not cells[0].strip():
        cells = cells[1:]
    if len(cells) > 1 and not cells[-1].strip():
        cells = cells[:-1]
    return [cell.strip().replace("\\|", "|") for cell in cells]


def clean(cell: str) -> str:
    """A cell without the marks around all of it. Those of a name at one of its ends stay whole."""
    text = cell.strip().strip("*_ ")
    span = re.fullmatch(r"(`+)(?!`)(.*)(?<!`)\1", text)
    return span[2].strip() if span and span[1] not in re.findall("`+", span[2]) else text


