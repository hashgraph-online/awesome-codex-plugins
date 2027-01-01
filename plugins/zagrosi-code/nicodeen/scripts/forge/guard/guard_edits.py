"""What a file holds once an edit tool or a patch has changed it, and which hook settings that text has."""

from __future__ import annotations

import json
import re
from typing import Any

from .guard_context import Context
from .guard_files import HostSettings
from .shell_options import PATCH_FILES
from .shell_words import GuardError


def _hook_settings(text: str | None, toml: bool) -> dict[str, Any]:
    """The hook keys of a settings file: top-level keys and `[features]` keys naming hooks."""
    if text is None:
        return {}
    text = text.removeprefix("\ufeff")  # Hosts read a file with a byte order mark as one without.
    if toml:
        import tomllib
        document: Any = tomllib.loads(text)
    else:
        document = json.loads(text)
    if not isinstance(document, dict):
        raise ValueError("the file does not hold an object")
    found = {key: value for key, value in document.items() if "hook" in key.lower()}
    if isinstance(features := document.get("features"), dict):
        found["features"] = {key: value for key, value in features.items() if "hook" in key.lower()}
    return found


def changes_hooks(old: str | None, new: str | None, guarded: HostSettings) -> bool:
    return _hook_settings(old, guarded.toml) != _hook_settings(new, guarded.toml)


