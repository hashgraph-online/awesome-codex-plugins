"""What a step broke: the project's own checks before it and after it, side by side, with the packages that moved in between.

A check that failed before the step says nothing about it, and neither does one that ran with the old packages, so both are told apart.
"""

from __future__ import annotations

import hashlib
import json
import posixpath
import re
from pathlib import Path
from typing import Any

from ..changes import provenance as _provenance
from ..checks import run_counts as _run_counts
from ..checks import verification as _verification
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..plan import evidence as _evidence
from . import check_output as _output
from . import installed_copies as _copies
from . import locked_requests as _locked
from . import manager_commands as _managers
from . import package_changes as _changes
from . import package_projects as _projects

BROKEN = {"broken", "worse", "fewer tests", "fails otherwise"}  # What a step may not leave behind.
KEPT = {"version", "commit", "begun", "folder", "packages", "timeout", "checks"}  # What the record of a step holds.
TIMEOUT = 540  # Seconds, which stays under the limit that hosts set to a command.
SAID = 2000  # Characters of each output stream that a report may repeat. All of it is compared.
MOST = 60  # Rows of a list in the report, which says how many more there are.
WARNINGS = 5  # Lines about deprecated things that a report repeats of each check.
TESTS = re.compile(r"(?:^|[\s:])(?:[\w-]*test|jest|mocha|tox|nox|rspec)(?=$|[\s:])", re.IGNORECASE)  # A command that runs tests, by its name.


def _place(home: Path) -> Path:
    """The record of the one step that a project can be in the middle of; it stands at its root, wherever the checks run."""
    return home / _policy.STATE_DIRS[0] / "packages" / "step.json"


def _save(home: Path, record: dict[str, Any]) -> None:
    _storage.ignored_folder(str(home / _policy.STATE_DIRS[0]), "packages")
    _storage.write_json(_place(home), record)


def _saved(home: Path) -> dict[str, Any]:
    """What the step kept that began in a project; nothing where none did."""
    record = _storage.load_json(_place(home)) if _storage.has_record(_place(home)) else None
    return record if isinstance(record, dict) and record.get("version") == 2 and record.keys() >= KEPT else {}


def _elsewhere(project: _projects.Project) -> str:
    """Where else in the repository a step began, for somebody who ends it in another project of it."""
    top = (_provenance.git(project.root, "rev-parse", "--show-toplevel", check=False) or "").strip()
    above = [folder for folder in project.root.parents if top and folder.is_relative_to(top)]
    below = dict.fromkeys(project.root / posixpath.dirname(file) for file in project.files.names)
    return "".join(f" One began in {folder}: name that folder with --target-dir." for folder in [*above, *below] if folder != project.root and _saved(folder))


def _run(root: Path, command: str, timeout: float) -> dict[str, Any]:
    """One check, with its outcome, its count of tests and the end of what it printed."""
    ran = _verification.run_check(command, root, timeout, tail=_run_counts.LIMIT)
    streams = [_output.COLOR.sub("", ran[f"{name}_tail"]).strip() for name in ("stdout", "stderr")]
    said, whole = "\n".join(text[-SAID:] for text in streams if text), "\n".join(streams)
    return {"command": command, "outcome": ran["outcome"], "exit": ran["exit_code"], "seconds": ran.get("seconds"), "tests": ran.get("tests"), "said": ran.get("error") or said,
            "signs": _output.signs(whole) if ran["outcome"] != "passed" else {}, "deprecated": _output.deprecated(whole),
            "cut": any(ran.get(f"{name}_truncated") for name in ("stdout", "stderr"))}


def _packages(project: _projects.Project) -> str:
    """A sign of everything that a project asks for and holds, by which a second look tells whether anything moved."""
    asked = {(row.file, row.kind, row.name, row.range, row.mark) for row in project.wanted}
    rows = [*sorted(asked), *sorted({(row.file, row.name, row.version, row.origin, row.place, row.mark, row.sums) for row in project.held})]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def _since(project: _projects.Project, commits: list[str | None], sign: str = "") -> tuple[_changes.Change, _projects.Project | None, str]:
    """What moved since the commit whose packages have this sign, or else since the first that differs from now, with the project as that commit has it."""
    change, before, found = _changes.Change([], ["without a commit there is nothing to compare the packages with"], []), None, []
    for commit in dict.fromkeys(filter(None, commits)):
        found.append((commit, _projects.read(project.root, commit, near=project.near, now=project)))
        if sign and _packages(found[-1][1]) == sign:
            found = found[-1:]
            break
    at = ""
    for commit, side in found:
        change, before, at = _changes.compare(project, side), side, commit
        if change.questions:
            break
    return change, before, at


