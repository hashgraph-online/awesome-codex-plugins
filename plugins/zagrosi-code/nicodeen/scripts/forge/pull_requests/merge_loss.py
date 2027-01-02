"""What a merge lost: whether the result still has every line that either side wrote, and none that one of them took out.

Each side is compared with the commit where they part, and so is the result. A line that both sides wrote is needed once, and one that
each wrote in a block of its own twice. Which of the lines that are missing should come back is for a person to say.
"""

from __future__ import annotations

import ast
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace
import functools
from itertools import accumulate
import json
import re
import tomllib
from typing import Any
import warnings

from ..changes import copied_code as _copied_code
from ..changes import integrity as _integrity
from ..changes import whose_files as _whose_files

TELLING = 12  # Characters from which a line found in another file counts as moved there.
LONG = 500  # Characters beyond which a line is generated, not written.
ABOVE = re.compile(r"\s*(?:@\w|#\[|\[[^\[\]]+\]\s*$|//|/?\*|#(?!\w)|--\s)")  # A decorator or a comment belongs to the line below it.
# What ends a block or goes on with it, at the indentation where the block began.
CLOSES = re.compile(r"\s*(?:[)\]}]|</|(?:end|fi|done|esac|else|elif|elsif|elseif|except|catch|finally|rescue|ensure|then|do)\b)")
DEFINED = re.compile(
    r"\s*(?:(?:export|default|declare|public|private|protected|internal|static|final|abstract|override|async|unsafe|virtual|sealed|data|open"
    r"|pub(?:\([^)]*\))?)\s+)*(?:"
    r"(?:def|class|function\*?|func|fn|fun|interface|struct|enum|trait|type|module|protocol)\s+(?:\([^)]*\)\s*)?(?:self\.)?(?P<name>[A-Za-z_$][\w$]*)"
    r"|(?:const|let|var|val)\s+(?P<value>[A-Za-z_$][\w$]*)|(?P<constant>[A-Z][A-Z0-9_]{2,})\s*(?::[^=]+)?=[^=]"
    r"|(?!(?:if|elif|for|while|switch|case|catch|return|yield|else|new|await|throw|raise|with|using|do|not|and|or|assert|del|delete|print|puts|expect)\b)"
    r"(?:[\w<>\[\],.?*&]+\s+)*(?P<method>[A-Za-z_$][\w$]*)\s*\([^;]*\)[^;(]*\{\s*$"
    r"|(?:public|private|protected|internal|static)\s+(?:[\w<>\[\],.?*&]+\s+)*(?P<signature>[A-Za-z_$][\w$]*)\s*\([^;]*\)\s*$)")
# Strings come first, because the spaces in them count. The apostrophe of `don't` begins none, unlike the quote in `f'…'`.
SPACES = re.compile(r"""("[^"]*"|(?<!\w\w)'[^']*'|`[^`]*`)|\s+""")
Changes = dict[str, _integrity.FileChange]  # What became of each file, under its name at the start.


@dataclass(frozen=True)
class Line:
    """A line that a side wrote: its text, that text as `_key` has it, and the block or the place of the file that it belongs to."""
    number: int
    text: str
    key: str
    home: str


@dataclass
class Block:
    """What one side did to one place of a file, and what the result lost of it or undid."""
    side: int
    wrote: list[Line]
    removed: list[tuple[int, str]]
    gone: list[str] = field(default_factory=list)
    back: list[str] = field(default_factory=list)


@functools.lru_cache(maxsize=1 << 16)
def _key(text: str) -> str:
    """A line without its kind of quotes and the spaces outside of them, so that code which was only formatted anew is still there; empty when
    it holds no word."""
    return SPACES.sub(r"\1", text).replace("'", '"') if re.search(r"\w", text) else ""


def _keys(lines: Iterable[tuple[int, str]]) -> Counter[str]:
    return Counter(key for _, text in lines if (key := _key(text)))


def defined(text: str) -> tuple[str, bool]:
    """The name that a line defines, or "", and whether it is only a value, such as `const total = 0`."""
    match = DEFINED.match(text) if len(text) < LONG else None
    return (match["name"] or match["value"] or match["constant"] or match["method"] or match["signature"], bool(match["value"])) if match else ("", False)


