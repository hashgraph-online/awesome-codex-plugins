"""Remember which host sessions worked on a plan, so that `usage` can find their transcripts later."""

from __future__ import annotations

import errno
import os
import re
import sys
from pathlib import Path
from typing import Any

from ..core import storage as _storage
from ..core.policy import PLAN_CONFIGS
from ..install import hosts as _hosts

# Session links live in the Git common dir, shared by a clone's worktrees and never committed. Where `.git` refuses
# writes, as in Codex's sandbox, they live in a folder of the plan that tells Git to ignore it.
STORE = "nicodeen-usage.json"
LOCAL = Path("implementation/verification/usage")
PLAN_FILES = (*PLAN_CONFIGS, "sections/index.md", "status.json")  # Any of them makes a directory a plan to link.
SESSION_VARIABLES = {"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID"}
SESSION_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
# Commands that act on a plan; viewers such as `status` never link their session.
LINKING = frozenset({("plan.plan_setup", "plan_setup"), ("implement.implement_setup", "implement_setup"),
                     ("implement.progress", "implement_progress"), ("checks.implement_verify", "implement_verify"),
                     ("implement.record_section", "record_section"), ("implement.direct_stages", "run"),
                     ("plan.flights", "postflight")})
LINK_WAIT_SECONDS = 2.0
# Transcripts and plan records are data this code does not control: a shape they should not have becomes a
# note, never a failure of the command that shows the lines.
# Python 3.11 to 3.13 raise RecursionError for JSON nested too deep.
DATA_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError)


def host_session() -> tuple[str, str] | None:
    """The host and session ID running this command, when a supported host names a well-formed one."""
    host = _hosts.detect_host()
    session = os.environ.get(SESSION_VARIABLES[host], "") if host in SESSION_VARIABLES else ""
    return (host, session) if SESSION_RE.fullmatch(session) else None


def link(args: Any) -> None:
    """Remember which host session ran a plan command, so its transcript can be found later."""
    if tuple(args.handler) not in LINKING or getattr(args, "implementation_root", None):
        return
    if args.handler[1] == "postflight" and getattr(args, "phase", None) != "implement":
        return
    from ..team.command_guard import planning_from_args

    try:
        if (planning := planning_from_args(args)) is not None:
            target = getattr(args, "target_dir", None)
            link_plan(planning, _storage.resolve_path(target) if target else None)
    except DATA_ERRORS as exc:
        print(f"nicodeen: usage link skipped: {exc}", file=sys.stderr)


def link_plan(planning: Path, target: Path | None) -> None:
    """Add this host session to a plan's links; a session already linked writes nothing."""
    current = host_session()
    if current is None or not any((planning / name).is_file() for name in PLAN_FILES):
        return
    store = link_store(planning, target)
    if store is None or current in linked_sessions(planning, store):
        return
    try:
        _add(store, planning, current)
    except OSError as exc:
        # Only a `.git` that refuses writes moves the link; any other failure is reported.
        if not (isinstance(exc, PermissionError) or exc.errno == errno.EROFS) or store.is_dir():
            raise
        local = planning / LOCAL
        local.mkdir(parents=True, exist_ok=True)
        if not (ignore := local / ".gitignore").is_file():
            ignore.write_text("*\n", encoding="utf-8")  # Ignores the whole folder, this file included.
        _add(local / STORE, planning, current)


def git_common_dir(folder: Path | None) -> Path | None:
    """The Git common dir holding the folder, read with repository variables dropped; None outside Git."""
    if folder is None or not folder.is_dir():
        return None
    from ..changes.provenance import git_bytes  # Drops GIT_DIR and the like, which name another repository; pipes only.

    # No --path-format: Git before 2.31 would echo it. A relative answer is relative to the folder.
    output = git_bytes(folder, "rev-parse", "--git-common-dir", check=False)
    if output is None:
        return None  # Outside Git.
    # Git ends the path with one LF; os.fsdecode keeps bytes no encoding names, so the path opens again.
    path = output.removesuffix(b"\n")
    if not path or not (common := (folder / os.fsdecode(path)).resolve()).is_dir():
        raise ValueError("Git named no Git directory that opens as a folder")
    return common


def plan_target(planning: Path) -> Path:
    """The target a plan's records name; before implementation, the current directory."""
    from . import direct, state_first
    from ..checks import mutable_inputs

    mode = plan_mode(planning)
    if mode == "plan":
        return mutable_inputs.target_directory(planning)
    return state_first.target_dir(planning, direct.load(planning) if mode == "direct" else state_first.load_status(planning))


def link_store(planning: Path, target: Path | None) -> Path | None:
    """The link store in the Git common dir of the plan, else of its target; None outside Git."""
    common = git_common_dir(planning) or git_common_dir(target if target is not None else plan_target(planning))
    return common / STORE if common else None


def _add(store: Path, planning: Path, current: tuple[str, str]) -> None:
    def add(saved: Any) -> None:
        plans = saved.setdefault("plans", {}) if isinstance(saved, dict) else None
        rows = plans.setdefault(str(planning.resolve()), []) if isinstance(plans, dict) else None
        if not isinstance(rows, list):
            raise ValueError(f"{store.name} must map each plan to a list of sessions")
        if not any(isinstance(row, dict) and (row.get("host"), row.get("session")) == current for row in rows):
            rows.append({"host": current[0], "session": current[1], "linked_at": _storage.now_iso()})

    _storage.update_json_locked(store, lambda: {"version": 1, "plans": {}}, add, timeout_seconds=LINK_WAIT_SECONDS)


def linked_sessions(planning: Path, store: Path | None) -> list[tuple[str, str]]:
    """Sessions linked to this plan, in the Git common dir and in the plan's own ignored folder."""
    key = str(planning.resolve())
    links: list[tuple[str, str]] = []
    for path in (store, planning / LOCAL / STORE):
        saved = _storage.load_json(path) if path is not None and path.exists() else {}
        plans = saved.get("plans") if isinstance(saved, dict) else None
        rows = plans.get(key) if isinstance(plans, dict) else None
        for row in rows if isinstance(rows, list) else ():
            pair = (row.get("host"), row.get("session")) if isinstance(row, dict) else (None, None)
            if pair[0] in SESSION_VARIABLES and isinstance(pair[1], str) and SESSION_RE.fullmatch(pair[1]) and pair not in links:
                links.append(pair)
    return links


def plan_mode(planning: Path) -> str:
    from . import direct, state_first

    return "direct" if direct.active(planning) else "state-first" if state_first.active(planning) else "plan"
