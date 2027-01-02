"""Break the code that a requirement cites, one small mistake at a time, and see whether the tests that it cites fail.

A mistake counts only when a cited test fails for it: one that doesn't compile, stops the whole run or never ends proves nothing."""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter, deque
from collections.abc import Iterator
from itertools import chain, zip_longest
import os
from pathlib import PurePosixPath
import re
from typing import Any, NamedTuple

from ..checks import run_counts as _run_counts
from ..core import redaction as _redaction
from ..testing import mutants as _mutants
from ..testing import mutation_gaps as _gaps
from ..testing import mutation_workspace as _mutation_workspace
from . import code_places as _places
from . import failed_tests as _failed_tests
from . import observed as _observed
from .failed_tests import Failed, Finder
from .observed import Behavior

EACH = 8  # Mistakes that are tried for one requirement unless more are asked for. Each of its places gets one in any case.
MANY = 2 * EACH  # Mistakes in one place that may fail to compile before it is given up.
CODE = 100  # Characters of a line that is shown.
GONE = frozenset({"", "pass", "nil", "_ = 0"})  # What stands in for a line that is gone, besides semicolons.
ASK = "Say what to break there, as in - Break: `old text` -> `new text`"
REFUSED = "every mistake in it either doesn't compile, keeps the tests from loading, stops the whole run or never ends"
UNBUILT = re.compile(r"\[(?:build|setup) failed\]|could not compile `|\berror(?:\[E\d{4}\]| (?:TS|CS|BC|FS)\d{3,5}\b)|COMPILATION ERROR|[Cc]ompilation (?:failed|error)|"
                     r"Execution failed for task '[^'\n]*[cC]ompile|^\S+:\d+(?::\d+)?: (?:fatal )?error: (?!-\[|[\w.]+ : )|Parse error: syntax error|Transform failed with \d+ error|"  # XCTest writes `error: -[Tests testAdds] : …`.
                     r"\bERROR collecting |Failed to import test module|Test suite failed to run|An error occurred while loading ", re.MULTILINE)  # A file of tests that doesn't load.
Edit = tuple[int, int, str]  # Where in the text a mistake starts and ends, and what stands there instead.


class Late(Exception):
    """The time is up."""


class Mistake(NamedTuple):
    """What to break on one line of the code that a requirement cites, and what else to try there."""
    place: _places.Place
    at: int  # How many lines of code stand before it there.
    edits: list[Edit]
    named: bool = False  # Whether the entry says to try it.


class Met(NamedTuple):
    """What the tests made of one mistake."""
    result: str  # `passed`, `failed`, or `nothing` where it proves nothing, for this reason.
    why: str = ""
    failed: list[Failed] = []
    tail: str = ""  # The end of what a run printed that names no test that failed.
    cut: list[int] = []  # How many tests ran before this one ended, and how many there are.


class Verdict(NamedTuple):
    """What the tests said of one requirement."""
    problem: str  # `untried` or `not-run` where they met no broken code.
    why: list[str]  # Each of its places and breaks that was not tried, and the reason.
    untried: int = 0  # Such places.
    tried: int = 0
    possible: int = 0  # Mistakes that its code has room for.
    named: int = 0  # Those that were tried because its entry says so.
    noticed: tuple[dict[str, Any], ...] = ()
    unnoticed: tuple[dict[str, Any], ...] = ()
    tail: str = ""


