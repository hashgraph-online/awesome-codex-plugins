"""What going back to a saved state would change in a project, and what stays as it is, with why."""

from __future__ import annotations

import os
import stat
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any, NamedTuple

from ..core import storage as _storage
from ..core.git_files import blob_id
from .undo_save import read_facts
from .undo_scan import FILE_LIMIT, UNREADABLE, folders_above, folders_of, lineage, through_link
from .undo_store import Store, fold_name, split_names

FIRST = 5  # Paths named for each reason undo leaves some alone.
IGNORED = "Git ignores it; name it with --path to undo it too"


class Entry(NamedTuple):
    """What Git's tree says of a file: its mode, and the name of its content."""
    mode: str
    blob: str

    @property
    def content(self) -> tuple[bool, str]:
        """Whether it is a link, and the name."""
        return self.mode == "120000", self.blob


class Change(NamedTuple):
    """What going back does to a path that differs, and Git's entry for it now and then, None where it is not there."""
    verb: str
    now: Entry | None
    then: Entry | None


@dataclass
class Plan:
    """What going back does. A folder, which holds nothing, is named with a slash at the end."""
    does: dict[str, str] = field(default_factory=dict)  # `changed`, `back` or `removed`, by path.
    now: dict[str, Entry] = field(default_factory=dict)  # The content it takes away,
    then: dict[str, Entry] = field(default_factory=dict)  # and the content it writes.
    modes: dict[str, int] = field(default_factory=dict)  # The permissions it sets.
    kept: dict[str, str] = field(default_factory=dict)  # Why each other path that differs stays as it is.
    ignored: set[str] = field(default_factory=set)  # The files Git ignores.
    stays: set[str] = field(default_factory=set)  # The folders that were there with nothing in them.

    def add(self, other: Plan) -> None:
        for mine, theirs in zip(vars(self).values(), vars(other).values()):
            mine.update(theirs)


@dataclass
class Present:
    """The project as it stands, and how each saved state differs from it."""
    store: Store
    tree: str
    facts: dict[str, Any]
    changed: dict[str, dict[str, Change]] = field(default_factory=dict)
    planned: dict[tuple[int, tuple[str, ...]], Plan] = field(default_factory=dict)
    read: dict[str, tuple[bool, str] | None] = field(default_factory=dict)

    @cached_property
    def entries(self) -> dict[str, Entry]:
        return tree_entries(self.store, self.tree)

    @cached_property
    def folders(self) -> set[str]:
        return folders_of((*self.entries, *self.facts["empty"]))

    def changes(self, tree: str) -> dict[str, Change]:
        if tree not in self.changed:
            self.changed[tree] = tree_changes(self.store, self.tree, tree)
        return self.changed[tree]

    def holds(self, name: str, entry: Entry) -> bool:
        """Whether a path that was left out stands as an entry has it."""
        if name not in self.read:
            self.read[name] = standing_content(self.store.root / name, entry.blob)
        return self.read[name] == entry.content

    def plan(self, state: dict[str, Any], names: Iterable[str] = ()) -> Plan:
        key = state["id"], tuple(names)
        if key not in self.planned:
            self.planned[key] = _plan(self, state, key[1])
        return self.planned[key]


def tree_entries(store: Store, tree: str) -> dict[str, Entry]:
    rows = (row.split("\t", 1) for row in split_names(store.git("ls-tree", "-r", "-z", tree)))
    return {name: Entry(*said.split(" ")[::2]) for said, name in rows}


def tree_changes(store: Store, now: str, then: str) -> dict[str, Change]:
    raw = split_names(store.git("diff-tree", "-r", "-z", "--raw", "--no-abbrev", "--no-renames", now, then)) if now != then else []
    found = {}
    for said, name in zip(raw[::2], raw[1::2]):
        mode, mode_then, blob, blob_then, status = said[1:].split(" ")
        verb = {"A": "back", "D": "removed"}.get(status, "changed")
        found[name] = Change(verb, None if verb == "back" else Entry(mode, blob), None if verb == "removed" else Entry(mode_then, blob_then))
    return found


