"""Find new functions that nothing calls, and new code that stands somewhere else already."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from pathlib import PurePosixPath

from ..core import recognize_tests as _recognize_tests
from ..core import tool_files as _tool_files
from ..core import wording as _wording
from ..testing import changed_sources as _changed_sources
from . import integrity as _integrity
from .changed_file import HASH, MAX_LINE, Changed, Finding, family, shipped_lines, split_lines
from .whose_files import MIGRATIONS, Others

DEFINITIONS = {
    ".py": re.compile(r"^(?:async )?def (\w+)\("),
    ".js": re.compile(r"^(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(\w+)\s*[(<]"
                      r"|^(?:export\s+)?const\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)\s*(?::[^=]+)?|\w+\s*)=>"),
    ".go": re.compile(r"^func (\w+)[(\[]"),
    ".rs": re.compile(r"^(?:pub(?:\([^)]*\))?\s+)?(?:const\s+|async\s+|unsafe\s+)*fn (\w+)"),
    ".php": re.compile(r"^function (\w+)\("),
    ".kt": re.compile(r"^(?:\w+\s+)*fun (?:<[^>]+>\s*)?(\w+)\("),
    ".swift": re.compile(r"^(?:\w+\s+)*func (\w+)[(<]"),
}
# Functions that only their own file can reach by the way they are written; exported and public ones may have callers elsewhere.
PRIVATE = {
    ".py": re.compile(r"(?:async )?def (_[a-z]\w*)\("),
    ".js": re.compile(r"[ \t]*(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*[(<]"
                      r"|[ \t]*(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=\s*(?:async\s+)?(?:function\b|(?:\([^)]*\)\s*(?::[^=]+)?|[\w$]+\s*)=>)"),
}
CONTINUED = re.compile(r"(?:[=(,:?&|+\[@]|=>|\b(?:return|new|default|await))$")  # A line whose statement goes on, so the next one declares nothing.
# Names a framework or a convention gives to one function per file.
SHARED = frozenset("""action command config default delete destroy down downgrade error execute generate_metadata generatemetadata
    generatestaticparams getserversideprops getstaticpaths getstaticprops handle handler headers layout links loader loading main meta
    middleware options patch process register render route setup shouldrevalidate start teardown upgrade validate""".split())
# One source built for several module systems.
BUILDS = re.compile(r"(?:^|(?<=[/._-]))(?:lib|dist|build)?[-_.]?(?:cjs|mjs|esm\d*|es\d*|esnext|umd|iife|commonjs)(?=[/._-]|$)|\.[cm]?js$", re.IGNORECASE)
WINDOW_CHARACTERS = 160
IMPORT = re.compile(r"^(?:import|from|export \* from|use|using|require|#include|package|@import)\b|^\}? from ['\"]")


def telling_lines(lines: list[str], suffix: str) -> list[tuple[int, str]]:
    """The lines that say something, with their numbers: no blanks, comments, imports, bare brackets or lines of data."""
    marks = "#" if suffix in HASH else ("//", "/*", "{/*", "* ")
    kept = []
    for number, text in enumerate(lines, 1):
        text = " ".join(text.split()) if len(text) <= MAX_LINE else ""
        if re.search(r"\w{2}", text) and not text.startswith(marks) and not IMPORT.match(text):
            kept.append((number, text))
    return kept


def _windows(lines: list[tuple[int, str]], length: int, firsts: set[str] | None = None) -> Iterator[tuple[int, str]]:
    """The blocks of `length` lines that are varied enough to count, or only those that open with one of `firsts`."""
    for index in range(len(lines) - length + 1):
        if firsts is None or lines[index][1] in firsts:
            block = [text for _, text in lines[index:index + length]]
            if sum(map(len, block)) >= WINDOW_CHARACTERS and len(set(block)) > length // 2:
                yield index, "\n".join(block)


def _body(lines: list[str], number: int) -> set[str]:
    """The words a function at the left margin uses, up to the next line at the margin."""
    end = next((at for at in range(number, len(lines)) if lines[at][:1].strip()), len(lines))
    return set(re.findall(r"[^\W\d]\w+", "\n".join(lines[number - 1:end])))


def _alike(one: set[str], other: set[str]) -> bool:
    return len(one & other) >= 6 and len(one & other) * 2 >= len(one | other)


def unused_functions(files: list[Changed], texts: dict[str, bytes]) -> Iterator[Finding]:
    """New functions that only their own file can reach, whose name stands nowhere else in the project."""
    held: dict[str, list[tuple[Changed, int]]] = {}
    for file in files:
        if not (private := PRIVATE.get(family(file.suffix))) or file.suffix == ".pyi":
            continue
        # A name put together from pieces, as in `globals()["_read_" + kind]`, has callers no search finds.
        pieces = tuple(set(re.findall(r"[\"'`](\w+_)[\"'`{%$]", "\n".join(file.lines))))
        for number in file.added:
            if not (match := private.match(file.line(number))) or not file.bare(number).strip():
                continue
            above = next((text for at in range(number - 1, 0, -1) if (text := file.bare(at).strip())), "")
            # A decorator can take several lines, and only the first one shows it.
            opening = next((text for at in range(number - 1, 0, -1) if re.match(r"[^\s)\]}]", text := file.bare(at))), "") if file.suffix == ".py" else ""
            name = next(group for group in match.groups() if group)
            if not (CONTINUED.search(above) or opening.startswith("@") or name.startswith(pieces)):
                held.setdefault(name, []).append((file, number))
    seen = Counter(word for data in texts.values() for word in re.findall(r"[\w$]+", data.decode("utf-8", "replace")) if word in held) if held else {}
    for name, places in held.items():
        if seen[name] == 1:
            yield Finding("unused", places[0][0].path, places[0][1], places[0][0].line(places[0][1]))


def repeated_code(files: list[Changed], texts: dict[str, bytes], length: int, others: Others) -> Iterator[Finding]:
    """New blocks of `length` lines or more that match code somewhere else, and new functions whose name another file already defines."""
    changed = {file.path: (file, set(file.added)) for file in files}
    sources: dict[str, list[tuple[int, str]]] = {}
    named: dict[tuple[str, str], list[tuple[str, int, set[str]]]] = {}
    for name, data in texts.items():
        suffix = PurePosixPath(name).suffix.lower()
        if (suffix not in _integrity.CODE_SUFFIXES or suffix == ".pyi" or name in others or MIGRATIONS.search(name) or _recognize_tests.is_test_path(name)
                or _tool_files.in_tool_folder(name) or _changed_sources.GENERATED.search(data[:2000])):
            continue
        text = split_lines(data)
        text = text[:shipped_lines(text)] if suffix == ".rs" else text
        sources[name] = telling_lines(text, suffix)
        definition = DEFINITIONS.get(family(suffix))
        for number, line in enumerate(text, 1) if definition else ():
            if match := definition.match(line):
                function = next(group for group in match.groups() if group)
                if len(function) > 5 and not function.startswith(("_", "pytest_")) and function.lower() not in SHARED:
                    named.setdefault((family(suffix), function.replace("_", "").lower()), []).append((name, number, _body(text, number)))
    firsts = {lines[at][1] for path, (_, added) in changed.items() for lines in [sources.get(path, [])] for at, _ in _windows(lines, length) if lines[at][0] in added}
    index: dict[str, list[tuple[str, int]]] = {}
    for name, lines in sources.items():
        for at, block in _windows(lines, length, firsts):
            index.setdefault(block, []).append((name, at))
    told: set[tuple[str, int]] = set()
    for path, (file, added) in changed.items():
        lines, end = sources.get(path, []), 0
        for at, block in _windows(lines, length):
            if at < end or not all(number in added for number, _ in lines[at:at + length]):
                continue
            other = next((place for place in index[block] if (abs(place[1] - at) >= length if place[0] == path else not _twins(place[0], path))), None)
            if other is None or (path, at) in told:
                continue
            size = length
            theirs = sources[other[0]]
            while (at + size < len(lines) and other[1] + size < len(theirs) and lines[at + size][1] == theirs[other[1] + size][1]
                   and lines[at + size][0] in added):
                size += 1
            end = at + size
            told.update((other[0], other[1] + step) for step in range(size))
            yield Finding("repeats", path, lines[at][0], f"lines {lines[at][0]}-{lines[end - 1][0]} match "
                          f"{other[0]}:{theirs[other[1]][0]}-{theirs[other[1] + size - 1][0]}")
    paired: set[tuple[str, int]] = set()
    for places in named.values():
        for path, number, body in places:
            if path in changed and number in changed[path][1] and (path, number) not in paired:
                other = next((place for place in places if place[0] != path and not _twins(place[0], path) and _alike(body, place[2])), None)
                if other:
                    paired.add(other[:2])
                    yield Finding("repeats", path, number, f"{_wording.brief(changed[path][0].line(number), 80)} is also defined in {other[0]}:{other[1]}")


def _twins(one: str, other: str) -> bool:
    """Whether two paths differ only in the module system one source was built for."""
    return BUILDS.sub("", one) == BUILDS.sub("", other)
