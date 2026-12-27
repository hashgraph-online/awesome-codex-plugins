"""Process cleanup authority outside the repository's sandbox write grants.

Phase checkpoints and old project-local registries are diagnostics, never proof
that a process belongs to a run. Protected identities are immutable for a run.
This boundary protects against sandboxed writers, not unrestricted same-UID code.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any

from .state_paths import state_home


def root() -> Path:
    return Path(state_home()) / "runs"


def _key(path: str) -> str:
    return hashlib.sha256(os.path.abspath(path).encode("utf-8")).hexdigest()


def _private(directory: Path, *, create: bool) -> Path:
    home = Path(state_home())
    if create:
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = home.lstat()
    if not stat.S_ISDIR(info.st_mode) or (os.name != "nt" and (
        info.st_uid != os.getuid() or info.st_mode & 0o022
    )):
        raise OSError(f"run state home is not a trusted directory: {home}")
    component = home
    for part in directory.relative_to(home).parts:
        component /= part
        if create:
            component.mkdir(mode=0o700, exist_ok=True)
        info = component.lstat()
        if not stat.S_ISDIR(info.st_mode) or (os.name != "nt" and (
            info.st_uid != os.getuid() or info.st_mode & 0o077
        )):
            raise OSError(f"run authority directory must be owned by this user and 0700: {component}")
    return directory


def directory(phase_dir: str, *, create: bool = False) -> Path:
    return _private(root() / "phases" / _key(phase_dir), create=create)


def registry_directory(project_root: str, *, create: bool = False) -> Path:
    return _private(root() / "projects" / _key(project_root), create=create)


def refuse_write_grant(project_root: str) -> None:
    protected, project = os.path.realpath(root()), os.path.realpath(project_root)
    try:
        overlaps = os.path.commonpath([protected, project]) == project
    except ValueError:  # Different Windows drives cannot overlap.
        overlaps = False
    if overlaps:
        raise OSError("run authority is inside the repository write grant; set XDG_STATE_HOME outside the repository")


def _name(run_id: str) -> str:
    if not run_id or run_id.startswith(".") or any(c in run_id for c in ("/", "\\", "\0")):
        raise OSError("invalid protected run ID")
    return f"{run_id}.identity.json"


def publish(phase_dir: str, record: dict[str, Any], project_root: str) -> None:
    """Publish the worker identity before any provider can start."""
    refuse_write_grant(project_root)
    path = directory(phase_dir, create=True) / _name(str(record["run_id"]))
    payload = {key: record.get(key) for key in ("run_id", "pid", "pgid", "process_start_time", "detached")}
    payload["phase_dir"] = os.path.abspath(phase_dir)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
        handle.flush()
        os.fsync(handle.fileno())


def read(phase_dir: str, run_id: str) -> dict[str, Any] | None:
    """A protected identity, or no authority; never fall back to a checkpoint."""
    try:
        path = directory(phase_dir) / _name(run_id)
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                return None
            if os.name != "nt" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
                return None
            record = json.load(handle)
        if not isinstance(record, dict) or record.get("run_id") != run_id:
            return None
        if record.get("phase_dir") != os.path.abspath(phase_dir):
            return None
        return record
    except (OSError, ValueError):
        return None
