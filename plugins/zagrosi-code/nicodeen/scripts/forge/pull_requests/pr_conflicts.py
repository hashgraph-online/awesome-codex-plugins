"""Hold a merge, a rebase or a cherry-pick against both sides: what each wanted where they clash, and what the result lost.

Git says which lines clash. A resolution that drops a line, brings back what one side had removed, or keeps one closing brace
for two functions looks to it like any other. Which lines belong is for a person to say: nothing here changes a file or a branch.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Collection, Iterable, Iterator
from dataclasses import replace
import functools
from itertools import chain, islice, repeat
import os
from pathlib import Path, PurePosixPath
import re
import shlex
from typing import Any

from ..changes import changed_file as _changed_file
from ..changes import diffs as _diffs
from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..changes import whose_files as _whose_files
from ..core import output as _output
from ..core import redaction as _redaction
from ..core import wording as _wording
from . import merge_case as _merge_case
from . import merge_leads as _merge_leads
from . import merge_loss as _loss
from . import merge_trial as _merge_trial
from .merge_case import Case, Git
from .merge_leads import WIDTH
from .merge_trial import Stop, Trial

SHOWN = 20
LINES = 12  # Lines shown of one block, and fewer when there are many.
Place = tuple[list[str], int | None, list[list[str]], str]  # A file by all its names, a line in it, both versions with the one before between them, and a remark.
MARKER = re.compile(r"(<{7,}|>{7,}|\|{7,})(?: |$)|(={7,})$")  # One longer in a file that both sides renamed, and as long as an attribute says.
PAIRS = ("()", "[]", "{}")
DID = {"A": "added", "D": "deleted"}
BRACKETS = _integrity.CODE_SUFFIXES | _changed_file.STYLES | {".json", ".jsonc", ".json5", ".tf", ".hcl", ".proto", ".graphql", ".prisma", ".sol", ".zig"}
DIFF = ("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--full-index", "--unified=0", "--inter-hunk-context=0", "--find-renames",
        "--no-rename-empty", "--src-prefix=a/", "--dst-prefix=b/", "--submodule=short", "--ignore-submodules=none")


def _changes(git: Git, *between: str) -> _loss.Changes:
    """What changed from one commit to another, to the index, or to the files on disk that Git knows."""
    ran = _integrity._checked(git.run(*DIFF, *between, fetch=True), "compare the sides")
    changes = _integrity.parse_diff(ran.stdout.decode("utf-8", "replace"))
    for change in changes:
        change.path, change.old_path = _diffs.raw_name(change.path), change.old_path and _diffs.raw_name(change.old_path)
        if change.gitlink:  # Its one line only names a commit.
            change.hunks = []
    return {change.old_path or change.path: change for change in changes}


def _links(changes: list[_loss.Changes]) -> list[str]:
    """The nested repositories that either side moved to another commit."""
    return [change.path for side in changes for change in side.values() if change.gitlink]


def _on_disk(git: Git, case: Case, changes: list[_loss.Changes]) -> _loss.Changes:
    """The files on disk; and a nested repository as the index has it, because a merge doesn't check it out."""
    links = _links(changes)
    return _changes(git, "--ignore-submodules=all", case.start, "--") | (_changes(git, "--cached", case.start, "--", *links) if links else {})


def _made(case: Case, start: str) -> list[str]:
    """What Git compares to hold the result against a commit or a tree: a commit too, or the index."""
    return [start, case.result] if case.result else ["--cached", start]


# Where the sides clash.

def _mark(text: str) -> str:
    """The conflict marker that a line is, or ""."""
    return "".join(found.groups("")) if (found := MARKER.match(text)) else ""


def _blocks(lines: list[str]) -> Iterator[tuple[int, int, list[str], list[str], list[str]]]:
    """The places between conflict markers: the first and the last line of each, our version, what stood there before, and theirs."""
    part, parts, start, size = "", {}, 0, 0
    for number, text in enumerate(lines, 1):
        marker = _mark(text)
        mark = marker[:1] if not part or len(marker) == size else ""  # Markers of another length belong to one of the versions.
        if mark == "<" and not part:
            part, parts, start, size = mark, {"<": [], "|": [], "=": []}, number, len(marker)
        elif mark == ">" and part == "=":
            part = ""
            yield start, number, parts["<"], parts["|"], parts["="]
        elif part and (mark, part) in (("|", "<"), ("=", "<"), ("=", "|")):
            part = mark
        elif part:
            parts[part].append(text)


