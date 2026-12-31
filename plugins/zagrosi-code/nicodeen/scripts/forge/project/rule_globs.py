"""Match a rule's `paths` globs against files and folders of the project."""

from __future__ import annotations

import fnmatch
import re


def pattern_problem(pattern: str) -> str | None:
    """Why a `paths` entry is not a repository-relative glob, or None."""
    body = pattern.removeprefix("!")
    if not body:
        return "is a bare '!'" if pattern else "is empty"
    if "\\" in body:
        return "holds a backslash"
    if body.startswith(("/", "~")) or re.match(r"[A-Za-z]:", body):
        return "is absolute"
    if any(segment in ("", ".", "..") for segment in body.split("/")):
        return "has an empty, '.' or '..' segment"
    return None


def is_wild(segment: str) -> bool:
    return "*" in segment or "?" in segment


def _named(part: str, segment: str) -> bool:
    # fnmatch reads `[` as a character class; here it is literal.
    return fnmatch.fnmatchcase(part, segment.replace("[", "[[]"))


def glob_match(pattern: str, path: str) -> bool:
    """Whether a relative path matches a glob: `*` and `?` stay within a segment, a whole `**` segment spans any
    number of segments (at least one when it ends the pattern), and a pattern without wildcards also covers its
    subtree. Segments match one at a time, so no pattern backtracks exponentially."""
    segments, parts = pattern.split("/"), path.split("/")
    if not any(is_wild(segment) for segment in segments):
        return parts[:len(segments)] == segments
    # reached[n]: the segments read so far match the path's first n segments.
    reached = [True] + [False] * len(parts)
    for index, segment in enumerate(segments):
        if True not in reached:
            return False
        if segment == "**":
            if index == len(segments) - 1:
                return True in reached[:-1]
            start = reached.index(True)
            reached = [position >= start for position in range(len(reached))]
            continue
        reached = [False] + [reached[position] and _named(part, segment) for position, part in enumerate(parts)]
    return reached[-1]


def _skipped(segments: list[str], positions: set[int]) -> set[int]:
    """The positions, with those past each `**` that matches no segment."""
    found = set(positions)
    for position, segment in enumerate(segments):
        if position in found and segment == "**":
            found.add(position + 1)
    return found


def _any_name(segment: str) -> bool:
    """Whether a segment matches every name, as `*`s and at most one `?` do, `**` among them, since no name is empty."""
    return set(segment) <= {"*", "?"} and "*" in segment and segment.count("?") <= 1


def _covering(segments: list[str]) -> range:
    """The positions from which the remaining segments match every path of one or more segments: one or more `**`s,
    optionally followed by one final segment that matches any name, as a final `**` or that segment takes one."""
    if not _any_name(segments[-1]):
        return range(0)
    end = len(segments) - (segments[-1] != "**")
    start = end
    while start and segments[start - 1] == "**":
        start -= 1
    return range(start, end)


def glob_reaches(pattern: str, path: str, *, folder: bool, every: bool) -> bool:
    """Whether a glob matches a file, as `glob_match` reads it, or a folder: one path under it, or with `every`
    each path under it. After the folder's segments some pattern segments must remain, and for `every` they must be
    one or more `**`s, optionally followed by one final segment that matches any name, as in `**` or `**/*`; a pattern
    without wildcards covers its subtree, so it reads as one ending in `**`. Each way the segments line up with the
    folder's is judged alone, so a pattern that covers a folder only through several, such as `**/*/*` for `src`,
    does not cover it."""
    if not folder:
        return glob_match(pattern, path)
    segments = pattern.split("/")
    if not any(is_wild(segment) for segment in segments):
        segments.append("**")
    # positions: the next pattern segment for each way the segments read so far match the folder's.
    positions = _skipped(segments, {0})
    for part in path.split("/"):
        positions = _skipped(segments, {position + (segments[position] != "**") for position in positions
                                        if position < len(segments)
                                        and (segments[position] == "**" or _named(part, segments[position]))})
    reach = _covering(segments) if every else range(len(segments))
    return any(position in reach for position in positions)
