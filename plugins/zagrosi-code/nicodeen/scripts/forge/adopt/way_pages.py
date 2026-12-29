"""Find the pages of a web project: files whose place is their address, and the routes that markup or a list of objects declares."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
import itertools
import re

from ..security import addresses as _addresses
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from .way import Project, Way

# Files whose place is the address of a page, what the project has to use for that to hold, and what the address leaves out of the place.
PAGES = tuple((re.compile(files), re.compile(needs), aside) for files, needs, aside in (
    (r"(?:^|/)app/(?:(?P<path>(?!(?:.*/)?(?:_|\(\.)).*)/)?page\.(?:[jt]sx?|mdx?)$", r"\"next\"|@next/", _route_files.SLOT),
    (r"(?:^|/)pages/(?P<path>(?!api/|_\w+\.).+?)\.(?:[jt]sx?|mdx?)$", r"\"next\"|@next/", _route_files.LAST),
    (r"(?:^|/)pages/(?P<path>(?!(?:.*/)?-[^/]*$).+?)\.vue$", r"\"nuxt3?\"", rf"{_route_files.GROUP}|(?:^|/)index(?=/|$)"),  # Nuxt leaves out a folder that is called index too, and passes over `-row.vue`.
    (r"(?:^|/)src/routes/(?:(?P<path>.*)/)?\+page(?:@[^/]*)?\.(?:svelte|md)$", r"", _route_files.GROUP),
    (r"(?:^|/)src/pages/(?P<path>(?!_|.*/_).+?)\.(?:astro|mdx?)$", r"\"astro\"", _route_files.LAST),
    (r"(?:^|/)app/routes/(?P<path>.+)\.[jt]sx$", r"@remix-run/|@react-router/", None),
    (r"(?:^|/)src/routes/(?P<path>.+)\.[jt]sx$", r"\"(?:@solidjs/|solid-)start\"", _route_files.USUAL),
    (r"(?:^|/)app/(?P<path>(?!_layout|\+)(?:[^/]+/)*(?!_layout|\+)[^/]+?)\.[jt]sx$", r"\"expo-router\"", _route_files.USUAL)))
NEXT = re.compile(r"^(?P<app>(?:.*/)?app)/(?:.*/)?page\.[jt]sx?$")
SHOWS = re.compile(r"\bexport\s+default\b|\bas\s+default\b|\bexport\s*\{\s*default\b|\bmodule\.exports\b")  # A file beside the pages that hands nothing out is none.
FRAME = re.compile(r"(?:^|[./])_(?!index\b)[^./]*(?:/route)?$")  # Remix's `_auth.tsx` stands around the pages below it and has no address.
ROUTERS = re.compile(r"react-router|vue-router|@angular/router|@solidjs/router")

TAG = re.compile(r"<(?P<close>/)?\w*Route\b")
TAG_END = re.compile(r"[{>]")
GIVEN = re.compile(r"(?<![\w-])path\s*=\s*(?P<value>[\"'`{])")
SHOWN = re.compile(r"(?<![\w-])(?:element|[cC]omponent|render|lazy)\s*=")
BELOW = re.compile(r"\s*(?:\{[^{}]*\}\s*)*<\w*Route\b")
KEY = re.compile(r"(?<![\w$.])(?:path[\"']?\s*:(?!\s*+(?:\{|\[?\s*+(?:PropTypes|(?:[\w$]+\.)*[sS]tring)\b))(?P<name>\s*[\w$]+(?=\s*(?:[,}]|=(?![=>]))))?|index[\"']?\s*:\s*true\b)")  # A type has `path: string`, what a component takes `path: String`, and a row of a list `index: number`.
TAKEN = re.compile(r"\s*(?:of\b|(?::(?:[^(){};=\n]|\{[^{}]*\})*+)?=(?![=>]))")  # What follows `{ path: at, component }` where it only takes both out of something: `= props`, `: Props = props`, `of places`.
BODY = re.compile(r"\s*(?::\s*(?:[\w$][^(){};=]*|\{[^{}]*\}\s*))?(?:=>|\{)")  # And what follows the brackets around what a function takes.
ANSWERS = {"element", "Component", "component", "components", "lazy", "loadComponent", "loadChildren"}
ANSWERED = re.compile(rf"\b(?:{'|'.join(sorted(ANSWERS))})\s*[:(,}}]")
FILE_ROUTE = re.compile(r"\bcreate(?:Lazy)?FileRoute(?P<open>\()")
FRAMES = rf"{_route_files.GROUP}|(?:^|/)_[^/]*(?=/|$)|_(?=/|$)"  # TanStack's `/_auth/orders` and `/orders_/$id`


def pages(project: Project) -> Iterator[Way]:
    yield from _placed(project)
    yield from _listed(project)
    for name, text in project.sources.code.items():
        if PurePosixPath(name).suffix.lower() not in _route_files.JS:
            continue
        found = _elements if TAG.search(text) else None, _objects if KEY.search(text) and ANSWERED.search(text) and (ROUTERS.search(text) or ROUTERS.search(project.packages)) else None
        code = project.sources.read(name) if any(found) or FILE_ROUTE.search(text) else None
        for path, at in [*(one for finder in found if finder for one in finder(project, name, code)), *_files(project, name, code)] if code else ():
            yield Way("page", f"page {path}", name, code.line(at), code.block(at))


def _placed(project: Project) -> Iterator[Way]:
    """Pages whose file's place is their address."""
    sources = project.sources
    nexts = {found["app"] for name in project.names if (found := NEXT.match(name))}
    for name in project.names:
        for files, needs, aside in PAGES if name not in sources.tests else ():
            if not (found := _route_files.fits(files, name, sources.settings)) or not needs.search(project.above(name)):
                continue
            if (path := _route_files.path_in(name, found, _route_files.told_of(name, sources.settings))) is None:
                continue
            text = sources.code.get(name, "")
            if re.search(r"\.[jt]sx?$", name) and text and not SHOWS.search(text) or "expo" in needs.pattern and any(name.startswith(f"{app}/") for app in nexts):
                continue
            if aside is None and _beside(project, name, found):
                continue
            yield Way("page", f"page {_route_files.place_address(path, aside)}", name, 1, text[:_scanned_code.BODY_CHARS])
            break


