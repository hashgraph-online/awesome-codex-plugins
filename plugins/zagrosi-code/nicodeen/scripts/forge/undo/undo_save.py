"""Save the present state of a project's files, and tidy the old states away."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from collections.abc import Mapping
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from itertools import takewhile
from pathlib import Path
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage
from .undo_scan import FILE_LIMIT, UNREADABLE, folders_above, lineage, scan_files
from .undo_store import (LOCK_SECONDS, Store, UndoError, ask_git, drop_references, find_store, join_names, name_tree,
                         object_sizes, open_store, run_git, scratch_index, split_names, still_there)

KEEP, KEEP_DAYS = 200, 14
ASIDE_DAYS = 90  # For what an unattended build set aside until the user has answered.
STORE_LIMIT = 1024 * 1024 * 1024  # Bytes that only states before the newest need; past it, the older half of them goes.
TIDY_EVERY = 20  # States between looks at those bytes.
# Content that nothing names stays for so long, as the finish check may have noted it for a turn; in a store that is full
# only as long as a save of another worktree, which may be about to name it, can take.
GRACE, FULL_GRACE = "1.day.ago", "15.minutes.ago"
LABEL = 80  # The longest line that names a state.
CLOSED = re.compile("Operation not permitted|Permission denied|Read-only file system")


def _stock(store: Store, present: set[str]) -> None:
    """Copy what the project's Git holds of the files present into the store, as one pack: writing them one by one would
    take the first save several times as long, and twice the space."""
    objects = store.in_git and ask_git(store.root, "rev-parse", "--git-path", "objects")
    lent = {"GIT_ALTERNATE_OBJECT_DIRECTORIES": str((store.root / objects).resolve())} if objects else {}
    if not lent or os.pathsep in lent["GIT_ALTERNATE_OBJECT_DIRECTORIES"]:
        return
    there = {*present, *(folder for name in present for folder in folders_above(name))}  # A sparse checkout has few of them.
    with suppress(UndoError):  # What cannot be copied, the save writes itself.
        rows = split_names(run_git(store.root, "ls-files", "--stage", "-z")) + (
            ask_git(store.root, "ls-tree", "-r", "-d", "-z", "HEAD") or "").split("\0")
        wanted = {max(said.split(" "), key=len) for said, _, name in (row.partition("\t") for row in rows) if name in there}
        # Asked for objects it lacks, Git looks everywhere anew for each, so it lists what it has instead.
        wanted -= {*store.git("cat-file", "--batch-all-objects", "--batch-check=%(objectname)").decode("ascii").split()}
        if copied := [name for name, size in object_sizes(store.git, wanted, **lent).items() if size <= FILE_LIMIT]:
            store.git("pack-objects", "--quiet", "--window=0", str(store.folder / "objects/pack/pack"),
                      data="".join(f"{name}\n" for name in copied).encode("ascii"), **lent)


def files_tree(store: Store, taken: list[str]) -> str:
    """The files as a Git tree. The index stays between states, so Git rereads only files that changed since."""
    present = set(taken)
    with scratch_index(store) as index:
        if store.index.exists():
            shutil.copy2(store.index, index)  # With its time, by which Git tells which files may have changed as it read them.
            if gone := [name for name in split_names(store.git("ls-files", "-z", index=index)) if name not in present]:
                # First, so that a file can take the place of a folder.
                store.git("update-index", "--force-remove", "-z", "--stdin", data=join_names(gone), index=index)
        else:
            _stock(store, present)
        store.git("update-index", "--add", "--remove", "--replace", "-z", "--stdin", data=join_names(taken), index=index)
        tree = store.word("write-tree", index=index)
        # So that tidying another worktree's states leaves the content this index goes by.
        name_tree(store, f"refs/present/{store.index.name}", tree)
        if index.exists():
            os.replace(index, store.index)
    return tree


def observe(store: Store, left_out: dict[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    """The present state's tree, and its facts as `scan_files` gives them; what an earlier run `left_out` stays so."""
    barred = {store.same(name.rstrip("/")): why for name, why in (left_out or {}).items()}
    for tries_left in (2, 1, 0):
        taken, facts = scan_files(store, barred)
        try:
            return files_tree(store, taken), facts
        except UndoError as exc:
            # Only reading a file shows that another program keeps it to itself, as one can on Windows.
            locked = {name for name in taken if not _opens(store.root / name)} if exc.code == "undo-git-failed" else set()
            if not tries_left or not locked and (exc.code != "undo-git-failed" or CLOSED.search(str(exc))):
                raise
            barred |= {store.same(name): UNREADABLE for name in locked}
            if not locked:  # A file changed while Git read it, or the index goes by content that is gone: read everything anew.
                store.index.unlink(missing_ok=True)
    raise AssertionError("unreachable")


