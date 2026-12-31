"""How a project's packages are read: which files say what it asks for, and which lockfiles hold what.

Everything is read from the project's own files, as they are now or as a commit has them. No package manager is asked, because some of
them run the project's code first.
"""

from __future__ import annotations

import os
import posixpath
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from ..changes import provenance as _provenance
from ..core import wording as _wording
from . import npm_manifests as _npm
from . import own_names as _own
from . import package_files as _files
from . import package_locks as _locks
from . import package_rows as _rows
from . import python_manifests as _python
from . import setup_scripts as _setup
from . import waiting_times as _waiting
from . import workspace_folders as _workspaces
from .one_project import Project, above, pinned

LARGEST = 4 * 1024 * 1024
LEGACY = re.compile(r"(?m)^\s*legacy-peer-deps\s*=\s*[\"']?true\b")  # With this line, npm leaves peers to whoever asks for them.


class _Reading:
    """One pass over a project's files, or over those of a commit. `now` is the project on the disk, whose lockfiles need no second reading."""

    def __init__(self, root: Path, commit: str, everything: bool, near: str, now: Project | None) -> None:
        self.found, self.now = Project(root, commit, near=near), now
        self.changed = self.found.changed = _files.moved(root, commit) if commit else set()
        self.found.files = _files.in_commit(root, commit) if commit else _files.on_disk(root)
        self.files = set(self.found.files.names)
        self.everything, self.near = everything, near
        self.settings: list[str] = []  # Files with lists of versions, such as pnpm-workspace.yaml.
        self.required: set[str] = set()  # Requirements files that others take in with `-r`,
        self.constraints: set[str] = set()  # and those that they take in with `-c`.
        self.modern: set[str] = set()  # The folders whose pnpm is so new that it no longer looks into package.json.

    def text(self, file: str) -> str:
        return _locks.decoded(self.found.data(file, LARGEST))

    def beside(self, file: str, name: str) -> str:
        """The text of a file in the same folder; nothing where none is there, or none that can be read, which whoever reads it for itself will say."""
        other = posixpath.join(posixpath.dirname(file), name)
        try:
            return self.text(other) if other in self.files else ""
        except (OSError, ValueError):
            return ""

    def table(self, file: str) -> dict[str, Any]:
        """A JSON, TOML or YAML file as a map; an empty one, and a gap, where it cannot be read as one."""
        try:
            return _files.parsed(file, self.text(file))
        except (OSError, ValueError, RecursionError) as exc:
            self.unread(file, _reason(exc))
        return {}

    def unread(self, file: str, why: str) -> None:
        self.found.unread[file] = f"{file} was not read: it {why}"
        self.found.gaps.append(self.found.unread[file])

    def strange(self, file: str, signs: Iterable[str], what: str) -> None:
        """Entries that nobody could take apart, each by a sign of its own, so that a comparison can tell the new ones."""
        if odd := frozenset(signs):
            text = f"{file} {what}" if " " in what else f"{file} has {_wording.plural(len(odd), what)} that could not be read"
            self.found.odd.setdefault(file, {})[text] = odd
            self.found.gaps.append(text)

    def counting(self) -> tuple[list[str], list[str]]:
        """The manifests and the lockfiles that count, without those of examples and test projects."""
        mine, aside = _files.counting(self.found.files.names, everything=self.everything, near=self.near)
        self.found.aside = aside
        if self.everything:
            self.found.lent = set(mine) - set(_files.counting(self.found.files.names, near=self.near)[0])
        manifests = [file for file in aside if _files.manifest(file)]
        if manifests:
            folders = sorted({file.split("/")[0] for file in manifests})
            self.found.gaps.append(f"{_wording.plural(len(manifests), 'manifest')} in folders for tests, examples or templates not read: {', '.join(folders[:4])}")
        self.settings = [file for file in mine if posixpath.basename(file) in _files.SETTINGS]
        return [file for file in mine if _files.manifest(file)], [file for file in mine if _files.lockfile(file)]

    def workspace(self, ecosystem: str, file: str, patterns: list[str]) -> None:
        if patterns:
            try:
                self.found.workspaces[ecosystem, posixpath.dirname(file)] = _workspaces.members(patterns)
            except ValueError as exc:
                self.unread(file, str(exc))

    def npm(self, files: list[str]) -> None:
        data = {file: self.table(file) for file in files}
        lists: dict[str, dict[str, dict[str, Any]]] = {}
        listed: dict[str, str] = {}
        settings: dict[str, dict[str, Any]] = {}
        for file in sorted({*files, *self.settings}):
            folder, name = posixpath.split(file)
            source = data[file] if file in data else self.table(file)
            if name == "pnpm-workspace.yaml":  # Where pnpm keeps its overrides since version 10.
                settings[file] = {key: source.get(key) for key in ("overrides", _npm.CONFIG, "patchedDependencies")}
            self.workspace("npm", file, _npm.workspaces({"workspaces": source.get("packages")} if name == "pnpm-workspace.yaml" else source))
            if found := _npm.catalogs(source, source.get("workspaces")):
                lists.setdefault(folder, {}).update(found)
                listed[folder] = file
        for file, content in [*data.items(), *settings.items()]:
            folder = posixpath.dirname(file)
            place = next((place for place in above(folder) if place in lists), "")
            self.found.wanted += _npm.rows(file, content, lists.get(place, {}), listed.get(place, ""))
            self.found.patched |= {("npm", patched): file for patched in _npm.patches(content)}
            engines, manager, licence = content.get("engines"), content.get("packageManager"), content.get("license")
            if isinstance(engines, dict) and isinstance(engines.get("node"), str) and file not in self.found.lent:
                self.found.runtimes["npm"][file] = engines["node"]
            if isinstance(manager, str):
                self.found.managers[folder] = manager.partition("@")[0]
                self.modern |= {folder} if re.match(r"pnpm@\d{2}", manager) and not manager.startswith("pnpm@10") else set()
            self.found.running += _npm.managers(file, content)
            self.own(file, "npm", content.get("name"), licence.get("type") if isinstance(licence, dict) else licence)
        self.found.patched |= {("npm", patched): file for file in self.found.files.names if (patched := _files.patched(file))}

    def own(self, file: str, ecosystem: str, name: object, licence: object = None) -> None:
        """What a manifest calls its own package, and under which licence."""
        if isinstance(name, str) and _rows.valid(ecosystem, name):
            key = ecosystem, _rows.python_name(name) if ecosystem == "pypi" else name
            self.found.called[key].add(posixpath.dirname(file))
            self.found.names |= {key} if file not in self.found.lent else set()
        if isinstance(licence, str) and file not in self.found.lent:
            self.found.licences.append(licence)

    def asks(self, file: str, rows: list[_rows.Wanted]) -> None:
        """Take in what a manifest asks for. An entry that nobody understands is a row without a name."""
        self.found.wanted += [row for row in rows if row.name]
        self.strange(file, (row.mark for row in rows if not row.name), "requirement")

    def python(self, files: list[str]) -> None:
        waiting = list(files)
        for file in waiting:
            folder, name = posixpath.split(file)
            if name == "pyproject.toml":
                data = self.table(file)
                self.asks(file, _python.pyproject(file, data))
                self.supports(file, _python.runtime(data)[0])
                if sources := _python.uv_sources(data):
                    self.found.sources[folder] = sources
                self.workspace("pypi", file, _python.workspace(data))
                self.own(file, "pypi", *_python.called(data))
                for other in _python.dynamic(data):
                    self.take_in(file, other, waiting)
            elif name in ("Pipfile", "hatch.toml"):
                data = self.table(file)
                self.asks(file, (_python.pipfile if name == "Pipfile" else _python.hatch)(file, data))
                self.supports(file, _python.of_pipenv(data) if name == "Pipfile" else "")
            else:
                self.lines(file, name, waiting)
        self.found.wanted = [_python.supplied(row, self.found.source_of(row)) if row.ecosystem == "pypi" else row for row in self.found.wanted]

    def supports(self, file: str, wanted: str) -> None:
        if wanted and file not in self.found.lent:
            self.found.runtimes["pypi"][file] = wanted

    def lines(self, file: str, name: str, waiting: list[str]) -> None:
        """setup.cfg, setup.py and requirements files; a requirements file adds those that it takes in."""
        in_setup = name in ("setup.cfg", "setup.py")
        try:
            text = self.text(file)
            if name == "setup.py" and not _setup.SETUP.search(text):
                return
            if in_setup:
                for ecosystem, called in _own.told(file, text):
                    self.own(file, ecosystem, called)
                self.supports(file, _python.python_requires(name, text))
            read = None if in_setup else _python.requirements(file, text)
            if name == "setup.cfg":
                self.asks(file, _python.setup_cfg(file, text))
        except (OSError, ValueError) as exc:
            self.unread(file, _reason(exc))
            self.found.lost += [("pypi", file)] * (not in_setup)
            return
        if name == "setup.py" and _setup.LISTS.search(text):
            self.strange(file, {_setup.sign(text)}, "names its packages in code, which was not run")
        if name == "setup.py" and not _setup.names(text)[1]:
            self.found.gaps.append(f"what {file} calls its own package is known only once its code runs, so nobody here keeps that name from the registries")
        if read is None:
            return
        self.found.requirements[file] = read._replace(settings=[])  # Those may hold passwords, and `package_settings` reads them itself.
        self.strange(file, read.unread, "line")
        for include, only in read.includes:
            if other := self.take_in(file, include, waiting):
                self.found.takes.setdefault(file, []).append(other)
                (self.constraints if only else self.required).add(other)

    def take_in(self, file: str, include: str, waiting: list[str]) -> str:
        """The requirements file that another one names, which is read then too; nothing for one outside the repository."""
        other = posixpath.normpath(posixpath.join(posixpath.dirname(file), include))
        if "://" in include:
            self.strange(file, {_rows.mark(include)}, "takes in a file from an address, which was not read")
            self.found.remote.append(file)
            return ""
        depth = len(self.found.root.resolve().relative_to(self.found.rest[0].root).parts) if other.startswith("..") else 0  # Below the top of its repository.
        if posixpath.isabs(include) or other.split("/").count("..") > depth or "\\" in include or ":" in include:
            self.strange(file, {_rows.mark(include)}, "takes in a file outside the project, which was not read")
            self.found.lost.append(("pypi", file))
            return ""
        if other not in waiting:
            waiting.append(other)
            self.found.lent |= {other} if file in self.found.lent else set()
        return other

    def constrains(self, file: str) -> bool:
        """Whether a requirements file only says which versions others may take. One that people install from does not, although others take it in with `-c`."""
        folder, name = posixpath.split(file)
        named = re.search(r"(?:^|[-_.])constraints?(?:[-_.]|$)", name) or posixpath.basename(folder) == "constraints"
        return file not in self.required and bool(named or file in self.constraints and not _files.manifest(file))

    def requirements(self) -> None:
        """What the requirements files ask for and pin, once it is known which of them a tool wrote."""
        chosen: dict[str, set[tuple[str, str]]] = defaultdict(set)  # By folder, what Python's own lockfiles in it hold.
        for lock in (*self.found.locks, *self.found.unused):
            if lock.ecosystem == "pypi":
                chosen[posixpath.dirname(lock.file)] |= {(row.name, row.version) for row in lock.held}
        sources = {source for file in self.found.requirements for source in self.found.sources_of(file) if source != file}
        for file, read in self.found.requirements.items():
            only = self.constrains(file)
            pins = [_rows.Held("pypi", row.name, version, file, sums=sums) for row, sums in zip(read.rows, read.sums, strict=True) if (version := pinned(row))]
            copied = bool(pins) and len(pins) == len(read.rows) and any({(row.name, row.version) for row in pins} <= chosen[place] for place in above(posixpath.dirname(file)) if place in chosen)
            written = not only and (copied or any(source in self.files for source in self.found.sources_of(file)))
            if read.written or written:
                pins += [_rows.Held("pypi", row.name, "", file, "", row.local, row.mark) for row in read.rows if row.local]
            if pins and (only or read.written or file not in sources):  # What somebody wrote by hand for a tool to write another file from only asks for packages.
                self.found.locks.append(_rows.Lock(file, "pip", "pypi", pins, {}, whole=read.written or any(read.sums) or written, installs=not only))
            # Where another file says what is asked for, a line that pins nothing is one that somebody added to this one.
            self.found.wanted += [row._replace(kind="constraints") if only else row for row in read.rows if not written or not row.local and not pinned(row)]

    def lockfiles(self, manifests: list[str], listed: list[str]) -> None:
        """Every lockfile, and those beside a manifest that Git ignores."""
        beside, found = defaultdict(list), set(listed)
        if not self.found.commit:
            for folder in sorted({posixpath.dirname(file) for file in manifests} | {""}):
                for name in _locks.LOCKFILES:
                    file = posixpath.join(folder, name)
                    if file not in self.files and _files.there(self.found.root / file):
                        self.found.hidden.append(file)
                        found.add(file)

        def place(file: str) -> tuple[str, int, bool, str]:
            usual = _locks.usual(file)
            return posixpath.dirname(file), list(_locks.LOCKFILES).index(usual), usual != posixpath.basename(file), file

        for file in sorted(found, key=place):
            known = self.now.parsed.get(file) if self.now and file not in self.changed else None
            try:
                lock = known or _locks.read_lock(file, self.found.data(file, _locks.LARGEST))
            except (OSError, ValueError) as exc:
                self.unread(file, _reason(exc))
                continue
            if lock.tool == "npm":
                lock = lock._replace(peers=not LEGACY.search(self.beside(file, ".npmrc")))
            self.found.parsed[file] = lock
            # For what its own system does not need, Pipenv chooses no version and repeats what the Pipfile says.
            asked = {row.name for row in self.found.wanted if row.file == posixpath.join(posixpath.dirname(file), "Pipfile")} if lock.tool == "pipenv" else set()
            self.strange(file, [name for name in lock.odd if name not in asked], "package")
            beside[posixpath.dirname(file), lock.ecosystem].append(lock)
        for (folder, _), locks in beside.items():
            used = next((lock for lock in locks if lock.tool == self.found.managers.get(folder)), locks[0])
            self.found.locks.append(used)
            self.found.unused += (others := [lock for lock in locks if lock is not used])
            if others:
                self.found.gaps.append(f"{used.file} counts for its folder, although {', '.join(lock.file for lock in others)} lies beside it")

    def siblings(self) -> None:
        """Mark what a workspace takes from its own folders. A package that merely has the name of another folder's comes from a registry."""
        found = self.found
        placed = {(lock.file, row.name) for lock in (*found.locks, *found.unused) for row in lock.held if row.local == "workspace"}
        found.names |= {(row.ecosystem, row.name) for row in found.held if row.local == "workspace" and row.file not in found.lent}

        def ours(row: _rows.Wanted) -> bool:
            folder, folders, lock = posixpath.dirname(row.file), found.called.get(row[:2], set()), found.lock_of(row)
            if folder in folders or lock and (lock.file, row.name) in placed:
                return True
            home = found.workspace_of(row.ecosystem, folder) if folders else None
            return home is not None and any(found.workspace_of(row.ecosystem, other) == home for other in folders)

        found.wanted = [row._replace(local="workspace") if not row.local and ours(row) else row for row in found.wanted]

    def passed_over(self) -> None:
        """Leave out the overrides that the project's package manager never reads: those in the way of another one, and those of a workspace's members."""
        def read(row: _rows.Wanted) -> bool:
            table, lock = row.kind.removeprefix("nested "), self.found.lock_of(row)
            if table not in _rows.TABLES or posixpath.basename(row.file) != "package.json" or lock is None:
                return True
            folder = posixpath.dirname(row.file)
            return folder == posixpath.dirname(lock.file) and folder not in self.modern and table in _npm.FORCING[lock.tool]

        self.found.wanted = [row for row in self.found.wanted if read(row)]

    def waits(self) -> None:
        """What the project says about the age of new releases. Whoever reads such a file for more says that it cannot be read."""
        for file in sorted(posixpath.join(folder, name) for folder in self.found.folders for name in _waiting.PLACES):
            if file not in self.files and not _files.there(self.found.root / file):
                continue
            try:
                found = dict(_waiting.read(file, self.text(file)))
            except (OSError, ValueError, RecursionError):
                continue
            self.found.waits += [wait for wait in found.values() if wait]
            self.strange(file, [key for key, wait in found.items() if not wait], "says how long to wait with new releases in a way that is not understood here")

    def run(self) -> Project:
        manifests, lockfiles = self.counting()
        packages = [file for file in manifests if _files.manifest(file) == "npm"]
        others = [file for file in manifests if file not in packages]
        self.found.ecosystems = {name for name, files in (("npm", packages), ("pypi", others)) if files}
        self.found.gaps += [*self.found.files.closed, *(f"{folder} is a repository of its own, so its packages were not read" for folder in self.found.files.nested)]
        self.npm(packages)
        self.python(others)
        self.lockfiles(manifests, lockfiles)
        self.requirements()
        self.siblings()
        self.passed_over()
        if not self.found.commit:
            self.waits()
        for name, ecosystem in _files.RUNTIMES.items():
            if name in self.files and not self.found.runtimes[ecosystem]:
                try:
                    self.found.runtimes[ecosystem][name] = self.text(name).strip().removeprefix("v")
                except (OSError, ValueError) as exc:
                    self.unread(name, _reason(exc))
        return self.found


