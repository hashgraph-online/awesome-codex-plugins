"""Find the calls that add a route in a way no reader knows, so that a gap names them instead of saying nothing.

Such a call stands on a router of which other routes were read, or is a framework's own way to add one, and it names an address:
`r.Head("/orders", has)`, `app.sse("/news", tell)`, `@mcp.custom_route("/health")`, `.route("/orders", made())`."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Callable, Iterator
from pathlib import PurePosixPath
import re

from .caller_checks import Door
from .go_routes import GO_SERVED
from .project_code import Sources
from .python_routes import DECORATOR, DJANGO_FILE, added, django_answers, django_parts, framed, tables
from .route_files import JS, METHODS
from .rust_routes import RUST_ROUTE
from .scanned_code import Code
from .script_routes import visits

ADDRESS = re.compile(r"\s*(?:(?:[\"'`][A-Z*, ]+[\"'`]|\[[^\[\]\n]*\]|(?:\w+\.)?Method\w+)\s*,\s*)?[rRfF]?[\"'`]/")
# These hang up routes or files, stand in front of them, answer a browser that asks about another origin, or use an address for something else.
NO_ROUTE = re.compile(r"(?i:use|with|group|route|mount|register|party|pathprefix|basepath|host|param|set|options|on|guard|static\w*|stripprefix|newrequest\w*|request|inject|render"
                      r"|emit|log|redirect|publish|trigger|send\w*|navigate|push|replace|fetch|join|resolve)$")
BARE = re.compile(r"(?i:\w*route|get|post|put|patch|delete|head|websocket\w*|expose|endpoint)$")  # What adds a route where no router stands in front: `@route("/orders")`.
OWN = re.compile(r"\.\s*(?:api_)?route\b|\.\s*add_(?:api_route|url_rule|route|resource)\b|\.\s*(?:get|post|put|patch|delete)\s*\(\s*[rRfF]?[\"']/|\bpartial\(\s*[\w.]+\.(?:get|post|put|patch|delete)\b")  # What a function calls that adds one: `def api(rule): return app.route(f"/api{rule}")`.
APPLIED = re.compile(r"(?<=\.)(?P<verb>get|post|put|patch|delete|head|route|api_route|websocket)(?P<open>\()(?=\s*[rRfF]?[\"'])[^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)\(")  # `app.get("/orders")(list_orders)`
ADDS = re.compile(r"(?<!def )(?:add_(?:url_rule|api_route|(?:api_)?websocket_route)\b|(?<=\bapi\.)add_resource\b|(?<=\brouter\.)add_)")  # These add one whatever stands for its address: `app.add_url_rule(path, view_func=view)`.
KEYED = re.compile(r"(?:path|rule|uri)\s*=(?!=)")  # `Route(endpoint=show, path="/orders")`
# `server.route(orders)`, `app.get(where, list)`, `app.get(`${base}/orders`, list)`, `app.get(path.join(base, "orders"), list)`, whatever that holds, and `routerOf(shop).openapi(LIST, list)`, wherever it stands.
# NestJS's `app.get(ConfigService<Settings, true>)` only finds something.
HANDED = re.compile(r"(?:(?<![\w$.])(?P<on>fastify|server|app|router)\s*\.\s*(?P<link>route|get|post|put|patch|delete)(?=\s*+\(\s*+(?![\"'/{)]|`[^`$]*+`\s*+,|[\w$.]++<[^()]*+\)))"
                    r"|\.\s*openapi(?=\s*+\(\s*+[^\"'`\s]))\s*(?P<open>\()")
GO_NEW = re.compile(r"\bNew(?:Get|Post|Put|Patch|Delete|Head|Options)?Route\s*(?P<open>\()")
GO_FRAMES = r"\"github\.com/(?:gin-gonic/gin|labstack/echo|go-chi/chi|gofiber/fiber|gorilla/mux)\b"
GO_ROUTE = re.compile(r"\.\s*(?:GET|POST|PUT|PATCH|DELETE|HEAD|HandleFunc|(?P<several>Match)|(?P<plain>Any|Get|Post|Put|Patch|Delete|Head))\s*(?P<open>\()")  # A client has the plain ones as well.
GO_HIDDEN = re.compile(r"\b_\s+\"(net/http/pprof)\"|\.Use\(\s*\w+\.(Heartbeat)\(|\.Use\(\s*(healthcheck)\.New\(")  # What an import adds to Go's own router, and what answers in front of all routes.
NEST = re.compile(r"(?<![\w$.])(?<!\bnew )@?(?P<verb>Get|Post|Put|Patch|Delete|Head|All|Sse|(?<=@)(?:Search|RequestMapping))\(|\bgetHttpAdapter\(\)(?:\s*\.\s*getInstance\(\))?\s*\.\s*(?P<own>get|post|put|patch|delete|all)\(")
RUST_LISTED = re.compile(r"\.\s*routes\s*\(\s*(?:\w+::)*(?P<what>routes!)")
HINTS = {".py": re.compile(r"@[\w.]+\(\s*[rRfF]?[\"']/|\badd_\w+\(|\b(?:WebSocket|API)?Route\(|\bweb\.|\)\(|" + DJANGO_FILE.pattern), ".rs": re.compile(rf"\.route\(|\bweb::resource\(|#\[(?:\w+::)*\w+\(\s*\"/|{RUST_LISTED.pattern}"),
         ".go": re.compile(rf"{GO_FRAMES}|\.(?:GET|POST|PUT|PATCH|DELETE|HEAD|HandleFunc)\(\s*\"/|{GO_NEW.pattern}\s*\"/|{GO_HIDDEN.pattern}"), **dict.fromkeys(JS, re.compile(rf"{HANDED.pattern}|{NEST.pattern}"))}
RUST_MARK = re.compile(r"^[ \t]*#\[(?:\w+::)*(?P<verb>\w+)(?P<open>\()\s*\"", re.MULTILINE)
Read = Callable[[int, int], bool]  # Whether a route was read between these two places.
Call = tuple[int, str]


def _chained(code: Code, openings: list[int], read: Read) -> Iterator[Call]:
    """The calls on each router that a file's routes stand on."""
    names, starts = set(), set()
    for opening in openings:
        on, start, between = code.before(opening)
        if on:
            names.add(on)
        elif between:  # `new Hono().get("/orders", list)` stands on the call that makes the router.
            starts.add(code.end(between[-1]) + 1)
    if names:
        starts.update(match.end() for match in re.finditer(rf"(?<![\w$])(?:{'|'.join(map(re.escape, sorted(names)))})(?=\s*\??\.)", code.bare))
    for start in sorted(starts):
        links = list(code.links(start))
        for (link, at, opening), after in zip(links, [*links[1:], None]):
            spans = code.parts(opening)
            if after and link != "openapi" and not ADDRESS.match(code.text, after[2] + 1) and read(after[2], after[2]):
                continue  # `r.Combo("/orders", mayRead).Get(list)` names the address of what follows it.
            table = link == "openapi" or link == "route" and spans and code.bare[spans[0][0]] in "{["
            adds = link == "redirect" or link == "register" and len(spans) > 2  # `router.register("/orders", ["GET"], list)` of Koa
            called = len(spans) > 1 and (link in METHODS or (adds or not NO_ROUTE.match(link)) and ADDRESS.match(code.text, opening + 1))
            if (table or called) and not read(opening, code.end(opening)):
                yield at, link


