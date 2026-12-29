"""One tool call as the guard's rules see it: the call, a finding's wording, and whether two paths name one file."""

from __future__ import annotations

import fnmatch
import json
import os
import re
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property, wraps
from typing import Any, TypeVar, TypeVarTuple

from ..core import policy as _policy
from .guard_config import load_config
from .guard_git import GitReader
from .guard_powershell import piped_items
from .shell_globs import wild
from .shell_state import Shell, Value
from .shell_targets import Target

# What an agent can do about a call the guard can't read, before it asks the user.
PLAINLY = "run it again with the values, paths and folders written out and Git in a call of its own; otherwise "

T = TypeVar("T")
About = TypeVarTuple("About")


def sentence(text: object) -> str:
    text = " ".join(str(text).split()).rstrip(".")
    return f"{text}." if text else "no detail."


@dataclass(frozen=True)
class Finding:
    """One broken rule: why, as a sentence, and the change that would allow it, addressed to the user. `allow`
    holds the entries whose addition to the rule's `allow` would pass it, as `how` names them."""
    rule: str
    reason: str
    how: str
    allow: tuple[str, ...] = ()


def once(find: Callable[[Context, *About], T]) -> Callable[[Context, *About], T]:
    """For what several rules ask of a call, or of one Git command in it: found the first time, then kept with the context."""
    @wraps(find)
    def kept(context: Context, *about: *About) -> T:
        key = (find, *map(id, about))
        if key not in context.found:
            context.found[key] = find(context, *about), about  # Both, for an object that is gone leaves its id to others.
        return context.found[key][0]

    return kept


class Context(GitReader):
    """One event as the rules see it, with `C` and Git as they are now."""

    def __init__(self, event: dict[str, Any], target_dir: str | os.PathLike[str], host: str | None = None):
        self.config = load_config(target_dir)
        super().__init__(event, target_dir, host)
        self.found: dict[tuple[Any, ...], tuple[Any, tuple[Any, ...]]] = {}  # What `once` keeps.
        self.inodes: dict[str, set[tuple[int, int]]] = {}
        self.identities: dict[str, tuple[frozenset[str], tuple[int, int] | None]] = {}
        self.anchors: dict[str, tuple[tuple[int, int] | None, tuple[str, ...]]] = {}

    def items(self, feed: Shell) -> list[Target]:
        return piped_items(self, feed)

    @cached_property
    def config_file(self) -> str:
        """`C` in the host's spelling, as hints name it."""
        return self.path.join(self.target, _policy.STATE_DIRS[0], "guardrails.json")

    def how_allow(self, rule: str, *entries: str) -> str:
        quoted = [json.dumps(entry) for entry in entries]
        listed = f"{', '.join(quoted[:-1])} and {quoted[-1]}" if len(quoted) > 1 else quoted[0]
        return f"the user adds {listed} to rules.{rule}.allow in {self.config_file}"

    def allows(self, rule: str, reason: str, *entries: str) -> Finding:
        """A finding the user can allow by adding `entries` to the rule's `allow`."""
        return Finding(rule, reason, self.how_allow(rule, *entries), entries)

    def how_user(self, rule: str, action: str = "runs it") -> str:
        return f"the user {action}, or sets rules.{rule}.enabled to false in {self.config_file}"

    def how_written(self, rule: str) -> str:
        return PLAINLY + self.how_user(rule)

    def protected(self, path: str) -> str | None:
        """What a path deleting it would take with it: a root, `H`, `R` or a parent of either."""
        if self.is_root(path):
            return "a root folder"
        for name, folder in (("the home folder", self.home), ("the project root", self.target)):
            if folder and self.key(path) == self.key(folder):
                return name
            if folder and self.inside(folder, path, strict=True):
                return f"a parent of {name}"
        return None

    def lineage(self, path: str) -> list[str]:
        """A path and every folder above it."""
        found = [path]
        while (parent := self.path.dirname(found[-1])) != found[-1]:
            found.append(parent)
        return found

    def allowed(self, rule: str, path: str) -> bool:
        """An `allow` entry of the rule names the path or a folder above it, or is a glob matching either. Entries
        start at `R` unless absolute or under `~`."""
        if not self.config.allow(rule):
            return False
        keys = [self.key(item) for item in self.lineage(path)]
        for entry in self.config.allow(rule):
            text = self.expand_home(entry)
            if wild(text):
                pattern = self.absolute(text, self.target)
                if pattern and any(fnmatch.fnmatchcase(key, self.key(self.path.normpath(pattern))) for key in keys):
                    return True
            elif (folder := self.resolve(text, self.target)) and self.key(folder) in keys:
                return True
        return False


