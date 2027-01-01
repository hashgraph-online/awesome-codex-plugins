"""Rule delete-outside-project for other checkouts: a command that takes one is refused while it holds work.

A delete, `git worktree remove` and a `git clean` given --force twice take whole checkouts with them: linked worktrees, and
repositories of their own that they name or that lie directly in a folder they name. `git rm --force` empties submodules. The
guard looks at each and speaks up only for what Git would have nowhere else. What it cannot read, or has no time for, passes.
"""

from __future__ import annotations

import filecmp
import os
import re
import time
from collections.abc import Iterable, Iterator
from contextlib import suppress
from functools import cached_property

from .guard_config import RULES, runtime
from .guard_context import Context, Finding, names_same_file, quoted
from .guard_delete import deletes
from .guard_find import traversed_guard_files
from .guard_git import GitCall, git_lines, git_paths
from .guard_git_options import GIT_RM_ALIASES, GIT_RM_NAMES, negatable, rewriter_pairs, rewriter_parts, settled_options
from .guard_powershell import ITEM_VALUES, REMOVE_ITEM, pwsh_arguments
from .shell_options import option_pairs
from .shell_state import Shell, single
from .shell_targets import Target
from .shell_words import GuardError

LOOKS = 8.0  # Seconds for all the looks of one call, well under the guard's own deadline.
TRIAL = 3600.0  # Seconds: a clean repository without a remote that is younger was made to try something.
NAMED, NAME = 3, 80  # Files, and checkouts, that a reason names, and the characters of a file's name.
COMPARED = 1 << 26  # Bytes: a larger file isn't read to see whether the project has it too.
MANY = 1000  # Files looked at in one go. Once so many would be lost, the rest needs no look.
_FILES, _STORE = frozenset({"files"}), frozenset({"index", "commits"})  # What of a checkout goes: its files, and what .git holds.
_WHOLE = _FILES | _STORE
_ANY = "\x7f" * 9  # Stands for a file or folder of any name. Only a pattern that means every name matches it.
_CLUTTER = frozenset({".DS_Store", "Thumbs.db"})
# How a reflog tells of a commit that was there before, and of a clean merge. One that came in any other way was made there.
_MOVED = re.compile(r"(?:clone|checkout|reset|[Bb]ranch|fetch)\b|(?:merge|pull)\b.*: Fast-forward")
_TRIED = re.compile(rf"{_MOVED.pattern}|(?:merge|pull)\b.*: (?:Merge made by|In-index merge)|$")  # A new worktree's first entry is empty.
_STAGED = re.compile("[MAT][MTD]")  # What `git status` says of a file staged in another version than the one beside it.
_EVERY_BRANCH = re.compile(r" \+?refs/(?:heads/)?\*:")  # What a remote is to fetch.
_IN_WORKTREE = re.compile(r"[/\\]worktrees[/\\][^/\\]+[/\\]modules[/\\]")  # Where the submodules of a linked worktree have their repositories.


