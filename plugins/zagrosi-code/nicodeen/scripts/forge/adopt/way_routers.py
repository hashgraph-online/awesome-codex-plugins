"""Find what makes each router of a project, so that no address passes for whole that may lack its beginning.

`app = FastAPI()` starts one. A parameter, `APIRouter()` and a list of routes answer wherever a call hangs them up: `maker` says so, `Mounts` looks for that
call, and `Uses` follows the router from here to see whether anything else is done with it."""

from __future__ import annotations

from collections.abc import Iterator
import functools
from pathlib import PurePosixPath
import re
from typing import NamedTuple

from ..security import addresses as _addresses
from ..security import constants as _constants
from ..security import go_names as _go_names
from ..security import go_routes as _go_routes
from ..security import meanings as _meanings
from ..security import python_routes as _python_routes
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security import script_names as _script_names
from ..security import script_routes as _script_routes
from . import way_handlers as _handlers
from . import way_holders as _holders
from .way import Project

PY_MAKER = re.compile(r"(?:\w+\.)*(?P<maker>\w*(?:Router|Blueprint|API|Flask|Quart|Sanic|Starlette|Application|RouteTableDef)|Api|[nN]amespace(?=\(\s*[\"']))(?P<open>\()")
PY_ROUTER = re.compile(rf"^[ \t]*(?:self\.)?(?P<name>\w+)\s*(?::[^=\n]{{1,80}})?=\s*{PY_MAKER.pattern}", re.MULTILINE)
PY_WAITS = re.compile(r"Router|Blueprint|amespace|RouteTableDef|^Api$|Ninja")
MAKES = re.compile(r"Router\b|\b(?:[eE]xpress|Application|Hono|OpenAPIHono|[fF]astify\w*|Elysia|Koa\w*|polka|restify)\b|\brequire\([^()\n]*\)\s*\(")  # Without one of these no script makes a router.
EXPRESS = re.compile(r"\b(?:express|koa|koa-router|@koa/router)\b")
GO_CALLS = re.compile(r"[\w.]+(?:\[[^\[\]\n]*\])?\(")
GO_MAKES = re.compile(r"[\w.]+\.(?:NewRouter|NewServeMux|NewMux|Default|New)\(")
GO_OWN = re.compile(r"&?(?P<type>\w+)(?:\[[^\[\]\n]*\])?\{")  # `&Router{mux: chi.NewRouter()}`
RETURNS = re.compile(r"(?<![\w$.])return\b")
ARROW = re.compile(r"[^;{}]*?=>(?!\s*\{)")
VERBS = "get|post|put|patch|delete|del|all|any|head|options|GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|Get|Post|Put|Patch|Delete|Head|Any|HandleFunc"
ADDS = re.compile(rf"\.\s*(?:{VERBS})\s*\(\s*\Z")  # A route's own address stands behind it, and in front of nothing else.
JOINS = re.compile(r"(?<![\w.])(?P<name>[A-Za-z_]\w*(?:\.\w+)*)\s*\+(?![+=])|\b(?:Join|JoinPath|Sprintf|Sprint)(?P<open>\()")  # `base + pattern`, `path.Join(base, pattern)`
SPREADS = re.compile(r"(?:(?<=[(,])\s*\*\*|\.\.\.)\s*([A-Za-z_$][\w$]*)")
CALL = re.compile(r"\w\(")
NAME = re.compile(r"[A-Za-z_]\w*(?:\.\w+)*\s*\Z")
KEYED = re.compile(r"\s*\w+\s*:")
HANGS = re.compile(r"\.\s*(?:route|mount|register|group|Route|Mount|Group|Handle|With|Subrouter)\s*\(")
SAME = re.compile(r"(?P<name>[A-Za-z_$][\w$]*)(?:\s*\.\s*withTypeProvider\s*(?:<[^(){};]*>\s*)?\(\s*\))?(?=[ \t]*(?:[;}]|\n(?!\s*[.(\[`?&|=<+*/,-])|\Z))")  # A router under another name.
IN_FRONT = re.compile(r"(?:[\w$]+\s*\??\.\s*)*$")
ROOT = re.compile(r"^\s*ROOT_URLCONF\s*=\s*[\"']([\w.]+)[\"']", re.MULTILINE)
SCRIPT_NAME = re.compile(r"^\s*FORCE_SCRIPT_NAME\s*=(?!\s*None\b)", re.MULTILINE)
TABLED = re.compile(r"\b(?:(?:re_)?path|url|i18n_patterns)\s*\Z")  # How an entry of Django's tables begins.
STARTS = re.compile(r"(?:(?<![\w$])(?P<name>[\w$]+)\s*(?::[^=;(){}\n]{1,80})?=\s*)?(?:await\s+)?\bNestFactory\s*\.\s*create\s*(?:<[^(){};]{1,200}>\s*)?(?P<open>\()")
SERVER = re.compile(r"\b(?:(?:create|use)(?:Express|Koa)Server|createExecutor)\s*(?P<open>\()")  # Of routing-controllers.
NEST = re.compile(r"\.\s*setGlobalPrefix\s*(?P<open>\()|\bRouterModule\s*\.\s*(?:register|forRoutes)\s*\(|\.\s*enableVersioning\s*\((?![^)]*\bVersioningType\s*\.\s*(?:HEADER|MEDIA_TYPE|CUSTOM)\b)")
TRIED = re.compile(r"(?:[^/]+/)*?(?:(?:(?:[\w.-]*[-_.])?e2e(?:[-_.][\w.-]*)?|cypress|playwright)/|testing/(?!(?:src/)?main\.))")  # Where servers start for tests, beside the folders of `is_test_path`, and not an application of that name.
SET_UP = re.compile(r"\s*[?!]?\s*\.\s*(?:close|init|resolve|select|flushLogs|(?:use|set|enable)\w*|get(?!\s*[(<]\s*HttpAdapterHost\b))\s*[(<]")  # What lets no server answer.
DESCRIBED = re.compile(r"SwaggerModule\s*\.\s*\w+")
LISTS = re.compile(r"(?<![\w$.])\w*[cC]ontrollers\s*(?=[:=](?!=))")