def _python(code: Code, read: Read, adds: Callable[[str, int], bool]) -> Iterator[Call]:
    group: list[re.Match[str]] = []
    for mark in DECORATOR.finditer(code.bare):
        group += [mark] if mark["open"] and ADDRESS.match(code.text, mark.end()) else []
        after = code.end(mark.start("open")) + 1 if mark["open"] else mark.end()
        if re.match(r"\s*@", code.bare[after:after + 200]):
            continue
        known = {one["on"] for one in group if read(one.start("open"), one.end())}
        for one in group:  # `@limits("/orders")` below `@app.get("/orders")` adds nothing, and `@app.head("/orders")` does.
            if (not known or one["on"] in known) and (one["on"] or BARE.match(one["verb"]) or adds(one["verb"], one.start("verb"))) and (one["verb"] == "route" or not NO_ROUTE.match(one["verb"])) and not read(one.start("open"), one.end()):
                yield one.start("verb"), one["verb"]
        group = []
    for call in added(code):
        spans = code.parts(call.start("open"))
        adds = ADDS.match(code.bare, call.start())
        if len(spans) < (1 if adds else 2) or read(call.start("open"), call.end()):
            continue
        if "/" in code.text[slice(*spans[0])] or adds or any(KEYED.match(code.bare, *span) for span in spans) and any(one.fullmatch(call[0][:-1]) for one, _ in framed(code)):
            yield call.start(), re.split(r"\W", call[0].rstrip("("))[-1]
    for call in APPLIED.finditer(code.bare):
        if ADDRESS.match(code.text, call.end("open")):
            yield call.start(), call["verb"]
    for opening, call in tables(code).items():
        spans = django_parts(code, opening)
        named = re.search(r"(?:\.|\bdef\s+)$", code.bare[max(0, call.start() - 40):call.start()])  # `def url(self, name)`, `storage.url(name, None)`
        if len(spans) > 1 and not named and not django_answers(code, *spans[1]) and not read(opening, call.end()):
            yield call.start(), call[0].rstrip("(")