def shown(text: str, edit: Edit) -> tuple[str, str]:
    """The line of a mistake before and after it, "" when it is gone. A long one is cut down to the part around the mistake."""
    start, end, new = edit
    old = text[start:end]
    before, after = text[text.rfind("\n", 0, start) + 1:start], "" if old.endswith("\n") else text[end:].partition("\n")[0]
    lines = [" ".join(f"{before}{one}{after}".split()) for one in (old, new)]
    if lines[1].strip("; ") in GONE:
        lines[1] = ""
    if max(map(len, lines)) > CODE:
        skip = max(0, len(os.path.commonprefix(lines)) - CODE // 3)
        lines = [f"{'…' if skip else ''}{line[skip:]}" for line in lines]
    was, now = (_redaction.redact(line if len(line) <= CODE else f"{line[:CODE - 1]}…") for line in lines)
    return was, now


def _given(text: str, place: _places.Place, rows: list[int], breaks: list[tuple[str, str]]) -> Iterator[Mistake]:
    """The breaks that an entry names and that stand in one of its places, whose code is in these rows."""
    starts = [0, *(match.end() for match in re.finditer("\n", text)), len(text) + 1]
    begin, end = starts[place.first - 1], starts[min(place.last, len(starts) - 1)] - 1
    for old, new in breaks:
        if (at := text.find(old, begin, end)) >= 0:
            yield Mistake(place, bisect_left(rows, text.count("\n", 0, at) + 1), [(at, at + len(old), new)], True)


class Prover:
    """One test command in a copy of the project, and what it said about each mistake so far."""

    def __init__(self, workspace: _mutation_workspace.Workspace, tests: _gaps._Tests, about: dict[str, Any], files: _places.Files, finder: Finder) -> None:
        self.workspace, self.tests, self.about, self.files, self.finder = workspace, tests, about, files, finder
        self.sources: dict[str, _gaps.Source] = {}
        self.known: dict[tuple[str, Edit], Met] = {}
        self.loads: dict[str, bool] = {}
        self.unsure = False  # Whether a test failed since they last passed as they are.

    def source(self, file: str) -> _gaps.Source:
        if file not in self.sources:
            if (raw := self.workspace.read(file)) is None:
                raise ValueError(f"{file} is left out of the copy that the tests run in.")
            self.sources[file] = _gaps._source(raw, file.lower().endswith(".py"))
        return self.sources[file]

    def _mistakes(self, behavior: Behavior) -> tuple[list[Mistake], dict[str, str]]:
        """What to break for a requirement, from each of its places in turn, and why nothing can be broken in some of them."""
        if problem := _observed.misplaced(self.files, behavior):
            raise ValueError(f"{behavior.id}: {problem}")
        given: list[Mistake] = []
        places: list[list[Mistake]] = []
        why = {}
        for cited in behavior.code:
            place = _places.find(self.files, cited)
            source, held = self.source(place.file), _places.rows(self.files, place)
            given += _given(source.text, place, held, behavior.breaks)
            try:
                found, costly = _gaps._broken(place.file, source, set(range(place.first, place.last + 1)))
            except ValueError as error:
                why[cited] = str(error)
                continue
            rows = _gaps.ordered(sorted(found.items()), lambda row: row[0] in costly)
            places.append([Mistake(place, bisect_left(held, line), [edit for _, edit in made]) for line, made in rows])
        return [*given, *filter(None, chain.from_iterable(zip_longest(*places)))], why

    def _meets(self, file: str, edit: Edit) -> Met:
        if (file, edit) not in self.known:
            self.known[file, edit] = self._met(file, edit)
        return self.known[file, edit]

    def _met(self, file: str, edit: Edit) -> Met:
        text = self.source(file).edited(*edit)
        if file.lower().endswith(".py") and not _mutants.compiles(text):
            return Met("nothing", "it doesn't compile")
        if (passed := self.tests.passes(file, self.source(file).encoded(text))) is None:
            raise Late
        if passed:
            return Met("passed")
        self.unsure = True
        streams = [self.tests.last[name] for name in ("stdout", "stderr")]
        said = "\n".join(streams)
        if self.tests.last["timed_out"] or UNBUILT.search(said):
            return Met("nothing", "the tests never end with it" if self.tests.last["timed_out"] else "it doesn't compile")
        failed = _failed_tests.read(*streams)
        if self.finder.unread(failed):
            return Met("nothing", "the tests don't load with it")
        ran, usual = _run_counts.read(*streams, root=self.workspace.copy), self.about.get("tests")
        if failed:
            counts = [_run_counts.executed(tests) for tests in (ran, usual)] if ran and usual else [0, 0]
            return Met("failed", failed=failed, cut=counts if counts[0] < counts[1] else [])
        if usual and ran is None:
            return Met("nothing", "it stops the whole run")  # Their runner sums up every other run.
        return Met("failed", tail=_redaction.redact(said).strip()[-1500:])

    def _runs(self, file: str) -> bool:
        """Whether the command fails when a whole file of tests is broken; one that passes doesn't run it."""
        if file not in self.loads:
            self.source(file)
            broken = self.tests.passes(file, _gaps.BROKEN.get(PurePosixPath(file).suffix.lower(), "}}} broken on purpose\n").encode())
            if broken is None:
                raise Late
            self.unsure |= not broken
            self.loads[file] = not broken
        return self.loads[file]

    def _settled(self) -> None:
        """Run the tests once more on the code as it is: what failed for a mistake has to pass without it."""
        if self.unsure:
            if (passed := self.tests.passes()) is None:
                raise Late
            if not passed:
                raise self.tests.unstable(self.about)
            self.unsure = False

    def judge(self, behavior: Behavior, each: int = EACH) -> Verdict:
        """Whether the tests that a requirement cites fail when its code breaks, in as many ways as this."""
        mistakes, unbroken = self._mistakes(behavior)
        possible = {(one.place.file, edit) for one in mistakes for edit in one.edits}
        tried: set[tuple[str, Edit]] = set()
        reached: set[str] = set()  # The places that a mistake was tried in,
        refused: Counter[str] = Counter()  # and how many in each came to nothing.
        noticed, missed, named, tail, why = [], [], 0, "", []
        waiting = deque((one, 0) for one in mistakes)
        while waiting:
            one, index = waiting.popleft()
            edit, cited, file = one.edits[index], one.place.cited, one.place.file
            if (file, edit) in tried:  # Another place that is cited holds this line as well.
                reached.add(cited)
            if (file, edit) in tried or not one.named and (len(tried) >= each and cited in reached or refused[cited] >= MANY):
                continue
            code, made = shown(self.source(file).text, edit)
            accepted = (code, made) in behavior.gaps  # Whoever wrote the entry says that no test has to notice it.
            met = Met("passed") if accepted else self._meets(file, edit)
            others = [(one, index + 1)] if index + 1 < len(one.edits) else []
            if met.result == "nothing":
                refused[cited] += 1
                possible.discard((file, edit))
                if one.named:
                    why.append(f"The break {_observed.span(code)} -> {_observed.span(made) if made else 'nothing'} was not tried: {met.why}.")
                waiting.extendleft(others)
                continue
            tried.add((file, edit))
            reached.add(cited)
            named += one.named
            row = {"cited": cited, "sha": one.place.sha, "at": one.at, "code": code, "made": made}
            if met.result == "failed" and any(self.finder.among(met.failed, test) for test in behavior.proof):
                noticed.append(row)
                waiting.extend(others)  # A subtler one on this line comes after every line had its first.
            else:
                by = dict.fromkeys(_redaction.redact(test.id)[:CODE] for test in met.failed)  # A runner can name one more than once.
                missed.append(row | ({"by": list(by)[:4]} if met.result == "failed" else {}) | ({"cut": met.cut} if met.cut else {}))
                tail = tail or met.tail
        left = [f"{cited} was not tried: {unbroken.get(cited, REFUSED)}. {ASK}." for cited in behavior.code if cited not in reached]
        why += left
        if not tried:
            self._settled()  # What was stopped may only have been slow.
            return Verdict("untried", why)
        if behavior.proof and not noticed:
            files = list(dict.fromkeys(_places.split(test)[0] for test in behavior.proof))
            if not any(map(self._runs, files)):
                return Verdict("not-run", [f"The command passes with {' and '.join(files)} broken, so it doesn't run {'it' if len(files) == 1 else 'them'}."], tried=len(tried))
        self._settled()
        return Verdict("", why, len(left), len(tried), len(possible), named, tuple(noticed), tuple(missed), tail)
