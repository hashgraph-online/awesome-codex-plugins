"""Follow a route through the calls that hang up its router, to the address that a caller uses.

`Hung` is one such call, which `Mounts` reads out of the code of each language. A router can hang under another, and that one under a third: `Hangers` goes up
from call to call and puts their addresses together."""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
import functools
from pathlib import PurePosixPath
import re
import sys
from typing import NamedTuple

from ..security import addresses as _addresses
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security import script_routes as _script_routes
from ..security.caller_checks import Door
from .way import ASIDE, Project
from .way_members import Members
from .way_routers import PY_ROUTER, On, Routers, nest

PLAIN = re.compile(r"\bStaticFiles\b|\bpath\(|\b(?:APIRouter|Blueprint|FastAPI|Flask|Starlette)\(")  # What adds no route, or none yet.
ADMIN = re.compile(r"\s*class\s+\w+\s*\([^()]*AdminSite\b")  # An own site of Django's admin has the pages of the package besides those that it adds.
# Where "/" below "/orders" answers at "/orders/" alone: the kind of file, what it names, what the project has to say for that, and what it may not say.
STRICT = tuple((suffix, *(None if said is None else re.compile(said) for said in rest)) for suffix, *rest in (
    (".py", "", r"\bredirect_slashes\s*=\s*False\b", None), (".py", r"\baiohttp\b", None, r"\bnormalize_path_middleware\b"),
    (".go", r"\blabstack/echo\b", None, r"TrailingSlash\w*\("), (".go", r"\bgorilla/mux\b", None, r"\bStrictSlash\(\s*true\b"), (".rs", r"\bactix_web\b", None, r"\bNormalizePath\b")))
DEEP = 200  # Calls that hang each other up, one inside the next, that are followed.
APP_ROUTER = re.compile(r"(?<![\w.])(?!(?:self|cls)\b)(?P<on>\w+)\s*\.\s*$")  # aiohttp's `app.router` has the application's own routes.


class Hung(NamedTuple):
    """One call that hangs routes under an address: those of a router, those in a part of a file or all of a file."""
    near: str  # The file of the call,
    at: int  # and where in it that is.
    path: str
    router: str | None = None
    start: int = 0
    end: int = sys.maxsize
    shown: bool = False  # Whether the door finder has put this address in front already,
    inline: bool = False  # and whether it does so at any depth.
    replaces: bool = False  # Flask lets go of the address that a blueprint begins with.
    stood: str = ""  # What the door finder put in front as the routes stand below it, which `path` holds as well.
    on: str | None = None  # The router on which the call hangs them, where it does not stand on that itself: `addOrders(app)`.
    sure: bool = True  # Whether the code proves the address, and that these are the routes.
    place: int = -1  # Where the router gets its name,
    given: int = -1  # and where the call names what it hangs up.
    alone: bool = False  # hapi puts nothing in front of an address that stands beside the plugin.
    rests: bool | None = None  # In Go: whether a router of the same kind sees only what this one leaves of an address, as chi's do. All others see the request's own, less what `StripPrefix` took off.


class Part(NamedTuple):
    """The routes that a call hangs up."""
    file: str
    router: str | None = None
    start: int = 0
    end: int = sys.maxsize
    sure: bool = True
    place: int = -1


def under(prefix: str, path: str) -> str:
    """An address below another, with the slash at its end that the project writes."""
    return f"{prefix.rstrip('/')}/{path.strip('/')}{'/' if path.endswith('/') else ''}" if path.strip("/") else prefix or "/"


