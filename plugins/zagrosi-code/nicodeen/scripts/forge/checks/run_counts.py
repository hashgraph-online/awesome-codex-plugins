"""How many tests a captured run executed, read from the summary its test runner printed.

A check can exit 0 having run nothing: a filter that matches no test, files the runner never found, every test
skipped. Runners say so only in their summary, so this reads the summaries of the common ones. Output without a
summary it knows, such as a type check's, stays uncounted rather than guessed, and so does a zero that may be wrong.
"""
from __future__ import annotations

import re
from bisect import bisect_left
from pathlib import Path

from ..core import redaction

KINDS = ("passed", "failed", "skipped")
TAIL = 1500  # Characters of a failed run that are shown.
IDLE = "a linter found no files to check, so its pass says nothing"
# Bytes of each stream kept for counting; a receipt keeps a far shorter tail.
LIMIT = 512 * 1024
# What each runner's own word for a result means here. An expected failure ran, and so did a test that passed on a
# retry. Words that count something else, such as warnings or deselected tests, are left out.
_WORDS = {
    "passed": ("passed", "pass", "passing", "succeeded", "xfailed", "xpassed", "expected fail", "expected failures",
               "flaky", "measured", "+"),
    "failed": ("failed", "fail", "failing", "failure", "failures", "error", "errors", "cancelled",
               "unexpected successes", "-"),
    "skipped": ("skipped", "skip", "skips", "ignored", "pending", "pendings", "omissions", "todo", "todos", "incomplete",
                "did not run", "~"),
}
_KIND = {word: kind for kind, words in _WORDS.items() for word in words}
_ANY = "|".join(sorted((word for word in _KIND if word.isalpha() or " " in word), key=len, reverse=True))
_ITEM = re.compile(rf"(?P<count>\d+) (?:tests? |scenarios? )?(?P<word>{_ANY})\b"
                   rf"|(?:\b(?P<name>{_ANY})\s*[:=]?\s*|(?P<sign>[+~-]))(?P<value>\d+)", re.I)
_SECONDS = r"\d+(?:\.\d+)?"
_LISTED = r"\d+ [a-z]+(?: [a-z]+)?"

# One pattern per summary, each tied to a whole line or to words only its runner prints, so that an application's own
# output is not taken for one. `items` lists counts by result; `total` says how many there were in all, for runners
# that name only what did not pass; a pattern with neither says that nothing ran. `asserted` is proof that something did.
_UNITTEST = rf"^Ran (?P<total>\d+) tests? in {_SECONDS}s\s+(?:OK|FAILED|NO TESTS RAN)(?: \((?P<items>[^)\n]*)\))?$"
_RSPEC = (r"^(?P<total>\d+) examples?, "
          r"(?P<items>\d+ failures?(?:, \d+ pending)?(?:, \d+ errors? occurred outside of examples)?)$")
