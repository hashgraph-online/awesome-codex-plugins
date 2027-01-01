"""One command after expansion, and what a script has set by then: its folder, variables and functions."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

# A folder and the names a shell in it may give it, which `cd ..` folds before links resolve: its physical path,
# unless a link lies on the way. All unknown when the folder is None; when no name is known, so is `cd ..`.
Place = tuple[str | None, tuple[str, ...]]
NOWHERE: Place = (None, ())

_UNSET = object()  # A variable the script never set.

# Homebrew installs GNU tools on macOS with a g prefix.
_GNU = frozenset(f"g{name}" for name in (
    "rm", "rmdir", "find", "xargs", "env", "timeout", "nice", "nohup", "stdbuf", "cp", "mv", "cat", "tac", "nl", "head",
    "tail", "od", "strings", "base64", "base32", "sed", "grep", "egrep", "fgrep", "awk", "tar", "dd", "sort", "cut",
    "uniq", "comm", "paste", "diff", "cmp", "ls", "stat", "wc", "echo", "printf", "readlink", "realpath", "basename",
    "dirname", "mkdir", "ln", "link", "tee", "touch", "truncate", "unlink", "install"))


@dataclass(frozen=True, eq=False)
class Value:
    """One value a word can take: its text, its glob pattern while unquoted wildcards remain, for `{}` or piped
    input the command whose output fills it, and the span of the word it comes from in the hook's text."""
    text: str
    pattern: str | None = None
    feed: Any = None
    span: tuple[int, int] | None = None


def single(values: list[Value] | None) -> str | None:
    """The one known text of a word."""
    return values[0].text if values and len(values) == 1 and values[0].feed is None else None


@dataclass(eq=False)
class Shell:
    """One simple command after expansion: each argument holds its possible values, or None when none is known.
    `feed` is the command whose output it reads, through a pipe or as the `find` or `xargs` that runs it."""
    argv: list[list[Value] | None]
    redirects: list[tuple[str, list[Value] | None]]
    cwd: str | None
    dialect: str
    feed: Shell | None = None
    stdin: list[Value] | None = None
    wrapper: bool = False  # Runs the commands unwrapped after it rather than acting itself.
    by: Shell | None = None  # The wrapper, shell or `find` that runs it.
    environment: frozenset[str] = frozenset()  # Variables it gets set: as a prefix, through env, or exported.
    prefixed: frozenset[str] = frozenset()  # Of those, the ones its prefix or a wrapper sets; "*" all after env -i.
    heads: tuple[str | None, ...] = ()  # Per argument, the text an unknown one that stays one word starts with.
    tail: str | None = None  # The file a command word names in a folder only the shell knows, as in `"$BIN/tool"`.
    listed: frozenset[int] = frozenset()  # The arguments a PowerShell comma joins to the one before.
    pwd: tuple[str, ...] = ()  # The names the shell that runs it gives its folder: see `Place`.
    # It runs whenever the call does: not after `&&` or `||`, in a branch, loop, function, block, substitution or
    # background list, and not as what find or xargs runs.
    sure: bool = True
    # The pipeline whose status is its own, when it is that pipeline's one command, and the pipelines that must
    # succeed before it runs, as `a && b` runs b only after a succeeds: see `walk`.
    step: object | None = None
    needs: frozenset[object] = frozenset()
    # The dialect of the reading of the call it belongs to, nested commands included: a Codex Bash call on Windows
    # is read once as a POSIX shell and once as PowerShell, and what one reading's commands do never holds in the
    # other.
    reading: str = ""

    @property
    def program(self) -> str | None:
        """The command word's basename, lowercased and without `.exe`; None while it is unknown or ambiguous."""
        text = self.text(0) if self.tail is None else self.tail
        return named_program(text) if text is not None else None

    def text(self, index: int) -> str | None:
        """The one known value of an argument."""
        return single(self.argv[index]) if index < len(self.argv) else None

    def texts(self, start: int = 1) -> list[str] | None:
        """The known values of the arguments from `start`, or None when any is unknown."""
        texts = []
        for index in range(start, len(self.argv)):
            if (text := self.text(index)) is None:
                return None
            texts.append(text)
        return texts


