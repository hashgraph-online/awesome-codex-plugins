"""One answer for each package: fine, look first, stop, or not checked, with the reasons.

A fact that nobody gave never counts as good news. Only what the registries record decides: dates, versions, names, scripts, build
records and OSV's list. What a publisher wrote is handed on as a quotation.
"""

from __future__ import annotations

import datetime
import posixpath
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import NamedTuple

from . import package_facts as _facts
from . import package_flaws as _flaws
from . import package_licences as _licences
from . import package_locks as _locks
from . import package_names as _names
from . import package_projects as _projects
from . import package_rows as _rows
from . import package_sources as _sources
from . import supported_runtimes as _runtimes
from . import version_ranges as _ranges
from . import versions_to_take as _choice

FINE, UNKNOWN, LOOK, STOP = "fine", "not checked", "look first", "stop"
ORDER = (FINE, UNKNOWN, LOOK, STOP)
NEW = datetime.timedelta(days=90)
MONTH = datetime.timedelta(days=30)
SETTLED, VERSIONS = datetime.timedelta(days=365), 10  # A history that nobody can make up afterwards.
STALE = datetime.timedelta(days=730)
RESOLVERS = {"uv", "poetry", "pdm"}  # They hold no version that a supported Python cannot run, or mark for which Python it is.
REGISTRIES = {"npm": "npm", "pypi": "PyPI"}
URGENT = {"malware", "vulnerable", "withdrawn", "gone", "missing", "absent", "deprecated", "status"}  # Reasons to leave a version that is in use.
# What speaks against a package, and not against what one version of it brings: where the project had such a version already, that is no news.
LASTING = {"licence", "peer", "engine", "repository", "new", "name", "stale"}
OF_THE_VERSION = {"absent", "withdrawn", "malware", "vulnerable", "fresh", "waiting", "new script", "unproven", "deprecated", "engine", "peer"}  # Another version could be free of these.


class Reason(NamedTuple):
    word: str  # The verdict that it stands for.
    kind: str
    text: str
    about: str = ""  # The other package that it is about, for a demand on one.
    same: str = ""  # What makes it the one that another version has too, where its words tell more.


@dataclass
class Verdict:
    """The answer about one question."""

    question: _rows.Question
    version: str = ""
    reasons: list[Reason] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    facts: _facts.Facts | None = None
    flaws: list[_flaws.Flaw] = field(default_factory=list)
    licence: str = ""
    also: str = ""  # Another index that may have what the public registry lacks.
    proven: str = ""  # The repository in the registry's build record.
    similar: str = ""
    instead: str = ""

    @property
    def word(self) -> str:
        return max((reason.word for reason in self.reasons), key=ORDER.index, default=FINE)

    def add(self, word: str, kind: str, text: str, about: str = "", same: str = "") -> None:
        self.reasons.append(Reason(word, kind, text, about, same))


class Unmet(NamedTuple):
    """A demand of one package on another that the project does not meet: `has` is what the code beside `file` gets, or nothing. `tool` leaves it to the project to add it."""

    name: str
    wanted: str
    has: str
    file: str
    tool: str = ""


def day(at: str) -> str:
    return at[:10]


def shown_range(ecosystem: str, text: str) -> str:
    """A range that a publisher wrote, bare where it is one, else in quotes."""
    return _facts.said(text, 80) if _ranges.readable(ecosystem, text) else _facts.quoted(text)


def _labelled(question: _rows.Question) -> bool:
    """Whether it is about a build such as `2.1.0+cu121`: no public registry takes one, so another index has to supply it."""
    return question.version != _ranges.public(question.version)


