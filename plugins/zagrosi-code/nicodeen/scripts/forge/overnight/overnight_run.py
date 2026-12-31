"""Start one fresh session after another until a project is built, waits for the user, or reaches a limit.

Everything a run knows is in its folder, so one that was killed goes on where it was. Nothing here talks to a person:
what they need to know is in the run's state, which the report reads.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager, suppress
from datetime import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any, NoReturn

from .. import CLI_PATH
from ..changes import provenance as _provenance
from ..core import headless as _headless
from ..core import storage as _storage
from ..core import wording as _wording
from ..hooks import hook_calls as _hook_calls
from ..hooks import hook_table as _hook_table
from ..project import answers as _answers
from ..project import projects as _projects
from . import overnight_branch as _branch
from . import overnight_commits as _commits
from . import overnight_session as _session
from . import overnight_state as _state
from . import overnight_tree as _tree
from . import overnight_units as _units
from . import overnight_work as _work
from . import unattended as _unattended
from .overnight_units import Step

STOP, LOG = "stop.json", "runner.log"
POLL = 2.0  # Seconds between two looks at a session.
SESSION_HOURS = 3.0  # A session that takes longer hangs or goes in circles; a fresh one goes on from its files.
LAST_CALL = 600  # With fewer seconds left than this, no further session starts.
PATIENCE = (60, 300, 900, 1800, 3600)  # Seconds until the next try when nobody says when a service or a limit is back.
LINGER = 35 * 60  # Seconds that a host may wait for a command in the background once a turn is over; then it hangs.


class End(Exception):
    """The run is over: `how` in a word, and what the user should know."""

    def __init__(self, how: str, said: str):
        super().__init__(said)
        self.how, self.said = how, said


class Runner(_work.Work):
    def run(self) -> End:
        """Go on until the run is over, and say why. An error of this program ends it too, and shows as that. A process
        that is told to end, as when the computer shuts down, writes nothing: the next start goes on from there."""
        (self.folder / STOP).unlink(missing_ok=True)
        self.state.update(ended=None, pid=os.getpid())
        self.save()
        while True:
            try:
                self._go()
            except End as exc:
                end = exc
            except KeyboardInterrupt:  # Someone runs this in a terminal of their own.
                end = End("stopped", "you stopped it")
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                end = End("error", str(exc) or type(exc).__name__)
            except Exception as exc:
                self._over(End("error", f"{type(exc).__name__}: {exc}"))
                raise
            if self._over(end):
                return end

    def close(self) -> None:
        """End a run that was cut off, before one with other options begins: what its last session left is judged, put back and
        committed as this run would have done it."""
        end = None
        self._catch_up()
        if self.rounds and "ended_at" not in self.rounds[-1] and self.project.is_dir():
            if _headless.running(self._place(self.rounds[-1])):
                raise ValueError("A session of the last run is still at work, under what was approved then: `overnight stop` ends it.")
            end = self._adopt()
        self._over(end or End("stopped", "another run took its place"))

    def _over(self, end: End) -> bool:
        """Write down that the run is over, unless an answer that came in just now gives it more to do. Once the user has
        acted on the branch, nothing is written there, and what is not committed counts as theirs."""
        with _unattended.alone(self.root, self.folder):  # An answer given from here on goes straight into the project.
            self.state["to"] = _branch.built(self.state)
            with suppress(OSError, ValueError):
                if end.how != "moved" and not self._strayed():
                    with suppress(OSError, ValueError, End):
                        self._take_answers()
                        if end.how == "waiting" and not _units.choose(self.project).done:
                            return False
                    self.commit_rest()
                    self.state["to"] = _tree.tip(self.root)[1]
                    self._note_left()
                    self.state["ours"] = _state.ours(self.project, self.state)
            self.state.update(waiting=None, ended={"at": _storage.now_iso(), "how": end.how, "said": end.said})
            self.save()
        return True

    def _catch_up(self) -> None:
        """Name what is in the last commit of a run that was cut off right after it. What was committed since is the user's."""
        if not self._strayed():
            self._pay(_state.over(self.folder, self.state))

    def _go(self) -> NoReturn:
        self._catch_up()
        if self.rounds and "ended_at" not in self.rounds[-1]:
            self._adopt(going_on=True)
        if waiting := self.state["waiting"]:
            self._wait(**waiting)
        if not self.rounds:
            for unit in _projects.read_manifest(self.project, []).splits:
                _units.rulings(self.project, unit)
        while True:
            if end := self._strayed():
                raise end
            with _unattended.alone(self.root, self.folder):
                self._take_answers()
            self._check_limits()
            step = self._next()
            self._reach_host()
            self._finish(self._start(step))

    def _next(self) -> Step:
        """What comes next; ends the run when that is nothing."""
        step = _units.choose(self.project)
        if step.done == "waiting" and (again := _units.another_try(self.project, self.rounds)):
            self.commit(f"docs: try {', '.join(again)} again after what other units changed", ())
            step = _units.choose(self.project)
        if step.done:
            raise End(step.done, step.action)
        return step

    # What stops a run.

    def _asked_to_stop(self, *, now: bool) -> bool:
        path = self.folder / STOP
        return path.is_file() and (not now or not _storage.load_json(path).get("after_session"))

    def _check_limits(self) -> None:
        if self._asked_to_stop(now=False):
            raise End("stopped", "you stopped it")
        left = self.state["ends"] - time.time()
        if left <= 0 or self.rounds and left < LAST_CALL:
            raise End("deadline", "its time was up")
        if (most := self.asked["max_usd"]) and most - self._spent("dollars") < min(1, most):
            raise End("budget", f"it reached the {most:g} dollars you set")
        if (most := self.asked["max_tokens"]) and self._spent("tokens") >= most:
            raise End("budget", f"it reached the {most:,} tokens you set")

    def _spent(self, what: str) -> float:
        """A session that ended too early to say what it cost counts with all it was allowed."""
        return sum(entry.get(what) or (entry.get("cap") if what == "dollars" and entry.get(what) is None else 0) or 0
                   for entry in self.rounds)

    def _wait(self, until: float, why: str, known: bool = False) -> None:
        if until >= self.state["ends"] - LAST_CALL:
            raise End("limit", f"{why}, and that is back only at {_at(until)}") if known else End("deadline", f"its time was up; {why}")
        self.state["waiting"] = {"until": until, "why": why, "known": known}
        self.save()
        while time.time() < until:  # By the clock on the wall: a computer that slept has waited, too.
            if self._asked_to_stop(now=False):
                raise End("stopped", "you stopped it")
            time.sleep(min(POLL, max(0, until - time.time())))
        self.state["waiting"] = None
        self.save()

    def _reach_host(self) -> None:
        """An update of the host can take its program away for a moment."""
        host = self.asked["host"]
        for seconds in PATIENCE[:3]:
            if not _headless.installed(host):
                self._wait(time.time() + seconds, f"{_headless.HOSTS[host]} is not installed here now")

    # One round: a session from its start to what it changed.

    def _take_answers(self) -> None:
        """Take in what the user answered since the last session began. Another project of this checkout can be asking, too."""
        taken: dict[Path, list[str]] = {}
        for path in _storage.entries(self.folder / _unattended.ANSWERS, "*.json"):
            told = _storage.load_json(path)
            name, place = told["question"]["name"], told["root"]
            refused = [row for row in self.state["refused_answers"] if (row["name"], row["root"]) != (name, place)]
            try:
                _answers.take_in(told)
                taken.setdefault(Path(place), []).append(name)
            except (OSError, ValueError) as exc:
                refused.append({"name": name, "root": place, "text": told["text"], "at": _storage.now_iso(), "error": str(exc)})
            self.state["refused_answers"] = refused
            self.save()  # Before it leaves the queue: a run that is killed right here has not lost what the user said.
            path.unlink()
        for project, names in taken.items():
            self.commit(f"docs: take in the answer to {', '.join(names)}", (), project)

    def _place(self, entry: Mapping[str, Any]) -> Path:
        return _unattended.session_folder(self.folder, entry["number"])

    def _start(self, step: Step) -> dict[str, Any]:
        goes_on = self.begin(step.unit)
        before, kept = _units.standing(self.project, step.unit), _tree.Kept.now(self.root, self.project, step.unit)
        entry = {"number": len(self.rounds) + 1, "unit": step.unit, "action": step.action, "started_at": _storage.now_iso(),
                 "from": _tree.tip(self.root)[1], "was": before.mark, "whole": _units.whole(self.project), "goes_on": goes_on,
                 "cap": _session.cap(self.asked, self._spent("dollars")),
                 "told": [aside["state"] for aside in self.aside.get(step.unit, ())]}
        place, approved = self._place(entry), self._approved(kept.names(self.root))
        _storage.write_json(place.with_suffix(".json"), {"kept": kept.held, "standing": before._asdict(), "approved": approved})
        _storage.write_json(self.folder / _unattended.APPROVED, approved)
        _storage.write_json(self.folder / _session.SETTINGS, _session.rules(self.asked, self.root, self.folder, kept.paths()))
        prompt = _session.prompt(self.asked, step, _at(self.state["ends"]), self.notes(step))
        self.rounds.append(entry)
        self.save()
        try:
            _headless.start(place, self.asked["host"], _session.command(self.asked, self.root, self.folder, entry["cap"]), self.root,
                            prompt, {**_headless.environment(os.environ), _unattended.MARKER: str(self.folder)})
        except (OSError, ValueError):
            if not _headless.begun(place):
                self._forget(entry)
            raise
        return entry

    def _forget(self, entry: Mapping[str, Any]) -> None:
        """Drop a round whose session never began. Its folder goes first: once the state says nothing of it, nobody would clear
        that away, and no session could begin there."""
        shutil.rmtree(place := self._place(entry), ignore_errors=True)
        place.with_suffix(".json").unlink(missing_ok=True)
        self.rounds.pop()
        self.state["unfinished"] = entry["unit"] if entry["goes_on"] else None
        self.save()

    def _approved(self, held: list[str]) -> dict[str, Any]:
        """What the helper and the guard hold a session to."""
        free = self.asked["decisions"]["data"] == "decide"
        return {**{name: self.asked[name] for name in ("decisions", "commands", "outside")}, "root": str(self.root), "helper": str(CLI_PATH),
                "unsaved": [] if free else self.never, "uncopied": [] if free else self.state["unsaved"]["left"], "held": held}

    def _follow(self, place: Path, started: datetime) -> tuple[str | None, _headless.Ending]:
        """Watch a session to its end. Returns why it was cut off, if it was, and how it ended."""
        begun, watch = time.monotonic(), _headless.Watch(place)
        while True:
            if works := _headless.running(place):
                _headless.seen(place)
            watch.look()  # Only then, so that a session that is over has been read to its end.
            self.note_check()
            cut = "unguarded" if self._unguarded(watch.used, started) else None
            if works and not cut and watch.over and time.monotonic() - watch.over > LINGER:
                _headless.stop(place)
                works = False
            if works and not cut:
                cut = ("stopped" if self._asked_to_stop(now=True) else "deadline" if time.time() >= self.state["ends"] else
                       "extra" if watch.paying and not self._may_pay else
                       "hung" if time.monotonic() - begun > SESSION_HOURS * 3600 else None)
                try:
                    time.sleep(0 if cut else POLL)
                except KeyboardInterrupt:
                    cut = "stopped"
            if cut:
                _headless.stop(place)
            if cut or not works:
                return cut, _headless.read(place)

    def _unguarded(self, used: set[str], started: datetime) -> bool:
        """Whether a session has used a tool that the guard has to see first, and the guard was not called."""
        called, seen = _hook_calls.last(self.root, "claude", "guard"), re.compile(str(_hook_table.HOOKS["guard"][1]))
        return any(map(seen.search, used)) and (called is None or called < started)

    @property
    def _may_pay(self) -> bool:
        """Whether the user left it to the agent to go on with paid usage credits once the plan has run out."""
        return self.asked["decisions"]["money"] == "decide"

    def _finish(self, entry: dict[str, Any], adopted: bool = False) -> None:
        end, ending = self._settle(entry, adopted)
        if end:
            raise end
        self._go_on(entry, ending)

    def _adopt(self, going_on: bool = False) -> End | None:
        """Deal with the last session of a run that was cut off: it may have gone on by itself, or never have begun."""
        entry = self.rounds[-1]
        if not _headless.begun(self._place(entry)):
            self._forget(entry)
        elif going_on:
            self._finish(entry, adopted=True)
        else:
            return self._settle(entry, adopted=True)[0]
        return None

    def _settle(self, entry: dict[str, Any], adopted: bool) -> tuple[End | None, _headless.Ending]:
        """Follow a session to its end and take care of what it left. Returns what ends the run there, if anything does."""
        place = self._place(entry)
        # What changed after the last word of a session that was over before this process began is the user's own work.
        ended = _headless.last_word(place) if adopted and not _headless.running(place) else None
        cut, ending = self._follow(place, datetime.fromisoformat(entry["started_at"]))
        before = _storage.load_json(place.with_suffix(".json"))
        silent = ending.how == "cut" and not (ending.session or cut or adopted)
        how = cut or ("failed" if silent else "cut" if ending.how == "failed" and ending.worked else ending.how)
        entry.update(how=how, said=ending.said[-_work.SAID:], tokens=ending.tokens, extra=ending.extra,
                     dollars=ending.dollars if ending.session else 0,  # One that never said a word had not begun.
                     denied=list(ending.denied)[:50], error=ending.error[-_work.SAID:] or ("it ended without a word" if silent else ""))
        end, commits = self._strayed(entry["from"]), []
        if not end:
            commits = _commits.made(self.root, entry["from"], ended)
            kept = _tree.Kept(self.project, before["kept"])
            theirs = _tree.committed(self.root, commits[-1]["commit"] if commits else entry["from"], kept.names(self.root)) if ended else ()
            entry["put_back"] = kept.put_back(place / "changed", self.asked["decisions"], ended, {self.root / name for name in theirs})
            # Where a session had committed what it changed there, the branch would keep that, and bring it back.
            if names := _tree.committed(self.root, entry["from"], kept.names(self.root)):
                self.commit("chore: put back what only the user changes", names, records=False)
            end = self._overstepped(before["approved"])
        if not end:
            self.judge(entry, _units.Standing(**before["standing"]), commits)
            self.keep(entry)
            self.state["ours"] = _state.ours(self.project, self.state)
        entry.update(ended_at=_storage.now_iso(), to=_tree.tip(self.root)[1])
        self.save()
        return end, ending

    def _strayed(self, since: str | None = None) -> End | None:
        """A run adds commits to one branch. Whoever left that or rewrote it, nothing is written from then on."""
        branch, commit = _tree.tip(self.root)
        if branch != self.asked["branch"]:
            return End("moved", f"this checkout is on {branch or 'no branch'} now, not on {self.asked['branch']}")
        if since and commit and not _provenance.is_ancestor(self.root, since, commit):
            return End("moved", f"{branch} was rewritten; it was at {since[:12]} before")
        return None

    def _overstepped(self, given: dict[str, Any]) -> End | None:
        approved = self.folder / _unattended.APPROVED
        same = approved.is_file() and _storage.load_json(approved) == given
        return None if same else End("moved", "a session changed what it may do")

    def _go_on(self, entry: dict[str, Any], ending: _headless.Ending) -> None:
        """Return when the next session can start, or end the run."""
        with _unattended.alone(self.root, self.folder):  # They decide whether anything is left to do.
            self._take_answers()
        how, host = entry["how"], _headless.HOSTS[self.asked["host"]]
        again = next((index for index, old in enumerate(reversed(self.rounds)) if old["how"] != how), len(self.rounds)) - 1
        later = time.time() + PATIENCE[min(again, len(PATIENCE) - 1)]
        if how == "unguarded":
            raise End("error", "Claude Code did not call this run's guard, which holds its sessions to what you approved. The settings "
                               "of an organization can allow no hooks but its own")
        if how in ("stopped", "deadline") and _units.choose(self.project).done != "complete":
            raise End(how, "you stopped it" if how == "stopped" else "its time was up")
        self._next()  # Nothing is worth waiting for once nothing is left to do.
        if how == "account":
            raise End(how, f"{host} says: {entry['error']}")
        if how in ("limit", "extra") or (ending.extra and not self._may_pay):
            known = bool(ending.resets_at and ending.resets_at > time.time())
            self._wait(ending.resets_at + 60 if ending.resets_at and known else later, f"your {host} plan's usage ran out", known)
        elif how == "unavailable":
            self._wait(later, f"{host} could not be reached")
        elif how == "failed":
            if again or len(self.rounds) == 1:
                raise End(how, f"{host} says: {entry['error']}")
            self._wait(later, f"{host} failed")
        elif entry["unit"] is None and entry["was"] == entry["now"] and (how == "finished" or again):
            raise End("yours", entry["action"])  # No unit can be set aside for a step of the project itself.


