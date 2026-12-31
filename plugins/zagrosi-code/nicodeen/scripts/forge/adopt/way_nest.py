"""Tell whether the servers on which a program's controllers answer start the program, or can hang under an address inside another one.

NestJS makes its server itself, `app.getHttpAdapter().getInstance()`, or is told one, `new ExpressAdapter(server)`. `Served` follows the first as `Uses`
follows a router, and `Whole` asks of the second what it asks of any. Where that is not known, all addresses of controllers are marked."""

from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
import functools
from pathlib import PurePosixPath
import re

from ..security import held_members as _held_members
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security.meanings import before
from ..security.project_code import Sources
from .way_hung import Hangers
from .way_routers import LISTS, Made
from .way_uses import THING, Path, Uses, callee

MOST = 20  # A file with more servers than that is not read.
INSTANCE = re.compile(r"[?!]?\.\s*getInstance\s*(?:<[\w\s.,<>]{0,100}>\s*)?\(")
MAKES = re.compile(r"(?<![\w$.])create(?:Express|Koa)Server\s*\(")
USED = ("getInstance", r"Adapter\b", r"(?:Express|Koa)Server\b")
ADAPTER = r"\w{0,40}(?:Express|Fastify|Hono|Koa)\w{0,40}Adapter"  # Those of queues, databases and sockets are told no server.
EXTENDS = re.compile(rf"\bclass\s+(\w+)\s+extends\s+(?:{ADAPTER}|AbstractHttpAdapter)\b")  # A project can have one of its own.
TOLD = re.compile(r"(?<![\w$.])(?:new\s+(?P<kind>\w+)|use(?:Express|Koa)Server)\s*\(")
WRITTEN = re.compile(r"(?P<name>[\w$]+(?:\s*\.\s*[\w$]+)*)(?:!|\s+(?:as|satisfies)\b[^()]*)?")
CLASS = re.compile(r"(?:\A|\.)\s*[A-Z][\w$]*\Z")
KIND = r"(?<![\w$]){0}\s*(?:[?!]?:\s*(?P<type>(?:[\w$]+\.)*[A-Z][\w$]*)(?![\w$.])|(?:[?!]?:[^=;\n]{{0,200}})?=\s*new\s+(?P<made>[\w$.]+))"
TOP = re.compile(r"([\"'`])/?\1")
HANGS = re.compile(r"\.\s*(?P<how>use|route|register|mount)\s*(?:<[^<>()]{0,100}>\s*)?\(")
# `server.emit("request", req, res)` hands on requests to a server of any name, and `server.listeners("request")[0]` gives what answers them.
ASKED = re.compile(r"\bemit\s*\(\s*[\"'`]request[\"'`]\s*,[^,()]{1,80},[^,()]{1,80}\)|\b(?:l|rawL)isteners\s*\(\s*[\"'`]request[\"'`]\s*\)")
OTHER = re.compile(r"\bgetHttpServer\b")  # What NestJS has besides, which answers like the server.
MODULE = re.compile(r"@Module\s*(?P<open>\()")
NAMED = re.compile(r"\bclass\s+(\w+)")


def forgotten(sources: Sources) -> set[str]:
    """The controllers that only such modules list as nothing names on the way from where the program starts. Those answer nobody."""
    scripts = {file: text for file, text in sources.code.items() if PurePosixPath(file).suffix.lower() in _route_files.JS}
    modules: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
    for file in (file for file, text in scripts.items() if "@Module" in text):
        code = sources.read(file)
        for match in MODULE.finditer(code.bare):
            if (named := NAMED.search(code.bare, code.end(match.start("open")))) and (body := _held_members.body_of(code, named.end())):
                modules[file].append((match.start(), code.end(body), named[1]))
    names, told, listed = {name for held in modules.values() for *_, name in held}, defaultdict(set), defaultdict(set)
    unnamed = any("default" in scripts[file] for file in modules)  # `import Cats from "./cats.module"` doesn't say what the module is called.
    for file, text in scripts.items() if names else ():
        called = {name: {name} for name in names.intersection(re.findall(r"\w+", text))}
        for word, (module, own) in sources.modules.imports(file).items() if called or unnamed else ():  # `import { CatsModule as Cats } from "./cats.module"`
            if meant := names & {own} or {name for *_, name in modules.get(sources.modules.file(module, file) or "", ()) if own == "default"}:
                called[word] = called.get(word, set()) | meant
        if (lists := "ontrollers" in text) or called:
            code, held, imports = sources.read(file), modules[file], sources.modules.statements(file)

            def around(at: int) -> str:
                number = bisect_right(held, at, key=lambda one: one[0]) - 1
                return held[number][2] if number >= 0 and at < held[number][1] else ""
            for word, meant in called.items():
                places = {around(at) for at in code.words.get(word, ()) if not any(one.start <= at < one.end for one in imports)}
                for name in meant:
                    told[name] |= places
            for match in LISTS.finditer(code.bare) if lists else ():
                listed[around(match.start())].update(re.findall(r"\w+", code.bare[match.end():code.until(match.end())]))
    reached, more = {""}, True
    while more:
        reached |= (more := {name for name, by in told.items() if name not in reached and not by.isdisjoint(reached)})
    left = {word for name, words in listed.items() if name not in reached for word in words}
    return left.difference(*(listed[name] for name in reached)) if len(reached) > 1 else set()  # Where none is named, the code doesn't show with which the program starts.