def once(text: str) -> bool:
    """Whether a file needs this line only once, wherever it stands."""
    return bool(_copied_code.IMPORT.match(text))


def _span(hunk: _integrity.Hunk) -> tuple[int, int]:
    """The gaps between the base's lines that a change touches, first and last."""
    return (hunk.at - 1, hunk.at + len(hunk.removed) - 1) if hunk.removed else (hunk.at, hunk.at)


def _written(hunk: _integrity.Hunk, place: str, standing: Counter[str]) -> list[Line]:
    """The lines a change writes, each with the block around it: two functions each need their own `return`, two cases their own `break;`.

    A function names its block wherever it stands. Any other block has the name of the line that opens it, as long as the result has that line.
    """
    found: list[Line] = []
    waiting: list[tuple[int, str, str]] = []
    around: list[tuple[int, str]] = []  # The blocks open here: the indentation of each and its name, or "" for a bracket that has none yet.

    def home() -> str:
        return next((name for _, name in reversed(around) if name), place)

    for number, text in hunk.added:
        key, indent = _key(text), len(text) - len(text.lstrip())
        if ABOVE.match(text) or not text.strip():
            waiting += [(number, text, key)] if key else []
            continue
        closes = not key or CLOSES.match(text)
        while around and (around[-1][0] > indent or around[-1][0] == indent and not closes):
            around.pop()
        goes_on = closes and around and around[-1][0] == indent
        if not key:
            if not goes_on:  # A bracket on a line of its own, as before an item of a list.
                around.append((indent, ""))
            continue
        if around and not around[-1][1]:  # Its first line names it.
            around[-1] = around[-1][0], f"{home()}/{key}" if key in standing else home()
        name, value = defined(text)
        if name and not (value and indent):
            around.append((indent, f"{home()}/{name}" if around else name))
        at = home()
        if not name and not goes_on:
            around.append((indent, f"{at}/{key}" if key in standing else at))
        found += [Line(*line, at) for line in [*waiting, (number, text, key)]]
        waiting = []
    found += [Line(*line, home()) for line in waiting]
    return [replace(line, home="") if once(line.text) else line for line in found]


