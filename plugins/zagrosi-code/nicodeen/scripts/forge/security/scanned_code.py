"""A code file as the security scan reads it: its strings and brackets, the arguments of a call and the block of a function."""

from __future__ import annotations

import functools
import hashlib
import re
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

from ..plan import evidence as _evidence
from ..testing import line_mutants as _line_mutants

LARGEST = 1024 * 1024  # Bytes of a file that is read.
BODY_CHARS = 20_000
UNCLOSED_CHARS = 400  # Of a call or a list whose end is missing.
INLINE = re.compile(r"=>|\bfunc(?:tion)?\b|\blambda\b|(?:^|\bmove\s*|\basync\s*)\|")
TAG = re.compile(r"<[\w.:-]+(?=\s)")
ATTRIBUTE = re.compile(r"\s+(?:(?P<name>[\w.:@#$-]+)(?:\s*=\s*(?:([\"'])[^\"']*\2|\{))?|\{)")
WORD = re.compile(r"(?<![\w$@#])[A-Za-z_$][\w$]*")
HEAP = 64
MARGIN = re.compile(r"^([ \t]*)(?=[^\s)\]}])|\A\s*(?=[)\]}])", re.MULTILINE)

_BRACKET = re.compile(r"[()\[\]{}]")
PAIRS = {"(": ")", "[": "]", "{": "}"}
_STEP = re.compile(r"[,(\[{]")
_END = {False: re.compile(r"[;()\[\]{}]"), True: re.compile(r"[,;()\[\]{}\n]")}  # What may end a piece of code, a comma or a line end only where that parts it from the next.
_STOP = {False: re.compile(r"[;()\[\]{}\n]"), True: re.compile(r"[,;()\[\]{}\n]")}
_TYPES = re.compile(r"(?<=[\w$=(,])\s?<(?=[\w$\[{(\"'])")  # `Map<string, Order>`
_CLASS = re.compile(r"\s*(?:(?:export|default|abstract|declare)\s+)*(?:class|interface)\b")
_OPEN = {False: re.compile(r"(?:[-=.,?:&|+*/%<>!\\]|\b(?:await|new|and|or|not|in))[ \t]*$"),  # What ends a line that goes on in the next,
         True: re.compile(r"(?:[=.,?:&|*/%<\\]|(?<!-)-|(?<!\+)\+|(?<=[=\s])>|\b(?:await|new|in|of|as|satisfies|instanceof|typeof|extends|implements|async|else))[ \t]*$")}
_ON = re.compile(r"\s*(?:[-=.,?:&|+*/%<>{]|(?:as|satisfies|instanceof|in|and|or|extends|implements)\b)")  # and what begins one that goes on with the line above.
_BLANK = re.compile(r"\s*")
_STAYS = re.compile(r"\s*(?:[)\]]|(?:else|elif|except|finally)\b|_+(?:\s*$|[\"']))")  # What belongs to the block above, though it stands no deeper than its beginning.
_MARK = re.compile(r"\s*@[\w$.]+\s*(?:<[^(){};]*>\s*)?")
_MARKS = re.compile(r"\s*(?:@[\w$.]+\s*(?:<[^(){};]*>\s*)?(?:\(\s*\)\s*)?)+")  # A line on which nothing but decorators stands.
_LINK = re.compile(r"\s*\??\.\s*(\w+)\s*(?:<[^()]*>)?\s*\(")
_CALLED = re.compile(r"[?!]?\s*\.\s*[\w$]+\s*(?:<[^()]*>\s*)?$")  # A call that stands on something: `.get(`
_KEY = re.compile(r"(?:async\s+)?[\"']?([\w$]+)[\"']?\s*(?::\s*)?")
_LAST = re.compile(r"[\w$]+\Z")
# A list of parameters and a written-out return type also close at the top, but the body follows them.
_GOES_ON = {"}": re.compile(r"\s*(?:[>{|&]|\[\])"), ")": re.compile(r"(?![ \t]*(?:;|\n(?!\s*[{.])|\Z))"), "]": re.compile("")}


