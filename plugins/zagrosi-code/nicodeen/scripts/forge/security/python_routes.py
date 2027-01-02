"""Read the routes of Python: FastAPI, Flask and their like, classes with a function for each method, and Django's tables."""

from __future__ import annotations

import functools
import re
from collections.abc import Callable, Iterator

from . import meanings as _meanings
from . import python_strangers as _strangers
from .addresses import addresses, beginning, join_address
from .caller_checks import CHECK, Door
from .project_code import NO_NAME, WORD, Sources
from .python_views import GIVES, SET, VIEW
from .route_files import METHODS, PYTHON_ROUTERS
from .scanned_code import Answer, Code, Scope, first_mark, scopes_of

DECORATOR = re.compile(r"^[ \t]*@(?P<on>(?:\w+\.)*)(?P<verb>\w+)[ \t]*(?P<open>\()?", re.MULTILINE)
DEFINES = re.compile(r"\s*(?:async\s+)?(?P<kind>def|class)\s+(?P<name>\w+)\s*(?P<open>\()?")
FURTHER = re.compile(r"\s*@")
ROUTED = {**{verb: METHODS[verb] for verb in ("get", "post", "put", "patch", "delete")}, "route": "GET", "api_route": "GET", "websocket": "WEBSOCKET", "on_request": "onRequest", "on_call": "onCall"}
ADDED = re.compile(r"(?<!\bdef )(?<!\bclass )\b(?:add_url_rule|add_api_route|add_api_websocket_route|add_websocket_route|add_resource|add_route|add_view|web\.(?:route|view)|(?:WebSocket|API)?Route|(?:add_|web\.)(?P<verb>get|post|put|patch|delete|head|options))(?P<open>\()")
ON = re.compile(r"(?P<marks>@)?(?P<on>(?:\w+\s*\.\s*)*)\Z")  # What a call stands on, `return router.add_api_route(…)`, and whether that marks a function.
HTTP_METHODS = re.compile(r"(?:request_)?methods?\s*=(?!=)")
VERBS = re.compile(r"(?:[\"']|\.(?=(?:GET|HEAD|POST|PUT|PATCH|DELETE|OPTIONS)\b)|\bMETH_(?!ANY\b))([A-Z]{3,}|get|head|post|put|patch|delete|options)\b")
OTHER_PATH = re.compile(r"(?:\"\"|''|(?:\w+\.)*[A-Z][A-Z\d_]{2,}\b(?!\s*[.(]))")  # The router's own address, and one that a constant holds.
NAMED_ROUTER = re.compile(r"(?i:app|api|bp|blueprint|router)\.\Z")
# Which argument is the address, by the framework that a file names: Starlette's `Route(where, view)`, aiohttp's `add_route("GET", where, view)`, Sanic's `add_route(view, where)`.
_TAKES = r"\s+import\b(?:\s*\([^()]{0,800}|[^\n(]{0,400})\b"
_AIOHTTP = rf"aiohttp\.web\w*|from\s+aiohttp{_TAKES}web"  # Many a program only asks others with it.
PLACES = tuple((re.compile(rf"\b(?:{framework})\b"), re.compile(call), at) for framework, call, at in (
    (r"(?:starlette|fastapi)\.routing", "(?:WebSocket|API)Route", 0), (rf"(?:starlette|fastapi)\.routing(?:\.|{_TAKES})Route", "Route", 0), ("starlette|fastapi", "add_route", 0),
    (_AIOHTTP, r"(?:web\.|add_)route", 1), (_AIOHTTP, r"(?:web\.|add_)(?:view|get|post|put|patch|delete|head|options)", 0), ("sanic", "add_route", 1)))
