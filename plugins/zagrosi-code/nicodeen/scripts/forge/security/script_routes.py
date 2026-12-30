"""Read the routes of JavaScript and TypeScript: Express and its like, file routes, server actions, procedures and decorated classes."""

from __future__ import annotations

import functools
import itertools
import re
from collections.abc import Iterator

from . import constants as _constants
from . import meanings as _meanings
from . import script_strangers as _strangers
from .addresses import addresses, beginning, is_setting, join_address, unwrapped
from .caller_checks import CHECK, OPTIONAL, PUBLIC, Door
from .held_members import takes
from .project_code import WORD, Sources, told
from .route_files import HOSTED, MADE, METHODS, VERCEL, Place, is_beside, place_address, placed, told_of
from .scanned_code import BODY_CHARS, Answer, Code, Scope, scopes_of
from .script_names import made_there

# `app.get("/users", …)` and its like, on a router that is made in the file, typed as one or named like one.
TYPED = re.compile(r"\b(?P<name>[\w$]+)(?:\??\s*:\s*(?:\w+\.)?(?:Express|Application|I?Router|FastifyInstance|Hono|OpenAPIHono|Elysia)|\s*=\s*[\w$]+\s*\.\s*withTypeProvider)\b")
HANDED = re.compile(r"\.\s*(?:register|group)\s*\(\s*(?:[\"'`][^\"'`\n]*[\"'`]\s*,\s*)?(?:async\b\s*)?(?:function\b\s*\w*\s*)?\(?\s*(?P<name>[\w$]+)\s*(?:[,):]|=>)")  # `fastify.register(async (api) => …)`
GIVEN = re.compile(r"(?:\b(?P<name>[\w$]+)\s*(?::[^=\n;]{1,300})?=\s*(?:await\s+)?)?(?<![\w$.])(?:new\s+)?(?:[\w$]+\s*\??\.\s*){0,9}(?=[\w$]*[rR]outer)[\w$]++\s*(?:<[^()]{0,300}>\s*)?(?P<open>\()")  # `const staff = staffRouter(db)`
ROUTERS = re.compile(r"^(?:app|router|server|fastify|hono|\w*(?:Router|Routes|App))$")
CLIENTS = re.compile(r"^(?:\$|jQuery|http|rest|msw|axios|superagent|request|mock\w*|\w*[cC]lient)$")  # These ask a server.
ON = re.compile(rf"(?<![\w$.\])])(?:(?:this|self)\s*\.\s*)?(?P<on>[A-Za-z_$][\w$]*)(?=\s*\??\.\s*(?:{'|'.join(METHODS)}|route|on|use|openapi|guard|basePath|prefix|withTypeProvider)\s*[(<])")
MOUNT = re.compile(r"\.\s*(?:use|route)\s*(?P<open>\()")
PICKED = re.compile(r"[\w$]+(?:\s*\.\s*[\w$]+|\[[^\[\]\n]*\]|\([^()\n]*\))+")  # `parts.staff`, `all[0]`, `parts.get("staff")`
PREFIX = re.compile(rf"{_meanings.BEGINS}(?P<on>(?:this\s*\.\s*)?[A-Za-z_$][\w$]*)\s*\.\s*prefix\s*(?P<open>\()")
ROUTES = re.compile(rf"\.\s*(?:{'|'.join(METHODS)}|use|register|redirect)\s*(?:<[^()]*>\s*)?\(")
ASKED = re.compile(r"(?:async\s*)?(?:function\b\s*\w*\s*)?\(?\s*(?:_?req|_?request|ctx|c|context)\b(?!\s*\??\.)[^()]*\)?\s*(?::[^=]+)?(?:=>|\{)")
ANSWERED = re.compile(r"(?:async\s*)?(?:function\b\s*\w*\s*\(\s*\)|\(\s*\)\s*(?::[^=]+)?=>)")  # `async () => "ok"`, which only a router is given.
BEHIND_NAME = re.compile(r"[\"'`/]|[\w$.]+\s*\+|(?:[\w$]+\.)*[A-Z][A-Z\d_$]*\s*\Z")  # What only an address can be behind the name of one of Koa's routes: a text, a pattern, `BASE + "/orders"` and `ORDERS`.
PLAIN = re.compile(r"[A-Za-z_$][\w$.]*")
ANSWERS = re.compile(r"(?:async\s*)?(?:function\b\s*\w*\s*)?\(\s*\w+\s*,\s*(?!next\b)(\w+)\s*\)[\s\S]*\b\1\s*\.\s*(?:json|send\w*|end|render|redirect|download|status)\b")
PARAM = re.compile(r"\.\s*param\(\s*[\"'`](\w+)[\"'`]\s*,")  # `app.param("user", find)` puts there what the address names, and not who is calling.
INNER = re.compile(r"(?:async\s*)?\(?\s*(\w+)\b[^()]*\)?\s*=>")  # `(app) => app.get(…)`
LISTED = re.compile(r"[\[,]\s*(?P<open>\{)(?=[^{}]*\bmethod\s*:)")  # An entry of a list, with its method.
HANDLED = re.compile(r"\bhandler\b")
OBJECT = re.compile(r"\(\s*(?=\{)")  # `createRoute({`
PASSED = re.compile(r"(?:\.\.\.|(?<![\w$.]))([A-Za-z_$][\w$]*(?:\.[\w$]+)*)\s*(?P<open>\()")  # `v1(createRoute({ … }))`, `createRoute({ ...v1(options) })`
PART = re.compile(r"\s*\??\.(?!\s*path\b)")  # `route.tags`, and not `route.path`.
BODY, OWN = re.compile(r"=>|\{"), re.compile(r"(?<!\bas )\b(?:const|let|var)\s")  # Where a function gives names of its own to what it is given: `const next = { ...route };`
VERB = re.compile(r"(?:\s*:)?\s*[\"'`](\w+)")
OWN_PATH = re.compile(r"\bpath\s*(?::(?!\s*(?:z\.|(?:string|[A-Z](?:[^\Wa-z]*+[a-z]\w*+)?|(?:[\w$]+\.)*path)\s*[;,})]))|\+?=(?![=>]))")  # `{ ...options, path: `/v1${options.path}` }`, and neither a type, `{ path: P }`, `{ path: z.string() }`, nor `path: options.path`.
LETS_ON = re.compile(r"\bnext\b|Required\b|\banonymous\b")  # A middleware that stands in the call itself.
HELD = re.compile(r"\$\{\s*(?!(?:process|import\.meta)\.env\b)([\w$]+)")
VISITS = re.compile(r"\{(?P<names>[^{}]*)\}\s*(?:from|=\s*require\s*\()\s*[\"']@inertiajs/")
FASTIFY_FIRST = ("onRequest", "preValidation", "preHandler")
BASED = re.compile(r"\b(?P<name>[\w$]+)\s*(?::[^=\n;]{1,300})?=\s*(?P<on>[\w$]+)\s*\.\s*basePath\s*(?P<open>\()")  # `const api = app.basePath("/api")` of Hono
OWN_CONFIG = re.compile(r"\bexport\s+const\s+config\b[^={]*=\s*(?P<open>\{)")
SCHEDULED = re.compile(r"\bhandler\b[^=\n]*=\s*schedule\s*\(")
GIVES = re.compile(r"\bexport\s+(?:default\s+(?:async\s+)?(?:function\b|handler\b|\()|(?:(?:async\s+)?function|const)\s+(?:GET|POST|PUT|PATCH|DELETE)\b)")
DEEP = 100  # Brackets around a call that are looked at.

