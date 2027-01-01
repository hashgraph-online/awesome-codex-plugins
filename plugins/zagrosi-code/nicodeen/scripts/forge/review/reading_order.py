"""The order in which a reviewer reads a change, the parts that it comes in, and what of it nobody has to read."""

from __future__ import annotations

import codecs
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
import difflib
import json
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any

from ..changes import change_snapshot as _change_snapshot
from ..changes import diffs as _diffs
from ..changes import git_listing as _git_listing
from ..changes import integrity as _integrity
from ..changes import path_kinds as _path_kinds
from ..changes import whose_files as _whose_files
from ..core import recognize_tests as _recognize_tests
from ..core import throwaway as _throwaway
from ..core import wording as _wording
from ..hooks import finish_check as _finish_check
from ..search import own_code as _own_code
from ..testing import project_copy as _project_copy

# Characters of JSON that the files of one part take. Claude Code shows 30,000 characters of what a command says, Codex 10,000 tokens and Gemini CLI
# 40,000 characters, and what `review_diff` says about the files comes on top.
ROOM = 19_000
LONGEST = 500_000  # Characters past which a file is not compared.
WIDE = 8_000  # And those of JSON past which only the start of a line is shown.
PICTURE = r"[\w+/=-]{1000,}"  # Or a typeface, inside a line.
LINES = 2_000  # Lines past which Git compares two files: `difflib` can take four times as long for twice as many.
ALIKE = 0.5  # How much of a file has to stand in the new one for it to have moved there, as Git has it.
COMMON = 20  # Files past which a line says nothing about where one of them went.
HUNK = re.compile(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")
# What a mistake would cost decides what comes first, then what a reader learns from it. Within a group the smaller change comes first: whoever has to
# stop has seen the most files by then, and on two projects' histories that found more of the later mended files early than any other order did.
CARE, CODE, OTHER, WEAKER, TESTS, DOCS, LONG = range(7)
SAID = {CODE: "code", OTHER: "settings and other files", WEAKER: "asks for less than before", TESTS: "tests", DOCS: "docs", LONG: "long, and data or written by a tool"}
UNGUARDED, LEFT = "a check may be gone", "imports to check"
LIGHT = {"CI or deployment", "dependencies"}  # Care that a file of settings asks for.
MADE, MOVED, SAME, PRIVATE, NO_TEXT, HUGE, UNREAD, MODULE = (
    "written by a tool or taken from elsewhere", "moved and otherwise the same", "without a changed line", "that may hold secrets", "without text",
    f"of more than {LONGEST:,} characters", "that could not be read, such as a link out of the project", "that changed")


@dataclass
class File:
    path: str
    before: str
    after: str
    status: str = "M"  # Or A for a new one, D for one that is gone and R for one that moved.
    was: str = ""  # Its name before it moved.
    made: bool = False  # A tool wrote it, and it is read all the same because it changes the database.
    state: str = ""  # What changed beside its lines.
    left: list[str] = field(default_factory=list)  # Where it is imported as before, though it moved or is gone.
    group: int = CODE
    why: str = ""
    findings: list[dict[str, Any]] = field(default_factory=list)  # Checks that its code no longer makes.
    patch: list[str] = field(init=False)

    def __post_init__(self) -> None:
        self.patch = list(map(_shown, _patch(self.before, self.after)))


@dataclass
class Piece:
    """A file's patch, or as much of it as one part holds."""
    file: File
    patch: list[str]
    number: int = 1
    of: int = 1

    def shown(self) -> dict[str, Any]:
        file = self.file
        return {"path": file.path, "why": file.why, "patch": "\n".join(self.patch), **({"was": file.was} if file.was else {}), **({"state": file.state} if file.state else {}),
                **({"imports_to_check": file.left} if file.left else {}), **({"piece": f"{self.number} of {self.of}"} if self.of > 1 else {})}


def _size(value: Any) -> int:
    """What it takes as JSON, where a quote takes two characters and an accent six."""
    return len(json.dumps(value))


def _lines(text: str) -> list[str]:
    """As editors and Git count them, and those of an old Mac."""
    return _integrity._lines(text.replace("\r\n", "\n") if "\n" in text else text.replace("\r", "\n"))


def _shown(line: str) -> str:
    """What a reader can use of a line, and how much more there is."""
    line = re.sub(PICTURE, lambda run: f"{run[0][:100]}… {len(run[0]) - 100:,} more characters …", line, flags=re.ASCII)
    return line if _size(line) <= WIDE else f"{line[:WIDE // 8]}… {len(line) - WIDE // 8:,} more characters"


def _patch(before: str, after: str) -> list[str]:
    """The hunks of a unified diff."""
    old, new = _lines(before), _lines(after)
    if min(len(old), len(new)) <= LINES:
        return list(difflib.unified_diff(old, new, lineterm=""))[2:]
    with _throwaway.ThrowawayFolder(prefix="nicodeen-patch-") as folder:
        for name, lines in (("old", old), ("new", new)):
            (Path(folder) / name).write_bytes("".join(f"{line}\n" for line in lines).encode())
        env = {key: value for key, value in _git_listing._own(os.environ).items() if key != "GIT_DIFF_OPTS"}
        said = _integrity._git(Path(folder), "-c", "diff.suppressBlankEmpty=false", "diff", "--no-index", "--no-color", "--no-ext-diff", "--no-textconv", "--text",
                               "--unified=3", "--inter-hunk-context=0", "old", "new", env=env)
    if said.returncode not in (0, 1):  # As `diff` has it, 1 says that they differ.
        _integrity._checked(said, "compare two versions of a long file")
    lines = _lines(said.stdout.decode())
    return lines[next((at for at, line in enumerate(lines) if HUNK.match(line)), len(lines)):]


def _made(path: str, sides: Iterable[bytes]) -> bool:
    """Whether what stands in this file, and what stood there before as well, says that a tool wrote it. Long lines are a sign of it in code, and in data
    that risks nothing, but not where they hold a picture; the tag that names a generator is none, as people write templates with it."""
    by_length = _whose_files.is_code(path) or path.endswith(".json") and not _path_kinds.risks_of(path)
    return all(_own_code._made(path, re.sub(PICTURE.encode() + rb"|<meta name=.generator", b"", data)) if by_length
               else _own_code._signed(data[:2000], warned=False) for data in sides)


def _text(data: bytes | None) -> str:
    """What a file holds, also in an encoding of its own, as Git shows it. A zero stands for what is no text."""
    data = data or b""
    try:
        return data.decode("utf-16" if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8-sig")
    except UnicodeError:
        return "\0" if b"\0" in data else data.decode("latin-1")


def _told(pairs: dict[str, tuple[bool, ...]]) -> list[str]:
    return [f"{what} now" if now else f"no longer {what}" for what, (before, now) in pairs.items() if before != now]


def _kind(was: str, path: str, base: _change_snapshot.Snapshot, head: _change_snapshot.Snapshot) -> dict[str, tuple[bool, ...]]:
    return {"a program": (was in base.executable, path in head.executable), "a link": (was in base.links, path in head.links)}


def _state(file: File, base: _change_snapshot.Snapshot, head: _change_snapshot.Snapshot) -> str:
    """What changed beside the lines: whether the file is new or gone, who may run it, whether it is a link, and how it is written."""
    was = file.was or file.path
    old, new = base.content(was), head.content(file.path)
    if new is None:
        return "now what could not be read" if file.path in head.listed else "gone" if old else "gone, and was empty"
    fresh = "in place of what could not be read" if was in base.listed else "new"
    said = [fresh if new else f"{fresh} and empty"] if old is None else ["empty now"] if old and not new else []
    pairs = _kind(was, file.path, base, head)
    if old and new:
        pairs |= {"in UTF-8": tuple(_utf8(side) for side in (old, new)), "with a byte order mark": tuple(side.startswith(codecs.BOM_UTF8) for side in (old, new)),
                  "with a line break at its end": tuple(side.endswith((b"\n", b"\r")) for side in (old, new)), "with CRLF at its line ends": (b"\r\n" in old, b"\r\n" in new)}
    return ", ".join(said + _told(pairs)) or ("" if file.patch or old == new else "with other line ends")


def _utf8(data: bytes) -> bool:
    try:
        data.decode()
    except UnicodeError:
        return False
    return True


def _doc(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in _finish_check.DOCS


def _moves(gone: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """The name that a new file had before: that of a file which is gone, and of which at least half stands in it."""
    found: dict[str, str] = {}
    for named in (lambda name: PurePosixPath(name).name, lambda name: ""):  # What is wholly the same first, and of that what kept its name.
        held = defaultdict(list)
        for old in sorted(gone.keys() - set(found.values()), reverse=True):
            held[gone[old], named(old)].append(old)
        for name in sorted(new.keys() - found.keys()):
            if new[name].strip() and (same := held.get((new[name], named(name)))):
                found[name] = same.pop()
    taken = set(found.values())
    sides = [{name: set(_lines(text)) for name, text in side.items() if name not in known} for side, known in ((gone, taken), (new, found))]
    weight = [{name: sum(len(line) + 1 for line in lines) for name, lines in side.items()} for side in sides]
    holders = defaultdict(list)
    for old, lines in sides[0].items():
        for line in lines:
            holders[line].append(old)
    pairs = []
    for name, lines in sides[1].items():
        shared: Counter[str] = Counter()
        for line in lines:
            if len(olds := holders.get(line, ())) <= COMMON:
                shared.update(dict.fromkeys(olds, len(line) + 1))
        for old, length in shared.items():
            if length >= ALIKE * (whole := max(weight[0][old], weight[1][name])):
                pairs.append((-length / whole, PurePosixPath(old).name != PurePosixPath(name).name, name, old))
    for _, _, name, old in sorted(pairs):
        if name not in found and old not in taken:
            found[name] = old
            taken.add(old)
    return found


def read(base: _change_snapshot.Snapshot, head: _change_snapshot.Snapshot, changed: set[str]) -> tuple[list[File], dict[str, list[str]]]:
    """The files that a reader may have to see, and the names of the others by the reason why nobody has to."""
    apart: dict[str, list[str]] = defaultdict(list)
    others, made, tools = _whose_files.Others(head.listed | base.listed), 0, set()
    texts: dict[str, tuple[str, str]] = {}
    for name in sorted(changed):
        sides = base.content(name), head.content(name)
        before, after = map(_text, sides)
        if name in others or _made(name, [data for data in sides if data is not None]):
            tools.add(name)
        said = ["gone"] if sides[1] is None else [*(["new"] if sides[0] is None else []), *_told(_kind(name, name, base, head))]
        label = f"{name} ({', '.join(said)})" if said else name
        if _project_copy.is_env_file(name):
            apart[PRIVATE].append(label)
        elif "\0" in before or "\0" in after:
            apart[NO_TEXT].append(label)
        elif name in tools and _path_kinds.SCHEMA not in _path_kinds.risks_of(name):
            apart[MADE].append(label)
            old, new = Counter(_lines(before)), Counter(_lines(after))
            made += (old - new).total() + (new - old).total()
        elif max(len(before), len(after)) > LONGEST:
            apart[HUGE].append(label)
        else:
            texts[name] = before, after
    gone = {name: before for name, (before, _) in texts.items() if head.content(name) is None}
    new = {name: after for name, (_, after) in texts.items() if base.content(name) is None}
    moves = _moves(gone, new)
    files, left = [], set(moves.values())
    for name, (before, after) in texts.items():
        if name in left:
            continue
        was = moves.get(name, "")
        files.append(File(name, gone[was] if was else before, after, "R" if was else "D" if name in gone else "A" if name in new else "M", was, name in tools))
        files[-1].state = _state(files[-1], base, head)
    if made:
        apart[f"{MADE}, {_wording.plural(made, 'line')}"] = apart.pop(MADE)
    return files, apart


def _weaker(files: list[File]) -> set[str]:
    """The files whose tests or checks ask for less than before: one is gone or skipped, or a limit is lower."""
    said = []
    for file in files:
        # In quotes, as Git writes a name that holds a quote itself, any name is read right.
        old, new = (json.dumps(_diffs.raw_name(name), ensure_ascii=False) for name in (file.was or file.path, file.path))
        said += [f'diff --git "a/{old[1:]} "b/{new[1:]}', *{"A": ["new file mode 100644"], "D": ["deleted file mode 100644"],
                                                       "R": [f"rename from {old}", f"rename to {new}"]}.get(file.status, []), *file.patch]
    return {flag["path"] for flag in _integrity.weakened("\n".join(said))}


def _group(file: File) -> int:
    """Where a file belongs, but for the risk in it."""
    long = sum(map(_size, file.patch)) > ROOM
    if _whose_files.is_code(file.path):
        return LONG if long and file.made else CODE
    if _recognize_tests.is_test_path(file.path) or _whose_files.TRIES.search(file.path):
        return TESTS
    if _doc(file.path):
        return DOCS
    return LONG if long else OTHER


def in_order(files: list[File], apart: dict[str, list[str]]) -> list[File]:
    """The riskiest first, each with the reason in words. One without a changed line that troubles nobody goes `apart`."""
    weaker, shown = _weaker(files), []
    for file in files:
        less = bool(weaker & {file.path, file.was})
        if not (file.patch or file.left or less):
            named = f"{file.was} → {file.path}" if file.was else file.path
            apart.setdefault(SAME if file.state else MOVED, []).append(f"{named} ({file.state})" if file.state else named)
            continue
        risks = [*dict.fromkeys([*[LEFT] * bool(file.left), *_path_kinds.risks_of(file.path), *_path_kinds.risks_of(file.was), *[UNGUARDED] * bool(file.findings)])]
        file.group = _group(file)
        if file.left or file.group in (CODE, OTHER) and not LIGHT.issuperset(risks):
            file.group = CARE
        elif file.group in (OTHER, TESTS, DOCS) and less:
            file.group = WEAKER
        said = risks if file.group in (CARE, CODE, OTHER) and risks else [SAID[file.group]]
        file.why = ", ".join([*said, *[SAID[WEAKER]] * (less and file.group != WEAKER)])
        shown.append(file)
    return sorted(shown, key=lambda file: (file.group, file.why == SAID[OTHER], sum(map(len, file.patch)), file.path))


def _pieces(patch: list[str], room: int) -> Iterator[list[str]]:
    """The patch in pieces of at most `room` characters. One that begins inside a hunk says at which lines."""
    piece: list[str] = []
    left, old, new = room, 0, 0
    for line in patch:
        start = HUNK.match(line)
        if start:
            old, new = int(start[1]), int(start[2])
        size = _size(line)  # Its two quotes stand for the line break.
        if piece and size > left:
            yield piece
            piece, left = [] if start else [f"@@ -{old} +{new} @@ goes on"], room
        piece.append(line)
        left -= size
        if not start:
            old, new = old + (line[:1] != "+"), new + (line[:1] != "-")
    yield piece


def parts(files: list[File]) -> list[list[Piece]]:
    """As much in each as one answer holds. Only a file that is too long for one is divided."""
    found: list[list[Piece]] = []
    left = 0
    for file in files:
        own = 100 + sum(map(_size, (file.path, file.why, file.was, file.state, file.left, file.findings)))  # 100 for the names of the fields.
        pieces = list(_pieces(file.patch, ROOM - own))
        for number, patch in enumerate(pieces, 1):
            size = own + sum(map(_size, patch))
            if size > left:
                found.append([])
                left = ROOM
            found[-1].append(Piece(file, patch, number, len(pieces)))
            left -= size
    return found


def some(names: list[str]) -> str:
    """The first few, by the room that they take, and how many more there are."""
    most = 1
    while most < len(names) and _size(names[:most + 1]) <= 300:
        most += 1
    return _wording.some(names, most)


def not_shown(apart: dict[str, list[str]], first: list[Piece]) -> tuple[list[str], list[list[str]]]:
    """What the first part says of the files that are not shown, and all their names for parts of their own, where it has no room for them."""
    rows = {f"{_wording.plural(len(names), 'submodule' if why == MODULE else 'file')} {why}: ":
            sorted(names, key=lambda name: (not _path_kinds.risks_of(plain := name.partition(" (")[0]), not _whose_files.is_code(plain), name)) for why, names in apart.items()}
    short, full = ([why + told(names) for why, names in rows.items()] for told in (some, ", ".join))
    if short == full or _size([piece.shown() for piece in first]) + _size(full) <= ROOM:
        return full, []
    found: list[dict[str, list[str]]] = []
    left = 0
    for why, names in rows.items():
        for name in names:
            if _size(name) > left:
                found.append({})
                left = ROOM
            found[-1].setdefault(why, []).append(name)
            left -= _size(name)
    return short, [[why + ", ".join(names) for why, names in part.items()] for part in found]


def plan(found: list[list[Piece]], names: int) -> list[str]:
    """What comes in which part, such as `2-4: code, 40 files`, and in how many after them the names of all files that are not shown."""
    rows: dict[int, list[tuple[int, File]]] = defaultdict(list)
    for number, part in enumerate(found, 1):
        for piece in part:
            rows[piece.file.group].append((number, piece.file))
    said = []
    for group, held in rows.items():
        first, last = held[0][0], held[-1][0]
        why = SAID.get(group) or ", ".join(dict.fromkeys(risk for _, file in held for risk in file.why.split(", ")))
        said.append(f"{first}{f'-{last}' if last > first else ''}: {why}, {_wording.plural(len({file.path for _, file in held}), 'file')}")
    if names:
        said.append(f"{len(found) + 1}{f'-{len(found) + names}' if names > 1 else ''}: the names of all files that are not shown")
    return said
