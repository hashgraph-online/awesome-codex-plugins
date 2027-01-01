"""Give a worker what it needs, a worktree ready to build in and a page with its rules and its part of the plan, and read what it reports."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shlex
import sys
from typing import Any

from .. import CLI_PATH
from ..changes import provenance as _provenance
from ..checks import red_runs as _red_runs
from ..core import child_process as _child_process
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..implement import actions as _actions
from ..project import journeys as _journeys
from . import parallel_checks as _checks
from . import parallel_choice as _choice
from . import parallel_collisions as _collisions
from . import parallel_ignored as _ignored
from . import parallel_ledger as _ledger
from . import parallel_marker as _marker
from . import parallel_scope as _scope
from . import parallel_worktree as _worktree

PORTS = 4000
DONE, BLOCKED = "done", "blocked"  # What a worker says of its section.


def helper(*args: str, folder: Path, desk: _worktree.Desk | None = None, seconds: float = 900) -> tuple[int, dict[str, Any]]:
    """Run one of nicodeen's own commands in a checkout, and read what it answers."""
    done = _child_process.execute([sys.executable, str(CLI_PATH), *args], folder, timeout=seconds, output_limit=8 << 20,
                                  env=_worktree.environment(desk), inherit_env=False)
    try:
        answer = json.loads(done["stdout"])
    except ValueError:
        answer = {"success": False, "error": done["stderr"].strip()[-2000:] or f"{args[0]} gave no answer"}
    return done["returncode"], answer


def contract(plan: str, name: str) -> str:
    """A digest of what a section asks for, the same in every copy of a plan."""
    return hashlib.sha256(_checks.section(plan, name).replace(plan, "").encode()).hexdigest()


def amended(worker: _ledger.Worker) -> bool:
    """Whether the plan asks for something else than a worker's copy of it, which may be gone too, as git clean leaves it."""
    if not Path(worker.plan, "sections").is_dir():
        return True
    try:
        asked = contract(worker.planning, worker.short)
    except ValueError:  # Somebody is writing the plan right now. The coordinator looks again before the section comes in.
        return False
    return contract(worker.plan, worker.short) != asked


def desk(run: _ledger.Run, worker: _ledger.Worker) -> _worktree.Desk:
    return _worktree.Desk(worker.number, Path(run.root), Path(worker.worktree))


def folder(worker: _ledger.Worker) -> Path:
    """Where a worker's file and its report are: in its copy of the plan, because a sandbox lets it write nowhere else, and among the
    receipts, because every other new file there makes a recorded run look stale."""
    return Path(worker.plan) / "implementation/verification/parallel"


def page(worker: _ledger.Worker) -> Path:
    return folder(worker) / f"{worker.short}-worker.md"


def told_path(worker: _ledger.Worker) -> Path:
    return folder(worker) / f"{worker.short}-told.json"


def told(worker: _ledger.Worker) -> dict[str, Any]:
    """What a worker reported last, or nothing. Another program wrote it, so only what has the right shape counts."""
    try:
        saved = _storage.load_json(told_path(worker))
        at = datetime.fromisoformat(saved["at"]).astimezone(UTC).isoformat()
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    texts = {name: value if isinstance(value := saved.get(name), str) else "" for name in ("status", "summary", "message", "question")}
    lists = {name: [item for item in value if isinstance(item, str)] if isinstance(value := saved.get(name), list) else [] for name in ("files", "tests", "waiver", "told")}
    return {**texts, **lists, "at": at} if texts["status"] in {DONE, BLOCKED} else {}


def _shell(argv: list[str]) -> str:
    return f"```bash\n{_wording.shell_command(argv)}\n```"


def _steps(worker: _ledger.Worker) -> list[str]:
    verify = ("implement-verify", "--planning-dir", worker.plan, "--target-dir", worker.target, "--section", worker.short)
    report = ("parallel", "report", "--planning-dir", worker.plan, "--status", "done", "--summary", "<what works now>", "--message", "<commit subject>",
              "--file", "<changed file>")
    if _checks.inspected(worker.plan, worker.short):
        return ["Make the change, and do the inspection that the section names.",
                "Report what you looked at and what you saw. Repeat `--file` for each file:\n\n" + _shell(command(*report))]
    run = _checks.checks(worker.plan, worker.short)
    pair = _actions.implementation_commands(Path(worker.plan), worker.short, target_dir=Path(worker.target))
    callers = pair["commands"].get("verify_baseline") if pair["compatibility"]["stage"] in {"activate", "baseline"} else None
    steps = ["Before you change anything, record how the callers behave now:\n\n" + _shell(callers)] if callers else []
    journeys = [_shell(command(*verify, "--journey", name, "--", *case["argv"])) for name, case in _journeys.for_section(Path(worker.plan), worker.short).items()]
    return [*steps,
            "Write the section's tests first, and record that they fail because its behavior is missing:\n\n"
            + "\n".join(_shell(command(*verify, "--", *check)) for check in run),
            "Make the change with as little code as it takes. After your last edit, record the same "
            + ("command" if len(run) == 1 else "commands") + " passing"
            + (", and the callers again with `--stage candidate` instead of `--stage baseline`" if callers else "")
            + (". Record each acceptance journey too:\n\n" + "\n".join(journeys) if journeys else "."),
            "Report. The answer holds your words against your files and recorded runs at once. Repair what it names, and report again. "
            f"Repeat `--file` and `--test` for each:\n\n{_shell(command(*report, '--test', shlex.join(run[0])))}\n\n"
            f"Where no check can fail first, add `{_red_runs.WAIVER_HELP}`."]