# What a browser calls by name.
NAMED = tuple((re.compile(place), re.compile(pattern)) for place, pattern in (
    (r"\.[cm]?[jt]sx?$", r"(?:\bexport\s+const\s+(?P<constant>\w+)\s*(?::[^=\n]+)?=|\b(?P<name>\w+)\s*:)\s*(?P<method>(?:\w+\.)*\w*[pP]rocedure)\b"),
    (r"(?:^|/)convex/.+\.[jt]s$", r"\bexport\s+(?:const\s+(?P<constant>\w+)\s*=|(?P<name>default))\s*(?P<method>(?!internal)\w*(?:[qQ]uery|[mM]utation|[aA]ction))\s*\("),
    (r"\.[cm]?[jt]s$", r"(?:\bexport\s+const\s+|\bexports\.)(?P<constant>\w+)\s*=\s*(?:[\w.]+(?:\([^()]*\))?\.)*(?P<method>onRequest|onCall)\s*(?:<[^()]*>)?\((?P<name>)"),
    (r"\.remote\.[jt]s$", r"\bexport\s+const\s+(?P<constant>\w+)\s*=\s*(?P<method>query|command|form)\b(?P<name>)"),
    (r"(?:^|/)actions(?:/.+)?\.[jt]s$", r"(?:\bexport\s+const\s+(?P<constant>\w+)\s*=|\b(?P<name>\w+)\s*:)\s*(?P<method>defineAction)\s*\("),
    (r"\.[jt]sx?$", r"\bconst\s+(?P<constant>\w+)\s*=\s*(?P<method>createServerFn)\s*\((?P<name>)")))