def _at(lines: list[str], block: list[str], start: int = 0) -> int | None:
    """Where a block stands in lines, from an index on."""
    return next((index for index in range(start, len(lines) - len(block) + 1) if lines[index:index + len(block)] == block), None)


def _planned(git: Git, case: Case, trial: Trial, stop: Stop) -> Iterator[Place]:
    """Each place of a file where the sides clash, by its line in our version, or Git's words where no marker shows one."""
    path, seen = stop.names[0], 0
    ours, tried = git.lines(path, case.sides[0][1]), trial.read([path]).get(path, [])
    blocks = [*_blocks(tried)]
    for start, _, *parts in blocks:
        before = tried[max(0, start - 4):start - 1]
        found = _at(ours, parts[0] or before, seen)
        if found is not None:
            seen = found + len(parts[0] or before)
        yield [path], None if found is None else (found if parts[0] else seen) + 1, parts, ""
    if stop.text and not blocks:
        yield [path], None, [[], [], []], stop.said


def _standing(trial: Trial, path: str, lines: list[str]) -> Iterator[Place]:
    """Each place of a file that still has its markers, with the lines that Git moved out of them because both versions end in them."""
    tried, last = [parts for _, _, *parts in _blocks(trial.read([path]).get(path, []))], None
    for start, _, *parts in _blocks(lines):
        around = next((block for block in tried if _at(block[0], parts[0]) is not None and _at(block[2], parts[2]) is not None), parts)
        if around is not last:
            yield [path], start, around, ""
        last = around


def _whole(stop: Stop, changes: list[_loss.Changes]) -> Place:
    """A clash that isn't about lines, such as a file that one side deleted and the other changed; and what each did where Git can't follow a folder."""
    ours, theirs = ([] if stop.stays is None else _did(side, stop) for side in changes)
    return [*stop.names], None, [ours, [], theirs], stop.said


def _did(side: _loss.Changes, stop: Stop) -> list[str]:
    """What a side did to these files, or in a folder that went two ways, and what it moved beside them; else all that it did there."""
    def within(folders: set[str]) -> dict[str, _integrity.FileChange]:
        return {start: change for start, change in side.items()
                if any(f"{name}/".startswith(f"{folder}/") for name in (start, change.path) for folder in folders)}

    beside = within({str(PurePosixPath(name).parent) for name in stop.names} - {"."})
    shown = within({*stop.names}) | {start: change for start, change in beside.items() if start != change.path}
    return [f"{start} is now {change.path}" if start != change.path else f"{DID.get(change.status, 'changed')} {start}" for start, change in (shown or beside).items()]


def _commits(git: Git, case: Case, side: int, paths: list[str], lines: list[str]) -> list[str]:
    """The commits of one side that wrote or removed the most telling of these lines, or the last that touched the file."""
    telling = max((line.strip() for line in lines), key=len, default="")[:WIDTH]
    asked = ("log", "--no-show-signature", "--format=%h %s")
    within = (f"{case.start}..{case.sides[side][1]}", "--", *paths)
    found = git.ask(*asked, "-n", "2", f"-S{telling}", *within) if len(telling) > 3 else ""
    return [_redaction.redact(line)[:WIDTH] for line in (found or git.ask(*asked, "-n", "1", *within)).splitlines()]


def _clash(git: Git, case: Case, changes: list[_loss.Changes], most: int, place: Place) -> dict[str, Any]:
    names, line, (ours, before, theirs), said = place
    known = sorted({*names, *(name for side in changes for name, change in side.items() if change.path in names)})
    folders = sorted({str(PurePosixPath(name).parent) for name in known if said} - {"."})  # All that a side touched which only moved the folder.
    return {"path": names[0], "line": line, "text": said, "before": _shown(before, most), "sides": [
        {"name": name, "lines": _shown(block, most),
         "commits": _commits(git, case, index, known, [] if said else block) or (_commits(git, case, index, folders, []) if folders else [])}
        for index, ((name, _), block) in enumerate(zip(case.sides, (ours, theirs)))]}


