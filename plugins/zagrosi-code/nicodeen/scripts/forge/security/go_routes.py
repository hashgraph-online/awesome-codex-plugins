"""Read the routes of Go: its own server, chi, gin, echo, fiber and their groups."""

from __future__ import annotations

import functools
import re
from collections.abc import Iterator
from pathlib import PurePosixPath

from . import meanings as _meanings
from .addresses import addresses, join_address
from .caller_checks import Door
from .project_code import Sources
from .route_files import GO_GROUPS, GO_MADE, GO_MAKER, VERBS
from .constants import block_around, value
from .scanned_code import Code, Scope, scope_at

# A method or `Handle` on a router, or on a group of one.
_GO_VERBS = {**{form(verb): verb for verb in VERBS for form in (str, str.title)}, "Any": "ALL", "All": "ALL"}
GO_DOORS = {**_GO_VERBS, **dict.fromkeys(("HandleFunc", "Handle", "HandlerFunc", "Handler", "Method", "MethodFunc", "Add", "Match"), "ALL")}
GO_ON = re.compile(rf"(?<![\w.)\]])(?P<on>[A-Za-z_]\w*(?:\.\w+)*?)(?=\s*\.\s*(?:{'|'.join(GO_DOORS)}|With|Group|Path|PathPrefix|Combo|Methods)\s*\()")
GO_ROUTERS = re.compile(r"^(?:r|e|g|api|v\d|app|mux|http|router|\w*(?:[rR]outer|[gG]roup|[mM]ux))$")
GO_METHOD = re.compile(r"^(?:\w+\.Method([A-Z][a-z]+)|\"([A-Z]+)\")$")
GO_PUT = re.compile(r"\A\$\{(?:\w+\.Method([A-Z][a-z]+)|[\w.]+)\}\s+(?=\S)")  # `mux.HandleFunc(http.MethodPost+" /orders", add)`
GO_SEVERAL = re.compile(r"\[\]string\b|[\w.]*(?i:methods|verbs)\w{0,40}\Z")  # What gin's and Echo's `Match` takes first. A rule for who may do what has one as well: `rule.Match(method, path, role)`.
GO_NAMED = re.compile(r"\"([A-Za-z]+)\"|\bMethod([A-Z][a-z]+)\b")
GO_ADDS = re.compile(r"labstack/echo|gofiber/fiber")  # Whose routers have an `Add(method, path, handler)`. A cache has one as well.
GO_WRITTEN = re.compile(r"([A-Z]+)[ \t]+(?=\S)")  # Go's own server: "DELETE /orders/{id}".
GO_HOST = re.compile(r"\A(?:(?:[\w-]+\.)+[\w-]+|localhost)(?::\d+)?(?=/)")  # and "api.example.com/orders".
GO_SERVED = re.compile(r"\b(?:ListenAndServe(?:TLS)?|Serve(?:TLS)?)\(.*,\s*nil\s*\)|\bhttp\.Server\{")  # Go's own router, to which `http.HandleFunc` adds.
_WORD = re.compile(r"[\w.]+")
_BESIDE = re.compile(r"(?:(?<![\w.*\])}])(?<!\w[ \t])\w+\s*,\s*)+\Z")  # `public, ` in front of `admin chi.Router`, and not the type in `db Store, admin chi.Router`.


def typed(bare: str, match: re.Match[str]) -> list[re.Match[str]]:
    """The names that get the type of a router where `GO_MADE` has found one: `public, admin chi.Router` are two."""
    if not match["typed"]:
        return []
    front = _BESIDE.search(bare, max(0, match.start("typed") - 200), match.start("typed"))
    return [*_WORD.finditer(bare, front.start() if front else match.start("typed"), match.end("typed"))]


@functools.cache
def _held(sources: Sources, folder: str) -> frozenset[str]:
    """What the files of a package call their routers: `engine *gin.Engine` in a struct stands in one file, `s.engine.GET(…)` in another."""
    texts = [sources.code[file] for file in sources.go.folders.get(folder, ()) if file in sources.code]
    return frozenset(name[0] for text in texts for match in GO_MADE.finditer(text) for name in typed(text, match))