class Reaches(list[Any]):
    """What reaches in a file from its `first` to its `last` place, in order. Few of many have to be asked for one place, since `over` passes heaps of them by."""

    @functools.cached_property
    def _heaps(self) -> list[tuple[int, int, list[Any]]]:
        return [(min(one.first for one in heap), max(one.last for one in heap), heap) for at in range(0, len(self), HEAP) if (heap := self[at:at + HEAP])]

    @functools.cached_property
    def own(self) -> list[tuple[int, int]]:
        """From where to where those reach that give a name a meaning of its own, in order."""
        return sorted((one.first, one.last) for one in self if one.own)

    def over(self, at: int) -> list[Any]:
        """All that reach a place, and some beside them."""
        return [one for first, last, heap in self._heaps if first <= at < last for one in heap]


class Code:
    """A file without its comments. `bare` covers the inside of strings as well; both keep every character in its place."""

    def __init__(self, raw: str, suffix: str) -> None:
        raw = raw if raw.endswith("\n") else f"{raw}\n"  # So that something stands behind a statement with which a file breaks off.
        self.text = _line_mutants.code(raw, suffix, strings=True)
        self.bare = _line_mutants.code(raw, suffix)
        self.suffix, self.python, self.script = suffix, suffix == ".py", suffix in _line_mutants.SCRIPTS
        self.closing: dict[int, int] = {}
        opened: list[re.Match[str]] = []
        for bracket in _BRACKET.finditer(self.bare):
            if bracket[0] in PAIRS:
                opened.append(bracket)
            elif any(PAIRS[one[0]] == bracket[0] for one in opened[-4:]):  # One without its partner costs only itself.
                while PAIRS[(last := opened.pop())[0]] != bracket[0]:
                    pass
                self.closing[last.start()] = bracket.start()
        self._starts = [0, *(match.end() for match in re.finditer("\n", raw))]
        self._begun: dict[int, int] = {}  # What `begins` found.
        self.known: dict[str, list[tuple[str, int, int]]] = {}  # What `constants` found of the names in it,
        self.meant: dict[str, Reaches] = {}  # and what `meanings` did,
        self.listed: dict[int, str] = {}  # also of what stands in front of a comma.
        self.elsewhere: Callable[[str], bool] = lambda name: False  # Whether another file may give a name of this one another value, as in a package of Go.

    def line(self, at: int) -> int:
        return bisect_right(self._starts, at)

    def start(self, line: int) -> int:
        """Where a line, counted from 1, begins."""
        return self._starts[line - 1]

    @functools.cached_property
    def opening(self) -> dict[int, int]:
        """Where the bracket opens that closes at each place."""
        return {close: opening for opening, close in self.closing.items()}

    @functools.cached_property
    def _long(self) -> list[tuple[int, int]]:
        return _line_mutants.long_strings(self.text, self.suffix)

    @functools.cached_property
    def whole(self) -> str:
        """`bare` with the line ends inside strings covered as well, so that each string is one piece."""
        pieces, at = [], 0
        for start, end in self._long:
            pieces += self.bare[at:start], self.bare[start:end].replace("\n", "_")
            at = end
        return "".join([*pieces, self.bare[at:]])

    def string_end(self, at: int) -> int | None:
        """Where the string ends that holds this place and goes over several lines."""
        number = bisect_right(self._long, (at, 0)) - 1
        return self._long[number][1] if number >= 0 and at < self._long[number][1] else None

    def end(self, opening: int) -> int:
        return self.closing.get(opening, min(len(self.bare), opening + UNCLOSED_CHARS))

    @functools.cached_property
    def words(self) -> dict[str, list[int]]:
        """Where each word stands, apart from a decorator's and a private member's: `list`, but neither `@list` nor `#list`."""
        found: dict[str, list[int]] = {}
        for word in WORD.finditer(self.bare):
            found.setdefault(word[0], []).append(word.start())
        return found

    @functools.cached_property
    def attributes(self) -> set[int]:
        """Where the names of a tag's attributes begin, as in `<Route element={<A />} path="/a">`."""
        names = set()
        for tag in TAG.finditer(self.bare) if self.suffix in _line_mutants.SCRIPTS | _line_mutants.MARKUP else ():
            at = tag.end()
            while part := ATTRIBUTE.match(self.bare, at):
                names.add(part.start("name"))
                at = self.end(part.end() - 1) + 1 if part[0].endswith("{") else part.end()
        return names

    @functools.cached_property
    def outer(self) -> dict[int, int | None]:
        """The bracket around each bracket, in their order."""
        outer: dict[int, int | None] = {}
        above: list[int] = []
        for opening in sorted(self.closing):
            while above and self.closing[above[-1]] < opening:
                above.pop()
            outer[opening] = above[-1] if above else None
            above.append(opening)
        return outer

    @functools.cached_property
    def _openings(self) -> list[int]:
        return list(self.outer)

    def around(self, at: int) -> Iterator[int]:
        """Where each bracket opens that holds this place, the innermost first."""
        number = bisect_left(self._openings, at) - 1
        opening = self._openings[number] if number >= 0 else None
        while opening is not None:
            if self.closing[opening] >= at:
                yield opening
            opening = self.outer[opening]

    @functools.cached_property
    def margins(self) -> list[tuple[int, int]]:
        """Where each line begins that starts something, and how far in it does. One within a text or in front of a closing bracket goes on with what stands above, if anything does."""
        return [(match.start(), len(match[1] or "")) for match in MARGIN.finditer(self.whole)]

    def parts(self, opening: int) -> list[tuple[int, int]]:
        """Where each argument of a call, or entry of a list or an object, begins and ends."""
        return self.pieces(opening + 1, self.end(opening))

    def pieces(self, start: int, end: int) -> list[tuple[int, int]]:
        """Where each piece begins and ends that a comma parts from the next."""
        found, at = [], start
        while step := _STEP.search(self.bare, at, end):
            if step[0] == ",":
                found.append((start, step.start()))
                start = at = step.end()
            else:
                at = self.end(step.start()) + 1
        return [(first + len(part) - len(part.lstrip()), first + len(part.rstrip())) for first, last in [*found, (start, end)] if (part := self.bare[first:last]).strip()]

    def entries(self, opening: int) -> dict[str, tuple[int, int]]:
        """The values of an object by their names."""
        return {key[1]: (key.end(), end) for start, end in self.parts(opening) if (key := _KEY.match(self.text, start, end))}

    def setting(self, opening: int, name: str) -> tuple[tuple[int, int] | None, bool]:
        """Where the value stands that an object has under a name, the name itself in `{ prefix }`, and whether no other one can be there: what is spread
        behind it, or has a name in brackets, can give it another."""
        found, sure = None, True
        for start, end in self.parts(opening):
            if (key := _KEY.match(self.text, start, end)) and key[1] == name:
                found, sure = (key.end() if key.end() < end else start, end), True
            elif self.text.startswith(("...", "["), start):
                sure = False
        return found, sure

    def links(self, at: int) -> Iterator[tuple[str, int, int]]:
        """Each call of a chain such as `.route("/a").get(b)`: its name, where that stands and where its arguments open."""
        while link := _LINK.match(self.bare, at):
            yield link[1], link.start(1), link.end() - 1
            at = self.end(link.end() - 1) + 1

    def before(self, opening: int) -> tuple[str, int, list[int]]:
        """On what a call stands, also further along a chain: the name in front, where that begins, and where the arguments open of the calls between."""
        at, between = opening, []
        while front := self._front(at):
            if front[0] != ")":
                return *front, between
            if front[1] < 0:
                break
            at = front[1]
            between.append(at)
        return "", at, between

    @functools.cache
    def _front(self, opening: int) -> tuple[str, int] | None:
        """The name in front of a call and where that begins, or a bracket and where the arguments of the call before it open, -1 where they don't."""
        if not (found := _CALLED.search(self.bare, max(0, opening - 200), opening)):
            return None
        at = self._blanks(found.start())
        named = _LAST.search(self.bare, max(0, at - 80), at)
        return (")", self.opening.get(at - 1, -1)) if self.bare[at - 1:at] == ")" else (named[0], named.start()) if named else ("", at)

    def _blanks(self, at: int) -> int:
        """Where the blanks begin that stand in front of a place, or the comment."""
        while at and self.bare[at - 1].isspace():
            at -= 1
        return at

    def begins(self, at: int) -> int:
        """Where the expression begins that ends here: `orders` in `orders.New(db).Routes`."""
        bare, passed = self.bare, []
        while at not in self._begun:
            passed.append(at)
            if named := _LAST.search(bare, max(0, at - 80), at):
                at = named.start()
            elif self.script and bare[at - 1:at] == ">" and (typed := self._typed(at - 1)):
                at = typed
                continue
            elif at - 1 in self.opening:
                at = self.opening[at - 1]
                continue
            front = self._blanks(at)
            if bare[front - 1:front] != "." or bare[front - 2:front - 1] == ".":
                break
            at = self._blanks(front - (2 if bare[front - 2:front - 1] in tuple("?!") else 1))
        else:
            at = self._begun[at]
        self._begun.update(dict.fromkeys(passed, at))
        return at

    def _typed(self, at: int) -> int:
        """Where the `<` stands that this `>` closes behind the name of a function or a class, 0 where there is none."""
        depth = 0
        while at > 0:
            if at in self.opening:
                at = self.opening[at]
            elif self.bare[at] == ">" and self.bare[at - 1] != "=":
                depth += 1
            elif self.bare[at] == "<":
                depth -= 1
            elif self.bare[at] in ";({[":
                return 0
            if not depth:
                return at if _LAST.search(self.bare, max(0, at - 80), at) else 0
            at -= 1
        return 0

    def flat(self, start: int, end: int) -> str:
        """This part with the inside of its brackets blanked."""
        pieces, at = [], start
        while bracket := re.compile(r"[(\[{]").search(self.bare, at, end):
            inside = bracket.end()
            close = max(inside, min(self.end(bracket.start()), end))
            pieces += self.bare[at:inside], " " * (close - inside)
            at = close
        return "".join([*pieces, self.bare[at:end]])

    def settled(self, start: int, end: int, *openings: int, idle: tuple[int, int] = (0, 0)) -> str:
        """The text of this part, with blanks for what is `idle` and for each argument of these calls that only a condition puts there: `DEMO ? pass : signedIn`."""
        text = self.text[start:end]
        parts = (span for opening in openings for span in self.parts(opening) if (_IF_PYTHON if self.python else _IF).search(self.flat(*span)))
        for first, last in (*parts, *([idle] if start <= idle[0] < idle[1] <= end else [])):
            text = blanked(text, first - start, last - start)
        return text

    def block(self, start: int, longest: int = BODY_CHARS) -> str:
        """From `start` to the end of the function, class or statement that begins there."""
        if self.python:
            return self._indented(start, longest)
        at, limit = start, min(len(self.bare), start + longest)
        while self.script and (mark := _MARK.match(self.bare, at)):
            at = _BLANK.match(self.bare, self.end(mark.end()) + 1).end() if mark.end() in self.closing else mark.end()
        while step := _END[self.script].search(self.bare, at, limit):
            if step[0] == "\n":
                if (at := self._behind(start, step.start())) < 0:
                    return self.text[start:step.start()]
                continue
            if step[0] == "," and self._goes_on(start, step.start()):
                at = step.end()
                continue
            if step[0] in ")]},":
                return self.text[start:step.start()]
            if step[0] == ";":
                return self.text[start:step.end()]
            if step.start() not in self.closing:
                at = step.end()
                continue
            at = self.end(step.start()) + 1
            if at < limit and not _GOES_ON[self.bare[at - 1]].match(self.bare, at):
                break
        return self.text[start:min(at, limit) if step else limit]

    def until(self, start: int) -> int:
        """Where the value or the statement ends that goes on here."""
        at, parted = start, self.script or self.python and next(self.around(start), None) is not None
        while step := _STOP[parted].search(self.bare, at):
            if step[0] in "([{":
                at = self.end(step.start()) + 1
            elif step[0] == "," and self._goes_on(start, step.start()):
                at = step.end()
            elif step[0] != "\n" or (at := self._behind(start, step.start())) < 0:
                return step.start()
        return len(self.bare)

    def _behind(self, start: int, line: int) -> int:
        """Where a statement that began at one place goes on behind the line end at another, whatever comments stand in between, -1 where it ends there."""
        if (text := self.string_end(line)) is not None:
            return text
        last = self._blanks(line)
        if self.python and self.bare[last - 1:last] == ":" and next(self.around(line), None) is None:  # What `if ready:` has below it is a block of its own.
            return -1
        on = last <= start or _OPEN[self.script].search(self.bare, max(start, last - 40), last) or not self.python and _ON.match(self.bare, line)
        return _BLANK.match(self.bare, line).end() if on else -1

    def _goes_on(self, start: int, comma: int) -> bool:
        """Whether a comma only parts the types of `Map<string, Order>`, or what a class implements, in the code of a script that begins here."""
        front = re.sub(r"=>|[<>]=", "", self.flat(start, comma))
        return self.script and (bool(_CLASS.match(front)) or len(_TYPES.findall(front)) > front.count(">"))

    def _indented(self, start: int, longest: int) -> str:
        """A statement of Python from the beginning of its line, with the function below its marks and with all that is indented below that."""
        first = begin = self.text.rfind("\n", 0, start) + 1
        end, limit = self.until(start), first + longest
        while end < min(len(self.bare), limit) and self.bare[begin:end].lstrip()[:1] in ("", "@"):
            begin, end = end + 1, self.until(end + 1)
        head = self.bare[begin:end].lstrip()  # A comment may stand between a mark and its function.
        if head.rstrip().endswith(":"):
            depth = end - len(head) - self.bare.rfind("\n", 0, end - len(head)) - 1
            for line in self.bare[end:limit].splitlines(keepends=True):
                # A line inside a string that spans several is covered up to its end, and may stand anywhere.
                if line.strip() and len(line) - len(line.lstrip()) <= depth and not _STAYS.match(line):
                    break
                end += len(line)
        return self.text[first:min(end, limit)]


