"""The `packages` commands: `check` before a package is added, `outdated`, `upgrade` and `step` to renew what is there."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ..changes import change_range as _change_range
from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from . import locked_demands as _demands
from . import package_changes as _changes
from . import package_facts as _facts
from . import package_neighbours as _neighbours
from . import package_projects as _projects
from . import package_reports as _reports
from . import package_rows as _rows
from . import package_sources as _sources
from . import package_upkeep as _upkeep
from . import package_uses as _uses
from . import package_verdicts as _verdicts
from . import python_manifests as _python
from . import registry_client as _client
from . import step_checks as _checks
from . import upgrade_steps as _steps
from . import version_ranges as _ranges


def question(text: str, project: _projects.Project, ecosystem: str | None) -> _rows.Question:
    """The package that somebody typed: `react@^19`, `npm:react`, `requests>=2,<3` or `pypi:requests==2.31`."""
    prefix, colon, rest = text.partition(":")
    known = prefix if colon and prefix in ("npm", "pypi") else ecosystem
    text = rest if colon and prefix in ("npm", "pypi") else text.strip()
    npm = re.fullmatch(r"((?:@[^/@\s]+/)?[^/@\s=<>~!;\[]+)(?:@(.*))?", text)
    python = _python.requirement(text, "", "") if not npm or known == "pypi" and not npm[2] else None
    if known is None:
        name = npm[1] if npm else python.name if python else ""
        asked = {row.ecosystem for row in project.wanted if row.name in (name, _rows.python_name(name))}
        written = {"npm"} if text.startswith("@") else {"pypi"} if not npm else set()
        guesses = [written, asked, project.ecosystems, {"npm"} if npm and npm[2] is not None else set()]
        guess = next((found for found in guesses if len(found) == 1), None)
        if guess is None:
            raise ValueError(f"{_wording.brief(text, 80)} could be on npm or on PyPI: write npm:{_wording.brief(text, 80)} or pypi:{_wording.brief(text, 80)}.")
        [known] = guess
    if known == "npm" and npm and _rows.valid("npm", npm[1]):
        wanted = (npm[2] or "").strip()
        if _ranges.readable("npm", wanted) or re.fullmatch(r"[A-Za-z][\w.-]*", wanted):
            return _rows.Question("npm", npm[1], wanted, "npm")
    if known == "pypi":
        if npm and npm[2] and _rows.valid("pypi", npm[1]):  # `requests@2.31`, as uv takes it, or `requests@>=2.31`.
            wanted = "" if npm[2] == "latest" else npm[2] if _ranges.readable("pypi", npm[2]) else f"=={npm[2]}"
            if _ranges.readable("pypi", wanted):
                return _rows.Question("pypi", _rows.python_name(npm[1]), wanted, "pypi")
        python = python or _python.requirement(text, "", "")
        if python and not python.local:
            return _rows.Question("pypi", python.name, python.range, "pypi")
    raise ValueError(f"{_wording.brief(text, 80)} names no package that {_verdicts.REGISTRIES[known]} could have.")


def _here(asked: _rows.Question, project: _projects.Project) -> list[_rows.Question]:
    """The questions about the versions that the project already has, where the question names none itself."""
    rows = [row for wanted in project.wanted if (wanted.ecosystem, wanted.name) == asked[:2] and (row := project.installed(wanted))]
    versions = {row.version: row.file for row in rows}
    return [asked] if asked.range or not versions else [asked._replace(version=version, file=versions[version]) for version in _ranges.newest_first(asked.ecosystem, versions)]


def _judge(project: _projects.Project, args: argparse.Namespace, said: Iterable[tuple[str, str]], before: _projects.Project | None = None) -> _verdicts.Judge:
    """What every command needs: the project, who supplies its names, and the registries, which are asked about public names alone. `said` holds the names that --public is about."""
    sources = _sources.read(project, said=said if args.public else None, before=before)
    client = _client.Client(lambda ecosystem, name: sources.judge(ecosystem, name).word == "public")
    return _verdicts.Judge(project, sources, _facts.Library(client, _facts.cache_folder(), fresh=args.fresh))


def _place(project: _projects.Project, root: Path) -> dict[str, Any]:
    """The folder that the files in a report are named from, where that is not the one that somebody pointed at."""
    return {"project": str(project.root)} if project.root != root else {}


def _changed(project: _projects.Project, args: argparse.Namespace) -> tuple[_changes.Change, _projects.Project, str]:
    """What this branch brought in, the project before that, and what it was compared with."""
    start = _change_range.start_of(project.root, args.base)
    before = _projects.read(project.root, start.commit, everything=True, near=project.near, now=project)
    change = _changes.compare(project, before, args.ecosystem or "")
    note, missing = start.note, []
    if start.commit == _provenance.commit_id(project.root, "HEAD") and not args.base:  # Compared with itself, a branch brings in nothing.
        branch = (_provenance.git(project.root, "symbolic-ref", "-q", "--short", "HEAD", check=False) or "").strip()
        if note and not start.ref:
            note, missing = "", [f"{note} In CI, fetch the whole history first (`fetch-depth: 0` for actions/checkout)"]
        elif start.ref and branch in ("", start.ref.split("/", 1)[-1]) and not change.questions and not before.changed:
            missing = [f"this is {start.ref} itself with nothing uncommitted, so there was nothing to compare: name the commit before the push, such as `--base HEAD^`"]
    return change._replace(open=[*missing, *change.open], gaps=[*([note] if note else []), *change.gaps]), before, start.ref or start.commit[:12]


def _worst(verdicts: list[_verdicts.Verdict]) -> list[_verdicts.Verdict]:
    """One verdict for each version of a package, the worst first. Several lockfiles may bring in the same one, each from another version."""
    kept: dict[tuple[str, ...], _verdicts.Verdict] = {}
    for verdict in sorted(verdicts, key=lambda verdict: (-_verdicts.ORDER.index(verdict.word), not verdict.question.direct, verdict.question.again, verdict.question)):
        first = kept.setdefault((*verdict.question[:2], verdict.version or verdict.question.range, verdict.question.local), verdict)
        first.reasons += [reason for reason in verdict.reasons if reason not in first.reasons]
    return list(kept.values())


def _unlisted(bench: _verdicts.Judge, change: _changes.Change, verdicts: list[_verdicts.Verdict]) -> list[str]:
    """What stands in no lockfile: the packages that a build system, an environment of Hatch's or a plugin brings along."""
    names = sorted({verdict.question.name for verdict in verdicts if verdict.question[:2] in change.apart and verdict.facts and verdict.version
                    and _neighbours.demands(bench, verdict.facts, verdict.version) != {}})
    many = "brings" if len(names) == 1 else "bring"
    return [f"what {_wording.some(names, 6)} {many} along was not checked, because no lockfile holds what builds the project or plugs into its tools"] if names else []


