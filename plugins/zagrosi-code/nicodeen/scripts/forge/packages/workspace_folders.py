"""Which folders a workspace takes in: the patterns of npm, pnpm, yarn, bun and uv, each tried in one pass over a path."""

from __future__ import annotations

import fnmatch
import functools
import re
from collections.abc import Callable, Iterable

MOST, LONGEST = 200, 500  # Patterns of one workspace, once their braces are taken apart, and the characters of one.
Takes = Callable[[str], bool]


def _alternatives(text: str) -> list[str]:
    """`{apps,libs}/*` as `apps/*` and `libs/*`."""
    waiting, found = [text], []
    while waiting:
        text = waiting.pop()
        match = re.search(r"\{([^{}]*)\}", text)
        if match and len(waiting) + len(found) < MOST and len(text) <= LONGEST:
            waiting += [text[:match.start()] + part + text[match.end():] for part in match[1].split(",")]
        else:
            found.append(text)
    return found


@functools.lru_cache(maxsize=1024)
def _word(text: str) -> re.Pattern[str]:
    """One part of a path. Python's own translation never goes back behind a `*`, so a made-up pattern takes no time either."""
    return re.compile(fnmatch.translate(text))


def _fits(parts: list[str], words: list[str]) -> bool:
    """Whether a path fits a pattern, in which `**` stands for any number of folders, none included."""
    reached = {0}
    for word in words:
        if word == "**":
            reached = set(range(min(reached), len(parts) + 1))
        else:
            reached = {at + 1 for at in reached if at < len(parts) and _word(word).match(parts[at])}
        if not reached:
            return False
    return len(parts) in reached


def members(patterns: Iterable[str]) -> Takes:
    """What tells whether a workspace takes a folder in: `packages/*`, `{apps,libs}/**`, and `!apps/old` for one that it leaves out."""
    taken: list[list[str]] = []
    left: list[list[str]] = []
    for pattern in patterns:
        for text in _alternatives(pattern.strip().lstrip("!")):
            (left if pattern.strip().startswith("!") else taken).append([word for word in text.split("/") if word not in ("", ".")])
    if len(taken) + len(left) > MOST or any(len(word) > LONGEST for words in (*taken, *left) for word in words):
        raise ValueError("has more patterns for the folders of its workspace than anybody writes")

    def takes(folder: str) -> bool:
        parts = [part for part in folder.split("/") if part]
        return any(_fits(parts, words) for words in taken) and not any(_fits(parts, words) for words in left)
    return takes
