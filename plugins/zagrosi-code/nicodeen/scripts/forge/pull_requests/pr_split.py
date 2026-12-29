"""Check a large branch that was split into steps: nothing is lost, and each step works without the later ones.

The branches are merged and tested in a disposable checkout, so no branch, file or setting of the project changes. Whether it is
a good split is for a person to say.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterator
from functools import cmp_to_key
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
from typing import Any

from ..changes import changed_file as _changed_file
from ..changes import integrity as _integrity
from ..changes import path_kinds as _path_kinds
from ..changes import provenance as _provenance
from ..changes import whose_files as _whose_files
from ..checks import run_counts as _run_counts
from ..core import child_process as _child_process
from ..core import git_files as _git_files
from ..core import output as _output
from ..core import recognize_tests as _recognize_tests
from ..core import redaction as _redaction
from ..core import tool_files as _tool_files
from ..core import wording as _wording
from ..testing import mutation_stryker as _mutation_stryker
from ..testing import project_copy as _project_copy
from ..testing import sealed as _sealed
from . import pr_ready as _pr_ready
from . import rehearsal as _rehearsal

SHOWN = 20
REWRITTEN = 5  # Lines of one step that a later one may change before a reviewer has read them for nothing.
MOVED = 10  # Lines that may change in a file while it moves.
TAIL = 1500  # Characters of a failing check's output.
TEST_WORDS = re.compile(r"(?i:(?:^|[._-])(?:tests?|spec|e2e)(?=$|[._-]))|(?<=[a-z0-9])(?:Tests?|Spec)$")
COMMON = {"", "app", "index", "init", "layout", "lib", "main", "mod", "page", "route"}  # Names that many folders hold.
PLACES = frozenset("__tests__ app e2e java kotlin lib main spec specs src test tests".split())  # Folders that don't say what of.
# Where a Python imports from. An editable install adds a folder to its path or, with setuptools, a finder that knows each package.
IMPORTS = """import os, sys
for finder in sys.meta_path:
    sys.path += map(os.path.dirname, getattr(sys.modules.get(getattr(finder, "__module__", "")), "MAPPING", {}).values())
print(*sys.path, sep="\\n")"""
PACKAGES = re.compile(_path_kinds.RISKS["dependencies"] + r"|(?:^|/)(?:package-lock\.json|[\w-]+\.lock|[\w-]+-lock\.yaml|go\.sum)$")


def _start(root: Path, into: str, tips: dict[str, str]) -> str:
    """The newest commit of the base that the whole or a step holds, so that later work on the base counts for none of them."""
    starts = []
    for name, tip in tips.items():
        common = (_provenance.git(root, "merge-base", into, tip, check=False) or "").strip()
        if not common:
            raise ValueError(f"{name} shares no history with the base.")
        starts.append(common)
    return max(starts, key=cmp_to_key(lambda one, other: 0 if one == other else -1 if _provenance.is_ancestor(root, one, other) else 1))


def _read(checkout: Path, setup: dict[str, str], *args: str) -> str:
    """What Git says about the scratch checkout, however long it is."""
    return _integrity._checked(_integrity._git(checkout, *args, env=setup), f"{args[0]} the steps").stdout.decode("utf-8", "replace")


def _numbers(checkout: Path, setup: dict[str, str], before: str, after: str) -> list[dict[str, Any]]:
    """Each file that differs, with its lines added and removed and its earlier name."""
    fields = iter(_read(checkout, setup, "diff", "--numstat", "--ignore-submodules=none", "--find-renames", "-z", before, after, "--").split("\0"))
    rows = []
    for field in fields:
        if not field:
            continue
        added, removed, path = field.split("\t", 2)
        old = None
        if not path:
            old, path = next(fields), next(fields)
        rows.append({"path": path, "old": old, "added": int(added) if added != "-" else 0, "removed": int(removed) if removed != "-" else 0})
    return rows


def _subject(path: str) -> tuple[str, str]:
    """What a test file's name shares with that of the code it tests, and the folder where many folders use the name."""
    name = re.sub(r"[^a-z0-9]", "", TEST_WORDS.sub("", PurePosixPath(path).name.split(".", 1)[0]).lower())
    return name, PurePosixPath(path).parent.as_posix() if name in COMMON else ""