_CARGO = r"^test result: (?:ok|FAILED)\. (?P<items>\d+ passed; \d+ failed; \d+ ignored(?:; \d+ measured)?)"
_SUMMARIES = [re.compile(pattern, re.M) for pattern in (
    # pytest: `== 1 failed, 2 passed in 0.12s ==` or `no tests ran in 0.01s`, and what --collect-only prints.
    rf"^(?:=+ )?(?P<items>(?:no tests ran|{_LISTED})(?:, {_LISTED})*) in {_SECONDS}s(?: \([\w:, ]+\))?(?: =+)?$",
    rf"^(?:=+ )?\d+/\d+ tests? collected(?: \([^)\n]*\))? in {_SECONDS}s(?: =+)?$",
    # unittest and Django.
    _UNITTEST,
    # Jest, Vitest, then Pest and `artisan test`, which names a test that ran by what it raised.
    r"^Tests: +(?P<items>(?:\d+ [a-z]+, )*)\d+ total$",
    rf"^ +Tests {{2}}(?P<items>no tests|{_LISTED}(?: \| {_LISTED})*)(?: \(\d+\))?$",
    r"^ +Tests: +(?P<pest>\d+ [a-z]+(?:, \d+ [a-z]+)*) \((?P<asserted>\d+) assertions?\)$",
    r"^No test(?:s| files) found, exiting with code \d+",
    # Mocha, Playwright and AVA: one indented line per result.
    r"^ {2}(?P<items>\d+ (?:passing|pending|failing|passed|failed|flaky|skipped|did not run|tests? (?:passed|failed|skipped)))"
    r"(?: \([^)\n]+\))?$",
    r"^Error: No tests found",
    # Bun, then Deno.
    r"^(?P<items>(?: *\d+ (?:pass|fail|skip|todo|filtered out|errors?|snapshots?[^\n]*|expect\(\) calls)\n){1,9})Ran \d+ tests? across ",
    r"^(?:ok|FAILED) \| (?P<items>\d+ passed[^\n]*) \([^)\n]*\)$",
    # cargo test, one line per binary, and cargo-nextest.
    _CARGO,
    rf"^ *Summary \[ *{_SECONDS}s\] \d+(?:/\d+)? tests? run: (?P<items>[^\n]+)$",
    # RSpec, minitest and Rails, test-unit, then ExUnit and Bats.
    _RSPEC,
    r"^(?P<total>\d+) (?:runs|tests), (?P<asserted>\d+) assertions, "
    r"(?P<items>\d+ failures, \d+ errors, \d+ (?:skips|pendings, \d+ omissions))",
    r"^(?:(?P<asserted>\d+) (?:doctests?|propert(?:y|ies)), )*(?P<total>\d+) tests?, (?P<items>\d+ failures?(?:, \d+ [a-z]+)*)$",
    # PHPUnit.
    r"^OK \((?P<total>\d+) tests?, \d+ assertions?\)$",
    r"^Tests: (?P<total>\d+), Assertions: (?P<asserted>\d+)(?P<items>(?:, [A-Za-z ]+: \d+)*)\.$",
    r"^No tests executed!$",
    # dotnet test, whose summary has three layouts.
    r"^(?:Passed|Failed|Skipped)! +- (?P<items>Failed: +\d+, Passed: +\d+, Skipped: +\d+), Total: +\d+",
    r"^Test summary: total: \d+, (?P<items>failed: \d+, succeeded: \d+, skipped: \d+)",
    r"^Test run summary: [^\n]*\n +total: \d+\n(?P<items>(?: +(?:failed|succeeded|skipped): \d+\n?)+)",
    r"^No test (?:matches the given testcase filter|is available in )",
    # Maven: the line that sums up a module, which names no time or class.
    r"^(?:\[\w+\] )?Tests run: (?P<total>\d+), (?P<items>Failures: \d+, Errors: \d+, Skipped: \d+)(?:, Flakes: \d+)?$",
    r"^(?:\[\w+\] )?No tests to run[.!]$",
    # CTest.
    r"^\d+% tests passed, (?P<items>\d+ tests failed) out of (?P<total>\d+)$",
    r"^No tests were found!!!$",
    # XCTest, where only the outermost suite counts, then Swift Testing.
    r"^Test Suite '(?:All|Selected) tests' (?:passed|failed)[^\n]*\n\s*Executed (?P<total>\d+) tests?, with (?P<items>[^(\n]+)",
    r"Test run with (?P<total>\d+) tests? (?:in \d+ suites? )?(?:passed|failed) after",
    # Dart and Flutter.
    r"^\d\d:\d\d (?P<items>\+\d+(?: ~\d+)?(?: -\d+)?): (?:All tests passed!|All tests skipped\.|Some tests failed\.)$",
    r"^No tests ran\.$",
    # Behave and Cucumber, whose features and steps count nothing that their scenarios don't.
    r"^(?P<items>\d+ scenarios? passed, \d+ failed[^\n]*)$",
    r"^(?:(?:0|No) [Ss]cenarios|\d+ [Ss]cenarios? \((?P<items>[^)\n]+)\))\n(?:No|\d+) [Ss]teps?(?: \([^)\n]+\))?$",
    # Karma, Cypress, Jest with --changedSince or -o, GoogleTest, Ginkgo and prove, which are read only where they had nothing to run.
    r"\bExecuted 0 of (?:0|(?P<all>\d+) \(skipped (?P=all)\))(?= |$)",
    r"^ +│ Specs: +0 found \(\)",
    r"^No tests found related to files changed since ",
    r"^\[  PASSED  \] 0 tests\.$",
    r"^Ran 0 of \d+ Specs in ",
    r"^Files=0, Tests=0, ",
    # Gradle, one line per task, then ScalaTest and sbt.
    r"^> Task (?::[^\s:]+)*:(?:test|\w*Test) (?:NO-SOURCE|SKIPPED)$",
    r"^(?:\[\w+\] )?No tests (?:were executed\.$|to run for )",
    # Turborepo, Nx and pnpm, when the filter left them no script to run.
    r"^ *Tasks: +0 successful, 0 total$",
    r"^ NX {3}No (?:tasks|projects with [^\n]+) were run$",
    r'^No projects matched the filters in "',
)]
_PEST_RAN = re.compile(r"\b(?:deprecated|warnings?|notices?|risky)\b")
# node --test and tape. Node counts a file in which no test ran as one passing test, named after the file. A suite or a
# test with that name differs: the line above closes something inside it.
_NODE = re.compile(r"^(?:ℹ|#) tests +\d+\n(?P<items>(?:(?:ℹ|#) (?:suites|pass|fail|cancelled|skipped|todo) +\d+\n?)+)", re.M)
_NODE_FILE = re.compile(r"^(?P<parent>[ \t]+\S[^\n]*\n)?(?:✔|ok \d+ -) (?P<name>\S[^\n]*?\.[cm]?[jt]sx?)(?: \([\d.]+m?s\))?$", re.M)
_NODE_TEST = re.compile(r"\bnode:test\b|(?<!function )(?<![\w.$])(?:test|it|describe|suite)(?:\.\w+)*\s*\(")
_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
# A test file that could not load, for Jest and Vitest, whose test counts leave it out.
_FILES = re.compile(r"^(?:Test Suites: | *Test Files {2})(?P<items>[^\n]+)$", re.M)
# go test, whose plain output names packages only; -v and -json name the tests. A result follows what the test printed. In -json each
# printed line stands inside another that names the test it comes from, if any, and packages that run at the same time mix theirs.
_GO_TEST = re.compile(r'^(?:(?!\{)[^\n]*?--- (?P<plain>PASS|FAIL|SKIP): [^\s/]+ \(\d'
                      r'|\{(?=[^\n]*"Action":"(?P<event>pass|fail|skip)")(?=[^\n]*"Test":"[^"/]+"))', re.M)
