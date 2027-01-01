"""The packages on the disk, in `node_modules` and in virtual environments, which can lag behind the lockfile or hold more than it."""

from __future__ import annotations

import json
import posixpath
import re
from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from ..core import storage as _storage
from . import package_projects as _projects
from . import package_rows as _rows
from . import version_ranges as _ranges

Name = tuple[str, str]  # Ecosystem and name.
Copies = tuple[str, str, set[str], set[str], str]  # The folder, the name, the versions on the disk, those that the lockfiles there allow, and the file that nobody may have installed there.
ENVIRONMENTS = (".venv", "venv")
OWN = {"uv", "poetry", "pipenv"}  # Of these two, they make the first alone.
SHARED = ("node_modules/.pnpm/node_modules", "node_modules/.bun/node_modules")  # Where pnpm and Bun link what came along with other packages.
REQUIRES = re.compile(r"^Requires-Dist:\s*([\w.-]+)(?![^\n]*\bextra\s*==)", re.M)


class Disk(NamedTuple):
    """How the packages on the disk differ from those in the lockfiles."""

    old: list[str]  # What plainly lags behind.
    loose: dict[str, list[str]]  # By requirements file or lockfile, what differs from it, where nobody can tell whether it was ever installed there.
    seen: bool  # Whether the disk holds any of the packages in question.


class Left(NamedTuple):
    """Packages that a lockfile gave up and that still lie on the disk, by name and version."""

    lock: _rows.Lock
    packages: dict[str, str]
    wanted: dict[str, str]  # Those that something there may need all the same.


def of_npm(root: Path, file: str, name: str, *, along: bool = False, top: str = "") -> dict[str, Any]:
    """The package.json of the copy that code beside a file gets, `along` one that other packages brought in; empty where none lies there or above it, up to the folder `top`."""
    root = root.resolve()
    for folder in _projects.above(posixpath.dirname(file)):
        if top and folder != top and not folder.startswith(f"{top}/"):
            break
        for modules in ("node_modules", *(SHARED if along else ())):
            try:
                place = (root / folder / modules / name / "package.json").resolve(strict=True)  # pnpm links to its store, which stands in the project too.
                data = json.loads(_storage.read_no_follow(str(place), 1024 * 1024)) if place.is_relative_to(root) else None
            except (OSError, ValueError, RuntimeError):  # Up to Python 3.12 a link to itself raises the last one.
                continue
            if isinstance(data, dict) and isinstance(data.get("version"), str):
                return data
    return {}


def _environments(root: Path, folder: str, names: Iterable[str] = ENVIRONMENTS) -> Iterator[tuple[str, str, Path]]:
    """What the virtual environments right inside a folder hold: name, version and the folder with the records of each package."""
    for environment in names:
        for inside in ("[Ll]ib*/site-packages", "[Ll]ib*/*/site-packages"):  # Windows, then the others.
            for place in sorted((root / folder / environment).glob(f"{inside}/*.dist-info")):
                title, _, version = place.name.removesuffix(".dist-info").partition("-")
                yield _rows.python_name(title), version, place


def of_python(root: Path, files: Iterable[str]) -> dict[str, list[tuple[str, Path]]]:
    """What the virtual environments beside these files or above them hold: by name, the version of each copy and the folder with its records."""
    found = defaultdict(list)
    for folder in dict.fromkeys(folder for file in files for folder in _projects.above(posixpath.dirname(file))):
        for name, version, place in _environments(root, folder):
            found[name].append((version, place))
    return dict(found)


def _versions(lock: _rows.Lock) -> dict[Name, set[str]]:
    """The versions of each package that a lockfile holds from a registry."""
    found = defaultdict(set)
    for held in lock.held:
        if not held.local:
            found[held.ecosystem, held.name].add(held.version)
    return found


def moved(project: _projects.Project, before: _projects.Project | None) -> dict[str, set[Name]]:
    """For each lockfile that counts, the packages that it holds in other versions than before, or gives to a manifest in another one; without a before, all of them."""
    old = {lock.file: _versions(lock) for lock in before.locks} if before else {}
    found = {lock.file: {name for name, versions in _versions(lock).items() if versions != old.get(lock.file, {}).get(name)} for lock in project.locks}
    chosen = before.chosen() if before else {}
    for key, now in project.chosen().items() if before else ():
        for held in now.values() if chosen.get(key, now).keys() != now.keys() else ():
            found[held.file].add((held.ecosystem, held.name))
    return found