def _belongs(test: str, code: str) -> bool:
    """Whether a test can be that of a file with its name: each part of a project may have a models.py."""
    one, other = ({*PurePosixPath(path).parent.parts} - PLACES for path in (test, code))
    return one <= other or other <= one


def _rewritten(checkout: Path, setup: dict[str, str], chain: list[str], others: _whose_files.Others) -> list[tuple[int, dict[str, Any]]]:
    """Lines that one step writes and a later one replaces or removes. A line that only moved is not written again."""
    found = []
    for later in range(2, len(chain)):
        diff = _read(checkout, setup, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0", "--find-renames", "--src-prefix=a/",
                     "--dst-prefix=b/", chain[later - 1], chain[later], "--")
        for change in _integrity.parse_diff(diff):
            gone = {number for hunk in change.hunks for number, text in hunk.removed if re.search(r"\w", text)}
            name = change.old_path or change.path
            if len(gone) <= REWRITTEN or change.gitlink or name in others:
                continue
            blamed = _read(checkout, setup, "blame", "-l", "-s", "-C", f"{chain[0]}..{chain[later - 1]}", "--", name).split("\n")
            owners = Counter(line.split(" ", 1)[0] for number, line in enumerate(blamed, 1) if number in gone)
            found += [(earlier, {"kind": "rewritten", "path": name, "lines": owners[commit],
                                 "text": f"Step {later} changes or removes {owners[commit]} lines of {name} that this step writes. "
                                         "Write them here as they end up."})
                      for earlier, commit in enumerate(chain[1:later], 1) if owners[commit] > REWRITTEN]
    return found


def _leads(changes: list[list[dict[str, Any]]], others: _whose_files.Others) -> list[tuple[int, dict[str, Any]]]:
    """What makes a step harder to review than it has to be."""
    found: list[tuple[int, dict[str, Any]]] = []
    code: dict[tuple[str, str], dict[int, str]] = {}
    for index, rows in enumerate(changes, 1):
        size = sum(row["added"] + row["removed"] for row in rows if _path_kinds.kind(row["path"], others) == "code")
        if not rows:
            found.append((index, {"kind": "empty", "text": "It changes nothing."}))
        if size > _pr_ready.LARGE:
            found.append((index, {"kind": "large", "lines": size, "text": f"{size:,} changed lines of code: split it again, or say where to look first."}))
        for row in rows:
            count = row["added"] + row["removed"]
            if row["old"] and count > MOVED and _path_kinds.kind(row["path"], others) in ("code", "tests"):
                found.append((index, {"kind": "moved-and-changed", "path": row["path"], "lines": count,
                                      "text": f"{row['old']} becomes {row['path']} and changes {count} lines: move it in a step of its own."}))
            if _path_kinds.kind(row["path"], others) == "code" and row["added"]:
                code.setdefault(_subject(row["path"]), {})[index] = row["path"]
        for row in rows:
            path, homes = row["path"], {}
            if _recognize_tests.is_test_path(path) and row["added"] and PurePosixPath(path).suffix.lower() in _changed_file.HASH | _changed_file.SLASH:
                homes = {step: name for step, name in code.get(_subject(path), {}).items() if _belongs(path, name)}
            if index in homes:
                continue
            homes = {step: name for step, name in homes.items() if all(path != other["path"] for other in changes[step - 1])}
            if homes:  # A test that comes before its code holds down what was there: that is no lead.
                found.append((max(homes), {"kind": "test-apart", "path": path,
                                           "text": f"The test of {homes[max(homes)]}, {path}, comes only in step {index}: put them together."}))
    return found


