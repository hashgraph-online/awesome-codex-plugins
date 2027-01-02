"""Find all that has one router in a project: each place of a name or a member that is given it, and of what one file hands to others.

`Names` goes to each of them once and leaves to `Uses` what is done there. A member of a class is followed as proven only where the project shows whose it is.
What it does with any other, `shop.app` of an unknown `shop`, is done with this router or with another one."""

from __future__ import annotations

from pathlib import PurePosixPath
import re

from ..security import go_names as _go_names
from ..security import meanings as _meanings
from ..security import module_files as _module_files
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security.meanings import Unsure, before
from . import way_holders as _holders
from .way_holders import word
from .way_hung import Hangers
from .way_members import LITERAL, Owner
from .way_routers import Made

CALL = "()"  # What a call gives,
THING = "?"  # and what a package made of the router: `handler = serverless(app)`.
Path = tuple[str | int, ...]  # How an expression leads to the router: () is the router, ("()",) what a call gives, ("app",) a member, (0,) the first of several.
MOST, LOOKED = 5_000, 200_000  # Expressions that are followed for one router, and places with the name of a member that are looked at.

NOTHING = re.compile(r"\s*(?::[^=;\n]*)?(?:[;,\n]|\Z)")  # `let server: Server;` says nothing of what that will be.
EMPTY = re.compile(r"\(\s*\)")


