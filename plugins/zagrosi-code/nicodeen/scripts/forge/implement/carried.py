"""Sections that another checkout of a plan recorded, so that the ones that build on them can be built here.

Each is proven here, with a failing and a passing run of its own, before Finish.
"""

from __future__ import annotations

from contextlib import suppress
from pathlib import Path
import subprocess
from typing import Any, NamedTuple

from ..checks import compatibility, moved_commands, mutable_inputs, red_runs, verification
from ..core import recognize_tests, storage
from . import state


def came(planning_dir: Path, section: str, record: dict[str, Any], target_dir: Path) -> moved_commands.Moved | None:
    """How a completion record came with its plan and this target, if it holds as it was made there and its code came
    along."""
    return _held(planning_dir, section, record, target_dir) if _code_came(planning_dir, record, target_dir) else None


def _held(planning_dir: Path, section: str, record: dict[str, Any], target_dir: Path) -> moved_commands.Moved | None:
    moved = mutable_inputs.recorded_move(planning_dir, record)
    if moved is None or moved.target is None or storage.real_path(moved.target) != storage.real_path(target_dir):
        return None
    findings = state.completion_evidence_findings(planning_dir, section, record, target_dir=target_dir, moved=moved)
    return None if findings else moved


def without_code(planning_dir: Path, section: str, target_dir: Path) -> str | None:
    """Where a section was recorded whose record came along without its change, as with an empty submodule."""
    record = state.load_implementation_state(planning_dir).get("completed_sections", {}).get(section)
    if not isinstance(record, dict) or _code_came(planning_dir, record, target_dir):
        return None
    moved = _held(planning_dir, section, record, target_dir)
    return moved and mutable_inputs.made_in(planning_dir, record, moved)


def changed_source(record: dict[str, Any]) -> list[str]:
    """The files a completion record hashed, without its tests: those recorded as such or named like some. A section with
    nothing else changed only them."""
    names, tests = mutable_inputs.hashed_code(record), record.get("test_files") or []
    return [name for name in names if name not in tests and not recognize_tests.is_test_path(name)] or list(names)


def _code_came(planning_dir: Path, record: dict[str, Any], target_dir: Path) -> bool:
    """Whether what a section changed came along. Otherwise, as with a plan merged ahead of its code, nothing could build on
    it. It did if its files are as it or a record made since has them, or if one is neither as it was when the plan started nor
    as an earlier record has it. One that is missing may have moved, so those of later records count too, or a commit since
    then may have had it. Where Git does not tell what changed, one that is here is enough, or none if the section only
    removed files."""
    code, names, (earlier, since) = mutable_inputs.hashed_code(record), changed_source(record), _others(planning_dir, record)
    there = [name for name in names if code[name]]
    files = [name for name in there if not str(code[name]).startswith("directory:")] or there  # A folder tells less.
    files += [name for name in names if not code[name]]
    now = mutable_inputs.code_observations(target_dir, files)
    if _known(now, [code, *since]):
        return True
    if missing := [name for name in files if code[name] and now[name] is None and not _known({name: None}, earlier)]:
        later = {name for other in since for name, value in other.items() if red_runs.DIGEST.fullmatch(str(value))}
        now.update(mutable_inputs.code_observations(target_dir, later.difference(files)))
    start = state.load_implementation_config(planning_dir).get("base_commit")

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return storage.git(["--literal-pathspecs", *args], target_dir)

    changed = git("diff", "--name-only", "--no-renames", "--relative", "-z", str(start), "--", *now)
    if missing and git("log", "-1", "--format=%H", "HEAD" if changed.returncode else f"{start}..HEAD", "--", *missing).stdout:
        return True
    if changed.returncode:
        return any(now.values()) or not there
    names = map(Path, filter(None, (changed.stdout + git("ls-files", "--others", "-z", "--", *now).stdout).split("\0")))
    touched = {path for name in names for path in (name, *name.parents)}
    return any(Path(name) in touched and not _known({name: value}, earlier) for name, value in now.items())