def _editable(target: Path, argv: list[str], scratch: Path) -> set[str]:
    """Folders of the project that the Python of the check imports from: an editable install leads there, not to a step. Those
    of the scratch folder count too: a check that installs itself leads the project's Python there."""
    program = os.path.join(target, argv[0]) if os.path.dirname(argv[0]) else shutil.which(argv[0]) or ""
    places = {"", os.path.dirname(program), *(str(target / folder) for folder in (".venv/bin", ".venv/Scripts", "venv/bin", "venv/Scripts"))}
    folders = set()
    for python in {found for place in places for name in ("python", "python3") if (found := shutil.which(name, path=place or None))}:
        said = _child_process.execute([python, "-c", IMPORTS], target, env={"PYTHONPATH": "", "PYTHONIOENCODING": "utf-8"})["stdout"]
        folders |= {Path(os.path.realpath(line)) for line in said.splitlines() if os.path.isabs(line)}
    inside = {folder.relative_to(target).as_posix() for folder in folders if folder.is_relative_to(target) and os.path.isdir(folder)}
    return {folder for folder in inside if not _tool_files.is_tool_file(folder)} | {str(folder) for folder in folders if folder.is_relative_to(scratch)}


def _borrowed(target: Path, copy: Path, folders: set[str]) -> tuple[str, str] | None:
    """A module that a step imports and lacks, and the project's file that an editable install offers instead."""
    imported = set()
    for line in (_provenance.git(copy, "grep", "-hE", "^[[:space:]]*(from|import)[[:space:]]", "--", "*.py", check=False) or "").splitlines():
        verb, first, *more = re.findall(r"[\w.]+", line) + [""]
        for name in (first, *(f"{first}.{word}" if verb == "from" else word for word in more)):
            imported |= {name[:end.start()] for end in re.finditer(r"\.|$", name)}
    for folder in sorted(folders):
        for name in _git_files.git_names(target, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", folder):
            if not name.endswith(".py") or (copy / name).exists():
                continue
            above = [part for part in (*reversed(PurePosixPath(name).parents), PurePosixPath(name)) if PurePosixPath(folder) in part.parents]
            held = [part for part in above if (copy / part).exists()]
            lacks = above[len(held)].relative_to(folder)
            module = ".".join((lacks.parent if lacks.name == "__init__.py" else lacks.with_suffix("")).parts)
            if module in imported and not any((copy / part / "__init__.py").exists() for part in held):  # Else its own package comes first.
                return module, name
    return None


def _rewritten_by_check(copy: Path, setup: dict[str, str], commit: str) -> list[str]:
    """The files of the commit that the check changed, such as by formatting them, before it passed."""
    return [name for name in _read(copy, setup, "diff", "--name-only", "-z", commit, "--").split("\0") if name]


def _check(target: Path, checkout: Path, setup: dict[str, str], commit: str, name: str, argv: list[str], timeout: float,
           folders: set[str]) -> dict[str, Any]:
    """Run the check on one commit, in a checkout of its own with the packages that are installed in the project."""
    copy = checkout.parent / name / "target"
    copy.parent.mkdir()
    _rehearsal._git(checkout.parent, setup, "clone", "--shared", "--no-checkout", "--template=", "--", str(checkout), str(copy))
    _rehearsal._git(copy, setup, "remote", "remove", "origin")
    _rehearsal._git(copy, setup, "checkout", "--detach", commit)
    packages = [{"package": str(path.parent.relative_to(copy))} for path in sorted(copy.rglob("package.json"))]
    _mutation_stryker.link_packages(target, copy, packages)
    env, dropped, _ = _project_copy.clean_environment(copy, [], target)
    env.pop("VIRTUAL_ENV", None)  # uv would install there.
    env["PYTHONPATH"] = os.pathsep.join([env["PYTHONPATH"], *(str(copy / folder) for folder in sorted(folders))])
    ran = _child_process.execute(_project_copy.command_in_copy(argv, copy, target), copy, timeout=timeout, env=env, inherit_env=False,
                                 output_limit=_run_counts.LIMIT)
    cut = ran.get("stdout_truncated") or ran.get("stderr_truncated")
    tests = None if cut else _run_counts.read(ran["stdout"], ran["stderr"], root=copy)  # What is cut off may name tests that ran.
    nothing = _run_counts.problem(tests) if _project_copy.passed(ran) else None
    changed = _rewritten_by_check(copy, setup, commit) if _project_copy.passed(ran) and not nothing else []
    if changed:
        nothing = f"the check changed {', '.join(changed[:3])} before it passed"
    passed = _project_copy.passed(ran) and not nothing
    result = {"passed": passed, "exit_code": ran["returncode"], "timed_out": ran["timed_out"], "seconds": ran["seconds"], "tests": tests}
    if passed:
        return result | ({"borrowed": borrowed} if folders and (borrowed := _borrowed(target, copy, folders)) else {})
    said = (ran["stdout"] + ran["stderr"]).strip()
    return result | {"output": _redaction.redact(said[-TAIL:], cut=len(said) > TAIL), **({"problem": nothing} if nothing else {}),
                     **({"changed": changed[:SHOWN]} if changed else {}), **({"dropped_env": dropped} if dropped else {})}


def check(root: Path, whole: str, steps: list[str], base: str | None, argv: list[str], timeout: float) -> dict[str, Any]:
    if len({whole, *steps}) != len(steps) + 1:
        raise ValueError("Name the whole branch once and each step once, in the order they land.")
    into = base or re.sub(r"^refs/(?:heads|remotes)/", "", _git_files.first_ref(root, _git_files.DEFAULT_REFS) or "")
    if not into:
        raise ValueError("Say with --base which branch they go into.")
    tips = {name: _provenance.commit_id(root, f"refs/heads/{name}") or _provenance.commit_id(root, name) or "" for name in (into, whole, *steps)}
    if missing := [name for name, tip in tips.items() if not tip]:
        raise ValueError(f"{', '.join(missing)} names no commit here.")
    start = _start(root, tips[into], {name: tips[name] for name in (whole, *steps)})
    if _provenance.is_ancestor(root, tips[whole], start):
        raise ValueError(f"{into} already holds all of {whole}.")
    report: dict[str, Any] = {"success": False, "whole": {"name": whole, "commit": tips[whole]}, "base": {"name": into, "commit": start},
                              "steps": [], "findings": []}
    findings = report["findings"]
    dirty = [entry[3:] for entry in (_provenance.git(root, "status", "--porcelain", "--no-renames", "-z") or "").split("\0") if entry]
    if dirty and _provenance.commit_id(root, "HEAD") == tips[whole]:
        report["uncommitted"] = dirty[:SHOWN]
    with _rehearsal.scratch(root, dict(os.environ)) as (checkout, setup):
        def git(*args: str) -> str:
            return _rehearsal._git(checkout, setup, *args)

        git("checkout", "--detach", start)
        if conflicts := _rehearsal.merge(checkout, setup, tips[whole]):
            raise ValueError(f"{whole} conflicts with the {into} that the steps start from, in {', '.join(conflicts[:5])}. "
                             f"Start them from {git('merge-base', start, tips[whole])[:12]}, or merge {into} into {whole} first.")
        wanted = git("rev-parse", "HEAD^{tree}")
        git("checkout", "--detach", start)
        chain, heads, changes = [start], [], []
        for index, name in enumerate(steps, 1):
            count = int(git("rev-list", "--count", tips[name], "--not", start, *(tips[earlier] for earlier in steps[:index - 1])))
            row: dict[str, Any] = {"step": index, "name": name, "commit": tips[name], "commits": count}
            report["steps"].append(row)
            if conflicts := _rehearsal.merge(checkout, setup, tips[name]):
                row["conflicts"] = conflicts
                findings.append({"kind": "conflict", "step": index,
                                 "text": f"Step {index}, {name}, conflicts with what comes before it in {', '.join(conflicts[:5])}."})
                return report | {"next_action": f"Start {name} from {steps[index - 2] if index > 1 else into}, so that it holds what comes before it, "
                                                "then run this again."}
            heads.append(git("rev-parse", "HEAD"))
            chain.append(git("commit-tree", "HEAD^{tree}", "-p", chain[-1], "-m", name))  # One commit per step, so blame names steps.
            changes.append(_numbers(checkout, setup, chain[-2], chain[-1]))
            row |= {"files": len(changes[-1]), "lines": sum(change["added"] + change["removed"] for change in changes[-1]), "look_at": []}
        def project_paths() -> Iterator[str]:
            # A repository listing can exceed the rehearsal command's diagnostic output limit.
            yield from _read(checkout, setup, "ls-files", "-z").split("\0")
            for rows in changes:
                for row in rows:
                    if row["old"]:
                        yield row["old"]
                    yield row["path"]

        others = _whose_files.Others(project_paths())
        for index, lead in [*_leads(changes, others), *_rewritten(checkout, setup, chain, others)]:
            report["steps"][index - 1]["look_at"].append(lead)
        ends = git("rev-parse", "HEAD^{tree}")
        report["same"] = ends == wanted
        if ends != wanted:
            differs = _numbers(checkout, setup, ends, wanted)
            report["differs"] = [{"path": item["path"], "missing": item["added"], "extra": item["removed"]} for item in differs[:SHOWN]]
            findings.append({"kind": "not-the-same", "text": f"The steps don't end in what {whole} holds: {_wording.plural(len(differs), 'file')} differ"
                                                              f"{'s' if len(differs) == 1 else ''}."})
            return report | {"differing": len(differs),
                             "next_action": "Put what is missing into the step it belongs to, take out what is extra, then run this again."}
        failed = _run_checks(root, checkout, setup, report, heads, start, argv, timeout) if argv else None
    if failed:
        return report | {"next_action": failed}
    return report | {"success": True, "next_action": "Show the steps to the user. Push or open pull requests only after a yes." if argv else
                     "Add -- and the test command, to see whether each step works without the later ones."}


def _run_checks(root: Path, checkout: Path, setup: dict[str, str], report: dict[str, Any], heads: list[str], start: str, argv: list[str],
                timeout: float) -> str | None:
    """Run the check on every step, and say what to do about the first that it doesn't prove."""
    report["command"] = argv
    rows, findings, folders = report["steps"], report["findings"], _editable(root, argv, checkout.parent)
    lists = [{row["path"] for row in _numbers(checkout, setup, head, heads[-1]) if PACKAGES.search(row["path"])} for head in heads]
    for row, head, other in zip(rows, heads, lists, strict=True):
        row["check"] = _check(root, checkout, setup, head, f"step-{row['step']}", argv, timeout, folders)
        if other:
            row["look_at"].append({"kind": "packages", "text": f"A later step changes {', '.join(sorted(other)[:3])}, and this check started with the "
                                                               "packages that are installed now."})
        if borrowed := row["check"].pop("borrowed", None):
            row["look_at"].append({"kind": "borrowed", "path": borrowed[1],
                                   "text": f"It imports {borrowed[0]}, which it lacks. The check may have used {borrowed[1]} of the project: the Python "
                                           "environment has an editable install that leads there."})
    if _editable(root, argv, checkout.parent) != folders:
        findings.append({"kind": "installed", "text": "The check installed its temporary copy into the Python environment of the project."})
        return f"{findings[-1]['text']} Install the project there, such as with pip install -e ., and leave the installing out of the check."
    bad = [row for row in rows if not row["check"]["passed"]]
    if not bad:
        borrowing = [row for row in rows if any(lead["kind"] == "borrowed" for lead in row["look_at"])]
        findings += [{"kind": "step-unproved", "step": row["step"], "text": f"Step {row['step']}, {row['name']}, may pass only with a later one's code."}
                     for row in borrowing]
        return ("Run this again with a check in an environment of its own, such as uv run pytest, where the project isn't installed." if borrowing
                else None)
    findings += [{"kind": "step-fails", "step": row["step"], "text": f"Step {row['step']}, {row['name']}, doesn't pass on its own."} for row in bad]
    first = bad[0]["step"]
    if bad[0]["check"]["timed_out"]:
        return f"Step {first} needs more than {_wording.plural(timeout, 'second')}: give it more with --timeout, or choose a faster check."
    if changed := bad[0]["check"].get("changed"):
        return (f"Step {first} passes only with what the check changed in {', '.join(changed[:3])}: put that into the step, or leave the changing "
                "out of the check. Then run this again.")
    if first == 1:
        report["before"] = _check(root, checkout, setup, start, "before", argv, timeout, folders)
        if not report["before"]["passed"]:
            return "The check fails before the first step too. Choose one that passes there."
    if first == len(heads):
        return f"The last step fails, and it is the same as {report['whole']['name']}: mend that branch first, or choose another check."
    return f"Give step {first} what it needs from a later one, or join it with step {first + 1}. Then run this again."


def _text(report: dict[str, Any]) -> list[str]:
    if "steps" not in report:
        return [report["error"]]
    command = shlex.join(report.get("command", []))
    lines = [f"{report['whole']['name']} ({report['whole']['commit'][:12]}) in {_wording.plural(len(report['steps']), 'step')}, "
             f"from {report['base']['name']} at {report['base']['commit'][:12]}"]
    for row in report["steps"]:
        if "conflicts" in row:
            lines.append(f"{row['step']}. {row['name']} · conflicts in {', '.join(row['conflicts'][:5])}")
            continue
        ran = row.get("check")
        said = [row["name"], _wording.plural(row["commits"], "commit"), _wording.plural(row["files"], "file"), _wording.plural(row["lines"], "changed line")]
        if ran:
            count = f", {_wording.plural(_run_counts.executed(ran['tests']), 'test')}" if ran["tests"] else ""
            why = ran.get("problem") or ("time was up" if ran["timed_out"] else f"exit {ran['exit_code']}")
            said.append(f"passes{count}, {ran['seconds']:.1f} s" if ran["passed"] else f"FAILS ({why})")
        lines.append(f"{row['step']}. {' · '.join(said)}")
        lines += [f"     {lead['text']}" for lead in row["look_at"]]
        if ran and not ran["passed"]:
            lines += [f"     | {line}" for line in ran["output"].splitlines()[-12:]]
    if report.get("same"):
        lines += ["", f"Nothing is lost: the steps end in exactly what {report['whole']['name']} holds."]
    elif "differs" in report:
        lines += ["", report["findings"][-1]["text"], *(f"  {item['path']}: {_difference(item)}" for item in report["differs"])]
        if report["differing"] > len(report["differs"]):
            lines.append(f"  and {report['differing'] - len(report['differs'])} more")
    if command:
        lines.append(f"Check on each step: {command}")
    if report.get("uncommitted"):
        lines.append(f"Not committed, so in no step: {', '.join(report['uncommitted'][:5])}")
    return [*lines, f"Next: {report['next_action']}"]


def _difference(item: dict[str, Any]) -> str:
    said = [f"{_wording.plural(item['missing'], 'line')} in no step"] * bool(item["missing"])
    said += [f"{_wording.plural(item['extra'], 'line')} that the branch doesn't have"] * bool(item["extra"])
    return ", ".join(said) or "its bytes or its mode differ"


def run(args: argparse.Namespace) -> int:
    try:
        argv = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
        if not all(argv) or not 0 < args.timeout <= 86400:
            raise ValueError("Pass the check after --, such as -- npm test, and a --timeout from 1 to 86400 seconds.")
        root = _provenance.repo_root(Path(args.target_dir).resolve())
        report = check(root, args.whole, args.steps, args.base, argv, args.timeout)
    except (OSError, ValueError, _integrity.IntegrityError, _sealed.SealError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1, text=_text)
    return _output.print_json(report, 0 if report["success"] else 1, text=_text)
