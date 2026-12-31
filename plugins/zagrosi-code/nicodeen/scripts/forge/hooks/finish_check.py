"""Hold an agent's last word until the project's own check passes.

A Stop hook runs the user's command, such as `npm test`, when files changed since the turn began; a prompt hook notes how
they were then. A failure goes back to the agent, and so does a pass that weakened the tests on the way. Each answer is
given once for the same files, so an agent that stops again without a change gets through, and the user is told what still
fails.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import signal
import sys
from collections.abc import Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass, fields
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from ..core import child_process as _child_process
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..undo import undo_save as _undo_save
from ..undo import undo_scan as _undo_scan
from ..undo import undo_store as _undo_store
from . import hook_calls as _hook_calls

# This runs at every prompt and stop, so what only a changed file needs, `integrity` and `run_counts`, loads where it is used.

SECONDS = 570  # For all commands together; the installed entry gives the hook 600.
TRIES = 3  # Failures handed back in one turn. Claude Code itself ends a turn after eight.
SHOWN, WIDE = 3000, 300  # Characters of a failing command's output, and of one line; hosts cap what a hook may say at 10,000.
DOCS = {".md", ".mdx", ".rst", ".adoc"}  # Not .txt, which also names requirements and fixtures.
IDLE = {*DOCS, ".log"}  # Files no check reads.
OURS = re.compile(rf"(?:^|/)(?:{'|'.join(map(re.escape, _policy.STATE_DIRS))})/")  # Handover notes, lessons, logs and settings.
WAITING = ("subagent", "teammate", "workflow")  # Work the session waits for; a dev server is a `shell` task.
TURNS, TURN_AGE = 50, timedelta(days=1)  # The turns noted, and for how long one that was cut short is waited for.
RIGHT = "it is right as it is, for example because no check is lost or the user asked for it, say why in your answer and stop again."
REPORTS = re.compile(r"(?:^|/)(?:coverage|htmlcov|lcov-report|\.nyc_output|playwright-report|test-results)/")
# Runs that pick their tests by what changed or failed, so that two of them can't be compared by their number of tests.
PICKS = re.compile(r"--(?:only-?changed|changed\w*|find-?related-?tests|only-?failures|last-failed|failed|lf|sw|stepwise|stale|since"
                   r"|affected|picked|testmon|rerun-failed|last-?commit|dirty)\b|(?:--filter|-F)[\s=]*\S*\[|\b(?:affected|related)\b"
                   r"|\bjest\b[^\n|;&]*\s-o\b", re.I)


def run_hook(args: argparse.Namespace, limit: int) -> int:
    """Answer one Stop event, or note the files a prompt finds. Exit 1 on an error, which hosts report without holding up the
    stop or the prompt."""
    if os.name == "posix":  # A host that gives up on the hook then ends the running check too.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        event = json.loads(_hook_calls.read_event(limit).decode("utf-8"))
        event = event if isinstance(event, dict) else {}
        _hook_calls.note(event, args.target_dir, args.host, args.hook)
        answer = begin(event, args.target_dir) if args.hook == "check-start" else respond(event, args.target_dir, tuple(args.check))
    except (OSError, ValueError) as exc:
        print(f"{_policy.PRODUCT} {args.hook} hook: {exc}", file=sys.stderr)
        return 1
    if answer:
        print(json.dumps(answer))
    return 0


@dataclass(frozen=True)
class _Project:
    """The folder a check runs in, and undo's store, which says what changed in it or in the whole repository around it."""
    folder: Path
    store: _undo_store.Store

    @property
    def key(self) -> str:
        """Undo's name for this checkout, with one for the folder in it, since another folder may have a check of its own."""
        if _storage.same_file(self.folder, self.store.root):
            return self.store.key
        return f"{self.store.key}-{hashlib.sha256(os.fsencode(os.path.relpath(self.folder, self.store.root))).hexdigest()[:8]}"

    @property
    def record(self) -> Path:
        return self.store.folder / f"check-{self.key}.json"


