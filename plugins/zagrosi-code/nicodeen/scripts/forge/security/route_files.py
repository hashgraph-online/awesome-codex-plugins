"""Which files of a project declare routes: those whose place is their address, and those that make a router."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
import re
from pathlib import PurePosixPath
from typing import NamedTuple

from ..changes import whose_files as _whose_files
from ..changes import integrity as _integrity
from ..core import recognize_tests as _recognize_tests

JS = _integrity.JS_SUFFIXES

# The methods that a script's router has, by the names of its calls, and what makes such a router.
METHODS = {"get": "GET", "post": "POST", "put": "PUT", "patch": "PATCH", "delete": "DELETE", "del": "DELETE", "all": "ALL", "any": "ALL", "ws": "WS"}
_MAKERS = (r"(?:new\s+)?(?:require\([\"'][\w@/.-]+[\"']\)(?:\.Router)?|(?:\w+\.)?Router|express|Hono|OpenAPIHono|[fF]astify|Elysia|Koa\w*|polka|(?:Async|Auto|Itty)Router|createRouter|httpRouter"
           r"|restify\.createServer)\s*(?:<[^()]*>)?\(")
MAKER = re.compile(rf"{_MAKERS}|(?:new\s+)?(?:[hH]api|require\([\"'](?:@hapi/)?hapi[\"']\))\.[sS]erver\(")
MADE = re.compile(rf"(?:\b(?P<name>[\w$]+)\s*(?::[^=\n;]{{1,300}})?=\s*(?:await\s+)?)?(?<![\w$.]){_MAKERS}")

# What says which framework an app uses, from its own folder.
SETTINGS = re.compile(r"(?:^|/)(?:package\.json|vercel\.json|(?:next|nuxt|nitro|app|astro|svelte|vite|remix|react-router)\.config\.[cm]?[jt]s)$")
NEXT, NITRO, ASTRO = r"\"next\"|@next/|\bnext\.config\.", r"\"nuxt|\bnuxt\.config\.|\bnitro|@analogjs/", r"\"astro\"|\bastro\.config\."
REMIX, VERCEL = r"@remix-run/|@react-router/|\"react-router\"", r"\bvercel\.json\b|\"vercel\"|@vercel/node"
# What an address leaves out of a file's place: folders that only group files, those of Next that fill a slot, and the name of a folder's own page.
GROUP, LAST = r"(?:^|/)\([^/()]*\)(?=/|$)", r"(?:^|/)index$"
SLOT, USUAL = rf"{GROUP}|(?:^|/)@[^/]+(?=/|$)", rf"{GROUP}|{LAST}"
ENDINGS = re.compile(r"\bpageExtensions\s*:\s*\[(?P<own>[^\[\]]*)\](?!\s*\.)")  # `pageExtensions: ["page.tsx", "api.ts"]`: only these are pages, without what that names.
CODED = re.compile(r"\[x\+([\da-f]{2})\]")  # SvelteKit's `[x+2e]well-known` is `.well-known`.


class Place(NamedTuple):
    """A kind of files whose place is their address."""
    files: re.Pattern[str]
    uses: re.Pattern[str]  # What the settings of the app name, as others have a folder `server/api` too.
    prefix: str
    aside: str | None  # What the address leaves out of the place, or None where a dot parts folders as well.
    answers: dict[str, str]  # What the file hands out that answers there. An empty name means the whole file.
    needs: re.Pattern[str]


VERBS = {verb: verb for verb in ("GET", "POST", "PUT", "PATCH", "DELETE")}
_NITRO = r"(?P<path>.+?)(?:\.(?P<verb>connect|delete|get|head|options|patch|post|put|trace))?(?:\.(?:dev|prod|prerender))?\.[cm]?[jt]s$"
_NAMED = r"(?P<path>[^/]+?)(?:/(?:index|(?P=path)))?\.[cm]?[jt]sx?$"  # `hello.ts`, `hello/index.ts` or `hello/hello.ts`
_SHOWN = r"(?!(?:.*/)?_)"  # No folder and no file on the way that begins with `_`
FILE_ROUTES = tuple(Place(re.compile(files), re.compile(uses), prefix, aside, answers, re.compile(needs)) for files, uses, prefix, aside, answers, needs in (
    (rf"(?:^|/)app/(?:(?P<path>{_SHOWN}.*)/)?route\.[jt]sx?$", NEXT, "", SLOT, VERBS, ""),
    (rf"(?:^|/)app/(?:(?P<path>{_SHOWN}(?!(?:.*/)?\(\.).*)/)?page\.[jt]sx?$", NEXT, "", SLOT, {"default": "GET"}, r"\A(?![\s\S]*[\"']use client[\"'])[\s\S]*(?:\bdefault\s+async\b|\basync\s+function\s+[A-Z]|\b[A-Z]\w*\s*(?::[^=\n]+)?=\s*async\b)"),
    (r"(?:^|/)pages/(?P<path>api/.+?)\.[jt]sx?$", NEXT, "", LAST, {"default": "ALL"}, ""), (r"(?:^|/)pages/(?P<path>(?!api/).+?)\.[jt]sx?$", NEXT, "", LAST, {"getServerSideProps": "GET"}, ""),
    (r"(?:^|/)src/routes/(?:(?P<path>.*)/)?\+server\.[jt]s$", "", "", GROUP, {**VERBS, "fallback": "ALL"}, ""),
    (r"(?:^|/)src/routes/(?:(?P<path>.*)/)?\+page\.server\.[jt]s$", "", "", GROUP, {"actions": "ACTIONS", "load": "LOAD"}, ""),
    (r"(?:^|/)app/routes/(?P<path>.+)\.[jt]sx?$", REMIX, "", None, {"loader": "LOADER", "action": "ACTION"}, ""),
    (rf"(?:^|/)server/api/{_NITRO}", NITRO, "/api", USUAL, {"default": "ALL"}, r"\bexport\s+default\s+(?:async\b|function\b|(?:\([^()]*\)|\w+)\s*(?::[^={]+)?=>|[\w.]+\s*[(<])|[eE]ventHandler\s*[(<]"),
    (rf"(?:^|/)server/routes/{_NITRO}", NITRO, "", USUAL, {"default": "ALL"}, r"[eE]ventHandler\b"),
    (rf"(?:^|/)src/pages/(?P<path>{_SHOWN}.+)\.[jt]s$", ASTRO, "", LAST, {**VERBS, "ALL": "ALL"}, ""),
    (rf"(?:^|/)src/pages/(?P<path>{_SHOWN}.+)\.astro$", "", "", LAST, {"": "GET"}, r"\A(?![\s\S]*\bgetStaticPaths\b)[\s\S]*\bAstro\.(?:request|cookies|locals|session|params)\b"),
    (r"(?:^|/)supabase/functions/(?P<path>[^_/][^/]*)/index\.ts$", "", "", "", {"": "ALL"}, r"\bserve\s*\(|\bexport\s+default\b"),
    (rf"(?:^|/)netlify/functions/{_NAMED}", "", "/.netlify/functions", "", {"default": "ALL", "handler": "ALL"}, ""),
    (rf"(?:^|/)netlify/edge-functions/{_NAMED}", "", "", "", {"default": "ALL"}, r"\bexport\s+const\s+config\b[^;]*?\bpath\s*:"),
    (rf"(?:^|/)functions/(?P<path>{_SHOWN}.+?)\.[jt]s$", "", "", LAST, {"onRequest": "ALL", **{f"onRequest{verb.title()}": verb for verb in VERBS}}, r"\bcontext\b"),
    # Vercel calls these. Where nothing names it, they may be functions of another host, or only a folder of that name.
    (rf"^(?:(?:apps|packages)/[^/]+/)?(?P<path>api/{_SHOWN}(?!\.|.*/\.).+?)\.(?:[cm]?[jt]s|tsx)$", "", "", LAST, {"default": "ALL", **VERBS},
     r"\A(?![\s\S]*(?:\bmodule\.exports\s*=|\bexport\s+default\b)\s*(?:async\s+)?(?:function\b\s*\w*\s*)?\(?\s*(?:app|router|server|fastify)\b)[\s\S]*(?:\(\s*(?:_?req|request)\b|\b(?:_?req|request)\s*=>|\bVercelRequest\b)")))
HOSTED = FILE_ROUTES[-1]
HOSTS = FILE_ROUTES[-5:]  # The functions that a host calls, beside an app and not in it.
# In Remix a folder in `app/routes` holds one page, `route.tsx` or `index.tsx`; a list can take its pages from their folder, as `flatRoutes` and `autoRoutes` do.
FLAT = re.compile(r"@react-router/fs-routes|\"@remix-run/(?:react|dev|node|serve)\"\s*:\s*\"[~^]?2(?![\s\S]*(?:v1-route-convention|remix-flat-routes))")
FOLDERS = re.compile(r"\bfrom\s*[\"'](?:@[\w.-]+/)?[\w.-]*routes[\w.-]*[\"']")
HELPS = re.compile(r"(?:^|[./])\+|\.(?:server|client)$")  # `+shared` and `login.server.tsx`
OWN_TEST = re.compile(r"[._](?:test|spec)s?\.\w+$|(?:^|/)__(?:tests|mocks)__/")
PYTHON_ROUTERS = re.compile(r"^[ \t]*(?:self\.)?(?P<name>\w+)\s*(?::[^=\n]+)?=\s*(?:\w+\.)*(?:\w*(?:Router|Blueprint)|FastAPI|Flask|Quart|Sanic|NinjaAPI|Namespace|namespace|RouteTableDef)(?P<open>\()", re.MULTILINE)
GO_GROUPS = ("Group", "Party", "PathPrefix")
_GO_GROUPED, _GO_NEW = "|".join(GO_GROUPS), "NewRouter|NewServeMux|NewMux|Default|New"
GO_MAKER = re.compile(rf"(?P<on>[\w.]+)\.(?:(?P<group>{_GO_GROUPED})|{_GO_NEW})(?P<open>\()")
GO_MADE = re.compile(rf"(?:^|[;{{])[ \t]*(?:(?:var|if)[ \t]+)?(?P<names>[\w.]++(?:[ \t]*,[ \t]*[\w.]++)++)[ \t]*:?=(?=[^\n;]*?\.(?:{_GO_GROUPED}|{_GO_NEW})\()"
                     rf"|\b(?P<name>\w+)\s*:?=\s*{GO_MAKER.pattern}"
                     r"|\b(?P<typed>\w+)\s+\*?(?:\w+\.(?:Router|RouterGroup)|chi\.Mux|gin\.\w*(?:Engine|Group|Router|Routes)|echo\.(?:Echo|Group)|http\.ServeMux|fiber\.App)\b"
                     r"|\b(?P<outer>\w+)(?:\.With\((?:[^{}()]|\([^{}()]*\))*\))*\.(?:Route|Group)(?P<inside>\()(?:[^{}()]|\([^{}()]*\))*?\bfunc\(\s*(?:(?P<inner>\w+)\s|\)\s*\{)", re.MULTILINE)
ROUTE_CALL = re.compile(r"\.\s*(?:get|post|put|patch|delete|GET|POST|PUT|PATCH|DELETE)\(\s*[\"'`]/")


def settings_of(names: Iterable[str], text: Callable[[str], str]) -> dict[str, str]:
    """What the settings in each folder say of the app there: the names of their files and what they hold."""
    found: dict[str, str] = {}
    for name in names:
        if SETTINGS.search(name):
            folder, _, own = name.rpartition("/")
            found[folder] = f"{found.get(folder, '')}{own}\n{text(name)}\n"
    return found


def _around(name: str, settings: Mapping[str, str]) -> list[str]:
    """The folders around a file that hold settings, the nearest first."""
    return [folder for folder in (*(name[:one.start()] for one in reversed([*re.finditer("/", name)])), "") if folder in settings]


def told_of(name: str, settings: Mapping[str, str]) -> str:
    """What the settings in a file's folder and above it say, or all of them where none stand there."""
    return "\n".join(settings[folder] for folder in _around(name, settings) or settings)


