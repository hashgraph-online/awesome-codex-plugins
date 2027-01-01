"""Say which code a sentence is about, and later whether that code is still there and still says the same.

A citation is `src/cart.ts#addItem`, `src/cart.ts#Cart.add`, `tests/cart.test.ts#adds a product` or, where a name won't
do, `src/cart.ts#L10-L42`. Its hash leaves out comments and layout, so that only a change to what runs counts."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import contextlib
import functools
import hashlib
from itertools import accumulate, pairwise
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any, NamedTuple

from ..core import storage as _storage
from ..security import scanned_code as _scanned_code
from ..testing import line_mutants as _line_mutants

LONGEST = 400  # Lines a citation may span: past that it says nothing about where a behavior lives.
CITED = re.compile(r"(?P<file>[^#]+?)(?:#(?P<name>\S.*)|:(?P<first>\d+)(?:-(?P<last>\d+))?)?")
LINES = re.compile(r"L(\d+)(?:-L?(\d+))?")

ENDED = frozenset({".rb", ".rake", ".ex", ".exs", ".lua", ".cr", ".jl"})  # A block closes there with `end`.
UNMARKED = frozenset({".kt", ".kts", ".scala", ".swift"})  # A statement ends there with its line.
LAID_OUT = frozenset({".py", ".yml", ".yaml", ".pug", ".haml", ".slim", ".sass", ".coffee", ".nim", ".fs", ".hs"})  # Indentation has a meaning there.
MEMBERED = frozenset({".cc", ".cpp", ".cxx", ".h", ".hpp"})  # A constructor sets its members there before its body.
BRACES = _line_mutants.SCRIPTS | MEMBERED | {".java", ".cs", ".c", ".dart", ".php", ".groovy", ".sh", ".bash"}
VALUES = r"const|let|var|val|static|type"
KINDS = (r"function\s*\*?|def|defp|defmacrop?|defmodule|fn|fun|func(?:\s*\([^)\n]*\))?|sub|class|struct|enum|interface|trait|module|mod|namespace|object|record|protocol|extension|actor"
         rf"|model|message|service|rpc|{VALUES}")
MADE = r"(?i:create\s+(?:or\s+replace\s+)?(?:unique\s+|temp(?:orary)?\s+|materialized\s+)*(?:table|view|function|procedure|trigger|policy|index|type)\s+(?:if\s+not\s+exists\s+)?)"
SQL_END = re.compile(r"(?:[^;$]|\$(\w*)\$[\s\S]*?\$\1\$|\$)*;?")
SQL_BLOCK = re.compile(r"\b(?:(?P<ends>END)(?:\s+(?:(?P<inner>IF|LOOP|WHILE|REPEAT|FOR)|CASE)\b)?|BEGIN|CASE)\b", re.IGNORECASE)
MEMBERS = re.compile(r"\s*(?:noexcept\b\s*)?:(?!:)")
MEMBER = re.compile(r"[\s,:]*[\w:<>]+\s*(?=[({])")
STOP = re.compile(r"[;\n()\[\]{}]")
ENTRY = re.compile(r"""\.\.\.|(?:(?:async|get|set|static)\s+|\*\s*)*(?:[\w$]+|"[^"]*"|'[^']*'|\[[^\]]*\])\s*(?:[:(=]|$)""")  # How an entry of an object begins.
MIDDLE = re.compile(r"\s*(?:else|elsif|elif|when|rescue|ensure|catch|then)\b")  # A line of a block that stands no further to the right than its first,
CLOSES = re.compile(r"\s*(?:end\b|[)\]}\"'`])")  # and its last.
CALLING = "return|await|throw|new|else|case|yield|in|of|typeof|delete"  # What follows one of these is a call.
BODY = re.compile(r"\s*(?![?&|,.+*/%]|-(?!>))[^;{}()=]*(?:\{|=>)")  # What follows the parameters of a method.
TITLE = re.compile(r"""(["'`])((?:\\.|(?!\1)[^\\\n]){6,200})\1""")  # What a test may be called.
HOLDER = re.compile(r"\b(?:class|struct|trait|interface|module|mod|namespace|object|enum|impl(?:\s*<[^{;]*?>)?(?:\s+[\w:]+(?:<[^{;]*?>)?\s+for)?)\s+(?:\w+::)*(\w+)|\bfunc\s*\([^()]*?(\w+)\s*\)")
HEAD = r"(?:where|extends|implements|throws|with)\b"  # How a line begins that belongs to the head of a definition above it.
CARRIED = re.compile(rf"{_line_mutants.GOES_ON.pattern}|\{{|else\b|{HEAD}")
CLAUSE = re.compile(r"\s*(?:if|elif|else|for|while|with|try|except|finally|def|class|async|case)\b")  # A colon ends such a line of Python, or what it says stands behind it.
SIGN = re.compile(r"[()\[\]{};]|:(?!=)")
LONE = re.compile(r"(?:(?<![\w\])])|\b(?:return|yield|in|not|and|or|is|if|else|assert|for|from))\([^(),]*,$")  # `(a,)` is a tuple of one, `f(a,)` a call.