def _project(target: str | Path, cwd: Any = None) -> _Project:
    folder = _checkout(target, cwd)
    return _Project(folder, _undo_store.open_store(folder))


def _checkout(target: str | Path, cwd: Any) -> Path:
    """The project, or the same folder in the linked worktree the session works in."""
    root = _storage.resolve_path(target)
    if not isinstance(cwd, str) or not os.path.isdir(cwd) or _storage.resolve_path(cwd) == root:
        return root
    there, here = (_undo_store.ask_git(folder, "rev-parse", "--show-toplevel") for folder in (root, cwd))
    if not there or not here or there == here:
        return root
    shared = [os.path.realpath(os.path.join(folder, _undo_store.ask_git(folder, "rev-parse", "--git-common-dir") or "")) for folder in (root, cwd)]
    other = Path(here, _undo_store.ask_git(root, "rev-parse", "--show-prefix") or "")
    return other if shared[0] == shared[1] and other.is_dir() else root


# The turn.

def begin(event: dict[str, Any], target: str) -> None:
    """Note the files as a prompt finds them, so that the check answers for this turn's changes alone."""
    if event.get("hook_event_name") != "UserPromptSubmit":
        return
    project, session = _project(target, event.get("cwd")), _session(event)
    number = event.get("prompt_id") or event.get("turn_id")  # As Claude Code and Codex call it.
    if number and any((turn["session"], turn["number"]) == (session, number) for turn in _turns(project)):
        return  # A message sent while the turn runs, or while another hook keeps it running.
    turn = _turn(project, session)
    left = turn if turn and turn["open"] and _time(turn["since"]["at"]) > datetime.now(timezone.utc) - TURN_AGE else None
    if left and left["waiting"]:  # A background agent reports back.
        _note(project, session, {**left, "number": number, "waiting": False})
        return
    now = _present(project.store)
    # Work cut short, as by Esc, doesn't make a mere question run the check, but the next run compares with the files before it.
    turn = {"number": number, "open": True, "waiting": False, "tree": now, "since": left["since"] if left else _point(project.store, now)}
    if left and left.get("failed", {}).get("tree") == now:  # Codex hands a failure back as a prompt.
        turn["failed"] = left["failed"]
    _note(project, session, turn)


def _session(event: dict[str, Any]) -> str | None:
    return event.get("session_id") if isinstance(event.get("session_id"), str) else None


def _turns(project: _Project) -> list[dict[str, Any]]:
    """The last turn of each session in each checkout: the `tree` its prompt found, the point `since` which no check answered
    for its work, the failure handed back, and whether it is still `open` or `waiting` for background agents."""
    path = project.store.folder / "turns.json"
    return _storage.load_json(path)["turns"] if path.exists() else []


def _turn(project: _Project, session: str | None) -> dict[str, Any] | None:
    return next((turn for turn in _turns(project) if (turn["session"], turn["project"]) == (session, project.key)), None)


def _running(project: _Project, session: str | None, known: str | None) -> dict[str, Any]:
    """The turn that stops here, which began with the files the check last answered for where no prompt was noted."""
    return _turn(project, session) or {"number": None, "open": True, "waiting": False, "tree": known, "since": _point(project.store, known)}


def _note(project: _Project, session: str | None, turn: dict[str, Any]) -> None:
    def change(saved: dict[str, Any]) -> None:
        others = [old for old in saved["turns"] if (old["session"], old["project"]) != (session, project.key)]
        saved["turns"] = [*others, {**turn, "session": session, "project": project.key}][-TURNS:]

    _storage.update_json_locked(project.store.folder / "turns.json", lambda: {"version": 1, "turns": []}, change)
    _keep(project, "since", turn["since"]["tree"])


def _keep(project: _Project, name: str, tree: str | None) -> None:
    """Name noted files in undo's store, whose housekeeping drops what has no name. What it dropped before stays gone."""
    if tree:
        with suppress(_undo_store.UndoError):
            project.store.git("update-ref", f"refs/present/index-{project.key}-check-{name}", tree)


