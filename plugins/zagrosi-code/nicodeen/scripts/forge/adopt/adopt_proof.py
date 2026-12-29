"""Show that tests notice when the code behind an adopted requirement breaks: `adopt prove`.

It runs them in a copy, as the code is and then with one small mistake at a time, and keeps with each requirement what
its own tests noticed. A run that is cut off goes on from there."""

from __future__ import annotations

from collections import Counter
import math
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import time
from typing import Any

from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..checks import run_counts as _run_counts
from ..core import output as _output
from ..core import policy as _policy
from ..core import redaction as _redaction
from ..core import storage as _storage
from ..core import wording as _wording
from ..security import project_code as _project_code
from ..testing import mutation_gaps as _gaps
from ..testing import mutation_workspace as _mutation_workspace
from ..testing import project_copy as _project_copy
from ..testing import sealed as _sealed
from . import adopt_check as _check
from . import adopt_mistakes as _mistakes
from . import adopt_ways as _ways
from . import adopted as _adopted
from . import code_places as _places
from . import failed_tests as _failed_tests
from . import observed as _observed
from .adopt_mistakes import Late, Prover, Verdict
from .adopted import Product
from .failed_tests import Failed, Finder
from .observed import Area, Behavior

TROUBLE = (OSError, ValueError, subprocess.SubprocessError, _integrity.IntegrityError)  # What keeps a copy from being made or read.
TESTS = "{tests}"  # Stands in a command for the files of the tests that one requirement cites.
UNFILED = {".rs": "cargo", ".java": "Maven or Gradle", ".kt": "Gradle", ".scala": "sbt", ".cs": "dotnet", ".swift": "swift"}  # Runners that take no file.
NO_TEST = "no test is named."
STOPPED = 124  # The exit code of a run that was stopped for its time.
AS_THEY_ARE = {"tests-fail-already": "failing", "other-tests-fail": "untried", "no-tests-ran": "not-run", "tests-unstable": "unstable"}  # What is wrong with tests before any code breaks.
SLOW = ("The first run of the tests, which also builds whatever the copy lacks, took more than the {budget:g} seconds there were. Run it in the background with --budget {more:g}, "
        "or name only the tests of this area.")


def _finder(files: _places.Files, target: Path, area: Area, argv: list[str]) -> Finder:
    def tests() -> list[str]:
        sources = _project_code.Sources(target)
        cited = (_places.split(one)[0] for behavior in area.behaviors.values() for one in behavior.proof)
        return list(dict.fromkeys([*sources.tests, *(name for name, text in sources.code.items() if name.endswith(".rs") and "#[test]" in text), *cited]))

    return Finder(files, tests, argv)


def _files(behavior: Behavior, argv: list[str]) -> tuple[str, ...]:
    """What stands for `{tests}` when this requirement is proven: the files of its tests or, for Go, their packages and,
    for Django's own runner, their modules."""
    files = list(dict.fromkeys(PurePosixPath(_places.split(cited)[0]) for cited in behavior.proof))
    if not files:
        raise ValueError(f"{behavior.id} names no test, and {TESTS} stands for those.")
    if runner := next((UNFILED[suffix] for file in files if (suffix := file.suffix.lower()) in UNFILED), ""):
        raise ValueError(f"{TESTS} stands for files, which {runner} doesn't take: name the tests in the command.")
    manage = next((path for word in argv if (path := PurePosixPath(word)).name == "manage.py"), None)
    if manage:
        return tuple(".".join((file.relative_to(manage.parent) if file.is_relative_to(manage.parent) else file).with_suffix("").parts) for file in files)
    return tuple(dict.fromkeys(f"./{file.parent}".removesuffix("/.") if file.suffix == ".go" else str(file) for file in files))


def _filled(argv: list[str], files: tuple[str, ...]) -> list[str]:
    """The command with these files in place of `{tests}`, also where that stands within a word, such as a script for `sh -c`."""
    return [part for word in argv for part in (files if word == TESTS else [word.replace(TESTS, shlex.join(files))])]


def _exits(argv: list[str], code: int) -> str:
    return f"{shlex.join(argv)} {'took too long' if code == STOPPED else f'exits {code}'} on the code as it is"