_GO_RUN = re.compile(r"^=== RUN +[^\s/]+$", re.M)
_GO_PACKAGE = re.compile(r'^(?P<json>\{(?![^\n]*"Test":)[^\n]*"Output":")?(?:\?\s+\S+(?:\s+|\\t)\[no test files\]|(?:ok|FAIL)\s+\S+(?:\s+|\\t)(?:\(cached\)|[\d.]+s|\[\w+ failed\])'
                         r"(?P<ran>(?![^\n]*\[no tests to run\]))?)", re.M)
# What cargo prints as it starts a test binary, and what other runners print about tests that passed.
_CARGO_BINARY = re.compile(r"^ +(?:Running [^\n]*\([^)\n]*deps[^)\n]*\)|Doc-tests \S+)$", re.M)
_PASSES = r"(?:pass(?:ed|es|ing)?|succeeded|success(?:es|ful)?)"
_OTHERS = re.compile(
    rf"(?<![\d./])(?<!Executed 0 of )(?!20\d ok)[1-9]\d{{0,8}} (?:\w{{1,20}} )?(?:{_PASSES}|ok|specs?|scenarios?|examples?|assert(?:ion)?s)\b"
    rf"|\b(?:{_PASSES}(?: \w{{1,20}})?|tests?|assertions)\s{{0,20}}[:=\]]\s{{0,40}}[1-9]"
    rf"|\b{_PASSES} [1-9]\d{{0,8}}\b(?! ?(?:m?s|sec|min|m|h)\b)"
    r"|\bassertions\s{0,20}[|│]\s{0,40}[1-9]"  # Newman's table.
    r"|^\[\d+/\d+\] Testing "  # swift test --parallel.
    r"|^> Task (?::[^\s:]+)*:(?-i:test|\w*Tests?)(?: UP-TO-DATE| FROM-CACHE)?$", re.I | re.M)  # Not compileTestJava or testClasses.
