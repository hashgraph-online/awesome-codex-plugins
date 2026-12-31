"""Tell a project's own files from those that a tool wrote or that came from elsewhere, by the names of all its files."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator
from functools import cached_property
from pathlib import PurePosixPath
import posixpath
import re

from ..core import recognize_tests as _recognize_tests
from . import integrity as _integrity

# What a tool writes, wherever it lies.
MADE = re.compile(r"\.(?:lock|lockb|lockfile|snap|\w+\.map|min\.\w+|(?:g|pb|gen)\.\w+)$|_pb2(?:_grpc)?\.pyi?$|(?:^|/)(?:dist|node_modules|__generated__|generated|[._]next)/"
                  r"|(?:^|/)(?:package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|go\.sum|Package\.resolved|packages\.lock\.json)$")
DUMPS = re.compile(r"(?:^|/)db/(?:schema\.rb|structure\.sql)$")  # Rails writes these too, but what they say is a change of its own.
ELSEWHERE = re.compile(r"(?:^|/)(?:(?:third|3rd)[-_]?party|_vendor|bower_components|Carthage)/")
MIGRATIONS = re.compile(r"(?:^|/)migrations/")  # People write these too, but nobody touches one again, and each repeats those before it.
# Code that people write: templates, since a search by words brings those up as well, and languages that nicodeen knows by their names alone. What
# only says how to build a project, such as `pom.xml` and `build.gradle`, is left out in all of them.
WRITTEN = frozenset({".css", ".scss", ".sass", ".less", ".sql", ".prisma", ".proto"})
CODE = _integrity.CODE_SUFFIXES | WRITTEN | {f".{ending}" for ending in """html htm erb haml slim twig ejs hbs cshtml razor jsp astro graphql xaml jinja jinja2 j2 liquid mustache pug
    adb ads asm bat bzl cl cljc cljs cls cmd coffee cr cu cuh cxxm cppm d elm f f03 f08 f90 f95 fish for fsi fsx gd gleam glsl hcl hh hlsl hrl hs hx hxx ino ipp ixx jl jsonnet
    lean lhs lisp lsp metal ml mli mojo move nim nix odin pas pl pm ps1 psm1 purs r re rego res rkt s scm sol star styl sv tcl tf thrift trigger v vala vb vhd vhdl vy wgsl zig""".split()}
# Tests and what they need, besides what is named so.
TRIES = re.compile(r"\.e2e\.\w+$|(?:^|/)(?:e2e|playwright|cypress|testdata|__(?:mocks|fixtures|snapshots)__)/")

# A shop calls its sellers `vendors` too, so such a folder holds code from elsewhere only where something says so: what a package manager writes
# there, a licence in most of its packages, or its place among the files that a site shows.
LENT = re.compile(r"(?<![^/])(?:vendors?|Pods)/")
MANAGED = re.compile(r"(?:modules\.txt|autoload\.php|composer/installed\.\w+|Manifest\.lock|assets/(?:javascripts|stylesheets)/.*)$")
LICENCE = re.compile(r"(?!(?:.*/)?(?:static|assets|public|templates|views)/)([^/]+)/(?:.*/)?(?:(?:(?:MIT-)?LICEN[CS]E|COPYING|NOTICE)(?:[-._][\w.-]+)?|[Ll]icen[cs]e(?:\.(?:md|txt|rst|html?))?)$")
ASSETS = re.compile(r"(?<![^/])(?:static|assets|public)/")
LOOKS = re.compile(r"\.(?:css|s[ac]ss|less|html?|svg|png|jpe?g|gif|ico|webp|woff2?)$", re.IGNORECASE)  # Without any of these, such a folder is no site's.
SHOWN = re.compile(r"\.(?:m?js|css|s[ac]ss|less|html?)$")

# People keep the scripts that build a project in `build`, and in `out` what a program sends, so there the files themselves have to tell.
FILLED = re.compile(r"(?<![^/])(?:build|out)/")
SCRIPTS, TYPED = {".js", ".mjs", ".cjs", ".jsx"}, {".ts", ".tsx", ".mts", ".cts"}


def is_code(path: str) -> bool:
    """Whether this is code that does the project's work, rather than a test of it."""
    return PurePosixPath(path).suffix.lower() in CODE and not _recognize_tests.is_test_path(path) and not TRIES.search(path)


