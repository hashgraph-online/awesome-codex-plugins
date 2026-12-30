"""Find the project a command is for, and say where the last run built it once another branch is checked out here."""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import suppress
from pathlib import Path
from typing import Any, NamedTuple

from ..changes import provenance as _provenance
from ..project import handover as _handover
from ..project import question_commands as _question_commands
from ..project import questions as _questions
from . import unattended as _unattended


class Away(NamedTuple):
    """A branch with work that the one checked out here does not have, and the command that goes there."""
    branch: str
    gone: bool  # Someone deleted it, and its last commit is still here.
    command: str


def holds(root: Path, commit: str) -> bool:
    """Whether the branch checked out here has all that a commit brings, by itself or squashed into one of its own."""
    if _provenance.is_ancestor(root, commit, "HEAD"):
        return True
    merged = _provenance.git(root, "merge-tree", "--write-tree", "HEAD", commit, check=False)  # Git before 2.38 cannot tell.
    return merged is not None and merged == _provenance.git(root, "rev-parse", "HEAD^{tree}")


def built(state: Mapping[str, Any]) -> str | None:
    """The last commit of a run, as far as its state tells."""
    return next((entry["to"] for entry in reversed(state["rounds"]) if entry.get("to")), state["from"])


def away(root: Path, state: Mapping[str, Any], *, also_held: bool = False) -> Away | None:
    """Where a run built, unless that branch is checked out here or, but for `also_held`, this one has all of it."""
    branch = state["asked"]["branch"]
    if _handover._branch(root) == branch:
        return None
    there = _provenance.commit_id(root, f"refs/heads/{branch}")
    last = there or _provenance.commit_id(root, state.get("to") or built(state) or "HEAD")
    if last is None or not also_held and holds(root, last):
        return None
    return Away(branch, there is None, f"git switch {branch}" if there else f"git switch --create {branch} {last[:12]}")


def project(path: str | None, name: str | None, then: str) -> _questions.Place:
    """The project or plan given, or the only one here, which a question of this name can tell, too. `then` is what to do once
    it is found on another branch."""
    try:
        return _question_commands.find(path, name)
    except (OSError, ValueError) as exc:
        raise ValueError(f"{exc}{hint(Path(path or '.').absolute(), then)}") from exc


def hint(near: Path, then: str) -> str:
    """What to add to an error about something that is missing here: the last run may have built it on another branch."""
    with suppress(OSError, ValueError):  # No checkout, or a state that nobody can read: the error stands as it is.
        root = _provenance.repo_root(next(folder for folder in (near, *near.parents) if folder.is_dir()))
        state = _unattended.load(_unattended.folder(root))
        if state and (there := away(root, state)):
            return f" The last run here built {state['asked']['project']} on {there.branch}: `{there.command}`, then {then}."
    return ""
