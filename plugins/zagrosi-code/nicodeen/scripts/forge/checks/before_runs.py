"""Run a section's check on the source as it was before its change, which this checkout already holds.

It runs in copies of the checkout, so that no source here is touched.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from functools import partial
from itertools import count
import os
from pathlib import Path, PurePosixPath
import shutil
from typing import Any, NamedTuple

from ..core import git_files, storage
from ..core.throwaway import ThrowawayFolder
from ..testing import linked_packages, project_copy
from . import (compatibility, differential, moved_commands, mutable_inputs, own_change, red_runs, run_counts,
               verification, verification_allowance)

BY_HAND = ("put the source back by hand to what it was before the change, a moved file's old path included but its tests left as "
           "they are, capture the check without --before, then restore the source")
NOT_SOURCE = b"<<< nicodeen: no source here >>>\n"
LEFT_OUT = ("Left out of the copy: ", "Ignored file left out over the ")
# The modes a checkout gives its files, which an origin from another machine keeps.
UMASKS = (None, 0o022, 0o002, 0o077)


class Copy(NamedTuple):
    """The target in a copy of its checkout: as it is here or, without a section's change, with files as a commit had them.
    `reverted` holds those files as the copy has them, and `left_out` names what it lacks."""
    here: Path
    root: Path
    folder: Path
    left_out: list[str]
    commit: str | None = None
    reverted: dict[str, str | None] = {}

    @property
    def target(self) -> Path:
        return self.folder / self.here.relative_to(self.root)

    def snapshot(self, here: dict[str, Any]) -> dict[str, Any]:
        """The snapshot of this checkout with the source digest of the copy."""
        return {**here, "source_digest": mutable_inputs.digest([here["source_digest"], self.reverted])}

    def _led(self, word: str) -> str:
        """A word of a command or a variable with each full path into this checkout led into the copy, unless only this
        checkout holds it, such as a `.venv`."""
        there, = moved_commands.led_paths([word], moved_commands.Moved(self.root, self.root, self.folder, None))
        copied = os.path.lexists(there) or any((self.target / name).is_relative_to(there) for name in self.reverted)
        return word if Path(word).is_absolute() and os.path.lexists(word) and not copied else there

    def _launch(self, command: list[str]) -> tuple[list[str], dict[str, str]]:
        environment, *_ = project_copy.clean_environment(self.target, [name for name in os.environ if name not in project_copy.GIT_LOCATION])
        return (project_copy.program_for_copy([self._led(word) for word in command], self.target, self.here),
                {name: os.pathsep.join(map(self._led, value.split(os.pathsep))) if str(self.root) in value else value
                 for name, value in environment.items()})

    def run(self, command: list[str], timeout: float) -> dict[str, Any]:
        """A check in the copy, saved as the command it is here."""
        argv, environment = self._launch(command)
        result = verification.run_check(argv, self.target, timeout, environment, inherit=False, meant=(command, self.here))
        return {**result, "command": command, "before": {"commit": self.commit, "changed": sorted(self.reverted)}}

    def unread(self, names: Iterable[str], command: list[str], timeout: float) -> dict[str, Any]:
        """Whether a check passes without any source in these files, so that it reads them somewhere else, such as in an
        installed package, and the seconds that took."""
        if not (found := [name for name in names if (self.target / name).is_file()]):
            return {"unread": False, "seconds": 0}
        result = project_copy.run_altered(self.target, found, lambda name, raw: NOT_SOURCE, *self._launch(command), timeout)
        tested = not run_counts.problem(run_counts.read(result["stdout"], result["stderr"], root=self.target))
        return {"unread": tested and project_copy.passed(result), "seconds": result["seconds"]}


def capture(planning: Path, target: Path, section: str, command: list[str], *, stage: str | None, commit: str | None,
            timeout: float, allowance_seconds: float | None = None) -> dict[str, Any]:
    """Run a section's check, or the baseline of its pair, on the source before its change, and save it as any run is. Its
    own check has to pass on the source as it is too, in a like copy, so that only the change tells them apart."""
    root, here = _placed(target)
    change = own_change.Change(planning, target, section)
    named = own_change.resolved(target, commit) if commit else None
    if commit and named is None:
        raise ValueError(f"{commit} names no commit here: {_otherwise(target)}")
    if named and not stage and not change.record and (builder := change.other_after(named)):
        raise ValueError(f"What {builder} built in the files of {section} came after {commit}, so a check failing there would tell "
                         f"nothing of {section}: {_otherwise(target)}")
    commits = [named] if named else change.commits(stage)
    if not commits:
        raise ValueError(f"No commit here shows the source right before {section}'s change: {_otherwise(target)}" if change.record else
                         f"{section} changed nothing yet that a commit here shows: capture its check failing without --before, then "
                         f"make its change. If the change is here already, {_otherwise(target)}")
    with ThrowawayFolder(prefix="nicodeen-before-") as temporary:
        folder, number = Path(temporary).resolve(), count()
        staged = git_files.git_output(target, "ls-files", "--stage", "-z").split(b"\0")
        submodules = {os.fsdecode(entry.partition(b"\t")[2]) for entry in staged if entry.startswith(b"160000 ")}

        def copy() -> Copy:
            """The checkout as it is, in the place of the last copy."""
            for older in folder.iterdir():
                shutil.rmtree(older, ignore_errors=True)
            place = folder / str(next(number)) / "copy"  # Names of one length, as a socket's path is short.
            return Copy(here, root, place, _copy(root, planning, place))

        def earlier(at: str, whole: bool, tests: str | None = None, apart: bool = True) -> Copy | None:
            """A copy with the section's own files, or the `whole` source, as a commit had them, and with the `tests` of another
            one. None where nothing differs or that source cannot be had."""
            made, goes_back, notes = copy(), change.goes_back(at, whole, apart), []
            names = differential._revert(target, planning, at, made.target, notes,
                                         lambda name: goes_back(name) and name not in submodules)
            if tests:
                names += differential._revert(target, planning, tests, made.target, notes,
                                              lambda name: not goes_back(name) and not project_copy.is_env_file(name) and name not in submodules)
            if notes and not whole:
                raise ValueError(f"A copy cannot hold the earlier source ({notes[0]}): {BY_HAND}.")
            if notes or not (names or stage):  # The original source of a pair may differ from this in its modes alone.
                return None
            return made._replace(commit=at, reverted=mutable_inputs.code_observations(made.target, names))

        if stage:
            result = _baseline(change, command, commits, earlier, timeout, allowance_seconds)
        else:
            with verification.verification_lock(planning):
                result = _check(change, command, commits, earlier, copy, timeout,
                                verification_allowance.Allowance(planning, target, allowance_seconds))
        if installed := project_copy.installed_from(folder, target):
            result["warnings"] = [f"The check {installed}."]
        return result


def _placed(folder: Path) -> tuple[Path, Path]:
    """The checkout that holds a folder, and the folder, as Git spells both: some disks know them in any letter case."""
    shown = git_files.git_result(folder, "rev-parse", "--show-toplevel", "--show-prefix")
    if shown.returncode:
        raise ValueError(f"--before reads the source from Git, which refuses ({shown.stderr.decode(errors='replace').strip()}): "
                         f"{BY_HAND}.")
    top, prefix = os.fsdecode(shown.stdout).splitlines()[:2]
    root = storage.real_path(Path(top))
    return root, root / prefix


def _otherwise(target: Path) -> str:
    """What is left where no commit tried shows the source before a change."""
    shallow = git_files.git_result(target, "rev-parse", "--is-shallow-repository").stdout.strip() == b"true"
    return (f"{'run git fetch --unshallow, as this clone is shallow, or ' if shallow else ''}name the commit right before the change "
            f"with --before <commit>, or {BY_HAND}. If nothing shows it, finish the section where it was recorded, or ask the user.")


def _copy(root: Path, planning: Path, destination: Path) -> list[str]:
    """Copy a checkout for a check of its own code: beyond what a mutant gets, its local settings as they are and its
    ignored folders, such as installed or generated code, up to a budget. Return what was too large or closed to this user."""
    left_out = [note.partition(": ")[2] for note in project_copy.copy_project(root, planning, destination) if note.startswith(LEFT_OUT)]
    prefix, budget = project_copy.planning_prefix(planning, root), project_copy.IGNORED_COPY_BYTES
    ignored = git_files.git_names(root, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory", "--", ".")
    for name in [*ignored, *git_files.git_names(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ".")]:
        source, copied, modules = root / name, destination / name, PurePosixPath(name).name == "node_modules"
        link = source.is_symlink() and not modules
        if (not (modules or link or project_copy.is_env_file(name) or name.endswith("/")) or project_copy.is_left_out(name, prefix) and not modules
                or not os.path.lexists(source)):
            continue
        try:
            copied.parent.mkdir(parents=True, exist_ok=True)
            if link:  # One that leads out of the checkout still leads there.
                copied.unlink(missing_ok=True)
                inside = (real := storage.real_path(source)).is_relative_to(root) and not os.path.isabs(os.readlink(source))
                copied.symlink_to(os.readlink(source) if inside else real, target_is_directory=source.is_dir())
            elif source.is_file():
                shutil.copy2(source, copied)
            elif modules and source.is_dir() and not os.path.lexists(copied):
                linked_packages.stage(source, copied, root, destination)
            elif not copied.exists():
                size = None if destination.is_relative_to(source) else _size(source, budget)
                if size is None:
                    left_out.append(name)
                else:
                    shutil.copytree(source, copied, symlinks=True, ignore=_apart)
                    budget -= size
        except OSError:  # Such as a folder that only a database's own user may open.
            left_out.append(name)
    return left_out


def _apart(folder: str, names: list[str]) -> list[str]:
    """What stays out of an ignored folder's copy: another worktree, and the history of a repository."""
    return names if os.path.isfile(os.path.join(folder, ".git")) else [".git"]