def check(args: argparse.Namespace, root: Path) -> dict[str, Any]:
    if not args.names and not args.changed:
        raise ValueError("Name a package, such as `packages check react`, or add --changed to check what this branch brought in.")
    project = _projects.whole(root, everything=args.changed)
    typed, unread = [], []
    for name in args.names:
        try:
            typed.append(question(name, project, args.ecosystem))
        except ValueError as exc:
            if len(args.names) == 1:
                raise
            unread.append(str(exc).removesuffix("."))
    questions = list(dict.fromkeys(row for asked in typed for row in _here(asked, project)))
    change, before, base = _changed(project, args) if args.changed else (_changes.Change([], [], []), project, None)
    questions += change.questions
    bench = _judge(project, args, [asked[:2] for asked in typed], before if args.changed else None)
    bench.dropped = {row.name for row in before.wanted} - {row.name for row in project.wanted}
    verdicts = _worst(bench.answers(questions))
    _demands.tell(verdicts, _demands.broken(project, before))
    hidden = [*unread, *change.open, *_unlisted(bench, change, verdicts)]
    bench.library.tidy()
    # What may hide a package that the change brought in keeps the whole from being fine.
    worst = max([verdict.word for verdict in verdicts] + [_verdicts.UNKNOWN] * bool(hidden), key=_verdicts.ORDER.index, default=_verdicts.FINE)
    shown = [verdict for verdict in verdicts if verdict.word != _verdicts.FINE or verdict.question.direct and not verdict.question.again]
    dates = sorted(verdict.facts.asked for verdict in verdicts if verdict.facts and verdict.facts.asked)
    told = any(reason.kind == "network" for verdict in verdicts for reason in verdict.reasons)
    # Whether a package fits this project cannot be told without the files that nobody could read.
    missing = project.missing(None if args.names else [verdict.question.file for verdict in verdicts])
    gaps = list(dict.fromkeys([*hidden, *missing, *change.gaps, *([] if told else bench.library.client.gaps())]))
    unasked = bool(hidden) or any(verdict.word == _verdicts.UNKNOWN for verdict in verdicts)
    return {**({"compared_with": base} if args.changed else {}), **_place(project, root), "success": worst == _verdicts.FINE, "verdict": worst,
            "counts": dict(Counter(verdict.word for verdict in verdicts)), "packages": [_reports.row(verdict) for verdict in shown[:_reports.SHOWN]],
            "not_shown": len(verdicts) - len(shown[:_reports.SHOWN]), "gaps": gaps, "asked": {"first": dates[0], "last": dates[-1]} if dates else None,
            "next_action": _reports.after_check(worst, named=bool(args.names), count=len(verdicts), unasked=unasked, whole=not gaps)}


