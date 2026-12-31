"""Hold a session that nobody watches to what the user approved, whatever else their own settings allow.

Claude Code joins the user's own rules to those of a run, and they gave those rules for the hours when they are there. So
the guard refuses every command that is neither approved nor one that only looks at files or moves them. Codex keeps a
run in its sandbox instead."""
from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
import functools
import itertools
import os
from pathlib import Path
import posixpath
import re
import shlex
from typing import Any, NamedTuple

from ..core import redaction as _redaction
from ..core import wording as _wording
from ..guard import guard_data as _guard_data
from ..guard import guard_secrets as _guard_secrets
from ..guard import guard_tamper as _guard_tamper
from ..guard import guard_text as _guard_text
from ..guard.guard_context import Context
from ..guard.guard_copies import copied_arguments
from ..guard.guard_delete import deleted_targets
from ..guard.shell_paths import TEMP_VARIABLES
from ..guard.shell_reader import ShellReader
from ..guard.shell_state import Shell, Value
from ..guard.shell_targets import Target
from ..guard.shell_words import GuardError
from ..guard.wipe_calls import read_call
from . import overnight_reach as _reach
from . import overnight_words as _words
from . import unattended as _unattended
from .overnight_lists import Lists, git_folder, handed

EDITS = ("Edit", "MultiEdit", "Write", "NotebookEdit")
# Commands that run no other code and reach nobody. Which files they may touch, the host and the guard's other rules say.
PLAIN = frozenset("""
    : [ [[ awk base64 basename break cal case cat cd chmod cksum cmp column comm command continue cp cut date declare df diff dirname du
    echo egrep env esac exit expand export expr false fgrep file find fmt fold for getopts grep hash head hexdump hostname id jobs join jq
    less let ln local ls lsof md5 md5sum mkdir mktemp more mv nl nproc od paste pgrep popd printenv printf ps pushd pwd read readlink
    readonly realpath return rev rg rm rmdir sed select seq set sha1sum sha256sum shasum shift shopt sleep sort stat strings tac tail
    tee test touch tr tree true type typeset ulimit uname uniq unset uptime uuidgen wait wc which whoami xxd yq
""".split())
SYSTEM = ("/bin", "/sbin", "/usr/bin", "/usr/sbin", "/usr/local/bin", "/opt/homebrew/bin")  # Elsewhere, any program can be `ls`.
# What says only which version stands here, for any program, and for those that spell it their own way.
VERSION, OWN_VERSION = ("--version", "--help", "-V", "-version"), (["node", "-v"], ["npm", "-v"], ["go", "version"])
# These run what follows them, which is judged by itself. `sudo` and `npx` do more than that.
THROUGH = (ShellReader.SHELLS | set(ShellReader.WRAPPERS) | {"find", "eval"}) - {"sudo", "doas", "busybox", *ShellReader.OPEN_WRAPPERS}
# What Git may do here: look, and add to the branch. Everything else could leave the branch, rewrite it or reach others.
GIT = frozenset("""
    add annotate apply blame cat-file check-attr check-ignore commit count-objects describe diff diff-files diff-index diff-tree
    for-each-ref grep help log ls-files ls-tree merge-base mv name-rev range-diff restore rev-list rev-parse revert rm shortlog show
    show-branch show-ref status var version whatchanged
""".split())
LISTING = {"branch": ("--list", "-l", "--contains", "--merged", "--no-merged"), "tag": ("--list", "-l", "--contains", "--merged"),
           "config": ("get", "list", "--get", "--get-all", "--get-regexp"), "remote": ("get-url", "show"), "reflog": ("show",),
           "stash": ("list", "show"), "worktree": ("list",)}