class File:
    """What both sides did to one file, and what the result did."""

    def __init__(self, name: str, sides: tuple[_integrity.FileChange | None, ...], now: _integrity.FileChange | None, taken: bool):
        self.name, self.sides, self.result = name, sides, now
        self.taken = taken  # Whether another file has its name in the result.
        self.path = now.path if now else name
        self.stays = now.status != "D" if now else any(side and side.status != "A" for side in sides)
        self.later: File | None = None  # The file after work that followed the merge.
        self.names = [sorted({name, side.path}) if side else [name] for side in sides]
        self.now = now.hunks if now else []
        self.places: list[tuple[int, int]] = []
        for low, high in sorted(_span(hunk) for hunks in (*(side.hunks for side in sides if side), self.now) for hunk in hunks):
            if self.places and low <= self.places[-1][1]:  # Changes that overlap or touch are one place, as they are to Git.
                self.places[-1] = self.places[-1][0], max(self.places[-1][1], high)
            else:
                self.places.append((low, high))
        # How many lines longer the result is than the start, after each of its changes.
        self.ends, self.grown = [_span(hunk)[1] for hunk in self.now], [*accumulate((len(hunk.added) - len(hunk.removed) for hunk in self.now), initial=0)]
        standing = _keys(line for hunk in self.now for line in hunk.added)
        self.new: dict[int, list[Line]] = defaultdict(list)
        for hunk in self.now:
            self.new[self.place(hunk)] += _written(hunk, str(self.place(hunk)), standing)
        self.blocks: dict[int, list[Block]] = defaultdict(list)
        homes: list[Counter[tuple[str, str]]] = [Counter(), Counter()]
        self.took: list[dict[int, str]] = [{}, {}]  # The lines that each side removed, by their number at the start.
        for index, side in enumerate(sides):
            for hunk in side.hunks if side else ():
                block = Block(index, _written(hunk, str(self.place(hunk)), standing), hunk.removed)
                self.blocks[self.place(hunk)].append(block)
                homes[index].update((line.home, line.key) for line in block.wrote)
                self.took[index] |= {number: _key(text) for number, text in hunk.removed}
        self.wrote = [_by_key(side) for side in homes]
        self.need = homes[0] | homes[1]
        self.has = Counter((line.home, line.key) for lines in self.new.values() for line in lines)
        # How often the result has a line more than the start, must have it and may have it.
        self.net = _by_key(self.has)
        self.net.subtract(_key(text) for hunk in self.now for _, text in hunk.removed)
        least, most = _by_key(self.need), self.wrote[0] + self.wrote[1]
        for total in (least, most):
            total.subtract((self.took[0] | self.took[1]).values())
        self.missing = Counter({key: short for key in least.keys() | self.net.keys() if key and (short := least[key] - self.net[key]) > 0})
        self.spare = Counter({key: more for key in most.keys() | self.net.keys() if key and (more := self.net[key] - most[key]) > 0})

    def place(self, hunk: _integrity.Hunk) -> int:
        """Where the place begins that a change belongs to."""
        return self.places[bisect_right(self.places, _span(hunk)[0], key=lambda place: place[0]) - 1][0]

    def line(self, place: int, gone: tuple[Block, Line] | None = None) -> int | None:
        """Where a place stands in the result, or the spot in it where a line that is gone belongs: next to what its side wrote around it."""
        if not self.stays:
            return None
        above: list[int] = []
        below: list[int] = []
        if gone:
            block, lost = gone
            stands = {(line.home, line.key): line.number for line in self.new[place]}
            for line in block.wrote:
                if now := stands.get((line.home, line.key)):
                    (above if line.number < lost.number else below).append(now)
        return above[-1] + 1 if above else below[0] if below else place + 1 + self.grown[bisect_left(self.ends, place)]

    def balance(self, pair: str) -> int:
        """How many more brackets of a kind the result opens than it closes, beyond what the sides' own changes account for."""
        now, ours, theirs = (sum(sign * (text.count(pair[0]) - text.count(pair[1])) for hunk in hunks
                                 for sign, lines in ((1, hunk.added), (-1, hunk.removed)) for _, text in lines)
                             for hunks in (self.now, *(side.hunks if side else () for side in self.sides)))
        return 0 if now in (ours, theirs) else now - ours - theirs

    def settle(self, later: File) -> None:
        """Leave out what work after the merge has put right."""
        self.later = later
        self.missing, self.spare, self.net = self.missing & later.missing, self.spare & later.spare, self.net & later.net


def _sum(parts: Iterable[Counter[str]]) -> Counter[str]:
    total: Counter[str] = Counter()
    for part in parts:
        total.update(part)
    return total


def _by_key(homes: Counter[tuple[str, str]]) -> Counter[str]:
    total: Counter[str] = Counter()
    for (_, key), number in homes.items():
        total[key] += number
    return total


def judge(files: list[File]) -> Iterator[tuple[File, dict[str, Any]]]:
    """The places where the result lost a line, brought one back or wrote one by itself."""
    spare = _sum(file.spare for file in files)
    absent = {key for file in files for key in file.missing if len(key) >= TELLING}
    # One side moved a line or indented it anew, and the other side took it out or changed it: then it may go.
    moved = [_sum(file.wrote[side] for file in files) & Counter(key for file in files for key in file.took[side].values()) for side in (0, 1)]
    changed = Counter(key for file in files for number, key in file.took[0].items() if number in file.took[1])
    changed &= (moved[0] - moved[1]) + (moved[1] - moved[0])
    for file in files:
        # What this file misses and another one has too much of has moved there.
        elsewhere = Counter({key: number for key, number in (file.missing & spare).items() if len(key) >= TELLING})
        spare -= elsewhere
        missing = file.missing - elsewhere
        fine = missing & changed
        changed -= fine
        for place in _places(file, missing - fine, elsewhere, absent):
            yield file, place


