"""Read Markdown as plans and briefs write it: its sections, headings, fences and tables, requirement IDs and word counts.

`markdown_layout` tells which lines are code, comments or quotes; `plan_blocks` reads nicodeen's own marked blocks.
"""

from __future__ import annotations

import re

from . import policy as _policy
from .markdown_layout import atx_heading, markdown_fence_closes, markdown_fence_opening


def word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def contains_any(text: str, terms: list[str]) -> bool:
    haystack = text.lower()
    return any(term.lower() in haystack for term in terms)


def requirement_ids(text: str) -> list[str]:
    return sorted(set(_policy.REQ_ID_RE.findall(text)))


def markdown_h2_sections(text: str) -> list[tuple[str, str]]:
    lines = text.splitlines(keepends=True)
    headings: list[tuple[int, str]] = []
    active_fence: tuple[str, int] | None = None
    for index, line in enumerate(lines):
        if active_fence:
            if markdown_fence_closes(line, *active_fence):
                active_fence = None
            continue
        opening = markdown_fence_opening(line)
        if opening:
            active_fence = opening[:2]
            continue
        heading = atx_heading(line)
        if heading and heading[0] == 2:
            headings.append((index, heading[1]))

    sections: list[tuple[str, str]] = []
    for index, (line_number, title) in enumerate(headings):
        end = headings[index + 1][0] if index + 1 < len(headings) else len(lines)
        sections.append((title, "".join(lines[line_number + 1 : end])))
    return sections


def largest_part(text: str) -> tuple[str, int] | None:
    """Name the largest of two or more parts: the first heading level used twice, else paragraphs."""
    lines = text.splitlines(keepends=True)
    starts: dict[str, list[int]] = {"##": [], "###": [], "": []}
    fence: tuple[str, int] | None = None
    comment = False
    blank = True
    for index, line in enumerate(lines):
        if fence:
            fence = None if markdown_fence_closes(line, *fence) else fence
            continue
        if comment:
            comment, blank = "-->" not in line, True
            continue
        opens_comment = line.lstrip().startswith("<!--")
        if line.strip() and (blank or opens_comment):
            starts[""].append(index)
        if opens_comment:
            # A comment block, such as PROJECT_CONFIG, is a paragraph of its own, even without blank lines around it.
            comment, blank = "-->" not in line.lstrip()[4:], True
            continue
        blank = not line.strip()
        if opening := markdown_fence_opening(line):
            fence = opening[:2]
        elif (heading := atx_heading(line)) and heading[0] in (2, 3):
            starts["#" * heading[0]].append(index)
    # A heading level splits the text only when it repeats; a lone `##` over several `###` would name nearly all of it.
    headings = next((level for level in (starts["##"], starts["###"]) if len(level) > 1), [])
    marks = headings or starts[""]
    parts = [(f"the text before `{lines[marks[0]].strip()}`", word_count("".join(lines[:marks[0]])))] if headings else []
    for start, end in zip(marks, [*marks[1:], len(lines)]):
        first = lines[start].strip()
        if not headings and len(first) > 40:
            first = first[:40].rsplit(" ", 1)[0].rstrip(" .,;:") + "..."
        name = f"`{first}`" if headings else f'the paragraph starting "{first}"'
        parts.append((name, word_count("".join(lines[start:end]))))
    parts = [part for part in parts if part[1]]
    return max(parts, key=lambda part: part[1]) if len(parts) > 1 else None


def split_markdown_fences_with_closure(
    text: str,
) -> tuple[list[tuple[str, list[str], bool]], list[str]]:
    blocks: list[tuple[str, list[str], bool]] = []
    plain_lines: list[str] = []
    active_fence: tuple[str, int, str] | None = None
    block_lines: list[str] = []
    for line in text.splitlines():
        if active_fence:
            marker, minimum, language = active_fence
            if markdown_fence_closes(line, marker, minimum):
                blocks.append((language, block_lines, True))
                active_fence = None
                block_lines = []
            else:
                block_lines.append(line)
            continue
        opening = markdown_fence_opening(line)
        if opening:
            active_fence = opening
        else:
            plain_lines.append(line)
    if active_fence:
        blocks.append((active_fence[2], block_lines, False))
    return blocks, plain_lines


def markdown_headings(text: str) -> list[str]:
    return [heading[1] for line in text.splitlines() if (heading := atx_heading(line))]


def markdown_tables(text: str) -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
                continue
            current.append(cells)
        else:
            if current:
                tables.append(current)
                current = []
    if current:
        tables.append(current)
    return tables


def table_has_columns(tables: list[list[list[str]]], required: list[str]) -> bool:
    required_lower = [item.lower() for item in required]
    for table in tables:
        if not table:
            continue
        header = [cell.lower() for cell in table[0]]
        if all(item in header for item in required_lower):
            return True
    return False
