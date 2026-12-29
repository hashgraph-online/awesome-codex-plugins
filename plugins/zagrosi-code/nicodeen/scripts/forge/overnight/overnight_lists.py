"""Whether a list of files can lead a command into another checkout, as in `grep -rl old . | xargs sed -i …` from the top."""
from __future__ import annotations

from collections.abc import Iterator, Sequence
import itertools
import os
import re
from typing import NamedTuple

from ..guard import guard_secrets as _guard_secrets
from ..guard.guard_context import Context
from ..guard.guard_git import GitCall
from ..guard.shell_options import FILE_OPTIONS, PATTERN_OPTIONS, PATTERN_READERS, option_pairs
from ..guard.shell_state import Shell, Value

# Git names files of the checkout that it runs in, unless one of these has it look at others, too.
GIT, FURTHER = ("diff", "grep", "log", "ls-files", "ls-tree", "show"), re.compile(r"--no-ind(?:ex?)?|--ot?h?e?r?s?|-[a-z]*o[a-z]*")
SEARCHES = ("egrep", "fgrep", "grep", "rg")
NAMES = frozenset({"-r", "-R", "-l", "-L", "--recursive", "--dereference-recursive", "--files-with-matches", "--files-without-match"})
HIDDEN = frozenset({"-.", "--hidden", "-u", "--unrestricted"})  # Only with these does `rg` look into folders such as `.claude`.
FILTERS = frozenset({*SEARCHES, "awk", "cat", "cut", "head", "sed", "sort", "tac", "tail", "tr", "uniq"})  # They hand on what they get.
REPEATS = ("basename", "dirname", "echo", "printf", "realpath")  # They print what their own arguments say.


class Place(NamedTuple):
    """Where the files of a list lie: a file, or a folder with all that is in it. Without a path, nobody can tell."""
    path: str | None = None
    hidden: bool = True  # Whether it looks into folders whose names start with a dot.
    below: bool = True  # Whether it comes to other checkouts that lie in that folder: Git's own lists do not.


def handed(values: list[Value] | None) -> bool:
    """Whether an argument is one that only another command, or nobody, can tell."""
    return values is None or any(value.feed for value in values)


def git_folder(context: Context, shell: Shell, call: GitCall) -> str | None:
    """Where a Git command works. Past a link on Windows, the guard cannot tell where `-C` leads from there."""
    moved = call.lost or any(shell.text(index) == "-C" for index in range(1, len(shell.argv)))
    return call.cwd or (None if moved else context.folder(shell))


class Lists:
    """The lists of files in one call of a session, and the other checkouts that lie in its own."""

    def __init__(self, context: Context, root: str, others: Sequence[str]):
        self.context, self.root, self.others = context, root, others

    def lead(self, shell: Shell, named: list[list[Value] | None]) -> str | None:
        """The other checkout into which one of these arguments can lead a command that changes them."""
        deep = shell.program == "chmod" and any(re.fullmatch(r"-[a-zA-Z]*R[a-zA-Z]*|--recursive", shell.text(index) or "")
                                                for index in range(1, len(shell.argv)))
        for values in named if self.others else ():
            if handed(values) and (other := next((other for other in self.others if other in self.context.command_text), None)):
                return other
            if handed(values) or deep or any("**" in (value.pattern or "") for value in values or ()):
                if other := next(filter(None, map(self._other, self._places(shell, values))), None):
                    return other
        return None

    def _other(self, place: Place) -> str | None:
        """The other checkout that such a list comes to."""
        path = self.context.path
        for other in self.others:
            there = path.join(self.root, *other.split("/"))
            if (place.path is None or self.context.inside(place.path, there) or place.below and self.context.inside(there, place.path)
                    and (place.hidden or not re.search(r"(?:^|[/\\])\.", path.relpath(there, place.path)))):
                return other
        return None

    def _places(self, shell: Shell, values: list[Value] | None) -> Iterator[Place]:
        """Where the files lie that an argument stands for."""
        if values is None:  # A loop over `$(…)` tells no more. So it can be any search of this call, or else what nobody can tell.
            searches = [found for command in self.context.commands if (found := self._searched(command)) is not None]
            yield from itertools.chain(*searches) if searches else filter(None, map(self._read, self.context.commands))
        for value in values or ():
            yield from self._listed(value.feed) if value.feed else self._named(shell, value)

    def _named(self, shell: Shell, value: Value, hidden: bool = True) -> Iterator[Place]:
        start, deep, _ = (value.pattern or "").partition("**")  # zsh goes down from there, into every folder without a dot.
        for target in self.context.targets([Value(start or ".", start or None)] if deep else [value], self.context.folder(shell)):
            # A `cd` that nobody can tell most likely goes to the top.
            yield Place(self.context.resolve(target.shown, self.root) if target.unplaced else target.path, hidden and not deep)

    def _searched(self, shell: Shell) -> list[Place] | None:
        """Where a command looks for the files that it names. None for one that looks for none by itself."""
        hidden = True
        if shell.program == "find":
            return [Place(self.context.resolve(target.shown, self.root) if target.unplaced else target.path)
                    for target in self.context.find_targets(shell)[1]]
        if shell.program == "seq":
            return []
        if shell.program == "git":
            call = self.context.git_call(shell)
            if call is None or call.command not in GIT:
                return None
            further = any(FURTHER.fullmatch(word or "") for word in call.texts())
            return [Place() if further else Place(git_folder(self.context, shell, call), below=False)]
        if shell.program == "ls":
            named = _operands(shell)
        elif shell.program in SEARCHES:
            short, long = PATTERN_READERS[shell.program]
            pairs = list(option_pairs(shell.argv, short=short, long=frozenset(long), start=1))
            options = {option for option, _ in pairs}
            first = 0 if options & {*PATTERN_OPTIONS, *FILE_OPTIONS, "--files"} else 1  # Behind the pattern.
            named = [values for option, values in pairs if option is None][first:]
            if options.isdisjoint(NAMES) and shell.program != "rg" or shell.feed and not named:
                return None
            hidden = shell.program != "rg" or not options.isdisjoint(HIDDEN)
        else:
            return None
        if any(value.feed for values in named for value in values or ()):
            return None  # Whoever lists them for it says where.
        return [place for values in named or [[Value(".")]] for value in values or [None]
                for place in (self._named(shell, value, hidden) if value else [Place()])]

    def _listed(self, shell: Shell) -> list[Place]:
        """Where the files lie whose names a command prints."""
        if (found := self._searched(shell)) is not None:
            return found
        if shell.wrapper:
            ran = [command for command in self.context.commands if command.by is shell]
            return self._listed(ran[0]) if len(ran) == 1 else [Place()]
        if shell.feed and shell.program in FILTERS and not self._read(shell):
            return self._listed(shell.feed)
        fed = [values for values in _operands(shell) if any(value.feed for value in values or ())]
        if fed or shell.program in REPEATS:
            return [place for values in fed or _operands(shell) for place in self._places(shell, values)]
        return [Place()]

    def _read(self, shell: Shell) -> Place | None:
        """What nobody can tell, where a command reads it from a file, or a loop goes over it."""
        if shell.program == "read" or shell.program == "for" and None in shell.argv:
            return Place()
        read = _guard_secrets._reader_values(self.context, shell) if shell.program in FILTERS else ()
        files = (target.path for values in read for target in self.context.targets(values, self.context.folder(shell)))
        return Place() if any(path and os.path.isfile(path) for path in files) else None


def _operands(shell: Shell) -> list[list[Value] | None]:
    return [values for index, values in enumerate(shell.argv) if index and not (shell.text(index) or "").startswith("-")]
