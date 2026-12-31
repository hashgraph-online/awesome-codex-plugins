"""Which issues a plan came from: the record that ties its requirements to what people wrote, read without asking GitHub."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ..core import git_files as _git_files
from ..core import storage as _storage
from . import issue_command as _issue_command

RECORD = ".zagrosi-project/issues.json"


def holder(planning_dir: Path) -> Path | None:
    """The folder whose record counts for a plan: its own, or that of the project it is a unit of."""
    if _storage.has_record(planning_dir / RECORD):
        return planning_dir
    project = planning_dir.parent
    return project if _storage.has_record(project / "project-manifest.md") and _storage.has_record(project / RECORD) else None


def load(folder: Path) -> dict[str, Any]:
    record = _storage.load_json(folder / RECORD)
    if not isinstance(record, dict) or record.get("version") != 1 or not {"target", "issues", "requirements", "changed"} <= record.keys():
        raise ValueError(f"{folder / RECORD} is damaged, or a newer version wrote it. Delete it and run `issues keep` again.")
    return record


def save(folder: Path, record: dict[str, Any], was: dict[str, Any] | None) -> None:
    """Put a record in the place of the one it was made from: while GitHub is asked, another run may write its own."""
    if (load(folder) if _storage.has_record(folder / RECORD) else None) != was:
        raise ValueError(f"{folder / RECORD} changed while GitHub was asked, so nothing was saved: run it again.")
    if record != was:
        _storage.write_json(folder / RECORD, record)


def target(folder: Path, record: dict[str, Any]) -> Path:
    """The checkout a plan is for, whose remotes say whose word counts: the one that holds the plan, or for a plan kept elsewhere the one it was tied in."""
    kept = record["target"]
    return Path(kept) if kept and os.path.isdir(kept) else _git_files.checkout(folder) or Path.cwd()


def note(planning_dir: Path) -> dict[str, Any] | None:
    """What `status` says of the issues behind a plan, and any change there that nobody has settled."""
    if (folder := holder(planning_dir)) is None:
        return None
    try:
        record = load(folder)
    except (OSError, ValueError) as exc:
        return {"changed": False, "says": [str(exc)]}
    command = _issue_command.following(target(folder, record), None, "changes", "--planning-dir", str(folder), "--pretty")
    names = ", ".join(issue["name"] for issue in record["issues"])
    if changed := record["changed"]:
        return {"changed": True, "says": [f"Changed on GitHub since this was planned from {names}:", *(f"  {row}" for row in changed["says"])], "next_command": command}
    return {"changed": False, "says": [f"Planned from {names}. Before building more: {command}"]}