def _until(code: Code, at: int, end: int) -> int:
    """How far a name reaches that Go declares here: a parameter to the end of its function, `r := …` to that of its block, a field or a variable of the package everywhere."""
    opening = next(code.around(at), None)
    if opening is not None and code.bare[opening] == "(" and (body := re.compile(r"[^{}\n]*(?:interface\s*\{\}[^{}\n]*)?(?=\{)").match(code.bare, code.closing[opening])):
        return code.end(body.end())
    return block_around(code, at)[1] if re.match(r"\s*:=", code.bare[end:end + 20]) else len(code.bare)


def certain(code: Code, scope: Scope, word: str, at: int) -> bool:
    """Whether a router is for certain the one of a scope at a place. A member such as `s.admin` is where the same function has made it, and nothing else does."""
    if "." not in word:
        return scope.given == _meanings.place(code, word, at) >= 0
    begins, end = scope.given - len(word) + len(scope.name), scope.given + len(scope.name)
    given = re.findall(rf"\.\s*{scope.name}\s*(?:,[^=\n]*)?=(?!=)", code.bare)
    return code.bare[begins:end] == word and len(given) == 1 and [*code.around(at)][-1:] == [*code.around(begins)][-1:]


def _named(code: Code, match: re.Match[str]) -> list[tuple[int, int, str, re.Match[str]]]:
    """The names that a statement gives to routers and groups: where each stands and how far it reaches, with the call that makes its router."""
    if match["name"]:
        return [(match.start("name"), _until(code, *match.span("name")), match["name"], match)]
    found = []
    for name in _WORD.finditer(code.bare, *match.span("names")):  # `public, admin := r.Group("/v1"), r.Group("/admin")`
        if (at := value(code, name.end())) is not None and (made := GO_MAKER.match(code.bare, at)):
            own = name[0].rpartition(".")[2]
            found.append((name.end() - len(own), _until(code, *match.span("names")), own, made))
    return found


def grouped(code: Code, opening: int, loose: bool = True, alone: bool = False) -> tuple[str, int]:
    """The address of the group that a call makes, together with those that are made of it at once unless it stands `alone`, and where the last such call ends:
    `r.Group("/api").Group("/v1")`, `r.PathPrefix("/api").Subrouter()`."""
    path, close = "", code.end(opening) + 1
    for link, opened in ((GO_GROUPS[0], opening), *((link, opened) for link, _, opened in (() if alone else code.links(close)))):
        if link in GO_GROUPS and (spans := code.parts(opened)):
            path, close = join_address(path, "".join(addresses(code, *spans[0], loose)[:1])), code.end(opened) + 1
    return path, close


def go_scopes(code: Code) -> list[Scope]:
    """The routers and groups that a file makes or is given, each with the address it begins with there."""
    text, bare = code.text, code.bare
    scopes: list[Scope] = []
    for match in GO_MADE.finditer(bare):
        if match["typed"]:
            scopes += [Scope(name.start(), _until(code, *name.span()), name[0], on=name[0], made=False, given=name.start()) for name in typed(bare, match)]
            continue
        inside, own = match["inside"], match["inner"] or match["outer"]
        start = match.start("names" if match["names"] else 0)
        for given, end, own, made in [(match.start("inner") if match["inner"] else _meanings.place(code, own, start), code.end(match.start("inside")), own, match)] if inside else _named(code, match):
            opening, front, group = made.start("inside" if inside else "open"), made["outer" if inside else "on"], inside or made["group"]
            on = front.rpartition(".")[2]
            parent = scope_at(scopes, on, start)
            held = parent.asks if parent.asks and certain(code, parent, front, start) else ""
            first = opening if group else next((opened for link, _, opened in code.links(code.end(opening) + 1) if link in GO_GROUPS), None)  # `mux.NewRouter().PathPrefix("/api")`
            path, close = ("", opening) if first is None else grouped(code, first, not group or bool(parent.end or GO_ROUTERS.match(on)), bool(inside))
            # A group of routes: what its making asks holds for all of them, also behind the function that adds them, as in `m.Group("/orders", func() {…}, signedIn)`.
            asks = held + (" ".join((text[match.end("outer"):opening], *(text[slice(*span)] for span in code.parts(opening) if span[0] > match.end()))) if inside else text[made.start("on"):close] if group else "")
            scopes.append(Scope(start, end, own, join_address(parent.prefix, path) if path else parent.prefix, asks, (parent.on or on) if group else own,
                                bool(parent.end and parent.made) if group else True, given, front if group else ""))
    return scopes