class Nest(NamedTuple):
    """What NestJS puts in front of every controller, whether the code proves that, the files and lines that leave some routes out of it, those that start a
    server without it, and the names in the lists of controllers: a class that no module lists answers nothing."""
    prefix: str
    sure: bool
    apart: list[tuple[str, int]]
    bare: list[tuple[str, int]]
    listed: set[str]


def _inside(code: _scanned_code.Code, word: str, at: int) -> bool:
    """Whether a function gives a name itself what that stands for at a place."""
    return any((one.first, one.last) != _meanings.WHOLE for one in _meanings.near(code, word, at))


def _silent(code: _scanned_code.Code, start: int, end: int) -> bool:
    """Whether a function says no address, but those of its own routes, and hangs up nothing."""
    said = (match.start() for match in _addresses.PLACED.finditer(code.text, start, end))
    return not HANGS.search(code.bare, start, end) and all(ADDS.search(code.bare, max(0, at - 40), at) for at in said)


def nest(project: Project) -> Nest:
    """The one text that all of `setGlobalPrefix`, or `routePrefix` of routing-controllers, prove. A second one, versions in the address, modules with an
    address of their own and an app that begins with none next to one that does are not read."""
    (prefixes, sure), apart, begun, listed, folders = _served(project), [], [], set(), {True: set(), False: set()}
    for name, text in project.sources.code.items():
        if PurePosixPath(name).suffix.lower() not in _route_files.JS or not re.search(r"\b(?:setGlobalPrefix|RouterModule|enableVersioning|NestFactory)\b|[cC]ontrollers\b", text):
            continue
        code = project.sources.read(name)
        listed.update(word for match in LISTS.finditer(code.bare) for word in re.findall(r"\w+", code.bare[match.end():code.until(match.end())]))
        if (starts := list(_begun(project, name, code))) or "setGlobalPrefix" in text and STARTS.search(code.bare):
            folders["setGlobalPrefix" in text].add(PurePosixPath(name).parent)
            begun += starts
        for match in NEST.finditer(code.bare):
            spans = code.parts(match.start("open")) if match["open"] else []
            sure = sure and bool(spans) and not _script_routes.sometimes(code, match.start("open"))
            prefixes.update(project.known(path, name, match.start()).strip("/") for path in (_addresses.addresses(code, *spans[0], True) or ["${}"] if spans else ()))
            if len(spans) > 1 and (code.bare[spans[1][0]] != "{" or "exclude" in code.entries(spans[1][0])):
                apart.append((name, code.line(match.start())))
    alone = all(any(folder.is_relative_to(other) for other in folders[True]) for folder in folders[False] if folders[True])
    proven = alone and len(prefixes) == 1 and "${" not in "".join(prefixes)
    prefix = prefixes.pop() if proven else ""
    bare = [(name, line) for name, line, gets, listens in begun if listens and not gets] if any(gets for _, _, gets, _ in begun) else []
    return Nest(f"/{prefix}" if prefix else "", sure and (proven or not prefixes), apart, bare, listed)


