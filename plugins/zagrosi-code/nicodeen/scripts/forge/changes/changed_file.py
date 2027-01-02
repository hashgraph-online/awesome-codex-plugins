"""One changed file as the leftover rules read it: its new lines, their bare code, their comments and the strings that span lines."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import PurePosixPath
from typing import Any

from ..core import recognize_tests as _recognize_tests
from ..core import wording as _wording
from . import integrity as _integrity

MAX_LINE = 2000  # Characters past which a line is data or built code, which no rule reads.

HASH = frozenset({".py", ".pyi", ".rb", ".sh", ".bash", ".zsh", ".ex", ".exs"})
STYLES = frozenset({".css", ".scss", ".less"})
SLASH = (_integrity.CODE_SUFFIXES - HASH - {".lua", ".clj", ".erl"}) | STYLES
PYTHON = frozenset({".py", ".pyi"})

# What a file's strings and comments hold, so that a rule about code never reads them: `note` is a comment, `long` a string whose lines
# are not code either, and any other match keeps its quotes.
_LONG = r"(?P<long>(?:\b[rbfuRBFU]{1,2})?(?P<mark>\"\"\"|''')(?:\\.|(?!(?P=mark)).)*+(?P=mark))"
_DOUBLE, _SINGLE = r'"(?:\\.|[^"\\\n])*+"', r"'(?:\\.|[^'\\\n])*+'"
_SLASHED = r"(?P<note>(?<![:\\])//[^\n]*|(?<!\\)/\*(?:[^*]|\*(?!/))*+(?:\*/|\Z))"
_TICKED = r"(?P<long>`(?:\\.|[^`\\])*+`)"
_PATTERN = r"(?:(?<=[(,=:\[!&|?{};])|(?<=return))\s*/(?![/*>])(?:\\.|\[(?:\\.|[^\]\\\n])*+\]|[^/\\\[\n])++/"  # A regular expression.
LEXERS = {name: re.compile("|".join(tokens), re.DOTALL) for name, tokens in {
    "python": (r"(?P<note>#[^\n]*)", _LONG, _DOUBLE, _SINGLE), "shell": (r"(?P<note>(?<!\S)#(?!\{)[^\n]*)", _LONG, _DOUBLE, _SINGLE),
    "script": (_SLASHED, _TICKED, _PATTERN, _DOUBLE, _SINGLE), "go": (_SLASHED, _TICKED, _DOUBLE, r"'(?:\\[^\n']{1,10}|[^'\\\n])'"),
    # One character stands between single quotes, and `'a` alone names a lifetime in Rust.
    "slash": (_SLASHED, _LONG, _DOUBLE, r"'(?:\\[^\n']{1,10}|[^'\\\n])'")}.items()}
SCRIPTS = _integrity.JS_SUFFIXES | STYLES | {".php", ".dart", ".groovy"}

LEGAL = re.compile(r"\bcopyright\b|\bSPDX-|\blicen[cs]ed? under\b|\bpublic licen[cs]e\b|\bpermission is hereby granted\b|\ball rights reserved\b", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    kind: str
    path: str
    line: int | None
    text: str

    def as_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "path": self.path, "line": self.line, "text": _wording.brief(self.text, 200)}


@dataclass(frozen=True)
class Note:
    """The comment on one line: what it says, whether it fills the line, starts a sentence, and is documentation."""
    text: str
    whole: bool
    opens: bool
    documents: bool


@dataclass
class Changed:
    """One changed file: its lines now, which of them are new, what it said before, and why no rule reads it, if none does."""
    path: str
    status: str
    lines: list[str]
    added: list[int]
    removed: list[str]
    before: str
    unread: str | None = None

    def __post_init__(self) -> None:
        self.suffix = PurePosixPath(self.path).suffix.lower()
        self.test = _recognize_tests.is_test_path(self.path)
        self.code = self.suffix in HASH or self.suffix in SLASH
        self.awaits: dict[int, bool] = {}

    def line(self, number: int) -> str:
        text = self.lines[number - 1] if 0 < number <= len(self.lines) else ""
        return text if len(text) <= MAX_LINE else ""

    @cached_property
    def _lexed(self) -> tuple[list[str], dict[int, Note], set[int]]:
        return lex_lines([self.line(number) for number in range(1, len(self.lines) + 1)], self.suffix)

    def bare(self, number: int) -> str:
        """The line without its comments and what its strings hold, at the same columns."""
        return self._lexed[0][number - 1] if 0 < number <= len(self.lines) else ""

    def note(self, number: int) -> Note | None:
        return self._lexed[1].get(number)

    @cached_property
    def shipped(self) -> int:
        """The lines before the tests that a Rust file holds itself."""
        return shipped_lines(self.lines) if self.suffix == ".rs" else len(self.lines)

    def quoted(self, number: int) -> bool:
        """Whether the line is part of a string that spans lines, such as a docstring."""
        return number in self._lexed[2]

    @cached_property
    def legal(self) -> set[int]:
        """The lines of the comments that are a licence or say whose work the file is."""
        found, block = set(), []
        for number in range(1, len(self.lines) + 2):
            if (note := self.note(number)) and note.whole:
                block.append(note.text)
                continue
            if any(map(LEGAL.search, block)):
                found.update(range(number - len(block), number))
            block = []
        return found

    @cached_property
    def holders(self) -> list[int]:
        """For each line of code the nearest one above it that stands further left, or 0: the method of a statement, the class of a method.
        A closing bracket belongs to the line that opened it."""
        found, above = [0] * (len(self.lines) + 1), [(-1, 0)]
        for number, text in enumerate(self._lexed[0], 1):
            if text.strip():
                depth, closes = len(text) - len(text.lstrip()), text.lstrip()[0] in ")]}"
                while above[-1][0] >= depth + closes:
                    above.pop()
                found[number] = above[-1][1]
                if not closes:
                    above.append((depth, number))
        return found


def family(suffix: str) -> str:
    return ".js" if suffix in _integrity.JS_SUFFIXES else ".py" if suffix in PYTHON else suffix


def shipped_lines(lines: list[str]) -> int:
    return next((number for number, text in enumerate(lines) if text.startswith("#[cfg(test)]")
                 and any(re.match(r"(?:pub(?:\([^)]*\))? )?mod\b", below) for below in lines[number + 1:number + 4])), len(lines))


def lex_lines(lines: list[str], suffix: str) -> tuple[list[str], dict[int, Note], set[int]]:
    """Each line's bare code, the comment on it, and the lines inside long strings."""
    text, parts, held_notes, quoted = "\n".join(lines), [], [], set()
    at, number = 0, 1
    kind = "python" if suffix in PYTHON else "shell" if suffix in HASH else "script" if suffix in SCRIPTS else "go" if suffix == ".go" else "slash"
    for token in LEXERS[kind].finditer(text):
        number += text.count("\n", at, token.start())
        held = token[0]
        blank = re.sub(r"[^\n]", " ", held) if "\n" in held else " " * len(held)
        parts += [text[at:token.start()], blank if token.lastgroup else held[0] + blank[1:-1] + held[-1]]
        if token.lastgroup == "note":
            held_notes.append((number, held))
        elif token.lastgroup == "long":
            quoted.update(range(number, number + held.count("\n") + 1))
        at = token.end()
        number += held.count("\n")
    bare = ("".join(parts) + text[at:]).split("\n")
    notes: dict[int, Note] = {}
    for start, held in held_notes:
        if start == 1 and held.startswith("#!"):
            continue
        for number, piece in enumerate(held.split("\n"), start):
            said, before = piece.strip().lstrip("#/*!").rstrip("*/").strip(), notes.get(number - 1)
            whole = not bare[number - 1].strip(" \t{}")
            opens = not whole or before is None or not before.whole or not before.text or before.text[-1] in ".!?:"
            notes[number] = Note(said, whole, opens, held.startswith(("/**", "///", "//!")))
    return bare, notes, quoted


def split_lines(data: bytes) -> list[str]:
    """A file's lines as Git numbers them: only a newline ends one."""
    return [line.removesuffix("\r") for line in _integrity._lines(data.decode("utf-8", "replace"))]
