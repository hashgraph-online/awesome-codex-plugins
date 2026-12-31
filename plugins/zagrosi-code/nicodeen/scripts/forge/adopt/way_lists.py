"""Follow the lists in which Django looks for an address, by their names, to what takes each of them in.

Django begins with `urlpatterns` of the file that the settings name. A list of another name answers only where the project puts it: `include(shop)`,
`urlpatterns += shop`, `i18n_patterns(*shop)`. `Lists` reads the top of a file in its order, as a name can stand for another list further down."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Iterator
import functools
import re
import sys
from typing import NamedTuple

from ..security import constants as _constants
from ..security import meanings as _meanings
from ..security import module_files as _module_files
from ..security import project_code as _project_code
from ..security import python_routes as _python_routes
from ..security import scanned_code as _scanned_code
from .way import Project
from .way_hung import Hangers, Hung, Part
from .way_routers import ROOT, TABLED

TOP = "urlpatterns"
LISTS = re.compile(rf"\b(?:{TOP}\b|include\s*\(|URLRouter\s*\()")
DJANGO = re.compile(r"\b(?:django|channels\.routing)\b")
TRIED = re.compile(r"\bdjango\.test\b")  # Lists of helpers for tests: `@override_settings(ROOT_URLCONF=__name__)`.
GIVES = re.compile(r"(?P<name>[A-Za-z_]\w*)[ \t]*(?:(?::[^=\n]{1,80})?(?P<sign>\+?=)(?!=)[ \t]*(?:\\\n\s*)?|\.[ \t]*(?:append|extend|insert)[ \t]*(?P<open>\())")
BLOCK = re.compile(r"(?:async\s+def|def|class)\b")
ENTRY = re.compile(r"(?:\w+\.)*(?:(?:re_)?path|url)\s*\(")
TAKES = re.compile(r"(?<![\w.])(?<!def )(?:\w+\.)*(?:include|(?P<socket>URLRouter))\s*(?P<open>\()")
REFERS = re.compile(r"(?:\binclude\s*\(\s*\(?\s*|\.\s*)\Z")  # `include(shop)` sees also what is added to that list below, and `other.shop` is another one.
SOCKETS = re.compile(r"\bProtocolTypeRouter\s*\Z")
NAMED = re.compile(r"[A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*")
KNOWN = re.compile(r"(?:\w+\.)*(?:(?P<entries>i18n_patterns|patterns)|format_suffix_patterns|list|tuple)\s*(?P<open>\()")
HOLDS = re.compile(r"(?:(?<!\w)(?:(?:re_)?path|url|include|URLRouter|i18n_patterns|patterns|format_suffix_patterns|list|tuple|append|extend|insert|return|if|else|and|or|in)|(?:\A|[^\w\s)\]]))\s*\Z")  # What stands in front of brackets in which a list or an entry stays what it is.
CHOICE = re.compile(r"(?<![\w.])(?:if|else|for)(?!\w)")
SLASHED = re.compile(r"[rRbBfFuU]{0,2}([\"'])(?:\^?(?P<slash>/)|\^?\$?\1)")  # An address that begins with a slash, or an empty one.
SERVED = re.compile(r"(?:\w+\.)*static(?:files_urlpatterns)?\s*\(")  # Files, and no address of the product's own.
TEXT = re.compile(r"([\"'])[\w.]+\1")
FILE = re.compile(r"(?:\(\s*)?[\"']([\w.]+)[\"'](?:\s*,.*)?", re.DOTALL)  # `include("shop.urls")`, or `include(("shop.urls", "shop"))`
SPELLED = re.compile(r"[\"']((?:\w+\.)*\w+)[\"']")
DEEP = 20  # Expressions within others, and names for others, that are looked at.


class Listed(NamedTuple):
    """What a file gives one of its lists, `shop = […]`, or adds to it: `shop += […]`, `shop.append(path(…))`."""
    name: str
    at: int  # Where the statement begins,
    start: int  # and from where to where goes what it gives.
    end: int
    adds: bool
    depth: int  # How far in it stands. Below an `if` not every run of the program gets there.


class Lists(Hangers):
    """The lists of Django's addresses that a project has, and where each is taken in."""

    def __init__(self, project: Project) -> None:
        super().__init__(project)
        self.joins: dict[str, set[int]] = defaultdict(set)  # Where a file takes in a whole list,
        self.words: dict[str, set[int]] = defaultdict(set)  # and the words that name one there.
        self.sockets: set[tuple[str, int]] = set()  # The lists with which Channels begins.

    def _brings(self, name: str, code: _scanned_code.Code, start: int, end: int) -> Part | None:
        """The routes of what is no list with a name: a router, an app or a function."""
        raise NotImplementedError

    def _foreign(self, name: str, word: str) -> bool:
        """Whether a file takes a name from a package, whose code is not the project's. A file of settings is none, `require("./config.json")`."""
        module, own = self.modules.imports(name).get(re.split(r"\W", word)[0], ("", ""))
        return bool(module) and not module.endswith(".json") and not self.modules.file(module, name) and not (own and self.modules.file(f"{module}/{own}", name))

    # What a file gives its lists

    @functools.cache
    def _values(self, file: str) -> dict[tuple[str, bool], list[Listed]]:
        """What a file gives each name at its top, and what it adds to it, in its order."""
        code, found, within = self.sources.read(file), defaultdict(list), None
        for line, depth in code.margins:
            if within is not None and depth > within:
                continue
            within = depth if BLOCK.match(code.bare, line + depth) else None
            if within is None and (match := GIVES.match(code.bare, line + depth)) and next(code.around(match.start()), None) is None:
                adds = match["sign"] != "="
                for start, end in code.parts(match.start("open"))[-1:] if match["open"] else [(match.end(), code.until(match.end()))]:
                    found[match["name"], adds].append(Listed(match["name"], match.start(), start, end, adds, depth))
        return dict(found)

    @functools.cache
    def _ordered(self, file: str) -> list[Listed]:
        return sorted((one for held in self._values(file).values() for one in held), key=lambda one: one.start)

    def _around(self, file: str, at: int) -> Listed | None:
        """The value of a name around a place."""
        number = bisect_right(held := self._ordered(file), at, key=lambda one: one.start) - 1
        return held[number] if number >= 0 and at < held[number].end else None

    def _bases(self, file: str, name: str, at: int | None = None) -> tuple[list[Listed], bool]:
        """What a name of a file's top stands for at a place, or at the file's end: what it got last, and before that each value which only some runs replace.
        With them stands whether it has one of these in each run."""
        code, found = self.sources.read(file), []
        for one in reversed(self._values(file).get((name, False), ())):
            if at is not None and one.end > at:
                continue
            found.append(one)
            between = code.margins[bisect_right(code.margins, (one.at, sys.maxsize)):bisect_left(code.margins, (at or 0, 0))] if one.depth else ()
            if not one.depth or at is not None and all(depth >= one.depth for _, depth in between):
                return found, True
        return found, False

    @functools.cache
    def _added(self, file: str, name: str) -> dict[int, list[Listed]]:
        """What a file adds to each value of a name, by where that begins."""
        found = defaultdict(list)
        for more in self._values(file).get((name, True), ()):
            for one in self._bases(file, name, more.at)[0]:
                found[one.start].append(more)
        return found

    @functools.cache
    def _heads(self, file: str) -> tuple[list[Listed], dict[int, list[Part]]]:
        """What Django takes from a file: what that gives `urlpatterns`, and what it takes from others for it, by the place of the import."""
        (own, always), brought = self._bases(file, TOP), {}
        if not always and (parts := self._fetched(file, [TOP], DEEP)):
            every = self.modules.statements(file)
            brought[next((one.start for one in every if TOP in one.names), next((one.start for one in every if not one.names), 0))] = parts
        return own or list(self._values(file).get((TOP, True), ())), brought

    # What a name stands for

    def _named(self, file: str, word: str, at: int | None = None, steps: int = DEEP) -> list[Part]:
        """The lists for which a name stands at a place of a file, or at its end: its own, one of another file, or all of a module, `include(shop_urls)`."""
        names = re.split(r"\s*\.\s*", word)
        found, always = self._bases(file, word, at) if len(names) == 1 else ([], False)
        parts = [Part(file, None, one.start, one.end) for one in found] + ([] if always or not steps else self._fetched(file, names, steps))
        full = [one for one in parts if self.sources.read(one.file).bare[one.start:one.end] not in ("[]", "()")] or parts
        return [one._replace(sure=one.sure and len(full) == 1) for one in full]

    def _fetched(self, file: str, names: list[str], steps: int) -> list[Part]:
        """The lists that a file takes from another one, `from shop.urls import orders`, or names there: `shop.urls.orders`."""
        imports = self.modules.imports(file)
        if count := next((count for count in range(len(names), 0, -1) if ".".join(names[:count]) in imports), 0):
            module, own = imports[".".join(names[:count])]
            names = [name for name in (own, *names[count:]) if name]
            while names and self.modules.file(f"{module}/{names[0]}", file):
                module, names = f"{module}/{names[0]}", names[1:]
            return self._theirs(self.modules.file(module, file), names, steps)
        return next((found for star in reversed(self.modules.stars(file)) if len(names) == 1 and (found := self._theirs(self.modules.file(star, file), names, steps))), [])

    def _theirs(self, file: str | None, names: list[str], steps: int) -> list[Part]:
        """The lists that a file has for others under a name, or all that Django takes from it."""
        if not file or len(names) > 1:
            return []
        if names in ([], [TOP]):
            return [Part(file)] if TOP in self.sources.code[file] or self.modules.stars(file) else []
        return self._named(file, names[0], None, steps - 1)

    def _stands(self, file: str, start: int, end: int) -> list[Part]:
        """What gives the whole list that an expression takes in here: other lists, a router or a function."""
        code = self.sources.read(file)
        if not (word := NAMED.match(code.bare, start, end)):  # `include("shop.urls" if SHOP else "blog.urls")`
            there = TEXT.fullmatch(code.text, start, end) and self.modules.file(self.modules.python(code.text[start + 1:end - 1], file), file)
            return [Part(there)] if there else []
        if word.end() == end and not any((one.first, one.last) != _meanings.WHOLE for one in _meanings.near(code, re.split(r"\W", word[0])[0], start)):
            if found := self._named(file, word[0], None if _constants.block_around(code, start)[2] else start):
                return found
        part = self._brings(file, code, start, end)
        return [part] if part else []

    def _put(self, file: str, start: int, end: int, steps: int = DEEP) -> Iterator[tuple[int, int, bool]]:
        """What an expression puts into a list: from where to where each entry goes, and each whole list that it takes in, which the last of the three says."""
        code = self.sources.read(file)
        flat = code.flat(start, end)
        choice = list(CHOICE.finditer(flat))
        if steps and [one[0] for one in choice[:2]] == ["if", "else"]:  # `[…] if settings.DEBUG else []`
            yield from self._put(file, start, start + choice[0].start(), steps - 1)
            yield from self._put(file, start + choice[1].end(), end, steps - 1)
            return
        cuts = [start - 1, *(start + one.start() for one in re.finditer(r"\+", flat)), end]
        for front, last in zip(cuts, cuts[1:]):
            part = code.bare[front + 1:last]
            first, last = front + 1 + len(part) - len(part.lstrip()), front + 1 + len(part.rstrip())
            known = KNOWN.match(code.bare, first, last)
            opening = known.start("open") if known else first
            if not steps or code.closing.get(opening) != last - 1:
                if first < last and not ((word := NAMED.match(code.bare, first, last)) and word[0] in _project_code.NO_NAME):
                    yield first, last, not ENTRY.match(code.bare, first, last)
                continue
            if known:
                yield first, last, False
            spans = code.parts(opening)
            several = code.bare[opening] == "[" or bool(known and known["entries"]) or bool(spans) and bool(ENTRY.match(code.bare, *spans[0]))
            for one in spans if several else spans[:1]:  # The first of `([…], "shop")`, behind which stands the name of an app.
                if not several or code.bare[one[0]] == "*":
                    yield from self._put(file, one[0] + several, one[1], steps - 1)
                else:
                    yield *one, bool(NAMED.fullmatch(code.bare, *one))

    # Where they are taken in

    def _gather(self) -> None:
        """Hang each list where another one or a call takes it in, beginning with what Django takes and with all that `include(…)` is given."""
        todo, seen = [], set()
        for file in [file for file, text in self.sources.code.items() if file.endswith(".py") and LISTS.search(text) and not TRIED.search(text)]:
            code = self.sources.read(file)
            todo += [(file, -1, 0)] if file in self.routers.roots or self._included(file) or (TOP, False) in self._values(file) else []
            for match in TAKES.finditer(code.bare) if DJANGO.search(code.text) or _python_routes.django(code) else ():
                for start, end in code.parts(match.start("open"))[:1]:
                    if FILE.fullmatch(code.text, start, end):
                        continue
                    todo.append((file, start, end))
                    if match["socket"] and not ((outer := next(code.around(match.start()), 0)) and TABLED.search(code.bare, max(0, outer - 20), outer)):  # And not `path("ws/", URLRouter(shop))`
                        self._hang(Part(file, None, start, end), file, match.start("open"), [""])
                        self.joins[file].add(match.start("open"))
                        if any(SOCKETS.search(code.bare, max(0, one - 40), one) for one in code.around(match.start())):
                            self.sockets.add((file, match.start("open")))
        for file, start, end in todo:  # Which grows on the way.
            if (file, start, end) in seen:
                continue
            seen.add((file, start, end))
            code, found = self.sources.read(file), []
            if start < 0:
                own, brought = self._heads(file)
                todo += [(file, value.start, value.end) for value in own]
                found = [(at, at, part) for at, parts in brought.items() for part in parts]
            for first, last, whole in self._put(file, start, end) if start >= 0 else ():
                if whole:
                    word = NAMED.match(code.bare, first, last)
                    self.words[file].update(first + part.start() for part in re.finditer(r"\w+", word[0] if word else ""))
                    parts = self._stands(file, first, last)
                    found += [(first, first, part) for part in parts]
                    if not parts and not SERVED.match(code.bare, first, last):
                        self._lose(file, first)
            if (value := self._around(file, start)) and (value.start, value.end) == (start, end) and not value.adds:
                found += [(start, None, Part(file, None, more.start, more.end)) for more in self._added(file, value.name).get(start, ())
                          if not (served := SERVED.match(code.bare, more.start)) or code.bare[code.end(served.end() - 1) + 1:more.end].strip()]
            for at, given, part in found:
                self._hang(part, file, at, [""], given=given)
                self.joins[file].add(at)
                if part.end == sys.maxsize:
                    todo += [(part.file, -1, 0)] if part.router is None else []
                elif (value := self._around(part.file, part.start)) and value.start == part.start:
                    todo.append((part.file, part.start, part.end))

    def _parted(self, file: str, at: int, part: Part) -> bool:
        """Whether a slash stands between the address of the entry around a place and those that it takes in. Django puts none there: `path("v2", include(…))`."""
        code = self.sources.read(file)
        entry = next(code.around(at), None)  # None where the file ends within it.
        front = "/" if entry is None else self.project.known(_python_routes.django_address(code, *code.parts(entry)[0], True) or "/", file, at)
        return front.endswith(("/", "}")) or self._led(part)

    def _led(self, part: Part, steps: int = DEEP) -> bool:
        """Whether each entry that a call takes in begins with a slash of its own."""
        if part.router or not steps:
            return False
        code, value = self.sources.read(part.file), self._around(part.file, part.start)
        name = TOP if part.end == sys.maxsize else value.name if value and value.start == part.start else ""
        values = [one for adds in (False, True) for one in self._values(part.file).get((name, adds), ())] if name else [part]
        inner = [one for parts in self._heads(part.file)[1].values() for one in parts] if name == TOP else []
        for first, last, whole in (one for value in values for one in self._put(part.file, value.start, value.end)):
            if found := self._stands(part.file, first, last) if whole else []:
                inner += found
            elif whole or (opening := code.bare.find("(", first, last)) >= 0 and (not (front := (takes := code.parts(opening)) and SLASHED.match(code.text, takes[0][0])) or not front["slash"] and TAKES.search(code.bare, first, last)):
                return False
        return all(self._led(one, steps - 1) for one in inner)

    # Whether Django answers there

    def _answers(self, file: str, at: int, held: list[Hung]) -> bool:
        """Whether Django answers for certain at an entry or a list that stands here, once that is so of each call in `held`, which hang it up."""
        if (file, at) in self.sockets:
            return True
        value, (own, brought), whole = self._around(file, at), self._heads(file), not held or held[0].end == sys.maxsize
        if self._handled(file, at, held[0].start if held else 0):
            return False
        if not value and at not in brought:  # It stands in a function, a class or another thing.
            return not whole or not own and not brought and self._begins_there(file)
        if value and not whole and held[0].end - held[0].start < value.end - value.start:
            return True  # `include([…])`
        if value and value not in own:
            return not whole and (value.at < self._copied(file, value.name) if value.adds else self._said(file, value.name, value in self._bases(file, value.name)[0]))
        fronts, others = ({front for front in self.over(file, one) if front.strip("/")} for one in (at, 0))
        return fronts == others and self._begins_there(file)  # `urlpatterns = [path("intranet/", include(urlpatterns))]` below an `if`

    def _handled(self, file: str, at: int, start: int) -> bool:
        """Whether an entry or a list goes through something from a place on of which nobody knows what it makes of it: `wrap([path("shop/", shop)])`."""
        code = self.sources.read(file)
        for opening in code.around(at):
            if opening < start:
                break
            if code.bare[opening] == "{" or code.bare[code.closing[opening] + 1:code.closing[opening] + 2] == "[" or code.bare[opening] == "(" and not HOLDS.search(code.bare, max(0, opening - 60), opening):
                return True
        return False

    @functools.cache
    def _copied(self, file: str, name: str) -> int:
        """Where a file first puts what one of its lists holds into another, `urlpatterns = [*shop]`, which has nothing of what is added to that one below."""
        code = self.sources.read(file)
        places = [at for at in self.words[file].intersection(code.words.get(name, ())) if not REFERS.search(code.bare, max(0, at - 60), at)]
        return min((one.at for at in places if (one := self._around(file, at)) and one.name != name), default=sys.maxsize)

    @functools.cache
    def _begins_there(self, file: str) -> bool:
        """Whether Django begins with a file, or else calls that were read take in all of it."""
        return self._included(file) != (file in self.routers.roots) and self._tabled(file)

    def _included(self, file: str) -> bool:
        """Whether a call takes in all that a file has."""
        return any(one.router is None and not one.start and one.end == sys.maxsize for one in self.hung.get(file, ()))

    @functools.cache
    def _tabled(self, file: str) -> bool:
        """Whether all is known that a project does with a table of Django: calls that were read include it, and nothing else names it but the settings."""
        places = list(self._spelled.get(file, ()))
        for near in self._takers(file):
            code, every = self.sources.read(near), self.modules.statements(near)
            names = {name.partition(".")[0] for _, name in self.modules.taken(near).get(file, ())}
            places += [(near, start) for name in names for start in code.words.get(name, ()) if not any(one.start <= start < one.end for one in every)]
        for near, place in places:
            text = self.sources.code[near]
            read = any(part.file == file and start <= place < self.sources.read(near).until(start) for start, parts in self.followed[near].items() for part in parts)
            if not read and not ROOT.match(text, text.rfind("\n", 0, place) + 1):
                return False
        return not self._heads(file)[0] or self._said(file, TOP, False)

    def _takers(self, file: str) -> list[str]:
        """The files that import something from this one, without helpers for tests."""
        return [near for near in self.modules.takers(file) if not TRIED.search(self.sources.code[near])]

    @functools.cached_property
    def _spelled(self) -> dict[str, list[tuple[str, int]]]:
        """Where a text names a table of Django, `include("shop.urls")`, by the file of the table."""
        found, python = defaultdict(list), {near: text for near, text in self.sources.code.items() if near.endswith(".py")}
        last = {_module_files.MODULE.sub("", near).rpartition("/")[2] for near, text in python.items() if TOP in text}
        for near, text in python.items():
            for match in SPELLED.finditer(text):
                path = match[1].removesuffix(f".{TOP}")
                if path.rpartition(".")[2] in last and ("." in path or "urlconf" in text) and (file := self.modules.file(self.modules.python(path, near), near)):
                    found[file].append((near, match.start()))
        return found

    @functools.cache
    def _said(self, file: str, name: str, outside: bool) -> bool:
        """Whether each place is known that names a list: in its own file, and `outside` in those that take it from there."""
        todo, seen = [(file, name)], {(file, name)}
        while todo:
            near, own = todo.pop()
            if not self._each(near, own):
                return False
            for other in self._takers(near) if outside else ():
                taken = self.modules.taken(other).get(near, ())
                names = {local for one, local in taken if one.names[local][1] == own} | {own for star in self.modules.stars(other) if self.modules.file(star, other) == near}
                if len(names) < len(taken) and not self._each(other, own, "."):
                    return False
                todo += (new := {(other, local) for local in names} - seen)
                seen |= new
        return True

    def _each(self, file: str, name: str, front: str = "") -> bool:
        """Whether each place of a file is known that has this name, or this member of a module: one that gives it a value, takes its list in or imports it."""
        code, known = self.sources.read(file), {one.at for adds in (False, True) for one in self._values(file).get((name, adds), ())} | self.words[file]
        return all(start in known or (code.bare[start - 1:start] == ".") != bool(front) or any(one.start <= start < one.end for one in self.modules.statements(file))
                   for start in code.words.get(name, ()))
