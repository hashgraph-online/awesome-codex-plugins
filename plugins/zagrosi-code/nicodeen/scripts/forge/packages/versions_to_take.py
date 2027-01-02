"""Which versions of a package a project could move to: old enough, sound, for its Node or Python, and none that is worse than the one in use."""

from __future__ import annotations

import datetime
from collections import defaultdict
from collections.abc import Iterable

from . import package_facts as _facts
from . import package_flaws as _flaws
from . import package_projects as _projects
from . import package_rows as _rows
from . import package_sources as _sources
from . import supported_runtimes as _runtimes
from . import version_ranges as _ranges
from . import waiting_times as _waiting

FRESH = datetime.timedelta(days=1)  # Most malicious releases of good packages are found and taken away within a day.
NEEDS = "it needs"  # Another Node or Python than the project states, which only its people can raise.


class Choice:
    """The versions that one project could take, by what its files, its settings and the registries say."""

    def __init__(self, project: _projects.Project, sources: _sources.Sources, library: _facts.Library) -> None:
        self.project, self.sources, self.library = project, sources, library
        self.now = library.client.now
        self.runtimes = _runtimes.Runtimes(project)
        self.asked: dict[tuple[str, str], list[_rows.Wanted]] = defaultdict(list)  # By ecosystem and name, the rows that ask for it themselves.
        self.forced: dict[tuple[str, str], list[_rows.Wanted]] = defaultdict(list)  # The same for overrides and constraints.
        self.placed: dict[tuple[str, str], list[_rows.Wanted]] = defaultdict(list)  # Like `asked`, by the name that code finds a package under, which npm leaves to the project.
        for row in project.wanted:
            if row.kind not in _rows.NESTED:
                (self.forced if row.kind in _rows.PINS else self.asked)[row.ecosystem, row.name].append(row)
                if row.kind not in _rows.PINS:
                    self.placed[row.ecosystem, row.alias or row.name].append(row)

    def home(self, row: _rows.Wanted) -> str:
        """The lockfile that answers a request for a Python package, and so says in which environment it goes; nothing where no tool keeps one."""
        return lock.file if (lock := self.project.lock_of(row)) and lock.tool != "pip" else ""

    def called(self, ecosystem: str, name: str) -> set[str]:
        """The names under which the project installs a package: `typescript` for one that a manifest asks for as `"typescript": "npm:@acme/typescript@6"`."""
        return {row.alias or row.name for row in self.asked.get((ecosystem, name), ())} or {name}

    def real(self, ecosystem: str, called: str) -> str:
        """The package that lies where code looks for a name."""
        return next((row.name for row in self.placed.get((ecosystem, called), ())), called)

    def age(self, at: str) -> datetime.timedelta:
        return self.now - datetime.datetime.fromisoformat(at)

    def has(self, ecosystem: str, name: str) -> list[str]:
        """The versions of a package that the project's own files ask for, or else only force upon others, and that its lockfiles chose, the newest first."""
        return self.versions(ecosystem, self.asked.get((ecosystem, name)) or self.forced.get((ecosystem, name), ()))

    def versions(self, ecosystem: str, rows: Iterable[_rows.Wanted]) -> list[str]:
        """What the lockfiles chose for some requests, the newest first."""
        return _ranges.newest_first(ecosystem, {held.version for row in rows if (held := self.project.installed(row))})

    def refused(self, facts: _facts.Facts, number: str) -> str:
        """Why the project's own settings keep a version back, which came out a short while ago; nothing where they do not."""
        key, release = (facts.ecosystem, facts.name), facts.releases[number]
        return _waiting.refuses(self.project.waits, key, number, release.at, self.now, self.sources.installs(key)) if self.project.waits and release.at else ""  # Its first file is enough.

    def young(self, facts: _facts.Facts, number: str) -> str:
        """Why a version is too young to move to: most bad ones are found within a day, and the project may wait longer. Nothing where it is old enough."""
        release = facts.releases[number]
        if not release.at:
            return "the registry does not say when it came out"
        return "it came out less than a day ago" if self.age(release.last or release.at) < FRESH else self.refused(facts, number)

    def sound(self, facts: _facts.Facts, number: str, found: _flaws.Found, has: str = "") -> bool:
        """Whether nothing but its age can speak against a version: its publisher stands by it, it is for this project's Node or Python, and has no flaw that matters."""
        release = facts.releases[number]
        return (not release.deprecated and not release.yanked and self.runtimes.runs(facts, number, has)
                and not any(flaw.malware or flaw.weight != "low" for flaw in _flaws.in_version(found, facts.ecosystem, number)))

    def good(self, facts: _facts.Facts, number: str, found: _flaws.Found, has: str = "") -> bool:
        """Whether a version is one to move to, from `has`."""
        return not self.young(facts, number) and self.sound(facts, number, found, has)

    def _types(self, facts: _facts.Facts, number: str) -> str:
        """Why a version of npm's `@types/…` is none to move to by itself: its line is named after a newer one of the package that it describes than the project has.

        Who is on that line already still gets its patches. Some have numbers of their own.
        """
        name = facts.name.removeprefix("@types/")
        if facts.ecosystem != "npm" or name == facts.name:
            return ""
        about = f"@{name.replace('__', '/')}" if "__" in name else name
        along = {version for lock in self.project.locks if lock.ecosystem == "npm" for version in self.project.versions(lock, about)}  # Another package may have brought it in.
        has = next(iter(self.has("npm", about) or _ranges.newest_first("npm", along)), "")
        taken = {_ranges.line("npm", each) for each in (has, *self.has("npm", facts.name))}
        ahead = has and _ranges.line("npm", number) not in taken and _ranges.newest_first("npm", {has, number})[0] == number
        return f"it describes a newer {about} than {has}, which is in use, and moves along with that one" if ahead else ""

    def best(self, facts: _facts.Facts, numbers: Iterable[str], found: _flaws.Found, has: str) -> list[str]:
        """Those of the versions that are good to move to by themselves, or where none is, those that mend a flaw of the one in use and bring no other."""
        numbers = [number for number in numbers if not self._types(facts, number)]
        if good := [number for number in numbers if self.good(facts, number, found, has)]:
            return good
        return [number for number in numbers if not self.young(facts, number) and self.mends(facts, number, found, has)]

    def mends(self, facts: _facts.Facts, number: str, found: _flaws.Found, has: str) -> bool:
        """Whether a version mends a flaw of the one in use, and nothing but its age and what was so before can speak against it."""
        old = (flaw for flaw in _flaws.in_version(found, facts.ecosystem, has) if flaw.weight != "low")
        return any(not flaw.hits(facts.ecosystem, number) for flaw in old) and self.sound(facts, number, _flaws.news(found, facts.ecosystem, has), has)

    def unfit(self, facts: _facts.Facts, number: str, found: _flaws.Found, has: str = "") -> str:
        """Why a version is none to move to, from `has`."""
        release = facts.releases[number]
        if release.deprecated:
            return "its publisher advises against it"
        if flaws := [flaw for flaw in _flaws.in_version(found, facts.ecosystem, number) if flaw.malware or flaw.weight != "low"]:
            return "OSV lists it as malware" if any(flaw.malware for flaw in flaws) else "it has a known vulnerability"
        if not self.runtimes.runs(facts, number, has):
            return f"{NEEDS} {_runtimes.ENGINES[facts.ecosystem]} {release.engine}"
        return self._types(facts, number) or self.young(facts, number)
