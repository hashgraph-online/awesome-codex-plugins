"""Flag what a change does to weaken its own checks: skipped, deleted or loosened tests and new suppressions.

Finish scans the Git target from the commit implementation started on. Each blocking flag needs a recorded
reason before the final postflight passes; reasons live with review files, which receipts ignore.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Collection, Generator, Mapping
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass, field, replace
import hashlib
import math
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
from typing import Any

from ..core import output as _output
from ..core import policy as _policy
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from . import diffs as _diffs
from . import git_listing as _git_listing
from . import merged_upstream as _merged_upstream

RECORD = Path("implementation") / "code_review" / "integrity.json"
BASE_RULE = "the commit the whole-change diff starts from: on a branch, its merge base with the branch it builds on"
# A commit object id: SHA-1 or SHA-256.
COMMIT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
# The commit the first `implement-setup` recorded, its snapshot tree of uncommitted edits and the recorded sections' commits.
SetupStart = tuple[str | None, str | None, list[str]]
# Setup's snapshot of uncommitted edits to files of every kind, which the rules check reads the change from.
CHANGE_TREE = "change_tree"

CODE_SUFFIXES = frozenset({
    ".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".go", ".rs", ".java", ".kt",
    ".kts", ".scala", ".groovy", ".rb", ".php", ".cs", ".fs", ".swift", ".m", ".mm", ".c", ".h", ".cc", ".cpp",
    ".cxx", ".hpp", ".vue", ".svelte", ".dart", ".ex", ".exs", ".erl", ".clj", ".lua", ".sh", ".bash", ".zsh",
})
JS_SUFFIXES = frozenset({".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte"})
TS_SUFFIXES = frozenset({".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte"})
CONFIG_NAMES = frozenset({
    "pyproject.toml", "setup.cfg", "tox.ini", "pytest.ini", ".coveragerc", "package.json", "codecov.yml",
    "codecov.yaml", ".codecov.yml", ".gitlab-ci.yml", "azure-pipelines.yml", "phpunit.xml", "phpunit.xml.dist",
})
CONFIG_PREFIXES = ("jest.config.", "vitest.config.", "playwright.config.", "karma.conf.", "cypress.config.",
                   ".nycrc", ".c8rc", ".mocharc")
CI_DIRECTORIES = (".github/workflows/", ".circleci/")

# Blocking kinds loosen what the change's own checks prove; `todo` and `stub` are listed only.
SKIP = re.compile(
    r"\b(?:pytest\.)?mark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail|importorskip)\(|^\s*__test__\s*=\s*False\b"
    r"|\bunittest\.(?:skip|skipIf|skipUnless|expectedFailure)\b|^\s*@(?:skip(?:If|Unless)?|expectedFailure)\b"
    r"|\bself\.skipTest\(|\braise\s+(?:\w+\.)*SkipTest\b|\b(?:[bft]|T\(\))\.Skip(?:f|Now)?\(|^//(?:go:build| \+build)\b"
    r"|@(?:Disabled|Ignore|IgnoreIf)\b|@(?:Disabled|Enabled)(?:On|If|For)\w*|\bassume(?:True|False|That)\("
    r"|\[Ignore\b|\b(?:Fact|Theory)\s*\([^)]*\bSkip\s*="
    r"|\bmarkTest(?:Skipped|Incomplete)\(|\bXCTSkip(?:If|Unless)?\b"
)
JS_TEST = r"\b(?:it|test|describe|context|suite|specify)(?:\.(?:concurrent|sequential|serial|parallel|describe))*"
# An options object right after a test's title, as node:test and Vitest take it. Anywhere else, `skip` can be an offset.
JS_OPTION = (r"\b(?:it|test|describe|suite)\s*\(\s*(?:(?:\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`|[\w.$]+)\s*,\s*)?"
             r"\{{[^{{}}]*?(?<![\w.$])[\"']?(?:{})[\"']?\s*(?::(?!\s*(?:false|undefined|null|0)\b)|[,}}])")
JS_SKIP = re.compile(rf"{JS_TEST}\.(?:skip|skipIf|runIf|todo|fixme|fails|failing)\b"
                     r"|\bthis\.skip\(|(?<![\w.$])(?:t|ctx|testInfo)\.(?:skip|todo|fixme)\("
                     r"|(?<![\w.$])x(?:it|test|describe|context|specify)\s*\(|" + JS_OPTION.format("skip|todo"))
# What gives a function, a class or a test its name, and what looks like a test in any language.
DECLARATION = re.compile(r"\b(?:def|fn|func|fun|function|class|void|Task)\s+(?:\([^)]*\)\s*)?(?P<name>`[^`]+`|\w+)"
                         r"|\bx?(?:it|test|describe|context|suite|specify)\b[\w.]*\s*\(\s*(?P<title>\"[^\"]*\"|'[^']*'|`[^`]*`)")
TEST = re.compile(r"(?i:\b_*test\w*\s*[(!{:\"']|[@#\[]\s*\[?(?:\w+(?:::|\.))*test)|@\w*Test\b|\w*Tests?\w*\s*\("
                  r"|\b(?:it|describe|specify|scenario|feature|example|context|should|[Ff]act|[Tt]heory|property)\b\s*[(\"'`{\]]")
MARKER = re.compile(r"\s*(?:@|#\[|\[)")
# Rust tests also live in `#[cfg(test)]` modules of ordinary source files.
RUST_IGNORE = re.compile(r"#\[(?:ignore\b|cfg_attr\([^\n]*\bignore\b)")
FOCUS = re.compile(rf"{JS_TEST}\.only\b|(?<![\w.$])f(?:it|describe|context)\s*\(|" + JS_OPTION.format("only"))
SUPPRESSION = re.compile(
    r"eslint-disable|@ts-(?:ignore|expect-error|nocheck)\b|#\s*(?:(?:ruff|flake8):\s*)?noqa\b|#\s*type:\s*ignore\b"
    r"|#\s*pyright:\s*ignore\b|#\s*mypy:\s*ignore-errors\b|#\s*pylint:\s*(?:disable|skip-file)\b"
    r"|#\s*pragma:\s*no\s*cover\b|(?i:\bnolint\b)|#!?\[allow\(|@Suppress(?:Warnings|Lint)?\b"
    r"|#pragma\s+(?:warning\s+disable|(?:GCC|clang)\s+diagnostic\s+ignored)|rubocop:disable|swiftlint:disable"
    r"|(?:istanbul|c8|v8)\s+ignore\b|biome-ignore|deno-lint-ignore|@(?:phpstan-ignore|psalm-suppress)\b"
    r"|shellcheck\s+disable="
)
AS_ANY = re.compile(r"\bas\s+any\b")
TODO = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b")
# Words that only say nobody wrote this yet. A message that names a case without support is an answer, not a stand-in, and Xcode writes
# the one about `init(coder:)` itself.
UNWRITTEN = (r"[\"'`]\W*(?i:(?-i:TODO|FIXME)\b|todo\W*[\"'`:]|implement me\b|(?!init\(coder)(?:(?:this|the)\s)?(?:[\w.#$():]+\s){0,2}(?:(?:is|are|was|has)\s)?"
             r"(?:not\s(?:been\s)?implemented|unimplemented)\W*(?:[\"'`]|[:\u2013-]\s)"
             r"|[^\"'`\n]{0,80}\bnot\s(?:(?:been\s)?implemented\syet|yet\s(?:been\s)?implemented)\b)")
STUB = re.compile(
    r"\braise\s+NotImplementedError\b|\bthrow\s+(?:new\s+)?(?:\w+\.)*(?:Not|Un)[Ii]mplemented(?:Error|Exception)\b"
    r"|\b(?:todo|unimplemented)!\(|\bTODO\((?:\)|\")"
    r"|(?:\bthrow(?:\s+(?:new\s+)?[\w.\\:]+)?|\bnew\s+\w*(?:Error|Exception)|\braise(?:\s+[\w.]+)?|\bpanic!?|\berrors\.New|\bfmt\.Errorf"
    rf"|\b(?:fatalError|preconditionFailure))\s*\(?\s*{UNWRITTEN}"
)
# kind: (blocking, ((pattern, suffixes it applies to or None for any code file, test files only), ...))
LINE_KINDS: dict[str, tuple[bool, tuple[tuple[re.Pattern[str], frozenset[str] | None, bool], ...]]] = {
    "test-skip": (True, ((SKIP, None, True), (JS_SKIP, JS_SUFFIXES, True), (RUST_IGNORE, frozenset({".rs"}), False))),
    "test-focus": (True, ((FOCUS, JS_SUFFIXES, True),)),
    "suppression": (True, ((SUPPRESSION, None, False), (AS_ANY, TS_SUFFIXES, False))),
    "todo": (False, ((TODO, None, False),)),
    "stub": (False, ((STUB, None, False),)),
}
ASSERTION = re.compile(
    r"\bassert\w*|\bexpect\s*\(|\.should\b|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\("
    r"|\b(?:require|assert)\.\w+\(|\bself\.fail\(|\bverify\(|\bXCTAssert\w*\("
    # xUnit, NUnit and MSTest; FluentAssertions; GoogleTest; Catch2; Gomega; Kotest
    r"|\bAssert\.\w+\(|\.Should\(|\b(?:EXPECT|ASSERT)_[A-Z_]+\(|\b(?:REQUIRE|CHECK)(?:_[A-Z_]+)?\(|\bExpect\("
    r"|\bshould(?:Be|NotBe|Have|NotHave|Contain|NotContain|Throw|Match|StartWith|EndWith)\w*"
)
# A whole-line comment checks nothing, even when it holds an assertion.
COMMENT = re.compile(r"\s*(?:#(?![!\[])|//|/\*|\*|--|;|%)")
# Assertions that only check truthiness, presence or a call: replacing an exact one with these loosens it.
WEAK_ASSERTION = re.compile(
    r"\.toBeTruthy\(\)|\.toBeFalsy\(\)|\.toBeDefined\(\)|\.not\.toBeNull\(\)|\.not\.toBeUndefined\(\)"
    r"|\bexpect\.any(?:thing)?\(|\.toHaveBeenCalled\(\)|\bassert(?:True|False|IsNotNone|NotNull)\("
    r"|\.assert_called(?:_once)?\(\)|\bassert\.ok\(|\b(?:assert|require)\.(?:True|False|NotNil|NotEmpty)\("
    r"|^\s*assert\s+(?:not\s+)?[\w.]+(?:\(\))?\s*(?:,.*)?$|^\s*assert\s+.+\s+is\s+not\s+None\s*$"
    r"|\bAssert\.(?:True|False|NotNull|IsTrue|IsFalse|IsNotNull)\(|\b(?:EXPECT|ASSERT)_(?:TRUE|FALSE)\("
)
NUMBER = r"\d[\d_]*(?:\.\d+)?"
# Keys stand alone: `max-statements` and `request_timeout` are no coverage floor or test timeout.
THRESHOLD = re.compile(
    r"(?<!\w)(?<!\w-)(?P<key>(?:cov[_-])?fail[_-]under|min(?:imum)?[_-]coverage|coverage[_-]?threshold|threshold|target"
    r"|branches|functions|lines|statements|(?:test|hook|default|global)?[_-]?timeout(?:[_-]?(?:seconds|minutes|ms))?)"
    rf"[\"']?\s*[:=]\s*[\"']?(?P<value>{NUMBER}(?:\s*\*\s*{NUMBER})*)\s*(?P<unit>ms|s|m|h)?",
    re.IGNORECASE,
)
# Comment lines in the config formats scanned; `--` starts an option there, as in pytest's `addopts`.
CONFIG_COMMENT = re.compile(r"\s*(?:#|;|//|/\*|\*\s)")
SECONDS = {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}
# Files whose `test` entry says what a test command runs: a text or a table's `cmd`, not a dependency's version; or the recipe
# below it.
SCRIPT_FILES = frozenset({"package.json", "composer.json", "deno.json", "deno.jsonc", "pyproject.toml"})
RECIPE_FILES = frozenset({"Makefile", "makefile", "GNUmakefile", "justfile", "Justfile"})
SCRIPT = re.compile(r"""(?<![\w:./@-])["']?(?P<name>[\w:.-]+)["']?\s*[:=]\s*(?:\{\s*["']?(?:cmd|command|shell|script)["']?\s*[:=]\s*)?"""
                    r"""(?P<quote>["'])(?![~^<>=]*\d|\*|latest\b|[\w+]+:)(?P<command>(?:\\.|(?!(?P=quote)).)+)(?P=quote)""")
