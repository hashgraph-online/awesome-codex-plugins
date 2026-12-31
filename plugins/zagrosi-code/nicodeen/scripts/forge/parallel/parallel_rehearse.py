"""Merge what the workers have so far, in the order in which it would come in, in a copy, and name what will clash before it does."""

from __future__ import annotations

from collections.abc import Iterable
import os
from pathlib import Path
from typing import NamedTuple

from ..changes import provenance as _provenance
from ..pull_requests import merge_trial as _merge_trial
from ..pull_requests import rehearsal as _rehearsal
from . import parallel_collisions as _collisions
from . import parallel_ledger as _ledger
from . import parallel_worktree as _worktree


class Clash(NamedTuple):
    section: str
    others: list[str]  # Sections that changed the same files; empty when it is work that is in the branch already, or when other files led to it.
    paths: list[str]  # Files, or a folder whose files went two ways.


def changed(worker: _ledger.Worker, commit: str) -> set[str]:
    """The files that a worker's work, as a commit holds it, changed since what is in its branch of others."""
    return {name for name in (_provenance.git(Path(worker.worktree), "diff", "--name-only", "--no-renames", "-z", worker.base, commit) or "").split("\0") if name}


def ahead(run: _ledger.Run, workers: Iterable[_ledger.Worker]) -> list[Clash]:
    """The clashes that wait for these workers, as their files are now. Nothing here or in their worktrees changes."""
    root = Path(run.root)
    clashes: list[Clash] = []
    came: dict[str, set[str]] = {}
    with _rehearsal.scratch(root, dict(os.environ)) as (checkout, setup):
        _rehearsal._git(checkout, setup, "checkout", "-q", "--detach", _provenance.commit_id(root, "HEAD"))
        for worker in workers:
            folder = Path(worker.worktree)
            if _provenance.commit_id(folder, "MERGE_HEAD"):
                continue  # Its worker is settling a clash right now.
            commit = _worktree.snapshot(folder, worker.leave_out)
            names = changed(worker, commit)
            try:
                paths = names and _rehearsal.merge(checkout, setup, commit)
            except _merge_trial.Untrusted as exc:  # Whoever merges it has to settle that.
                paths = {*exc.names} - {"."} or names
            if paths:
                clashes.append(Clash(worker.section, [name for name, theirs in came.items() if any(_collisions._owns(paths, path) for path in theirs)], sorted(paths)))
                _rehearsal._git(checkout, setup, "reset", "--quiet", "--hard")
            else:
                came[worker.section] = names
    return clashes