def _top(lock: _rows.Lock) -> str:
    """The folder of the project that a lockfile of npm packages belongs to. No copy above it counts, since that one is another project's."""
    return "" if lock.tool == "rush" else posixpath.dirname(lock.file)


def _npm_copies(project: _projects.Project, lock: _rows.Lock, names: Iterable[Name]) -> Iterator[Copies]:
    """For each package of one lockfile, where it lies, the versions there and those that it may have."""
    top, held = _top(lock), _versions(lock)
    asked = defaultdict(list)
    for row in project.wanted:
        if row.ecosystem == "npm" and row.kind != "peerDependencies" and row.kind not in _rows.PINS and project.lock_of(row) is lock:  # Those two only say what others may have.
            asked[row.name].append(row)
    for _, name in sorted(names):
        chosen = [(row, found) for row in asked[name] if (found := project.installed(row))]
        for row, found in chosen:
            yield posixpath.dirname(row.file), name, {of_npm(project.root, row.file, row.alias or name, top=top).get("version", "")} - {""}, {found.version}, ""
        if not chosen and ("npm", name) not in project.names:  # It came along with others. The project's own package lies there as it is now, whatever they take from the registry.
            yield posixpath.dirname(lock.file), name, {of_npm(project.root, lock.file, name, along=True, top=top).get("version", "")} - {""}, held["npm", name], ""


def _shared(project: _projects.Project) -> dict[str, tuple[list[_rows.Lock], list[tuple[str, str, Path]]]]:
    """For each folder with a virtual environment, the lockfiles whose packages may lie in it, and what does."""
    found: dict[str, tuple[list[_rows.Lock], list[tuple[str, str, Path]]]] = {}
    own = {posixpath.dirname(lock.file) for lock in project.locks if lock.tool in OWN}  # Beside the one that they made, another is left from before.
    for lock in project.locks:
        for folder in _projects.above(posixpath.dirname(lock.file)) if lock.ecosystem == "pypi" else ():
            if folder not in found:
                found[folder] = [], folder in own and list(_environments(project.root, folder, ENVIRONMENTS[:1])) or list(_environments(project.root, folder))
            if found[folder][1]:
                found[folder][0].append(lock)
                break
    return {folder: (locks, rows) for folder, (locks, rows) in found.items() if locks}


def _belongs(lock: _rows.Lock, folder: str, rows: list[tuple[str, str, Path]]) -> bool:
    """Whether the environment of a folder is surely that of a lockfile: a requirements file may stand in any folder below, and a tool that calls its own `.venv` may keep it elsewhere."""
    return lock.tool == "pip" or posixpath.dirname(lock.file) == folder and (lock.tool not in OWN or f"/{folder}/{ENVIRONMENTS[0]}/".replace("//", "/") in rows[0][2].as_posix())


def _python_copies(project: _projects.Project, names: Mapping[str, Collection[Name]], before: _projects.Project | None) -> Iterator[Copies]:
    """The same for Python, where lockfiles that share an environment may each hold a version of their own: a copy that suits one of those that moved is no old one.

    What uv, Poetry, PDM or Pipenv locked stands in the environment beside its lockfile; one in a folder above may be there for something else. A requirements file
    may never have been installed there, unless the environment has just what the file asked for before.
    """
    was = {lock.file: _versions(lock) for lock in before.locks} if before else {}
    for folder, (locks, rows) in _shared(project).items():
        now, ruled = {lock.file: _versions(lock) for lock in locks}, any(lock.tool != "pip" for lock in locks)
        for name in sorted({name for lock in locks for name in names.get(lock.file, ())}):
            asking = [lock for lock in locks if name in names.get(lock.file, ())]
            here, locked = {version for title, version, _ in rows if title == name[1]}, set().union(*(now[lock.file].get(name, set()) for lock in asking))
            given_up = set().union(*(was.get(lock.file, {}).get(name, set()) for lock in asking)) - locked
            apart = not any(_belongs(lock, folder, rows) for lock in asking)
            loose = apart or all(lock.tool == "pip" for lock in asking) and (ruled or not here & given_up)
            if before or apart or not (loose and ruled):
                yield folder, name[1], here, locked, asking[0].file if loose else ""


