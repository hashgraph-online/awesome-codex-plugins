"""Begin the state of a run, and tell from it what is the run's own work and what is the user's."""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import suppress
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import shutil
from typing import Any

from ..core import headless as _headless
from ..core import storage as _storage
from ..plan import decisions as _decisions
from ..plan import validation as _validation
from ..project import projects as _projects
from . import overnight_copies as _copies
from . import overnight_tree as _tree
from . import unattended as _unattended

BEFORE = "previous"
ASIDE = "aside"  # In the run's folder: what is set aside, where a session that cannot use undo can read it.
NIGHT = timedelta(hours=20)  # A run that starts sooner after the last one belongs to the same night, for the user who reads of both.


def decided(project: Path) -> dict[str, dict[str, Any]]:
    """Every decision that the units have logged, by unit and id."""
    found = {}
    for unit in _projects.read_manifest(project, []).splits:
        with suppress(OSError, ValueError):  # Records that nobody can read; the ledger says so.
            found |= {f"{unit}/{name}": rows[0] for name, rows in
                      _decisions.logged_rows(_validation.decision_records(project / unit)).items()}
    return found


def ours(project: Path, state: Mapping[str, Any]) -> list[str]:
    """The decisions logged by the runs of this night, until the last one was over."""
    return state["ours"] if state["ended"] else [
        *state["ours"], *(name for name in decided(project) if name not in state["decided"] and name not in state["ours"])]


def begin(root: Path, project: Path, folder: Path, asked: Mapping[str, Any], digest: str, ends: float,
          billed_to: str | None, command: list[str]) -> dict[str, Any]:
    """The state a run starts from: a new one, or that of this very run where it was cut off. `billed_to` is who pays, where no
    plan does, and `command` starts it again. Until the new state is written, the last run's stands: it knows what is set
    aside, and where."""
    last = _unattended.load(folder)
    if last and not last["ended"]:
        return last
    state = {"version": _unattended.VERSION, "approved": digest, "asked": dict(asked), "billed_to": billed_to, "command": command,
             "started_at": _storage.now_iso(), "ends": ends,
             "from": _tree.tip(root)[1], "decided": sorted(decided(project)), "ours": [], "rounds": [], "waiting": None,
             "refused_answers": [], "left": {}, "ended": None, "aside": {}, "unproven": [], "git_refused": None,
             "owed": {"at": None, "title": None, "files": {}}, "unfinished": None, "others": {"at": None, "files": {}},
             "stood": {"unit": None, "from": {}, "checks": {}, "at": None, "tree": None},
             "unsaved": _copies.make(root, _tree.own(root, project), folder)}
    if last:  # What it knows of every project here.
        state.update({name: last[name] for name in ("aside", "unproven", "refused_answers")})
        if owed := last["owed"]["files"]:  # What the user has committed since is theirs.
            left = {*_tree.dirty(root, None)}
            state["owed"] = {**state["owed"], "at": state["from"], "files": {name: whose for name, whose in owed.items() if name in left}}
    if last and last["asked"]["project"] == asked["project"]:
        same_night = datetime.now(timezone.utc) - datetime.fromisoformat(last["ended"]["at"]) < NIGHT
        state.update({name: last[name] for name in ("unfinished", "others", "stood", "git_refused", *(["ours"] if same_night else []))})
    for old in (BEFORE, ASIDE):
        shutil.rmtree(folder / old, ignore_errors=True)
    if last:
        _storage.write_json(folder / BEFORE / _unattended.STATE, last)
    if (folder / _unattended.ROUNDS).exists():
        (folder / BEFORE).mkdir(exist_ok=True)
        os.replace(folder / _unattended.ROUNDS, folder / BEFORE / _unattended.ROUNDS)
    _storage.write_json(folder / _unattended.STATE, state)
    return state


def unsaved(state: Mapping[str, Any]) -> list[str]:
    """What Git ignored when the run began, such as `.env`. A session can change what is ignored, and none of this is ever the
    run's to commit or to move."""
    return [*state["unsaved"]["taken"], *state["unsaved"]["left"]]


def over(folder: Path, state: Mapping[str, Any]) -> float | None:
    """Until when a run that was cut off had its sessions: what came here later is the user's. None while one still works."""
    places = [_unattended.session_folder(folder, number) for number in range(len(state["rounds"]), 0, -1)]
    if places and _headless.running(places[0]):
        return None
    return next(filter(None, map(_headless.last_word, places)), datetime.fromisoformat(state["started_at"]).timestamp())


def of_the_user(root: Path, folder: Path, last: Mapping[str, Any] | None, names: list[str]) -> list[str]:
    """Which of these changed files the last run did not leave behind, or may not have: after one that was cut off, nobody can
    always tell."""
    if last is None or not last["ended"] and not last["rounds"]:
        return names
    others = [name for name, mark in _tree.marks(root, names).items() if last["left"].get(name) != mark]  # Not as the run left it.
    if last["ended"]:
        return others
    if (ended := over(folder, last)) is None:
        return []
    theirs = [name for name in others if _tree.may_have_changed(root, name, ended)]
    with suppress(OSError, ValueError):  # Git threw that tree away, or nobody may write into its folder.
        if theirs and (tree := last["stood"]["tree"]):  # It can have been cut off while it put files back as a check had found them.
            differ = _tree.differing(root, tree, _tree.noted(root, theirs))
            return [name for name in theirs if name in differ or name.endswith("/")]
    return theirs
