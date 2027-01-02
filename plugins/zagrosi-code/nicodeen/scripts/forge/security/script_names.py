"""Follow a name of a script or of Python to the function or class that it stands for, as far as the project's own files prove it.

Each step takes a form that is known for certain: an import and what the other file hands out, an entry of an object, a member of a class, what one `return`
gives, the type of a parameter. Every other form ends in `Unsure`, and whoever asked says that the code was not found. A function of the same name elsewhere,
or the first of two values, is never taken for the one that is meant: what it checks says nothing about that one."""

from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
import functools
import re
import sys

from . import constants as _constants
from . import held_members as _held_members
from . import meanings as _meanings
from .held_members import BLANK, FUNCTION, KIND, WORD, gives_back
from .meanings import NoFunction, Unsure
from .module_files import IMPORTED, ModuleFiles
from .python_views import GIVES, SET, VIEW
from .scanned_code import Code

Place = tuple[str, int]  # A file and where in it.
STEPS = 16  # From file to file, and from a name to what it is given.
SELF = frozenset({"this", "self", "cls"})
PLAIN = re.compile(r"(?:[rRbBfFuU]{0,2}(?P<quote>\"\"\"|'''|[\"'`])[^\"'`]*(?P=quote)|/[^/\n]+/\w*|-?\d[\w.]*|(?:true|false|null|undefined|nil|None|True|False)\b)\s*;?\s*\Z")
WHOLE = re.compile(r"\bexport\s+default\s+|\bmodule\.exports\s*=(?!=)\s*")
EXPORTS = re.compile(r"(?<![\w$.])(?:export\s+(?:(?P<function>(?:async\s+)?function\b\s*\*?\s*(?P<named>[\w$]+))|(?:const|let|var|(?:abstract\s+)?class)\s+(?P<name>[\w$]+)|(?P<default>default)\b(?:\s+(?:async\s+)?(?:function|class)\s+(?P<its>[\w$]+))?"
                     r"|(?P<taken>const\s*)?(?P<list>\{))|(?:module\.)?exports\.(?P<common>[\w$]+)\s*=(?!=)|(?:exports\s*=\s*)?module\.exports\s*(?:=\s*exports\s*)?(?P<whole>=)(?!=))")
HANDS = re.compile(r"(?<![\w$.])(?:module\s*\.\s*)?exports\b(?!\s*(?:\.\s*[\w$]+(?!\s*(?:[-+*/|&?]{1,2}=|\+\+))|=(?!=)))|[(,]\s*module\s*[,)]")  # Any other way in which a file hands something out: `Object.assign(module.exports, …)`.
FROM = re.compile(r"\s*from\b")
ALSO = re.compile(r"(?<![\w$.])([\w$]+)\s*=\s*(?:exports\s*=\s*)?module\s*\.\s*exports\s*=\s*(?:exports\s*=\s*)?\Z")
FRONT = re.compile(r"(?<![\w$.])[A-Za-z_$][\w$]*(?:\s*[?!]?\.\s*[\w$]+)*\s*[?!]?\Z")  # What stands in front of `.list = open`.
_TYPED = r"[^<>=]++|=>|=(?!>)"
TYPES = rf"<(?:{_TYPED}|<(?:{_TYPED}|<(?:{_TYPED}|<(?:{_TYPED})*+>)*+>)*+>)*+>"  # `<T extends Record<string, unknown>>`
CLASS = re.compile(rf"(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\b\s*(?!extends\b)(?P<name>[\w$]*)\s*(?:(?:{TYPES}|\[(?:[^\[\]]++|\[(?:[^\[\]]++|\[[^\[\]]*+\])*+\])*+\])\s*)?"
                   r"(?:\((?P<bases>[^)]*)\)|extends\s+(?P<base>[\w$.]+))?")