def fits(files: re.Pattern[str], name: str, settings: Mapping[str, str]) -> re.Match[str] | None:
    """How the place of a file fits, seen from the folder of its app: `apps/app/app/orders/page.tsx` is the page `/orders`, and not `/app/orders`."""
    return next((found for folder in (*_around(name, settings), "") if (found := files.search(name, len(folder)))), None) if files.search(name) else None


def path_in(name: str, found: re.Match[str], told: str) -> str | None:
    """A file's place below the folder of its kind, or None where Next is told that its pages end in another way: `orders.page.tsx`."""
    if "pages/" not in found.re.pattern or not (ends := ENDINGS.search(told)):
        return found["path"] or ""
    own = next((one for one in re.findall(r"[\"'`]([\w.]+)[\"'`]", ends["own"]) if name.endswith(f".{one}")), None)
    return None if own is None else name[found.start("path"):-len(own) - 1]


def placed(name: str, settings: Mapping[str, str]) -> Iterator[tuple[Place, re.Match[str], str]]:
    """Each kind of files whose place is their address that a file is one of, and its place below their folder. Where no settings say what a project uses, the
    place alone has to do."""
    told: str | None = None
    for place in FILE_ROUTES if not re.search(r"\.d\.[cm]?ts$", name) else ():
        if found := fits(place.files, name, settings):
            told = told_of(name, settings) if told is None else told
            if (not told or place.uses.search(told)) and (path := path_in(name, found, told)) is not None:
                yield place, found, path