def _point(store: _undo_store.Store, tree: str | None) -> dict[str, Any]:
    return {"tree": tree, "head": _undo_save.head_commit(store) if store.in_git else None, "at": _storage.now_iso()}


def _time(at: str) -> datetime:
    return datetime.fromisoformat(at)


# The answer.

def respond(event: dict[str, Any], target: str, commands: tuple[str, ...]) -> dict[str, Any] | None:
    if not commands or event.get("hook_event_name") != "Stop":
        return None
    project, session = _project(target, event.get("cwd")), _session(event)
    tasks = event.get("background_tasks")
    if any(isinstance(task, dict) and task.get("type") in WAITING for task in (tasks if isinstance(tasks, list) else ())):
        turn = _running(project, session, _load(project, commands).get("tree"))
        _note(project, session, {**turn, "open": True, "waiting": True})
        return None
    return _decide(project, commands, session, again=bool(event.get("stop_hook_active")), forced=session == _policy.SELF_TEST_SESSION,
                   planning=event.get("permission_mode") == "plan")


def _decide(project: _Project, commands: tuple[str, ...], session: str | None, *, again: bool, forced: bool,
            planning: bool) -> dict[str, Any] | None:
    store = project.store
    record, now = _load(project, commands), _present(store)
    known = record.get("tree")
    turn = _running(project, session, known)
    began, failed = turn["tree"], turn.get("failed")
    if failed and failed["commands"] != list(commands):
        failed = None

    def answered(tree: str, **answer: Any) -> None:
        """These files have their answer, and later ones are compared with them."""
        if answer:
            _put(project, commands, {"tree": tree, **answer})
            if "tests" in answer:  # Later runs are compared with this one, also after failures.
                _keep(project, "passed", tree)
        _note(project, session, {"number": turn["number"], "open": False, "waiting": False, "tree": tree, "since": _point(store, tree)})

    # An agent that stops again and changed nothing has said why, or gave up. What the failing run wrote is no change of its own, though the
    # next run may answer otherwise for it, as after a tool that mends the files it complains about.
    wrote = _changed(store, failed["found"], failed["tree"]) or [] if failed else []
    edited = _changed(store, failed["tree"], now) if failed else None
    stuck = not forced and edited is not None and set(edited) <= set(wrote) and not _code(store, now, edited)
    if failed and stuck and not wrote:
        answered(now, **failed["answer"])
        return {"systemMessage": f"{_policy.PRODUCT}: {failed['note']}"}
    if not forced:
        if now == known and (now == began or not record.get("failing")):  # A failure this turn brought back is news to it.
            answered(now)
            return None
        # An agent that only plans may change nothing, so what changed is the user's or another session's.
        if planning or now == began or (_idle(store, began, now) if began else _committed(project, session, now)):
            if began in (None, turn["since"]["tree"]):  # Else work cut short before this turn still waits for a check.
                answered(now)
            return None
    problem, tests = _run(project.folder, commands)
    after = _present(store)
    if problem is None and not forced and turn["since"]["tree"]:
        problem = _weaker(store, commands, turn["since"], now, record.get("tests"), tests)
    if problem is None:
        # A check may write files of its own, such as snapshots; code that changed meanwhile is somebody's edit, which didn't pass.
        wrote = _changed(store, now, after)
        own = wrote is not None and not _code(store, after, wrote)
        passed = after if own else now
        answered(passed, passed=_storage.now_iso(), passed_tree=passed, failing=False, tests={"tree": passed, "ran": tests})
        if own:
            _undo_save.save(project.folder, "passed", " and ".join(commands), session)
        return None
    if problem["failing"]:  # Before any work, it is said at once, so that no later turn takes the blame.
        _put(project, commands, {"failing": True} if forced else {}, failed=now)
    count = failed["count"] + 1 if failed and again else 1
    answer = {"failing": True} if problem["failing"] else {"failing": False, "tests": {"tree": after, "ran": tests}}
    if problem.get("over") or count > TRIES or stuck:
        answered(after, **answer)
        return {"systemMessage": f"{_policy.PRODUCT}: {problem['note']}"}
    _note(project, session, {**turn, "open": True, "failed": {
        "found": now, "tree": after, "commands": list(commands), "count": count, "note": problem["note"], "answer": answer}})
    parts = [problem["says"], _before(store, record, turn, now) if problem["failing"] else "", problem["then"],
             f"This is attempt {count} of {TRIES}: stop patching and find the cause first, as {_policy.PRODUCT}'s debug skill does."
             if count == TRIES else ""]
    return {"decision": "block", "reason": "\n\n".join(part for part in parts if part)}


