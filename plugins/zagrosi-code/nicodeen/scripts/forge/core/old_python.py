"""Have Python 3.11.0 to 3.11.4 read a repeat that gives nothing back, such as `(?:ab?c)*+`, as later versions do."""

from __future__ import annotations

from collections.abc import Callable
import importlib
from typing import Any

PROBE = "(?:ab?c)*+", "aca", "ac"  # What it is, what it reads, and what it has to find there.


def mend() -> None:
    """Changes how this Python compiles such repeats, if it reads them wrongly. It is asked, as a distribution may have mended its own."""
    compiler: Any = importlib.import_module("re._compiler")
    pattern, text, found = PROBE
    if compiler.compile(pattern).match(text)[0] != found:
        compiler._compile = _mended(compiler)


def _mended(compiler: Any) -> Callable[[list[int], Any, int], None]:
    """The last try of such a repeat fails, and these versions go on from wherever it had got to, not from where it began
    (https://github.com/python/cpython/issues/100061). A choice that never matches, tried after all others, begins there again."""
    names: Any = importlib.import_module("re._constants")
    write = compiler._compile

    def compile_(code: list[int], pattern: Any, flags: int) -> None:
        parts = []
        for name, held in pattern:
            if name is names.POSSESSIVE_REPEAT and not compiler._simple(held[2]):  # A single character is never half read.
                held = (*held[:2], [(names.BRANCH, (None, [held[2], [(names.FAILURE, None)]]))])
            parts.append((name, held))
        write(code, parts, flags)

    return compile_