class Others:
    """The files that are not a project's own: `path in others` asks for one. Most tell it by their name; the folders that may be either need the names of
    all files, which are read once such a folder is asked for."""

    def __init__(self, names: Iterable[str]) -> None:
        self._names = names

    def __contains__(self, path: str) -> bool:
        return bool(MADE.search(path) or ELSEWHERE.search(path) or (LENT.search(path) or FILLED.search(path)) and path.startswith(self.folders))

    @cached_property
    def folders(self) -> tuple[str, ...]:
        """The folders called `vendor` or the like that hold code from elsewhere, and those called `build` or `out` that a compiler fills."""
        names = frozenset(self._names)
        return tuple(sorted({*_lent(names), *_filled(names)}))


def _held(names: Collection[str], called: re.Pattern[str]) -> dict[str, list[str]]:
    """What lies in each folder that is called so."""
    held: dict[str, list[str]] = defaultdict(list)
    for name in names:
        for folder in called.finditer(name):
            held[name[:folder.end()]].append(name[folder.end():])
    return held


def _lent(names: Collection[str]) -> Iterator[str]:
    held = _held(names, LENT)
    sites = {name[:site.end()] for name in names if LOOKS.search(name) and (site := ASSETS.search(name))} if held else set()
    for folder, files in held.items():
        code = [file for file in files if is_code(file)]
        packages, signed = {file.partition("/")[0] for file in code if "/" in file}, {licence[1] for file in files if (licence := LICENCE.match(file))}
        # An app may have a name like that, and show its own pages from a folder that is called after it.
        site = ASSETS.search(folder) if folder.endswith("vendor/") and len(LENT.findall(folder)) == 1 and all(map(SHOWN.search, code)) else None
        if any(map(MANAGED.match, files)) or signed and len(signed & packages) * 2 >= len(packages) or site and folder[:site.end()] in sites:
            yield folder


def _filled(names: Collection[str]) -> Iterator[str]:
    """Those in which nearly each file of code was made from another: a script has its map, a smaller copy or WordPress's list of what it needs beside
    it, or is called as the TypeScript elsewhere, and `build/lib` holds copies of the Python. One name that is the same alone proves nothing: a script
    that builds can be called `index.js` as well."""
    held = _held(names, FILLED)
    above = {folder: folder[:folder.rfind("/", 0, -1) + 1] for folder in held}
    sources: dict[str, set[tuple[str, str]]] = {place: set() for place in above.values()}  # By ending, without the folder that all of them may stand in.
    for name in names if held else ():
        stem, end = posixpath.splitext(name)
        at = 0 if end in _integrity.CODE_SUFFIXES else -1
        while at >= 0:
            if name[:at] in sources and not FILLED.match(name, at):
                sources[name[:at]] |= {(".js" if end in TYPED else f"same {end}", rest) for rest in (stem[at:], stem[at:].partition("/")[2])}
            at = name.find("/", at) + 1 or -1
    for folder, files in held.items():
        there, near, code = set(files), sources[above[folder]], []
        marked = made = copied = 0
        for file in files:
            stem, end = posixpath.splitext(file)
            if end not in _integrity.CODE_SUFFIXES or stem.endswith(".d") or MADE.search(file):
                continue
            code.append(file)
            rests = [rest for rest in (stem, stem.partition("/")[2]) if rest]
            if stem.endswith(".asset") or end in SCRIPTS and any(stem + mark in there for mark in (f"{end}.map", f".min{end}", ".asset.php")):
                marked += 1
            elif end in SCRIPTS and any((".js", rest) in near for rest in rests) or file.startswith("lib") and any(("same .py", rest) in near for rest in rests if end == ".py"):
                made += 1
            else:
                copied += any((f"same {end}", rest) in near for rest in rests)
        if (marked or made > 1) and (marked + made + (copied if marked else 0)) * 5 >= len(code) * 4:
            yield folder
