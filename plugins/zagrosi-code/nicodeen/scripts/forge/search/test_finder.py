"""The tests of a source file, by their names and by what they bring in."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
import functools
from itertools import islice, takewhile
from pathlib import Path, PurePosixPath
import posixpath
import re

from ..changes import integrity as _integrity
from ..changes import leftover_comments as _leftover_comments
from ..changes import provenance as _provenance
from ..core import recognize_tests as _recognize_tests
from ..review import doc_check as _doc_check
from .code_search import defined, STYLES
from .imports import bare, ENDINGS, Imports, ROOTS, SCRIPTS, stands_for, TESTS, text_of, without
from .own_code import GREP
from .packages import JVM, sees, space, SPACED
from .request_words import stem, stems

MARK = re.compile(r"(?:^|[._-])(?:tests?|specs?|cy|e2e)(?=[._-]|$)|^(?:Test|Spec)(?=[A-Z0-9_])|(?:Tests?|Specs?|IT)$")
HELP = re.compile(r"(?:^|[._-])tests?[._-](?:utils?|helpers?|setup|support)$")  # For the tests in scripts; in Python, `test_utils.py` tests `utils.py`.
DOTTED = re.compile(r"\.(?:test|spec|cy|e2e)(?=[._-]|$)")  # What ends the name of a script that is a test. All before it is what it is about.
NAME = re.compile(r"[A-Za-z_$][\w$]*")
WORD = re.compile(r"""(["'`])[^"'`\s]*\1""")  # A string that is no sentence, which may speak of a file as well.
REQUIRES = re.compile(r"""\s*require(_relative)?[ \t(]+["']([^"'\n]+)["']""")  # What Ruby brings in, by its path.
# What says that a folder is a package of its own, in the languages whose tests bring in what they are about.
PACKAGES = {".py": ("pyproject.toml", "setup.py", "setup.cfg"), ".dart": ("pubspec.yaml",), **dict.fromkeys(ENDINGS, ("package.json",))}
# Names that many modules share, so that the folder has to tell which one is meant.
SHARED = frozenset({"index", "__init__", "mod", "lib", "main"})
KINDS = frozenset(map(stem, ("unit", "integration", "it", "functional", "feature", "acceptance", "cases", "suite", "testsuite", "testing", "unittest", "playwright", "cypress")))  # What says only which tests a folder holds.
STRICT = (".py", *ENDINGS)  # Where a test has to bring in what it is about.
# Languages whose code only the tests in the same ones call. Others, such as C and Rust, are often tested through another language.
KIN = {ending: kin for kin in ((".py", ".pyi"), (*SCRIPTS, ".vue", ".svelte"), (*JVM, ".kts", ".scala"), (".cs", ".fs", ".vb"), (".swift", ".m", ".mm"), (".go",), (".rb",),
                               (".php",), (".ex", ".exs"), (".dart",), (".ps1", ".psm1")) for ending in kin}
HEADERS, CODED = (".h", ".hh", ".hpp", ".hxx"), (".c", ".cc", ".cpp", ".cxx", ".m", ".mm")
C = (*HEADERS, *CODED[:4])
# What a file with tests holds, and one that only helps them does not. In Python no test is made by a call, and in a script none by its name.
IN_PYTHON = re.compile(r"\bdef test|\bclass (?:Test\w*|\w+Tests?)\(|\b(?:unittest|doctest)\.\w")
IN_SCRIPT = re.compile(r"\b(?:QUnit|[Rr]uleTester)\b|(?<![\w.])t(?:ap)?\.test\(\s*[\"'`]|(?<![\w.])(?:(?:it|test|describe|tape|Deno\.test)(?:\.(?!to[A-Z])\w+)*|(?:context|suite|scenario|specify|feature|property|should)(?:\.(?:only|skip|each))*)"
                       r"(?:\s*\(|(?<=\.each)[`']|\s+[\"'])"
                       r"|(?<!function )(?<!func )(?<!def )\brun\w*Tests?(?:Suite)?\(")
HOLDS = re.compile(rf"{IN_PYTHON.pattern}|{IN_SCRIPT.pattern}" r"|\bextends Specification\b|: \w+Spec\(|\bfunc(?:tion)? (?:\([^()\n]*\) )?[`\"']?(?:[Tt]est|Benchmark|Fuzz|Example)|@test\b|@\w*Test(?:Factory)?\b|@Property\b"
                   r"|\bvoid\)?[ \t]*test|\btestWidgets\(|\bblocTest<|\bRSpec\.describe\b|\bit \{|\b(?:Describe|It)\(\"|\bclass \w+Tests?\s+extends\s+\w+Test(?:s|Case)?\b"
                   r"|\b(?=(?:[A-Z]+_)*TEST[_(])[A-Z]+(?:_[A-Z]+)*\(|\[(?:\w*Fact|\w*Theory|\w*Test\w*)\b")
IN_RUST = re.compile(r"^[ \t]*(?:#\[(?:\w+::)*(?:\w*test\w*|quickcheck)\b|(?:proptest|quickcheck)!)", re.MULTILINE)  # A `#[cfg(test)]` may stand before a helper.
MARKER = re.compile(r"^public @interface\b", re.MULTILINE)  # An annotation of Java, such as `@SlowTest`.
TYPE = re.compile(r"\b(?:class|struct|interface|enum|trait|module|protocol|object|record|actor|type)[ \t]+(?:class[ \t]+)?(?:\w+(?:::|\.))*([A-Z]\w*)")  # One that a file defines.
SHAPE = re.compile(r"\b(?:interface|type)[ \t]+([A-Za-z_$][\w$]*)")  # One of a script that is gone once it runs.
HOLDER = re.compile(r"^[ \t]*module\b[^\n]*(?=\n(?:[ \t]*(?:#[^\n]*)?\n)*[ \t]*(?:module|class)\b)", re.MULTILINE)  # A module of Ruby that all the files of a library open.
MANY = 12  # The most tests that bring a file in and still say something about it.
CROWD = 100  # Files of one name, from which on it tells of a test only beside one of them or where it brings that one in.
AT_ONCE = 100  # Words that one search looks for: Windows allows a command 32,767 characters, and a file's name has up to 255.


def _is_code(file: PurePosixPath) -> bool:
    """Whether a file that is called like a test is none by the rules of its language: in Go it has to end in `_test`, and in Ruby only a folder of tests
    has one that begins with `test_`, unlike `lib/testing/test_response.rb`."""
    return file.suffix == ".go" and not file.stem.endswith("_test") or file.suffix == ".rb" and not file.stem.endswith(("_test", "_spec")) and not _recognize_tests.is_test_path(f"{file.parent}/x")


def _bare(path: str) -> str:
    """The name of a file without what marks a test, or that of its folder where many files are called so."""
    file = PurePosixPath(path)
    stem = file.stem.split(".")[0] if file.suffix == ".cs" else file.stem  # One class may fill `Invoice.cs` and `Invoice.Totals.cs`.
    if not _is_code(file):  # `test_response_test.rb` is about `test_response.rb`.
        told = DOTTED.search(stem) if file.suffix in SCRIPTS else None
        stem = stem[:-5] if file.suffix in (".rb", ".go") and stem.endswith(("_test", "_spec")) else stem[:told.start()] if told else MARK.sub("", stem)
    return re.sub(r"(?<=\w)[._-]tests?$", "", file.parent.name) if stem in SHARED or not stem else stem


def _plain(name: str) -> str:
    return re.sub(r"[\W_]", "", name).lower()


@functools.lru_cache(maxsize=None)
def key(path: str) -> str:
    """What a file is about by its name alone, the same for `user_service.py` and `UserServiceTest.java`."""
    return _plain(_bare(path))


@functools.lru_cache(maxsize=None)
def said(path: str) -> tuple[str, ...]:
    """The words of that name without their endings."""
    return tuple(stem(word.lower()) for word in re.findall(rf"\d+|{_leftover_comments.WORD.pattern}", _bare(path)))


def _folders(path: str) -> set[str]:
    """The names of the folders that a file lies in, without those that say nothing of it."""
    return {*PurePosixPath(path).parts[:-1]} - ROOTS


@functools.lru_cache(maxsize=None)
def _above(path: str) -> frozenset[str]:
    """The words in the names of all the folders that a file lies in."""
    return frozenset(word for part in PurePosixPath(path).parts[:-1] for word in stems(part))


def _is_kind(folder: str) -> bool:
    """Whether a folder is called just for tests, or for a kind of them as `unit` and `Shop.Integration.Tests` are."""
    return KINDS.issuperset(said(folder)[-1:])


def _with(path: str, test: str) -> bool:
    """Whether all the folders that a test lies in are called like those of a file, just as the file itself, or just for tests."""
    own = _folders(path)
    words = {word for part in own for word in stems(part)}
    return all(part in own or _is_kind(part) or key(part) == key(path) or words.issuperset(said(part)) or stem(key(part)) in words for part in _folders(test))


def _titled(path: str, test: str) -> int:
    """How far a test is called after a file, and after nothing else but the folders over it: 2 for all of its name, as `events_dispatcher.test.ts` is
    for `events/dispatcher.ts` and `tests/test_main.py` for `app/main.py`, and 1 for a part."""
    name, own, other = PurePosixPath(path).stem, {*said(path)}, {*said(test)}
    if name in SHARED and MARK.sub("", PurePosixPath(test).stem).strip("._-") == name and _with(path, test):
        return 2
    return 0 if own.isdisjoint(other) or not other <= own | _above(path) else 1 + (own <= other)


def _same(name: str, path: str) -> bool:
    """Whether a file is called just as something that is defined in it or used by it."""
    return _plain(name) == key(path)


@functools.lru_cache(maxsize=None)
def _ending(path: str) -> str:
    return posixpath.splitext(path)[1]


def _akin(source: str, test: str, named: bool = False) -> bool:
    """Whether a test is in a language that can call the source file, for one `named` after it in any where the file's own is called by others. A style
    sheet has none: the test with its name is about what it dresses."""
    own, other = _ending(source), _ending(test)
    return own not in STYLES and (other in KIN[own] if own in KIN else named or other == own or own in C and other in C)


def _rivals(path: str, other: str) -> bool:
    """Whether a test with the name of two files can be about one of them alone. In C, a header and the code to it are one thing, whether it lies beside
    that or in an `include`."""
    header, code = (path, other) if path.endswith(HEADERS) else (other, path)
    if header.endswith(HEADERS) and code.endswith(CODED) and (posixpath.dirname(header) == posixpath.dirname(code) or {"include", *_folders(code)} <= _folders(header)):
        return False
    return other != path and _akin(path, other, True)


def _place(test: str) -> str:
    """The folder whose files a test lies beside: its own, or the one over its `__tests__`."""
    folder = posixpath.dirname(test)
    return posixpath.dirname(folder) if posixpath.basename(folder) == "__tests__" else folder


def _namesake(file: str, path: str, loosely: bool) -> bool:
    """Whether another file has the name of this one, `loosely` also as `app.module.ts` has that of `app.ts`, or lies in a folder of that name that does
    not hold this one."""
    own, over = PurePosixPath(file).name.split(".")[0] if loosely and file.endswith(SCRIPTS) else "", PurePosixPath(file).parents
    return file not in ("", path) and (key(path) in (key(file), _plain(own)) or any(_plain(folder.name) == key(path) and not path.startswith(f"{folder}/") for folder in over))


def _defines(text: str) -> set[str]:
    return {defined(line)[0] for line in text.split("\n")} - {""}


class Tests:
    """The tests of a project, looked up by the source files they are about."""

    def __init__(self, root: Path, names: Collection[str]):
        self.root, self.imports = root, Imports(root, names)
        self.gaps: set[str] = set()
        self.sources: dict[str, list[str]] = defaultdict(list)
        self.named: dict[str, list[str]] = defaultdict(list)
        self.folders: dict[str, list[str]] = defaultdict(list)
        self.tests = _tests(names)
        self.nearest: dict[tuple[str, str], list[tuple[tuple[int, int], str]]] = {}
        self.homes: dict[tuple[str, tuple[str, ...]], str] = {}
        self.packages: dict[str, tuple[str | None, set[str]]] = {}  # The package of a file that says so, and what it defines.
        for path in names:
            if path in self.tests:
                self.named[key(path)].append(path)
                self.folders[posixpath.dirname(path) or "."].append(path)
            elif (file := PurePosixPath(path)).suffix in _integrity.CODE_SUFFIXES and (_is_code(file) or not _recognize_tests.is_test_path(path)):
                self.sources[key(path)].append(path)

    def tries(self, path: str) -> bool:
        """Whether a file that is called like a test holds one. Code may be called so as well, such as `self_test.py`."""
        return _recognize_tests.is_test_path(path) and bool(self._holding([path], 1))

    def of(self, files: Mapping[str, str], most: int = 3) -> dict[str, list[str]]:
        """The tests that prove to be about each of these files, given with their text, the likeliest first: those named after it that lie beside it,
        speak of it or lie in folders like its own, or else those that bring it in. A file that holds its own is named itself."""
        self.packages |= {path: (space(text), {PurePosixPath(path).stem, *_defines(text)}) for path, text in files.items() if path.endswith(SPACED)}
        names = {path: _names(path, text) for path, text in files.items()}
        found = {path: [path] if path.endswith(".rs") and IN_RUST.search(text) else self._by_name(path, names[path], most) for path, text in files.items()}
        asked = {path for path, text in files.items() if not found[path] and path.endswith((*STRICT, ".rb")) and not _idle(path, text)}
        lines = self._saying({word for path in asked for word in _called(path)})
        found |= {path: self._holding(self._by_import(path, lines), most) for path in asked}
        return {path: tests or self._holding(self._by_convention(path), most) for path, tests in found.items()}

    def _holding(self, tests: Iterable[str], most: int) -> list[str]:
        """The first of these files that hold tests, and do not just help some."""
        def holds(test: str) -> bool:
            way = IN_PYTHON if test.endswith(".py") else IN_RUST if test.endswith(".rs") else IN_SCRIPT if test.endswith(SCRIPTS) else HOLDS
            text = bare(test, text_of(self.root, test, self.gaps))
            return bool(way.search(text)) and not (test.endswith(".java") and MARKER.search(text))
        return list(islice(filter(holds, tests), most))

    def _by_name(self, path: str, names: Collection[str], most: int) -> list[str]:
        """The tests named after a file: those beside it, or else the nearest that bring it in, that use a name of its or that lie in folders like its
        own, as long as no other file of that name lies nearer to them. A test of Go lies beside what it is about."""
        tests = [test for test in self.named[key(path)] if _akin(path, test, True)]
        beside = self._holding(sorted(test for test in tests if _place(test) == posixpath.dirname(path) and self._its(path, test, True)), most)
        if beside or path.endswith(".go"):
            return beside
        taken = {posixpath.dirname(other) for other in self.sources[key(path)] if _rivals(path, other)}
        left = [test for test in tests if _place(test) not in taken and (len(taken) < CROWD or self.imports.leads(test, path)) and (not taken or self._sees(test, path)) and self._its(path, test)]
        others = {test: next(self._others(path, test), ((-1, 0), ""))[0] for test in left}
        near = {test: fit for test in left if (fit := self._near(path, test))[0] >= max(0, others[test][0])}
        nearest = [test for test, fit in near.items() if fit >= others[test]]  # No other file called so lies nearer to it.
        fits = [test for test in nearest if _with(path, test)]
        claims = {test: self._claim(test, path, names, test in nearest, near[test] > others[test]) for test in near}
        alike = [test for test in fits if near[test][0] > 0 and self._stands_out(path, test, near[test][0])]
        for tests in filter(None, [*([test for test, claim in claims.items() if claim == sure] for sure in (2, 1)), alike]):
            most_near = max(near[test][0] for test in tests)
            first = {test for test in tests if near[test][0] == most_near}
            both = first.union(test for test in alike if near[test][0] >= most_near)
            if found := self._holding(sorted(both, key=lambda test: (path.endswith(STRICT) and test not in first, -near[test][0], test not in first, test)), most):
                return found
        return []

    def _by_import(self, path: str, lines: Mapping[str, list[tuple[str, str]]]) -> list[str]:
        """The tests that bring a file in, as long as they are few: those called after it first, then the nearest. One of another package may just use
        it, unless it has its name."""
        ruby = path.endswith(".rb")
        # A test beside `index.ts` may bring it in without a word of its folder.
        within = [posixpath.normpath(posixpath.join(folder, inner)) for folder in filter(None, [stands_for(path)]) for inner in (".", *TESTS)]
        saying = {test for word in _called(path) for test, line in lines.get(word, ()) if not ruby or _requires(line, test, path)}
        near = [test for test in saying.union(*(self.folders.get(folder, ()) for folder in within)) if key(test) == key(path) or not self._abroad(path, test)]
        # Thousands may say `utils`. Only those that are left are read.
        own = 2 * self._alone(path)
        titled = {test: own if key(test) == key(path) else _titled(path, test) for test in near if ruby or _akin(path, test) and self.imports.leads(test, path)}
        some = titled if len(titled) <= MANY else [test for test, fit in titled.items() if fit > 1]
        return sorted(some, key=lambda test: (-titled[test], -self._near(path, test)[0], len(_folders(test) - _folders(path)), test))

    def _by_convention(self, path: str) -> list[str]:
        """The tests named after a file of whose name there is no other, in the folder where the project has all tests or all of a kind."""
        only = self._alone(path)
        return sorted(test for test in self.named[key(path)] if only and _akin(path, test, True) and not self._near(path, test)[0]
                      and all(map(_is_kind, _folders(test))) and self._its(path, test))

    def _alone(self, path: str) -> bool:
        """Whether no other file has the name of this one."""
        return not any(_rivals(path, other) for other in self.sources[key(path)])

    def _its(self, path: str, test: str, beside: bool = False) -> bool:
        """Whether a test with the name of a file may be about it. One that brings in another file or a folder of that name, and not this file, is
        about that, unless it is help: a test beside it, or anything in another folder of tests, such as `tests/factories/orders.py`."""
        home = posixpath.dirname(test)
        return self.imports.brings(test, path) or not any((folder := posixpath.dirname(one.file)) == home and one.file not in self.tests or not _recognize_tests.is_test_path(f"{folder}/x")
                                                          for one in self.imports.of(test) if _namesake(one.file, path, not beside))

    def _package(self, path: str) -> str:
        """The package a file belongs to in a repository of several: the nearest folder that says it is one, or else those above its `src`, `test` or
        the like."""
        folder, marks = posixpath.dirname(path), PACKAGES.get(_ending(path), ())
        if (folder, marks) not in self.homes:
            parts = PurePosixPath(folder).parts
            told = ("/".join(parts[:at]) for at in range(len(parts), 0, -1) if TESTS.isdisjoint(parts[:at]))
            self.homes[folder, marks] = next((one for one in told if any(f"{one}/{mark}" in self.imports.names for mark in marks)),
                                             "/".join(parts[:next((at for at, part in enumerate(parts) if part in ROOTS), 0)]))
        return self.homes[folder, marks]

    def _abroad(self, source: str, test: str) -> bool:
        """Whether a test belongs to another package than a source file, which it may use without being about it."""
        one, other, home = PurePosixPath(source).parts[:-1], PurePosixPath(test).parts[:-1], self._package(test)
        if one and other and other[0] != one[0] and not (_recognize_tests.is_test_path(f"{other[0]}/x") or "test" in other[0] and _is_kind(other[0])):
            return True
        return bool(home) and not source.startswith(f"{home}/") and not {*filter(None, self._package(source).split("/"))} <= {*other}

    def _near(self, source: str, test: str) -> tuple[int, int]:
        """How far the folders of a test are those of a source file: 2 for each of the same name, 1 for one named alike, and below 0 for another package;
        then, for files that share as much with it, how few folders they have. All but one have to be where the name says little, being that of many files."""
        if self._abroad(source, test):
            return -1, 0
        own, other, words = _folders(source), PurePosixPath(test).parent.parts, _above(test) - {"test", "spec"}
        near = sum(2 if part in other else not words.isdisjoint(stems(part)) for part in own)
        return near if near >= 2 * len(own) - 2 or PurePosixPath(source).stem not in SHARED else -1, -len(own)

    def _others(self, path: str, test: str) -> Iterator[tuple[tuple[int, int], str]]:
        """The other files with the name of this one and how near each lies to a test, the nearest first."""
        known = key(path), test
        if known not in self.nearest:  # Dozens may have the same name.
            self.nearest[known] = sorted(((self._near(other, test), other) for other in self.sources[key(path)]), reverse=True)
        return (one for one in self.nearest[known] if _rivals(path, one[1]))

    def _stands_out(self, path: str, test: str, near: int) -> bool:
        """Whether the folders of a test tell which file of a name is meant: no other lies as `near`, but such as have all the folders of this one
        and more, of which the test says nothing."""
        return all(_folders(path) <= _folders(other) for _, other in takewhile(lambda one: one[0][0] >= near, self._others(path, test)))

    def _claim(self, test: str, path: str, names: Collection[str], nearest: bool, alone: bool) -> int:
        """How surely a test is about a file: 2 where it brings in just that one, 1 where it brings in a name that the file defines by way of
        another, and 2 where it uses one in a language whose tests need not bring it in, if it can see it or no other file called so lies as near."""
        text = bare(test, text_of(self.root, test, self.gaps), WORD)
        if self.imports.leads(test, path) or _spells(without(test, text), path):
            return 2
        if path.endswith(STRICT):
            return int(nearest and self.imports.takes(test, path, names))
        return 2 if len({*NAME.findall(text)}.intersection(names)) > (not nearest) and self._sees(test, path, alone) else 0

    def _sees(self, test: str, path: str, unsaid: bool = True) -> bool:
        """Whether a test can use what a file defines, or what is `unsaid` where neither tells the package that it belongs to."""
        package, names = self.packages.get(path, (None, set()))
        return unsaid if package is None or not test.endswith(SPACED) else sees(text_of(self.root, test), test, package, names)

    def _saying(self, words: Collection[str]) -> dict[str, list[tuple[str, str]]]:
        """The lines of tests that hold each of these words, each with its file."""
        marks = [*(f":(icase,glob)**/*{mark}*{rest}" for mark in ("test", "spec") for rest in ("", "/**")), ":(icase,glob)**/*.cy.*"]

        def grep(*way: str) -> bytes | None:
            try:
                return _provenance.git_bytes(self.root, *GREP, "-I", "--untracked", *way, "--", *marks)
            except ValueError as exc:
                if "Perl" in str(exc):
                    return None
                if str(exc) != f"git {GREP[0]} failed.":  # Where it finds nothing, it says nothing.
                    self.gaps.add("the tests that bring a file in: Git did not finish the search")
                return b""

        found: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for start in range(0, len(words), AT_ONCE):
            some = sorted(words)[start:start + AT_ONCE]
            # One pattern for all is many times faster than one for each, where Git was built with it.
            raw = grep("-P", "-e", rf"(?<!\w)(?:{'|'.join(map(re.escape, some))})(?!\w)")
            if raw is None:
                raw = grep("-wF", *(part for word in some for part in ("-e", word)))
            for row in (raw or b"").decode("utf-8", "replace").split("\n"):
                path, _, line = row.partition("\0")
                if path in self.tests:
                    for word in some:
                        if word in line:
                            found[word].append((path, line))
        return found


def _called(path: str) -> set[str]:
    """The words by which others bring a file in: its name, or for one such as `index.ts` that of its folder, and of the one that its `src` is in."""
    file = PurePosixPath(path)
    if not stands_for(path) and (file.stem not in SHARED or path.endswith(STRICT)):
        return {file.stem}
    return {file.parent.name, next((part for part in reversed(file.parent.parts) if part not in ROOTS), "")} - {""}


def _requires(line: str, test: str, path: str) -> bool:
    """Whether a line of a test in Ruby brings in this very file, by its path from there or from a folder of a library, such as `lib`."""
    if not path.endswith(".rb") or not (found := REQUIRES.match(line)):
        return False
    own, way = path.removesuffix(".rb"), posixpath.normpath(posixpath.join(posixpath.dirname(test) if found[1] else "", found[2].removesuffix(".rb")))
    return own == way or not found[1] and own.endswith(f"/{way}") and PurePosixPath(own.removesuffix(way)).name in ROOTS


def _idle(path: str, text: str) -> bool:
    """Whether a script defines nothing but types. Most tests that bring one in are about what has that shape."""
    names = _defines(text) if path.endswith(SCRIPTS) else set()
    return bool(names) and names <= {*SHAPE.findall(text)}


def _spells(text: str, path: str) -> bool:
    """Whether a text names a file after its folder, as in `billing.invoice`, `billing/invoice` or `from billing import invoice`, or gives its name
    apart, as `f"billing.{name}"` and `"invoice"` do."""
    above, folder, stem = ("", "", *PurePosixPath(path).with_suffix("").parts)[-3:]
    if not folder or folder not in text or stem not in text:
        return False
    folder, stem = re.escape(folder), re.escape(stem)
    before = re.findall(rf"(?:(?<![\w-])(@?[\w-]+)[./\\]+)?\b{folder}\b(?:\W+import)?\W+{stem}\b", text)
    if any(one[:1] in ("", "@") or above in ("", *ROOTS) or one.lower() == above.lower() for one in before):  # After another folder it is another file.
        return True
    return bool(re.search(rf"\b{folder}[./]\$?\{{", text) and re.search(rf"[\"'`]{stem}[\"'`]", text))


def _names(path: str, text: str) -> set[str]:
    """The names a file defines by which a test that uses it is recognized: all that stand outermost where the test has to bring them in, and else that of
    the file itself and those that few others would have."""
    if path.endswith(STRICT):
        return _defines("\n".join(line for line in text.split("\n") if not line[:1].isspace()))
    text = HOLDER.sub("", text) if path.endswith(".rb") else text
    return {name for name in TYPE.findall(text) if _same(name, path)} | {name for name in _defines(text) if _doc_check.TELLING.search(name) or name[0].isupper() and len(name) > 4}


def _tests(names: Collection[str]) -> set[str]:
    """The files that are named like tests a runner takes, not like data or help for them. A script without such a name counts as well below
    `__tests__`, and in another folder of tests where no script has one."""
    tests, plain, marked = set(), [], set()
    # Cargo runs every file in the folder `tests`, and as one test those of a folder in it that holds a `main.rs`.
    whole = {file.parent for file in map(PurePosixPath, (name for name in names if name.endswith("/main.rs"))) if file.parent.parent.name == "tests"}
    for file in map(PurePosixPath, filter(_recognize_tests.is_test_path, names)):
        folder = next((at for at, part in enumerate(file.parts[:-1]) if _recognize_tests.is_test_path(f"{part}/x")), None)
        above = None if folder is None else file.parts[:folder + 1]
        if _is_code(file):
            continue
        rust = file.suffix == ".rs" and (file.parent.name == "tests" or not whole.isdisjoint(file.parents))
        if rust or MARK.search(file.stem) and not (file.suffix in SCRIPTS and HELP.search(file.stem)):
            if file.suffix not in (".html", ".css", ".scss", ".sql") and (file.suffix in JVM or not file.stem.startswith(("Test", "Spec")) or MARK.search(file.stem[4:])):
                tests.add(str(file))
            if file.suffix in SCRIPTS:
                marked.add(above)
        elif above and file.suffix in SCRIPTS and not file.stem.endswith(".d"):
            plain.append((above, file))
    return tests | {str(file) for above, file in plain if above not in marked or "__tests__" in file.parts}