def _load(project: _Project, commands: tuple[str, ...]) -> dict[str, Any]:
    """The last answer for this project's files; another command starts afresh."""
    record = _storage.load_json(project.record) if project.record.exists() else None
    if isinstance(record, dict) and record.get("version") == 1 and record.get("commands") == list(commands):
        return record
    return {"version": 1, "commands": list(commands)}


def _put(project: _Project, commands: tuple[str, ...], answer: dict[str, Any], failed: str | None = None) -> None:
    """Add to the last answer, which another session may have changed since this one read it. If these very files failed now, they no longer passed."""
    with _storage.file_lock(project.record):
        record = _load(project, commands)
        if failed and (held := record.get("passed_tree")) and _idle(project.store, held, failed):
            del record["passed"], record["passed_tree"]
        elif not answer:
            return
        _storage.write_json(project.record, {**record, **answer})


def start(target: Path, commands: tuple[str, ...]) -> None:
    """Take the files as they stand at install for checked, so that only later changes count."""
    project = _project(target)
    _put(project, commands, {"tree": _present(project.store)})


def begun(target: Path) -> bool:
    """Whether the self-test's prompt was noted with the present files."""
    project = _project(target)
    turn = _turn(project, _policy.SELF_TEST_SESSION)
    return turn is not None and turn["tree"] == _present(project.store)


def failing(target: Path) -> str | None:
    """What the self-test's run said when it did not pass."""
    turn = _turn(_project(target), _policy.SELF_TEST_SESSION)
    return turn["failed"]["note"] if turn and turn.get("failed") else None


def proof(target: Path) -> dict[str, Any] | None:
    """The commands that passed on the files as they are now, and when; None when none did."""
    if (store := _undo_store.find_store(target)) is None or not (path := _Project(_storage.resolve_path(target), store).record).exists():
        return None
    record = _storage.load_json(path)
    held = record.get("passed_tree") if isinstance(record, dict) else None
    if not held or not _idle(store, held, _present(store)):
        return None
    return {"commands": record["commands"], "passed": record["passed"]}


# The files.

class _Files(_undo_store.Store):
    """Undo's store with an index of its own: these trees leave out nicodeen's files and what Git ignores, such as a cache."""

    @property
    def index(self) -> Path:
        return self.folder / f"index-{self.key}-check"


def _present(store: _undo_store.Store) -> str:
    """The project's own files as a tree, by what Git doesn't ignore."""
    files = _Files(**{field.name: getattr(store, field.name) for field in fields(store)})
    with _storage.file_lock(store.folder / f"check-{store.key}", _undo_store.LOCK_SECONDS):
        try:
            return _read(files)
        except _undo_store.UndoError as exc:
            if exc.code != "undo-git-failed" or _undo_save.CLOSED.search(str(exc)):
                raise
            files.index.unlink(missing_ok=True)  # As in undo: a file changed meanwhile, or the index lost its objects.
            return _read(files)


def _read(files: _Files) -> str:
    taken, facts = _undo_scan.scan_files(files)
    ignored = set(facts["ignored"])
    return _undo_save.files_tree(files, [name for name in taken if name not in ignored and not OURS.search(name)])


def _changed(store: _undo_store.Store, before: str, now: str) -> list[str] | None:
    """The files that differ, or None when the earlier ones are past their time."""
    if before == now:
        return []
    try:
        return _undo_store.split_names(store.git("diff-tree", "-r", "-z", "--name-only", before, now))
    except _undo_store.UndoError:
        return None