_TAP = re.compile(r"^ok [1-9](?![^\n]*# (?:SKIP|TODO))", re.I | re.M)
_TASKS = re.compile(r"^ *Tasks: [^\n]+$", re.M)  # Turborepo counts the scripts it ran.
# How a tool that runs one script in many packages says that it starts one: pnpm, Turborepo, then yarn. What the script prints follows
# line by line behind the same mark, mixed with the lines of the others.
_STARTS = re.compile(r"^(?:(?P<pnpm>(?P<folder>\S+) [\w.:-]+)\$ |(?P<turbo>[^\s:]+:[\w.:-]+): cache |(?P<yarn>\[\S+\]): Process started$)", re.M)
# What linters say when they had no files, pre-commit of each hook, then Pyright, Black, ruff and ty of a whole run, and when they had some.
_NO_FILES = re.compile(r"\(no files to check\)Skipped$|^No source files found\.$|^No Python files are present to be formatted\."
                       r"|^(?:warning:|WARN) No [Pp]ython files found under the given path\(s\)$", re.M)
_LOOKED = re.compile(r"\.(?:Passed|Failed)$|\b[1-9]\d* (?:source )?files?\b", re.M)


def _counts(match: re.Match) -> dict[str, int]:
    groups = match.groupdict()
    found = dict.fromkeys(KINDS, 0)
    for item in _ITEM.finditer(groups.get("items") or _PEST_RAN.sub("passed", groups.get("pest") or "")):
        found[_KIND[(item["word"] or item["name"] or item["sign"]).lower()]] += int(item["count"] or item["value"])
    if total := int(groups.get("total") or 0):
        found["failed"] = min(found["failed"], total)  # One test can fail in several places.
        found["passed"] = max(total - found["failed"] - found["skipped"], 0)
    return found


def _go(text: str) -> tuple[list[dict[str, int]] | None, bool]:
    """The tests `go test` named, or None when it ran a package without naming them."""
    start = 0
    tests, packages = list(_GO_TEST.finditer(text)), list(_GO_PACKAGE.finditer(text))
    places = [test.start() for test in tests]
    for package in packages:
        if package["ran"] is not None and bisect_left(places, start) == bisect_left(places, package.start()):
            return None, False
        if not package["json"]:
            start = package.end()
    results = [(test["plain"] or test["event"]).lower() for test in tests]
    counts = {"passed": results.count("pass"), "failed": results.count("fail"), "skipped": results.count("skip")}
    return [counts] if results or packages else [], len(_GO_RUN.findall(text)) > len(results)


def _each_skipped(progress: str, ran: int) -> bool:
    """Whether unittest's progress shows `ran` skipped tests: it counts skipped classes and subtests with them."""
    line = progress.rstrip("\n").rsplit("\n", 2)[-2:-1]  # The one above the dashes.
    return line == ["s" * ran] or progress.count(" ... skipped ") == ran and " ... ok\n" not in progress


def _listed(text: str) -> tuple[list[dict[str, int]], bool]:
    counts, unsure = [], False
    for pattern in _SUMMARIES:
        start = 0
        for match in pattern.finditer(text):
            counts.append(_counts(match))
            asserted = int(match.groupdict().get("asserted") or 0)
            if pattern.pattern == _UNITTEST and (ran := int(match["total"])):
                unsure |= not _each_skipped(text[start:match.start()], ran)
            elif asserted or pattern.pattern == _RSPEC and "Failure/Error:" in text:  # A pending example failed as it should.
                unsure = True
            start = match.end()
    if not any(count["failed"] for count in counts):
        counts += [{**dict.fromkeys(KINDS, 0), "failed": _counts(match)["failed"]} for match in _FILES.finditer(text)]
    return counts, unsure


def _script(root: Path, name: str) -> bool | None:
    """Whether a file that Node reports as one passing test is a test itself, a script of plain assertions; None when
    its text can't tell."""
    path = root / name
    try:
        source = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    except OSError:
        source = None
    if source is None and " " in name:
        return True  # No file, but a test called "loads config.js".
    if source is None or any(f"{quote}{path.name}{quote}" in source for quote in "'\"`"):  # A test may have its name.
        return None
    return bool(_COMMENT.sub("", source).strip()) and not _NODE_TEST.search(source)


def _node(text: str, root: Path) -> tuple[list[dict[str, int]], bool]:
    counts, unsure, start = [], False, 0
    for match in _NODE.finditer(text):
        node = _counts(match)
        for file in _NODE_FILE.finditer(text, start, match.start()):
            if not file["parent"] and not (ran := _script(root, file["name"])):
                node["passed"] = max(node["passed"] - 1, 0)
                unsure |= ran is None
        counts.append(node)
        start = match.end()
    return counts, unsure