_CHANGES = re.compile(r"-[ef]|--(?:e|u).*|--force")  # With these, what else would list something changes it.
GIT_CHANGES = ("add", "apply", "commit", "mv", "restore", "revert", "rm")
ELSEWHERE = ("--git-dir", "--work-tree", "--namespace")  # Options that point Git at another repository.
# Variables that switch the project's own checks off, in Git itself and in the usual tools for its hooks.
SKIPS = re.compile(r"HUSKY\w*|LEFTHOOK\w*|SKIP|PRE_COMMIT\w*|GIT_CONFIG\w*")
WRITES = ("chmod", "ln", "mkdir", "mktemp", "tee", "touch")
CONNECTION = re.compile(r"/dev/(?:tcp|udp)/.*")  # What Bash opens for such a name is no file.
DEVICE = re.compile(r"/dev/(?:null|stdout|stderr|tty|fd/\d+)")
ONLY_THE_USER = "only the user can do that. Go on without it, and say so in your last message"
NO_COPY = ("the user answers a question about it: save one with `question ask --topic data`, and go on without changing it")
LISTS = ("take the files from Git, which lists only this one's: `git grep -lz OLD | xargs -0 sed -i …`, with --untracked for new files, "
         "or `git ls-files`. Or name the folder, as in `find src …`")
Calls = list[tuple[Shell, list[str | None]]]  # The commands of a call, each with its words, or None for one that only the shell knows.


class Beyond(NamedTuple):
    """What a call would do that the run may not, or None for all of it, why not, and what to do instead."""
    what: str | None
    why: str
    how: str


NOWHERE = Beyond(None, "nobody can tell from here which folder it runs in", "write that folder out in full, as in `cd web && npm test`")


def runs(root: Path, command: list[str], start: Path, others: Sequence[Path] | None = None) -> list[tuple[list[str], list[str], str | None]]:
    """A command that starts in a folder and each that it runs, as a script for a shell does: its words, of which one that only the shell
    will know is empty; what it is handed to read, such as SQL; and where it went to, if that is out of the checkout or in one of the
    `others` that lie in it."""
    context = Context({"tool_name": "Bash", "tool_input": {"command": shlex.join(command)}, "cwd": str(start)}, root, "claude")

    def away(shell: Shell) -> str | None:
        place = context.folder(shell)
        return place if (place and context.key(place) != context.key(str(start)) and not _unattended.inside(root, place, others)
                         and (context.inside(place, str(root)) or not context.in_temp(place, strict=False))) else None
    try:
        return [([shell.text(index) or "" for index in range(len(shell.argv))], read_call(shell, context.command_text).reads, away(shell))
                for shell in context.commands]
    except GuardError:  # No shell could run that either.
        return [(command, [], None)]


def _shown(command: str) -> str:
    """A command as the session and the morning's report name it: word for word, as `--allow` takes it, but for a long one."""
    return _redaction.redact(command) if len(command) <= 200 else _wording.brief(command, 200)


def refused(context: Context) -> Iterator[tuple[str, str]]:
    """Why this call is beyond the run, and what to do instead: one pair for each reason."""
    if (approved := _unattended.approval()) is not None:
        yield from dict.fromkeys(found[1:] for found in Night(context, approved).beyond())


