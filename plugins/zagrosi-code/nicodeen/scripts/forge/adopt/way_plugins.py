"""Read what `register` of Fastify and of hapi hangs up, and under which address: `fastify.register(orders, { prefix: "/orders" })`.

Fastify takes no address for a plugin that `fp(…)` of fastify-plugin made: that answers where the one does on which it is registered."""

from __future__ import annotations

from collections.abc import Iterator
import re
from typing import NamedTuple

from ..security import addresses as _addresses
from ..security import constants as _constants
from ..security import held_members as _held_members
from ..security import module_files as _module_files
from ..security import scanned_code as _scanned_code
from ..security.meanings import Unsure
from ..security.project_code import Sources

MADE = re.compile(r"(?P<word>[\w$]+)\s*(?:<[^(){};]*>\s*)?(?P<open>\()")
NAMED = re.compile(r"[A-Za-z_$][\w$]*(?:\s*\.\s*[A-Za-z_$][\w$]*)*\s*")
ADDRESSED = re.compile(r"(?:[pP]refix|[pP]ath|[eE]ndpoint|[rR]oute|[uU]rl)\Z")
OPEN = re.compile(r"fastify-plugin|\bskip-override\b")  # What makes a plugin one without an address of its own.


class Plugin(NamedTuple):
    """What a call registers, and where that stands."""
    start: int
    end: int
    kept: bool | None = True  # Whether the address counts with which it is registered, None where nobody knows,
    place: tuple[str, int] | None = None  # and the function that a member of something is, `register(shop.routes)`, or that `fp(…)` was given.


def plugin(sources: Sources, near: str, start: int, end: int) -> Plugin:
    """What is registered here. `fp(orders)` stands for `orders`."""
    code = sources.read(near)
    if (kept := _kept(sources, near, start)) is not True:
        return Plugin(*(code.parts(code.bare.index("(", start)) or [(start, end)])[0], kept)
    if _held_members.FUNCTION.match(code.bare, start, end):
        return Plugin(start, end)
    required, named = _module_files.REQUIRED.match(code.text, start, end), NAMED.fullmatch(code.bare, start, end)
    words = re.findall(r"[\w$]+", named[0]) if named else []
    module = sources.modules.script(required["path"], near) if required else sources.modules.imports(near).get(words[0], ("",))[0] if words else ""
    file = sources.modules.file(module, near) or near
    try:
        if required and file == near or not required and not words:
            raise Unsure(code.bare[start:end])
        member = words[:1] == ["this"]
        place = sources.scripts.exported(file, "default") if required else sources.scripts.place(words[member:], near, member, start)
    except Unsure:
        return Plugin(start, end, None if len(words) > 1 or any(OPEN.search(sources.code.get(one, "")) for one in (near, file)) else True)
    there = sources.read(place[0])
    named = _held_members.NAMED.match(there.bare, place[1])
    value = _constants.value(there, named.end()) if named else None  # `const orders = fp(…)`
    if (kept := _kept(sources, place[0], made := place[1] if value is None else value)) is not True:
        return Plugin(start, end, kept, _given(sources, place[0], made))
    if not _held_members.takes(there, place[1]):
        return Plugin(start, end, None if OPEN.search(there.text) else True)
    return Plugin(start, end, True, place if len(words) > 1 else None)


def _given(sources: Sources, file: str, at: int) -> tuple[str, int] | None:
    """Where the function is written that a call takes which begins here: `fp(orders, { name: "orders" })`."""
    code = sources.read(file)
    start, end = next(iter(code.parts(code.bare.index("(", at))), (at, at))
    if _held_members.FUNCTION.match(code.bare, start, end):
        return file, start
    try:
        place = sources.scripts.place([code.bare[start:end]], file, False, start) if re.fullmatch(r"[\w$]+", code.bare[start:end]) else None
    except Unsure:
        return None
    return place if place and _held_members.takes(sources.read(place[0]), place[1]) else None


def _kept(sources: Sources, file: str, at: int) -> bool | None:
    """Whether what begins here is no plugin that `fp(…)` made. With `encapsulate` that depends on what it is given."""
    code = sources.read(file)
    made = MADE.match(code.bare, at)
    if not made or sources.modules.imports(file).get(made["word"], ("",))[0] != "fastify-plugin":
        return True
    return None if "encapsulate" in code.bare[at:code.end(made.start("open"))] else False


def registered(code: _scanned_code.Code, spans: list[tuple[int, int]]) -> Iterator[tuple[int, int, list[str], bool, bool]]:
    """What `register(shop, { prefix: "/shop" })` of Fastify and `register({ plugin: shop, routes: { prefix: "/shop" } })` of hapi hang up, and where."""
    beside = _prefix(code, spans[1][0]) if len(spans) > 1 else (None, True)
    for start, end in code.parts(spans[0][0]) if code.bare[spans[0][0]] == "[" else spans[:1]:
        given = code.setting(start, "plugin")[0] if code.bare[start] == "{" else None
        own, sure = prefix, _ = _prefix(code, start) if given else (None, True)  # What stands beside the plugin comes first.
        if sure and not own:
            prefix, sure = beside
        yield *(given or (start, end)), _addresses.addresses(code, *prefix, True) if prefix else [""], sure, bool(own)


def _prefix(code: _scanned_code.Code, start: int) -> tuple[tuple[int, int] | None, bool]:
    """Where the settings of a plugin say its address, `{ prefix: "/shop" }` or `{ routes: { prefix: "/shop" } }`, and whether they can say no other."""
    if code.bare[start] != "{":
        return None, False
    (prefix, sure), (routes, whole) = code.setting(start, "prefix"), code.setting(start, "routes")
    if prefix or not routes:
        return prefix, sure
    inner, certain = code.setting(routes[0], "prefix") if code.bare[routes[0]] == "{" else (None, False)
    return inner, whole and certain


def addressed(code: _scanned_code.Code, settings: list[tuple[int, int]]) -> bool:
    """Whether a plugin of a package is told at which address to answer: `{ prefix: "/files/" }`, `{ routePrefix: "/docs" }`."""
    told = code.entries(settings[0][0]) if settings and code.bare[settings[0][0]] == "{" else {}
    return any(ADDRESSED.search(key) and code.text.startswith(('"/', "'/", "`/"), start) for key, (start, _) in told.items())