def _idle(store: _undo_store.Store, before: str, now: str) -> bool:
    names = _changed(store, before, now)
    return names is not None and all(PurePosixPath(name).suffix.lower() in IDLE for name in names)


def _committed(project: _Project, session: str | None, now: str) -> bool:
    """Whether the files are the last commit's, as in a new worktree, and the session didn't make that commit in this turn."""
    store = project.store
    made = store.in_git and _undo_store.ask_git(store.root, "rev-list", "-1", "--timestamp", "HEAD")
    if not made:
        return False
    held = set(_undo_store.split_names(store.git("ls-tree", "-r", "-z", "--name-only", now)))
    changed = [name for name in _apart(store, "HEAD") if name in held or not os.path.lexists(store.root / name)]
    return all(PurePosixPath(name).suffix.lower() in IDLE for name in changed) and all(
        int(made.split()[0]) < _time(turn["since"]["at"]).timestamp() for turn in _turns(project) if turn["session"] == session)


def _apart(store: _undo_store.Store, commit: str | None) -> set[str]:
    """The files that differ from a commit's; without one, all."""
    listings = [("ls-files", "--others", "--exclude-standard", "-z")]
    listings.append(("diff", "--no-ext-diff", "--name-only", "--no-renames", "--relative", "-z", commit, "--") if commit else ("ls-files", "-z"))
    return {name for listing in listings for name in _undo_store.split_names(_undo_store.run_git(store.root, *listing))}


def _code(store: _undo_store.Store, tree: str, names: list[str]) -> bool:
    """Whether somebody wrote code in one of these files."""
    from ..changes import integrity as _integrity
    from ..changes import whose_files

    ours = _ours(store, tree, names)
    return any(PurePosixPath(name).suffix in _integrity.CODE_SUFFIXES | whose_files.WRITTEN and ours(name) for name in names)


def _ours(store: _undo_store.Store, tree: str, names: list[str]) -> Callable[[str], bool]:
    """What tells of each of these files whether somebody wrote it here, and no tool did, by all that the tree holds."""
    from ..changes import whose_files

    def known() -> Iterator[str]:  # Listed only once the name of a folder leaves it open.
        yield from names
        yield from _undo_store.split_names(store.git("ls-tree", "-r", "-z", "--name-only", tree))

    others = whose_files.Others(known())
    return lambda name: not (name in others or whose_files.MIGRATIONS.search(name) or _made(store, name))


def _made(store: _undo_store.Store, name: str) -> bool:
    """Whether a tool wrote this file, by its folder or by the header it left."""
    from ..testing import changed_sources

    if REPORTS.search(name):
        return True
    try:
        return changed_sources.is_generated(store.root, name, None, None)
    except OSError:
        return False


# A pass that proves less.

