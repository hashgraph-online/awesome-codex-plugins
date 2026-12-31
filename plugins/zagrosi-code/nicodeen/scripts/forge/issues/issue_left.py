"""Find what a build left open, as material for new issues: blocked work, deferred findings, known limits, open questions, unfinished lines."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from pathlib import Path
import re
from typing import Any

from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..core import evidence_text as _evidence_text
from ..core import storage as _storage
from ..core import wording as _wording
from ..implement import debugging as _debugging
from ..implement import state as _state
from ..plan import sections as _sections
from ..project import brief as _brief
from . import issue_command as _issue_command

MOST = 100  # Rows shown.
OPEN = (r"(?:out[- ]of[- ]scope|not in scope|non-?goals?|exclusions?|(?:known|remaining|open|unresolved|unanswered|parked) (?:limits?|limitations?|gaps?|questions?|issues?|problems?|"
        r"findings?|risks?|points?)|follow-?ups?|deferred|parked|future work|left (?:open|out)|not (?:built|done|covered|included|fixed))")
HEAD = re.compile(rf"(?:.*\b)?{OPEN}\b.*|(?:limits|limitations|questions|gaps|later)", re.IGNORECASE)
LABEL = re.compile(rf"(?P<kind>{OPEN})\s*:\s*(?P<text>\S.*)", re.IGNORECASE)
STATUS = re.compile(r"\|\s*open\s*(?:\||$)|\bstatus\W{1,4}open\b", re.IGNORECASE)  # A user test's or a review's finding.
MARKS = re.compile(r"[*_`]")


def run(args: argparse.Namespace) -> int:
    return _issue_command.answer(lambda: left(_storage.resolve_path(args.target_dir), _storage.resolve_path(args.planning_dir), args.repo), _text)


def left(root: Path, folder: Path, repository: str | None) -> dict[str, Any]:
    if not folder.is_dir():
        raise ValueError(f"There is no folder {folder}.")
    asked, undone, more, gap = root, [], 0, None
    try:
        root = _provenance.repo_root(root)
    except ValueError:  # Outside Git there is no change to look through.
        gap = "Unfinished lines were not looked for: this is no Git repository."
    else:
        try:
            scan = _leftovers.scan(root)
            undone = [item for item in scan["findings"] if item["kind"] == "placeholder"]
            more = scan["counts"].get("placeholder", 0) - len(undone)
        except ValueError as exc:
            gap = f"Unfinished lines were not looked for: {exc}"
    rows = [*(row for plan in [folder, *sorted(path.parent for path in folder.glob("*/implementation"))] for row in _records(plan)), *_said(folder),
            *(("Unfinished line", root / item["path"], item["line"], item["text"]) for item in undone)]
    found = list({text: {"kind": kind, "where": _place(root, path) + (f":{at}" if isinstance(at, int) else f" ({at})" if at else ""), "text": text}
                  for kind, path, at, text in reversed(rows)}.values())[::-1]
    return {"success": True, "left": found[:MOST], "more": more + max(0, len(found) - MOST), "gap": gap, "next_action": "write those worth an issue as drafts, and show them to the user",
            "next_command": _issue_command.following(asked, repository, "send", "--from", "DRAFTS.json")}


def _place(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)


Row = tuple[str, Path, int | str | None, str]  # What it is, its file, the line or section in it, and what it says.


def _records(plan: Path) -> Iterator[Row]:
    """What a plan's own records leave open: sections that could not be built, a bug without a cause, and what a review put off."""
    sections = _sections.check_section_progress(plan).get("sections", [])
    for section, outcome in _state.unproven_sections(plan, sections).items():
        yield f"{outcome['outcome'].capitalize()} section", plan / "sections" / f"{section}.md", None, outcome["reason"] or "no reason recorded"
    if (case := _debugging.view(plan)) and case["state"] != "resolved":
        yield "Unsolved bug", _debugging.record_path(plan), None, case["symptom"]["text"]
    progress = _storage.progress_path(plan / "implementation")
    events = _state.validate_implementation_progress(_storage.load_json(progress), progress).get("events", []) if progress.exists() else []
    records = _state.load_implementation_state(plan)["completed_sections"].items()
    for path, section, notes in [*((progress, event.get("section"), event.get("notes")) for event in events),
                                 *((_state.implementation_state_path(plan), section, record.get("notes")) for section, record in records)]:
        if isinstance(notes, str) and (put_off := re.search(rf"\b{OPEN}\b.*", notes, re.IGNORECASE | re.DOTALL)):
            yield "Review", path, section, _wording.brief(put_off[0], 1200)


def _said(folder: Path) -> Iterator[Row]:
    """What the plan's own pages say is left out, and findings they list as open."""
    for path in sorted(folder.rglob("*.md")):
        for passage in _brief.passages(_storage.read_text(path)):
            text = MARKS.sub("", passage.text).strip()
            head = next((head for part in passage.under.split(" › ") if HEAD.fullmatch(head := MARKS.sub("", part).strip(" :"))), None)
            label = LABEL.fullmatch(text)
            kind, said = (label["kind"], label["text"]) if label else (head, text)
            if kind is None and STATUS.search(text):
                kind = "Open finding"
            said = " · ".join(filter(None, (cell.strip() for cell in said.split("|"))))
            if kind and _evidence_text.substantive(said.rstrip(".")):
                yield kind, path, passage.first, _wording.brief(said, 1200)


def _text(report: dict[str, Any]) -> Iterator[str]:
    if report["gap"]:
        yield report["gap"]
    if not report["left"]:
        yield "This build left nothing open that its records or unfinished lines show."
        return
    kinds: dict[str, list[dict[str, Any]]] = {}
    for row in report["left"]:
        kinds.setdefault(row["kind"], []).append(row)
    for kind, rows in kinds.items():
        yield f"{kind} ({len(rows)})"
        yield from (f"  {row['where']}  {row['text']}" for row in rows)
    if report["more"]:
        yield f"{report['more']} more are not shown."
    yield f"Next, {report['next_action']}: {report['next_command']}"
