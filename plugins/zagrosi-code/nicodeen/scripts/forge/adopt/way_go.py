"""Read where a program of Go hangs up its routers and groups: `Mount`, `Route`, `StripPrefix`, and the functions that are given one."""

from __future__ import annotations

from collections import defaultdict
import functools
import re

from ..security import addresses as _addresses
from ..security import constants as _constants
from ..security import go_routes as _go_routes
from ..security import meanings as _meanings
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security import unread_calls as _unread_calls
from ..security.go_names import Kind
from . import way_handlers as _handlers
from .way import Project
from .way_hung import Part
from .way_whole import Whole

NAMED = re.compile(r"(?P<word>[A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*)(?!\w)")
FUNCTION = re.compile(r"^func\s+(?:\([^)\n]*\)\s*)?(?P<name>\w+)\s*\((?P<takes>[^{}]*?)\)[^{}\n]*\{", re.MULTILINE)
CALL = re.compile(r"(?:(?<![\w.])(?P<word>[A-Za-z_]\w*(?:\.\w+)*)|(?<=[)}])\s*\.\s*(?P<last>\w+))\s*(?P<open>\()")  # `users.Register(`, and the last of `users.New(db).Register(`
STRIPPED = re.compile(r"http\.StripPrefix\s*(?P<open>\()")
GROUP = re.compile(r"&?(?P<on>\w+(?:\.\w+)*?)(?:\.RouterGroup)?(?:\.(?:Group|PathPrefix|Party)\s*(?P<open>\()|\s*$)")  # `&router.RouterGroup` of gin is the router itself.
KEPT = re.compile(r"\b(?P<name>\w+)\s*:?=\s*func\(\s*\)\s*(?P<open>\{)")  # `addLines := func() {`
FRAMES = re.compile(rf"{_unread_calls.GO_FRAMES}|\bNewServeMux\(")
ADDING = re.compile(r"(?!\w*(?:Run|Serve|Listen|Print|Walk|Start|Dump|Log))[A-Z]\w*\Z")  # What may add routes to a router that it is given.
HANGS = {"Mount": re.compile(r"\.With\Z"), "Route": re.compile(r"\.With\Z"), "Handle": re.compile(r"\.With\Z"),  # What hangs up a handler, and what may stand between that and its router.
         "Handler": re.compile(r"\.(?:PathPrefix|Path|Methods|Host|Headers|Schemes|Queries|Name|NewRoute)\Z")}
HUNG = re.compile(r"\bStripPrefix\s*\(|\.\s*Mount\s*\(")
HANDED = re.compile(r"[(,]\s*\w+\.Group(?P<open>\()\s*\"[^\"\n]*\"\s*\)\s*[,)]")


