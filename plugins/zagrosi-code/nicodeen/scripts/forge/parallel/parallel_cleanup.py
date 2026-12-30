"""Clean up after sections: remove what holds nothing but what came in, and name what is nowhere else."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from ..core import output as _output
from ..core import wording as _wording
from . import parallel_claims as _claims
from . import parallel_cost as _cost
from . import parallel_ignored as _ignored
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_merge as _merge
from . import parallel_packet as _packet
from . import parallel_worker as _worker
from . import parallel_worktree as _worktree


def _remove(run: _ledger.Run, worker: _ledger.Worker) -> str:
    """Remove a section's worktree and branch; what only they have, so that they stay, or nothing."""
    folder = Path(worker.worktree)
    alone = _claims.only_there(run, worker, _packet.told(worker), everywhere=True) if _worktree.is_checkout(folder) else []
    if hidden := [name for name in alone if _ignored.is_only(worker.home(run.root) / name, Path(worker.target) / name)]:
        return f"Git ignores {_wording.some(hidden)}, which this checkout lacks or has in another version"
    return _worktree.remove(Path(run.root), folder, worker.branch, worker.leave_out)


def sweep(run: _ledger.Run, worker: _ledger.Worker) -> str:
    """Clean up after a section that is in; why its worktree stays, or nothing."""
    if worker.open:
        return "it is not in yet"
    if not (why := _remove(run, worker)):
        _ledger.change(run, worker.section, cleaned_at=_ledger.now())
        for attempt in worker.attempts:
            if attempt.folder:
                for name in (_worker.OUTPUT, _worker.ERRORS, _worker.PROMPT):
                    try:
                        os.unlink(run.files(worker, attempt) / name)
                    except OSError:
                        pass
    return why


def give_up(run: _ledger.Run, worker: _ledger.Worker) -> str:
    """Free a section, so that anybody can build it, and take back a merge that nothing proved. Where its work stays, or nothing."""
    folder, says = Path(worker.worktree), []
    if stays := _merge.take_back(run, worker):
        says.append(stays)
    if why := _remove(run, worker):
        says.append(f"{folder if folder.is_dir() else worker.branch} stays, because {why}")
        _marker.clear(folder)
    _ledger.free(run, worker, _cost.spent(run, worker))
    return "; ".join(says)


def clean(args: argparse.Namespace) -> int:
    """Remove the worktrees of sections that are in, and name those of sections that were given up. Work that is nowhere else stays."""
    with _ledger.coordinate(args) as run:
        kept, removed = {}, []
        for folder in sorted(_worktree.beside(Path(run.root), _packet.base(run)) - {Path(worker.worktree) for worker in run.workers.values()}):
            remove = run.git("worktree", "remove", "--force", folder.as_posix())
            kept[str(folder)] = f"its section was given up, and what its agent left there is yours to look at. This deletes all of it for good: {remove}"
        for worker in [worker for worker in run.workers.values() if not worker.cleaned_at]:
            if why := sweep(run, worker):
                kept[worker.section] = f"{worker.worktree} stays, because {why}"
            else:
                removed.append(worker.section)
        return _output.print_json({"success": True, "removed": removed, "not_in": kept}, text=lambda answer: [
            *(f"  {name}: removed" for name in removed), *(f"  {name}: {why}" for name, why in kept.items())] or ["No worktree is left."])