PROCEDURE = re.compile(r"\.\s*(?:query|mutation|subscription)\s*\(")
NESTED = re.compile(r"\b(?P<name>\w+)\s*:\s*(?:\w+\.)*(?:router|create\w*Router)\s*\(")
SERVER_FILE = re.compile(r"\A\s*[\"']use server[\"']")
SERVER_INSIDE = re.compile(r"(?:function\s+(\w+)\s*\([^)]*\)|(?:const\s+(\w+)\s*=\s*)?async\s*\([^)]*\)\s*(?::[^=]+)?=>)[^{]*\{\s*[\"']use server[\"']")
LITERAL = re.compile(r"[^=]*=\s*(?:[\"'`\d\[{]|true\b|false\b)")

# Classes whose decorators name the address, as in NestJS.
CLASS = re.compile(r"(?P<marks>(?:@[\w.]+\s*(?:\(\s*\))?\s*)*)(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+\w+(?:(?:=>|[<,|&:])\s*\{\s*\}|[^{;])*(?P<body>\{)")
MEMBER = re.compile(r"(?P<marks>(?:@[\w.]+\s*(?:\(\s*\))?\s*)+)(?:(?:public|private|protected|async|static|override)\s+)*(?P<name>[\w$]+)\s*[(=]")
BASE = re.compile(r"@(?P<kind>\w*Controller|Route|Resolver|WebSocketGateway)\s*(?P<open>\()?")
MARK = re.compile(r"@(?P<verb>Head|Get|Post|Put|Patch|Delete|All|Sse|QueryMethod|Query|Mutation|Subscription|SubscribeMessage)\b\s*(?P<open>\()?")


def sometimes(code: Code, opening: int) -> bool:
    """Whether a call runs only in some cases of its function: `if (live) app.setGlobalPrefix("api")`. One that stands too deep to tell counts as such."""
    if len(around := list(itertools.islice(code.around(opening), DEEP + 1))) > DEEP:
        return True
    within = _meanings.function_around(code, opening)[0]
    places = [code.begins(opening), *(one for one in around if one > within and code.bare[one] == "{")]
    return any(_constants.controlled(code, at) or re.search(r"(?:\belse|&&|\|\||[?:])\s*\Z", code.bare[max(0, at - 40):at]) for at in places)


@functools.cache
def prefixed(code: Code) -> dict[int, int]:
    """Where the call opens that makes a router, by where the one of Koa's `router.prefix("/users")` does with which all of its routes begin. Left out is one that
    runs in another function or only in some cases, one of several, and one that is called when a route already has the address that the router was made with."""
    calls: dict[int, list[int]] = {}
    for call in PREFIX.finditer(code.bare) if "prefix" in code.words else ():
        calls.setdefault(_meanings.place(code, call["on"], call.start("on")), []).append(call.start("open"))
    found = {}
    for match in MADE.finditer(code.text) if "prefix" in code.words else ():
        opening, end = match.end() - 1, code.end(match.end() - 1) + 1
        own = [at for link, _, at in code.links(end) if link == "prefix"] + (calls.get(match.start("name"), []) if match["name"] else [])
        if (len(own) == 1 and len(code.parts(own[0])) == 1 and _meanings.function_around(code, own[0]) == _meanings.function_around(code, opening) and not sometimes(code, own[0])
                and not (beginning(code, opening) and ROUTES.search(code.bare, end, own[0]))):
            found[own[0]] = opening
    return found


def script_scopes(code: Code) -> Iterator[tuple[Scope, int, int]]:
    """The routers that a script makes, each with the address it begins with and what its making asks, and where the call that makes it opens and ends."""
    later, made = {opening: at for at, opening in prefixed(code).items()}, []
    for match in MADE.finditer(code.text):
        opening = match.end() - 1
        if (end := code.closing.get(opening)) is None:
            continue
        prefix, asks = "".join(addresses(code, *code.parts(later[opening])[0], True)[:1]) if opening in later else beginning(code, opening), ""
        for link, at, opened in code.links(end + 1):
            spans = code.parts(opened)
            if link == "basePath" and spans:
                prefix = join_address(prefix, "".join(addresses(code, *spans[0], True)[:1]))
            elif (link == "use" or link == "guard" and len(spans) == 1) and spans and code.bare[spans[0][0]] not in "\"'`":
                asks += told(code, at, code.settled(at, code.end(opened) + 1, opened))
        made.append(Scope(0, 0, match["name"] or "", prefix, asks, given=match.start("name")))
        yield made[-1], opening, end + 1
    for match in BASED.finditer(code.bare) if "basePath" in code.words else ():
        opening = match.start("open")
        held = (scopes_of(made, match["on"], _meanings.place(code, match["on"], match.start("on"))) or [Scope(0, 0, match["on"])])[-1]
        prefix = join_address(held.prefix, "".join(addresses(code, *spans[0], True)[:1])) if (spans := code.parts(opening)) else held.prefix
        last = max((opened for _, _, opened in code.links(code.end(opening) + 1)), default=opening)  # What stands further along the chain is read on that router.
        yield held._replace(name=match["name"], prefix=prefix, given=match.start("name")), opening, code.end(last) + 1


