"""Find the function to which a path of Rust leads, such as `admin::list`, by what a file takes with `use` and by the files that are modules.

Of several ways that a path can go, none is taken."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
import functools
import posixpath
import re
from typing import NamedTuple

from . import meanings as _meanings
from .meanings import Unsure
from .scanned_code import Code

Place = tuple[str, int]  # A file and where in it.
USE = re.compile(r"\buse\s+(?=[\w:{])")
CRATE = re.compile(r"^\s*\[package\][^\[]*?^\s*name\s*=\s*\"([^\"\n]+)\"", re.MULTILINE)
TOPS = ("lib", "main", "mod")  # Files that are the module of their folder.
STEPS = 20  # How often a name may stand for another one.
MODULE = re.compile(r"^(?:pub\b(?:\s*\([^)\n]*\))?\s*)?mod\s+(?P<name>\w+)\s*;", re.MULTILINE)
CONDITION = re.compile(r"^[ \t]*#\s*\[\s*cfg\b[^\n]*\]\s*(?:#\s*\[[^\]\n]*\]\s*)*(?:pub\b(?:\s*\([^)\n]*\))?\s*)?mod\s+(?P<name>\w+)\s*;", re.MULTILINE)
APART = re.compile(r"(?:^|/)(?:src/bin|examples|benches|tests)/[^/]+\.rs$")  # Each of these is a program of its own.
PLACED = re.compile(r"\bpath\s*=\s*\"(?P<path>[^\"\n]+)\"\s*(?P<more>\)?)\s*\]\s*(?:#\s*\[[^\]\n]*\]\s*)*(?:pub\b(?:\s*\([^)\n]*\))?\s*)?mod\s+(?P<name>\w+)\s*;")  # `#[path = "../shared/orders.rs"] mod orders;`
INLINE = re.compile(r"\bmod\s+\w+\s*\Z")
PUBLIC = re.compile(r"\bpub\b(?:\s*\([^)\n]*\))?(?:\s+(?:async|const|unsafe))*\s*\Z")
METHODS = re.compile(r"\b(?:trait\s+(?P<trait>\w+)|impl\b(?:\s*<[^{;]*?>)?\s*(?:[^{;]*?\sfor\s+)?&?(?:\w+::)*(?P<type>\w+))[^{;}]*$")  # What stands in front of a type's functions.


class Used(NamedTuple):
    """What a `use` gives a file, or a block of it: a name, "*" for all of a module, and the path that it stands for."""
    name: str
    path: list[str]
    first: int  # From where to where it does.
    last: int


def _taken(code: Code, start: int, end: int, front: list[str]) -> Iterator[tuple[str, list[str]]]:
    """The names that `use crate::orders::{self, lines::add as add_line, more::*};` gives, each with the path it stands for."""
    brace = code.bare.find("{", start, end)
    path, _, alias = " ".join(code.bare[start:end if brace < 0 else brace].split()).partition(" as ")
    words = [*front, *re.findall(r"\w+|\*", path)]
    if brace >= 0:
        for span in code.parts(brace):
            yield from _taken(code, *span, words)
    elif words:
        words = words[:-1] if words[-1] == "self" and len(words) > 1 else words
        yield alias or words[-1], words


class RustPaths:
    """The modules of a project's Rust code. `crates` holds the folder of each package by its name, `written` says where functions of a name stand."""

    def __init__(self, files: Iterable[str], crates: dict[str, str], read: Callable[[str], Code], written: Callable[[str], list[Place]]) -> None:
        self.crates = {name.replace("-", "_"): folder for name, folder in crates.items()}
        self.read, self.written = read, written
        self.modules: dict[str, list[str]] = defaultdict(list)  # The files of each module: `src/orders.rs` and `src/orders/mod.rs` are both `src/orders`.
        for file in sorted(files):
            self.modules[self._module(file)].append(file)
        self._uses: dict[str, list[Used]] = {}
        self._found: dict[tuple[str, tuple[str, ...], int | None], list[Place]] = {}
        self._asked: list[tuple[str, str]] = []  # The names, each with its file, that led to the one which is looked for now.

    def places(self, words: list[str], near: str, at: int | None = None) -> list[Place]:
        """Where the function is written that a file calls so at a place, or at its top: several where that is not clear, none where it is no function of this
        project."""
        key = near, tuple(words), at
        if key not in self._found:
            self._found[key] = []  # What leads back to itself leads nowhere.
            self._found[key] = self._places(words, near, at)
        return self._found[key]

    def own(self, words: list[str], near: str) -> bool:
        """Whether a path leads into another module of this project, also where the function at its end is not found."""
        path = [*next((one.path for one in self._used(near) if one.name == words[0]), words[:1]), *words[1:]]
        return path[0] in ("crate", "self", "super") or self._leads(path[:-1], near)[0] != self._module(near)

    @staticmethod
    def _module(file: str) -> str:
        folder, _, stem = file.removesuffix(".rs").rpartition("/")
        return folder if stem in TOPS else f"{folder}/{stem}".lstrip("/")

    def _used(self, file: str) -> list[Used]:
        """What a file takes with `use`."""
        if file not in self._uses:
            code = self.read(file)
            self._uses[file] = [Used(name, words[:-1] if name == "*" else words, *_meanings.block(code, use.start())) for use in USE.finditer(code.bare)
                                for name, words in _taken(code, use.end(), code.bare.find(";", use.end()) % (len(code.bare) + 1), [])]
        return self._uses[file]

    @functools.cached_property
    def _placed(self) -> dict[tuple[str, str], str]:
        """The modules that stand elsewhere than under the one that holds them, by that one and their name: beside the file in which a program begins, or where
        an attribute says. "" where that depends on something."""
        found = {}
        for module, files in self.modules.items():
            for file in files:
                for match in MODULE.finditer(self.read(file).bare):
                    if f"{module}/{match['name']}".lstrip("/") not in self.modules and (beside := f"{posixpath.dirname(file)}/{match['name']}".lstrip("/")) in self.modules:
                        found[module, match["name"]] = beside
                for match in PLACED.finditer(self.read(file).text) if "path" in self.read(file).text else ():
                    found[module, match["name"]] = "" if match["more"] else self._module(posixpath.normpath(f"{posixpath.dirname(file)}/{match['path']}".lstrip("/")))
        return found

    @functools.cached_property
    def _optional(self) -> set[str]:
        """The modules that a program has only under a condition, `#[cfg(feature = "demo")] mod demo;`, where another may have the same function."""
        return {self._placed.get((module, match["name"]), f"{module}/{match['name']}".lstrip("/")) for module, files in self.modules.items() for file in files
                if "cfg" in self.read(file).text for match in CONDITION.finditer(self.read(file).bare)}

    @staticmethod
    def _inline(code: Code, at: int | None) -> list[int]:
        """Where each `mod orders {` around a place opens, the innermost first. What stands outside of one has no name in it."""
        return [] if at is None else [opening for opening in code.around(at) if code.bare[opening] == "{" and INLINE.search(code.bare, max(0, opening - 80), opening)]

    def _paths(self, file: str, name: str, at: int | None) -> list[list[str]]:
        """The paths for which a name, or "*", stands at a place of a file, or at its top."""
        inside = next(iter(self._inline(self.read(file), at)), -1)
        found = [one.path for one in self._used(file) if one.name == name and (inside <= one.first <= at < one.last if at is not None else (one.first, one.last) == _meanings.WHOLE)]
        return [path for number, path in enumerate(found) if path not in found[:number]]

    def _root(self, near: str) -> str:
        """The module at the top of the package to which a file belongs."""
        if APART.search(near):
            return self._module(near)
        folder = posixpath.dirname(near)
        while folder and not any(file.endswith(("/lib.rs", "/main.rs")) for file in self.modules.get(folder, ())):
            folder = posixpath.dirname(folder)
        return folder

    def _leads(self, words: list[str], near: str) -> tuple[str, list[str]]:
        """The deepest module that a path names, and what is left of the path there, such as a type."""
        module, rest, root = self._module(near), list(words), self._root(near)

        def child(of: str, name: str) -> str:
            return self._placed.get((of, name), f"{of}/{name}".lstrip("/"))

        if rest[:1] == ["crate"]:
            module = root
            rest.pop(0)
        elif rest[:1] in (["self"], ["super"]):
            while rest[:1] in (["self"], ["super"]):
                module = posixpath.dirname(module) if rest.pop(0) == "super" else module
        elif rest and child(module, rest[0]) not in self.modules:
            if rest[0] in self.crates:
                folder = self.crates[rest.pop(0)]
                module = next((top for top in (child(folder, "src"), folder) if top in self.modules), folder)
            elif child(root, rest[0]) in self.modules:  # Before the edition of 2018 a path began at the top.
                module = root
        while rest and child(module, rest[0]) in self.modules:
            module = child(module, rest.pop(0))
        return module, rest

    @staticmethod
    def _type(code: Code, at: int) -> str:
        """The type whose functions stand around a place, or nothing."""
        for opening in code.around(at):
            if code.bare[opening] == "{" and (held := METHODS.search(code.bare[max(0, opening - 300):opening])):
                return held["type"] or held["trait"]
        return ""

    def _within(self, file: str, holder: str, name: str, at: int | None = None) -> list[Place]:
        """The functions of this name in a file: those of a type or a module inside it, or else those that a place in it can call by their name alone."""
        code = self.read(file)
        found = [match.start() for match in re.finditer(rf"\bfn\s+{re.escape(name)}\b", code.bare)]
        if found and holder:
            held = [(match.start(), code.end(match.end() - 1)) for match in
                    re.finditer(rf"(?:\b(?:mod|trait)|\bimpl\b(?:\s*<[^{{;]*?>)?(?:[^{{;]*?\sfor)?)\s+(?:\w+::)*{re.escape(holder)}\b[^{{;]*\{{", code.bare)]
            found = [at for at in found if any(start < at < end for start, end in held)]
        elif found:
            around, inline = set(code.around(at)) if at is not None else set(), self._inline(code, at)
            found = [at for at in found if around.issuperset(code.around(at)) and self._inline(code, at) == inline and not METHODS.search(code.bare[max(0, (opening := next(code.around(at), 0)) - 300):opening])]
        return [(file, at) for at in found]

    def _whole(self, words: list[str], near: str, at: int | None) -> list[str]:
        """The path that a file means by these words, with what its `use` puts in front of the first: none where that is not clear."""
        path = words
        for _ in range(4):  # `use crate::shop; use shop::orders;`
            taken = self._paths(near, path[0], at)
            if len(taken) > 1:
                return []
            if not taken or taken[0] == path[:1]:
                break
            path = [*taken[0], *path[1:]]
            if taken[0][0] == words[0]:
                break
        return path

    @functools.cached_property
    def _types(self) -> Counter[str]:
        """How often the project writes a type of each name. One that is another name for a type, `type Orders = open::Orders;`, counts twice, as its functions stand elsewhere."""
        return Counter(name for held in self.modules.values() for file in held for how, name in re.findall(r"\b(struct|enum|union|trait|type)\s+(\w+)", self.read(file).bare) for _ in range(2 if how == "type" else 1))

    def _stars(self, near: str, at: int | None) -> Iterator[list[str]]:
        """The modules of this project of which a file takes all."""
        for way in self._paths(near, "*", at):
            if way and (path := self._whole(way, near, at)) and not self._leads(path, near)[1]:  # `use ::*;` names none.
                yield way

    def _given(self, words: list[str], file: str, at: int | None) -> list[Place]:
        """Where a function is written whose path begins with a name that a `use` of this file gives. A name that leads back to itself, as in `use health::health;`,
        is one of another crate."""
        if (file, words[0]) in self._asked or len(self._asked) > STEPS:
            return []
        self._asked.append((file, words[0]))
        try:
            return [place for way in self._paths(file, words[0], at) for place in self.places([*way, *words[1:]], file)]
        finally:
            self._asked.pop()

    def _places(self, words: list[str], near: str, at: int | None) -> list[Place]:
        if words[0] in ("self", "Self"):
            words = [self._type(self.read(near), at) if at is not None else "", *words[1:]]
        try:
            given = _meanings.meaning(self.read(near), words[0], at) if len(words) == 1 else None
        except Unsure:
            return []
        if not words[0] or given and given.how not in ("imported", "declared"):
            return []  # A variable can hold any function.
        if not (path := self._whole(words, near, at)):
            return []
        if (inline := self._inline(self.read(near), at)) and path[0] == "super":
            return self.places(["self", *path[1:]], near) if len(inline) == 1 else []  # From `mod orders { … }` that is the file around it.
        if len(path) == 2 and path[0] == "self":
            path = path[1:]
        module, rest = self._leads(path[:-1], near) if len(path) > 1 else ("", [])
        files = self.modules.get(module, []) if len(path) > 1 else [near]
        if found := [place for file in files for place in self._within(file, rest[-1] if rest else "", path[-1], at if file == near else None)]:
            return found
        found, inner = [], [*rest, path[-1]]
        for file in files:  # What a module takes from another it can hand on: `pub use routes::router;`.
            here = at if file == near else None
            found += self._given(inner, file, here) if len(path) > 1 else []
            found += [place for way in self._stars(file, here) for place in self.places([*way, *inner], file)
                      if way[:1] == ["super"] or PUBLIC.search(self.read(place[0]).bare, max(0, place[1] - 60), place[1])]
        if not found and rest and self._types[rest[-1]] < 2:
            return [place for place in self.written(path[-1]) if self._module(place[0]) not in self._optional and place in self._within(place[0], rest[-1], path[-1])]  # `Orders::list`, where another file writes this function of the type.
        return list(dict.fromkeys(found))