HANDLER_NAME = re.compile(r"\s*(?:(?P<endpoint>endpoint)|name|methods?|response_model|strict_slashes)\s*=")
ANSWERS_AS = re.compile(r"(?:Route|\badd_(?:api_|websocket_|api_websocket_)?route)\Z")  # Starlette and FastAPI give with `endpoint` what answers, Flask a name.
CLASS_VERB = re.compile(r"^[ \t]+(?:async\s+)?def\s+(get|post|put|patch|delete)\b", re.MULTILINE)
INSIDE = re.compile(r"^[ \t]+(?:async\s+)?def\s+(?P<name>\w+)", re.MULTILINE)
CLASS = re.compile(r"(?<![\w.@])class\s+\w")
ACTION = re.compile(r"^[ \t]*@(?:\w+\.)*(?:action|detail_route|list_route)\b", re.MULTILINE)  # It has an address of its own.
CALLED_BY_DJANGO = re.compile(r"(?:dispatch|setup|initial|test_func|has_permission|check_\w+|get_(?:queryset|object|permissions|authenticators|permission_required))$")  # Whatever the method.
DJANGO = re.compile(r"\b(?:(?:re_)?path|url|(?P<set>(?P<on>\w+)\.register))(?P<open>\()")
SETS = re.compile(r"\b(?P<name>\w+)[ \t]*(?::[^=\n]{1,80})?=[ \t]*(?:\w+\.)*\w*Router\w{0,40}\(")  # `api = DefaultRouter()`
DJANGO_FILE = re.compile(r"\burlpatterns\b|\brouter\.register\(|\brest_framework\w*(?:\.routers\b|[ \t]+import\b[^\n]{0,200}\brouters\b)|\bdef get_urls\(|\bfrom[ \t]+django\.(?:conf\.)?urls[ \t]+import\b(?:[ \t]*\([^()]{0,800}|[^\n(]{0,400})\b(?:(?:re_)?path|url)\b")
KEYWORD = re.compile(r"\w+\s*=(?!=)\s*")
NAMED_PART = re.compile(r"(?:(?P<address>route|regex|prefix)|view|viewset)\s*=(?!=)\s*")
PLAIN_VIEW = re.compile(r"^(?:(?:include|RedirectView|TemplateView|static|serve)(?!\w)|admin(?:\.site\b|$)|self\.(?:\w+\.)*urls$)")
HANDED_OVER = re.compile(r"\.as_view\(\s*\{([^}]*)")  # `Orders.as_view({"get": "list"})`
TRANSLATED = re.compile(r"(?:\w+\.)*(?:_|\w*gettext\w*)\s*(\()")


@functools.cache
def framed(code: Code) -> list[tuple[re.Pattern[str], int]]:
    """The calls that add a route in the frameworks that a file names, each with the argument that is the address."""
    return [(call, at) for framework, call, at in PLACES if framework.search(code.text)]


@functools.cache
def django(code: Code) -> bool:
    """Whether a file has a table of Django's addresses."""
    return code.python and bool(DJANGO_FILE.search(code.bare))


@functools.cache
def tables(code: Code) -> dict[int, re.Match[str]]:
    """The calls that put an address into Django's tables, or into a router of its REST framework, by where they open."""
    if not django(code):
        return {}
    made = {match["name"] for match in SETS.finditer(code.bare)}
    return {match.start("open"): match for match in DJANGO.finditer(code.bare) if not match["set"] or match["on"].lower().endswith("router") or match["on"] in made}


def added(code: Code) -> Iterator[re.Match[str]]:
    """The calls that add a route. `@web.route("/orders")`, of a blueprint that is called so, stands above its function and is none."""
    return (call for call in ADDED.finditer(code.bare) if not _front(code, call)["marks"])


def _front(code: Code, call: re.Match[str]) -> re.Match[str]:
    return ON.search(code.bare, max(0, call.start() - 80), call.start())


def names_only(code: Code, opening: int, span: tuple[int, int]) -> bool:
    """Whether an argument of a call that adds a route says what the route is called, its methods and the like, and nothing that answers."""
    name = HANDLER_NAME.match(code.bare, *span)
    return bool(name) and not (name["endpoint"] and ANSWERS_AS.search(code.bare, max(0, opening - 40), opening))