def _others(texts: list[str]) -> bool:
    """Whether a runner whose summary isn't read here says that it ran tests."""
    if sum(len(_CARGO_BINARY.findall(text)) for text in texts) > sum(len(re.findall(_CARGO, text, re.M)) for text in texts):
        return True
    for text in texts:
        tap = not _NODE.search(text) and _TAP.search(text)
        for pattern in (*_SUMMARIES, _NODE, _FILES, _TASKS):
            text = pattern.sub("", text)
        if tap or _OTHERS.search(text):
            return True
    return False


def _parts(texts: list[str]) -> list[tuple[str, str]]:
    """What each package printed, with its folder as far as the output names it, where a tool ran a script in many of them at once; else the texts as they are."""
    marks = {match["pnpm"] or match["turbo"] or match["yarn"]: match["folder"] or "" for text in texts for match in _STARTS.finditer(text)}
    parts = []
    for text in texts:
        lines: dict[str, list[str]] = {mark: [] for mark in ("", *marks)}
        for line in text.split("\n") if marks else ():
            mark, _, said = line.partition(": ")
            lines[mark if mark in marks else ""].append(said if mark in marks else line)
        parts += [("\n".join(rows), marks.get(mark, "")) for mark, rows in lines.items() if rows] if marks else [(text, "")]
    return parts


def read(*streams: str, root: Path) -> dict[str, int] | None:
    """The tests that passed, failed and were skipped, over every summary in the output, or None when no runner known
    here printed one or when some ran that it doesn't count. `root` is the folder the command ran in."""
    parts = _parts([redaction.ANSI.sub("", stream).replace("\r\n", "\n") for stream in streams])
    found, unsure = [], False
    for text, folder in parts:
        for counts, doubt in (_go(text), _listed(text), _node(text, root / folder)):
            if counts is None:
                return None
            found += counts
            unsure |= doubt
    tests = {kind: sum(count[kind] for count in found) for kind in KINDS}
    return tests if found and (executed(tests) or not unsure and not _others([text for text, _ in parts])) else None


def executed(tests: dict[str, int]) -> int:
    """How many tests ran to a result; a skipped one did not."""
    return tests["passed"] + tests["failed"]


def problem(tests: dict[str, int] | None) -> str | None:
    """Why a run shows nothing: it says that no test ran. An uncounted run gets the benefit of the doubt."""
    if tests is None or executed(tests):
        return None
    skipped = tests["skipped"]
    return "the check ran no tests" + (f" and skipped {skipped}" if skipped else "")


def _cut(ran: dict) -> bool:
    return bool(ran.get("stdout_truncated") or ran.get("stderr_truncated"))


def counted(ran: dict, root: Path) -> dict[str, int] | None:
    """What `read` finds in a finished run, or None where its output was cut, as the rest may name tests that ran."""
    return None if _cut(ran) else read(ran["stdout"], ran["stderr"], root=root)


def failure(ran: dict, timeout: float, root: Path) -> str | None:
    """Why a finished run is no pass, in words: how it ended, or that it says itself that no test ran."""
    if ran["timed_out"]:
        return f"stopped after {timeout:g} s, the limit that --timeout sets"
    if ran["returncode"]:
        return "the program is missing or cannot start" if ran["returncode"] == 127 else ran.get("termination_error") or f"exit code {ran['returncode']}"
    tests = counted(ran, root)
    return problem(tests) or (IDLE if tests is None and _had_no_files(ran) else None)


def _had_no_files(ran: dict) -> bool:
    """Whether a linter says that it had no files, and nothing says that some were looked at or that a test ran. Of no files, ruff and ty
    say as well that all checks passed."""
    said = redaction.ANSI.sub("", f"{ran['stdout']}\n{ran['stderr']}")
    return (not _cut(ran) and bool(_NO_FILES.search(said)) and not _LOOKED.search(said) and not _others([said])
            and said.count("All checks passed!") <= said.count(" files found under the given path(s)"))


def last_words(ran: dict) -> str:
    """The end of what a run printed, without secrets."""
    said = (ran["stdout"] + ran["stderr"]).strip()
    return redaction.redact(said[-TAIL:], cut=len(said) > TAIL)
