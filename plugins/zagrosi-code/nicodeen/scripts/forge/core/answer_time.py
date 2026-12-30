"""The time a hook has for its answer: a host ends one that takes longer, and goes on without what it would have said."""

from __future__ import annotations

import math
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_ends = ContextVar("answer_ends", default=(math.inf, math.inf))


@contextmanager
def answer_within(seconds: float) -> Iterator[None]:
    """Give the work inside `seconds` in all."""
    token = _ends.set((time.monotonic() + seconds, seconds))
    try:
        yield
    finally:
        _ends.reset(token)


def over() -> str | None:
    """Why the answer has to come now, once its time is over; what the work found until then may be wrong."""
    ends, seconds = _ends.get()
    return f"reading the project took longer than the {seconds:g} seconds that a hook has for it" if time.monotonic() >= ends else None


def check() -> None:
    """Refuse to go on once the time is over, as a very large project takes longer to read."""
    if late := over():
        raise TimeoutError(late)


def left(most: float) -> float:
    """The seconds that a program may take now, `most` of them outside a hook."""
    check()
    return min(most, _ends.get()[0] - time.monotonic())
