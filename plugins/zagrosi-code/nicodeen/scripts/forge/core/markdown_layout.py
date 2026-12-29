"""Lay Markdown out line by line as CommonMark does: fences, headings, lists, quotes, code spans and comments.

`visible_markdown` is a text without its comments; `markdown_lines` tells which block each line belongs to.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Sequence
from functools import lru_cache
from typing import NamedTuple

# CommonMark's line endings: a lone carriage return ends a line too.
LINE_ENDING = re.compile(r"\r\n|\r|\n")
LIST_MARKER = re.compile(r" *(?:[-+*]|\d{1,9}[.)])(?= |$)")
QUOTE_MARKER = re.compile(r" {0,3}> ?")
# Three or more of one of `*`, `-` and `_`, with only spaces or tabs between, make a thematic break before they make
# list markers; a line of `=`s or `-`s alone under a paragraph's text underlines a setext heading before either.
THEMATIC_BREAK = re.compile(r" {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*")
SETEXT_UNDERLINE = re.compile(r" {0,3}(?:=+|-+)[ \t]*")

ATX_HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t](.*))?")

LINE_BREAK = re.compile(r"[\r\n]")

DEEPEST = 100  # Lists in one another, beyond which a marker is plain text: GitHub, too, reads no more of them on a line.


def markdown_fence_opening(line: str) -> tuple[str, int, str] | None:
    match = re.fullmatch(r" {0,3}(`{3,}|~{3,})([^\r\n]*)", line.rstrip("\r\n"))
    # CommonMark: a backtick fence's info string has no backticks, so "```x```" is inline code.
    if not match or match.group(1)[0] == "`" and "`" in match.group(2):
        return None
    marker = match.group(1)
    info = match.group(2).strip()
    language = info.split(maxsplit=1)[0].casefold() if info else ""
    return marker[0], len(marker), language


def markdown_fence_closes(line: str, marker: str, minimum: int) -> bool:
    return bool(re.fullmatch(rf" {{0,3}}{re.escape(marker)}{{{minimum},}}[ \t]*", line.rstrip("\r\n")))


def atx_heading(line: str) -> tuple[int, str] | None:
    """A heading's level and title as CommonMark reads it: up to three spaces, one to six `#`s, then a space, a tab or
    the line's end, so four spaces make indented code. The title drops a closing run of `#`s that follows a space or
    a tab. None for any other line."""
    match = ATX_HEADING.fullmatch(line.rstrip("\r\n"))
    if not match:
        return None
    title = (match[2] or "").strip(" \t")
    opened = title.rstrip("#")
    if not opened or opened[-1] in " \t":
        title = opened.rstrip(" \t")
    return len(match[1]), title


def markdown_visible_lines(text: str) -> tuple[list[str], list[tuple[str, int]]]:
    """`text`'s lines with HTML comments, fenced code and indented code blanked, so neither disabled text nor an
    example forms or joins structure, and each comment or fence that never closes, as `_layout` reads
    them."""
    removed, code_lines, unclosed, _ = _layout(text)
    lines = LINE_ENDING.split(_blank_spans(text, removed))
    return ["" if index in code_lines else line for index, line in enumerate(lines)], unclosed


def code_span_end(text: str, run: str, position: int, next_line: int, containers: Sequence[int] = ()) -> int | None:
    """Where the code span opened by the backtick `run` closes, searching from `position`, or None.

    The span stays in its paragraph: a later line from `next_line` through the closing run's whole line that
    `_ends_span` finds inside the open `containers` ends it first; a line that only starts with backticks, like
    "```x```", does not.
    """
    close = re.compile(rf"(?<!`){run}(?!`)").search(text, position)
    if not close:
        return None
    if close.start() < next_line:  # closes on the opener's own line, so no later line can end the paragraph
        return close.end()
    line_end = LINE_BREAK.search(text, close.end())
    last = line_end.start() if line_end else len(text)
    for line, starts in _ending_lines(text).items():
        at = bisect_left(starts, next_line)
        if at < len(starts) and starts[at] < last and _ends_span(line, containers):
            return None
    return close.end()


@lru_cache(maxsize=1)
def _ending_lines(text: str) -> dict[str, list[int]]:
    """Where the lines of `text` start that `_ends_span` finds inside some containers. Inside which, only the spaces and
    quote markers in front of a line decide, and whether nothing, a block or an underline follows them: lines alike in
    that go by one of their kind, so that many code spans that never close do not read the whole text for each."""
    found: dict[str, list[int]] = {}
    start = 0
    for row, whole in zip(text.splitlines(), text.splitlines(keepends=True)):
        expanded = row.expandtabs(4)
        said = expanded.lstrip(" >")
        kind = "" if not said.strip() else "#" if _ends_span(said, (0,)) else "=" if _ends_span(said, ()) else None
        if kind is not None:
            found.setdefault(expanded[:len(expanded) - len(said)] + kind, []).append(start)
        start += len(whole)
    return found


def line_indent(line: str) -> int:
    """The columns of space that start `line`, with tabs reaching stops four columns apart."""
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip(" "))


def list_item_content(expanded: str) -> int | None:
    """The content column of the list item whose marker starts the tab-expanded `expanded`, or None, as for a
    thematic break such as `* * *`: one to four spaces after the marker lead to the content; otherwise, or when
    nothing follows it, one column past the marker."""
    if THEMATIC_BREAK.fullmatch(expanded) or not (marker := LIST_MARKER.match(expanded)):
        return None
    rest = expanded[marker.end():]
    gap = len(rest) - len(rest.lstrip(" "))
    return marker.end() + (gap if gap <= 4 and rest.strip() else 1)


# Containers are listed outermost first: 0 stands for a block quote, and a list item for the columns its content
# starts past the text of the container around it.
def _continued(expanded: str, containers: Sequence[int]) -> tuple[int, str]:
    """How many of the open `containers` the tab-expanded line `expanded` continues, and its text inside them. A block
    quote continues at its marker, which the text loses with one optional space after it; a list item continues at a
    blank line or one indented as far as its content, which the text loses."""
    for depth, width in enumerate(containers):
        if not width:
            if not (marker := QUOTE_MARKER.match(expanded)):
                return depth, expanded
            expanded = expanded[marker.end():]
        elif expanded.strip() and line_indent(expanded) < width:
            return depth, expanded
        else:
            expanded = expanded[width:]
    return len(containers), expanded


def opened_containers(content: str, room: int = DEEPEST) -> tuple[list[int], str]:
    """The containers whose markers start the tab-expanded `content`, outermost first, and its text inside them: a
    block quote's marker, or a list item's indented less than four columns while fewer than `room` are open."""
    opened: list[int] = []
    while True:
        if marker := QUOTE_MARKER.match(content):
            opened.append(0)
            content = content[marker.end():]
        elif len(opened) < room and line_indent(content) < 4 and (column := list_item_content(content)) is not None:
            opened.append(column)
            content = content[column:]
        else:
            return opened, content


def _starts_block(content: str) -> bool:
    """Whether the text `content` starts a block, which ends a paragraph instead of continuing it lazily."""
    return not content.strip() or line_indent(content) < 4 and bool(
        opened_containers(content, 1)[0] or THEMATIC_BREAK.fullmatch(content) or markdown_fence_opening(content)
        or atx_heading(content) or content.lstrip(" ").startswith("<!--"))


def _starts_code(text: str, opened: Sequence[int], last: str) -> bool:
    """Whether `text`, left inside its containers, is indented code: four columns in anywhere but inside a paragraph,
    which `last` names as "text", even on the line whose markers `opened` its quote or item."""
    return (bool(opened) or last != "text") and line_indent(text) >= 4


def _ends_span(expanded: str, containers: Sequence[int]) -> bool:
    """Whether the tab-expanded line `expanded`, read inside the open `containers`, ends the paragraph a code span
    sits in: a blank line, a fence opener, a heading or a thematic break does, and so does a setext underline inside
    all of them, which makes the paragraph a heading."""
    depth, content = _continued(expanded, containers)
    return not content.strip() or bool(
        markdown_fence_opening(content) or atx_heading(content) or THEMATIC_BREAK.fullmatch(content)
        or depth == len(containers) and SETEXT_UNDERLINE.fullmatch(content))


class Line(NamedTuple):
    kind: str  # blank, code, fence, heading, break or text; a setext underline makes the text above it a heading.
    kept: int  # How many of the containers open above it is written inside.
    opened: tuple[int, ...]  # The containers its markers start.
    text: str  # What it shows inside them, comments left out.
    lazy: bool  # Whether it continues a paragraph in containers it is written outside of, which stay open.


def _layout(text: str) -> tuple[list[tuple[int, int]], set[int], list[tuple[str, int]], list[Line]]:
    """Read `text` line by line as Markdown lays out its blocks: the spans of its HTML comments, the indexes of its
    fenced and indented code lines, each comment or fence that never closes, which runs to the end as Markdown
    renders it, by kind and the index of its opening line, and the lines themselves.

    Each line is read once inside the block quotes and list items it continues or opens, and every block is found in
    the text left inside them: a blank line, a fence, indented code, a heading, a thematic break or a paragraph's
    text, where a setext underline comes before a thematic break and a thematic break before a list marker. Only a
    paragraph continues lazily on a line outside its containers; any other such line ends them, and a fence in them
    with them. A fence opens only at a line that starts outside comments and code spans, and closes only at a line
    of its own character, at least as long, with nothing after it. Indented code starts four columns in anywhere but
    inside a paragraph, even at a container's marker. Nothing in code, or after an odd run of backslashes, opens a
    comment or a code span, and a line that opens with a comment is measured for indented code without it."""
    removed: list[tuple[int, int]] = []
    code_lines: set[int] = set()
    unclosed: list[tuple[str, int]] = []
    lines: list[Line] = []
    containers: list[int] = []  # the open block quotes and list items
    fence, fenced, opened = None, 0, 0  # the open fence, how many containers hold it, and the line it opened at
    last = "blank"  # what the line before held inside its containers: blank, code, fence, heading, break or text
    start = skip = 0  # `skip`: where the comment or code span the scan is in ends
    for index, line in enumerate(LINE_ENDING.split(text)):
        end = start + len(line)
        following = ending.end() if (ending := LINE_ENDING.match(text, end)) else end
        expanded = line.expandtabs(4)
        depth, content = _continued(expanded, containers)
        if fence and depth < fenced:
            fence = None  # the line leaves a container the fence sits in, which ends both
        new: list[int] = []
        kind = "text"
        lazy = not fence and skip <= start and depth < len(containers) and last == "text" and not _starts_block(content)
        if fence:
            kind = "fence"
            if markdown_fence_closes(content, *fence):
                fence = None
        elif skip <= start and not lazy:
            # The line starts outside comments and code spans and continues no paragraph lazily, so it closes the
            # containers it leaves and opens those its markers start, unless it underlines the paragraph above.
            if depth == len(containers) and last == "text" and SETEXT_UNDERLINE.fullmatch(content):
                kind = "heading"
            else:
                new, content = opened_containers(content, DEEPEST - depth)
                containers = [*containers[:depth], *new]
                if not content.strip():
                    kind = "blank"
                elif _starts_code(content, new, last):
                    kind = "code"
                elif opening := markdown_fence_opening(content):
                    fence, fenced, opened, kind = opening[:2], len(containers), index, "fence"
                elif THEMATIC_BREAK.fullmatch(content):
                    kind = "break"
        inside = content
        if kind == "text":
            for token in re.finditer(r"<!--|`+", line):
                position = start + token.start()
                if position < skip:
                    continue
                escape_start = position
                while escape_start and text[escape_start - 1] == "\\":
                    escape_start -= 1
                if (position - escape_start) % 2:
                    continue
                if token[0] == "<!--":
                    close = text.find("-->", position + 4)
                    if close < 0:
                        unclosed.append(("comment", index))
                    skip = len(text) if close < 0 else close + 3
                    removed.append((position, skip))
                elif (close := code_span_end(text, token[0], start + token.end(), following, containers)) is not None:
                    skip = close
            overlapping = []
            for low, high in reversed(removed):
                if high <= start:
                    break
                overlapping.insert(0, (max(low, start) - start, min(high, end) - start))
            visible = _blank_spans(line, overlapping)
            inside = visible.expandtabs(4)[len(expanded) - len(content):]
            if not inside.strip():
                kind = "blank"
            elif _starts_code(inside, new, last):
                kind = "code"
            elif atx_heading(inside):
                kind = "heading"
        if kind in ("code", "fence"):
            code_lines.add(index)
        lines.append(Line(kind, depth if lazy else len(containers) - len(new), tuple(new), inside, lazy))
        last = kind
        start = following
    if fence:
        unclosed.append(("fence", opened))
    return removed, code_lines, unclosed, lines


def markdown_lines(text: str) -> list[Line]:
    """Each line as Markdown lays out its blocks, to read which block it belongs to."""
    return _layout(text)[3]


def _blank_spans(text: str, spans: list[tuple[int, int]]) -> str:
    """`text` with every character but line endings in the ordered, disjoint `spans` made a space."""
    parts = []
    previous = 0
    for start, end in spans:
        parts.extend((text[previous:start], re.sub(r"[^\r\n]", " ", text[start:end])))
        previous = end
    return "".join(parts) + text[previous:]


def visible_markdown(text: str) -> str:
    """Remove HTML comments without treating code or escaped openers as comments."""
    return _blank_spans(text, _layout(text)[0]) if "<!--" in text else text
