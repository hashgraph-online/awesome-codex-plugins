"""Where a project's saved states live: a Git repository of nicodeen's own, and how undo asks Git about it."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from ..changes import git_listing as _git_listing
from ..core import policy as _policy
from ..core import storage as _storage
from ..team.team_git import _REPOSITORY_ENV

LOCK_SECONDS, GIT_SECONDS = 10.0, 120
RESCUE = ("look for a lost file with undo find FILE, which reads Git's stashes and lost commits, the records of your sessions "
          "and your editor's history")
# Dependencies and build output, for a project without Git, whose .gitignore files may not name them.
HEAVY = ("node_modules/", ".venv/", "venv/", "__pycache__/", ".next/", ".nuxt/", ".gradle/", "Pods/", ".tox/", ".DS_Store")
# Over the user's own: some would have Git miss changes, or write a link as a file.
GIT_SETTINGS = ("core.hooksPath=/dev/null", "core.fsmonitor=false", "core.splitIndex=false", "core.longpaths=true", "core.quotePath=false",
                "core.ignoreStat=false", "core.checkStat=default", "core.trustctime=true", "core.symlinks=true",
                "core.logAllRefUpdates=false", "log.showRoot=true", "log.showSignature=false")
# In the settings of a store, any section but those `git init` fills. Git runs the programs others name, such as filters and hooks.
OTHER_SETTINGS = re.compile(r"\[(?!(?:core|extensions|receive)\])", re.I)


class UndoError(ValueError):
    def __init__(self, code: str, message: str, **details: Any):
        super().__init__(message)
        self.code, self.details = code, details


@dataclass(frozen=True)
class Store:
    """The saved states of one project: a Git work tree from its top, whichever folder of it was `asked` for, or a folder
    without Git. The worktrees of a repository share the objects, and each has its own index and list, under the name Git
    knows it by and the time it was made, so that they stay with a project that is moved or spelled another way, and not
    with a worktree that gets the name of one that is gone."""
    root: Path
    folder: Path
    in_git: bool
    asked: Path
    worktree: str = ""

    @property
    def key(self) -> str:
        return hashlib.sha256(os.fsencode(self.worktree)).hexdigest()[:16]

    @property
    def index(self) -> Path:
        return self.folder / f"index-{self.key}"

    @property
    def log(self) -> Path:
        return self.folder / f"states-{self.key}.json"

    @property
    def refs(self) -> str:
        return f"refs/undo/{self.key}"

    def git(self, *args: str, data: bytes | None = None, index: Path | None = None, **env: str) -> bytes:
        return run_git(self.root, *args, data=data, env={**self.environment(index), **env})

    def word(self, *args: str, data: bytes | None = None, index: Path | None = None) -> str:
        return self.git(*args, data=data, index=index).decode("ascii").strip()

    def environment(self, index: Path | None = None) -> dict[str, str]:
        return {"GIT_DIR": str(self.folder), "GIT_WORK_TREE": str(self.root), "GIT_INDEX_FILE": str(index or self.index)}

    @cached_property
    def folds(self) -> bool:
        """Whether the disk takes names that differ only in letter case for one, as those of macOS and Windows do."""
        return os.path.lexists(self.root / (".GIT" if self.in_git else _policy.STATE_DIRS[0].upper()))

    def same(self, name: str) -> str:
        """A name as the disk compares it."""
        return fold_name(name) if self.folds else name


def fold_name(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


def run_git(root: Path, *args: str, data: bytes | None = None, env: dict[str, str] | None = None,
            closed: list[str] | None = None) -> bytes:
    environment = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV}
    environment |= {"GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1", "LC_ALL": "C", **(env or {})}
    command = ["git", *(part for setting in GIT_SETTINGS for part in ("-c", setting)), *args]
    try:
        result = subprocess.run(command, cwd=root, env=environment, input=data, capture_output=True, timeout=GIT_SECONDS,
                                check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise UndoError("undo-needs-git", f"Undo keeps its states with Git, which did not run: {exc}") from exc
    if result.returncode:
        raise UndoError("undo-git-failed", result.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed.")
    if closed is not None:
        closed.extend(_git_listing.closed(result.stderr))
    return result.stdout


def ask_git(folder: str | os.PathLike[str], *args: str) -> str | None:
    """Git's answer about the repository that holds a folder, or None when there is none."""
    try:
        return os.fsdecode(run_git(Path(folder), *args)).rstrip("\r\n")
    except UndoError as exc:
        if exc.code != "undo-git-failed":
            raise
        return None


def split_names(data: bytes) -> list[str]:
    return [name for name in os.fsdecode(data).split("\0") if name]


def join_names(names: Iterable[str]) -> bytes:
    return os.fsencode("".join(f"{name}\0" for name in names))


def locate_store(target: str | os.PathLike[str]) -> Store:
    """Where the project's states are, or will be. A store that has settings undo did not make, or takes them from elsewhere,
    is refused: it may have come with the project's files."""
    store = place_store(target)
    config = store.folder / "config"
    if (config.is_file() and OTHER_SETTINGS.search(config.read_text(encoding="utf-8", errors="replace"))
            or any(os.path.lexists(store.folder / name) for name in ("commondir", "config.worktree"))):
        raise UndoError("undo-store-not-own", f"{store.folder} has settings that undo did not make, by which Git could run a program. "
                        "It may have come with the project. Move that folder aside, then run this again.")
    return store


