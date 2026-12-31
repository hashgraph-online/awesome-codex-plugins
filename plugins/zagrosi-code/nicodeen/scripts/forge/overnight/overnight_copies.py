"""Copies of what Git could not bring back: the files it ignores, such as a local database, an order book or `.env`."""
from __future__ import annotations

from collections.abc import Collection, Iterator
from datetime import datetime
import filecmp
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import time
from typing import Any

from ..changes import provenance as _provenance
from ..core import policy as _policy
from ..core import tool_files as _tool_files
from ..undo import undo_save as _undo_save
from . import unattended as _unattended

FOLDER = "copies"
MOST_BYTES, MOST_FILES = 200 * 1024 * 1024, 2000
# What tools write and can write again.
MADE = frozenset({
    *_tool_files.CACHE_DIRECTORIES, "node_modules", "bower_components", ".venv", "venv", "site-packages", ".tox", ".nox", ".eggs",
    "dist", "build", "out", "target", "bin", "obj", "coverage", "htmlcov", ".nyc_output", "test-results", "playwright-report", ".next",
    ".nuxt", ".output", ".svelte-kit", ".astro", ".angular", ".vite", ".parcel-cache", ".turbo", ".cache", ".gradle", ".dart_tool",
    ".terraform", "pods", "deriveddata", ".git", *_policy.STATE_DIRS})
MADE_FILES = re.compile(r"\.(?:pyc|pyo|o|class|log|tsbuildinfo|egg-info)$|^(?:\.ds_store|thumbs\.db|\.coverage)$"
                        r"|(?:^|[._-])\w*cache(?:[._-]|$)", re.I)


def _made(name: str) -> bool:
    path = PurePosixPath(name)
    return any(part.casefold() in MADE for part in path.parts) or bool(MADE_FILES.search(path.name))


def ignored(root: Path, own: Collection[str]) -> tuple[list[str], dict[str, str]]:
    """The files Git ignores here that no tool could make again, and each folder or file of them that cannot be copied, with
    why. `own` are the project's paths, whose records a run writes itself, also where Git ignores the whole project. In another
    checkout someone else works, so nothing there is copied, or named in the morning."""
    others = {Path(os.path.relpath(other, root)).as_posix() for other in _unattended.nested(root)}

    def mine(name: str) -> bool:
        return any(name.rstrip("/") == path or name.startswith(f"{path}/") for path in (*own, *others))

    listed = str(_provenance.git(root, "ls-files", "-z", "--others", "--ignored", "--directory", "--exclude-standard"))
    found: dict[str, dict[str, int]] = {}
    left: dict[str, str] = {}
    for name in sorted(filter(None, listed.split("\0"))):  # Git names a folder and what is in it, the folder first here.
        if (name != "./" and not _made(name) and not mine(name)
                and not any(name.startswith(folder) for folder in found if folder.endswith("/"))):
            found[name] = {file: size for file, size in _files(root, name, others, left) if not mine(file)}
    taken: list[str] = []
    room = MOST_BYTES
    for name, files in sorted(found.items(), key=lambda item: sum(item[1].values())):
        if (size := sum(files.values())) <= room and len(taken) + len(files) <= MOST_FILES:
            taken, room = [*taken, *files], room - size
        else:
            left[name] = f"{size / 1e6:,.0f} MB"
    return sorted(taken), left


def _files(root: Path, name: str, others: Collection[str], left: dict[str, str]) -> Iterator[tuple[str, int]]:
    """The files at a path, by their own path, each with its size. Other checkouts and folders that tools make are passed over;
    links, and what this user cannot read, go into `left`."""
    def closed(error: OSError) -> None:
        left[f"{Path(os.fsdecode(error.filename)).relative_to(root).as_posix()}/"] = "not readable"

    walked = os.walk(root / name, onerror=closed) if name.endswith("/") else [(str((root / name).parent), [], [Path(name).name])]
    for folder, folders, files in walked:
        folders[:] = [entry for entry in folders if entry.casefold() not in MADE
                      and Path(folder, entry).relative_to(root).as_posix() not in others]
        for path in (Path(folder, entry) for entry in (*folders, *files) if not MADE_FILES.search(entry)):
            own = path.relative_to(root).as_posix()
            if path.is_symlink():
                left[own] = "a link"
            elif path.is_file() and not os.access(path, os.R_OK):
                left[own] = "not readable"
            elif path.is_file():
                yield own, path.stat().st_size


def make(root: Path, own: Collection[str], folder: Path) -> dict[str, Any]:
    """Copy them before the first session, into a folder of this run's own: the user may still need what an earlier run copied.
    Returns their names, what was too much, and that folder."""
    _tidy(root, folder / FOLDER)
    taken, left = ignored(root, own)
    (folder / FOLDER).mkdir(parents=True, exist_ok=True)
    place = Path(tempfile.mkdtemp(prefix=f"{datetime.now():%Y-%m-%d}-", dir=folder / FOLDER))
    for name in taken:
        (place / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, place / name)
    return {"taken": taken, "left": sorted(left), "folder": str(place)}


def _tidy(root: Path, folder: Path) -> None:
    """Drop the copies of each earlier run of which nothing has changed since, or that are as old as undo's oldest states."""
    for place in folder.iterdir() if folder.is_dir() else ():
        names = [path.relative_to(place).as_posix() for path in place.rglob("*") if path.is_file()]
        if time.time() - place.stat().st_mtime > _undo_save.KEEP_DAYS * 86400 or not changed(root, place, names):
            shutil.rmtree(place, ignore_errors=True)  # What cannot go now is looked at again by the next run.


def changed(root: Path, place: Path, taken: Collection[str]) -> list[dict[str, str]]:
    """Which of them are not what they were, and where the copy from before the run is."""
    found = []
    for name in taken:
        path, copy = root / name, place / name
        if copy.is_file() and not (path.is_file() and filecmp.cmp(path, copy, shallow=False)):
            found.append({"path": name, "how": "changed" if path.exists() else "is gone", "copy": str(copy)})
    return found
