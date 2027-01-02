"""One command at work on a parallel build: hand sections out, start and send back agents, bring in what holds, and stop at what somebody decides."""

from __future__ import annotations

import argparse
from collections.abc import Generator, Iterable
from contextlib import ExitStack, contextmanager
from datetime import datetime
import math
from pathlib import Path
import re
import sys
import time
from typing import Any

from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import wording as _wording
from ..team import team_workflow as _team_workflow
from . import parallel_choice as _choice
from . import parallel_claims as _claims
from . import parallel_cleanup as _cleanup
from . import parallel_cost as _cost
from . import parallel_hosts as _hosts
from . import parallel_ignored as _ignored
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_merge as _merge
from . import parallel_packet as _packet
from . import parallel_rehearse as _rehearse
from . import parallel_view as _view
from . import parallel_worker as _worker

STOP = "stop"  # In a run's folder: ends the command that builds it.
BETWEEN, POLL_SECONDS = 0.25, 1.0  # Seconds between two turns, for other commands to get theirs: after one that did something, and after one that did not.
AMENDING = 60  # Seconds that agents work on beside a plan that does not hold, as while somebody changes it, before the command says so and ends.
MINUTES = 90  # For one attempt at a section.


def _stamp(path: Path) -> tuple[str, int, int]:
    """What tells that a file changed."""
    try:
        state = path.stat()
    except OSError:  # It went between the two looks.
        return str(path), 0, 0
    return str(path), state.st_mtime_ns, state.st_size


def _as_it_is(run: _ledger.Run) -> tuple[tuple, tuple]:
    """What shows that somebody changed what there is to build, how much at once, or the branch, and what shows that somebody changed the build."""
    root, what = Path(run.root), Path(run.what)
    return ((_provenance.commit_id(root, "HEAD"), _ledger.branch(root), str([run.options.get(name) for name in ("workers", "share", "apart")]),
             *(_stamp(path) for depth in ("*", "*/*", "*/*/*") for path in sorted(what.glob(depth)))),
            (_stamp(run.folder / _marker.LEDGER), *(Path(worker.worktree).is_dir() for worker in run.open_workers)))