RECIPE = re.compile(r"(?P<name>[\w.-]+)[^:=]*:(?!=)")
TEST_SCRIPT = re.compile(r"(?:pre|post)?test(?:[:_-].+)?")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
# The mode Git ends a header line with for a nested repository's commit, a submodule's.
GITLINK = " 160000"


class IntegrityError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@contextmanager
def _refuse(code: str) -> Generator[None, None, None]:
    """Report a file the scan cannot read or write under its refusal code instead of a traceback."""
    try:
        yield
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise IntegrityError(code, str(exc)) from exc


@dataclass
class Hunk:
    removed: list[tuple[int, str]] = field(default_factory=list)
    added: list[tuple[int, str]] = field(default_factory=list)
    # Each side's lines the hunk shows, context included, by number: what follows a marker.
    old_side: dict[int, str] = field(default_factory=dict)
    new_side: dict[int, str] = field(default_factory=dict)
    empties_file: bool = False
    at: int = 0  # The old side's first line it shows, or the one before it when it shows none.
    heading: str = field(default="", compare=False)  # The nearest line above it that Git takes for a name, such as a Make target's.


@dataclass
class FileChange:
    path: str
    status: str = "M"
    hunks: list[Hunk] = field(default_factory=list)
    old_path: str | None = None
    # A nested repository's commit, whose only lines name the commit.
    gitlink: bool = False
    # The new object and mode, as far as Git names them: all that shows of a change without lines, such as a picture's.
    blob: str = field(default="", compare=False)
    mode: str = field(default="", compare=False)


