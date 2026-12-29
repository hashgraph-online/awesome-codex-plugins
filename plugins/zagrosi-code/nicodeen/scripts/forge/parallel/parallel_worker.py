"""Run workers with nobody watching: start each agent, end it in time or when told to, and tell whether it still lives.

A small process of nicodeen's own starts each agent, outlives the command that asked for it, and holds a file lock while
either lives. Whether a worker is alive is read from that lock, never from a process number, which the system gives to
another program later.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable
from dataclasses import replace
from datetime import UTC, datetime
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, NamedTuple
import uuid

from .. import CLI_PATH
from ..core import storage as _storage
from . import parallel_checks as _checks
from . import parallel_hosts as _hosts
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_packet as _packet
from . import parallel_processes as _processes
from . import parallel_worktree as _worktree

JOB, PROMPT, OUTPUT, ERRORS, STOP, PROCESS, EXIT = "job.json", "prompt", "out.jsonl", "err.log", "stop", "process.json", "exit.json"
ALIVE = "alive.lock"  # Held by whoever watches an agent, and by the agent. The first of them also gives it a new time every few seconds.
SLEPT = "slept.json"  # How long the computer slept meanwhile, and as a file its last awakening.
NAP_SECONDS, BEAT_SECONDS = 60, 5  # A clock is set right by less than the first one.
BEGIN_SECONDS = 60  # For the process that watches an agent to start, on a busy machine.
QUIET_MINUTES = 15  # Longer than any one check that a host runs in the foreground.
WORKS, QUIET, ENDED, DEAD, NONE = "works", "quiet", "ended", "dead", "not started"
STOPPED, LATE = "it was stopped", "it began too late"
# Why an attempt began: the first one, one after its agent was cut short, one for what was open in its own work, one for what came in
# from others since, and one that somebody asked for.
FIRST, AGAIN, BACK, MERGED, ASKED = "first", "again", "back", "merged", "asked"
CAME_IN = {"conflict", "together"}  # The troubles of a merge that are nobody's fault.


class Pulse(NamedTuple):
    """How a worker's newest attempt is doing, as its files show it."""
    now: str
    seen: datetime | None = None  # Its last sign of life.
    why: str = ""  # What ended it, unless it ended by itself.

    @property
    def at_work(self) -> bool:
        return self.now in {WORKS, QUIET}


def _moment(text: str) -> datetime:
    return datetime.fromisoformat(text)


def _held(folder: Path) -> bool:
    """Whether the process that watches an agent, or the agent itself, still lives."""
    if _marker.locked(folder / ALIVE):
        return True
    if os.name != "nt" or not (folder / ALIVE).exists() or (folder / EXIT).exists():
        return False
    try:  # An agent does not inherit the lock on Windows, but nobody can rename the file that it still writes.
        os.replace(folder / OUTPUT, folder / f"{OUTPUT}.held")
        os.replace(folder / f"{OUTPUT}.held", folder / OUTPUT)
    except FileNotFoundError:
        return False
    except PermissionError:
        return True
    return False


def _file(folder: Path, name: str) -> dict[str, Any]:
    try:
        return _storage.load_json(folder / name)
    except (OSError, ValueError):
        return {}


def _changed_at(worker: _ledger.Worker) -> datetime | None:
    """When something last changed that only its worker writes: its files, its copy of the plan and its report."""
    root = Path(worker.worktree)
    if not root.is_dir():
        return None
    try:
        paths = [root / name for name in _worktree.changed(root)]
    except ValueError:
        return None
    paths += [path for top in (Path(worker.plan) / "implementation", _packet.folder(worker)) for path in top.rglob("*") if path.is_file()]
    times = []
    for path in paths:
        try:
            times.append(path.lstat().st_mtime)
        except OSError:
            pass  # Its worker removed it, now or as a part of its work.
    return datetime.fromtimestamp(max(times), UTC) if times else None


def pulse(run: _ledger.Run, worker: _ledger.Worker) -> Pulse:
    """How a worker is doing now."""
    if not worker.attempts:
        return Pulse(NONE)
    attempt, now = worker.attempts[-1], datetime.now(UTC)
    begun = _moment(attempt.started_at)
    if not attempt.folder:  # Somebody else started it, so only what it writes tells, and what they say.
        changed, said = _changed_at(worker), _packet.told(worker)
        if said:
            return Pulse(ENDED, _moment(said["at"]))
        if attempt.ended_at:
            return Pulse(ENDED, _moment(attempt.ended_at), STOPPED)
        return found if changed and changed > begun and (found := _quiet(now, changed)).now == WORKS else Pulse(NONE, changed)
    folder = run.files(worker, attempt)
    if not (folder / EXIT).exists() and (_held(folder) or not (folder / PROCESS).exists() and (now - begun).total_seconds() < BEGIN_SECONDS):
        found = _quiet(now, _wrote(folder, begun))
        return found if found.now == WORKS or not _waking(folder) else _quiet(now, _wrote(folder, begun))
    seen, over = _wrote(folder, begun), told(run, worker).over
    if closed := _file(folder, EXIT):  # It may have ended between the two looks.
        return Pulse(ENDED if over or closed["code"] == 0 or closed["why"] else DEAD, _moment(closed["at"]), closed["why"])
    return Pulse(ENDED if over else DEAD, seen)


