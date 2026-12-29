"""Small questions about a piece of a script: which way a condition picks, what a name is taken from, where a statement ends."""

from __future__ import annotations

import re

from .scanned_code import Code

BLANKS, WORD = re.compile(r"\s*"), re.compile(r"[\w$]+")
ASKED, ELSE = re.compile(r"\bif\s*(?P<open>\()"), re.compile(r"\s*else\b")
PICKS = re.compile(r"(?<!\?)\?(?![?.])|:")


def picked(flat: str) -> tuple[int, int] | None:
    """Where the `?` and the `:` stand of `asked ? one : other`."""
    asks = open_ = 0
    for mark in PICKS.finditer(flat):
        if mark[0] == "?":
            asks, open_ = asks if open_ else mark.start(), open_ + 1
        elif open_:
            open_ -= 1
            if not open_:
                return asks, mark.start()
    return None


def one_way(flat: str) -> int:
    """Where the one way of a condition ends that begins here, `next() : res.sendStatus(401)`."""
    open_ = 0
    for mark in PICKS.finditer(flat):
        open_ += 1 if mark[0] == "?" else -1
        if open_ < 0:
            return mark.start()
    return len(flat)


def prefixes(named: str) -> list[tuple[str, int]]:
    """`req.user.id`, `req.user` and `req`, each with where it ends in the code."""
    parts = [*WORD.finditer(named)]
    return [(".".join(part[0] for part in parts[:number]), parts[number - 1].end()) for number in range(len(parts), 0, -1)]


def statement(code: Code, at: int) -> tuple[int, int]:
    """Where the statement begins and ends that stands here, with the `else` of an `if`."""
    start = at = BLANKS.match(code.bare, at).end()
    asks = False
    while True:
        if asked := ASKED.match(code.bare, at):
            at, asks = BLANKS.match(code.bare, code.end(asked.start("open")) + 1).end(), True
            continue
        end = code.end(at) + 1 if code.bare.startswith("{", at) else code.until(at)
        end += code.bare.startswith(";", end)
        if not asks or not (other := ELSE.match(code.bare, end)):
            return start, end
        at = BLANKS.match(code.bare, other.end()).end()
