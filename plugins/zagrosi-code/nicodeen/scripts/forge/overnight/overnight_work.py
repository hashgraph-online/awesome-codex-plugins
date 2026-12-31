"""Deal with what a session leaves in the checkout: judge it, commit what is whole, and keep the rest for its unit.

Before anything is moved, the run's state says where it goes, so that a run killed at any point still knows.
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from pathlib import Path
import re
from typing import Any

from ..core import storage as _storage
from ..core import wording as _wording
from ..project import questions as _questions
from ..undo import undo_scan as _undo_scan
from . import overnight_commits as _commits
from . import overnight_state as _state
from . import overnight_tree as _tree
from . import overnight_units as _units
from . import unattended as _unattended
from .overnight_units import Step

SAID = 4000
# How a session ended when its own unit may be to blame; after any other ending the same step is simply tried again.
JUDGED = ("finished", "budget", "hung", "cut")
COMMITTED = "HEAD"  # What stands for the last check while a unit has recorded no section since work on it began.
# A commit's title in a session's last message, with the marks of Markdown around the line, or around its first word alone.
COMMIT = re.compile(r"^[^\w\n]*?([*_`]*)Commit:(?:\1[^\S\n]*(.+?)|[^\S\n]*(.+?)\1)[^\S\n]*$", re.M)
QUOTED = re.compile(r"([*_`\"']+|[“‘«])((?:(?!\1).)+)(?:\1|[”’»])")


class Work:
    """A checkout on which the sessions of one run follow each other, and how far they are."""

    def __init__(self, root: Path, project: Path, folder: Path, state: dict[str, Any]):
        self.root, self.project, self.folder, self.state = root, project, folder, state
        self.asked, self.rounds, self.never = state["asked"], state["rounds"], _state.unsaved(state)
        self.aside = state["aside"].setdefault(self.asked["project"], {})  # By unit.

    def save(self) -> None:
        _storage.write_json(self.folder / _unattended.STATE, self.state)

    def commit(self, message: str, also: Collection[str] | None = None, project: Path | None = None, records: bool = True) -> None:
        """Commit everything, or a project's own `records` and `also` some other files. Where Git refuses, as when a hook runs
        tests that an unfinished file breaks, the run goes on: the next session hears of it, and a later commit takes it along."""
        part = project or self.project if records and also is not None else None
        if self.state["owed"]["files"]:
            self.state["owed"]["title"] = message
            self.save()  # A run that is cut off right after the commit had no time to name what is in it.
        refused = _tree.commit(self.root, message, part, also, self.never)
        if refused and also is None and (others := self._others()):  # What it refused before may be all that it minds.
            _tree.commit(self.root, message, never=[*self.never, *others])
        if refused or not self._whole():
            self.state["git_refused"] = _wording.printable_text(" ".join(refused.split()))[-SAID:] if refused else None
        self._pay()

    def commit_rest(self) -> None:
        """Try again what Git refused: what it minded may be gone."""
        if self.state["git_refused"]:
            self.commit("chore: keep what Git refused before", self._whole())

    def _others(self) -> set[str]:
        """What stood here uncommitted when the unit that is not done yet began: another one built it, and Git refused it."""
        others = self.state["others"]
        return {*others["files"]} - _tree.committed(self.root, others["at"], others["files"])

    def _found(self) -> set[str]:
        """Which files stood here uncommitted when this step began and are the same since: none of its work, whoever commits them."""
        files = self.state["others"]["files"]
        return {name for name, mark in _tree.marks(self.root, files).items() if mark == files[name]}

    def _code(self) -> list[str]:
        """What is not committed here, but for the project's records and the files that say what an agent may do."""
        return _tree.dirty(self.root, self.project, [*self.never, *_tree.settings(self.root)])

    def _unfinished(self) -> list[str]:
        """What the unit that is not done yet changed here."""
        if self.state["unfinished"] is None:
            return []
        others = self._others()
        return [name for name in self._code() if name not in others]

    def _whole(self) -> list[str]:
        """What belongs into a commit, since no unfinished unit left it."""
        unfinished = {*self._unfinished()}
        return [name for name in _tree.dirty(self.root, None, self.never) if name not in unfinished]

    def note_check(self) -> None:
        """While a session works, note what stands here once its unit has recorded a section: the check of that ran on all of it,
        whether or not the record names each file. Where something may have changed before this look, nobody knows what stood."""
        with suppress(OSError, ValueError):  # The next look tries again.
            checks, written = _units.checks(self.project, self.state["unfinished"])
            if checks.items() <= self.state["stood"]["checks"].items():
                return
            at, names = _tree.tip(self.root)[1], self._code()
            tree = _tree.noted(self.root, names)
            built = {name for commit in _commits.made(self.root, self.state["others"]["at"]) for name in commit["files"]}
            built -= _tree.within(self.root, built, _tree.own(self.root, self.project))
            late = any(_tree.may_have_changed(self.root, name, written) for name in {*names, *built})
            if at == _tree.tip(self.root)[1]:  # Else a commit came in between.
                self.state["stood"].update(checks=checks, at=at, tree=None if late else tree)
                self.save()

    def _stood(self, unit: str | None) -> str | None:
        """What stood here when a unit's last section was recorded, as a Git tree. None where nobody saw that in time, or Git threw it
        away. No clock tells which record is the last: it can be set back."""
        stood, checks = self.state["stood"], _units.checks(self.project, unit)[0]
        if unit != stood["unit"]:
            return None
        if checks == stood["checks"]:
            return stood["tree"] if stood["tree"] in (None, COMMITTED) or _tree.kept(self.root, stood["tree"]) else None
        # The records of this work can be gone, as when the user threw away what a crash had left.
        return COMMITTED if checks.items() <= stood["from"].items() else None

    def _since(self, unit: str) -> set[str] | None:
        """Every file that is not as it was at a unit's last check. None where nobody can tell, or no check was recorded since work
        on it began."""
        with suppress(OSError, ValueError):  # Another program can keep a file to itself.
            if (tree := self._stood(unit)) not in (None, COMMITTED):
                return _tree.differing(self.root, tree, _tree.noted(self.root, self._code()))
        return None

    def _open(self, unit: str, names: Collection[str]) -> set[str]:
        """Which of these files only sections of a unit plan that are not recorded yet: any of them, where nobody can read its plans."""
        try:
            return _units.unbuilt(self.project, unit, _units.standing(self.project, unit), names)
        except (OSError, ValueError):
            return {*names}

    def _proven(self, unit: str | None, names: Collection[str]) -> set[str]:
        """Which of these files some section was recorded with. That is true of all that stands here as it did when this unit's last
        one was, but for what only its other sections plan: a test that cannot pass yet can stand here before the code it is for."""
        found = _units.proven(self.root, self.project, names)
        if unit and (since := self._since(unit)) is not None:
            found |= (same := {*names} - since) - self._open(unit, same)
        return found

    def _left(self, unit: str) -> tuple[set[str], set[str] | None]:
        """What a unit left here that nothing proves, and what of it goes back to how it was at its last check and not to the last
        commit: None where nobody can tell. That has files, too, which are gone since, or which another unit had built."""
        names, since, stood = self._unfinished(), set() if self._stood(unit) == COMMITTED else self._since(unit), self.state["stood"]
        left = {*names} - self._proven(unit, names)
        if since:
            since -= _tree.committed(self.root, stood["at"], since)
            # A session can build a second unit, with checks of its own. And undo does not keep what Git ignores by now.
            last = max(stood["checks"].values(), default=0)
            since -= (self._open(unit, since) | _units.proven(self.root, self.project, since, after=last)
                      | _tree.ignored(self.root, since))
            left |= since
            since &= _tree.differing(self.root, COMMITTED, stood["tree"])  # The others were as they are in the last commit.
        return left, since

    def begin(self, unit: str | None) -> bool:
        """Tell what the next session finds here from what it will change. Returns whether it goes on from unfinished work."""
        if (left := self.state["unfinished"]) and left != unit:  # An answer can send a run to another unit.
            names = self.make_room(left)
            self.commit(f"chore: keep what is proven of {left}", self._proven(left, names))
        if fresh := self.state["unfinished"] is None:
            self.state["others"] = {"at": _tree.tip(self.root)[1],
                                    "files": _tree.marks(self.root, _tree.dirty(self.root, self.project, self.never))}
            checks = _units.checks(self.project, unit)[0]
            self.state["stood"] = {"unit": unit, "from": checks, "checks": checks, "at": None, "tree": COMMITTED}
        self.state["unfinished"] = unit
        return not fresh

    def notes(self, step: Step) -> Iterator[str]:
        """What a fresh session has to know that neither the ledger nor the plan says."""
        if (refused := self.state["git_refused"]) and self._whole():
            yield f"What sessions before this one changed is not all committed, since Git refused that: {refused[:1000]}"
        if self._unfinished():
            yield "The session before this one left unfinished changes here: see `git status`, and go on from them."
        for name, question in _questions.load(self.project).items():
            if question["state"] == "answered" and step.unit in _questions.units(question["blocks"]):
                yield f"The user was asked about {name}: “{question['question']}” Their answer: “{question['answer']['text']}”"
        for aside, back in _tree.ways_back(self.root, self.aside.get(step.unit, ())):
            yield from self._told(aside, back)
        yield from _commits.notes(self.root, self.state["unproven"], self.project, step.unit, commits=self.asked["host"] != "codex")
        if step.unit:
            with suppress(OSError, ValueError):  # Records that cannot be read, which the ledger's own step says.
                standing = _units.standing(self.project, step.unit)
                for name, failed in _units.failing(self.project / step.unit, _units.tried(standing)).items():
                    yield f"{name} last failed `{failed['command']}`: {failed['said']}"

    def _told(self, aside: Mapping[str, Any], back: Mapping[str, Any]) -> Iterator[str]:
        """Where a session finds what one before it had to leave, and how it gets that back."""
        if self.asked["host"] == "codex" and (back["command"] or back["look"]):  # Its sandbox closes Git's folder to `undo`.
            gone = _tree.lay_out(self.root, aside, place := self.folder / _state.ASIDE / str(aside["state"]))
            since = f", but by hand where a file changed here since: {_wording.some(back['since'])}" if back["since"] else ""
            yield (f"What a session left unfinished here is set aside in {place}, each file under its own path. Copy over what you want "
                   f"to go on from{since}." + (f" It had deleted {_wording.some(gone)}." if gone else ""))
            return
        if back["command"]:
            here = [name for name in back["files"] if name not in back["since"]]
            yield (f"What a session left unfinished here is set aside: {_wording.some(here)}. Bring it back if you want to go on from "
                   f"it: {back['command']}")
        if back["look"]:
            yield (f"Of what is set aside, {_wording.some(back['since'])} changed here since, so take over by hand what is still "
                   f"missing. To see it: {back['look']}")

    def judge(self, entry: dict[str, Any], before: _units.Standing, commits: Sequence[Mapping[str, Any]] = ()) -> None:
        """What a session brought its unit, and what of its own `commits` nothing proves. One that gets nowhere is left to the user."""
        unit, after = entry["unit"], _units.standing(self.project, entry["unit"])
        entry.update(now=after.mark, state=after.state, asked=[name for name in after.asked if name not in before.asked],
                     recorded=[name for name in after.recorded if name not in before.recorded])
        self._name(unit, commits, done=after.state == "done")
        if unit is None:
            return
        # What it was told of is done with once that is back, or the unit done: nobody can tell here what it took over by hand.
        _put(self.aside, unit, [aside for aside in self.aside.get(unit, ()) if aside["state"] not in entry["told"]
                                or after.state != "done" and _tree.missing(self.root, aside)])
        by = f"session {entry['number']} of the run that began at {self.state['started_at']} from {self.state['from']}"
        try:
            entry["ruled"] = _units.rulings(self.project, unit, before, by)
            verdict = {"stuck": None}
            if entry["how"] in JUDGED:
                verdict = _units.verdict(self.project / unit, entry, self.rounds[:-1], before, after)
        except (OSError, ValueError) as exc:  # Its own records; the other units go on.
            verdict = {"stuck": f"its records cannot be read: {exc}."}
        why = verdict.pop("stuck")
        entry.update(verdict, asked=list(dict.fromkeys([*entry["asked"], *entry.get("ruled", ())])))
        if why:
            entry["parked"] = _units.park(self.project, unit, why, by)

    def _name(self, unit: str | None, commits: Iterable[Mapping[str, Any]], done: bool = False) -> None:
        """Hold on to what these commits and earlier ones brought a unit though nothing proves it: nothing once it is done. Without
        one, the step was about the project's records."""
        self._pay()
        key, found, owed = (self.asked["project"], unit), self._found(), self.state["owed"]["files"]
        # A run that was cut off right after this comes by here again.
        named = {(row["commit"], name) for row in self.state["unproven"] for name in row["files"]}
        rows: list[dict[str, Any]] = [*self.state["unproven"], *(
            {"project": key[0], "unit": unit, "doubt": self._stood(unit) is None, **commit, "files": {
                name: steps for name, steps in commit["files"].items() if name not in found and (commit["commit"], name) not in named}}
            for commit in commits)]
        names = {name for row in rows if (row["project"], row["unit"]) == key for name in row["files"]}
        committed = names - _tree.within(self.root, names, _tree.dirty(self.root, None))  # As they stand here.
        self.state["unproven"] = _commits.without(rows, key, names if done else (
            _tree.within(self.root, names, _tree.own(self.root, self.project)) | _units.proven(self.root, self.project, committed)))
        self._strike()
        for name in [name for name, whose in owed.items() if done and (*whose[:2],) == key]:
            del owed[name]

    def _strike(self) -> None:
        """Take out of what is named what the last check of the unit at work passed with: it ran on that, whether or not a record names
        each file."""
        stood, rows = self.state["stood"], self.state["unproven"]
        if self._stood(stood["unit"]) in (None, COMMITTED):
            return
        key = (self.asked["project"], stood["unit"])
        names = {name for row in rows if (row["project"], row["unit"]) == key for name in row["files"]}
        self.state["unproven"] = _commits.strike(self.root, rows, key, stood, names - self._open(stood["unit"], names))

    def _owe(self, unit: str | None, names: Collection[str]) -> None:
        """Have the next commit that takes these files in named as a unit's work that nothing proves: also one that comes later, since
        Git refuses them now, and also where the run is cut off right after it."""
        self._pay()
        whose = [self.asked["project"], unit, self._stood(unit) is None]
        self.state["owed"] = {"at": _tree.tip(self.root)[1], "title": None,
                              "files": {**self.state["owed"]["files"], **dict.fromkeys(names, whose)}}

    def _pay(self, ended: float | None = None) -> None:
        """Name what commits took in since of the files that are owed a word, but for what is proven by now. Where the run was cut
        off, what came once its last session had `ended` is the user's."""
        if not (files := self.state["owed"]["files"]):
            return
        self.state["unproven"] += _commits.owed(self.root, self.state["owed"], ended)
        self._strike()
        unit, dirty = self.state["unfinished"], {*_tree.dirty(self.root, None)}
        left = {name: whose for name, whose in files.items() if name in dirty}
        proven = self._proven(unit, [name for name, whose in left.items() if whose[:2] == [self.asked["project"], unit]])
        self.state["owed"] = {"at": _tree.tip(self.root)[1], "title": None,
                              "files": {name: whose for name, whose in left.items() if name not in proven}}
        self.save()

    def keep(self, entry: Mapping[str, Any]) -> None:
        """Commit what a session built. Unfinished work stays for the unit's next session, unless another unit goes on first."""
        unit, step = entry["unit"], _units.choose(self.project)
        if unit is None:
            left = {*_tree.dirty(self.root, self.project, self.never)} - self._found()
            self._owe(None, left - self._proven(None, left))
            self.commit(_message(entry))
            return
        done, stuck = entry["state"] == "done", entry.get("parked") or entry.get("ruled")
        whole, names = done or entry["how"] == "finished" and not stuck and not self._left(unit)[0], self._unfinished()
        if not whole and (stuck or step.done or step.unit not in (None, unit)):
            names = self.make_room(unit)
        elif not whole and entry["how"] != "finished" and not entry["recorded"]:
            return
        self.commit(f"docs: ask how {unit} should go on" if entry.get("parked") else _message(entry),
                    None if whole else self._proven(unit, names))
        if done or not self._unfinished() and not self._left(unit)[0]:
            self.state["unfinished"] = None

    def make_room(self, unit: str) -> list[str]:
        """Set aside what a unit left unfinished, since a check that fails for this one would fail for each that goes on: what stood
        here at its last check is as it was then. Its next session hears where the rest is. That is committed and named instead where
        nobody knows what stood at the check, since proven code may need some of it, but for what only its other sections plan, and
        where a file that Git ignores is in the place of one before, which cannot come back then. Returns what is left here of the
        unit's work."""
        left, since = self._left(unit)
        if since is None:
            later = self._open(unit, left)
            left, since = self._stays(unit, left - later) | later, set()
        taken = since & {place for name in _tree.ignored(self.root, since) for place in _undo_scan.folders_above(name)}
        left, since = (names - _tree.within(self.root, names, taken) for names in (left, since))
        stood, back = self.state["stood"]["tree"], {place for name in since for place in _undo_scan.lineage(name)}
        # A file can stand where one of the folders was that come back.
        if aside := _tree.saved(self.root, f"what {unit} left unfinished", {name: stood if name in back else None for name in left}):
            self.aside.setdefault(unit, []).append(aside)
            self._note_left()  # Before anything goes: a run that is killed right here knows where it all is.
            files = {*aside["files"]}
            _tree.clear(self.root, files - since)
            _tree.clear(self.root, files & since, stood)
            self._note_left()
        names = self._unfinished()
        self._stays(unit, {*names} - self._proven(unit, names))
        names = self._unfinished()
        self.state["unfinished"] = None
        return names

    def _note_left(self) -> None:
        """Write down what is not committed here now, all of it this run's, to tell it from what the user changes later."""
        self.state["left"] = _tree.marks(self.root, _tree.dirty(self.root, None, self.never))
        self.save()

    def _stays(self, unit: str, names: Collection[str]) -> set[str]:
        """Commit these files as work that nothing proves. Returns those that Git refused."""
        if names:
            self._owe(unit, names)
            self.commit(f"chore: keep what {unit} left unfinished", names, records=False)
        return {*names} & {*self._unfinished()}


def _put(rows: dict[str, list[dict[str, Any]]], unit: str, left: list[dict[str, Any]]) -> None:
    if left:
        rows[unit] = left
    else:
        rows.pop(unit, None)


def _message(entry: Mapping[str, Any]) -> str:
    """What to call the work a session left uncommitted: its own words, where it gave some."""
    for found in reversed([*COMMIT.finditer(entry["said"])]):
        said = found[2] or found[3]
        said = quoted[2] if (quoted := QUOTED.fullmatch(said)) else said
        if " " in said:  # One word, such as “none” or a commit's number, is no message.
            return said
    return f"chore: keep what the session on {entry['unit'] or 'the project'} left uncommitted"