def based(code: Code, opening: int) -> str:
    """The address that a chain puts in front of a call in it, `app.basePath("/api").route("/orders", orders)`. What stands where the router is made is the
    router's own."""
    name, _, between = code.before(opening)
    openings = [at for at in reversed(between) if re.search(r"\.\s*basePath\s*\Z", code.bare[max(0, at - 30):at])] if name else []
    return functools.reduce(join_address, (path for at in openings if (spans := code.parts(at)) for path in addresses(code, *spans[0], True)[:1]), "")


def _entry(code: Code, span: tuple[int, int]) -> tuple[list[tuple[str, str]], list[tuple[int, int]], tuple[int, int] | None]:
    """What `{ method: "GET", path: "/orders", handler }` adds, as Fastify and hapi take it, what answers there and what hapi is told of who may ask."""
    entries = code.entries(span[0])
    verbs = re.findall(r"[\"'`](\w+|\*)[\"'`]", code.text[slice(*entries.get("method", (0, 0)))])
    address = entries.get("url") or entries.get("path")
    within = next((entries[key] for key in ("options", "config") if key in entries and code.bare[entries[key][0]] == "{"), None)
    handler = entries.get("handler") or within and code.entries(within[0]).get("handler")
    return ([(verb.upper().replace("*", "ALL"), one) for verb in verbs or ["ALL"] for one in addresses(code, *address, True)] if address else [],
            [*(entries[key] for key in FASTIFY_FIRST if key in entries), handler or span], code.entries(within[0]).get("auth") if within else None)


def _passed(sources: Sources, name: str, start: int, end: int) -> str:
    """What the project's functions do that a route's options go through here, `v1(createRoute({ … }))`, and those that these hand them on to."""
    texts, places = {}, [(sources.read(name), name, start, end, [])]
    for code, file, first, last, given in places:
        said = [at + len(one) for one in given for at in code.words.get(one, ()) if first <= at < last]
        for call in PASSED.finditer(code.bare, first, last):
            if given and not any(call.end() < behind <= code.end(call.start("open")) and not PART.match(code.bare, behind) for behind in said):
                continue  # `(route) => ({ ...route, middleware: [guard(route.tags)] })`
            made = sources.definition(call[1], file, call.start(1))
            found = [(made.file, made.start)] if made.file else [] if sources.scripts.outside(file, call[1].partition(".")[0], call.start(1)) else [
                (one, at) for one, starts in sources.defined.get(call[1], {}).items() for at in starts]  # `const v1 = <R>(route: R) => …`
            for one, at in found:
                if (one, at) not in texts and len(texts) < 20:
                    own = (there := sources.read(one)).block(at)
                    texts[one, at] = f"{made.text or own}\n{made.front}"
                    body = BODY.search(there.bare, at, at + len(own))
                    places.append((there, one, at, at + len(own), [] if body and OWN.search(there.bare, body.end(), at + len(own)) else takes(there, at)))
    return "\n".join(texts.values())


def _described(sources: Sources, name: str, code: Code, span: tuple[int, int]) -> list[tuple[str, str]]:
    """The method and the address of what `openapi` of Hono is given: `createRoute({ method: "get", path: "/orders", … })`, or a name for it. A function of the
    project can put the method in, `getRoute({ path: "/orders" })`. One that also changes the path or speaks of other methods, `v1(createRoute({ … }))`, and a
    name that may mean something else here than in the file where the route is written, say nothing."""
    made = sources.definition(code.bare[slice(*span)], name, span[0])
    there, start = (sources.read(made.file), made.start) if made.file else (code, span[0])
    end = start + len(there.block(start)) if made.file else span[1]
    call = OBJECT.search(there.bare, start, end)
    given = start if there.bare.startswith("{", start) else call.end() if call else None  # `openapi({ method: "get", … }, list)`
    path = there.setting(given, "path")[0] if given is not None else None
    helper = Code(_passed(sources, made.file or name, start, given) if path else "", there.suffix)
    if not path or OWN_PATH.search(helper.bare):
        return []
    method, others = there.entries(given).get("method"), [match.end() for match in re.finditer(r"\bmethod\b", helper.bare)]
    verb = VERB.match(there.text, *method) if method else VERB.match(helper.text, others[0]) if len(others) == 1 else None
    names = sources.scripts
    return [(verb[1].upper(), one) for one in addresses(there, *path, True)
            if there is code or all(names.origin(name, word) == names.origin(made.file, word) for word in HELD.findall(one) if word in code.words)] if verb else []


