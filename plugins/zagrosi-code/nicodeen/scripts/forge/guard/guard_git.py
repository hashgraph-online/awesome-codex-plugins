"""Ask Git about the repository a command works in: its work tree, its aliases and settings, what a path matches.

Every question only reads and stops after GIT_TIMEOUT seconds. Within a tool call each is asked once, except
`git_head`, whose answer may be large."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from typing import Any

from .shell_expansion import GIT_ENVIRONMENT
from .shell_reader import ShellReader
from .shell_state import Shell, Value, single
from .shell_words import NESTING_LIMIT, GuardError

GIT_TIMEOUT = 10.0

_GIT_VALUES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--attr-source",
                         "--shallow-file"})
_GIT_PATHSPECS = frozenset({"--literal-pathspecs", "--no-literal-pathspecs", "--glob-pathspecs", "--noglob-pathspecs",
                            "--icase-pathspecs"})
_PATHSPEC_VARIABLES = {"GIT_LITERAL_PATHSPECS": "--literal-pathspecs", "GIT_GLOB_PATHSPECS": "--glob-pathspecs",
                       "GIT_NOGLOB_PATHSPECS": "--noglob-pathspecs", "GIT_ICASE_PATHSPECS": "--icase-pathspecs"}
# Variables that change what pathspecs match: their modes, and the attributes `:(attr:…)` reads.
_GIT_MATCHING = frozenset({*_PATHSPEC_VARIABLES, "GIT_ATTR_SOURCE", "GIT_ATTR_NOSYSTEM"})
_GIT_SETTINGS = re.compile(r"(?:remote|branch|push|url|alias)\.", re.IGNORECASE)  # The -c keys the guard repeats.
_GIT_INCLUDES = re.compile(r"include(?:if)?\.", re.IGNORECASE)  # -c keys that read another configuration file.
# -c keys that change which files a pathspec matches or `git add` takes: attributes, ignore rules and their case.
_GIT_MATCHERS = re.compile(r"core\.(?:attributesfile|excludesfile|ignorecase)(?:=|$)", re.IGNORECASE)
_NO_AUTOCORRECT = frozenset({"", "0", "false", "no", "off", "never", "show", "prompt"})
_GIT_COMMANDS = frozenset(
    "add am annotate apply archive bisect blame branch bundle cat-file check-attr check-ignore checkout cherry "
    "cherry-pick clean clone commit commit-tree config count-objects credential describe diff diff-files diff-index "
    "diff-tree difftool fetch filter-branch for-each-ref format-patch fsck gc grep hash-object help init lfs log "
    "ls-files ls-remote ls-tree maintenance merge merge-base mergetool mv name-rev notes prune pull push range-diff "
    "read-tree rebase reflog remote repack replace rerere reset restore rev-list rev-parse revert rm send-pack shortlog show "
    "show-ref sparse-checkout stage stash status submodule switch symbolic-ref tag update-index update-ref var "
    "verify-commit version whatchanged worktree write-tree".split())
SNIFF = 8000  # The bytes Git reads to tell binary content when no attribute decides: a NUL among them.


class GitReader(ShellReader):
    """A reader that can ask Git, as it is now, about the repository a command works in."""

    def __init__(self, event: dict[str, Any], target_dir: str | os.PathLike[str], host: str | None = None):
        super().__init__(event, target_dir, host)
        self._git: dict[tuple, subprocess.CompletedProcess[bytes]] = {}

    def git(self, call: GitCall, *args: str, data: bytes | None = None, timeout: float | None = None
            ) -> subprocess.CompletedProcess[bytes]:
        """One read-only Git call, as `_git_command` gives it; it stops after `timeout` or else GIT_TIMEOUT seconds. A
        result is reused within the event."""
        argv, environment = self._git_command(call, args)
        key = (tuple(argv), data)
        if key not in self._git:
            try:
                self._git[key] = subprocess.run(argv, input=data, capture_output=True, check=False, env=environment,
                                                timeout=GIT_TIMEOUT if timeout is None else timeout)
            except (OSError, subprocess.SubprocessError) as exc:
                raise GuardError(f"git {args[0]} did not finish: {exc}") from exc
        return self._git[key]

    def git_head(self, call: GitCall, name: str, size: int) -> bytes:
        """The first bytes of the stored object `name`, of `size` bytes, as many as Git reads to tell binary content,
        without the rest, which may be large; it stops after GIT_TIMEOUT seconds. Fewer is a GuardError."""
        argv, environment = self._git_command(call, ("cat-file", "blob", name))
        want = min(size, SNIFF)
        try:
            with subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  env=environment) as process:
                timer = threading.Timer(GIT_TIMEOUT, process.kill)
                timer.start()
                try:
                    head = process.stdout.read(want) if process.stdout else b""
                finally:
                    timer.cancel()
                    process.kill()
        except OSError as exc:
            raise GuardError(f"git cat-file did not finish: {exc}") from exc
        if len(head) < want:
            raise GuardError(f"Git could not read the object {name}")
        return head

    def _git_command(self, call: GitCall, args: Sequence[str]) -> tuple[list[str], dict[str, str]]:
        """The argv and environment of a read-only Git call in the command's folder and repository, reading pathspecs
        as the command does, by the options in `call.modes` alone. Of the command's `-c` settings only those naming
        push destinations and aliases apply, and the guard's own come last, so no setting of the command runs a
        program here."""
        if call.cwd is None:
            raise GuardError(call.lost or "the command runs Git in a folder the guard cannot resolve")
        pairs = list(zip(call.options[::2], call.options[1::2], strict=True))
        if any(name in ("-c", "--config-env") and _GIT_INCLUDES.match(value) for name, value in pairs):
            raise GuardError("the command includes Git configuration from a file the guard does not read")
        if found := next((value.partition("=")[0] for name, value in pairs
                          if name in ("-c", "--config-env") and _GIT_MATCHERS.match(value)), None):
            raise GuardError(f"the command sets {found} for Git, which the guard does not follow")
        options = [item for name, value in pairs
                   if name not in ("-c", "--config-env") or _GIT_SETTINGS.match(value) for item in (name, value)]
        return ["git", "-C", call.cwd, *options, *call.modes, "-c", "core.fsmonitor=false", *args], self._git_environment

    @cached_property
    def _git_environment(self) -> dict[str, str]:
        inherited = {name: value for name, value in self.env.items() if name.upper() not in _PATHSPEC_VARIABLES}
        return {**inherited, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1",
                "GIT_ALLOW_PROTOCOL": "none", "LC_ALL": "C"}  # A Git before 2.45 knows only this one.

    def toplevel(self, cwd: str) -> str | None:
        try:
            top = work_tree(self, GitCall(cwd, (), "rev-parse", []))
        except GuardError:
            return None
        return self.resolve(top, None, follow=True) if top else None

    def git_text(self, call: GitCall, *args: str, data: bytes | None = None, timeout: float | None = None) -> str:
        result = self.git(call, *args, data=data, timeout=timeout)
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip() or f"exit {result.returncode}"
            raise GuardError(f"git {args[0]} failed: {detail}")
        return result.stdout.decode("utf-8", "surrogateescape")

    def git_call(self, shell: Shell) -> GitCall | None:
        """`git` with its global options read: the folder `-C` names, the options as (name, value) pairs, the subcommand
        after aliases, and the options that set what pathspecs match, those standing for the variables Git inherits
        first. A word only the shell knows before the subcommand, a shell alias or a misspelling Git may correct is a
        GuardError. A variable the command sets that moves Git to another repository or configuration, or changes what
        pathspecs match, leaves its folder unknown and, for a word that may be an alias there, is a GuardError too."""
        if shell.program != "git":
            return None
        moved = sorted(name for name in shell.environment
                       if GIT_ENVIRONMENT.fullmatch(name) or name.upper() in _GIT_MATCHING)
        lost = ("Git may run with variables the guard does not know, which may move it" if "*" in shell.environment
                else f"the command sets {moved[0]} for Git, which the guard does not follow" if moved else None)
        words = [shell.text(index) for index in range(1, len(shell.argv))]
        cwd, options, modes, index = self._git_options(words, shell.cwd)
        call = GitCall(None if lost else cwd, tuple(options), words[index] if index < len(words) else None,
                       shell.argv[index + 2:], (*self._pathspec_modes(), *modes), lost)
        if lost and call.command and call.command not in _GIT_COMMANDS:
            raise GuardError(lost)
        for _ in range(NESTING_LIMIT):
            if call.command is None or call.command in _GIT_COMMANDS or call.cwd is None or self._known(call):
                return call
            text = self._alias(call, call.command)
            if text.startswith("!"):
                raise GuardError(f"the Git alias {call.command} runs a shell command the guard does not read")
            if not text.strip():
                correct = self.git(call, "config", "--get", "help.autocorrect").stdout.decode("utf-8", "replace")
                if correct.strip().lower() not in _NO_AUTOCORRECT:
                    raise GuardError(f"git {call.command} is no command Git knows, and help.autocorrect may run one")
                return call
            words = _git_alias_words(text, call.command)
            cwd, options, modes, index = self._git_options(words, call.cwd)
            call = replace(call, cwd=cwd, options=call.options + tuple(options), modes=call.modes + tuple(modes),
                           command=words[index] if index < len(words) else None,
                           args=[[Value(word)] for word in words[index + 1:]] + call.args)
        raise GuardError(f"Git aliases nest deeper than {NESTING_LIMIT} levels")

    def _alias(self, call: GitCall, name: str) -> str:
        """The text of the alias Git runs for `name`: the last value, in the order Git reads its configuration, of
        `alias.<name>`, its name in any case, or of `alias.<name>.command`, its name as given; empty when none."""
        listed = self.git(call, "config", "--null", "--get-regexp", r"^alias\.")
        keys = {f"alias.{name}.command", *([f"alias.{name.lower()}"] if "." not in name else [])}
        text = ""
        for item in listed.stdout.decode("utf-8", "replace").split("\0") if not listed.returncode else []:
            key, _, value = item.partition("\n")
            text = value if key in keys else text
        return text

    def _git_options(self, words: Sequence[str | None], cwd: str | None
                     ) -> tuple[str | None, list[str], list[str], int]:
        """Git's global options at the start of `words`, as Git reads them from its command line or an alias: the
        folder `-C` moves to, the options the guard repeats in pairs, the pathspec modes it repeats, and where the
        subcommand starts."""
        options, modes, index = [], [], 0
        while index < len(words) and (text := words[index]) != "--":
            if text is None:
                raise GuardError("a word before Git's subcommand is a value only the shell knows")
            if not text.startswith("-"):
                break
            name, equals, attached = text.partition("=") if text.startswith("--") else (text, "", "")
            value = attached if equals else words[index + 1] if index + 1 < len(words) else None
            index += 1 if equals or name not in _GIT_VALUES else 2
            if name == "-C":
                cwd = None if value is None or cwd is None else self.resolve(value, cwd, follow=True)
            elif name in _GIT_VALUES and value is None:
                raise GuardError(f"git {name} takes a value only the shell knows")
            elif name in _GIT_PATHSPECS:
                modes.append(name)
            elif name == "--attr-source":  # The tree whose attributes `:(attr:…)` pathspecs match.
                modes.append(f"{name}={value}")
            elif name in _GIT_VALUES and name != "--shallow-file":
                options += [name, value or ""]
        return cwd, options, modes, index

    def _pathspec_modes(self) -> list[str]:
        """The options standing for the pathspec variables Git inherits from the guard's environment. Git reads each
        as a boolean; a value spelled other than as a common one is a GuardError."""
        modes = []
        for name, option in _PATHSPEC_VARIABLES.items():
            value = self.env.get(name)
            if value is None or value.lower() in ("", "0", "false", "no", "off"):
                continue
            if value.lower() not in ("1", "true", "yes", "on"):
                raise GuardError(f"Git inherits {name} with a value the guard does not read")
            modes.append(option)
        return modes

    def _known(self, call: GitCall) -> bool:
        """Whether Git runs the subcommand as itself, which no alias or correction replaces: a builtin, one of its
        own programs, or a git- program on PATH. Listing them reads no configuration."""
        listed = self.git(replace(call, options=()), "--list-cmds=builtins,main,others")
        if listed.returncode:
            return shutil.which(f"git-{call.command}") is not None  # A Git too old to list them.
        return call.command in listed.stdout.decode("utf-8", "replace").split()


@dataclass(frozen=True)
class GitCall:
    cwd: str | None
    options: tuple[str, ...]
    command: str | None
    args: list[list[Value] | None]
    modes: tuple[str, ...] = ()  # Global options the guard passes: how Git matches pathspecs, or reads objects.
    lost: str | None = None  # Why the guard can't tell the repository, where a variable may move Git.

    def texts(self) -> list[str | None]:
        return [single(values) for values in self.args]


def _git_alias_words(text: str, alias: str) -> list[str]:
    """The words Git splits an alias into: at runs of spaces, tabs and line ends outside quotes, with single and
    double quotes grouping and a backslash outside single quotes keeping the next character. An open quote or a
    backslash at the end, which Git rejects, is a GuardError."""
    words, quote, index = [""], "", 0
    while index < len(text):
        char = text[index]
        index += 1
        if not quote and char in " \t\n\r":
            while index < len(text) and text[index] in " \t\n\r":
                index += 1
            words.append("")
        elif not quote and char in "'\"" or char == quote:
            quote = "" if quote else char
        else:
            if char == "\\" and quote != "'":
                if index == len(text):
                    raise GuardError(f"the Git alias {alias} ends with a backslash, which Git rejects")
                char, index = text[index], index + 1
            words[-1] += char
    if quote:
        raise GuardError(f"the Git alias {alias} leaves a quote open, which Git rejects")
    return words


def git_paths(output: str) -> list[str]:
    return [path for path in output.split("\0") if path]


def git_lines(output: str) -> list[str]:
    """The lines Git printed, each without its newline but with every other character, spaces included."""
    return output.removesuffix("\n").split("\n") if output else []


def in_standing_folder(context: GitReader, call: GitCall) -> GitCall:
    """The call from the nearest folder that exists, where Git can answer for one that an earlier command makes."""
    folder = call.cwd
    while folder and not os.path.isdir(folder) and (above := context.path.dirname(folder)) != folder:
        folder = above
    return replace(call, cwd=folder)


def named_object(context: GitReader, call: GitCall, name: str | None, kind: str = "commit") -> str | None:
    """The object a revision names, as checkout and switch read it: a revision, or a branch exactly one remote
    has; None when it names none."""
    if name is None:
        raise GuardError("a revision is a value only the shell knows")
    name, call = "@{-1}" if name == "-" else name, in_standing_folder(context, call)
    result = context.git(call, "rev-parse", "--verify", "-q", "--end-of-options", f"{name}^{{{kind}}}")
    if not result.returncode:
        return result.stdout.decode("utf-8", "surrogateescape").strip()
    if kind == "commit":
        found = context.git_text(call, "for-each-ref", "--format=%(objectname)", f"refs/remotes/*/{name}").split()
        return found[0] if len(found) == 1 else None
    return None


def work_tree(context: GitReader, call: GitCall) -> str | None:
    """The top of the command's work tree as Git prints it, spaces ending its name included, or None outside Git."""
    call = in_standing_folder(context, call)
    result = context.git(call, "rev-parse", "--show-toplevel")
    if result.returncode and b"not a git repository" in result.stderr:
        return None
    lines = git_lines(context.git_text(call, "rev-parse", "--show-toplevel"))
    if len(lines) != 1 or not lines[0]:
        raise GuardError("Git did not name the top of the work tree")
    return lines[0]


def index_of(context: GitReader, call: GitCall) -> tuple[str, ...] | None:
    """The work tree, repository and index a Git command uses, after -C, --git-dir, --work-tree and the
    environment; None outside Git, where the command fails on its own."""
    query = ("rev-parse", "--show-toplevel", "--absolute-git-dir", "--git-path", "index")
    result = context.git(call, *query)
    if result.returncode and b"not a git repository" in result.stderr:
        return None
    lines = git_lines(context.git_text(call, *query))
    found = tuple(context.key(path) for line in lines if (path := context.resolve(line, call.cwd, follow=True)))
    if len(lines) != 3 or len(found) != 3:
        raise GuardError("Git did not name the work tree, repository and index a command uses")
    return found
