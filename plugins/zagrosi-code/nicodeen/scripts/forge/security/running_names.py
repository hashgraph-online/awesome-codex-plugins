"""Tell which functions run for certain where a route names them: `list`, what wraps it in `signedIn(list)`, and each of `[signedIn, list]`.

A name that is only a part of something says nothing about what runs. Of `orders["list"]`, `(orders as any).list` and `demo ? open : closed` none is taken:
the route then says that the code behind it was not found."""

from __future__ import annotations

from collections.abc import Callable
import functools
import re
from typing import NamedTuple

from .held_members import FUNCTION
from .scanned_code import Code, short_code
from .script_names import CLASS, PLAIN

FRONT = re.compile(r"\s*(?:(?:await|new|return)\s+|&|\.\.\.|[A-Za-z_]\w*\s*=(?!=)\s*)*")
NAME = re.compile(r"(?P<word>[A-Za-z_$][\w$]*(?:\s*(?:[?!]?\.|::)\s*[A-Za-z_$][\w$]*)*)(?:\s*(?:::\s*)?<[^()]*>)?\s*(?P<open>\()?")
FURTHER = re.compile(r"\s*(?:\.\s*[A-Za-z_$][\w$]*\s*)?(?P<open>\()")  # `cache(60)(list)`, `alice.New(logged).Then(list)`
BEHIND = re.compile(r"\s*(?:(?:!|\b(?:as|satisfies)\b[^,;()]*)\s*)?;?\s*\Z")  # What can stand behind a value of TypeScript and changes nothing.
GIVEN = re.compile(r"\w+\s*=(?!=)")  # `login_required(view, login_url="/in")`
INLINE = re.compile(r"func\b|(?:async\s+)?(?:move\s+)?\||async\b")
MADE = re.compile(r"[)}]\s*\.\s*\w+\s*\Z")  # Go's `orders.New(db).List`, whose type says which method that is.
DEEP = 50  # Calls and lists in one another, a few more than anyone writes around a handler.
SAME = frozenset({"bind", "call", "apply", "as_view"})  # What gives the function on which it is called, `orders.list.bind(orders)`.
LAYERED = re.compile(r"\s*\.\s*(?:layer|with_state)\Z")  # And what axum does with one in Rust, `list.layer(cors).with_state(state)`.
RUNS = ("onRequest", "preParsing", "preValidation", "preHandler", "beforeHandle", "handler")  # The entries of an object whose functions a framework calls for every request, in their order.
Name = tuple[str, int]  # And where it stands.
Weigh = Callable[[str, int], int]  # What a name can stand for: 2 a function of this project, 1 one of a package at most, 0 none.


class Running(NamedTuple):
    """The names of the functions that run where an argument stands."""
    answer: Name | None = None
    front: tuple[Name, ...] = ()  # Those that run before, or around it.
    unread: str = ""  # What may name the one that answers, and is not read.
    written: bool = False  # Whether the one that answers is written there.
    given: str = ""  # What wraps the last of `front`: `answer(Container.get(Orders))`, where what the inner call gives can be an object as well.

    @property
    def names(self) -> tuple[Name, ...]:
        return (*self.front, self.answer) if self.answer else self.front


def running(code: Code, start: int, end: int, weigh: Weigh = lambda word, at: 2, steps: int = DEEP) -> Running:
    """What runs for certain where this argument stands, nothing where it is a text, a number or the like."""
    bare = code.bare
    start = FRONT.match(bare, start, end).end()
    if start >= end or PLAIN.match(bare, start, end):
        return Running()
    if FUNCTION.match(bare, start, end) or INLINE.match(bare, start, end) or CLASS.match(bare, start, end):
        return Running(written=True)
    unread = Running(unread=short_code(re.sub(r"_{2,}(?=[\"'`])", "…", bare[start:end])))
    if code.suffix == ".go" and MADE.search(bare, start, end):
        return Running((bare[start:end].rstrip(), start))
    if not steps:
        return unread
    inside = functools.partial(running, code, weigh=weigh, steps=steps - 1)
    if bare[start] in "([{":
        return unread if not BEHIND.match(bare, code.end(start) + 1, end) else _listed(code, start, unread, inside) if bare[start] != "{" else _entered(code, start, inside)
    if not (named := NAME.match(bare, start, end)):
        return unread
    word, last, opening = named["word"], re.split(r"\W+", named["word"])[-1], named.start("open")
    if opening < 0:
        return Running((word, start)) if BEHIND.match(bare, named.end(), end) else unread
    if code.suffix == ".rs" and (layered := LAYERED.search(word)):
        return Running((word[:layered.start()], start))
    if last in SAME and last != word and BEHIND.match(bare, code.end(opening) + 1, end):
        return Running((re.sub(r"\s*[?!]?\.\s*\w+\Z", "", word), start))
    while more := FURTHER.match(bare, code.end(opening) + 1, end):
        opening = more.start("open")
    if not BEHIND.match(bare, code.end(opening) + 1, end):
        return unread
    held = [inside(*span) for span in code.parts(opening) if not (code.python and GIVEN.match(bare, *span))]
    weights = {number: weight(one, weigh) for number, one in enumerate(held)}
    may = [one for number, one in enumerate(held) if weights[number] == max(weights.values())] if any(weights.values()) else []
    if len(may) > 1 and max(weights.values()) == 2:
        return unread._replace(front=((word, start),))  # Of `safely(list, failed)` either can be the one that answers.
    behind = may[-1] if may else Running()  # `validate(schema, list)`
    if behind == Running() and opening != named.start("open"):
        return unread
    given = unread.unread if behind.front and not (behind.answer or behind.written or behind.unread) else ""
    return behind._replace(front=((word, start), *behind.front), given=given)


def weight(one: Running, weigh: Weigh) -> int:
    """Whether what stands in a place can be a function of this project, as `Weigh` says it."""
    if one.answer or one.front and not one.written and not one.unread:
        return weigh(*(one.answer or one.front[0]))
    return 0 if one == Running() else 2


def _listed(code: Code, opening: int, unread: Running, inside: Callable[[int, int], Running]) -> Running:
    """What runs where `[signedIn, list]` stands, or `(list)`."""
    held = [inside(*span) for span in code.parts(opening)]
    if held and held[-1] == Running() and any(one != Running() for one in held):
        return unread  # `[OrdersController, "list"]`
    return held[-1]._replace(front=(*(name for one in held[:-1] for name in one.names), *held[-1].front)) if held else Running()


def _entered(code: Code, opening: int, inside: Callable[[int, int], Running]) -> Running:
    """What runs of an object such as `{ preHandler: signedIn, handler: list }`. Of one with none of these entries nothing is known to."""
    entries = code.entries(opening)
    held = [inside(*(span if span[0] < span[1] else (span[1] - len(key), span[1]))) for key in RUNS if (span := entries.get(key))]
    return held[-1]._replace(front=(*(name for one in held[:-1] for name in one.names), *held[-1].front)) if held else Running()
