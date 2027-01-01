"""The other packages that a project asks for, as far as they bear on moving one: who holds it back, what it needs, and what moves along."""

from __future__ import annotations

import functools
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

from ..core import wording as _wording
from . import installed_copies as _copies
from . import package_facts as _facts
from . import package_flaws as _flaws
from . import package_rows as _rows
from . import package_verdicts as _verdicts
from . import python_manifests as _python
from . import version_ranges as _ranges

BEFORE, TOGETHER, ADD = "before this step", "together with this step", "add it together with this step"
NEVER = "no newer version of it fits yet"  # So nobody answers for the step, and npm refuses to lock it.
ALREADY = "that is so with the version in use too, so nothing changes for it"
LINES = 8  # Of another package on PyPI whose newest versions are asked about.
MOST = 60  # New packages that are looked up for one plan.
QUOTED = re.compile(r"""["']([^"']+)["']""")  # The words that a marker compares with, the name of an extra among them.
Demands = dict[str, list[str]]
Name = tuple[str, str]  # Ecosystem and name.


def demands(bench: _verdicts.Judge, facts: _facts.Facts, version: str) -> Demands | None:
    """What a version asks of the packages beside it: npm's peers, or all that a Python package requires, with several ranges where its markers differ.

    None where nobody said: that is no sign that it asks for nothing.
    """
    version = _ranges.spelled(facts.ecosystem, _ranges.public(version), facts.releases)
    if version not in facts.releases:
        return None
    if facts.ecosystem == "npm":
        return {peer: [wanted] for peer, wanted in facts.releases[version].peers}
    _, lines, why = bench.library.page(facts.name, version)
    found, lowest = defaultdict(list), next(iter(bench.runtimes.oldest["pypi"]), "")
    extras = {extra for row in bench.asked.get(("pypi", facts.name), ()) for extra in row.extras}  # `celery[redis]` asks for what goes with that one too.
    for line in lines:
        row = _python.requirement(line, "", "")
        if row and not row.local and ("extra" not in row.marker or extras & {_rows.python_name(word) for word in QUOTED.findall(row.marker)}) and _python.ever(row.marker, lowest):
            found[row.name].append(row.range)
    return None if why else dict(found)


def brings(bench: _verdicts.Judge, moving: Iterable[tuple[_facts.Facts, str]]) -> list[str]:
    """What speaks against the packages that these versions bring into a Python project and that no lockfile holds yet, and against what those bring in turn.

    Python's tools build a package without a wheel to learn what it needs, so its code runs before anybody can look at the lockfile. npm's kind writes it without that.
    """
    here = {row.name for row in (*bench.project.wanted, *bench.project.held) if row.ecosystem == "pypi"}
    found: dict[str, _verdicts.Verdict] = {}
    todo, lines, cut = [pair for pair in moving if pair[0].ecosystem == "pypi"], [], False
    while todo and not cut:
        asks = bench.library.client.each(lambda pair: demands(bench, *pair), todo)
        lines += [f"nobody says what {facts.name} {version} asks for, so what it brings in was not looked up" for (facts, version), wanted in zip(todo, asks, strict=True) if wanted is None]
        new = {name: ranges[-1] for wanted in asks for name, ranges in (wanted or {}).items() if name not in here and name not in found}
        cut = len(found) + len(new) > MOST
        verdicts = bench.answers([_rows.Question("pypi", name, wanted, "pypi", direct=False) for name, wanted in sorted(new.items())[:MOST - len(found)]])
        found |= {verdict.question.name: verdict for verdict in verdicts}
        todo = [(verdict.facts, verdict.version) for verdict in verdicts if verdict.facts and verdict.version]
    lines += [f"{f'{name} {verdict.version}'.rstrip()} would come along and stands in no lockfile yet, so look at it before the command runs: {'; '.join(reason.text for reason in verdict.reasons)}"
              for name, verdict in found.items() if verdict.reasons]
    return [*lines, *([f"more than {MOST} packages would come along that stand in no lockfile yet, and only so many were looked up"] if cut else [])]


def asked_of(bench: _verdicts.Judge, ecosystem: str, wanted: Demands | None, name: str) -> list[str]:
    """The ranges in which a package asks for another one, by the names that the project installs this one under."""
    return [text for called in bench.called(ecosystem, name) for text in (wanted or {}).get(called, ())]


