"""Read a project's rules where they are kept: lessons, ADRs, `.actual/rules` and `.nicodeen/rules` files.

A rule is a dict: `id`, `level` (MUST, MUST NOT, SHOULD, SHOULD NOT, or None when advisory), `title`, `text`,
`source` (a target-relative path), `line`, `root` (a target-relative folder, "" for the whole target, or None when
the rule is unscoped) and `paths` (globs relative to the root; `!` excludes). Nothing here writes a source.
"""

from __future__ import annotations

import codecs
import re
from collections import Counter
from pathlib import Path
from typing import Any

from ..core import markdown_layout as _markdown_layout
from ..core import storage as _storage
from .rule_globs import is_wild, pattern_problem
from .rule_header import SourceError, front_matter

ADR_FOLDERS = ("docs/adr", "doc/adr", "docs/decisions")
# The templates ADR tools keep beside the records, by lowercase file stem: `template`, or `adr-template` or
# `decision-template` and their variants such as `adr-template-minimal`, also after a number. A record about
# templates still governs.
TEMPLATE = re.compile(r"(?:\d+[-_.])?(?:template|(?:adr|decision)[-_.]template(?:[-_.].*)?)")
RULE_FOLDER = ".actual/rules"
# The rule files nicodeen writes, as project does for the architecture a brief settles; read as RULE_FOLDER's are.
OWN_RULE_FOLDER = ".nicodeen/rules"
MAX_BYTES = 256 * 1024
DECISION_CHARS = 500
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
# DEC-005: statuses that keep an ADR or rule file from governing win over those that let it govern.
# adr-tools spells a supersession "Superceded".
RETIRED = frozenset({"superseded", "superceded", "deprecated", "rejected", "withdrawn", "obsolete", "abandoned",
                     "retired", "proposed", "draft"})
GOVERNING = frozenset({"accepted", "active", "approved", "adopted"})
# Captures run to the end of the line and are trimmed in Python, so a long line never backtracks.
STATUS_LINE = re.compile(r"[ \t]*(?:[-*+][ \t]+)?(?:\*\*|__)?status(?:\*\*|__)?[ \t]*:(?:\*\*|__)?(.*)", re.IGNORECASE)
DECISION_HEADING = re.compile(r"decision(?:[ \t]+outcome)?", re.IGNORECASE)
STATUS_HEADING = re.compile("status", re.IGNORECASE)
NUMBERING = re.compile(r"^(?:adr[-_ ]?\d+|\d+)[ \t]*[.:)-]?[ \t]*", re.IGNORECASE)
# A rule item may sit at any depth; any other list item, numbered ones included, warns unless it is nested in the
# last top-level item.
RULE_ITEM = re.compile(r"^[ \t]*[-*][ \t]+\*\*(?P<id>[^*\s]+)\*\*[ \t]+"
                       r"(?P<level>must[ \t]+not|must|should[ \t]+not|should)[ \t]*:[ \t]*(?P<text>\S.*)$",
                       re.IGNORECASE)
# A status may link the record that replaced it, whose title can name any state; group 1 is the link's text. No part
# reaches past another bracket or parenthesis, so a run of unclosed ones never rescans the line.
LINK = re.compile(r"!?\[([^\[\]\n]*)\](?:\((?:[^()\n]|\([^()\n]*\))*\)|\[[^\[\]\n]*\])")


# Reading ----------------------------------------------------------------------------------------------------------

def _linked(target_dir: Path, relative: str) -> bool:
    """Whether the file, or a folder between it and the target, is a symbolic link."""
    path = target_dir
    for part in relative.split("/"):
        path = path / part
        if path.is_symlink():
            return True
    return False


def read_source(target_dir: Path, relative: str) -> str:
    """A source's text without a byte order mark and with LF endings; SourceError when it cannot be read safely."""
    if _linked(target_dir, relative):
        raise SourceError("is reached through a symbolic link")
    path = target_dir / relative
    try:
        if path.stat().st_size > MAX_BYTES:
            raise SourceError(f"is over {MAX_BYTES // 1024} KiB")
        data = path.read_bytes()
    except OSError as error:
        raise SourceError(f"cannot be read: {error.strerror or error}") from error
    try:
        text = data.removeprefix(codecs.BOM_UTF8).decode("utf-8")
    except UnicodeDecodeError as error:
        raise SourceError("is not UTF-8 text") from error
    return text.replace("\r\n", "\n")


