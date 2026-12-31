"""Which of a project's files a saved state takes in, and why it leaves the others out."""

from __future__ import annotations

import os
import re
import stat
from collections import Counter
from collections.abc import Iterable, Iterator
from contextlib import suppress
from itertools import pairwise
from pathlib import Path
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage
from .undo_store import Store, UndoError, fold_name, run_git, split_names

FILE_LIMIT = 20 * 1024 * 1024  # A larger file is left out, and named.
IGNORED_LIMIT = 1024 * 1024  # Git-ignored files outside ignored folders, such as .env, are kept up to this size,
IGNORED_FILES = 200  # and up to this many, the smallest first.
# What an undo leaves alone: nicodeen's hook state, and the host's settings, which hold its hooks and permissions.
_STATE = "|".join(map(re.escape, _policy.STATE_DIRS))
HOOK_STATE = re.compile(rf"(?:.*/)?(?:{_STATE})/(?:{'|'.join(map(re.escape, _policy.HOOK_FOLDERS))})/", re.I)
SETTINGS = re.compile(rf"(?:.*/)?(?:(?:{_STATE})/guardrails\.json|\.claude/settings(?:\.local)?\.json"
                      r"|\.codex/(?:hooks\.json|config\.toml))$", re.I)
UNREADABLE = "unreadable"


def folders_above(name: str) -> Iterator[str]:
    """Each folder above a path, the nearest first."""
    while name := name.rstrip("/").rpartition("/")[0]:
        yield name


def lineage(name: str) -> list[str]:
    return [name.rstrip("/"), *folders_above(name)]


def folders_of(names: Iterable[str]) -> set[str]:
    """The folders among some paths and above them, each with a slash at the end."""
    nearest = {name[:name.rfind("/") + 1] for name in names}
    return {f"{folder}/" for name in nearest if name for folder in lineage(name)}


class Folders:
    """What the project's folders hold, as the disk spells it, each read once."""

    def __init__(self, root: Path):
        self.root = root
        self.read: dict[str, dict[str, bool] | None] = {}
        self.folded: dict[str, dict[str, str]] = {}
        self.known = {"": ""}

    def entries(self, folder: str) -> dict[str, bool] | None:
        """The names in a folder, each with whether it is a folder too; None when it cannot be read."""
        if folder not in self.read:
            try:
                with os.scandir(self.root / folder) as listing:
                    self.read[folder] = {entry.name: entry.is_dir(follow_symlinks=False) for entry in listing}
            except OSError:
                self.read[folder] = None
        return self.read[folder]

    def spelled(self, name: str) -> str:
        """The path of something that is there, as the disk spells it. Where a disk takes names in another letter case,
        or with accents written another way, for the same, Git lists a file renamed that way under its old name, or
        under both."""
        above, _, last = name.rpartition("/")
        if above not in self.known:
            self.known[above] = self.spelled(above)
        folder = self.known[above]
        entries = self.entries(folder) or {}
        if last not in entries:
            if folder not in self.folded:
                self.folded[folder] = {fold_name(entry): entry for entry in entries}
            last = self.folded[folder].get(fold_name(last), last)
        return f"{folder}/{last}" if folder else last

    def empty(self, listed: Iterable[str]) -> list[str]:
        """The folders that hold nothing at all, which Git passes over; `listed` is what it did not."""
        listed = {name.rstrip("/") for name in listed}
        holding = {"", *(folder for name in listed for folder in folders_above(name))}
        waiting, found = list(holding), []
        while waiting:
            folder = waiting.pop()
            entries = self.entries(folder)
            if folder and entries == {}:
                found.append(f"{folder}/")
            for name in (name for name, is_folder in (entries or {}).items() if is_folder and name != ".git"):
                path = f"{folder}/{name}" if folder else name
                if path not in holding and path not in listed and not _storage.linked(self.root / path):
                    waiting.append(path)
        return sorted(found)


def _listed(store: Store) -> tuple[dict[str, bool], list[str], list[str]]:
    """The project's files as its Git sees them, tracked or not ignored, each with whether it is a repository of its own;
    its ignored paths, a folder as one; and the folders Git could not open."""
    closed: list[str] = []
    # Without a repository, one with no index lists every file as untracked, by the project's own ignore files.
    env = None if store.in_git else store.environment(store.folder / "no-index")

    # A repository that came from another disk may take two names for one that are two files here.
    apart = () if store.folds else ("-c", "core.ignorecase=false")

    def listing(*args: str) -> list[str]:
        return split_names(run_git(store.root, *apart, "ls-files", "-z", *args, "--exclude-standard", env=env, closed=closed))

    files = {}
    for entry in listing("-t", "--stage", "--cached", "--others"):
        if entry.startswith("? "):
            files[entry[2:]] = entry.endswith("/")
        else:
            said, _, name = entry.partition("\t")
            files[name] = said.split(" ")[1] == "160000"
    ignored = listing("--others", "--ignored", "--directory")
    # A folder that holds only ignored files, but is not ignored itself, comes before each of them.
    ignored = [name for name, after in pairwise([*ignored, ""]) if name != "./" and not (name.endswith("/") and after.startswith(name))]
    if "." in closed:
        raise UndoError("undo-closed-folder", f"{store.root} cannot be listed; make it readable.")
    return files, ignored, closed


