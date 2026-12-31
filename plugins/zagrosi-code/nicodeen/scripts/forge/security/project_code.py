"""The project's own code for the security scan: its files apart from tests, where each function is written, and what a named handler does."""

from __future__ import annotations

import functools
import os
import posixpath
import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..changes import whose_files as _whose_files
from ..core import recognize_tests as _recognize_tests
from ..core import tool_files as _tool_files
from ..plan import evidence as _evidence
from .addresses import NOTHING, addresses
from .caller_checks import HELD, OPTIONAL, SETTINGS
from .constants import value
from . import held_members as _held_members
from . import meanings as _meanings
from .go_names import GoNames
from .meanings import NoFunction, Unsure
from .module_files import ModuleFiles
from .route_files import OWN_TEST, is_addressed, makes_routes, settings_of
from .running_names import SAME, Running, running, weight
from .rust_paths import CRATE, RustPaths
from .scanned_code import Answer, Code, first_mark, short_code, written
from .script_names import CLASS, EXPORTS, SELF, ScriptNames, made_there

READ = _integrity.CODE_SUFFIXES | {".vue", ".svelte", ".astro", ".html", ".rules", ".toml", ".yml", ".yaml"}
TESTS = re.compile(r"\b(?:describe|it|test|expect|suite|beforeEach|supertest|pytest|unittest)\b\s*[.(]|\bassert\b|\btesting\.T\b|\bdef test_")
FROM = re.compile(r"\s*(?:from\s*[\"'][^\"']+[\"']|=[^\n;]*)")
NEEDED = re.compile(r"(?:^[ \t]*@|\b(?:Depends|Security|method_decorator)\(\s*)(\w+(?:\.\w+)*)", re.MULTILINE)

DEFINED = re.compile(r"(?:\bfunction\s*\*?\s+|\b(?:const|let|var)\s+|\bdef\s+|\bfn\s+|\bfunc\s+(?:\([^)]*\)\s*)?|\bclass\s+|\bexports\.)(?P<name>[A-Za-z_$][\w$]*)\s*(?=[=(:<{]|(?:extends|implements)\b)"
                     r"|^[ \t]+(?:(?:static|public|private|protected|override|readonly|async)\s+)*(?!(?:if|for|while|switch|catch|return|function|with|await)\b)(?P<member>[A-Za-z_$][\w$]*)"
                     r"(?=\s*(?:\([^;{}]*\)\s*(?::[^;{}=]*)?\{|[=:]\s*(?:async\s*)?(?:function\b|\([^;{}]*\)\s*(?::[^;{}=]*)?=>|\w+\s*=>)))", re.MULTILINE)
RUST_TESTS = re.compile(r"^[ \t]*#\[cfg\(test\)\]\s*(?:#\[[^\]\n]*\]\s*)*(?:pub(?:\([^)\n]*\))?\s+)?mod\s+\w+\s*(?P<open>\{)", re.MULTILINE)
DEFAULT = re.compile(r"(?:\bexport\s+default\s+|\bmodule\.exports\s*=\s*)(?:(?P<same>[A-Za-z_$][\w$]*)\s*(?:;|$)|(?=async\b|function\b|\(|[\w$.]+\s*(?:=>|\()))", re.MULTILINE)
WORD = re.compile(r"(?<![\w$.\"'`:])[A-Za-z_$][\w$]*(?:(?:\.|::)[A-Za-z_$][\w$]*)*(?!\s*(?::(?!:)|=(?![=>]))|[\w$])")
# React Router's `app/routes.ts` says by itself which file answers where: `route("orders", "./orders.tsx", [index("./all.tsx")])`.
LISTS = re.compile(r"^(?P<app>(?:.*/)?app)/routes\.[jt]s$")
LISTED = re.compile(r"(?<![\w$])(?<![\w$)\]]\.)(?P<how>route|index|layout|prefix)\s*(?P<open>\()")
A_LIST = re.compile(r"[^\n]*=\s*\[")
NO_NAME = frozenset("async await function func fn new null nil None undefined true false True False const let var return lambda self this".split())
PLAIN_NAME = re.compile(r"\s*[A-Za-z_$][\w$]*(?:\s*\??\.\s*[A-Za-z_$][\w$]*)*\s*")
MARKED = re.compile(r"^[ \t]*@(?P<name>\w+(?:\.\w+)*)[ \t]*(?P<called>\()?", re.MULTILINE)
WRITTEN = re.compile(r"\s*(?:@|(?:async\s+)?def\b|class\b)")  # How a function or a class of Python begins.
VIEWED = re.compile(r"[ \t]*\w+\s*(?::[^=\n]+)?=(?!=)\s*([\w.]+)\.as_view\(")
VIEW = re.compile(r"\s*\.\s*as_view\b")
LOADED = re.compile(r"\s*[\w.]+\(\s*[\"'](?P<module>\w+(?:\.\w+)+)[\"']\s*,\s*[\"'](?P<name>\w+)[\"']\s*,?\s*\)\s*\Z")  # `view = get_class("shop.views", "CartView")`