def _at(moment: float) -> str:
    return _wording.when(datetime.fromtimestamp(moment).astimezone())


@contextmanager
def awake() -> Iterator[None]:
    """Keep the computer from falling asleep by itself, for as long as this process runs."""
    pid, helper = str(os.getpid()), None
    argv = {"darwin": ["caffeinate", "-is", "-w", pid],
            "linux": ["systemd-inhibit", "--what=idle:sleep", "--who=nicodeen", "--why=An unattended build is running.",
                      "tail", f"--pid={pid}", "-f", "/dev/null"]}.get(sys.platform)
    if argv and shutil.which(argv[0]):
        with suppress(OSError):
            helper = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif sys.platform == "win32":
        import ctypes

        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # Continuous, system required; ends with this thread.
    try:
        yield
    finally:
        if helper:
            helper.terminate()
            helper.wait()


def go(root: Path, project: Path, asked: Mapping[str, Any], digest: str, ends: float, billed_to: str | None, command: list[str]) -> End:
    """Run here until it is over. Only one run at a time works on a checkout."""
    folder = _unattended.folder(root)
    folder.mkdir(parents=True, exist_ok=True)
    with ExitStack() as held:
        try:
            held.enter_context(_storage.file_lock(folder / "run", 2 * _unattended.LOOK))
        except TimeoutError as exc:
            raise ValueError(f"A run over {root} is going on already: `overnight report` shows it, `overnight stop` ends it.") from exc
        held.enter_context(awake())
        return Runner(root, project, folder, _state.begin(root, project, folder, asked, digest, ends, billed_to, command)).run()


def close(root: Path, folder: Path, last: dict[str, Any]) -> None:
    """End a run that was cut off, so that another one can begin."""
    with _storage.file_lock(folder / "run", 2 * _unattended.LOOK):
        Runner(root, root / last["asked"]["project"], folder, last).close()
