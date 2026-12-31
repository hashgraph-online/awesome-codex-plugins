"""A host's call of a hook: the event it hands over, and when it last called each of a project's hooks.

Self-test runs the installed commands itself, so it can't see a host that skips them: Codex until the user approves them
in /hooks, a folder nobody trusted, hooks switched off. So each call by a host touches one empty file for its hook in
`.nicodeen/hooks`, which Git ignores.
"""
from __future__ import annotations

from collections.abc import Collection
from contextlib import suppress
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage

FOLDER = "hooks"
SHORT = 64 * 1024  # Bytes; few events are longer.


def read_event(limit: int) -> bytes:
    """What the host wrote to stdin, at most `limit` bytes and one more, which tells that it wrote more.

    Each read asks for little, as Windows goes through every page of the buffer that it asks for. And it goes past Python's own
    buffer: while a host leaves stdin open, a thread that waits there would make Python end with an error."""
    stream = getattr(sys.stdin, "buffer", None)
    if stream is None:
        return sys.stdin.read(limit + 1).encode("utf-8")
    stream, event = getattr(stream, "raw", stream), bytearray()
    while part := stream.read(min(SHORT, limit + 1 - len(event))):
        event += part
    return bytes(event)


def _mark(target: str | os.PathLike[str], host: str, hook: str) -> Path:
    return Path(target, _policy.STATE_DIRS[0], FOLDER, f"{host}-{hook}")


def note(event: Any, target: str | os.PathLike[str], host: str | None, hook: str) -> None:
    """Note a call, unless self-test made it. Where the project can't be written to, there is no note, and the hook answers
    all the same."""
    if host is None or isinstance(event, dict) and event.get("session_id") == _policy.SELF_TEST_SESSION:
        return
    mark = _mark(target, host, hook)
    with suppress(OSError, ValueError):
        if not mark.is_file():
            _storage.ignored_folder(str(mark.parent.parent), FOLDER)
        if not mark.is_symlink():
            mark.touch()


def last(target: str | os.PathLike[str], host: str, hook: str) -> datetime | None:
    """When the host last called the hook; None when it hasn't since its entry was written."""
    try:
        return datetime.fromtimestamp(_mark(target, host, hook).stat().st_mtime, timezone.utc)
    except OSError:
        return None


def forget(target: str | os.PathLike[str], host: str, hooks: Collection[str]) -> None:
    """A new entry starts without calls: the host may want it approved again."""
    for hook in hooks:
        with suppress(OSError):
            _mark(target, host, hook).unlink()
