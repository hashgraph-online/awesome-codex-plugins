"""Follow a router of Rust, or a function that answers, to the calls that hang it up or to the server that has it.

`Uses` does this for the other languages. Here a router goes from call to call of a chain, into a variable, out of the function that gives it back and into
one that takes it. Whatever else is done with it, or with the name of such a function, ends in `Unsure`."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
import functools
import re
import sys

from ..security import constants as _constants
from ..security import meanings as _meanings
from ..security import project_code as _project_code
from ..security import scanned_code as _scanned_code
from ..security.meanings import before, behind
from .way_holders import word
from .way_uses import Path, Uses

LINK = re.compile(r"\s*(?:\.\s*(?P<name>\w+)\s*(?:::\s*<[^()]*>\s*)?(?P<open>\()|\.\s*await\b|\?)")
CALLS = re.compile(r"(?P<link>\.\s*)?(?P<name>\w+)\s*(?P<macro>!\s*)?\Z")
FRONT = re.compile(r"(?:\w+\s*::\s*)*\Z")
SAME = frozenset(("route route_service nest nest_service merge layer route_layer with_state fallback fallback_service method_not_allowed_fallback into_make_service into_make_service_with_connect_info into_service "
                  "service wrap wrap_fn app_data configure default_service guard name to mount attach manage register get post put patch delete head options trace any on unwrap expect clone").split())  # What gives the router back.
JOINS = frozenset("route service merge append extend to get post put patch delete head options trace any on fallback fallback_service".split())  # What puts something into the router on which it stands, under no address but its own.
TOPS = re.compile(r"(?:\w+::)*(?:App::new|[rR]ocket::(?:build|custom|ignite))\s*\(")  # What a server has, and nothing else can hang up.
PLAIN = re.compile(r"(?:\w+::)*(?:(?:Router|Vec)::(?:new|default)|web::(?:resource|route|get|post|put|patch|delete|head|method|to)|get|post|put|patch|delete|head|options|trace|any|on|(?:routes|vec)!)\s*(?P<open>[(\[])")
GIVES = re.compile(r"fn\s+\w+[^{};]*->\s*(?:\w+::)*Router\b")  # Such a function gives a router that begins with no address.
SCOPE = re.compile(r"(?:\w+::)*web::scope\s*(?P<open>\()")
GIVEN = re.compile(r"(?:(?<!\w)let\s+(?:mut\s+)?(?P<name>\w+)\s*(?::[^=;{}]*)?|[;{}]\s*(?P<again>\w+)\s*)=\s*\Z")  # `let app = …` and `app = …`
FUNCTION = re.compile(r"(?<!\w)fn\s+(?P<name>\w+)[^{};]*\Z")
MARKED = re.compile(r"\s*(?:#\[[^\n]*\s*)+[^;{}]*?(?P<fn>\bfn\s+(?P<name>\w+))")
TAKES = re.compile(r"(?:mut\s+)?(?P<name>\w+)\s*:(?!:)")
METHOD = re.compile(r"fn\s+\w+\s*(?:<[^(){};]*>\s*)?\(\s*(?:&\s*(?:'\w+\s+)?)?(?:mut\s+)?self\b")
PATTERN = re.compile(r"\b(?:let\b[^=;]*|for\b(?:(?!\bin\b)[^={};])*)\Z")  # `let (router, api) = …`
OPTIONAL = ("Ok", "Some")


def _begins(code: _scanned_code.Code, at: int) -> int:
    """Where the expression begins whose last name ends here, with its path: `orders::routes`."""
    at = code.begins(at)
    return FRONT.search(code.bare, max(0, at - 200), at).start()


@functools.cache
def named(sources: _project_code.Sources, name: str) -> dict[tuple[str, int] | str, list[tuple[str, int]]]:
    """Where a project names each function of Rust that is called so, by the place where that is written, under "." as a method of something, and under "?" where
    it is not known which is meant."""
    found, names = defaultdict(list), [name]
    for name, file in ((name, file) for name in names for file, text in sources.code.items() if file.endswith(".rs") and name in text):
        code = sources.read(file)
        for start in code.words.get(name, ()):
            begins, end = FRONT.search(code.bare, max(0, start - 200), start).start(), start + len(name)
            front, words = before(code, begins), re.findall(r"\w+", code.bare[begins:end])
            if re.compile(r"\s*(?:::?|!(?!=))").match(code.bare, end) or word(code, front) == "fn" or code.bare[front - 2:front] == "#[":
                continue  # A module, a field, a macro, where it is written, or `#[delete("/<id>")]` above a function of that name.
            used, held = _meanings.USES.search(code.bare, max(0, start - 2000), start), _meanings.near(code, name, start) if len(words) == 1 else []
            if code.bare[front - 1:front] == ".":
                found["."].append((file, start))
            elif used and (renamed := re.compile(r"\s+as\s+(\w+)").match(code.bare, end)):
                names += [renamed[1]] if renamed[1] not in names else []  # Two files may give each other's names back.
            elif not used and not any(one.how not in ("imported", "declared") for one in held) and not PATTERN.search(code.bare, max(0, front - 200), front):
                places = sources.rust.places(words, file, start)
                if places or sources.rust.own(words, file) or len(words) > 1 and re.search(rf"\b(?:fn\s+\w+|impl|trait\s+\w+)\s*<[^(){{}};]*\b{words[0]}\b", code.bare):  # `T::routes()`
                    found[places[0] if len(places) == 1 else "?"].append((file, start))
    return found


def _plain(sources: _project_code.Sources, file: str, start: int) -> int | None:
    """Where the call ends that makes a router or a list here which begins with no address of its own, None where none does."""
    code = sources.read(file)
    if plain := PLAIN.match(code.bare, start):
        return code.end(plain.start("open")) + 1
    called = re.compile(r"(?:\w+\s*::\s*)*\w+(?=\s*(\())").match(code.bare, start)
    place = sources.place(called[0], file, start) if called else None
    return code.end(called.start(1)) + 1 if place and GIVES.match(sources.read(place[0]).bare, place[1]) else None


def _typed(code: _scanned_code.Code, one: _meanings.Given) -> str:
    """The type of what a function takes, as it stands behind the name."""
    return code.flat(one.end, next((end for opening in code.around(one.start) for first, end in code.parts(opening) if first <= one.start < end), one.end))


@functools.cache
def _given(sources: _project_code.Sources, file: str, name: str) -> tuple[dict[int, _meanings.Given], list[tuple[int, int]]]:
    """What gives a name something in a file, by its place, and from where to where each new `let` hides what had the name before."""
    found = _meanings.mentions(sources.read(file), name)
    return {one.start: one for one in found}, sorted((one.first, one.last) for one in found if one.own and not one.kept)


@functools.cache
def _begun(sources: _project_code.Sources, file: str, name: str) -> dict[int, tuple[bool, bool]]:
    """Of each place that gives a variable something: whether that is the router which the program serves, and whether it begins with no address of its own.
    `let routes = routes.nest(…)` goes on with the router that it hides."""
    code, again = sources.read(file), re.compile(rf"{name}\s*\.")
    found: dict[int, tuple[bool, bool]] = {}
    for one in sorted(_meanings.mentions(code, name), key=lambda one: (one.own and one.how == "assigned", one.start)):
        kind = _typed(code, one) if one.how == "bound" else ""
        value = _constants.value(code, one.end) if one.how == "assigned" else None
        served = bool(re.search(r"\bRocket\b", kind) or value is not None and TOPS.match(code.bare, value))
        on = value is not None and bool(again.match(code.bare, value))
        hidden = [found.get(other.start, (False, False)) for other in _meanings.near(code, name, value) if other.how != "declared"] if on and one.own else []
        known = served or on or bool(re.search(r"\bRouter\b", kind)) or value is not None and _plain(sources, file, value) is not None
        found[one.start] = served or any(top for top, _ in hidden), known and all(plain for _, plain in hidden)
    return found


class RustUses(Uses):
    """The way of what answers at a place of Rust code: a call of a chain that adds a route or hangs up a router, or a function under an attribute."""

    served = False

    def know(self) -> set[tuple[str, int]]:
        """Go wherever the router goes, up to the calls that `Mounts` read and that hang it up, or to the server. It has to be one of both."""
        file, at = self.made.file, self.made.start
        code, self.ways = self.sources.read(file), {(file, at)}
        self.within = [(file, *_meanings.function_around(code, at))]  # The functions whose routes the calls that were read hang up as they stand in them.
        self.read: set[tuple[str, str, int]] = set()  # The variables of which all uses were followed.
        if scope := SCOPE.match(code.bare, at + 1):
            self._follow(file, at + 1, code.end(scope.start("open")) + 1, ())
        elif code.bare[at] == "(" and (called := CALLS.search(code.bare, max(0, at - 80), at)):
            (self._chain if called["link"] else self._call)(file, code, called, at)
        elif marked := MARKED.match(code.bare, at):
            self.within = []
            self._function(file, marked["name"], marked.start("fn"))
        else:
            self._stop(file, at)
        self._walk()
        if bool(self.passed) == self.served:
            self._stop(file, at)
        return self.passed

    def _call(self, file: str, code: _scanned_code.Code, called: re.Match[str], opening: int) -> None:
        self._follow(file, _begins(code, called.end("name")), code.end(opening) + 1, ())

    def _chain(self, file: str, code: _scanned_code.Code, called: re.Match[str], opening: int) -> None:
        """Go on with the router on which a call stands."""
        start = _begins(code, called.end("name"))
        if called["name"] == "mount" or TOPS.match(code.bare, start):  # Rocket has no router below another.
            self.served = True
        elif SCOPE.match(code.bare, start) and self.hangers.followed[file].get(start):
            self.passed.add((file, start))
        elif plain := _plain(self.sources, file, start):
            self._follow(file, start, plain, ())
        elif variable := re.compile(r"\w+(?=\s*\.)").match(code.bare, start):
            self._variable(file, code, variable[0], start)
        else:
            self._stop(file, start)

    def _variable(self, file: str, code: _scanned_code.Code, name: str, start: int) -> None:
        """Go on with a router that a variable holds, if that begins with no address of its own."""
        held = [one for one in _meanings.near(code, name, start) if one.how != "declared"]  # A variable hides the function of its name.
        if len(held) == 1 and held[0].how == "bound" and re.search(r"\bServiceConfig\b", _typed(code, held[0])):
            if around := FUNCTION.search(code.bare, max(0, held[0].first - 300), held[0].first):
                self._function(file, around["name"], around.start())
                return
        begun = [_begun(self.sources, file, name)[one.start] for one in held]
        if not begun or not all(plain for _, plain in begun):
            self._stop(file, start)
        elif any(served for served, _ in begun):
            self.served = True
        else:
            self._follow(file, start, start + len(name), ())

    def _goes(self, file: str, start: int, end: int, path: Path) -> None:
        """What is done with one expression that is the router."""
        code = self.sources.read(file)
        bare = code.bare
        self.ways.add((file, start))
        while link := LINK.match(bare, end):
            if link["name"] and link["name"] not in SAME:
                self._stop(file, end)
            end = code.end(link.start("open")) + 1 if link["open"] else link.end()
        while lent := re.compile(r"&\s*(?:mut\s+)?\Z").search(bare, max(0, start - 20), start):  # `routes.append(&mut orders)`
            start = lent.start()
        at, after, inner = before(code, start), behind(code, end), next(code.around(start), None)
        returned, alone = word(code, at) == "return", bare[at - 1:at] in tuple("{;}")
        if given := GIVEN.search(bare, max(0, at - 200), start):
            self._local(file, code, given["name"] or given["again"], given.start("name" if given["name"] else "again"))
        elif inner is not None and bare[inner] in "([":
            self._argument(file, code, inner, start, end, path)
        elif returned or bare[after:after + 1] == "}" and alone:
            for opening in code.around(start):
                if made := FUNCTION.search(bare, max(0, opening - 400), opening):
                    self._function(file, made["name"], made.start())
                    return
                if not returned or bare[before(code, opening) - 1] == "|" or word(code, before(code, opening)) in ("async", "move"):
                    break
            self._stop(file, start)
        elif bare[after:after + 1] != ";" or not alone:
            self._stop(file, start)

    def _local(self, file: str, code: _scanned_code.Code, name: str, at: int) -> None:
        """All that a function does with a variable."""
        given, lets = _given(self.sources, file, name)
        if at not in given:  # A line that somebody still types.
            self._stop(file, at)
        first, last = max(given[at][3:5], _meanings.function_around(code, at))
        if (file, name, first) in self.read:  # `app = app.route(…)` goes on with the variable that it had been.
            return
        self.read.add((file, name, first))
        hidden = []  # Where a new `let` of this name hides it.
        for begins, ends in lets[bisect_right(lets, (given[at].first, sys.maxsize)):]:
            if begins < last <= ends:
                last = begins
            if begins >= last:
                break
            hidden.append((begins, ends))
        words = code.words.get(name, [])
        for start in words[bisect_left(words, first):bisect_left(words, last)]:
            front, end = before(code, start), start + len(name)
            if start != at and code.bare[front - 1:front] != "." and code.bare[front - 2:front] != "::" and not re.compile(r"\s*::?").match(code.bare, end):
                if start in given and given[start].how == "unclear":
                    self._stop(file, start)
                if start not in given and not any(begins <= start < ends for begins, ends in hidden):
                    self._follow(file, start, end, ())

    def _argument(self, file: str, code: _scanned_code.Code, opening: int, start: int, end: int, path: Path) -> None:
        """What a call does with the router that it is given."""
        bare, called = code.bare, CALLS.search(code.bare, max(0, opening - 80), opening)
        spans = code.parts(opening)
        number = next((at for at, one in enumerate(spans) if one[0] == start and one[1] <= end), None)
        if not called or number is None:
            self._stop(file, start)
        parts = self.hangers.followed[file].get(start, ())
        if any(part.file == near and part.start <= place < part.end for part in parts for near, place in self.ways) and not SCOPE.match(bare, start):
            self.passed.add((file, start))
        elif called["name"] == "serve":
            self.served = True
        elif called["macro"] and called["name"] == "routes" or not called["link"] and called["name"] in OPTIONAL:
            self.within += [(file, *_meanings.function_around(code, opening))] if called["macro"] else []
            self._call(file, code, called, opening)
        elif called["link"] and called["name"] in JOINS and any(near == file and first <= start <= last for near, first, last in self.within):
            self._chain(file, code, called, opening)
        elif not called["link"] and (place := self.sources.place(bare[_begins(code, called.end("name")):called.end("name")], file, start)):
            there = self.sources.read(place[0])
            takes = there.parts(there.bare.find("(", place[1]))
            if number >= len(takes) or not (taken := TAKES.match(there.bare, *takes[number])):
                self._stop(*place)
            self._local(place[0], there, taken["name"], taken.start("name"))
        else:
            self._stop(file, start)

    def _function(self, file: str, name: str, at: int) -> None:
        """All that a program does with a function that gives the router back, adds to one that it takes, or answers."""
        places, method = named(self.sources, name), METHOD.match(self.sources.read(file).bare, at)
        for other, start in places.get("?", ()):
            self._stop(other, start)
        for other, start in [*places.get((file, at), ()), *(places.get(".", ()) if method else ())]:
            code = self.sources.read(other)
            end = re.compile(r"\w+").match(code.bare, start).end()  # `use orders::router as build;` gives it another name.
            called, begins = re.compile(r"\s*(?P<open>\()").match(code.bare, end), _begins(code, end)
            read = self.hangers.followed[other].get(begins, ())
            if method and not read:
                self._stop(other, start)
            if not method or any(part.file == file and part.start <= at < part.end for part in read):
                self._follow(other, begins, code.end(called.start("open")) + 1 if called else end, ())
