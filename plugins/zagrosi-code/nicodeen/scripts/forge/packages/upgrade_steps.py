"""The way from the version that a project has to a newer one: where to stop, what each stop needs, mends and asks to be done.

A stop is the last good version of each line that promises not to break its users (`14`, `15`). What a stop would bring is judged as
a new package is, so a step that adds an install script or changes the licence says so before anybody takes it.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from . import manager_commands as _managers
from . import package_facts as _facts
from . import package_flaws as _flaws
from . import package_licences as _licences
from . import package_neighbours as _neighbours
from . import package_rows as _rows
from . import package_verdicts as _verdicts
from . import version_ranges as _ranges

MOST, FEW = 12, 4  # Stops in one plan, and those before 1.0, where a new line comes every few weeks: there each stop covers several.
Name = tuple[str, str]  # Ecosystem and name.


class Stop(NamedTuple):
    """One version to move to, and the lines before it that get no stop of their own."""

    version: str
    passes: tuple[str, ...] = ()


@dataclass
class Way:
    """The stops from one version to another; `left_out` says why the way passes over the newest ones, and `ripening` has those that only their age speaks against."""

    stops: list[Stop] = field(default_factory=list)
    left_out: list[str] = field(default_factory=list)
    ripening: list[str] = field(default_factory=list)


def way(bench: _verdicts.Judge, facts: _facts.Facts, found: _flaws.Found, now: str, to: str = "") -> Way:
    """The stops on the way to the newest good version, or to the one that was asked for."""
    ecosystem, start, end = facts.ecosystem, _ranges.parse(facts.ecosystem, now), _ranges.parse(facts.ecosystem, to or facts.latest)
    if start and end and end < start:  # The project is ahead of what the registry calls the latest version.
        end = None
    ahead = [number for number in _ranges.newest_first(ecosystem, facts.releases)
             if (at := _ranges.parse(ecosystem, number)) and start and at > start and (end is None or at <= end)
             and (number == to or not facts.early(number, now) and not facts.releases[number].yanked)]
    good = bench.best(facts, ahead, found, now)
    last = to or next(iter(good), "")
    result = Way()
    lines: dict[str, list[str]] = defaultdict(list)
    for number in reversed(ahead[ahead.index(last):] if last in ahead else []):
        lines[_ranges.line(ecosystem, number)].insert(0, number)
    stops = [(line, last if last in numbers else next((number for number in numbers if number in good), _passable(bench, facts, found, now, numbers))) for line, numbers in lines.items()]
    kinds: dict[str, list[int]] = defaultdict(list)
    for index, (line, version) in enumerate(stops):
        if not version:  # Whoever moves on passes this line.
            continue
        kinds["here" if line == _ranges.line(ecosystem, now) else "young" if line.startswith("0") else "whole"].append(index)
    kept = sorted([*kinds["here"], *_spread(kinds["young"], FEW), *_spread(kinds["whole"], MOST)])
    before = 0
    for index in kept:
        result.stops.append(Stop(stops[index][1], tuple(line for line, _ in stops[before:index])))
        before = index + 1
    near = [number for number in ahead if _ranges.line(ecosystem, number) == _ranges.line(ecosystem, now)]
    tops = {**dict.fromkeys(ahead[:1], last or now), **dict.fromkeys([number for number in near[:1] if number != ahead[0]], last if last in near else now)}
    for number, than in tops.items():  # The newest of all, and the newest that promises not to break anything.
        if number not in good and number not in {stop.version for stop in result.stops}:
            young = bench.young(facts, number)
            known = _flaws.news(found, ecosystem, now) if young and bench.mends(facts, number, found, now) else found  # What speaks against the one in use as well is no reason to pass a mend by.
            why = bench.unfit(facts, number, known, now)
            result.left_out.append(f"{number} is newer than {than}, but not yet a version to move to: {why}")
            result.ripening += [number] if why == young else []
    return result


def _passable(bench: _verdicts.Judge, facts: _facts.Facts, found: _flaws.Found, now: str, numbers: Iterable[str]) -> str:
    """The newest of these against which nothing speaks but a known hole, which a later stop mends; nothing where there is none."""
    return next((number for number in numbers if not facts.releases[number].deprecated and not bench.young(facts, number) and bench.runtimes.runs(facts, number, now)
                 and not _bad(found, facts.ecosystem, number)), "")


def _spread(items: list[int], most: int) -> list[int]:
    """At most so many of these, at even distances, the last one always among them."""
    return items if len(items) <= most else [items[(step + 1) * len(items) // most - 1] for step in range(most)]


def beyond(bench: _verdicts.Judge, facts: _facts.Facts, version: str) -> _managers.Beyond:
    """What a command could take instead of a version: the newer ones. Python's tools pass over what is withdrawn or needs another Python."""
    ecosystem, at = facts.ecosystem, _ranges.parse(facts.ecosystem, version)
    young = _ranges.early(ecosystem, version)
    newer = [number for number in _ranges.newest_first(ecosystem, facts.releases) if at and (parsed := _ranges.parse(ecosystem, number)) and parsed > at
             and (young or not _ranges.early(ecosystem, number)) and (ecosystem == "npm" or not facts.releases[number].yanked and bench.runtimes.runs(facts, number))]
    return _managers.Beyond(newer, facts.tags)


