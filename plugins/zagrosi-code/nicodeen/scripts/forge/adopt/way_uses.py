"""Follow a router through a project, to tell whether all is known that the program does with it.

The routes of `app = express()` answer where they say only if nothing hangs it up elsewhere. `Uses` goes from the call that makes a router to each place that
names it: to other names, into the functions that take it, out of those that give it back and into the files that import it. Each step is one that the code
proves. Whatever else a program does with a router ends in `Unsure`, also in a way that nobody thought of, and its routes are marked."""

from __future__ import annotations

import re
import sys

from ..security import addresses as _addresses
from ..security import constants as _constants
from ..security import meanings as _meanings
from ..security import module_files as _module_files
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from ..security import script_names as _script_names
from ..security import script_routes as _script_routes
from ..security.meanings import before, behind
from . import way_handlers as _handlers
from . import way_holders as _holders
from . import way_words as _words
from .way_holders import Holder, word
from .way_hung import Hangers, Part
from .way_members import LITERAL, Owner, classed
from .way_names import CALL, THING, Names, Path
from .way_routers import Made

CALLED = re.compile(r"[ \t]*(?:<[^(){};=]*>[ \t]*)?\(")
MEMBER = re.compile(r"\s*(?:\?\.|!?\.(?!\.))\s*(?P<word>[A-Za-z_$][\w$]*)(?:[ \t]*(?:<[^(){};=]*>[ \t]*)?(?P<open>\())?")
INDEX = re.compile(r"[ \t]*(?:\?\.)?(?P<open>\[)")
CAST = re.compile(r"!(?!=)|\s+(?:as|satisfies)\s+(?:typeof\s+)?[\w$.]+(?:<[^;()=]*?>)?(?:\[\])?|\.\(\s*\*?[\w.]+\s*\)")
GENERIC = re.compile(r"<[^<>(){};]*(?:<[^<>]*>[^<>(){};]*)*>\Z")
COMPARED = re.compile(r"[=!]==?|&&|\?(?![.?:])|(?:instanceof|is|and)\b")
RETURNED = re.compile(r"(?<![\w$.])(?:return|yield)\b")
KEYWORD = re.compile(r"(\w+)\s*=(?!=)\s*")
TEXT = re.compile(r"[rRbBfFuU]{0,2}[\"'`]")
PLAIN = re.compile(r"([\"'`])[^\"'`$]*\1")
CHANGED = re.compile(r"\.\s*(?:url|baseUrl|originalUrl|pathname|URL|Path|RawPath|RequestURI)\s*=(?!=)|\[\s*[\"'](?:PATH_INFO|SCRIPT_NAME|(?:root_|raw_)?path)[\"']\s*\]\s*=(?!=)")
BEGINS = re.compile(r"(?:^|/)(?:(?:index|main|server|app|worker|handler|entry|mod|start|route|\+server)\.\w+|(?:api|functions)/.+)\Z")  # Files with which a host begins that takes what they hand out: `export default app`.
UNLESS = re.compile(r"\bif\s+(?P<setting>\w+(?:\.\w+)+)\s*!=\s*\"\"\s*\{[^{}]*\Z")  # `if setting.SubURL != "" {`: without that setting the address is as the code says.


def callee(code: _scanned_code.Code, opening: int) -> tuple[int, str]:
    """Where what is called with these arguments begins and how it is written, "" where the brackets call nothing."""
    at = before(code, opening)
    if typed := GENERIC.search(code.bare, max(0, at - 200), at):
        at = before(code, typed.start())
    begins = code.begins(at)
    text = re.sub(r"\s", "", code.bare[begins:at])
    return (begins, text) if text in _words.CONTROLS or text and text not in _meanings.OPERANDS | _meanings.OPERANDS_PY | _meanings.OPERANDS_GO else (opening, "")