def is_addressed(name: str, settings: Mapping[str, str], others: _whose_files.Others) -> bool:
    """Whether a file's place is its address, and it stands neither among tests nor in what a tool made."""
    before = next((f"{name[:found.start()]}/x" for _, found, _ in placed(name, settings)), None)
    return before is not None and not (_recognize_tests.is_test_path(before) or before in others or OWN_TEST.search(name) or "node_modules/" in name)


def place_address(path: str, aside: str | None) -> str:
    """The address that a file's place stands for, without what it leaves out of it. With None, as in Remix, a dot parts folders as well unless it stands
    in brackets, a folder's own page stands in `route`, `users+` is the folder `users`, and `_auth` only stands around other pages."""
    if aside is not None:
        return "/" + CODED.sub(lambda sign: chr(int(sign[1], 16)), re.sub(aside, "", path) if aside else path).strip("/")
    parts = [re.sub(r"[\[\]]", "", part.removesuffix("+").removesuffix("_")) for part in re.split(r"[/.](?![^\[]*\])", path.removesuffix("/route"))]
    return "/" + "/".join(part for part in parts if part and not re.fullmatch(r"\(.*\)|index|_\w*", part))


def is_beside(name: str, found: re.Match[str], code: Mapping[str, str], told: str) -> bool:
    """Whether a file in `app/routes` is no route of its own: React Router's list says which are, or it only helps the route of its folder."""
    path, base = found["path"], name[:found.end("path")]
    routes = base[:-len(path) - 1]
    lists = code.get(f"{routes}.ts", code.get(f"{routes}.js"))
    if lists is not None and not FOLDERS.search(lists) or HELPS.search(path):
        return True
    if "/" in path and FLAT.search(lists or told):
        return not re.fullmatch(r"[^/]+/(?:route|index)", path)
    return not base.endswith("/route") and any(f"{base.rpartition('/')[0]}/route{end}" in code for end in (".tsx", ".jsx", ".ts", ".js"))


def makes_routes(name: str, text: str) -> bool:
    return bool({".py": PYTHON_ROUTERS, ".go": GO_MADE}.get(PurePosixPath(name).suffix, MADE).search(text) or "@Controller(" in text)