class Night:
    """One call of a session, as the guard reads it, held against what its run was approved for."""

    def __init__(self, context: Context, approved: Mapping[str, Any]):
        self.context, self.approved = context, approved
        # The user's own hook can come from another copy of the project, along with its settings.
        self.root = context.resolve(approved["root"], None, follow=True) or context.target
        self.allowed = approved["commands"] or approved["outside"]
        self.free = approved["commands"] is None  # A sandbox holds the others.
        self.covered: list[Shell] = []  # The approved commands of this call, and those that they run.
        self.agreed: list[Shell] = []  # Those of them to which the session added no word and no variable.

    def beyond(self) -> Iterator[Beyond]:
        if self.context.tool in EDITS:
            given = self.context.data.get("file_path") or self.context.data.get("notebook_path")
            path = self.context.resolve(os.path.expanduser(given), self.context.cwd, follow=True) if isinstance(given, str) else None
            yield from self._change(str(given), path)
        elif self.context.shell_call:
            calls = [(shell, [shell.text(index) for index in range(len(shell.argv))]) for shell in self.context.commands]
            for shell, words in calls:
                yield from self._command(shell, words)
                yield from self._files(shell)
            # What a script does by itself, such as `. ./.env.test`, was approved with it.
            calls = [call for call in calls if not _run_by(call[0], self.agreed)]
            if self._unmarks(calls):
                yield Beyond(None, "a command here keeps the mark that ties it to this run", "leave the environment as it is")
            if name := self._astray(calls):
                yield Beyond(None, f"a command here sets {name}, which can lead it out of {self.root}", "leave that variable as it is")

    def _unmarks(self, calls: Calls) -> bool:
        """Whether the helper or an approved command could run without the mark of the run."""
        return (any(not {_unattended.MARKER, "*"}.isdisjoint(shell.environment) or _clears(words) for shell, words in calls)
                or self._names(_unattended.MARKER, calls))

    def _names(self, variable: str, calls: Calls) -> bool:
        """Whether this name stands beside the helper or an approved command. A shell has many ways to change a variable, such as
        `let` and `((…))`, so that is enough."""
        said = (re.sub(r"[\"'\\\n]", "", self.context.command_text), *(word for _, words in calls for word in words if word))
        return any(variable in text.upper() for text in said) and any(map(self._ours, calls))

    def _ours(self, call: tuple[Shell, list[str | None]]) -> bool:
        return self._is_helper(*call) or bool(self._approved(*call))

    def _astray(self, calls: Calls) -> str | None:
        """What would have the helper or an approved command work outside the checkout: the folders in which `cd` looks for a name, or
        another one for temporary files, where a run may write."""
        if self._names("CDPATH", calls):
            return "CDPATH"
        return next((name for call in calls if self._ours(call) for name in sorted(call[0].environment) if name.upper() in TEMP_VARIABLES), None)

    @functools.cached_property
    def others(self) -> list[str]:
        """The other checkouts that lie in this one, as names for `_among`."""
        return [Path(self.context.path.relpath(other, self.root)).as_posix() for other in _unattended.nested(Path(self.root))]

    @functools.cached_property
    def lists(self) -> Lists:
        return Lists(self.context, self.root, self.others)

    @staticmethod
    def _place(folder: str | None) -> str | None:
        """Where a command runs, or None where nobody can tell: the guard takes a pattern for a name. There can be a folder of that name."""
        return None if folder and re.search(r"[*?\[]", folder) and not os.path.isdir(folder) else folder

    def _command(self, shell: Shell, words: list[str | None]) -> Iterator[Beyond]:
        # What `npx` runs is approved with it, and so is each command of an approved `sh -c '… && …'`.
        part = _run_by(shell, self.covered)
        if part or (approved := self._approved(shell, words)):
            self.covered.append(shell)
            # `cd web && …` sets these two by itself.
            as_approved = _run_by(shell, self.agreed) if part else words == approved and shell.environment <= {"PWD", "OLDPWD"}
            if as_approved:
                self.agreed.append(shell)
            place = self._place(self.context.folder(shell))
            if place is None and not part:
                yield NOWHERE
            elif place and (not self.context.inside(place, self.root) and not self.context.in_temp(place, strict=False)
                            or self._among(self.others, place)):
                yield Beyond(_shown(shlex.join(filter(None, words))), f"that command was approved for {self.root}, not for {place}", "run it there")
            if shell.program == "git" and not part:
                yield from self._git(shell, approved)
        elif shell.program == "git":
            yield from self._git(shell)
        elif not self.free and (how := _reach.reaches_out(shell.program, words, shell.environment)):
            yield _reaching(how)
        elif not (self._boxed(words) or not words or _known(shell, words[0]) or self._is_helper(shell, words) or words in OWN_VERSION
                  or len(words) == 2 and words[1] in VERSION and shell.program == words[0]):
            first = self._begins(words)
            shown = _guard_data.emptied([*filter(None, words)], self._reads(shell)) or _shown(
                _wording.pretty_command([word or "…" for word in words[:first + 3]]))
            unclear = first and any(word is None or _words.NEXT in word for word in _given(shell, words, first)[first:])
            yield Beyond(shown, f"`{shown}` is not among the commands approved for this run: {_unattended.listed(self.allowed)}",
                         (f"{_unattended.IN_FULL}. Or" if unclear else "the user starts the next run with --allow for it. Nobody can now, "
                          "so use an approved one, or") + " go on without it and say so in your last message")

    def _begins(self, words: list[str | None]) -> int:
        """How many words of this command are an approved one."""
        return max((len(inner) for _, inner in map(_words.in_folder, self.allowed) if words[:len(inner)] == inner), default=0)

    def _boxed(self, words: list[str | None]) -> bool:
        """Whether a sandbox holds this command. The host lets out all that begins like one that was approved for outside of it."""
        return self.free and not self._begins(words)

    def _approved(self, shell: Shell, words: list[str | None]) -> list[str]:
        """The words of the approved command that covers this one, or none."""
        here = self.context.folder(shell)
        for command in self.allowed:
            folder, inner = _words.in_folder(command)
            there = folder and here is not None and (
                self.context.key(here) == self.context.key(self.context.resolve(folder, self.root, follow=True) or ""))
            for whole in [command, inner] if there else [command]:
                if words[:len(whole)] == whole and _unattended.covers(whole, _given(shell, words, len(whole)), self.approved["decisions"],
                                                                      self._reads(shell)):
                    return whole
        return []

    def _reads(self, shell: Shell) -> list[str]:
        """What a command is handed to read, such as SQL."""
        return read_call(shell, self.context.command_text).reads if shell.argv else []

    def _is_helper(self, shell: Shell, words: list[str | None]) -> bool:
        """Whether it runs the helper, but for what only the host has it do: a hook can be given any command as its check. So its own
        command has to stand there in full."""
        given, helper = shell.text(1), self.approved["helper"]
        path = self.context.resolve(given, shell.cwd) if shell.program in ("python3", "python", "py") and given else None
        if path is None or self.context.key(path) != self.context.key(self.context.resolve(helper, None) or helper):
            return False
        asked = [word if word and re.fullmatch(r"[\w-]+", word) else None for word in words[2:] if not (word or "").startswith("-")]
        return asked[:1] != [None] and not (asked[:1] == ["hooks"] and asked[1:2] in (["run"], [None]))

    def _files(self, shell: Shell) -> Iterator[Beyond]:
        """What a command would do to files that a run leaves alone. Paths that nobody can tell from its words pass."""
        for target in self._targets(shell, [values for _, values in shell.redirects]):
            if CONNECTION.fullmatch(self._spelled(target.shown, target.path or "")):
                yield Beyond(None, f"{target.shown} is a connection to another computer", ONLY_THE_USER)
        gone, changed = self._gone(shell), self._changed(shell)
        deleted = self._targets(shell, gone) if gone else deleted_targets(self.context, shell)
        for target in filter(lambda target: target.path, deleted):
            yield from self._change(target.shown, target.path, gone=True)
            if lost := self._among(self.approved["unsaved"], target.path, below=True):
                yield Beyond(None, f"Git has no copy of {lost}, so nobody could take it back", NO_COPY)
        for target in filter(lambda target: target.path, self._targets(shell, changed)):
            yield from self._change(target.shown, target.path)
        if shell.program == "for" and any(self._gone(command) or self._changed(command) for command in self.context.commands):
            # It hands these to them. For `**`, zsh finds more than the guard, which takes it for `*`.
            changed = [values for values in shell.argv[3:] if values]
        here = self.context.folder(shell)
        if here and self._among(self.others, here) and any(map(handed, [*gone, *changed])):
            yield from self._change(here, here)
        elif other := self.lists.lead(shell, [*gone, *changed]):
            yield Beyond(None, f"nobody can tell from here that it leaves {other} alone, another checkout of this repository", LISTS)

    def _change(self, shown: str, path: str | None, gone: bool = False) -> Iterator[Beyond]:
        """Why a path is not this run's to change, or to delete with all that lies in it."""
        context = self.context
        if path is None or not context.inside(path, self.root):
            if path is None or not self._passing(shown, path):
                yield Beyond(None, f"this run changes files only in {self.root}, not {shown}", ONLY_THE_USER)
        elif other := self._among(self.others, path, below=gone):
            yield Beyond(None, f"{other} is another checkout of this repository, and this run changes only its own",
                         "leave that one alone, and name the files and folders that you mean")
        elif ".git" in (parts := re.split(r"[/\\]", context.path.relpath(path, self.root).casefold())) and parts[-1] != "index.lock":
            yield Beyond(None, f"only Git itself changes its own folder, not {shown}", ONLY_THE_USER)
        elif held := self._among(self.approved.get("held", ()), path, below=gone):
            yield Beyond(None, f"only the user changes {held}", "ask with the helper's `question ask`, and go on with the rest")
        elif os.path.lexists(path) and (lost := self._among(self.approved.get("uncopied", ()), path)):
            yield Beyond(None, f"Git has no copy of {lost}, and the run could keep none", NO_COPY)

    def _passing(self, shown: str, path: str) -> bool:
        """Whether a path outside the checkout keeps nothing of anyone's: one in a temp folder, or a device such as `/dev/null`."""
        name = self._spelled(shown, path)
        return self.context.in_temp(path) or bool(DEVICE.fullmatch(name)) or self.context.nt and name.startswith("/tmp/")

    def _spelled(self, shown: str, path: str) -> str:
        """A path as the shell knows it. Git Bash has devices on Windows, too, under the names that a command gives them."""
        return posixpath.normpath(shown) if self.context.nt and self.context.tool == "Bash" else path

    def _among(self, names: list[str], path: str, below: bool = False) -> str | None:
        """Which of these files the path is, or lies in where a name ends in a slash; with `below`, also one that lies in it."""
        for name in names:
            place = self.context.path.join(self.root, *name.rstrip("/").split("/"))
            if self.context.inside(path, place) or below and self.context.inside(place, path):
                return name
        return None

    def _gone(self, shell: Shell) -> list[list[Value] | None]:
        """What a command deletes or moves away."""
        if shell.program == "find" and deleted_targets(self.context, shell):
            return [[Value("{}", feed=shell)]]
        if shell.program == "mv":
            return copied_arguments(self.context, shell)[0]
        return self._operands(shell) if shell.program in ("rm", "rmdir", "unlink") else []

    def _changed(self, shell: Shell) -> list[list[Value] | None]:
        """What else it writes, as far as it names it."""
        named = [values for operator, values in shell.redirects if _guard_text.WRITES.fullmatch(operator)
                 and not (values and DEVICE.fullmatch(values[0].text))]
        if shell.program in ("cp", "mv"):
            named += copied_arguments(self.context, shell)[1]
        elif shell.program in WRITES:
            named += self._operands(shell)
        elif shell.program == "sed" and any(re.match(_guard_tamper._CHANGES_WITH["sed"], shell.text(index) or "")
                                            for index in range(1, len(shell.argv))):
            named += _guard_secrets._reader_values(self.context, shell)
        return named

    @staticmethod
    def _operands(shell: Shell) -> list[list[Value] | None]:
        return [values for index, values in enumerate(shell.argv) if index and not (shell.text(index) or "").startswith("-")]

    def _targets(self, shell: Shell, named: list[list[Value] | None]) -> Iterator[Target]:
        return itertools.chain.from_iterable(self.context.targets(values, self.context.folder(shell)) for values in named)

    def _git(self, shell: Shell, approved: Sequence[str] = ()) -> Iterator[Beyond]:
        """What this Git command would do beyond a run, but for the words that were `approved` with it."""
        call = self.context.git_call(shell)
        if call is None or call.command is None:
            return
        words = call.texts()[len(approved) - 2 if approved[1:] and not approved[1].startswith("-") else 0:]
        given = [shell.text(index) for index in range(len(approved), len(shell.argv))]  # An alias can hold other words than these.
        if not self.free and (how := _reach.reaches_out("git", ["git", *given, *words], shell.environment)
                              or _reach.git_reaches_out(call.options, call.command, words)):
            yield _reaching(how)
        place = self._place(git_folder(self.context, shell, call))
        if call.command in GIT_CHANGES and not call.lost and place is None:
            yield NOWHERE
        elif call.command in GIT_CHANGES and (call.lost or not {*call.options}.isdisjoint(ELSEWHERE)
                                              or place and not self.context.inside(place, self.root)):
            yield from self._change(place or "another repository", None)
        elif call.command in GIT_CHANGES and place and self._among(self.others, place):
            yield from self._change(place, place)
        elif call.command == "commit":
            if (any("hookspath" in option.lower() for option in call.options) or any(map(_rewrites, words))
                    or any(map(SKIPS.fullmatch, shell.environment))):
                yield Beyond(None, "a commit here neither replaces another one nor steps around the project's own checks",
                             "commit without that option or variable")
        elif call.command == "add" and any(word and re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*|--f(?:o(?:r(?:ce?)?)?)?", word) for word in words):
            yield Beyond("git add --force", "`git add --force` would commit what this project keeps out of Git", ONLY_THE_USER)
        elif not approved and call.command not in GIT:
            listing = LISTING.get(call.command, ())
            looks = bool(listing) and not any(word and _CHANGES.fullmatch(word) for word in words) and (
                words[:1] and words[0] in listing or call.command == "config" and len(words) == 1 and words[0] or
                call.command not in ("stash", "worktree") and all(word and word.startswith("-") for word in words))
            if not looks:
                yield Beyond(f"git {call.command}",
                             f"`git {call.command}` could leave this run's branch, change what stands there or reach others",
                             f"{ONLY_THE_USER}. Your own edits you take back with `git restore`")


def _known(shell: Shell, given: str | None) -> bool:
    """Whether it is one of the plain commands, or one that runs what follows it, and not another program of that name."""
    folder = (given or shell.program or "").rpartition("/")[0]
    return (not folder or folder in SYSTEM) and (shell.program in PLAIN or shell.wrapper and shell.program in THROUGH)


def _run_by(shell: Shell, wholes: list[Shell]) -> bool:
    """Whether one of these other commands runs this one."""
    return any(shell.by is whole for whole in wholes)


def _given(shell: Shell, words: list[str | None], first: int) -> list[str | None]:
    """The words of a command as `covers` takes them. Behind the first ones, each stands with all that it can be, as in a loop."""
    given = words[:first]
    for index, values in enumerate(shell.argv[first:], first):
        if values is None:
            head = shell.heads[index] if index < len(shell.heads) else None
            given.append(head + _words.NEXT if head and head.strip("-") else None)
        else:
            given += [None if value.feed else value.text + _words.NEXT if value.pattern else value.text for value in values]
    return given


def _reaching(how: str) -> Beyond:
    return Beyond(None, f"this command has {how}",
                  "do without it: send what a command prints to a file with `>`, and change files with your own tool for that")


def _clears(words: list[str | None]) -> bool:
    """Whether a command runs what follows without any environment."""
    return words[:1] == ["exec"] and any(word and re.fullmatch(r"-[a-z]*c[a-z]*", word) for word in words[1:2])


def _rewrites(word: str | None) -> bool:
    """Whether an option of `git commit` is --amend or --no-verify, in any spelling Git takes."""
    if word is None or not word.startswith("-"):
        return False
    if word.startswith("--"):
        return len(word) > 3 and ("--amend".startswith(word) or "--no-verify".startswith(word) and len(word) > 5)
    flags = word[1:]
    end = next((index for index, letter in enumerate(flags) if letter in "mFCctuS"), len(flags))
    return "n" in flags[:end]
