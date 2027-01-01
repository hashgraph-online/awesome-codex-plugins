"""Which packages of a project are behind: what to fix first, what can move together, and what needs a step of its own."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from typing import Any, NamedTuple

from ..core import wording as _wording
from . import locked_demands as _demands
from . import manager_commands as _managers
from . import package_facts as _facts
from . import package_files as _files
from . import package_flaws as _flaws
from . import package_neighbours as _neighbours
from . import package_rows as _rows
from . import package_verdicts as _verdicts
from . import upgrade_steps as _steps
from . import version_ranges as _ranges

Name = tuple[str, str]  # Ecosystem and name.
UNSURE = "if what brought it in takes that"  # Python's lockfiles and pnpm's leave out the ranges that would tell.


class Behind(NamedTuple):
    """One package that the project asks for: the version it has, the newest of the same line, and the newest of all."""

    name: Name
    has: str
    near: str
    newest: str
    lines: int  # That begin after the one it has, up to the newest.
    home: str  # The repository that its publisher names.
    waits: str  # A newer version than all of these, which is none to move to yet.
    why: str


def _behind(bench: _verdicts.Judge, facts: _facts.Facts, has: str, found: _flaws.Found) -> Behind:
    """How far one package is behind, counting only versions that are good to move to."""
    ecosystem, at, latest = facts.ecosystem, _ranges.parse(facts.ecosystem, has), _ranges.parse(facts.ecosystem, facts.latest)
    ahead = [number for number in _ranges.newest_first(ecosystem, facts.releases)
             if at and (parsed := _ranges.parse(ecosystem, number)) and parsed > at and (not latest or at > latest or parsed <= latest)
             and not facts.early(number, has) and not facts.releases[number].yanked]
    good = bench.best(facts, ahead, found, has)
    line, newest = _ranges.line(ecosystem, has), good[0] if good else has
    near = next((number for number in good if _ranges.line(ecosystem, number) == line), has)
    waits = ahead[0] if ahead and ahead[0] != newest else ""
    lines = {_ranges.line(ecosystem, number) for number in ahead[ahead.index(newest):]} - {line} if _ranges.line(ecosystem, newest) != line else ()
    return Behind((ecosystem, facts.name), has, near, newest, len(lines), facts.repository, waits, bench.unfit(facts, waits, found, has) if waits else "")


def _asked_for(bench: _verdicts.Judge, names: Collection[Name]) -> list[_rows.Question]:
    """A question for each package that the project asks for or forces upon others, about the oldest version it has, or about its range where no lockfile holds it."""
    questions: dict[Name, _rows.Question] = {}
    for row in bench.project.wanted:
        name = (row.ecosystem, row.name)
        if row.local or row.kind in _rows.NESTED or name in questions or names and name not in names or not bench.project.needed(row):
            continue
        held = bench.has(*name)
        if row.kind in _rows.PINS and (not held or name in bench.asked):
            continue  # It forces what nothing brings in, or the row that asks for the package counts.
        if held or row.kind != "peerDependencies":  # A peer that nobody installed is for those who use this project.
            questions[name] = _rows.Question(*name, "" if held else row.range, row.grammar, held[-1] if held else "", direct=False)
    return [questions[name] for name in sorted(questions)]


def _brought_in(bench: _verdicts.Judge, asked: Collection[_rows.Question], names: Collection[Name]) -> tuple[list[_rows.Question], list[str]]:
    """What else the lockfiles hold with a flaw that matters, or of some names alone, and what could not be asked about it. One question to OSV covers them all.

    A project may ask for a package in several versions, and only the oldest one has a question so far.
    """
    known = {(question.ecosystem, question.name, question.version) for question in asked}
    rows = sorted({(row.ecosystem, row.name, row.version) for row in bench.project.held if not row.local and (not names or (row.ecosystem, row.name) in names)} - known)
    public = [row for row in rows if bench.sources.judge(*row[:2]).word == "public"]
    found, gaps = _flaws.within(bench.library, public), []
    unasked = {why: [row[1] for row in public if found[row].why == why] for why in sorted({flaws.why for flaws in found.values()} - {""})}
    private = sorted({row[1] for row in rows} - {row[1] for row in public})
    for why, left in [*unasked.items(), *([("no public registry supplies them", private)] if private else [])]:
        gaps.append(f"known vulnerabilities of {_wording.plural(len(left), 'package')} that came along were not asked for ({why}): {_wording.some(left, 6)}")
    return [_rows.Question(*row[:2], version=row[2], direct=row[2] in bench.has(*row[:2])) for row, flaws in sorted(found.items())
            if any(flaw.malware or flaw.weight != "low" for flaw in flaws.flaws)], gaps


def _all_behind(bench: _verdicts.Judge, known: Iterable[_verdicts.Verdict]) -> tuple[dict[Name, Behind], dict[Name, str]]:
    """How far each package is behind, and of which nobody can say whether the version to move to has a flaw.

    One question to OSV covers the versions that they could move to; only where one has a flaw do all flaws of its name count.
    """
    facts = {(verdict.question.ecosystem, verdict.question.name): (verdict.facts, verdict.version) for verdict in known if verdict.facts}
    behind = {name: _behind(bench, *about, _flaws.Found()) for name, about in facts.items()}
    targets = [(*name, version) for name, row in behind.items() for version in (row.near, row.newest) if version != row.has]
    unsure: dict[Name, str] = {}
    for (ecosystem, name, version), found in _flaws.within(bench.library, targets).items():
        every = _flaws.of(bench.library, ecosystem, name, [flaw.id for flaw in found.flaws]) if found.flaws else found
        if every.why:
            unsure[ecosystem, name] = (f"OSV lists {found.flaws[0].id} for {version}, but did not say more: {every.why}" if found.flaws
                                       else f"known vulnerabilities of {version}, which is newer, could not be asked for: {every.why}")
        elif found.flaws:
            behind[ecosystem, name] = _behind(bench, *facts[ecosystem, name], every)
    for name in unsure:  # Nobody moves to a version that OSV may know as bad.
        behind[name] = behind[name]._replace(near=behind[name].has, newest=behind[name].has, lines=0, waits="")
    return behind, unsure


def outdated(bench: _verdicts.Judge, names: Collection[Name] = ()) -> tuple[dict[str, Any], list[_verdicts.Verdict]]:
    """The packages of a project in the order in which to renew them, and what is known of those that it asks for."""
    project, asked = bench.project, _asked_for(bench, names)
    brought, gaps = _brought_in(bench, asked, names)
    if left := [f"{file} ({tool})" for file in project.files.names if not names and (tool := _files.other(file))]:
        gaps.append(f"only packages from npm and PyPI are looked up, so what these files hold was not: {_wording.some(left, 6)}")
    verdicts = bench.answers([*asked, *brought])
    mine, others = verdicts[: len(asked)], verdicts[len(asked):]
    # A build that no public registry has is not compared with those that it has: its own index says what is newer.
    known = [verdict for verdict in mine if verdict.facts and verdict.facts.releases and verdict.version and "+" not in verdict.question.version]
    behind, unsure = _all_behind(bench, known)
    for verdict in known:
        _given_up(bench, verdict)
    direct, others = [*mine, *(verdict for verdict in others if verdict.question.direct)], [verdict for verdict in others if not verdict.question.direct]
    urgent = [verdict for verdict in sorted(direct, key=_worst_first) if any(reason.kind in _verdicts.URGENT for reason in verdict.reasons)]
    faulty = {(verdict.question.ecosystem, verdict.question.name) for verdict in urgent}
    beyond = {(verdict.question.ecosystem, verdict.question.name): _steps.beyond(bench, verdict.facts, behind[verdict.question[:2]].near) for verdict in known if verdict.facts}
    ahead = {name: row.near for name, row in behind.items() if row.near != row.has}
    forced = {name: pins for name, version in ahead.items() if (pins := _managers.pins(project, *name, version, beyond[name]))}  # Only an override that stands in the way counts.
    patched = {name: project.patched[name] for name in ahead if name in project.patched}
    near = {name: version for name, version in ahead.items() if name not in forced and name not in patched}
    pairs = [(verdict.facts, verdict.version) for verdict in known if verdict.facts]
    asks = bench.library.client.each(lambda pair: _neighbours.demands(bench, *pair), pairs) if near or any(row.lines for row in behind.values()) else []
    apart = _neighbours.settle(bench, {verdict.question[:2]: verdict.facts for verdict in known if verdict.facts}, {name: row.has for name, row in behind.items()},
                               dict(zip(behind, asks, strict=False)), near)
    near = {name: version for name, version in near.items() if name not in apart}
    loose = sorted(verdict.question.name for verdict in known if not verdict.question.version)
    if loose:
        gaps.append(f"no lockfile says which version of {_wording.plural(len(loose), 'package')} is in use, so what an install takes today was judged: {_wording.some(loose, 6)}")
    if silent := [facts.name for (facts, _), wanted in zip(pairs, asks, strict=False) if wanted is None]:
        gaps.append(f"not known what {_wording.plural(len(silent), 'package')} of this project asks of the others: {_wording.some(sorted(silent), 6)}")
    far = [(row, [*(f"{pin['kind']} in {pin['file']}" for pin in _managers.pins(project, *row.name, row.newest)), *_held_by(bench, behind, asks, row)])
           for row in behind.values() if row.lines]
    unknown = [{"package": ":".join(verdict.question[:2]), "why": reason.text} for verdict in verdicts for reason in verdict.reasons if reason.word == _verdicts.UNKNOWN]
    unknown += [{"package": ":".join(name), "why": why} for name, why in sorted(unsure.items())]
    news = _neighbours.brings(bench, [(verdict.facts, near[verdict.question[:2]]) for verdict in known if verdict.facts and verdict.question[:2] in near])
    report = {
        "success": not bench.library.client.unanswered and bool(known or not asked), "compared": len(known),
        "fix_first": [_urgent(verdict, behind, forced, patched, apart) for verdict in urgent],
        "came_along": came_along(bench, [verdict for verdict in others if verdict.reasons]),
        "together": {"packages": [{"package": ":".join(name), "has": behind[name].has, "to": version} for name, version in sorted(near.items())],
                     **({"look_first": news} if news else {}), "do": _managers.moves(project, near, beyond)} if near else {},
        "forced": [{"package": ":".join(name), "has": behind[name].has, "newer": ahead[name], "by": pins} for name, pins in sorted(forced.items())],
        "patched": [{"package": ":".join(name), "has": behind[name].has, "newer": ahead[name], "by": file} for name, file in sorted(patched.items()) if name not in forced],
        "one_at_a_time": [{"package": ":".join(row.name), "has": row.has, "newest": row.newest, "lines": row.lines, **({"held_by": holders} if holders else {})}
                          for row, holders in sorted(far, key=lambda pair: (bool(pair[1]), pair[0].lines, pair[0].name))],
        "waiting": sorted([{"package": ":".join(row.name), "has": row.has, "newest": row.waits, "why": row.why} for row in behind.values() if row.waits]
                          + [{"package": ":".join(name), "has": behind[name].has, "newest": behind[name].near, "why": why} for name, why in apart.items()],
                          key=lambda row: row["package"]),
        "current": sum(row.newest == row.has and not row.waits and name not in faulty and name not in unsure and name[1] not in loose for name, row in behind.items()),
        "not_checked": unknown, "gaps": gaps}
    return report, known


def came_along(bench: _verdicts.Judge, verdicts: Collection[_verdicts.Verdict]) -> dict[str, Any]:
    """Packages that others brought in, with the commands that renew them inside the ranges of those others, those that an override holds, and the commands that name who brings them."""
    if not verdicts:
        return {}
    held: dict[Name, list[dict[str, str]]] = {}  # By the overrides that decide about every copy.
    forced: dict[Name, list[dict[str, str]]] = {}
    rows, moving = [], set()
    for verdict in sorted(verdicts, key=_worst_first):
        name = (verdict.question.ecosystem, verdict.question.name)
        everywhere = held.setdefault(name, _managers.pins(bench.project, *name, verdict.instead))
        pins = [*everywhere, *_managers.nested(bench.project, *name, verdict.version, verdict.instead)]
        if pins:
            forced.setdefault(name, []).extend(pin for pin in pins if pin not in forced[name])
        better, waits = _better(bench, verdict)
        holders, stuck = _demands.holding(bench.project, name[1], verdict.version, better) if name[0] == "npm" and better and not pins else ([], False)
        silent = name[0] == "pypi" or any(lock.tool == "pnpm" and verdict.version in bench.project.versions(lock, name[1]) for lock in bench.project.locks)
        rows.append({**_urgent(verdict, {}, {name} if pins else (), {}), **({"waits": waits} if waits else {}), **({"unsure": UNSURE} if silent and verdict.instead and not pins else {}),
                     **({"held_by": [{"package": f"{ask.by} {ask.version}".rstrip(), "range": _verdicts.shown_range("npm", ask.range)} for ask in holders]} if holders else {})})
        if better is None or better and not stuck:
            moving.add(name)
    free = {name for name, pins in held.items() if not pins}
    news = _neighbours.brings(bench, [(verdict.facts, verdict.instead) for verdict in verdicts if verdict.facts and verdict.instead and verdict.question[:2] in free & moving])
    return {"packages": rows, "forced": [{"package": ":".join(name), "by": pins} for name, pins in sorted(forced.items())], **({"look_first": news} if news else {}),
            "do": _managers.renewals(bench.project, free & moving), "brought_in_by": _managers.why(bench.project, free)}


def _better(bench: _verdicts.Judge, verdict: _verdicts.Verdict) -> tuple[list[str] | None, str]:
    """The versions above a copy that are good to move to and lack its faults, or else what speaks against the newest one. None where nobody knows which versions there are."""
    facts, ecosystem = verdict.facts, verdict.question.ecosystem
    at = _ranges.parse(ecosystem, verdict.version)
    if facts is None or at is None:
        return None, ""
    found = _flaws.of(bench.library, ecosystem, facts.name) if verdict.flaws else _flaws.Found()
    above = [number for number in _ranges.newest_first(ecosystem, facts.releases) if (parsed := _ranges.parse(ecosystem, number)) and parsed > at
             and not facts.early(number, verdict.version) and not facts.releases[number].yanked]
    good = bench.best(facts, above, found, verdict.version)
    return good, f"{above[0]} is out, but {bench.unfit(facts, above[0], found, verdict.version)}" if above and not good else ""


def brought_in(bench: _verdicts.Judge, name: Name) -> dict[str, Any]:
    """The copies of one package that others brought in: all of them, or beside copies that the project asked for itself those with a fault."""
    own = bench.has(*name)
    versions = {row.version for row in bench.project.held if (row.ecosystem, row.name) == name and not row.local} - set(own)
    verdicts = bench.answers(_rows.Question(*name, version=version, direct=False) for version in _ranges.newest_first(name[0], versions))
    for verdict in verdicts:
        _given_up(bench, verdict)
    return came_along(bench, [verdict for verdict in verdicts if not own or any(reason.kind in _verdicts.URGENT for reason in verdict.reasons)])


def _given_up(bench: _verdicts.Judge, verdict: _verdicts.Verdict) -> None:
    """Add what the publisher says against a version, and the one to move to instead."""
    if verdict.facts and (release := verdict.facts.releases.get(verdict.version)):
        bench.given_up(verdict, verdict.facts, release)
        if any(reason.kind in _verdicts.URGENT - {"status"} for reason in verdict.reasons):  # No version of a package that is given up is any better.
            verdict.instead = verdict.instead or bench.instead(verdict, verdict.facts)


def _worst_first(verdict: _verdicts.Verdict) -> tuple[int, str]:
    return -_verdicts.ORDER.index(verdict.word), verdict.question.name


def _held_by(bench: _verdicts.Judge, behind: dict[Name, Behind], asks: Iterable[_neighbours.Demands | None], row: Behind) -> list[str]:
    """The packages of the project that refuse the newest version of another one, without those that move in the same step."""
    ecosystem, name = row.name
    return [other.name[1] for other, asked in zip(behind.values(), asks, strict=True)
            if asked and other.name[0] == ecosystem and not (other.home and (other.home, other.has) == (row.home, row.has))
            and (ranges := _neighbours.asked_of(bench, ecosystem, asked, name)) and not _ranges.suits(ecosystem, ranges, row.newest)
            and other.has in _neighbours.versions_beside(bench, ecosystem, other.name[1], name)]


def _urgent(verdict: _verdicts.Verdict, behind: dict[Name, Behind], forced: Collection[Name], patched: Collection[Name], apart: Collection[Name] = ()) -> dict[str, Any]:
    name = (verdict.question.ecosystem, verdict.question.name)
    line = {"package": ":".join(name), "has": verdict.version or None, "verdict": verdict.word, "why": [reason.text for reason in verdict.reasons if reason.word != _verdicts.UNKNOWN],
            "mended_by": verdict.instead or None}
    if verdict.instead and name in forced:
        line["how"] = "held by an override"
    elif verdict.instead and _ranges.newest_first(name[0], {verdict.instead, verdict.version})[0] != verdict.instead:
        line["how"] = "by going back"
    elif verdict.instead and name in behind:
        line["how"] = "one at a time" if verdict.instead != behind[name].near or name in apart else "with its patch" if name in patched else "together"
    return line