def _markdown_files(target_dir: Path, folder: str) -> list[str]:
    """The `*.md` files directly in a folder, by name; SourceError when it is linked or cannot be listed."""
    directory = target_dir / folder
    try:
        if not _storage.looked_up(directory).is_dir():
            return []
        if _linked(target_dir, folder):
            raise SourceError("is reached through a symbolic link")
        return sorted(f"{folder}/{path.name}" for path in directory.iterdir()
                      if path.name.lower().endswith(".md") and (path.is_file() or path.is_symlink()))
    except OSError as error:
        raise SourceError(f"cannot be read: {error.strerror or error}") from error


# Sources ----------------------------------------------------------------------------------------------------------

def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.casefold()))


def _standing(relative: str, status: Any) -> tuple[bool, str | None]:
    """Whether a status lets its file govern, with a warning when it does not and is not plainly retired: a missing
    status counts as active, and one naming a retired state never governs. Only the status's own words count, never
    those of a link in it, unless it has no words but links, as a badge has: then their text states it."""
    if status is None or not str(status).strip():
        return True, None
    text = str(status)
    words = _words(LINK.sub(" ", text)) or _words(" ".join(LINK.findall(text)))
    if words & GOVERNING and not words & RETIRED:
        return True, None
    if words & RETIRED and not words & GOVERNING:
        return False, None
    reason = "which names a retired state beside an accepted one" if words & RETIRED else "neither accepted nor active"
    return False, f"{relative} has status {str(status).strip()!r}, {reason}; it does not govern."


def visible_lines(source: str, text: str, offset: int = 0) -> tuple[list[str], list[str]]:
    """`text`'s lines with comments, fenced code and indented code blanked, as `markdown_visible_lines` gives them,
    and a warning naming a comment or fence that never closes, as nothing after it counts; `offset` is the count of
    lines before `text` in `source`."""
    lines, unclosed = _markdown_layout.markdown_visible_lines(text)
    return lines, [f"{source} line {offset + index + 1} opens a {kind} that never closes, so nothing after it counts."
                   for kind, index in unclosed]


def _section(lines: list[str], title: re.Pattern[str]) -> str:
    """The text under the first level-two heading whose title matches, up to the next heading of level one or two."""
    collected: list[str] | None = None
    for line in lines:
        heading = _markdown_layout.atx_heading(line)
        if heading and heading[0] <= 2:
            if collected is not None:
                break
            if heading[0] == 2 and title.fullmatch(heading[1]):
                collected = []
            continue
        if collected is not None:
            collected.append(line)
    return "\n".join(collected or [])


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    return (cut.rsplit(" ", 1)[0] if " " in cut else cut) + "…"


def _header_value(header: dict[str, Any], name: str) -> Any:
    """The first front-matter value that is not null under a key that case-folds to `name`, or None."""
    return next((value for key, value in header.items() if key.casefold() == name and value is not None), None)


def _adr_status(header: dict[str, Any], lines: list[str]) -> Any:
    if (status := _header_value(header, "status")) is not None:
        return status
    for line in lines:
        heading = _markdown_layout.atx_heading(line)
        if heading and heading[0] >= 2:
            break
        if (match := STATUS_LINE.match(line)) and match[1].strip(" \t"):
            return match[1].strip(" \t")
    return " ".join(_section(lines, STATUS_HEADING).strip().split("\n\n")[0].split()) or None


def _decision_record(relative: str) -> bool:
    """Whether a file in an ADR folder may be a record rather than a README or index."""
    return relative.rsplit("/", 1)[-1].casefold() not in ("readme.md", "index.md")


def _template(relative: str) -> bool:
    return TEMPLATE.fullmatch(_stem(relative).casefold()) is not None


def _template_note(target_dir: Path, relative: str) -> str | None:
    """A warning when a file named as a template states a status that would let a record govern, as it may be one."""
    try:
        header, body, offset = front_matter(read_source(target_dir, relative))
    except SourceError:
        return None  # placeholders, such as MADR's `date: {YYYY-MM-DD}`, need not parse in a real template
    status = _adr_status(header, visible_lines(relative, body, offset)[0]) if isinstance(header, dict) else None
    if status is None or not str(status).strip() or not _standing(relative, status)[0]:
        return None
    return (f"{relative} is named as a template, so it is skipped, though its status {str(status).strip()!r} "
            "would let it govern; rename it if it is a record.")


def _stem(relative: str) -> str:
    return relative.rsplit("/", 1)[-1][:-3]


