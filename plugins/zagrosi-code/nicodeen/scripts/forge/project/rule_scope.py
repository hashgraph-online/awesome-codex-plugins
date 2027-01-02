"""What the rules are matched with: the files a plan or its change touches, and the words beside them."""

from __future__ import annotations

import argparse
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from ..core import markdown_layout as _markdown_layout
from ..core import output as _output
from ..core import storage as _storage
from . import lessons as _lessons
from . import rule_sources as _rule_sources

if TYPE_CHECKING:
    from ..changes.integrity import FileChange

FALLBACK = ("The change cannot be read without a recorded base and a Git work tree, so rules are selected for the "
            "plan's owned files.")


class RuleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class Scope:
    """The touched files, those of them that are folders, the words beside them, and what quotes are checked
    against."""
    touched: list[str]
    context: str
    base: str | None = None
    changes: list[FileChange] | None = None
    sections: list[Path] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    folders: set[str] = field(default_factory=set)


def resolved_path(path: Path, value: str, code: str = "rules-path-outside") -> Path:
    """`path` with its links followed, refused under `code` when one loops or the system cannot look it up."""
    try:
        return _storage.resolve_path(path)
    except OSError as exc:
        raise RuleError(code, f"{value} cannot be resolved: {exc}") from exc


def path_inside(target_dir: Path, value: str) -> str:
    """A touched path relative to the target; refused when it leaves the target, by name or through a linked folder.
    A linked file stays a path of its own."""
    candidates = [Path(os.path.normpath(target_dir / value))]
    if Path(value).is_absolute():
        candidates.append(resolved_path(Path(value), value))
    for candidate in candidates:
        if candidate != target_dir and candidate.is_relative_to(target_dir):
            if not resolved_path(candidate.parent, value).is_relative_to(target_dir):
                raise RuleError("rules-path-outside", f"{value} leads outside the target {target_dir} through a link.")
            return candidate.relative_to(target_dir).as_posix()
    raise RuleError("rules-path-outside", f"{value} is not a path inside the target {target_dir}.")


def _sections(planning_dir: Path) -> list[Path]:
    from ..plan import sections as _section_index

    progress = _section_index.check_section_progress(planning_dir)
    if not progress.get("sections"):
        detail = "; ".join(progress.get("errors", [])) or "sections/index.md is missing or lists no section"
        raise RuleError("rules-no-plan", f"{planning_dir} has no valid section index: {detail}.")
    return [path for name in progress["sections"] if (path := planning_dir / "sections" / f"{name}.md").is_file()]


def _owned(sections: list[Path]) -> set[str]:
    from ..plan import ownership as _ownership

    return {path for section in sections
            for path in _ownership.extract_section_owned_paths(_storage.read_text(section))}


def _titles(sections: list[Path]) -> str:
    """Each section's first `#` heading outside comments and fenced code, else its file name."""
    titles = []
    for section in sections:
        lines, _ = _rule_sources.visible_lines(section.name, _storage.read_text(section))
        titles.append(next((heading[1] for line in lines if (heading := _markdown_layout.atx_heading(line))
                            and heading[0] == 1 and heading[1]), section.stem))
    return "\n".join(titles)


def _change(planning_dir: Path, target_dir: Path) -> tuple[str, list[FileChange], str | None] | str:
    """The scan's base, the change and a warning on what is not the branch's own in it; without a recorded base or a Git work
    tree, the warning that owned files stand in for it."""
    from ..changes import integrity as _integrity

    try:
        change = _integrity.current_change(planning_dir, target_dir, _rule_sources.MAX_BYTES)
    except _integrity.IntegrityError as exc:
        if exc.code != "integrity-no-git":
            raise RuleError(exc.code, str(exc)) from exc
        return f"{FALLBACK} {exc}"
    return FALLBACK if change is None else change


def scope(planning_dir: Path | None, target_dir: Path, stage: str | None, text: str,
          touched: Iterable[str] = ()) -> Scope:
    """Touched files: those given, plus with a planning directory every section's owned files (plan) or the change
    (finish); the words beside them: `text` plus the section titles."""
    found = {path_inside(target_dir, value) for value in touched}
    result = Scope([], text)
    if planning_dir is not None:
        result.sections = _sections(planning_dir)
        result.context = f"{text}\n{_titles(result.sections)}"
        change = _change(planning_dir, target_dir) if stage == "finish" else None
        if isinstance(change, tuple):
            from ..changes.integrity import outside
            from ..checks.mutable_inputs import covered, plan_scope

            root = target_dir.resolve()
            plan = plan_scope(planning_dir.resolve(), root)

            def uncounted(path: str) -> bool:
                # Learn may write lessons after the check, as receipts allow, and a plan at the target root keeps
                # its own files beside the code; neither is part of the change.
                return _lessons.is_lesson_path(path) or covered(root / path, plan)

            # A nested repository's commit has no line of its own to quote.
            result.base, result.changes = change[0], [kept for item in change[1] if not item.gitlink
                                                      and (kept := outside(item, uncounted)) is not None]
            found.update(path for item in result.changes for path in (item.path, item.old_path) if path)
            result.warnings += filter(None, change[2:])
        else:
            found.update(_owned(result.sections))
            if change is not None:
                result.warnings.append(change)
    result.folders = {path for path in found if _is_folder(target_dir / path)}
    if result.folders:
        result.warnings.append("Rules match files, so these folders select each rule whose paths could match a file "
                               "under them, unless an exclude covers the whole folder: "
                               f"{', '.join(sorted(result.folders))}; name the files under them with --touched.")
    result.touched = sorted(found)
    return result


def _is_folder(path: Path) -> bool:
    """Whether a path is a folder; one that cannot be checked is not, as Python 3.14 and later answer too."""
    try:
        return path.is_dir()
    except OSError:
        return False


def target_folder(args: argparse.Namespace, planning_dir: Path | None) -> Path:
    """`--target-dir`, else the plan's target with a planning directory, else the current directory."""
    from ..checks.mutable_inputs import target_directory

    if args.target_dir or planning_dir is None:
        given = args.target_dir or "."
        try:
            target_dir = _storage.resolve_path(given)
        except PermissionError as exc:
            raise RuleError("rules-bad-arguments", f"The target {given} is not a folder.") from exc
        except OSError as exc:
            raise RuleError("rules-bad-arguments", f"The target {given} cannot be resolved: {exc}") from exc
    else:
        try:
            target_dir = target_directory(planning_dir)
        except (OSError, ValueError) as exc:
            raise RuleError("rules-bad-config", f"The plan's implementation config cannot be read: {exc}") from exc
    if not _is_folder(target_dir):
        raise RuleError("rules-bad-arguments", f"The target {target_dir} is not a folder.")
    try:
        return _storage.listed(target_dir)
    except OSError as exc:
        raise RuleError("rules-bad-arguments", f"The target {target_dir} cannot be read: {exc.strerror}.") from exc


def refusal(exc: RuleError) -> int:
    return _output.print_json({"success": False, "error_code": exc.code, "error": str(exc)}, 1)