def _places(file: File, missing: Counter[str], elsewhere: Counter[str], absent: set[str]) -> Iterator[dict[str, Any]]:
    lost: set[tuple[int, Line]] = set()
    spare, has = Counter(file.spare), Counter(file.has)

    def lose(thin: bool) -> None:
        for block in (block for listed in file.blocks.values() for block in listed):
            for line in block.wrote:
                at = (line.home, line.key)
                if missing[line.key] > 0 and (not thin or has[at] < file.need[at]) and (block.side, line) not in lost:
                    missing[line.key] -= 1
                    has[at] += 1
                    lost.add((block.side, line))

    lose(thin=True)  # A block with too few of a line is asked first, so that the right copy of `return result` is named.
    dropped: dict[int, list[str]] = defaultdict(list)
    for hunk in file.now:
        for number, text in hunk.removed:
            if number not in file.took[0] and number not in file.took[1] and missing[_key(text)] > 0:
                missing[_key(text)] -= 1
                dropped[file.place(hunk)].append(text)
    lose(thin=False)
    known = file.wrote[0].keys() | file.wrote[1].keys() | absent  # A side wrote it, here or in the file that it moved from.
    for place, _ in file.places:
        first = None
        for block in file.blocks[place]:
            gone = [line for line in block.wrote if (block.side, line) in lost]
            if not (any(line.key in elsewhere for line in block.wrote) and all(len(line.key) < TELLING for line in gone)):
                block.gone = [line.text for line in gone]
                first = first or (block, gone[0]) if gone else first
            for _, text in block.removed if file.stays else ():
                if (key := _key(text)) and spare[key] > 0:
                    spare[key] -= 1
                    block.back.append(text)
        told = [block for block in file.blocks[place] if block.gone or block.back]
        written = [line.text for line in file.new[place] if line.key not in known and file.net[line.key] > 0]
        if told or written or dropped[place]:
            words = _words(written)
            kind = ("lost" if dropped[place] else "written" if not told else "joined" if all(_joined(block, words) for block in told) else "lost")
            yield {"kind": kind, "line": (file.later or file).line(place, first), "blocks": told, "dropped": dropped[place], "written": written}


def _words(lines: Iterable[str]) -> set[str]:
    return set(re.findall(r"\w+", " ".join(lines)))


def _joined(block: Block, now: set[str]) -> bool:
    """Whether new lines hold every word a side brought in and none that it took out: the usual way to settle a line that both changed."""
    before, after = _words(text for _, text in block.removed), _words(block.gone)
    return not block.back and before != after and after - before <= now and not (before - after) & now


def twice(file: File) -> Iterator[list[Line]]:
    """Imports and definitions that both sides meant once and the result has more often."""
    found: dict[tuple[str, str], list[Line]] = defaultdict(list)
    for line in (line for lines in file.new.values() for line in lines if once(line.text) or defined(line.text)[0]):
        found[line.home, line.key].append(line)
    yield from (lines for at, lines in found.items() if 0 < file.need[at] < len(lines))


def _subject(text: str) -> str:
    """What a line is about: the name it defines or sets, else its first word."""
    first = re.search(r"[\w.$][\w.$-]*", text)
    return defined(text)[0] or (first[0] if first else "")


def rivals(file: File) -> Iterator[tuple[Line, Line]]:
    """The two versions of a line that both sides changed, where the result has both."""
    both = file.took[0].keys() & file.took[1].keys()
    for place, blocks in file.blocks.items():
        stands = {line.key: line for line in file.new[place]}
        wrote: list[dict[str, set[str]]] = [defaultdict(set), defaultdict(set)]
        for block in blocks:
            for line in block.wrote:
                wrote[block.side][_subject(line.text)].add(line.key)
        for about in dict.fromkeys(_subject(text) for block in blocks for number, text in block.removed if number in both and not once(text)):
            ours, theirs = (wrote[side][about] for side in (0, 1))
            if about and len(ours) == len(theirs) == 1 and ours != theirs and ours | theirs <= stands.keys():
                yield stands[min(ours)], stands[min(theirs)]


def whole(file: File, names: list[str]) -> Iterator[str]:
    """What no count of lines tells: a side's change to a file without lines, to its name or its mode that the result doesn't have."""
    now = file.result
    for name, other, change, across in zip(names, reversed(names), file.sides, reversed(file.sides)):
        if change is None:
            continue
        silent = bool(change.blob) and not change.hunks  # Its content changed, and Git shows no lines of it.
        if change.status == "D":
            if file.stays and not change.hunks:
                yield f"{name} had deleted it, and it is back"
        elif not file.stays:
            if silent:
                yield f"{name} {'added' if change.status == 'A' else 'changed'} it, and {'another file has its name now' if file.taken else 'it is gone'}"
        else:
            if change.status == "R" and file.path == file.name:
                yield f"{name} had renamed it to {change.path}, and it has its old name"
            if silent and (stands := now.blob if now else "") != change.blob:
                if not across or across.blob in ("", change.blob):
                    yield f"{name} changed it, and the result has another version"
                else:
                    yield f"both sides changed it, and the version from {name} is out" + ("" if stands == across.blob else f", like the one from {other}")
            if change.mode == "100755" and (now.mode if now else "") != "100755":
                yield f"{name} made it executable, and it is not"


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """A JSON object, unless a name stands in it twice: then a reader would keep only the last."""
    if twins := [name for name, number in Counter(name for name, _ in pairs).items() if number > 1]:
        raise ValueError(f"{twins[0]!r} stands twice in one object")
    return dict(pairs)