def _number(relative: str) -> str | None:
    """An ADR file name's leading digits."""
    digits = re.match(r"\d+", _stem(relative))
    return digits[0] if digits else None


def _adr_id(relative: str, numbered: bool) -> str:
    """`ADR-` and the file's number when no other ADR shares it, else `ADR-` and its name as id characters."""
    if numbered:
        return f"ADR-{_number(relative)}"
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", _stem(relative)).strip("-")[:60]
    if not name:
        raise SourceError("has a file name without ASCII letters or digits to make its id")
    return f"ADR-{name}"


def _adr(target_dir: Path, relative: str, numbered: bool) -> tuple[dict[str, Any] | None, list[str]]:
    """One governing ADR as a MUST rule, or None, with the warnings its status or text deserves. The rule is
    unscoped unless the front matter lists `paths:`, globs from the target root."""
    header, body, offset = front_matter(read_source(target_dir, relative))
    if not isinstance(header, dict):
        raise SourceError("has a YAML header that is not a mapping")
    lines, warnings = visible_lines(relative, body, offset)
    governing, warning = _standing(relative, _adr_status(header, lines))
    # A comment or fence hiding the status leaves it missing, which governs; after a retiring status, it hides
    # nothing that counts, its paths included.
    if not governing:
        return None, [warning] if warning else []
    paths = _paths(_header_value(header, "paths"), "paths")
    stem = _stem(relative)
    found = next(((index, heading[1]) for index, line in enumerate(lines)
                  if (heading := _markdown_layout.atx_heading(line)) and heading[0] == 1), None)
    title = NUMBERING.sub("", found[1]).strip() if found else ""
    title = title or NUMBERING.sub("", stem).replace("-", " ").replace("_", " ").strip() or stem
    decision = _section(lines, DECISION_HEADING) or "\n".join(lines[found[0] + 1:] if found else lines)
    decision = _clip(decision, DECISION_CHARS)
    return {"id": _adr_id(relative, numbered), "level": "MUST", "title": title,
            "text": f"{title}: {decision}" if decision else title, "source": relative,
            "line": offset + (found[0] if found else 0) + 1, "root": "" if paths else None, "paths": paths}, warnings