def go_doors(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    text, bare, scopes = code.text, code.bare, go_scopes(code)
    for match in GO_ON.finditer(bare):
        on = match["on"].rpartition(".")[2]
        scope = scope_at(scopes, on, match.start())
        known = bool(scope.end) or any(one.name == on for one in scopes)  # Another function of the file makes it and can hand it on under this name.
        if not known and not GO_ROUTERS.match(on) and on not in _held(sources, PurePosixPath(name).parent.as_posix()):
            continue
        links = [(link, at, opening, code.parts(opening)) for link, at, opening in code.links(match.end())]
        named = [verb or word for link, _, opening, _ in links if link == "Methods" for word, verb in GO_NAMED.findall(text, opening, code.end(opening))]
        made = max((number for number, (link, *_) in enumerate(links, 1) if link == "Subrouter"), default=0)  # `r.PathPrefix("/api").Subrouter().HandleFunc("/orders", list)`
        hung, *own = [[one for link, _, _, spans in part if link in ("Path", "PathPrefix", "Combo") and spans for one in addresses(code, *spans[0], True)] for part in (links[:made], links[made:])]
        path = next(iter(*own), None)
        asks, under = scope.asks if scope.asks and certain(code, scope, match["on"], match.start()) else "", functools.reduce(join_address, hung, scope.prefix)
        for link, at, opening, spans in links:
            several = link == "Methods" and len(spans) > 1 and re.match(r"[\"`][/\"`]", text[spans[1][0]:])  # `m.Methods("GET, HEAD", "/orders", list)`
            if link not in GO_DOORS and not several or not spans:  # `g.Group("/user").Use(requireAdmin).POST("", create)` makes its group on the way.
                under = join_address(under, "".join(addresses(code, *spans[0], True)[:1])) if link in ("Group", "Party") and spans else under
                asks += text[at:code.end(opening) + 1] if link in ("With", "Group", "Use", "Combo") else ""
                continue
            verbs = re.findall(r"[A-Z]+", text[slice(*spans[0])] if text[spans[0][0]] in "\"`" else "") if several else [(found[1] or found[2]).upper() for start, end in spans[:1] if (found := GO_METHOD.match(text[start:end]))] or (
                [(word or verb).upper() for word, verb in GO_NAMED.findall(text, *spans[0])] if link == "Match" else [])
            if link == "Add" and not verbs and (len(spans) < 3 or not GO_ADDS.search(text) and not re.search(r"[mM]ethod", bare[slice(*spans[0])])) or link == "Match" and (
                    len(spans) < 3 or "go-chi/chi" in text or not verbs and not GO_SEVERAL.match(bare, *spans[0]) and not re.match(r"[\"`]/", text[slice(*spans[1])])):
                continue  # A cache has an `Add` as well, and chi and gorilla ask with `Match` whether a route is there.
            rest = spans[1:] if verbs or several or link in ("Handle", "Add", "Match", "Method", "MethodFunc") and len(spans) > 2 else spans  # `r.Handle(one.Method, one.Path, one.Handler)`
            found = [path] if path is not None and rest else addresses(code, *rest[0], known or link in ("Handle", "HandleFunc") and (match["on"] == "http" or bare[rest[0][0]] in "\"`")) if len(rest) > 1 else []
            behind = sources.follow(name, code, rest if path is not None else (rest[2:] + rest[1:2] if "labstack/echo" in text else rest[1:]) or rest)  # Echo names what comes first last.
            for one in found:
                one = GO_PUT.sub(lambda put: f"{(put[1] or 'all').upper()} ", one)
                said = GO_WRITTEN.match(one)
                written, address = (said[1], one[said.end():]) if said else ("", one)
                address = GO_HOST.sub("", address) if link in ("Handle", "HandleFunc") else address
                call = "\n".join(filter(None, (asks, code.settled(at, code.end(opening) + 1, idle=behind.idle), behind.text)))
                for verb in [written] if written in VERBS else verbs or [verb.upper() for verb in named] or [GO_DOORS.get(link, "ALL")]:
                    yield Door(verb, join_address(under, address), name, sources.line(name, rest[0][0]), call, behind.front, behind.missing, opening=opening)
