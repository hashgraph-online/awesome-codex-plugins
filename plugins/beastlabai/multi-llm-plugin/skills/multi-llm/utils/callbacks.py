"""Typed callbacks that resolve their owner at invocation, preserving patches."""
from typing import Callable, ParamSpec, TypeVar

P = ParamSpec('P')
R = TypeVar('R')


def late(get: Callable[[], Callable[P, R]]) -> Callable[P, R]:
    """Call the current method, including instance/owner patches after wiring."""
    def invoke(*args: P.args, **kwargs: P.kwargs) -> R:
        return get()(*args, **kwargs)
    return invoke