def _listed(change: _changes.Change, project: _projects.Project, before: _projects.Project | None) -> dict[str, Any]:
    """What moved, and what no lockfile holds any more. A new range alone moved nothing where a lockfile says which version there is."""
    now, was = ({lock.file: lock for lock in side.locks} if side else {} for side in (project, before))
    rows = []
    for row in change.questions:
        if row.again:  # The same version, for which its lockfile only knows more files by now.
            continue
        if row.version or row.local or (row.ecosystem, row.name) in change.apart or project.lock_in(row.ecosystem, posixpath.dirname(row.file)) is None:
            stays, had = (side.versions(locks[row.file], row.name) if side and row.file in locks else {} for side, locks in ((project, now), (before, was)))
            # A version that others still hold was not left behind, unless the project itself went from it to another one.
            left = [version for version in row.before if version not in stays or row.version in had] or [version for version in row.before if row.direct and version != row.version]
            rows.append({"package": f"{row.ecosystem}:{row.name}", "from": left,
                         "to": row.version or row.range or row.local, **({"note": row.note} if row.note else {})})
    here = {(row.ecosystem, row.name) for lock in (*project.locks, *project.unused) for row in lock.held}
    gone = sorted({f"{row.ecosystem}:{row.name} {row.version}".rstrip() for lock in was.values() for row in lock.held if (row.ecosystem, row.name) not in here})
    return {"moved": rows[:MOST], "moved_more": max(0, len(rows) - MOST), "gone": gone[:MOST], "gone_more": max(0, len(gone) - MOST)}


def _day(at: str) -> str:
    return f"{at[:16].replace('T', ' ')} UTC"


def begin(root: Path, commands: list[str], timeout: float) -> dict[str, Any]:
    """Run the checks as the project stands now and keep what they showed."""
    if not commands:
        found = _evidence.repository_commands(root, _evidence.evidence_files(root))
        raise ValueError("Name the project's own checks, such as --check 'npm test'." + (f" Found here: {', '.join(found[:12])}." if found else ""))
    if timeout <= 0:
        raise ValueError("Give a check more than 0 seconds.")
    project, head = _projects.whole(root), _provenance.commit_id(root, "HEAD")
    home = project.root
    last = _saved(home)
    change, before, _ = _since(project, [head])
    showing = any(row["outcome"] == "passed" for row in last.get("checks", ()))  # Else that step never got off the ground.
    sign = _packages(project)
    if showing and last["commit"] == head and sign not in (last["packages"], _packages(before) if before else ""):
        raise ValueError(f"The step that began in {home / last['folder']} at {_day(last['begun'])} is not done, and packages have moved since. "
                         "To begin again would count what it broke as broken before. "
                         f"Run `packages step end`, or put the manifest and the lockfile back. To forget that step, delete {_place(home)}.")
    dirty = [line[3:] for line in (_provenance.git(root, "status", "--porcelain", "--untracked-files=no", check=False) or "").splitlines()]  # The checks may write files too.
    report: dict[str, Any] = {"success": False, **(_listed(change, project, before) if change.questions else {}), "uncommitted": dirty[:MOST], "uncommitted_more": max(0, len(dirty) - MOST)}
    disk = _copies.behind(project, _copies.moved(project, None))
    if disk.old:
        return {**report, "not_installed": disk.old, "checks": []}
    report["gaps"] = [f"{file} names other versions than the environment here holds ({_wording.some(texts, 3)}). If the checks go by that file, install it and begin again"
                      for file, texts in disk.loose.items()]
    checks = [_run(root, command, timeout) for command in dict.fromkeys(commands)]
    _save(home, {"version": 2, "commit": head, "begun": _storage.now_iso(), "folder": root.relative_to(home).as_posix(), "packages": sign, "timeout": timeout, "checks": checks})
    passing = [row for row in checks if row["outcome"] == "passed"]
    return {**report, "success": bool(passing), "checks": [_shown(row, "passes" if row in passing else "fails now, before the step") for row in checks]}


def _shown(row: dict[str, Any], result: str) -> dict[str, Any]:
    """A check as the report gives it: what it printed only where it failed."""
    failed = row["outcome"] != "passed"
    kept = {"command": row["command"], "result": result, "seconds": row["seconds"], "tests": row["tests"], "first": _output.first(row["signs"]), "said": row["said"] if failed else ""}
    return {key: value for key, value in kept.items() if value}


def _compared(before: dict[str, Any], now: dict[str, Any], word: str, why: str) -> dict[str, Any]:
    """The same after a step, with why it gets that word, and what it calls deprecated now and did not before."""
    new = [line for text, line in now["deprecated"].items() if text not in before["deprecated"]]
    return {**_shown(now, word), **({"why": why} if why else {}), **({"deprecated": new[:WARNINGS], "deprecated_more": max(0, len(new) - WARNINGS)} if new else {})}