def mended(before: Iterable[_flaws.Flaw], after: Iterable[_flaws.Flaw]) -> dict[str, Any] | None:
    """What a step mends of the known vulnerabilities; nothing where it mends none."""
    left = {name for flaw in after for name in (flaw.id, *flaw.aliases)}
    gone = [flaw for flaw in before if not left & {flaw.id, *flaw.aliases}]
    return {"count": len(gone), "worst": "malware" if gone[0].malware else gone[0].weight or "not stated", "ids": [flaw.id for flaw in gone[:3]]} if gone else None


def _reachable(neighbours: _neighbours.Neighbours, stops: Iterable[Stop], *, named: bool) -> tuple[list[Stop], list[tuple[Stop, list[_neighbours.Other]]]]:
    """The stops that the other packages of the project leave open, and those at the end which one of them refuses in each of its versions, with who does.

    A refused stop before an open one is passed. Where somebody `named` the end, the way goes there all the same.
    """
    kept: list[Stop] = []
    shut: list[tuple[Stop, list[_neighbours.Other]]] = []
    for stop in stops:
        if blocked := neighbours.beside(stop.version, neighbours.now).blocked:
            shut.append((stop, blocked))
        else:
            passed = [line for each, _ in shut for line in (*each.passes, _ranges.line(neighbours.ecosystem, each.version))]
            kept, shut = [*kept, stop._replace(passes=(*passed, *stop.passes))], []
    return ([*kept, *(stop for stop, _ in shut)], []) if named else (kept, shut)