def _side_path(text: str) -> str | None:
    """A `--- a/x` or `+++ b/x` path; Git appends a tab to unquoted paths that contain spaces."""
    text = _diffs.git_name(text.removesuffix("\t"))
    if text == "/dev/null":
        return None
    return text[2:] if text.startswith(("a/", "b/")) else text


def _lines(text: str) -> list[str]:
    """Split at newlines only: `str.splitlines` also splits content at form feeds and Unicode separators."""
    return text.removesuffix("\n").split("\n") if text else []


def parse_diff(text: str) -> list[FileChange]:
    """Parse `git diff` output; hunk lengths, not leading characters, decide which lines are content."""
    changes: list[FileChange] = []
    current: FileChange | None = None
    old_left = new_left = 0
    old_line = new_line = 0
    hunk: Hunk | None = None
    for raw in _lines(text):
        line = raw.removesuffix("\r")
        if current is not None and hunk is not None and (old_left > 0 or new_left > 0):
            if line.startswith("\\"):
                continue
            marker, content = line[:1], line[1:]
            if marker == "-" and old_left > 0:
                hunk.removed.append((old_line, content))
                hunk.old_side[old_line] = content
                old_line, old_left = old_line + 1, old_left - 1
                continue
            if marker == "+" and new_left > 0:
                hunk.added.append((new_line, content))
                hunk.new_side[new_line] = content
                new_line, new_left = new_line + 1, new_left - 1
                continue
            # `diff.suppressBlankEmpty` prints a blank context line without its space.
            if marker in {" ", ""} and old_left > 0 and new_left > 0:
                hunk.old_side[old_line] = hunk.new_side[new_line] = content
                old_line, new_line, old_left, new_left = old_line + 1, new_line + 1, old_left - 1, new_left - 1
                continue
            old_left = new_left = 0
        if line.startswith("diff --git "):
            # Rename and `---`/`+++` lines name the file when spaces leave the header ambiguous.
            current = FileChange(_diffs.header_name(line[len("diff --git "):]) or "")
            changes.append(current)
            hunk = None
        elif current is None:
            continue
        elif line.startswith("new file mode"):
            current.status, current.gitlink, current.mode = "A", line.endswith(GITLINK), line[-6:]
        elif line.startswith("deleted file mode"):
            current.status, current.gitlink = "D", line.endswith(GITLINK)
        elif line.startswith("new mode "):
            current.mode = line[-6:]
        elif line.startswith("index ") and hunk is None:
            current.gitlink, current.blob = current.gitlink or line.endswith(GITLINK), line.split(" ")[1].rpartition("..")[2]
        elif line.startswith("rename from "):  # These two have no `a/` or `b/` before the path.
            current.old_path = _diffs.git_name(line[len("rename from "):])
        elif line.startswith("rename to "):
            current.path, current.status = _diffs.git_name(line[len("rename to "):]), "R"
        elif line.startswith(("--- ", "+++ ")) and hunk is None:
            current.path = _side_path(line[4:]) or current.path
        elif match := HUNK.match(line):
            old_start, old_count, new_start, new_count = (
                int(value) if value is not None else 1 for value in match.groups())
            hunk = Hunk(empties_file=new_start == 0 and new_count == 0, at=old_start, heading=line[match.end() + 1:])
            current.hunks.append(hunk)
            old_line, new_line = old_start, new_start
            old_left, new_left = old_count, new_count
    return changes


def _file_class(path: str) -> str | None:
    name = PurePosixPath(path).name
    suffix = PurePosixPath(path).suffix.lower()
    if (name in CONFIG_NAMES or name.startswith(CONFIG_PREFIXES)
            or (path.startswith(CI_DIRECTORIES) and suffix in {".yml", ".yaml"})):
        return "config"
    if suffix in CODE_SUFFIXES:
        # Cypress names specs `*.cy.ts`, which the shared test-path rule does not cover.
        return "test" if _recognize_tests.is_test_path(path) or ".cy." in name else "code"
    return None


def _flag(kind: str, path: str, line: int | None, text: str, blocking: bool = True,
          identity: str | None = None) -> dict[str, Any]:
    """`identity` replaces the shown text in the id when more than that text defines the flag."""
    text = text.strip()
    return {"kind": kind, "path": path, "line": line, "text": text[:240], "blocking": blocking,
            "identity": text if identity is None else identity}


