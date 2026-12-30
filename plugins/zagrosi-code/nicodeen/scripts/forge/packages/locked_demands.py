"""What the packages of a lockfile ask of each other, as far as it keeps the ranges: who holds an old copy, and whom a change leaves with a peer that does not fit."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Iterator

from ..core import wording as _wording
from . import package_projects as _projects
from . import package_rows as _rows
from . import package_verdicts as _verdicts
from . import version_ranges as _ranges


def holding(project: _projects.Project, name: str, has: str, better: Collection[str]) -> tuple[list[_rows.Asked], bool]:
    """Who asks for a package of npm's with a range that takes the version in use and none of the better ones, and whether nobody lets that copy move."""
    asks = {(ask.by, ask.version, ask.range): ask for lock in project.locks if has in project.versions(lock, name) for ask in lock.asks
            if ask.name == name and _ranges.allows("npm", ask.range, has) is not False}
    refusing = [ask for _, ask in sorted(asks.items()) if all(_ranges.allows("npm", ask.range, version) is False for version in better)]
    return refusing, bool(refusing) and len(refusing) == len(asks)


def _lying(project: _projects.Project, lock: _rows.Lock) -> Callable[[str], list[tuple[str, str]]]:
    """For a name that packages of npm's ask for, what a lockfile holds there: a manifest may put another package under it, as `"typescript": "npm:@acme/typescript@6"` does."""
    placed = defaultdict(set)
    for row in project.wanted:
        if row.ecosystem == "npm" and row.kind != "peerDependencies" and row.kind not in _rows.PINS and project.lock_of(row) is lock:
            placed[row.alias or row.name].add(row.name)
    return lambda name: [(real, version) for real in sorted(placed.get(name, {name})) for version in project.versions(lock, real)]


def _met(ask: _rows.Asked, held: list[tuple[str, str]]) -> bool:
    """Whether some version in the lockfile suits whoever asks; also where it holds none at all, or the range cannot be read."""
    return not held or any(_ranges.suits("npm", [ask.range], version) for _, version in held)


def broken(now: _projects.Project, before: _projects.Project) -> Iterator[tuple[_rows.Lock, _rows.Asked, list[tuple[str, str]]]]:
    """The demands for a package beside another one that no version in the lockfile meets any longer, or that came with the change, each with what lies there."""
    known = {lock.file: lock for lock in before.locks}
    for lock in now.locks:
        unmet = set()
        if (old := known.get(lock.file)) and old.asks:
            lay = _lying(before, old)
            unmet = {(ask.by, ask.name) for ask in old.asks if ask.beside and not _met(ask, lay(ask.name))}
        lies = _lying(now, lock)
        for ask in lock.asks:
            if ask.beside and (ask.by, ask.name) not in unmet and not _met(ask, held := lies(ask.name)):
                yield lock, ask, held


def tell(verdicts: Iterable[_verdicts.Verdict], rows: Iterable[tuple[_rows.Lock, _rows.Asked, list[tuple[str, str]]]]) -> None:
    """Say it of the package that moved away from those which ask for it, or else of the one that asks."""
    about = {(verdict.question.name, verdict.version): verdict for verdict in verdicts if verdict.question.ecosystem == "npm" and not verdict.question.again}
    left: dict[tuple[str, str, str], dict[str, None]] = defaultdict(dict)
    for lock, ask, held in rows:
        by, wanted = f"{ask.by} {ask.version}".rstrip(), _verdicts.shown_range("npm", ask.range)
        if moved := next((each for each in held if each in about), None):
            left[(*moved, lock.file)][f"{by} works with {wanted}"] = None
        elif (verdict := about.get((ask.by, ask.version))) and not any(reason.kind == "peer" and reason.about == ask.name for reason in verdict.reasons):
            verdict.add(_verdicts.LOOK, "peer", f"it needs {ask.name} {wanted}, and {lock.file} has {' and '.join(version for _, version in held)}", ask.name)
    for (name, version, file), askers in left.items():
        about[name, version].add(_verdicts.LOOK, "peer", f"no version of it in {file} suits those that need it beside them: {_wording.some(list(askers), 4)}")
