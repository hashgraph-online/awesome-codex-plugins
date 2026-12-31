"""Command arguments: those of a printed next step, which runs this helper again, and those an option given several times took."""

from __future__ import annotations

import os

from .. import CLI_PATH

# Host pre-approvals match the documented prefix, not this interpreter's resolved path.
INTERPRETER = "python" if os.name == "nt" else "python3"


def command(name: str, *args: str) -> list[str]:
    return [INTERPRETER, str(CLI_PATH), name, *args]


def normalize_repeated(values: list[str] | None) -> list[str]:
    """The values of an option that may be given several times, without blanks and repeats."""
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        item = str(value).strip()
        if not item or item in seen:
            continue
        seen.add(item)
        normalized.append(item)
    return normalized