def _weaker(store: _undo_store.Store, commands: tuple[str, ...], since: dict[str, Any], now: str, before: dict[str, Any] | None,
            tests: dict[str, int]) -> dict[str, Any] | None:
    """The problem with a pass after which the check may prove less: tests skipped, deleted or loosened, a checker silenced, or
    fewer tests than at the last pass. Tests that were merged, or an exception with a good reason, look the same, so only the
    agent can say whether anything is lost."""
    from ..changes import integrity as _integrity

    moved = _moved(store, since)
    try:
        diff = store.git("diff-tree", "-r", "-p", "--unified=1", "--inter-hunk-context=0", "--find-renames", "--src-prefix=a/",
                         "--dst-prefix=b/", "--no-ext-diff", "--no-textconv", since["tree"], now).decode("utf-8", "replace")
    except _undo_store.UndoError:  # The earlier files are past their time.
        return None
    flags = _integrity.weakened(diff, set(re.findall(r"[\w:.-]+", " ".join(commands))))
    ours = _ours(store, now, [flag["path"] for flag in flags])
    flags = [flag for flag in flags if ours(flag["path"])]
    if moved and flags:
        # The files this turn changed itself differ from the newest commit older than it.
        own = _apart(store, _undo_store.ask_git(store.root, "rev-list", "-1", "--first-parent", f"--before={since['at']}", "HEAD"))
        flags = [flag for flag in flags if flag["path"] in own]
    lines = [f"- {flag['path']}{':' + str(flag['line']) if flag['line'] else ''} ({flag['kind']}) {flag['text']}".rstrip() for flag in flags]
    lines = lines[:8] + ([f"- and {len(lines) - 8} more"] if len(lines) > 8 else [])
    if not moved:
        lines += _fewer(store, before, since["tree"], tests)
    if not lines:
        return None
    passes, listed = f"{_names(commands)} pass{'es' if len(commands) == 1 else ''}", "\n".join(lines)
    if moved:
        return {"failing": False, "note": f"{passes}, but may check less than when the turn began: {lines[0].removeprefix('- ')}",
                "says": f"{passes}, but may check less than when this turn began:\n{listed}\n\nHEAD moved from {moved} since, so some of this "
                        "may come with other commits.",
                "then": f"Put back what you weakened yourself. If you didn't, or {RIGHT}"}
    return {"failing": False, "note": f"{passes}, but the change may weaken tests: {lines[0].removeprefix('- ')}",
            "says": f"{passes}, but this change may weaken what it checks:\n{listed}",
            "then": f"Undo that and fix the code instead. If {RIGHT}"}


def _fewer(store: _undo_store.Store, before: dict[str, Any] | None, start: str, tests: dict[str, int]) -> list[str]:
    """The commands that ran fewer tests than at the last pass, unless the user's own edits since then explain it."""
    from ..changes import integrity as _integrity

    if not before:
        return []
    fewer = [(command, count, last) for command, count in tests.items() if count < (last := before["ran"].get(command, 0))]
    if not fewer or (others := _changed(store, before["tree"], start)) is None or any(
            _integrity._file_class(name) in ("test", "config") for name in others):
        return []
    return [f"- `{command}` ran {_wording.plural(count, 'test')}; when it last passed it ran {last}. Name the tests that are gone or "
            "skipped, and why." for command, count, last in fewer]


def _moved(store: _undo_store.Store, since: dict[str, Any]) -> str | None:
    """From where to where HEAD went, if by more than commits made in this turn, as another branch, a pull or a rebase moves it."""
    before = since["head"]
    now = before and _undo_save.head_commit(store)
    if not now or before == now:
        return None
    walked = _undo_store.ask_git(store.root, "rev-list", "--timestamp", "--left-right", f"{before}...{now}")
    began = _time(since["at"]).timestamp()
    if walked is not None and all(side.startswith(">") and int(stamp) >= began for stamp, side in map(str.split, walked.splitlines())):
        return None
    return f"{before[:7]} to {now[:7]}"


# The commands.

def _names(commands: tuple[str, ...]) -> str:
    return " and ".join(f"`{command}`" for command in commands)