class Names:
    """Where a project names one router."""

    def __init__(self, hangers: Hangers, made: Made) -> None:
        self.hangers, self.made, self.looked = hangers, made, 0
        self.sources, self.modules, self.members = hangers.sources, hangers.modules, hangers.members
        self.todo: list[tuple[str, int, int, Path]] = []
        self.given: list[tuple[str, str, Path, tuple[str, ...]]] = []
        self.seen: set[tuple[object, ...]] = set()
        self.sure, self.doubted = True, set()  # Whether what is followed now is proven to be the router, and what was met only where it may be another.
        self.names, self.places = {None, made.name}, {-1, made.place}  # What its file calls the router, and where it gets these names.

    def _goes(self, file: str, start: int, end: int, path: Path) -> None:
        """What is done with one expression that is the router, or that leads to it by a path."""
        raise NotImplementedError

    def _walk(self) -> None:
        """Go to all that is known to have the router, and on from there."""
        while self.todo or self.given:
            if self.given:
                self.sure = (one := self.given.pop())[:3] not in self.doubted
                self._taken(*one)
            else:
                self.sure = (one := self.todo.pop()) not in self.doubted
                self._goes(*one)

    def _follow(self, file: str, start: int, end: int, path: Path) -> None:
        if self._new(one := (file, start, end, path), start):
            self.todo.append(one)

    def _new(self, one: tuple[str, *tuple[object, ...]], at: int) -> bool:
        """Whether this was not met yet, or only where it may be another."""
        if one in self.seen and not (self.sure and one in self.doubted):
            return False
        if len(self.seen) >= MOST:
            self._stop(one[0], at)
        self.seen.add(one)
        (self.doubted.discard if self.sure else self.doubted.add)(one)
        return True

    def _stop(self, file: str, at: int) -> None:
        raise Unsure(f"{file}:{self.sources.line(file, at)}")

    def _pattern(self, file: str, opening: int, path: Path) -> None:
        """What `{ app: api, server }` takes out of the value that has the router."""
        code = self.sources.read(file)
        if not path or path[0] == CALL or isinstance(path[0], int):
            self._stop(file, opening)
        for start, end in code.parts(opening):
            named = re.compile(r"(?P<key>[\w$]+)(?:\s*:\s*(?P<name>[\w$]+))?(?=\s*(?:=(?!=)|\Z))").match(code.bare, start, end)
            if not named:
                self._stop(file, start)
            if path[0] in (named["key"], THING):
                self._name(file, named["name"] or named["key"], named.start("name" if named["name"] else "key"), path if path[0] == THING else path[1:])

    def _name(self, file: str, name: str, at: int, path: Path, within: tuple[str, ...] = ()) -> None:
        """All that a program does with a name that is given the value at a place of a file."""
        code = self.sources.read(file)
        if file == self.made.file and not path:
            self.names.add(name)
            self.places.add(at)
        self._mentioned(file, code, name, at, path, within)
        if _holders.exported(code, at) if code.script else any(one.start == at and (one.first, one.last) == _meanings.WHOLE for one in _meanings.mentions(code, name)):
            self._packaged(file, name, path) if code.suffix == ".go" else self._out(file, name, path, within)

    def _mentioned(self, file: str, code: _scanned_code.Code, name: str, at: int | None, path: Path, within: tuple[str, ...] = ()) -> None:
        """All that a file does with a name that is given the value at a place of it, or that another file gives it."""
        bare, given, reached = code.bare, {one.start: one for one in _meanings.mentions(code, name)}, _holders.reached(code, name)
        if reached is None or at is not None and (at not in given or code.script and not any(one.own for one in given.values())):
            self._stop(file, at or 0)  # `app = express()` with no `let app` gives every file that name.
        imports = self.modules.statements(file) if code.suffix != ".go" else ()
        for start in reached.get(-1 if at is None else at, ()):
            end, front, inner = start + len(name), before(code, start), next(code.around(start), None)
            if bare[front - 1:front] == "." and bare[front - 3:front] != "..." or any(one.start <= start < one.end for one in imports):
                continue
            if start in given:
                if given[start].how == "unclear" and not (_meanings.declares(code, start) and NOTHING.match(bare, end)):
                    self._stop(file, start)
                if code.script and _holders.exported(code, start):  # `export let app: Express;`
                    self._out(file, name, path, within)
                continue
            entry = inner is not None and (bare[inner] == "{" and re.compile(r"\s*\??:(?![:=])").match(bare, end) and (bare[front - 1:front] in tuple("{,;") or "\n" in bare[front:start])
                                           or code.python and bare[inner] == "(" and re.compile(r"\s*=(?!=)").match(bare, end))
            if not entry:
                self._follow(file, start, end, path)

    def _member(self, file: str, name: str, path: Path, kind: _go_names.Kind | None = None, owner: Owner | None = Owner()) -> None:
        """Every use of a member of this name but for what is proven to be another. `owner` is the class that gives it the value, None where that can be any."""
        go, sure = file.endswith(".go"), self.sure
        if kind and (kind.package, kind.name) == ("net/http", "Server") or not self._new((file, name, kind, path, owner), 0):
            return
        literal = bool(owner) and owner.name == LITERAL
        if file == self.made.file and not path and not literal:
            self.names.add(name)
        suffixes = (".go",) if go else (".py",) if file.endswith(".py") else (*_route_files.JS, *_module_files.FRAMES)
        near = self.sources.go.folders[PurePosixPath(file).parent.as_posix()] if go and not name[0].isupper() else [file] if literal else self.sources.code
        for other in (one for one in near if one.endswith(suffixes) and name in self.sources.code.get(one, "")):
            code = self.sources.read(other)
            for opening, value in _meanings.picked(code, name) if code.script else ():
                if self.members.reach(file, other, value) and not self._apart(other, value, before(code, code.until(value)), name, owner, sure):
                    self._pattern(other, opening, (name, *path))
            for said in re.finditer(rf"\[\s*([\"'`]){re.escape(name)}\1\s*\]", code.text) if code.script else ():
                if (begins := code.begins(said.end())) < said.start() and self.members.reach(file, other, begins) and not self._apart(other, begins, said.start(), name, owner, sure):
                    self._follow(other, begins, said.end(), path)  # `made["app"]`
            for said in re.finditer(rf",\s*([\"']){re.escape(name)}\1", code.text) if code.python else ():
                if (opening := next(code.around(said.start()), None)) is not None and word(code, opening) == "getattr":
                    self._stop(other, opening)  # `getattr(made, "app")`
            self.looked += len(places := code.words.get(name, ()))
            if self.looked > LOOKED:
                self._stop(other, places[0])
            for start in places:
                front, end, begins = before(code, start), start + len(name), code.begins(start + len(name))
                if other != self.made.file and (other, begins, end, path) in self.hangers.idle:
                    continue
                if word(code, ahead := before(code, begins)) == "new":
                    begins = ahead - len("new")  # `new Shop().app`
                if code.bare[front - 1:front] != "." or code.bare[front - 3:front] == "..." or _meanings.GIVES.match(code.bare, end) or path[:1] != (CALL,) and EMPTY.match(code.bare, end):
                    continue  # It is no member, it gets a value here, or it is a method.
                if not go and self._apart(other, begins, front - 1, name, owner, sure):
                    continue
                on = re.sub(r"\s", "", code.bare[begins:front - 1])
                if on not in ("exports", "module.exports") and not (go and (on in self.sources.go.imports(other) or self.members.apart(kind, self.members.kind(other, begins, front - 1), name))):
                    self._follow(other, begins, end, path)
        self.sure = sure

    def _apart(self, near: str, start: int, end: int, name: str, owner: Owner | None, sure: bool) -> bool:
        """Whether what stands here has its member from another class for certain. If not, what follows is as sure as that it is from the `owner`."""
        whose = self.members.whose(near, start, end, name, owner)
        self.sure = sure and bool(whose)
        return whose is False

    def _packaged(self, file: str, name: str, path: Path) -> None:
        """All that the other files of a project do with a name of a package of Go."""
        folder = PurePosixPath(file).parent.as_posix()
        for other in (one for one in self.sources.code if one.endswith(".go") and one != file and name in self.sources.code[one]):
            code, near = self.sources.read(other), PurePosixPath(other).parent.as_posix() == folder
            for start in code.words.get(name, ()):
                front, end = before(code, start), start + len(name)
                if code.bare[front - 1:front] == ".":
                    begins = code.begins(end)
                    if not near and self.sources.go.package(code.bare[begins:front - 1].strip(), other) == folder:
                        self._follow(other, begins, end, path)
                elif near and not _meanings.near(code, name, start) and not re.compile(r"[ \t]*:(?!=)").match(code.bare, end):
                    self._follow(other, start, end, path)

    def _out(self, file: str, name: str, path: Path, within: tuple[str, ...] = ()) -> None:
        """Go on with what a file hands out under a name: "=" is what `module.exports =` gives. `within` are the modules that `path` leads through."""
        if self._new((file, name, path), 0):
            self.given.append((file, name, path, within))

    def _taken(self, file: str, name: str, path: Path, within: tuple[str, ...]) -> None:
        """All that other files do with what this one hands out."""
        for other in self.modules.takers(file):
            code = self.sources.read(other)
            for one, local in self.modules.taken(other).get(file, ()) if other != file else ():
                if (way := self._way(file, name, path, *one.names[local], other)) is None or (whole := len(way) > len(path)) and file in within:
                    continue  # Two modules that import each other: nobody writes `app.blog.app.blog`.
                through = (*within, file) if whole else within
                if one.exported:
                    self._out(other, local, way, through)
                    continue
                head, *rest = local.split(".")
                place = next((given.start for given in _meanings.mentions(code, head) if one.start <= given.start < one.end), None)
                if place is None:
                    self._stop(other, one.start)
                self._name(other, head, place, (*rest, *way), through)
            if name not in ("default", "=") and any(self.modules.file(star, other) == file for star in self.modules.stars(other)):
                if code.python:
                    self._mentioned(other, code, name, None, path, within)
                self._out(other, name, path, within)
            for found in self.modules.required(other).get(file, ()) if code.script else ():
                if found["how"] == "import" and word(code, before(code, found.start())) != "await":
                    self._stop(other, found.start())
                self._follow(other, found.start(), found.end(), path if name in ("=", "default") else (name, *path))

    def _way(self, file: str, name: str, path: Path, module: str, own: str, near: str) -> Path | None:
        """The path to the router from what a file takes from a module under a name, None where that is something else."""
        if self.modules.file(module, near) != file:
            return (name, *path) if near.endswith(".py") and own and self.modules.file(f"{module}/{own}", near) == file else None
        if own == name or name == "=" and own in ("", "default"):
            return path
        if name == "=":
            return path[1:] if path[:1] == (own,) else None
        return (name, *path) if own in ("", "default") else None