def without_rust_tests(text: str) -> str:
    """The code of a Rust file, with blanks for the modules of tests in it."""
    code = Code(text, ".rs")
    for match in RUST_TESTS.finditer(code.bare):
        start, end = match.start(), code.end(match.start("open")) + 1
        text = text[:start] + re.sub(r"[^\n]", " ", text[start:end]) + text[end:]
    return text


@functools.lru_cache(8)
def _lets_on(text: str) -> bool:
    return any(setting.search(text) for setting, *_ in SETTINGS)


def _changes(code: Code, name: str) -> bool:
    """Whether the file changes a constant that says how a sign-in works after it made it: `config.authRequired = true`, `guards.push(signedIn)`, `Object.assign(config, own)`.
    To set `config.baseURL` changes nothing about that."""
    sets = r"\s*(?:\|\||&&|\?\?)?=(?!=)"
    return bool(re.search(rf"(?<![\w$.]){name}\s*(?:\.\s*(?:(?:(?:credentials|auth)Required|length){sets}|(?:push|unshift|pop|shift|splice|fill)\s*\()|\[[^\]\n]{{0,80}}\]{sets})"
                          rf"|\b(?:assign|merge|extend|define\w+|defaults\w*|set)\(\s*{name}\s*,|\bdelete\s+{name}\b", code.bare))


def told(code: Code, start: int, text: str) -> str:
    """The text of this place in a script, with what a call in it is told by a constant of the file where that makes a sign-in optional: `auth(config)`."""
    held = [*HELD.finditer(code.bare, start, start + len(text))] if code.script else []
    for match in reversed(held if held and _lets_on(code.text) else []):
        try:
            given = _meanings.meaning(code, match["name"], match.start("name"))
        except Unsure:
            continue
        at = value(code, given.end) if given and given.how == "assigned" else None
        if at is not None and code.bare[at] in "[{" and _lets_on(said := code.text[at:code.end(at) + 1]) and not _changes(code, re.escape(match["name"])):
            text = text[:match.start("name") - start] + said + text[match.end("name") - start:]
    return text


