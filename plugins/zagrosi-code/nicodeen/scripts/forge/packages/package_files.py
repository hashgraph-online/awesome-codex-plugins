"""Which files say something about a project's packages, on the disk or in a commit, and which of them stand for another project."""

from __future__ import annotations

import json
import os
import posixpath
import re
import tomllib
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Any, NamedTuple

from ..changes import provenance as _provenance
from ..core import storage as _storage
from ..plan import evidence as _evidence
from . import package_locks as _locks
from . import package_yaml as _yaml

# pnpm reads a package.yaml or a package.json5 too.
MANIFESTS = {"package.json": "npm", "package.yaml": "npm", "package.json5": "npm", "pyproject.toml": "pypi", "setup.cfg": "pypi", "setup.py": "pypi", "Pipfile": "pypi", "hatch.toml": "pypi"}
REQUIREMENTS = re.compile(r"(?:.*[-_.])?(?:requirements|constraints)(?:[-_.].*)?\.(?:txt|in|lock)")  # Rye writes a `requirements.lock`.
LISTS = {"requirements", "reqs", "constraints"}  # Folders of such files under any name, as in `requirements/base.txt`.
SETTINGS = {"pnpm-workspace.yaml", ".yarnrc.yml"}
INDEXES = {".npmrc", ".yarnrc", "bunfig.toml", ".bunfig.toml", "uv.toml", "pdm.toml", "poetry.toml", "pip.conf", "pip.ini"}  # Files that only say which registries are asked.
BESIDE = {"tox.ini", "tox.toml", "noxfile.py", ".pre-commit-config.yaml"}  # Files that install packages of their own.
# Files that run commands, and all those that may hold one. A command may install packages of its own.
RUNS = "|".join((r"\.(?:sh|bash|zsh|ps1|cmd|bat|mk)$", r"(?:^|/)(?:(?:GNU)?[mM]akefile|[jJ]ustfile|(?:Proc|Jenkins|Vagrant)file|(?:[^/]*[-.])?(?:[dD]ocker|[cC]ontainer)file(?:[-.][^/]*)?|tox\.ini)$",
                 r"(?:^|/)(?:\.husky/[^/_]+|(?:bin|ci|scripts?|tools|\.githooks)/[^/.]+)$"))
COMMANDS = re.compile(rf"{RUNS}|\.(?:ya?ml|ipynb)$|(?:^|/)(?:(?:devcontainer|package|vercel)\.json|(?:pyproject|tox|hatch|netlify|fly)\.toml)$")
OF_YARN = re.compile(r"(?:^|/)\.yarn/(?:releases|plugins)/.+\.[cm]?js$")  # Code that a project keeps and that yarn runs at each command.
RUNTIMES = {".nvmrc": "npm", ".node-version": "npm", ".python-version": "pypi"}
# Folders that stand in for other projects: what they ask for is no part of this one.
FIXTURES = {"fixtures", "__fixtures__", "testdata", "__testdata__"}
MODELS = {"example", "examples", "sample", "samples", "template", "templates", "vendor", "third_party"}
# A manifest in one of these is somebody's test case or build result, unless it has a lockfile of its own.
TESTS, BUILT = {"test", "tests", "__tests__", "spec"}, {"build", "dist"}
# What other package managers ask for and hold. None of these is read here, and the reports say so.
OTHERS = {
    "Cargo": ("Cargo.toml", "Cargo.lock"), "Go": ("go.mod", "go.sum"), "Bundler": ("Gemfile", "Gemfile.lock", "gems.rb", "gems.locked"), "Composer": ("composer.json", "composer.lock"),
    "Maven": ("pom.xml",), "Gradle": ("build.gradle", "build.gradle.kts", "libs.versions.toml", "gradle.lockfile"), "SwiftPM": ("Package.swift", "Package.resolved"),
    "NuGet": ("packages.config", "packages.lock.json", "Directory.Packages.props"), "CocoaPods": ("Podfile", "Podfile.lock"), "pub": ("pubspec.yaml", "pubspec.lock"),
    "Hex": ("mix.exs", "mix.lock"), "Deno": ("deno.json", "deno.jsonc", "deno.lock"), "conda": ("environment.yml", "environment.yaml", "conda-lock.yml", "pixi.toml", "pixi.lock")}