def visits(code: Code) -> set[str]:
    """What a page takes from Inertia to ask its server with: `router.post("/orders", order)` is no route there."""
    return {name for match in VISITS.finditer(code.text) for name in re.findall(r"([\w$]+)\s*(?:,|\Z)", match["names"])}


def _acts(sources: Sources, name: str, code: Code, span: tuple[int, int]) -> bool:
    """Whether a function or a router of the project stands here, `protectRoute`, and no address, whatever its name sounds like."""
    if code.bare[span[0]] == "[":  # One of a list says what all of it is, `app.use([log, protectRoute], orders)`.
        return any(_acts(sources, name, code, one) for one in code.parts(span[0]))
    word = PLAIN.match(code.bare, *(span := unwrapped(code, *span)))
    place = sources.place(word[0], name, span[0]) if word and not _meanings.CALLED.match(code.bare, word.end()) else None  # What a call gives can be an address.
    made = made_there(there := sources.read(place[0]), place[1]) if place else None
    return bool(place) and (made is None or bool(MADE.match(there.text, made[0])))


def _behind_name(sources: Sources, name: str, code: Code, span: tuple[int, int], koa: bool) -> bool:
    """Whether the address stands here, behind the name of a route: `router.get("order", "/orders/:id", show)` of Koa. A name that the project does not
    explain is taken for one, as an address without a slash in front, `router.get("slack", signedIn, show)`, is rare."""
    if not koa:
        return bool(re.match(r"[\"'`]/", code.text[slice(*span)]))
    if BEHIND_NAME.match(code.bare, *span):
        return True
    word = PLAIN.fullmatch(code.bare, *span)
    return bool(word) and not _acts(sources, name, code, span) and (
        not sources.place(word[0], name, span[0]) or bool(addresses(code, *span, False)) or is_setting(code, word[0], span[0]))


def _answering(code: Code, spans: list[tuple[int, int]], behind: Answer) -> str:
    """The function that answers, which stands in the call itself or is only named there."""
    return code.text[slice(*spans[-1])] if spans and _strangers.HEAD.search(code.bare, *spans[-1]) else behind.text