# The report.

def _shown(lines: list[str], most: int = LINES) -> list[str]:
    """The first lines of a block, without secrets; a key goes over many lines, so the lines are read as one text."""
    read = _redaction.redact("\n".join(line[:4 * WIDTH] for line in lines[:4 * LINES]), part=True).split("\n") if lines else []
    more = len(lines) - most
    return [*(line if len(line) <= WIDTH else line[:WIDTH] + " …" for line in read[:most]), *([f"… {_wording.plural(more, 'more line')}"] if more > 0 else [])]


def _marks(change: _integrity.FileChange) -> list[tuple[int, str]]:
    """The lines of a change that are conflict markers. A long row of `=` is one beside another of its length, else it underlines a title."""
    found = [(number, text, mark) for hunk in change.hunks for number, text in hunk.added if (mark := _mark(text))]
    sizes = {7, 8, *(len(mark) for _, _, mark in found if mark[0] != "=")}
    return [(number, text) for number, text, mark in found if len(mark) in sizes]


def _marked(changes: list[_loss.Changes], result: _loss.Changes) -> dict[str, list[int]]:
    """The files that hold conflict markers which neither side wrote, and the lines of these."""
    found: dict[str, list[int]] = {}
    for name, change in result.items():
        written = Counter(text for side in changes if name in side for _, text in _marks(side[name]))
        for number, text in _marks(change):
            if written[text]:
                written[text] -= 1
            else:
                found.setdefault(change.path, []).append(number)
    return found


def _parent(lines: list[str], number: int) -> str:
    """The line that a line stands under: the nearest above it with less indentation."""
    def indent(text: str) -> int:
        return len(text) - len(text.lstrip())

    own = indent(lines[number - 1])
    return next((text.strip() for text in reversed(lines[:number - 1]) if text.strip() and indent(text) < own), "")


def _said(git: Git, case: Case, file: _loss.File, commit: str | None, by_hand: bool) -> Iterator[dict[str, Any]]:
    """What the count of lines doesn't tell about a file: as a whole, and where something stands twice or a bracket is missing."""
    def finding(kind: str, text: str, *lines: _loss.Line) -> dict[str, Any]:
        return {"path": file.path, "kind": kind, "line": lines[0].number if lines else None, "text": text,
                "quoted": _shown([line.text.strip() for line in lines])}

    for text in _loss.whole(file, [name for name, _ in case.sides]) if by_hand else ():  # Git goes by names of its own.
        yield finding("file", text)
    if not file.stays:
        return
    suffix, repeated = PurePosixPath(file.path).suffix.lower(), list(_loss.twice(file))
    now = git.lines(file.path, commit) if repeated or suffix in _loss.READERS else []
    versions = functools.lru_cache(lambda: [lines for (_, side), names in zip(case.sides, file.names) for lines in git.read(side, names).values()])
    for lines in repeated if any(now) else ():
        under = Counter(_parent(now, line.number) for line in lines).most_common(1)[0][0]
        lines = [line for line in lines if _parent(now, line.number) == under]
        if len(lines) > 1 and all(sum(line.strip() == lines[0].text.strip() for line in version) < 2 for version in versions()):
            yield finding("twice", f"stands {len(lines)} times, though both sides meant one: lines {', '.join(str(line.number) for line in lines)}", *lines[:1])
    for pair in _loss.rivals(file):
        yield finding("both", f"has both versions of a line that each side changed: lines {pair[0].number} and {pair[1].number}", *pair)
    why = _loss.unreadable(suffix, now)
    if why and not any(_loss.unreadable(suffix, version) for version in versions()):
        yield finding("broken", f"can't be read any more, though both sides' versions can: {_redaction.redact(why)[:WIDTH]}")
    elif not why and suffix in BRACKETS:
        for pair in PAIRS:
            if more := file.balance(pair):
                words = ("missing", "too many")[::1 if more > 0 else -1]
                yield finding("broken", ", or ".join(f"{abs(more)} {bracket} {word}" for bracket, word in zip(reversed(pair), words)))