_OTHER = {name: tool for tool, names in OTHERS.items() for name in names}


class Files(NamedTuple):
    """The files that matter here, the repositories inside this one, which Git keeps apart, and why a folder was not opened."""

    names: list[str]
    nested: list[str]
    closed: list[str]
    skipped: frozenset[str] = frozenset()  # Files that a sparse checkout left out.
    fresh: frozenset[str] = frozenset()  # Files that Git does not know yet,
    loose: frozenset[str] = frozenset()  # and those of them that may hold commands.


def above(folder: str) -> list[str]:
    """A folder and every one above it, up to the project's own, which is the empty name."""
    places = [folder]
    while folder:
        folder = posixpath.dirname(folder)
        places.append(folder)
    return places


def manifest(file: str) -> str:
    """The ecosystem of a file that says what a project asks for; nothing for any other file."""
    folder, name = posixpath.split(file)
    listed = REQUIREMENTS.fullmatch(name) or name.endswith((".txt", ".in")) and LISTS & set(folder.split("/"))
    return MANIFESTS.get(name) or ("pypi" if listed else "")


def lockfile(file: str) -> str:
    """The ecosystem of a lockfile; nothing for any other file."""
    return _locks.LOCKFILES[known][1] if (known := _locks.usual(file)) else ""


def parsed(file: str, text: str) -> dict[str, Any]:
    """A JSON, YAML or TOML file as a map; ValueError where it holds none."""
    data = {".json": json.loads, ".json5": _yaml.load_json, ".yaml": _yaml.load, ".yml": _yaml.load}.get(posixpath.splitext(file)[1], tomllib.loads)(text)
    if not isinstance(data, dict):
        raise ValueError("holds no map")
    return data


def other(file: str) -> str:
    """The package manager of a file that is not read here: `Cargo` for a Cargo.lock."""
    name = posixpath.basename(file)
    return _OTHER.get(name) or ("NuGet" if name.endswith((".csproj", ".fsproj", ".vbproj")) else "")


def patched(file: str) -> str:
    """The package that a file of patch-package changes after each install: `patches/@acme+chart+1.2.0.patch`."""
    folder, name = posixpath.split(file)
    match = re.fullmatch(r"(?:@([^+]+)\+)?([^+]+)\+\d.*\.patch", name) if posixpath.basename(folder) == "patches" else None
    return (f"@{match[1]}/" if match[1] else "") + match[2] if match else ""


def archive(file: str) -> str:
    """The ecosystem of a package that lies in the project as an archive, from which an install takes it: a wheel, what `npm pack` writes, or a file of yarn's cache."""
    folder, name = posixpath.split(file)
    if {*FIXTURES, *TESTS} & set(folder.split("/")):
        return ""
    return "pypi" if name.endswith(".whl") else "npm" if name.endswith((".tgz", ".zip") if folder.endswith(".yarn/cache") or "-npm-" in name else ".tgz") else ""


def commands(file: str) -> bool:
    """Whether a file may hold commands."""
    return COMMANDS.search(file) is not None


def of_others(file: str) -> bool:
    """Whether a file lies in a folder of examples, tests or copies of other projects."""
    return bool({*FIXTURES, *MODELS, *TESTS} & set(posixpath.dirname(file).lower().split("/")))


def _matters(file: str) -> bool:
    name = posixpath.basename(file)
    return bool(manifest(file) or lockfile(file) or name in SETTINGS | INDEXES | BESIDE or name in RUNTIMES or other(file) or patched(file) or archive(file) or OF_YARN.search(file))


def _ignored(file: str, *, tracked: bool) -> bool:
    """Whether a folder of tools or of what they made holds a file. One named `build` may hold sources, where Git tracks them."""
    parts = Path(file).parts
    return _evidence.evidence_path_ignored(Path(*(part for part in parts if part not in BUILT)) if tracked else Path(file))


def walked(root: Path, closed: list[str]) -> Iterable[str]:
    """Every file below a folder that Git says nothing about."""
    for place, folders, names in _storage.walk(root, closed=lambda error: closed.append(f"{error.filename} could not be opened, so nothing in it was read")):
        inside = Path(place).relative_to(root)
        folders[:] = [name for name in folders if not _ignored((inside / name).as_posix(), tracked=False)]
        yield from ((inside / name).as_posix() for name in names)