READERS = {".json": functools.partial(json.loads, object_pairs_hook=_pairs), ".toml": tomllib.loads, ".py": ast.parse, ".pyi": ast.parse}


def unreadable(suffix: str, lines: list[str]) -> str:
    """Why a file in a format that Python can read doesn't parse, or ""."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if any(lines):
                READERS.get(suffix, str)("\n".join(lines))
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        line = getattr(exc, "lineno", None)
        return (f"line {line}: " if line else "") + (getattr(exc, "msg", "") or str(exc) or type(exc).__name__)
    return ""


def generated(path: str, others: _whose_files.Others) -> bool:
    """Whether a tool writes this file, such as a lock file: it is made anew, not merged. What came from elsewhere by hand may hold changes of the project."""
    return bool(_whose_files.DUMPS.search(path)) or path in others and not _whose_files.ELSEWHERE.search(path)


def _same(change: _integrity.FileChange, new: _integrity.FileChange) -> float:
    """How much of an added file stands in another one, from 0 to 1."""
    if change.blob and change.blob == new.blob:
        return 1
    ours, theirs = (_keys(line for hunk in each.hunks for line in hunk.added) for each in (change, new))
    return (ours & theirs).total() / max(1, ours.total())


def _became(name: str, sides: tuple[_integrity.FileChange | None, ...], result: Changes, new: Changes) -> _integrity.FileChange | None:
    """What the result made of a file, also when it has another name there that Git doesn't connect with the old one."""
    now = result.get(name)
    for side in sides:
        if side and side.status == "R" and now and now.status == "D" and (moved := result.get(side.path)) and moved.status == "A":
            hunk = _integrity.Hunk([line for part in now.hunks for line in part.removed], [line for part in moved.hunks for line in part.added], at=1)
            return replace(moved, status="R", old_path=name, hunks=[hunk])
        if side and side.status == "A" and now is None and new and _same(side, best := max(new.values(), key=functools.partial(_same, side))) >= 0.5:
            return new.pop(best.path)
    return now


def held(sides: list[Changes], result: Changes, own: set[str] | None, others: _whose_files.Others) -> tuple[int, list[File], list[File], list[str]]:
    """How many lines both sides wrote; the files that are not as Git merges them by itself, when `own` names those; the others that both
    sides changed; and the files that only the merge changed."""
    total, files, clean = 0, [], []
    names = sides[0].keys() | sides[1].keys()
    known = names | {change.path for side in sides for change in side.values()}
    strays = {name: change for name, change in result.items() if name not in known and change.path not in known and not generated(change.path, others)
              and (own is None or change.path in own)}
    new = {name: change for name, change in strays.items() if change.status == "A"}
    moved = {change.path for change in result.values() if change.status == "R"}
    for name in sorted(names):
        if generated(name, others):
            continue
        changes = (sides[0].get(name), sides[1].get(name))
        total += sum(bool(_key(text)) for change in changes if change for hunk in change.hunks for _, text in hunk.added)
        now = _became(name, changes, result, new)
        only = changes[0] or changes[1] if None in changes else None
        if own is None:
            by_hand = not (only and now and (only.path, only.status, only.hunks, only.blob, only.mode) == (now.path, now.status, now.hunks, now.blob, now.mode))
        else:
            by_hand = not own.isdisjoint({name, *(change.path for change in (*changes, now) if change)})
        if by_hand or not only:
            (files if by_hand else clean).append(File(name, changes, now, now is None and name in moved))
    return total, files, clean, sorted(name for name, change in strays.items() if change.status != "A" or name in new)