class _Looks:
    """What Git says of the checkouts in question, until the time for one call is up."""

    def __init__(self, context: Context):
        self.context, self.until = context, time.monotonic() + LOOKS
        self.gone: dict[str, list[Shell | None]] = {}  # The folders that the call names, each with the deletes that do, or None for Git's.

    def left(self) -> float:
        if (left := self.until - time.monotonic()) <= 0:
            raise GuardError("no time is left to look")
        return left

    def ask(self, place: str | GitCall, *args: str, data: bytes | None = None) -> str:
        """What Git says in a folder, or where a command calls it."""
        call = place if isinstance(place, GitCall) else GitCall(place, (), None, [])
        return self.context.git_text(call, *args, data=data, timeout=self.left())

    def name(self, folders: Iterable[str], shell: Shell | None = None) -> None:
        for folder in folders:
            self.gone.setdefault(self.context.key(folder), []).append(shell)

    def reached(self, shell: Shell, paths: list[str]) -> set[str]:
        """Which of these paths a delete surely takes."""
        return {path for path, _ in traversed_guard_files(self.context, shell, paths, sure=True)}

    def taken(self, paths: Iterable[str]) -> set[str]:
        """Which of these paths the call takes, by themselves or with a folder above them."""
        found, asked = set[str](), dict[int, tuple[Shell, dict[str, None]]]()
        for path in paths:
            for shell in (shell for folder in self.context.lineage(path) for shell in self.gone.get(self.context.key(folder), ())):
                if shell is None:
                    found.add(path)
                else:
                    asked.setdefault(id(shell), (shell, {}))[1][path] = None
        return found.union(*(self.reached(shell, list(rest)) for shell, rest in asked.values()))

    def takes(self, path: str) -> bool:
        return bool(self.taken([path]))

    def worktrees(self, place: str | GitCall) -> list[str]:
        """The checkouts of the repository that a folder or a call belongs to, the main one first."""
        return [path for line in git_lines(self.ask(place, "worktree", "list", "--porcelain")) if line.startswith("worktree ")
                and (path := self.context.resolve(line.removeprefix("worktree "), None, follow=True))]

    def within(self, folders: Iterable[str], shell: Shell | None = None) -> set[str]:
        """The checkouts that go with folders: linked worktrees at any depth, and others that lie directly in one of the
        folders or in a checkout that goes."""
        context, found, tops = self.context, set[str](), set[str | None]()
        places = {context.key(folder): folder for folder in folders}
        self.name(places.values(), shell)
        places = {key: folder for key, folder in places.items() if os.path.isdir(folder) and not os.path.islink(folder)}

        def add(paths: Iterable[str]) -> None:
            for path in paths:
                if self.left() and path not in found and _is_checkout(context, path):
                    found.add(path)
                    add(_folders_in(path))

        for folder in places.values():
            add((folder, *_folders_in(folder)))
        for folder in {*found, *map(context.path.dirname, places.values())}:
            tops.add(next((above for above in context.lineage(folder) if _is_checkout(context, above)), None))
        for top in tops - {None}:
            if top and (not _own(context, top) or os.path.isdir(context.path.join(top, ".git", "worktrees"))):  # Else none is linked to it.
                with suppress(GuardError):
                    add(path for path in self.worktrees(top) if any(context.key(above) in places for above in context.lineage(path)))
        return found

    @cached_property
    def ours(self) -> set[str]:
        """The checkouts of the project's own repository, whose settings the session's Git follows anyway."""
        with suppress(GuardError):
            return {self.context.key(path) for path in self.worktrees(self.context.target)}
        return set()

    @cached_property
    def home(self) -> str | None:
        """The checkout that the project is in."""
        return self.context.toplevel(self.context.target)

    def status(self, path: str, ignored: str, *options: str) -> str:
        """`git status` of a checkout, with what of its submodules is `ignored`. In a checkout from elsewhere it would run what
        its own settings, or a submodule's, name as a filter."""
        if self.context.key(path) not in self.ours:
            found = self.context.git(GitCall(path, (), None, []), "config", "--show-scope", "--name-only", "--get-regexp", r"^filter\.",
                                     timeout=self.left())
            if found.returncode > 1 or re.search(rb"^(?:local|worktree)\t", found.stdout, re.M):
                raise GuardError("the settings of the checkout may name programs for Git to run")
            ignored = "all" if ignored == "all" else "dirty"
        return self.ask(path, "status", f"--ignore-submodules={ignored}", *options)

    def unsaved(self, path: str, parts: frozenset[str]) -> tuple[dict[str, str], list[str]]:
        """What goes with these parts of a checkout and isn't saved, in words, and the safe ways to go on."""
        said: dict[str, str] = {}
        above, folder, shared = (*git_lines(self.ask(path, "rev-parse", "--show-cdup", "--git-dir", "--git-common-dir")), "", "")[:3]
        if above:  # Its .git is broken, so Git answers for the checkout around it.
            return said, []
        join, linked = self.context.path.join, folder != shared
        store = "index" in parts and (marks := _marks(self.context, join(path, folder))) <= self.taken(marks)
        if not store and _FILES.isdisjoint(parts):  # Only a .git goes that names the repository, as a linked worktree's does.
            return said, []
        # The repository around a submodule keeps its commits, also those on no branch, unless it goes too, or the linked worktree.
        goes = "commits" in parts and not linked and (store or _IN_WORKTREE.search(folder) is not None and any(
            _is_checkout(self.context, tree) and self.takes(join(tree, ".git"))
            for tree in self.context.lineage(self.context.path.dirname(path))))
        with suppress(GuardError, OSError):  # One question without an answer leaves the other.
            said |= self._files(path, "index" in parts, store)
        with suppress(GuardError, OSError):
            if text := self._commits(path) if goes else self._loose_commits(path) if linked and "commits" in parts else "":
                said["commits"] = text
        if linked and said.keys() <= {"commits"}:
            return said, ["give its commits a branch there, with git switch -c NAME"]
        if goes:
            return said, ["move the folder elsewhere"] * (_own(self.context, path) and _FILES <= parts) + ["commit and push it there"]
        unforced = linked and _FILES <= parts and not os.path.isdir(join(path, folder, "modules"))  # Git leaves one with submodules.
        return said, ["commit it there, on a branch"] + ["use git worktree remove without --force, which keeps changed files"] * unforced

    def _files(self, path: str, index: bool, store: bool) -> dict[str, str]:
        """The files that go in a version that neither Git nor the project has: the one there or, with the `index`, the one
        staged, which stays with a file that stays unless the `store` goes. A submodule is looked at by itself."""
        plural, join = runtime("core.wording").plural, self.context.path.join
        codes = {entry[3:]: entry[:2] for entry in git_paths(self.status(
            path, "all", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all"))}
        rest, gone, lost = list(codes), set[str](), list[str]()
        while rest and len(lost) < MANY and time.monotonic() < self.until:
            names, rest = rest[:MANY], rest[MANY:]
            there = {join(path, name): name for name in names if self._holds(path, name, codes[name], index)}
            gone.update(there[file] for file in self.taken(there))
            lost += [name for name in names if (store or index and name in gone) and _STAGED.fullmatch(codes[name])
                     or name in gone and not self._copied(path, name)]
        if not lost:
            return {}
        changed, new = ([name for name in lost if (codes[name] == "??") is untracked] for untracked in (False, True))
        there = any(name in gone and os.path.lexists(join(path, name)) for name in lost)
        part, kind = ("files", "changed file") if there else ("staged", "staged file")
        counts = [plural(len(changed), kind)] * bool(changed) + [
            f"{len(new)} new" if changed else plural(len(new), "new file")] * bool(new)
        more = f" and {len(lost) - NAMED} more" if len(lost) > NAMED else ""
        shown = ", ".join(quoted(name if len(name) <= NAME else f"{name[:NAME]}…") for name in [*changed, *new][:NAMED])
        return {part: f"{'at least ' * (bool(rest) or time.monotonic() >= self.until)}{' and '.join(counts)} ({shown}{more})"}

    def _holds(self, path: str, name: str, code: str, index: bool) -> bool:
        """Whether a file is there, or with the `index` staged, in a version that Git won't keep. Tools make theirs again, a link
        holds nothing itself, and a name that ends in / is a checkout's."""
        file = self.context.path.join(path, name)
        if code == "??":
            return not (runtime("core.tool_files").is_tool_file(name) or name.rpartition("/")[2] in ("", *_CLUTTER) or os.path.islink(file))
        return code != "D " and (index and code[0] in "MAT" or code[1] != " " and os.path.lexists(file))

    def _copied(self, path: str, name: str) -> bool:
        """Whether the project has the same file and keeps it, as when a session tries its new test on an older state. It may
        have the ones that no time is left for."""
        here, there = (self.context.path.join(folder, name) for folder in (path, self.home or path))
        with suppress(OSError):
            return time.monotonic() >= self.until or (os.path.getsize(here) <= COMPARED and not os.path.samefile(here, there)
                                                      and filecmp.cmp(here, there, shallow=False) and not self.takes(there))
        return False

    def _count(self, path: str, *revisions: str, data: bytes | None = None) -> int:
        return int(self.ask(path, "rev-list", "--count", "--ignore-missing", *revisions, data=data))

    def _log(self, path: str, *what: str) -> list[list[str]]:
        """The entries of reflogs, the newest first: the ref, the commit and how it came there. None where Git can't tell."""
        with suppress(GuardError):
            return [line.split("\t", 2) for line in git_lines(self.ask(
                path, "-c", "log.showSignature=false", "-c", "log.date=default", "log", "-g", "--format=%gD%x09%H%x09%gs", *what))]
        return []

    def _new(self, path: str, made: set[str], *kept: str, data: str = "") -> bool:
        """Whether nothing of `kept` has one of the commits made here."""
        return bool(made) and self._count(path, "--stdin", "--not", *kept, data=(data + "".join(f"{commit}\n" for commit in made)).encode()) > 0

    def _loose_commits(self, path: str) -> str:
        """The commits made in a linked worktree that no branch or tag has. The others stay in the repository. A clean merge is
        made to see whether two fit."""
        lost = self._count(path, "HEAD", "--not", "--glob=refs/*")
        new = lost and self._new(path, _made(self._log(path, "HEAD"), _TRIED), "--glob=refs/*")
        return f"{runtime('core.wording').plural(lost, 'commit')} on no branch" if new else ""

    def _commits(self, path: str) -> str:
        """The commits and stashes that only a repository of its own has."""
        if not (remotes := git_lines(self.ask(path, "remote"))):
            with os.scandir(self.context.path.join(path, ".git")) as entries:
                if time.time() - min(entry.stat().st_mtime for entry in entries) < TRIAL:
                    return ""
        log = self._log(path, "--exclude=refs/remotes/*", "--all")
        lost, stashes = self._unpushed(path, log, remotes), sum(ref.startswith("refs/stash@") for ref, _, _ in log)
        what = [runtime("core.wording").plural(lost, "commit")] * bool(lost) + [f"{stashes} stash{'' if stashes == 1 else 'es'}"] * bool(stashes)
        return f"{' and '.join(what)} {'that no remote is known to have' if remotes else 'in a repository without a remote'}" if what else ""

    def _unpushed(self, path: str, log: list[list[str]], remotes: list[str]) -> int:
        """How many commits no remote has. What was fetched, a tag or a single commit too, one has, but not what a tag names that
        was made here. A branch whose upstream of the same name is gone was pushed once, unless the remote never had a branch.
        Git notes a push only for branches that it fetches, so in a clone of one branch, as --depth makes it, the guard can't tell."""
        made, kept, data = _made(log, _MOVED), ("--remotes", "FETCH_HEAD") if remotes else (), ""
        if remotes:
            fetched: list[str] = []
            with suppress(GuardError):  # Git fails when nothing is set.
                fetched = git_lines(self.ask(path, "config", "--get-regexp", r"^remote\..+\.fetch$"))
            if not {f"remote.{name}.fetch" for name in remotes} <= {line.split(" ")[0] for line in fetched if _EVERY_BRANCH.search(line)}:
                return 0
            had = self.ask(path, "for-each-ref", "--count=1", "refs/remotes")
            for line in git_lines(self.ask(path, "for-each-ref", "refs/heads", "refs/tags", "--format=%(refname)%09%(upstream:track)%09"
                                           "%(upstream:short)%09%(objectname)%09%(*objectname)")):
                ref, track, upstream, commit, target = line.split("\t")
                if (had and track == "[gone]" and upstream.endswith(ref.removeprefix("refs/heads"))
                        or ref.startswith("refs/tags/") and (target or commit) not in made):
                    data += f"^{commit}\n"
        lost = self._count(path, "--stdin", "--exclude=refs/stash", "--all", "--not", *kept, data=data.encode())
        cloned = any(ref.startswith("HEAD@") and how.startswith("clone: ") for ref, _, how in log)
        # When the log goes back to the clone and tells of none made here, they came from elsewhere, such as a pull request's.
        return 0 if cloned and not self._new(path, made, *kept, data=data) else lost


def _made(log: list[list[str]], known: re.Pattern[str]) -> set[str]:
    """The commits made in a checkout, those of which its log doesn't tell in a `known` way."""
    return {commit for ref, commit, how in log if not ref.startswith("refs/stash@") and not known.match(how)}


def _own(context: Context, path: str) -> bool:
    """Whether a checkout is a repository of its own. A linked worktree's `.git` is a file that names its repository."""
    return os.path.isdir(context.path.join(path, ".git"))


def _marks(context: Context, repository: str) -> set[str]:
    """Stand-ins for what a repository holds: such a file as its index, and such a one as an object or a branch."""
    return {context.path.join(repository, _ANY), context.path.join(repository, _ANY, _ANY, _ANY)}


def _is_checkout(context: Context, path: str) -> bool:
    return os.path.lexists(context.path.join(path, ".git")) and not os.path.islink(path)


def _folders_in(folder: str) -> list[str]:
    with suppress(OSError), os.scandir(folder) as entries:
        return [entry.path for entry in entries if entry.is_dir(follow_symlinks=False)]
    return []


def _spared(context: Context, shell: Shell) -> bool:
    """Whether a delete may leave a checkout alone: a program only the shell knows, an rsync, which keeps what its source has, or
    one with a filter or as a dry run."""
    return shell.program in (None, "rsync") or (shell.dialect == "pwsh" or shell.program in ("remove-item", "ri")) and not {
        "filter", "include", "exclude", "stream", "whatif"}.isdisjoint(pwsh_arguments(context, shell, REMOVE_ITEM, ITEM_VALUES)[0])


def _deleted(looks: _Looks, shell: Shell, targets: list[Target]) -> Iterator[tuple[str, frozenset[str]]]:
    """What a delete takes of checkouts, where the guard can tell what it reaches."""
    context, join = looks.context, looks.context.path.join
    paths = [target.path for target in targets
             if target.path and not context.remote(target.path) and not context.in_temp(target.path)]
    if not paths or _spared(context, shell):
        return
    found = looks.within(paths, shell)
    bare = {folder for folder, name in map(context.path.split, paths) if name == ".git" and _is_checkout(context, folder)}
    stores = {path: _marks(context, join(path, ".git")) if _own(context, path) else {join(path, ".git")} for path in found | bare}
    files = {path: {join(path, _ANY), join(path, _ANY, _ANY)} for path in found}  # At the top alone it takes a part.
    reached = looks.reached(shell, [mark for marks in (*stores.values(), *files.values()) for mark in marks])
    for path, store in stores.items():
        parts = [_FILES] * (path in files and files[path] <= reached) + [_STORE] * (store <= reached)  # `rm -rf NAME/*` leaves .git.
        if parts and looks.left():
            yield path, frozenset().union(*parts)


def _removed(looks: _Looks, shell: Shell, call: GitCall) -> Iterator[tuple[str, frozenset[str]]]:
    """The checkouts that `git worktree remove` takes, with those in them. Without --force it leaves one that isn't clean.
    Git reads a name as the end of one worktree's path, or else as a path."""
    context = looks.context
    pairs = list(option_pairs(call.args, names=negatable("--force")))
    words = [values for option, values in pairs if option is None]
    if not words or single(words[0]) != "remove":
        return
    forced = "--force" in settled_options(pairs, {"-f": "--force"})
    listed = looks.worktrees(call)
    gone = {path for path, _ in traversed_guard_files(context, shell, listed[1:], sure=True)}  # Handed over by a find.
    for value in (value for values in words[1:] for value in values or [] if value.feed is None):
        end, keys = context.key(f"/{value.text}"), {path: context.key(path) for path in listed}
        named = [path for path in listed if keys[path].endswith(end)] or [  # As on a disk that ignores case.
            path for path in listed if keys[path].casefold().endswith(end.casefold())]
        paths = named if len(named) == 1 else [target.path for target in context.targets([value], call.cwd, follow=True)]
        gone.update(tree for tree in listed[1:] if any(path and names_same_file(context, path, tree) for path in paths))
    yield from ((path, _WHOLE) for path in looks.within(
        path for path in gone if forced or not looks.status(path, "none", "--porcelain")))


def _emptied(looks: _Looks, shell: Shell, call: GitCall) -> Iterator[tuple[str, frozenset[str]]]:
    """The submodules that `git rm` and `git submodule deinit` empty, which take --force for one that isn't clean, with the
    checkouts in them. Git tells which ones the words mean, and moves a .git out of a submodule first."""
    context = looks.context
    pairs = list(option_pairs(call.args, names=GIT_RM_NAMES))
    options, words = settled_options(pairs, GIT_RM_ALIASES), [values for option, values in pairs if option is None]
    if "--force" not in options or options.keys() & {"--cached", "--dry-run"} or call.command == "submodule" and (
            not words or single(words.pop(0)) != "deinit"):
        return
    named = [value.text for values in words for value in values or [] if value.feed is None] or [":/"] * ("--all" in options)
    listed = git_paths(looks.ask(call, "ls-files", "--stage", "-z", "--", *named)) if named else []
    place = context.resolve(".", call.cwd) or ""
    paths = [context.path.normpath(context.path.join(place, entry.partition("\t")[2])) for entry in listed if entry.startswith("160000 ")]
    yield from ((path, _WHOLE - {"commits"} if path in paths else _WHOLE) for path in looks.within(paths))


def _cleaned(looks: _Looks, shell: Shell, call: GitCall) -> Iterator[tuple[str, frozenset[str]]]:
    """The checkouts that `git clean` takes, which needs --force twice. In a dry run Git names the folders that it would then
    remove, and with one --force the checkouts in them that it would leave."""
    context, texts = looks.context, call.texts()
    pairs, options = rewriter_pairs(call), rewriter_parts(call)[0]
    kept = [single(values) for option, values in pairs if option in ("-e", "--exclude")]
    words = [values for option, values in pairs if option is None] + (call.args[texts.index("--") + 1:] if "--" in texts else [])
    if (sum(option in ("-f", "--force") for option, _ in pairs) < 2 or options.keys() & {"--dry-run", "--interactive", "-i"}
            or None in kept or any(values is None or any(value.feed is not None for value in values) for values in words)):
        return
    rest = (*(flag for flag in ("-d", "-x", "-X") if flag in options), *(f"--exclude={text}" for text in kept if text), "--",
            *(value.text for values in words for value in values or []))

    def said(forced: str, start: str) -> list[str]:
        lines = git_lines(looks.ask(call, "-c", "core.quotePath=false", "clean", forced, *rest))
        place = context.resolve(".", call.cwd) or ""
        return [context.path.normpath(context.path.join(place, line.removeprefix(start))) for line in lines if line.startswith(start)]

    removed, left = said("-nff", "Would remove "), said("-nf", "Would skip repository ")
    looks.name(removed)
    yield from ((path, _WHOLE) for path in looks.within(
        path for path in (*removed, *left) if _is_checkout(context, path) and looks.takes(path)))


def _taken(looks: _Looks) -> dict[str, frozenset[str]]:
    """The checkouts that a call takes away, each with what of it goes."""
    context, taken = looks.context, {}
    takes = [_deleted(looks, shell, targets) for shell, targets in deletes(context)]
    for shell in context.commands:
        with suppress(GuardError):
            call = context.git_call(shell)
            if call and (take := {"worktree": _removed, "clean": _cleaned, "rm": _emptied, "submodule": _emptied}.get(call.command or "")):
                takes.append(take(looks, shell, call))
    for take in takes:
        with suppress(GuardError, OSError):
            for path, parts in take:
                taken[path] = parts | taken.get(path, frozenset())
    for path in [path for path, parts in taken.items() if _STORE <= parts and os.path.isdir(context.path.join(path, ".git", "worktrees"))]:
        with suppress(GuardError):  # The repository holds the indexes of its linked worktrees, wherever those lie.
            for tree in looks.worktrees(path)[1:]:
                taken[tree] = taken.get(tree, frozenset()) | {"index"}
    return taken


def checkout_rule(context: Context) -> Iterator[Finding]:
    """One finding for the checkouts with work that a call takes away, unless they are temporary or allowed."""
    rule, looks = RULES[0], _Looks(context)
    lost: dict[str, tuple[dict[str, str], list[str]]] = {}
    taken = _taken(looks)
    for path, parts in sorted(taken.items()):
        if len(lost) <= NAMED and not context.in_temp(path) and not context.allowed(rule, path):
            with suppress(GuardError, OSError):
                if (found := looks.unsaved(path, parts))[0]:
                    lost[path] = found
    if not lost:
        return
    named = [("the .git of " * _FILES.isdisjoint(taken[path]) + quoted(path), " and ".join(said.values()))
             for path, (said, _) in lost.items()][:NAMED]
    listed = [f"{path} with {what}" for path, what in named]
    many = len(lost) > NAMED  # It stopped to look there.
    reason = (f"it removes {named[0][0]}, a checkout with unsaved work: {named[0][1]}." if len(lost) == 1 else
              f"it removes {f'more than {NAMED}' if many else len(lost)} checkouts with unsaved work"
              f"{', among them' if many else ':'} {', '.join(listed[:-1])} and {listed[-1]}.")
    ways = next(iter(lost.values()))[1] if len({tuple(ways) for _, ways in lost.values()}) == 1 else [
        "commit it there, on a branch, and push it from a repository of its own"]
    if any("files" in said for said, _ in lost.values()):
        ways = [*ways, "delete there, by name, what nobody needs"]
    barred = many or any(map(context.protected, lost))  # No `allow` for the project itself, which holds the others.
    otherwise = context.how_user(rule) if barred else context.how_allow(rule, *lost)
    yield Finding(rule, reason, f"save it first in a call of its own: {', or '.join(ways)}; otherwise {otherwise}",
                  () if barred else tuple(lost))