def place_store(target: str | os.PathLike[str]) -> Store:
    """A Git work tree is saved from its top, so that going back covers all a turn changed, whichever folder was asked for.
    One its repository ignores keeps its states in its own state folder, as a folder without Git does, and goes on there
    when `git init` makes a repository of it."""
    asked = _storage.resolve_path(target)
    if not asked.is_dir():
        raise UndoError("undo-no-project", f"No project folder at {asked}.")
    no_projects = Path(asked.anchor), Path.home().resolve()
    if asked in no_projects:
        raise UndoError("undo-not-a-project", f"{asked} is not a project folder; pass one with --target-dir.")
    if _begun(own := store_beside(asked, asked)):
        return own
    said = ask_git(asked, "rev-parse", "--show-toplevel", "--git-common-dir", "--git-dir")
    if said is None:
        if ask_git(asked, "rev-parse", "--git-dir") is not None:
            raise UndoError("undo-not-a-project", f"{asked} has a repository but no files of it; pass a checkout with --target-dir.")
        return own
    top, *folders = map(Path, said.split("\n"))
    if len(folders) != 2:
        raise UndoError("undo-not-a-project", f"Undo cannot save a project whose path holds a line break: {str(asked)!r}.")
    # A repository of the whole home folder, as some keep their settings in, is not the project either.
    if top in no_projects or not _storage.same_file(top, asked) and ask_git(asked, "check-ignore", "--quiet", "--", ".") is not None:
        return own
    if _begun(earlier := store_beside(top, asked)):
        return earlier
    common, git_folder = (asked / folder for folder in folders)  # The first relative to the folder, from older Git too.
    return Store(top, common.resolve() / "nicodeen/undo", True, asked, "" if _storage.same_file(common, git_folder) else
                 f"{git_folder.name} {(git_folder / 'commondir').stat().st_mtime_ns}")  # Git writes that file once.


def store_beside(root: Path, asked: Path) -> Store:
    """The store of a project without Git."""
    return Store(root, root / _policy.STATE_DIRS[0] / "undo", False, asked)


def _begun(store: Store) -> bool:
    """Whether a store beside a project holds its states. One that Git tracks came with a clone, and all it takes in would
    go into the next commit."""
    return store.log.exists() and not ask_git(store.root, "ls-files", "--cached", "--", f":(icase){_policy.STATE_DIRS[0]}/undo")


def find_store(target: str | os.PathLike[str]) -> Store | None:
    store = locate_store(target)
    return store if (store.folder / "HEAD").is_file() else None


def open_store(target: str | os.PathLike[str]) -> Store:
    """The project's store, made when missing."""
    store = locate_store(target)
    folder = store.folder
    if not store.in_git:
        _storage.ignored_folder(str(folder.parent), folder.name)
    with _storage.file_lock(folder / "store", LOCK_SECONDS):  # Every worktree uses it, and several may begin at once.
        if (folder / "HEAD").is_file():
            return store
        if os.name == "posix":
            folder.chmod(0o700)  # States may hold ignored files, such as .env.
        (folder / "info").mkdir(exist_ok=True)
        # The last word on conversions: every file is stored as its bytes stand on disk.
        (folder / "info/attributes").write_text("* -text -ident -filter -working-tree-encoding\n", encoding="utf-8")
        if not store.in_git:
            (folder / "info/exclude").write_text("".join(f"{name}\n" for name in HEAVY), encoding="utf-8")
        hashing = store.in_git and ask_git(store.root, "rev-parse", "--show-object-format") or "sha1"
        # Last, as its HEAD marks a store as whole.
        run_git(store.root, "init", "--quiet", "--template=", f"--object-format={hashing}",
                env={"GIT_DIR": str(folder), "GIT_DEFAULT_REF_FORMAT": "files"})
        store.git("config", "core.bare", "false")
        return store


def object_sizes(git: Callable[..., bytes], objects: Iterable[str], what: str = "objectsize", **env: str) -> dict[str, int]:
    """The size of each object, by the name asked for; one the repository lacks has none."""
    objects = list(objects)
    said = git("cat-file", f"--batch-check=%({what})", data=os.fsencode("".join(f"{name}\n" for name in objects)), **env)
    return {name: int(size) for name, size in zip(objects, said.splitlines()) if size.isdigit()}


def name_tree(store: Store, reference: str, tree: str) -> None:
    """Have a reference keep a tree. This process holds the list's own lock, so one on the reference is of a killed run."""
    with suppress(OSError):
        (store.folder / f"{reference}.lock").unlink()
    store.git("update-ref", reference, tree)


def drop_references(store: Store, below: str, keep: Iterable[str] = ()) -> None:
    """Drop the references below a name, but for those to keep."""
    gone = [name for name in store.git("for-each-ref", "--format=%(refname)", below).decode("ascii").split() if name not in keep]
    lock = store.folder / "packed-refs.lock"
    with suppress(OSError):  # Every worktree uses this one: a live command that holds it ends within the time limit.
        if time.time() - lock.stat().st_mtime > GIT_SECONDS:
            lock.unlink()
    store.git("update-ref", "--stdin", data="".join(f"delete {name}\n" for name in gone).encode("ascii"))


@contextmanager
def scratch_index(store: Store) -> Iterator[Path]:
    """The path of an index for one step, in a folder of its own: a Git command that outlives a killed run writes nowhere
    else. What such runs left goes, but for those that keep another index and hold another lock, as the finish check does."""
    for left in store.folder.glob(f"scratch-{store.index.name}.*"):
        shutil.rmtree(left, ignore_errors=True)
    folder = tempfile.mkdtemp(prefix=f"scratch-{store.index.name}.", dir=store.folder)
    try:
        yield Path(folder, "index")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def still_there(log: Path, root: str) -> bool:
    """Whether the project of a list is still where it says, and not a worktree made since in the same place."""
    try:
        return place_store(root).log == log
    except UndoError as exc:
        if exc.code == "undo-needs-git":
            raise
        return False