def _listed(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    """The entries of a list such as `[{ method: "GET", path: "/orders", handler }, …]`, wherever the list is handed to the server."""
    for match in LISTED.finditer(code.bare):
        span = match.start("open"), code.end(match.start("open")) + 1
        entries = code.entries(span[0])
        within = code.text[slice(*(entries.get("options") or entries.get("config") or (0, 0)))]  # A site that shows what an API takes lists methods and paths as well, and nothing that answers.
        if "method" in entries and entries.keys() & {"path", "url"} and ("handler" in entries or HANDLED.search(within if within[:1] in ("", "{") else sources.definition(within, name, span[0]).text)):
            places, rest, auth = _entry(code, span)
            behind = sources.follow(name, code, rest) if rest[-1] != span else Answer()
            text = f"{code.text[slice(*span)]}\n{behind.text}"
            yield from (Door(verb, one, name, sources.line(name, span[0]), text, behind.front, behind.missing, opening=span[0], followed=_strangers.said(code, auth, text, _answering(code, rest, behind), one)) for verb, one in places)


def _called(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    """`app.get("/users", …)`, `router.route("/users").get(…)`, `fastify.route({ method, url, handler })` and their like."""
    asking = visits(code)
    own = [(scope, end) for scope, _, end in script_scopes(code)]
    made = [scope for scope, _ in own if scope.name]
    names = {match["name"] for match in TYPED.finditer(code.text)} | {scope.name for scope in made}
    given_by = {code.end(match.start("open")) + 1: match["name"] or "" for match in GIVEN.finditer(code.bare)}
    handed = {match["name"] for match in HANDED.finditer(code.text)} | {*given_by.values()}
    filled = dict.fromkeys(PARAM.findall(code.text))
    mounted: list[Scope] = []
    for match in MOUNT.finditer(code.bare):  # `app.use("/admin", requireAdmin, admin)` holds for every route of `admin`, and there can be several.
        spans = code.parts(match.start("open"))
        handed.add(named := code.text[slice(*spans[-1])] if spans else "")
        if named in names:
            held = (scopes_of(made, named, given := _meanings.place(code, named, spans[-1][0])) or [Scope(0, 0, named)])[-1]
            paths = addresses(code, *spans[0], False) if len(spans) > 1 and code.text[slice(*spans[0])] not in names and not _acts(sources, name, code, spans[0]) else []
            call, behind = code.settled(match.start(), spans[-1][0], match.start("open")), spans[0][1] if paths else match.end()
            asks = call[:match.end() - match.start()] + told(code, behind, call[behind - match.start():]) + held.asks
            mounted += [held._replace(prefix=join_address(join_address(based(code, match.start("open")), path), held.prefix), asks=asks, given=given, hung=match.start("open")) for path in paths or [""]]
    # How sure it is that this is a router: 2 made here, 1 named like one, 0 neither. What `new Hono().use(requireUser).get(…)` asks is read on the way.
    chains = [(2, one._replace(asks=one.asks.removesuffix(scope.asks)), end) for scope, end in own for one in scopes_of(mounted, scope.name, scope.given) or [scope]]
    for match in ON.finditer(code.bare):
        on = match["on"]
        if on in names or not CLIENTS.match(on) and on not in asking:
            sure = 2 if on in names else 1 if ROUTERS.match(on) or not handed.isdisjoint((on, match[0])) else 0
            given = _meanings.place(code, match[0], match.start("on")) if on in names else -1
            chains.extend((sure, scope, match.end()) for scope in scopes_of(mounted, on, given) or scopes_of(made, on, given)[-1:] or [Scope(0, 0, on)])
    starts = {start for _, _, start in chains}
    chains += [(1, Scope(0, 0, one), start) for start, one in given_by.items() if start not in starts]
    for picked in filter(PICKED.fullmatch, handed):
        chains += [(1, Scope(0, 0, ""), match.end()) for match in re.finditer(rf"(?<![\w$.]){re.escape(picked)}(?=\s*\??\.)", code.text) if code.bare[match.start()] == picked[0] and match.end() not in starts]

    @functools.cache
    def hung(asks: str, at: int) -> list[tuple[str, str]]:
        """The functions named where a router is made or hung up, `app.use("/api", authenticate, router)`, each with its code."""
        return [(word, own) for word in dict.fromkeys(WORD.findall(asks)) if CHECK.search(word) and (own := sources.definition(word, name, at).text)]

    hono, koa, scope_ends = "hono" in code.text.lower(), "koa" in code.text.lower(), {scope.given: end for scope, end in own}  # Where a router is made, its own chain has said how it begins.
    inside: dict[int, tuple[str, str, str]] = {}  # Elysia's `.guard({ beforeHandle: signedIn }, (app) => app.get(…))`: how it calls the application there, and what holds for that.
    for sure, scope, start in chains:
        begins, path = scope.prefix, None
        last: list[str] = []  # Where a method names no address, Hono takes the one before: `.get("/orders", list).post(add)`.
        asks = scope.asks
        if guarded := next((inside[at] for at in code.around(start) if at in inside), None) if inside else None:
            begins, asks = (join_address(guarded[1], begins), guarded[2] + asks) if guarded[0] == scope.name else (begins, asks)
        links = list(code.links(start))
        for link, at, opening in links:
            spans = code.parts(opening)
            if not spans:
                continue
            first, rest, call = spans[0], spans[1:], told(code, at, code.settled(at, code.end(opening) + 1, opening))
            shape = code.bare[first[0]]
            places: list[tuple[str, str]] = []
            where, auth = first[0], None
            if link in METHODS and path is not None:
                if link == "all" and opening != links[-1][2]:  # `.all(requireUser)` stands in front of the methods after it.
                    asks += call
                    continue
                places, rest, where = [(METHODS[link], one) for one in path], spans, at
            elif link in METHODS and last and not addresses(code, *first, False):
                places, rest, where = [(METHODS[link], one) for one in last], spans, at
            elif link in METHODS and rest:
                loose = sure == 2 or bool(ASKED.match(code.bare, rest[-1][0]) or sure and ANSWERED.match(code.bare, rest[-1][0]))
                if len(rest) > 1 and shape in "\"'`" and code.text[first[0] + 1].isalnum() and _behind_name(sources, name, code, rest[0], koa):
                    first, rest, where, loose = rest[0], rest[1:], rest[0][0], True
                places = [(METHODS[link], one) for one in addresses(code, *first, loose)]
                last = [one for _, one in places] if hono else []
            elif link == "on" and len(spans) > 2:  # Hono's own, `app.on(["GET", "PURGE"], "/orders", list)`, whose verbs can also stand in a name.
                verbs = [verb.upper() for verb in re.findall(r"[\"'`](\w+)[\"'`]", code.text[slice(*first)]) if hono and sure == 2 or verb.isupper()]
                named = not verbs and hono and shape not in "\"'`"
                places, rest = [(verb, one) for verb in (["ALL"] if named else verbs) for one in addresses(code, *spans[1], not named or sure == 2)], spans[2:]
            elif link == "route" and shape == "{":
                places, rest, auth = _entry(code, first)
            elif link == "openapi" and rest:
                places = _described(sources, name, code, first)
            elif link == "route" and not rest:
                path = addresses(code, *first, True)
                continue
            elif link == "basePath" and scope.name and start != scope_ends.get(scope.given):
                begins = join_address(begins, "".join(addresses(code, *first, True)[:1]))
                continue
            elif link == "use" and rest and ANSWERS.match(code.bare, *rest[-1]):
                places = [("ALL", one) for one in addresses(code, *first, True)]
            if not sure and not (places and ASKED.match(code.bare, rest[-1][0])):
                break
            if not places:
                if link == "guard" and rest:
                    if own_name := INNER.match(code.bare, *rest[-1]):
                        inside[opening] = own_name[1], begins, asks + code.text[slice(*first)]
                elif link in ("use", "guard", "onBeforeHandle", "derive") and shape not in "\"'`":
                    asks += call  # It stands in front of the rest of the chain.
                continue
            behind = sources.follow(name, code, rest)
            text = "\n".join(filter(None, (asks, told(code, at, code.settled(at, code.end(opening) + 1, opening, idle=behind.idle)) if any(behind.idle) else call, behind.text)))
            answers, address = _answering(code, rest, behind), join_address(begins, places[0][1])
            followed = _strangers.said(code, auth, text, answers, address) if auth else _strangers.passed(text, behind, [*hung(asks, at), *(("", own) for span in rest[:-1] if LETS_ON.search(own := told(code, span[0], code.text[slice(*span)])))], answers, address)
            yield from (Door(verb, join_address(begins, one), name, sources.line(name, where), text, behind.front, behind.missing, tuple(own for own in filled if re.search(rf":{own}\b", one)), opening=opening,
                             hung=(scope.hung,) if scope.hung >= 0 else (), followed=followed) for verb, one in places)


def _by_place(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    """Files whose place is their address, or to which the project's own list gives one."""
    if name in sources.listed:
        for exported, at, answer in sources.exports(name):
            if exported in ("loader", "action"):
                yield from (Door(exported.upper(), path, name, sources.line(name, at), *answer[:3]) for _, path in sources.listed[name])
        return
    for place, found, path in placed(name, sources.settings):
        if not (shown := _shown(sources, name, place, code)) or place.aside is None and is_beside(name, found, sources.code, told_of(name, sources.settings)):
            continue
        if place is HOSTED and not is_hosted(sources, name) and (sources.modules.takers(name) or re.search(r"\bnext\b", code.bare)):
            continue  # Other code of the project calls it.
        answers, given = place.answers, found.groupdict()
        own = _configured(sources, found["path"], code) if "netlify" in place.files.pattern else ([], "")
        if own is None:
            return
        paths = own[0] or [join_address(place.prefix, place_address(path, place.aside))]
        doors = [Door(answers[""], one, name, sources.line(name, shown.end()), code.text[:BODY_CHARS]) for one in paths] if "" in answers else [
            Door((own[1] or given.get("verb") or answers[exported]).upper(), one, name, sources.line(name, at), *answer[:3])
            for exported, at, answer in sources.exports(name) if exported in answers for one in paths]
        if doors:
            yield from doors
            return


def _shown(sources: Sources, name: str, place: Place, code: Code) -> re.Match[str] | None:
    """Where a file shows that it answers at its place. On Vercel each one in the folder `api` does, also without a word of the request, unless other code takes from it."""
    found = place.needs.search(code.text)
    return found if found or place is not HOSTED or not _names_vercel(sources, name) or sources.modules.takers(name) else GIVES.search(code.text)


def is_hosted(sources: Sources, name: str) -> bool:
    """Whether a file in the folder `api` or the settings of its app name Vercel, which calls what stands there, or the project has no settings at all."""
    return not told_of(name, sources.settings) or _names_vercel(sources, name)


def _names_vercel(sources: Sources, name: str) -> bool:
    return bool(re.search(VERCEL, f"{told_of(name, sources.settings)}{sources.code[name]}"))


def _configured(sources: Sources, path: str, code: Code) -> tuple[list[str], str] | None:
    """The addresses that a function of Netlify gives itself, and the methods that reach it: `export const config = { path: "/orders", method: ["GET", "POST"] }`.
    None for one that a clock starts, which has no address."""
    config = OWN_CONFIG.search(code.bare)
    entries = code.entries(config.start("open")) if config else {}
    timed = re.compile(rf"^[ \t]*\[functions\.\"?{re.escape(path)}\"?\][^\[]*?^[ \t]*schedule\s*=", re.MULTILINE)
    if "schedule" in entries or SCHEDULED.search(code.bare) or any(timed.search(sources.text(name)) for name in sources.names if name.endswith("netlify.toml")):
        return None
    return addresses(code, *entries["path"], True) if "path" in entries else [], "|".join(re.findall(r"[\"'`]([A-Z]+)[\"'`]", code.text[slice(*entries.get("method", (0, 0)))]))


def _by_name(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    """Procedures and server actions, which a browser calls by name."""
    text = code.text
    nested = [(match["name"], match.end(), code.end(match.end() - 1)) for match in NESTED.finditer(code.bare)] if "ocedure" in text else []
    for place, pattern in NAMED:
        for match in pattern.finditer(text) if place.search(name) else ():
            own = match["constant"] or match["name"]
            start = match.start("constant") if match["constant"] else match.start()
            step = start
            if match["name"] and match["name"] != "default":  # An entry of an object, up to the next one.
                while (found := re.compile(r"[,()\[\]{}]").search(code.bare, step)) and found[0] in "([{":
                    step = code.end(found.start()) + 1
                whole = text[start:found.start() if found else len(text)]
            else:
                whole = code.block(match.start())
            if match["method"].endswith("rocedure") and not PROCEDURE.search(whole):
                continue
            path = ".".join([*(router for router, first, last in nested if first <= start <= last), own])
            yield Door(match["method"].rpartition(".")[2], path, name, sources.line(name, match.start()), whole)
    if SERVER_FILE.match(text):
        for exported, at, answer in sources.exports(name):
            if not LITERAL.match(code.bare, at, at + 200) or "=>" in answer.text:
                written = re.match(r"export\s+default\s+(?:async\s+)?function\s+(\w+)", answer.text)
                yield Door("action", written[1] if written else exported, name, sources.line(name, at), *answer[:3])
    elif "use server" in text:
        for match in SERVER_INSIDE.finditer(text):
            yield Door("action", match[1] or match[2] or "inline", name, sources.line(name, match.start()), code.block(match.start()))


def _classes(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    """Classes whose decorators name the address of each method."""
    for held in CLASS.finditer(code.flat(0, len(code.bare))):
        if not (base := BASE.search(code.bare, *held.span("marks"))):
            continue
        given = code.parts(base.start("open")) if base["open"] else []
        if given and code.bare[given[0][0]] == "{":
            given = [span for key, span in code.entries(given[0][0]).items() if key == "path"]
        prefixes = [path for span in given[:1] for path in addresses(code, *span, True)] if base["kind"].endswith(("Controller", "Route")) else []
        opening = held.start("body")
        for member in MEMBER.finditer(code.flat(opening + 1, code.end(opening))):
            start = opening + 1 + member.start()
            marks = code.text[start:opening + 1 + member.end("marks")]
            for mark in MARK.finditer(code.bare, start, opening + 1 + member.end("marks")):
                spans = code.parts(mark.start("open")) if mark["open"] else []
                verb = METHODS.get(mark["verb"].lower()) or {"Sse": "GET", "Head": "HEAD", "QueryMethod": "QUERY", "SubscribeMessage": "message"}.get(mark["verb"], mark["verb"])
                own = [path for span in spans[:1] for path in addresses(code, *span, True)]
                paths = [join_address(prefix or "/", one).rstrip("/") or "/" for prefix in prefixes or [""] for one in own or [""]] if verb.isupper() else own[:1] or [member["name"]]
                # What a method says about who may call it goes before what its class says with the same decorator, `@Authenticated({ public: true })`.
                said = [re.escape(one[0].partition("(")[0]) for one in OPTIONAL.finditer(marks) if "(" in one[0]]
                over = "" if PUBLIC.search(marks) else re.sub(rf"@(?:{'|'.join(said)})\b", "", code.text[slice(*held.span("marks"))]) if said else code.text[slice(*held.span("marks"))]
                text = f"{over}\n{marks}{(method := code.block(opening + 1 + member.end('marks')))}"
                followed = _strangers.guarded(sources, name, text, held.start(), method, paths[0] if paths else "")
                yield from (Door(verb, path if verb.isupper() else path or member["name"], name, sources.line(name, mark.start()), text, followed=followed) for path in paths)


def script_doors(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    yield from _called(sources, name, code)
    yield from _listed(sources, name, code)
    yield from _by_place(sources, name, code)
    yield from _by_name(sources, name, code)
    if BASE.search(code.bare):
        yield from _classes(sources, name, code)