def versions_beside(bench: _verdicts.Judge, ecosystem: str, name: str, other: str) -> list[str]:
    """The versions of a package that the project has where code gets the other one too, the newest first.

    npm's kind keeps the parts of a project apart, and in Python each lockfile and each list may be an environment of its own.
    """
    mine, theirs = (bench.asked.get((ecosystem, each), ()) for each in (name, other))
    if ecosystem == "npm":
        rows = [row for row in mine if any(bench.beside(row, called) for called in bench.called(ecosystem, other))]
    elif mine and theirs:
        seen = [each for row in theirs for each in bench.around(row, name)]
        rows = [row for row in mine if row in seen or bench.around(row, other)]
    else:
        return bench.has(ecosystem, name)  # Nobody says where one of them goes.
    return bench.versions(ecosystem, rows)


def settle(bench: _verdicts.Judge, facts: Mapping[Name, _facts.Facts], has: Mapping[Name, str], asks: Mapping[Name, Demands | None], near: Mapping[Name, str]) -> dict[Name, str]:
    """Those of the packages which are to move at once that must stay, because they would not fit the others or these them, with the reason. What did not fit before does not count.

    `has` holds the versions in use, `asks` what these ask of the others, `near` the versions to move to.
    """
    moving, stays = dict(near), {}
    new = dict(zip(near, bench.library.client.each(lambda name: demands(bench, facts[name], near[name]), near), strict=True))

    def fits(name: Name, ranges: Iterable[str], first: str) -> bool:
        return any(_ranges.suits(name[0], ranges, version) for version in (first, *bench.has(*name)[:-1]))

    def clash() -> tuple[Name, str] | None:
        for name in facts:
            for wanted, ranges in ((new if name in moving else asks).get(name) or {}).items():
                other, old = (name[0], bench.real(name[0], wanted)), (asks.get(name) or {}).get(wanted)
                if other not in facts or name not in moving and other not in moving or fits(other, ranges, moving.get(other, has[other])):
                    continue
                if old and not fits(other, old, has[other]) or not versions_beside(bench, *name, other[1]):
                    continue
                shown = " or ".join(_verdicts.shown_range(name[0], text) for text in ranges)
                if other in moving and (name not in moving or fits(other, ranges, has[other])):
                    return other, f"{name[1]} {moving.get(name, has[name])} asks for {shown}"
                return name, f"it asks for {wanted} {shown}, and this project has {moving.get(other, has[other])}"
        return None

    while found := clash():
        stays[found[0]] = found[1]
        del moving[found[0]]
    return stays


class Other(NamedTuple):
    """Another package that bears on a step: `range` is what stands between the two, `ready` the version of it to move to, and `when` that has to happen, or else why there is none.

    `about` names whom it concerns where that is another one that moves, and `blocks` says that no version of it lets the step happen as things are. `needed` is one
    that the step asks for; without it, the other one is it that asks.
    """

    name: str
    has: str
    range: str
    ready: str
    when: str
    about: str = ""
    blocks: bool = False
    needed: bool = False

    def shown(self, ecosystem: str, about: str) -> dict[str, Any]:
        """The row of a report, with `about` as the word for whom it concerns."""
        return {"package": f"{ecosystem}:{self.name}", "has": self.has or None, "range": self.range, "ready": self.ready or None, "when": self.when, **({about: self.about} if self.about else {})}


class Beside(NamedTuple):
    """What a step takes beside the package itself: who moves along to which version, what the step needs, and who holds it."""

    along: dict[str, str]
    needs: list[Other]
    holders: list[Other]
    barred: dict[str, str]  # Those that belong to the step and stay, because the version of them that belongs to it is malware.

    @property
    def added(self) -> dict[str, tuple[str, str]]:
        """The packages that a manifest has to ask for newly: the version, and the package beside which it stands."""
        return {row.name: (row.ready, row.about) for row in self.needs if row.ready and not row.has}

    @property
    def blocked(self) -> list[Other]:
        return [row for row in (*self.holders, *self.needs) if row.blocks]


