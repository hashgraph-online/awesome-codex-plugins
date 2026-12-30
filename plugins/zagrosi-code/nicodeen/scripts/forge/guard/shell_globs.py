"""Expand braces and match wildcards as bash does, brackets with POSIX classes and names starting with a dot included."""

from __future__ import annotations

import fnmatch
import glob
import re
from collections.abc import Iterator
from itertools import islice, product
from math import prod
from typing import Any

from .shell_words import GuardError, merged_parts

CANDIDATES = 64  # Values one word may take before it counts as unresolvable.

_CLASSES = {  # What each POSIX class matches in ASCII, as a bracket's body fnmatch reads, with no `/`, `\` or
    # `:`, which no file name holds and Windows paths split at.
    "alpha": "a-zA-Z", "upper": "A-Z", "lower": "a-z", "digit": "0-9", "xdigit": "0-9A-Fa-f", "alnum": "0-9A-Za-z",
    "word": "0-9A-Za-z_", "punct": '"-.;-@[-`{-~!', "graph": '"-~!', "print": " -~", "space": " \t\n\v\f\r",
    "blank": " \t", "cntrl": "\x01-\x1f\x7f"}
_LOCALE = "\x80-" + chr(0x10FFFF)  # What a locale may add past ASCII.
_ANY = "\x01-" + chr(0x10FFFF)
_BRACKET = re.compile(r"\[([!^]?)(\]?(?:\[(?::[^:\]\0]*:|=[^=\]\0]*=|\.[^.\]\0]*\.)\]|[^\]\0])*)\]")
_BRACKET_ITEM = re.compile(r"\[(?::([^:\]]*):|=([^=\]]*)=|\.([^.\]]*)\.)\]|(.)", re.DOTALL)


def wild(text: str) -> bool:
    return any(char in text for char in "*?[")


def _split_top(text: str, separator: str) -> list[str]:
    parts, level, start = [], 0, 0
    for index, char in enumerate(text):
        level += {"{": 1, "}": -1}.get(char, 0)
        if char == separator and level == 0:
            parts.append(text[start:index])
            start = index + 1
    return [*parts, text[start:]]


def braces(text: str) -> list[str]:
    """Bash brace expansion of comma lists, up to the first word too many; ranges and lone braces stay literal."""
    return [*islice(_expanded(text), CANDIDATES + 1)]


def _expanded(text: str) -> Iterator[str]:
    level, start = 0, -1
    for index, char in enumerate(text):
        if char == "{":
            start = index if level == 0 else start
            level += 1
        elif char == "}" and level:
            level -= 1
            if level == 0 and len(options := _split_top(text[start + 1:index], ",")) > 1:
                head, tail = text[:start], text[index + 1:]
                for option in options:
                    yield from _expanded(head + option + tail)
                return
    yield text


def brace_words(parts: list[tuple[str, Any]]) -> list[list[tuple[str, Any]]]:
    """A POSIX word's brace expansion across its parts, which bash runs before any other: quoted text and
    expansions stand whole inside each alternative."""
    if not any(kind == "raw" and "{" in value for kind, value in parts) or any(
            isinstance(value, str) and "\0" in value for _, value in parts):
        return [parts]
    template = "".join(value if kind == "raw" else f"\0{index}\0" for index, (kind, value) in enumerate(parts))
    found = []
    for option in braces(template):
        pieces = option.split("\0")
        found.append(merged_parts([parts[int(piece)] if position % 2 else ("raw", piece)
                                   for position, piece in enumerate(pieces) if position % 2 or piece]))
    return found


def bash_brackets(pattern: str) -> str:
    """A bash glob's bracket expressions as fnmatch reads them: one negated with `^` as with `!`, and a POSIX
    class, equivalence class or collating symbol as the characters it may match, ASCII ones exactly and, outside a
    negated bracket, any past ASCII a locale may add, so the guard matches at least what bash matches."""
    return "\0".join(map(_bash_brackets, pattern.split("\0")))  # None goes on past a NUL.


def _bash_brackets(pattern: str) -> str:
    out, index, last = [], 0, pattern.rfind("]")
    while index < len(pattern):
        if index > last or not (found := _BRACKET.match(pattern, index)):  # Else each `[` that stays open is read to the end.
            out.append(pattern[index])
            index += 1
            continue
        negated, body = bool(found[1]), ""
        for item in _BRACKET_ITEM.finditer(found[2]):
            name, same, symbol, char = item.groups()
            if char is not None:
                body += char
            elif name in _CLASSES:
                body += _CLASSES[name] + ("" if negated or name in ("digit", "xdigit") else _LOCALE)
            elif name is None and len(text := same if same is not None else symbol) == 1 and text not in "/\\:":
                body += text + ("" if negated else _LOCALE)
            elif not negated:  # An unknown class or a named symbol may match anything.
                body += _ANY
        out.append(f"[{'!' if negated else ''}{body}]" if body else "?")  # Excluding nothing matches anything.
        index = found.end()
    return "".join(out)


def _dot_parts(part: str) -> list[str]:
    """The names `.` and `..` a glob part matches in bash before 5.2, where later versions skip them: those it
    matches when it starts with a literal dot, as `.*`, `.?` and `.[.]` do."""
    if not part.startswith(".") or not any(char in part for char in "*?["):
        return []
    return [name for name in (".", "..") if fnmatch.fnmatchcase(name, part)]


def shell_glob(pattern: str, root_dir: str | None = None) -> Iterator[str]:
    """What a POSIX shell's glob matches: glob's matches, and those reached through a `.` or `..` that bash before
    5.2 matches for a part that starts with a literal dot, so `.[.]/x` may name `../x`."""
    yield from glob.iglob(pattern, root_dir=root_dir)
    parts = re.split(r"([\\/])", pattern)
    choices = [[part, *_dot_parts(part)] if index % 2 == 0 else [part] for index, part in enumerate(parts)]
    if prod(len(choice) for choice in choices) > CANDIDATES:
        raise GuardError("a glob holds more parts that may match . or .. than the guard reads")
    for picked in islice(product(*choices), 1, None):  # The first pick is the pattern itself.
        yield from glob.iglob("".join(picked), root_dir=root_dir)