def _suits(ecosystem: str, copy: str, versions: Iterable[str]) -> bool:
    """Whether a copy has one of these versions, in whatever spelling."""
    return any(_ranges.allows(ecosystem, ("==" if ecosystem == "pypi" else "") + version, copy) is not False for version in versions)


def behind(project: _projects.Project, names: Mapping[str, Collection[Name]], before: _projects.Project | None = None) -> Disk:
    """Which packages the disk holds in another version than their lockfiles, of those that `moved` lists for each."""
    old: dict[str, None] = {}
    loose: dict[str, dict[str, None]] = defaultdict(dict)
    seen, found = False, [("npm", *row) for lock in project.locks if lock.ecosystem == "npm" for row in _npm_copies(project, lock, names.get(lock.file, ()))]
    for ecosystem, folder, name, here, locked, file in [*found, *(("pypi", *row) for row in _python_copies(project, names, before))]:
        seen = seen or bool(here)
        if here and not any(_suits(ecosystem, copy, locked) for copy in here):
            (loose[file] if file else old)[f"{name} {' and '.join(sorted(here))} instead of {' or '.join(sorted(locked))}" + (f" in {folder}" if folder else "")] = None
    return Disk(list(old), {file: list(texts) for file, texts in loose.items()}, seen)


def _given_up(project: _projects.Project, locks: list[_rows.Lock], before: _projects.Project) -> dict[str, tuple[_rows.Lock, set[str]]]:
    """The packages that these lockfiles held before and that nothing beside them holds or asks for now: by name, the lockfile and the versions from then."""
    files, was = {lock.file for lock in locks}, {lock.file: _versions(lock) for lock in before.locks}
    stays = {row.name for lock in locks for row in lock.held} | {name for ecosystem, name in project.names if ecosystem == locks[0].ecosystem}
    stays |= {name for row in project.wanted if row.ecosystem == locks[0].ecosystem and ((lock := project.lock_of(row)) is None or lock.file in files) for name in (row.name, row.alias)}
    return {name: (lock, versions) for lock in locks for (_, name), versions in was.get(lock.file, {}).items() if name not in stays}


def _by_hand(rows: list[tuple[str, str, Path]], known: Collection[str], gone: Mapping[str, str]) -> set[str]:
    """Those of the packages that are gone which something asks for that no lockfile knows, so somebody installed it there."""
    waiting, found = [place for name, _, place in rows if name not in known and name not in gone], set()
    for place in waiting:
        try:
            head = _storage.read_no_follow(str(place / "METADATA"), 4 * 1024 * 1024).decode("utf-8", "replace").replace("\r\n", "\n").partition("\n\n")[0]
        except (OSError, ValueError):
            continue
        for name in {_rows.python_name(title) for title in REQUIRES.findall(head)} & gone.keys() - found:
            found.add(name)
            waiting += [other for title, _, other in rows if title == name]
    return found


def left_over(project: _projects.Project, before: _projects.Project) -> list[Left]:
    """What the lockfiles gave up and the disk still has in the version from then, where the project's own code finds it: the checks here do too, and a fresh install does not have it."""
    found = []
    for lock in project.locks:
        gone = {}
        for name, (_, versions) in _given_up(project, [lock], before).items() if lock.ecosystem == "npm" else ():
            copy = of_npm(project.root, lock.file, name, top=_top(lock))
            if copy.get("version") in versions and copy.get("name", name) == name:
                gone[name] = copy["version"]
        found += [Left(lock, gone, {})] if gone else []
    for folder, (locks, rows) in _shared(project).items():
        given_up = _given_up(project, locks, before)
        gone = {name: version for name, version, _ in rows if name in given_up and _suits("pypi", version, given_up[name][1])}
        known = {row.name for lock in locks if lock.whole for row in lock.held} | {name for _, name in project.names}  # A list written by hand leaves out what its packages need.
        kept = _by_hand(rows, known, gone) if gone else set()
        for lock in locks:
            mine = {name: version for name, version in sorted(gone.items()) if given_up[name][0] is lock}
            stays = kept if lock.whole and _belongs(lock, folder, rows) else mine.keys()  # What somebody wrote by hand does not say what comes along.
            found += [Left(lock, {name: mine[name] for name in mine if name not in stays}, {name: mine[name] for name in mine if name in stays})] if mine else []
    return found
