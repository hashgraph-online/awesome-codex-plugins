"""One project as its files have it: what it asks for, what its lockfiles hold, and which version each request got."""

from __future__ import annotations

import contextlib
import functools
import itertools
import os
import posixpath
import re
from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..changes import change_snapshot as _snapshot
from ..changes import provenance as _provenance
from ..core import storage as _storage
from . import npm_manifests as _npm
from . import own_names as _own
from . import package_files as _files
from . import package_rows as _rows
from . import python_manifests as _python
from . import version_ranges as _ranges
from . import waiting_times as _waiting
from . import workspace_folders as _workspaces

UNLOCKED = re.compile(rf"{_npm.CONFIG}|{_python.UNLOCKED.pattern}")  # Kinds that no lockfile answers for.
BLOB, TOGETHER = re.compile(rb"([0-9a-f]{40,64}) blob (\d{1,8})"), 64 * 1024 * 1024  # What Git says of a file in a commit, and how much is read together.
above = _files.above


@dataclass
class Project:
    """What one folder's files say; `gaps` names what could not be read."""

    root: Path
    commit: str = ""  # The one whose files these are; empty for those on the disk.
    wanted: list[_rows.Wanted] = field(default_factory=list)
    locks: list[_rows.Lock] = field(default_factory=list)
    unused: list[_rows.Lock] = field(default_factory=list)  # Lockfiles beside the one that counts for a folder.
    # For `npm` and `pypi`, the versions of Node or Python that each manifest supports.
    runtimes: dict[str, dict[str, str]] = field(default_factory=lambda: {"npm": {}, "pypi": {}})
    licences: list[str] = field(default_factory=list)
    waits: list[_waiting.Wait] = field(default_factory=list)  # How long it waits with new releases.
    managers: dict[str, str] = field(default_factory=dict)  # By folder, the package manager that its package.json names,
    running: list[_rows.Wanted] = field(default_factory=list)  # and what is fetched to run it.
    names: set[tuple[str, str]] = field(default_factory=set)  # What the project calls its own packages, without those of its examples.
    called: dict[tuple[str, str], set[str]] = field(default_factory=lambda: defaultdict(set))  # For every such name, the folders whose manifests give it.
    workspaces: dict[tuple[str, str], _workspaces.Takes] = field(default_factory=dict)  # By ecosystem and folder, which folders below belong to it.
    requirements: dict[str, _python.Requirements] = field(default_factory=dict)  # Every requirements file that was read.
    takes: dict[str, list[str]] = field(default_factory=dict)  # For a requirements file, those that it takes in.
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)  # For a folder, what uv is told there about single packages.
    patched: dict[tuple[str, str], str] = field(default_factory=dict)  # Packages that the project changes after each install, and the file that says so.
    ecosystems: set[str] = field(default_factory=set)
    gaps: list[str] = field(default_factory=list)
    unread: dict[str, str] = field(default_factory=dict)  # The gaps of files that could not be read at all.
    odd: dict[str, dict[str, frozenset[str]]] = field(default_factory=dict)  # Those of files with entries that nobody could take apart, each gap with a sign of every one.
    lost: list[tuple[str, str]] = field(default_factory=list)  # By ecosystem, files that may name an index and were not read.
    remote: list[str] = field(default_factory=list)  # Requirements files that take in another one from an address, which was not read either.
    hidden: list[str] = field(default_factory=list)  # Lockfiles that Git ignores, so no commit has them.
    files: _files.Files = _files.Files([], [], [])
    aside: list[str] = field(default_factory=list)  # Manifests and lockfiles that stand for other projects.
    lent: set[str] = field(default_factory=set)  # Those of examples and tests that count here only because somebody asked for all of them.
    near: str = ""  # The folder that somebody asked about, where that is only a part of this one.
    changed: set[str] = field(default_factory=set)  # For a commit, the files that Git tracks and that are different on the disk.
    parsed: dict[str, _rows.Lock] = field(default_factory=dict, repr=False)  # Every lockfile that was read, for a second reading of the same project.
    ahead: set[str] = field(default_factory=set, repr=False)  # Files of its commit that are read together once somebody asks for one of them, as Git takes about as long for a single one,
    _blobs: dict[str, bytes | None] = field(default_factory=dict, repr=False)  # and what is in them, or nothing for one that the commit does not have.
    _around: dict[tuple[str, str], str] | None = field(default=None, repr=False)
    _folders: set[str] | None = field(default=None, repr=False)
    _pythons: dict[str, list[str]] | None = field(default=None, repr=False)
    _index: dict[str, dict[str, dict[str, _rows.Held]]] = field(default_factory=dict, repr=False)
    _answering: dict[tuple[str, str], _rows.Lock | None] = field(default_factory=dict, repr=False)

    def data(self, file: str, limit: int) -> bytes:
        """A file as this project has it: the one on the disk, or Git's copy where a commit has another one or a sparse checkout left it out."""
        path = self.root / file
        same = not self.commit or file in self.files.names and file not in self.changed
        if same and (_files.there(path) or not self.commit and file not in self.files.skipped):
            return _storage.read_no_follow(str(path), limit)
        if file in self.ahead:
            files, self.ahead = [name for name in self.ahead if "\n" not in name], set()
            with contextlib.suppress(ValueError):  # Then each is read by itself.
                self._blobs |= self._together(files)
        data = self._blobs[file] if file in self._blobs else _provenance.git_bytes(self.root, "cat-file", "blob", f"{self.commit}:./{file}")
        if data is None:
            raise ValueError(f"is not in {self.commit}")
        if len(data) > limit:
            raise ValueError(f"is larger than {limit // 1024 // 1024} MB")
        return data

    def _together(self, files: list[str]) -> dict[str, bytes | None]:
        """What is in many files of the commit, the smallest first."""
        said = _provenance.git_bytes(self.root, "cat-file", "--batch-check", data=b"".join(os.fsencode(f"{self.commit}:./{file}\n") for file in files)) or b""
        rows = dict(zip(files, said.split(b"\n")))
        found = sorted((int(blob[2]), file, blob[1]) for file, row in rows.items() if (blob := BLOB.fullmatch(row)))
        small = {file: (oid, size) for (size, file, oid), sum_ in zip(found, itertools.accumulate(size for size, _, _ in found)) if sum_ <= TOGETHER}
        return {**{file: None for file, row in rows.items() if row.endswith(b" missing")}, **_snapshot.blobs_of(self.root, small)}

    def missing(self, beside: Collection[str] | None = None) -> list[str]:
        """The gaps about its manifests and lockfiles. With the files that some packages stand in, only those that say what is around them: in its own folder, in theirs and above.

        Without any package, a single entry that nobody could take apart leaves nothing open. A file that nobody could read does.
        """
        gaps = [*self.unread.items(), *((file, text) for file, texts in (self.odd.items() if beside is None or beside else ()) for text in texts)]
        places = {posixpath.dirname(file) for file, _ in gaps} if beside is None else {place for file in (posixpath.join(self.near, "x"), *beside) for place in above(posixpath.dirname(file))}
        return [text for file, text in gaps if posixpath.dirname(file) in places]

    @property
    def held(self) -> list[_rows.Held]:
        return [row for lock in self.locks for row in lock.held]

    @property
    def folders(self) -> set[str]:
        """Every folder that holds a manifest or a lockfile, readable or not, and the project's own."""
        if self._folders is None:
            self._folders = {posixpath.dirname(file) for file in (*self.files.names, *self.hidden) if _files.manifest(file) or _files.lockfile(file)} - {
                posixpath.dirname(file) for file in self.aside} | {""}
        return self._folders

    def without_lent(self) -> Project:
        """The same project as somebody sees it who did not ask for its examples and tests."""
        def mine(rows: list[Any]) -> list[Any]:
            return [row for row in rows if row.file not in self.lent]

        return replace(self, wanted=mine(self.wanted), locks=mine(self.locks), unused=mine(self.unused), aside=[*self.aside, *sorted(self.lent)], lent=set(),
                       requirements={file: read for file, read in self.requirements.items() if file not in self.lent}, lost=[pair for pair in self.lost if pair[1] not in self.lent],
                       sources={folder: table for folder, table in self.sources.items() if posixpath.join(folder, "pyproject.toml") not in self.lent},
                       _around=None, _folders=None, _pythons=None, _index={}, _answering={})

    @functools.cached_property
    def rest(self) -> tuple[Project, list[str]]:
        """The repository that this folder is a part of, of which nothing is read but the names of its files, and those that lie elsewhere in it."""
        root = top = self.root.resolve()
        with contextlib.suppress(ValueError):  # Without Git, nobody can tell what else belongs to it.
            top = _provenance.repo_root(root)
        whole = Project(top, self.commit, changed=self.changed)
        if top != root:
            whole.files, whole.changed = (_files.in_commit(top, self.commit), _files.moved(top, self.commit)) if self.commit else (_files.on_disk(top), set())
        return whole, [file for file in whole.files.names if not (top / file).is_relative_to(root)]

    def around(self) -> dict[tuple[str, str], str]:
        """The names of the packages in manifests that are not read here: those of examples and tests, of the repositories inside this one and of the rest of its own."""
        if self._around is None:
            whole, rest = self.rest
            nested = [f"{folder}/{file}" for folder in self.files.nested for file in _files.on_disk(self.root / folder).names]
            self._around = _own.around([(self.data, [*self.aside, *sorted(self.lent)]), (Project(self.root).data, nested), (whole.data, rest)])
        return self._around

    def lock_in(self, ecosystem: str, folder: str) -> _rows.Lock | None:
        """The lockfile that answers for the manifests of a folder: that of its workspace, whatever an older one beside it says, or else the nearest one that knows it."""
        key = ecosystem, folder
        if key not in self._answering:
            places = {place: at for at, place in enumerate(above(folder))}
            known = [lock for lock in self.locks if lock.ecosystem == ecosystem and lock.file not in self.requirements and self._covers(lock, folder)]
            home = self.workspace_of(ecosystem, folder)

            def rank(lock: _rows.Lock) -> tuple[bool, int]:
                place = posixpath.dirname(lock.file)
                rules = place == home and (lock.tool != "pnpm" or folder in lock.members)  # pnpm lets each member keep one of its own.
                return not rules, places.get(place, len(places))

            self._answering[key] = min(known, key=rank, default=None)
        return self._answering[key]

    def lock_of(self, row: _rows.Wanted) -> _rows.Lock | None:
        """The lockfile that answers for a row: that of its folder, or requirements files that pin versions."""
        if UNLOCKED.fullmatch(row.kind):
            return None
        if row.file in self.requirements:
            return self._pins_of(row)
        lock = self.lock_in(row.ecosystem, posixpath.dirname(row.file))
        if lock or row.ecosystem == "npm":
            return lock
        written = [lock for lock in self.locks if lock.file in self.requirements and row.file in self.sources_of(lock.file)]
        return next((lock for lock in written if any(held.name == row.name for held in lock.held)), next(iter(written), None))

    def source_of(self, row: _rows.Wanted) -> Any:
        """What uv is told about the package of a row: beside it, or else by the nearest folder above, since a workspace shares what its root says."""
        return next((table[row.name] for place in above(posixpath.dirname(row.file)) if row.name in (table := self.sources.get(place, {}))), [])

    def _covers(self, lock: _rows.Lock, folder: str) -> bool:
        """Whether a lockfile answers for the manifest of a folder: its own, one that it names, or one that its workspace takes in."""
        place = posixpath.dirname(lock.file)
        return folder == place or folder in lock.members or self._takes_in(lock.ecosystem, place, folder)

    def _takes_in(self, ecosystem: str, place: str, folder: str) -> bool:
        """Whether a folder belongs to the workspace of one above it."""
        takes = self.workspaces.get((ecosystem, place))
        return bool(takes and (not place or folder.startswith(f"{place}/")) and takes(folder[len(place) + 1 if place else 0:]))

    def workspace_of(self, ecosystem: str, folder: str) -> str | None:
        """The folder whose workspace another one belongs to, which may be that folder itself; None where it belongs to none."""
        return folder if (ecosystem, folder) in self.workspaces else next((place for place in above(folder) if self._takes_in(ecosystem, place, folder)), None)

    def run_in(self, ecosystem: str, folder: str) -> str:
        """The folder that an install for this one runs in: that of its lockfile, or else the root of its workspace. One without a manifest belongs to the nearest above that has one."""
        folder = next(place for place in above(folder) if place in self.folders)
        lock = self.lock_in(ecosystem, folder)
        return posixpath.dirname(lock.file) if lock else next((place for place in above(folder) if self._takes_in(ecosystem, place, folder)), folder)

    def sources_of(self, file: str) -> set[str]:
        """The files that a tool wrote a requirements file from. Its header names them as seen from there or from the project's own folder."""
        folder, named = posixpath.dirname(file), self.requirements[file].sources
        beside = {file.removesuffix(".txt") + ".in"} if file.endswith(".txt") else set()
        return beside | {posixpath.normpath(posixpath.join(place, name)) for name in named for place in {folder, ""}}

    def _pins_of(self, row: _rows.Wanted) -> _rows.Lock | None:
        """The requirements file that says which version a line gets: the one written from its own, itself, or one with constraints that it takes in."""
        pins = {lock.file: lock for lock in self.locks if lock.file in self.requirements}
        written = [file for file in pins if file != row.file and row.file in self.sources_of(file)]
        found = [pins[file] for file in self.with_taken(*written, row.file) if file in pins]
        return next((lock for lock in found if any(held.name == row.name for held in lock.held)), next(iter(found), None))

    def with_taken(self, *files: str) -> list[str]:
        """Requirements files, and after them all others that these take in."""
        found = [*files]
        for file in found:
            found += [other for other in self.takes.get(file, ()) if other not in found]
        return found

    def needed(self, row: _rows.Wanted) -> bool:
        """Whether any Python that the project supports takes a row in: `tomli; python_version < "3.11"` is no part of a project for 3.11 and newer.

        The manifest that says it nearest above the row counts. A `.python-version` does not: it only says what the developers use.
        """
        if not row.marker:
            return True
        if self._pythons is None:
            stated: dict[str, list[str]] = defaultdict(list)
            for file, wanted in self.runtimes["pypi"].items():
                if posixpath.basename(file) not in _files.RUNTIMES:
                    stated[posixpath.dirname(file)].append(wanted)
            self._pythons = dict(stated)
        near = next((self._pythons[place] for place in above(posixpath.dirname(row.file)) if place in self._pythons), [])
        return _python.ever(row.marker, next(reversed(_ranges.newest_first("pypi", {low for wanted in near if (low := _ranges.lowest("poetry", wanted))})), ""))

    def versions(self, lock: _rows.Lock, name: str) -> dict[str, _rows.Held]:
        """What a lockfile holds of one package from a registry, by version. A copy in the archive of another package is that one's own matter."""
        if lock.file not in self._index:
            index: dict[str, dict[str, _rows.Held]] = defaultdict(dict)
            for held in lock.held:
                if not held.local and not held.bundled:
                    index[held.name][held.version] = held
            self._index[lock.file] = dict(index)  # Whole at once, since several threads ask.
        return self._index[lock.file].get(name, {})

    def installed(self, row: _rows.Wanted) -> _rows.Held | None:
        """The package that the lockfile chose for a row; None where it has none or does not say."""
        lock = None if row.local else self.lock_of(row)
        if lock is None:
            return None
        versions, (alias, spec) = self.versions(lock, row.name), entry(row)
        chosen = next((version for place in above(posixpath.dirname(row.file)) if (version := lock.picks.get((place, alias)))), None)
        chosen = chosen or lock.picks.get((alias, spec))
        if chosen in versions:
            return versions[chosen]
        fitting = [version for version in _ranges.newest_first(row.ecosystem, versions) if _ranges.allows(row.grammar, row.range, version)]
        return versions[fitting[0]] if fitting else next(iter(versions.values())) if len(versions) == 1 else None

    def chosen(self) -> dict[tuple[str, ...], dict[str, _rows.Held]]:
        """For each manifest and each package that it asks for, what the lockfiles chose, by version."""
        found: dict[tuple[str, ...], dict[str, _rows.Held]] = defaultdict(dict)
        for row in self.wanted:
            if row.kind not in _rows.PINS and (held := self.installed(row)):
                found[row.file, row.ecosystem, row.name, row.alias][held.version] = held
        return found


def entry(row: _rows.Wanted) -> tuple[str, str]:
    """The name and the range under which yarn's lockfile lists what a row asks for."""
    return (row.alias, f"{row.name}@{row.range}") if row.alias else (row.name, row.range)


def told(name: str, folder: str, table: dict[str, Any]) -> _rows.Wanted:
    """A package as one folder's `[tool.uv.sources]` has it, whether or not anything asks for it yet."""
    return _python.supplied(_rows.Wanted("pypi", name, "", "pypi", posixpath.join(folder, "pyproject.toml"), "dependencies"), table.get(name, []))


def pinned(row: _rows.Wanted | _rows.Question) -> str:
    """The one version that a range names, or nothing where it allows more."""
    text = row.range.strip()
    match = re.fullmatch(r"={0,3}\s*(\S+)", text) if row.ecosystem == "npm" or row.grammar == "poetry" or text.startswith("==") else None
    return match[1] if match and _ranges.parse(row.ecosystem, match[1]) else ""
