"""The commands that show that a section works, as its plan names them, and which recorded command is one of them."""

from __future__ import annotations

from collections.abc import Collection
import os
from pathlib import Path
import re
import shlex
from typing import Any

from ..checks import verification as _verification
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..plan import context as _context

WORDS = 4000  # Of the plan, in one worker's file.
# `Command: pytest tests/test_a.py`, also as **Test command:** or in a list.
LABELLED = re.compile(r"^\s*(?:[-*]\s+)?[*_]*(?:test\s+)?commands?[*_]*\s*:[*_]*\s*(\S.*?)\s*$", re.IGNORECASE | re.MULTILINE)
INSPECTED = re.compile(r"^\s*(?:[-*]\s+)?[*_]*verification_mode[*_]*\s*:[*_]*\s*`?inspection\b", re.IGNORECASE | re.MULTILINE)
# What only makes another program run, in the same folder, with the options that keep it so: first those that take a value.
THROUGH: dict[tuple[str, ...], tuple[Collection[str], Collection[str]]] = {
    ("uv", "run"): ({"--with", "--extra", "--group", "--python", "-p"},
                    {"--all-extras", "--all-groups", "--dev", "--frozen", "--isolated", "--locked", "--no-sync", "--quiet", "-q"}),
    ("npx",): ((), {"--no", "--no-install", "--yes", "-y"}), ("python", "-m"): ((), ()),
    **dict.fromkeys((("bundle", "exec"), ("bunx",), ("hatch", "run"), ("pdm", "run"), ("pipenv", "run"), ("pnpm", "exec"), ("poetry", "run"),
                     ("yarn", "exec"), ("yarn", "run")), ((), ())),
}
# Variables that hand a program options or stand another program in for it, so that a run with them shows nothing of the check.
STEERS = re.compile(r"(?:PATH|(?:LD|DYLD)_\w+|PYTHONOPTIMIZE|\w*(?:ARGS|FLAGS|OPTIONS|OPTS?|PLUGINS))=.*", re.IGNORECASE | re.DOTALL)


def section(plan: str, name: str) -> str:
    """The part of a plan that a section needs."""
    found = _context.build_context(Path(plan), name, WORDS)
    if not found["success"]:
        raise ValueError(f"The part of the plan for {name} cannot be read: {found['error']}")
    return found["content"]


def _own(plan: str, name: str) -> str:
    """A section's own file. The rest of its part of the plan can speak of another section that builds the same requirement."""
    return _storage.read_text(Path(plan) / "sections" / f"{name}.md")


def words(line: str) -> list[str]:
    """A command line as a program gets it, read like a plan's `test_command`: backslashes stay, as Windows paths have them. What only a
    shell understands goes to one. Nothing for what is no command."""
    try:
        if all(map(_recognize_tests.ENV_ASSIGNMENT.fullmatch, shlex.split(line))):
            return []
    except ValueError:
        return []
    try:
        environment, argv = _verification.declared_command(line)
    except ValueError:
        return ["sh", "-c", line]
    return [*(["env", *environment] if environment else []), *argv]


def _bare(text: str) -> str:
    """A command without the marks and the full stop around it. A dot of its own is an argument."""
    return inner[1] if (inner := re.match(r"[*_\s]*`([^`]+)`", text)) else re.sub(r"(?<=[^\s.])\.$", "", text.strip("*_ "))


def named(text: str) -> list[list[str]]:
    """The checks that a section's text names, in its order: those it calls its command, else each one that runs tests."""
    found = [_bare(match[1]) for match in LABELLED.finditer(text)] or [
        item for item in re.findall(r"`([^`\n]+)`", text) + text.splitlines() if _recognize_tests.is_test_command(item.strip())]
    return [split for item in dict.fromkeys(item.strip() for item in found) if (split := words(item))]


def checks(plan: str, name: str) -> list[list[str]]:
    """What shows that a section works: the commands that its own file names, else its part of the plan, else the one for the whole plan."""
    environment, argv = _verification.integration_command(Path(plan))
    return named(_own(plan, name)) or named(section(plan, name)) or [[*(["env", *environment] if environment else []), *argv]]


def inspected(plan: str, name: str) -> bool:
    """Whether a section is looked at instead of run, as documentation is."""
    own = _own(plan, name)
    return bool(INSPECTED.search(own) or not named(own) and INSPECTED.search(section(plan, name)))


def _split(argv: list[str]) -> tuple[list[str], list[str]]:
    """A command as the words that only make its program run, and that program with its arguments."""
    at = 0
    while at < len(argv):
        if argv[at] == "env" or _recognize_tests.ENV_ASSIGNMENT.fullmatch(argv[at]):
            at += 1
            continue
        first = _recognize_tests.program_name(argv[at])
        kind = next((key for key in ((first, *argv[at + 1:at + 2]), (first,)) if key in THROUGH), None)
        if kind is None:
            break
        at += len(kind)
        valued, plain = THROUGH[kind]
        while at < len(argv) and argv[at].partition("=")[0] in {*valued, *plain, "--"}:
            at += 2 if argv[at] in valued else 1
    return argv[:at], argv[at:]


def covers(ran: Any, check: list[str]) -> bool:
    """Whether a recorded command is a check, or runs it through another program, as `uv run pytest` runs pytest. One more option makes it
    another command: `pytest --collect-only` passes without a single test."""
    if not _verification.is_argv(ran):
        return False
    (before, core), (declared, asked) = _split(ran), _split(check)
    settings, meant = ({word for word in part if _recognize_tests.ENV_ASSIGNMENT.fullmatch(word)} for part in (before, declared))
    if any(STEERS.fullmatch(word) for word in settings - meant) or meant - settings and os.name != "nt":  # Windows sets them in the shell.
        return False
    return bool(core and asked) and _verification.runs_declared_command(core, asked)
