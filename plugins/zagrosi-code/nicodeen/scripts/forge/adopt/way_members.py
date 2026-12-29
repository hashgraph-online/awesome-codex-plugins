"""Tell whose a member is, for most names are used for many things: a router that a file keeps as `app` is met again in `made.app` and `const { app } = made`.

What a package or the language gives is none of the project's. Nor does anything come from one file to another where none brings in both, at whatever remove:
these are of two programs, as a server and the pages beside it."""

from __future__ import annotations

import functools
import re
from typing import NamedTuple

from ..security import constants as _constants
from ..security import go_names as _go_names
from ..security import held_members as _held_members
from ..security import meanings as _meanings
from ..security import module_files as _module_files
from ..security import script_names as _script_names
from ..security.meanings import Unsure, before, behind
from ..security.project_code import Sources
from ..security.scanned_code import Code
from .way_routers import given

HEAD = re.compile(r"(?:[\s(]|\b(?:await|new)\b){0,40}(?P<name>[A-Za-z_$][\w$]*)")
DATA = re.compile(r"\.(?:json5?|ya?ml|toml|s?css|sass|less|svg|graphql|gql|txt|md|html?)\Z")
OPEN = frozenset("this self super arguments function async class yield typeof import require".split())  # What says nothing of where a value comes from.
MARK = re.compile(r"@[\w.]+\s*(?P<open>\()?")
CALLED = re.compile(r"\bclass\s+([\w$]+)")
SAID = re.compile(r"(?P<new>new\s+)?(?P<word>[A-Za-z_$][\w$]*(?:\s*[?!]?\.\s*[A-Za-z_$][\w$]*)*)\s*(?:<[^<>(){};]*>\s*)?(?P<open>\()?")
FUNCTION = re.compile(r"\bfunction\b[^{};]*\Z")
OBJECT = re.compile(r"(?:(?<!=)[=(\[,?:&|]|(?<![\w$.])(?:return|default|yield|throw|in|of))\Z")  # What stands in front of an object that is written there,
KEEPS = re.compile(rf"{OBJECT.pattern}|(?:=>|[;{{]|(?<![\w$.])(?:else|try|finally|do|catch))\Z")  # or of any brace behind which `this` is the same.
CONTROL = re.compile(r"(?<![\w$.])(?:if|for|for\s+await|while|switch|catch)\Z")
GETTER = re.compile(r"(?<![\w$.])get\s+\Z")  # What it gives back is followed out of it like that of a function.
NOTHING = re.compile(r"(?:null|undefined|None|void)\b")
SELF = re.compile(r"this\b(?!\s*[?!]?[.\[(])")
LITERAL = "{"  # The name of no class: an object that is written there.


class Owner(NamedTuple):
    """The class whose member something is, or the place in Go where its type has that."""
    file: str = ""
    start: int = -1
    end: int = -1
    name: str = ""


def classed(code: Code, at: int) -> bool:
    """Whether a class begins here, also one with marks above it."""
    while mark := MARK.match(code.bare, at):
        at = behind(code, code.end(mark.start("open")) + 1 if mark["open"] else mark.end())
    return bool(_script_names.CLASS.match(code.bare, at))


