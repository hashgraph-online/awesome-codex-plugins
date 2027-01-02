"""Find the file of a project that an import names, the way Node, TypeScript and Python look for it.

An import that leads out of the project, or by a way that nothing here says, keeps the name it is written with and has no file: another file of the
project whose path only ends alike is not the one it means."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
import functools
import json
from pathlib import PurePosixPath
import posixpath
import re
import sys
from typing import Any, NamedTuple

from ..changes import integrity as _integrity
from ..testing import line_mutants as _line_mutants
from .meanings import declares
from .scanned_code import Code

SCRIPTS = _integrity.JS_SUFFIXES
FRAMES = frozenset({".vue", ".svelte", ".astro"})
MODULE = re.compile(r"(?:/(?:index|mod|__init__))?\.[^./]+$")  # What an import leaves out of a file's path.
WRITTEN = re.compile(r"(?:(?<![^/])index)?(?:\.(?:d\.)?(?:[cm]?[jt]sx?|vue|svelte|astro))?$")  # And what it may say of it.
ALIAS = re.compile(r"^(?:@/|~~?/|#/|\$(?=lib/)|/)")  # Next.js, Nuxt and SvelteKit call the app's own folder so without saying it.
SETTINGS = re.compile(r"(?:^|/)(?:[tj]sconfig[\w.-]*|package)\.json$")
NEEDS = re.compile(r"(?:^|/)(?:requirements[\w.-]*\.txt|pyproject\.toml|Pipfile|setup\.(?:py|cfg))$")
IMPORTS = re.compile(r"\b(?:import|export|const|let|var)\b(?P<names>[^;\"'`=()]{1,2000}?)(?:\bfrom\s*|=\s*(?:await\s+)?(?:require|import)\(\s*)[\"'](?P<script>[^\"'\n]+)[\"'](?:\s*\)\s*\.\s*(?P<part>[\w$]+)(?![\w$]|\s*\())?"
                     r"|^[ \t]*from\s+(?P<module>[\w.]+)\s+import\s+(?P<taken>\([^)]*|[^\n(]+)|^[ \t]*import\s+(?P<whole>[\w.]+(?:[ \t]+as[ \t]+\w+)?(?:[ \t]*,[ \t]*[\w.]+(?:[ \t]+as[ \t]+\w+)?)*)[ \t]*(?:[;#\n]|\Z)", re.MULTILINE)
IMPORTED = re.compile(r"\b(?!(?:type|as)\b)(?P<name>[A-Za-z_$][\w$]*)(?:\s*(?::|\bas\b)\s*(?P<alias>[\w$]+))?")
LATER = re.compile(r",\s*(?P<names>[\w$]+|\{[^{}=;]{1,1000}\})\s*=\s*(?:await\s+)?(?:require|import)\(\s*[\"'](?P<script>[^\"'\n]+)[\"']\s*\)(?:\s*\.\s*(?P<part>[\w$]+)(?![\w$]|\s*\())?")  # In a list, `const express = require("express"), orders = require("./orders")`.
STARS = re.compile(r"\bexport\s*\*\s*from\s*[\"'](?P<script>[^\"'\n]+)[\"']|^[ \t]*from\s+(?P<module>[\w.]+)\s+import\s+\*", re.MULTILINE)
PACKAGED = re.compile(r"(?:@[^/]+/)?[^/]+")
CONFIGS = ("tsconfig.json", "jsconfig.json", "tsconfig.base.json")
BUILT = re.compile(r"^(?:dist|build|lib|out|es|esm|cjs)/(?:(?:esm|cjs|es|umd|src)/)*")
LAST = re.compile(r"[\s\S]*\b(?P<word>import|export)\b")
NAMES = re.compile(r"\b(?:from|import|(?:require|import)\s*\((?:\s*/\*.*?\*/)*)\s*[\"'`](?P<path>[^\"'`\n$]+)[\"'`]")  # The modules that a script names,
NAMES_PY = re.compile(r"^[ \t]*(?:from[ \t]+(?P<module>[\w.]+)[ \t]+import[ \t]+(?P<taken>\([^)]*\)|[^\n#;]+)|import[ \t]+(?P<whole>[\w., \t]+))", re.MULTILINE)  # and a file of Python.
REQUIRED = re.compile(r"(?<![\w$.])(?P<how>require|import)\(\s*[\"'`](?P<path>[^\"'`$\n]+)[\"'`]\s*\)")
# What loads a file by a name that it puts together: `require("./routes/" + name)`, `import(`./${name}`)`, `require(path.join(__dirname, "routes", name))`, `require(file)`.
LOADS = re.compile(r"(?<![\w$.])(?:require|import)\s*\(\s*(?:/\*[\s\S]*?\*/\s*)*(?:(?P<quote>[\"'`])(?P<path>\.{1,2}/[^\"'`$\n]*)(?=(?P=quote)\s*\+|\$\{)"
                   r"|path\s*\.\s*(?:join|resolve)\(\s*__dirname(?P<beside>(?:\s*,\s*[\"'][^\"'\n]*[\"'])*)|`\$\{__dirname\}/(?P<under>[^`$\n]*)|__dirname\s*\+\s*[\"']/(?P<behind>[^\"'\n]*)|(?![\"'][^\"'\n]*[\"']\s*[,)]|`[^`$]*`\s*[,)]))")
LOADS_PY = re.compile(r"(?<!\w)(?:import_module|__import__)\(\s*[fF]?(?P<quote>[\"'])(?P<path>[\w.]+)(?:(?P<more>\{|(?P=quote)\s*\+)|(?P=quote))")
HANGS = re.compile(r"\.\s*(?:use|route|register|mount)\s*\(")
MEMBER = re.compile(r"\.\s*([A-Za-z_$][\w$]*)\s*=(?![=>])")
Given = tuple[str, str]  # The module that a name comes from and what it is called there.


class Place(NamedTuple):
    """From where files load others by a name that they put together: the module that they name, `itself`, or the folder with which that name begins, for it can be
    any `below`. A file that hangs up routers can take the name from elsewhere: that may be any file around which no import names, `unnamed`."""
    path: str
    how: str
    python: bool


class Statement(NamedTuple):
    """One import, or an export of what another module has: from where to where it goes and what gives each name in it."""
    start: int
    end: int
    exported: bool
    names: dict[str, Given]


def _held(text: str) -> dict[str, Any]:
    """What a file of settings holds, which may have comments and commas too many."""
    try:
        held = json.loads(text)
    except ValueError:
        try:
            held = json.loads(re.sub(r",(\s*[}\]])", r"\1", _line_mutants.code(text, ".ts", strings=True)))
        except ValueError:
            return {}
    return held if isinstance(held, dict) else {}


def _first(value: object) -> str:
    """The path that `exports` or `imports` of a package.json gives, whatever it depends on."""
    while isinstance(value, dict) and value:
        value = value.get("import") or value.get("default") or next(iter(value.values()))
    return value if isinstance(value, str) else ""


def _above(name: str) -> Iterator[str]:
    """The folders around a file, the nearest first and the project's top, "", last."""
    yield from ("" if folder == PurePosixPath(".") else folder.as_posix() for folder in PurePosixPath(name).parents)


