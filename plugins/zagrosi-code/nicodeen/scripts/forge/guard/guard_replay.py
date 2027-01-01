"""Follow HEAD and branch upstreams through the Git commands that come before a push in the same call."""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass, replace

from .guard_context import Context, once
from .guard_git import GitCall, git_lines
from .guard_git_options import (BRANCH_ALIASES, BRANCH_MODES, PUSH_ALIASES, REBASE_NAMES, REBASE_VALUES, branch_pairs,
                                negatable, push_pairs, rewriter_pairs, rewriter_parts, settled_options)
from .shell_options import option_pairs
from .shell_state import Shell, Value, single
from .shell_words import GuardError


@dataclass(frozen=True)
class Head:
    """A branch HEAD may name when a push runs, once `git <after>` earlier in the call moves it there: None for one
    the guard cannot name, which a push then reads as each default branch in turn, marked `unnamed`."""
    branch: str | None
    after: str
    unnamed: bool = False


@dataclass(frozen=True)
class Tracks:
    """An upstream a branch may have when a push runs: the `remote` and `merge` an earlier Git command in the call
    gives it, both None once one unsets them, or, for `of`, the settings that branch has when the call starts, its
    push remote included; not `known` when the guard cannot tell it. `after` names the Git command that gives it."""
    remote: str | None = None
    merge: str | None = None
    of: str | None = None
    known: bool = True
    after: str = ""


_UNTOLD = Tracks(known=False)


def _named(command: str, name: str | None) -> Head | None:
    """A move to branch `name`; `-` and `@{…}` name one by history, which the guard does not read. None for an empty
    name, which Git refuses."""
    return None if name == "" else Head(None if name is None or name == "-" or "@{" in name else name, command)


def _derived(start: str | None) -> str | None:
    """The branch `--track` without a name creates from `start`, as Git derives it: what follows `refs/`, `remotes/`
    and the next slash. "" when nothing does, which Git refuses, and None for a start only the shell knows."""
    if start is None:
        return None
    _, slash, name = start.removeprefix("refs/").removeprefix("remotes/").partition("/")
    return name if slash else ""


@once
def _moved(context: Context, call: GitCall) -> tuple[Head, bool] | None:
    """Where a Git command may move HEAD: to a branch it names, creates or renames to, to the branch a stopped rebase
    returns to, or to one the guard cannot name, and whether it surely does once it succeeds. A checkout of one name
    without `--` checks out the file of that name instead when no branch has it, and a rename of two branches moves
    HEAD only when the first is HEAD's. None when it leaves HEAD on its branch, checks out paths or detaches HEAD,
    from where an implicit push stops."""
    command, head, sure = call.command or "", None, True
    if command in ("switch", "checkout"):
        options, words, paths = rewriter_parts(call)
        if made := next((name for name in ("-b", "-B", "-c", "-C", "--create", "--force-create", "--orphan")
                         if name in options), None):
            head = _named(command, single(options[made]))
        elif command == "checkout" and (paths or options.keys() & {"--patch", "-p", "--pathspec-from-file"}):
            return None
        elif options.keys() & {"--detach", "-d"}:
            return None
        elif "--track" in options:  # A branch named after the remote-tracking one it starts from.
            head = _named(command, _derived(words[0] if words else ""))
        elif words and (command == "switch" or len(words) == 1):
            head, sure = _named(command, words[0]), command == "switch" or "--" in call.texts()
    elif command == "symbolic-ref":
        names = negatable("--quiet", "--delete", "--short", "--recurse")
        pairs = list(option_pairs(call.args, short="m", names=names))
        operands = [single(values) for option, values in pairs if option is None]
        if "--delete" in settled_options(pairs, {"-d": "--delete"}) or len(operands) != 2 or operands[0] not in ("HEAD", None):
            return None  # It reads or deletes a reference, or sets one other than HEAD.
        if (target := operands[1]) is not None and target.startswith("refs/heads/"):
            head = Head(target.removeprefix("refs/heads/"), command)
        elif target is None or target.startswith("refs/"):
            head = Head(None, command)
    elif command == "branch":
        pairs = branch_pairs(call)
        operands = [single(values) for option, values in pairs if option is None]
        # A rename of HEAD's branch moves HEAD with it; one of another branch counts too.
        if "--move" in settled_options(pairs, BRANCH_ALIASES) and 0 < len(operands) < 3:
            head, sure = _named(command, operands[-1]), len(operands) == 1
    elif command == "rebase":
        pairs = list(option_pairs(call.args, short="CxsX", optional="Sr", long=REBASE_VALUES, names=REBASE_NAMES))
        options = settled_options(pairs)
        operands = [single(values) for option, values in pairs if option is None]
        index = 0 if "--root" in options else 1  # The branch it switches to before it starts.
        if options.keys() & {"--continue", "--skip", "--abort"}:
            head = _rebased(context, call)
        elif len(operands) > index and not options.keys() & {"--quit", "--edit-todo", "--show-current-patch"}:
            head = _named(command, operands[index])
    elif command == "stash":
        _, words, _ = rewriter_parts(call)
        head = _named(command, words[1]) if len(words) > 1 and words[0] == "branch" else None
    elif command == "bisect" and call.texts()[:1] in (["reset"], [None]):
        head = Head(None, command)  # It returns HEAD to the branch the bisect started on.
    return (head, sure) if head else None


