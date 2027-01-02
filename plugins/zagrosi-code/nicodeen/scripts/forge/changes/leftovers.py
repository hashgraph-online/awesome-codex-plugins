"""Find what a change leaves behind that nobody asked for.

Comments that talk to the chat or say what the code already says, commented-out code, debug output, stand-ins for real work,
hidden errors, deep branches, stray files, functions nothing calls, copied code and new dependencies. Each finding is a lead to
judge, never a verdict, so nothing here blocks. The rules stand in `leftover_comments`, `leftover_code`, `leftover_files` and
`copied_code`; `change_range` gives them the change.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
from operator import attrgetter
from pathlib import Path, PurePosixPath
from typing import Any

from ..core import output as _output
from ..core import wording as _wording
from . import change_snapshot as _change_snapshot
from . import integrity as _integrity
from . import provenance as _provenance
from .change_range import Start, changed_files, empty_tree, start_of
from .changed_file import Changed, Finding
from .copied_code import repeated_code, unused_functions
from .leftover_code import debug_output, deep_branches, extended_classes, stand_ins, swallowed_errors
from .leftover_comments import chatty_comments, commented_out_code
from .leftover_files import new_packages, stray_files
from .whose_files import Others

SHOWN = 80
KINDS = {
    "placeholder": "Stand-ins for real work: finish them, or tell the user",
    "swallowed-error": "Errors hidden without a word: handle them, or say why it is safe",
    "deep-branch": "Nested decisions worth testing",
    "debug": "Debug output",
    "dead-code": "Commented-out code: delete it, Git keeps it",
    "unused": "Functions nothing here calls: delete them, or put them to use",
    "chat-note": "Comments about the change or the chat: say what the code needs, or delete them",
    "restates": "Comments that say what the next line says",
    "repeats": "Code that exists elsewhere: reuse it",
    "stray-file": "Files nobody asked for",
    "dependency": "New dependencies: agents make names up, so look them up with `packages check --changed`, and name each in the summary",
}
WINDOW = 6  # Lines that say something, in a row, before a copy counts; a project read whole has many short ones, so there it takes more.
WHOLE_WINDOW = 10


def judge(files: list[Changed], project: _change_snapshot.Look, *, whole: bool = False) -> list[Finding]:
    """Every lead in the change, most telling kinds first. In a `whole` project nothing is new, so the packages, the notes and the first
    prints that a change adds are left out."""
    gone = {" ".join(text.split()) for file in files for text in file.removed}  # A line that only moved was there before.
    read = [file for file in files if not file.unread]
    stubs = any(_integrity.STUB.search(file.line(number)) for file in read for number in file.added)
    extended = extended_classes(project.texts) if stubs else set()
    found = [*stray_files(files, project), *(() if whole else new_packages(files, project.texts))]
    for file in read:
        leads = [*chatty_comments(file, whole), *commented_out_code(file), *debug_output(file, whole),
                 *stand_ins(file, extended), *swallowed_errors(file)]
        found += [lead for lead in leads if " ".join(file.line(lead.line).split()) not in gone]
    found += deep_branches(files)
    found += unused_functions(read, project.texts)
    found += repeated_code([file for file in read if not file.test], project.texts, WHOLE_WINDOW if whole else WINDOW, Others(project.names))
    order = list(KINDS)
    # One line may add several packages or wrap several distinct decision paths.
    unique = {(item.kind, item.path, item.line, item.text if item.kind in {"dependency", "deep-branch"} else ""): item for item in reversed(found)}
    return sorted(unique.values(), key=lambda item: (order.index(item.kind), item.path, item.line or 0))


def fair(findings: list[Any], most: int, kind: Callable[[Any], str] = attrgetter("kind")) -> list[Any]:
    """The first `most`, taken from each kind in turn, so that a long kind never hides a short one."""
    turn: Counter[str] = Counter()
    ranked = []
    for item in findings:
        turn[kind(item)] += 1
        ranked.append((turn[kind(item)], item))
    kept = {id(item) for _, item in sorted(ranked, key=lambda row: row[0])[:most]}
    return [item for item in findings if id(item) in kept]


def unread(files: list[Changed]) -> list[dict[str, Any]]:
    """The changed files that no rule read, by the reason, with a few names."""
    groups: dict[str, list[str]] = {}
    for file in files:
        if file.unread:
            groups.setdefault(file.unread, []).append(file.path)
    return [{"why": why, "files": len(paths), "such_as": paths[:3]} for why, paths in sorted(groups.items(), key=lambda row: -len(row[1]))]


def scan(root: Path, base: str | None = None, head: str | None = None, *, whole: bool = False) -> dict[str, Any]:
    start = Start(empty_tree(root)) if whole else start_of(root, base, head or "HEAD")
    files, project = changed_files(root, start.commit, head)
    findings = judge(files, project, whole=whole)
    named = {file.path for file in files}
    closed = sorted(name for name in project.unread if name not in named and PurePosixPath(name).suffix.lower() in _integrity.CODE_SUFFIXES)
    gaps = project.gaps + ([f"{_wording.plural(len(closed), 'other code file')} could not be searched for callers and copies, such as {closed[0]} ({project.unread[closed[0]]})."] if closed else [])
    return {"success": True, "base": start.commit, "compared_with": start.ref, "note": start.note, "head": head and _provenance.commit_id(root, head),
            "whole": whole, "last_commit": start.commit == _provenance.commit_id(root, head or "HEAD"), "files": len(files),
            "read": sum(not file.unread for file in files), "unread": unread(files),
            "added": sum(len(file.added) for file in files), "removed": sum(len(file.removed) for file in files),
            "counts": dict(Counter(item.kind for item in findings)), "findings": [item.as_dict() for item in fair(findings, SHOWN)],
            "more": max(0, len(findings) - SHOWN), "gaps": few(gaps)}


def few(gaps: list[str], most: int = 5) -> list[str]:
    """The first of what could not be read, and how many more there are."""
    return gaps[:most] + ([f"{len(gaps) - most} more like these."] if len(gaps) > most else [])


def unread_line(groups: list[dict[str, Any]]) -> list[str]:
    """What no rule read, in one line."""
    if not groups:
        return []
    told = [f"{group['why']} ({group['files']}: {', '.join(group['such_as'] + ['...'][:group['files'] - len(group['such_as'])])})" for group in groups[:6]]
    return [f"Only the names of {_wording.plural(sum(group['files'] for group in groups), 'file')} were read: {'; '.join(told)}"
            + (f"; and {_wording.plural(len(groups) - 6, 'more reason')}" if len(groups) > 6 else "") + "."]


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        return [report["error"]]
    where = f"the last commit, {report['base'][:12]}" if report["last_commit"] else report["base"][:12] + (f" on {report['compared_with']}" if report["compared_with"] else "")
    lines = [f"{_wording.plural(report['files'], 'file')} in the whole project, {report['added']:,} lines" if report["whole"]
             else f"{_wording.plural(report['files'], 'file')} changed since {where}, +{report['added']} -{report['removed']}"]
    lines += [report["note"]] if report["note"] else []
    lines += unread_line(report["unread"])
    for kind, meaning in KINDS.items():
        if found := [item for item in report["findings"] if item["kind"] == kind]:
            count = report["counts"][kind]
            lines += ["", f"{meaning} ({count}{f', the first {len(found)} shown' if count > len(found) else ''})",
                      *(f"  {item['path']}{':' + str(item['line']) if item['line'] else ''}  {item['text']}" for item in found)]
    if report["more"]:
        lines += ["", f"{report['more']} more are not shown. Settle these, then run it again."]
    elif not report["files"]:
        lines.append("Nothing was read, because no file differs. To read commits, name where they start with --base COMMIT; to read the whole project, use --all.")
    elif not report["findings"]:
        lines.append(f"Nothing left behind that these rules can see in the {_wording.plural(report['read'], 'file')} they read." if report["read"]
                     else "These rules read none of the changed files, so this says nothing about them.")
    return lines + [f"Not covered: {gap}" for gap in report["gaps"]]


def run(args: argparse.Namespace) -> int:
    try:
        root = _provenance.repo_root(Path(args.target_dir).resolve())
        report = scan(root, args.base, args.head, whole=args.all)
    except (OSError, ValueError, _integrity.IntegrityError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=_text)