def _place(git: Git, case: Case, most: int, file: _loss.File, place: dict[str, Any]) -> dict[str, Any]:
    """A place where lines are missing, back or new, with the commits behind them."""
    return {"path": file.path, "kind": place["kind"], "line": place["line"], "sides": [
                {"name": case.sides[block.side][0], "wrote": len(block.wrote), "lost": len(block.gone), "gone": _shown(block.gone, most),
                 "back": _shown(block.back, most), "commits": _commits(git, case, block.side, file.names[block.side], block.gone or block.back)}
                for block in place["blocks"]],
            "dropped": _shown(place["dropped"], most), "written": _shown(place["written"], most)}


KINDS = ("lost", "left", "file", "twice", "both", "broken", "written", "joined")


def _by_hand(git: Git, case: Case, trial: Trial, changes: list[_loss.Changes]) -> set[str] | None:
    """The files that the result has otherwise than Git merges them by itself, if this Git can tell."""
    if not trial.tree:
        return None
    asked, links = ("diff", "--name-only", "--no-renames", "--ignore-submodules=none", "-z"), _links(changes) if case.result is None else []
    return {*git.names(*asked, *(["--ignore-submodules=all", trial.tree] if case.result is None else _made(case, trial.tree)), "--"),
            *(git.names(*asked, "--cached", trial.tree, "--", *links) if links else [])}


def _waiting(git: Git, case: Case, trial: Trial, unmerged: Iterable[str], own: Collection[str], links: Collection[str]) -> set[str]:
    """The unmerged files that still are as Git left them, whatever both sides are called beside the markers there. Nobody has settled yet what stays."""
    if not trial.tree:  # Then it shows only in a file that one side alone has: Git puts no markers into that.
        there, *versions = (git.read(commit, unmerged) for commit in (None, *(commit for _, commit in case.sides)))
        return {name for name in unmerged if [version[name] for version in versions if name in version] == [there.get(name)]}
    left = {name: held for name in unmerged if (held := trial.unmerged.get(name))}
    known = {name for name, held in left.items() if name in links or held == name not in own}
    more = {name: held for name, held in left.items() if name not in known}
    there, made, sides = git.read(None, more), git.read(trial.tree, more.values()), (case.start, *(commit for _, commit in case.sides))
    there |= {name: [os.readlink(git.root / name).replace(os.sep, "/")] for name in more if (git.root / name).is_symlink()}  # Git keeps a link as this one line.

    def same(lines: list[str] | None, others: list[str] | None) -> bool:
        return lines is not None and others is not None and len(lines) == len(others) and all(
            line == other or other.partition(" ")[2].startswith(sides) and line.partition(" ")[0] == other.partition(" ")[0] for line, other in zip(lines, others))

    # A checkout that keeps no modes, as on Windows, seems to differ where a side made a file executable, and a picture has no lines that tell.
    bare = [name for name in more if name not in there and "\n" not in name and (git.root / name).is_file()]
    now = git.each(bare, "hash-object", "--stdin-paths")
    was = git.each([f"{trial.tree}:{more[name]}" for name in bare], "cat-file", "--batch-check=%(objectname)")
    return known | {name for name, *held in zip(bare, now, was) if held[0] == held[1]} | {name for name, held in more.items() if same(there.get(name), made.get(held))}


def _others(git: Git, case: Case, changes: list[_loss.Changes]) -> _whose_files.Others:
    """The files that are not this project's own, by all that either side has or had."""
    def names() -> Iterator[str]:
        # Others consumes this only when an ambiguous folder needs its neighbours.
        yield from git.names("ls-tree", "-r", "-z", "--name-only", case.start)
        for side in changes:
            for start, change in side.items():
                yield start
                yield change.path

    return _whose_files.Others(names())