def _rebased(context: Context, call: GitCall) -> Head | None:
    """The branch a stopped rebase returns HEAD to, as its state names it; None when it started detached or no rebase
    is stopped, so the command fails."""
    try:
        for line in git_lines(context.git_text(call, "rev-parse", "--git-path", "rebase-merge/head-name",
                                               "--git-path", "rebase-apply/head-name")):
            if (path := context.resolve(line, call.cwd, follow=True)) and os.path.isfile(path):
                with open(path, encoding="utf-8", errors="surrogateescape") as handle:
                    name = handle.read().strip()
                return Head(name.removeprefix("refs/heads/"), "rebase") if name.startswith("refs/heads/") else None
    except (GuardError, OSError):
        return Head(None, "rebase")
    return None


@once
def _repository(context: Context, call: GitCall) -> str | None:
    """The repository whose branches a Git command reads and moves, which its work trees share; None where the guard
    cannot tell or outside Git."""
    try:
        lines = git_lines(context.git_text(call, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    except GuardError:
        return None
    path = context.resolve(lines[0], call.cwd, follow=True) if len(lines) == 1 else None
    return context.key(path) if path else None


class Replay:
    """Where HEAD may be and which upstreams branches may have when a push runs, as the Git commands before it in the
    same reading of the call may leave them in its repository. A command may fail or not run, so each one
    adds to what may be, except a move the push needs to succeed, joined to it by `&&` alone, that surely lands on
    its target once it does: that move replaces where HEAD may be."""

    def __init__(self, context: Context, shell: Shell, call: GitCall, earlier: list[tuple[Shell, GitCall]]):
        self.context = context
        self.heads: dict[Head | None, None] = {None: None}  # None: where HEAD is when the call starts.
        self.tracks: dict[str | None, dict[Tracks, None]] = {}  # Per branch, or None for any branch.
        self.gone: set[str | None] = set()  # Branches a command may delete or rename away; None for any.
        where: str | None = None
        for before, made in earlier:
            if before.reading != shell.reading:
                continue
            where = where or _repository(context, call)
            place = _repository(context, made)
            if None not in (place, where) and place != where:
                continue
            self.upstreams(made)
            if (moved := _moved(context, made)) is not None:
                head, sure = moved
                needed = sure and place is not None and place == where and before.step in shell.needs
                self.heads = {head: None} if needed else {**self.heads, head: None}

    def names(self, call: GitCall) -> list[str | None]:
        """The branches HEAD may name now; None for one the guard cannot name, or a detached HEAD."""
        found: dict[str | None, None] = {}
        for head in self.heads:
            try:
                found[head_branch(self.context, call) if head is None else head.branch] = None
            except GuardError:
                found[None] = None
        return list(found)

    def states(self, branch: str | None) -> tuple[Tracks, ...]:
        """The upstreams `branch` may have now; for None, one the guard cannot tell."""
        if branch is None:
            return (_UNTOLD,)
        return tuple(self.tracks.get(branch) or (Tracks(of=branch), *self.tracks.get(None, ())))

    def track(self, branch: str | None, states: Iterable[Tracks]) -> None:
        """Let `branch`, or every branch for None, also have each of `states`."""
        added = dict.fromkeys(states)
        if branch is not None:
            self.tracks.setdefault(branch, dict.fromkeys(self.states(branch))).update(added)
            return
        self.tracks.setdefault(None, {})
        for kept in self.tracks.values():
            kept.update(added)

    def upstreams(self, call: GitCall) -> None:
        """Add the upstreams a Git command may give branches: `git branch` setting, unsetting, renaming, copying or
        creating them, `git switch` and `git checkout` creating them, and `git push -u` naming each."""
        if call.command == "branch":
            pairs = branch_pairs(call)
            operands = [single(values) for option, values in pairs if option is None]
            options = settled_options(pairs, BRANCH_ALIASES)
            if options.keys() & {"--set-upstream-to", "--unset-upstream"}:
                states = (self.starts(call, single(options["--set-upstream-to"]), "direct", "branch")
                          if "--set-upstream-to" in options else [Tracks(after="branch")])
                for branch in operands[:1] or self.names(call):
                    self.track(branch, states)
            elif options.keys() & {"--move", "--copy"} and 0 < len(operands) < 3:
                sources = operands[:1] if len(operands) == 2 else self.names(call)
                for source in sources:  # Its settings, push remote included, go with it.
                    self.track(operands[-1], [replace(state, after="branch") for state in self.states(source)])
                if "--move" in options:
                    self.gone.update(sources)
            elif "--delete" in options:
                self.gone.update(operands or [None])
            elif 0 < len(operands) < 3 and not options.keys() & BRANCH_MODES:
                self.created(call, operands[0], operands[1] if len(operands) == 2 else "HEAD", _track(pairs))
        elif call.command in ("switch", "checkout"):
            options, words, paths = rewriter_parts(call)
            made = next((name for name in ("-b", "-B", "-c", "-C", "--create", "--force-create") if name in options),
                        None)
            if made:
                start = words[0] if words else "HEAD"
                self.created(call, single(options[made]), start, _track(rewriter_pairs(call)))
            elif paths or options.keys() & {"--orphan", "--detach", "-d", "--patch", "-p", "--pathspec-from-file"}:
                return  # It makes no branch, or checks out paths.
            elif "--track" in options:
                start = words[0] if words else ""
                if (branch := _derived(start)) != "":
                    self.created(call, branch, start, _track(rewriter_pairs(call)))
            elif words and (call.command == "switch" or len(words) == 1):
                self.guessed(call, words[0])
        elif call.command == "push":
            self.pushed(call)

    def created(self, call: GitCall, branch: str | None, start: str | None, track: str | None) -> None:
        """Add the upstream Git gives `branch` as a command creates it from `start` with tracking mode `track`, or
        else as branch.autoSetupMerge says, true by default."""
        if track is None:
            setting = (git_settings(self.context, call).get("branch.autosetupmerge") or ["true"])[-1]
            track = setting if setting in ("always", "inherit", "simple") else (
                "true" if setting.lower() in ("true", "yes", "on", "1") else
                "never" if setting.lower() in ("false", "no", "off", "0") else "")
        if track != "never":
            states = self.starts(call, start, track, call.command or "")
            self.track(branch, [state for state in states if track != "simple" or not state.known or branch is None
                                or state.merge == f"refs/heads/{branch}"])

    def starts(self, call: GitCall, start: str | None, track: str, after: str) -> list[Tracks]:
        """The upstreams a branch may get from `start` with tracking mode `track`: "direct" and "always" track a local
        or a remote-tracking branch, "true" and "simple" only a remote-tracking one, and "inherit" copies the local
        start's own upstream."""
        if not track or start is None:
            return [replace(_UNTOLD, after=after)]
        config = git_settings(self.context, call)
        found: list[Tracks] = []
        for remote, merge in self.points(call, start, config):
            if remote is None:
                found.append(replace(_UNTOLD, after=after))
            elif remote != ".":
                found.extend([Tracks(remote, merge, after=after)] if track != "inherit" else [])
            elif track == "inherit":  # It copies the remote and merge, not the push remote.
                found.extend(replace(state, after=after) if state.of is None else Tracks(
                    last_setting(config, f"branch.{state.of}.remote"), last_setting(config, f"branch.{state.of}.merge"), after=after)
                    for state in self.states(merge))
            elif track in ("direct", "always"):
                found.append(Tracks(".", f"refs/heads/{merge}", after=after))
        return found

    def points(self, call: GitCall, start: str, config: dict[str, list[str]]) -> list[tuple[str | None, str]]:
        """What a start point names: (".", branch) for a local branch, (remote, branch there) for a remote-tracking
        one, by the fetch refspecs that map it, or (None, "") for one the guard cannot name. A name Git resolves
        when the call starts counts as that; one it does not, which a fetch or branch earlier in the call may make,
        as the remote-tracking branch of a remote it names or else a local branch."""
        if start in ("HEAD", "@"):
            return [(".", name) if name else (None, "") for name in self.names(call)]
        if start == "-" or "@{" in start:
            return [(None, "")]
        result = self.context.git(call, "rev-parse", "--symbolic-full-name", "--verify", "-q", "--end-of-options",
                                  start)
        full = result.stdout.decode("utf-8", "surrogateescape").strip() if not result.returncode else ""
        if not result.returncode and not full.startswith(("refs/heads/", "refs/remotes/")):
            return []  # A tag or commit, from which Git tracks nothing.
        if not full:
            name = start.removeprefix("refs/")
            full = f"refs/{name}" if name.startswith(("heads/", "remotes/")) else (
                f"refs/remotes/{name}" if f"remote.{name.partition('/')[0]}.url" in config else f"refs/heads/{name}")
        if full.startswith("refs/heads/"):
            return [(".", full.removeprefix("refs/heads/"))]
        return [(remote, merge) for key, specs in config.items() if key.startswith("remote.") and key.endswith(".fetch")
                for remote in [key[7:-6]] for spec in specs if (merge := _mapped(spec, full, back=True)) is not None]

    def guessed(self, call: GitCall, name: str | None) -> None:
        """Add the upstream `git switch NAME` gives the branch it creates when no local branch has that name: the
        remote-tracking branch of that name, from any remote that fetches one, as a fetch earlier in the call may
        bring it. Its upstream keeps its name. A name only the shell knows may be any branch's."""
        if name == "-" or name is not None and "@{" in name:
            return  # A branch HEAD was on.
        ref = f"refs/heads/{name or ''}"
        if name is not None and name not in self.gone and None not in self.gone and not self.context.git(
                call, "rev-parse", "--verify", "-q", "--end-of-options", ref).returncode:
            return  # The branch is there, and nothing earlier in the call deletes it.
        self.track(name, [Tracks(key[7:-6], None if name is None else ref, after=call.command or "")
                          for key, specs in git_settings(self.context, call).items()
                          if key.startswith("remote.") and key.endswith(".fetch") and any(
                              _mapped(spec, ref) is not None or name is None and spec.lstrip("+").startswith(
                                  "refs/heads/") for spec in specs)])

    def pushed(self, call: GitCall) -> None:
        """Add the upstreams `git push -u` gives the local branches its refspecs name: each remote branch it updates.
        Without refspecs it pushes HEAD's branch to the remote's branch of the same name or its upstream, which
        leaves the push reaching where it already does."""
        pairs = push_pairs(call)
        options = settled_options(pairs, PUSH_ALIASES)
        operands = [single(values) for option, values in pairs if option is None]
        if "--set-upstream" not in options or "--dry-run" in options:
            return
        for spec in operands[1:]:
            if spec is None or "*" in spec:
                self.track(None, [replace(_UNTOLD, after="push")])
                continue
            source, colon, destination = spec.removeprefix("+").partition(":")
            merge = destination if colon else source
            merge = merge if merge.startswith("refs/") else f"refs/heads/{merge.removeprefix('heads/')}"
            if source and merge.startswith("refs/heads/"):
                state = Tracks(operands[0], merge, after="push") if operands[0] is not None else replace(
                    _UNTOLD, after="push")
                for branch in self.names(call) if source in ("HEAD", "@") else [source.removeprefix("refs/heads/")]:
                    self.track(branch, [state])


def _track(pairs: Iterable[tuple[str | None, list[Value] | None]]) -> str | None:
    """How a command creating a branch sets up its upstream, as its last `--track` or `--no-track` says: "direct",
    "inherit" or "never"; None when neither is given, so branch.autoSetupMerge decides, and "" for a mode only the
    shell knows."""
    track = None
    for option, values in pairs:
        if option in ("-t", "--track"):
            track = "direct" if values is None else single(values) or ""
        elif option == "--no-track":
            track = "never"
    return track


def _mapped(spec: str, ref: str, *, back: bool = False) -> str | None:
    """The ref a fetch refspec maps `ref` to, from the remote's side to the remote-tracking one or, `back`, the other
    way; None when it maps none there, as a negative refspec or one without a destination does."""
    source, colon, destination = spec.removeprefix("+").partition(":")
    if spec.startswith("^") or not colon:
        return None
    match, into = (destination, source) if back else (source, destination)
    if "*" not in match:
        return into if ref == match else None
    head, _, tail = match.partition("*")
    if len(ref) < len(head) + len(tail) or not ref.startswith(head) or not ref.endswith(tail):
        return None
    return into.replace("*", ref[len(head):len(ref) - len(tail)], 1)


@once
def git_settings(context: Context, call: GitCall) -> dict[str, list[str]]:
    """The Git settings a command reads, each with its values in order."""
    config: dict[str, list[str]] = {}
    for entry in context.git_text(call, "config", "-z", "--list").split("\0"):
        key, _, value = entry.partition("\n")
        if key:
            config.setdefault(key, []).append(value)
    return config


def last_setting(config: dict[str, list[str]], key: str) -> str | None:
    values = config.get(key)
    return values[-1] if values else None


def head_branch(context: Context, call: GitCall) -> str | None:
    """The branch HEAD names when the call starts; None when HEAD is detached."""
    found = context.git(call, "symbolic-ref", "--short", "-q", "HEAD")
    return found.stdout.decode("utf-8", "surrogateescape").strip() if not found.returncode else None