def _matched(path: str, given: Mapping[str, Any]) -> Iterator[tuple[Any, str]]:
    """What `{"@app/*": …}` gives a path, the closest pattern first, each with what its star stands for."""
    for pattern in sorted(given, key=lambda pattern: -len(pattern.partition("*")[0])):
        front, star, back = pattern.partition("*")
        if path == pattern if not star else path.startswith(front) and path.endswith(back) and len(path) >= len(front) + len(back):
            yield given[pattern], path[len(front):len(path) - len(back)] if star else ""


class ModuleFiles:
    """The modules of a project: `code` holds its files, `names` all that it has, `text` reads one and `read` gives its code."""

    def __init__(self, code: Mapping[str, str], names: list[str], text: Callable[[str], str], read: Callable[[str], Code]) -> None:
        self.code, self.text, self.read = code, text, read
        self.names = {name for name in names if SETTINGS.search(name)}
        self.needs = [name for name in names if NEEDS.search(name)]
        self.files: dict[str, list[str]] = defaultdict(list)
        self.folders: set[str] = {""}
        for name in code:
            self.files[MODULE.sub("", name)].append(name)
            if name.endswith(".py"):
                self.folders.update(_above(name))

    def file(self, module: str, near: str) -> str | None:
        """The file of a module, which `near` imports. Where a script has it as well as a component, that is the script."""
        return next((name for name in self._files(module, near.endswith(".py")) if name != near), None)

    @functools.cache
    def _files(self, module: str, python: bool) -> list[str]:
        kind = {".py"} if python else SCRIPTS | FRAMES
        found = [name for name in self.files.get(module[1:], ()) if PurePosixPath(name).suffix in kind] if module.startswith("/") else []
        return sorted(found, key=lambda name: (PurePosixPath(name).suffix in FRAMES, not name.endswith("/__init__.py"), len(name), name))  # Python takes the folder `views` before `views.py`.

    @functools.cached_property
    def given(self) -> dict[str, list[tuple[str, int]]]:
        """Where a script or a file of Python gives a member of something a value, `orders.list = open`, by the member's name."""
        found = defaultdict(list)
        for name, text in self.code.items():
            if PurePosixPath(name).suffix in SCRIPTS or name.endswith(".py"):
                for match in MEMBER.finditer(text):
                    found[match[1]].append((name, match.start()))
        return found

    @functools.cache
    def statements(self, near: str) -> list[Statement]:
        """The imports of a file and what it hands on of other modules."""
        found, code = [], self.read(near)
        text = code.text
        for match in IMPORTS.finditer(text):
            start, exported, listed, names = match.start(), False, "", {}
            if code.bare[max(start, match.start(1) - 1, match.start("module"), match.start("whole"))] == "_":  # It stands in a string.
                continue
            if match["script"]:
                last = LAST.match(text, start, match.end("names"))  # What declares a type can stand in front, with no sign between them.
                start, begins = (last.start("word"), last.end()) if last else (start, match.start("names"))
                exported, module = text.startswith("export", start), self.script(match["script"], near)
                head, _, listed = text[begins:match.end("names")].partition("{")
                names |= {one["name"]: (module, "" if head[:one.start()].rstrip().endswith("as") else match["part"] or "default") for one in IMPORTED.finditer(re.sub(r":.*", "", head))}
            elif match["module"]:
                module, listed = self.python(match["module"], near), match["taken"]
            else:
                for path, _, alias in (re.sub(r"\s+as\s+", " as ", one.strip()).partition(" as ") for one in match["whole"].split(",")):
                    names |= {one: (self.python(module, near), "") for one, module in ([(alias, path)] if alias else [(path.partition(".")[0],) * 2, (path, path)])}
            names |= {one["alias"] or one["name"]: (module, one["name"]) for one in IMPORTED.finditer(listed)}
            found.append(Statement(start, match.end(), exported, names))
        for match in LATER.finditer(text) if code.script else ():
            if code.bare[match.start()] == "," and declares(code, match.start("names")):
                module = self.script(match["script"], near)
                names = {one["alias"] or one["name"]: (module, one["name"]) for one in IMPORTED.finditer(match["names"])} if match["names"].startswith("{") else {match["names"]: (module, match["part"] or "default")}
                found.append(Statement(match.start(), match.end(), False, names))
        return found

    @functools.cache
    def taken(self, near: str) -> dict[str, list[tuple[Statement, str]]]:
        """What a file imports from each other one or hands on of it: the statement, and the name it has there."""
        found = defaultdict(list)
        for one in self.statements(near):
            for name, (module, own) in one.names.items():
                for file in {self.file(module, near), self.file(f"{module}/{own}", near) if own and near.endswith(".py") else None} - {None}:
                    found[file].append((one, name))
        return found

    @functools.cache
    def required(self, near: str) -> dict[str, list[re.Match[str]]]:
        """Each `require("./orders")` and `import("./orders")` of a script that is part of something else than an import, by the file it leads to."""
        found, starts = defaultdict(list), {at for one in self.statements(near) for at in range(one.start, one.end)}
        for match in REQUIRED.finditer(self.read(near).text):
            if match.start() not in starts and (file := self.file(self.script(match["path"], near), near)):
                found[file].append(match)
        return found

    @functools.cache
    def imports(self, near: str) -> dict[str, Given]:
        """The names that a file imports or hands on, each with its module and what it is called there: "default" is what a script hands out as a whole,
        and "" the module itself. A module of the project's own begins with a slash."""
        return {name: given for one in self.statements(near) for name, given in one.names.items()}

    def imported(self, near: str, name: str, at: int) -> Given | None:
        """What the import at a place of a file gives a name."""
        return next((one.names.get(name) for one in self.statements(near) if one.start <= at < one.end), None)

    @functools.cache
    def exported(self, near: str) -> dict[str, Given]:
        """What a script hands on of other modules, by its name there."""
        return {name: given for one in self.statements(near) if one.exported for name, given in one.names.items()}

    @functools.cached_property
    def importers(self) -> dict[str, list[str]]:
        """The files that name each module of the project in an import, in whatever way."""
        found: dict[str, dict[str, None]] = defaultdict(dict)
        known: dict[tuple[str, str], str] = {}
        for near, text in self.code.items():
            suffix, folder = PurePosixPath(near).suffix.lower(), PurePosixPath(near).parent.as_posix()
            for match in NAMES_PY.finditer(text) if suffix == ".py" else NAMES.finditer(text) if suffix in SCRIPTS | FRAMES else ():
                if suffix != ".py":
                    paths = [match["path"]]
                elif match["module"]:
                    front = match["module"] if match["module"].endswith(".") else f"{match['module']}."
                    paths = [match["module"], *(f"{front}{one}" for one in re.findall(r"(?<!\bas )\b[A-Za-z_]\w*", match["taken"]) if one != "as")]
                else:
                    paths = [one.split(" as ")[0].strip() for one in match["whole"].split(",")]
                for path in filter(None, paths):
                    if (folder, path) not in known:
                        known[folder, path] = self.python(path, near) if suffix == ".py" else self.script(path, near)
                    if known[folder, path].startswith("/"):
                        found[known[folder, path]][near] = None
        return {module: list(names) for module, names in found.items()}

    def takers(self, file: str) -> list[str]:
        """The files that name this one in an import."""
        return self.importers.get("/" + MODULE.sub("", file), [])

    def loaded(self, file: str) -> bool:
        """Whether the project may load a file with no import that names it."""
        return any(near != file for place in self._places(file) for near in self._loads[place])

    def _places(self, file: str) -> Iterator[Place]:
        """The places from which files of its kind load others, where a file is one of these."""
        module, python = "/" + MODULE.sub("", file), file.endswith(".py")
        hows = ("below", "unnamed") if "export" in self.code.get(file, "") and module not in self.importers else ("below",)
        folders = (module[:one.start()] for one in re.finditer("/", module))
        yield from (place for place in (Place(module, "itself", python), *(Place(folder, how, python) for folder in folders for how in hows)) if place in self._loads)

    @functools.cache
    def program(self, file: str) -> frozenset[str]:
        """The files that can be of one program with a file: all that is brought in, at whatever remove, by one that so brings in this."""
        found: set[str | Place] = {file}
        for ways in self._ways:
            todo = list(found)
            while todo:
                more = ways[todo.pop()] - found
                found |= more
                todo += more
        return frozenset(one for one in found if isinstance(one, str))

    @functools.cached_property
    def _ways(self) -> tuple[dict[str | Place, set[str | Place]], dict[str | Place, set[str | Place]]]:
        """The files that import each one or load from a place where it is, and those that each one so brings in. A place stands between the two, as each file that
        loads from it can load each file there."""
        above, below = defaultdict(set), defaultdict(set)
        named = ((file, near) for module, nears in self.importers.items() for file in self.files.get(module[1:], ()) for near in nears)
        placed = ((file, place) for file in (self.code if self._loads else ()) for place in self._places(file))
        for brought, by in (*named, *placed, *((place, near) for place, nears in self._loads.items() for near in nears)):
            above[brought].add(by)
            below[by].add(brought)
        return above, below

    @functools.cached_property
    def _loads(self) -> dict[Place, list[str]]:
        """The files that load others by a name that they put together, by the place from which they do."""
        found: dict[Place, list[str]] = defaultdict(list)
        for near, text in self.code.items():
            for match in LOADS_PY.finditer(text) if near.endswith(".py") else ():
                module = self.python((match["path"].rpartition(".")[0] or ".") if match["more"] else match["path"], near)
                if module.startswith("/"):
                    found[Place(module.rstrip("/"), "below" if match["more"] else "itself", True)].append(near)
            for match in LOADS.finditer(text) if near.endswith(tuple(SCRIPTS)) else ():
                named = next((one for one in (match["path"], match["under"], match["behind"]) if one is not None), None)
                begins = "/".join(re.findall(r"[\"']([^\"']*)[\"']", match["beside"])) if match["beside"] is not None else None if named is None else named.rpartition("/")[0]
                if begins is not None or HANGS.search(text):
                    folder = posixpath.normpath(posixpath.join(posixpath.dirname(near), ".." if begins is None else begins.lstrip("/")))
                    found[Place(f"/{folder.lstrip('.')}".rstrip("/"), "unnamed" if begins is None else "below", False)].append(near)
        return dict(found)

    def stars(self, near: str, behind: int = 0) -> list[str]:
        """The modules of which a file hands on everything, where it says so behind a place."""
        return [module for at, module in self._starred(near) if at >= behind]

    @functools.cache
    def _starred(self, near: str) -> list[tuple[int, str]]:
        return [(match.start(), self.script(match["script"], near) if match["script"] else self.python(match["module"], near)) for match in STARS.finditer(self.read(near).text)]

    def python(self, dotted: str, near: str) -> str:
        """The module that Python finds under `shop.orders`, or under `..orders`."""
        return self._python(dotted, posixpath.join(posixpath.dirname(near), "x"))

    @functools.cache
    def _python(self, dotted: str, near: str) -> str:
        path = dotted.lstrip(".").replace(".", "/")
        if up := len(dotted) - len(dotted.lstrip(".")):
            return posixpath.normpath("/".join([f"/{PurePosixPath(near).parent.as_posix()}", *[".."] * (up - 1), path]))
        outer = [folder for folder in _above(near) if f"{folder}/__init__.py".lstrip("/") not in self.code]  # A package does not look beside its own files.
        for folder in [*outer, *(folder for folder in _above(near) if folder not in outer and not self._foreign(path.partition("/")[0]))]:
            for place in (f"{folder}/{path}", f"{folder}/src/{path}"):
                if place.lstrip("/") in self.files or place.lstrip("/") in self.folders:
                    return f"/{place.lstrip('/')}"
        places = {name for name in self._ends.get(path.rpartition("/")[2], ()) if name.endswith(f"/{path}")} if "/" in path else set()
        return f"/{places.pop()}" if len(places) == 1 else path

    @functools.cached_property
    def _ends(self) -> dict[str, list[str]]:
        """The files and folders by the last word of their paths."""
        found = defaultdict(list)
        for name in (*self.files, *self.folders):
            found[name.rpartition("/")[2]].append(name)
        return found

    @functools.cache
    def _foreign(self, top: str) -> bool:
        """Whether a module's name is one of Python's own or of a package that the project says it needs."""
        return top in sys.stdlib_module_names or bool(re.search(rf"(?<![\w-]){re.escape(top)}(?![\w-])", self._needed))

    @functools.cached_property
    def _needed(self) -> str:
        return "\n".join(map(self.text, self.needs))

    def script(self, path: str, near: str) -> str:
        """The module that a script finds under `./orders`, `@/lib/orders` or `@shop/orders`."""
        return self._script(path, posixpath.join(posixpath.dirname(near), "x"))  # Every file of a folder finds the same.

    @functools.cache
    def _script(self, path: str, near: str) -> str:
        folder = PurePosixPath(near).parent.as_posix()
        if path.startswith("."):
            return self._module(f"{folder}/{path}")
        plain = ALIAS.sub("", path)
        within = ("", "src/", "app/") if plain != path else ("", "src/") if re.match(r"[\w-]+/", path) and not self._listed(near, path.partition("/")[0]) else ()
        for place in (*self._mapped(path, near), *self._packed(path), *(f"{above}/{folder}{plain}" for above in _above(near) for folder in within)):
            if (module := self._module(place))[1:] in self.files:
                return module
        return path

    @staticmethod
    def _module(path: str) -> str:
        return posixpath.normpath(f"/{WRITTEN.sub('', path, count=1)}").replace("//", "/")

    def _mapped(self, path: str, near: str) -> Iterator[str]:
        """Where the settings of TypeScript or of the package lead a path."""
        for folder in _above(near):
            for name in (f"{folder}/{config}".lstrip("/") for config in CONFIGS):
                if name in self.names:
                    base, paths = self._settings(name)
                    yield from (f"{under}/{place.replace('*', star, 1)}" for (under, places), star in _matched(path, paths) for place in places)
                    yield from [f"{base}/{path}"] if base is not None else ()
            if path.startswith("#") and (name := f"{folder}/package.json".lstrip("/")) in self.names:
                given = self._package(name).get("imports")
                yield from (f"{folder}/{_first(place).replace('*', star)}" for place, star in _matched(path, given if isinstance(given, dict) else {}))

    @functools.cache
    def _settings(self, name: str, steps: int = 5) -> tuple[str | None, dict[str, tuple[str, list[str]]]]:
        """The folder from which a tsconfig.json lets paths begin, and its patterns, each with the folder they count from. What it extends says the rest."""
        held, folder = _held(self.text(name)), PurePosixPath(name).parent.as_posix()
        base, paths = None, {}
        above = held.get("extends")
        for other in above if isinstance(above, list) else [above]:
            if isinstance(other, str) and other.startswith(".") and steps:
                place = posixpath.normpath(f"{folder}/{other}")
                if found := next((one for one in (place, f"{place}.json") if one in self.names), None):
                    base, paths = self._settings(found, steps - 1)
        options = held.get("compilerOptions")
        options = options if isinstance(options, dict) else {}
        if isinstance(options.get("baseUrl"), str):
            base = posixpath.normpath(f"{folder}/{options['baseUrl']}")
        if isinstance(options.get("paths"), dict):
            paths = {pattern: (base if base is not None else folder, [place for place in places if isinstance(place, str)]) for pattern, places in options["paths"].items() if isinstance(places, list)}
        return base, paths

    @functools.cache
    def _package(self, name: str) -> dict[str, Any]:
        return _held(self.text(name))

    def _listed(self, near: str, package: str) -> bool:
        """Whether a script's project takes this package from outside, so that a folder of the name is not what an import means."""
        held = [self._package(name) for folder in _above(near) if (name := f"{folder}/package.json".lstrip("/")) in self.names]
        return any(package in given for one in held for kind in ("dependencies", "devDependencies", "peerDependencies") if isinstance(given := one.get(kind), dict))

    @functools.cached_property
    def _packages(self) -> dict[str, str]:
        """The folder of each package of scripts in this project, by its name."""
        return {own: PurePosixPath(name).parent.as_posix() for name in sorted(self.names) if name.endswith("package.json") and isinstance(own := self._package(name).get("name"), str)}

    def _packed(self, path: str) -> Iterator[str]:
        """Where a package of this project keeps what `@shop/api/orders` names."""
        own = PACKAGED.match(path)
        if not own or (folder := self._packages.get(own[0])) is None:
            return
        held, within = self._package(f"{folder}/package.json".removeprefix("./")), path[own.end() + 1:]
        exports = held.get("exports")
        given = exports if isinstance(exports, dict) and any(key.startswith(".") for key in exports) else {".": exports}
        said = [_first(place).replace("*", star) for place, star in _matched(f"./{within}" if within else ".", given)]
        for one in [*said, within] if within else [*said, *(value for key in ("source", "types", "module", "main") if isinstance(value := held.get(key), str)), "", "lib"]:
            yield from self.built(folder, one)

    @staticmethod
    def built(folder: str, path: str) -> Iterator[str]:
        """Where the source may stand of a file that a package names and only builds later: `dist/index.js` is `src/index.ts`."""
        path = path.removeprefix("./")
        source = BUILT.sub("", path)
        yield from (f"{folder}/{one}" for one in dict.fromkeys((path, f"src/{path}", f"src/{source}", source)))
