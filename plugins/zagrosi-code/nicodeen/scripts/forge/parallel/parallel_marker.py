"""Tell what a checkout has to do with a parallel build: whether it was made for a worker, and which sections agents hold.

Hooks, the team guard and `status` ask this on every call, so the answer takes no Git command and loads nothing of the build.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
from typing import Any, NamedTuple

from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command

BUILDS, LEDGER = "nicodeen-parallel", "run.json"  # In the Git folder that all worktrees share: a folder for each build, with its ledger.
# Beside the ledger: the command that builds until everything is in holds the first one as long as it lives, and any command the second one while
# it changes something.
BUILDER, LOCK = "builder.lock", "coordinator.lock"
FILE = "nicodeen-worker.json"  # In a worker's own Git folder: it is never committed, and it goes when the worktree does.


class Mark(NamedTuple):
    """Whose worktree it is."""
    section: str
    run: str  # The folder of the build's ledger.
    root: str  # The coordinator's checkout.
    page: str  # What its worker reads.


def place(what: Path) -> str:
    """The name of a build's folder: short, as Windows limits a path, and one for each plan or project."""
    name = re.sub(r"[^\w.-]+", "-", what.name).strip("-.")[:32] or "plan"
    return f"{name}-{hashlib.sha256(str(what).encode()).hexdigest()[:8]}"


def git_folder(folder: Path) -> Path | None:
    """The Git folder of the checkout that a folder is in, which is a linked worktree's own."""
    for place in (folder, *folder.parents):
        link = place / ".git"
        if link.is_file():
            return place / link.read_text(encoding="utf-8").removeprefix("gitdir:").strip()
        if link.exists():
            return link
    return None


def read(folder: Path) -> Mark | None:
    """The mark of the checkout that a folder is in, or None for one that is no worker's."""
    try:
        if (place := git_folder(folder)) and (place / FILE).is_file():
            return Mark(**_storage.load_json(place / FILE))
    except (OSError, TypeError, ValueError):
        pass  # What cannot be read marks nothing: the checks that follow name what is wrong with the checkout.
    return None


def put(worktree: Path, mark: Mark) -> None:
    place = git_folder(worktree)
    if place is None or not (place / "commondir").is_file():
        raise ValueError(f"{worktree} is no worktree")
    _storage.write_json(place / FILE, mark._asdict())


def clear(worktree: Path) -> None:
    """Make a worker's worktree one like any other."""
    if place := git_folder(worktree):
        (place / FILE).unlink(missing_ok=True)


def locked(path: Path) -> bool:
    """Whether a program that still lives holds a lock. This writes nothing, as the sandbox of a host keeps its commands from writing there."""
    try:
        handle = path.open("rb")
    except FileNotFoundError:
        return False
    with handle:
        try:
            _storage._lock_first_byte(handle.fileno())
        except OSError as exc:
            if exc.errno in _storage._LOCK_BUSY:
                return True
            raise
        _storage._lock_first_byte(handle.fileno(), release=True)
    return False


def busy(build: Path) -> bool:
    """Whether a command works on a build now."""
    return locked(build / BUILDER) or locked(build / LOCK)


def held(planning: Path, target: str = "") -> dict[str, Any]:
    """What `status` says of a plan or project while agents hold sections of it: to go on with them, not to build one here too.

    It is empty in any checkout but the one that coordinates them, whose plan the ledger names by its path. A plan that lies outside
    the repository is found by the folder that it builds in, or the one that somebody asks from. A worker is told its own section."""
    if mark := read(Path(target or planning)):
        return {"with_agents": [mark.section], "next_section": None, "resume": None, "next_command": None,
                "next_action": f"build {mark.section} and nothing else in this worktree, as {mark.page} says"}
    here = _storage.resolve_path(planning)
    try:
        for own in dict.fromkeys(git_folder(folder) for folder in (Path(target or planning), Path.cwd())):
            shared = own / (own / "commondir").read_text(encoding="utf-8").strip() if own and (own / "commondir").is_file() else own
            for path in [shared / BUILDS / place(what) / LEDGER for what in (here, here.parent)] if shared else []:
                if path.is_file() and (found := _held(path, here)):
                    return found
    except (OSError, ValueError):
        pass  # As in `read`: whoever asks says what is wrong with a folder that nobody can look into.
    return {}


def _held(path: Path, here: Path) -> dict[str, Any]:
    """What the ledger of a plan, or of its project, says of it."""
    try:
        run = _storage.load_json(path)
        names = [name for name, worker in run["workers"].items() if not worker["recorded_at"] and Path(worker["worktree"]).is_dir()
                 and str(here) in (run["what"], worker["planning"])]
        project = (Path(run["what"]) / "project-manifest.md").is_file()
        flags = ["--project-dir" if project else "--planning-dir", run["what"], *([] if project and not run["options"].get("target_dir") else ["--target-dir", run["target"]])]
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        return {"next_action": f"restore {path}, the ledger of this plan's parallel build, which is damaged: {exc}. The agents' work is safe: "
                               "git worktree list names each one's folder"}
    try:
        at_work = busy(path.parent)
    except OSError:  # Whether a command works on it or not, agents hold these sections.
        at_work = False
    return {"with_agents": names, "command_at_work": at_work, "next_section": None, "resume": None,
            "next_action": f"see how the parallel build stands: agents hold {', '.join(names)}. Build, commit and record nothing here meanwhile",
            "next_command": _wording.shell_command(command("parallel", "status", *flags))} if names else {}


def unfinished(planning: Path, held: dict[str, Any]) -> str | None:
    """Why whoever coordinates should not stop, or None while a command works on the build, whose end they wait for."""
    return None if held.get("command_at_work") else (
        f"{_policy.PRODUCT} run {planning} is not finished. If its agents are at work and nothing waits for you, end again. "
        f"Else {held['next_action']}. {held.get('next_command', '')}".strip())