def _plan(present: Present, state: dict[str, Any], names: tuple[str, ...]) -> Plan:
    """What going back to `state` would do. A path stays as it is where its present content is not saved, where the state
    could not tell whether it was there, or where Git ignores it and nobody named it."""
    store, now, then = present.store, present.facts, read_facts(present.store, state)
    changes = present.changes(state["tree"])
    asked = {store.same(name) for name in names}
    unsaved_then, unsaved = ({name.rstrip("/"): why for name, why in facts["left_out"].items()} for facts in (then, now))
    plan = Plan(ignored={*then["ignored"], *now["ignored"]}, stays={name.rstrip("/") for name in then["empty"]})

    def covered(name: str) -> bool:
        return not asked or any(store.same(part) in asked for part in lineage(name))

    def shut(name: str) -> bool:
        return any(unsaved.get(folder) == UNREADABLE for folder in folders_above(name))

    for name, change in changes.items():
        if not covered(name):
            continue
        if change.verb == "removed" and (why := next((unsaved_then[part] for part in lineage(name) if part in unsaved_then), None)):
            plan.kept[name] = f"perhaps there then, but not saved: {why}"
        elif change.verb != "back" and name in plan.ignored and not names:
            plan.kept[name] = IGNORED
        else:
            plan.does[name] = change.verb
    leaving: dict[str, set[str]] = {}
    for name in (name for name, verb in plan.does.items() if verb == "removed"):
        leaving.setdefault(fold_name(name), set()).add(name)
    for name in then["empty"]:
        if covered(name) and (not os.path.lexists(store.root / name.rstrip("/")) or name.rstrip("/") in plan.does):
            plan.does[name] = "back"
    for name in [name for name, verb in plan.does.items() if verb == "back"]:
        if why := _in_the_way(store, name.rstrip("/"), leaving, unsaved):
            del plan.does[name]
            if name not in changes or not present.holds(name, changes[name].then):
                plan.kept[name] = why
    for name, change in changes.items():
        if name not in plan.does:
            continue
        if change.now:
            plan.now[name] = change.now
        if change.then:
            plan.then[name] = change.then
            if (mode := _mode(then, name, change.then)) is not None:
                plan.modes[name] = mode
    links = {"": False}
    for folder in folders_of(name for name, verb in plan.does.items() if verb != "removed") - present.folders:
        made = through_link(store, folder.rstrip("/"), links) or not (store.root / folder).is_dir()
        if made and (mode := _mode(then, folder)) is not None:
            plan.modes[folder] = mode
    for name, mode, hidden in _other_modes(present, then, changes, plan.ignored):
        if name not in changes and covered(name):
            if hidden and not names:
                plan.kept[name] = IGNORED
            else:
                plan.does[name], plan.modes[name] = "changed", mode
    # What was there then. Any other folder without files is new, and so is anything else that is not saved.
    known = {store.same(part) for name in (*unsaved_then, *then["empty"], *(name for name, change in changes.items() if change.then))
             for part in lineage(name)}
    for name in now["empty"]:
        if covered(name) and store.same(name.rstrip("/")) not in known:
            plan.does[name] = "removed"
    for name, why in then["left_out"].items():
        if covered(name) and not shut(name):
            stamps = [facts["stamps"].get(name) for facts in (then, now)]
            if not os.path.lexists(store.root / name.rstrip("/")):
                plan.kept.setdefault(name, f"deleted since, and never saved: {why}")
            elif all(stamps) and stamps[0] != stamps[1]:
                plan.kept.setdefault(name, f"changed since, and never saved: {why}")
    for name, why in now["left_out"].items():
        if covered(name) and store.same(name.rstrip("/")) not in known and unsaved_then.keys().isdisjoint(folders_above(name)):
            plan.kept.setdefault(name, f"new since, and not saved: {why}")
    for name in names:
        if why := next((some[part] for part in folders_above(name) for some in (unsaved_then, unsaved) if part in some), None):
            plan.kept.setdefault(name, f"never saved, as it is in {why}" if why.startswith("a ") else f"never saved: {why}")
    return plan


