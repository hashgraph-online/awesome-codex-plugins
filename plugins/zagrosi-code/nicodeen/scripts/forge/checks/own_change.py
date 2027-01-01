"""What one section changed: its files, the commits that brought them, and what goes back to undo it.

Other sections' work is found first, so that none of it is taken for this one's.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from contextlib import suppress
import hashlib
from itertools import groupby, islice, takewhile
import json
import os
from pathlib import Path, PurePosixPath
from typing import Any

from ..changes import diffs
from ..core import git_files, recognize_tests, storage
from ..implement import carried, state
from ..plan import ownership, sections
from ..testing import project_copy
from . import compatibility, moved_commands, mutable_inputs, red_runs


def is_test(name: str) -> bool:
    """Whether a file is a test, or in a folder of tests or of their data, such as `e2e`, by its name."""
    return recognize_tests.is_test_path(name) or any(map(red_runs._test_data, PurePosixPath(name).parts[:-1]))


def resolved(target: Path, name: str) -> str | None:
    found = git_files.git_result(target, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}")
    return found.stdout.decode().strip() if found.returncode == 0 else None


class Change:
    def __init__(self, planning: Path, target: Path, section: str):
        self.planning, self.target, self.section = planning, target, section
        self.records = {name: record for name, record in state.load_implementation_state(planning).get("completed_sections", {}).items()
                        if isinstance(record, dict)}
        self.record = self.records.get(section, {})
        # The check that failed before the change once, as it runs here.
        self.check = (moved_commands.led(self.record["red_run"]["command"], mutable_inputs.recorded_move(planning, self.record),
                                         self.record["input_snapshot"]["target_dir"]) if self.record.get("red_run") else None)
        declared = compatibility.declaration(planning, section) or {}
        paired = declared.get("mode") == "required"
        self.sources = [*declared["source_paths"], *declared.get("source_moves", {}).values()] if paired else []
        owned = ownership.extract_section_owned_paths(storage.read_text(planning / "sections" / f"{section}.md"))
        source = carried.changed_source(self.record) or [name for name in owned if not is_test(name)] or owned
        self._hashes: dict[tuple[str, str], str] = {}
        self._parents: dict[str, str | None] = {}
        self._state = state.implementation_state_path(planning).relative_to(planning).as_posix()
        self._empty = git_files.git_result(target, "hash-object", "-t", "tree", "--stdin", data=b"").stdout.decode().strip()
        self.head = resolved(target, "HEAD")
        self.start = self._started()
        for names in (source, list(mutable_inputs.hashed_code(self.record)) or source):
            self.files = sorted({Path(name).as_posix() for name in (*names, *self.sources)})
            self._files = set(map(Path, self.files))
            # Those named like tests are source all the same. Other tests, and a pair's checks, stay as they are.
            self._odd = {Path(name) for name in self.files if is_test(name)}
            self._kept = {Path(path) for record in self.records.values() for path in record.get("test_files") or []} - self._files
            self._kept.update(map(Path, declared["check_paths"] if paired else []))
            self._trees: dict[str, dict[str, str]] = {}
            self.since = self._log(self.files, *self._after(self.start))
            if self.since or self._touched(self.head or self._empty, None):
                break  # Else it recorded its source as it found it, and changed only its tests.
        self.before = sections.transitive_section_predecessors(section, sections.dependency_graph(planning))
        # Where the work of each section that changed these files came in, and the files it recorded.
        self.done: str | None = None
        self.theirs: dict[str, list[str]] = {}
        self.pending: set[str] = set()
        self.unplaced: set[str] = set()
        self._code: dict[str, dict[str, str | None]] = {}
        self._apart: dict[str, set[Path]] = {}
        for name, record in self.records.items():
            self._place(name, record)

    def owns(self, name: str) -> bool:
        path = Path(name)
        return not mutable_inputs.covered(path, self._kept) and (
            mutable_inputs.covered(path, self._odd) or not is_test(name) and mutable_inputs.covered(path, self._files))

    def goes_back(self, commit: str, whole: bool, apart: bool = True) -> Callable[[str], bool]:
        """Which files go back to what they were in a commit: all but tests and local settings or, for its change alone, the
        section's own, with the other place of each that moved. Kept `apart` are those that another section recorded, where one
        commit brought the work of both."""
        def source(name: str) -> bool:
            return not is_test(name) and not mutable_inputs.covered(Path(name), self._kept)

        if whole:
            return lambda name: self.owns(name) or source(name) and not project_copy.is_env_file(name)
        moved = {name for places in _moves(self.target, commit) if any(map(self.owns, places)) for name in places}
        others = self._apart.get(commit, set()) if apart else set()
        return lambda name: (self.owns(name) or name in moved and source(name)) and not mutable_inputs.covered(Path(name), others)

    def _started(self) -> str | None:
        """The commit the plan started from or, where that is gone or there was none, the one before the plan's first record."""
        start = state.load_implementation_config(self.planning).get("base_commit")
        if isinstance(start, str) and resolved(self.target, start):
            return start
        added = git_files.git_result(self.planning, "log", "--no-show-signature", "--diff-filter=A", "--format=%H", "--", "implementation")
        found = added.stdout.decode().split() if added.returncode == 0 else []
        return self.parent(found[-1]) if found and resolved(self.target, found[-1]) else None

    def parent(self, commit: str) -> str | None:
        """The commit before one, or the empty tree before the first. None where a shallow clone lacks it."""
        if commit not in self._parents:
            header = git_files.git_result(self.target, "cat-file", "commit", commit).stdout.partition(b"\n\n")[0]
            first = b"\nparent " not in header
            self._parents[commit] = self._empty if first else resolved(self.target, f"{commit}^")
        return self._parents[commit]

    def _after(self, commit: str | None) -> list[str]:
        return [f"{commit}..HEAD"] if commit and commit != self._empty else []

    def _log(self, paths: list[str], *args: str) -> list[str]:
        """The commits that changed these files, the oldest first."""
        return git_files.git_output(self.target, "rev-list", "--topo-order", "--reverse", *(args or ["HEAD"]), "--",
                                    *paths).decode().split() if paths and self.head else []

    def _tree(self, commit: str) -> dict[str, str]:
        """The section's files in a commit, with the object each one is."""
        if commit not in self._trees:
            listing = git_files.git_output(self.target, "ls-tree", "-r", "-z", commit, "--", *self.files).split(b"\0")
            entries = [entry.partition(b"\t") for entry in listing if entry]
            self._trees[commit] = {os.fsdecode(name): meta.decode() for meta, _, name in entries}
        return self._trees[commit]

    def _touched(self, parent: str, commit: str | None) -> list[str]:
        """The section's files that a commit, or what is not committed yet, changed."""
        if commit is None:
            names = [*git_files.git_names(self.target, "diff", "--name-only", "--no-renames", "-z", "--relative", parent, "--", *self.files),
                     *git_files.git_names(self.target, "ls-files", "-z", "--others", "--exclude-standard", "--", *self.files)]
        else:
            names = [name for name, _ in self._tree(parent).items() ^ self._tree(commit).items()]
        return sorted({name for name in names if self.owns(name)})

    def _brings(self, commit: str) -> bool:
        """Whether a commit changed the section's files, and not only a test in a folder of it."""
        return (parent := self.parent(commit)) is None or bool(self._touched(parent, commit))

    def _holds(self, commit: str, files: dict[str, str | None]) -> bool:
        """Whether a commit has files as they were recorded."""
        return all(self.held(commit, file) == value for file, value in files.items())

    def held(self, commit: str, name: str) -> str | None:
        """The hash of a file as a checkout of a commit would write it."""
        entry = self._tree(commit).get(name) if self.owns(name) else git_files.git_result(
            self.target, "rev-parse", "--verify", "--quiet", f"{commit}:./{name}").stdout.decode().strip()
        if not entry:
            return None
        if (name, entry) not in self._hashes:
            shown = git_files.git_result(self.target, "cat-file", "--filters", f"{commit}:./{name}")
            self._hashes[name, entry] = hashlib.sha256(shown.stdout).hexdigest() if shown.returncode == 0 else ""
        return self._hashes[name, entry] or None

    def _recorded(self, commit: str) -> dict[str, Any]:
        """The sections that the plan's records in a commit list."""
        shown = git_files.git_result(self.planning, "show", f"{commit}:./{self._state}")
        with suppress(ValueError, RecursionError):  # No JSON, as of an unfinished merge, or nested too deep.
            if shown.returncode == 0 and isinstance(saved := json.loads(shown.stdout), dict):
                return saved.get("completed_sections") or {}
        return {}

    def _place(self, name: str, record: dict[str, Any]) -> None:
        """Find where a section's work came into these files: with the first commit that has them as it recorded them or, as a
        commit hook may have changed them since, with its record or the last commit before that."""
        covers = set(map(Path, mutable_inputs.hashed_code(record)))
        if not any(self.owns(path.as_posix()) for path in covers) and not any(mutable_inputs.covered(path, covers) for path in self._files):
            return
        listed = git_files.git_result(self.planning, "log", "--no-show-signature", "--reverse", "--format=%H", f'-S"{name}"', "--",
                                      self._state).stdout.decode().split()
        # Proving it here records the files as later sections left them, so its first record counts.
        came, first = next(((commit, found) for commit in listed if isinstance(found := self._recorded(commit).get(name), dict)),
                           (None, record))
        code = mutable_inputs.hashed_code(first)
        files = {file: value for file, value in _files(code).items() if self.owns(file)}
        if files and self.start and self._holds(self.start, files):  # It changed none of them.
            return
        # The first one is lost where this one followed that of a section built on it or, in no commit, was proven in a copy.
        if (self.record and name in self.before and carried.made(first) > carried.made(self.record)
                or not came and any("before" in receipt for receipt in red_runs._receipts(self.planning, name))):
            self.unplaced.update({name} - {self.section})
            return
        if not files:  # It recorded a folder of them. Its other files tell when it was done.
            told: dict[str, str | None] = dict(islice(((file, value) for file, value in _files(code).items() if value), 20))
            came = next((commit for commit in self._log(list(told), *self._after(self.start)) if self._holds(commit, told)), came if told else None)
        exact = next((commit for commit in self.since if self._holds(commit, files)), None) if files else None
        uncommitted = not exact and files and mutable_inputs.code_observations(self.target, files) == files
        until = ([commit for commit in self._log(self.files, came) if commit in self.since]
                 if came and not exact and not uncommitted and resolved(self.target, came) else [])
        found = exact or next(reversed(until), None)
        if name == self.section:
            self.done = found
            return
        self._code[name] = code
        if found:
            self.theirs.setdefault(found, []).append(name)
        elif not came or files:  # Else it was done before anything here changed.
            (self.pending if uncommitted else self.unplaced).add(name)

    def _covers(self, names: Iterable[str]) -> set[Path]:
        return {Path(path) for name in names for path in self._code[name]}

    def _only_theirs(self, commit: str) -> bool:
        """Whether the work of other sections is all that a commit brought to these files, so that none of this one is in it."""
        if commit not in self.theirs or (parent := self.parent(commit)) is None:
            return False
        covers, came = self._covers(self.theirs[commit]), self._recorded(commit).keys() - self._recorded(parent).keys()
        return self.section not in came and all(mutable_inputs.covered(Path(file), covers) for file in self._touched(parent, commit))

    def _uncommitted(self) -> list[str]:
        """The section's files with a change that is not committed and no other section's."""
        touched, covers = self._touched(self.head or self._empty, None), self._covers(self.pending)
        return [file for file in touched if not mutable_inputs.covered(Path(file), covers)] and touched

    def other_after(self, commit: str) -> str | None:
        """Another section whose work, and not this one's, begins after a commit named for a section without a record: it
        changed these files first, or this one builds on it. That is its work for sure where all it recorded is there: it may
        have recorded a file that it only found."""
        following = list(filter(self._brings, self._log(self.files, *self._after(commit))))
        for later in reversed(following):
            for name in self.theirs.get(later, []):
                if (later == following[0] or name in self.before) and self._only_theirs(later) and self._holds(later, _files(self._code[name])):
                    return name
        return None if following or self._uncommitted() else next(iter(self.pending), None)

    def undone(self, commit: str) -> list[str]:
        """What is taken for the change since a commit, to judge by: work of someone outside the plan may be in it."""
        since = list(filter(self._brings, self._log(self.files, *self._after(commit))))[:20]
        shown = git_files.git_result(self.target, "log", "--no-show-signature", "--no-walk=unsorted", "--format=%h %s", *since) if since else None
        return [*(shown.stdout.decode(errors="replace").splitlines() if shown else []), *(["not committed yet"] if self._uncommitted() else [])]

    def ended(self, commit: str) -> str | None:
        """The last commit of the change that began after another one, before another section changed these files: that one itself
        where a recorded change is not found after it. None where it goes on uncommitted."""
        following = self._log(self.files, *self._after(commit))
        own = list(takewhile(lambda later: not self._only_theirs(later), following))
        if len(own) == len(following) and self._uncommitted():
            return None
        return own[-1] if own else commit if self.record else None

    def commits(self, stage: str | None) -> list[str]:
        """The commits that may hold the source right before the change, the likeliest first. The change follows what the section
        builds on, and other sections' work may lie between its commits. A recorded one was done in a run of them, which work
        of someone else may begin. Another one began with the last run, or is not committed yet. For a pair, whose origin tells
        the right one, every state of its source follows, the newest first."""
        built = max((index for index, commit in enumerate(self.since) if not self.before.isdisjoint(self.theirs.get(commit, []))), default=0)
        since = [commit for commit in self.since[built:] if self._brings(commit)] if self.start else []
        found: list[str | None] = []
        if self.record:  # One commit may have brought it together with others, or none yet.
            runs = _runs(since, lambda commit: not self._only_theirs(commit))
            run = next((run[:run.index(self.done) + 1] for run in runs if self.done in run), [self.done] if self.done else [])
            likely = [*run[:1], *run[-3:]]
            begins = [*(reversed(likely) if self.unplaced else likely), *(run[0] for run in runs), *since[:1]]
            found = [*map(self.parent, begins), *([self.head] if self._touched(self.head or self._empty, None) else [])]
        elif not self.unplaced:  # Else any of these may be another section's.
            self._apart[str(self.head)] = self._covers(self.pending)
            since = since if self.before.isdisjoint(self.pending) else []  # It is not committed before what it builds on.
            found = [*([self.head] if self._uncommitted() else []),
                     *(self.parent(run[0]) for run in reversed(_runs(since, lambda commit: commit not in self.theirs)))]
            for commit in reversed(since):  # Another section's may have brought this one's too, in files which that did not record.
                if commit in self.theirs and not self._only_theirs(commit) and (parent := self.parent(commit)) not in found:
                    self._apart[str(parent)] = self._covers(self.theirs[commit])
                    found.append(parent)
        if stage:
            states = {tuple(self.held(commit, name) or git_files.git_result(self.target, "rev-parse", f"{commit}:./{name}").stdout
                            for name in self.sources): commit
                      for commit in [*map(self.parent, self._log(self.sources, "--max-count=50", "HEAD")), self.head] if commit}
            found += reversed(states.values())
        return list(dict.fromkeys(filter(None, found)))


def _files(code: dict[str, Any]) -> dict[str, str | None]:
    """What a record hashed, without folders and links."""
    return {name: value for name, value in code.items() if value is None or red_runs.DIGEST.fullmatch(str(value))}


def _runs(commits: list[str], own: Callable[[str], bool]) -> list[list[str]]:
    """The commits of a section with no other's between them, run by run."""
    return [list(run) for theirs, run in groupby(commits, lambda commit: not own(commit)) if not theirs]


def _moves(target: Path, commit: str) -> list[tuple[str, str]]:
    """The files that moved since a commit, each by its old and its new place, also where Git was not told or another file was
    there."""
    with diffs.revealed_index(target) as index, diffs.writing_elsewhere(target, index) as env:
        with suppress(ValueError):  # It adds the others, and refuses a file outside a sparse checkout.
            diffs._git(target, "add", "--intent-to-add", "--", ".", env=env)
        fields = iter(diffs._git(target, "diff", "--name-status", "--find-renames", "--break-rewrites", "--no-rename-empty",
                                 "--diff-filter=R", "-z", "--relative", commit, "--", ".", env=env).split(b"\0"))
    return [(os.fsdecode(old), os.fsdecode(new)) for _, old, new in zip(fields, fields, fields)]