def decorated(code: Code) -> Iterator[tuple[list[re.Match[str]], re.Match[str]]]:
    """The decorators of a file, those above one function or class together, each time with what they stand above."""
    group: list[re.Match[str]] = []
    for mark in DECORATOR.finditer(code.bare):
        group.append(mark)
        after = code.until(mark.start("verb"))
        if written := DEFINES.match(code.bare, after):
            yield group, written
        if written or not FURTHER.match(code.bare, after):
            group = []


def django_parts(code: Code, opening: int) -> list[tuple[int, int]]:
    """The address and the view that an entry of Django's tables names, `path("cart/", cart)` or `path(view=cart, route="cart/")`, in this order."""
    plain, named = [], {}
    for start, end in code.parts(opening):
        if key := NAMED_PART.match(code.bare, start, end):
            named[key["address"] is None] = key.end(), end
        elif not KEYWORD.match(code.bare, start, end):
            plain.append((start, end))
    return [part for part in (named.get(False) or (plain.pop(0) if plain else None), named.get(True) or (plain.pop(0) if plain else None)) if part]


def django_address(code: Code, start: int, end: int, sure: bool) -> str | None:
    """The address that `path("cart/", …)`, `path(_("cart/"), …)` or `re_path(BASE + r"cart/$", …)` names. Unless `sure`, it has to look like one."""
    if said := TRANSLATED.match(code.bare, start, end):
        start, end = (code.parts(said.start(1)) or [(end, end)])[0]
    found = addresses(code, start, end, sure or bool(re.match(r"\(*\s*[rRfFbB]{0,2}[\"']", code.bare[start:end])))
    return "/" + found[0].lstrip("^/").removesuffix("$") if found else None


def django_answers(code: Code, start: int, end: int) -> bool:
    """Whether Django itself answers here: with a template, another address, its admin, or what another file lists."""
    return any(PLAIN_VIEW.match(word) for word in WORD.findall(code.bare[start:end]) if word not in NO_NAME)


def _verbs(code: Code, spans: list[tuple[int, int]], others: list[tuple[int, int]] | None = None) -> str:
    """The methods that a call gives with `methods=["GET", "POST"]`, or among `others`: any, where they stand elsewhere. "" where it gives none."""
    given = next((code.text[slice(*span)].upper() for span in spans if HTTP_METHODS.match(code.bare, *span)), "") or " ".join(code.text[slice(*span)] for span in others or ())
    return "|".join(dict.fromkeys(verb.upper() for verb in VERBS.findall(given))) or "ALL" if given else ""


def _per_method(sources: Sources, name: str, at: int, path: str, answer: Answer, asks: str, opening: int) -> Iterator[Door]:
    """A class that answers each method with a function of its own name."""
    text = answer.text
    verbs = list(CLASS_VERB.finditer(text))
    head = text[:re.search(r"^[ \t]+(?:@|(?:async\s+)?def\b)", text, re.MULTILINE).start()] if verbs else text
    code = Code(text, ".py")
    for verb, own in [(verb[1].upper(), f"{head}\n{code.block(first_mark(code, verb.start(1)))}") for verb in verbs] or [("ALL", text)]:
        yield Door(verb, path, name, sources.line(name, at), own, f"{asks}\n{sources.in_front(own, answer.file, answer.start)}", opening=opening)


