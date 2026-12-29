"""Follow a script through its branches, loops, cases and functions, whose bodies may not run."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from .shell_state import Shell, State
from .shell_words import CASE_ENDS, Group, GuardError, Pipeline

_CLOSERS = {"fi": ("if",), "done": ("loop",), "esac": ("case",), "}": ("{", "function")}


@dataclass
class Scope:
    """An open compound command whose body may not run: a branch, a loop, a case, a function body or a brace group,
    which always runs. A position is a (pipeline, keyword) index pair in the script."""
    kind: str
    entry: State | None = None  # The state its current body starts from, once that is known.
    ends: list[State] = field(default_factory=list)  # The states the branches it closed end in.
    otherwise: bool = False  # It has an `else`, so one of its branches runs.
    opened: bool = False  # A function whose body has started.
    name: str = ""  # A function's name.
    start: tuple[int, int] = (0, 0)  # Where a loop's condition, or a function's body, starts.
    restart: State | None = None  # The state a loop's condition starts from.
    body: tuple[int, int] = (0, 0)  # Where a loop's body starts.
    stop: tuple[int, int] = (0, 0)  # Where it closed,
    end: State | None = None  # and the state its body left there.


class Scopes(list[Scope]):
    """The compound commands open at a point of a script, innermost last. Unbalanced keywords, which leave the
    script unrunnable, change nothing."""

    def _top(self, *kinds: str) -> Scope | None:
        return self[-1] if self and self[-1].kind in kinds else None

    def unopened(self) -> Scope | None:
        """A function declared but given no `{` body yet."""
        return scope if (scope := self._top("function")) and not scope.opened else None

    def enter(self, keyword: str, state: State, at: tuple[int, int]) -> tuple[State, Scope | None]:
        """The state after `keyword` at `at`, which opens, splits or closes a compound command, and the loop or
        function it closes."""
        if self.unopened() and keyword != "{":
            raise GuardError("it declares a function whose body is not { … } or ( … )")
        if keyword in ("while", "until"):
            self.append(Scope("loop", start=at, restart=state.copy()))
        elif keyword in ("if", "case"):
            self.append(Scope(keyword))
        elif keyword.startswith("function "):
            if not keyword[9:]:
                raise GuardError("it declares a function whose name only the shell knows")
            if re.fullmatch(r"TRAP[A-Z0-9]+", keyword[9:]):
                raise GuardError("it declares a zsh trap function, which runs at points the guard cannot follow")
            self.append(Scope("function", state.copy(), name=keyword[9:]))
        elif keyword in ("then", "do"):  # A body starts after its condition; `for` and `select` open no scope.
            kind = "if" if keyword == "then" else "loop"
            scope = self._top(kind)
            if scope is None or (kind == "loop" and scope.entry is not None):
                scope = Scope(kind, start=at, restart=state.copy())
                self.append(scope)
            scope.entry, scope.body = state.copy(), at
        elif keyword in ("elif", "else") and (scope := self._top("if")) and scope.entry:
            scope.ends.append(state)
            scope.otherwise = keyword == "else"
            return scope.entry.copy(), None
        elif keyword == ")":
            if (scope := self._top("case")) is None:
                scope = Scope("case")
                self.append(scope)
            if scope.entry is None:
                scope.entry = state.copy()
        elif keyword in CASE_ENDS and (scope := self._top("case")) and scope.entry:
            scope.ends.append(state)  # A branch ended; after `;&` or `;;&` the next may start there too.
            return (scope.entry.copy() if keyword == ";;" else scope.entry.join(state)), None
        elif keyword == "{":
            if scope := self.unopened():
                scope.opened, scope.start = True, at
            else:
                self.append(Scope("{"))
        elif keyword in _CLOSERS and (scope := self._top(*_CLOSERS[keyword])):
            self.pop()
            if scope.kind != "{" and scope.entry is not None:
                scope.stop, scope.end = at, state
                if scope.kind == "function":  # Its body runs only where it is called.
                    return scope.entry.copy(), scope
                skipped = [] if scope.otherwise else [scope.entry]  # No branch or loop pass ran.
                return state.join(*scope.ends, *skipped), scope if scope.kind == "loop" else None
        return state, None


def script_slice(script: list, start: tuple[int, int], stop: tuple[int, int]) -> list:
    """The part of `script` from the keyword at `start` to the one at `stop`: the pipelines between them, the first
    with only its keywords from `start` on, then the keywords before `stop`, whose pipeline runs after the part."""
    (first, offset), (last, position) = start, stop
    if start >= stop:
        return []
    head, tail = script[first], script[last]
    if not isinstance(head, Pipeline) or not isinstance(tail, Pipeline):
        raise GuardError("a compound command the guard cannot follow")
    if first == last:
        return [Pipeline((), None, head.keywords[offset:position])]
    return [Pipeline(head, head.operator, head.keywords[offset:], head.certain, head.negated, head.coprocess),
            *script[first + 1:last],
            Pipeline((), None, tail.keywords[:position])]


def list_end(script: list, index: int) -> str | None:
    """The operator ending the and-or list that holds the pipeline at `index`; `&` runs the list in the background."""
    for pipeline in script[index:]:
        operator = pipeline.operator if isinstance(pipeline, Pipeline) else None
        if operator not in ("&&", "||"):
            return operator
    return None


def stands_alone(pipeline: list, before: str | None) -> bool:
    """Whether a pipeline's success shows that its one command ran and succeeded, so the commands `&&` joins after
    it need it: no `!`, `coproc` or text no parser read stands between, no `||` comes before it, and it follows no
    keyword closing a compound command, whose operator the parser drops."""
    return (isinstance(pipeline, Pipeline) and len(pipeline) == 1 and not isinstance(pipeline[0], Group)
            and pipeline.certain and not pipeline.negated and not pipeline.coprocess and before != "||"
            and not _CLOSERS.keys() & set(pipeline.keywords))


def unsure(shells: Iterable[Shell]) -> Iterator[Shell]:
    """Commands that may not run when the call does."""
    for shell in shells:
        shell.sure = False
        yield shell
