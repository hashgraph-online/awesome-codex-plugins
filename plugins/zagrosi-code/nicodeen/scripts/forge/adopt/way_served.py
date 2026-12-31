"""Find the folders of files that a program hands out to anyone, each below the address of the router on which the call stands that serves it."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
import re
from typing import NamedTuple

from ..security import addresses as _addresses
from ..security import go_routes as _go_routes
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security.caller_checks import Door
from .way import Project, Way, some
from .way_hung import under
from .way_mounts import Mounts


class Kind(NamedTuple):
    """How a language serves files."""
    made: re.Pattern[str]  # What reads them, or in Go the call that says where.
    hung: re.Pattern[str]  # The call that is given that, and names the address first. With Actix the other one does.
    other: re.Pattern[str]  # Every way to do so. Where the two above don't read it, a gap says so.


class Served(NamedTuple):
    """The call on a router that says where files are served."""
    start: int  # Where it begins,
    opening: int  # and where its arguments do.
    paths: list[str]
    sure: bool = True  # Whether these are certain,
    folder: bool = True  # and whether everything below them is served, and not a single file at them.


KINDS = {suffix: Kind(*map(re.compile, patterns)) for suffixes, patterns in (
    (_route_files.JS, (r"(?<![\w$.])(?:[\w$]+\s*\.\s*static|serveStatic)\s*(?P<open>\()", r"\.\s*use\s*\Z", r"\bexpress\s*\.\s*static\s*\(|\bserveStatic\s*\(|\.\s*useStaticAssets\s*\("
                       r"|\bServeStaticModule\s*\.\s*forRoot|(?:\bfrom\s*|\brequire\(\s*)[\"'](?:koa-static|@fastify/static|fastify-static|@elysiajs/static|sirv)[\"']")),
    ((".py",), (r"(?:(?<![\w.])(?:\w+\.)*\w*StaticFiles|\.\s*frontend(?=\s*\([^()]*\bdirectory\s*=))\s*(?P<open>\()", r"(?:\.\s*m|(?<![\w.])M)ount\s*\Z",
                r"\bStaticFiles\s*\(|\.\s*frontend\s*\([^()]*\bdirectory\s*=|\.\s*add_static\s*\(|\bweb\s*\.\s*static\s*\(|\.\s*static\s*\(\s*[\"']/|(?<![\w.])static\s*\([^()]*\bdocument_root\s*=|\bstaticfiles_urlpatterns\s*\(\s*\)|[(,]\s*static_(?:folder\s*=(?!\s*None)|url_path\s*=)")),
    ((".go",), (r"\.\s*(?:Static(?:FS|File|FileFS)?|File)\s*(?P<open>\()", r"", r"(?!)")),
    ((".rs",), (r"(?<!\w)(?:ServeDir|Files)\s*::\s*new\s*(?P<open>\()", r"\.\s*(?:nest_)?service\s*\Z",
                r"(?<!\w)(?:(?:ServeDir|Files)\s*::\s*new|FileServer\s*::\s*(?:from|new))\s*\(|\.\s*fallback_service\s*\(\s*(?:\w+\s*::\s*)*ServeFile\b"))) for suffix in suffixes}
FLASK = re.compile(r"(?<![\w.])(?:\w+\.)?(?:Flask|Quart)\s*\((?![^()]*\bstatic_folder\s*=)")  # It serves the folder `static` beside its file, where there is one.
ECHO = re.compile(r"\blabstack/echo\b")  # Its `e.File("/", "index.html")` names an address. The `File` of others is something else.
NEST = re.compile(r"\bNestFactory\b")  # In such a file `app.use("/files", express.static("files"))` stands on the server of NestJS, or on the one below that.


def served(project: Project, mounts: Mounts) -> Iterator[Way]:
    """`app.use("/files", signedIn, express.static("files"))`, `app.mount("/files", StaticFiles(directory="files"))`, `r.Static("/files", "./files")` and their like."""
    left = []
    for name, text in project.sources.code.items():
        suffix = PurePosixPath(name).suffix.lower()
        kind, flask = KINDS.get(suffix), suffix == ".py" and FLASK.search(text)
        if not kind or not (kind.made.search(text) or kind.other.search(text) or flask):
            continue
        code = project.sources.read(name)
        read = [(door.opening, code.end(door.opening)) for door in project.doors if door.file == name and door.opening is not None]
        for made in kind.made.finditer(code.bare):
            if any(start <= made.start() < end for start, end in read) or not (one := _hung(mounts, kind, name, code, made)):
                continue
            read.append((one.start, code.end(one.opening)))
            for path in one.paths:
                door = Door("GET", path, name, code.line(one.opening), "", opening=one.opening)
                unsure = not one.sure or not mounts.whole(door) and not (NEST.search(code.text) and mounts.on_top)
                for address in mounts.addresses(door) if suffix == ".go" else [under(front, path) for front in mounts.over(name, one.opening) or [""]]:
                    shown = f"{address.removesuffix('*').rstrip('/')}/*" if one.folder else address
                    yield Way("route", f"GET {shown}", name, door.line, code.block(one.start), unsure=unsure)
        places = [match.start() for match in kind.other.finditer(code.text)]
        if flask and any(other.startswith(f"{PurePosixPath(name).parent}/static/".removeprefix("./")) for other in project.names):
            places += [match.start() for match in FLASK.finditer(code.bare)]
        left += [f"{name}:{code.line(at)}" for at in places if not any(start <= at < end for start, end in read)]
    if left := [place for place in dict.fromkeys(left) if not project.aside(place)]:
        project.gaps.append(f"Files served at {some(left)} are not in this list: read there which ones, or what else answers, and below which address.")


def _hung(mounts: Mounts, kind: Kind, name: str, code: _scanned_code.Code, made: re.Match[str]) -> Served | None:
    """The call that says where such files are served."""
    start, opening, given = made.start(), made.start("open"), code.parts(made.start("open"))
    if not name.endswith(".go") and "frontend" not in made[0]:
        around = code.outer.get(opening)
        if around is None or not (call := kind.hung.search(code.bare, max(0, around - 40), around)):
            return None
        start, opening = call.start(), around
    spans = given if made[0].startswith("Files") else code.parts(opening)
    if name.endswith(tuple(_route_files.JS)):
        paths, sure = mounts.front(name, code, *spans[0], False) if len(spans) > 1 else ([], True)
        alone = bool(given) and code.bare[given[0][0]] == "{" and paths and not paths[0].endswith("*")  # Hono's `app.use("/favicon.ico", serveStatic({ path: "./favicon.ico" }))`
        return Served(start, opening, paths or [""], sure, not alone)
    first = next(((key.end(), end) for start, end in spans if code.python and (key := _addresses.PREFIXED.match(code.bare, start, end))), spans[0] if spans else None)
    paths = [mounts.project.known(path, name, first[0]) for path in _addresses.addresses(code, *first, True)[:1]] if len(spans) > 1 else []
    if not paths or not name.endswith(".go"):
        return Served(start, opening, paths) if paths else None
    on = code.before(opening)[0].rpartition(".")[2]
    group = _scanned_code.scope_at(mounts.routers.go_scopes(name), on, opening)
    if not group.end and not _go_routes.GO_ROUTERS.match(on) or "Static" not in made[0] and not (ECHO.search(code.text) and paths[0].startswith("/")):
        return None  # `apis.Static(files, true)`, `c.File("./report.pdf")`
    return Served(start, opening, [_addresses.join_address(group.prefix, path) for path in paths], folder="File" not in made[0])  # The door finder puts what a group begins with in front as well.