def _reason(exc: Exception) -> str:
    """Why a file was not read, as the end of a sentence that starts with "it"."""
    if isinstance(exc, RecursionError):
        return "nests too deep"
    if isinstance(exc, OSError):
        return f"cannot be opened ({exc.strerror or type(exc).__name__})"
    text = str(exc)
    if match := re.fullmatch(r".* is (a symbolic link or junction|not a regular file)", text):
        return f"is {match[1]}"
    return text if re.match(r"(?:is|has|holds|nests|uses|goes|indents|cannot) ", text) else f"cannot be read ({text})"


def read(root: Path, commit: str = "", *, everything: bool = False, near: str = "", now: Project | None = None) -> Project:
    """What the files of a folder say about its packages: those on the disk, or those of a commit. With `everything`, those of examples too."""
    return _Reading(root, commit, everything, near, now).run()


def _upward(folder: Path) -> Iterator[Path]:
    """The folders above one that its project can reach to: up to the top of its repository, or without Git up to a home folder, which is no project."""
    try:
        top = (_provenance.git(folder, "rev-parse", "--show-toplevel", check=False) or "").strip()
    except ValueError:  # Without Git.
        top = ""
    bound = Path(top).resolve() if top else None
    for place in folder.parents if folder != bound else ():
        if not bound and place in (Path.home(), Path(place.anchor)):
            return
        yield place
        if place == bound:
            return