def _opens(path: Path) -> bool:
    try:
        if not path.is_symlink():
            path.open("rb").close()
    except FileNotFoundError:
        pass  # Deleted meanwhile, which is no reason to leave it out.
    except OSError:
        return False
    return True


def _label(text: str) -> str:
    from ..core.redaction import redact

    line = " ".join(redact(next((line for line in text.splitlines() if line.strip()), "")).split())
    return line if len(line) <= LABEL else line[:LABEL - 1].rstrip() + "…"


def read_states(store: Store) -> dict[str, Any]:
    return load_states(store.log) if store.log.exists() else {"version": 1, "root": str(store.root), "next": 1, "states": []}


def load_states(log: Path) -> dict[str, Any]:
    saved = _storage.load_json(log)
    if not isinstance(saved, dict) or saved.get("version") != 1 or not isinstance(saved.get("states"), list):
        raise UndoError("undo-list-unreadable", f"{log} is not a list of saved states; move it aside to start again.")
    return saved


def read_facts(store: Store, state: dict[str, Any]) -> dict[str, Any]:
    return json.loads(store.git("cat-file", "blob", state["facts"]))


def _holds_all(store: Store, state: dict[str, Any], tree: str, facts: dict[str, Any]) -> bool:
    """Whether a state is of the same files. One left out may be written to all the time, as a log is."""
    try:
        return state["tree"] == tree and {**read_facts(store, state), "stamps": None} == {**facts, "stamps": None}
    except UndoError:
        return False  # What it said of them is lost.