class Neighbours:
    """What stands beside one package: `has` holds the version that the project has of each other one, if it can where ours is, `wants` what that version asks of the rest,
    `unasked` those of which nobody can say it."""

    def __init__(self, bench: _verdicts.Judge, ours: _facts.Facts, now: str) -> None:
        self.bench, self.now, self.ecosystem, self.name = bench, now, ours.ecosystem, ours.name
        ecosystem = self.ecosystem
        others = {row.name: row for row in bench.project.wanted if row.ecosystem == ecosystem and row.name != self.name and not row.local and row.kind not in _rows.PINS}
        self.has = {other: versions[-1] for other in sorted(others) if (versions := versions_beside(bench, ecosystem, other, self.name) or bench.has(ecosystem, other))}
        self.wants: dict[str, Demands] = {}
        unasked = set()
        public = [other for other in self.has if bench.sources.judge(ecosystem, other).word == "public"]
        for other in self.has.keys() - set(public):
            row = others[other]  # Its registry is not asked, but the copy on the disk names its peers.
            copy = _copies.of_npm(bench.project.root, row.file, row.alias or other) if ecosystem == "npm" else {}
            peers = copy.get("peerDependencies")
            if copy:
                self.wants[other] = {peer: [wanted] for peer, wanted in peers.items() if isinstance(wanted, str)} if isinstance(peers, dict) else {}
            else:
                unasked.add(other)
        client = bench.library.client
        self.facts = dict(zip(public, client.each(lambda other: bench.library.facts(ecosystem, other, self.has[other]), public), strict=True))
        for other, wanted in zip(public, client.each(lambda other: demands(bench, self.facts[other], self.has[other]), public), strict=True):
            if wanted is None:
                unasked.add(other)
            else:
                self.wants[other] = wanted
        self.facts[self.name] = ours
        self.unasked = sorted(unasked)
        self.flaws: dict[str, _flaws.Found] = {}  # Of those that a step may move.

    def gaps(self) -> list[str]:
        """What could not be told of the other packages."""
        gaps = [f"not known whether {_wording.plural(len(self.unasked), 'other package')} of this project would work with it: {_wording.some(self.unasked, 6)}"] if self.unasked else []
        return [*gaps, *(f"known vulnerabilities of {other}, which may have to move too, could not be asked for: {found.why}" for other, found in self.flaws.items() if found.why)]

    def _news(self, other: str, has: str = "") -> _flaws.Found:
        """The flaws of another package that the version in use does not have as well."""
        if other not in self.flaws:
            self.flaws[other] = _flaws.of(self.bench.library, self.ecosystem, other, now=True)
        return _flaws.news(self.flaws[other], self.ecosystem, has)

    def _takes(self, asked: Demands | None, name: str, version: str) -> bool:
        """Whether what a package asks for leaves room for this version of another one."""
        ranges = asked_of(self.bench, self.ecosystem, asked, name)
        return not ranges or _ranges.suits(self.ecosystem, ranges, version)

    def _fits(self, other: str, number: str, moving: Mapping[str, str]) -> bool:
        """Whether a version of another package and all that moves work with each other; one of which nobody can say it does not."""
        asked = demands(self.bench, self.facts[other], number)
        return asked is not None and all(self._takes(asked, name, version) and self._takes(demands(self.bench, self.facts[name], version), other, number)
                                         for name, version in moving.items())

    def _ready(self, other: str, moving: Mapping[str, str], start: str) -> tuple[str, str, bool]:
        """The newest version that fits what moves, of the first line above the one in use which has one, or else why there is none, and whether that is sure."""
        facts, line = self.facts.get(other), functools.partial(_ranges.line, self.ecosystem)
        if facts is None or other in self.unasked:
            return "", "its registry was not asked" if facts is None else "nobody says whether a newer version of it fits", False
        at, found = _ranges.parse(self.ecosystem, start), self._news(other, start)
        tries = [number for number in _ranges.newest_first(self.ecosystem, facts.releases) if at and (parsed := _ranges.parse(self.ecosystem, number)) and parsed > at
                 and not facts.early(number, start) and not facts.releases[number].yanked]
        good, sure = {number for number in tries if self.bench.good(facts, number, found, start)}, True
        if self.ecosystem == "pypi":  # Each version is a question of its own there, so only the newest of each line is asked about.
            tops = list({line(number): number for number in reversed(tries)}.values()) + list({line(number): number for number in reversed(tries) if number in good}.values())
            tries, sure = [number for number in tries if number in tops][-LINES:], len(set(tops)) <= LINES
        fitting = [number for number, fits in zip(tries, self.bench.library.client.each(lambda number: self._fits(other, number, moving), tries), strict=True) if fits]
        if better := [number for number in fitting if number in good]:
            return next(number for number in better if line(number) == line(better[-1])), "", False
        if fitting:
            return "", f"{fitting[0]} fits, but {self.bench.unfit(facts, fitting[0], found, start)}", True
        return "", NEVER if sure else "none of the versions of it that were asked about fits", sure

    def holders(self, version: str, before: str, along: Mapping[str, str]) -> list[Other]:
        """Who does not work with a version of our package or with what moves along, and which version of theirs does."""
        rows, moving, had = [], {self.name: version, **along}, {**self.has, self.name: self.now}
        for other, wanted in self.wants.items():
            refused = next((name for name, number in moving.items() if other not in moving and not self._takes(wanted, name, number)
                            and self.has[other] in versions_beside(self.bench, self.ecosystem, other, name)), None)
            if refused is None:
                continue
            ready, when, blocks = self._ready(other, moving, self.has[other]) if self._takes(wanted, refused, had[refused]) else ("", ALREADY, False)
            if ready:
                then = {self.name: before, **{name: self.has[name] for name in along}}
                when = BEFORE if refused == self.name and self._fits(other, ready, then) else TOGETHER
            rows.append(Other(other, self.has[other], _shown(self.ecosystem, asked_of(self.bench, self.ecosystem, wanted, refused)), ready, when, refused if refused != self.name else "", blocks))
        return rows

    def needs(self, version: str, before: str, along: Mapping[str, str]) -> list[Other]:
        """What our package and those that move with it ask of the others in their new versions, and what the project does not give them yet."""
        found: dict[str, Other] = {}
        moving = {self.name: version, **along}
        for about, number in moving.items():
            old = demands(self.bench, self.facts[about], before if about == self.name else self.has[about]) or {}
            new, release = demands(self.bench, self.facts[about], number) or {}, self.facts[about].releases.get(number)
            for called, text, has, _, tool in self.bench.unmet(self.ecosystem, about, new, release.soft if release else ()):
                other = self.bench.real(self.ecosystem, called)
                if other in moving or other in found:
                    continue
                if has and other in self.has:
                    ready, when, blocks = self._ready(other, moving, has) if self._takes(old, other, has) else ("", ALREADY, False)
                    if ready:
                        when = BEFORE if about == self.name and self._takes(old, other, ready) else TOGETHER
                elif not has and called not in old:
                    ready, when, blocks = *self._missing(called, new[called], tool), False
                else:
                    continue
                found[other] = Other(other, has, text if " or " in text else _verdicts.shown_range(self.ecosystem, text), ready, when, about if about != self.name else "", blocks, True)
        return list(found.values())

    def _missing(self, other: str, ranges: list[str], tool: str) -> tuple[str, str]:
        """What to do about a peer that no manifest of the project asks for: most of npm's kind add it by themselves, others leave that to the project."""
        if not tool:
            return "", "the package manager should add it by itself, and the check of the change says if it did not"
        if self.bench.sources.judge(self.ecosystem, other).word != "public":
            return "", f"{ADD}. Its registry was not asked which version fits"
        facts = self.bench.library.facts(self.ecosystem, other, "", ranges[-1])
        fitting = (number for number in _ranges.newest_first(self.ecosystem, facts.releases) if _ranges.suits(self.ecosystem, ranges, number) and not facts.early(number))
        ready = next((number for number in fitting if self.bench.good(facts, number, self._news(other))), "")
        return ready, ADD if ready else f"{ADD}. No version of it that fits is one to move to"

    def _family(self, version: str) -> dict[str, str]:
        """Those that belong to the same step: parts of the same project with the same version, and the types of all these."""
        ours, found = self.facts[self.name], {}
        for other, has in self.has.items():
            theirs = self.facts.get(other)
            if theirs and has == self.now and ours.repository and theirs.repository == ours.repository and version in theirs.releases:
                found[other] = version
        for name in [self.name, *found]:
            other = "@types/" + name.removeprefix("@").replace("/", "__")
            if other not in self.has or other in found or not (types := self.facts.get(other)):
                continue
            line, at = _ranges.line(self.ecosystem, version), _ranges.parse(self.ecosystem, self.has[other])
            if number := next((number for number in _ranges.newest_first(self.ecosystem, types.releases) if _ranges.line(self.ecosystem, number) == line and not types.early(number)
                               and at and (parsed := _ranges.parse(self.ecosystem, number)) and parsed > at and self.bench.good(types, number, _flaws.Found(), self.has[other])), ""):
                found[other] = number
        return found

    def beside(self, version: str, before: str) -> Beside:
        """All that a step from `before` to this version takes. What can only move together with it moves along, and what that holds or needs in turn; the rows that say why stay."""
        family = self._family(version)
        barred = {other: number for other, number in family.items() if any(flaw.malware for flaw in _flaws.in_version(self._news(other), self.ecosystem, number))}
        along, asks, refuses = {other: number for other, number in family.items() if other not in barred}, [], []
        while True:
            needs, holders = self.needs(version, before, along), self.holders(version, before, along)
            joins = {row.name: row.ready for row in (*needs, *holders) if row.ready and row.when == TOGETHER}
            if not joins:
                return Beside(along, [*asks, *needs], [*refuses, *holders], barred)
            asks += [row for row in needs if row.name in joins]
            refuses += [row for row in holders if row.name in joins]
            along |= joins


def _shown(ecosystem: str, ranges: Iterable[str]) -> str:
    return " or ".join(_verdicts.shown_range(ecosystem, text) for text in dict.fromkeys(ranges))