def _judged(git: Git, case: Case, trial: Trial, changes: list[_loss.Changes], result: _loss.Changes, later: _loss.Changes | None,
            others: _whose_files.Others, unmerged: Collection[str] = ()) -> tuple[dict[str, Any], set[str]]:
    """What the result lost, except what work after the merge has put right; and the files that wait for somebody, of which it says nothing."""
    own = _by_hand(git, case, trial, changes)
    waiting = _waiting(git, case, trial, unmerged, own or (), _links(changes))
    own = None if own is None else own | trial.unmerged.keys()
    wrote, files, clean, strays = _loss.held(changes, result, own, others)
    if later is not None:
        strays = [name for name in strays if name in later]
        _, *lists, _ = _loss.held(changes, later, own, others)
        now = {file.name: file for file in chain(*lists)}
        for file in files + clean:
            if file.name in now:
                file.settle(now[file.name])
    open_files = {*waiting, *_marked(changes, later if later is not None else result)}
    files, clean = ([file for file in listed if open_files.isdisjoint((file.path, *chain(*file.names)))] for listed in (files, clean))
    found: list[tuple[str, Any]] = [(place["kind"], (file, place)) for file, place in _loss.judge(files)]
    stand = {change.path for change in (result if later is None else later).values() if change.status != "D"}
    seen: set[str] = set()  # Whoever changed since what Git calls settled knows of it.
    if any(stop.passed for stop in trial.stops):
        seen = (own if later is None else _by_hand(git, replace(case, result=None), trial, changes)) or seen
    for stop in trial.stops:
        if left := [name for name in stop.stays or () if name in stand and name not in open_files and not (stop.passed and name in seen)]:
            found.append(("left", {"path": stop.names[0], "kind": "left", "line": None, "quoted": _shown(left),
                                   "text": f"{stop.said} Still as Git left it" if stop.passed else f"{stop.text.removesuffix('.')}. Still at the old place"}))
    for file, by_hand in chain(zip(files, repeat(True)), zip(clean, repeat(False))):
        said = list(_said(git, case, file, case.result, by_hand))
        if file.later and said:
            before = {(finding["kind"], *finding["quoted"]) for finding in said}
            said = [finding for finding in _said(git, case, file.later, None, by_hand) if (finding["kind"], *finding["quoted"]) in before]
        found += [(finding["kind"], finding) for finding in said]
    found.sort(key=lambda each: KINDS.index(each[0]))
    most = max(3, min(LINES, 5 * LINES // max(1, sum(kind != "joined" for kind, _ in found))))
    lost = sum(len(block.gone) for kind, each in found if kind == "lost" for block in each[1]["blocks"])
    return {"wrote": wrote, "kept": wrote - lost, "strays": [name for name in strays if name not in unmerged],
            "findings": [each if isinstance(each, dict) else _place(git, case, most, *each) for _, each in found[:SHOWN]],
            "more_findings": max(0, len(found) - SHOWN)}, waiting


def _ahead(git: Git, case: Case, trial: Trial, changes: list[_loss.Changes], others: _whose_files.Others) -> tuple[dict[str, Any], Iterator[Place]]:
    """What the merge will bring, and where it will clash."""
    def places(stop: Stop) -> Iterator[Place]:
        if stop.lines and not _loss.generated(stop.names[0], others):
            yield from _planned(git, case, trial, stop)
        elif stop.text:
            yield _whole(stop, changes)

    return {"state": "planned", "clashing": trial.over()}, chain.from_iterable(map(places, dict.fromkeys([*filter(None, [trial.fails]), *trial.stops])))


def _behind(git: Git, case: Case, trial: Trial, changes: list[_loss.Changes], merged: _loss.Changes, later: _loss.Changes | None,
            others: _whose_files.Others, edited: list[str], unmerged: list[str]) -> tuple[dict[str, Any], Iterator[Place]]:
    """What the merge has lost, what of it is not added yet, and where it still holds conflict markers. `edited` are the files that differ on disk from
    what was added, `unmerged` those among them that nobody settled yet."""
    touched = {*unmerged, *(name for side in changes for start, change in side.items() for name in (start, change.path))}
    marked = _marked(changes, merged)
    if later is not None:
        marked = {path: numbers for path, numbers in _marked(changes, later).items() if path in marked}
    still = [stop for stop in trial.stops if stop.stays is None and not {*unmerged}.isdisjoint(stop.names)]
    tried = trial.read(stop.names[0] for stop in still if stop.lines and stop.text and stop.names[0] not in marked)
    whole = [_whole(stop, changes) for stop in still if not stop.lines or stop.names[0] in tried and not any(_blocks(tried[stop.names[0]]))]
    texts = git.read(case.result if later is None else None, marked)
    inside = {(path, number) for path, lines in texts.items() for start, end, *_ in _blocks(lines) for number in range(start, end + 1)}
    judged, waiting = _judged(git, case, trial, changes, merged, later, others, unmerged)
    whole += [] if trial.tree else [_whole(Stop((name,), _merge_trial.UNMERGED), changes) for name in sorted(waiting)]
    report: dict[str, Any] = judged | {
        "state": "open" if marked or whole else "settled",
        "not_added": [name for name in edited if name in touched and (case.result == "" or name not in marked)],
        "markers": [f"{path}:{number}" for path, numbers in marked.items() for number in numbers if (path, number) not in inside]}
    if not case.result and any(finding["kind"] == "lost" for finding in report["findings"]):
        report["unknown"] = [*(name for name in edited if case.result == "" and name not in touched),
                             *git.names("ls-files", "--others", "--exclude-standard", "--directory", "--no-empty-directory", "-z")]
    return report, chain(whole, chain.from_iterable(_standing(trial, path, lines) for path, lines in texts.items()))


def check(root: Path, base: str | None = None, commit: str | None = None, before: str | None = None) -> dict[str, Any]:
    with _merge_case.opened(root) as git:
        case = _merge_case.find(git, base, commit, before)
        changes = [_changes(git, case.start, side, "--") for _, side in case.sides]
        others = _others(git, case, changes)
        differs = [] if case.planned or case.result else git.names("diff", "--name-status", "--no-renames", "--ignore-submodules=all", "-z")
        edited, unmerged = [*dict.fromkeys(differs[1::2])], [name for how, name in zip(differs[::2], differs[1::2]) if how == "U"]
        trial, result, tree = _merge_trial.run(git, case, unmerged), None, None
        if case.planned:
            tree = trial.tree
            found, places = _ahead(git, case, trial, changes, others)
        else:
            disk = _on_disk(git, case, changes) if differs or case.result is None else {}
            if _marked(changes, disk):  # What was added may be whole, but `git add` would put these markers into it.
                case = replace(case, result=None)
            merged = disk if case.result is None else _changes(git, *_made(case, case.start), "--")
            later = _on_disk(git, case, changes) if case.result and _provenance.is_ancestor(root, case.result, "HEAD") else None
            result, tree = (merged, case.result) if later is None else (later, None)
            found, places = _behind(git, case, trial, changes, merged, later, others, edited, unmerged)
        clashes = list(islice(places, SHOWN + 1))
        most = max(3, min(LINES, 5 * LINES // max(1, len(clashes))))
        leads = _merge_leads.find(git, case, changes, result, tree, others)
        report = {"success": True, "sides": [{"name": name, "commit": side} for name, side in case.sides], "start": case.start, "result": case.result or None,
                  "generated": sorted(name for name in (changes[0].keys() & changes[1].keys()) | trial.unmerged.keys() if _loss.generated(name, others)), **found,
                  "clashes": [_clash(git, case, changes, most, place) for place in clashes[:SHOWN]], "more_clashes": len(clashes) > SHOWN,
                  "leads": leads[:SHOWN], "more_leads": max(0, len(leads) - SHOWN)}
        return report | {"next_action": _next(git, case, report, trial.needs)}


def _next(git: Git, case: Case, report: dict[str, Any], needs: tuple[str, ...]) -> str:
    theirs, tests = case.sides[1][0], "the tests that both sides came with"
    if case.planned:
        if not (report["clashing"] or report["leads"]):
            unless = f", unless your setting `{setting}` changes that, which was not tried" if (setting := _merge_trial.untried(git)) else ""
            return f"It merges without a clash{unless}. Merge {theirs}, then run {tests}: two changes can still contradict each other."
        return (f"Run `{shlex.join(['git', *needs, 'merge', '--no-commit', theirs])}` and settle each place so that it does what both sides wanted. "
                "Where they contradict each other, ask the user. Then run this again before you commit.")
    if report["state"] == "open":
        return "Settle what still clashes or holds conflict markers and `git add` it, then run this again."
    lost = report["leads"] or report["strays"] or any(finding["kind"] != "joined" for finding in report["findings"])
    if report["not_added"] and (case.result == "" or not lost):
        return "`git add` what is not added yet, because the commit takes each file as it was added. Then run this again."
    if lost:
        return f"Go through the list: put right what is wrong, and tell the user what stays as it is on purpose and why. Then run {tests}."
    return f"Nothing is lost. Run {tests}: two changes can still contradict each other."


def _quoted(lines: list[str]) -> list[str]:
    return [f"    | {line}" for line in lines]


def _found(finding: dict[str, Any]) -> list[str]:
    at = f"{finding['path']}:{finding['line']}" if finding["line"] else finding["path"]
    if "text" in finding:
        return ["", f"{at} · {finding['text']}", *_quoted(finding["quoted"])]
    lines = ["", at]
    for side in finding["sides"]:
        commits = f" · {'; '.join(side['commits'])}" if side["commits"] else ""
        if side["gone"]:
            lines += [f"  gone: {side['lost']} of {_wording.plural(side['wrote'], 'line')} from {side['name']}{commits}", *_quoted(side["gone"])]
        if side["back"]:
            lines += [f"  back, though {side['name']} had removed it{commits}", *_quoted(side["back"])]
    for key, said in (("dropped", "gone, though neither side had touched it"), ("written", "written in the merge, on neither side")):
        lines += [f"  {said}", *_quoted(finding[key])] if finding[key] else []
    return lines


def _text(report: dict[str, Any]) -> list[str]:
    if "sides" not in report:
        return [report["error"]]
    lines = [" and ".join(side["name"] for side in report["sides"]) + (f", together in {report['result'][:12]}" if report["result"] else "")]
    if report["state"] == "settled" and report["wrote"]:
        lines += [f"{report['kept']:,} of the {report['wrote']:,} lines they wrote are there"]
    lines += [line for finding in report.get("findings", []) if finding["kind"] != "joined" for line in _found(finding)]
    lines += ["", f"And {_wording.plural(report['more_findings'], 'more place')}"] if report.get("more_findings") else []
    if clashes := report["clashes"]:
        lines += ["", f"They clash in {'more than ' if report['more_clashes'] else ''}{_wording.plural(len(clashes), 'place')}"]
        for clash in clashes:
            lines += ["", f"{clash['path']}:{clash['line']}" if clash["line"] else clash["path"], *([f"  {clash['text']}"] if clash["text"] else [])]
            for side in clash["sides"]:
                lines += [f"  {side['name']}" + (f" · {'; '.join(side['commits'])}" if side["commits"] else ""),
                          *_quoted(side["lines"] or ["(nothing)"] * (not clash["text"]))]
            lines += ["  before", *_quoted(clash["before"])] if clash["before"] else []
    if report["leads"]:
        lines += ["", "No clash for Git, but look at these"]
        for lead in report["leads"]:
            lines += [f"  {', '.join(lead['used_at'])} · {_merge_leads.SAID[lead['kind']].format(**lead)} ({lead['at']})"]
            if lead["kind"] not in ("number", "after"):
                lines += [*_quoted([lead["used"]]), f"    was: {lead['was']}", *([f"    now: {lead['now']}"] if "now" in lead else [])]
        lines += [f"  And {report['more_leads']} more"] if report["more_leads"] else []
    joined = [f"{finding['path']}:{finding['line']}" for finding in report.get("findings", []) if finding["kind"] == "joined"]
    for names, said in ((joined, "Put together by hand, with every word that both sides brought in"),
                        (report.get("strays"), "Changed in the merge, though neither side had touched it"),
                        (report.get("unknown"), "Not compared, because they are not added. `git add` them and run this again if lines went there"),
                        (report.get("markers"), "Conflict markers left over"),
                        (report["generated"], "Not compared, because a tool writes them. Make them anew with it"),
                        (report.get("not_added"), "Not added yet")):
        lines += ["", f"{said}: {_wording.some(names)}"] if names else []
    return _wording.printable_lines([*lines, "", f"Next: {report['next_action']}"])


def run(args: argparse.Namespace) -> int:
    try:
        report = check(_provenance.repo_root(Path(args.target_dir).resolve()), args.base, args.commit, args.before)
    except (OSError, ValueError, _integrity.IntegrityError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1, text=_text)
    return _output.print_json(report, 0, text=_text)