class Place(NamedTuple):
    """Code that a citation names: its lines, how much of it is no layout, and what tells it from any other."""
    cited: str
    file: str
    first: int
    last: int
    size: int
    sha: str

    @property
    def by_lines(self) -> str:
        """The citation that names it by its lines."""
        return f"{self.file}#L{self.first}" + (f"-L{self.last}" if self.last > self.first else "")


class Seen(NamedTuple):
    """What became of saved code: `same`, `moved` within its file, `changed` or `gone`, or `taken`: it stands as it was, but
    its name finds other code now."""
    state: str
    why: str = ""
    place: Place | None = None


class Gone(ValueError):
    """The cited code is not there."""


class Files:
    """The project's files as code, each read once and none from outside its folder."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._read: dict[str, _scanned_code.Code] = {}

    def written(self, name: str) -> str:
        """A file as it is written, comments and all."""
        if not os.path.isfile(self.root / name):
            raise Gone(f"{name} is not there.")
        if not _storage.holds(self.root, _storage.real_path(self.root / name)):
            raise ValueError(f"{name} leads out of the project.")
        return _scanned_code.written(self.root / name)

    def read(self, name: str) -> _scanned_code.Code:
        if name not in self._read:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or re.match(r"[A-Za-z]:", name):
                raise ValueError(f"{name} is no path from the project's top.")
            self._read[name] = _scanned_code.Code(self.written(name), path.suffix.lower())
        return self._read[name]


def split(cited: str) -> tuple[str, str]:
    """The file of a citation, and the name or the lines in it."""
    match = CITED.fullmatch(cited.strip())
    if not match:
        raise ValueError(f"{cited!r} is no citation: write path#name or path#L10-L42.")
    lines = f"L{match['first']}-L{match['last'] or match['first']}" if match["first"] else ""
    return match["file"], match["name"] or lines


def _titled(own: str) -> str:
    """A test that goes by a sentence: `it("adds a product", …)`, `t.Run("adds", …)`, `it "adds" do`."""
    return rf"(?<=[\w\])])\s*\(?\s*([\"'`]){own}\1\s*(?:,|do\b|\)?\s*\{{)"


def _patterns(name: str, suffix: str) -> Iterator[tuple[str, str]]:
    """How a language writes the definition of a name, each with how its end is found."""
    own = rf"(?P<own>[`\"]?{re.escape(name)}[`\"]?(?![\w$]))"
    yield rf"\b(?P<kind>{KINDS})\s+(?:[\w$]+(?:\.|::))*{own}", "block"
    yield _titled(own), "call"
    if suffix == ".sql":
        yield rf"\b{MADE}(?:\"?\w+\"?\.)?{own}", "sql"
    if suffix in BRACES:
        yield rf"^[ \t]*(?:(?:\[[^\]\n]*\]|@[\w.]+\([^()\n]*\))[ \t]*)*(?:(?!(?:{CALLING})\b)[\w@<>\[\],.?*&:]+[ \t]+)*(?:\w+::)?(?<![\w$.]){own}\s*(?:<[^<>()]*>)?\(", "method"
    if suffix in _line_mutants.SCRIPTS:
        yield rf"^[ \t]*[\"']?{own}[\"']?\s*:", "entry"
        yield rf"^[ \t]*(?:(?:static|public|private|protected|readonly|override)\s+)*{own}\s*=(?![=>])", "statement"
    yield rf"^[ \t]*(?:[\w$]+(?:\.|::))*{own}\s*(?::[^=\n]+)?=(?![=>~])", "statement"


def _statement(code: _scanned_code.Code, start: int) -> int:
    """Where a statement ends: at its semicolon, or with the first line outside brackets that nothing carries on."""
    at = start
    while stop := STOP.search(code.bare, at):
        if stop[0] in "([{":
            at = code.end(stop.start()) + 1
        elif stop[0] in ")]}":
            return stop.start()
        elif stop[0] == ";":
            return stop.end()
        elif after := code.string_end(stop.start()):
            at = after
        elif _line_mutants.RUNS_ON.search(code.bare[start:stop.start()].rstrip()) or CARRIED.match(code.bare[stop.end():stop.end() + 200].lstrip()):
            at = stop.end()
        else:
            return _below(code, start, stop.start())
    return len(code.bare)


def _margin(line: str) -> int:
    return len(line.expandtabs()) - len(line.expandtabs().lstrip())


def _below(code: _scanned_code.Code, start: int, end: int) -> int:
    """The end of the lines below that stand further to the right than the one that begins here, and of the one that closes them."""
    margin, last, at = _margin(code.bare[code.bare.rfind("\n", 0, start) + 1:end]), end, end
    while at < len(code.bare):
        line, at = at + 1, _line_end(code, at + 1)
        if not (row := code.bare[line:at]).strip():
            continue
        further = _margin(row) > margin or last > end and bool(MIDDLE.match(row))
        if further or last > end and CLOSES.match(row):
            last = at
        if not further:
            break
    return last


def _to_end(code: _scanned_code.Code, line: int) -> int:
    """Where the block ends that opens on this line and closes with `end` below it."""
    after = _line_end(code, line)
    while after < len(code.bare) and re.search(r"[,(]\s*$", code.bare[line:after]):
        after = _line_end(code, after + 1)
    opened = code.bare[line:after]
    if re.search(r"\bend\s*$|\bdo:|\bdef\s+[\w.]+[?!]?(?:\([^)]*\)\s*|\s+)=", opened):
        return _below(code, line, after)
    if (brace := opened.rfind("{")) >= 0 and not re.search(r"\bdo\s*(?:\|[^|]*\|)?\s*$|^\s*(?:def|class|module)\b", opened):  # Ruby's `it("adds") { … }`
        return _line_end(code, code.end(line + brace))
    margin = re.escape(opened[:len(opened) - len(opened.lstrip(" \t"))])
    closed = re.compile(rf"^{margin}end\b[^\n]*", re.MULTILINE).search(code.bare, after)
    return closed.end() if closed else after


def _sql_end(code: _scanned_code.Code, start: int) -> int:
    """Where a statement of SQL ends: at its semicolon, or at the one behind the END of its block."""
    end, depth = SQL_END.match(code.bare, start).end(), 0
    if "$" not in code.bare[start:end] and re.search(r"\bBEGIN\b", code.bare[start:end], re.IGNORECASE):
        for word in SQL_BLOCK.finditer(code.bare, start):
            depth += 0 if word["inner"] else -1 if word["ends"] else 1
            if not depth:
                return SQL_END.match(code.bare, word.end()).end()
    return end


def _past(code: _scanned_code.Code, opening: int) -> int:
    """Where the parameters end that open here and, in C++, the members that a constructor sets before its body."""
    at = code.end(opening) + 1
    if code.suffix in MEMBERED and (begun := MEMBERS.match(code.bare, at)):
        at = begun.end()
        while member := MEMBER.match(code.bare, at):
            at = code.end(member.end()) + 1
    return at


def _line_end(code: _scanned_code.Code, at: int) -> int:
    return found if (found := code.bare.find("\n", at)) >= 0 else len(code.bare)


def _span(code: _scanned_code.Code, match: re.Match[str], suffix: str, how: str) -> tuple[int, int]:
    """From the marks above a definition to its end."""
    line = code.bare.rfind("\n", 0, match.start("own")) + 1
    kind = match.groupdict().get("kind") or ""
    if how == "sql":
        return match.start(), _sql_end(code, match.start())
    if suffix in ENDED:
        return line, _statement(code, line) if how == "statement" else _to_end(code, line)
    if how == "entry":
        opening = max((start for start, end in code.closing.items() if start < match.start("own") <= end and code.bare[start] == "{"), default=None)
        parts = code.parts(opening) if opening is not None else []
        if (at := next((number for number, (start, end) in enumerate(parts) if start <= match.start("own") < end), None)) is None:
            return line, _statement(code, line)
        last = at
        while last + 1 < len(parts) and not ENTRY.match(code.bare, *parts[last + 1]):  # A comma between `<` and `>` parts nothing.
            last += 1
        return parts[at][0], parts[last][1]
    begin = match.start() if kind and not code.python else line
    start = _scanned_code.first_mark(code, begin)
    if how == "statement" or suffix in UNMARKED or re.fullmatch(VALUES, kind) and suffix != ".rs":
        return start, _statement(code, match.start("own"))
    end = begin + len(code.block(begin, len(code.bare)))
    if how == "method" and suffix in MEMBERED:
        end = code.end(code.bare.find("{", _past(code, match.end() - 1))) + 1
    while "{" not in code.bare[begin:end] and (more := re.compile(rf"\s*(?={HEAD})").match(code.bare, end)):
        end = more.end() + len(code.block(more.end(), len(code.bare)))
    return start, max(end, match.end("own"))


def _depth(code: _scanned_code.Code, at: int) -> int:
    if code.suffix in ENDED | LAID_OUT:
        line = code.bare.rfind("\n", 0, at) + 1
        return len(re.match(r"[ \t]*", code.bare[line:])[0])
    return sum(start < at < end for start, end in code.closing.items() if code.bare[start] == "{")


def _spans(code: _scanned_code.Code, suffix: str, name: str) -> list[tuple[int, int]]:
    """Where a name is defined; `Cart.add` is the `add` of `Cart`."""
    holder, _, own = name.rpartition(".") if re.fullmatch(r"[\w$]+(?:\.[\w$?!]+)+", name) else ("", "", name)
    found: dict[int, tuple[int, int]] = {}
    inside = [*_spans(code, suffix, holder.rpartition(".")[2]), *_impls(code, suffix, holder)] if holder else []
    for pattern, how in _patterns(own, suffix):
        for match in re.compile(pattern, re.MULTILINE).finditer(code.text):
            at = match.start("own")
            if at in found or code.bare[match.start()] != code.text[match.start()] or how == "method" and not BODY.match(code.bare, _past(code, match.end() - 1)):
                continue  # Named already, written in a string, or only called.
            before = code.text[code.text.rfind("\n", 0, at) + 1:at]
            if not holder or any(start < at < end for start, end in inside) or re.search(rf"\b{re.escape(holder.rpartition('.')[2])}\b", before):
                found[at] = _span(code, match, suffix, how)
    return list(dict.fromkeys(span for _, span in sorted(found.items())))


def _impls(code: _scanned_code.Code, suffix: str, holder: str) -> Iterator[tuple[int, int]]:
    """The blocks that give a Rust type its functions."""
    if suffix == ".rs":
        for match in re.finditer(rf"\bimpl\b[^{{;]*\b{re.escape(holder)}\b[^{{;]*(\{{)", code.bare):
            yield match.start(), code.end(match.start(1))


def _absent(code: _scanned_code.Code, file: str, name: str) -> str:
    """That a file lacks what was cited, with the title in it that says more, or less, than the citation."""
    wanted = name.casefold()
    near = [match[2] for match in TITLE.finditer(code.text) if (title := match[2].casefold()) in wanted or wanted in title]
    return ((f"{file} defines no {name}." if re.fullmatch(r"[\w$.?!]+", name) else f"{file} holds nothing called “{name}”.")
            + (f" Near it: “{max(near, key=len)}”." if near else ""))


def _held(code: _scanned_code.Code, file: str, name: str) -> dict[str, tuple[int, int]]:
    """Where a name is defined once inside a class or the like, by the citation that says so."""
    holders = dict.fromkeys(match[1] or match[2] for match in HOLDER.finditer(code.bare))
    return {f"{file}#{holder}.{name}": spans[0] for holder in holders if len(spans := _spans(code, code.suffix, f"{holder}.{name}")) == 1}


def _defined(code: _scanned_code.Code, file: str, name: str) -> tuple[int, int]:
    """The one definition of a name that a person means by it."""
    suffix = PurePosixPath(file).suffix.lower()
    spans = _spans(code, suffix, name)
    if not spans:
        raise Gone(_absent(code, file, name))
    if suffix in (".ex", ".exs") and len(spans) > 1:
        return spans[0][0], max(end for _, end in spans)  # The clauses of one function.
    if len(spans) > 1:
        spans = [span for span in spans if not any(other != span and other[0] <= span[0] and span[1] <= other[1] for other in spans)]
        least = min(_depth(code, start) for start, _ in spans)
        spans = [span for span in spans if _depth(code, span[0]) == least]
        spans = [span for span in spans if "{" in code.bare[slice(*span)] or code.python] or spans  # A signature alone says less than its body.
    if len(spans) > 1:
        lines = ", ".join(str(code.line(start)) for start, _ in spans[:5])
        raise ValueError(f"{file} defines {name} {len(spans)} times (lines {lines}): cite {' or '.join(list(_held(code, file, name))[:4]) or 'the lines, as in path#L10-L42'}.")
    if spans[0][1] - spans[0][0] >= _scanned_code.BODY_CHARS:
        raise ValueError(f"{name} in {file} is too long to say where a behavior lives: cite the part that does it.")
    return spans[0]


def _rows(held: str, python: bool) -> Iterator[tuple[int, int, float]]:
    """The lines of this code, each with how far in it stands. What follows a colon or a semicolon of Python is a line of its own."""
    depth, heads = 0, False
    for line in re.finditer(r"[^\n]+", held):
        begin, margin = line.start(), float(_margin(line[0]))
        heads = bool(CLAUSE.match(line[0])) if not depth else heads
        for sign in SIGN.finditer(line[0]) if python else ():
            if sign[0] in "([{)]}":
                depth = max(0, depth + (1 if sign[0] in "([{" else -1))
            elif not depth and (sign[0] == ";" or heads):
                yield begin, line.start() + (sign.start() if sign[0] == ";" else sign.end()), margin
                begin, margin, heads = line.start() + sign.end(), margin + (0.5 if sign[0] == ":" else 0), False
        yield begin, line.end(), margin


def plain(code: _scanned_code.Code, start: int, end: int, laid_out: bool = False) -> str:
    """What this code says, without comments and layout: what stands in a string stays as it is."""
    pieces: list[str] = []
    levels: list[float] = []
    depth = 0
    held = code.whole[start:end]
    for begin, until, indent in _rows(held, code.python) if laid_out else [(0, len(held), 0.0)]:
        words = [code.text[start + word.start():start + word.end()] for word in re.compile(r"\S+").finditer(held, begin, until)]
        if not words:
            continue
        if laid_out and depth <= 0:
            while levels and indent < levels[-1]:
                levels.pop()
            if not levels or indent > levels[-1]:
                levels.append(indent)
            pieces.append(f"\n{len(levels)}:")
        for word in words:
            last = pieces[-1] if pieces else ""
            if last.endswith(",") and word[0] in ")]}" and not (code.python and word[0] == ")" and LONE.search("".join(pieces[-12:]))):
                pieces[-1] = last = last[:-1]  # Formatters add this one.
            pieces += [" ", word] if re.search(r"[\w$]$", last) and re.match(r"[\w$]", word) else [word]
        depth += sum(held.count(one, begin, until) for one in "([{") - sum(held.count(one, begin, until) for one in ")]}")
    return "".join(pieces)


def _hashed(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _size(bare: str) -> int:
    """How many characters of code are no layout: blanks, line ends and the commas that formatters add."""
    return len(bare) - sum(map(bare.count, " \t\r\f\v\n,"))


@functools.lru_cache(maxsize=16)
def _sizes(bare: str) -> tuple[int, ...]:
    """The size of a file's code up to each of its line ends."""
    return tuple(accumulate(map(_size, bare.split("\n")), initial=0))


