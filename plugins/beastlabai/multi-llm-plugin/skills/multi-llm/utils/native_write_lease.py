"""Outstanding native batches keep ownership between short host commands.

The phase lock serializes reads and writes of this ledger. No wall-clock expiry:
a slow native writer is indistinguishable from an abandoned one. The host must
stop the writer and record its outcome with ``util batch-done`` to recover.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from .atomic_io import atomic_write_text
from . import prompt_files

NAME = ".native-write-lease.json"


def pending(phase_dir: str | Path, *, dir_fd=None) -> list[str]:
    path = Path(phase_dir) / NAME
    try:
        fd = os.open(NAME if dir_fd is not None else path,
                     os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                     **({"dir_fd": dir_fd} if dir_fd is not None else {}))
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError(f"native ownership is not a regular file: {path}")
            data = json.load(handle)
    except FileNotFoundError:
        return []
    if not isinstance(data, list) or any(not isinstance(item, str) for item in data):
        raise ValueError(f"unreadable native write ownership: {path}")
    return sorted(set(data))


def refusal(phase_dir: str | Path) -> str | None:
    try:
        tasks = pending(phase_dir)
    except (OSError, ValueError) as exc:
        return f"Cannot verify native write ownership: {exc}"
    if not tasks:
        return None
    return (f"Native batch(es) still own this phase: {', '.join(tasks)}. "
            "Wait for their writers to stop, then record each outcome with util batch-done "
            "(use --status failed --reason abandoned for an abandoned batch). "
            "No automatic expiry or --fresh override is safe while a writer may still run.")


def _update(phase_dir: str | Path, task_id: str, *, add: bool, pin=None) -> None:
    if pin is None:
        path = Path(phase_dir).absolute()
        pin = prompt_files.identify(prompt_files.PhasePin(str(path.parent), (path.name,)))
    with prompt_files.hold_phase(pin) as descriptor:
        tasks = pending(phase_dir, dir_fd=descriptor)
        if (task_id in tasks) == add:
            return
        if add:
            tasks.append(task_id)
        else:
            tasks.remove(task_id)
        atomic_write_text(NAME if descriptor is not None else Path(phase_dir) / NAME,
                          json.dumps(sorted(tasks)), dir_fd=descriptor)


def claim(phase_dir: str | Path, task_id: str, *, pin=None) -> None:
    _update(phase_dir, task_id, add=True, pin=pin)


def complete(phase_dir: str | Path, task_id: str, *, pin=None) -> None:
    _update(phase_dir, task_id, add=False, pin=pin)
