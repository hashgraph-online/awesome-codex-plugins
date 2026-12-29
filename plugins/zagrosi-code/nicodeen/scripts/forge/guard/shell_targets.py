"""The shell reader's second layer: the paths arguments name, wildcards matched, and the files find lists."""

from __future__ import annotations

import fnmatch
import os
import re
from dataclasses import dataclass, replace
from itertools import islice

from .shell_globs import shell_glob
from .shell_options import FIND_NON_TESTS, find_parts
from .shell_paths import ShellPaths
from .shell_state import Shell, Value

GLOB_LIMIT = 4096  # Paths one wildcard may match before it counts as unresolvable.
WILDCARDS = re.compile(r"(?:\*+|\?|\[[^\]]*\])+")  # A last name made of nothing else means what lies in the folder.
_CHILD_LISTERS = frozenset({"get-childitem", "gci", "dir"})  # Get-ChildItem's names; on Windows `ls` too.
PASSERS = frozenset({"where-object", "where", "?", "sort-object"})  # Cmdlets handing on the items they get, or some.


@dataclass(frozen=True)
class Target:
    """A path a command acts on, or None when no value is known; `contents` means only what lies inside it, `flat` that a
    folder stays, as with `rm -f`, `fed` that a lister such as find hands it on, and `unplaced` a path written relative to a
    folder the guard cannot resolve."""
    path: str | None
    shown: str
    contents: bool = False
    unplaced: bool = False
    flat: bool = False
    fed: bool = False


class ShellTargets(ShellPaths):
    """The paths a command's arguments name, and the files a lister such as find hands on."""

    def targets(self, values: list[Value] | None, cwd: str | None, *, follow: bool = False) -> list[Target]:
        """The paths one argument names: each value, globs expanded, and the start paths of a feeding `find`.
        `follow` resolves a final link, for a command that follows it."""
        if values is None:
            return [Target(None, "a value only the shell knows")]
        found: list[Target] = []
        for value in values:
            if value.feed is not None:
                found.extend(replace(target, fed=True) for target in self.items(value.feed))
            elif value.pattern is None:
                found.append(self._target(value.text, cwd, follow))
            else:
                found.extend(self._globbed(value, cwd, follow))
        return found

    def items(self, feed: Shell) -> list[Target]:
        """What the input or output of `feed` stands for: what a find visits, or input the guard cannot resolve."""
        return self.find_targets(feed)[1] if feed.program == "find" else [Target(None, "piped input")]

    def _target(self, text: str, cwd: str | None, follow: bool) -> Target:
        path = self.resolve(text, cwd, follow=follow)
        unplaced = path is None and cwd is None and self.absolute(text, self.target) is not None
        return Target(path, text, unplaced=unplaced)

    def _globbed(self, value: Value, cwd: str | None, follow: bool) -> list[Target]:
        """A glob whose last part is only wildcards names its folder; others match on disk, or stand as written."""
        separators = "\\/" if self.nt else "/"
        text, pattern = value.text.rstrip(separators), (value.pattern or "").rstrip(separators)
        tail = re.split(f"[{re.escape(separators)}]", pattern)[-1]
        if text == value.text and WILDCARDS.fullmatch(tail):
            cut, pattern_cut = (max(item.rfind(separator) for separator in separators) for item in (text, pattern))
            folder = Value(text[:cut + 1] if cut >= 0 else ".", pattern[:pattern_cut + 1] if pattern_cut >= 0 else ".")
            return [Target(target.path, value.text, unplaced=target.unplaced)
                    for target in self._globbed(folder, cwd, follow)]
        absolute = self.absolute(value.pattern or value.text, cwd)
        matches = list(islice(shell_glob(absolute), GLOB_LIMIT + 1)) if absolute and not self.remote(absolute) else []
        if len(matches) > GLOB_LIMIT:
            return [Target(None, value.text)]
        if not matches:
            return [self._target(value.text, cwd, follow)]
        return [Target(self.resolve(match, None, follow=follow), match) for match in sorted(matches)]

    def find_targets(self, shell: Shell) -> tuple[bool, list[Target]]:
        """Whether a `find` deletes, and what it visits: its start paths, or only what lies inside one once tests
        filter what it finds and the start cannot be among it."""
        follow, starts, index = find_parts(shell)
        deletes = tested = deep = mixed = False
        named: list[tuple[str, str]] = []  # -name, -iname and -type tests with their values.
        while index < len(shell.argv):
            text = shell.text(index)
            index += 1
            if text in ("-exec", "-execdir", "-ok", "-okdir"):
                while index < len(shell.argv) and shell.text(index) not in (";", "+"):
                    index += 1
                index += 1
            elif text == "-delete":
                deletes = True
            elif text == "-files0-from":
                starts.append(None)  # Start paths from a file the guard does not read.
                index += 1
            elif text == "-mindepth":
                deep |= shell.text(index) not in ("0", None)
                index += 1
            elif text in ("-name", "-iname", "-type"):
                value = shell.text(index)
                index += 1
                tested, mixed = True, mixed or value is None
                named += [(text, value)] if value is not None else []
            elif text in ("-maxdepth", "-regextype", "-fprint", "-fprint0", "-fls", "-fprintf"):
                index += 2 if text == "-fprintf" else 1
            elif text in ("-o", "-or", ",", "!", "-not"):
                mixed = True  # The start may pass another branch.
            elif text and text.startswith("-") and text not in FIND_NON_TESTS:
                tested = True
        targets = [target for values in starts or [[Value(".")]]
                   for target in self.targets(values, shell.cwd, follow=follow)]
        return deletes, [replace(target, contents=deep or (tested and self._skips_start(target, mixed, named)))
                         for target in targets]

    def _skips_start(self, target: Target, mixed: bool, named: list[tuple[str, str]]) -> bool:
        """Whether `find` leaves a start path itself alone: it cannot delete `.`, and a name or type test the start
        fails keeps it out."""
        if target.shown in (".", "./"):
            return True
        if mixed or target.path is None:
            return False
        name = self.path.basename(target.path.rstrip("\\/"))
        return any(value.count("d") == 0 and os.path.isdir(target.path) if test == "-type"
                   else not fnmatch.fnmatchcase(*((name.lower(), value.lower()) if test == "-iname" else (name, value)))
                   for test, value in named)

    def lists_children(self, shell: Shell) -> bool:
        """Whether a PowerShell command is Get-ChildItem, by a name or alias."""
        return shell.dialect == "pwsh" and (shell.program in _CHILD_LISTERS or (self.nt and shell.program == "ls"))

    def lister(self, shell: Shell) -> bool:
        """Whether a command hands on the files it finds, each a line or item: find, Get-ChildItem or Get-Item.
        PowerShell on Windows runs find.exe, which searches text."""
        if shell.program == "find":
            return not (self.nt and shell.dialect == "pwsh")
        return self.lists_children(shell) or (shell.dialect == "pwsh" and shell.program in ("get-item", "gi"))

    @staticmethod
    def items_source(feed: Shell | None) -> Shell | None:
        """The command whose items a PowerShell pipeline hands on, past Where-Object and Sort-Object."""
        while feed is not None and feed.feed is not None and feed.dialect == "pwsh" and feed.program in PASSERS:
            feed = feed.feed
        return feed