def _size(folder: Path, limit: int) -> int | None:
    """The bytes an ignored folder's copy takes, or None over a limit."""
    total = 0
    for parent, folders, files in os.walk(folder):
        out = _apart(parent, [*folders, *files])
        folders[:] = [name for name in folders if name not in out]
        total += sum(os.lstat(os.path.join(parent, name)).st_size for name in files if name not in out)
        if total > limit:
            return None
    return total


def _check(change: own_change.Change, command: list[str], commits: list[str], earlier: Callable[..., Copy | None],
           copy: Callable[[], Copy], timeout: float, allowance: verification_allowance.Allowance) -> dict[str, Any]:
    planning, target, section = change.planning, change.target, change.section
    here = mutable_inputs.verification_snapshot(planning, target, section)
    # A section that has no record yet may still turn out to be a refactor, whose check passes before its change too.
    refactor = (change.record.get("red_waiver") or {}).get("coverage") == "baseline" if change.record else None
    # A failure tells of the change alone where nothing else goes back. What was built on it since may still pass or break a
    # check then, so a recorded section, which failed before its change once, is tried on the whole earlier source too.
    ways = [(commit, whole, None) for whole in ((False,) if refactor is None else (True, False) if refactor else (False, True))
            for commit in commits]
    # A later section may have added tests of its own to the check of a refactor, which passed on the tests there were then.
    ways += [(commit, True, ended) for commit in commits if refactor and (ended := change.ended(commit))]

    def refused(error: str, result: dict[str, Any]) -> dict[str, Any]:
        return {"success": False, "error": error, "outcome": result["outcome"], **allowance.report(),
                **verification.check_summary(result)}

    def runs(before: Copy) -> dict[str, Any]:
        return {**_charged(allowance, before.run, command, timeout), "version": 1, "completed_at": storage.now_iso(),
                "snapshot": before.snapshot(here)}

    result: dict[str, Any] = {"outcome": "missing"}
    tried, found, added, blind, mixed = [], None, None, None, None
    for commit, whole, tests in ways:
        if (before := earlier(commit, whole, tests)) is None:
            continue
        # The earlier source runs first: what a run leaves behind can then fail no other than the last, which has to pass.
        result = runs(before)
        tried.append(str(before.commit)[:12])
        failed = refactor is not True and red_runs.red_problem(result) is None
        if failed and command != change.check and not whole:  # It may have passed there, on code that was elsewhere then.
            everything = earlier(commit, True)
            if everything and everything.reverted != before.reverted and red_runs._passes(passed := runs(everything)):
                failed, before, result = False, everything, passed
        if failed:
            # What was built later goes back too, so another check than the one that failed before this change once has to pass
            # with it alone.
            ended = change.ended(commit) if command != change.check else None
            if ended and (alone := earlier(ended, whole, apart=False)) and (after := runs(alone))["outcome"] != "passed":
                mixed = ended, after
                break
            found = result
            break
        if refactor is not False and red_runs._passes(result):
            undone = list(filter(change.goes_back(commit, whole=False), before.reverted))
            if refactor is None and not any(map(before.reverted.get, undone)):  # All are new since: another commit may tell more.
                added = added or result
                continue
            if _charged(allowance, partial(before.unread, undone), command, timeout)["unread"]:
                blind = blind or result  # Another commit may undo more of the change.
                continue
            found = result
            break
    found = found or added
    if not tried:
        return refused(f"No commit tried holds other source than here for {section}, tests aside: {_otherwise(target)}", result)
    present = copy()
    now = _charged(allowance, present.run, command, timeout)
    if now.get("error"):  # It ran no test there.
        return refused(now["error"], now)
    if now["outcome"] != "passed":
        left_out = (f", nor what is over {project_copy.IGNORED_COPY_BYTES >> 20} MiB or cannot be read: "
                    + ", ".join(present.left_out[:5]) if present.left_out else "")
        return refused("The check does not pass in a copy of this checkout as it is, so what it does without the change shows "
                       "nothing: install what it needs first. A copy holds no .git, cache or virtual environment"
                       f"{left_out}. If the check needs one, {BY_HAND}.", now)
    if found is None and mixed:
        return refused(f"The check fails with {section}'s change alone too, on the source of {mixed[0][:12]}, so it may test what was "
                       f"built later: use {'the check it was recorded with, or ' if change.check else ''}one that tests that change "
                       "alone.", mixed[1])
    if found is None and blind:
        return refused(f"The check passes without any source in the files {section} changed, so it tests other code or in a copy it "
                       f"reads them somewhere else: use one that tests that change, or {BY_HAND}.", blind)
    if found is None:
        return refused(f"The check {'does not pass' if refactor else 'gives no failure of its own'} without {section}'s change, "
                       f"on the source of {', '.join(dict.fromkeys(tried))}: {_otherwise(target)}", result)
    if mutable_inputs.verification_snapshot(planning, target, section) != here:
        return refused("This checkout changed while the check ran: run it again.", found)
    path = verification.receipt_path(planning, section)
    verification.archive_receipts(planning, [path])
    storage.write_json(path, found)
    guess = {}
    if not change.record:  # Nothing tells for sure what it changed.
        guess = {"undone": change.undone(found["before"]["commit"])}
        if found["outcome"] == "passed":
            guess["next_action"] = ("The check passes without what went back. Unless this is the baseline of a refactor, name an older "
                                    "commit with --before <commit>, or use a check that tests this change.")
    return {"success": True, "receipt_path": str(path), "outcome": found["outcome"], "before": found["before"], **guess,
            **allowance.report(), **verification.check_summary(found)}