def _least(sources: Sources, answer: Answer, names: tuple[str, ...], asks: Callable[[str], bool]) -> tuple[str, str | None]:
    """What a class of Django does for the one of these methods that asks least, the whole of it where each of them asks. What only another method does or calls
    says nothing about this one. With it stands the base that may answer as well where all of its own methods ask, if nobody here knows that one."""
    text, code = answer.text, Code(answer.text, ".py")
    held = {match["name"]: (first_mark(code, match.start()), match) for match in INSIDE.finditer(code.bare) if next(code.around(match.start()), None) is None}
    apart = {name for name, (start, match) in held.items() if ACTION.search(code.bare, start, match.start())}
    spans = {name: (start, start + len(code.block(start))) for name, (start, _) in held.items()}
    made = CLASS.search(sources.read(answer.file).bare, answer.start) if answer.file else None
    bases = sources.scripts.ready_made(answer.file, made.start()) if made else ("",)
    gives = {method: on for base in reversed(bases) for method, on in GIVES.get(base, {}).items()}
    verbs, inherits, unknown = [], not made, next((base for base in bases if base not in GIVES), None)
    for name in names:
        while name not in spans and gives.get(name):
            name = gives[name]
        if name in spans:
            verbs.append(name)
        elif name in gives or made and sources.scripts.inherits(answer.file, made.start(), name):
            inherits = True
    for verb in [*dict.fromkeys(verbs), *([""] if inherits or unknown or not verbs else [])] if verbs or apart else ():
        own, others = text[slice(*spans.get(verb, (0, 0)))], "\n".join(text[slice(*spans[other])] for other in verbs if other != verb)
        aside = [name for name in spans if name != verb and (name in verbs or name in apart or not CALLED_BY_DJANGO.match(name) and re.search(rf"\bself\.{name}\b", others) and not re.search(rf"\bself\.{name}\b", own))]
        less = text
        for start, end in sorted((spans[name] for name in aside), reverse=True):
            less = less[:start] + less[end:]
        if not asks(less):
            return less, None if verb or inherits else unknown
    return text, None


