"""Where an import of JavaScript or TypeScript leads, by the settings that its project keeps for the compiler and for packages."""
from __future__ import annotations

import json
import posixpath
import re
from collections import defaultdict
from collections.abc import Iterator
from typing import Any

from .module_names import ASIDE, COMMENT

TS_SUFFIXES = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
# What an import may mean that has an ending: the file itself or, where it names the script as compiled, the source of it.
WRITTEN = {**{end: (end,) for end in TS_SUFFIXES}, ".js": (".js", ".jsx", ".ts", ".tsx", ".d.ts"), ".jsx": (".jsx", ".tsx", ".d.ts"),
           ".mjs": (".mjs", ".mts", ".d.mts"), ".cjs": (".cjs", ".cts", ".d.cts")}
DECLARES = re.compile(r"\.d\.[cm]?ts$")
SETTINGS = re.compile(r"(?:^|/)(?:package|[jt]sconfig(?:[.-][\w.-]+)?)\.json$")
# Node's own modules, and what AMD hands in. A project may well have a folder that is called like one, so below them only these are Node's too.
NODE = frozenset("assert assert/strict async_hooks buffer child_process cluster console constants crypto dgram diagnostics_channel dns dns/promises domain "
                 "events exports fs fs/promises http http2 https inspector inspector/promises module net os path path/posix path/win32 perf_hooks process punycode "
                 "querystring readline readline/promises repl require stream stream/consumers stream/promises stream/web string_decoder sys timers timers/promises "
                 "tls trace_events tty url util util/types v8 vm wasi worker_threads zlib".split())
# What an import may name that is no script.
_OTHER = re.compile(r"\.(?:css|less|s[ac]ss|styl|avif|gif|ico|jpe?g|png|svg|webp|mp[34]|webm|otf|ttf|woff2?|wasm|node|json5?|ya?ml|txt|mdx?|gql|graphql|glsl"
                    r"|astro|html?|svelte|vue)$")
# A bundler takes Button.ios.tsx for one system where an import says Button.
_SYSTEM = re.compile(r"\.(?:android|ios|macos|native|web|windows)(?=\.[cm]?[jt]sx?$)")
# What a compiler's settings have beside JSON: comments, and a comma after the last item. A text that never ends takes the rest of its line.
_BESIDE_JSON = re.compile(rf'"(?:[^"\\\n]|\\.)*"?|{COMMENT}|,(?=(?>\s+|{ASIDE})*+[}}\]])')


def _package(module: str) -> str:
    return "/".join(module.split("/")[:2]) if module.startswith("@") else module.split("/")[0]


def _targets(entry: Any) -> Iterator[str]:
    if isinstance(entry, str):
        yield entry
    elif isinstance(entry, (dict, list)):
        for value in entry.values() if isinstance(entry, dict) else entry:
            yield from _targets(value)


def _within(folder: str, entry: Any) -> list[str]:
    return [posixpath.normpath(posixpath.join(folder, target)) for target in _targets(entry)]


def _mapped(table: dict[str, Any], module: str) -> Iterator[str]:
    """What the patterns of a table, such as `"@/*": ["./src/*"]`, make of an import."""
    for pattern, targets in table.items():
        prefix, star, suffix = pattern.partition("*")
        if module == pattern or star and module.startswith(prefix) and module.endswith(suffix):
            match = module[len(prefix):len(module) - len(suffix)]
            for target in _targets(targets):
                yield target.replace("*", match)