def _in_the_way(store: Store, name: str, leaving: dict[str, set[str]], unsaved: dict[str, str]) -> str | None:
    """Why something cannot come back once the files `leaving`, listed by their folded names, are gone; None when it can."""
    path, blocked = store.root / name, "something undo leaves alone stands in its place"

    def leaves(item: str) -> bool:
        """On a disk that ignores case, a file goes under any spelling of its name."""
        twins = leaving.get(fold_name(item), ())
        return item in twins or any(os.path.lexists(store.root / twin) and os.path.samestat(
            (store.root / item).lstat(), (store.root / twin).lstat()) for twin in twins)

    for folder in reversed(list(folders_above(name))):
        at = store.root / folder
        if os.path.lexists(at) and (_storage.linked(at) or not at.is_dir()):
            return None if leaves(folder) else blocked
        if os.path.lexists(at) and not os.access(at, os.R_OK | os.X_OK):  # Git tells of one only if it does not ignore it.
            return "its folder cannot be read"
    if not os.path.lexists(path):
        return None
    if path.is_dir() and not _storage.linked(path):
        shut: list[OSError] = []
        items = [Path(folder, item).relative_to(store.root).as_posix() for folder, folders, files in _storage.walk(path, closed=shut.append)
                 for item in (*files, *(sub for sub in folders if _storage.linked(Path(folder, sub))))]
        return blocked if shut or not all(map(leaves, items)) else None
    if leaves(name):
        return None
    why = next((unsaved[part] for part in lineage(name) if part in unsaved), None)
    return f"its present content is not saved: {why}" if why else blocked


def _mode(facts: dict[str, Any], name: str, entry: Entry | None = None) -> int | None:
    """The permissions a file, or without an entry a folder, has in a state; None for a link, and on Windows."""
    if entry and entry.mode == "120000":
        return None
    modes = facts["modes"]
    return modes["other"].get(name, modes["usual"][entry.mode == "100755" if entry else 2])


def _other_modes(present: Present, then: dict[str, Any], changes: dict[str, Change], ignored: set[str]) -> Iterator[tuple[str, int, bool]]:
    """The files and folders whose permissions differ, with those they had, and whether Git ignores the file, or all that a
    folder holds."""
    before, now = then["modes"], present.facts["modes"]
    stood: set[str] = set()
    seen: set[str] = set()
    for name in (*before["other"], *now["other"]) if before["usual"] == now["usual"] else (*present.entries, *present.folders):
        entry = present.entries.get(name)
        if not entry and name not in present.folders:
            continue
        mode = _mode(then, name, entry)
        if mode is None or mode == _mode(present.facts, name, entry):
            continue
        if entry:
            yield name, mode, name in ignored
            continue
        if not stood:
            files = {*present.entries, *changes}
            stood = folders_of((*then["empty"], *(file for file in files if file not in changes or changes[file].then)))
            seen = folders_of((*present.facts["empty"], *(files - ignored)))
        if name in stood:  # One that is new since has none to go back to.
            yield name, mode, name not in seen


def by_reason(names: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Paths undo leaves alone, by the reason: how many, and the first few."""
    found: dict[str, list[str]] = {}
    for name, why in sorted(names.items()):
        found.setdefault(why, []).append(name)
    return {why: {"files": len(some), "first": some[:FIRST]} for why, some in found.items()}


def standing_content(path: Path, like: str) -> tuple[bool, str] | None:
    """What stands at a path, as `Entry.content` says it; None for what no state holds, or nobody can read."""
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            return True, blob_id(os.fsencode(os.readlink(path)), like)
        return (False, blob_id(path.read_bytes(), like)) if stat.S_ISREG(info.st_mode) and info.st_size <= FILE_LIMIT else None
    except OSError:
        return None


def some_names(names: list[str], count: int) -> str:
    return ", ".join(names) + (f", +{count - len(names)} more" if count > len(names) else "")


def reasons(groups: dict[str, dict[str, Any]]) -> list[str]:
    """What `by_reason` found, a line for each."""
    return [f"{some_names(group['first'], group['files'])} ({why})" for why, group in groups.items()]
