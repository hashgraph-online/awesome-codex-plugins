"""What a check says before a step and after it: whether it fails for the same reason, where that began, and what it calls deprecated now."""

from __future__ import annotations

import re

from ..core import wording as _wording

COLOR = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRATCH = re.compile(r"/tmp/|/var/folders/|\\Temp\\", re.IGNORECASE)
PLACE = re.compile(r"\s*(?:at\s|File \")")  # A line of a stack: other versions of a package get to the same error another way.
# What differs from one run of a check to the next, although it says the same: when it ran, how long it took, which worker did it, and how far that was.
PASSING = re.compile(r"0x[0-9a-f]+|\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b|\d{4}-\d\d-\d\d(?:[T_ ][\d:.,_-]+Z?)?|\b\d{1,2}:\d\d:\d\d(?:[.,]\d+)?(?: ?[AP]M)?|"
                     r"\b\d+(?:\.\d+)?\s?(?:ms|µs|ns|s|m|h|secs?|seconds?|mins?|minutes?)\b|\[gw\d+\]|\[\s*\d+%\]", re.IGNORECASE)
# What a new version of a package or a mended file changes in it: versions, the names of built files, and where a line stands.
MOVING = re.compile(r"\bv?\d+(?:\.\d+)+(?:[-+][\w.]+)?(?!\d)|\b(?=[a-f]*\d)[0-9a-f]{7,}\b|\(\d+(?:,\s?\d+)?\)|\b\d+:\d+(?:-\d+(?::\d+)?)?\b|:\d+(?::\d+)?\b|\bline \d+", re.IGNORECASE)
NUMBER = re.compile(r"(?<![\w.\[-])\d+(?![\w.\]-])")  # Not that of `TS2345` or of the case `[3]`, which are names.
FAULTS = r"(?:errors?|problems?|failures?|failed|failing|fatal)"
COUNT = re.compile(rf"(?<![\w.\[-])(\d{{1,9}}) (?:[a-z]+ )?{FAULTS}\b|\b{FAULTS}\s?[:=]\s?(\d{{1,9}})\b", re.IGNORECASE)
DEPRECATED = re.compile("deprecat", re.IGNORECASE)
TELLING = re.compile(r"error|fail|cannot|can't|could not|not found|unable|undefined|unresolved|missing|exception|panic|invalid|unexpected|problem|refused|denied|[✕✖✗✘×❌●]", re.IGNORECASE)

Signs = dict[str, list]  # By what a line says without what may differ each time: how often it stands there, the most faults that it counts, and the first such line.


def _lines(said: str) -> Signs:
    """Every line but those of a stack."""
    found: Signs = {}
    for line in said.splitlines():
        bare = COLOR.sub("", line)
        words = [word for word in bare.split() if not SCRATCH.search(word)]
        text = NUMBER.sub("#", " ".join(MOVING.sub(" ", PASSING.sub(" ", " ".join(words))).split()))
        if text and not PLACE.match(bare):
            row = found.setdefault(text, [0, 0, " ".join(bare.split())[:500]])
            row[0] += 1
            row[1] = max([row[1], *(int(match[1] or match[2]) for match in COUNT.finditer(bare))])
    return found


def signs(said: str) -> Signs:
    """The lines that say what is wrong; where none does, every line."""
    found = _lines(said)
    return {text: row for text, row in found.items() if TELLING.search(text)} or found


def first(found: Signs) -> list[str]:
    """Where a failure began, which the end of a long output no longer shows: the first lines that say what is wrong."""
    return [row[2] for text, row in found.items() if TELLING.search(text)][:3]


def deprecated(said: str) -> dict[str, str]:
    """The lines that call something deprecated, by what they say without what may differ each time."""
    return {text: row[2] for text, row in _lines(said).items() if DEPRECATED.search(text)}


def differs(before: Signs, now: Signs, *, cut: bool) -> str:
    """What a check that fails says now and did not before, in words; `cut` where the start of its output is lost, which may have held some of it."""
    if before and (not now or any(map(TELLING.search, before)) and not any(map(TELLING.search, now))):
        return "no longer says what is wrong"
    names = list(now)
    start = next((at for at, text in enumerate(names) if text in before), 0) if cut else 0
    new = [text for text in names[start:] if text not in before or now[text][1] > before[text][1] or now[text][0] > before[text][0] and not cut]
    return f"names something new now: {_wording.brief(now[new[0]][2], 200)}" + (f" (and {len(new) - 1} more)" if len(new) > 1 else "") if new else ""
