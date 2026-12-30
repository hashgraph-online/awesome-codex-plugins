"""Portable exclusive file locks: ``fcntl.flock`` on POSIX, ``msvcrt.locking`` on Windows.

Every cross-process guarantee in the bridge rests on these: one inbound relay per host,
one claim per owner message, one writer of the routing and activity files. Without a
Windows branch every process on Windows believed it held every lock.
"""

from __future__ import annotations

import time
from typing import IO, Any

try:  # pragma: no cover - platform split
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

try:  # pragma: no cover - platform split
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None  # type: ignore[assignment]

SUPPORTED = fcntl is not None or msvcrt is not None
_POLL_SECONDS = 0.05


def lock(fh: IO[Any], *, blocking: bool = True) -> None:
    """Take an exclusive lock on ``fh``. Non-blocking: raise ``OSError`` if it is held."""
    if fcntl is not None:
        flags = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(fh.fileno(), flags)
        return
    if msvcrt is not None:  # pragma: no cover - exercised on Windows only
        while True:
            fh.seek(0)
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:
                if not blocking:
                    raise
                time.sleep(_POLL_SECONDS)
    # No lock primitive at all: refuse rather than pretend to hold the lock.
    raise OSError("no file-lock primitive on this platform")  # pragma: no cover


def unlock(fh: IO[Any]) -> None:
    """Release a lock taken by :func:`lock`; never raises."""
    try:
        if fcntl is not None:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        elif msvcrt is not None:  # pragma: no cover - Windows only
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError:
        pass