class Scripts:
    """The JavaScript and TypeScript files of a project with their settings."""

    def __init__(self, files: dict[str, str], unread: list[str]):
        self.files = files
        self.known: dict[tuple[str, str], dict[str, bool]] = {}
        self.packages: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        self.installed: set[str] = set()
        self.inner: dict[str, dict[str, Any]] = {}  # What the imports that begin with # mean, by the folder of the package.
        self.mains: dict[str, list[str]] = {}  # What an import of the folder itself means.
        self.entries: list[str] = []  # What each package.json names for those who use the package.
        self.systems: dict[str, list[str]] = defaultdict(list)  # The files for one system, or for a page, by the one they stand for.
        self.configs: dict[str, tuple[str | None, dict[str, Any] | None, list[str]]] = {}
        self.aliases: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        self.above: dict[str, tuple[list[tuple[str, dict[str, Any]]], str]] = {}
        for path, text in files.items():
            if (plain := _SYSTEM.sub("", path)) != path:
                self.systems[plain].append(path)
            if path.endswith(".json") and SETTINGS.search(path) and len(text) <= 1_000_000:
                try:
                    self._read(path, text)
                except (AttributeError, TypeError, ValueError, RecursionError):
                    unread.append(path)
        for path in self.configs:
            base, table = self._options(path)
            rows = [(base or table[0], table[1])] if table else []
            rows += [(base, {"*": "*"})] if base else []
            known = self.aliases[posixpath.dirname(path)]
            known.extend(row for row in rows if row not in known)

    def _read(self, path: str, text: str) -> None:
        folder, name = posixpath.split(path)
        if name == "package.json":
            data = json.loads(text)
            if isinstance(data.get("name"), str):
                self.packages[data["name"]].append((folder, data))
            for table in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                self.installed.update(package.removeprefix("@types/") for package in data.get(table, ()))
            self.inner[folder] = dict(data.get("imports", {}))
            mains = self.mains[folder] = [target for field in ("types", "module", "main") for target in _targets(data.get(field))]
            swaps = data.get("browser")  # What a page gets for the main file, or for which file.
            for name, target in (swaps if isinstance(swaps, dict) else dict.fromkeys(mains or ["index.js"], swaps)).items():
                self.systems[posixpath.normpath(posixpath.join(folder, name))] += _within(folder, target)
            self.entries += _within(folder, [mains, swaps, data.get("bin"), data.get("exports")])
            return
        data = json.loads(_BESIDE_JSON.sub(lambda found: found[0] if found[0][0] == '"' else " ", text))
        options = data.get("compilerOptions", {})
        base = posixpath.normpath(posixpath.join(folder, options["baseUrl"])) if "baseUrl" in options else None
        self.configs[path] = base, dict(options["paths"]) if "paths" in options else None, list(_targets(data.get("extends", [])))

    def _options(self, path: str, below: tuple[str, ...] = ()) -> tuple[str | None, tuple[str, dict[str, Any]] | None]:
        """The folder that imports start from by a compiler's settings, and its aliases with the folder of the file that holds them. What
        the settings extend counts where they say nothing themselves."""
        folder, (base, paths, extends) = posixpath.dirname(path), self.configs[path]
        table = None if paths is None else (folder, paths)
        for name in reversed(extends):  # The last one counts first.
            if (above := self._extended(folder, name)) and above not in (*below, path):
                found = self._options(above, (*below, path))
                base, table = base or found[0], table or found[1]
        return base, table

    def _extended(self, folder: str, name: str) -> str | None:
        package = _package(name)
        places = ([posixpath.join(folder, name)] if name.startswith(".") else
                  [posixpath.join(root, name[len(package):].strip("/")) for root, _ in self.packages.get(package, ())])
        return next((path for place in map(posixpath.normpath, places) for path in (place, place + ".json", place + "/tsconfig.json") if path in self.configs), None)

    def _near(self, folder: str) -> tuple[list[tuple[str, dict[str, Any]]], str]:
        """The aliases that hold in a folder, from the nearest one with settings, and the folder of the package it belongs to."""
        if folder not in self.above:
            aliases, package = self._near(posixpath.dirname(folder)) if folder else ([], "")
            self.above[folder] = self.aliases.get(folder, aliases), folder if folder in self.inner else package
        return self.above[folder]

    def _bases(self, folder: str, module: str) -> Iterator[str]:
        if module.startswith("."):
            yield (place := posixpath.join(folder, module))
            for target in self.mains.get(posixpath.normpath(place).removeprefix("."), ()):
                yield posixpath.join(place, target)
            return
        aliases, own = self._near(folder)
        for root, table in aliases:
            for target in _mapped(table, module):
                yield posixpath.join(root, target)
        if module.startswith("#"):
            for target in _mapped(self.inner.get(own, {}), module):
                yield posixpath.join(own, target)
        package = _package(module)
        subpath = module[len(package):].lstrip("/")
        for package_root, meta in self.packages.get(package, ()):
            exports = meta.get("exports")
            if isinstance(exports, dict) and any(key.startswith(".") for key in exports):
                for target in _mapped(exports, "./" + subpath if subpath else "."):
                    yield posixpath.join(package_root, target)
            elif not subpath:
                for field in ("exports", "types", "module", "main"):
                    for target in _targets(meta.get(field)):
                        yield posixpath.join(package_root, target)
            yield posixpath.join(package_root, subpath)
            yield posixpath.join(package_root, "src", subpath)

    def found(self, path: str, module: str) -> dict[str, bool]:
        """The files that an import may mean, each with whether that is a guess. What only declares the types of a script is no second one."""
        place = posixpath.dirname(path), module
        if place in self.known:
            return self.known[place]
        matches, systems = set(), set()
        for candidate in map(posixpath.normpath, self._bases(*place)):
            stem, end = posixpath.splitext(candidate)
            ends = (*TS_SUFFIXES, ".d.ts")
            names = [*((stem + one for one in WRITTEN[end]) if end in WRITTEN else (candidate + one for one in ends)),
                     *(posixpath.normpath(f"{candidate}/index{one}") for one in ends)]
            matches.update(name for name in names if name in self.files)
            systems.update(path for name in (candidate, *names) for path in self.systems.get(name, ()) if path in self.files)
        self.known[place] = dict.fromkeys(systems, True) | dict.fromkeys(matches, sum(not DECLARES.search(name) for name in matches) > 1)
        return self.known[place]

    def offered(self, path: str) -> bool:
        """Whether a package.json names a file, so that others get it by the name of the package or as a command."""
        return any(path.startswith(entry[:star]) and path.endswith(entry[star + 1:]) if (star := entry.find("*")) >= 0
                   else path in self.found("package.json", f"./{entry}") for entry in self.entries)

    def below(self, path: str, beginning: str) -> list[str] | None:
        """Where an import may lead whose text goes on with a value, such as `./pages/`: the beginnings of paths, with two slashes from
        the top of the project and one from any folder. None where that may be anywhere."""
        if beginning.startswith("/"):  # From the top of what is served.
            return [beginning]
        if not beginning.startswith(".") and not self.outer(beginning):
            return []  # An installed package holds none of the project's files.
        places = [(posixpath.normpath("/" + place), place.endswith("/")) for place in self._bases(posixpath.dirname(path), beginning)]
        if not places:  # An alias that nothing here explains.
            rest = beginning.partition("/")[2]
            return ["/" + rest] if rest else None
        return None if any(place == "/" for place, _ in places) else ["/" + place + "/" * folder for place, folder in places]

    def outer(self, module: str) -> str:
        """What an import calls its module when it leads nowhere: nothing for Node's own, for an installed package and for what is no
        script."""
        name = _package(module)
        return "" if ":" in module or module in NODE or _OTHER.search(module) or name in self.installed and name not in self.packages else module

    def may_mean(self, module: str, path: str, by: str) -> bool:
        """Whether an import that leads nowhere may mean this file, as one by an alias or an ending that only a bundler knows."""
        *folders, name = path.split("/")
        name = name.split(".")[0]
        if module.startswith("."):
            plain = "/".join([*folders, name])
            return posixpath.normpath(posixpath.join(posixpath.dirname(by), module)) in (plain, plain.removesuffix("/index"))
        if name == "index":  # It goes by the folder it stands for.
            name = next((folder for folder in reversed(folders) if folder not in ("src", "lib", "dist")), name)
        return posixpath.basename(module).split(".")[0] == name
