"""`agent-ready`: how easily an agent finds its way in this project, what held it up, and which fix pays most."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
from typing import Any

from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..review import doc_check as _doc_check
from . import ceilings as _ceilings
from . import issue_titles as _issue_titles
from . import obstacles as _obstacles
from . import own_code as _own_code
from . import split_plan as _split_plan
from .past_changes import Change
from .replay import ONE_READ, REACH, Replay, Score, opened, replay
from .where import SUBJECT

SHOWN = 8  # Rows of one kind.
SMALL = 30  # Changes below which a share says little.
LONG = 1.1  # How many times the advised length of instructions is worth a word.
SKILL = re.compile(r"(?:^|/)skills?/")  # What a skill holds is read when the skill is used.
HIDE = "Put {} into .ignore, which rg reads, and nothing else changes. What a build can write again may leave Git instead."
SPLIT = "agent-ready --split {} lists its groups, and cleanup moves them into files of their own."


def size(count: int) -> str:
    return f"{count / 1_000_000:.1f} MB" if count >= 1_000_000 else f"{count / 1000:.0f} KB"


def _answer(done: Replay) -> str:
    score = done.score
    if not score.of:
        return "No past change here can be replayed, so this says nothing about how code is found."
    return (f"For {score.within} of the last {_wording.plural(score.of, 'change')} that can be replayed, searching for the words of the request brings up the lines to change "
            f"within {size(REACH)} of reading, about 40,000 tokens; for {score.ten} a file to change is among the first ten.")


def _why(done: Replay, change: Change) -> str:
    """Why a search with the words of this change did not get to its lines in time."""
    ranked = done.search.plain(change.words, change.own)
    if change.right.keys() <= done.sources.buried:
        return f"an ignore rule hides {_wording.some([*change.right], 2)} from rg"
    if change.right.keys().isdisjoint(place.path for _, place in ranked):
        return f"none of its words stand in {_wording.some([*change.right], 2)}, but for those it brought"
    _, seen = opened((place for _, place in ranked), change)
    wrong = sorted(seen.keys() - change.right.keys(), key=lambda path: (-seen[path], path))
    before = sum(seen[path] for path in wrong)
    if (path := next((path for path in seen if path in change.right), "")) and seen[path] > before:
        return f"its lines stand {size(change.right[path])} into {path}"
    return f"{_wording.plural(len(wrong), 'file')} with its words came first, {size(before)}: {_wording.some(wrong, 2)}"


def _obstacle(fix: _obstacles.Fix, done: Replay) -> dict[str, Any]:
    held = sum(done.search.by_path[path].size for path in fix.hides)
    row = {"kind": fix.kind, "path": fix.path, "files": len(fix.hides), "bytes": held, "saves": round(100 * fix.saves / done.spent, 1), "helps": fix.helps, "finds": fix.finds}
    if fix.plan:
        return row | {"why": f"takes {held // ONE_READ + 1} reads, and would split into {len(fix.plan.parts)} groups of definitions that use each other", "fix": SPLIT.format(fix.path)}
    why = f"a tool wrote {'them' if len(fix.hides) > 1 else 'it'}, or {'they come' if len(fix.hides) > 1 else 'it comes'} from elsewhere"
    ways = _obstacles.hiding(fix)
    return row | {"why": why + _obstacles.unsigned(fix), "fix": HIDE.format(ways["line"])} | ways


class _Told(_doc_check.Project):
    """The project as its instructions speak of it: their commands, links and imports. Without the text of all code, which takes long to read, the
    names and files they mention are left to `doc-check`."""
    packages: frozenset[str] = frozenset()

    def source(self) -> str:
        return ""


def _instructions(root: Path, names: set[str]) -> dict[str, Any]:
    """What agents are told to read here, and what of it leads nowhere or is too long."""
    pages: dict[Path, tuple[str, str]] = {}
    closed = []
    # One file under two names, such as CLAUDE.md linked to AGENTS.md, is read once.
    for name in sorted((name for name in names if _doc_check.INSTRUCTIONS.search(name) and not SKILL.search(name)), key=lambda name: ((root / name).is_symlink(), name)):
        try:
            path = _storage.existing_path(root / name)
            if path not in pages:
                pages[path] = name, path.read_text(encoding="utf-8-sig", errors="replace")
        except (FileNotFoundError, NotADirectoryError):  # Deleted, and not committed yet.
            continue
        except OSError as exc:
            closed.append(f"{name}: {exc.strerror}")
    project, found, long = _Told(root) if pages else None, [], []
    for page, text in sorted(pages.values()):
        report = _doc_check.check_page(project, page, text)
        lines = _doc_check._instructions(project, page, text, report)["lines"]
        long += [{"path": page, "lines": lines}] if lines > LONG * _doc_check.READ_LINES else []
        found += sorted(report.findings, key=lambda item: item["line"])
    gone = _doc_check.ignored(root, sorted({item["path"] for item in found if item["path"]}))  # Built files, which Git leaves out.
    wrong = [{"path": item["page"], "line": item["line"], "kind": item["kind"], "text": item["text"], "hint": item.get("hint", "")} for item in found if item["path"] not in gone]
    return {"files": sorted(page for page, _ in pages.values()), "closed": closed, "wrong": wrong[:SHOWN], "more_wrong": max(0, len(wrong) - SHOWN),
            "long": long[:SHOWN], "more_long": max(0, len(long) - SHOWN)}


def _gaps(done: Replay, most: int, untried: list[str], others: list[str]) -> list[str]:
    """What was not looked at."""
    shallow = ["the changes that this shallow clone leaves out: git fetch --unshallow"] if done.history.shallow and len(done.changes) < most else []
    splits = [f"how {_wording.plural(len(untried), 'more file')} too big for one read would split, since searches read others more: {_wording.some(untried, 3)}"] if untried else []
    return shallow + splits + _leftovers.few(others + done.sources.not_read) + done.sources.no_code


def measure(root: Path, most: int, issues: bool = False) -> dict[str, Any]:
    kept = _ceilings.load(root)
    done, again = replay(root, most=most, pinned=kept.pinned if kept else ())
    held_up = _obstacles.find(root, done)
    fixes, unread = held_up.fixes[:SHOWN], []
    late = [(change, found) for change, found in zip(done.changes, done.found) if not found.within]
    measured: dict[str, Any] = {
        "changes": len(done.changes), "search": done.score.as_dict(), "where": Score.sum(done.guided()).as_dict(),
        "failed": [{"commit": change.sha, "asked": change.subject, "files": [*change.right], "why": _why(done, change)} for change, _ in late[:SHOWN]],
        "more_failed": max(0, len(late) - SHOWN), "left_out": dict(done.left_out)}
    if fixes:
        measured["with_fixes"] = Score.sum(_obstacles.fixed(done.search, done.changes, fixes)).as_dict()
    if issues:
        try:
            measured["issues"] = _issue_titles.measure(root, done)
        except (OSError, ValueError) as exc:  # Without gh, its sign-in or a repository on GitHub.
            unread.append(f"the issues that these changes closed: {exc}")
    told = _instructions(root, {*done.sources.names, *_doc_check.kept_local(root)})
    return {"success": True, "answer": _answer(done), "measure": measured, "since_kept": _ceilings.since(again, kept), "obstacles": [_obstacle(fix, done) for fix in fixes],
            "more_obstacles": len(held_up.fixes) - len(fixes),
            "big_but_fine": held_up.fine, "big_without_seam": held_up.whole, "instructions": told,
            "not_looked_at": _gaps(done, most, held_up.untried, unread + told.pop("closed"))}


def split(root: Path, name: str) -> dict[str, Any]:
    """How one file would split."""
    try:
        places = [_storage.resolve_path(folder / name) for folder in (root, Path())]  # Or as it is called in the folder where the command runs.
        path = next(filter(Path.is_file, places), None)
        if path is None:
            raise ValueError(f"{name or '.'} is a folder: name one file in it." if any(map(Path.is_dir, places)) else f"There is no file {name} in this project.")
        if not path.is_relative_to(root):
            raise ValueError(f"{name} is not in {root}.")
        text = _own_code.text_of(_own_code.plain(path.read_bytes()))
    except OSError as exc:
        raise ValueError(f"{name} cannot be read: {exc.strerror}.") from exc
    plan = _split_plan.plan(path.name, text)
    report: dict[str, Any] = {"success": True, "path": path.relative_to(root).as_posix(), "bytes": len(text.encode()), "parts": [], "inside": "", "shared": [], "kept": 100, "rest": 0}
    if plan is None:
        return report
    return report | {"inside": plan.inside, "shared": plan.shared, "kept": round(100 * plan.kept), "rest": len(plan.rest.text.encode()), "parts": [
        {"about": part.about, "bytes": len(part.text.encode()), "names": [block.name for block in part.blocks], "lines": part.lines(),
         "too_long": [block.name for block in part.blocks if plan.size(block) > ONE_READ],
         "uses": [other + 1 for other in sorted(part.uses, key=lambda other: (-part.uses[other], other))]} for part in plan.parts]}


def _split_text(report: dict[str, Any]) -> list[str]:
    if not report["parts"]:
        return [f"{report['path']}: no groups of definitions were found along which it would split."]
    inside = f" inside {report['inside']}" if report["inside"] else ""
    lines = [f"{report['path']}, {size(report['bytes'])}: {len(report['parts'])} groups{inside}, and {report['kept']}% of the uses between its definitions stay within one."]
    for number, part in enumerate(report["parts"], 1):
        uses = f", uses mostly {' and '.join(f'group {other}' for other in part['uses'][:2])}" if part["uses"] else ""
        lines += ["", f"Group {number}: {', '.join(part['about'])} ({size(part['bytes'])}{uses})", f"  {_wording.some(part['names'], 12)}",
                  f"  lines {_wording.some([f'{first}-{last}' if last > first else str(first) for first, last in part['lines']], 12)}"]
        lines += [f"  One read does not show all of {_wording.some(part['too_long'], 3)}: that has to be cut up inside."] if part["too_long"] else []
    them = "them" if len(report["shared"]) > 1 else "it"
    lines += ["", f"Most of the file uses {_wording.some(report['shared'], 12)}: keep {them} where all groups can use {them}."] if report["shared"] else []
    return lines + ([f"The remaining {size(report['rest'])}, imports and what else stands outside these definitions, stay where they are."] if report["rest"] >= 1000 else [])


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"] and "error" in report:
        return [report["error"]]
    if "parts" in report:
        return _split_text(report)
    if "ceilings" in report:
        return _ceilings.text(report)
    measured, lines = report["measure"], [report["answer"]]
    if measured["changes"]:
        lines.append(f"With nicodeen's where command it is {measured['where']['within']}" + (f"; with the fixes below plain search gets to {measured['with_fixes']['within']}." if "with_fixes" in measured else "."))
    if 0 < measured["changes"] < SMALL:
        lines.append("So few changes say little; read the reasons rather than the share.")
    if issues := measured.get("issues"):
        lines.append(issues["answer"])
    if since := report["since_kept"]:
        lines.append(f"Of the {since['changes']} changes kept before, {since['now']} are found now; it was {since['then']}.")
    if report["obstacles"]:
        lines += ["", "What held the searches up, by the reading a fix saves"]
    elif measured["changes"]:
        lines += ["", "No fix here would have saved these searches much reading."]
    for item in report["obstacles"]:
        what = f"{_wording.plural(item['files'], 'file')}, " if item["files"] > 1 else ""
        lines.append(f"  {item['saves']}%  {item['path']} ({what}{size(item['bytes'])}): {item['why']}. Helps {_wording.plural(item['helps'], 'change')}, finds {item['finds']} more.")
        lines += [f"    To leave one of those in searches, write these lines instead: {item['but']}"] if "but" in item else []
    lines += [f"  and {report['more_obstacles']} more that would save less: run this again once these are made"] if report["more_obstacles"] else []
    lines += [f"  {HIDE.format(', '.join(hidden))}"] if (hidden := [item["line"] for item in report["obstacles"] if "line" in item]) else []
    lines += [f"  {SPLIT.format('FILE')}"] if any(item["kind"] == "big" for item in report["obstacles"]) else []
    for held, why in (("big_but_fine", "splitting them would hardly have helped"), ("big_without_seam", "no groups of definitions were found along which to split them")):
        lines += [f"  Too big for one read as well, but {why}: {_wording.some(report[held], SHOWN)}"] if report[held] else []
    if measured["failed"]:
        lines += ["", f"Found late or not at all ({len(measured['failed']) + measured['more_failed']}, the newest {len(measured['failed'])})" if measured["more_failed"] else "Found late or not at all",
                  *(f"  {item['commit'][:9]} {_wording.brief(item['asked'], SUBJECT)}: {item['why']}" for item in measured["failed"])]
    lines += ["", *_notes(report)]
    if measured["left_out"]:
        lines.append("Changes left out, by reason: " + "; ".join(f"{why} ({count})" for why, count in sorted(measured["left_out"].items(), key=lambda item: -item[1])) + ".")
    return lines + [f"Not looked at: {gap}" for gap in report["not_looked_at"]]


def _notes(report: dict[str, Any]) -> list[str]:
    told, lines = report["instructions"], []
    if not told["files"]:
        lines.append("No instructions for agents: agents-md writes the commands and traps an agent can't work out by itself.")
    if told["wrong"]:
        lines += ["Instructions that lead nowhere (agents-md repairs them)", *(f"  {item['path']}:{item['line']}: [{item['kind']}] {item['text']}{' (' + item['hint'] + ')' if item['hint'] else ''}" for item in told["wrong"])]
        lines += [f" {_more(told['more_wrong'])}"] if told["more_wrong"] else []
    if told["long"]:
        lines.append(f"Instructions longer than the {_doc_check.READ_LINES} lines that agents follow well: " + ", ".join(f"{item['path']} ({item['lines']})" for item in told["long"])
                     + _more(told["more_long"]))
    return lines


def _more(count: int) -> str:
    return f" and {count} more" if count else ""


def run(args: argparse.Namespace) -> int:
    try:
        root = _provenance.repo_root(_storage.resolve_path(args.target_dir))
        if args.split is not None:
            report = split(root, args.split)
        elif args.keep or args.check:
            report = (_ceilings.keep if args.keep else _ceilings.check)(root, args.changes)
        else:
            report = measure(root, args.changes, args.issues)
    except (OSError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=_text)