def scan_files(store: Store, barred: dict[str, str] | None = None) -> tuple[list[str], dict[str, Any]]:
    """The paths a state takes in, and its facts: `ignored`, those of them that Git ignores; `left_out`, the others, with
    why, and `stamps`, the size and time of each of those that is a file; `modes`, the permissions of files and folders, of
    which Git keeps two; and `empty`, the folders that hold nothing. What is `barred` is left out for the reason given."""
    files, ignored, closed = _listed(store)
    disk, links, hidden, top = Folders(store.root), {"": False}, set(ignored), f"{store.root}{os.sep}"
    left_out = dict.fromkeys(closed, UNREADABLE)
    seen: dict[str, os.stat_result] = {}
    small: list[tuple[int, str]] = []
    replaced: set[str] = set()
    for name in (*files, *ignored):
        if HOOK_STATE.match(name):
            continue
        try:
            # Git still tracks a file whose folder became a link; what stands there belongs elsewhere.
            if through_link(store, name.rstrip("/").rpartition("/")[0], links):
                continue
            info = os.lstat(top + name)
        except (FileNotFoundError, NotADirectoryError):
            continue  # Tracked and deleted: the state does not hold it.
        except OSError:  # In a folder closed to this user, so nobody can tell what is there.
            left_out[next((f"{folder}/" for folder in folders_above(name) if os.path.lexists(top + folder)), name)] = UNREADABLE
            continue
        is_folder = stat.S_ISDIR(info.st_mode)
        if is_folder and not files.get(name, True):
            replaced.add(name)  # Tracked as a file: Git lists what the folder in its place holds, if anything.
            continue
        spelled = disk.spelled(name.rstrip("/")) + ("/" if is_folder else "")
        if spelled in seen:
            continue
        seen[spelled] = info
        why = barred and next((barred[part] for part in map(store.same, lineage(spelled)) if part in barred), None)
        if why := why or _left_out(top + spelled, spelled, info, name in hidden):
            left_out[spelled] = why
        elif name in hidden:
            small.append((info.st_size, spelled))
    for _, name in sorted(small)[IGNORED_FILES:]:
        left_out[name] = f"ignored by Git, beyond the {IGNORED_FILES} smallest"
    taken, modes = [name for name in seen if name not in left_out], {}
    empty = disk.empty(name for name in (*files, *ignored, *left_out) if name not in replaced)
    if os.name == "posix":
        modes = {name: stat.S_IMODE(seen[name].st_mode) for name in taken if stat.S_ISREG(seen[name].st_mode)}
        for folder in folders_of((*taken, *empty)):
            with suppress(OSError):  # Gone meanwhile.
                modes[folder] = stat.S_IMODE(os.lstat(top + folder).st_mode)
    return taken, {"ignored": sorted(name for _, name in small if name not in left_out), "left_out": left_out,
                   "stamps": {name: [seen[name].st_size, seen[name].st_mtime_ns] for name in left_out
                              if name in seen and not name.endswith("/")},
                   "modes": _permissions(modes), "empty": empty}


def _left_out(path: str, name: str, info: os.stat_result, hidden: bool) -> str | None:
    """Why a state does not take a path in, or None when it does."""
    if SETTINGS.match(name):
        return "settings of the agent, which undo leaves alone"
    if stat.S_ISDIR(info.st_mode):
        return "a folder Git ignores" if hidden else "a repository of its own"
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
        return "not a regular file"
    if info.st_size > FILE_LIMIT:
        return f"over {FILE_LIMIT // 1024 // 1024} MB"
    if hidden and info.st_size > IGNORED_LIMIT:
        return f"ignored by Git and over {IGNORED_LIMIT // 1024 // 1024} MB"
    # Asking costs more than all else here, so only where not everyone may read; `observe` finds the rest.
    if stat.S_ISREG(info.st_mode) and info.st_mode & 0o444 != 0o444 and not os.access(path, os.R_OK):
        return UNREADABLE
    return None


def stands(root: Path, name: str) -> bool:
    """Whether something is at a path itself, and not behind a link that took the place of a folder."""
    return os.path.lexists(root / name) and not any(_storage.linked(root / folder) for folder in folders_above(name))


def through_link(store: Store, folder: str, links: dict[str, bool]) -> bool:
    if folder not in links:
        links[folder] = through_link(store, folder.rpartition("/")[0], links) or _storage.linked(store.root / folder)
    return links[folder]


def _permissions(found: dict[str, int]) -> dict[str, Any]:
    """The permissions: the `usual` ones of a plain and of a runnable file, which Git tells apart, and of a folder, and the
    `other` ones by path."""
    kinds = {name: 2 if name.endswith("/") else mode & 0o100 != 0 for name, mode in found.items()}
    usual = []
    for kind in range(3):
        common = Counter(mode for name, mode in found.items() if kinds[name] == kind).most_common(1)
        usual.append(common[0][0] if common else None)
    return {"usual": usual, "other": {name: mode for name, mode in found.items() if mode != usual[kinds[name]]}}