def decoded(raw: bytes, largest: int = LARGEST) -> str:
    """The text in a file's bytes, "" when they are more than 1 MiB, or than this, or no text."""
    wide = raw.startswith((b"\xff\xfe", b"\xfe\xff"))  # What PowerShell writes.
    if len(raw) > largest or not wide and b"\0" in raw[:8000]:
        return ""
    try:
        text = raw.decode("utf-16" if wide else "utf-8-sig")
    except UnicodeError:
        text = raw.decode("utf-16" if wide else "latin-1", "replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def written(path: Path, largest: int = LARGEST) -> str:
    """The text of a file, "" when it is larger than 1 MiB, or than this, or no text."""
    if text := _evidence.optional_text(path):
        return text.removeprefix("\ufeff") if "\0" not in text[:8000] else ""
    try:
        return decoded(path.read_bytes() if path.stat().st_size <= largest else b"", largest)
    except OSError:
        return ""


def blanked(text: str, start: int, end: int) -> str:
    """The text with blanks from one place to another, and its lines where they were."""
    return text[:start] + re.sub(r"[^\n]", " ", text[start:end]) + text[end:]


def short_code(text: str, longest: int = 50) -> str:
    """A piece of code for a person to read, on one line and with the brackets closed that it leaves open."""
    text, opened = " ".join(text.split())[:longest].strip(" ,"), []
    for letter in text:
        if letter in PAIRS:
            opened.append(PAIRS[letter])
        elif opened and letter == opened[-1]:
            opened.pop()
    return text + "".join(reversed(opened))


class Scope(NamedTuple):
    """A router and what holds for every route on it: the address it begins with and what its making asks."""
    start: int
    end: int
    name: str
    prefix: str = ""
    asks: str = ""
    on: str = ""  # In Go: what the router is called on which it stands,
    made: bool = True  # and whether the file makes that one itself.
    given: int = -1  # Where the router gets its name.
    front: str = ""  # In Go: what stands in front of the `.Group(` that makes it.
    hung: int = -1  # In a script: where the call hangs it up whose address is in front of this one.


class Answer(NamedTuple):
    """The code behind a route: the function that answers, and what runs in front of it, such as a middleware or a decorator."""
    text: str = ""
    front: str = ""
    missing: str | None = None  # The name of the function that answers, when its code was not found.
    file: str = ""
    start: int = 0  # Where in that file its code begins.
    idle: tuple[int, int] = (0, 0)  # Where the route names a function that never runs, as what it is given to makes nothing of it.
    ahead: tuple[tuple[str, str], ...] = ()  # The functions that the route itself names in front of the one that answers, each with its code.


def hashed(*texts: str) -> str:
    """What tells this code from any other, however it is laid out."""
    return hashlib.sha256(" ".join("\n".join(texts).split()).encode()).hexdigest()[:12]


_IF = re.compile(r"\A(?![\s\S]*(?:=>|\bfunction\b))[\s\S]*?(?:(?<!\?)\?(?![.?:])|&&)")  # An argument that a condition decides on, `DEMO ? pass : signedIn`,
_IF_PYTHON = re.compile(r"\bif\b[\s\S]*\belse\b")  # `[] if DEMO else [Depends(signed_in)]`.
_BEFORE = re.compile(r"(?:.*[,;}])?", re.DOTALL)  # What stands on a line in front of a definition and is no part of it.


def first_mark(code: Code, start: int) -> int:
    """Where the decorators or attributes above a definition begin, whatever comments stand between them. Behind another definition on its line it has none
    above it: `const list = …, remove = …`."""
    first = at = code.text.rfind("\n", 0, start) + 1
    inner = max(first, next(code.around(start), -1) + 1)
    if (own := inner + _BEFORE.match(code.flat(inner, start)).end()) > first:
        return own + len(re.match(r"\s*", code.bare[own:start])[0])
    while at:
        above = code.bare.rfind("\n", 0, at - 1) + 1
        line = code.bare[above:at].rstrip()
        if line.endswith((")", "]")):  # What ends here may have begun further up.
            above = code.bare.rfind("\n", 0, code.opening.get(above + len(line) - 1, above)) + 1
        marks = ("@", "#[", "//go:", "[") if code.suffix == ".cs" else ("@", "#[", "//go:")
        if code.bare[above:at].lstrip().startswith(marks) and not (code.suffix == ".rs" and not line.endswith("]") or code.script and not _MARKS.fullmatch(code.flat(above, at))):
            first = above
        elif line.strip():
            break
        at = above
    return min(first, start) if code.bare[first:start].strip() else start


def scope_at(scopes: list[Scope], name: str, at: int) -> Scope:
    """What holds for a router at this place: the innermost, or latest, of its name."""
    return next((scope for scope in reversed(scopes) if scope.name == name and scope.start <= at <= scope.end), Scope(0, 0, name))


def scopes_of(scopes: list[Scope], name: str, given: int) -> list[Scope]:
    """What holds for the router that gets this name at a place. Where it is not certain which one that is, nothing is said of what the making of those with its
    name asks."""
    return [scope if scope.given == given >= 0 else scope._replace(asks="") for scope in scopes if scope.name == name and (scope.given == given or -1 in (scope.given, given))]


def in_interface(code: Code, at: int) -> bool:
    """Whether an interface of Go holds this place, where methods are only named."""
    return any(code.bare[one] == "{" and re.search(r"\binterface\s*\Z", code.bare[max(0, one - 20):one]) for one in code.around(at))


def types_only(code: Code, opening: int) -> bool:
    """Whether what these brackets of Go take belongs to the type of a function, `do func(r chi.Router)` or `func logged() func(next http.Handler) http.Handler {`,
    whose names nothing uses, and not to a function that is written here."""
    line, around = code.bare.rfind("\n", 0, opening) + 1, next(code.around(opening), None)
    made = [match.start() for match in re.finditer(r"\bfunc\b", code.bare[line:opening]) if next(code.around(line + match.start()), None) == around]
    if made and re.search(r"[)\]*]\Z|\b(?!(?:return|go|defer)\b)\w+\Z", code.bare[line:line + made[-1]].rstrip()):
        return True
    at = code.end(opening) + 1
    while (step := re.compile(r"\b(?:interface|struct)\s*\{\s*\}|[(\[{)\],;}\n]").search(code.bare, at)) and step[0][0] in "([is":
        at = code.end(step.start()) + 1 if step[0] in "([" else step.end()
    return step is None or step[0] != "{"