def _known(project: _projects.Project, text: str, ecosystem: str | None) -> tuple[str, str]:
    """The package of the project that somebody typed, without a version: `next`, `npm:next` or `pypi:django`."""
    names = (text, _rows.python_name(text))
    found = {row.ecosystem for row in project.wanted if row.name in names} or {row.ecosystem for row in project.held if row.name in names}
    asked = question(text, project, ecosystem or (min(found) if len(found) == 1 else None))
    if asked.range:
        raise ValueError(f"Name the package without a version: {asked.name}. `packages upgrade {asked.name} --to VERSION` takes one.")
    return asked.ecosystem, asked.name


def upgrade(args: argparse.Namespace, root: Path) -> dict[str, Any]:
    project = _projects.whole(root)
    name = _known(project, args.name, args.ecosystem)
    bench = _judge(project, args, [name])
    rows = [row for row in project.wanted if (row.ecosystem, row.name) == name and row.kind not in _rows.NESTED]
    if not rows and any((row.ecosystem, row.name) == name and not row.local for row in project.held):
        if args.to:
            raise ValueError(f"{name[1]} came along with other packages, whose ranges decide its version. Upgrade what brings it in, or ask the user about an override.")
        found = _upkeep.brought_in(bench, name)
        bench.library.tidy()
        return {"success": not bench.library.client.unanswered and not any(row["verdict"] == _verdicts.UNKNOWN for row in found["packages"]), "package": ":".join(name),
                **_place(project, root), "came_along": found, "gaps": [*project.gaps, *bench.library.client.gaps()], "next_action": _reports.after_renewal(found)}
    report: dict[str, Any] = _steps.plan(bench, *name, args.to or "")
    if along := _upkeep.brought_in(bench, name):
        report["came_along"] = along
    bench.library.tidy()
    report = {"success": not bench.library.client.unanswered, **_place(project, root), **report, "gaps": [*report["gaps"], *bench.library.client.gaps()]}
    if not report["steps"]:
        return {**report, "next_action": _reports.nothing_newer(report, args.to or "")}
    moving = [name[1], *sorted({other for step in report["steps"] for other in step.get("along", ()) if not other.startswith("@types/")})]
    asked = [[row for row in project.wanted if (row.ecosystem, row.name) == (name[0], other) and row.kind not in _rows.NESTED] for other in moving]
    brings = [bench.library.facts(name[0], other).releases.get((bench.has(name[0], other) or [report["now"]])[-1]) for other in moving]
    report["uses"] = _uses.uses(project.root, [(rows, release.bins if release else ()) for rows, release in zip(asked, brings, strict=True)])
    return {**report, "next_action": _reports.after_upgrade(report)}


def outdated(args: argparse.Namespace, root: Path) -> dict[str, Any]:
    project = _projects.whole(root)
    names = [_known(project, text, args.ecosystem) for text in args.names]
    if missing := [name for ecosystem, name in names if (ecosystem, name) not in {(row.ecosystem, row.name) for row in project.wanted}]:
        raise ValueError(f"No manifest of this project names {', '.join(missing)}. For one that came along with others, run `packages upgrade {missing[0]}`.")
    bench = _judge(project, args, names)
    report, known = _upkeep.outdated(bench, names)
    bench.library.tidy()
    gaps = list(dict.fromkeys([*project.gaps, *report["gaps"], *bench.library.client.gaps()]))
    return {**report, **_place(project, root), "gaps": gaps, "asked": max((verdict.facts.asked for verdict in known if verdict.facts), default=None),
            "next_action": _reports.after_outdated(report, not bench.library.client.unanswered)}


def step(args: argparse.Namespace, root: Path) -> dict[str, Any]:
    if args.when == "end" and args.check:
        raise ValueError("The checks were named when the step began. To take others, begin again.")
    report = _checks.begin(root, args.check, _checks.TIMEOUT if args.timeout is None else args.timeout) if args.when == "begin" else _checks.end(root, args.timeout)
    return {**report, "next_action": _reports.after_step(args.when, report)}


ACTIONS = {"check": check, "outdated": outdated, "upgrade": upgrade, "step": step}


def run(args: argparse.Namespace) -> int:
    try:
        report = ACTIONS[args.packages_action](args, _storage.existing_path(args.target_dir))
    except (OSError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=lambda shown: _reports.text(args.packages_action, shown))