def steps(bench: _verdicts.Judge, facts: _facts.Facts, found: _flaws.Found, now: str, route: Way, *, named: bool) -> dict[str, Any]:
    """What speaks against the version in use, every stop with its reasons to look first and what has to move with it, and what could not be told.

    Only the first stop has its edits and commands: the next plan starts from what it leaves behind.
    """
    ecosystem, name = facts.ecosystem, facts.name
    neighbours = _neighbours.Neighbours(bench, facts, now)
    stops, shut = _reachable(neighbours, route.stops, named=named)
    versions = [now, *(stop.version for stop in stops)]
    asked = [_rows.Question(ecosystem, name, version=version, before=(before,) if before else ()) for before, version in zip(["", *versions], versions)]
    besides = [neighbours.beside(version, before) for before, version in zip(versions, versions[1:], strict=False)]
    others = [{**beside.along, **{other: version for other, (version, _) in beside.added.items()}} for beside in besides]
    judged = bench.answers([*asked, *(_rows.Question(ecosystem, other, version=version, before=(neighbours.has[other],) if other in neighbours.has else ())
                                      for moving in others for other, version in moving.items())])
    verdicts, theirs = judged[:len(asked)], {(verdict.question.name, verdict.question.version): verdict for verdict in judged[len(asked):]}
    rows = []
    for stop, beside, moved, before, after in zip(stops, besides, others, verdicts, verdicts[1:], strict=False):
        reasons = [reason.text for reason in after.reasons if reason not in before.reasons and reason.kind != "peer"]  # `needs` says that with a version to move to.
        if before.licence and after.licence and not _licences.same(before.licence, after.licence):
            reasons.append(f"its licence changes from {_facts.quoted(before.licence)} to {_facts.quoted(after.licence)}")
        reasons += [f"{other} {version} belongs to this step, but look at it too: {reason.text}" for other, version in moved.items()
                    for reason in theirs[other, version].reasons if reason.kind != "peer"]
        reasons += [f"{other} {version} belongs to this step, but stays where it is: OSV lists it as malware" for other, version in beside.barred.items()]
        along = beside.along
        row: dict[str, Any] = {
            "to": stop.version, "published": facts.releases[stop.version].at[:10], "passes": list(stop.passes),
            "mends": mended(_flaws.in_version(found, ecosystem, before.version), _flaws.in_version(found, ecosystem, stop.version)), "look_first": reasons,
            "needs": [other.shown(ecosystem, "for") for other in beside.needs], "holders": [other.shown(ecosystem, "of") for other in beside.holders],
            "along": along, "patched": {other: file for other in (name, *along) if (file := bench.project.patched.get((ecosystem, other)))},
            "pinned_by": [{**({"package": other} if other != name else {}), **pin} for other, version in {name: stop.version, **along}.items()
                          for pin in _managers.pins(bench.project, ecosystem, other, version)]}
        if not rows:
            moving = {name: (facts, stop.version), **{other: (neighbours.facts[other], version) for other, version in along.items()}}
            reasons += _neighbours.brings(bench, moving.values())
            row["do"] = _managers.moves(bench.project, {(ecosystem, other): version for other, (_, version) in moving.items()},
                                        {(ecosystem, other): beyond(bench, *about) for other, about in moving.items()},
                                        {(ecosystem, other): (version, place or name) for other, (version, place) in beside.added.items()})
        rows.append({key: value for key, value in row.items() if value})
    speaking = sorted((reason for reason in verdicts[0].reasons if reason.kind in _verdicts.URGENT), key=lambda reason: -_verdicts.ORDER.index(reason.word))
    return {"in_use": [reason.text for reason in speaking], "target": versions[-1], "steps": rows,
            "held_back": [{"to": stop.version, "published": facts.releases[stop.version].at[:10], **({"passes": list(stop.passes)} if stop.passes else {}),
                           "held_by": [{**other.shown(ecosystem, "of"), **({"needed": True} if other.needed else {})} for other in blocked]} for stop, blocked in shut],
            "gaps": neighbours.gaps()}


def _asked_for(ecosystem: str, to: str) -> str:
    """The range that `--to` means."""
    return to if ecosystem == "npm" or to[:1] in "<>=~!" else f"=={to}.*"


def _target(bench: _verdicts.Judge, facts: _facts.Facts, found: _flaws.Found, now: str, to: str) -> str:
    """The version that `15.5.29`, `15`, `5.2` or a range asks for: the newest good one of those that fit. PyPI may have a release 5.2 as well; `==5.2` means that one."""
    ecosystem = facts.ecosystem
    if to in facts.releases and (ecosystem == "npm" or not re.fullmatch(r"\d+(?:\.\d+)?", to)):
        return to
    wanted = _asked_for(ecosystem, to)
    fitting = [number for number in _ranges.newest_first(ecosystem, facts.releases) if _ranges.allows(ecosystem, wanted, number) and not facts.early(number, now)]
    if not fitting:
        raise ValueError(f"{_verdicts.REGISTRIES[ecosystem]} has no version of {facts.name} for {to}. The newest is {facts.latest or 'not stated'}.")
    return next((number for number in fitting if bench.good(facts, number, found, now)), next((number for number in fitting if not _bad(found, ecosystem, number)), fitting[0]))


