"""Where a change starts, and its files as they stand at its end: the base commit, the diff and what no rule can read."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..core import git_files as _git_files
from ..core import wording as _wording
from ..testing import changed_sources as _changed_sources
from . import change_snapshot as _change_snapshot
from . import git_listing as _git_listing
from . import integrity as _integrity
from . import provenance as _provenance
from .changed_file import HASH, SCRIPTS, SLASH, Changed, split_lines
from .whose_files import MIGRATIONS, Others


@dataclass(frozen=True)
class Start:
    """Where a change starts: the commit, the branch it was compared with and that branch's newest commit, and what a reader should know
    about the choice."""
    commit: str
    ref: str | None = None
    note: str | None = None
    tip: str | None = None


def _named(ref: str) -> str | None:
    """A branch or tag as people write it, or None for a bare commit."""
    return re.sub(r"^refs/(?:heads|remotes|tags)/", "", ref) if ref.startswith("refs/") else None


def start_of(root: Path, name: str | None, head: str = "HEAD") -> Start:
    """The merge base with `name` or the default branch, else the last commit. Where a remote holds a newer copy of that branch, the
    comparison is with that one: work that others merged since is not this change's."""
    def ask(*args: str) -> str:
        return (_provenance.git(root, *args, check=False) or "").strip()

    if name and _provenance.commit_id(root, name) is None:
        # A clone of one branch, as CI makes it, knows the others by their remote's name alone.
        given, name = name, _git_files.first_ref(root, (f"refs/remotes/origin/{name}", f"refs/remotes/upstream/{name}"))
        if name is None:
            raise ValueError(f"{given} names no commit here.")
    here, wanted = _provenance.commit_id(root, head), name or _git_files.first_ref(root, _git_files.DEFAULT_REFS)
    if here is None:
        return Start(empty_tree(root), note="Nothing is committed here yet, so every file counts as new.")
    if wanted is None:
        return Start(here, note="No remote branch, main or master is known here, so the commits of this branch were not read: name the one it left with --base.")
    full = wanted if wanted in ("HEAD", "@") else ask("rev-parse", "--symbolic-full-name", wanted) or wanted
    branch = full.removeprefix("refs/heads/") if full.startswith("refs/heads/") else full.removeprefix("refs/remotes/origin/")
    copies = [] if branch == full else [ref for ref in dict.fromkeys((
        ask("rev-parse", "--symbolic-full-name", f"{branch}@{{upstream}}") if full.startswith("refs/heads/") else "",
        f"refs/remotes/origin/{branch}", f"refs/remotes/upstream/{branch}")) if ref and ref != full and _provenance.commit_id(root, ref)]
    if copies and _provenance.commit_id(root, full) == here and full == ask("symbolic-ref", "-q", "HEAD"):
        full = copies.pop(0)  # Compared with itself, the branch that is checked out holds no change.
    best, chosen = ask("merge-base", full, here), full
    for ref in copies:
        base = ask("merge-base", ref, here)
        if base and (not best or (base != best and _provenance.is_ancestor(root, best, base))
                     or base == best and _provenance.is_ancestor(root, chosen, ref)):
            best, chosen = base, ref
    if not best:
        tip = _provenance.commit_id(root, chosen) or here
        return Start(tip, _named(chosen), f"This checkout shares no history with {_named(chosen) or chosen[:12]}, as in "
                     "a shallow clone, so the two were compared as they stand.", tip)
    behind = ask("rev-list", "--count", f"{full}..{chosen}") if chosen != full else ""
    return Start(best, _named(chosen), f"{_named(full)} here is {_wording.plural(int(behind), 'commit')} behind {_named(chosen)}, so the change was compared with that one."
                 if behind.isdigit() and int(behind) else None, _provenance.commit_id(root, chosen))


def base_commit(root: Path, name: str | None, head: str = "HEAD") -> str:
    """The commit a change starts from, as `start_of` finds it."""
    return start_of(root, name, head).commit


def empty_tree(root: Path) -> str:
    """The tree that holds nothing, so that a comparison with it shows every file as new."""
    return (_provenance.git_bytes(root, "hash-object", "-t", "tree", "--stdin", data=b"") or b"").decode().strip()


def commit_diff(root: Path, base: str, head: str) -> str:
    """The change between two commits as the parser reads it, whatever the reader's settings or a file's attributes make of `git diff`.
    Names stay quoted, so that one which is not UTF-8 is still the one that the listing of files gives."""
    env = {key: value for key, value in _git_listing._own(os.environ).items() if key != "GIT_DIFF_OPTS"}
    result = _integrity._git(root, "-c", "core.quotePath=true", "-c", f"core.bigFileThreshold={_change_snapshot.MAX_TEXT}", "diff", "--no-color", "--no-ext-diff",
                             "--no-textconv", "--unified=1", "--inter-hunk-context=0", "--find-renames", "--src-prefix=a/", "--dst-prefix=b/", "--submodule=short",
                             base, head, "--", env=env)
    return _integrity._checked(result, "compare the commits").stdout.decode("utf-8", "replace")


def _why_unread(change: _integrity.FileChange, project: _change_snapshot.Look, others: Others) -> str | None:
    """Why no rule reads a changed file's lines, or None when they do."""
    data, suffix = project.texts.get(change.path), PurePosixPath(change.path).suffix.lower()
    if change.status == "D":
        return "deleted"
    if data is None:
        return project.unread.get(change.path, "out of reach")
    if suffix not in HASH and suffix not in SLASH:
        return f"no rules for {suffix or 'its kind of'} files"
    built = suffix in SCRIPTS and len(data) > 5000 and len(data) > 300 * (data.count(b"\n") + 1)
    if change.path in others or MIGRATIONS.search(change.path) or _changed_sources.GENERATED.search(data[:2000]) or built:
        return "generated"
    return None if change.hunks or change.status != "M" else "no lines that Git shows"


def changed_files(root: Path, base: str, head: str | None) -> tuple[list[Changed], _change_snapshot.Look]:
    """The change from `base` to `head`, or to the files on disk, with every file as it stands there."""
    changes = [change for change in (_integrity.collect_changes(root, base, every_file=True, max_file_bytes=_change_snapshot.MAX_TEXT) if head is None
                                     else _integrity.parse_diff(commit_diff(root, base, head))) if not change.gitlink]
    project = _change_snapshot.look(root, head, first={change.path for change in changes})
    olds = {change.old_path or change.path for change in changes if change.status not in "AD"}
    before = _change_snapshot.look(root, base, first=olds, others=False).texts if olds else {}
    files, others = [], Others({*project.names, *(change.path for change in changes)})
    for change in changes:
        why = _why_unread(change, project, others)
        now = project.texts.get(change.path) if change.status != "D" else None
        files.append(Changed(change.path, change.status, split_lines(now or b""), [number for hunk in change.hunks for number, _ in hunk.added] if now is not None else [],
                             [text for hunk in change.hunks for _, text in hunk.removed],
                             before.get(change.old_path or change.path, b"").decode("utf-8", "replace"), why))
    return files, project