def quoted(path: str) -> str:
    """A path in quotes. One with a quote or a line end in it, which would pass for the guard's own words, is escaped."""
    return f'"{path}"' if path.isprintable() and '"' not in path else json.dumps(path)


def acts(shell: Shell) -> bool:
    """Whether a command acts itself: one that wraps others runs them instead, except find, which also acts."""
    return not shell.wrapper or shell.program == "find"


def values_within(context: Context, values: list[Value] | None, folder: str | None) -> list[Value] | None:
    """Values read from `folder`, as `tar -C` reads the operands after it."""
    if values is None or folder is None:
        return values
    join = context.path.join
    return [replace(value, text=join(folder, value.text), pattern=value.pattern and join(folder, value.pattern))
            if value.feed is None else value for value in values]


def _inode(context: Context, path: str) -> tuple[int, int] | None:
    """The device and inode of what stands at a path, or None where nothing does."""
    try:
        info = None if context.remote(path) else os.stat(path)
    except (OSError, ValueError):
        return None
    return (info.st_dev, info.st_ino) if info else None


def file_identity(context: Context, path: str) -> tuple[frozenset[str], tuple[int, int] | None]:
    """A path's spellings, as written and through links, and its device and inode while it exists; read once."""
    if path not in context.identities:
        keys = frozenset({context.key(path), context.key(context.resolve(path, None, follow=True) or path)})
        context.identities[path] = (keys, _inode(context, path))
    return context.identities[path]


def anchor(context: Context, path: str) -> tuple[tuple[int, int] | None, tuple[str, ...]]:
    """The nearest existing folder above a path, by device and inode, and the names below it, case-folded; read once. All that
    lies below a missing folder is missing, so halving finds it."""
    if path not in context.anchors:
        separator = r"[\\/]" if context.nt else "/"
        ends = [found.start() for found in re.finditer(separator, path)][1:] + [len(path)]
        there = bisect_left(ends, True, key=lambda end: _inode(context, context.path.dirname(path[:end])) is None)
        folder = context.path.dirname(path[:ends[max(0, there - 1)]])
        names = tuple(filter(None, re.split(separator, path[len(folder):].casefold())))
        context.anchors[path] = (_inode(context, folder) if there else None, names)
    return context.anchors[path]


def names_same_file(context: Context, path: str, other: str) -> bool:
    """Whether two paths name one file: as written or through links, as one existing file, or, while either is
    missing, by names below one existing folder that differ only in case, as on case-insensitive disks."""
    (keys, found), (other_keys, other_found) = file_identity(context, path), file_identity(context, other)
    if keys & other_keys:
        return True
    if found and other_found:
        return found == other_found
    if context.remote(path) or context.remote(other):
        return False
    nearest = anchor(context, path)
    return nearest[0] is not None and nearest == anchor(context, other)


def path_below(context: Context, path: str, folder: str) -> str | None:
    """`path` relative to `folder` when it lies strictly inside it, as written or through links."""
    for spelling in dict.fromkeys((path, context.resolve(path, None, follow=True) or path)):
        if context.inside(spelling, folder, strict=True):
            return context.path.relpath(spelling, folder)
    return None