class Uses(Names):
    """The way of one router through a project. `hung` says whether a call that `Mounts` read hangs it up."""

    def __init__(self, hangers: Hangers, made: Made, hung: bool) -> None:
        super().__init__(hangers, made)
        self.hung, self.keys = hung, {"app"}  # The names under which what a package makes may have the router.
        self.passed: set[tuple[str, int]] = set()
        self.maybe: set[tuple[str, int]] = set()  # Where a call hangs up what may be another one.
        self.used = False  # Whether anything is done with it but giving it routes and hanging it up.

    def know(self) -> set[tuple[str, int]]:
        """Go wherever the router goes, and say which calls that `Mounts` read name it, and where. `Unsure` names a place where the way is not known."""
        if self.made.taken:  # It is what a function takes, and hangs wherever that function is called.
            self._hold(self.made.file, _holders.holding(self.sources.read(self.made.file), self.made.start), (), self.made.start)
            self._name(self.made.file, self.made.name, self.made.start, ())
        else:
            self._follow(self.made.file, self.made.start, self.made.end, ())
        self._walk()
        if doubted := self.maybe - self.passed:  # `shop.app`, of which nobody knows whose `app` that is.
            self._stop(*min(doubted))
        return self.passed

    def _out(self, file: str, name: str, path: Path, within: tuple[str, ...] = ()) -> None:
        self.used = self.used or bool(BEGINS.search(file))
        super()._out(file, name, path, within)

    def _hold(self, file: str, held: list[Holder], path: Path, at: int) -> None:
        """Go on with what has a value now."""
        if not held:
            self._stop(file, at)
        for one in held:
            own = path[1:] if one.asked and path[:1] == (CALL,) else path
            if one.how == "written":
                (self._written if one.within else self._follow)(file, one.start, one.end, (*one.within, *own))
            elif one.how == "out":
                self._out(file, one.name, own)
            elif one.how == "pattern":
                self._pattern(file, one.start, own)
            elif one.how == "name":
                self._name(file, one.name, one.start, own)
            elif one.name in ("ServeHTTP", "__call__"):  # Whatever has this method can be hung up in place of the router.
                if one.name == "__call__" or self.hangers.may_hang(self.sources.go.named(one.kind, file)):
                    self._stop(file, one.start)
            else:
                self._member(file, one.name, own, self.sources.go.named(one.kind, file) if one.kind else None, self.members.owner(file, one.start))

    def _written(self, file: str, start: int, end: int, path: Path) -> None:
        """Go on with an object that is written here and has the value under a name, also as `this` in a function."""
        self._follow(file, start, end, path)
        self._member(file, path[0], path[1:], None, Owner(file, start, end, LITERAL))

    def _around(self, file: str, at: int, path: Path, arrow: int | None = None) -> None:
        """Go on with the function around a place, which gives the value back or stands for it."""
        self._hold(file, _holders.givers(self.sources.read(file), at, arrow), path, at)

    def _goes(self, file: str, start: int, end: int, path: Path) -> None:
        """What is done with one expression that is the router, or that leads to it by a path."""
        code = self.sources.read(file)
        while led := self._behind(file, code, start, end, path):
            end, path = led
            at, after = before(code, start), behind(code, end)
            sign, front = code.bare[at - 1:at], word(code, at)
            if front in ("await", "new"):
                start = at - len(front)
            elif code.suffix == ".go" and sign in ("&", "*"):
                start = at - 1
            elif sign == "(" and code.bare[after:after + 1] == ")" and not callee(code, at - 1)[1]:
                start, end = at - 1, after + 1
            else:
                self._used(file, code, start, end, path)
                return

    def _behind(self, file: str, code: _scanned_code.Code, start: int, end: int, path: Path) -> tuple[int, Path] | None:
        """Where an expression ends with the members and calls behind it that lead on to the router, None where they lead to something else."""
        bare, kind, asked = code.bare, "script" if code.script else code.suffix, (file, start, end, path)
        while True:
            opened, member, index = CALLED.match(bare, end), MEMBER.match(bare, end), INDEX.match(bare, end)
            if not code.python and (cast := CAST.match(bare, end)):
                end = cast.end()
            elif opened:
                close = code.end(opened.end() - 1) + 1
                if path[:1] == (CALL,):
                    end, path = close, path[1:]
                elif not path and self._read(file, code, start, end) or path in ((), (THING,)) and self._asked(file, code, start, opened.end() - 1, path):
                    return None  # `addOrders(app)`, or `app(req, res)`.
                elif path == (THING,):
                    end = close
                else:
                    self._stop(file, end)
            elif index:
                close = code.end(index.start("open")) + 1
                if code.python and not path or path == (THING,) and (said := PLAIN.fullmatch(code.text, index.end(), close - 1)) and said[0][1:-1] not in self.keys:
                    return None  # `app["db"] = db`
                if path == (THING,):
                    end = close
                    continue
                if path or not CALLED.match(bare, close):
                    self._stop(file, end)
                end = code.end(CALLED.match(bare, close).end() - 1) + 1  # `app[method]("/orders", list)`
            elif not member:
                return end, path
            elif path and path[0] != THING:
                if member["word"] in _words.LATER:
                    self._stop(file, end)
                if member["word"] != path[0]:
                    return None
                end, path = member.end("word"), path[1:]
            else:
                name, opening = member["word"], member.start("open")
                spans = code.parts(opening) if opening >= 0 else []
                close, self.used = member.end("word") if opening < 0 else code.end(opening) + 1, self.used or name in _words.BEGUN
                if not spans and (name in _words.KEEPS or name in ("Handler", "ServeHTTP") or path and name in self.keys | self.names):
                    end, path = close, (0,) if name == "BuildMux" else path
                elif path:
                    if self._beside(code, next(code.around(start), None), start):
                        self._stop(file, start)
                    return None  # What a package made of the router has more to it.
                elif name == "basePath" and start != self.made.start and not MEMBER.match(bare, close):
                    self._stop(file, end)  # `const api = app.basePath("/api")` has an address that the routes on it don't show.
                elif (spans or name == "withTypeProvider") and name in _words.SAME[kind] and not (name == "get" and len(spans) == 1 and TEXT.match(bare, spans[0][0])) or name == "basePath" and code.script and len(spans) == 1 and PLAIN.fullmatch(code.text, *spans[0]) or name == "prefix" and code.script and opening in _script_routes.prefixed(code):
                    end = close
                elif kind == ".go" and opening >= 0 and start == self.made.start and file == self.made.file and name in (*_route_files.GO_GROUPS, "Subrouter"):
                    end = close  # `mux.NewRouter().PathPrefix("/api").Subrouter()`: the group is all that anybody has of it.
                elif name in _words.KEEPS or name == "ServeHTTP":
                    if not self._asked(file, code, start, opening, path):
                        self._stop(file, end)
                    return None
                elif (name in _words.OTHER[kind] | _words.SAME[kind] or code.script and name in self.hangers.routers.decorated or kind == ".go" and _meanings.GIVES.match(bare, close)) and not (start == self.made.start and file == self.made.file and spans and name not in ("listen", "Run")):
                    self.hangers.idle.add(asked)
                    return None  # And `engine.RemoveExtraSlash = true` sets a field.
                else:
                    self._stop(file, end)

    def _read(self, file: str, code: _scanned_code.Code, start: int, end: int) -> bool:
        """Whether a call of the function that takes the router was read, and gives it one."""
        name = _holders.WORD.search(code.bare, start, end)
        front = before(code, before(code, name.start()) - 1) if name else end  # Where `.Register(` begins behind `users.New(db)`.
        return self.made.taken and any(one.near == file and one.at in (start, front, before(code, end), code.bare.find("(", end)) and one.start <= self.made.start < one.end
                                       and one.router in self.names for one in self.hangers.hung[self.made.file])

    def _asked(self, file: str, code: _scanned_code.Code, start: int, opening: int, path: Path) -> bool:
        """Whether a call hands the router a request as it came: `app(req, res)`. The function around it stands for the router then."""
        for span in code.parts(opening):
            head = re.compile(r"[\w$]+(?=(?:\.[\w$]+)*\s*\Z)").match(code.bare, *span)
            held = _meanings.near(code, head[0], span[0]) if head else []
            if len(held) != 1 or held[0].how != "bound":
                return False
        self.used = True
        for changed in CHANGED.finditer(code.text):
            setting = UNLESS.search(code.text, max(0, changed.start() - 300), changed.start())
            if not setting or not self.hangers.project.known(f"${{{setting['setting']}}}", file, changed.start()).startswith("$"):
                return False
        self._around(file, start, path)
        return True

    def _beside(self, code: _scanned_code.Code, opening: int | None, at: int) -> bool:
        """Whether an address may stand beside this in the call that is given it."""
        return opening is not None and code.bare[opening] == "(" and any(_addresses.PLACED.search(code.text, *one) for one in code.parts(opening) if not one[0] <= at < one[1])

    def _used(self, file: str, code: _scanned_code.Code, start: int, end: int, path: Path) -> None:
        """What is done with a whole expression."""
        bare, at, after = code.bare, before(code, start), behind(code, end)
        sign, two, front, inner = bare[at - 1:at], bare[at - 2:at], word(code, at), next(code.around(start), None)
        read = self.hangers.followed[file].get(start, [])
        held = any(self._holds(part, bare[start:end], path) for part in read)
        if held and self.hung:
            (self.passed if self.sure else self.maybe).add((file, start))
            return
        if read and not held:
            if path and path != (THING,) and all(part.sure for part in read):
                return  # It hangs up something else that this leads to.
            self._stop(file, start)
        if sign == "!" or two in ("==", "!=") or front in _words.ASKS or COMPARED.match(bare, after):
            return
        returned = [one.end() for one in RETURNED.finditer(bare, bare.rfind("\n", 0, start) + 1, start)]
        if returned and not re.sub(r"[\w$.\s&*()\[\]{}]*,", "", ahead := code.flat(returned[-1], start)).strip():
            several = not code.script and ("," in ahead or bare[after:after + 1] == ",")
            self._around(file, start, (CALL, ahead.count(","), *path) if several else (CALL, *path))
        elif two == "=>":
            self._around(file, start, (CALL, *path), at - 2)
        elif front == "default":
            self._out(file, "default", path)
        elif sign == "=" and bare[at - 2:at - 1] not in tuple("+-*/|&?%^<>") and not (code.python and inner is not None):
            self._assigned(file, code, start, end, path)
        elif inner is not None and bare[inner] == "(":
            self._argument(file, code, inner, start, end, path)
        elif inner is not None and bare[inner] == "{" and not code.python and (re.search(r"[\w\]]\Z", bare[:inner]) if code.suffix == ".go" else inner in _meanings.literal(code, inner + 1)[0]):
            self._entry(file, code, inner, start, path)
        elif not _holders.alone(code, start):
            self._stop(file, start)

    def _holds(self, part: Part, said: str, path: Path) -> bool:
        """Whether what a call hangs up is this router, by its name or as the part of a file in which it is made. Of a class it is the member that is said."""
        if path and (part.router, part.start, part.end) == (None, 0, sys.maxsize) and part.file.endswith(".py"):
            return False  # `include(shop)` takes in the table of a module of Django, and nothing else that this has.
        if part.file != self.made.file or not part.start <= self.made.start < part.end or part.router not in self.names or part.place not in self.places:
            return False
        code, member = self.sources.read(part.file), re.search(r"\.\s*([\w$]+)\Z", said)
        return not (part.router is None and member and classed(code, part.start)) or member[1] in self.names

    def _entry(self, file: str, code: _scanned_code.Code, opening: int, start: int, path: Path) -> None:
        """What an object or a struct has under a name: `{ app, server }`, `&http.Server{Handler: r}`, and what a script exports so."""
        bare, span = code.bare, next((one for one in code.parts(opening) if one[0] <= start < one[1]), None) or self._stop(file, start)  # `{ .x.app }`, half typed
        key = re.compile(r"[\"']?(?P<key>[\w$]+)[\"']?\s*:\s*(?P<value>)").match(code.text, *span)
        own = key["key"] if key else bare[slice(*span)]
        if start != (key.start("value") if key else span[0]) or not key and (code.suffix == ".go" or not re.fullmatch(r"[\w$]+(?:\s+as\s+[\w$]+)?", own)):
            self._stop(file, start)
        if code.suffix == ".go":
            kind = re.compile(r"[\w.\[\]*&]+\Z").search(bare, max(0, opening - 100), opening)[0].lstrip("&*")
            if kind.startswith(("[", "map[")) or not bare[span[0]].isidentifier():
                self._stop(file, start)  # `map[string]http.Handler{"users": users}`: what goes through it can make an address of the word.
            self._member(file, own, path, self.sources.go.named(kind, file))
        elif word(code, before(code, opening)) == "export":  # `export { app as api }`
            self._out(file, own.split()[-1], path)
        else:
            self._written(file, opening, code.closing[opening] + 1, (own, *path))

    # Into functions

    def _argument(self, file: str, code: _scanned_code.Code, opening: int, start: int, end: int, path: Path) -> None:
        """What a call does with the router that it is given."""
        begins, called = callee(code, opening)
        if called in _words.CONTROLS:
            return
        self.used = True
        spans, last = code.parts(opening), re.split(r"\W+", called)[-1]
        if (number := next((at for at, one in enumerate(spans) if one[0] <= start < one[1]), None)) is None:
            self._stop(file, start)
        key = KEYWORD.match(code.bare, *spans[number]) if code.python else None
        if not called or start != (key.end() if key else spans[number][0]) or behind(code, end) < spans[number][1]:
            self._stop(file, start)
        if code.suffix == ".go" and called in ("http.HandlerFunc", "HandlerFunc"):  # The same function, as a type that others take.
            self._follow(file, begins, code.closing[opening] + 1, path)
            return
        if place := self._place(file, code, begins, opening, called):
            there = self.sources.read(place[0])
            if not path and code.suffix == ".go" and _handlers.wraps(there, place[1], number):
                self._follow(file, begins, code.closing[opening] + 1, path)
                return
            self._hold(place[0], _holders.takers(there, place[1], number, key[1] if key else ""), path, place[1])
            if code.python and _script_names.CLASS.match(there.bare, place[1]):  # What it makes can answer in place of the router.
                self._follow(file, begins, code.closing[opening] + 1, (THING,))
            return
        if code.suffix == ".go" and not path and called.rpartition(".")[0] not in ("", *self.sources.go.imports(file)) and (some := self.hangers.methods(last)):
            for part, _ in some:  # `one.Register(r)`, whatever `one` is.
                self._hold(part.file, _holders.takers(self.sources.read(part.file), part.start, number, ""), path, part.start)
            return
        self.keys.update(one for one in (*path, key[1] if key else "") if isinstance(one, str))
        own, placed = self._own(file, code, begins, called), last == "StripPrefix" or self._beside(code, opening, start) or bool(path) and path != (THING,) and bool(_addresses.PLACED.search(code.text, start, end))
        if own and last in self.sources.defined:
            self._stop(file, start)
        if last in _words.STARTS or last in _words.TOLD or last in _words.SERVES and not placed:
            return
        if code.suffix == ".go" and last in _words.HANDLES:
            if len(spans) > 1 and start not in self.hangers.followed[file]:
                self._stop(file, start)  # Of the router on which that is called nothing is known, nor what the pattern lets pass: `r.Handle(pattern, sub)`.
            return
        if placed or own and not (code.suffix == ".go" and last in _words.WRAPS):
            self._stop(file, start)
        self._follow(file, begins, code.closing[opening] + 1, (THING,))

    def _place(self, file: str, code: _scanned_code.Code, begins: int, opening: int, called: str) -> tuple[str, int] | None:
        """Where the project writes the function that is called here."""
        if code.suffix == ".go":
            places = self.sources.go.called(file, opening)
            return places[0] if len(places) == 1 else None
        if required := _module_files.REQUIRED.fullmatch(code.text, begins, before(code, opening)):
            other = self.modules.file(self.modules.script(required["path"], file), file)
            whole = _script_names.WHOLE.search(self.sources.read(other).bare) if other else None
            return (other, whole.end()) if whole else None
        return self.sources.place(called, file, begins) if re.fullmatch(r"[\w$.?!]+", called) else None

    def _own(self, file: str, code: _scanned_code.Code, begins: int, called: str) -> bool:
        """Whether a function may be the project's own. It is not where it comes from a package."""
        head = re.match(r"[\w$]*", called)[0]
        if code.suffix == ".go":
            return head not in self.sources.go.imports(file) or self.sources.go.package(head, file) is not None or bool(_meanings.near(code, head, begins))
        if required := _module_files.REQUIRED.match(code.text, begins):
            return self.modules.script(required["path"], file).startswith("/")
        return not self.modules.imports(file).get(head, ("/", ""))[0] or self.modules.imports(file).get(head, ("/", ""))[0].startswith("/")

    # Where a value goes

    def _assigned(self, file: str, code: _scanned_code.Code, start: int, end: int, path: Path) -> None:
        """`const app = …`, `this.app = …`, `module.exports = …`, `{ app } = …` and `app, err := …`."""
        bare, stop = code.bare, before(code, start) - 1
        if not code.script and (code.suffix == ".go" or "," in code.flat(bare.rfind("\n", 0, start) + 1, stop)):
            targets, number = self._several(file, code, stop, start, path)
            place, path = targets[number], path[1:] if path and isinstance(path[0], int) else path
            if place is None:
                return
        else:
            value = behind(code, stop + 1)
            place = next(((one.start(), one[0]) for one in re.compile(r"[A-Za-z_$][\w$]*").finditer(bare, max(bare.rfind(";", 0, stop), 0, stop - 400), stop) if _constants.value(code, one.end()) == value), None)
            if place is None and (close := before(code, stop) - 1) in code.opening and bare[close] == "}":
                self._pattern(file, code.opening[close], path)
                return
            if place is None and word(code, before(code, stop)) == "export":  # `export = app`
                self._out(file, "=", path)
                return
            if place is None:
                self._stop(file, start)
        at, name = place
        front, inner = before(code, at), next(code.around(at), None)
        whole = code.begins(at + len(name)) if bare[front - 1:front] == "." else at
        if whole != at:
            holder = re.sub(r"\s", "", bare[whole:front - 1])
            if holder in ("global", "globalThis"):  # Every file has that then, by its name alone.
                self._stop(file, at)
            if code.script and (holder in ("exports", "module.exports") or (holder, name) == ("module", "exports")):
                self._out(file, "=" if holder == "module" else name, path)
            else:
                self._member(file, name, path, self.members.kind(file, whole, front - 1), self.members.owner(file, at, holder))
        elif code.script and inner is not None and bare[inner] == "{" and _meanings.CLASSED.search(bare, max(0, inner - 300), inner) or code.python and _constants.block_around(code, at)[2].startswith("class"):
            self._member(file, name, path, None, self.members.owner(file, at))
        else:
            self._name(file, name, at, path)
        if bare[before(code, whole) - 1:before(code, whole)] == "=":  # `const app = module.exports = express()`
            self._follow(file, whole, end, path)

    def _several(self, file: str, code: _scanned_code.Code, stop: int, start: int, path: Path) -> tuple[list[tuple[int, str] | None], int]:
        """The names in front of `=` or `:=`, each with its place, None for `_`, and the number of the one that gets this value."""
        front = re.compile(r"(?:.*[;{])?\s*(?:\b(?:if|for|switch|case|var|const)\b\s*)?").match(code.bare, code.bare.rfind("\n", 0, stop) + 1, stop).end()
        targets: list[tuple[int, str] | None] = []
        for one in code.bare[front:stop].rstrip(":").split(","):
            named = re.compile(r"\s*\*?(?:\w+\s*\.\s*)*(?P<name>\w+)(?:\s+[\w.*\[\]]+)?\s*\Z").match(one)
            if not named:
                self._stop(file, start)
            targets.append(None if named["name"] == "_" else (front + named.start("name"), named["name"]))
            front += len(one) + 1
        number = path[0] if path and isinstance(path[0], int) else code.flat(stop + 1, start).count(",")
        if number >= len(targets):
            self._stop(file, start)
        return targets, number