def _charged(allowance: verification_allowance.Allowance, run: Callable[[list[str], float], dict[str, Any]],
             command: list[str], timeout: float) -> dict[str, Any]:
    result = run(command, allowance.reserve(timeout))
    allowance.settle(result)
    return result


def _baseline(change: own_change.Change, command: list[str], commits: list[str], earlier: Callable[[str, bool], Copy | None],
              timeout: float, allowance_seconds: float | None) -> dict[str, Any]:
    """The baseline of a section's pair, on the first source that is the one its origin recorded."""
    planning, target, section = change.planning, change.target, change.section
    sources = (compatibility.declaration(planning, section) or {}).get("source_paths", [])

    def original(made: Copy) -> bool:
        for umask in UMASKS:
            if umask is not None:
                _granted(_within(made.target, sources), umask)
            if compatibility.is_original(planning, made.target, section):
                return True
        return False

    result = None
    for whole in (True, False):  # The change alone where what else the commit had makes the checks fail, or cannot be had.
        for commit in commits:
            if (made := earlier(commit, whole)) is None or not original(made):
                continue
            names = [path.relative_to(made.target).as_posix() for path in _within(made.target, sources)]
            with verification.verification_lock(planning):
                unread = _charged(verification_allowance.Allowance(planning, target, allowance_seconds), partial(made.unread, names),
                                  command, timeout)["unread"]
            if unread:
                raise ValueError(f"The checks pass without any source in the files that {section} protects, so in a copy they read "
                                 f"them somewhere else: {BY_HAND}.")
            result = compatibility.capture(planning, target, section, "baseline", command, timeout,
                                           allowance_seconds=allowance_seconds, copy=made)
            break
        if result and result["success"]:
            break
    if result is None:
        raise ValueError(f"No commit tried holds the original source that the pair of {section} recorded: {_otherwise(target)}")
    return result


def _within(target: Path, names: list[str]) -> list[Path]:
    """These files and folders and what the folders hold, but no links, which may lead out of a copy, as installed packages
    do."""
    paths = [target / name for name in names]
    inner = [Path(folder, name) for path in paths for folder, folders, files in os.walk(path) for name in [*folders, *files]]
    return [path for path in [*paths, *inner] if not path.is_symlink()]


def _granted(paths: list[Path], umask: int) -> None:
    for path in paths:
        if path.is_file() or path.is_dir():
            path.chmod((0o777 if path.is_dir() or os.access(path, os.X_OK) else 0o666) & ~umask)