def _root(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise SourceError("has a metadata.scope.root that is not text")
    folder = value.strip()
    root = folder.rstrip("/") or folder  # A slash-only root is absolute, even without a folder name.
    if root in ("", "."):
        return ""
    if root.startswith("!") or is_wild(root) or pattern_problem(root):
        raise SourceError(f"has a bad metadata.scope.root {value!r}")
    return root


def _paths(value: Any, key: str = "metadata.scope.paths") -> list[str]:
    if value is None:
        return []
    items = [value] if isinstance(value, str) else value
    if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
        raise SourceError(f"has {key} that are not a list of globs")
    for item in items:
        if problem := pattern_problem(item.strip()):
            raise SourceError(f"has a path {item!r} that {problem}")
    return [item.strip() for item in items]


def _rule_file(target_dir: Path, relative: str) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """A rule file's rules, or None when its status does not let it govern, with the warnings it deserves."""
    header, body, offset = front_matter(read_source(target_dir, relative))
    metadata = header.get("metadata") if isinstance(header, dict) else None
    if not isinstance(header, dict) or not isinstance(metadata or {}, dict):
        raise SourceError("has a header without a metadata mapping")
    metadata = metadata or {}
    scope, actual = metadata.get("scope") or {}, metadata.get("actual") or {}
    if not isinstance(scope, dict) or not isinstance(actual, dict):
        raise SourceError("has a metadata.scope or metadata.actual that is not a mapping")
    root, paths = _root(scope.get("root")), _paths(scope.get("paths"))
    governing, warning = _standing(relative, actual.get("status"))
    if not governing:
        return None, [warning] if warning else []
    rules: list[dict[str, Any]] = []
    lines, warnings = visible_lines(relative, body, offset)
    current: dict[str, Any] | None = None
    in_rules = False
    top: int | None = None  # the content column of the last list item at the top of the Rules section
    for index, line in enumerate(lines):
        number = offset + index + 1
        heading = _markdown_layout.atx_heading(line)
        if heading:
            current = top = None
            if heading[0] <= 3:
                in_rules = heading[0] == 3 and heading[1].casefold() == "rules"
            continue
        if not in_rules:
            continue
        expanded = line.expandtabs(4)
        indent, column = _markdown_layout.line_indent(expanded), _markdown_layout.list_item_content(expanded)
        nested = top is not None and indent >= top
        match, quoted = RULE_ITEM.match(line), _markdown_layout.opened_containers(expanded)[0]
        # The Markdown reader's list items; four columns in, a marker is code or a paragraph's text.
        if match or (column is not None and indent <= 3 and not nested):
            if not nested:
                top = column
            if match and ID.fullmatch(match["id"]):
                current = {"id": match["id"], "level": " ".join(match["level"].upper().split()),
                           "title": match["text"].strip(), "text": match["text"].strip(), "source": relative,
                           "line": number, "root": root, "paths": paths}
                rules.append(current)
            else:
                current = None
                warnings.append(f"{relative} line {number} is not a `- **ID** LEVEL: statement` rule; it is skipped.")
        elif not nested and quoted[:1] == [0] and any(quoted):
            current = top = None  # a block quote ends the list, and an item quoted in it is no rule
            warnings.append(f"{relative} line {number} is a list item in a block quote, so it is no rule; it is "
                            "skipped.")
        elif current is not None and line[:1] in " \t" and line.strip():
            current["text"] = current["title"] = f"{current['text']} {line.strip()}"
        else:
            current = None
            if line[:1] not in " \t" and line.strip():
                top = None  # text at the margin ends the list
    return rules, warnings


def scan(target_dir: Path) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Governing rules in source order (lessons, rule files, ADRs, nicodeen's rule files), why any source or rule was
    skipped, and those warnings that name text which may hold a rule but was not read: a rule file, ADR or folder
    that cannot be read, a comment or fence in one that never closes, a list item under Rules that yields no rule,
    or a rule skipped for a repeated id. A status that does not govern and a template's name are read, not missed,
    and the lessons reader's warnings stay out, as no lessons file written before rule fields may start failing the
    rules gate."""
    from . import lessons

    rules, warnings = lessons.rules(target_dir)
    lesson_count = len(rules)
    unread: list[str] = []

    def skip(*notes: str) -> None:
        warnings.extend(notes)
        unread.extend(notes)

    def listed(folder: str) -> list[str]:
        try:
            return _markdown_files(target_dir, folder)
        except SourceError as error:
            skip(f"{folder} is skipped: it {error}.")
            return []

    def rule_files(folder: str) -> None:
        for relative in listed(folder):
            try:
                found, notes = _rule_file(target_dir, relative)
            except SourceError as error:
                skip(f"{relative} is skipped: it {error}.")
                continue
            # A file whose status does not let it govern is read no further, so its note drops nothing.
            if found is None:
                warnings.extend(notes)
            else:
                rules.extend(found)
                skip(*notes)

    rule_files(RULE_FOLDER)
    records = [relative for folder in ADR_FOLDERS for relative in listed(folder) if _decision_record(relative)]
    templates = [relative for relative in records if _template(relative)]
    adrs = [relative for relative in records if relative not in templates]
    warnings.extend(note for relative in templates if (note := _template_note(target_dir, relative)))
    # Date-named ADRs can share a number, so those fall back to their names.
    numbers = Counter(_number(relative) for relative in adrs)
    for relative in adrs:
        number = _number(relative)
        try:
            rule, notes = _adr(target_dir, relative, number is not None and numbers[number] == 1)
        except SourceError as error:
            skip(f"{relative} is skipped: it {error}.")
            continue
        if rule is None:
            warnings.extend(notes)
        else:
            rules.append(rule)
            skip(*notes)
    rule_files(OWN_RULE_FOLDER)
    # A rule nicodeen wrote never hides one from a file nicodeen only reads, and a lesson never hides either: on a
    # shared id the later source is the one skipped.
    owners: dict[str, str] = {}
    skipped: set[int] = set()
    for index in (*range(lesson_count, len(rules)), *range(lesson_count)):
        rule = rules[index]
        if rule["id"] is None:
            continue
        if rule["id"] in owners:
            skipped.add(index)
            skip(f"{rule['source']} line {rule['line']} repeats the id {rule['id']} of {owners[rule['id']]}; it is "
                 "skipped.")
        else:
            owners[rule["id"]] = rule["source"]
    return [rule for index, rule in enumerate(rules) if index not in skipped], warnings, unread


def load(target_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Governing rules in source order (lessons, rule files, ADRs, nicodeen's rule files) and why any source or rule
    was skipped."""
    rules, warnings, _ = scan(target_dir)
    return rules, warnings