@functools.cache
def hanging(code: _scanned_code.Code) -> list[tuple[int, int]]:
    """The calls that can hang a server up with an address in front, without those inside of them: `site.use(server)` puts nothing there."""
    found = [(0, 0)]
    for match in HANGS.finditer(code.bare):
        if (opening := match.end() - 1) > found[-1][1] and (match["how"] != "use" or len(code.parts(opening)) > 1):
            found.append((opening, code.end(opening)))
    return found[1:]


def own_adapters(texts: Iterable[str]) -> set[str]:
    return {name for text in texts if "Adapter" in text for name in EXTENDS.findall(text)}


def _adapts(code: _scanned_code.Code, held: str) -> bool:
    """Whether what is written so may be an adapter: not `Database`, which gives the one of its class, nor `this.redis` beside `private redis: RedisService`."""
    if "dapter" in held or held == "this" or CLASS.search(held):
        return "dapter" in held or held == "this" and "dapter" in code.bare
    kinds = _kinds(code, re.split(r"\W+", held.rstrip("?! \n"))[-1])
    return not kinds or any("dapter" in kind or kind.endswith("HttpServer") for kind in kinds)


@functools.cache
def _kinds(code: _scanned_code.Code, name: str) -> list[str]:
    """The types that a file gives what it calls so."""
    return [one["type"] or one["made"] for one in re.finditer(KIND.format(re.escape(name)), code.bare)]


def servers(code: _scanned_code.Code) -> Iterator[tuple[int, int]]:
    """Where each expression begins and ends that gives the server which NestJS or routing-controllers made, or that may do so."""
    for match in INSTANCE.finditer(code.bare):
        at = before(code, match.start())
        start = code.begins(at)
        if _adapts(code, code.bare[max(start, at - 200):at]):
            yield start, code.end(match.end() - 1) + 1
    for match in MAKES.finditer(code.bare):
        yield match.start(), code.end(match.end() - 1) + 1


def told(code: _scanned_code.Code, own: set[str]) -> Iterator[tuple[int, int]]:
    """Where what stands begins and ends that an adapter for NestJS or routing-controllers is told first."""
    for match in TOLD.finditer(code.bare):
        if not match["kind"] or match["kind"] in own or re.fullmatch(ADAPTER, match["kind"]):
            yield from code.parts(match.end() - 1)[:1]


class Served(Uses):
    """The way of the servers that NestJS made. `certain` says of a call that hangs something up whether all is known that is done with what it stands on."""

    def __init__(self, hangers: Hangers, made: Iterable[tuple[str, int, int]], certain: Callable[[str, int], bool]) -> None:
        super().__init__(hangers, Made("", -1, -1, False), False)
        self.certain = certain
        for one in made:
            self._follow(*one, ())

    def know(self) -> set[tuple[str, int]]:
        self._walk()
        return self.passed

    def _used(self, file: str, code: _scanned_code.Code, start: int, end: int, path: Path) -> None:
        opening, front = next(code.around(start), None), before(code, start)
        *others, last = code.parts(opening) if opening is not None and code.bare[opening] == "(" and callee(code, opening)[1].endswith(".use") else [(0, 0)]
        if path in ((), (THING,)) and last == (start, end) and all(TOP.fullmatch(code.text, *one) for one in others):  # `site.use(server)`
            if not self.certain(file, opening) or any(address.strip("/") for address in self.hangers.over(file, opening)):
                self._stop(file, start)
        elif code.bare[front - 2:front] in ("??", "||"):  # `server = server ?? (await start())`
            self._follow(file, code.begins(before(code, front - 2)), end, path)
        else:
            super()._used(file, code, start, end, path)