class Judge(_choice.Choice):
    """Weighs the packages of one project."""

    def __init__(self, project: _projects.Project, sources: _sources.Sources, library: _facts.Library) -> None:
        super().__init__(project, sources, library)
        self.moved: set[str] = set()  # The names in the questions of the moment.
        self.dropped: set[str] = set()  # The names that nothing in the project asks for any longer.
        self.resolved = {lock.file for lock in (*project.locks, *project.unused) if lock.tool in RESOLVERS}
        # The names that a package manager took from some registry without writing down which one, with the lockfile that has them.
        self.unsaid = {(row.ecosystem, row.name): row.file for lock in (*project.locks, *project.unused) for row in lock.held if not row.origin and not row.local and (lock.tool != "pip" or row.sums)}

    def settled(self, facts: _facts.Facts) -> bool:
        """Whether a package is well known or has a history that took years to make."""
        if _names.known(facts.ecosystem, facts.name):
            return True
        dates = [release.at for release in facts.releases.values() if release.at]
        return len(dates) >= VERSIONS and self.age(min(dates)) >= SETTLED

    def version(self, question: _rows.Question, facts: _facts.Facts) -> str:
        """The version that the lockfile chose, as the registry spells it, or that an install would take now; one that is named but gone is still the one in question."""
        if question.version:
            return _ranges.spelled(question.ecosystem, _ranges.public(question.version), facts.releases)
        wanted = facts.tags.get(question.range) or question.range
        avoid = [number for number, release in facts.releases.items() if release.deprecated or release.yanked]
        # Python's tools pass over versions that need another Python; npm and its kin take the newest and at most warn.
        unfit = [number for number in facts.releases if facts.ecosystem == "pypi" and not self.runtimes.runs(facts, number)]
        young = [number for number in facts.releases if self.refused(facts, number)]
        picked = (_ranges.pick(question.grammar or facts.ecosystem, wanted, facts.releases, latest=facts.latest, avoid=avoid, unfit=others) for others in ([*unfit, *young], unfit))
        return next(filter(None, picked), None) or _projects.pinned(question)

    def answers(self, questions: Iterable[_rows.Question]) -> list[Verdict]:
        """A verdict for every question. What several need is asked for once, and many names at a time."""
        found = [Verdict(self._exact(question)) for question in questions]
        self.moved, asking = {verdict.question.name for verdict in found}, []
        for verdict in found:
            question = verdict.question
            if question.note:
                verdict.add(LOOK, "supplier", question.note)
            if question.local:
                self._elsewhere(verdict, question)
                continue
            source = self.sources.judge(question.ecosystem, question.name)
            if source.word == "public":
                verdict.also = source.also
                asking.append(verdict)
            else:
                files = f"its lockfile lists files of {question.version} that it did not list before, and " * question.again
                verdict.add(UNKNOWN, "private", f"{files}it was not looked up, because {source.reason}")
        client = self.library.client
        known = client.each(lambda verdict: self.library.facts(*verdict.question[:2], verdict.question.version, verdict.question.range, verdict.question.grammar), asking)
        for verdict, facts in zip(asking, known, strict=True):
            verdict.facts = facts
            verdict.version = self.version(verdict.question, facts) if facts.releases and not facts.gone else _ranges.public(verdict.question.version)
        versions = _flaws.within(self.library, ((*verdict.question[:2], verdict.version) for verdict, facts in zip(asking, known, strict=True) if verdict.version and not facts.missing))
        client.each(lambda pair: self._weigh(*pair, versions.get((*pair[0].question[:2], pair[0].version))), zip(asking, known, strict=True))
        return found

    @staticmethod
    def _exact(question: _rows.Question) -> _rows.Question:
        """`torch==2.1.0+cu121` as a question about that build, which no public registry has, and not about a version that is missing there."""
        pinned = question._replace(version=question.version or question.local or _projects.pinned(question))
        return pinned if not question.local and _labelled(pinned) else question

    @staticmethod
    def _elsewhere(verdict: Verdict, question: _rows.Question) -> None:
        """A package that no registry supplies."""
        if question.local == _locks.FOREIGN:
            verdict.add(STOP, "supplier", f"its entry in {question.file} leads to the archive of another package or version")
            return
        where = {"git": "a Git repository", "url": "a plain address", "archive": "an archive that lies in the project or beside it", "another registry": "a registry that its entry names",
                 "catalog": "a catalog that has no such entry"}
        verdict.add(LOOK if question.local in ("git", "url", "archive") else UNKNOWN, "elsewhere",
                    f"it comes from {where.get(question.local, 'a place that cannot be read')} ({question.file}), so no registry can say anything about it")

    def _weigh(self, verdict: Verdict, facts: _facts.Facts, flaws: _flaws.Found | None) -> None:
        question, registry = verdict.question, REGISTRIES[verdict.question.ecosystem]
        if facts.why:
            verdict.add(UNKNOWN, "network", f"{registry} gave no answer: {facts.why}")
        elif facts.missing or facts.gone or not verdict.version:
            self._absent(verdict, facts, registry)
        else:
            self._release(verdict, facts, facts.releases.get(verdict.version), registry)
        if _labelled(question):
            judged = f"so only its {verdict.version} was judged" if verdict.version in facts.releases else "nor any other of that version"
            verdict.add(UNKNOWN, "build", f"{question.version} is a build that {registry} does not have, {judged}")
        if flaws is None and (facts.missing or facts.gone) and not self.library.shut(question.ecosystem, question.name):  # OSV keeps the records of malware that the registries took away.
            found = _flaws.of(self.library, question.ecosystem, question.name, now=True)
            flaws = _flaws.Found(tuple(flaw for flaw in found.flaws if flaw.malware), found.why)
        self._flawed(verdict, flaws)
        if question.again:  # All but its files is as it was before.
            verdict.reasons = [reason for reason in verdict.reasons if reason.kind in ("fresh", "network")]
        if any(reason.kind in OF_THE_VERSION for reason in verdict.reasons) and not facts.gone and not verdict.similar:  # Of a name in doubt no other version is better.
            verdict.instead = self.instead(verdict, facts)

    def _absent(self, verdict: Verdict, facts: _facts.Facts, registry: str) -> None:
        """A package or version that an install would not get."""
        question = verdict.question
        if facts.gone:
            verdict.add(STOP, "gone", facts.gone)
        elif verdict.also:
            verdict.add(UNKNOWN, "elsewhere", f"{registry} has {'no package of this name' if facts.missing else 'no such version'}, and {verdict.also}, which may have it, was not asked")
        elif facts.missing:
            held = self.unsaid.get(question[:2], "")
            perhaps = ", or only members of its scope can see it" if question.name.startswith("@") else (
                f", and {held}, which holds it, does not say which registry had it: a private one may supply it" if held else "")
            kept = question.version and perhaps or _labelled(question)  # What somebody wrote by hand proves no other registry.
            verdict.add(*((UNKNOWN, "elsewhere") if kept else (STOP, "missing")), f"{registry} has no package of this name{perhaps}")
        else:
            newest = f"; the newest version is {facts.latest}" if facts.latest else ""
            oldest = self.runtimes.oldest["pypi"]
            needs = f" that runs on Python {oldest[0]}" if question.ecosystem == "pypi" and oldest else ""
            verdict.add(STOP, "absent", f"{registry} has no version for {question.range or 'any range'}{needs}{newest}")
        if close := _names.lookalike(question.ecosystem, question.name):
            verdict.similar = close[0]
            verdict.add(LOOK, "name", f"perhaps {close[0]} was meant: the names differ by {close[1]}")

    def _release(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release | None, registry: str) -> None:
        question, version = verdict.question, verdict.version
        if release is None and verdict.also:
            verdict.add(UNKNOWN, "elsewhere", f"{registry} does not have version {version}, and {verdict.also}, which may have it, was not asked")
            return
        if release is None and _labelled(question):  # Its own index has it, and nobody asked that one.
            return
        if release is None:
            verdict.add(STOP, "absent", f"{registry} no longer has {version}: it was taken away" if version in facts.removed else f"{registry} does not have version {version}")
            return
        famous, settled = _names.known(question.ecosystem, question.name), self.settled(facts)
        for gap in facts.unknown:
            verdict.add(UNKNOWN, "network", f"not known: {gap}")
        self._dates(verdict, facts, release, registry, settled)
        self._scripts(verdict, facts, release, famous, settled)
        self._unproven(verdict, facts, release)
        if release.yanked:
            verdict.add(STOP, "withdrawn", f"its publisher withdrew {version}")
        if not settled and (close := _names.lookalike(question.ecosystem, question.name)):
            verdict.similar = close[0]
            verdict.add(LOOK, "name", f"its name differs from the well-known {close[0]} only by {close[1]}")
        if question.direct:
            self._kept_up(verdict, facts, release, famous)
            self._origin(verdict, facts, famous, settled)
            self._licence(verdict, facts, release)
            self._fits(verdict, facts, release)
        if question.before and any(reason.kind in LASTING for reason in verdict.reasons):
            self._had_before(verdict, facts, registry)

    def _had_before(self, verdict: Verdict, facts: _facts.Facts, registry: str) -> None:
        """Make notes of the lasting reasons that the version until now had too. Another package that moved or left as well may only now break a demand on it."""
        def sign(reason: Reason, number: str) -> tuple[str, str]:
            return reason.kind, reason.same or reason.text.removeprefix(f"{number} ")

        ecosystem, last = facts.ecosystem, verdict.question.before[-1]
        number = _ranges.spelled(ecosystem, _ranges.public(last), facts.releases)
        old = Verdict(verdict.question._replace(version=number, before=()), number, facts=facts)
        if release := facts.releases.get(number):
            self._release(old, facts, release, registry)
        had = {sign(reason, number) for reason in old.reasons if reason.about not in self.moved | self.dropped}
        known = [reason for reason in verdict.reasons if reason.kind in LASTING and sign(reason, verdict.version) in had]
        verdict.reasons = [reason for reason in verdict.reasons if reason not in known]
        verdict.notes += [f"{last} had this too: {reason.text}" for reason in known]

    def _dates(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release, registry: str, settled: bool) -> None:
        dates = [row.at for row in facts.releases.values() if row.at]
        if not release.at:
            verdict.add(UNKNOWN, "date", f"{registry} does not say when {verdict.version} came out")
            return
        newest = release.last or release.at
        if self.age(newest) < _choice.FRESH:
            what = f"{verdict.version} came out" if self.age(release.at) < _choice.FRESH else f"a file was added to {verdict.version}, which is from {day(release.at)},"
            verdict.add(LOOK, "fresh", f"{what} less than a day ago ({newest[:16].replace('T', ' ')} UTC), and bad releases of good packages are mostly found within a day")
        if why := self.refused(facts, verdict.version):
            verdict.add(LOOK, "waiting", f"an install here passes over {verdict.version}, unless the user makes it an exception: {why}")
        if not settled and self.age(min(dates)) < NEW:
            verdict.add(LOOK, "new", f"it is new: its first version is from {day(min(dates))}")

    def _scripts(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release, famous: bool, settled: bool) -> None:
        """Code that runs on installing, before anybody has looked at it."""
        if not release.scripts:
            if not release.built and not settled:
                verdict.add(LOOK, "script", "it exists as source only, so its own setup code runs when it is installed")
            elif not release.built:
                verdict.notes.append("exists as source only, so its own setup code runs when it is installed")
            return
        before = [number for number in verdict.question.before if number in facts.releases] or self._older(facts, verdict.version, release)
        added = [script for script in release.scripts if before and not any(script in facts.releases[number].scripts for number in before)]
        names = " and ".join(added or release.scripts)
        if added:
            verdict.add(LOOK, "new script", f"{verdict.version} runs a script when it is installed ({names}), which {before[-1]} did not")
        elif not famous and verdict.question.direct or not settled:
            verdict.add(LOOK, "script", f"it runs a script when it is installed ({names})")
        else:
            verdict.notes.append(f"runs {names} when it is installed")

    def _unproven(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release) -> None:
        """Whether a young version came without the build record that those before it had: a thief with a stolen token cannot get one."""
        before = self._older(facts, verdict.version, release)
        if not release.proof and before and facts.releases[before[0]].proof and self.age(release.at) < NEW:
            verdict.add(LOOK, "unproven", f"{verdict.version} was published without a build record, which {before[0]} had: see whether its repository has that release")

    def _older(self, facts: _facts.Facts, version: str, release: _facts.Release) -> list[str]:
        """The version below this one that had stood for a month when it came out: a thief may publish several within an hour."""
        at, since = _ranges.parse(facts.ecosystem, version), self.age(release.at) + MONTH if release.at else None
        below = (number for number in _ranges.newest_first(facts.ecosystem, facts.releases) if at and since and (row := facts.releases[number]).at and self.age(row.at) >= since
                 and not facts.early(number, version) and (other := _ranges.parse(facts.ecosystem, number)) and other < at)
        return [number for number in [next(below, "")] if number]

    @staticmethod
    def given_up(verdict: Verdict, facts: _facts.Facts, release: _facts.Release) -> None:
        """What its publisher or the registry says against using it any longer."""
        if release.deprecated:
            newer = facts.releases.get(facts.latest)
            whole = newer is None or bool(newer.deprecated)
            verdict.add(LOOK, "deprecated", "its publisher gave it up (deprecated)" if whole else f"its publisher advises against {verdict.version} (deprecated)")
        if facts.status:
            verdict.add(LOOK, "status", f"{REGISTRIES[facts.ecosystem]} marks it as {facts.status.partition(':')[0]}")
        elif not release.deprecated and _facts.GIVEN_UP.match(facts.summary):
            verdict.add(LOOK, "status", f"its publisher gives it up in its own summary: {_facts.quoted(facts.summary)}")

    def _kept_up(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release, famous: bool) -> None:
        self.given_up(verdict, facts, release)
        dates = [row.at for row in facts.releases.values()]
        if not famous and all(dates) and self.age(max(dates)) > STALE:
            verdict.add(LOOK, "stale", f"its last release is from {day(max(dates))}")

    def _origin(self, verdict: Verdict, facts: _facts.Facts, famous: bool, settled: bool) -> None:
        """Whether the repository that it links is its own."""
        proven, linked = self.library.built_in(facts, verdict.version), facts.repository
        verdict.proven = proven
        if proven and linked and proven.lower() != linked.lower() and not famous:
            verdict.add(LOOK, "repository", f"it was built from {proven}, and its page links {linked}: see whether one has become the other")
        if proven or settled:
            return
        if not facts.repository:
            verdict.add(LOOK, "repository", "it links no repository where its code could be read")
            return
        if verdict.similar and self.sources.judge(facts.ecosystem, verdict.similar).word == "public":
            other = self.library.facts(facts.ecosystem, verdict.similar)
            if other.repository.lower() == facts.repository.lower():
                verdict.add(LOOK, "repository", f"the repository that it links, {facts.repository}, is that of {verdict.similar}")
                return
        verdict.add(LOOK, "repository", f"only its publisher says that it comes from {facts.repository}: see whether the project there names it")

    def _licence(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release) -> None:
        text, why = release.licence, ""
        if facts.ecosystem == "pypi" and verdict.version != facts.latest:
            text, _, why = self.library.page(facts.name, verdict.version)
        verdict.licence = text
        if why:
            verdict.add(UNKNOWN, "network", f"not known: its licence ({why})")
        elif reason := _licences.against(text, self.project.licences):
            verdict.add(LOOK, "licence", reason)

    def _fits(self, verdict: Verdict, facts: _facts.Facts, release: _facts.Release) -> None:
        ecosystem, name = verdict.question[:2]
        if not self.runtimes.runs(facts, verdict.version) and verdict.question.file not in self.resolved:
            supports = f"{_runtimes.ENGINES[ecosystem]} {release.engine}, and this project supports {self.runtimes.said[ecosystem]}"
            if name == _facts.NODE_TYPES:  # Many a project takes newer ones on purpose.
                verdict.notes.append(f"describes the functions of {supports}")
            else:
                verdict.add(LOOK, "engine", f"{verdict.version} needs {supports}")
        for peer, wanted, has, file, tool in self.unmet(ecosystem, name, {peer: [wanted] for peer, wanted in release.peers}, release.soft):
            asks = f"needs {peer} {shown_range(ecosystem, wanted)}"
            if has:
                verdict.add(LOOK, "peer", f"it {asks}, and this project has {has} ({file})", peer)
            elif tool:
                verdict.add(LOOK, "peer", f"it {asks} beside it, which this project does not have, and {tool} leaves it to you to add it", peer, f"no {peer}")
            else:
                verdict.notes.append(f"{asks} beside it, which this project does not have")

    def beside(self, asking: _rows.Wanted, name: str) -> str:
        """The version of the package that a manifest, or else one above it, gets under a name by asking for it; nothing where none does."""
        found = (self.project.installed(row) for row in self.around(asking, name))
        return next((held.version for held in found if held), "")

    def around(self, asking: _rows.Wanted, name: str) -> list[_rows.Wanted]:
        """The requests for a package, by the name that code finds it under, that go where this one goes: those of its own manifest and of the ones above it, the nearest first.

        In Python, all that one lockfile answers for goes together. A project with a lockfile or a compiled list of its own takes nothing from what stands
        above that, and a list by hand nothing from a lockfile above it.
        """
        here, home, python = posixpath.dirname(asking.file), "", asking.ecosystem == "pypi"
        places, taken, found = _projects.above(here), self.project.with_taken(asking.file), []
        if python and (lock := self.project.lock_of(asking)) and lock.whole:
            top, home = posixpath.dirname(lock.file), self.home(asking)
            places = places[:places.index(top) + 1 if top in places else 1]  # A lockfile elsewhere answers for a package that its project takes from here.
        for row in self.placed.get((asking.ecosystem, name), ()):
            folder, locked = posixpath.dirname(row.file), self.home(row) if python else ""
            if row.file in taken or home and locked == home or folder in places and (not locked or not home and folder == here):
                found.append((-1 if row.file in taken else places.index(folder) if folder in places else len(places), row))
        return [row for _, row in sorted(found, key=lambda pair: pair[0])]

    def unmet(self, ecosystem: str, name: str, demands: Mapping[str, Iterable[str]], soft: Collection[str] = ()) -> list[Unmet]:
        """Those of a package's demands on others that one of the manifests which ask for it breaks; for a package that none asks for yet, those that every manifest breaks.

        One that nobody supplies is named as well, unless it is in `soft`: some of npm's kin leave it to the project to add it.
        """
        def of(rows: Iterable[_rows.Wanted]) -> list[_rows.Wanted]:
            return [row for row in rows if row.kind != "peerDependencies" and not row.local]

        mine, found = of(self.asked.get((ecosystem, name), ())), []
        locks = [lock for row in mine if (lock := self.project.lock_of(row))] or [lock for lock in self.project.locks if lock.ecosystem == "npm"]
        locks.sort(key=lambda lock: lock.peers)  # Those come first whose tool adds no peer by itself.
        for other, ranges in demands.items():
            wanted = " or ".join(dict.fromkeys(ranges))
            here = [(self.beside(row, other), row.file) for row in mine or of(self.placed.get((ecosystem, other), ()))]
            wrong = [(version, file) for version, file in here if version and not _ranges.suits(ecosystem, ranges, version)]
            if wrong and other != name and (mine or len(wrong) == len(here)):
                found.append(Unmet(other, wanted, *wrong[0]))
            elif ecosystem == "npm" and other not in soft and (ecosystem, other) not in self.placed and (lock := next((lock for lock in locks if not self._supplied(lock, name, other, ranges)), None)):
                found.append(Unmet(other, wanted, "", "", "" if lock.peers else lock.tool))
        return found

    def _supplied(self, lock: _rows.Lock, name: str, other: str, ranges: Iterable[str]) -> bool:
        """Whether a lockfile holds a peer that suits a package, though no manifest asks for it, and will go on to: not where that package itself is all that brought it in so far."""
        askers = {ask.by for ask in lock.asks if ask.name == other and not ask.beside}
        held = [row for row in lock.held if row.name == other and not row.bundled]
        return askers != {name} and any(row.local or _ranges.suits("npm", ranges, row.version) for row in held)

    def _flawed(self, verdict: Verdict, found: _flaws.Found | None) -> None:
        if found is None:
            return
        if found.why:
            verdict.add(UNKNOWN, "network", f"known vulnerabilities could not be asked for: {found.why}")
            return
        verdict.flaws = list(found.flaws)
        ecosystem = verdict.question.ecosystem
        if any(flaw.malware for flaw in found.flaws):
            verdict.add(STOP, "malware", f"OSV lists it as malware ({next(flaw.id for flaw in found.flaws if flaw.malware)})")
            return
        # What the version before had too is no news, and stops nothing. In what came along with another package, low ones alone are not worth a word.
        old = [flaw for flaw in found.flaws if any(flaw.hits(ecosystem, number) for number in verdict.question.before)]
        before = f", which {verdict.question.before[-1]} did not have" if verdict.question.before else ""
        for rows, has, new in (([flaw for flaw in found.flaws if flaw not in old], "has", before), (old, "still has", "")):
            if not rows or not verdict.question.direct and all(flaw.weight == "low" for flaw in rows):
                continue
            worst, ends = rows[0].weight or "of unstated weight", [flaw.mended(ecosystem, verdict.version) for flaw in rows]
            mended = f"mended in {next(iter(_ranges.newest_first(ecosystem, ends)), ends[0])}" if all(ends) else "not all of them are mended yet" if any(ends) else "which nothing mends yet"
            count = f"{len(rows)} known vulnerabilities, the worst {worst}" if len(rows) > 1 else f"a known vulnerability, {worst}"
            verdict.add(STOP if worst in ("critical", "high") and rows is not old else LOOK, "vulnerable", f"{verdict.version} {has} {count} ({rows[0].id}){new}, {mended}")

    def instead(self, verdict: Verdict, facts: _facts.Facts) -> str:
        """Another version without this one's faults: the newest that the range allows, else the newest of the same line, else that of the next line up.

        An older line is one to go back to only for malware, or where somebody chooses the version now: a typed name, or what a change moved itself.
        """
        ecosystem, question = facts.ecosystem, verdict.question
        found = _flaws.of(self.library, ecosystem, question.name, now=True)
        kinds = {reason.kind for reason in verdict.reasons}
        quiet, proven = "new script" in kinds, "unproven" in kinds
        latest, has = _ranges.parse(ecosystem, facts.latest), _ranges.parse(ecosystem, verdict.version)
        top = latest if latest and not (has and has > latest) else None  # What stands above the version that its publisher calls the newest is not for everybody.
        others = [number for number in _ranges.newest_first(ecosystem, facts.releases) if number != verdict.version and not facts.early(number, verdict.version)
                  and not (top and (other := _ranges.parse(ecosystem, number)) and other > top)
                  and not (quiet and facts.releases[number].scripts or proven and not facts.releases[number].proof)]
        ordered = self.best(facts, others, found, verdict.version)
        inside = [number for number in ordered if _ranges.allows(question.grammar or ecosystem, question.range, number)] if question.range and question.range not in facts.tags else []
        at = _ranges.parse(ecosystem, verdict.version) if verdict.version else None
        above = [number for number in ordered if at and (other := _ranges.parse(ecosystem, number)) and other > at]
        near = [[number for number in above if _ranges.line(ecosystem, number) == _ranges.line(ecosystem, version)] for version in (verdict.version, *above[-1:])]
        chosen = question.direct and (not question.version or bool(question.before)) or "malware" in kinds
        below = ordered if chosen else [number for number in ordered if _ranges.line(ecosystem, number) == _ranges.line(ecosystem, verdict.version)]
        return next((numbers[0] for numbers in (inside, *near, below) if numbers), "") if not found.why else ""