def _due(area: Area, saved: dict[str, Any], files: _places.Files, product: Product, history: _adopted.History | None, asked: list[str], only: list[str] | None) -> tuple[list[str], dict[str, str]]:
    """The requirements to prove, and why the others are not. Whoever asks for one has checked its sentence; `only` just
    leaves the others out."""
    due, left = [], {}
    for own, (state, moved) in _observed.states(area, saved, files, product.said).items():
        if asked and own not in asked or only is not None and own not in only:
            continue
        behavior = area.behaviors[own]
        wanted = asked or only is not None or state.state == "pending" or state.rerun
        if problem := _observed.wording(own, product.said.get(own), product.brief):
            left[own] = problem
        elif not behavior.code:
            left[own] = "no code is cited."
        elif wanted and (strayed := _adopted.strayed(history if asked else None, state, moved, saved["requirements"].get(own), behavior.code)):
            left[own] = f"{'; '.join(strayed)}; correct the spec."
        elif problem := _observed.misplaced(files, behavior):
            left[own] = problem
        elif asked:
            due.append(own)
        elif state.state == "stale" and not state.rerun:
            left[own] = "the code or the sentence changed. Read what changed, then name with --req what still holds."
        elif not behavior.proof:
            left[own] = NO_TEST
        elif wanted:
            due.append(own)
        elif state.state == "partly-proven":
            left[own] = "nothing changed since the tests last ran. --req runs them all the same."
    return due, left


class _Record:
    """The saved record of an area, as one test command changes it. What each requirement came to is written at once, so
    that a run that is cut off goes on from there."""

    def __init__(self, target: Path, area: Area, argv: list[str], keep: list[str], tries: int) -> None:
        self.target, self.area, self.argv, self.keep, self.tries = target, area, argv, keep, tries
        self.kept = _adopted.kept(target)
        self.each = any(TESTS in word for word in argv)  # Whether each requirement has a run of its own tests.

    def load(self) -> dict[str, Any]:
        return _observed.load(self.area.folder)

    def _proven(self, saved: dict[str, Any], names: list[str]) -> list[str]:
        """The requirements that this command has proven and that a run for these ones speaks for."""
        return [own for own, held in saved["requirements"].items() if own in self.area.behaviors and held.get("proof", {}).get("argv") == self.argv and (not self.each or own in names)]

    def fails(self, finder: Finder, names: list[str], code: int, failed: list[Failed]) -> list[str]:
        """Mark the requirements whose tests fail now: those that these ones are or, where the output names none, all that
        this command has proven. They read so until their code or tests change or the command passes."""
        with _adopted.locked(self.target, self.area.folder.name):
            saved, files = self.load(), _places.Files(self.target)
            proven = self._proven(saved, names)
            failing = [own for own in self.area.behaviors if own in saved["requirements"] and (own in proven or own in names)
                       and any(finder.among(failed, cited) for cited in self.area.behaviors[own].proof)] if failed else proven
            for own in failing:
                saved["requirements"][own]["failed"] = {"why": _exits(self.argv, code), "met": _observed.met(files, self.area.behaviors[own]), "at": _storage.now_iso()}
            if failing:
                _observed.save(self.area.folder, self.target, saved)
        return failing

    def passes(self, names: list[str]) -> list[str]:
        """Take back that this command fails, and say for which requirements."""
        with _adopted.locked(self.target, self.area.folder.name):
            saved = self.load()
            failed = [own for own in dict.fromkeys([*self._proven(saved, names), *names]) if saved["requirements"].get(own, {}).pop("failed", None)]
            if failed:
                _observed.save(self.area.folder, self.target, saved)
        return failed

    def judge(self, prover: Prover, own: str, sentence: str) -> dict[str, Any]:
        """Prove one requirement, keep what its tests noticed, and tell it."""
        behavior, files, before = self.area.behaviors[own], prover.files, self.load()["requirements"].get(own, {})
        tries = max(self.tries, before.get("proof", {}).get("each", 0))  # Fewer than last time could miss what was found then.
        try:
            held = _observed.bound(files, behavior, sentence, self.kept.of(behavior.code), before)
            tests = _observed.placed(files, behavior.proof)
            verdict = prover.judge(behavior, tries)
        except _sealed.SealError:
            raise
        except ValueError as error:
            verdict = Verdict("unclear", [str(error)])
        counts = {"tried": verdict.tried, "noticed": len(verdict.noticed), "possible": verdict.possible}
        row = {"title": behavior.title, **counts}
        if verdict.problem:
            return {**row, "state": verdict.problem, "why": verdict.why}
        proof = {"argv": self.argv, **({"keep_env": self.keep} if self.keep else {}), "each": tries, "tests": tests, "breaks": [list(one) for one in behavior.breaks], "why": verdict.why, **counts,
                 "unnoticed": list(verdict.unnoticed), "commit": self.kept.of(behavior.proof), "at": _storage.now_iso()}
        held.pop("failed", None)
        with _adopted.locked(self.target, self.area.folder.name):
            saved = self.load()
            saved["requirements"][own] = {**held, **({"proof": proof} if behavior.proof else {})}
            _observed.save(self.area.folder, self.target, saved)
        state, why = _observed.outcome(files, behavior, held["code"], proof)
        gaps = [one for one in verdict.unnoticed if (one["code"], one["made"]) not in behavior.gaps]
        others = [bool(one["by"]) for one in gaps if "by" in one and "cut" not in one]
        return {**row, "state": state, "why": why, "named": verdict.named, "untried": verdict.untried, "accepted": len(verdict.unnoticed) - len(gaps), "others_notice": any(others),
                "unnamed": not all(others), "cut": any("cut" in one for one in gaps), "noticed_lines": _observed.told(files, behavior, held["code"], verdict.noticed), **({"failed_with": verdict.tail} if verdict.tail else {})}