def _served(project: Project) -> tuple[set[str], bool]:
    """What servers of routing-controllers put in front of all that they answer, an empty text for one without `routePrefix`, and whether none can get another."""
    prefixes, sure, read = set(), True, 0
    for name, text in project.sources.code.items():
        if PurePosixPath(name).suffix.lower() not in _route_files.JS or not SERVER.search(text):
            continue
        code = project.sources.read(name)
        for match in SERVER.finditer(code.bare):
            settings = code.parts(match.start("open"))[-1:]
            prefix, certain = code.setting(settings[0][0], "routePrefix") if settings and code.bare[settings[0][0]] == "{" else (None, not settings)
            if prefix or "routing-controllers" in text:  # And not a function of the project with such a name.
                sure, read = sure and certain, read + bool(prefix)
                prefixes.update(project.known(path, name, match.start()).strip("/") for path in (_addresses.addresses(code, *prefix, True) or ["${}"] if prefix else [""]))
    return prefixes, sure or read == sum(project.sources.read(name).text.count("routePrefix") for name, text in project.sources.code.items() if "routePrefix" in text)


def _always(code: _scanned_code.Code, at: int, function: int) -> bool:
    """Whether a statement runs in every case of its function in which nothing fails before."""
    return not _constants.controlled(code, at) and all(re.search(r"\b(?:try|finally)\s*\Z", code.bare[max(0, one - 20):one]) for one in code.around(at) if one > function)


def _unused(project: Project, file: str, name: str, at: int, steps: int = 4) -> bool:
    """Whether a server of NestJS that gets its name here answers nobody: it is only set up, described and closed, also by the functions it is given to."""
    code = project.sources.read(file)
    if not steps or not (uses := (_holders.reached(code, name) or {}).get(at)):
        return False
    for start in uses:
        end, opening = start + len(name), next(code.around(start), -1)
        if start == at or SET_UP.match(code.bare, end):
            continue
        spans = code.parts(opening) if code.bare[opening:opening + 1] == "(" else []
        if not (given := [number for number, span in enumerate(spans) if span[0] == start and _meanings.behind(code, end) >= span[1]]):
            return False
        begins = code.begins(opening)
        called = code.bare[begins:opening].strip()
        if DESCRIBED.fullmatch(called):
            continue
        place = project.sources.place(called, file, begins) if re.fullmatch(r"[\w$.]+", called) else None
        taken = _holders.takers(project.sources.read(place[0]), place[1], given[0], "") if place else []
        if len(taken) != 1 or taken[0].how != "name" or not _unused(project, place[0], taken[0].name, taken[0].start, steps - 1):
            return False
    return True