def _place(code: _scanned_code.Code, cited: str, file: str, start: int, end: int) -> Place:
    laid_out = PurePosixPath(file).suffix.lower() in LAID_OUT
    held = code.bare[start:end]
    if not (size := _size(held)):
        raise ValueError(f"{cited} holds no code.")
    return Place(cited, file, code.line(end - len(held.lstrip())), code.line(start + len(held.rstrip()) - 1), size, _hashed(plain(code, start, end, laid_out)))


def rows(files: Files, place: Place) -> list[int]:
    """Which lines of a place hold code. Comments between them come and go without a change to it."""
    lines = files.read(place.file).bare.split("\n")
    return [number for number in range(place.first, place.last + 1) if lines[number - 1].strip()]


def find(files: Files, cited: str) -> Place:
    """The code that a citation names. Raises `Gone` where it is not there, ValueError where it is not clear."""
    file, name = split(cited)
    code = files.read(file)
    if not (lines := LINES.fullmatch(name)):
        if not name and code.bare.count("\n") > LONGEST:
            raise ValueError(f"{file} has more than {LONGEST} lines: write {file}#name or {file}#L10-L42.")
        return _place(code, cited, file, *(_defined(code, file, name) if name else (0, len(code.bare))))
    first, last = int(lines[1]), int(lines[2] or lines[1])
    if not 1 <= first <= last or last - first >= LONGEST:
        raise ValueError(f"{cited} spans no lines, or more than {LONGEST}.")
    if last > code.bare.count("\n") + 1:
        raise Gone(f"{file} has no line {last}.")
    return _place(code, cited, file, code.start(first), _line_end(code, code.start(last)))


