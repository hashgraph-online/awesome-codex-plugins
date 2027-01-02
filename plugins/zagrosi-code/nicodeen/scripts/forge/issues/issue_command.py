"""What every `issues` action shares: the arguments it takes, the JSON it reads and the way it answers."""

from __future__ import annotations

from collections.abc import Callable, Iterable
import json
from pathlib import Path
import sys
from typing import Any

from ..core import command_args as _command_args
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording


def answer(find: Callable[[], dict[str, Any]], text: Callable[[dict[str, Any]], Iterable[str]]) -> int:
    """Print what an action found, or why it could not."""
    try:
        report = find()
    except (KeyError, TypeError, AttributeError) as exc:
        report = {"success": False, "error": f"This version of nicodeen cannot read GitHub's answer, or what .git/nicodeen/issues/ keeps of an earlier one ({type(exc).__name__}: {exc})."}
        text = _error
    except (OSError, ValueError) as exc:
        report, text = {"success": False, "error": str(exc)}, _error
    return _output.print_json(report, 0 if report["success"] else 1, text=lambda shown: _wording.printable_lines(list(text(shown))))


def _error(report: dict[str, Any]) -> list[str]:
    return [report["error"]]


def following(root: Path, repository: str | None, action: str, *words: str) -> str:
    """The command that comes next, for the same project and repository wherever it is run."""
    where = () if root == Path.cwd() else ("--target-dir", str(root))
    return _wording.pretty_command(_command_args.command("issues", action, *where, *(("--repo", repository) if repository else ()), *words))


def given(source: str, what: str) -> list[dict[str, Any]]:
    """What the agent wrote: a JSON list of objects, in a file or, as `-`, on standard input."""
    rows = json.loads(sys.stdin.buffer.read().decode("utf-8-sig")) if source == "-" else _storage.load_json(Path(source))
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"Give the {what} as a JSON list of objects.")
    return rows