def python_doors(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    text, bare = code.text, code.bare
    scopes = [Scope(match.end(), len(text), match["name"], beginning(code, match.start("open")),
                    code.settled(match.start(), code.end(match.start("open")) + 1, match.start("open")), given=match.start("name")) for match in PYTHON_ROUTERS.finditer(bare)]

    def held(on: str, at: int) -> Scope:
        """What holds for a router at a place."""
        return (scopes_of(scopes, on.rpartition(".")[2], _meanings.place(code, on, at)) or [Scope(0, 0, on)])[-1]

    for group, written in decorated(code):
        if ROUTED.keys().isdisjoint(one["verb"] for one in group):
            continue
        begins, other = group[0].start(), sources.replaced(name, group[0].start(), written.start())
        whole = code.settled(begins, written.start() if other else begins + len(code.block(begins)), *(one.start("open") for one in group if one["open"]))
        front = sources.in_front(whole, name, begins)
        # What a function takes that is no part of the address comes from the caller too, unless something else fills it in.
        takes = [bare[start:end] for start, end in code.parts(written.start("open"))] if written["open"] and written["kind"] == "def" else []
        sent = tuple(re.match(r"\**(\w*)", one)[1] for one in takes if not re.search(r"\b(?:Depends|Security|Annotated)\b", one))
        for one in group:
            spans = code.parts(one.start("open")) if one["open"] else []
            if one["verb"] in ("on_request", "on_call"):
                yield Door(ROUTED[one["verb"]], written["name"], name, sources.line(name, one.start()), whole, front, other)
            if one["verb"] not in ROUTED or not spans or one["verb"] == "patch" and one["on"].endswith("mock.") and not re.match(r"[rRfF]?[\"']/", text[spans[0][0]:]):  # `@mock.patch(NAME)`
                continue
            scope = held(one["on"].rstrip("."), one.start())
            named = next((start + key.end() for start, end in spans if (key := re.match(r"(?:path|rule|route)\s*=\s*", bare[start:end]))), None)
            first = spans[0] if named is None else (named, next(end for start, end in spans if start < named <= end))
            several = [first, *(span for span in spans[1:] if written["kind"] == "class" and re.match(r"[rRfF]?[\"']/", text[slice(*span)]))]  # `@api.route("/cats", "/kittens")`
            paths = [path for span in several for path in addresses(code, *span, bool(scope.end or one["on"] and one["verb"] in ("route", "api_route") or NAMED_ROUTER.search(one["on"]))) if path.startswith(("/", "$", "{")) or not path and one["on"]]
            for path in paths if "=" not in bare[slice(*first)] else ():
                address = join_address(scope.prefix, path or "/")
                if written["kind"] == "class":
                    yield from _per_method(sources, name, first[0], address, Answer(whole, file=name, start=begins), scope.asks, one.start("open"))
                else:
                    yield _strangers.asked(sources, Door(_verbs(code, spans if one["verb"] in ("route", "api_route") else []) or ROUTED[one["verb"]], address, name, sources.line(name, first[0]), whole,
                                                         f"{scope.asks}\n{front}", other, sent, opening=one.start("open")), name, begins, written.start("kind"), scope.given)
    for match in added(code):
        opening = match.start("open")
        spans = code.parts(opening)
        on = "".join(_front(code, match)["on"].split())
        place = next((at for call, at in framed(code) if call.fullmatch(match[0][:-1])), None) if not match[0].startswith("add_") or NAMED_ROUTER.search(on[-20:]) else None
        paths = [span for span in spans if re.match(r"[rRfF]?[\"']/", text[slice(*span)])] or [
            span for span in spans[place or 0:][:1] if len(spans) > 1 and (OTHER_PATH.match(text[slice(*span)]) if place is None else not KEYWORD.match(bare, *span))]
        asks = held(on.rstrip("."), match.start())
        rest = [span for span in spans if span not in paths and not names_only(code, opening, span)]
        behind = sources.follow(name, code, sorted(rest, key=lambda span: not bare.startswith(("dependencies", "decorators"), span[0])))
        plain = [span for span in spans if not KEYWORD.match(bare, *span)]  # aiohttp's `add_route("GET", "/orders", list)`, Starlette's `add_route("/orders", list, ["GET"])`
        handed = any(re.match(r"handler\s*=", bare[slice(*span)]) for span in spans)  # `add_route("POST", "/orders", handler=add)`
        listed = "WEBSOCKET" if "websocket" in match[0].lower() else _verbs(code, spans, [span for span in plain if span not in paths] if match[0].endswith("route(") and len(plain) + handed > 2 else None)
        for path in (path or "/" for span in paths for path in addresses(code, *span, True)):
            if re.search(r"^class\s", behind.text, re.MULTILINE) and not listed:
                yield from _per_method(sources, name, paths[0][0], join_address(asks.prefix, path), behind, asks.asks, opening)
            else:
                call = code.settled(match.start(), code.end(opening) + 1, opening, idle=behind.idle)
                door = Door((match["verb"] or listed or ("ALL" if behind.missing or len(spans) < 2 or match[0] == "add_resource(" and not rest else "GET")).upper(), join_address(asks.prefix, path), name, sources.line(name, paths[0][0]),
                            f"{call}\n{behind.text}", f"{asks.asks}\n{behind.front}", behind.missing, opening=opening)
                own = DEFINES.search(sources.read(behind.file).bare, behind.start) if behind.file.endswith(".py") else None
                yield _strangers.asked(sources, door, behind.file, behind.start - len(call) - 1, own.start("kind"), asks.given, match.start()) if own else door
    for opening, match in tables(code).items():
        spans = django_parts(code, opening)
        if len(spans) < 2 or not WORD.search(bare, *spans[1]):
            continue
        behind = sources.follow(name, code, spans[1:2])
        path = django_address(code, *spans[0], bool(behind.text))
        if path is not None and (not django_answers(code, *spans[1]) or CHECK.search(bare, *spans[1])):
            given, view, lost = code.settled(*spans[1], idle=behind.idle), behind.text, behind.missing
            if re.search(r"^class\s", view, re.MULTILINE):
                names = tuple(re.findall(r":\s*[\"'](\w+)", handed[1])) if (handed := HANDED_OVER.search(given)) else SET if match["set"] else VIEW
                view, unknown = _least(sources, behind, names, lambda less: bool(Door("ALL", path, name, 0, f"{given}\n{less}", behind.front).check))
                lost = lost or unknown
            yield Door("ALL", path, name, sources.line(name, match.start()), f"{given}\n{view}", behind.front, lost if not CHECK.search(bare, *spans[1]) else None,
                       ("id",) if match["set"] else (), opening=opening)  # A set answers for one record as well.
