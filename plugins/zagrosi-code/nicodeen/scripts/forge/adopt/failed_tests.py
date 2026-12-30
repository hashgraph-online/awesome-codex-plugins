"""Tell from what a test command printed which tests failed, and whether a cited one is among them.

Runners name passing tests too, and many tests can share a name. So only a line that reports a failure counts, and where
a name is used more than once, what the runner says around it has to point to the cited test more than to any other."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import contextlib
import functools
from pathlib import PurePosixPath
import re
from typing import NamedTuple

from ..core import redaction as _redaction
from . import code_places as _places

# How runners report a failure, each on a line of its own. The first that fits a line names its test.
REPORTS = [re.compile(pattern) for pattern in (
    r"(?:\[gw\d+\] \[ *\d+%\] )?(?:FAILED|ERROR|SUBFAILED(?:\[.*?\]|\(.*?\))*) (?P<id>\S+\.\w+(?:::.*?)?)(?: - .*)?",  # pytest
    r"(?:FAIL|ERROR): (?P<id>\w.*)",  # unittest, Django
    r"\s*(?:---|===) FAIL: (?P<id>\S.*?) \([\d.]+s\)",  # Go, gotestsum
    r'\{.*"Action":"fail","Package":"(?P<under>[^"]+)","Test":"(?P<id>[^"]+)".*',  # go test -json
    r"test (?P<id>\S+).* \.\.\. .*FAILED", r"(?P<id>\S+) --- FAILED", r"---- (?P<id>\S+) stdout ----",  # cargo test
    r"\s*(?:FAIL|TIMEOUT|SIG\w+) \[ *[\d.]+s\] (?:\( *\d+/\d+\) )?(?P<id>\S+ \S+)",  # cargo nextest
    r"\s*(?:\[FAIL\]|FAIL(?:ED)?)\s+(?P<id>\S.*)",  # Jest, Vitest, Pest, Ginkgo
    r"\s*(?:[✕×✖✗✘⨯●]|\(fail\)|not ok \d+)\s+(?:\[fail\]: |\d+ |- |Test )?(?P<id>\S.*)",  # Jest, Vitest, node:test, Playwright, AVA, TAP, Bats, Swift Testing, Bun
    r"(?:rspec|cucumber) (?P<id>\S+ # .*)", r"\s*(?P<number>\d+)\) (?P<id>\S.*)",  # RSpec, Mocha, Jasmine, Minitest, PHPUnit, ExUnit, Playwright
    r"\[ERROR\]\s+(?P<id>\S.*)", r"\s*Failed (?P<id>\S.*) \[[^\]]*\]", r"\[xUnit.*?\]\s+(?P<id>\S.*) \[FAIL\]", r"\[  FAILED  \] (?P<id>\S+).*",  # Maven, .NET, xUnit, GoogleTest
    r"Test Case '(?:-\[)?(?P<id>.+?)\]?' failed .*", r"\d\d:\d\d \+\d+.* -\d+: (?P<id>\S.*) \[E\]", r"(?P<id>\S.* => \S+:\d+:\d+)",  # XCTest, Dart, Deno
    r"\s*(?P<id>[^\s{].*?)\s+(?:\.\.\. |\*+ )?\(?(?:FAILED|FAIL)\b.*",  # Deno, Gradle, Karma, ScalaTest, Hspec, unittest -v
)]
PASSED = re.compile(r"\s*(?:[✓✔√]|ok\b|PASS|--- PASS|=== RUN|\d+ passing).*|.*(?:\bok|PASSED)(?: +\[ *\d+%\])?")
SUMMED = re.compile(r"\W+|[|(=*].*|.*:|\d+ \w+.*(?:pass|fail)\w*.*|failing tests|Console|> Task .*|Suite .*|run with \d+ tests?.*|.*Executed \d+ of \d+.*")  # Counts and headings that look like a report.
PATH = r"(?:[\w@+./\\$-]|\[+[\w.-]+\]+|\([\w.-]+\))+\.\w+"  # A folder can be `[id]` or `(shop)`.
ABOVE = re.compile(rf"\s*(?:FAIL|PASS|❯|✓|test at|Running:?|running \d+ tests? from)\s+(?P<file>{PATH})(?::(?P<line>\d+))?(?:[\s:(].*)?|(?P<alone>{PATH}):"  # The file that the next ones stand in,
                   r"|\s*Running unittests \S+ \(.*?(?P<crate>[\w-]+)-[0-9a-f]+(?:\.exe)?\)|\s+(?:FAIL|PASS)  (?P<class>\w+\\[\w\\]+)")  # or the crate or class.
BELOW = re.compile(rf"(?:FAIL|ok)\s+(?P<package>\S+)\s+(?:[\d.]+s|\(cached\)|\[).*|# \(in test file (?P<file>{PATH}), line (?P<line>\d+)\)|\s*location: '(?P<at>{PATH}):(?P<row>\d+):\d+'")  # The one of those above.
OWN = re.compile(rf"(?:\[[^\]]*\] › )?(?P<file>{PATH})(?::(?P<line>\d+))?(?::\d+)?(?=::| [>›#] |$)|.* (?:\[|=> |# )(?P<at>{PATH}):(?P<row>\d+)(?::\d+)?\]?")  # The one that a test's own name says.
PLACE = re.compile(rf"({PATH})(?:\"?,? line |:line |:| (?=\d+:\d+\s))(\d+)")
APART = re.compile(r"={3,}(?: .* ={3,})?")  # What pytest and unittest put between a report and what is no part of it.
RUNNING, RUNS = re.compile(r" +(?:Running (?:unittests )?\S+ \(.*\)|Doc-tests \S+)"), re.compile(r"running \d+ tests?")  # What cargo says of one program with tests, and that program itself.
TOOK = re.compile(r"\s*[(\[]\s*\d[\d.,]*\s?(?:[mµn]?s|secs?|m ?\d.*s)[)\]]$")
MARKED, FAST = re.compile(r"\s*[✕×✖✗✘⨯]"), re.compile(r"\s+\d[\d.,]*\s?[mµ]?s$")  # A mark at the start of a line, where Vitest writes the time without brackets.
FILLED = re.compile(r"%[a-z]|\$\{[^}]*\}|\$\w+|#\{[^}]*\}")  # What a runner puts a value in for.
BEFORE = r"(?:^|[›>→#:/\\.(\[\"'“` ]\s*|\btest_(?:\d+_)?)"
AFTER = r"(?=\s*(?:$|[›>→#:/\\.(\[\"'”`)\]]|with data set\b))"
QUOTED = r"([\"'`])((?:(?!\1)[^\n\\]|\\.){1,200})\1"
NAMED = re.compile(rf"{QUOTED}|\b(?:def|fn|fun|func|function|void|Task|class|struct|enum|module|mod|namespace|object|describe|context)\s+(?:\([^)\n]*\)\s*)?([\w.:]+)")
UNSAID = frozenset({"src", "mod", "lib", "main", "index", "__init__"})  # Parts of a path that a runner leaves out.
LONG = 2000  # Characters of a line that no runner writes to report a test.
CASE = re.compile(r"(?P<of>.*?)(?:\[[^\]]*|\((?![\w.$:\\]+\))[^)]*|(?<=\w)/|\bwith data set [^()]*)$")  # Where a name stands that only tells one case of a test from the next.
HOOK = re.compile(r"(?:setUp|tearDown)Class \((?P<held>[\w.]+)\)")  # What unittest runs around the tests of a class.
HOLDS = re.compile(r"(?<![\w.])(?:test|it|describe|suite|specify|context|Deno\.test)(?:\.\w+)*\s*\(|\bdef test|\bfunc Test")  # A file that says itself what its tests are.


class Failed(NamedTuple):
    """A test that failed as its runner names it, the file, package or crate it is listed under, and the files and lines
    that the report goes on to name."""
    id: str
    under: str = ""
    places: tuple[tuple[str, int], ...] = ()


class Defined(NamedTuple):
    """A test in its file, and the names of the blocks around it: empty where a name is computed. `titled` ones go by a
    text instead of the name of a function."""
    file: str
    first: int
    last: int
    around: tuple[str, ...]
    titled: bool


def _numbered(own: str, after: list[str], margin: int) -> str:
    """The whole name of a failure in a numbered list: Mocha writes each title on a line of its own, Minitest the name below."""
    if own in ("Failure:", "Error:"):
        return after[0].removesuffix(":") if after else own
    titles = [own]
    for line in after:
        if titles[-1].endswith(":") or len(line) - len(line.lstrip()) <= margin + 4:
            break
        titles.append(line.strip())
    return " › ".join(titles).removesuffix(":") if titles[-1].endswith(":") else own


def _untimed(own: str, line: str) -> str:
    """The name of a test without the seconds that it took. Those stand in brackets, or they can belong to the name."""
    own = own.rstrip("─ ")
    cut = TOOK.sub("", own)
    return FAST.sub("", own) if cut == own and MARKED.match(line) else cut


def _report(lines: list[str], number: int, title: str) -> tuple[str, str]:
    """The test that this line says has failed, and the package it names for it."""
    line = lines[number]
    if line in ("Failure:", "Error:"):  # Rails
        return "".join(lines[number + 1:number + 2]).removesuffix(":"), ""
    if not (match := next(filter(None, (report.fullmatch(line) for report in REPORTS)), None)):
        return "", ""
    own, named = match["id"].strip(), match.groupdict()
    if named.get("number"):
        own = _numbered(own, lines[number + 1:number + 9], len(line) - len(line.lstrip()))
    elif title and re.match(r"not ok \d+ [^-]", line):  # tape: a test is the heading of its assertions.
        own = f"{title} › {own}"
    own = _untimed(own, line)
    return ("" if SUMMED.fullmatch(own) else own), named.get("under") or ""


def _lines(printed: str) -> list[str]:
    return _redaction.ANSI.sub("", printed).replace("\r\n", "\n").split("\n")


def read(*streams: str) -> list[Failed]:
    """The tests that the output of one run reports as failed. Each stream is read by itself: what a compiler warns of on
    the other one is no part of a report."""
    texts = [_lines(stream) for stream in streams]
    named = [line for lines in texts for line in lines if RUNNING.fullmatch(line)]
    for lines in texts:  # cargo names the file of tests on one stream, and on the other what became of them.
        begun = [number for number, line in enumerate(lines) if RUNS.fullmatch(line)]
        if len(begun) == len(named) and not any(map(RUNNING.fullmatch, lines)):
            for number, line in zip(begun, named):
                lines[number] = line
    return [one for lines in texts for one in _read(lines)]


def _read(lines: list[str]) -> list[Failed]:
    found: list[tuple[str, str, list[tuple[str, int]]]] = []
    open_, under, at, title = 0, "", [], ""
    listing = reading = False
    for number, line in enumerate(lines):
        if len(line) > LONG:
            continue
        if below := BELOW.fullmatch(line):
            file, row = below["file"] or below["at"], below["line"] or below["row"]
            found[open_:] = [(own, group or below["package"] or file, [*places, *([(file, int(row))] if file else [])]) for own, group, places in found[open_:]]
            open_, reading = len(found), False
            continue
        if APART.fullmatch(line):
            reading = False
        if above := ABOVE.fullmatch(line):
            under, at = above["file"] or above["alone"] or above["crate"] or above["class"], [(above["file"], int(above["line"]))] if above["line"] else []
            if above["class"] or line.startswith("test at "):  # The place that Node names is of the next one, not of the last.
                continue
        if line.startswith("# "):
            title = line[2:]
        listing = line == "failures:" or listing and line.startswith("    ")  # cargo's own list, at the end
        own, package = (line.strip(), "") if listing and line != "failures:" else _report(lines, number, title)
        if own:
            said = OWN.match(own)
            file, row = (said["file"] or said["at"], said["line"] or said["row"]) if said else ("", None)
            if said and said["at"]:
                own = re.sub(r"\W+$", "", own[:said.start("at")])
            found.append((own, file or package or under, [(file, int(row))] if row else at or [(path, int(row)) for path, row in PLACE.findall(line)]))
            at, reading = [], True
        elif PASSED.fullmatch(line):
            reading = False
        elif reading and not line.startswith("{"):
            found[-1][2].extend((file, int(row)) for file, row in PLACE.findall(line))
    # Many runners name a failure first as it happens and again with all there is to say about it, some also its file.
    whole = [own for own, _, places in found if places]
    headed = {group for own, group, _ in found if own != group}
    return [Failed(own, group, tuple(places)) for own, group, places in found
            if own not in headed and (places or not any(other == own or other.endswith(f" {own}") for other in whole))]


def _spelled(name: str) -> str:
    """A name or a title as runners print it: Go and Rails put a line below for each space."""
    return ".+?".join(r"[\s_]+".join(map(re.escape, piece.split(" "))) for piece in FILLED.split(name))


@functools.lru_cache(maxsize=4096)
def _printed(own: str) -> re.Pattern[str]:
    return re.compile(rf"{BEFORE}(?P<own>{_spelled(own)}){AFTER}")


def _names(text: str) -> Iterator[tuple[str, int]]:
    """What goes by a name or a title in this code, and where."""
    for match in NAMED.finditer(text):
        yield match[2] or match[3], match.start()


def _plain(name: str) -> str:
    """A name as it reads whether a runner writes its spaces as such or, like Go and Rails, as lines below."""
    return " ".join(re.sub(r"^test_(?:\d+_)?", "", name).replace("_", " ").split())


class Finder:
    """Finds cited tests among the ones that failed. `tests` lists the files that can hold a test."""

    def __init__(self, files: _places.Files, tests: Callable[[], Iterable[str]], argv: list[str]) -> None:
        self.files, self.tests = files, tests
        self.argv = [word.replace("\\", "/").removeprefix("./").removesuffix("/...").rstrip("/") for word in argv]
        self._known: dict[tuple[str, str], list[Defined]] = {}
        self._cited: dict[str, tuple[range, list[tuple[str, Defined]]]] = {}
        self._paths: dict[tuple[str, str], str] = {}
        self._others: dict[tuple[str, str], bool] = {}

    def among(self, failed: list[Failed], cited: str) -> bool:
        """Whether a cited test, or one within the cited lines, is one that failed."""
        file, name = _places.split(cited)
        if not failed:  # No runner that is known here: the command itself has to say that it runs this test and no other.
            own = re.compile(rf"(?<![\w-]){re.escape(name.rpartition('.')[2])}(?![\w-])")
            return self._alone(file) and (not name or any(map(own.search, self.argv)))
        if cited not in self._cited:
            self._cited[cited] = self._within(cited)
        lines, tests = self._cited[cited]
        for one in failed:
            stands = self._file(one.under) if one.under.endswith(PurePosixPath(file).suffix) else ""
            if stands and stands != file:
                continue
            if not name and (stands or self._alone(file)):
                return True
            if (hook := HOOK.match(one.id)) and any(f".{hook['held']}".endswith(f".{'.'.join(filter(None, test.around))}") and PurePosixPath(file).stem in hook["held"].split(".") for _, test in tests if any(test.around)):
                return True
            if any(row in lines and self._file(path, one.under) == file for path, row in one.places) and not self._elsewhere(one, cited, file, lines):
                return True
            if any(self._is(one, test, own, bool(stands)) for own, test in tests):
                return True
        return False

    def unread(self, failed: list[Failed]) -> bool:
        """Whether nothing failed but whole files that have tests in them: they broke before one of those could run."""
        paths = [re.fullmatch(rf"(?:Uncaught error from )?({PATH})(?: \[ .* \]| \(.*\))?", one.id) for one in failed]
        return bool(paths) and all(path and (file := self._file(path[1])) and HOLDS.search(self.files.read(file).text) for path in paths)

    def _file(self, path: str, under: str = "") -> str:
        """The file that a printed path means, or none where it fits more than one that the command runs, as `cart_test.go`
        does in two packages. `under` is the package it is printed for."""
        if (path, under) not in self._paths:
            said = path.replace("\\", "/").removeprefix("./")
            fits = [said] if said in self._all else [file for file in self._listed if file.endswith(f"/{said}")] or sorted((file for file in self._listed if f"/{said}".endswith(f"/{file}")), key=len)[-1:]
            fits = [file for file in fits if self._runs(file)] or fits
            if len(fits) > 1 and under and not under.endswith(PurePosixPath(said).suffix):
                held = [file for file in fits if f"/{under}".endswith(f"/{PurePosixPath(file).parent}")] or [file for file in fits if "/" not in file]
                fits = sorted(held, key=len)[-1:] or fits
            self._paths[path, under] = fits[0] if len(fits) == 1 else ""
        return self._paths[path, under]

    def _elsewhere(self, one: Failed, cited: str, file: str, lines: range) -> bool:
        """Whether a failure goes by the name of a test that stands elsewhere, so that a place in these lines only came up
        on its way."""
        if (one.id, cited) not in self._others:
            said = re.sub(rf"^{PATH}(?::\d+)*(?:::| [>›#] )", "", one.id)
            begins = [0, *(match.end() for match in re.finditer(r"::|[›>→#:/\\.(\[\"'“` ]\s*", said))]
            ends = [len(said), *(match.start() for match in re.finditer(r"\s*[\[(]|(?<=\w)/", said))]
            names = {name for begin in begins for end in ends if begin < end for name in self._all_named.get(_plain(said[begin:end].strip("\"'”` ")), ())}
            tests = [test for own, held in names for test in self._tests(held, own)]
            self._others[one.id, cited] = bool(tests) and not any(test.file == file and test.first <= lines[-1] and lines[0] <= test.last for test in tests)
        return self._others[one.id, cited]

    @functools.cached_property
    def _all_named(self) -> dict[str, set[tuple[str, str]]]:
        """Everything in the files of tests that goes by a name or a title, by how it reads: what it is called, and where."""
        found: dict[str, set[tuple[str, str]]] = {}
        for file in self._listed:
            with contextlib.suppress(ValueError):
                for name, _ in _names(self.files.read(file).text):
                    found.setdefault(_plain(name), set()).add((name, file))
        return found

    @functools.cached_property
    def _all(self) -> frozenset[str]:
        return frozenset(self._listed)

    @functools.cached_property
    def _listed(self) -> list[str]:
        return list(self.tests())

    def _within(self, cited: str) -> tuple[range, list[tuple[str, Defined]]]:
        """The lines of a citation, and every test that is defined there."""
        file, _ = _places.split(cited)
        code = self.files.read(file)
        try:
            place = _places.find(self.files, cited)
        except ValueError:  # A whole file can be longer than what says where a behavior lives.
            lines = range(1, code.text.count("\n") + 2)
        else:
            lines = range(place.first, place.last + 1)
        names = dict.fromkeys(name for name, at in _names(code.text) if code.line(at) in lines)
        return lines, [(own, test) for own in names for test in self._tests(file, own) if test.first in lines]

    def _is(self, one: Failed, test: Defined, own: str, there: bool) -> bool:
        """Whether a failure is this test; `there` says that it stands in the same file."""
        for match in _printed(own).finditer(one.id):
            if case := CASE.fullmatch(one.id[:match.start("own")]):  # Then the test that has this case is named before it.
                holder = next(filter(None, reversed(test.around)), "")
                if not holder or not _printed(holder).search(case["of"].rstrip()):
                    continue
            if (fits := self._fit(one, match, test, there)) and all(fits > self._fit(one, match, other, there) for other in self._shared(own, test.file, there) if other[:2] != test[:2]):
                if not self._longer(one, match, test.file):
                    return True
        return False

    def _longer(self, one: Failed, match: re.Match[str], file: str) -> bool:
        """Whether the report stands in another test of this file, whose name holds more of what failed: `adds a product` is
        no `a product` among those that say what `adds`."""
        rows = [row for path, row in one.places if self._file(path, one.under) == file]
        names = {name for name, _ in _names(self.files.read(file).text) if name in one.id and len(name) > len(match["own"])} if rows else ()
        return any(found.start("own") < match.start("own") and match.end("own") <= found.end("own") for name in names
                   if any(test.first <= row <= test.last for test in self._tests(file, name) for row in rows) for found in _printed(name).finditer(one.id))

    def _fit(self, one: Failed, match: re.Match[str], test: Defined, there: bool) -> tuple[int, ...]:
        """How well a failure points to a test that has its name: nothing where it says that it stands elsewhere."""
        places = [(self._file(path, one.under), row) for path, row in one.places]
        located = any(file == test.file and test.first <= row <= test.last for file, row in places)
        said = left = one.id[:match.start("own")]
        found = missing = 0
        for name in filter(None, reversed(test.around)):
            if ended := re.search(rf"(?:\b|(?=\W)){_spelled(name)}\W*$", left):
                left, found = left[:ended.start()], found + 1
            else:
                missing += 1
        parts = {part.lower() for part in re.split(r"[/.]", str(PurePosixPath(test.file).with_suffix(""))) if part not in UNSAID}
        if test.titled and not located and re.search(r"\w $| [›>→] |^$", said):  # The titles before it have to be those that lead to this test.
            more = re.sub(rf"^.*?{PATH}(?::\d+)*(?: #)?|\[[^\]]*\]|^test\b|\bit $|\S*[.:\\]\S*", "", left)
            if "" not in test.around and set(re.findall(r"\w+", more.lower())) - parts - set(re.findall(r"\w+", " ".join(parts))):
                return ()
            if not there and (held := {file for file, _ in places if file}) and test.file not in held:
                return ()  # The report goes on to name another file of tests.
        qualified = re.match(r"\s*\(([\w.$]+)\)", one.id[match.end():])
        around = set(re.findall(r"\w+", f"{left} {qualified[1] if qualified else ''} {one.under}".lower()))
        holders = sum(bool(qualified and name and re.search(rf"\b{re.escape(name)}\b", qualified[1])) for name in test.around)
        return int(located), holders, -missing, found, len(parts & around), -len(parts - around)

    def _around(self, file: str, line: int) -> tuple[str, ...]:
        """The names on the lines that open the blocks around this one, which stand further to the left."""
        lines = self.files.read(file).text.split("\n")
        margin, found = len(lines[line - 1]) - len(lines[line - 1].lstrip()), []
        for above in reversed(lines[:line - 1]):
            if not margin:
                break
            if above.strip() and (left := len(above) - len(above.lstrip())) < margin and above.strip()[0] not in ")]}":
                margin = left
                found.append(next((name for name, _ in _names(above)), ""))
        return tuple(reversed(found))

    def _shared(self, own: str, file: str, there: bool) -> list[Defined]:
        """Every test of this name that the command can run: in this file and, unless the failure is known to stand there, in any other."""
        found = list(self._tests(file, own))
        if not there:
            alone = self._runs(file)  # A command that names files or folders runs no others.
            for other in self._listed:
                if other != file and other.endswith(PurePosixPath(file).suffix) and (not alone or self._runs(other)):
                    found += self._tests(other, own)
        return found

    def _runs(self, file: str) -> bool:
        """Whether the command names this file or a folder around it."""
        return any(word and f"{file}/".startswith(f"{word.partition('::')[0]}/") for word in self.argv)

    def _alone(self, file: str) -> bool:
        """Whether the command names this file and no other of the tests."""
        words = [f"/{word.partition('::')[0]}" for word in self.argv]
        return any(f"/{file}".endswith(word) for word in words if "." in word) and not any(other != file and (self._runs(other) or f"/{other}" in words) for other in self._listed)

    def _tests(self, file: str, own: str) -> list[Defined]:
        """Where a file defines a test of this name."""
        if (file, own) not in self._known:
            self._known[file, own] = list(self._defined(file, own))
        return self._known[file, own]

    def _defined(self, file: str, own: str) -> Iterator[Defined]:
        try:
            code = self.files.read(file)
        except ValueError:
            return
        suffix = PurePosixPath(file).suffix.lower()
        for start, end in _places._spans(code, suffix, own) if own in code.text else []:
            text = code.text[start:end]
            if suffix != ".rs" or "test" in text.partition("fn ")[0]:  # Tests stand beside the code there.
                first = code.line(start)
                yield Defined(file, first, code.line(max(start, end - 1)), self._around(file, first), any(f"{quote}{own}{quote}" in text for quote in "\"'`"))
