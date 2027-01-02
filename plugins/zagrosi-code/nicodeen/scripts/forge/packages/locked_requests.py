"""Whether a lockfile answers what the manifests ask for, and its exports follow it, as far as the files themselves prove it.

Only the package manager knows for certain. So a step is held up by a request of its own that the lockfile plainly does not answer. What
did not fit before the step either, or what the tool may have left out on purpose, is named and holds nothing up.
"""

from __future__ import annotations

import posixpath
from collections import defaultdict

from ..core import wording as _wording
from . import one_project as _one
from . import package_rows as _rows
from . import version_ranges as _ranges

FOLLOWS, DIFFERS, LACKS = "follows", "differs", "lacks"  # LACKS: it holds nothing of that name, which can be right too.
UNSAFE = {"pip", "setuptools", "distribute"}  # What pip-compile leaves out of its list, unless somebody tells it otherwise.
Sign = tuple[str, ...]


class Answers:
    """What the lockfiles of one project say to each of its requests."""

    def __init__(self, project: _one.Project) -> None:
        self.project = project
        self.forced: dict[tuple[str, str], list[_rows.Wanted]] = defaultdict(list)  # By lockfile and name, the overrides that decide about it.
        for row in project.wanted:
            if row.kind in _rows.REPLACING and (lock := project.lock_of(row)):
                self.forced[lock.file, row.alias or row.name].append(row)

    def of(self, row: _rows.Wanted) -> str:
        """What the lockfile says to a row that no address answers: FOLLOWS, DIFFERS or LACKS."""
        lock = self.project.lock_of(row)
        if lock is None:
            return LACKS
        return self._of_override(row, lock) if row.kind in _rows.PINS else self._of_request(row, lock)

    def _of_override(self, row: _rows.Wanted, lock: _rows.Lock) -> str:
        """An override or a constraint brings nothing in by itself: the lockfile follows it where it holds nothing that it speaks of, or one version that fits.

        Others may lie beside that one, since an override for a single package or for another system can have a different answer.
        """
        mine = [version for version in self.project.versions(lock, row.alias or row.name) if not row.only or _ranges.allows(row.grammar, row.only, version) is not False]
        if row.alias or row.local:  # Something else takes the place of all of them.
            return FOLLOWS if not mine or row.alias and self.project.versions(lock, row.name) else DIFFERS
        return FOLLOWS if not mine or any(_ranges.allows(row.grammar, row.range, version) is not False for version in mine) else DIFFERS

    def _of_request(self, row: _rows.Wanted, lock: _rows.Lock) -> str:
        forced, held = self.forced.get((lock.file, row.alias or row.name), []), self.project.installed(row)
        if held and _ranges.allows(row.grammar, row.range, held.version) is not False:
            # yarn looks for the very text of a range, and asks the registry again for one that it does not find.
            known = lock.tool != "yarn" or forced or row.kind == "peerDependencies" or _one.entry(row) in lock.picks
            return FOLLOWS if known else DIFFERS
        if forced and all(self._of_override(other, lock) == FOLLOWS for other in forced) and any(
                other.local or self.project.versions(lock, other.name) for other in forced):
            return FOLLOWS
        return DIFFERS if self.project.versions(lock, row.name) else LACKS

    def unanswered(self) -> dict[Sign, tuple[str, bool]]:
        """The requests that a lockfile does not answer: what it holds instead, and whether its tool would never leave it so."""
        found: dict[Sign, tuple[str, bool]] = {}
        for row in self.project.wanted:
            lock = self.project.lock_of(row)
            if lock is None or not lock.whole or row.local or row.kind in {"peerDependencies", "constraints", *_rows.NESTED} or not self.project.needed(row):
                continue
            answer = self.of(row)
            if answer == FOLLOWS:
                continue
            held, forces = self.project.installed(row), row.kind in _rows.REPLACING
            versions = [held.version] if held else _ranges.newest_first(row.ecosystem, self.project.versions(lock, row.alias or row.name))
            fits = held and row.kind not in _rows.PINS and _ranges.allows(row.grammar, row.range, held.version) is not False
            wants = f"{row.file} {'puts' if forces else 'asks for'} {row.name}{' ' * bool(row.range)}{row.range}"
            wants += (f" in the place of {row.alias}" if row.alias else " in the place of every other version") if forces else ""
            # Written for one system, or without the lists that nobody named, a lockfile rightly lacks the rest.
            left_out = lock.tool in ("pdm", "pip") and row.kind not in ("dependencies", "requirements") or lock.tool == "pip" and row.name in UNSAFE
            found[row.file, row.kind, row.alias or row.name, row.range, row.spec, row.marker, row.only] = (
                f"{wants}, and {lock.file} {'has no entry for that range' if fits else 'holds ' + (' and '.join(versions) or 'none')}",
                not (row.marker or row.optional and answer == LACKS or left_out))
        return found

    def held_back(self, before: _one.Project) -> list[str]:
        """The requests that somebody changed since, and that an override answers with the version that they no longer take."""
        old, found = {(row.file, row.kind, row.alias or row.name, row.range) for row in before.wanted}, []
        for row in self.project.wanted:
            lock, name = self.project.lock_of(row), row.alias or row.name
            forced = self.forced.get((lock.file, name), []) if lock else []
            held = self.project.installed(row) if forced and row.kind not in _rows.PINS and (row.file, row.kind, name, row.range) not in old else None
            if lock and held and _ranges.allows(row.grammar, row.range, held.version) is False:
                found.append(f"{row.file} asks for {name} {row.range} now, but {forced[0].kind} in {forced[0].file} still decide, so {lock.file} holds {held.version}")
        return found