def there(path: Path) -> bool:
    """Whether a file that Git tracks still is on the disk. One in a closed folder counts, so that reading it says why it cannot be."""
    try:
        return os.path.lexists(_storage.looked_up(path))
    except OSError:
        return True


def on_disk(root: Path) -> Files:
    """The files of a folder: those that Git tracks or does not ignore, or all of them where it knows none."""
    closed: list[str] = []
    errors: list[OSError] = []
    try:
        staged = _provenance.git_bytes(root, "ls-files", "-t", "--stage", "-z", check=False)
        loose = _provenance.git_bytes(root, "ls-files", "--others", "--exclude-standard", "-z", check=False, unread=errors)
    except ValueError:  # Without Git.
        staged = loose = None
    closed += [f"{error}, so nothing in it was read" for error in errors]
    rows = [(*about.split()[:2], file) for row in (staged or b"").split(b"\0") if row for about, _, file in [os.fsdecode(row).partition("\t")]]
    nested = sorted({file for _, mode, file in rows if mode == "160000"})
    names = {file for _, mode, file in rows if mode != "160000" and _matters(file) and not _ignored(file, tracked=True)}
    skipped = frozenset(file for tag, _, file in rows if tag == "S" and file in names)
    fresh = [file for name in (loose or b"").split(b"\0") if (file := os.fsdecode(name)) and not file.endswith("/") and not _ignored(file, tracked=False)]
    names.update(filter(_matters, fresh))
    if not rows and not loose:
        names = {file for file in walked(root, closed) if _matters(file)}
    return Files(sorted(file for file in names if file in skipped or there(root / file)), nested, closed, skipped, frozenset(fresh), frozenset(filter(commands, fresh)))


def in_commit(root: Path, commit: str) -> Files:
    """The files of the same folder as a commit has them."""
    rows = [os.fsdecode(row).partition("\t")[::2] for row in (_provenance.git_bytes(root, "ls-tree", "-r", "-z", commit) or b"").split(b"\0") if row]
    nested = [file for mode, file in rows if mode.startswith("160000")]
    return Files(sorted(file for mode, file in rows if not mode.startswith("160000") and _matters(file) and not _ignored(file, tracked=True)), nested, [])


def moved(root: Path, commit: str) -> set[str]:
    """The files that Git tracks and that differ between a commit and the disk."""
    options = ("--name-only", "--no-renames", "--relative", "--ignore-submodules=dirty", "-z", commit, "--")
    try:
        listed = _provenance.git_bytes(root, "diff", *options)
    except ValueError:  # A clone may lack the files of older commits. This one needs none of them, but counts a file that was only touched too.
        listed = _provenance.git_bytes(root, "diff-index", *options)
    return {os.fsdecode(name) for name in (listed or b"").split(b"\0") if name}


def counting(files: Collection[str], *, everything: bool = False, near: str = "") -> tuple[list[str], list[str]]:
    """The manifests, lockfiles and lists of versions of the project itself, and those that stand for other projects.

    With `everything` the second list keeps only fixtures: a change may bring packages into an example or a test project too.
    `near` is a folder that somebody pointed at: whatever its own path says, its files count.
    """
    locked = {posixpath.dirname(file) for file in files if lockfile(file)}
    mine, aside = [], []
    for file in files:
        kind = manifest(file)
        if not kind and not lockfile(file) and posixpath.basename(file) not in SETTINGS:
            continue
        folder = posixpath.dirname(file[len(near) + 1:] if near and file.startswith(f"{near}/") else file).lower()
        parts = set(folder.split("/"))
        own = any(place in locked and (TESTS | BUILT) & set(place.lower().split("/")) for place in above(posixpath.dirname(file)))
        listed = kind == "pypi" and posixpath.basename(file) not in MANIFESTS and not parts & BUILT  # `tests/requirements.txt` is what the tests need.
        stands_in = parts & FIXTURES or not everything and (parts & MODELS or parts & (TESTS | BUILT) and not own and not listed)
        (aside if stands_in else mine).append(file)
    return mine, aside
