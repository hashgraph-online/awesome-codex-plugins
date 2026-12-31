"""Find every way into a program: what a person, another program or the clock can start, and what it keeps.

It reads the code and never runs it. Routes come from the door finder of the security check, everything else from the
rows of `way_patterns`. What it can't read, `find` says in its gaps, so that no way in goes missing in silence."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
import posixpath
import re

from ..changes import integrity as _integrity
from ..core import recognize_tests as _recognize_tests
from ..core import wording as _wording
from ..security import caller_checks as _caller_checks
from ..security import constants as _constants
from ..security import python_routes as _python_routes
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security import script_routes as _script_routes
from ..security import unread_routes as _unread_routes
from . import code_places as _places
from . import way_commands as _commands
from . import way_fronts as _fronts
from . import way_groups as _groups
from . import way_hung as _hung
from . import way_mounts as _mounts
from . import way_pages as _pages
from . import way_patterns as _patterns
from . import way_routers as _routers
from . import way_served as _served
from . import way_tables as _tables
from .way import ASIDE, Project, Way, by_constant, called, kebab, some

# Every kind, in the order a person would tell them: what is seen, what is called, what runs by itself, what is kept.
KINDS = ("page", "screen", "route", "webhook", "action", "procedure", "query", "mutation", "subscription", "rpc", "message", "command", "schedule", "job", "queue", "export", "table")
WEBHOOK = re.compile(r"web_?-?hooks?\b|(?:^|/)hooks?/", re.IGNORECASE)
TYPE = re.compile(r"\btype\s+(?P<name>\w+)\b[^{}]*(?P<open>\{)")
ROOTS = re.compile(r"\bschema\b[^{}=]*\{(?P<roots>[^{}]*)\}")  # `schema { query: Root }`
FIELDS = re.compile(rf"\btype\s+(?:Query|Mutation|Subscription)\b|{ROOTS.pattern}")
SAID = re.compile(r"\"\"\"[\s\S]*?\"\"\"|\"(?:[^\"\\\n]|\\.)*\"|#[^\n]*")  # What a schema only tells its reader.
SCHEMA_WORD = re.compile(r"\b(?:type|schema)\b")
SCHEMA = 8 << 20  # A schema that a tool wrote can be long.
STAR = re.compile(r"\bexport\s*\*\s*as\s+(?P<name>\w+)\s+from\b")
PUBLIC = {".go": re.compile(r"^(?:func|type)\s+(?P<name>[A-Z]\w*)", re.MULTILINE),
          ".rs": re.compile(r"^pub\s+(?:(?:async|unsafe|const)\s+)*(?:fn|struct|enum|trait|type|mod|use)\s+(?P<name>[\w:]+)", re.MULTILINE)}
APP_URLS = re.compile(r"(?:include\(\s*\(?\s*)?(?:self\.)?(?:\w+\.)*\w+(?:\([^()]*\))?\.(?:get_)?urls\b")  # What a Django app configuration hands out.
PLAIN_VIEW = re.compile(r"(?<![\w.])(?:\w+\.)*(?:(?:TemplateView|RedirectView)\b|site\.urls\b)")  # Django's own, which need no code and are no door to guard.
ADDRESS = re.compile(r"[rRfFbB]{0,2}[\"'`]")
WRAPS = re.compile(r"(?:(?!(?:async|function|func|lambda)\b)[\w$.]+\()*")  # What a function that is written there is handed to: `wrap(async (req) => …)`.
ON_ERROR = re.compile(r"(?:async\s*)?(?:function\b\s*\w*\s*)?\(\s*\w+(?:\s*:[^,()]+)?(?:\s*,\s*\w+(?:\s*:[^,()]+)?){3}\s*\)")  # Express calls a function of four only when something failed.
SERVICE = re.compile(r"^[ \t]*service\s+(\w+)", re.MULTILINE)
SINGLE = frozenset(("page", "screen", "export", "table"))  # Of any other kind, two of one name in a file are two ways in.
PLACED = re.compile(r"(?:^|/)app/routes/")
VERSIONED = re.compile(r"[(,]\s*version(?:_prefix)?\s*=(?!=)")  # `Blueprint("shop", version=1)` of Sanic begins at `/v1`.
NO_SANIC = re.compile(r"\b(?:fastapi|flask|starlette|aiohttp|django|setuptools)\b")
COVERED = {"GraphQL fields": ("query", "mutation"), "gRPC services": ("rpc",), "Messages over a socket": ("message",)}


def _given(code: _scanned_code.Code, door: _caller_checks.Door) -> list[tuple[int, int]]:
    """What the call that gives a route its address names besides, the function that answers last."""
    if door.opening is None:  # `export const POST = withUser(addItem)`
        line = code.start(door.line)
        after = code.bare.find("\n", line) % (len(code.bare) + 1)
        return next((code.parts(start) for start, end in sorted(code.closing.items(), reverse=True) if code.bare[start] == "(" and start < after and end > line), [])
    spans = code.parts(door.opening)
    if len(spans) == 1 and code.bare[spans[0][0]] == "{":  # `fastify.route({ method, url, preHandler, handler })`
        entries = code.entries(spans[0][0])
        return [entries[name] for name in (*_script_routes.FASTIFY_FIRST, "handler") if name in entries]
    if door.opening in _python_routes.tables(code):
        return _python_routes.django_parts(code, door.opening)[1:]
    spans = [(start, end) for start, end in spans if not ADDRESS.match(code.text, start, end) and not (code.python and _python_routes.names_only(code, door.opening, (start, end)))]
    if door.file.endswith(".go") and "labstack/echo" in code.text:
        return spans[1:] + spans[:1]  # Echo names what comes first last.
    return spans[:-1] if len(spans) > 1 and ON_ERROR.match(code.bare, *spans[-1]) else spans


def _behind(project: Project, door: _caller_checks.Door) -> tuple[str, str, str]:
    """Where the function or class stands that a route only names, when that is another file, its code, and all that the route names."""
    code = project.sources.read(door.file)
    spans = _given(code, door)
    inline = [bool(_scanned_code.INLINE.search(code.bare, *span)) for span in spans]
    leads = ", ".join(f"{WRAPS.match(code.bare, *span)[0]}…" if written else _places.plain(code, *span) for span, written in zip(spans, inline))
    decorates = door.opening is not None and code.bare[code.bare.rfind("\n", 0, door.opening) + 1:door.opening].lstrip().startswith("@")  # What answers stands right below.
    place = None if not spans or inline[-1] or decorates else _place_of(project, door.file, *spans[-1])
    if door.opening is None:
        leads = ""
    if not place or place[0] == door.file:
        return "", "", leads
    return f"{place[0]}:{project.sources.line(*place)}", project.sources.read(place[0]).block(place[1]), leads


def _place_of(project: Project, file: str, start: int, end: int, further: bool = True) -> tuple[str, int] | None:
    """Where the function or class stands that this part of a file names, in Rust also through one name that the file gives it."""
    code = project.sources.read(file)
    found = project.sources.running(file, start, end)
    if found.unread or found.written or found.given or not found.names:
        return None
    word, at = found.names[-1]
    if place := project.sources.place(word, file, at):
        return place
    how, _, stop = _routers.given(code, word, at) if further and file.endswith(".rs") else ("", 0, 0)
    value = _constants.value(code, stop) if how == "assigned" else None
    return _place_of(project, file, value, code.until(value), False) if value is not None else None  # `let list = get(orders::list);`


def _plain(project: Project, mounts: _mounts.Mounts) -> Iterator[Way]:
    """The addresses for which Django only fills a template, sends the visitor elsewhere or shows its admin."""
    doors = {(door.file, door.line) for door in project.doors}
    for name, text in project.sources.code.items():
        if name.endswith(".py") and PLAIN_VIEW.search(text) and _python_routes.DJANGO_FILE.search(text):
            code = project.sources.read(name)
            for opening, match in _python_routes.tables(code).items():
                spans = _python_routes.django_parts(code, opening)
                line = code.line(match.start())
                if len(spans) > 1 and (name, line) not in doors and PLAIN_VIEW.match(code.bare, spans[1][0]) and (path := _python_routes.django_address(code, *spans[0], True)):
                    for front in mounts.over(name, opening) or [""]:
                        yield Way("route", f"GET {_hung.under(front, path)}", name, line, code.text[match.start():code.end(opening) + 1])


def _further(project: Project) -> set[tuple[str, bool]]:
    """The files of whose routes a framework says more than their code does: Sanic can put a version in front of them, and HonoX hangs a router in `app/routes`
    below its place. With True stand those whose place is their address, but only if the project runs on Vercel, which nothing says."""
    sources = project.sources
    sanic = [name for name, text in sources.code.items() if name.endswith(".py") and not NO_SANIC.search(text)]
    versioned = any("sanic" in sources.code[name].lower() for name in sanic) and any(VERSIONED.search(sources.read(name).bare) for name in sanic)
    return ({(name, False) for name in sanic if versioned} | {(name, False) for name in sources.code if PLACED.search(name) and '"honox"' in _route_files.told_of(name, sources.settings)}
            | {(name, True) for name in sources.code if _route_files.HOSTED.files.search(name) and not _script_routes.is_hosted(sources, name)})


def _routes(project: Project) -> Iterator[Way]:
    mounts, further = _mounts.Mounts(project), _further(project)
    held = {file for file, places in mounts.hung.items() if any(not ASIDE.search(place.near) for place in places)}
    project.own |= {name[:folder.end()] for name in project.sources.code if (folder := ASIDE.search(name)) and (name in held or _pages.is_within(project, name, folder.start()))}
    yield from _plain(project, mounts)
    yield from _served.served(project, mounts)
    if lost := [f"{file}:{line}" for file, line in dict.fromkeys(mounts.unfound(project.doors)) if not project.aside(file)]:
        project.gaps.append(f"What is hung up at {some(lost)} was not found: its routes are not in this list, or without the address in front of them.")
    if mounts.nest.prefix and (apart := [f"{file}:{line}" for file, line in mounts.nest.apart if not project.aside(file)]):
        project.gaps.append(f"What {some(apart)} takes out of the prefix {mounts.nest.prefix} shows with it in this list.")
    if mounts.nest.prefix and (bare := [f"{file}:{line}" for file, line in mounts.nest.bare if not project.aside(file)]):
        project.gaps.append(f"What only the server at {some(bare)} answers has no prefix {mounts.nest.prefix}, but shows with it in this list.")
    if files := [file for file in mounts.elsewhere(project.doors) if not project.aside(file)]:
        project.gaps.append(f"Routes that a function or a package adds elsewhere are not in this list: read what is handed a router in {some(files)}.")
    shown: set[tuple[str, str, str]] = set()
    for door in project.doors:
        if APP_URLS.match(door.text):
            continue  # It only hangs another file's routes under an address.
        code = project.sources.read(door.file)
        text = f"{door.text}\n{door.front}\n{code.text[door.opening:code.end(door.opening)] if door.opening is not None else ''}"  # Django's tests ask by the name that stands there.
        if "rocedure" in door.method:
            yield Way("procedure", f"procedure {door.path}", door.file, door.line, text, unsure=True)  # The routers that hold it are not followed.
        elif door.method in ("Query", "Mutation", "Subscription"):  # A resolver of NestJS.
            yield Way(door.method.lower(), f"{door.method.lower()} {door.path}", door.file, door.line, text)
        elif not door.method.replace("|", "").isupper():
            yield Way("message" if door.method == "message" else "action", door.name, door.file, door.line, text)
        elif not door.path.startswith(("/", "$", "*")) and re.search(r"\basynq\b", project.sources.code[door.file]):
            yield Way("job", f"job {door.path}", door.file, door.line, text)
        else:
            kind = "webhook" if WEBHOOK.search(door.path) else "route"
            method = {"LOADER": "GET", "LOAD": "GET", "ACTION": "POST", "ACTIONS": "POST"}.get(door.method, door.method)
            behind, held, leads = _behind(project, door)
            unsure = (door.file, door.opening is None) in further or not mounts.whole(door)
            for path in mounts.addresses(door):
                same = door.file, f"{method} {path}", door.text
                if door.text and "${" not in path and same in shown:
                    continue  # `@app.get("")` and `@app.get("/")` above one function.
                shown.add(same)
                yield Way(kind, f"{method} {path}", door.file, door.line, text if held in text else f"{text}\n{held}", behind, leads, unsure)


def _listed(code: _scanned_code.Code, match: re.Match[str]) -> list[str]:
    """The queues of a call that listens to several, `subscribe(["orders", "refunds"])`, or "" for the one that it names."""
    at = match.start("held" if "held" in match.re.groupindex else "name")
    opened = re.compile(r"(?:[\[{]|(?<=KafkaConsumer)\()\s*[\"'`]?$").search(code.bare, max(0, at - 100), at)
    return [f"queue {own}" for span in code.parts(opened.start()) if not re.match(r"\w+\s*=|\*", code.bare[slice(*span)]) and (own := called(code, *span))] if opened else [""]


def _declared(project: Project) -> Iterator[Way]:
    """What the rows of `way_patterns` find."""
    unsure: list[str] = []
    for name in project.names:
        if name in project.sources.tests or _recognize_tests.is_test_path(name):
            continue
        rows = [(row, placed) for row in _patterns.ROWS if (placed := row.files.search(name))]
        raw = project.sources.text(name) if rows else ""
        rows = [(row, placed) for row, placed in rows if row.content.search(raw) and (row.needs.search(raw) or row.needs.search(project.packages))]
        if any(row.near and not row.needs.search(raw) for row, _ in rows):
            unsure.append(name)
            rows = [(row, placed) for row, placed in rows if not row.near or row.needs.search(raw)]
        if not rows:
            continue
        text = project.text(name)
        code = project.sources.read(name) if name in project.sources.code else None
        for row, placed in rows:
            around: list[tuple[int, str]] = []  # The commands whose declaration this one stands in.
            for match in row.content.finditer(text):
                given = {**placed.groupdict(), **{group: own for group, own in match.groupdict().items() if own}}
                own = " ".join((given.get("other") or given.get("name") or "").split()).strip("/ ")
                if held := match.groupdict().get("held"):
                    own = by_constant(code, held, match.start("held")) if code else f"${{{held}}}"
                if not own:
                    continue
                shown = f"{row.kind} {own}"
                if row.kind == "rpc" and (services := SERVICE.findall(text, 0, match.start())):
                    shown = f"rpc {services[-1]}.{own}"
                elif row.kind == "command" and code:
                    while around and around[-1][0] < match.start():
                        around.pop()
                    own = own.removesuffix("/index").replace("/", " ") if "name" in placed.groupdict() else own  # `src/commands/orders/list.ts`
                    own = f"{around[-1][1] if around else ''} {kebab(own) if 'cmd:' in match[0] else own}".strip()
                    shown = f"command {own}"
                    if opened := re.compile(r"[({]").search(code.bare, match.start(), match.end()):
                        around.append((code.end(opened.start()), own))
                for one in _listed(code, match) if row.kind == "queue" and code else [shown]:
                    yield Way(row.kind, one or shown, name, text.count("\n", 0, match.start()) + 1, code.block(match.start()) if code else match[0])
    if unsure := [file for file in unsure if not project.aside(file)]:
        project.gaps.append(f"What may wait for messages in {some(unsure)} is not in this list: those files don't name the library whose call that is.")


def _fields(project: Project) -> Iterator[Way]:
    """What a GraphQL schema lets a caller ask for and change."""
    kinds = {kind.title(): kind for kind in ("query", "mutation", "subscription")}
    schemas = []
    for name in project.names:
        script = re.search(r"\.[jt]s$", name)
        if not script and not re.search(r"\.(?:graphqls?|gql)$", name) or name in project.sources.tests or script and name not in project.sources.code:
            continue
        if not (FIELDS if script else SCHEMA_WORD).search(raw := project.sources.text(name) if script else _scanned_code.written(project.sources.root / name, SCHEMA)):
            continue
        plain = project.sources.read(name).bare if script else "_" * len(raw)  # TypeScript has a `type Query = {` of its own, outside its strings.
        code = _scanned_code.Code(SAID.sub(lambda match: match[0] if plain[match.start()] != "_" else re.sub(r"[^\n]", " ", match[0]), raw).replace("`", " "), ".go")
        schemas.append((name, code, plain))
        kinds |= {root: kind for said in ROOTS.finditer(code.text) if plain[said.start()] == "_" for kind, root in re.findall(r"\b(query|mutation|subscription)\s*:\s*(\w+)", said["roots"])}
    for name, code, plain in schemas:
        for match in TYPE.finditer(code.text):
            if plain[match.start()] != "_" or not (kind := kinds.get(match["name"])):
                continue
            opening = match.start("open")
            for field in re.finditer(r"(?:^|\n|,)\s*(\w+)\s*(?:\(\s*\))?\s*:", code.flat(opening + 1, code.end(opening))):
                yield Way(kind, f"{kind} {field[1]}", name, code.line(opening + 1 + field.start(1)))


def _handed_out(project: Project, file: str, seen: set[str]) -> Iterator[tuple[str, str, int, str]]:
    """What a script exports, through the files it passes on."""
    seen.add(file)
    code = project.sources.read(file)
    for own, at, answer in project.sources.exports(file):
        yield own, file, code.line(at), answer.text
    for star in STAR.finditer(code.bare):
        yield star["name"], file, code.line(star.start()), ""
    for module in project.sources.modules.stars(file):
        if (other := project.sources.modules.file(module, file)) and other not in seen:
            yield from _handed_out(project, other, seen)


def _entry(project: Project, folder: str, path: str) -> str | None:
    """The source behind a file that a package names, which may only be built later."""
    stem = re.sub(r"(?:\.d)?\.[cm]?[jt]sx?$", "", path)
    tail = re.sub(r"^(?:\./)?(?:dist|build|lib|out|es|esm|cjs)/(?:(?:esm|cjs|es|umd|src)/)*", "", stem)
    for base in (stem, f"{stem}/index", f"src/{tail}", f"{tail}", f"src/{tail}/index", "src/index", "index"):
        for suffix in (".ts", ".tsx", ".mts", ".js", ".jsx", ".mjs", ".cjs"):
            if (name := posixpath.normpath(f"{folder}/{base}{suffix}")) in project.sources.code:
                return name
    return None


def _exports(project: Project) -> Iterator[Way]:
    """What a library hands to the programs that use it."""
    code = project.sources.code
    for name in project.manifests:
        folder = PurePosixPath(name).parent
        held = project.table(name) if name.endswith("package.json") else {}
        given = held.get("main") or held.get("module") or held.get("types")
        exports = held.get("exports")
        while isinstance(exports, dict) and exports:
            exports = exports.get(".") or exports.get("import") or exports.get("default") or next(iter(exports.values()))
        if (given or exports) and not held.get("private") and (file := _entry(project, str(folder), str(exports or given))):
            for own, where, line, text in _handed_out(project, file, set()):
                yield Way("export", f"export {own}", where, line, text)
    for name, text in code.items():
        if re.fullmatch(r"(?:src/)?\w+/__init__\.py", name) and any(manifest.endswith(("pyproject.toml", "setup.py", "setup.cfg")) for manifest in project.manifests):
            listed = re.search(r"^__all__\s*(?::[^=\n]+)?=\s*[\[(]([^\])]*)", text, re.MULTILINE)
            found = re.findall(r"[\"'](\w+)[\"']", listed[1]) if listed else [
                one.split(" as ")[-1].strip() for match in re.finditer(r"^from\s+\.[\w.]*\s+import\s+(\([^)]*\)|[^\n(]+)", text, re.MULTILINE) for one in re.sub(r"#[^\n]*|[()]", "", match[1]).split(",")]
            for own in found:
                if re.fullmatch(r"[A-Za-z]\w*", own):
                    place = project.sources.definition(own, name)
                    at = re.search(rf"\b{own}\b", text)
                    yield Way("export", f"export {own}", place.file or name, project.sources.line(name, at.start()) if at and not place.file else _line_of(project, place.file, own), place.text)
    starts = {suffix: any(re.search(r"^(?:package main\b|(?:pub\s+)?(?:async\s+)?fn main\()", text, re.MULTILINE) for name, text in code.items() if name.endswith(suffix) and not project.aside(name)) for suffix in PUBLIC}
    for name, text in code.items():
        suffix = PurePosixPath(name).suffix
        if suffix not in PUBLIC or starts[suffix] or suffix == ".rs" and not name.endswith("src/lib.rs") or "internal/" in name:
            continue
        for match in PUBLIC[suffix].finditer(project.text(name)):
            yield Way("export", f"export {match['name']}", name, project.sources.line(name, match.start()), project.sources.read(name).block(match.start()))


def _line_of(project: Project, file: str, own: str) -> int:
    found = re.search(rf"\b(?:def|class)\s+{own}\b", project.sources.code.get(file, ""))
    return project.sources.line(file, found.start()) if found else 1


def _once(ways: list[Way]) -> list[Way]:
    """Each way in once, under a name that no other has: where one file uses the same twice, a number tells them apart, and where several do, each says its file."""
    pages = {way.file for way in ways if way.kind == "page"}
    shown = {way.name.removeprefix("page ") for way in ways if way.kind == "page"}
    kept: dict[tuple[str, str, int], Way] = {}
    files: dict[str, set[str]] = defaultdict(set)
    for way in _tables.without_doubles(ways):
        if way.name.startswith("GET ") and way.kind == "route" and (way.file in pages or re.search(r"\+page\.server\.[jt]s$", way.file) and way.name[4:] in shown):
            continue  # The code that fills a page is a part of it.
        kept.setdefault((way.name, way.file, 0 if way.kind in SINGLE else way.line), way)
        files[way.name].add(way.file)
    times: Counter[tuple[str, str]] = Counter()
    named = []
    for way in sorted(kept.values(), key=lambda way: way.line):
        times[way.name, way.file] += 1
        number = times[way.name, way.file]
        named.append(way._replace(name=way.name + (f" ({number})" if number > 1 else "") + (f" in {way.file}" if len(files[way.name]) > 1 else "")))
    return named


FINDERS = (_pages.pages, _routes, _fields, _declared, _groups.argued, _groups.scripted, _groups.compiled, _groups.raked, _commands.decorated, _commands.subcommands, _exports, _tables.tables)


def find(root: Path) -> tuple[Project, list[Way], list[str]]:
    """The project, every way in by kind and place, and what this could not read."""
    project = Project(root)
    found = [project.named(way) for finder in FINDERS for way in finder(project)]
    named = {(way.name, way.file) for way in found}
    found += [way for way in _commands.programs(project, [way.file for way in found if way.kind == "command"]) if (way.name, way.file) not in named]
    aside = [way for way in found if project.aside(way.file)]
    ways = _once([way for way in found if not project.aside(way.file)] or found)
    ways.sort(key=lambda way: (KINDS.index(way.kind), way.file, way.line))
    kinds = {way.kind for way in ways}
    gaps = [gap for gap in _unread_routes.unread(project.sources, project.doors, project.aside)
            if not (gap.startswith("No route was found") and "listens" not in gap and (not ways or "route" in kinds)) and not any(gap.startswith(what) and kinds.intersection(covers) for what, covers in COVERED.items())]
    unsure = [f"{way.file}:{way.line}" for way in ways if way.unsure]
    ways, ahead = _fronts.fronts(project, ways)
    gaps += ahead
    for what, files, content, how in _patterns.GAPS:
        if held := [name for name, text in project.sources.code.items() if files.search(name) and not project.aside(name) and content.search(text)]:
            gaps.append(f"{what} are not in this list: {how} in {some(held)}.")
    if unsure:
        gaps.append(f"{len(unsure)} of {_wording.plural(sum(way.kind in ('route', 'webhook', 'procedure') for way in ways), 'route')} may lack the beginning of the address, as what hangs up the router was not followed "
                    f"to where the program starts: {some(unsure)}.")
    if left := _tables.only_in_steps(project, ways):
        gaps.append(f"Tables that Alembic's steps make, and for which no model stands in the code, are not in this list: {some(left)}.")
    gaps += project.gaps
    if aside and len(aside) < len(found):
        folders = sorted({project.aside(way.file)[0].strip("/") for way in aside})
        gaps.append(f"{_wording.plural(len(aside), 'way')} in under {', '.join(folders)} left out: they show the product, they are not it.")
    if not ways and any(PurePosixPath(name).suffix.lower() in _integrity.CODE_SUFFIXES for name in project.sources.code):
        gaps.append("No way in was found: start from what the README tells people to run or call.")
    return project, ways, gaps