def _begun(project: Project, name: str, code: _scanned_code.Code) -> Iterator[tuple[str, int, bool, bool]]:
    """The file and line in which a script starts each server of NestJS, whether that gets a prefix there, or from what takes it in this file or in one from
    which something is imported, and whether it listens. One for tests of the others is left out, and one that is closed unused: it writes down what is there."""
    modules, code_of = project.sources.modules, project.sources.code
    if (tried := TRIED.match(name)) and not any("@Controller" in text for file, text in code_of.items() if file.startswith(tried[0])):
        return
    takers = {project.origin(name, word)[0] if own else modules.file(module, name) for word, (module, own) in modules.imports(name).items()} - {name}
    helped, times = any("setGlobalPrefix" in code_of.get(file or "", "") for file in takers), code.bare.count("setGlobalPrefix")
    for match in STARTS.finditer(code.bare):
        start, end = _meanings.function_around(code, match.start())
        body, on, behind = code.bare[start:end], re.escape(match["name"] or ""), code.end(match.start("open")) + 1
        calls = set(re.findall(rf"(?<![\w$.]){on}\s*\.\s*(\w+)\s*\(", body) if on else re.findall(r"\A\s*\)*\s*\.\s*(\w+)\s*\(", code.bare[behind:behind + 80]))
        closed = bool(on) and any(_always(code, start + one.start("what"), start) for one in re.finditer(rf"{_meanings.BEGINS}(?P<what>(?:(?:await|void|return)\s+)?{on}\s*\.\s*close\s*\()", body))
        if closed and not _holders.exported(code, match.start("name")) and _unused(project, name, match["name"], match.start("name")):
            continue
        handed = times > body.count("setGlobalPrefix") and bool(on) and bool(re.search(rf"[(,]\s*{on}\s*[,)]", body))
        yield name, code.line(match.start("open")), helped or handed or "setGlobalPrefix" in calls or not on and "setGlobalPrefix" in body, "listen" in calls


def given(code: _scanned_code.Code, word: str, at: int | None = None) -> tuple[str, int, int]:
    """How and where a file gives a name, or a member such as `this.router`, what it stands for at a place, or at its top, as `meanings` says it: "imported" also
    with `require`, "unclear" where that is not certain, and "" where the file gives it nothing."""
    if not (found := _meanings.giver(code, word, at)):
        return "unclear" if _meanings.near(code, word, at) else "", 0, 0
    end = found.end if found.how != "taken" else code.closing[next(code.around(found.start))] + 1
    return "imported" if found.how in ("assigned", "taken") and _constants.REQUIRED.match(code.bare, end) else found.how, found.start, found.end


class Made(NamedTuple):
    """What gives a file a router: the call that makes it, or the name of what a function takes."""
    file: str
    start: int
    end: int
    waits: bool  # Whether its routes answer only where another call hangs it up.
    name: str = ""
    taken: bool = False
    place: int = -1  # Where it gets its name.
    kind: _go_names.Kind | None = None  # In Go: its type, or for one that a package makes that function.


class On(NamedTuple):
    """The router on which something stands: the file that gives it its name, that name, and the place there, -1 where this is not certain."""
    file: str
    name: str
    place: int = -1