def _identify(flags: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ids hash kind, path, identity and occurrence: they survive line shifts, and each repeat needs its own reason.
    The assertions a file lost are one flag, whose id covers each, so losing another needs a new reason."""
    seen: Counter[tuple[str, str, str]] = Counter()
    grouped: dict[str | int, list[dict[str, Any]]] = {}
    for number, flag in enumerate(flags):
        grouped.setdefault(flag["path"] if flag["kind"] == "assertion-removed" else number, []).append(flag)
    identified = []
    for group in grouped.values():
        identity = (group[0]["kind"], group[0]["path"], "\n".join(flag["identity"] for flag in group))
        seen[identity] += 1
        digest = hashlib.sha256("\0".join((*identity, str(seen[identity]))).encode()).hexdigest()[:12]
        identified.append({"id": digest, **{key: value for key, value in group[0].items() if key not in {"identity", "marks"}}})
    return identified


def _patterns(path: str, file_class: str | None) -> dict[str, list[re.Pattern[str]]]:
    """Each line kind's patterns that apply to this file."""
    suffix = PurePosixPath(path).suffix.lower()
    if file_class == "config" and suffix in CODE_SUFFIXES:
        file_class = "code"  # an executable config, such as `jest.config.js`, runs like code
    if file_class not in {"test", "code"}:
        return {}
    found = {kind: [pattern for pattern, suffixes, tests_only in alternatives
                    if (suffixes is None or suffix in suffixes) and (file_class == "test" or not tests_only)]
             for kind, (_, alternatives) in LINE_KINDS.items()}
    return {kind: patterns for kind, patterns in found.items() if patterns}


def _context(text: str, index: int) -> str:
    """What `index` falls in on its line: `string`, `comment` or `code`; a quote inside a comment opens nothing."""
    quote = None
    position = 0
    while position < index:
        char = text[position]
        if quote:
            if char == "\\":
                position += 1
            elif char == quote:
                quote = None
        elif char in "\"'`":
            quote = char
        elif char == "#" or text.startswith("//", position):
            return "comment"
        position += 1
    return "string" if quote else "code"


def _normalized(text: str | None) -> str:
    return " ".join(text.split()) if text else ""


def _markers(patterns: list[re.Pattern[str]], text: str, following: str | None) -> tuple[tuple[str, ...], str] | None:
    """A line's markers outside string literals, each with the rest of its line so widening its arguments is new,
    and the line's identity: the whole line, plus the next one when the markers stand alone above it."""
    found = [match for pattern in patterns for match in pattern.finditer(text) if _context(text, match.start()) != "string"]
    if not found:
        return None
    alone = not re.search(r"\w", text[:min(match.start() for match in found)])
    return (tuple(sorted(_normalized(text[match.start():]) for match in found)),
            _normalized(text) + ("\n" + _normalized(following) if alone else ""))


def _new_markers(classes: list[tuple[FileChange, str | None]]) -> list[list[tuple[str, int, str, str]]]:
    """Each file's added marker lines that no removed one pays for. In its own hunk, a removed line with the same
    markers pays, so code beside a marker may change; elsewhere, only a removed line with the same identity."""
    pending: list[tuple[int, str, int, str, str]] = []
    spare: dict[str, Counter[str]] = {kind: Counter() for kind in LINE_KINDS}
    for index, (change, file_class) in enumerate(classes):
        for kind, patterns in _patterns(change.path, file_class).items():
            for hunk in change.hunks:
                removed = [found for number, text in hunk.removed
                           if (found := _markers(patterns, text, hunk.old_side.get(number + 1)))]
                for number, text in hunk.added:
                    if (found := _markers(patterns, text, hunk.new_side.get(number + 1))) is None:
                        continue
                    if (same := next((item for item in removed if item[0] == found[0]), None)) is not None:
                        removed.remove(same)
                    else:
                        pending.append((index, kind, number, text, found[1]))
                spare[kind].update(identity for _, identity in removed)
    new: list[list[tuple[str, int, str, str]]] = [[] for _ in classes]
    for index, kind, number, text, identity in pending:
        if spare[kind][identity]:
            spare[kind][identity] -= 1
        else:
            new[index].append((kind, number, text, identity))
    return new


def _assertions(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    return [(number, text.strip()) for number, text in lines if not COMMENT.match(text)
            and any(_context(text, match.start()) != "string" for match in ASSERTION.finditer(text))]


def _indent(text: str) -> int:
    return len(text) - len(text.lstrip())


def _lost_tests(change: FileChange, added: set[str]) -> set[int]:
    """The lines of removed tests that stand nowhere else. `added` holds the lines and names that test files gain: a test that moved
    has its name there, or its body, of which one line in ten may differ. `assertEqual(result, 3)` alone may be any test's."""
    lost: set[int] = set()
    for hunk in change.hunks:
        tests: list[tuple[list[str], dict[int, str]]] = []
        body: dict[int, str] = {}
        depth = 0
        for number, text in hunk.removed:
            if names := _declared(text):
                body, depth = {}, _indent(text)
                tests.append((names, body))
            elif text.strip() and _indent(text) <= depth:
                body = {}  # That test has ended.
            elif text.strip():
                body[number] = text.strip()
        lost.update(number for names, body in tests if not added.intersection(names)
                    and 10 * sum(text not in added for text in body.values()) > len(body) for number in body)
    return lost


def _assertion_flags(change: FileChange, removed_texts: set[str], moved: Counter[str], added: set[str]) -> list[dict[str, Any]]:
    """A removed assertion is lost unless the change adds it back anywhere, and not for another test, or rewrites it in its own hunk."""
    flags = []
    lost_tests = _lost_tests(change, added)
    for hunk in change.hunks:
        gone = []
        for number, text in _assertions(hunk.removed):
            if moved[text] and number not in lost_tests:
                moved[text] -= 1
            else:
                gone.append((number, text))
        rewrites = [line for line in _assertions(hunk.added) if line[1] not in removed_texts]
        for (_, before), (number, after) in zip(gone, rewrites, strict=False):
            if WEAK_ASSERTION.search(after) and not WEAK_ASSERTION.search(before):
                flags.append(_flag("assertion-loosened", change.path, number, after))
        flags.extend(_flag("assertion-removed", change.path, *line) for line in gone[len(rewrites):])
    return flags


def _taken_over(change: FileChange, moved: Counter[str], added: set[str]) -> bool:
    """Whether other test files get every assertion of one that goes, as when tests are split, merged or converted."""
    lines = [line for hunk in change.hunks for line in _assertions(hunk.removed)]
    held = Counter(text for _, text in lines)
    if not held or held - moved or not _lost_tests(change, added).isdisjoint(number for number, _ in lines):
        return False
    moved.subtract(held)
    return True


def _limit(match: re.Match[str]) -> float:
    value = math.prod(float(factor.replace("_", "")) for factor in match["value"].split("*"))
    return value * SECONDS.get((match["unit"] or "").lower(), 1.0)


Limit = tuple[str, float, int, str]


def _pair(removed: list[Limit], added: list[Limit], pairs: list[tuple[Limit, Limit]]) -> list[Limit]:
    """Pair each removed limit with the first added one of its key, which leaves `added`; return the unpaired."""
    unpaired = []
    for item in removed:
        if (match := next((candidate for candidate in added if candidate[0] == item[0]), None)) is None:
            unpaired.append(item)
        else:
            added.remove(match)
            pairs.append((item, match))
    return unpaired


def _threshold_flags(change: FileChange) -> list[dict[str, Any]]:
    """Pair each removed limit with an added one of its key, within its hunk first: floors loosen when lowered or
    removed; timeouts and codecov's allowed drop (`threshold`) when raised or removed. Commented-out lines set no limit."""
    def limits(lines: list[tuple[int, str]]) -> list[Limit]:
        return [(match["key"].lower().replace("-", "_"), _limit(match), number, text)
                for number, text in lines if not CONFIG_COMMENT.match(text)
                for match in THRESHOLD.finditer(text)]

    pairs: list[tuple[Limit, Limit]] = []
    removed: list[Limit] = []
    added: list[Limit] = []
    for hunk in change.hunks:
        hunk_added = limits(hunk.added)
        removed.extend(_pair(limits(hunk.removed), hunk_added, pairs))
        added.extend(hunk_added)
    flags = [_flag("threshold-loosened", change.path, number, text) for _, _, number, text in _pair(removed, added, pairs)]
    for (key, before, _, _), (_, after, number, text) in pairs:
        if after > before if "timeout" in key or key == "threshold" else after < before:
            flags.append(_flag("threshold-loosened", change.path, number, text))
    return flags


def _leaves_suite(old: str, new: str) -> bool:
    """Whether a renamed test leaves its runner's collection: out of test paths, to a name without a test pattern
    such as `test_*.py` or `*.test.ts`, or into Go's ignored `testdata` folders."""
    old_path, new_path = PurePosixPath(old), PurePosixPath(new)
    return (_file_class(new) != "test"
            or (_recognize_tests.is_test_path(old_path.name) and not _recognize_tests.is_test_path(new_path.name))
            or ("testdata" in new_path.parts[:-1] and "testdata" not in old_path.parts[:-1]))


def scan(changes: list[FileChange]) -> list[dict[str, Any]]:
    """Flags in diff order, then by line and kind within each file, one for each lost assertion; content the change moves is not new."""
    classes = [(change, _file_class(change.path)) for change in changes]
    removed_texts: set[str] = set()
    moved: Counter[str] = Counter()
    added: set[str] = set()
    for change, file_class in classes:
        if file_class == "test":
            added.update(part for hunk in change.hunks for _, text in hunk.added for part in (text.strip(), *_declared(text)))
            removed_texts.update(text for hunk in change.hunks for _, text in _assertions(hunk.removed))
            moved.update(text for hunk in change.hunks for _, text in _assertions(hunk.added))
    new_markers = _new_markers(classes)
    flags: list[dict[str, Any]] = []
    for (change, file_class), markers in zip(classes, new_markers, strict=True):
        found: list[dict[str, Any]] = []
        old_path = change.old_path or change.path
        if file_class == "test" and change.status == "D":
            found.extend([] if _taken_over(change, moved, added) else [_flag("test-deleted", change.path, None, "")])
        elif file_class == "test" and any(hunk.empties_file for hunk in change.hunks):
            found.extend([] if _taken_over(change, moved, added) else [_flag("test-emptied", change.path, None, "")])
        elif old_path != change.path and _file_class(old_path) == "test" and _leaves_suite(old_path, change.path):
            found.append(_flag("test-deleted", old_path, None, f"renamed to {change.path}"))
        elif file_class == "test":
            found.extend(_assertion_flags(change, removed_texts, moved, added))
        found.extend({**_flag(kind, change.path, number, text, LINE_KINDS[kind][0]), "marks": [about]} for kind, number, text, about in markers)
        if file_class == "config":
            found.extend(_threshold_flags(change))
        flags.extend(sorted(found, key=lambda flag: (flag["line"] or 0, flag["kind"])))
    return flags


def scan_diff(text: str) -> list[dict[str, Any]]:
    return _identify(scan(parse_diff(text)))


def _scripts(file: str, text: str, number: int, side: dict[int, str], heading: str, heads: dict[int, str | None]) -> list[tuple[str, list[str], str]]:
    """The scripts on a line, or the Make target it belongs to: the name, the commands it runs, and its text. `heads` keeps what
    stands above the lines that were read before."""
    if file in SCRIPT_FILES:
        return [(match["name"], [part.strip() for part in match["command"].split("&&")], match[0]) for match in SCRIPT.finditer(text)]
    if text.startswith((" ", "\t")) and text.strip():
        above, at = "", number
        while above is not None and (not above.strip() or above.startswith((" ", "\t", "#"))):
            at -= 1
            above = heads[at] if at in heads else side.get(at)
        heads[number] = above
        if match := RECIPE.match(heading if above is None else above):
            return [(match["name"], [text.strip().removeprefix("@")], text)]
    return []


def _script_flags(change: FileChange, scripts: Collection[str]) -> list[dict[str, Any]]:
    """Scripts that no longer run each command they ran, by the first line that says what they run now."""
    file = PurePosixPath(change.path).name
    if file not in SCRIPT_FILES | RECIPE_FILES or change.status == "D":
        return []
    before: dict[str, list[str]] = {}
    after: dict[str, list[str]] = {}
    shown: dict[str, tuple[int, str]] = {}
    for hunk in change.hunks:
        for found, lines, side in ((before, hunk.removed, hunk.old_side), (after, hunk.added, hunk.new_side)):
            heads: dict[int, str | None] = {}
            for number, text in lines:
                for name, commands, said in _scripts(file, text, number, side, hunk.heading, heads):
                    if name in scripts or TEST_SCRIPT.fullmatch(name):
                        found.setdefault(name, []).extend(commands)
                        if found is after:
                            shown.setdefault(name, (number, said))
    return [_flag("test-script", change.path, *shown.get(name, (None, f"removed: {' && '.join(commands)}")))
            for name, commands in before.items() if not set(commands) <= set(after.get(name, ()))]


def weakened(text: str, scripts: Collection[str] = ()) -> list[dict[str, Any]]:
    """The blocking flags of a diff that take something away from checks that were there: a test the diff itself adds may
    skip a platform, and a file that held no test, such as a helper or a fixture, may go. `scripts` names those a check runs
    beside the ones called `test`, whose commands it may not lose."""
    changes = parse_diff(text)
    named = {name for change in changes for hunk in change.hunks for _, line in hunk.removed for name in _declared(line)}
    files = {change.path: change for change in changes}
    return [*(flag for flag in _identify(scan(changes)) if flag["blocking"] and not (
                flag["kind"] == "test-skip" and _adds_test(files[flag["path"]], flag["line"], named)
                or flag["kind"] in ("test-deleted", "test-emptied") and flag["path"] in files and not _held_test(files[flag["path"]]))),
            *(flag for change in changes for flag in _script_flags(change, scripts))]


def _declared(line: str) -> list[str]:
    """The names or titles a line gives to functions, classes or tests."""
    return [match["name"] or match["title"] for match in DECLARATION.finditer(line)]


def _held_test(change: FileChange) -> bool:
    """Whether a file that goes held an assertion or a test, as far as its lines tell."""
    removed = [line for hunk in change.hunks for line in hunk.removed]
    return bool(_assertions(removed)) or any(TEST.search(text) for _, text in removed if not COMMENT.match(text))


def _adds_test(change: FileChange, number: int, named: set[str]) -> bool:
    """Whether the skip on this line belongs to a test the change adds: one declared in the same run of added lines, where none
    goes, by a name no removed line had."""
    if change.status == "A":
        return True
    hunk = next((hunk for hunk in change.hunks if any(line == number for line, _ in hunk.added)), None)
    if hunk is None or any(_declared(line) for _, line in hunk.removed):
        return False
    return bool(names := _test_at(dict(hunk.added), number)) and not named.intersection(names)


def _test_at(lines: Mapping[int, str], number: int) -> list[str]:
    """The name of the test that a marker on this line is about, as far as these lines tell. A comment may stand above it or in it."""
    marker = lines.get(number, "")
    below = next(line for line in range(number, number + len(lines) + 1) if not COMMENT.match(lines.get(line, "")))
    names = _declared(marker) or (_test_at(lines, below) if below > number else [])
    step = 1 if MARKER.match(marker) else -1  # A decorator stands above its test, a call in the body below its head.
    while not names and (number := number + step) in lines:
        if step > 0 or _indent(lines[number]) < _indent(marker):
            names = _declared(lines[number])
    return names


def _git(target_dir: Path, *args: str, env: dict[str, str] | None = None,
         stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=target_dir, env=env, input=stdin,
                              capture_output=True, check=False, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise IntegrityError("integrity-git-failed", f"Git did not finish within 120 seconds in {target_dir}.") from exc
    except OSError as exc:
        raise IntegrityError("integrity-no-git", f"Git could not run in {target_dir}: {exc}") from exc


def _stderr(result: subprocess.CompletedProcess[bytes]) -> str:
    return result.stderr.decode("utf-8", "replace").strip()


def _require_work_tree(target_dir: Path) -> None:
    inside = _git(target_dir, "rev-parse", "--is-inside-work-tree")
    if inside.returncode or inside.stdout.strip() != b"true":
        detail = _stderr(inside)
        raise IntegrityError("integrity-no-git", f"The integrity scan needs a Git work tree: {target_dir}"
                             + (f" ({detail})" if detail else ""))


def _resolve_base(target_dir: Path, revision: str) -> str:
    result = None if revision.startswith("-") else _git(target_dir, "rev-parse", "--verify", "--quiet",
                                                         f"{revision}^{{commit}}")
    commit = result.stdout.decode("ascii", "replace").strip() if result is not None else ""
    if result is None or result.returncode or not COMMIT_ID.fullmatch(commit):
        raise IntegrityError("integrity-unknown-base",
                             f"Base {revision!r} is not a commit here; pass --base with {BASE_RULE}.")
    ancestor = _git(target_dir, "merge-base", "--is-ancestor", commit, "HEAD")
    if ancestor.returncode == 1:
        raise IntegrityError("integrity-base-not-ancestor",
                             f"Base {revision!r} is not an ancestor of HEAD, so newer work there would look removed; "
                             f"pass --base with {BASE_RULE}.")
    if ancestor.returncode:
        raise IntegrityError("integrity-git-failed", f"Git could not compare {revision!r} with HEAD: {_stderr(ancestor)}")
    return commit


def _excluded(planning_dir: Path, target_dir: Path) -> tuple[str, ...]:
    """Planning files inside the target are the plugin's own records, not the change."""
    try:
        relative = planning_dir.resolve().relative_to(target_dir.resolve())
    except ValueError:
        return ()
    if relative == Path("."):
        return ("implementation/", "sections/", "reviews/", *(f"{name}/" for name in _policy.STATE_DIRS))
    return (relative.as_posix() + "/",)


def _checked(result: subprocess.CompletedProcess[bytes], doing: str) -> subprocess.CompletedProcess[bytes]:
    if result.returncode:
        raise IntegrityError("integrity-git-failed", f"Git could not {doing}: {_stderr(result)}")
    return result


def _size(path: Path) -> float:
    """A file's size without following a link; infinite when it cannot be read, so a size cap leaves it out."""
    try:
        return path.lstat().st_size
    except OSError:
        return math.inf


@contextmanager
def _scratch_index(target_dir: Path, excluded: tuple[str, ...], *, kept: bool, every_file: bool = False, max_file_bytes: int | None = None,
                   env: Mapping[str, str] = os.environ) -> Generator[dict[str, str], None, None]:
    """Git's environment over a scratch copy of the index that reads hidden entries again and holds the untracked
    files Git does not ignore: the code, test and config files the scan reads, or with `every_file` all of them, each at
    most `max_file_bytes` when given. The real index stays untouched. Their content is `kept` in the repository, or they are
    there by name only, and Git writes nothing into it."""
    from ..core.tool_files import in_tool_folder

    with _refuse("integrity-git-failed"):
        listed = _git_listing.untracked(target_dir, os.environ)
    # Like receipts, skip dependency and tool folders such as an unignored `venv/`, and nested repositories, which
    # Git lists as folders.
    untracked = [name for name in listed if not name.endswith(b"/")
                 and not (text := name.decode("utf-8", "replace")).startswith(excluded)
                 and (every_file or _file_class(text)) and not in_tool_folder(text)
                 and (max_file_bytes is None or _size(target_dir / os.fsdecode(name)) <= max_file_bytes)]
    with ExitStack() as stack:
        with _refuse("integrity-git-failed"):
            env = stack.enter_context(_diffs.revealed_index(target_dir, env))
            if not kept:
                env = stack.enter_context(_diffs.writing_elsewhere(target_dir, env))
        if untracked:
            _checked(_git(target_dir, "--literal-pathspecs", "-c", "core.splitIndex=false", "add",
                          *(() if kept else ("--intent-to-add",)), "--pathspec-from-file=-", "--pathspec-file-nul", env=env,
                          stdin=b"\0".join(untracked)), "list untracked files")
        yield env


def collect_changes(target_dir: Path, base: str, excluded: tuple[str, ...] = (), *, every_file: bool = False, max_file_bytes: int | None = None,
                    env: Mapping[str, str] = os.environ, end: str | None = None) -> list[FileChange]:
    """Changes from base, a commit or a tree that `env` lets Git read, to `end` or the working tree; untracked files Git does not ignore
    count as added: those the scan reads, or with `every_file` all of them, but none under `excluded`, whose tracked
    files callers leave out. Git diffs a file over `max_file_bytes` as binary, so it keeps its path but no lines."""
    limit = ("-c", f"core.bigFileThreshold={max_file_bytes}") if max_file_bytes is not None else ()
    # Pairing works per hunk, so neither `GIT_DIFF_OPTS` nor `diff.interHunkContext` may widen or merge them.
    env = {key: value for key, value in env.items() if key != "GIT_DIFF_OPTS"}
    # Files that are there by name let rename detection pair those moved without `git add`.
    with nullcontext(env) if end else _scratch_index(target_dir, excluded, kept=False, every_file=every_file, env=env) as env:
        diff = _checked(_git(target_dir, *limit, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=1",
                             "--inter-hunk-context=0", "--find-renames", "--src-prefix=a/", "--dst-prefix=b/",
                             "--submodule=short", "--relative", base, *([end] if end else []), "--", env=env), "diff the change")
    return parse_diff(diff.stdout.decode("utf-8", "replace"))


def outside(change: FileChange, inside: Callable[[str], bool]) -> FileChange | None:
    """`change` without the paths `inside` holds: None when they hold its file, and a rename across their edge as the
    side left outside, an added or a deleted file with that side's lines only."""
    new, old = not inside(change.path), change.old_path is not None and not inside(change.old_path)
    if change.old_path is None or new == old:
        return change if new else None
    if new:
        return replace(change, status="A", old_path=None,
                       hunks=[replace(hunk, removed=[], old_side={}) for hunk in change.hunks])
    return replace(change, path=change.old_path, status="D", old_path=None,
                   hunks=[replace(hunk, added=[], new_side={}) for hunk in change.hunks])


def start_snapshot(planning_dir: Path, target_dir: Path, every_file: bool = False,
                   max_file_bytes: int | None = None) -> str | None:
    """The tree of the working tree as the scan reads it, or with `every_file` as the rules check reads it, without
    untracked files over `max_file_bytes`, which that check reads by path only; None when that is the tree of `HEAD`.
    Setup allows uncommitted edits, and the change is read from this so edits made before the work are not part of
    it."""
    with _scratch_index(target_dir, _excluded(planning_dir, target_dir), kept=True, every_file=every_file,
                        max_file_bytes=max_file_bytes) as env:
        _checked(_git(target_dir, "-c", "core.splitIndex=false", "add", "--update", "--", ".", env=env),
                 "snapshot uncommitted edits")
        tree = _checked(_git(target_dir, "write-tree", env=env), "snapshot uncommitted edits")
    snapshot = tree.stdout.decode("ascii", "replace").strip()
    head = _git(target_dir, "rev-parse", "--verify", "--quiet", "HEAD^{tree}")
    return None if head.returncode == 0 and head.stdout.decode("ascii", "replace").strip() == snapshot else snapshot


def _load_record(planning_dir: Path) -> dict[str, Any]:
    path = planning_dir / RECORD
    if not path.exists():
        return {"version": 1, "justifications": {}}
    with _refuse("integrity-invalid-record"):
        record: object = _storage.load_json(path)
    if not isinstance(record, dict) or record.get("version") != 1 or not isinstance(record.get("base", ""), str):
        raise IntegrityError("integrity-invalid-record", f"Unexpected integrity record: {path}")
    reasons = record.get("justifications")
    if not isinstance(reasons, dict) or not all(
            isinstance(item, dict) and isinstance(item.get("reason"), str) and item["reason"].strip()
            for item in reasons.values()):
        raise IntegrityError("integrity-invalid-record", f"Unexpected integrity record: {path}")
    return record


def _setup_start(planning_dir: Path, every_file: bool = False) -> SetupStart:
    """The commit the first `implement-setup` recorded, its snapshot of uncommitted edits, when it recorded them, and the recorded
    sections' commits. The snapshot has the files the scan reads, or with `every_file` all of them, which an older run may lack."""
    from ..implement.state import implementation_evidence_by_section, load_implementation_config

    with _refuse("integrity-invalid-config"):
        config = load_implementation_config(planning_dir)
        commits = [str(record.get("commit")) for record in implementation_evidence_by_section(planning_dir).values() if isinstance(record, dict)]
    key = CHANGE_TREE if every_file and config.get(CHANGE_TREE) is not None else "base_tree"
    base, tree = config.get("base_commit"), config.get(key)
    if tree is not None and not (isinstance(tree, str) and COMMIT_ID.fullmatch(tree)):
        raise IntegrityError("integrity-invalid-config", f"The implementation config's {key} is not an object id.")
    return base if isinstance(base, str) and base else None, tree, [name for name in commits if re.fullmatch("[0-9a-fA-F]{7,64}", name)]


def hidden_checks(target_dir: Path, excluded: tuple[str, ...] = ()) -> list[tuple[str, str, str]]:
    """Test and config paths Git skips reading, each with its flag and the command that clears it."""
    return [(path, flag, f"git update-index --no-{flag} -- {shlex.quote(path)}")
            for path, flag in _diffs.hidden_paths(target_dir)
            if _file_class(path) in {"test", "config"} and not path.startswith(excluded)]


def _start(target_dir: Path, setup: SetupStart, base: str) -> tuple[str, list[dict[str, Any]]]:
    """What the change is read from: setup's snapshot of uncommitted edits when the base is setup's commit and the
    snapshot survives, else the base. Another base than setup's, or a lost snapshot, adds a flag."""
    setup_base, tree, _ = setup
    if setup_base is not None and base != setup_base:
        return base, [_flag("base-moved", ".", None, f"Scan base moved from {setup_base[:12]} to {base[:12]}",
                            identity=f"{setup_base} {base}")]
    if tree is not None and _git(target_dir, "cat-file", "-e", f"{tree}^{{tree}}").returncode == 0:
        return tree, []
    if tree is not None:
        return base, [_flag("snapshot-lost", ".", None, f"Setup's snapshot {tree[:12]} of uncommitted edits is gone, "
                            "so edits made before the work count as new", identity=tree)]
    return base, []


def _flags(planning_dir: Path, target_dir: Path, setup: SetupStart, base: str) -> tuple[list[dict[str, Any]], str | None]:
    """The flags, and a line on those left out as the default branch's. Scanning from another commit than setup's, or without its
    snapshot, leaves part of the change unscanned or counts earlier edits as new. Either needs a reason; so does a file Git skips."""
    excluded = _excluded(planning_dir, target_dir)
    source, flags = _start(target_dir, setup, base)
    with _refuse("integrity-git-failed"):
        hidden = hidden_checks(target_dir, excluded)
        own, note = _merged_upstream.own(target_dir, base, source, setup[2], lambda start, env, end=None: scan([
            change for change in collect_changes(target_dir, start, excluded, env=env, end=end) if not change.path.startswith(excluded)]), _test_at)
    flags.extend(_flag("hidden-index-state", path, None, f"Git skips reading this {flag} file until you run: {command}",
                       identity=flag) for path, flag, command in hidden)
    return _identify(flags + own), note


def _report(planning_dir: Path, base: str, flags: list[dict[str, Any]], note: str | None, record: dict[str, Any]) -> dict[str, Any]:
    reasons = record["justifications"]
    for flag in flags:
        if flag["id"] in reasons:
            flag["justification"] = reasons[flag["id"]]["reason"]
    unjustified = [flag["id"] for flag in flags if flag["blocking"] and "justification" not in flag]
    payload: dict[str, Any] = {"success": not unjustified, "base": base, "record": str(planning_dir / RECORD),
                               "flags": flags, "unjustified": unjustified, **({"note": note} if note else {})}
    if unjustified:
        payload["next_action"] = ("Revert each unjustified loosening, or record why it is right with integrity-scan "
                                  "--planning-dir PLANNING_DIR --justify ID REASON.")
    return payload


def _recorded_base(planning_dir: Path, target_dir: Path,
                   every_file: bool = False) -> tuple[dict[str, Any], SetupStart, str] | None:
    """The integrity record, setup's start and the scan's base resolved in the work tree; None when no base was ever
    recorded."""
    record = _load_record(planning_dir)
    setup = _setup_start(planning_dir, every_file)
    base = record.get("base") or setup[0]
    if base is None:
        return None
    _require_work_tree(target_dir)
    return record, setup, _resolve_base(target_dir, base)


def current_change(planning_dir: Path, target_dir: Path, max_file_bytes: int) -> tuple[str, list[FileChange], str | None] | None:
    """The scan's base, the change of files of every kind outside the plan's records, read from setup's every-file snapshot, a file
    over `max_file_bytes` without lines, and why merged work of the default branch is still in it; None when no base was ever
    recorded. Raises IntegrityError when Git cannot read the change."""
    if (recorded := _recorded_base(planning_dir, target_dir, every_file=True)) is None:
        return None
    _, setup, base = recorded
    source, _ = _start(target_dir, setup, base)
    excluded = _excluded(planning_dir, target_dir)
    with _refuse("integrity-git-failed"):
        changes, note = _merged_upstream.own(target_dir, base, source, setup[2], lambda start, env: collect_changes(
            target_dir, start, excluded, every_file=True, max_file_bytes=max_file_bytes, env=env))
    return base, [kept for change in changes if (kept := outside(change, lambda path: path.startswith(excluded))) is not None], note


def postflight_report(planning_dir: Path, target_dir: Path) -> dict[str, Any] | None:
    """The final gate's scan, or None when no base was ever recorded (older plans, non-Git targets)."""
    try:
        if (recorded := _recorded_base(planning_dir, target_dir)) is None:
            return None
        record, setup, base = recorded
        return _report(planning_dir, base, *_flags(planning_dir, target_dir, setup, base), record)
    except IntegrityError as exc:
        return {"success": False, "error_code": exc.code, "error": str(exc)}


def integrity_scan(args: argparse.Namespace) -> int:
    from ..checks.mutable_inputs import target_directory

    planning_dir = _storage.resolve_path(args.planning_dir)
    writes = bool(args.base or args.justify)
    try:
        with _refuse("integrity-invalid-config"):
            target_dir = target_directory(planning_dir, args.target_dir)
        _require_work_tree(target_dir)
        with ExitStack() as stack:
            if writes:  # concurrent justifications must not drop each other's reasons
                with _refuse("integrity-write-failed"):
                    stack.enter_context(_storage.file_lock(planning_dir / RECORD))
            record = _load_record(planning_dir)
            setup = _setup_start(planning_dir)
            base = args.base or record.get("base") or setup[0]
            if base is None:
                raise IntegrityError("integrity-no-base", f"No base commit is recorded for this plan; pass --base with "
                                                          f"{BASE_RULE}.")
            base = _resolve_base(target_dir, base)
            flags, note = _flags(planning_dir, target_dir, setup, base)
            by_id = {flag["id"]: flag for flag in flags}
            for flag_id, reason in args.justify:
                if flag_id not in by_id:
                    raise IntegrityError("integrity-unknown-flag", f"No current flag has id {flag_id}; rerun the scan.")
                if not (reason := " ".join(reason.split())):
                    raise IntegrityError("integrity-empty-reason", f"Give a reason for {flag_id}.")
                flag = by_id[flag_id]
                record["justifications"][flag_id] = {"kind": flag["kind"], "path": flag["path"], "text": flag["text"],
                                                     "reason": reason}
            if writes:
                record["base"] = base
                record["justifications"] = {key: value for key, value in record["justifications"].items()
                                            if key in by_id}
                with _refuse("integrity-write-failed"):
                    _storage.write_json(planning_dir / RECORD, record)
    except IntegrityError as exc:
        return _output.print_json({"success": False, "error_code": exc.code, "error": str(exc)}, 1)
    payload = _report(planning_dir, base, flags, note, record)
    return _output.print_json(payload, 0 if payload["success"] else 1)