def _weigh(before: dict[str, Any], now: dict[str, Any]) -> tuple[str, str]:
    """One word about a check, and what it rests on."""
    passed, counts = [run["outcome"] == "passed" for run in (before, now)], (before["tests"], now["tests"])
    then, today = (_run_counts.executed(tests) if tests else None for tests in counts)
    late = now["outcome"] == "timed_out" and before["outcome"] != "timed_out"
    over = " (it did not finish in time)" if late else ""
    if passed[0] and not passed[1]:
        return "broken", f"it passed before the step and fails now{over}"
    if then and today is not None and today < then:
        return "fewer tests" if passed[1] else "worse", f"it ran {_wording.plural(today, 'test')}, and {then} before the step"
    if passed[1]:
        gone = f"it does not say how many tests it ran, and before the step it ran {then}" if then and today is None else ""
        if not any(counts) and TESTS.search(now["command"]):
            gone = "it does not say how many tests it ran, so nobody can tell whether some are gone"
        return ("passes", gone) if passed[0] else ("mended", gone or "it failed before the step")
    if then and today is None or late:
        return "worse", (f"it ran {_wording.plural(then, 'test')} before the step, and now it ends before it can say how many" if then
                         else "it failed before the step, and now it does not even finish in time")
    if all(counts) and (failed := [tests["failed"] for tests in counts])[1] > failed[0]:
        return "worse", f"{_wording.plural(failed[0], 'test')} failed before the step, and {failed[1]} now"
    if how := _output.differs(before["signs"], now["signs"], cut=before["cut"] or now["cut"]):
        return "fails otherwise", f"it failed before the step too, but {how}"
    return "failed before", "it failed before the step too, so it says nothing about the step"


def end(root: Path, timeout: float | None = None) -> dict[str, Any]:
    """Run the same checks again and compare. What passed then becomes the start of the next step."""
    project = _projects.whole(root)
    home = project.root
    start = _saved(home)
    if not start:
        raise ValueError(f"No step has begun in {home}.{_elsewhere(project)} Before you change anything, run `packages step begin --check COMMAND`.")
    if timeout is not None and timeout <= 0:
        raise ValueError("Give a check more than 0 seconds.")
    root, head, limit = home / start["folder"], _provenance.commit_id(home, "HEAD"), timeout or start["timeout"]
    if start["commit"] and not (head and _provenance.is_ancestor(root, start["commit"], head)):
        raise ValueError(f"The step that began at {_day(start['begun'])} stands on commit {start['commit'][:12]}, which is not part of this branch. Go back to its branch, or begin a step here.")
    sign = _packages(project)
    if still := sign == start["packages"]:  # The commit of the step before this one is no move.
        change, before, commit = _changes.Change([], [], []), project, head or ""
    else:  # A step that was committed already is compared with the commit it began at.
        change, before, commit = _since(project, [head, start["commit"]], start["packages"])
    disk = _copies.behind(project, _copies.moved(project, before) if before else {}, before)
    disagree, unlike = _locked.disagreeing(project, before)
    left = _copies.left_over(project, before) if before and not disk.old else []
    report: dict[str, Any] = {
        "success": False, "began": {"at": _day(start["begun"]), "commit": commit[:12], "folder": str(root)}, "unchanged": still, "disagree": disagree, "not_installed": disk.old,
        "left_over": [{"file": row.lock.file, "packages": [f"{name} {version}" for name, version in row.packages.items()], "command": _managers.clear(project, row.lock, row.packages)}
                      for row in left if row.packages],
        **_listed(change, project, before), "gaps": [*change.open, *change.gaps, *unlike, *(_locked.exports(project, before) if before else [])]}
    if report["disagree"] or report["not_installed"] or report["left_over"]:
        return {**report, "checks": []}  # The checks would run with other packages than the lockfile names.
    report["gaps"] += [f"{file} names other versions than the checks ran with ({_wording.some(texts, 3)}), so they say nothing about those" for file, texts in disk.loose.items()]
    report["gaps"] += [f"{row.lock.file} no longer holds {_wording.some([f'{name} {version}' for name, version in row.wanted.items()], 4)}, which the disk still has and something may need, "
                       "so the checks may pass only because of that" for row in left if row.wanted]
    if any(row.version and not row.local for row in change.questions) and not disk.seen:
        report["gaps"].append("no node_modules or virtual environment holds these packages here, so it is not known which versions the checks ran with")
    checks = [_run(root, row["command"], limit) for row in start["checks"]]
    pairs = [(*_weigh(before, now), now) for before, now in zip(start["checks"], checks, strict=True)]
    report["checks"] = [_compared(before, now, word, why) for before, (word, why, now) in zip(start["checks"], pairs, strict=True)]
    report["success"] = not any(word in BROKEN for word, _, _ in pairs) and any(word in ("passes", "mended") for word, _, _ in pairs)
    if report["success"]:
        _save(home, {**start, "commit": head, "begun": _storage.now_iso(), "packages": sign, "timeout": limit, "checks": checks})
    return report