class Routers:
    """The names of a project's routers, and where each comes from."""

    def __init__(self, project: Project) -> None:
        self.project, self.sources = project, project.sources

    @functools.cache
    def named(self, file: str) -> set[str]:
        """The names that stand for a router in a file."""
        code = self.sources.read(file)
        if file.endswith(".py"):
            return {match["name"] for match in PY_ROUTER.finditer(code.bare)}
        return {*self.made(code), *(match["on"] for match in _script_routes.ON.finditer(code.bare))}

    @staticmethod
    @functools.cache
    def made(code: _scanned_code.Code) -> set[str]:
        return {match["name"] for made in (_script_routes.TYPED, _route_files.MADE) for match in made.finditer(code.text) if match["name"]} if MAKES.search(code.text) else set()

    @functools.cached_property
    def roots(self) -> set[str]:
        """The tables with which Django begins, as the settings name them."""
        code = self.sources.code
        named = [(name, match[1]) for name, text in code.items() if name.endswith(".py") and "ROOT_URLCONF" in text for match in ROOT.finditer(text)]
        found = {self.sources.modules.file(self.sources.modules.python(module, name), name) for name, module in named}
        return set() if any("FORCE_SCRIPT_NAME" in text and SCRIPT_NAME.search(text) for name, text in code.items() if name.endswith(".py")) else {name for name in found if name}

    @functools.cached_property
    def decorated(self) -> set[str]:
        """The names that `app.decorate("authenticate", …)` of Fastify gives an application."""
        return {match[1] for text in self.sources.code.values() if "decorate(" in text for match in re.finditer(r"\bdecorate\(\s*[\"'](\w+)[\"']", text)}

    def written(self, file: str, at: int) -> str:
        """The router on which the call stands whose arguments open here, as the file writes it: `this.app`."""
        code = self.sources.read(file)
        on, start, _ = code.before(at)
        return IN_FRONT.search(code.bare, max(0, start - 100), start)[0] + on if on else ""

    def origin(self, file: str, word: str, at: int | None = None) -> On:
        """Where a router gets the name by which a file calls it at a place, or at its top."""
        (how, start, _), name = given(self.sources.read(file), word, at), re.split(r"\W+", word)[-1]
        if how not in ("", "unclear", "imported"):
            return On(file, name, start)
        made, own = self.project.origin(file, name)
        place = -1 if how != "imported" else start if made == file else _meanings.place(self.sources.read(made), own)
        return On(made, own, place)

    def tabled(self, file: str, at: int) -> bool:
        """Whether what opens here is an entry of Django's tables, which hang by the file in which they stand."""
        code = self.sources.read(file)
        return _python_routes.django(code) and bool(TABLED.search(code.bare, max(0, at - 20), at))

    def maker(self, file: str, word: str, at: int, steps: int = 4) -> Made | None:
        """What certainly gives a file the router which it calls so at a place, or on which the call without a name stands whose arguments open here."""
        code, (head, *rest) = self.sources.read(file), re.split(r"\s*\??\.\s*", word)
        if file.endswith(".rs"):
            return Made(file, at, at, False)  # `RustUses` finds it from here.
        if file.endswith(".go"):
            return self._maker_go(file, word, at)
        if not head:
            return self.made_at(file, code.begins(at)) or self.made_at(file, code.begins(code.before(at)[1])) or self._listed(file, at)
        if head not in _meanings.SELF:
            word, rest = head, [] if code.python and rest == ["router"] else rest  # aiohttp's `app.router` has the application's own routes.
        on = self.origin(file, word, at)
        one = _meanings.giver(self.sources.read(on.file), word if on.file == file else on.name, at if on.file == file else None) if on.place >= 0 else None
        if one and one.how == "imported":  # `web.get("/orders", list)`
            return self._listed(file, at)
        if not one or head not in _meanings.SELF and rest or one.how not in ("assigned", "bound"):
            return None
        if one.how == "bound":
            return Made(on.file, one.start, one.end, True, on.name, True, one.start)
        if (value := _constants.value(self.sources.read(on.file), one.end)) is None:
            return None
        other = SAME.match(self.sources.read(on.file).bare, value)
        return self.maker(on.file, other["name"], value, steps - 1) if other and steps else self.made_at(on.file, value, on.name, one.start)

    def _listed(self, file: str, at: int) -> Made | None:
        """The list around a route, or the route itself, `{ method, path, handler }`, which a call hangs up."""
        code = self.sources.read(file)
        opening = next((one for one in code.around(at) if code.bare[one] == "["), at if code.bare[at] == "{" else None)
        return None if opening is None else Made(file, opening, code.end(opening) + 1, True)

    def default(self, file: str, word: str) -> bool:
        """Whether a router is the one that Go's `net/http` has itself, and that the project hands to nothing."""
        return file.endswith(".go") and self.sources.go.imports(file).get(word) == "net/http" and self._served_itself

    @functools.cached_property
    def _served_itself(self) -> bool:
        """Whether a program of Go serves the router that `net/http` has: `http.ListenAndServe(":8080", nil)`. A project that starts no server is for others to serve."""
        texts = [text for name, text in self.sources.code.items() if name.endswith(".go") and "http" in text]
        return not any(".DefaultServeMux" in text for text in texts) and (any(_go_routes.GO_SERVED.search(text) for text in texts) or not any("ListenAndServe" in text for text in texts))

    def made_at(self, file: str, start: int, name: str = "", place: int = -1) -> Made | None:
        """The router that a call makes which begins here, if that call says all of its address: `NestedSimpleRouter(users, "users")` stands below another's."""
        code = self.sources.read(file)
        start = re.compile(r"(?:await\s+)?").match(code.bare, start).end()
        made = PY_MAKER.match(code.bare, start) if code.python else _route_files.MAKER.match(code.text, start)
        if not made or made[0].rpartition(".")[2].startswith("Nested") or not self._plain(file, made[0], start):
            return None
        waits = bool(PY_WAITS.search(made["maker"])) if code.python else "Router(" in made[0] and bool(EXPRESS.search(code.text) or EXPRESS.search(self.project.above(file)))
        return Made(file, start, code.end(made.end() - 1) + 1, waits, name, place=place)

    @functools.cache
    def _plain(self, file: str, called: str, at: int, steps: int = 4) -> bool:
        """Whether what a file calls so to make a router comes from a package, or is a class of the project that says nothing of an address, and extends none that
        does: `class ShopRouter(APIRouter)` can put `/api` in front of all its routes. A function can do so as well."""
        called = re.sub(r"\Anew\s+|\s*(?:<[^()]*>\s*)?\(\Z", "", called)
        if not re.fullmatch(r"[\w$.]+", called):
            return True  # `require("koa-router")()`
        if not (place := self.sources.place(called, file, at)):
            head, module = called.partition(".")[0], self.sources.modules.imports(file).get(called.partition(".")[0], ("", ""))[0]
            return bool(module) and not module.startswith("/") and len(_meanings.near(self.sources.read(file), head, at)) < 2 or called.rpartition(".")[2] not in self.sources.defined
        code = self.sources.read(place[0])
        if not steps or not (kind := _script_names.CLASS.match(code.bare, place[1])):
            return steps > 0 and code.script and self._gives(*place, steps)
        block = code.block(place[1])
        told = (match for match in SPREADS.finditer(code.bare, kind.end(), place[1] + len(block)) if not _inside(code, match[1], match.start()))  # `super().__init__(**OPTIONS)`
        return not _addresses.PLACED.search(block, kind.end() - place[1]) and next(told, None) is None and all(self._plain(place[0], base, place[1], steps - 1) for base in re.findall(r"[\w$.]+", kind["bases"] or kind["base"] or ""))

    def _gives(self, file: str, at: int, steps: int) -> bool:
        """Whether a function of a script makes the router that it gives back, and says nothing of an address: `const createRouter = () => new Hono<Env>()`."""
        code, opening = self.sources.read(file), _holders.bare_open(self.sources.read(file), at)
        close = _meanings.ends(code, opening) if opening is not None and opening < at + len(code.block(at)) else None
        if close is None:
            return False
        arrow = ARROW.match(code.bare, code.closing[opening] + 1)
        given = [arrow.end()] if arrow else [one.end() for one in RETURNS.finditer(code.bare, opening, close) if _meanings.function_around(code, one.start())[1] == close]
        start = _meanings.behind(code, given[0]) if len(given) == 1 and _silent(code, code.closing[opening], close) else None
        if start is not None and (word := re.compile(r"[\w$]+(?=\s*(?:[;}\n]|\Z))").match(code.bare, start)):
            one = _meanings.giver(code, word[0], start)
            start = _constants.value(code, one.end) if one and one.how == "assigned" else None
        made = _route_files.MAKER.match(code.text, start) if start is not None else None
        begins = re.match(r"\$\{(\w+)", _addresses.beginning(code, made.end() - 1)) if made else None  # `(more) => new Router(more)` hands on what it is called with.
        return bool(made) and (not begins or _inside(code, begins[1], start)) and self._plain(file, made[0], start, steps - 1)

    def _maker_go(self, file: str, word: str, at: int, met: tuple[object, ...] = ()) -> Made | None:
        code, name = self.sources.read(file), word.rpartition(".")[2].strip()
        scope = _scanned_code.scope_at(self.go_scopes(file), name, at)
        if scope.front and _go_routes.certain(code, scope, word, at):  # A group is a part of the router on which it stands: `r.Route("/orders", func(r chi.Router) {`
            return self._maker_go(file, scope.front, scope.start - 1, met)
        if kept := self.kept(file, word, at):
            return self._maker_go(kept[0], kept[1].front, kept[1].start - 1, (*met, kept)) if kept not in met else None  # `s.api = s.api.Group("/api")`
        if scope.front:
            return None
        if "." not in word and _meanings.near(code, name, at):
            if not (one := _meanings.giver(code, name, at)):
                return None
            if one.how == "bound":
                typed = _go_names.KIND.match(code.bare, one.end)
                return Made(file, one.start, one.end, True, name, True, one.start, self.sources.go.named(typed["type"], file) if typed else None)
            places = [(file, _constants.value(code, one.end))] if one.how == "assigned" else []
        else:  # A member of a type, or a name that the whole package has.
            near = {other: self.sources.read(other) for other in self.sources.go.folders.get(PurePosixPath(file).parent.as_posix(), ())}
            places = [(other, match.end() if match["key"] else _constants.value(there, match.end())) for other, there in near.items()
                      for match in re.finditer(rf"(?<!\w){re.escape(name)}(?:(?P<key>\s*:(?!=)\s*)|(?=[ \t]*(?:,[ \t]*[\w.*]+[ \t]*)*:?=(?!=)))", there.bare)]
        return self._made_go(*places[0], name) if len(places) == 1 and places[0][1] is not None else None

    @functools.cache
    def rests(self, file: str, word: str, at: int) -> bool | None:
        """Whether a router of Go looks at what the last `Mount` left of an address, None where that is not known."""
        made = self._maker_go(file, word, at)
        return _handlers.rests(self.sources, made.kind) if made else None

    def mounts(self, file: str, word: str, at: int) -> str:
        """What the `Mount` of a router of Go calls to take the address off, "" where that is not known."""
        made = self._maker_go(file, word, at)
        return _handlers.mounts(self.sources, made.kind) if made else ""

    @functools.cache
    def kept(self, file: str, word: str, at: int) -> tuple[str, _scanned_code.Scope] | None:
        """The group that a type has under a name, with the file that gives it that, where the package does so once: `s.api = s.engine.Group("/api")`."""
        *front, name = re.split(r"\s*\.\s*", word)
        if not front or not (kind := self.sources.go.kind(front, file, at)) or not kind.own:
            return None
        given = [(other, match.end("name")) for other in self.sources.go.folders.get(PurePosixPath(file).parent.as_posix(), ()) if name in (there := self.sources.read(other)).words
                 for match in re.finditer(rf"(?:\.\s*(?P<name>{name})[ \t]*(?:,[^=\n]*)?=(?!=)|(?<![\w.]){name}[ \t]*:(?![=:]))", there.bare)]
        scope = next((one for one in self.go_scopes(given[0][0]) if one.front and one.given + len(name) == given[0][1]), None) if len(given) == 1 else None
        there = self.sources.read(given[0][0]) if scope else None
        return (given[0][0], scope) if scope and self.sources.go.kind(there.bare[there.begins(given[0][1]):scope.given].strip(" .\t").split("."), given[0][0], scope.given) == kind else None

    @functools.cache
    def _made_go(self, file: str, start: int, name: str, steps: int = 4) -> Made | None:
        """The router that a call makes which begins here, or the function of the project that is called and has one place where it gives a router back."""
        code = self.sources.read(file)
        if literal := GO_OWN.match(code.bare, start):
            return Made(file, start, code.end(literal.end() - 1) + 1, False, name, kind=self.sources.go.named(literal["type"], file)) if self._passes(file, literal["type"]) and _silent(code, start, code.end(literal.end() - 1)) else None
        if not steps or not (call := GO_CALLS.match(code.bare, start)):
            return None
        if not (places := self.sources.go.called(file, call.end() - 1)):
            head = call[0].partition(".")[0]
            own = self.sources.go.folders.get(self.sources.go.package(head, file)) or _meanings.near(code, head, start)
            return Made(file, start, code.end(call.end() - 1) + 1, False, name, kind=self.sources.go.named(call[0][:-1], file)) if GO_MAKES.match(code.bare, start) and not own else None
        own, there, (at, *others) = places[0][0], self.sources.read(places[0][0]), [place for _, place in places]
        opened = there.bare.find("{", at)
        given = [one.start("what") for one in _handlers.returned(there, opened)]
        if others or len(given) != 1:
            return None
        word = re.compile(r"\w+(?=[ \t]*[\n}])").match(there.bare, given[0])
        made = self._maker_go(own, word[0], given[0]) if word else self._made_go(own, given[0], "", steps - 1)
        if made and not made.taken and made.file == own and opened < made.start < there.end(opened) and _silent(there, opened, there.end(opened)):
            return Made(file, start, code.end(call.end() - 1) + 1, False, name, kind=made.kind)  # Each call makes one of its own then.
        return None if GO_OWN.match(there.bare, given[0]) else made

    @functools.cache
    def _passes(self, file: str, kind: str) -> bool:
        """Whether no method by which a type of Go adds a route puts an address in front, but that of a group which the type itself makes."""
        method, folder = re.compile(rf"\bfunc[ \t]*\([^(){{}}\n]*\b{kind}\b[^(){{}}\n]*\)[ \t]*(?:{VERBS}|Handle|Methods?|Route|Group|Mount)\("), PurePosixPath(file).parent.as_posix()
        put = [self._puts(one, match.start()) for one in self.sources.go.folders.get(folder, ()) for match in method.finditer(self.sources.read(one).bare)]
        return None not in put and all(self._grouped(folder, kind, member) for member in set().union(*put))

    def _puts(self, file: str, start: int, steps: int = 4) -> set[str] | None:
        """The members of its own type that a function of Go puts in front of a text, None where it says an address or puts there what it has from outside."""
        code = self.sources.read(file)
        head = _go_names.FUNCTION.match(code.bare, start)
        opening = code.bare.find("{", code.end(head.start("open"))) if head else -1
        if opening < 0 or not steps or re.search(r"[\"`](?:[A-Z]+ )?/\w", code.text[opening:code.end(opening)]):
            return None
        end, members = code.end(opening), set()
        on = re.match(r"func\s*\(\s*(\w+)\s", code.bare[start:opening])
        for match in JOINS.finditer(code.bare, opening, end):
            names = [match["name"]] if match["name"] else [code.bare[slice(*part)].strip() for part in code.parts(match.start("open")) if NAME.match(code.bare, *part)]
            for first, _, member in (name.partition(".") for name in names):
                if on and first == on[1] and member:
                    members.add(member.partition(".")[0])
                elif not _inside(code, first, match.start()):
                    return None
        told = set(re.findall(r"\w+", " ".join(re.findall(r"((?:\w+\s*,\s*)*\w+)\s+string\b", code.bare[head.start("open"):opening]))))
        for call in CALL.finditer(code.bare, opening, end):
            if any(code.bare[slice(*part)].strip() in told for part in code.parts(call.end() - 1)):
                for place in self.sources.go.called(file, call.end() - 1):
                    if (put := self._puts(*place, steps - 1)) is None:
                        return None
                    members |= put
        return members

    def _grouped(self, folder: str, kind: str, member: str) -> bool:
        """Whether a type of Go gives a member of it something only where it makes a group: in a method that takes what the group does, or in a new one."""
        for name in (name for name, text in self.sources.code.items() if name.endswith(".go") and member in text):
            code = self.sources.read(name)
            if any(parts and not KEYED.match(code.bare, *parts[0]) for made in re.finditer(rf"(?<![\w.]){kind}(?:\[[^\[\]\n]*\])?\{{", code.bare) if (parts := code.parts(made.end() - 1))):
                return False  # `Mux{http.NewServeMux(), "/v1"}`
            for match in re.finditer(rf"(?<!\w){member}\s*(?:(?P<key>:(?!=))|\+?=(?!=))", code.bare):
                head = _go_names.FUNCTION.match(code.bare, code.bare.rfind("\nfunc", 0, match.start()) + 1)
                if not head or head["type"] != kind or PurePosixPath(name).parent.as_posix() != folder or not match["key"] and "func(" not in code.bare[head.start("open"):code.end(head.start("open"))]:
                    return False
        return True

    @functools.cache
    def go_scopes(self, file: str) -> list[_scanned_code.Scope]:
        return _go_routes.go_scopes(self.sources.read(file))