@dataclass
class State:
    cwd: str | None
    variables: dict[str, list[str] | None] = field(default_factory=dict)
    exported: set[str] = field(default_factory=set)  # Names later commands get in their environment; "*" any.
    stack: list[Place] = field(default_factory=list)  # Folders pushd saved, newest last; more may lie below.
    functions: dict[str, tuple[list, ...]] = field(default_factory=dict)  # "dialect name": the bodies it may run.
    opaque: bool = False  # Code the guard did not read ran in this shell: see `obscure`.
    pwd: tuple[str, ...] = ()  # The names the shell may give its folder.
    ansi_c: bool = True  # The shell surely reads `$'…'` quotes, which dash, one sh, doesn't.
    # What each variable that the function being read declares its own was before: `()` unset, `(None,)` unknown,
    # `(value, None)` when only some ways through the function declare it. None outside a function.
    locals: dict[str, tuple[list[str] | None, ...]] | None = None

    @property
    def place(self) -> Place:
        return (self.cwd, self.pwd) if self.cwd else NOWHERE

    def move(self, place: Place) -> None:
        self.cwd, self.pwd = place if place[0] else NOWHERE

    def copy(self) -> State:
        return State(self.cwd, dict(self.variables), set(self.exported), list(self.stack), dict(self.functions),
                     self.opaque, self.pwd, self.ansi_c, None if self.locals is None else dict(self.locals))

    def adopt(self, other: State) -> None:
        """Become `other`, for callers that hold this state."""
        self.cwd, self.variables, self.exported, self.pwd = other.cwd, other.variables, other.exported, other.pwd
        self.stack, self.functions, self.opaque, self.ansi_c = other.stack, other.functions, other.opaque, other.ansi_c
        self.locals = other.locals

    def obscure(self) -> None:
        """Forget the folder, the saved folders and every variable, and take any variable the script sets no value
        to afterwards, and any it exports, as unknown: code the guard did not read may have changed them, or
        defined a function under any command's name, so every command after it obscures the state again."""
        self.move(NOWHERE)
        self.stack, self.opaque = [], True
        self.variables = {name: None for name in self.variables}
        self.exported = self.exported | {"*"}

    def join(self, *others: State) -> State:
        """What this state and the others agree on, when the shell may be in any of them: a folder, variable or
        saved folder they disagree on is unknown, a folder they share may have any name one gives it, a name any
        of them exports stays exported, and a function name may run the body any of them gives it, or nothing
        where one gives none. Saved folders count from the newest, and below the fewest any folder may lie."""
        joined = self.copy()
        for other in others:
            if joined.cwd != other.cwd:
                joined.move(NOWHERE)
            elif joined.pwd != other.pwd:
                joined.pwd = tuple(sorted({*joined.pwd, *other.pwd})) if joined.pwd and other.pwd else ()
            for name in joined.variables.keys() | other.variables.keys():
                if joined.variables.get(name, _UNSET) != other.variables.get(name, _UNSET):
                    joined.variables[name] = None
            if joined.locals is not None and other.locals is not None:
                mine, theirs = joined.locals, other.locals
                joined.locals = {name: before if mine.get(name) == theirs.get(name) else
                                 (None,) if name in mine and name in theirs else (before[0] if before else None, None)
                                 for name, before in (mine | theirs).items()}
            joined.exported |= other.exported
            joined.opaque |= other.opaque
            if joined.stack != other.stack:
                depth = min(len(joined.stack), len(other.stack))
                joined.stack = [mine if mine == theirs else NOWHERE for mine, theirs in
                                zip(joined.stack[len(joined.stack) - depth:], other.stack[len(other.stack) - depth:])]
            for name in joined.functions.keys() | other.functions.keys():
                bodies = joined.functions.get(name, ([],))
                joined.functions[name] = bodies + tuple(body for body in other.functions.get(name, ([],))
                                                       if body not in bodies)
        return joined


@lru_cache(maxsize=1024)  # The rules ask it of each command again and again.
def named_program(text: str) -> str:
    """A command word as the program it runs: its basename in lowercase, without `.exe`, zsh's `=` prefix, npx's
    `@version` or Homebrew's g prefix of a GNU tool."""
    name = re.split(r"[\\/]", text.lstrip("="))[-1].lower()
    name = name[:1] + name[1:].split("@", 1)[0]
    for suffix in (".exe", ".cmd", ".bat", ".com"):
        name = name.removesuffix(suffix)
    return name[1:] if name in _GNU else name