def current_text(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def _straight(text: str) -> str:
    return text.translate(str.maketrans("‘’“”", "''\"\""))


def _edited(text: str | None, edits: list[tuple[str, str, bool]]) -> str | None:
    """A file after Claude's string edits; the host rejects edits that do not apply, leaving it as it was."""
    original = text
    for old, new, every in edits:
        if old == "":
            if text is not None:
                return original
            text = new
            continue
        if text is None:
            return original
        if old not in text and (start := _straight(text).find(_straight(old))) >= 0:
            old = text[start:start + len(old)]  # The host matches curly quotes as straight ones, then edits as written.
        count = text.count(old)
        if count == 0 or (count > 1 and not every):
            return original
        text = text.replace(old, new) if every else text.replace(old, new, 1)
    return text


def _patch(patch: str) -> list[tuple[str, str, str | None, list]]:
    """Codex patch operations as (kind, path, move target, hunks); a hunk is (context, old, new, end of file)."""
    lines = [line.removesuffix("\r") for line in patch.strip().split("\n")]
    if not lines or lines[0].strip() != "*** Begin Patch" or lines[-1].strip() != "*** End Patch":
        raise ValueError("the patch lacks its Begin Patch and End Patch lines")
    operations: list[tuple[str, str, str | None, list]] = []
    for line in lines[1:-1]:
        if match := re.match(r"\*\*\* (Add|Delete|Update) File: (.+)", line):
            operations.append((match[1], match[2].strip(), None, []))
        elif match := re.match(r"\*\*\* Move to: (.+)", line):
            if not operations or operations[-1][0] != "Update":
                raise ValueError("Move to follows no Update File")
            kind, path, _, hunks = operations[-1]
            operations[-1] = (kind, path, match[1].strip(), hunks)
        elif not operations:
            raise ValueError(f"unexpected patch line {line!r}")
        elif operations[-1][0] == "Add":
            if not line.startswith("+"):
                raise ValueError(f"an added file's line does not start with +: {line!r}")
            operations[-1][3].append(line[1:])
        elif line.startswith("@@"):
            operations[-1][3].append([line[2:].strip(), [], [], False])
        elif line.strip() == "*** End of File" and operations[-1][3]:
            operations[-1][3][-1][3] = True
        elif line[:1] in (" ", "-", "+", "") and operations[-1][0] == "Update":
            if not operations[-1][3]:
                operations[-1][3].append(["", [], [], False])
            hunk = operations[-1][3][-1]
            body = line[1:]
            if line[:1] != "+":
                hunk[1].append(body)
            if line[:1] != "-":
                hunk[2].append(body)
        else:
            raise ValueError(f"unexpected patch line {line!r}")
    return operations


def _seek(lines: list[str], wanted: list[str], start: int, end: bool) -> int | None:
    """Where `wanted` starts, matched as Codex does: exactly, then ignoring trailing, then surrounding spaces."""
    for compare in (lambda a, b: a == b, lambda a, b: a.rstrip() == b.rstrip(), lambda a, b: a.strip() == b.strip()):
        if end and len(lines) >= len(wanted):
            index = len(lines) - len(wanted)
            if all(compare(lines[index + offset], line) for offset, line in enumerate(wanted)):
                return index
        for index in range(start, len(lines) - len(wanted) + 1):
            if all(compare(lines[index + offset], line) for offset, line in enumerate(wanted)):
                return index
    return None


def _updated(text: str, hunks: list) -> str:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    position, changes = 0, []
    for context, old, new, end in hunks:
        if context:
            found = _seek(lines, [context], position, False)
            if found is None:
                raise ValueError(f"the patch context {context!r} is not in the file")
            position = found + 1
        if not old:
            changes.append((len(lines), 0, new))
            continue
        found = _seek(lines, old, position, end)
        if found is None and old[-1] == "":
            old, new = old[:-1], new[:-1] if new and new[-1] == "" else new
            found = _seek(lines, old, position, end)
        if found is None:
            raise ValueError("a patch hunk does not match the file")
        changes.append((found, len(old), new))
        position = found + len(old)
    for index, length, new in sorted(changes, reverse=True):
        lines[index:index + length] = new
    return "\n".join(lines) + "\n"


def tool_writes(context: Context) -> list[tuple[str, tuple[str, Any]]]:
    """The files a tool call writes, each with its operation: (kind, value)."""
    data = context.data
    if context.tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        raw = data.get("file_path") or data.get("notebook_path")
        if not isinstance(raw, str):
            return []
        if context.tool == "Write":
            return [(raw, ("write", data.get("content")))]
        if context.tool == "Edit":
            return [(raw, ("edit", [(data.get("old_string"), data.get("new_string"), bool(data.get("replace_all")))]))]
        edits = data.get("edits")
        if context.tool == "MultiEdit" and isinstance(edits, list) and all(isinstance(edit, dict) for edit in edits):
            return [(raw, ("edit", [(edit.get("old_string"), edit.get("new_string"), bool(edit.get("replace_all")))
                                    for edit in edits]))]
        return [(raw, ("unreadable", f"the {context.tool} input cannot be checked"))]
    if context.tool != "apply_patch":
        return []
    patch = data.get("command")
    patch = patch[-1] if isinstance(patch, list) and patch and isinstance(patch[-1], str) else patch
    if not isinstance(patch, str):
        raise GuardError("tool_input.command holds no patch")
    try:
        operations = _patch(patch)
    except ValueError as exc:  # Codex may read a patch this parser does not: every file it names counts.
        return [(raw, ("unreadable", f"the patch could not be read: {exc}")) for _, raw in PATCH_FILES.findall(patch)]
    writes: list[tuple[str, tuple[str, Any]]] = []
    for kind, raw, moved, hunks in operations:
        if kind == "Add":
            writes.append((raw, ("add", hunks)))
        elif kind == "Delete" or moved:
            writes.append((raw, ("delete", None)))
        if kind == "Update":
            source = (context.resolve(raw, context.cwd) or raw) if moved else None
            writes.append((moved or raw, ("update", (hunks, source))))
    return writes


def text_after(operation: tuple[str, Any], old: str | None) -> str | None:
    """A file's text after one operation, or None once it is deleted; ValueError when no rule can tell."""
    kind, value = operation
    if kind == "write" and isinstance(value, str):
        return value
    if kind == "edit" and all(isinstance(before, str) and isinstance(after, str) for before, after, _ in value):
        return _edited(old, value)
    if kind == "add":
        return "\n".join(value) + "\n"
    if kind == "delete":
        return None
    if kind == "update":
        hunks, source = value
        text = current_text(source) if source is not None else old
        if text is None:
            raise ValueError("the patch updates a missing file")
        return _updated(text, hunks)
    raise ValueError(value if kind == "unreadable" else f"a {kind} edit cannot be checked")