def _run(folder: Path, commands: tuple[str, ...]) -> tuple[dict[str, Any] | None, dict[str, int]]:
    """Run the commands until one does not pass; returns what is wrong with that one, and how many tests the others ran."""
    from ..checks import run_counts as _run_counts

    left, tests = float(SECONDS), {}
    for command in commands:
        ran = _child_process.execute(_child_process.shell(command), folder, timeout=left, output_limit=_run_counts.LIMIT)
        left = max(left - ran["seconds"], 1.0)
        if ran["timed_out"]:
            return {"over": True, "failing": True, "note": f"`{command}` did not finish within {SECONDS // 60} minutes, so nothing is "
                    "proved. Install the check again with a faster command."}, tests
        whole = not (ran["stdout_truncated"] or ran["stderr_truncated"])
        counts = _run_counts.read(ran["stdout"], ran["stderr"], root=folder) if whole else None  # What is cut off may name tests that ran.
        # A command that passed and left a server running, say, has passed all the same.
        if ran["returncode"] and not (ran["returncode"] == 125 and "termination_error" in ran):
            if ran["returncode"] in (126, 127):
                said = f"`{command}` can't run here (exit {ran['returncode']})"
                return {"failing": True, "says": f"{said}, so nothing is checked.\n\n{_said(ran)}", "note": f"{said}.",
                        "then": "A program it needs is missing, which no change to the code mends. Install it if that is part of your work, as "
                                "in a new worktree; if not, say in your answer what is missing. Then stop again."}, tests
            said = f"`{command}` fails (exit {ran['returncode']})"
            failed = f": {counts['failed']} of {_wording.plural(_run_counts.executed(counts), 'test')} failed" if counts and counts["failed"] else ""
            return {"failing": True, "says": f"{said}{failed}, so this isn't finished.\n\n{_said(ran)}", "note": f"{said}{failed}.",
                    "then": "Fix the cause in the code, not in the test, unless the test still expects what the user asked to change. If it "
                            "can't be fixed here, isn't yours or should fail for now, say in your answer what fails and why, then stop again."
                    }, tests
        # npm and its like first print the command behind a script.
        behind = [line for name in ("stdout", "stderr") for line in ran[name][:SHOWN].splitlines() if line.startswith((">", "$"))]
        if PICKS.search("\n".join((command, *behind))):
            continue  # It may well find none to run.
        if empty := _run_counts.problem(counts):
            return {"failing": True, "says": f"`{command}` exits 0, but {empty}, so it proves nothing.\n\n{_said(ran)}",
                    "note": f"`{command}` proves nothing: {empty}.",
                    "then": "Find why no test ran. If the command itself is wrong, tell the user which one to install instead, then stop again."}, tests
        if counts:
            tests[command] = _run_counts.executed(counts)
    return None, tests


def _said(ran: dict[str, Any]) -> str:
    """The end of a command's output. Each stream has a share, so that the warnings on one don't push out the error on the
    other, and a long line loses its middle, not its place."""
    from ..core.redaction import redact

    def cut(line: str, width: int) -> str:
        return line if len(line) <= width else f"{line[:width * 2 // 3]} … {line[-width // 3:]}"

    # Of a progress bar, which returns to the start of its line, only the last state counts.
    ends = [[line.rstrip("\r").rpartition("\r")[2] for line in ran[name].rstrip().split("\n")] for name in ("stdout", "stderr")]
    sizes = [[min(len(line), WIDE + 3) + 1 for line in lines] for lines in ends]
    parts = []
    for name, lines, size, other in zip(("stdout", "stderr"), ends, sizes, reversed(sizes)):
        room, first = max(SHOWN // 2, SHOWN - sum(other)), len(lines)
        while first and size[first - 1] <= room:
            first -= 1
            room -= size[first]
        # A secret is whole in what is redacted, though not in what is shown.
        shown = redact("\n".join(cut(line, 20 * WIDE) for line in lines[first:]), cut=bool(first) or ran[f"{name}_truncated"])
        parts.append("…\n" * bool(first) + "\n".join(cut(line, WIDE) for line in shown.split("\n")))
    return "\n".join(part for part in parts if part.strip())


def _before(store: _undo_store.Store, record: dict[str, Any], turn: dict[str, Any], now: str) -> str:
    """How the check stood before this turn, and the files that changed since, which the user or another session may have edited."""
    said, start, since = [], turn["tree"], turn["since"]["tree"]
    if record.get("failing"):
        said.append("It also failed when it last ran, before this change, so part of this may not be yours.")
    elif passed := record.get("passed"):
        also = start and record["tree"] != start and not _idle(store, record["tree"], start)
        said.append(f"It passed at {_time(passed).astimezone():%Y-%m-%d %H:%M}" + (
            "; files also changed between that and this turn, so part of this may not be yours." if also else ", before this change."))
    if names := since and _changed(store, since, now):
        more = f" and {len(names) - 8} more" if len(names) > 8 else ""
        said.append(f"Changed since {'this turn began' if turn['number'] and since == start else 'the last check'}: "
                    f"{', '.join(names[:8])}{more}. Leave alone what you didn't change yourself.")
    return " ".join(said)