class Members:
    """The members of a project's classes and objects."""

    def __init__(self, sources: Sources) -> None:
        self.sources, self.modules = sources, sources.modules

    def reach(self, file: str, near: str, at: int) -> bool:
        """Whether what begins at a place of a script may have come there from a file."""
        return bool(self.whence(near, at)) and near in self.modules.program(file)

    def whence(self, near: str, at: int, steps: int = 4) -> str:
        """The file that gives what begins at a place of a script, the asking one where nobody knows, and "" for a package, the language or a file of data."""
        code = self.sources.read(near)
        if not steps or not (named := HEAD.match(code.bare, at)):
            return near
        name, begins = named["name"], named.start("name")
        if required := _module_files.REQUIRED.match(code.text, begins):
            return self._module(self.modules.script(required["path"], near), near)
        how, _, end = given(code, name, begins)
        if how == "assigned" and (value := _constants.value(code, end)) is not None:
            return self.whence(near, value, steps - 1)
        if how in ("", "imported") and (taken := self.modules.imports(near).get(name)):
            return self._module(taken[0], near)
        return near if how or name in OPEN or name in self.sources.defined else ""

    def _module(self, module: str, near: str) -> str:
        return self.modules.file(module, near) or ("" if DATA.search(module) or not _module_files.ALIAS.match(module) else near)

    @functools.cache
    def owner(self, file: str, at: int, said: str = "this") -> Owner | None:
        """The class whose member gets a value at a place, None where something else gets it: `made.app = app`."""
        code = self.sources.read(file)
        if code.suffix == ".go":
            return Owner(file, at if said == "this" else -1)
        start, end, header = _constants.holder_around(code, at)
        return Owner(file, start, end, ["", *CALLED.findall(header)][-1]) if said in ("this", "self", "cls") else None

    def told(self, file: str, name: str, at: int) -> tuple[str, int, int]:
        """How and where the class around a place says what a member of it is: with a "value", or with a type that is "bound" to the name. "" where it does neither,
        or more than once."""
        code, one = self.sources.read(file), self.owner(file, at)
        if not one or not one.name:
            return given(code, f"this.{name}", at)
        held = self._held(one, name)
        told = [one for one in held if one[0] != "kind"] or held
        how, place = told[0] if len(told) == 1 else ("", 0)
        return {"value": "value", "kind": "bound", "given": "bound"}.get(how, ""), place, place

    def whose(self, near: str, start: int, end: int, name: str, owner: Owner | None) -> bool | None:
        """Whether what stands here is proven to have this member from its `owner`, or from another class, which extends none of the project. None where it is
        neither. Of `this` the owner has to extend none either, for it can be more than the class around it, and only that can be an object that is written there."""
        one = self._giver(near, start, end, name) if owner else None
        if owner and owner.name == LITERAL:
            return None if not one and self._this(near, start, end) else False
        if not one:
            return None
        code, extended = self.sources.read(near), self.sources.scripts.extended
        itself = code.bare[start:end].strip() in ("this", "self")
        if one[:2] == owner[:2]:
            return self._gives(one, name) == 1 and not (itself and one.name in extended) or None
        return None if itself and (not owner.name or self._extends(owner) or code.python and {one.name, owner.name} & extended) else False

    def _this(self, near: str, start: int, end: int) -> bool:
        """Whether `this` stands here, or a name for it: `const self = this;`."""
        code = self.sources.read(near)
        named = re.compile(r"\s*(?P<name>[\w$]+)\s*\Z").match(code.bare, start, end)
        how, _, after = given(code, named["name"], named.start("name")) if named else ("", 0, 0)
        value = _constants.value(code, after) if how == "assigned" else start
        return value is not None and bool(SELF.match(code.bare, value) if how == "assigned" else named and named["name"] == "this")

    @functools.cache
    def _giver(self, near: str, start: int, end: int, name: str) -> Owner | None:
        """The class that gives what stands here its member of a name: `new Shop(db)`, `this`, `this.shop`. None where that isn't certain."""
        code = self.sources.read(near)
        if not (code.script or code.python) or code.bare[start - 1:start] == "#":  # `this.#shop.app` is no `shop.app`.
            return None
        end = before(code, end)
        while code.bare[end - 1] in "?!":
            end -= 1
        while code.bare.startswith("(", start) and code.end(start) + 1 == end:
            start, end = start + 1, end - 1
        said = SAID.match(code.bare, start, end)
        if not said or (code.end(said.start("open")) + 1 if said["open"] else said.end()) != end:
            return None
        words = re.split(r"\s*[?!]?\.\s*", said["word"])
        member = words[0] in ("this", "self")
        if code.script and words[0] == "self":  # A name like any other.
            return None
        try:
            if said["open"]:
                one = self._class(*self.sources.scripts.place(words, near, at=start)) if said["new"] or code.python and not member else None
            elif member and len(words) == 1:
                one = self._around(near, start)
            else:
                if code.python:  # Where a type only says what something should be.
                    self.sources.scripts.place(words[member:], near, member, start)
                one = self._itself(near, words, member, start) or self._has(name, *self.sources.scripts.place([*words[member:], name], near, member, start))
        except Unsure:
            return None
        return one if one and self._gives(one, name) and not self._extends(one) else None

    def _itself(self, near: str, words: list[str], member: bool, at: int) -> Owner | None:
        """The class that a name stands for, whose own members are asked, `Shop.routes`, or of which it has an object: `const shop = new Shop(db)`."""
        try:
            file, start = self.sources.scripts.place(words, near, member, at)
            code = self.sources.read(file)
            if one := self._class(file, start):
                return one
            named = _held_members.NAMED.match(code.bare, start)
            value = _constants.value(code, named.end()) if named else None
            made = SAID.match(code.bare, start if value is None else value)
            return self._class(*self.sources.scripts.place(re.split(r"\s*\.\s*", made["word"]), file, at=made.start())) if made and made["open"] and (made["new"] or code.python) else None
        except Unsure:
            return None

    def _has(self, name: str, file: str, at: int) -> Owner | None:
        """The class that has under this name itself what stands at a place, and doesn't give it to another one alone: `this.app = inner.admin`."""
        one = self.owner(file, at)
        return one if one and one.name and self.sources.scripts.place([one.name, name], file, at=one.start) == (file, at) else None

    def _around(self, near: str, at: int) -> Owner | None:
        """The class of which `this` at a place is an object, None where it can be that of a function or of an object written there."""
        code, one = self.sources.read(near), self.owner(near, at)
        if not one or not one.name or code.python:
            return one if one and one.name else None
        *inner, method = [opening for opening in code.around(at) if opening >= one.start and code.bare[opening] == "{"] or [one.start]
        return None if FUNCTION.search(code.bare, max(0, method - 300), method) or not all(self._keeps(code, opening) for opening in inner) else one

    @staticmethod
    def _keeps(code: Code, opening: int) -> bool:
        """Whether `this` certainly is behind a brace what it is in front of that: in `if (live) {`, in `() => {` and in an object, but not in what that has."""
        at = before(code, opening)
        if KEEPS.search(code.bare, max(0, at - 20), at):
            return True
        named = before(code, code.opening[at - 1]) if at - 1 in code.opening and code.bare[at - 1] == ")" else 0
        around = before(code, next(code.around(opening), 0))
        return bool(CONTROL.search(code.bare, max(0, named - 20), named)) and not OBJECT.search(code.bare, max(0, around - 20), around)

    def _class(self, file: str, at: int) -> Owner | None:
        """The class that begins here."""
        code = self.sources.read(file)
        if not (own := _script_names.CLASS.match(code.bare, at)):
            return None
        if code.python:
            line = code.bare.rfind("\n", 0, at) + 1
            return Owner(file, line, _meanings.python_block(code, line, at), own["name"])
        opening = _held_members.body_of(code, own.end())
        return None if opening is None else Owner(file, opening + 1, code.closing[opening], own["name"])

    def _held(self, one: Owner, name: str) -> list[tuple[str, int]]:
        code = self.sources.read(one.file)
        return _held_members.members(code, one.start - (not code.python), min(one.end, len(code.bare)), name)

    @functools.cache
    def _gives(self, one: Owner, name: str) -> int:
        """In how many places a class gives a member a value itself, 0 where it leaves that to others, as `class Holder { server; }` and `constructor(private app: Hono)` do."""
        code = self.sources.read(one.file)
        held = [("method" if not how and GETTER.search(code.bare, max(0, at - 20), at) else how, at) for how, at in self._held(one, name)]
        if any(how not in ("value", "method", "kind") for how, _ in held) or _held_members.ANYTHING.search(code.bare, one.start, min(one.end, len(code.bare))):
            return 0
        return sum(how == "method" or how == "value" and not NOTHING.match(code.bare, at) for how, at in held)

    @functools.cache
    def _extends(self, one: Owner) -> bool:
        """Whether a class extends something that isn't read to come from a package, and may have its member from there."""
        code = self.sources.read(one.file)
        begins = one.start + len(_held_members.BLANK.match(code.bare, one.start)[0]) if code.python else max(0, one.start - 400)
        own = next((found for found in _script_names.CLASS.finditer(code.bare, begins, one.end if code.python else one.start)
                    if (found.start() == begins if code.python else _held_members.body_of(code, found.end()) == one.start - 1)), None)
        if not own or not _script_names.HEAD.match(code.bare, own.end()):
            return True
        bases = [own["base"]] if own["base"] else [base for part in re.sub(r"\[[^\[\]]*\]", "", own["bases"] or "").split(",") if (base := part.strip()) and "=" not in base]
        return not all(re.fullmatch(r"[\w$.]+", base) and self._foreign(one.file, base.partition(".")[0], own.start()) for base in bases)

    def _foreign(self, file: str, name: str, at: int) -> bool:
        """Whether a name certainly stands for something of a package or of the language."""
        how, start, _ = given(self.sources.read(file), name, at)
        if not how:
            return name not in self.sources.defined and name not in ("globalThis", "global", "window")  # Which hold what the project puts there.
        module, _ = (self.modules.imported(file, name, start) or self.modules.imports(file).get(name) if how == "imported" else None) or ("/", "")
        return not module.startswith("/") and not self._module(module, file)

    def kind(self, file: str, start: int, end: int) -> _go_names.Kind | None:
        """The type in Go of what stands here and has a member."""
        try:
            return self.sources.go.valued(file, start, end) if file.endswith(".go") else None
        except Unsure:
            return None

    def apart(self, kind: _go_names.Kind | None, there: _go_names.Kind | None, name: str) -> bool:
        """Whether the project proves that a member of this name belongs to another type of Go."""
        go = self.sources.go
        return bool(kind and there and there != kind) and (not there.own or bool(go.functions(there.package).get((there.name, name)))
                                                           or bool(re.search(rf"^\s*(?:\w+\s*,\s*)*{name}\b", go.structs(there.package).get(there.name, ("", ""))[1], re.MULTILINE)))