def text(run: _ledger.Run, worker: _ledger.Worker, unsettled: Iterable[str] = ()) -> str:
    """A worker's whole file. `unsettled` is what the coordinator found open in what it, or the one before it, left."""
    contract = _checks.section(worker.plan, worker.short)
    others = len([other for other in run.open_workers if other.section != worker.section])
    beside = f"{_wording.plural(others, 'other agent')} {'builds another one' if others == 1 else 'build others'} at the same time, each in a folder of its own. " if others else ""
    problems = list(unsettled)
    told = _collisions.said(home := worker.home(run.root), run.options.get("share", [])).share
    shared = {next((name for name in names if (home / name).exists()), names[0]): "every section may write it" for names in told.values()}
    meets = [f"- No section has these files to itself. If yours has to change one, add only the lines it needs, and leave those of others: "
             f"{'; '.join(f'`{name}` ({why})' for name, why in (shared | worker.meets).items())}."]
    return "\n".join([
        f"# Build {worker.section} of {Path(run.what).name}", "",
        f"You build one section. {beside}One coordinator checks each result against its files and recorded runs, and merges it.", "",
        *(["## Still open", "", "Work on this section has begun, and it is in your folder. Settle this first:", "", *(f"- {item}" for item in problems), ""] if problems else []),
        "## Rules", "",
        f"- Work in `{worker.worktree}` and nowhere else.",
        "- Change only these files: " + ", ".join(f"`{name}`" for name in worker.owned) + ". If your section cannot work without another one, make the "
        "smallest change there, and say why in your summary: the coordinator decides about it.",
        *(meets if shared or worker.meets else []),
        *(f"- `{name}` in your section is now `{new}`: another file has its number." for name, new in worker.renamed.items()),
        "- Start no agents. Commit and push nothing, and leave the plan as it is: the coordinator commits your files.",
        "- Nobody answers while you work. Decide what the section leaves open, and say so in your summary. Only if it cannot be built as it is "
        "written, stop and report with `--status blocked --question \"…\"`.",
        f"- You are worker {worker.number}. A check that needs a port or a database takes one of its own, such as port {PORTS + worker.number}. "
        "Stop no process that you did not start.",
        "", "## Steps", "", *(f"{number}. {step}" for number, step in enumerate(_steps(worker), 1)),
        "", "You are done once the report says that nothing is open.", "", "## Your section", "", contract.strip(), ""])


def write(run: _ledger.Run, worker: _ledger.Worker, unsettled: Iterable[str] = ()) -> Path:
    path = page(worker)
    path.parent.mkdir(parents=True, exist_ok=True)
    _storage.write_bytes(path, text(run, worker, unsettled).encode("utf-8"))
    return path


def base(run: _ledger.Run) -> Path:
    """The folder that holds a run's worktrees: beside the checkout, so that tools in it never read them as part of it."""
    root, what = Path(run.root), run.folder.name.rpartition("-")[0]
    named = run.options.get("worktrees")
    return (root / named).resolve() / what if named else root.parent / f"{root.name}-workers" / what


def renew(run: _ledger.Run, worker: _ledger.Worker, task: _choice.Task | None, guesses: Mapping[str, _collisions.Guess]) -> None:
    """Give a worker the plan as it is now, with the files that its section names there. What it recorded for the old one shows nothing any more,
    and goes."""
    more = _scope.plan_paths(Path(worker.planning), worker.home(run.root), Path(run.root))  # At the end: the others keep their places.
    _ledger.change(run, worker.section, leave_out=list(dict.fromkeys([*worker.leave_out, *more])), **(_files(run, task, guesses) if task else {}))
    _worktree.give_plan(Path(run.root), Path(worker.worktree), worker.leave_out, Path(worker.planning), Path(worker.plan))
    _begin(worker, desk(run, worker))


def _begin(worker: _ledger.Worker, place: _worktree.Desk) -> None:
    code, answer = helper("implement-setup", "--sections-dir", str(Path(worker.plan) / "sections"), "--target-dir", worker.target,
                          "--section", worker.short, "--flight", "off", folder=Path(worker.target), desk=place)
    if code:
        raise ValueError(f"its plan cannot be set up there: {answer.get('error') or answer.get('next_action')}")


def set_up_commands(run: _ledger.Run) -> list[_worktree.Install]:
    """What makes a checkout able to run the project's checks: what the user named, else the installs that this one has."""
    return [_worktree.Install(".", split) for item in run.options.get("setup") or [] if (split := _checks.words(item))] or _worktree.installs(Path(run.root))