def _speaks_of(place: Path) -> set[str]:
    """The ecosystems that the files right inside a folder have to do with."""
    try:
        names = os.listdir(place)
    except OSError:
        return set()
    return {_files.manifest(name) or _files.lockfile(name) or "npm" * (name in _files.SETTINGS) for name in names} - {""}


def _open(found: Project) -> set[str]:
    """The ecosystems for whose manifests a folder has no lockfile. Only its own manifests count, or all below it where it has none itself."""
    files = [(kind, posixpath.dirname(file)) for file in found.files.names if file not in found.aside and (kind := _files.manifest(file))]
    return {kind for kind, folder in [pair for pair in files if not pair[1]] or files if found.lock_in(kind, folder) is None}


def whole(folder: Path, *, everything: bool = False) -> Project:
    """The project that a folder belongs to: its own, or for a member of a workspace the whole of that, whose lockfile and settings count for it."""
    found = read(folder, everything=everything)
    if not any(_files.manifest(file) or _files.lockfile(file) for file in found.files.names):  # It holds sources, or what other tools go by.
        home = next((place for place in _upward(folder) if _speaks_of(place)), None)
        if home is None:
            return found
        found = read(home, everything=everything, near=folder.relative_to(home).as_posix())
    lacking = _open(found)
    kinds = {kind for file in found.files.names if "/" not in file and (kind := _files.manifest(file))} or lacking
    for place in _upward(found.root) if kinds else ():
        if not kinds & _speaks_of(place):
            continue
        project, inside = read(place, everything=everything, near=folder.relative_to(place).as_posix()), found.root.relative_to(place).as_posix()
        taken_in = any(project.workspace_of(kind, inside) not in (None, inside) and project.run_in(kind, inside) != inside for kind in kinds)  # Whatever older lockfile lies in it.
        if taken_in or any(project.lock_of(row) for row in project.wanted if row.ecosystem in lacking and row.file.startswith(f"{inside}/") and row.file not in project.requirements):
            return project
    return found
