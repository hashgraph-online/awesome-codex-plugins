"""Follow a name of Go to the function or method that it stands for, by the packages and types that the project's own files declare.

`orders.List` is a function of the package `orders`, or the method of the type that the variable `orders` has at that place. Where the project does not prove
which one that is, as behind an interface with several types, it has no place."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
import functools
from pathlib import PurePosixPath
import posixpath
import re
from typing import NamedTuple

from . import meanings as _meanings
from .meanings import Unsure
from .scanned_code import Code

Place = tuple[str, int]  # A file and where in it.
Block = tuple[int, int]
IMPORT = re.compile(r"^\s*(?:import\s+)?(?:(?P<alias>\w+)\s+)?\"(?P<path>[^\"\n]+)\"\s*$", re.MULTILINE)
PACKAGE = re.compile(r"(?:\s++|//[^\n]*+|/\*[\s\S]*?\*/)*+package\s+(\w+)")
INNER = re.compile(r"^[ \t]+type[ \t]+(\w+)", re.MULTILINE)
MODULE = re.compile(r"^module\s+\"?([^\s\"]+)", re.MULTILINE)
FUNCTION = re.compile(r"^func\s+(?:\(\s*(?:\w+\s+)?\*?(?P<type>\w+)(?:\[[^\]\n]*\])?\s*\)\s*)?(?P<name>\w+)\s*(?:\[[^\]\n]*\]\s*)?(?P<open>\()", re.MULTILINE)
STRUCT = re.compile(r"^(?:type\s+|\t)(?P<name>\w+)(?:\[[^\]\n]*\])?\s+struct\s*(?P<open>\{)", re.MULTILINE)
RESULT = re.compile(r"\s*(?:\(\s*(?:\w+\s+)?)?\*?(?P<type>[A-Za-z_][\w.]*)")
EMBEDDED = re.compile(r"^\s*\*?(?P<type>(?:\w+\.)?\w+)\s*(?:_*`[^`\n]*`)?\s*$", re.MULTILINE)
TYPED = r"[ \t]+(?:\.\.\.)?\*?(?P<type>[A-Za-z_][\w.]*)"
KIND = re.compile(rf"(?:\s*,\s*\w+)*{TYPED}")  # What stands behind a name that is given a type: `list, get Handler`.
GIVEN = re.compile(r"\w+(?P<more>(?:[ \t]*,[ \t]*[\w*.]+)*)[ \t]*:?=(?!=)[ \t]*")
CONSTANT = re.compile(r"^const[ \t]+(?:(?P<open>\()|(?P<names>\w+(?:[ \t]*,[ \t]*\w+)*))", re.MULTILINE)
CONSTANTS = re.compile(r"^[ \t]+(?P<names>\w+(?:[ \t]*,[ \t]*\w+)*)", re.MULTILINE)
RETURN = re.compile(r"\breturn[ \t]+(?!nil\b)")
STEPS = 8


class Kind(NamedTuple):
    """A type: its name and the folder of its package, or for one from outside the path that it is imported with."""
    package: str
    name: str
    own: bool = True


def go_packages(text: str, called: Callable[[str], str] = lambda path: "") -> dict[str, str]:
    """The packages that a file imports, by what it calls them. `called` says what one of the project calls itself, which need not be the name of its folder."""
    return {match["alias"] or called(match["path"]) or re.sub(r"/v\d+$", "", match["path"]).rpartition("/")[2]: match["path"] for match in IMPORT.finditer(text)}


class GoNames:
    """The functions and types of a project's Go code. `names` holds all files of the project, `text` reads one and `read` gives its code."""

    def __init__(self, files: Iterable[str], names: Iterable[str], text: Callable[[str], str], read: Callable[[str], Code]) -> None:
        self.text, self.read = text, read
        self.modules = {made[1]: PurePosixPath(name).parent.as_posix() for name in names if PurePosixPath(name).name == "go.mod" and (made := MODULE.search(text(name)))}
        self.folders: dict[str, list[str]] = defaultdict(list)
        for name in files:
            self.folders[PurePosixPath(name).parent.as_posix()].append(name)

    @functools.cache
    def imports(self, near: str) -> Mapping[str, str]:
        return go_packages(self.read(near).text, self._called)

    def package(self, word: str, near: str) -> str | None:
        """The folder of this project that a file imports under this name: `apiv1 "example.com/shop/routers/api/v1"`."""
        return self._folder(self.imports(near).get(word, ""))

    @functools.cache
    def _folder(self, path: str) -> str | None:
        """The folder of this project that has this path in an import."""
        return next((posixpath.normpath(f"{folder}/{path.removeprefix(module)}".replace("//", "/")) for module, folder in self.modules.items() if f"{path}/".startswith(f"{module}/")), None)

    @functools.cache
    def _called(self, path: str) -> str:
        """What a package of this project calls itself, "" for one from outside. A program beside it, such as one that writes its code, is `main`."""
        folder = self._folder(path)
        return next((own[1] for file in (self.folders.get(folder, ()) if folder is not None else ()) if (own := PACKAGE.match(self.text(file))) and own[1] != "main"), "")

    @functools.cache
    def _inner(self, near: str) -> frozenset[str]:
        """The types that functions of a file have for themselves, which can hide those of the package."""
        return frozenset(INNER.findall(self.read(near).bare))

    @functools.cache
    def functions(self, folder: str) -> Mapping[tuple[str, str], list[Place]]:
        """Where a package writes each function and, by the name of their type, each method."""
        found = defaultdict(list)
        for file in self.folders.get(folder, ()):
            for match in FUNCTION.finditer(self.read(file).bare):
                found[match["type"] or "", match["name"]].append((file, match.start()))
        return found

    @functools.cache
    def structs(self, folder: str) -> Mapping[str, tuple[str, str]]:
        """What stands in each struct of a package, with its file."""
        found = {}
        for file in self.folders.get(folder, ()):
            code = self.read(file)
            found |= {match["name"]: (file, code.bare[match.end():code.end(match.start("open"))]) for match in STRUCT.finditer(code.bare)}
        return found

    @functools.cache
    def _constants(self, folder: str) -> frozenset[str]:
        """The names that a package gives to texts and numbers for good."""
        found = set()
        for code in map(self.read, self.folders.get(folder, ())):
            for match in CONSTANT.finditer(code.bare):
                listed = CONSTANTS.finditer(code.bare, match.end(), code.end(match.start("open"))) if match["open"] else [match]
                found.update(word for one in listed for word in re.findall(r"\w+", one["names"]))
        return frozenset(found)

    def constant(self, words: list[str], near: str) -> bool:
        """Whether a file means a constant of the project by this, `unit.TypeIssues`, which is never a function."""
        *front, name = words
        folder = PurePosixPath(near).parent.as_posix() if not front else self.package(front[0], near) if len(front) == 1 and front[0] in self.imports(near) else None
        return folder is not None and name in self._constants(folder)

    def places(self, words: list[str], near: str, at: int | None = None, steps: int = STEPS) -> list[Place]:
        """Where the function is written that a file calls so at this place, or at its top."""
        *front, name = words
        try:
            given = self._variable(near, words[0], at)
        except Unsure:
            return self.method(self.kind(front, near, at, steps), name) if front else []
        if not front:
            if not given:
                return list(self.functions(PurePosixPath(near).parent.as_posix()).get(("", name), ()))
            value = self.value(near, given[0])
            return [(near, given[0])] if value and re.match(r"func\b", self.read(near).bare[value[0]:value[1]]) else self.function(near, *value, steps - 1) if value and steps else []
        if len(front) == 1 and not given and front[0] in self.imports(near):
            folder = self.package(front[0], near)
            return list(self.functions(folder).get(("", name), ())) if folder else []
        return self.method(self.kind(front, near, at, steps), name)

    def method(self, kind: Kind | None, name: str, steps: int = STEPS) -> list[Place]:
        """Where a type's method is written, or that of the one type within it that has such a method."""
        if not kind or not kind.own or not steps:
            return []
        if found := self.functions(kind.package).get((kind.name, name)):
            return list(found)
        file, held = self.structs(kind.package).get(kind.name, ("", ""))
        if re.search(rf"^\s*(?:\w+\s*,\s*)*{re.escape(name)}(?!\w)", held, re.MULTILINE):
            return []  # A field, which can hold any function.
        within = [self.named(match["type"], file) for match in EMBEDDED.finditer(held)]
        direct = [found for one in within if one and one.own and (found := self.functions(one.package).get((one.name, name)))]
        found = direct or [found for one in within if (found := self.method(one, name, steps - 1))]
        return list(found[0]) if len(found) == 1 and (direct or all(one and one.own for one in within)) else []

    def named(self, text: str, near: str) -> Kind | None:
        """The type that a file calls so."""
        text = re.sub(r"\[.*", "", text).strip(" \t\n&*")
        package, dot, name = text.rpartition(".")
        if not re.fullmatch(r"(?:\w+\.)?[A-Za-z_]\w*", text) or not dot and name in self._inner(near):
            return None
        folder = self.package(package, near) if dot else PurePosixPath(near).parent.as_posix()
        return Kind(folder, name) if folder is not None else Kind(self.imports(near).get(package, package), name, False)

    def kind(self, words: list[str], near: str, at: int | None, steps: int = STEPS) -> Kind | None:
        """The type of a variable at a place, or of a field in it."""
        found = self._kind(words[0], near, at, steps - 1) if steps else None
        for word in words[1:]:
            file, held = self.structs(found.package).get(found.name, ("", "")) if found and found.own else ("", "")
            field = re.search(rf"^\s*(?:\w+\s*,\s*)*{re.escape(word)}(?:\s*,\s*\w+)*{TYPED}|^\s*\*?(?P<whole>(?:\w+\.)?{re.escape(word)})\s*(?:_*`[^`\n]*`)?\s*$", held, re.MULTILINE)
            found = self.named(field["type"] or field["whole"], file) if field else None
        return found

    def _variable(self, file: str, name: str, at: int | None) -> tuple[int, int] | None:
        """The place that gives a variable or a parameter of this name what it stands for at a place of a file, or at its top."""
        given = _meanings.meaning(self.read(file), name, at)
        if not given or given.how == "declared":
            return None
        if (given.first, given.last) == _meanings.WHOLE and self.elsewhere(file, name):
            raise Unsure(name)
        return given.start, given.end

    @functools.cache
    def elsewhere(self, file: str, name: str) -> bool:
        """Whether another file may give a variable that this one declares for its package another value: `orders.List = open`, `flag.StringVar(&prefix, …)`."""
        folder = PurePosixPath(file).parent.as_posix()
        return any(_meanings.near(self.read(other), name) for other in self._others(file)) or name[:1].isupper() and any(
            self.package(match["package"], other) == folder for held, files in self.folders.items() if held != folder for other in files if name in self.read(other).words
            for match in re.finditer(rf"(?P<by>&)?\b(?P<package>\w+)\.{name}\b(?(by)|[ \t]*=(?!=))", self.read(other).bare))

    def _others(self, file: str) -> list[str]:
        """The other files of a package."""
        return [other for other in self.folders.get(PurePosixPath(file).parent.as_posix(), ()) if other != file]

    def value(self, file: str, start: int) -> Block | None:
        """What a variable is given whose name begins here: in `users, orders := NewUsers(), NewOrders()` the value at its own place. Of what one call gives
        to several only the first is known."""
        code = self.read(file)
        if not (given := GIVEN.match(code.bare, start)):
            return None
        before = re.search(r"(?:[\w*.]+[ \t]*,[ \t]*)*$", code.bare[code.bare.rfind("\n", 0, start) + 1:start])[0].count(",")
        values = [(given.end(), self._until(code, given.end()))]
        while code.bare[values[-1][1]:values[-1][1] + 1] == ",":
            values.append((values[-1][1] + 1, self._until(code, values[-1][1] + 1)))
        return values[before] if before < len(values) in (1 - before, before + given["more"].count(",") + 1) else None

    def _kind(self, name: str, near: str, at: int | None, steps: int) -> Kind | None:
        """The type of a variable at a place of a file: one of the function around it, or one of the package. What it is given later cannot change its type, and
        nor can a function that is given its address: `NewStream(&orders)`."""
        held = [(file, one) for file in (near, *self._others(near)) for one in _meanings.near(self.read(file), name, at if file == near else None) if one.how != "declared"]
        own = [(file, one) for file, one in held if one.own]
        if len(own) != 1 or any(one.how == "unclear" and self.read(file).bare[one.start - 1] != "&" for file, one in held):
            return None
        file, given = own[0]
        code = self.read(file)
        if typed := KIND.match(code.bare, given.end):
            return self.named(typed["type"], file)
        value = self.value(file, given.start)
        return self.valued(file, *value, steps) if value and (len(held) == 1 or code.bare[value[0]:value[1]].rstrip().endswith("}")) else None

    def valued(self, near: str, start: int, end: int | None = None, steps: int = STEPS) -> Kind | None:
        """The type of what stands here: `&Handler{db}`, `orders.New(db)`, `server.orders`."""
        code = self.read(near)
        end = self._until(code, start) if end is None else end
        start, end = start + len(re.match(r"[\s&*]*", code.bare[start:end])[0]), start + len(code.bare[start:end].rstrip())
        if not steps or start >= end:
            return None
        last, opened = code.bare[end - 1], code.opening.get(end - 1)
        if last == "}" and opened is not None:
            return self.named(code.bare[start:opened], near)
        if last == ")" and opened is not None:
            front = code.bare[start:opened].strip()
            if not front:
                return self.valued(near, opened + 1, end - 1, steps - 1)
            return self.named(code.bare[opened + 1:end - 1], near) if front == "new" else self._result(near, start, opened, steps - 1)
        if re.fullmatch(r"\w+(?:\.\w+)*", code.bare[start:end]):
            return self.kind(code.bare[start:end].split("."), near, start, steps - 1)
        return None

    @staticmethod
    def _until(code: Code, start: int) -> int:
        """Where the value ends that begins here."""
        at, step = start, re.compile(r"[(\[{]|[\n;,)}\]]")
        while found := step.search(code.bare, at):
            if found[0] in "([{":
                at = code.end(found.start()) + 1
            elif found[0] == "\n" and code.bare[start:found.start()].rstrip()[-1:] in ("", ".", "="):
                at = found.end()
            else:
                return found.start()
        return len(code.bare)

    def _result(self, near: str, start: int, end: int, steps: int) -> Kind | None:
        """The type that a call of this function gives, first of several."""
        found = self.function(near, start, end, steps)
        if len(found) != 1:
            return None
        file, at = found[0]
        code = self.read(file)
        if not (made := FUNCTION.match(code.bare, at)) or not (result := RESULT.match(code.bare, code.end(made.start("open")) + 1)):
            return None
        kind = self.named(result["type"], file)
        if kind and kind.own and not any(own == kind.name for own, _ in self.functions(kind.package)):  # An interface: what it hands back has a type of its own.
            handed = {self.valued(file, match.end(), None, steps) for match in RETURN.finditer(code.bare, at, at + len(code.block(at)))}
            return handed.pop() if len(handed) == 1 else kind
        return kind

    def function(self, near: str, start: int, end: int, steps: int = STEPS) -> list[Place]:
        """Where the function is written that stands here without being called: `list`, `orders.List`, `orders.New(db).List`."""
        code = self.read(near)
        front, dot, name = code.bare[start:end].rstrip().rpartition(".")
        if not steps or not re.fullmatch(r"\s*[A-Za-z_]\w*", name):
            return []
        if re.fullmatch(r"[\s&*]*(?:\w+(?:\.\w+)*)?", front):
            return self.places([word for word in (*front.strip(" \t\n&*").split("."), name.strip()) if word], near, start, steps)
        return self.method(self.valued(near, start, start + len(front), steps - 1), name.strip()) if dot else []

    def called(self, near: str, opening: int) -> list[Place]:
        """Where the function is written whose arguments begin here."""
        return self.function(near, self.read(near).begins(opening), opening)