def save_present(store: Store, saved: dict[str, Any], kind: str, label: str = "", session: str | None = None,
                 present: tuple[str, dict[str, Any]] | None = None,
                 aside: Mapping[str, str | None] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Save the present state and return it with its facts. A state that holds the same files stands for a command or
    for the present before going back, and a turn that changed nothing gives its place to the session's next one. Where some
    files are about to be set `aside`, its facts name those of them that it holds, each with the tree of the project's Git that it is
    put back from, or None for the last commit. The caller holds the lock."""
    tree, facts = present or observe(store)
    if aside:
        out = {store.same(name.rstrip("/")) for name in facts["left_out"]}
        facts = {**facts, "aside": {name: tree for name, tree in aside.items() if out.isdisjoint(map(store.same, lineage(name)))}}
    states, number = saved["states"], saved["next"]
    alike = takewhile(lambda state: _holds_all(store, state, tree, facts), reversed(states))
    if kind in ("command", "undo") and (latest := next(alike, None)):
        return latest, facts
    if kind == "turn":  # Other sessions' turns may stand between its own two.
        for state in [state for place, state in enumerate(alike) if
                      (state["kind"], state["session"]) == ("turn", session) or state["kind"] == "command" and not place]:
            number = state["id"] if state is states[-1] else number
            states.remove(state)
    said = store.word("hash-object", "-w", "--stdin", data=json.dumps(facts, sort_keys=True).encode())
    name_tree(store, f"{store.refs}/{number}", store.word("mktree", data=f"100644 blob {said}\tfacts\n040000 tree {tree}\tfiles\n".encode()))
    state = {"id": number, "at": _storage.now_iso(), "kind": kind, "label": _label(label), "session": session, "head": head_commit(store),
             "tree": tree, "facts": said}
    states.append(state)
    saved |= {"next": max(saved["next"], number + 1), "root": str(store.root)}  # A project that moved takes its states along.
    _storage.write_json(store.log, saved)
    return state, facts


def head_commit(store: Store) -> str | None:
    return ask_git(store.root, "rev-parse", "--verify", "--quiet", "HEAD") or None


def tidy(store: Store, saved: dict[str, Any]) -> None:
    """Drop states past the limits, with the content only they held; failing to is no reason to fail a save. The newest
    stays, and so do those of an undo that has not finished."""
    states, newest, stopped = saved["states"], saved["states"][-1], stopped_undo(saved)
    now = datetime.now(timezone.utc)
    recent = {state["id"] for state in states if now - datetime.fromisoformat(state["at"])
              <= timedelta(days=ASIDE_DAYS if state["kind"] == "aside" else KEEP_DAYS)}
    spared = {newest["id"], stopped.get("first"), *(goal for goal, _ in stopped.get("picks", ())),
              *(state["id"] for state in states if state["kind"] == "aside" and state["id"] in recent)}  # Only they hold that work.
    keep = [state for number, state in enumerate(states, KEEP - len(states))
            if state["id"] in spared or number >= 0 and state["id"] in recent]
    try:
        full = newest["id"] % TIDY_EVERY == 0 and _older(store, newest) > STORE_LIMIT
        if full:
            keep = [state for number, state in enumerate(keep) if state["id"] in spared or number >= len(keep) // 2]
        dropped = len(keep) < len(states)
        due = full or (dropped or saved.get("waste")) and time.time() - saved.get("pruned", 0) > 86400
        if not dropped and not due:
            return
        # Git keeps what looks recent, so the content dropped now may only go with the next day's.
        saved |= {"states": keep, "waste": dropped, **({"pruned": int(time.time())} if due else {})}
        _storage.write_json(store.log, saved)
        drop_references(store, store.refs, {f"{store.refs}/{state['id']}" for state in keep})
        if due:
            _forget_removed(store)
            store.git("gc", "--quiet", f"--prune={FULL_GRACE if full else GRACE}")
    except (OSError, ValueError) as exc:
        print(f"{_policy.PRODUCT}: older saved states were not tidied: {exc}", file=sys.stderr)


def _older(store: Store, newest: dict[str, Any]) -> int:
    """The bytes the store holds only for the states before the newest."""
    said = store.git("rev-list", "--objects", f"--glob={store.refs}/*", "--not", f"{store.refs}/{newest['id']}")
    return sum(object_sizes(store.git, {line.split(b" ")[0].decode("ascii") for line in said.splitlines()}, "objectsize:disk").values())


def _forget_removed(store: Store) -> None:
    """Drop what is left of each worktree that has been gone for longer than states are kept."""
    for log in store.folder.glob("states-*.json"):
        if log == store.log or time.time() - log.stat().st_mtime < KEEP_DAYS * 86400 or still_there(log, load_states(log)["root"]):
            continue
        key = log.stem.removeprefix("states-")
        for below in (f"refs/undo/{key}", f"refs/present/index-{key}*"):
            drop_references(store, below)
        for left in store.folder.glob(f"*-{key}*"):
            shutil.rmtree(left) if left.is_dir() else left.unlink(missing_ok=True)


def save(target: str | os.PathLike[str], kind: str, label: str = "", session: str | None = None,
         aside: Mapping[str, str | None] | None = None) -> tuple[dict[str, Any], dict[str, Any], Store]:
    store = open_store(target)
    with _storage.file_lock(store.log, LOCK_SECONDS):
        saved = read_states(store)
        state, facts = save_present(store, saved, kind, label, session, aside=aside)
        tidy(store, saved)
        return state, facts, store


def stopped_undo(saved: dict[str, Any]) -> dict[str, Any]:
    """What was noted of an undo that was killed or refused halfway, until something else is saved."""
    stopped, kinds = saved.get("unfinished"), {state["id"]: state["kind"] for state in saved["states"]}
    if not stopped or not {stopped["first"], *(goal for goal, _ in stopped["picks"])} <= kinds.keys():
        return {}
    return stopped if all(kind == "undo" for number, kind in kinds.items() if number > stopped["first"]) else {}


def current(target: str | os.PathLike[str]) -> bool:
    """Whether the newest saved state is the present one."""
    if (store := find_store(target)) is None:
        return False
    with _storage.file_lock(store.log, LOCK_SECONDS):
        states = read_states(store)["states"]
        return bool(states) and states[-1]["tree"] == observe(store)[0]