def is_within(project: Project, name: str, at: int) -> bool:
    """Whether the folder that begins here in a file's place is a part of its address, as `docs` is in `app/docs/page.tsx`."""
    settings = project.sources.settings
    pages = [found for files, needs, _ in PAGES if (found := _route_files.fits(files, name, settings)) and needs.search(project.above(name))]
    return any(found["path"] and found.start("path") <= at + 1 for found in (*pages, *(found for _, found, _ in _route_files.placed(name, settings))))


def _beside(project: Project, name: str, found: re.Match[str]) -> bool:
    """Whether a file in `app/routes` is no page of its own: it is no route, or stands around other pages, as `orders.tsx` does around `orders._index.tsx`."""
    code, own = project.sources.code, name[:found.end("path")].removesuffix("/route")
    return (bool(FRAME.search(found["path"])) or any(f"{own}._index{end}" in code for end in (".tsx", ".jsx", "/route.tsx", "/route.jsx"))
            or _route_files.is_beside(name, found, code, project.above(name)))


def _listed(project: Project) -> Iterator[Way]:
    """The pages in React Router's own list. An index page stands inside the one that has its address."""
    code, listed = project.sources.code, project.sources.listed
    indexed = {path for places in listed.values() for how, path in places if how == "index"}
    for name, places in listed.items():
        for how, path in places:
            if name in code and SHOWS.search(code[name]) and (how == "index" or how == "route" and path not in indexed):
                yield Way("page", f"page {path}", name, 1, code[name][:_scanned_code.BODY_CHARS])


def _below(above: str, path: str) -> str:
    """The address of a page that stands inside another one."""
    return "/" + (path if path.startswith("/") else f"{above}/{path}").strip("/")


