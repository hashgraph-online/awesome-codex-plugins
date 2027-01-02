"""The picture of a parallel build: where each section stands and why, what waits for a decision, and what it took."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path
import posixpath
from typing import Any, NamedTuple

from ..checks import mutable_inputs as _mutable_inputs
from ..core import output as _output
from ..core import readable_run as _readable_run
from ..core import wording as _wording
from ..core.command_args import command
from ..implement import actions as _actions
from ..implement import state as _state
from . import parallel_choice as _choice
from . import parallel_claims as _claims
from . import parallel_cost as _cost
from . import parallel_hosts as _hosts
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_packet as _packet
from . import parallel_rehearse as _rehearse
from . import parallel_worker as _worker

IN, MAKING, NEW, ENDED, BACK, AGAIN, READY, DECIDE = "in", "being set up", "handed out", "ended", "goes back", "goes on", "ready", "yours to decide"
HELD = "held back"  # Ready as well, but it would only clash with one that settles a clash right now.
AT_WORK = {_worker.WORKS, _worker.QUIET}
TAKEN = AT_WORK | {_worker.NONE}  # Also by an agent that somebody else starts, and that shows nothing of it yet.
WAITING = {DECIDE, _worker.QUIET}  # For somebody to look at it.
NEXT = {ENDED, BACK, AGAIN}  # The next turn of a build goes on with it.
TRIES = 2  # How often a worker goes on by itself before somebody has to look.
QUESTION, JUDGED, TIRED, REVIEW, LIMIT, STOPPED, TROUBLE, SILENT, OPEN = "question", "judged", "tries", "review", "limit", "stopped", "trouble", "silent", "open"
START = "start"  # The trouble of an agent that did not start.


class Stage(NamedTuple):
    """Where a section stands, and what comes next for it."""
    now: str
    says: str = ""
    kind: str = ""  # Which decision it waits for, or why it goes back.
    open: tuple[str, ...] = ()  # What its worker has to settle.


def _tried(worker: _ledger.Worker) -> int:
    """How often it went on by itself since somebody last had a say in it."""
    count = 0
    for attempt in reversed(worker.attempts):
        if attempt.why not in {_worker.AGAIN, _worker.BACK}:
            break
        count += 1
    return count


def stage(run: _ledger.Run, worker: _ledger.Worker) -> Stage:
    """Where a section stands. What cannot be told of one, such as when nobody may read its files, keeps nothing from the others."""
    try:
        found = _stage(run, worker)
    except (OSError, ValueError) as exc:
        return Stage(DECIDE, f"nothing tells how it stands: {exc}", TROUBLE)
    if (found.now in {BACK, AGAIN} or found.kind == STOPPED) and not worker.attempts[-1].folder:  # Only whoever started its agent can send it back.
        return found._replace(now=DECIDE, says=found.says or "; ".join(found.open), kind=OPEN)
    return found


def _stage(run: _ledger.Run, worker: _ledger.Worker) -> Stage:
    if worker.recorded_at:
        return Stage(IN)
    if not worker.ready_at:
        return Stage(MAKING)
    trouble = worker.trouble
    if trouble and not trouble["theirs"]:
        return Stage(DECIDE, trouble["says"], TROUBLE)
    if not worker.attempts:
        return Stage(NEW, "nobody started it yet")
    pulse, attempt = _worker.pulse(run, worker), worker.attempts[-1]
    if pulse.now == _worker.QUIET and pulse.seen:
        return Stage(pulse.now, f"no sign of life for {(datetime.now(UTC) - pulse.seen).total_seconds() // 60:.0f} minutes", pulse.now)
    if pulse.now == _worker.WORKS:
        return Stage(pulse.now)
    tries = run.options.get("tries", TRIES)
    tired, again = _tried(worker) >= tries, _wording.plural(tries, "time")
    if trouble:
        if tired and trouble["kind"] not in _worker.CAME_IN:
            return Stage(DECIDE, f"it tried again {again}, and still {trouble['says']}", TIRED, (trouble["says"],))
        return Stage(BACK, kind=trouble["kind"], open=(trouble["says"],))
    said = _packet.told(worker)
    if said and said["status"] == _packet.BLOCKED:
        return Stage(DECIDE, f"it asks: {said['question']}", QUESTION, (f"You asked: {said['question']}",))
    if not said and pulse.now == _worker.NONE:
        waited = (datetime.now(UTC) - datetime.fromisoformat(attempt.started_at)).total_seconds() > _worker.QUIET_MINUTES * 60
        return Stage(DECIDE if waited else pulse.now, "nothing shows that anybody works on it", SILENT)
    if not said and (cut := _cut_short(run, worker, pulse)):
        kind, why = cut
        opens = ("You were interrupted. Go on from what is in your folder.",)
        if kind in {STOPPED, LIMIT}:
            over = worker.gone_on >= len(worker.attempts) or kind == LIMIT and not stays(run, worker)
            return Stage(AGAIN if over else DECIDE, why, kind, opens)
        return Stage(DECIDE, f"it went on by itself {again}, and ended again: {why}", TIRED, opens) if tired else Stage(AGAIN, why, kind, opens)
    if not worker.checked or pulse.seen and worker.checked != pulse.seen.isoformat():
        return Stage(ENDED, "nobody held its words against its work yet")
    if worker.found:
        opens = tuple(row["says"] for row in worker.found)
        if all(row["judged"] and row["id"] in said.get("told", []) for row in worker.found):
            return Stage(DECIDE, "; ".join(opens) + (f". It says: {_wording.brief(said['summary'], 400)}" if said.get("summary") else ""), JUDGED, opens)
        if tired:
            return Stage(DECIDE, f"it tried again {again}, and still {'; '.join(opens)}", TIRED, opens)
        return Stage(BACK, open=opens)
    if not _state.review_deferrable(Path(worker.planning)):
        return Stage(DECIDE, "nothing is open. It comes in with a review, as each section of a plan does that is deeper than lean or has no other one", REVIEW)
    return Stage(READY)


def stays(run: _ledger.Run, worker: _ledger.Worker) -> bool:
    """Whether a section stays with the host that it was with: unless the build has others now, and nobody gave it to that one by name."""
    named = run.options.get("host")
    return not named or worker.attempts[-1].host in {*named, worker.given_to}


def _cut_short(run: _ledger.Run, worker: _ledger.Worker, pulse: _worker.Pulse) -> tuple[str, str] | None:
    """What kept a worker from finishing, and in words; None when it ended by itself."""
    said = _worker.told(run, worker)
    if pulse.why == _worker.STOPPED:
        return STOPPED, pulse.why
    if said.barred:
        return LIMIT, said.barred
    if pulse.now == _worker.DEAD:
        return pulse.now, "its agent is gone without a word" + (f": {said.error}" if said.error else "")
    return (pulse.now, pulse.why or f"its host reports {said.error}") if pulse.why or said.error else None


def _besides(run: _ledger.Run, worker: _ledger.Worker, stage: Stage) -> str:
    """What the output of its host adds to a decision."""
    last = _worker.told(run, worker)
    return (f". Its last words: {_wording.brief(last.said, 300).rstrip('.')}" if stage.kind == TIRED and last.said else "") + (
        f". Its host did not allow it {_wording.some([_wording.brief(rule, 120) for rule in last.refused])}" if last.refused else "")


def ways(run: _ledger.Run, worker: _ledger.Worker, stage: Stage) -> dict[str, str]:
    """What settles a decision about a section, and the command for each."""
    def say(action: str, *words: str) -> str:
        return _wording.shell_command(command("parallel", action, *run.flags, "--section", worker.section, *words))

    refused = [rule for rule in _worker.told(run, worker).refused if rule == _wording.brief(rule, 200)]
    read = {"read it": run.git("diff", worker.base[:12], worker.seen[:12])} if worker.seen else {}
    back = {"send it back": say("resume", "--say", "<what to do>"), **({"allow it that": say("resume", "--", "--allowedTools", *refused)} if refused else {})}
    launch, go = {"start an agent on it": say("resume", "--launch")}, {"go on": say("resume")}
    if stage.kind == JUDGED:
        inside = worker.home(run.root)  # A name in full is the same for units that build in other folders, which can have a file of that name too.
        shared = [name if inside == Path(run.root) else posixpath.normpath((inside / name).as_posix())
                  for row in worker.found if row["id"].startswith(f"{_claims.OUTSIDE}:") for name in [row["id"].partition(":")[2]]]
        accept = say("check", *(word for row in worker.found for word in ("--accept", row["id"])), "--reason", "<why it is meant>")
        return {**read, "accept it": accept, **({"let every section write it": go_on(run, *(word for path in shared for word in ("--share", path)))}
                                                if len(shared) == len(worker.found) else {}), **back}
    if stage.kind == TROUBLE:
        started = worker.attempts[-1].host if worker.attempts else ""
        others = {f"start it with {_hosts.NAMES[host]}": say("resume", "--host", host) for host in _hosts.others(started)}
        if worker.trouble.get("kind") == LIMIT:
            return {"try again": say("resume", "--launch", "--host", started), **others, "free the section": say("stop", "--give-up")}
        return {"try again": go_on(run), **(others if worker.trouble.get("kind") == START else back if worker.commit else {}),
                "free the section": say("stop", "--give-up")}
    return {QUESTION: {"answer": say("resume", "--say", "<the answer>")}, TIRED: {**read, **back, "give it to a new agent": say("resume", "--fresh")},
            REVIEW: {**read, "bring it in": say("merge", "--review-status", "pass", "--review-model", "<model>"), **back},
            LIMIT: {**go, **{f"go on with {_hosts.NAMES[host]}{'' if run.by_hand else ' from here on'}":
                             say("resume", "--host", host) if run.by_hand else go_on(run, "--host", host) for host in _hosts.others(worker.attempts[-1].host)}},
            STOPPED: go, SILENT: {"get the words that start one": say("resume"), **launch},
            OPEN: {"send it back": say("resume"), **launch}, _worker.QUIET: {"end it": say("stop")}}.get(stage.kind, {})


def go_on(run: _ledger.Run, *words: str) -> str:
    """The command that goes on with a build. Agents that somebody starts by hand get no headless ones beside them."""
    by_hand = "merge" if run.open_workers and not words else "start"
    wait = ["--wait", f"{run.options['wait']:g}"] if not run.by_hand and run.options.get("wait") is not None else []
    return _wording.shell_command(command("parallel", by_hand if run.by_hand else "run", *run.flags, *wait, *words))


class Picture:
    """A build as it stands: its ledger, the plans it builds, and which sections of them can go on."""

    def __init__(self, run: _ledger.Run, args: argparse.Namespace):
        self.run, self.args = run, args
        self.unseen: dict[str, str] = {}  # Sections that wait for something of the coordinator's, such as a commit, and for what.
        self.read()

    def read(self) -> None:
        """Read the plans again: a section that came in changes what can start."""
        plans, others = _choice.plans(self.args)
        self.work = _choice.OpenWork(plans, share=self.run.options.get("share", []), apart=self.run.options.get("apart", []))
        self.plans, self.others = plans, others  # Only now: one that does not hold leaves everything as it was.
        self.workers = self.run.options.get("workers") or self.work.pays(None).enough  # At once: as many as somebody said, else as many as it pays to have.

    def stages(self) -> dict[str, Stage]:
        """Where each section in hand stands. While one settles a clash, no other one with changes to the same file comes in: that would only clash again."""
        found = {worker.section: stage(self.run, worker) for worker in self.run.open_workers}
        settling = {name: {*self.run.workers[name].clashes} for name, at in found.items() if at.now in TAKEN | NEXT or at.kind == OPEN}
        for name in [name for name, at in found.items() if at.now == READY and any(settling.values()) and not self.run.workers[name].clashes]:
            mine = _rehearse.changed(self.run.workers[name], self.run.workers[name].seen)
            if other := next((other for other, files in settling.items() if files & mine), ""):
                found[name] = Stage(HELD, f"{other} settles a clash in {_wording.some(sorted(settling[other] & mine))} now, which this one changed too, and comes in first")
        return found

    def next(self, stages: dict[str, Stage]) -> tuple[list[str], list[_choice.Wait]]:
        """What can be handed out beside what is, and why the rest waits."""
        taken = [name for name, found in stages.items() if found.now in TAKEN | {MAKING, NEW, BACK, AGAIN}]
        return self.work.now(self.workers, running=taken, held=[name for name in stages if name not in taken], failed=self.run.failed)

    def barred(self, stages: dict[str, Stage]) -> set[str]:
        """The hosts that an agent found at their limit, so that nothing new starts with them."""
        # After a host switch this worker can go on elsewhere. Earlier handouts may still name its old host.
        return {self.run.workers[name].attempts[-1].host for name, found in stages.items()
                if found.kind == LIMIT and (found.now == DECIDE or not stays(self.run, self.run.workers[name]))}

    def decisions(self, stages: dict[str, Stage]) -> list[dict[str, Any]]:
        """What waits for somebody: about sections in hand, and about those that nobody can have as it is."""
        found = []
        for name, at in stages.items():
            if at.now in WAITING:
                worker = self.run.workers[name]
                found.append({"section": name, "says": at.says + _besides(self.run, worker, at), "worktree": worker.worktree, "ways": ways(self.run, worker, at)})
        again = {"try again": go_on(self.run)}
        same: dict[tuple[str, bool], list[str]] = {}
        for names, failed in ((self.run.failed, True), (self.unseen, False)):
            for name, why in names.items():
                if name in self.work.tasks and name not in stages:
                    same.setdefault((why, failed), []).append(name)
        found += [{"section": ", ".join(names), "says": f"no agent can have it: {why}", "ways": again if failed else {}} for (why, failed), names in same.items()]
        for name, row in self.work.ruled.items():
            task = self.work.tasks[name]
            opened = command("implement-progress", "--planning-dir", str(task.plan.folder), "--section", task.section, "--stage", "started")
            found.append({"section": name, "says": f"it waits for a ruling of the user: {_readable_run.unproven_summary(task.section, row)}",
                          "ways": {"build it, once they ruled and the plan says so": _wording.shell_command(opened)}})
        found += [{"section": name, "says": f"it needs {_choice.listed(lost)}, which its plan does not have: repair the plan", "ways": {}}
                  for name, lost in self.work.lost.items()]
        return found + [{"section": _choice.listed(circle), "says": "each of them waits for another one of them: repair the plan", "ways": {}}
                        for circle in ([self.work.circle] if self.work.circle else [])]

    def headline(self, stages: dict[str, Stage]) -> str:
        built = len({plan.name(section) for plan in self.plans for section in plan.built} | self.run.workers.keys() - stages.keys())
        working = sum(found.now in AT_WORK for found in stages.values())
        others = len(self.work.tasks) - len(stages)
        parts = [f"{built} of {_wording.plural(built + len(self.work.tasks), 'section')} {'is' if 1 in (built, built + len(self.work.tasks)) else 'are'} in",
                 *([f"{working} being built"] if working else []), *([f"{len(stages) - working} handed out"] if len(stages) > working else []),
                 *([f"{others} not handed out"] if others else [])]
        took = _cost.words([*self.run.spent, *(_cost.spent(self.run, worker) for worker in self.run.workers.values())])
        return ", ".join(parts) + (f": {took}" if took else "") + "."

    def rows(self, stages: dict[str, Stage]) -> list[dict[str, Any]]:
        """Each section that was handed out or waits, in the order of the plan."""
        waits = {item.section: item.text for item in self.next(stages)[1]}
        handed = [_row(self.run, worker, stages.get(name, Stage(IN))) for name, worker in self.run.workers.items()]
        return [*handed, *({"section": name, "now": "waits" if name in waits else "can start", "says": waits.get(name, "")}
                           for name in self.work.tasks if name not in stages)]

    def after(self, stages: dict[str, Stage], decide: bool = False) -> dict[str, str]:
        """What comes next for the whole build."""
        if other := _ledger.builder(self.run):
            return {"next_action": f"{other} builds it, and goes on with whatever is settled meanwhile. Wait for its answer. If nobody gets that any more, "
                                   "end that process and use parallel run: nothing is lost."}
        if self.work.tasks:
            barred = self.barred(stages)
            none = barred and barred.issuperset(self.run.options.get("host") or barred)  # No host starts anything new.
            others = not none and self.next(stages)[0] or any(found.now not in WAITING and not (none and found.now == NEW) for found in stages.values())
            first = {"next_action": ("run this again at once, so that the others go on, and settle these meanwhile:" if others else
                                     "settle these, and then go on with this:")} if decide and not self.run.by_hand else {}
            return {**first, "next_command": go_on(self.run)}
        waiting = [Path(self.run.what) / unit for unit, why in self.others.items() if why == _choice.FINISH]
        for folder in [*(plan.folder for plan in self.plans), *waiting][:1]:
            finish = _actions.implementation_commands(folder, target_dir=_mutable_inputs.target_directory(folder))
            return {"next_action": finish["next_action"],
                    "next_command": _wording.shell_command(finish["commands"].get("verify_integration") or finish["commands"]["postflight"])}
        return {"next_action": "; ".join(f"{unit} {why}" for unit, why in self.others.items()) or "every unit is built"}


def _row(run: _ledger.Run, worker: _ledger.Worker, found: Stage) -> dict[str, Any]:
    spent = _cost.spent(run, worker)
    back = sum(attempt.why in {_worker.BACK, _worker.MERGED} for attempt in worker.attempts)
    hosts = list(dict.fromkeys(attempt.host for attempt in worker.attempts if attempt.host))
    row = {"section": worker.section, "now": found.now, "says": found.says, "hosts": hosts, **spent, "sent_back": back, "start": worker.start[:9],
           "merge": worker.merge[:9], "accepted": worker.accepted, "worktree": "" if worker.cleaned_at else worker.worktree}
    if found.now in AT_WORK and (seen := _worker.pulse(run, worker).seen):
        row["seconds_since_a_sign_of_life"] = round((datetime.now(UTC) - seen).total_seconds())
    return {key: value for key, value in row.items() if value not in ("", 0, 0.0, None, [], {})}


def line(row: dict[str, Any]) -> str:
    """One section in one line."""
    who = "/".join(row.get("hosts", [])) + (f" ({', '.join(row['models'])})" if row.get("models") else "")
    facts = [who, _cost.words([row])]
    if "merge" in row:
        facts.append(f"{row['start']} to {row['merge']}")
    if "sent_back" in row:
        facts.append(f"sent back {_wording.plural(row['sent_back'], 'time')}")
    if "seconds_since_a_sign_of_life" in row:
        facts.append(f"last sign of life {row['seconds_since_a_sign_of_life']} seconds ago")
    facts += [f"accepted {name}: {why}" for name, why in row.get("accepted", {}).items()]
    return f"  {row['section']}: {row['now']}" + (f", {row['says']}" if row.get("says") else "") + (f" [{'; '.join(filter(None, facts))}]" if any(facts) else "")


def clash_text(clash: dict[str, Any]) -> str:
    return f"Ahead: {clash['section']} will clash in {_choice.listed(clash['paths'])} with {_choice.listed(clash['others'] or ['what comes in before it'])}."


def text(answer: dict[str, Any]) -> list[str]:
    """What a command says about a build, in lines."""
    if "error" in answer:
        return [answer["error"]]
    lines = [answer["headline"]] if "headline" in answer else []
    lines += [f"  {name}: came in" for name in answer.get("came_in", []) if not answer.get("sections")]
    lines += [f"  {name}: stopped" for name in answer.get("stopped", [])]
    told = {item["section"] for item in answer.get("decide", [])}  # Why is said there.
    lines += [line({**row, "says": ""} if row["section"] in told else row) for row in answer.get("sections", [])]
    lines += [f"  {name}: {why}" for name, why in answer.get("not_in", {}).items()]
    lines += map(clash_text, answer.get("ahead", []))
    lines += ["Other units:", *(f"  {unit}: {why}" for unit, why in answer["other_units"].items())] if answer.get("other_units") else []
    if answer.get("decide"):
        lines.append("Yours to decide:")
        for item in answer["decide"]:
            lines += [f"  {item['section']}{', in ' + item['worktree'] if 'worktree' in item else ''}: {item['says']}",
                      *(f"    To {to}: {way}" for to, way in item["ways"].items())]
    for item in answer.get("start", []):
        again = f". It was handed out at {item['handed_out_at']}, so start an agent on it only if nobody did" if "handed_out_at" in item else ""
        lines += [f"{item['section']}, in {item['worktree']}{again}:", *([f"  {item['terminal']}"] if "terminal" in item else []), *([f"  or tell an agent: {item['agent']}"] if "agent" in item else [])]
    lines += answer.get("notes", [])
    if "next_action" in answer:
        lines.append(f"Next: {answer['next_action']}")
    if "next_command" in answer:
        lines.append(f"{'' if 'next_action' in answer else 'Next: '}{answer['next_command']}")
    return lines


def status(args: argparse.Namespace) -> int:
    """Show a build as it is now. Of the build itself, nothing changes."""
    what, target = _ledger.named(args)
    run = _ledger.find(what, target)
    if run is None:
        return _output.print_json({"success": True, "headline": f"No section of {what.name} is handed out yet.", "sections": [],
                                   "next_command": _wording.shell_command(command("parallel", "plan", *_choice.named(args)))}, text=text)
    picture = Picture(run, args)
    stages = picture.stages()
    if args.ahead:
        clashes = _rehearse.ahead(run, run.open_workers)
        with _ledger.edit(run) as saved:
            saved.ahead = [clash._asdict() for clash in clashes]
    ahead, decide = [clash for clash in run.ahead if clash["section"] in stages], picture.decisions(stages)
    busy = _marker.busy(run.folder) and not _ledger.builder(run)
    then = {"next_action": "another command changes it now, such as by a merge. Look again once that is over."} if busy else picture.after(stages, bool(decide))
    return _output.print_json({"success": True, "headline": picture.headline(stages), "sections": picture.rows(stages), "decide": decide,
                               **({"ahead": ahead} if ahead else {}), **({"other_units": picture.others} if picture.others else {}), **then}, text=text)