def hand_out(run: _ledger.Run, tasks: Iterable[_choice.Task], guesses: Mapping[str, Mapping[str, _collisions.Guess]]) -> dict[str, str]:
    """Make each task a worktree that can run the checks, with its worker's file in it. Return why some got none."""
    root = Path(run.root)
    if (start := _provenance.commit_id(root, "HEAD")) is None:
        raise ValueError(f"{root} has no commit yet, and a worktree starts from one.")
    with _ledger.edit(run) as saved:
        saved.branch = _ledger.branch(root)
    installs = set_up_commands(run)
    failed: dict[str, str] = {}
    made: list[_ledger.Worker] = []
    check: list[str] = []
    for task in tasks:
        try:
            made.append(_place(run, task, root, start, guesses.get(task.name, {})))
            check = check or _worktree.quickest(task.plan.folder)
        except (OSError, ValueError) as exc:
            failed[task.name] = str(exc)

    def ready(worker: _ledger.Worker) -> str:
        place = desk(run, worker)
        try:
            _worktree.set_up(place, installs, worker.leave_out)
            if check and worker is made[0]:  # One tells for all: they are alike.
                _worktree.probe(place, Path(worker.target), check)
            _begin(worker, place)
            write(run, worker)
        except (OSError, ValueError) as exc:
            return str(exc)
        return ""

    with ThreadPoolExecutor(max_workers=4) as pool:
        for worker, why in zip(made, pool.map(ready, made), strict=True):
            if why:
                failed[worker.section] = why
                drop(run, worker)
            else:
                _ledger.change(run, worker.section, ready_at=_ledger.now())
    return failed


def _files(run: _ledger.Run, task: _choice.Task, guesses: Mapping[str, _collisions.Guess]) -> dict[str, Any]:
    """The files that a section may write: its own, under the numbers that are free now or that it was given before, and those where it meets
    others."""
    had, target = run.workers.get(task.name), task.plan.target
    taken = [path for other in run.open_workers if other is not had and other.home(run.root) == target for path in other.owned]
    renamed = _collisions.renumbered(target, task.work.owned, taken) | {old: new for old, new in (had.renamed if had else {}).items() if old in task.work.owned}
    return {"owned": [*(renamed.get(path, path) for path in task.work.owned), *(path for path, guess in guesses.items() if guess.apart)], "renamed": renamed,
            "meets": {path: guess.why for path, guess in guesses.items() if not guess.apart}}


def _place(run: _ledger.Run, task: _choice.Task, root: Path, start: str, guesses: Mapping[str, _collisions.Guess]) -> _ledger.Worker:
    planning, target = task.plan.folder, task.plan.target
    if not target.is_relative_to(root):
        raise ValueError(f"it builds in {target}, which is outside this repository")
    inside = planning.is_relative_to(root)
    folder, branch = _worktree.free(base(run) / task.name, f"nicodeen/{run.folder.name.rpartition('-')[0]}/{task.name}", root)
    copy = folder / (planning.relative_to(root) if inside else Path(_worktree.PLANS, planning.name))
    taken = {worker.number for worker in run.open_workers}
    worker = _ledger.Worker(
        task.name, str(planning), str(copy), str(folder), str(folder / target.relative_to(root)), branch, start, start,
        next(number for number in range(1, len(taken) + 2) if number not in taken), _ledger.now(), **_files(run, task, guesses),
        leave_out=_scope.plan_paths(planning, target, root) if inside else [_worktree.PLANS])
    with _ledger.edit(run) as saved:
        saved.workers[task.name] = worker  # First, so that the next command finds what a killed one has begun to make.
    try:
        _worktree.make(root, start, folder, branch)
        _worktree.give_plan(root, folder, worker.leave_out, planning, copy)
        _marker.put(folder, _marker.Mark(task.name, str(run.folder), run.root, str(page(worker))))
    except (OSError, ValueError):
        drop(run, worker)
        raise
    return worker


def drop(run: _ledger.Run, worker: _ledger.Worker, spent: dict[str, Any] | None = None) -> None:
    """Take back a hand-out that nobody has begun, or whose worktree is gone. A branch with commits stays."""
    _worktree.undo(Path(run.root), Path(worker.worktree), worker.branch, worker.start)
    _ledger.free(run, worker, spent)


def missed(run: _ledger.Run) -> tuple[list[str], list[str]]:
    """The settings and the environments that the coordinator's checkout has and the worktrees do not, though checks often need them."""
    root = Path(run.root)
    settings, environments = _worktree.missed(root, _worktree.installs(root), _ignored.included(root))
    return settings, [] if run.options.get("setup") else environments


def uncommitted(root: Path, plans: Iterable[_choice.Plan], *, untracked: bool) -> list[str]:
    """The coordinator's own changes, the plan's aside, that no commit has, so that no worktree has them either."""
    return _worktree.changed(root, {name for plan in plans for name in _scope.plan_paths(plan.folder, plan.target, root)}, untracked=untracked)