HEAD = re.compile(rf"\s*(?:{TYPES}\s*)?(?:implements\b|[{{:])")  # What follows `CLASS` where that has read all that a class extends, and not in `extends mixed(Shop)`.
NAMED = re.compile(r"(?:await\s+)?(?P<new>new\s+)?(?P<word>[A-Za-z_$][\w$]*(?:\s*[?!]?\.\s*[A-Za-z_$][\w$]*)*)\s*(?:<[^()]*>\s*)?(?P<open>\()?")
TYPE = re.compile(r"\s*(?:!|(?:as|satisfies)\b[^;,()]*)?\s*;?\s*\Z")  # What can follow a value of TypeScript and changes nothing: `as const`.
BEGINS = re.compile(r"(?:\basync\s+)?\b(?:class|def|function\s*\*?|const|let|var)\s*\Z")  # What stands in front of a name that is declared.
ALL = re.compile(r"^__all__\s*(?::[^=\n]+)?=\s*[\[(](?P<names>[^\])]*)[\])][ \t]*$", re.MULTILINE)
RENAMED = re.compile(r"\bas\s+(\w+)")
BASED = re.compile(r"\bextends\s+([\w$.]+(?:\s*\((?:[^()]|\([^()]*\))*\))?)|^[ \t]*class\s+\w+\s*(?:\[[^\]\n]*\]\s*)?\(((?:[^()]|\([^()]*\))*)\)"
                   r"|(?<![\w.])type\(\s*[^,()]+,\s*\(([^()]*)\)", re.MULTILINE)  # What one extends, also `mixed(Orders)` and `type("Demo", (Orders,), {…})`.