def _bad(found: _flaws.Found, ecosystem: str, number: str) -> bool:
    """Whether OSV lists a version as malware."""
    return any(flaw.malware for flaw in _flaws.in_version(found, ecosystem, number))


def known(bench: _verdicts.Judge, ecosystem: str, name: str, version: str = "", wanted: str = "") -> _facts.Facts:
    """What the registry says about a package that is to move; ValueError with the reason where it says nothing."""
    source, registry = bench.sources.judge(ecosystem, name), _verdicts.REGISTRIES[ecosystem]
    if source.word != "public":
        raise ValueError(f"{name} was not looked up, because {source.reason}. Ask the registry that supplies it which versions there are.")
    if version != _ranges.public(version):
        raise ValueError(f"This project has {name} {version}, a build that {registry} does not have. Ask the index that supplies it which versions there are.")
    facts = bench.library.facts(ecosystem, name, version, wanted)
    if facts.why:
        raise ValueError(f"{registry} gave no answer about {name}: {facts.why}")
    if facts.missing or facts.gone:
        raise ValueError(f"{name}: {facts.gone or f'{registry} has no package of this name'}. `packages check {name}` says more.")
    return facts


def plan(bench: _verdicts.Judge, ecosystem: str, name: str, to: str = "") -> dict[str, Any]:
    """The whole way of one package that the project asks for, from the oldest version that it has."""
    project, gaps = bench.project, list(bench.project.gaps)
    asked = [row for row in project.wanted if (row.ecosystem, row.name) == (ecosystem, name)]
    rows = bench.asked.get((ecosystem, name)) or bench.forced.get((ecosystem, name)) or []  # Where only an override names it, that one decides.
    rows = [row for row in rows if not row.local]
    if not rows:
        raise ValueError(f"{name} comes from no registry ({asked[0].file}), so nobody can say which versions of it there are." if asked
                         else f"No manifest and no lockfile of this project names {name}. Before you add it, run `packages check {name}`.")
    held = bench.has(ecosystem, name)
    facts = known(bench, ecosystem, name, held[-1] if held else "", _asked_for(ecosystem, to) if to else "")
    found = _flaws.of(bench.library, ecosystem, name, now=True)
    if found.why:
        gaps.append(f"known vulnerabilities could not be asked for: {found.why}")
    now = held[-1] if held else bench.version(_rows.Question(ecosystem, name, rows[0].range, rows[0].grammar), facts)
    if not held:
        gaps.append(f"no lockfile says which version is in use, so the way starts at {now or 'no version'}, which an install takes today for {rows[0].range or 'any version'} ({rows[0].file})")
    target = _target(bench, facts, found, now, to) if to else ""
    if target and _ranges.newest_first(ecosystem, {now, target})[0] != target:
        raise ValueError(f"This project has {name} {now}, which is newer than {target}. To go back, revert the commit that raised it.")
    if target and _bad(found, ecosystem, target):
        raise ValueError(f"OSV lists {name} {target} as malware, so no step leads there.")
    route = way(bench, facts, found, now, target)
    done = steps(bench, facts, found, now, route, named=bool(to))
    return {"package": f"{ecosystem}:{name}", "now": now, "target": done["target"], "in_use": done["in_use"], "asked_by": [
        {"file": row.file, "kind": row.kind, "range": row.range, "has": here.version if (here := project.installed(row)) else None} for row in rows],
        "steps": done["steps"], "held_back": done["held_back"], "left_out": route.left_out, "ripening": route.ripening,
        "notes": _facts.notes(facts), "gaps": [*gaps, *done["gaps"]], "asked": facts.asked}