def _lacking(target: Path, copy: Path, said: str) -> list[str]:
    """The folders that the copy lacks because Git ignores them, though the output of the tests names them."""
    if not _adopted.in_git(target):
        return []
    ignored = (_provenance.git(target, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory", "--", ".", check=False, unread=[]) or "").split("\0")
    printed = said.replace(f"{copy}/", " ")
    named = [name for name in ignored if name.endswith("/") and not (copy / name).exists()
             and re.search(rf"(?<![\w./-])(?:\.{{0,2}}/)*(?:{re.escape(name)}|{re.escape(PurePosixPath(name).name)}/)", printed)]
    return [f"The output names {name.rstrip('/')}, which Git ignores and the copy lacks: have the command make it first." for name in named
            if not any(other != name and other.startswith(name) for other in named)][:3]


def _begin(prover: Prover, record: _Record, names: list[str], budget: float, limits: str) -> None:
    """The first run of the tests, on the code as it is."""
    tests, finder = prover.tests, prover.finder
    try:
        tests.begin(budget, prover.about, limits)
    except _sealed.SealError as error:
        streams = [tests.last[name] for name in ("stdout", "stderr")]
        printed, failed = "\n".join(streams), _failed_tests.read(*streams)
        if error.code == "tests-too-slow":
            raise _sealed.SealError(error.code, SLOW.format(budget=budget, more=max(1800, round(budget * 10, -2))), **error.details) from None
        if not failed and not _mistakes.UNBUILT.search(printed) and _run_counts.problem(_run_counts.read(*streams, root=prover.workspace.copy)):
            raise _sealed.SealError("no-tests-ran", f"{shlex.join(finder.argv)} runs no test. Cite the file whose tests run, or give another command.", **error.details) from None
        if error.code == "tests-fail-already":
            error.details["failing"] = record.fails(finder, names, error.details["exit_code"], failed)
            error.details["copy_notes"] = [*error.details.get("copy_notes", []), *_lacking(record.target, prover.workspace.copy, printed)]
            blamed = [own for own in names if any(finder.among(failed, cited) for cited in record.area.behaviors[own].proof)]
            if failed and not finder.unread(failed) and not blamed:
                others = list(dict.fromkeys(_redaction.redact(test.id)[:_mistakes.CODE] for test in failed))
                raise _sealed.SealError("other-tests-fail", f"{_exits(finder.argv, error.details['exit_code'])}: {_observed.who(others)}. Leave out what fails, or mend it.", **error.details) from None
            error.details["blamed"] = blamed
        raise


def prove(target: Path, given: str | None, name: str | None, asked: list[str], argv: list[str], budget: float, keep: list[str], only: list[str] | None = None,
          tries: int = _mistakes.EACH) -> dict[str, Any]:
    started = time.monotonic()
    product = _adopted.read(target, given)
    target, area = product.target, _adopted.area(product, name, asked)
    _check.guard(product, area.folder.name)
    record = _Record(target, area, argv, keep, tries)

    git = _adopted.in_git(target)
    history = _adopted.History(target) if git else None

    def waiting_in(files: _places.Files) -> tuple[list[str], dict[str, str]]:
        return _due(area, record.load(), files, product, history, asked, only)

    waiting, left = waiting_in(_places.Files(target))
    rows: dict[str, dict[str, Any]] = {}
    report: dict[str, Any] = {"success": True, "area": area.folder.name, "command": argv, "requirements": rows, "left": left, "hints": []}
    if not waiting:
        return {**report, "next_action": _next(rows, left)}
    groups: dict[tuple[str, ...], list[str]] = {}
    for own in waiting:
        groups.setdefault(_files(area.behaviors[own], argv) if record.each else (), []).append(own)
    limits = _project_copy.COPY_LIMITS if git else _mutation_workspace.LIMITS
    begun, usual = 0.0, 0.0  # When the first requirement had its turn, and the seconds that a run takes.
    with _gaps._copied(target, argv, keep, git) as (workspace, command, env, about):
        copying = time.monotonic() - started
        files = _places.Files(workspace.copy)  # What is saved is what the tests met.
        for tested, names in groups.items():
            tests = _gaps._Tests(workspace, _filled(command, tested), env, started + budget, copying + _gaps.SPARE)
            prover = Prover(workspace, tests, about, files, _finder(files, target, area, _filled(argv, tested)))
            if rows:
                if tests.left() < usual * _gaps.ROOM:
                    break
                workspace.restore()
            elif tests.left() <= 0:
                raise _sealed.SealError("copy-too-slow", f"Copying the project took {copying:.0f} of the {budget:g} seconds there were. Give more time with --budget.", **about)
            try:
                _begin(prover, record, names, budget, limits)
                if again := record.passes(names):  # Its proof stands, unless its code changed, which only a reader can vouch for.
                    still, left = waiting_in(files)
                    report |= {"passing_again": [*report.get("passing_again", []), *again], "left": report["left"] | left}
                    waiting = [own for own in waiting if own not in names or own in still]
                if due := [own for own in names if own in waiting]:
                    file = _places.split(area.behaviors[due[0]].code[0])[0]
                    tests.settle(file, prover.source(file), about)
                begun = begun or time.monotonic()
                for own in due:
                    rows[own] = record.judge(prover, own, product.said[own])
                    waiting.remove(own)
            except Late:
                break
            except _sealed.SealError as error:
                if error.code == "tests-too-slow" and rows:
                    break  # The others left it too little time.
                if not record.each or error.code not in AS_THEY_ARE:
                    raise
                told = error.code in ("other-tests-fail", "no-tests-ran")  # These errors name the command.
                blamed = error.details.get("blamed")
                for own in [own for own in names if own in waiting]:  # The others have tests of their own.
                    spared = bool(blamed) and own not in blamed
                    why = str(error) if told else f"{_exits(_filled(argv, tested), error.details['exit_code'])}{': a test of ' + ', '.join(blamed) + ' fails, and none of its own' if spared else ''}"
                    rows[own] = {"title": area.behaviors[own].title, "tried": 0, "noticed": 0, "state": "untried" if spared else AS_THEY_ARE[error.code], "why": [why], "failed_with": _tail(error.details)}
                    waiting.remove(own)
                report |= {"success": False, "hints": list(dict.fromkeys([*report["hints"], *([] if told else [str(error)]), *error.details.get("copy_notes", [])]))}
            finally:
                usual = max(usual, tests.usual)
    if any(row["state"] in _observed.RAN for row in rows.values()):
        _check.protect(product.folder, target, area.folder.name, _ways.find(target)[1], [own for own in asked if own in rows])
    ended = time.monotonic()
    each = (ended - begun) / len(rows) if rows else (tries + 2) * usual
    needed = max(100 * math.ceil(1.5 * ((begun or ended) - started + each * len(waiting)) / 100),  # The copy and its first build again, and room for slower ones.
                 budget if rows else 2 * budget)  # Nothing came of this much.
    said = _next(rows, report["left"]) if not waiting else \
        f"The time was up; one run of these tests takes {usual:.1f} seconds. Run it again in the background with --budget {needed:g}, and it goes on with {', '.join(waiting)}."
    return {**report, **about, "waiting": waiting, "seconds": round(ended - started, 1), "each_run": round(usual, 1), "next_action": said}


def _next(rows: dict[str, dict[str, Any]], left: dict[str, str]) -> str:
    """What to do about what these requirements came to, and about those that were left out."""
    if any(row["state"] not in _observed.RAN for row in rows.values()):
        return "Put right what the lines above say, then prove those again."
    if not (open_ := [own for own, row in rows.items() if row["state"] != "verified"]):
        rest = "adopt check says what comes next." if not left else "write or name a test for what has none, the riskiest first, then prove it." if set(left.values()) == {NO_TEST} else \
            "put right what the lines above say, then prove them."
        return f"Commit the list with its records. Then {rest}" if rows else f"{rest[0].upper()}{rest[1:]}" if left else "Nothing here waits for a proof."
    if cut := [own for own in open_ if rows[own]["cut"]]:
        return f"Give a command that goes on after a test fails, as cargo test --no-fail-fast does and others without --bail or -x, and prove {', '.join(cut)} again."
    if unnamed := [own for own in open_ if rows[own]["unnamed"]]:
        return f"Give a command that runs only the tests that {', '.join(unnamed)} cites, so that it is clear which one fails, and prove it again."
    named = any(rows[own]["others_notice"] for own in open_)
    return (f"For {', '.join(open_)}: {'add the test that a line names to the proof if it is about the sentence, ' if named else ''}write a test for each {'other ' if named else ''}line that the "
            "sentence is about, and prove it again. A line that can do no harm goes into its entry with the reason, as in - Gap: `old line` -> `new line`: nobody can see the difference.")


def _tail(payload: dict[str, Any]) -> str:
    """The end of what a run printed, only where it names a test that failed if one of the two streams does."""
    streams = [payload.get(f"{name}_tail", "") for name in ("stdout", "stderr")]
    return "".join([one for one in streams if _failed_tests.read(one)] or streams).strip()


def _headline(own: str, row: dict[str, Any]) -> str:
    said = f"{own} {row['title']}: {row['state']}"
    if not row["tried"]:
        return said
    said += f", its tests noticed {row['noticed']} of {_wording.plural(row['tried'], 'mistake')}"
    besides = [*([f"{row['possible']} possible"] if row["possible"] > row["tried"] else []), *(["from its Break lines"] if row.get("named") == row["tried"] else []),
               *([f"{_wording.plural(row['accepted'], 'gap')} accepted"] if row.get("accepted") else []), *([f"{_wording.plural(row['untried'], 'place')} not tried"] if row.get("untried") else [])]
    return f"{said} ({', '.join(besides)})" if besides else said


def text(payload: dict[str, Any]) -> list[str]:
    """Readable `adopt prove` output."""
    states, waiting = Counter(row["state"] for row in payload.get("requirements", {}).values()), payload.get("waiting", [])
    status = _wording.plain_status(False) if not payload["success"] else "UNFINISHED" if waiting else "GAPS" if states.keys() - {"verified"} or payload.get("left") and not states else _wording.plain_status(True)
    counts = ", ".join([f"{count} {state}" for state, count in states.most_common()] + ([f"{len(waiting)} not tried yet"] if waiting else []))
    lines = [f"{_policy.PRODUCT} ADOPT PROVE", f"Status: {status}" + (f": {counts}" if counts else "")]
    if "error" in payload:
        tail = _tail(payload).expandtabs(4).splitlines()[-20:]
        failing = [f"Failing now: {', '.join(payload['failing'])}"] if payload.get("failing") else []
        return _wording.printable_lines([*lines, payload["error"], *failing, *payload.get("copy_notes", []), *(["", *tail] if tail else [])])
    if payload.get("passing_again"):
        lines.append(f"Passing again: {', '.join(payload['passing_again'])}")
    for own, row in payload["requirements"].items():
        lines += [_headline(own, row), *(f"  {why}" for why in row["why"]), *(f"    {line}" for line in row.get("failed_with", "").expandtabs(4).splitlines()[-12:])]
    for why in dict.fromkeys(payload["left"].values()):
        lines.append(f"{', '.join(own for own, reason in payload['left'].items() if reason == why)}: left out, {why}")
    return _wording.printable_lines([*lines, *payload["hints"], f"Next: {payload['next_action']}"])


def run(args: Any) -> int:
    argv = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
    try:
        if not argv or not all(argv):
            raise ValueError("Pass the test command after --, such as -- npm test.")
        if any(_redaction.redact(word) != word for word in argv):
            raise ValueError("The test command holds a secret, and the list that you commit keeps the command. Set it as a variable before this command, and name that with --keep-env.")
        if not 0 < args.budget <= 86400:
            raise ValueError("Give --budget from 1 to 86400 seconds.")
        if args.each < 1:
            raise ValueError("Give --each the number of mistakes to try, from 1.")
        _project_copy.check_kept_names(args.keep_env)
        payload = prove(_storage.existing_path(Path(args.target_dir)), args.planning_dir, args.area, args.req, argv, args.budget, args.keep_env, tries=args.each)
    except _sealed.SealError as error:
        payload = {"success": False, "error_code": error.code, "error": str(error), **error.details}
    except TROUBLE as error:
        payload = {"success": False, "status": "invalid", "error": str(error)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=text)
