"""What shell text consists of once it is read: words, commands, pipelines and subshells, before anything is expanded."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

NESTING_LIMIT = 8
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DEFAULTING = re.compile(r"\$\{([A-Za-z_]\w*)(::?=|=)")  # `${NAME=…}`, `${NAME:=…}` and zsh's `${NAME::=…}`.
CASE_ENDS = (";;", ";&", ";;&")  # `;&` runs the next branch too; `;;&` tests its pattern.


class GuardError(Exception):
    """A call no rule can judge; the guard denies it rather than guess."""


class ParseError(ValueError):
    """Shell text the parser cannot read; the caller then splits it on blanks and operators."""


@dataclass
class Word:
    """A word before expansion, as (kind, value) parts: lit (quoted or escaped text), raw (unquoted text, where
    globs, braces and a leading ~ apply), var (a quoted variable name), uvar (an unquoted one, whose value splits
    at blanks and globs), sub and usub (a nested script whose output fills the word, quoted or not), block (a
    nested script whose value no rule knows) and dyn (text only running it would expand).
    `span` is where it stands in the text the hook received, when it stands there whole; `splits` is whether its
    expansions or wildcards may make several words of it; `listed` is whether a PowerShell comma joins it to the
    word before as one more element of that argument."""
    parts: list[tuple[str, Any]] = field(default_factory=list)
    span: tuple[int, int] | None = field(default=None, compare=False)
    splits: bool = field(default=True, compare=False)
    listed: bool = field(default=False, compare=False)

    def scripts(self) -> Iterator[list]:
        yield from (value for kind, value in self.parts if kind in ("sub", "usub", "block"))

    def plain(self) -> str | None:
        """The text of a word without expansions."""
        if all(kind in ("lit", "raw") for kind, _ in self.parts):
            return "".join(value for _, value in self.parts)
        return None


@dataclass
class Command:
    """One simple command as it is written: its words, its redirections as (operator, target) and its input."""
    words: list[Word]
    redirects: list[tuple[str, Word]]
    dialect: str
    stdin: Word | None = None  # A here-document or here-string.
    nested: list[list] = field(default_factory=list)  # Scripts an unquoted here-document's expansions run.
    stdin_expands: bool = False  # The here-document's body holds text the shell expands before the command reads it.
    called: bool = False  # PowerShell's call operator `&` runs it.

    def _all_words(self) -> tuple[Word, ...]:
        return (*self.words, *(target for _, target in self.redirects), *((self.stdin,) if self.stdin else ()))

    def scripts(self) -> Iterator[list]:
        for word in self._all_words():
            yield from word.scripts()
        yield from self.nested

    def defaulted(self) -> set[tuple[str, str]]:
        """The variables its expansions may assign as they expand, such as `${NAME:=…}`, with the operator."""
        return {found for word in self._all_words() for kind, value in word.parts
                if kind == "dyn" and isinstance(value, str) for found in _DEFAULTING.findall(value)}


class Pipeline(list):
    """Commands joined by pipes. `operator` follows it: `&&` or `||`, after which the next runs only if this one
    succeeds or fails, `&`, which runs it in the background, or None. `keywords` are the POSIX words read before
    it that open, split or close a compound command whose body may not run, such as `then`, `do` or `}`; a `)`
    starts a case branch and `;;`, `;&` or `;;&` ends one. `certain` is False for text no parser read, whose
    operators stay unknown, `negated` True when `!` inverts its status, and `coprocess` True when `coproc` runs it
    beside the shell, which goes on at once with status 0."""

    def __init__(self, commands: Iterable = (), operator: str | None = None, keywords: Iterable[str] = (),
                 certain: bool = True, negated: bool = False, coprocess: bool = False):
        super().__init__(commands)
        self.operator, self.keywords, self.certain, self.negated = operator, tuple(keywords), certain, negated
        self.coprocess = coprocess

    @property
    def chained(self) -> bool:
        """`&&` follows and neither `!` nor `coproc` cuts it off, so the commands after it run only if it succeeds."""
        return self.operator == "&&" and not self.negated and not self.coprocess

    def __eq__(self, other: object) -> bool:
        return (isinstance(other, Pipeline) and list.__eq__(self, other) is True
                and (self.operator, self.keywords, self.certain, self.negated, self.coprocess)
                == (other.operator, other.keywords, other.certain, other.negated, other.coprocess))


@dataclass
class Group:
    """A subshell: directory and variable changes inside do not last."""
    body: list


def merged_parts(parts: list[tuple[str, Any]]) -> list[tuple[str, Any]]:
    """A word's parts with neighbors of one plain kind joined."""
    merged: list[tuple[str, Any]] = []
    for kind, value in parts:
        if merged and kind in ("lit", "raw") and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + value)
        else:
            merged.append((kind, value))
    return merged


class Parser:
    """What the parsers of POSIX shells, PowerShell and cmd.exe share: nesting, balanced brackets, a word's place."""
    dialect = ""
    BREAK = frozenset()

    def __init__(self, text: str, depth: int, spans: bool = False, start: int = 0, ansi_c: bool = True):
        """`spans` when `text` is the hook's own command, so each word records where it stands; `start` is where
        reading begins; `ansi_c` whether the shell surely reads `$'…'` quotes, which dash, one sh, doesn't."""
        self.text, self.pos, self.depth, self.spans, self.ansi_c = text, start, depth, spans, ansi_c
        self.complete: tuple[list, int] = ([], start)  # The pipelines of the whole lines read so far, and their end.

    def _word(self) -> Word:
        start = self.pos
        word = self._read_word()
        if self.spans:
            word.span = (start, self.pos)
        return word

    def _read_word(self) -> Word:
        raise NotImplementedError

    def _nested(self, closer: str) -> list:
        self.depth += 1
        if self.depth > NESTING_LIMIT:
            raise GuardError(f"commands nest deeper than {NESTING_LIMIT} levels")
        try:
            return self.parse(closer)
        finally:
            self.depth -= 1

    def _match(self, index: int, opener: str, closer: str) -> int:
        """The index of the closer that balances the opener at `index`, skipping quoted text."""
        level, quote = 0, ""
        while index < len(self.text):
            char = self.text[index]
            if quote:
                if char == quote:
                    quote = ""
                elif char == "\\" and quote == '"':
                    index += 1
            elif char in "'\"":
                quote = char
            elif char == "\\":
                index += 1
            elif char == opener:
                level += 1
            elif char == closer:
                level -= 1
                if level == 0:
                    return index
            index += 1
        raise ParseError(f"no closing {closer}")

    def parse(self, closer: str | None = None) -> list:
        raise NotImplementedError


def read_assignment(word: Word) -> tuple[str, Word | None] | None:
    """`NAME=value` before a POSIX command: the name and the value's word, or None as the value of `NAME+=…`."""
    first = word.parts[0] if word.parts else ("", "")
    if first[0] != "raw" or not (match := re.match(r"([A-Za-z_]\w*)(\+?)=", first[1])):
        return None
    rest = word.parts[0][1][match.end():]
    return match[1], None if match[2] else Word(([("raw", rest)] if rest else []) + word.parts[1:])
