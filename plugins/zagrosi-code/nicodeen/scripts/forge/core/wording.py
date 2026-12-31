"""Small pieces of readable text: a count with its noun, a time, a command line, a name made safe to print."""

from __future__ import annotations

import os
import shlex
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any


def plain_status(success: Any) -> str:
    return "PASS" if bool(success) else "FAIL"


def when(at: datetime) -> str:
    """A time as people here read it: the hour alone when it is today's."""
    local = at.astimezone()
    return local.strftime("%H:%M" if local.date() == datetime.now().astimezone().date() else "%Y-%m-%d %H:%M")


def plural(count: float, noun: str) -> str:
    """The count with its noun, singular when the count shows as 1: "1 file", "2 files", and a float as `:g` shows
    it: "1 second", "0.5 seconds"."""
    shown = f"{count:g}" if isinstance(count, float) else str(count)
    return f"{shown} {noun}{'' if shown == '1' else 's'}"


def printable_text(value: Any) -> str:
    """A value as one printable line: its text, or the text's ascii() form when it holds a character that isn't
    printable, as names a repository chose can."""
    text = str(value)
    return text if text.isprintable() else ascii(text)


def printable_lines(lines: list[str]) -> list[str]:
    """Readable output's lines, each holding a control character shown as its repr, so text a repository or a
    command chose cannot rewrite the terminal."""
    return [line if line.isprintable() else repr(line) for line in lines]


def pretty_command(command: str | list[str]) -> str:
    if isinstance(command, str):
        return command
    if os.name == "nt":
        from subprocess import list2cmdline

        return list2cmdline(command)
    return shlex.join(command)


def relative_paths(value: Any, roots: tuple[str, ...]) -> Any:
    """Shorten absolute paths under the working directory, where returned commands run."""
    if isinstance(value, dict):
        return {key: relative_paths(item, roots) for key, item in value.items()}
    if isinstance(value, list):
        return [relative_paths(item, roots) for item in value]
    if not isinstance(value, str) or not os.path.isabs(value):
        return value
    for root in roots:
        prefix = root.rstrip(os.sep) + os.sep
        if value == root or value.startswith(prefix):
            value = value[len(prefix):] or "."
            break
    # Git Bash drops unquoted backslashes; it and PowerShell both accept forward slashes.
    return value.replace(os.sep, "/") if os.name == "nt" else value


def shell_command(argv: list[str], roots: tuple[str, ...] = ()) -> str:
    interpreter, launcher, *args = argv
    # The check after -- stays byte-identical: a compatibility candidate must repeat its baseline exactly.
    split = args.index("--") if "--" in args else len(args)
    args = [*relative_paths(args[:split], roots), *args[split:]]
    # Keep the launcher absolute and double-quoted as documented, so host pre-approvals match it.
    quoted = shlex.quote(launcher) if os.name != "nt" and set(launcher) & set('"$`\\') else f'"{launcher}"'
    return " ".join([interpreter, quoted, *map(shlex.quote, args)])


def compact_values(values: list[str], label: str, limit: int = 2) -> str | None:
    if not values:
        return None
    shown = values[:limit]
    suffix = f", +{len(values) - limit} more" if len(values) > limit else ""
    rendered = ", ".join(f"`{Path(item).name if label == 'review' else item}`" for item in shown)
    return f"{label}: {rendered}{suffix}"


def shown(value: Any) -> Any:
    """What a report may print of words it did not write, alone or inside lists and mappings: no secret, and no character that moves
    the cursor, hides text or turns it round. Secrets go last, so that a hidden character inside one does not save it."""
    if isinstance(value, dict):
        return {key: shown(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [shown(item) for item in value]
    if not isinstance(value, str):
        return value
    from . import redaction

    text = redaction.ANSI.sub("", value.replace("\r\n", "\n"))
    return redaction.redact("".join(char if char.isprintable() or char == "\n" else " " if char.isspace() else "" for char in text))


def brief(text: str, limit: int) -> str:
    """`shown` words on one line; the cut comes last, so it never leaves half a secret that nothing recognizes."""
    line = " ".join(shown(text).split())
    return line if len(line) <= limit else line[:limit - 3].rstrip() + "..."


def some(names: Sequence[str], most: int = 5) -> str:
    """The first few of a list, and how many more there are."""
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")