def _alike(code: _scanned_code.Code, cited: str, file: str, size: int, sha: str) -> list[Place]:
    """All lines of a file that say this, however they are laid out there."""
    sizes = _sizes(code.bare)
    ends = {after: line for line, (before, after) in enumerate(pairwise(sizes), 1) if after > before}
    spans = [(line, ends[before + size]) for line, (before, after) in enumerate(pairwise(sizes), 1) if after > before and before + size in ends]
    places = [_place(code, cited, file, code.start(first), _line_end(code, code.start(last))) for first, last in spans]
    return [place for place in places if place.sha == sha]


def saved(files: Files, cited: str) -> dict[str, Any]:
    """What to keep of the code that a citation names, so that `compare` can tell what became of it."""
    place = find(files, cited)
    kept = {"lines": [place.first, place.last], "size": place.size, "sha": place.sha}
    if LINES.fullmatch(split(cited)[1]) and len(alike := _alike(files.read(place.file), cited, place.file, place.size, place.sha)) > 1:
        kept["alike"] = [next((number for number, one in enumerate(alike, 1) if one.first >= place.first), 1), len(alike)]  # Which it is of the lines that say the same.
    return kept


def compare(files: Files, cited: str, saved: dict[str, Any]) -> Seen:
    """What became of the code that was saved for a citation."""
    file, name = split(cited)
    number, count = saved.get("alike", (1, 1))
    try:
        place = find(files, cited)
    except Gone as error:
        place, reason = None, str(error)
        state = "gone"
    except ValueError as error:
        place, reason, state = None, str(error), "changed"
    else:
        state, reason = "same" if place.sha == saved["sha"] else "changed", ""
    if LINES.fullmatch(name) and (state != "same" or count > 1):
        with contextlib.suppress(ValueError):  # Without the file, nothing moved in it.
            alike = _alike(files.read(file), cited, file, saved["size"], saved["sha"])
            if len(alike) == count and (own := alike[number - 1]) != place:  # With one more or less, nobody can say which of them it is.
                return Seen("moved", f"now {own.by_lines}", own)
    elif state == "changed" and place and name:
        code = files.read(file)
        for at in _spans(code, code.suffix, name):
            if (own := _place(code, cited, file, *at)).sha == saved["sha"]:
                closer = next((one for one, span in _held(code, file, name).items() if span == at), own.by_lines)
                return Seen("taken", f"{cited} finds other code now, on line {place.first}: what was recorded is {closer}", own)
    return Seen(state, reason, place)


def elsewhere(files: Files, names: Iterable[str], cited: str, saved: dict[str, Any]) -> str | None:
    """Where the same code stands now that left its file: under its name in another, or on lines of a file called the same."""
    file, name = split(cited)
    suffix = PurePosixPath(file).suffix
    for other in names:
        if other == file or not other.endswith(suffix):
            continue
        with contextlib.suppress(ValueError):  # It can't be read, or does not define that name once.
            if LINES.fullmatch(name):
                if PurePosixPath(other).name == PurePosixPath(file).name and (moved := _alike(files.read(other), cited, other, saved["size"], saved["sha"])):
                    return moved[0].by_lines
            elif name and re.search(rf"\b{re.escape(name.rpartition('.')[2])}(?![\w$])", (code := files.read(other)).text) and _place(code, cited, other, *_defined(code, other, name)).sha == saved["sha"]:
                return f"{other}#{name}"
    return None