def _wrote(folder: Path, begun: datetime) -> datetime:
    """When an attempt last showed that it lives."""
    times = [path.stat().st_mtime for name in (OUTPUT, ERRORS, SLEPT) if (path := folder / name).is_file()]
    return max([begun, *(datetime.fromtimestamp(moment, UTC) for moment in times)])


def _waking(folder: Path) -> bool:
    """Whether the computer just woke up, once whoever watches an agent noted how long it slept. That takes them a moment."""
    begun = time.monotonic()
    while (alive := folder / ALIVE).exists() and time.time() - alive.stat().st_mtime > NAP_SECONDS:
        if time.monotonic() - begun > 1:
            return False  # Nobody watches it any more.
        time.sleep(0.05)
    return True


def _quiet(now: datetime, seen: datetime) -> Pulse:
    return Pulse(QUIET if (now - seen).total_seconds() > QUIET_MINUTES * 60 else WORKS, seen)


def told(run: _ledger.Run, worker: _ledger.Worker, attempt: _ledger.Attempt | None = None) -> _hosts.Told:
    """What the output of an attempt, or of the newest one, says."""
    attempt = attempt or (worker.attempts[-1] if worker.attempts else None)
    if attempt is None or not attempt.folder:
        return _hosts.Told()
    folder = run.files(worker, attempt)
    return _hosts.read(attempt.host, folder / OUTPUT, folder / ERRORS)


def minutes(run: _ledger.Run, worker: _ledger.Worker, attempt: _ledger.Attempt) -> float:
    """How long an attempt took, or takes so far, without the time that the computer slept."""
    begun, folder = _moment(attempt.started_at), run.files(worker, attempt)
    closed = _file(folder, EXIT) if attempt.folder else {}
    said = closed.get("at") or attempt.ended_at
    until = _moment(said) if said else pulse(run, worker).seen if attempt is worker.attempts[-1] else None
    slept = _file(folder, SLEPT).get("seconds", 0) if attempt.folder else 0
    return max(0.0, ((until or begun) - begun).total_seconds() - slept) / 60


def conversation(run: _ledger.Run, worker: _ledger.Worker) -> str:
    """The conversation that a worker's next attempt can go on with, or nothing. It began in an earlier one if the host refused the last."""
    said = [(told(run, worker, attempt), attempt) for attempt in worker.attempts]
    last = (said[-1][0].session or said[-1][1].session) if said else ""
    return last if last and any(found.begun and last in (found.session, attempt.session) for found, attempt in said) else ""


# Starting and stopping one

def close(run: _ledger.Run, worker: _ledger.Worker) -> None:
    """Close the books on an attempt that nobody watches here, before somebody else writes in its folder: its last sign of life ended it."""
    if worker.attempts and not (last := worker.attempts[-1]).folder and not last.ended_at and (seen := pulse(run, worker).seen):
        _ledger.change(run, worker.section, attempts=[*worker.attempts[:-1], replace(last, ended_at=seen.isoformat())])


def by_hand(run: _ledger.Run, worker: _ledger.Worker, host: str, why: str, model: str) -> None:
    """Note that somebody else starts an agent on a section, such as the agent that coordinates."""
    _ledger.change(run, worker.section, attempts=[*worker.attempts, _ledger.Attempt(host, why, _ledger.now(), model=model)])


def launch(run: _ledger.Run, worker: _ledger.Worker, *, host: str, why: str, model: str = "", more: Iterable[str] = (),
           minutes: float, again: str = "", ask: str = "") -> None:
    """Start an agent on a section, or go on with the conversation that `again` names. Without words to it, it reads its page."""
    session = again or ("" if host == _hosts.CODEX else str(uuid.uuid4()))  # Codex names its own.
    checks = _checks.checks(worker.plan, worker.short)
    argv = _hosts.unattended(host, session=session, again=bool(again), model=model or None, checks=checks, more=more)
    number = len(worker.attempts) + 1
    while (run.files(worker) / str(number)).exists():  # Of a hand-out before this one, whose worktree is gone.
        number += 1
    attempt = _ledger.Attempt(host, why, _ledger.now(), session, str(number), model)
    folder = run.files(worker) / attempt.folder
    folder.mkdir(parents=True)
    _storage.write_json(folder / JOB, {"argv": argv, "worktree": worker.worktree, "root": run.root, "number": worker.number, "seconds": minutes * 60})
    (folder / PROMPT).write_text(ask or _hosts.prompt(_packet.page(worker)), encoding="utf-8")
    _ledger.change(run, worker.section, attempts=[*worker.attempts, attempt])
    process = _detach([sys.executable, str(CLI_PATH), "parallel", "supervise", "--folder", str(folder)], folder)
    until, gone = time.monotonic() + BEGIN_SECONDS, False
    try:
        while not ((folder / PROCESS).exists() or (folder / EXIT).exists()):
            if gone or time.monotonic() > until:
                _storage.write_bytes(folder / STOP, LATE.encode())  # Else it could still start, beside the one that comes after it.
                said = (folder / ERRORS).read_text(encoding="utf-8", errors="replace").strip()[-500:]
                raise ValueError(f"its agent did not start{': ' + said if said else ''}")
            gone = process.poll() is not None  # It may have written its files since the last look.
            time.sleep(0.05)
    finally:
        process.returncode = 0  # Nobody waits for it, and Python would warn about that.