class ScriptNames:
    """The names of a project's scripts and Python files. `read` gives a file's code."""

    def __init__(self, modules: ModuleFiles, read: Callable[[str], Code]) -> None:
        self.modules, self.read = modules, read

    def place(self, words: list[str], near: str, member: bool = False, at: int | None = None) -> Place:
        """Where the function or class is written that a file calls so at a place of it, or at its top. A `member` is one of the class around the place, as in
        `this.list`."""
        return self._sure(self._member(near, words, at, STEPS) if member else self._name(near, words, at, STEPS), words)

    def exported(self, file: str, name: str) -> Place:
        """Where the function or class is written that a script gives others under a name."""
        return self._sure(self._out(file, name, [], STEPS), [name])

    @staticmethod
    def _sure(found: Place | None, words: list[str]) -> Place:
        if not found:
            raise Unsure(".".join(words))
        return found

    def _name(self, file: str, words: list[str], at: int | None, steps: int) -> Place | None:
        """What a name, and what follows it, stands for at a place of a file or at its top. None where the file has nothing of that name."""
        code, (name, *rest) = self.read(file), words
        if steps <= 0:
            raise Unsure(name)
        given = _meanings.meaning(code, name, at)
        behind = given.start if given and next(code.margins[at][1] for at in (bisect_right(code.margins, (given.start, sys.maxsize)) - 1,)) == 0 else 0  # Under an `if` it may give nothing.
        starred = self._starred(file, name, rest, behind, steps - 1) if code.python and (not given or (given.first, given.last) == _meanings.WHOLE) else None
        if given and starred:
            raise Unsure(name)
        if not given:
            return starred
        if rest:
            self._steady(file, name, given.start, rest)
        if given.how == "imported":
            dotted = next((cut for cut in range(len(words), 1, -1) if ".".join(words[:cut]) in self.modules.imports(file)), 1)  # `import shop.admin.views`
            source = self.modules.imports(file)[".".join(words[:dotted])] if dotted > 1 else self.modules.imported(file, name, given.start)
            if not source:
                raise Unsure(name)
            whole = re.compile(r"\s*=\s*require\b").match(code.bare, given.end)  # `import orders = require("./orders")`
            return self._from(source[0], "require" if whole else source[1], words[dotted:], file, steps - 1)
        if given.how == "taken" and (value := _meanings.taken_from(code, given.start)):
            return self._value(file, value[0], code.until(value[0]), [value[1], *rest], steps - 1)
        begins = found.start() if (found := BEGINS.search(code.bare, max(0, given.start - 40), given.start)) else given.start
        if given.how == "declared":
            return self._of(file, begins, rest, steps - 1) if rest else (file, begins)
        if given.how == "assigned" and (start := _constants.value(code, given.end)) is not None:
            return self._value(file, start, code.until(start), rest, steps - 1, begins)
        if rest and (kind := KIND.match(code.bare, given.end)):
            return self._typed(file, kind["kind"], given.start, rest, steps - 1)
        raise Unsure(name)

    @functools.cache
    def _changes(self, file: str, name: str, given: int, typed: bool) -> tuple[set[tuple[str, ...]], set[tuple[str, ...]]]:
        return _held_members.changes(self.read(file), name, given, typed)

    def _steady(self, file: str, name: str, given: int, rest: list[str], typed: bool = False) -> None:
        """Raise `Unsure` where a file does something with an object, or with a class, that can give it another value under these names."""
        gives, passes = self._changes(file, name, given, typed)
        if any(rest[:len(one)] == list(one) for one in gives) or any(len(one) < len(rest) and rest[:len(one)] == list(one) for one in passes):
            raise Unsure(".".join((name, *rest)))

    def _member(self, file: str, words: list[str], at: int | None, steps: int) -> Place | None:
        """What `this.list` or `self.orders.list` stands for at a place: what the class or the object around it has under these names."""
        code = self.read(file)
        if at is None:
            return None
        if not words:  # `this.me = this`: which object that is, nobody says here.
            raise Unsure("this")
        if code.python:
            start, _, header = _constants.holder_around(code, at)
            return self._held(file, start + len(BLANK.match(code.bare, start)[0]), words, steps) if header else None
        for opening in (one for one in code.around(at) if code.bare[one] == "{"):
            if held := _meanings.CLASSED.search(code.bare, max(0, opening - 300), opening):
                return self._held(file, held.start(), words, steps)
            above = next((one for one in code.around(opening) if code.bare[one] == "{"), None)
            whose = above is not None and (_meanings.CLASSED.search(code.bare, max(0, above - 300), above) or _constants.VALUE.search(code.bare, max(0, above - 40), above))
            if _constants.VALUE.search(code.bare, max(0, opening - 40), opening) and words[0] in code.entries(opening):
                return self._entry(file, opening, words, steps)
            if not whose and not re.search(r"=>\s*\Z", code.bare[max(0, opening - 40):opening]) and re.search(r"\bfunction\b[^{};]*\Z", code.bare[max(0, opening - 200):opening]):
                break  # Which has a `this` of its own.
        raise Unsure(words[0])

    @functools.cached_property
    def extended(self) -> set[str]:
        """The names of the classes that another one of the project extends, and which that can change."""
        found: set[str] = set()
        renamed = {word for file, text in self.modules.code.items() if file.endswith(".py") for word in RENAMED.findall(text)}  # No other name of Python can come from another one.
        for file in self.modules.code:
            for match in BASED.finditer(self.modules.code[file]) if file.endswith((".py", *_constants.SCRIPTS)) else ():
                for word in WORD.findall(match[1] or match[2] or match[3] or ""):
                    found.update((word, self.origin(file, word)[1]) if word in renamed or not file.endswith(".py") else (word,))  # `import { Orders as Base }`
        return found

    def _typed(self, file: str, kind: str, at: int, words: list[str], steps: int) -> Place | None:
        """What a value of a type has under these names, where the type is a class that no other one extends."""
        there = self._sure(self._name(file, [kind], at, steps - 1), [kind])
        return self._held(*there, words, steps - 1)

    def _held(self, file: str, at: int, words: list[str], steps: int, exact: bool = False) -> Place | None:
        """What a class has under these names, None where it certainly has nothing of the first. It is `exact` where nothing else can be meant than this class, as
        in `new Orders()`, and not one that extends it."""
        code, (name, *rest) = self.read(file), words
        own = CLASS.match(code.bare, at)
        if steps <= 0 or not own or not exact and (not own["name"] or own["name"] in self.extended):
            raise Unsure(name)
        begins = at if code.python else _held_members.body_of(code, own.end())
        if begins is None:
            raise Unsure(name)
        end, odd = self._class(file, at, begins)
        given = _held_members.members(code, begins, end, name)
        if odd or code.script and re.compile(rf"([\"'`]){re.escape(name)}\1").search(code.text, begins, end):  # `"list"(req, res) {`, `defineProperty(this, "list", …)`
            raise Unsure(name)
        if own["name"]:
            for held in ([name], ["prototype", name]):
                self._steady(file, own["name"], own.start("name"), held, True)
        if values := [one for one in given if one[0] not in ("kind", "given")]:
            how, start = values[0]
            if len(values) > 1 or how == "method" and rest or how == "" or any(one[0] == "given" for one in given):
                raise Unsure(name)
            return (file, start) if how == "method" else self._value(file, start, code.until(start), rest, steps - 1)
        if given:
            kind = KIND.match(code.bare, given[0][1])
            if len(given) > 1 or not kind or not rest:
                raise Unsure(name)
            return self._typed(file, kind["kind"], at, rest, steps - 1)
        bases = [base for base in self._bases(own)
                 if name not in (*VIEW, *SET) or name in GIVES.get(base.rpartition(".")[2], (name,)) or not self.outside(file, base.partition(".")[0], at)]
        for base in bases:
            above = self._sure(self._name(file, base.split("."), at, steps - 1), [base])
            if found := self._held(*above, words, steps - 1, True):
                if len(bases) > 1 and any(self._holds(file, other, words, at, steps - 1) != found for other in bases if other != base):
                    raise Unsure(name)
                return found
        return None

    @staticmethod
    def _bases(own: re.Match[str]) -> list[str]:
        """What a class extends."""
        named = [own["base"]] if own["base"] else [re.sub(r"\[.*", "", part).strip() for part in (own["bases"] or "").split(",")]
        return [base for base in named if base and "=" not in base and base not in ("object", "ABC", "abc.ABC")]

    @functools.cache
    def _class(self, file: str, at: int, begins: int) -> tuple[int, bool]:
        """Where a class ends, and whether something in it can give it a member of any name."""
        code = self.read(file)
        end = _meanings.python_block(code, code.bare.rfind("\n", 0, at) + 1, at) if code.python else code.closing[begins]
        return end, bool(_held_members.ANYTHING.search(code.bare, begins, min(end, len(code.bare))))

    def _holds(self, file: str, base: str, words: list[str], at: int, steps: int) -> Place | None:
        """What another of several classes that one extends has under these names."""
        above = self._sure(self._name(file, base.split("."), at, steps - 1), [base])
        return self._held(*above, words, steps - 1, True)

    def _of(self, file: str, at: int, words: list[str], steps: int) -> Place | None:
        """What stands under these names in a class, `Orders.list`."""
        if CLASS.match(self.read(file).bare, at):
            return self._held(file, at, words, steps, True)
        raise Unsure(words[0])

    def _given(self, file: str, at: int, words: list[str], steps: int) -> Place | None:
        """What a call of the function or class that stands here gives under these names: `makeOrders(db).list`."""
        code = self.read(file)
        if CLASS.match(code.bare, at):
            return self._held(file, at, words, steps, True)
        if len(spans := gives_back(code, at)) != 1:
            raise Unsure(words[0])
        return self._value(file, *spans[0], words, steps - 1)

    def _value(self, file: str, start: int, end: int, rest: list[str], steps: int, begins: int | None = None) -> Place | None:
        """What an expression stands for, or what it has under the names that follow it. `begins` says where the name in front of it is declared."""
        code, own = self.read(file), (file, start if begins is None else begins)
        bare, name = code.bare, rest[0] if rest else ""
        if steps <= 0:
            raise Unsure(name)
        if FUNCTION.match(bare, start, end) or CLASS.match(bare, start, end):
            if rest and CLASS.match(bare, start, end):
                return self._held(file, start, rest, steps - 1, True)
            if rest:
                raise Unsure(name)
            return own
        if not rest and (PLAIN.match(bare, start, end) or bare[start:start + 1] == "{" and TYPE.match(bare, code.end(start) + 1, end)):
            raise NoFunction(name)
        if bare[start:start + 1] in ("{", "["):
            if not TYPE.match(bare, code.end(start) + 1, end) or rest and (code.python or bare[start] == "[") or not rest and bare[start] == "{":
                raise Unsure(name)
            return self._entry(file, start, rest, steps - 1) if rest else own
        named = NAMED.match(bare, start, end)
        if not named:
            raise Unsure(name)
        words, opening = WORD.findall(named["word"]), named.start("open")
        member = words[0] in SELF
        if not named["open"]:
            if named["new"] or not TYPE.match(bare, named.end("word"), end):
                raise Unsure(name)
            follow = self._member if member else self._name
            return follow(file, [*words[member:], *rest], start, steps - 1)
        spans, close = code.parts(opening), code.end(opening)
        if words[-1] in ("require", "import") and len(words) == 1 and len(spans) == 1 and bare[spans[0][0]] in "\"'`":
            after = re.compile(r"\s*\.\s*([\w$]+)").match(bare, close + 1, end)
            if not TYPE.match(bare, after.end() if after else close + 1, end):
                raise Unsure(name)
            module = self.modules.script(code.text[slice(*spans[0])].strip("\"'`"), file)
            return self._from(module, "" if words[-1] == "import" else "require", [*([after[1]] if after else []), *rest], file, steps - 1)
        if not TYPE.match(bare, close + 1, end):
            raise Unsure(name)
        if words[-1] == "bind" and len(words) > 1 + member and not named["new"]:
            follow = self._member if member else self._name
            return follow(file, [*words[member:-1], *rest], start, steps - 1)
        if not rest:
            return own  # `wrap(list)`: what stands there says what comes first and what answers.
        if words == ["Object", "freeze"] and len(spans) == 1:
            return self._value(file, *spans[0], rest, steps - 1)
        if member:
            raise Unsure(name)
        there = self._sure(self._name(file, words, start, steps - 1), words)
        if named["new"] and not CLASS.match(self.read(there[0]).bare, there[1]):
            raise Unsure(name)
        return self._given(*there, rest, steps - 1)

    def _entry(self, file: str, opening: int, words: list[str], steps: int) -> Place | None:
        """What an object has under a name, None where it certainly has nothing of it."""
        code, (name, *rest), found, spread = self.read(file), words, [], []
        for number, (start, end) in enumerate(code.parts(opening)):
            key = re.compile(r"(?P<async>async\s+)?[\"']?(?P<name>[\w$]+)[\"']?\s*(?P<sign>[:(]|\Z)").match(code.text, start, end)
            if code.bare.startswith("...", start):
                spread.append((number, start + 3, end))
            elif not key:
                raise Unsure(name)  # `[name]: …`, `get list() {`
            elif key["name"] == name:
                found.append((number, start, key.end() if key["sign"] == ":" else start, end))
        if len(found) > 1 or found and any(one[0] > found[0][0] for one in spread) or not found and len(spread) > 1:
            raise Unsure(name)
        if not found:
            return self._value(file, *spread[0][1:], words, steps - 1) if spread else None
        _, start, value, end = found[0]
        value = BLANK.match(code.bare, value).end()
        if value == start and end - start > len(name):  # `list(req, res) {`
            if rest:
                raise Unsure(name)
            return file, start
        return self._value(file, value, end, rest, steps - 1) if value != start else self._name(file, words, start, steps - 1)

    @functools.cache
    def inherits(self, file: str, at: int, name: str) -> bool:
        """Whether the class of Python that stands here has a method from another one of the project, also where nobody can tell from which."""
        try:
            found = self._held(file, at, [name], STEPS, True)
        except Unsure:
            return self._writes(file, at, name)
        return bool(found) and not (found[0] == file and at < found[1] < self._class(file, at, at)[0])

    def _writes(self, file: str, at: int, name: str, steps: int = STEPS) -> bool:
        """Whether one of the project's classes that the class of Python here extends writes something under this name."""
        return any(above and (_held_members.members(self.read(above[0]), above[1], self._class(*above, above[1])[0], name) or self._writes(*above, name, steps - 1))
                   for _, above in self._above(file, at, steps))

    def _above(self, file: str, at: int, steps: int) -> Iterator[tuple[str, Place | None]]:
        """What the class of Python here extends, and where each class of the project among them stands."""
        for base in self._bases(CLASS.match(self.read(file).bare, at)):
            try:
                above = None if self.outside(file, base.partition(".")[0], at) else self._sure(self._name(file, base.split("."), at, steps), [base])
            except Unsure:
                above = None
            yield base, above if above and steps and CLASS.match(self.read(above[0]).bare, above[1]) else None

    @functools.cache
    def ready_made(self, file: str, at: int, steps: int = STEPS) -> tuple[str, ...]:
        """The classes of packages that the class of Python here extends, also through others of the project, and those of which nobody can tell what they are."""
        found = [one for base, above in self._above(file, at, steps) for one in (self.ready_made(*above, steps - 1) if above else [base.rpartition(".")[2]])]
        return tuple(dict.fromkeys(found))

    def outside(self, file: str, name: str, at: int | None) -> bool:
        """Whether a name certainly comes from a package at a place of a file."""
        code = self.read(file)
        try:
            given = _meanings.meaning(code, name, at) if code.script or code.python else None
        except Unsure:
            return False
        source = self.modules.imported(file, name, given.start) if given and given.how == "imported" else None
        return bool(source) and not source[0].startswith("/")

    def origin(self, file: str, name: str) -> tuple[str, str]:
        """The file in which a name that this one uses is given its value, and what it is called there."""
        for _ in range(STEPS):
            module, own = self.modules.imports(file).get(name, ("", ""))
            if not own or not (other := self.modules.file(module, file)):
                break
            file, name = next(((one, given) for one in self._handing(other) if (given := self._gives(one, own))), (other, own))
        return file, name

    @functools.cache
    def _handing(self, file: str) -> list[str]:
        """A file and all whose names it hands on as if they were its own."""
        found = [file]
        for one in found:
            found += dict.fromkeys(other for star in self.modules.stars(one) if (other := self.modules.file(star, one)) and other not in found)
        return found

    def _gives(self, file: str, name: str) -> str:
        """What a file itself calls what it hands out under a name, or nothing where it has none of that name."""
        code = self.read(file)
        if code.python:
            return name if any((one.first, one.last) == _meanings.WHOLE for one in _meanings.mentions(code, name)) else ""
        handed = self._handed(file)
        if spans := handed.get(name) or (handed.get("=") if name == "default" else ()):
            named = NAMED.match(code.bare, *spans[0][:2])
            return named["word"] if named and named["word"].isidentifier() and not named["open"] else name
        if (whole := handed.get("=")) and code.bare[whole[0][0]:whole[0][0] + 1] == "{" and (entry := code.entries(whole[0][0]).get(name)):
            named = NAMED.match(code.bare, *entry) if entry[0] < entry[1] else None
            return named["word"] if named and named["word"].isidentifier() and not named["open"] else name
        return name if name in self.modules.exported(file) else ""

    def _from(self, module: str, own: str, rest: list[str], near: str, steps: int) -> Place | None:
        """What another module has under a name, and under the names that follow it: "" is the module itself, "default" what a script hands out as a whole."""
        name = own or (rest[0] if rest else module)
        if steps <= 0:
            raise Unsure(name)
        file = self.modules.file(module, near)
        if near.endswith(".py"):
            inner = self.modules.file(f"{module}/{own}", near) if own else None  # `from shop import orders`
            found = self._out(file, own, rest, steps - 1) if file and own and file != near else None
            if found or not inner:
                return found if own else self._out(self._sure((file, 0) if file else None, [name])[0], name, rest[1:], steps - 1) if rest else None
            return self._out(inner, rest[0], rest[1:], steps - 1) if rest else None
        if not file:
            raise Unsure(name)
        if own == "require":
            own = "default" if self._handed(file).get("=") else ""
            if not own and not rest:
                raise Unsure(name)
        return self._out(file, own, rest, steps - 1) if own else self._out(file, rest[0], rest[1:], steps - 1) if rest else None

    def _out(self, file: str, name: str, rest: list[str], steps: int, further: bool = True) -> Place | None:
        """What a file gives others under a name, None where it certainly gives nothing of that name. `further` also what it hands on of others as a whole."""
        if steps <= 0 or any(self.set_elsewhere(file, word) for word in (name, *rest)):
            raise Unsure(name)
        code = self.read(file)
        if code.python:
            return self._name(file, [name, *rest], None, steps - 1)
        handed, handed_on = self._handed(file), self.modules.exported(file).get(name)
        given, whole = handed.get(name, []), handed.get("=", [])
        if self._hands(file) or len(given) + bool(handed_on) > 1 or len(whole) > 1 or whole and given:
            raise Unsure(name)
        if given:
            start, end, top = given[0]
            return self._name(file, [code.bare[start:end], *rest], None, steps - 1) if top else self._value(file, start, end, rest, steps - 1)
        if handed_on:
            return self._from(*handed_on, rest, file, steps - 1)
        if whole:
            words = rest if name == "default" else [name, *rest]
            if words and (also := ALSO.search(code.bare, max(0, whole[0][0] - 200), whole[0][0])):  # `const orders = module.exports = { list };`
                self._steady(file, also[1], also.start(1), words)
            return self._value(file, *whole[0][:2], words, steps - 1)
        if name == "default":  # `import orders from "./orders"` can also give what the file hands out with `exports.list = …`.
            return self._out(file, rest[0], rest[1:], steps - 1) if rest and rest[0] in handed and "exports." in code.bare else None
        found = {place for other in self._handing(file)[1:] if (place := self._out(other, name, rest, steps - 1, False))} if further else set()
        if len(found) > 1:
            raise Unsure(name)
        return found.pop() if found else None

    def set_elsewhere(self, file: str, name: str) -> bool:
        """Whether a file of the project gives a member of this name another value in something that this file hands out: `orders.list = open`."""
        return file in self._set(name)

    @functools.cache
    def _set(self, name: str) -> set[str]:
        """The files that hand out something in which a member of this name is given another value."""
        found: set[str] = set()
        taken: dict[str, set[str]] = defaultdict(set)  # The files from which it is taken there, with those that do so.
        for other, at in self.modules.given.get(name, ()):
            bare = self.read(other).bare
            front = WORD.findall((FRONT.search(bare, max(0, at - 200), at) or [""])[0]) if bare[at] == "." else []
            if front[:1] in (["exports"], ["module"]) and front not in (["exports"], ["module", "exports"]):
                found.add(other)
            for cut in range(len(front), 0, -1):
                module, _ = self.modules.imports(other).get(".".join(front[:cut]), ("", ""))
                if there := self.modules.file(module, other) if module else None:
                    taken[there].add(other)
                    found.update({self.origin(other, front[0])[0]} - {other})
        for there, others in taken.items():
            found.update(one for one in self._handing(there) if others != {one})
        return found

    @functools.cache
    def _hands(self, file: str) -> bool:
        """Whether a script hands out something in a way that `_handed` does not read."""
        return bool(HANDS.search(self.read(file).bare))

    def _starred(self, file: str, name: str, rest: list[str], behind: int, steps: int) -> Place | None:
        """What a file of Python takes under a name with a `from shop.views import *` behind a place."""
        found = set()
        for star in self.modules.stars(file, behind):
            other = self.modules.file(star, file)
            if not other or steps <= 0:
                raise Unsure(name)
            text = self.read(other).text
            listed = ALL.search(text)
            if "__all__" in text and (not listed or text.count("__all__") > 1):
                raise Unsure(name)
            if re.search(rf"[\"']{re.escape(name)}[\"']", listed["names"]) if listed else not name.startswith("_"):
                found.add(self._name(other, [name, *rest], None, steps - 1))
        found.discard(None)
        if len(found) > 1:
            raise Unsure(name)
        return found.pop() if found else None

    @functools.cache
    def _handed(self, file: str) -> Mapping[str, list[tuple[int, int, bool]]]:
        """Where a script says what it hands out, by its name there, and whether a name of its top stands there: `export function add`, `exports.add = wrap(add)`
        and `export { addUser as add }`. "default" is what `export default` gives, "=" what `module.exports =` does."""
        code, found = self.read(file), defaultdict(list)
        for match in EXPORTS.finditer(code.bare):
            if match["list"]:
                opening = match.start("list")
                for start, end in code.parts(opening) if not FROM.match(code.bare, code.end(opening) + 1) else ():
                    if one := IMPORTED.match(code.bare, start, end):
                        found[one["alias"] or one["name"]].append((*one.span("alias" if match["taken"] and one["alias"] else "name"), True))
            elif name := match["named"] or match["name"] or match["its"]:
                found["default" if match["its"] else name] = [(*match.span("named" if match["named"] else "name" if match["name"] else "its"), True)]
            else:
                start = BLANK.match(code.bare, match.end("default") if match["default"] else match.end()).end()
                found["default" if match["default"] else "=" if match["whole"] else match["common"]].append((start, code.until(start), False))
        return found


def made_there(code: Code, at: int) -> tuple[int, int] | None:
    """From where to where the call or the list goes that makes what is written here, `const list = wrap(show)`. None where that is a function or a class."""
    bare = code.bare
    if not (code.script or code.python) or FUNCTION.match(bare, at) or CLASS.match(bare, at) or re.compile(r"\s*(?:@|(?:async\s+)?def\b)").match(bare, at):
        return None
    named = re.compile(r"\s*(?:export\s+)?(?:(?:const|let|var)\s+)?[\w$]+").match(bare, at)
    given = _constants.value(code, named.end()) if named else None
    if FUNCTION.match(bare, start := at if given is None else given) or CLASS.match(bare, start):
        return None
    call = NAMED.match(bare, start)
    if given is None and call and call["open"] and bare[_meanings.behind(code, code.end(call.start("open")) + 1):][:1] in ("{", ":"):
        return None  # A method, `list(req, res) {`.
    return start, code.until(start)
