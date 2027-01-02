"""A temporary folder whose removal never costs the answer that was found in it."""

from __future__ import annotations

from contextlib import suppress
import os
import shutil
import sys
import tempfile
import time

from . import policy as _policy

TRIES, PAUSE = 20, 0.1  # Windows lets go of a stopped program's files a moment later.


class ThrowawayFolder(tempfile.TemporaryDirectory):
    """`tempfile.TemporaryDirectory` for work that is over once its answer is known. Its removal is tried for two seconds; a
    folder that still stays is named on stderr and never raises.

    Python's own `ignore_cleanup_errors` tries once. Up to 3.12, and in early releases of 3.13 and 3.14, it raises all the same
    where Windows refuses a file both its removal and new rights, as it does for one that was deleted while a program had it
    open. Keep the plain class where what stays behind would do harm."""

    def __init__(self, *, prefix: str | None = None, dir: str | None = None):
        super().__init__(prefix=prefix, dir=dir, ignore_cleanup_errors=True)

    def cleanup(self) -> None:
        for _ in range(TRIES):
            # On Windows, Python before 3.11.8 and 3.12.1 calls itself without end for a folder that a program works in.
            with suppress(OSError, RecursionError):
                super().cleanup()
            shutil.rmtree(self.name, ignore_errors=True)  # Goes on past the file that stopped the line above.
            if not os.path.exists(self.name):
                return
            time.sleep(PAUSE)
        print(f"{_policy.PRODUCT}: could not remove the temporary folder {self.name}; a program may still be using it", file=sys.stderr)