class Sources:
    """The project's own code, apart from its tests and what tools generate."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.names = [path.as_posix() for path in _evidence.evidence_files(root)]
        try:
            said = _provenance.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ".", check=False) or ""
        except ValueError:  # Git is missing.
            said = ""
        listed = {name for name in said.split("\0") if name}
        self.others = _whose_files.Others(listed or self.names)
        self.settings = settings_of(self.names, self.text)
        # What Git lists in a folder called `build` can be the project's own, and an address can hold such a word.
        self.names += sorted(name for name in listed.difference(self.names) if (is_addressed(name, self.settings, self.others) or self._built_with(name)) and os.path.isfile(root / name))
        self.code: dict[str, str] = {}
        self.tests: dict[str, str] = {}
        self.large: list[str] = []
        for name in self.names:
            if PurePosixPath(name).suffix.lower() in READ:
                text = self.text(name)
                if not text and (root / name).stat().st_size > 1024 * 1024:
                    self.large.append(name)
                if "#[cfg(test)]" in text and name.endswith(".rs"):
                    text = without_rust_tests(text)
                if is_addressed(name, self.settings, self.others):
                    self.code[name] = text
                elif _recognize_tests.is_test_path(name) and (_recognize_tests.is_test_path(f"{PurePosixPath(name).parent}/x") or OWN_TEST.search(name) or TESTS.search(text) or not makes_routes(name, text)):
                    self.tests[name] = text
                elif name not in self.others:
                    self.code[name] = text
        self._read: dict[str, Code] = {}
        self.modules = ModuleFiles(self.code, self.names, self.text, self.read)
        self.go = GoNames([name for name in self.code if name.endswith(".go")], self.names, self.text, self.read)
        self.scripts = ScriptNames(self.modules, self.read)

    def _built_with(self, name: str) -> bool:
        """Whether people wrote what stands in a folder called `build`."""
        return "build" in PurePosixPath(name).parts[:-1] and name not in self.others and not _tool_files.in_tool_folder(name)

    def text(self, name: str) -> str:
        return written(self.root / name)

    def read(self, name: str) -> Code:
        if name not in self._read:
            code = self._read[name] = Code(self.own(name), PurePosixPath(name).suffix.lower())
            code.elsewhere = functools.partial(self.go.elsewhere, name) if name.endswith(".go") else code.elsewhere
        return self._read[name]

    def own(self, name: str) -> str:
        """The text of a file, without the tests that Rust keeps in it; also of one that is no code of this project's own, such as a migration."""
        return self.code[name] if name in self.code else self.text(name)

    def line(self, name: str, at: int) -> int:
        return self.read(name).line(at)

    @functools.cached_property
    def listed(self) -> dict[str, list[tuple[str, str]]]:
        """The files that React Router's own list gives an address, each with what it is there, `route`, `index` or `layout`, and that address."""
        found: dict[str, list[tuple[str, str]]] = {}
        for name, text in self.code.items():
            if not (lists := LISTS.search(name)) or "@react-router/dev/routes" not in text:
                continue
            code, above = self.read(name), []  # Where each call around this one ends, the address of what stands in it, and whether a route or a prefix gave that.
            for call in LISTED.finditer(code.bare):
                while above and above[-1][0] < call.start():
                    above.pop()
                spans, placed = code.parts(call.start("open")), call["how"] in ("route", "prefix")
                own = "".join(addresses(code, *spans[0], True)[:1]) if placed and spans and not NOTHING.match(code.bare, *spans[0]) else ""  # `route(paths.login, "login.tsx")`
                given = ["".join(addresses(code, *span, True)[:1]) for span in spans[placed:placed + 1] if code.bare[span[0]] in "\"'`"]
                front, by = above[-1][1:] if above else ("", "")
                whole = by == "route" and f"{own}/".startswith(f"{front}/")  # `route("/orders", …, [route("/orders/new", …)])`
                path = f"{'' if whole else front}/{own.strip('/')}".rstrip("/")
                above.append((code.end(call.start("open")), path, call["how"] if own else by))
                if given:
                    found.setdefault(posixpath.normpath(f"{lists['app']}/{given[0]}"), []).append((call["how"], path or "/"))
        return found

    @functools.cached_property
    def rust(self) -> RustPaths:
        crates = {own[1]: PurePosixPath(name).parent.as_posix().removeprefix(".") for name in self.names if PurePosixPath(name).name == "Cargo.toml" and (own := CRATE.search(self.text(name)))}
        return RustPaths((name for name in self.code if name.endswith(".rs")), crates, self.read, lambda name: [(file, at) for file, places in self.defined.get(name, {}).items() if file.endswith(".rs") for at in places])

    def place(self, word: str, near: str, at: int | None = None) -> tuple[str, int] | None:
        """Where the function or class is written that a file calls so, `orders.list`, at this place in it. None where the project's own files don't prove it."""
        try:
            return self._place(re.split(r"\s*(?:[?!]?\.|::)\s*", word), word, near, at)
        except Unsure:
            return None

    def _place(self, words: list[str], word: str, near: str, at: int | None, steps: int = 4) -> tuple[str, int] | None:
        if near.endswith(".rs"):
            found = self.rust.places(words, near, at)
        elif near.endswith(".go"):
            found = self.go.function(near, at, at + len(word)) if at is not None and re.search(r"[)}]", word) else self.go.places(words, near, at)
        else:
            member = words[0] in SELF and len(words) > 1
            names = words[member:len(words) - (words[-1] in SAME and len(words) > 1 + member)]
            place = self.scripts.place(names, near, member, at)
            if not near.endswith(".py") or self._is_class(place):
                return place
            there = self.read(place[0])
            if held := (span := made_there(there, place[1])) and LOADED.match(there.text, *span):
                module = self.modules.file(self.modules.python(held["module"], place[0]), place[0])
                if not module or not steps:
                    raise Unsure(word)
                return self._place([held["name"]], held["name"], module, None, steps - 1)
            viewed = at is not None and VIEW.match(self.read(near).bare, at + len(word))
            return self.scripts.place([*names, "as_view"], near, member, at) if viewed else place  # `registry.as_view("index")`
        return found[0] if len(found) == 1 else None

    def _is_class(self, place: tuple[str, int]) -> bool:
        bare = self.read(place[0]).bare
        return bool(CLASS.match(bare, _held_members.BLANK.match(bare, place[1]).end()))

    def running(self, name: str, start: int, end: int) -> Running:
        """What runs for certain where an argument of a file stands."""
        return running(self.read(name), start, end, functools.partial(self._weigh, name))

    def _weigh(self, near: str, word: str, at: int, steps: int = 4) -> int:
        """Whether a name can stand for a function: 2 for one of this project, 1 for one of a package at most, 0 for none, such as a text or an object."""
        code, words = self.read(near), re.split(r"\s*(?:[?!]?\.|::)\s*", word)
        try:
            place = self._place(words, word, near, at)
            if not place and near.endswith((".go", ".rs")):
                given = _meanings.meaning(code, words[0], at) if re.fullmatch(r"\w+", words[0]) else None
                start = value(code, given.end) if given and given.how == "assigned" and len(words) == 1 else None
                if start is not None:
                    return weight(running(code, start, code.until(start), functools.partial(self._weigh, near, steps=steps - 1)), lambda *_: 2) if steps else 2
                if near.endswith(".go") and (not given or given.how == "imported" or (given.first, given.last) == _meanings.WHOLE) and self.go.constant(words, near):
                    return 0
                if not given or given.how == "imported":
                    outside = words[0] in self.go.imports(near) and self.go.package(words[0], near) is None if near.endswith(".go") else not self.rust.own(words, near)
                    return 1 if outside and len(words) > 1 else 2
        except NoFunction:
            return 0
        except Unsure:
            return 1 if self.scripts.outside(near, words[0], at) else 2
        if not place:
            return 2
        there = self.read(place[0])
        if there.script and CLASS.match(there.bare, place[1]):
            return 0
        if not (span := made_there(there, place[1])) or not steps:
            return 2
        weigh = functools.partial(self._weigh, place[0], steps=steps - 1)
        return weight(running(there, *span, weigh), weigh)

    @functools.cached_property
    def defined(self) -> dict[str, dict[str, list[int]]]:
        """Where every function and class is written, by its name and file."""
        found: dict[str, dict[str, list[int]]] = {}
        for file, text in self.code.items():
            for match in DEFINED.finditer(text):
                if not text[text.rfind("\n", 0, match.start()) + 1:match.end()].lstrip().startswith(("//", "#", "*", "/*")):
                    found.setdefault(match["name"] or match["member"], {}).setdefault(file, []).append(match.start())
        return found

    def definition(self, word: str, near: str, at: int | None = None, further: int = 4) -> Answer:
        """What a function or class named here does, with the decorators above it, or nothing where it is not clear which one is meant."""
        return self._answer(self.place(word, near, at), further)

    def _answer(self, place: tuple[str, int] | None, further: int = 4) -> Answer:
        if not place:
            return Answer()
        code = self.read(place[0])
        start = first_mark(code, place[1])
        if code.python and start < place[1] and self.replaced(place[0], code.bare.rfind("\n", 0, start) + 1, place[1]):
            return Answer()
        if code.python and further and (made := VIEWED.match(code.bare, start)) and (viewed := self._answer(self.place(made[1], place[0], made.start(1)), 0)).text:
            return viewed  # `orders = Orders.as_view("orders")`
        if code.python and (made := CLASS.match(code.bare, code.bare.find("class", place[1]))) and code.bare[place[1]:made.start()].strip() == "":
            calls = [at for how, at in _held_members.members(code, made.start(), _meanings.python_block(code, code.bare.rfind("\n", 0, made.start()) + 1, made.start()), "__call__") if how == "method"]
            if calls:  # `Orders()` answers with this one, and what its other methods ask says nothing.
                return Answer(code.block(first_mark(code, calls[0])), file=place[0], start=start)
        own = Answer(code.text[start:code.until(place[1])] if code.python and not WRITTEN.match(code.bare, start) else code.block(start), file=place[0], start=start)
        if not (span := made_there(code, place[1])):
            return own
        if not further:
            return own._replace(missing=short_code(code.text[slice(*span)]))
        made, behind = self.running(place[0], *span), self.follow(place[0], code, [span], further - 1)  # `const list = asyncHandler(show)`
        shown = not (made.answer or made.unread or made.given) and re.search(r"\{|\A(?:await\s+)?new\b", code.bare[slice(*span)])  # What `router({ list: … })` is given stands there.
        return own._replace(text=f"{told(code, start, code.settled(start, start + len(own.text), idle=behind.idle))}\n{behind.text}", front=behind.front, missing=None if shown else behind.missing)

    def _exported(self, file: str, name: str) -> tuple[str, int] | None:
        """Where the function or class is written that a script gives others under a name, None where the project's own files don't prove it."""
        try:
            return self.scripts.exported(file, name)
        except Unsure:
            return None

    def replaced(self, name: str, start: int, end: int) -> str | None:
        """The one of the decorators above a function of Python that makes nothing of it, so that another one answers."""
        for match in MARKED.finditer(self.read(name).bare, start, end):
            place = self.place(match["name"], name, match.start("name"))
            if place and place[0].endswith(".py") and _held_members.replaces(self.read(place[0]), place[1], bool(match["called"])):
                return f"@{match['name']}"
        return None

    def in_front(self, text: str, near: str, at: int, further: int = 4) -> str:
        """What the decorators and dependencies of a Python function do that stands at this place, which its own code only names."""
        words = dict.fromkeys(match[1] for match in NEEDED.finditer(text) if not OPTIONAL.match(text, match.start(1))) if near.endswith(".py") else ()
        return "\n".join(filter(None, (self.definition(word, near, at, further).text for word in words)))

    def follow(self, name: str, code: Code, spans: list[tuple[int, int]], further: int = 4) -> Answer:
        """What the functions do that these arguments only name. The last argument answers; the others, and what wraps it, come first."""
        if len(spans) > 1 and code.bare[spans[-1][0]] == "{":  # `app.get("/orders", list, { beforeHandle: signedIn })`
            spans = [*spans[:-2], spans[-1], spans[-2]]
        called = code.script and len(spans) > 1 and code.bare[next(code.around(spans[0][0]), 0)] == "("  # The entries of Fastify's `{ preHandler, handler }` each run.
        *before, last = [self.running(name, *span) for span in (self._reached(name, code, spans) if called else spans)] or [Running()]
        front = [*(one for each in before for one in each.names), *last.front]
        idle = (0, 0)
        if last.answer and last.front and self._left_out(name, code, last.front[-1], last.answer[1]):
            idle, last = (last.answer[1], last.answer[1] + len(last.answer[0])), last._replace(answer=None)  # `listOrders(findUser)` answers by itself.
        word, at = last.answer or (front.pop() if last.front and not last.written and not last.unread else ("", 0))  # `makeList(db)`
        behind = self._function(word, name, at, further) if word and not last.given else Answer()
        ahead = [(word, self._function(word, name, at, further)) for word, at in front if not OPTIONAL.match(code.text, at)]  # `auth({ optional: true })` lets everyone through.
        first = [*(text for _, one in ahead for text in (one.text, one.front)), behind.front, self.in_front(behind.text, behind.file, behind.start, further)]
        known = tuple((word, one.text) for word, one in ahead if one.text and not (A_LIST.match(one.text) and _changes(self.read(one.file), re.escape(word))))  # `guards.push(signedIn)` adds to `guards`.
        return Answer(behind.text, "\n".join(filter(None, first)), behind.missing if behind.text else last.given or re.sub(r"\s+", "", word) or last.unread or None, behind.file, behind.start, idle, known)

    def _reached(self, name: str, code: Code, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """These arguments of a script up to the first that answers and takes no `next`, as none behind it runs, and without those that only run after an error:
        `(error, req, res, next) => …`."""
        kept = []
        for start, end in spans:
            place = self.place(code.bare[start:end].strip(), name, start) if PLAIN_NAME.fullmatch(code.bare, start, end) else None
            given = _held_members.takes(self.read(place[0]), place[1]) if place else []
            if len(given) != 4:
                kept.append((start, end))
            if len(given) == 2 and re.search(rf"(?<![\w$.]){re.escape(given[1])}\s*\.\s*(?:json|send\w*|end|render|redirect|download|status)\b", self.read(place[0]).block(place[1])):
                break
        return kept or spans

    def _left_out(self, name: str, code: Code, around: tuple[str, int], at: int) -> bool:
        """Whether the function of the project that is given one here makes nothing of it."""
        place, opening = self.place(around[0], name, around[1]), next((one for one in code.around(at) if code.bare[one] == "("), None)
        number = next((number for number, (start, end) in enumerate(code.parts(opening)) if start <= at < end), None) if place and opening is not None else None
        return number is not None and _held_members.leaves_out(self.read(place[0]), place[1], number)

    def _function(self, word: str, near: str, at: int, further: int = 4) -> Answer:
        """What a function does that a route names. A class is none in a script, and what one of its methods checks says nothing about another."""
        place = self.place(word, near, at)
        return Answer() if place and self.read(place[0]).script and self._is_class(place) else self._answer(place, further)

    def exports(self, name: str) -> Iterator[tuple[str, int, Answer]]:
        """What a script hands out: each name, where it stands and the code behind it."""
        code = self.read(name)
        for match in EXPORTS.finditer(code.bare):
            if match["list"]:
                close = code.end(match.start("list"))
                source = FROM.match(code.text, close + 1)
                for start, end in code.parts(match.start("list")):
                    own, _, given = re.sub(r"\s*:\s*", " as ", code.text[start:end]).partition(" as ")
                    text = self._answer(self._exported(name, given.strip() or own.strip())).text
                    yield given.strip() or own.strip(), start, Answer(code.text[match.start():source.end() if source else close + 1] + "\n" + text, missing=None if text else own.strip())
                continue
            answer = Answer(code.block(match.start()))
            start = value(code, match.end()) if match["name"] else match.end()
            if not match["function"] and not match["its"] and start is not None:  # A value, which may only name the function.
                span = start, code.until(start)
                behind, named = self.follow(name, code, [span]), self.running(name, *span).answer
                held = named and not behind.text and self._weigh(name, *named) == 0 and _meanings.meaning(code, *named)  # `const orders = { … }; module.exports = orders;`
                answer = Answer(f"{answer.text}\n{code.block(held.start)}") if held else behind._replace(text=f"{answer.text}\n{behind.text}")
            yield match["named"] or match["name"] or match["common"] or "default", match.start(), answer