def disagreeing(project: _one.Project, before: _one.Project | None) -> tuple[list[str], list[str]]:
    """What a step from `before` asks for and its lockfile plainly does not hold, and in whole sentences what else does not fit."""
    answers = Answers(project)
    now, was = answers.unanswered(), Answers(before).unanswered() if before else {}
    new, old = ([row for sign, row in now.items() if (sign in was) == known] for known in (False, True))
    named = [f"{text}. That can be right: only the tool that wrote {text.rpartition(', and ')[2].split()[0]} can tell" for text, certain in new if not certain]
    if stuck := [text for text, certain in old if certain]:
        more = f", and {len(stuck) - 1} more request{'s' * (len(stuck) > 2)} like it" if len(stuck) > 1 else ""
        named.append(f"{stuck[0]}{more}. That was so before this step, which says nothing about it")
    return [*(text for text, certain in new if certain), *(answers.held_back(before) if before else [])], named


def exports(project: _one.Project, before: _one.Project) -> list[str]:
    """The requirements files that held the same versions as a lockfile before and no longer do, such as an export for a Dockerfile that nobody wrote again."""
    found, was = [], {lock.file: lock for lock in before.locks}
    pairs = [(lock, other) for lock in project.locks if lock.tool == "pip" for other in project.locks if other.tool != "pip" and other.ecosystem == "pypi"
             and posixpath.dirname(other.file) in _one.above(posixpath.dirname(lock.file)) and {lock.file, other.file} <= was.keys()]
    for lock, other in pairs:
        both = {name: before.versions(was[lock.file], name).keys() & there.keys() for name in sorted({held.name for held in was[lock.file].held})
                if (there := before.versions(was[other.file], name))}
        apart = [f"{name} {' and '.join(here)} instead of {' and '.join(there)}" for name in both
                 if (here := project.versions(lock, name)) and (there := project.versions(other, name)) and not here.keys() & there.keys()]
        if apart and all(both.values()):  # One that went its own way before has nothing to follow.
            found.append(f"{lock.file} held the same versions as {other.file} before and no longer does ({_wording.some(apart, 3)}). If it is written from there, write it again")
    return found