def _detach(argv: list[str], folder: Path) -> subprocess.Popen:
    """Start a process that outlives this one, its terminal and its session."""
    with (folder / ERRORS).open("ab") as errors:
        options: dict[str, Any] = {"cwd": folder, "stdin": subprocess.DEVNULL, "stdout": errors, "stderr": errors, "close_fds": True}
        if os.name != "nt":
            return subprocess.Popen(argv, start_new_session=True, **options)
        alone = 0x8 | 0x200  # DETACHED_PROCESS and CREATE_NEW_PROCESS_GROUP.
        try:
            return subprocess.Popen(argv, creationflags=alone | 0x01000000, **options)  # CREATE_BREAKAWAY_FROM_JOB, which a terminal's job may refuse.
        except PermissionError:
            return subprocess.Popen(argv, creationflags=alone, **options)


def _ended(folder: Path) -> str:
    """Why an agent is to end, if somebody ended it."""
    try:
        return (folder / STOP).read_text(encoding="utf-8") or STOPPED
    except FileNotFoundError:
        return ""


def supervise(args: argparse.Namespace) -> int:
    """The process that watches one agent. It is started by `launch` alone."""
    folder = Path(args.folder)
    job = _storage.load_json(folder / JOB)
    with (folder / ALIVE).open("a+b") as alive, _storage.exclusive_lock(alive.fileno(), BEGIN_SECONDS, lambda: ValueError(f"{folder} is watched already.")):
        code, why = (None, ended) if (ended := _ended(folder)) else _watch(folder, job, alive.fileno())
        _storage.write_json(folder / EXIT, {"code": code, "why": why, "at": _ledger.now()})
    return 0


def _watch(folder: Path, job: dict[str, Any], alive: int) -> tuple[int | None, str]:
    """Run an agent to its end. Return its exit code, and what ended it unless it did that by itself."""
    desk = _worktree.Desk(job["number"], Path(job["root"]), Path(job["worktree"]))
    code, why, slept, mark = None, "", 0.0, uuid.uuid4().hex
    with (folder / PROMPT).open("rb") as prompt, (folder / OUTPUT).open("ab") as output, (folder / ERRORS).open("ab") as errors:
        env = {**_hosts.environment(_worktree.environment(desk)), _processes.MARK: mark}
        options: dict[str, Any] = {"cwd": desk.folder, "env": env, "stdin": prompt, "stdout": output, "stderr": errors}
        try:
            if os.name == "nt":
                process = subprocess.Popen(job["argv"], creationflags=0x08000000 | 0x200, **options)  # CREATE_NO_WINDOW and a group of its own.
            else:
                process = subprocess.Popen(job["argv"], start_new_session=True, pass_fds=(alive,), **options)
        except OSError as exc:
            return None, f"it could not start: {exc}"
        try:  # Whatever goes wrong here, such as a full disk, no agent works on with nobody to end it.
            _storage.write_json(folder / PROCESS, {"id": process.pid})
            clock, moment, beat = time.time(), time.monotonic(), 0.0
            until = moment + job["seconds"]
            while (code := process.poll()) is None and not why:
                time.sleep(0.25)
                nap, passed = time.time() - clock, time.monotonic() - moment
                clock, moment = clock + nap, moment + passed
                if nap > NAP_SECONDS:  # Only a computer that sleeps lets so much time pass between two turns. The second clock stands still then, but not on Windows.
                    slept, until, beat = slept + nap, until + passed, 0.0
                    _storage.write_json(folder / SLEPT, {"seconds": slept})
                if moment > beat:
                    os.utime(folder / ALIVE)
                    beat = moment + BEAT_SECONDS
                why = _ended(folder) or (f"its {job['seconds'] / 60:g} minutes were over" if moment > until else "")
        finally:
            code = _processes.end(process, code, mark, desk.folder)
    return code, why


def stop(run: _ledger.Run, worker: _ledger.Worker) -> str:
    """End a worker's agent and keep its files; why it still runs, or nothing. One that somebody else started counts as ended by them."""
    if not worker.attempts:
        return ""
    if not (attempt := worker.attempts[-1]).folder:
        _ledger.change(run, worker.section, attempts=[*worker.attempts[:-1], replace(attempt, ended_at=_ledger.now())])
        return ""
    folder = run.files(worker, attempt)
    (folder / STOP).touch()  # Whoever watches it reads this also before it starts the agent.
    until = time.monotonic() + _processes.END_SECONDS + BEGIN_SECONDS
    while pulse(run, worker).at_work:
        if time.monotonic() > until:
            return f"what watched it is gone, but the agent still works, as process {_file(folder, PROCESS).get('id')}: end that one"
        time.sleep(0.05)
    return ""