class Build(_view.Picture):
    """A build that a command changes. Whoever makes one keeps every other command from changing it meanwhile."""

    def __init__(self, run: _ledger.Run, args: argparse.Namespace):
        self.known = _as_it_is(run)  # Before anything is read: what changes from here on is seen at the next turn.
        self.broken, self.since = "", 0.0  # Why the plan cannot be built as it is now, and since when.
        super().__init__(run, args)
        self.came_in: list[str] = []
        self.notes: list[str] = []
        if not _ledger.builder(run):
            (run.folder / STOP).unlink(missing_ok=True)  # It was for a command before this one.
        self.catch_up()

    def say(self, words: str) -> None:
        """Tell whoever watches, at the moment it happens."""
        print(f"{datetime.now():%H:%M} {words}", file=sys.stderr, flush=True)

    def note(self, words: str) -> None:
        """Tell it now, and with the answer again, which can take hours."""
        self.say(words)
        self.notes.append(words)

    @property
    def stopped(self) -> bool:
        """Whether somebody ended the build while this command works on it. It starts nothing any more then."""
        return (self.run.folder / STOP).exists()

    def refresh(self) -> None:
        """Read the plans again. While one of them does not hold, nothing is handed out, sent back or merged."""
        try:
            self.read()
            self.broken = ""
        except (OSError, ValueError) as exc:
            if not self.broken:
                self.since = time.monotonic()
                self.say(f"waiting for the plan: {exc}")
            self.broken = str(exc)

    def catch_up(self) -> None:
        """Put right what a command left that ended too early, and take in what somebody did by hand."""
        _ledger.refuse_other_branch(self.run)
        for worker in self.run.open_workers:
            with self.apart(worker):
                if not worker.ready_at or not Path(worker.worktree).is_dir():
                    if worker.ready_at:
                        _worker.stop(self.run, worker)
                        self.say(f"{worker.section}: its worktree is gone, so it is handed out again")
                    _packet.drop(self.run, worker, _cost.spent(self.run, worker) if worker.attempts else None)
                elif why := _merge.settle(self.run, worker):
                    self.say(f"{worker.section}: {why}")

    @contextmanager
    def apart(self, worker: _ledger.Worker) -> Generator[None]:
        """Keep whatever is wrong with one section from the others: it becomes a decision about that one."""
        try:
            yield
        except (OSError, ValueError) as exc:
            self._trouble(worker, "broken", str(exc))
            self.say(f"{worker.section}: {exc}")

    # Handing out and starting

    @property
    def hosts(self) -> list[str]:
        return self.run.options.get("host") or [_hosts.default()]

    def free(self, stages: dict[str, _view.Stage]) -> list[str]:
        """The named hosts that no agent found at its limit."""
        barred = self.barred(stages)
        return [host for host in self.hosts if host not in barred]

    def host(self, worker: _ledger.Worker, among: Iterable[str] = ()) -> str:
        """The host for a new worker: the named ones take turns."""
        hosts = [*among] or self.hosts
        return hosts[list(self.run.workers).index(worker.section) % len(hosts)]

    def chosen(self, worker: _ledger.Worker, host: str) -> dict[str, Any]:
        """The model, the time and the words for a host: as said for this section, else for the build."""
        options, own = self.run.options, worker.own.get(host, {})
        return {"model": own.get("model") or options.get("model", {}).get(host, ""), "minutes": own.get("minutes") or options.get("minutes", MINUTES),
                "more": [*options.get("more", {}).get(host, []), *own.get("more", [])]}

    def hand_out(self, stages: dict[str, _view.Stage]) -> list[_ledger.Worker]:
        """Give each section that can go on now a worktree with everything in it."""
        self.unseen = {}
        names, _ = self.next(stages)
        if names and (left := _packet.uncommitted(Path(self.run.root), self.plans, untracked=False)):
            self.unseen = dict.fromkeys(names, f"no commit has your changes to {_wording.some(left)}, so it would not see them. Commit them or set them aside")
            return []
        teams = {name: _team_workflow.guard(task.plan.folder, task.plan.target, task.section) for name in names for task in [self.work.tasks[name]]}
        if refused := {name: team for name, team in teams.items() if team and not team["success"]}:
            if len(refused) == len(names) and not self.run.open_workers:
                raise _choice.ChoiceError(refused[names[0]])  # Such as before the plan has a task on the board.
            with _ledger.edit(self.run) as saved:
                saved.failed |= {name: team["error"] for name, team in refused.items()}
            names = [name for name in names if name not in refused]
        if not names:
            return []
        if not self.run.workers:
            for note in self._warnings():
                self.note(note)
        self.say(f"handing out {', '.join(names)}")
        if failed := _packet.hand_out(self.run, [self.work.tasks[name] for name in names], self.work.guesses):
            with _ledger.edit(self.run) as saved:
                saved.failed |= failed
        handed = [self.run.workers[name] for name in names if name not in failed]
        for worker in handed:
            for name, new in worker.renamed.items():
                self.note(f"{worker.section} makes {new} and not {name}, whose number another file has.")
        return handed

    def _warnings(self) -> list[str]:
        """What somebody may want to know before the first section goes out: what the worktrees lack, and how the work is shared out."""
        root, pay = Path(self.run.root), self.work.pays(None)
        new, (settings, environments) = _packet.uncommitted(root, self.plans, untracked=True), _packet.missed(self.run)
        return [*([] if _ledger.branch(root) else ["This checkout is on no branch, so what comes in is on none either: give it one with git switch -c NAME."]),
                *([f"No commit has {_wording.some(new)}, so the workers do not see it."] if new else []),
                *([f"The worktrees do not get {_wording.some(settings)}, which Git ignores. If the checks need it, list it in {_ignored.INCLUDE}."] if settings else []),
                *([f"The worktrees do not get {_wording.some(environments)}, which Git ignores. If the checks need it, name the command that makes it with --setup. A copy "
                   "would lead back to this checkout."] if environments else []),
                *self.work.notes,
                *([f"One at a time: {pay.why}. To have more at once, add --workers with a number."]
                  if not self.run.options.get("workers") and not pay.worth and len(self.work.tasks) > 1 else [])]

    def words(self, worker: _ledger.Worker, host: str) -> dict[str, str]:
        """The words that start a worker, for whoever starts its agent."""
        chosen = self.chosen(worker, host)
        return {"section": worker.section, "worktree": worker.worktree,
                **_hosts.by_hand(host, Path(worker.worktree), _packet.page(worker), chosen["model"], chosen["more"])}

    def launch(self, worker: _ledger.Worker, host: str, why: str, **conversation: str) -> str:
        """Start an agent on a section, unless the build was stopped; why it does not work, or nothing."""
        if not self.stopped:
            try:
                _worker.launch(self.run, worker, host=host, why=why, **self.chosen(worker, host), **conversation)
            except (OSError, ValueError) as exc:
                self._trouble(worker, _view.START, f"it could not start: {exc}")
                return f"it could not start: {exc}"
            if self.stopped:  # Whoever did that did not see this agent yet.
                _worker.stop(self.run, worker)
        return "the build was stopped meanwhile" if self.stopped else ""

    def launch_handout(self, worker: _ledger.Worker) -> str:
        """Check for a limit reached during this batch. Only a new handout can choose another host."""
        stages = self.stages()
        if not worker.attempts:
            free = self.free(stages)
            return self.launch(worker, self.host(worker, free), _worker.FIRST) if free else "All available hosts are at their limit."
        host = worker.attempts[-1].host
        if host in self.barred(stages):
            reason = f"{_hosts.NAMES[host]} is at its limit"
            self._trouble(worker, _view.LIMIT, reason)
            return reason
        return self.launch(worker, host, _worker.FIRST)

    def begin(self, worker: _ledger.Worker) -> bool:
        """Start the first agent on a section, unless its hosts are all at their limit; whether there was one for it."""
        free = self.free(self.stages())
        if free and not self.launch(worker, self.host(worker, free), _worker.FIRST):
            self.say(f"{worker.section} is being built with {_hosts.NAMES[worker.attempts[-1].host]}")
        return bool(free)

    def _trouble(self, worker: _ledger.Worker, kind: str, says: str) -> None:
        """Note what the coordinator has to repair before a section can go on."""
        _ledger.change(self.run, worker.section, trouble={"kind": kind, "says": says, "theirs": False, "at": _ledger.now()})

    def prepare(self, worker: _ledger.Worker, opens: list[str]) -> Path:
        """Write a worker's page again, with what is open on it, and close the books on what it did before."""
        _worker.close(self.run, worker)
        _packet.told_path(worker).unlink(missing_ok=True)  # It says nothing of what comes now.
        if _packet.amended(worker):
            _packet.renew(self.run, worker, self.work.tasks.get(worker.section), self.work.guesses.get(worker.section, {}))
            opens.append(f"The runs you recorded count no more. Record that the check fails without your change with `--before {worker.base[:12]}`.")
        path = _packet.write(self.run, worker, opens)
        with _ledger.edit(self.run) as saved:
            kept = saved.workers[worker.section]
            kept.found, kept.checked, kept.trouble = [], "", {}
            saved.asked.pop(worker.section, None)
        return path

    def whose(self, worker: _ledger.Worker) -> str:
        """The host that goes on with a section: the one that had it, unless the build has others now."""
        return worker.attempts[-1].host if worker.attempts and _view.stays(self.run, worker) else self.host(worker)

    def send(self, worker: _ledger.Worker, why: str, opens: list[str], *, host: str = "", fresh: bool = False) -> str:
        """Let an agent go on with a section: the same one in its conversation, or a new one that finds what is there. Why it does not, or nothing."""
        last = worker.attempts[-1].host if worker.attempts else ""
        host = host or self.whose(worker)
        talk = "" if fresh or host != last else _worker.conversation(self.run, worker)
        path = self.prepare(worker, opens)
        return self.launch(worker, host, why, **({"again": talk, "ask": _hosts.go_on(path, opens)} if talk else {}))

    # One turn after the other

    def go(self, minutes: float | None, holds: ExitStack) -> int:
        """Build until everything is in, somebody has to decide, or the time is over, and answer. `holds` is what makes this the command that builds.
        Other commands get their turns between those of this one, so that whoever coordinates can settle one section while the others go on."""
        until, state = math.inf if minutes is None else time.monotonic() + 60 * minutes, ""
        try:
            while True:
                with _ledger.coordinate(self.args, self.run):
                    did, state = self.turn()
                    if state := state or ("works" if time.monotonic() > until else ""):
                        return self.answer(state, holds)
                time.sleep(BETWEEN if did else POLL_SECONDS)
        except KeyboardInterrupt:
            if state:
                raise
        with _ledger.coordinate(self.args, self.run):
            self.catch_up()  # It may have been in the middle of a merge.
            return self.answer("works", holds)

    def turn(self) -> tuple[bool, str]:
        """Do what can be done now. Whether there was anything, and what ends the command, if something does."""
        before, self.known = self.known, _as_it_is(self.run)
        if self.known[0] != before[0]:
            self.refresh()
        if self.known != before:
            self.catch_up()
        did = not self.broken and self.step()
        stages = self.stages()
        busy, end = any(found.now in _view.TAKEN for found in stages.values()), ""
        if self.stopped:
            end = "stopped"
        elif self.broken:
            end = "" if busy and time.monotonic() - self.since < AMENDING else "decide"
        elif self.news(stages):
            end = "decide"
        elif not did and not any(found.now in _view.TAKEN | _view.NEXT for found in stages.values()):  # An agent can have ended since `step` looked at it.
            end = "decide" if self.work.tasks else "in"
        return did, end

    def step(self) -> bool:
        """Look after each agent, and then do one thing that takes long: a hand-out, so that nobody is idle, or else a merge. Whether there was
        anything to do."""
        did = False
        for worker in self.run.open_workers:
            if self.stopped:
                return did
            needed = True  # Also when it goes wrong.
            with self.apart(worker):
                needed = self.attend(worker)
            did = did or needed
        if self.stopped:
            return did
        stages = self.stages()  # Read once: an agent that ends now, at the limit of its host, leaves room for another one but no host.
        if self.free(stages) and (handed := self.hand_out(stages)):
            for worker in handed:
                self.begin(worker)
            return True
        if ready := [self.run.workers[name] for name, found in self.stages().items() if found.now == _view.READY]:
            worker = max(ready, key=self.first)
            with self.apart(worker):
                self.bring_in(worker)
            return True
        return did

    def look(self, worker: _ledger.Worker) -> _view.Stage:
        """Where a section stands, once its words were held against its work if its agent has ended since."""
        with self.apart(worker):
            if _view.stage(self.run, worker).now == _view.ENDED:
                opens = _claims.look(self.run, worker)
                self.say(f"{worker.section} ended: " + ("; ".join(item.says for item in opens) or "nothing is open"))
        return _view.stage(self.run, worker)

    def attend(self, worker: _ledger.Worker) -> bool:
        """Do what one section needs next, if it needs anything now."""
        before = worker.checked
        found = self.look(worker)
        if found.now == _view.NEW and self.begin(worker):
            return True
        if found.now in {_view.BACK, _view.AGAIN}:
            why = {_view.AGAIN: _worker.ASKED if found.kind in {_view.STOPPED, _view.LIMIT} else _worker.AGAIN}.get(
                found.now, _worker.MERGED if found.kind in _worker.CAME_IN else _worker.BACK)
            self.say(f"{worker.section} {found.now}" + (f": {found.says}" if found.says else ""))  # Why it goes back was told already.
            self.send(worker, why, list(found.open))
            return True
        return worker.checked != before

    def first(self, worker: _ledger.Worker) -> tuple[bool, bool, bool, float]:
        """What comes in before others: one whose merge is here and not proved yet, then one that settled a clash, and then the one that holds up most.
        One that somebody was told of comes last, as it may fail here again and again while the others wait."""
        return worker.section not in self.run.asked, bool(worker.merging), bool(worker.clashes), self.work.chains.get(worker.section, 0.0)

    def bring_in(self, worker: _ledger.Worker, review: list[str] = _merge.DEFERRED, waiver: list[str] | None = None) -> str:
        """Merge a section and clean up after it; why it is not in, or nothing."""
        if opens := _claims.look(self.run, worker):  # Its files may have changed since the last look.
            return "; ".join(item.says for item in opens)
        self.say(f"{worker.section}: merging and checking")
        try:
            worker = _merge.bring_in(self.run, worker, review, waiver, self.note)
        except _merge.NotIn as exc:
            self.say(f"{worker.section} is not in: {str(exc).splitlines()[0]}")  # The rest is for whoever settles it.
            return str(exc)
        self.say(f"{worker.section} came in as {worker.merge[:9]}")
        self.came_in.append(worker.section)
        if why := _cleanup.sweep(self.run, worker):
            self.notes.append(f"{worker.worktree} stays: {why}.")
        self.refresh()
        self.look_ahead()
        return ""

    def look_ahead(self) -> None:
        """Rehearse the merges to come, and tell of a clash once."""
        others = [worker for worker in self.run.open_workers if worker.attempts]
        try:
            clashes = [clash._asdict() for clash in _rehearse.ahead(self.run, others)] if others else []
        except (OSError, ValueError) as exc:
            self.say(f"the next merges could not be rehearsed: {exc}")
            return
        for clash in clashes:
            if clash not in self.run.ahead:
                self.say(_view.clash_text(clash))
        with _ledger.edit(self.run) as saved:
            saved.ahead = clashes

    def news(self, stages: dict[str, _view.Stage]) -> bool:
        """Whether there is a decision that nobody was told of, and note that they are now. A time or another number makes none a new one, and whoever
        stopped an agent knows of that. What was told of a section in hand counts until its agent goes on."""
        told = {name: re.sub(r"\d+", "#", item["says"]) for item in self.decisions(stages) for name in item["section"].split(", ")
                if name not in stages or stages[name].kind != _view.STOPPED}
        kept = {name: says for name, says in self.run.asked.items() if name in told or name in stages} | told
        if (before := self.run.asked) != kept:
            with _ledger.edit(self.run) as saved:
                saved.asked = kept
        return any(before.get(name) != says for name, says in told.items())

    def answer(self, state: str, holds: ExitStack) -> int:
        """Say how the build stands now that this command has nothing more to do with it."""
        holds.close()
        stages = self.stages()
        done, going, then = state == "in", any(found.now in _view.TAKEN for found in stages.values()), {}
        decide = [item for item in self.decisions(stages) if state != "stopped" or item["section"] not in stages or stages[item["section"]].kind != _view.STOPPED]
        if self.broken:
            decide.append({"section": Path(self.run.what).name, "says": f"it does not hold as it is now, so nothing more is handed out or merged: {self.broken}", "ways": {}})
        if state == "stopped":
            then = {"next_action": "somebody stopped it, and ends its agents. Only once they say so, go on with this:"}
        return _output.print_json({
            "success": done or state in {"works", "stopped"} and not decide, "state": state, "headline": self.headline(stages), "came_in": self.came_in,
            **({"sections": self.rows(stages)} if done or going or not decide else {}), **({"decide": decide} if decide else {}),
            **({"ahead": self.run.ahead} if self.run.ahead and not done else {}), **({"notes": self.notes} if self.notes else {}),
            **({"other_units": self.others} if self.others else {}), **self.after(stages, bool(decide)), **then}, 0 if done or not decide else 1, text=_view.text)