def _elements(project: Project, name: str, code: _scanned_code.Code) -> Iterator[tuple[str, int]]:
    """`<Route path="orders"><Route path="new" element={<New />} /></Route>`."""
    above: list[str] = []
    for tag in TAG.finditer(code.bare):
        if tag["close"]:
            del above[-1:]
            continue
        at = tag.end()
        while (step := TAG_END.search(code.bare, at)) and step[0] == "{":
            at = code.end(step.start()) + 1
        if not step:
            return
        flat = code.flat(tag.end(), step.start())
        own = above[-1] if above else ""
        given = GIVEN.search(flat)
        alone = code.bare[step.start() - 1] == "/"
        if given:
            start = tag.end() + given.start("value")
            end = code.end(start) if given["value"] == "{" else code.bare.find(given["value"], start + 1) + 1
            own = _below(own, project.known("".join(_addresses.addresses(code, start + (given["value"] == "{"), end, True)[:1]), name, start))
        if (given or re.search(r"(?<![\w-])index\b", flat)) and (alone or SHOWN.search(flat) or not BELOW.match(code.bare, step.end())):
            yield own or "/", tag.start()
        if not alone:
            above.append(own)


def _objects(project: Project, name: str, code: _scanned_code.Code) -> Iterator[tuple[str, int]]:
    """`{ path: "/orders", component: Orders, children: [{ path: "new", component: New }] }`."""
    def entries(opening: int) -> dict[str, tuple[int, int]]:
        if opening not in read:
            read[opening] = code.entries(opening)
        return read[opening]

    def address(opening: int | None) -> str:
        """The address of the route that this object is, below those that hold it."""
        if opening is None or code.bare[opening] != "{":
            return ""
        path = entries(opening).get("path")
        listed = code.outer[opening]
        holder = code.outer[listed] if listed is not None and code.bare[listed] == "[" else None
        inside = holder is not None and code.bare[holder] == "{" and "children" in entries(holder) and entries(holder)["children"][0] == listed
        above = address(holder) if inside else ""
        return _below(above, project.known("".join(_addresses.addresses(code, *path, True)[:1]), name, path[0]) if path else "")

    def takes(at: int) -> bool:
        """Whether an object only takes its parts out of something: `({ path: at, component }) => …`, `const { path: at, component } = props`."""
        for outer in itertools.islice(code.around(at), 8):
            front = code.bare[max(0, at - 200):at].rstrip()[-1:]
            if code.bare[outer] == "(" and front in ("(", ",") and BODY.match(code.bare, code.end(outer) + 1):
                return True
            if code.bare[outer] == "(" or front not in ("[", ",", ":"):  # Behind `const` stands the whole of it, in a function too.
                break
            at = outer
        return TAKEN.match(code.bare, code.end(at) + 1) is not None

    read: dict[int, dict[str, tuple[int, int]]] = {}
    seen = set()
    for key in KEY.finditer(code.bare):
        opening = next(code.around(key.start()), None)
        if (opening is not None and opening not in seen and code.bare[opening] == "{" and entries(opening).keys() & ANSWERS and entries(opening).keys() & {"path", "index"}
                and not (key["name"] and takes(opening))):
            seen.add(opening)
            yield address(opening), opening


def _files(project: Project, name: str, code: _scanned_code.Code) -> Iterator[tuple[str, int]]:
    """TanStack's `createFileRoute("/orders")`; a page's lazy half is no page of its own, and neither is the frame around one."""
    stem, _, suffix = name.rpartition(".")
    if ".lazy." in name and name.replace(".lazy.", ".") in project.sources.code or any(f"{re.sub(r'[./]route$', '', stem)}{sign}index.{suffix}" in project.sources.code for sign in "./"):
        return
    for match in FILE_ROUTE.finditer(code.bare):
        settings = code.parts(after) if code.bare.startswith("(", after := code.end(match.start("open")) + 1) else []
        held = code.entries(settings[0][0]) if settings and code.bare[settings[0][0]] == "{" else {}
        if "server" in held and "component" not in held:  # It answers programs, and shows no page.
            continue
        for path in _addresses.addresses(code, *code.parts(match.start("open"))[0], True) if code.parts(match.start("open")) else ():
            yield _route_files.place_address(path, FRAMES), match.start()