class Hangers:
    """What hangs up the routers of a project."""

    def __init__(self, project: Project) -> None:
        self.project, self.sources, self.modules = project, project.sources, project.sources.modules
        self.hung: dict[str, list[Hung]] = defaultdict(list)
        self.routers, self.nest, self.members = Routers(project), nest(project), Members(self.sources)
        self.lost: list[tuple[str, int]] = []  # The files and lines of calls that hang up what was not found,
        self.handed: list[tuple[str, Part | None]] = []  # the files that hand a group of routes to a function,
        self.hangs: dict[str, set[int]] = defaultdict(set)  # where in each file something is hung up,
        self.followed: dict[str, dict[int, list[Part]]] = defaultdict(lambda: defaultdict(list))  # and what the calls that were read hang up, by the place where they name it.
        self.idle: set[tuple[object, ...]] = set()  # Uses of a router in which nothing happens to it, `self.router.get(…)`, whichever one it is.

    def addresses(self, door: Door) -> list[str]:
        """Each address under which a route answers, with a slash at its end where the project writes `/orders/`, or `/` in a framework that answers with that alone."""
        found, written = self._addresses(door), self._written(door)
        return [one if one.endswith("/") else f"{one}/" for one in found] if written.endswith("/") and (len(written) > 1 or self._strict(door.file)) else found

    def _written(self, door: Door) -> str:
        """The address of a route as the code writes it there."""
        code, at = self.sources.read(door.file), door.opening
        if at is None or code.bare[at] != "(":
            return door.path
        if door.file.endswith(".rs"):  # Where this is the call that names what answers: `.route("/", web::get().to(list))`
            return code.text[code.start(door.line):at].rpartition('"')[0].rpartition('"')[2]
        return next((paths[0] for span in code.parts(at)[:2] if (paths := _addresses.addresses(code, *span, False)) and paths[0].startswith("/")), "")

    @functools.cache
    def _strict(self, file: str) -> bool:
        """Whether a file's framework takes `/orders` and `/orders/` for two addresses."""
        suffix, text = PurePosixPath(file).suffix.lower(), self.sources.code[file]
        return any(suffix == kind and names.search(text) and (not needs or self._says(suffix, needs)) and not (lifted and self._says(suffix, lifted)) for kind, names, needs, lifted in STRICT)

    @functools.cache
    def _says(self, suffix: str, what: re.Pattern[str]) -> bool:
        return any(name.endswith(suffix) and what.search(text) for name, text in self.sources.code.items())

    def _addresses(self, door: Door) -> list[str]:
        code, suffix = self.sources.read(door.file), PurePosixPath(door.file).suffix.lower()
        own = self.project.known(door.path if re.match(r"[/$*^(]", door.path) else f"/{door.path}", door.file, code.start(door.line) if door.opening is None else door.opening)
        if door.opening is None and suffix != ".rs":
            return [under(self.nest.prefix, own)] if self.nest.prefix and suffix in _route_files.JS and _script_routes.BASE.search(code.bare) else [own]
        at = code.start(door.line) if door.opening is None else door.opening
        on = self._on(door.file, at)
        begins, shown = self._begins(door.file, on)
        covering = self._covering(door.file, at, on)
        if apart := shown and any(one.replaces for one in covering):  # The same blueprint may stand elsewhere under its own address as well.
            own = f"/{own.removeprefix(begins).lstrip('/')}"
        if stood := next((one.stood for one in covering if one.stood), ""):
            own = f"/{own.removeprefix(stood).lstrip('/')}"
        here, others = tuple(one for one in covering if one.shown), tuple(one for one in covering if not one.shown)
        meant = [one for one in here if self._fronts(one, door)]
        ways = [(own, self.over(door.file, at, None if door.opening is None else door, others if here else (), apart=apart))] if meant or not here else []
        if here and others:  # Hung up in its own file, which the door finder put in front, and by another one, which has nothing to do with that.
            held = next((path for one in meant if (path := one.path.rstrip("/")) and own.startswith(f"{path}/")), "")
            ways.append((own.removeprefix(held), self.over(door.file, at, door, here)))
        return list(dict.fromkeys(under(front, path) if front else path for path, fronts in ways for front in fronts or [""]))

    def over(self, file: str, at: int, door: Door | None = None, seen: tuple[Hung, ...] = (), on: str | None = None, apart: bool = False, bare: bool = False) -> list[str]:
        """What stands in front of an address that a file gives at this place, without what the door finder put in front of this `door` already, unless that was taken
        `apart` again. With `bare` it is what was taken off the address of the request itself."""
        word, on = self.routers.written(file, at) if on is None else on, self._on(file, at, on)
        begins, shown = self._begins(file, on)
        begins = "" if door and shown and not apart or bare else begins
        found = []
        for one in self._covering(file, at, on):
            if door and one.shown and not self._fronts(one, door):
                continue
            if one not in seen and len(seen) <= DEEP and not self._handed_on(file, at, word, one):
                rest = not bare and (one.rests is None or one.rests and self.routers.rests(file, word, at) is not False)
                path = "" if door and one.shown or not rest and one.rests is not False else one.path
                path = under(path, begins) if begins and not one.replaces else path
                fronts = () if one.alone else self.over(one.near, one.at, door if one.inline else None, (*seen, one), one.on, bare=not rest)
                found += [under(front, path) if path else front for front in fronts or [""]]
        return list(dict.fromkeys(found)) or ([begins] if begins else [])

    @staticmethod
    def _fronts(one: Hung, door: Door) -> bool:
        """Whether the address of a call that hangs up a router of its own file stands in front of this door's: with `api.use("/users", users)` and
        `app.use("/people", users)` each route of `users` has a door for each."""
        return one.inline or not door.hung or one.at in door.hung

    def _handed_on(self, file: str, at: int, word: str, one: Hung) -> bool:
        """Whether something not known stands between a route of Go and what hangs up the code around it: `add := func(m *web.Router) {…}` is handed its router there."""
        made = self.routers.maker(file, word, at) if one.router is None and file.endswith(".go") else None
        code = self.sources.read(file)
        return bool(made) and made.taken and made.file == file and any(code.bare[opening] == "{" and opening > one.start for opening in code.around(made.start))

    def unfound(self, doors: list[Door]) -> list[tuple[str, int]]:
        """The files and lines of calls that hang up what was not found, or a router of which nothing was read: one that an object holds, `exports.router.get(…)`,
        or that a function gives: `const staff = make(); staff.get("/stats", stats)`."""
        used = {(on.file, on.name) for door in doors if door.opening is not None and (on := self._on(door.file, door.opening)).name}
        used |= {(on.file, on.name) for held in self.hung.values() for one in held if (on := self._on(one.near, one.at, one.on)).name}
        read = defaultdict(list, {file: [*places] for file, places in self.hangs.items()})
        for door in doors:
            read[door.file].append(self.sources.read(door.file).start(door.line) if door.opening is None else door.opening)
        for places in read.values():
            places.sort()
        return self.lost + [(one.near, self.sources.line(one.near, one.at)) for file, held in self.hung.items() for one in held
                            if one.router and (file, one.router) not in used and (one.place < 0 <= one.given and not one.sure or self._adds(file, one.router))
                            or not one.router and file.endswith(".py") and self._foreign_routes(file, one, read[file])]

    def _foreign_routes(self, file: str, one: Hung, read: list[int]) -> bool:
        """Whether what a call of Python hangs up is something that a package makes, `make_asgi_app()` or `users.get_auth_router(backend)`, with none of the places in
        it at which something was read."""
        what, told = self.sources.read(file).bare[one.start:one.end], self.sources.read(one.near).bare.endswith("init_app", 0, one.at)  # `db.init_app(app)` tells an extension.
        return (ADMIN.match(what) is not None
                or (one.start > 0 or not one.sure) and not told and bisect_left(read, one.start) == bisect_left(read, one.end) and not PLAIN.search(what))

    def _adds(self, file: str, router: str) -> bool:
        code = self.sources.read(file)
        return any(_route_files.ROUTE_CALL.match(code.text, start + len(router)) for start in code.words.get(router, ()))

    def elsewhere(self, doors: list[Door]) -> list[str]:
        """The files that hand a group to a function in which no route was found."""
        return sorted({near for near, part in self.handed if not part or not any(door.file == part.file and part.start <= (door.opening or 0) < part.end for door in doors)})

    def _on(self, file: str, at: int, on: str | None = None) -> On:
        """The router on which a call stands, or the one that it names. A script's that has no name is called by the place where it is made: `new Hono().get(…)`."""
        if file.endswith(".rs"):
            return On(file, "")
        code = self.sources.read(file)
        word, start = (on, 0) if on is not None else (self.routers.written(file, at), code.before(at)[1])
        name = re.split(r"\W+", word)[-1]
        if file.endswith(".go"):  # A group is a part of the router on which it stands.
            root = scope = _scanned_code.scope_at(scopes := self.routers.go_scopes(file), name, at)
            while root.front:
                root = _scanned_code.scope_at(scopes, root.front.rpartition(".")[2], root.start - 1)
            kept = self.routers.kept(file, word, at) if not scope.front else None
            return On(kept[0], name, kept[1].given) if kept else On(file, scope.on or name, root.given)
        if file.endswith(".py") and name == "router" and (front := APP_ROUTER.search(code.bare, max(0, start - 100), start)):
            word = front["on"]
        if word or file.endswith(".py"):
            return self.routers.origin(file, word, at) if word else On(file, "")
        return next((On(file, scope.name, scope.given) if scope.name else On(file, str(opening)) for scope, opening, _ in _script_routes.script_scopes(code) if opening == start), On(file, ""))

    def _covering(self, file: str, at: int, on: On) -> list[Hung]:
        """The calls that hang up what stands here: its router where they name that wherever it is used, else the smallest part around this place, else the file."""
        there = self._counting(file, [one for one in self.hung.get(file, ()) if one.start <= at < one.end])
        meant = [one for one in (there if on.file == file else self._counting(on.file, self.hung.get(on.file, []))) if on.name and one.router == on.name and (one.place == on.place or -1 in (one.place, on.place))]
        if named := [one for one in meant if one.end == sys.maxsize]:
            return named
        parts = [one for one in there if one.router is None or one in meant]
        inner = min(((one.end - one.start, -one.start) for one in parts), default=None)  # Of several without an end, which all count as long, the last.
        return [one for one in parts if (one.end - one.start, -one.start) == inner]

    def _begins(self, file: str, on: On) -> tuple[str, bool]:
        """The address with which a router begins, and whether the door finder put it in front of what this file adds to the router."""
        begins, shown = self._beginnings(on.file).get(on.name if on.place < 0 else on.place, ("", False))
        return begins, shown and on.file == file

    @functools.cache
    def _beginnings(self, file: str) -> dict[str | int, tuple[str, bool]]:
        """The address with which each router of a file begins, by its name and by the place where it gets that."""
        code, found = self.sources.read(file), {}
        for match in PY_ROUTER.finditer(code.bare) if file.endswith(".py") else ():
            if given := _addresses.beginning(code, match.start("open")):
                found[match["name"]] = found[match.start("name")] = self.project.known(f"/{given.lstrip('/')}", file, match.end()), match["maker"] != "Api"  # Which the door finder does not know.
            elif match["maker"].endswith("amespace") and (own := _addresses.addresses(code, *code.parts(match.start("open"))[0], True)):
                found[match["name"]] = found[match.start("name")] = f"/{own[0].strip('/')}", False  # `Namespace("carts")`
        if file.endswith(".go"):
            for scope in self.routers.go_scopes(file):  # Only for a group that a type keeps: in its reach the door finder has put this in front.
                found.setdefault(scope.given, (self.project.known(scope.prefix, file, scope.given) if scope.front else "", False))
            return found
        if PurePosixPath(file).suffix.lower() in _route_files.JS:
            found = {key: (self.project.known(scope.prefix, file, opening), True) for scope, opening, _ in _script_routes.script_scopes(code) if scope.prefix
                     for key in ((scope.name, scope.given) if scope.name else (str(opening),))}
        return found

    def _hang(self, part: Part | None, near: str, at: int, paths: list[str], sure: bool = True, given: int | None = None, **more: bool | str) -> None:
        self.hangs[near].add(at)
        if part:
            if given is not None:
                self.followed[near][given].append(part)
            self.hung[part.file] += [Hung(near, at, self.project.known(path, near, at), *part[1:4], sure=sure and part.sure, place=part.place, given=-1 if given is None else given, **more) for path in paths]

    @staticmethod
    def _counts(near: str, file: str) -> bool:
        """Whether a call in one file says where the routes of another answer though the product says that as well: an example can hang them elsewhere."""
        return not ASIDE.search(near) or bool(ASIDE.search(file))

    def _counting(self, file: str, calls: list[Hung]) -> list[Hung]:
        """The calls that say where the routes of a file answer: those of an example only where there are no others."""
        return [one for one in calls if self._counts(one.near, file)] or calls

    def _lose(self, near: str, at: int) -> None:
        self.hangs[near].add(at)
        self.lost.append((near, self.sources.line(near, at)))

    def _extent(self, file: str, at: int) -> Part:
        """The function, class or statement that begins here, with the marks above it."""
        code = self.sources.read(file)
        start = _scanned_code.first_mark(code, at)
        end = start + len(code.block(start))
        if end - start >= _scanned_code.BODY_CHARS and not code.python:  # A long list of routes in one function.
            end = max([end, *(close + 1 for opening, close in code.closing.items() if start < opening < end)])
        elif end - start >= _scanned_code.BODY_CHARS:
            after = re.compile(r"^(?=[^\s#)\]}])", re.MULTILINE).search(code.bare, end)
            end = after.start() if after else len(code.bare)
        return Part(file, None, start, end)