def _rust(code: Code, openings: list[int], read: Read) -> Iterator[Call]:
    for call in RUST_ROUTE.finditer(code.bare):
        opening = call.start("open")
        links = [code.end(opened) for _, _, opened in code.links(code.end(opening) + 1)] if "resource" in call[0] else []
        if (openings or ADDRESS.match(code.text, call.end())) and (links or len(code.parts(opening)) > 1) and not read(opening, max(links, default=code.end(opening))):
            yield call.start(), "resource" if "resource" in call[0] else "route"
    for call in RUST_LISTED.finditer(code.bare):
        yield call.start("what"), call["what"]
    for mark in RUST_MARK.finditer(code.bare):
        if code.text.startswith("/", mark.end()) and not NO_ROUTE.match(mark["verb"]) and not read(mark.start("open"), mark.end()):
            yield mark.start("verb"), mark["verb"]


def _handed(code: Code, read: Read) -> Iterator[Call]:
    """The routes that a call takes from elsewhere, and those of Go that a function makes."""
    asking = visits(code) if code.script else ()
    for call in GO_NEW.finditer(code.bare) if code.suffix == ".go" else HANDED.finditer(code.text):
        opening = call.start("open")
        if code.suffix == ".go":
            adds = ADDRESS.match(code.text, opening + 1)
        else:  # NestJS's `app.get(Orders, { strict: false })` finds an object.
            spans = code.parts(opening) if call["on"] not in asking and code.bare.startswith(call["on"] or ".", call.start()) else []
            adds = len(spans) == 1 if call["link"] == "route" else len(spans) > 1 and code.bare[spans[-1][0]] not in "{[\"'`"
        if adds and (call[0][0] == "." or not next(code.links(code.end(opening) + 1), None)) and not read(opening, code.end(opening)):
            yield call.start(), re.split(r"\W", call[0].rstrip("( \n\t"))[-1]


def _nest(code: Code, read: Read) -> Iterator[Call]:
    """The routes of NestJS in a class that only others extend, or that a function makes, in a decorator of the project's own, `applyDecorators(Get(path), …)`,
    and on the server below: `app.getHttpAdapter().get("/ping", answer)`."""
    for call in NEST.finditer(code.bare) if "@nestjs/" in code.text else ():
        if not read(call.start(), call.end()):
            yield call.start(), call["verb"] or call["own"]


def _go(code: Code, read: Read, served: bool) -> Iterator[Call]:
    """The routes of Go on a router that a function gives: `staff := admins(r)` and then `staff.GET("/orders", list)`, or `s.admins().GET("/orders", list)`.
    And those that a package adds, of which the code only names the package."""
    for hidden in GO_HIDDEN.finditer(code.text):
        if served or not hidden[1]:
            yield hidden.start(), hidden[1] or hidden[2] or hidden[3]
    framed = re.search(GO_FRAMES, code.text)
    for call in GO_ROUTE.finditer(code.bare):
        opening = call.start("open")
        # `r.Match(allowed, where, list)` of gin and Echo; chi asks with it whether a route is there.
        adds = re.search(r"\"github\.com/(?:gin-gonic/gin|labstack/echo)\b", code.text) if call["several"] else (framed or not call["plain"]) and ADDRESS.match(code.text, opening + 1)
        if adds and len(code.parts(opening)) > (2 if call["several"] else 1) and not read(opening, opening):
            yield call.start(), re.split(r"\W", call[0].rstrip("( \n\t"))[-1]


def unread_calls(sources: Sources, doors: list[Door]) -> dict[str, list[str]]:
    """What each file calls to add a route that is in no list, by the names of those calls in the order of the file."""
    found: dict[str, list[str]] = {}
    by_file: dict[str, list[Door]] = {}
    for door in doors:
        by_file.setdefault(door.file, []).append(door)
    listed = any(door.opening is not None and sources.read(door.file).bare[door.opening] == "{" for door in doors)  # `[{ method, path, handler }, …]`
    served = any(name.endswith(".go") and GO_SERVED.search(text) for name, text in sources.code.items())
    for name in sources.code:
        suffix = PurePosixPath(name).suffix.lower()
        own = by_file.get(name, [])
        if not own and not (suffix in HINTS and HINTS[suffix].search(sources.code[name])):
            continue
        code = sources.read(name)
        openings = sorted({door.opening for door in own if door.opening is not None})
        lines = {door.line for door in own if door.opening is None}

        def read(start: int, end: int) -> bool:
            at = bisect_left(openings, start)
            return at < len(openings) and openings[at] <= end or bool(lines) and not lines.isdisjoint(range(code.line(start), code.line(end) + 1))

        if suffix == ".go" or suffix in JS:
            calls = [*_chained(code, openings, read), *(_go(code, read, served) if suffix == ".go" else _nest(code, read)), *(() if listed and suffix in JS else _handed(code, read))]
        else:
            calls = _python(code, read, lambda word, at: bool(OWN.search(sources.definition(word, name, at).text))) if suffix == ".py" else _rust(code, openings, read)
        if some := list(dict.fromkeys(called for _, called in sorted(set(calls)))):
            found[name] = some
    return found