class GoMounts(Whole):
    """Where the routers of a project's Go code hang."""

    def __init__(self, project: Project) -> None:
        super().__init__(project)
        self.takers: dict[str, list[tuple[Part, list[str]]]] = defaultdict(list)  # The functions that are given a router, with the names of what they take.

    def read_go(self) -> None:
        """Read each file that makes a router or a group, or hands one on."""
        groups = [name for name, text in self.sources.code.items() if name.endswith(".go") and (_route_files.GO_MADE.search(text) or HANDED.search(text))]
        for name in groups:
            code = self.sources.read(name)
            for match in FUNCTION.finditer(code.bare):
                routers = {name[0] for one in _route_files.GO_MADE.finditer(match["takes"]) for name in _go_routes.typed(match["takes"], one)}
                takes = [part.split() for part in match["takes"].split(",") if part.strip()]
                if routers:
                    self.takers[match["name"]].append((Part(name, None, match.start(), code.end(match.end() - 1) + 1), [own[0] if own[0] in routers else "" for own in takes]))
        for name in groups:
            self._go(name, self.sources.read(name))

    def _go(self, name: str, code: _scanned_code.Code) -> None:
        """`users.Register(api.Group("/users"))`, `r.Mount("/users", users.Routes())`, `r.Route("/users", users.Routes)` and `m.Group("/users", addUsers)`."""
        scopes = self.routers.go_scopes(name)

        def within(on: str, at: int) -> _scanned_code.Scope:
            return _scanned_code.scope_at(scopes, on.rpartition(".")[2], at)

        kept = {}  # The functions that one keeps for itself, each with the router to which it adds.
        for made in KEPT.finditer(code.bare) if ".Group(" in code.bare else ():
            if used := _go_routes.GO_ON.search(code.bare, made.end(), end := code.end(made.start("open"))):
                kept[made["name"]] = Part(name, None, made.start(), end + 1), used["on"]
        followed = set()
        for call in CALL.finditer(code.bare):
            on, _, own = (call["word"] or call["last"]).rpartition(".")
            if own in HANGS and not on and all(HANGS[own].search(code.bare, max(0, one - 40), one) for one in code.before(call.start("open"))[2]):
                on = self.routers.written(name, call.start("open"))  # `r.With(signedIn).Mount("/admin", admin())` and `r.PathPrefix("/admin").Handler(admin())`
            if call["word"] and "." in call["word"] and own not in self.takers and self._adds_elsewhere(name, code, scopes, call):
                self.handed.append((name, None))
            if own not in self.takers and own != "Group" and own not in HANGS and call["word"] not in kept or re.search(r"\bfunc\s+(?:\([^)\n]*\)\s*)?$", code.bare[max(0, call.start() - 200):call.start()]):
                continue
            spans, front = code.parts(call.start("open")), within(on, call.start())
            if own in HANGS and len(spans) == (1 if own == "Handler" else 2) and (front.end or _go_routes.GO_ROUTERS.match(front.name)):
                stripped = STRIPPED.match(code.bare, *spans[-1])  # `mux.Handle("/api/", http.StripPrefix("/api", api))`
                path, hung = ((code.parts(stripped.start("open")) if stripped else []) + [spans[0], spans[-1]])[:2]
                if _scanned_code.INLINE.match(code.bare, *hung):
                    continue
                parts = self._go_routes(name, code, scopes, *hung)
                if not parts and own in ("Mount", "Route") and not re.compile(rf"\bfunc\s+\([^()\n]*\)\s*{own}\b[^{{}}\n]*\Z").search(code.bare, 0, _meanings.function_around(code, call.start())[0]):
                    self._lose(name, call.start())  # And not in the `Mount` of a router of the project's own.
                does = "StripPrefix" if stripped else self.routers.mounts(name, on, call.start()) if own == "Mount" else own
                rests = None if does in ("", "Route") else does == "Mount" or does == "Handle" and code.text[spans[0][0]:spans[0][1]].rstrip().endswith(('*"', "*`"))  # `r.Handle("/users/*", users)` of chi
                ahead = _addresses.addresses(code, *path, True)[:1] if does not in ("Handle", "Handler") else [""]
                for part in parts:
                    self._hang(part, name, call.start(), [one if rests is False else _addresses.join_address(front.prefix, one) for one in ahead],
                               bool(does) and not _go_routes.GO_WRITTEN.match(code.text, spans[0][0] + 1), given=hung[0], on=on, rests=rests)  # `"GET /api/"` lets no other method pass.
            elif call["word"] in kept and not spans or own == "Group" and len(spans) > 1 and (word := NAMED.match(code.bare, *spans[1])) and word["word"] in kept:
                part, router = kept[word["word"] if spans else call["word"]]
                prefix = front.prefix if spans else within(router, call.start()).prefix
                self._hang(part, name, call.start(), [_addresses.join_address(prefix, "".join(_addresses.addresses(code, *spans[0], True)[:1])) if spans else prefix],
                           stood=within(router, part.start).prefix, on=on if spans else router)
            elif own in self.takers and not _scanned_code.in_interface(code, call.start()):
                places = self.sources.go.called(name, call.start("open"))
                meant = [one for one in self.takers[own] if any(one[0].file == file and one[0].start <= at < one[0].end for file, at in places)]
                may = meant or self.takers[own]
                if len(may) > 1 and not (may := [] if meant or not on or on in self.sources.go.imports(name) or not self._once(own) else self.methods(own)):
                    if any(GROUP.match(code.bare, *span) and within(GROUP.match(code.bare, *span)["on"], call.start()).end for span in spans):
                        self._lose(name, call.start())
                    continue
                for part, (start, end), taken in ((part, *one) for part, takes in may for one in zip(spans, takes)):
                    given = GROUP.match(code.bare, start, end) if taken else None
                    if not given:
                        self._lose(name, call.start()) if taken else None
                        continue
                    prefix = within(given["on"], call.start()).prefix
                    if given["open"]:
                        prefix = _addresses.join_address(prefix, _go_routes.grouped(code, given.start("open"))[0])
                        self.handed.append((name, part))
                        followed.add(given.start("open"))
                    self._hang(part._replace(router=taken), name, call.start(), [prefix], bool(meant), on=given["on"])
        self.handed += [(name, None) for given in HANDED.finditer(code.text) if given.start("open") not in followed]

    @functools.cache
    def methods(self, name: str) -> list[tuple[Part, list[str]]]:
        """Each method of this name, where all of them take a router: `one.Register(r)` is one of these, whatever `one` is. Otherwise none."""
        made = re.compile(rf"^func\s*\([^)\n]*\)\s*{name}\s*\(", re.MULTILINE)
        found = {(file, match.start()) for file, text in self.sources.code.items() if file.endswith(".go") and name in text for match in made.finditer(self.sources.read(file).bare)}
        known = [one for one in self.takers.get(name, ()) if (one[0].file, one[0].start) in found]
        return known if len(known) == len(found) else []

    def _once(self, name: str) -> bool:
        """Whether the program calls a method of this name in one place only."""
        call = re.compile(rf"(?:(?<![\w.])(?P<on>\w+))?\.\s*{name}\s*\(")
        return sum(one["on"] not in self.sources.go.imports(file) for file, text in self.sources.code.items() if file.endswith(".go") and name in text and file not in self.sources.tests
                   for one in call.finditer(self.sources.read(file).bare)) == 1

    def _adds_elsewhere(self, name: str, code: _scanned_code.Code, scopes: list[_scanned_code.Scope], call: re.Match[str]) -> bool:
        """Whether a function of a package that is not read here gets a router and gives nothing back: `pprof.Register(r)`."""
        head, _, own = call["word"].partition(".")
        return ("." in self.sources.go.imports(name).get(head, "").partition("/")[0] and ADDING.match(own) is not None and FRAMES.search(code.text) is not None
                and re.compile(r"(?:^|[;{])[ \t]*\Z", re.MULTILINE).search(code.bare, max(0, call.start() - 80), call.start()) is not None
                and any(_scanned_code.scope_at(scopes, code.bare[start:end].strip(), start).end for start, end in code.parts(call.start("open"))) and not self.sources.go.called(name, call.start("open")))

    def _go_routes(self, name: str, code: _scanned_code.Code, scopes: list[_scanned_code.Scope], start: int, end: int, steps: int = 8) -> list[Part]:
        """The routes that `Mount` is given: `api`, `users.Routes()`, `users.New(db).Routes()` or, by its name alone, `users.Routes`. What a function wraps in
        something that runs before, `logging(api)`, are those of the handler that it takes."""
        end = start + len(code.bare[start:end].rstrip())
        local = _scanned_code.scope_at(scopes, code.bare[start:end], start)
        if local.end:
            root = _scanned_code.scope_at(scopes, local.on, start)
            return [Part(name, root.name, root.start, root.end)]
        opened = code.opening.get(end - 1)
        places = self.sources.go.function(name, start, end) if opened is None else self.sources.go.called(name, opened)
        there = self.sources.read(places[0][0]) if len(places) == 1 else None
        spans = code.parts(opened) if opened is not None and code.bare[opened] == "(" and steps and (there or not places) else []
        if wrapped := [span for number, span in enumerate(spans) if not there or _handlers.wraps(there, places[0][1], number)]:
            return [part for span in wrapped for part in self._go_routes(name, code, scopes, *span, steps - 1)]
        if not places and steps and re.fullmatch(r"\w+", code.bare[start:end]) and (one := _meanings.nearest(code, _meanings.near(code, code.bare[start:end], start))) and one.how == "assigned":
            value = _constants.value(code, one.end)  # `logged := logging(api)`
            return self._go_routes(name, code, scopes, value, code.until(value), steps - 1) if value is not None else []
        if not there:
            return []
        part = self._extent(*places[0])
        given = _handlers.returned(there, body) if opened is not None and (body := there.bare.find("{", there.end(there.bare.find("(", part.start)))) > 0 else []
        if len(given) == 1 and given[0]["what"] == "func":  # `func Routes(db *DB) func(chi.Router) { return func(r chi.Router) {`
            return [Part(part.file, None, given[0].start("what"), there.end(there.bare.find("{", there.end(there.bare.find("(", given[0].start("what"))))) + 1)]
        return [part]

    @functools.cache
    def may_hang(self, kind: Kind | None) -> bool:
        """Whether the project may put an address in front of a type that answers requests itself, or take one off: a call hangs up what can be one, or a request is
        changed on its way."""
        return kind is None or any(_handlers.CHANGED.search(code.bare) or any(self._may_be(name, *span, kind) for call in HUNG.finditer(code.bare) for span in code.parts(call.end() - 1)[1:2])
                                   for name, text in self.sources.code.items() if name.endswith(".go") and ("http" in text or "Mount" in text) and (code := self.sources.read(name)))

    def _may_be(self, file: str, start: int, end: int, kind: Kind, steps: int = 6) -> bool:
        """Whether a handler that stands here can be one of this type. A router by its name is none, and nor is what a package makes of others."""
        code, go = self.sources.read(file), self.sources.go
        end = start + len(code.bare[start:end].rstrip())
        opened, head = code.opening.get(end - 1), re.compile(r"\w*").match(code.bare, start)[0]
        if code.bare[start:start + 1] in tuple("\"`0123456789") or _scanned_code.scope_at(self.routers.go_scopes(file), code.bare[start:end].rpartition(".")[2], start).end:
            return False
        if not steps or opened is None or code.bare[opened] != "(":
            found = go.valued(file, start, end)
            return not found or found == kind or found.name == "Handler" or found.own and found.name not in go.structs(found.package)
        if len(places := go.called(file, opened)) != 1:
            return bool(places) or head not in go.imports(file) or go.package(head, file) is not None or any(self._may_be(file, *span, kind, steps - 1) for span in code.parts(opened))
        other, at = places[0]
        there = self.sources.read(other)
        if wrapped := [span for number, span in enumerate(code.parts(opened)) if _handlers.wraps(there, at, number)]:
            return any(self._may_be(file, *span, kind, steps - 1) for span in wrapped)
        given = _handlers.returned(there, there.bare.find("{", there.end(there.bare.find("(", at))))
        return not given or any(self._may_be(other, one.start("what"), there.until(one.start("what")), kind, steps - 1) for one in given)
