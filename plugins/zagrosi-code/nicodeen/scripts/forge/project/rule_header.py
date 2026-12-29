"""Read the YAML header of a rule file or ADR: mappings, lists and quoted text, as those files use them."""

from __future__ import annotations

import json
import re
from typing import Any

MAX_DEPTH = 32


class SourceError(ValueError):
    """A source file nicodeen cannot read as a rule source; its rules are skipped."""


def _closing_quote(text: str, start: int) -> int:
    """The index of the quote that closes the value opened at `start`, or -1: inside double quotes a backslash
    escapes the next character, and inside single quotes `''` stands for one quote."""
    quote, index = text[start], start + 1
    while index < len(text):
        if (quote == '"' and text[index] == "\\") or (quote == "'" and text[index:index + 2] == "''"):
            index += 2
        elif text[index] == quote:
            return index
        else:
            index += 1
    return -1


def _strip_comment(line: str) -> str:
    index = 0
    while index < len(line):
        char = line[index]
        if char in "\"'" and (index == 0 or line[index - 1] in " \t[,:-"):
            close = _closing_quote(line, index)
            if close < 0:
                return line
            index = close
        elif char == "#" and (index == 0 or line[index - 1] in " \t"):
            return line[:index]
        index += 1
    return line


def _scalar(text: str) -> Any:
    text = text.strip()
    if not text or text in ("~", "null", "Null", "NULL"):
        return None
    if text[0] == '"':
        try:
            value = json.loads(text)
        except ValueError as error:
            raise SourceError(f"has a double-quoted value the header subset does not read: {text}") from error
        return value
    if text[0] == "'":
        if len(text) < 2 or not text.endswith("'") or re.search(r"(?<!')'(?!')", text[1:-1]):
            raise SourceError(f"has an unterminated quoted value: {text}")
        return text[1:-1].replace("''", "'")
    if text[0] == "[":
        if not text.endswith("]"):
            raise SourceError(f"has an unterminated flow list: {text}")
        return [_scalar(item) for item in _flow_items(text[1:-1])]
    if text[0] in "{&*!|>%@`" or text.startswith(("- ", "? ")):
        raise SourceError(f"uses YAML the header subset does not read: {text}")
    return text


def _flow_items(text: str) -> list[str]:
    items, start, index = [], 0, 0
    while index < len(text):
        char = text[index]
        if char in "\"'":
            index = _closing_quote(text, index)
            if index < 0:
                raise SourceError("has an unterminated quoted value")
        elif char in "[]{}":
            raise SourceError("nests a flow collection")
        elif char == ",":
            items.append(text[start:index])
            start = index + 1
        index += 1
    items.append(text[start:])
    if items == [""]:
        return []
    if any(not item.strip() for item in items):
        raise SourceError("has an empty flow list item")
    return items


def parse_yaml(text: str) -> Any:
    """Block mappings and lists of plain or quoted scalars, flow lists of scalars and comments; SourceError else."""
    rows = []
    for number, raw in enumerate(text.split("\n"), 1):
        line = _strip_comment(raw).rstrip()
        if not line.strip():
            continue
        stripped = line.lstrip(" ")
        if stripped.startswith("\t"):
            raise SourceError(f"indents line {number} with a tab")
        rows.append((len(line) - len(stripped), stripped))
    if not rows:
        return {}
    value, index = _block(rows, 0, rows[0][0], 0)
    if index != len(rows):
        raise SourceError("has inconsistent indentation")
    return value


def _block(rows: list[tuple[int, str]], index: int, indent: int, depth: int) -> tuple[Any, int]:
    if depth > MAX_DEPTH:
        raise SourceError(f"nests deeper than {MAX_DEPTH} levels")
    if rows[index][1] == "-" or rows[index][1].startswith("- "):
        items = []
        while index < len(rows) and rows[index][0] == indent and (rows[index][1] == "-" or rows[index][1].startswith("- ")):
            item = rows[index][1][1:].strip()
            index += 1
            if item:
                if re.match(r"[^\"'\[]*:(?:\s|$)", item):
                    raise SourceError("puts a mapping in a list")
                items.append(_scalar(item))
            elif index < len(rows) and rows[index][0] > indent:
                value, index = _block(rows, index, rows[index][0], depth + 1)
                items.append(value)
            else:
                items.append(None)
        return items, index
    mapping: dict[str, Any] = {}
    while index < len(rows) and rows[index][0] == indent:
        key, separator, rest = rows[index][1].partition(":")
        key = key.strip()
        if not separator or not re.fullmatch(r"[A-Za-z0-9_][\w.-]*", key) or (rest and rest[0] not in " \t"):
            raise SourceError(f"has a line the header subset does not read: {rows[index][1]}")
        if key in mapping:
            raise SourceError(f"repeats the key {key}")
        index += 1
        if rest.strip():
            mapping[key] = _scalar(rest)
        elif index < len(rows) and (rows[index][0] > indent or (rows[index][0] == indent and (
                rows[index][1] == "-" or rows[index][1].startswith("- ")))):
            mapping[key], index = _block(rows, index, rows[index][0], depth + 1)
        else:
            mapping[key] = None
    return mapping, index


def front_matter(text: str) -> tuple[Any, str, int]:
    """The YAML header, the text after it and the number of lines it spans; ({}, text, 0) without a header."""
    if not text.startswith("---\n"):
        return {}, text, 0
    lines = text.split("\n")
    for index in range(1, len(lines)):
        if lines[index].rstrip() in ("---", "..."):
            return parse_yaml("\n".join(lines[1:index])), "\n".join(lines[index + 1:]), index + 1
    raise SourceError("opens a YAML header it never closes")