def _known(files: dict[str, str | None], records: list[dict[str, str | None]]) -> bool:
    """Whether each of these files is as one of the records has it."""
    return all(any(code.get(name, "") == value for code in records) for name, value in files.items())


def made(record: dict[str, Any]) -> tuple[str, str]:
    """When a record was made, which is kept to the second, and when its run ended, which is finer."""
    result = record.get("verification_result")
    return str(record.get("completed_at") or ""), str((result if isinstance(result, dict) else {}).get("finished_at") or "")


def _others(planning_dir: Path, record: dict[str, Any]) -> tuple[list[dict[str, str | None]], list[dict[str, str | None]]]:
    """What each other record hashed: those made before one, and those made since."""
    entries = [entry for entry in state.load_implementation_state(planning_dir).get("completed_sections", {}).values()
               if isinstance(entry, dict) and entry != record]
    return ([mutable_inputs.hashed_code(entry) for entry in entries if made(entry) < made(record)],
            [mutable_inputs.hashed_code(entry) for entry in entries if made(entry) >= made(record)])


def ran_here(planning_dir: Path, section: str | None = None, target_dir: Path | None = None) -> bool | None:
    """Whether the current receipt of a section, or of the integration run, was captured in this folder for its target, or
    None without one that can be read."""
    with suppress(OSError, ValueError):
        receipt = red_runs.load_receipt(planning_dir, verification.receipt_path(planning_dir, section))
        if receipt is not None:
            return red_runs.captured_here(planning_dir, mutable_inputs.target_directory(planning_dir, target_dir), receipt)
    return None


def finished(planning_dir: Path, section: str, target_dir: Path) -> bool:
    """Whether what a section carried here changed is in place, tests aside: as committed or as it or a record since has it."""
    found = proof(planning_dir, section, target_dir)
    names = [] if found is None else changed_source(found.record)
    if not names or found is None:
        return False
    if _known(mutable_inputs.code_observations(target_dir, names),
              [mutable_inputs.hashed_code(found.record), *_others(planning_dir, found.record)[1]]):
        return True
    status = storage.git(["--literal-pathspecs", "status", "--porcelain", "--", *names], target_dir)
    return status.returncode == 0 and not status.stdout


BASELINE = "the baseline of its pair"


class Proof(NamedTuple):
    """A section to prove here: its record from another checkout, how that came and from where, whether it keeps a
    compatibility pair, what is still to be captured on its source as it was before the change, and its check as it runs
    here, unless its evidence was given by hand."""
    record: dict[str, Any]
    moved: moved_commands.Moved
    place: str
    paired: bool
    before: list[str]
    check: list[str] | None


def led_command(argv: list[str], moved: moved_commands.Moved, record: dict[str, Any]) -> list[str]:
    return moved_commands.led(argv, moved, record["input_snapshot"]["target_dir"])


def proof(planning_dir: Path, section: str, target_dir: Path) -> Proof | None:
    """What a section carried from another checkout needs here, or None for any other."""
    record = state.load_implementation_state(planning_dir).get("completed_sections", {}).get(section)
    if (not isinstance(record, dict) or state.unproven_sections(planning_dir, [section])  # It waits for the user.
            or not state.completion_evidence_findings(planning_dir, section, record, target_dir=target_dir)
            or (moved := came(planning_dir, section, record, target_dir)) is None):
        return None
    evidence, waiver, before = record.get("compatibility"), record.get("red_waiver"), []
    paired = isinstance(evidence, dict) and evidence.get("mode") != "not_required"
    if paired and not compatibility.has_baseline(planning_dir, section):
        before.append(BASELINE)
    argv = (record.get("red_run") or record["verification_result"]).get("command")
    check = argv and led_command(argv, moved, record)
    if waiver is None or waiver.get("coverage") == "baseline":
        ran = red_runs.before_change(planning_dir, target_dir, section, failing=waiver is None)
        if ran is None:
            before.append("its check")
        check = ran or check
    return Proof(record, moved, mutable_inputs.made_in(planning_dir, record, moved), paired, before, check)
