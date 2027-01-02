"""Which two sides a merge, a rebase or a cherry-pick brings together: their commits, where they part, and what became of them."""

from __future__ import annotations

from collections.abc import Generator, Iterable, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, replace
import functools
import io
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..core import git_files as _git_files
from ..core.throwaway import ThrowawayFolder
from ..team.team_git import _REPOSITORY_ENV

MERGED = re.compile(r"Merge (?:[^']*'(?P<name>[^']+)'(?: of \S+)?(?: into '?(?P<into>[^\s']+))?|pull request \S+ from (?P<pull>\S+))")
SUBJECT = ("log", "-1", "--no-show-signature", "--format=%s")


class Git:
    """Git in one repository, which stays as it is and may be read-only: what a trial merge writes goes to a folder of its own."""

    def __init__(self, root: Path, own: str, env: Mapping[str, str] | None = None):
        self.root = root
        objects = (root / (_provenance.git(root, "rev-parse", "--git-path", "objects") or "").strip()).resolve()
        # What Git says is read, so it stays English and as long as usual; and a merge may need objects that a partial clone fetches when asked.
        self.env = {key: value for key, value in (env or os.environ).items() if key not in _REPOSITORY_ENV | {"GIT_DIFF_OPTS", "GIT_MERGE_VERBOSITY"}} | {
            "GIT_OBJECT_DIRECTORY": Path(own).as_posix(), "GIT_ALTERNATE_OBJECT_DIRECTORIES": json.dumps(objects.as_posix(), ensure_ascii=False),
            "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}

    def run(self, *args: str, fetch: bool = False, stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        return _integrity._git(self.root, "--no-optional-locks", *args, env=self.env | ({} if fetch else {"GIT_NO_LAZY_FETCH": "1"}), stdin=stdin)

    def text(self, *args: str) -> str:
        """What Git prints, or "" when it fails."""
        ran = self.run(*args)
        return "" if ran.returncode else ran.stdout.decode("utf-8", "replace")

    def ask(self, *args: str) -> str:
        return self.text(*args).strip()

    def names(self, *args: str) -> list[str]:
        """The files that Git lists with `-z`."""
        return [name for name in self.text(*args).split("\0") if name]

    @functools.cached_property
    def config(self) -> dict[str, str]:
        """What people set for Git here, by names in lower case."""
        return dict(entry.partition("\n")[::2] for entry in self.names("config", "--null", "--list"))

    def each(self, names: list[str], *args: str) -> list[str]:
        """The line that Git prints for each name it reads."""
        return self.run(*args, stdin="".join(f"{name}\n" for name in names).encode()).stdout.decode("utf-8", "replace").splitlines() if names else []

    def read(self, commit: str | None, paths: Iterable[str]) -> dict[str, list[str]]:
        """The lines of many files at once, in a commit, in the index if it is "", or on disk, where Git may have written them with CRLF; a file that
        isn't there is left out."""
        if commit is None:
            return {path: [line.removesuffix("\r") for line in lines] for path in paths if (lines := _provenance.file_lines(self.root / path)) is not None}
        asked, found = [path for path in dict.fromkeys(paths) if "\n" not in path], {}
        told = io.BytesIO(self.run("cat-file", "--batch", stdin="".join(f"{commit}:{path}\n" for path in asked).encode()).stdout if asked else b"")
        for path in asked:
            if (size := told.readline().rpartition(b" ")[2].strip()).isdigit():
                text = told.read(int(size) + 1)[:-1].decode("utf-8", "replace")
                found[path] = [line.removesuffix("\r") for line in text.removesuffix("\n").split("\n")] if text else []
        return found

    def lines(self, path: str, commit: str | None) -> list[str]:
        return self.read(commit, [path]).get(path, [])


@contextmanager
def opened(root: Path, env: Mapping[str, str] | None = None) -> Generator[Git]:
    """Git in one repository, for as long as somebody reads what its trial merges write."""
    with ThrowawayFolder(prefix="nicodeen-") as own:
        try:
            yield Git(root, own, env)
        except _integrity.IntegrityError as exc:
            raise ValueError(str(exc)) from exc


@dataclass(frozen=True)
class Case:
    """Two sides, each a name and a commit, where they part, and what became of them: a commit, "" for the index, which the next commit takes, or
    None for the files on disk."""
    start: str
    sides: tuple[tuple[str, str], tuple[str, str]]
    result: str | None = None
    planned: bool = False
    picked: bool = False  # One commit is carried over, so the sides part at its parent.
    unrelated: bool = False  # They share no history, so they start from nothing.


def _commit(git: Git, name: str) -> str:
    if (commit := _provenance.commit_id(git.root, name)) is None:
        raise ValueError(f"{name} names no commit here.")
    return commit


def _short(name: str) -> str:
    """A name as people read it: 12 characters of a commit's 40 or 64."""
    return name[:12] if re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", name) else name


def _name(git: Git, commit: str, said: re.Match[str] | None) -> str:
    """What comes in: as the merge's message calls it, else a branch that ends in the commit, the default one first, or the commit."""
    if said:
        return _short(said["name"] or said["pull"])
    refs = [ref for ref in git.ask("for-each-ref", f"--points-at={commit}", "--format=%(refname)", "refs/heads", "refs/remotes").split() if not ref.endswith("/HEAD")]
    return next((ref.split("/", 2)[2] for ref in (*_git_files.DEFAULT_REFS, *refs) if ref in refs), commit[:12])


def _joint(git: Git, one: str, other: str) -> str:
    """The commit that stands for two where the sides part, when each took in the other before: both merged, as Git does it, which moves no file after
    its folder there."""
    tree = git.run("-c", "merge.directoryRenames=false", "merge-tree", "--write-tree", one, other, fetch=True).stdout.decode("utf-8", "replace").split("\n")[0]
    return git.ask("-c", "user.name=nicodeen", "-c", "user.email=nicodeen@example.invalid", "commit-tree", tree, "-p", one, "-p", other, "-m", "start") or one


def _carried(git: Git, head: str, here: str) -> Case | None:
    """A rebase, a cherry-pick or a revert that waits for its clashes to be settled."""
    # Git leaves REBASE_HEAD behind when a rebase is done.
    folders = git.ask("rev-parse", "--git-path", "rebase-merge", "--git-path", "rebase-apply").splitlines()
    rebasing = any((git.root / folder).is_dir() for folder in folders)
    for ref in ("REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD") if rebasing else ("CHERRY_PICK_HEAD", "REVERT_HEAD"):
        if other := _provenance.commit_id(git.root, ref):
            subject, parent = f"{other[:12]} {git.ask(*SUBJECT, other)}", _commit(git, f"{other}^")
            ours = (f"what it goes onto ({head[:12]})" if ref == "REBASE_HEAD" else here, head)
            return (Case(other, (ours, (f"the revert of {subject}", parent)), picked=True) if ref == "REVERT_HEAD" else
                    Case(parent, (ours, (subject, other)), picked=True))
    return None


def _coming_in(git: Git) -> tuple[str, str] | None:
    """The name and the commit of what a merge under way takes in, also with `--squash`."""
    def note(name: str) -> str:
        path = git.root / git.ask("rev-parse", "--git-path", name)
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""

    if other := _provenance.commit_id(git.root, "MERGE_HEAD"):
        return _name(git, other, MERGED.match(note("MERGE_MSG"))), other
    took = re.search(r"^commit ([0-9a-f]{40,64})$", note("SQUASH_MSG"), re.MULTILINE)  # It may stay when the squash is thrown away.
    if took and git.run("diff", "--cached", "--quiet", "--ignore-submodules=none").returncode and (other := _provenance.commit_id(git.root, took[1])):
        return _name(git, other, None), other
    return None


def find(git: Git, base: str | None = None, commit: str | None = None, before: str | None = None) -> Case:
    """The merge, rebase, cherry-pick or revert under way, the finished one that is named, the one to come, or the newest."""
    head = _commit(git, "HEAD")
    here = git.ask("symbolic-ref", "--short", "-q", "HEAD") or head[:12]

    def shallow() -> str:
        return (" This clone holds only the newest commits: `git fetch --unshallow` brings the others."
                if git.ask("rev-parse", "--is-shallow-repository") == "true" else "")

    def between(ours: tuple[str, str], theirs: tuple[str, str], **rest: Any) -> Case:
        if not (starts := git.ask("merge-base", "--all", ours[1], theirs[1]).split()):
            if (cut := shallow()) or rest.get("planned") or not theirs[1]:
                raise ValueError(f"{ours[0]} and {theirs[0]} share no history.{cut}")
            return Case(git.run("hash-object", "-t", "tree", "--stdin", stdin=b"").stdout.decode().strip(), (ours, theirs), unrelated=True, **rest)
        return Case(functools.reduce(functools.partial(_joint, git), starts), (ours, theirs), **rest)

    def merged(merge: str) -> Case:
        _, *parents = git.ask("rev-list", "--parents", "-n", "1", merge).split()
        squashed = ""
        if base and len(parents) == 1:
            squashed = _short(base)
            parents.append(_commit(git, base))
        if len(parents) != 2:
            cut = shallow()
            squash = " If it is a squashed one, name the branch it took in with --base." if len(parents) == 1 and not cut else ""
            raise ValueError(f"{merge[:12]} is no merge of two branches.{cut}{squash}")
        said = MERGED.match(git.ask(*SUBJECT, merge))
        into = here if merge == head else said and said["into"] or "the branch it went into"
        return between((into, parents[0]), (squashed or _name(git, parents[1], said), parents[1]), result=merge)

    if commit:
        return merged(_commit(git, commit))
    if not before:
        clashing = git.ask("ls-files", "--unmerged")
        result = None if clashing else ""  # Git commits nothing while a file clashes, so until then the files on disk count.
        if carried := _carried(git, head, here):
            return replace(carried, result=result)
        if other := _coming_in(git):
            return between((here, head), other, result=result)
        if clashing:
            raise ValueError("Files clash here, but no merge, rebase, cherry-pick or revert is under way, so the two sides are unknown. "
                             "`git stash pop` and `git checkout --merge` leave that behind: settle the files by hand.")
    default = base or _git_files.first_ref(git.root, _git_files.DEFAULT_REFS)
    tip = _commit(git, default) if default else head
    into = _short(base or git.ask("rev-parse", "--abbrev-ref", default or head) or here)
    if before:
        return between((f"{here} before", _commit(git, before)), (into, git.ask("merge-base", head, tip)), result=head)
    if not _provenance.is_ancestor(git.root, tip, head):
        return between((here, head), (into, tip), planned=True)
    if newest := git.ask("rev-list", "--merges", "--first-parent", "-n", "1", head, *(() if tip == head else ("--not", tip))):
        return merged(newest)
    if tip == head and not base:
        raise ValueError(f"Say with --base which branch comes into {here}.{shallow()}")
    raise ValueError(f"{here} already holds all of {into}, and no merge is on this branch.{shallow()} After a rebase, name the commit where the "
                     "branch stood before it with --before, such as `@{1}` right after it.")
