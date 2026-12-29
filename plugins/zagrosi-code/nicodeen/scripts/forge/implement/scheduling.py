"""Which section comes next: `next-section` and `section-estimates`, and whether two of them write the same file."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import argparse
import os

from ..checks import mutable_inputs as _mutable_inputs
from ..core import models as _models
from ..core import output as _output
from ..core import storage as _storage
from ..plan import sections as _sections
from . import actions as _actions
from . import readiness as _readiness
from . import resume as _resume


def section_estimates(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    progress = _sections.check_section_progress(planning_dir)
    if progress["state"] in {"invalid_index", "no_index"}:
        return _output.print_json({"success": False, "section_progress": progress}, 1)
    deps = _sections.dependency_graph(planning_dir, progress)
    estimates = [
        _sections.section_metrics(section, planning_dir / "sections" / f"{section}.md", deps)
        for section in progress["sections"]
        if (planning_dir / "sections" / f"{section}.md").exists()
    ]
    return _output.print_json(
        {
            "success": True,
            "planning_dir": str(planning_dir),
            "section_progress": progress,
            "estimates": estimates,
        }
    )


def next_section(args: argparse.Namespace) -> int:
    if getattr(args, "implementation_root", None):
        from ..detached import detached_progress as _detached_progress

        return _detached_progress.detached_next_section(args)
    planning_dir = _storage.resolve_path(args.planning_dir)
    from ..checks import compatibility
    from ..parallel import parallel_marker
    from . import direct, state_first
    from .usage import with_usage

    try:
        # Direct and state-first plans resume from their status, usage lines included.
        if direct.active(planning_dir):
            return _output.print_json(with_usage(direct.status_payload(planning_dir), planning_dir))
        if state_first.active(planning_dir):
            return _output.print_json(with_usage(state_first.status_payload(planning_dir), planning_dir))
        compatibility.progress_events(planning_dir)  # Unreadable progress fails here: it may name disputed sections.
        target = _mutable_inputs.target_directory(planning_dir, getattr(args, "target_dir", None))
        if held := parallel_marker.held(planning_dir, str(target)):
            return _output.print_json({"success": True, "planning_dir": str(planning_dir), **held})
        profile = _actions.implementation_profile(planning_dir, getattr(args, "profile", None))
        readiness = _readiness.mutable_admitted_readiness(planning_dir, target_dir=target, profile=profile)
        payload = {"planning_dir": str(planning_dir), **readiness}
        payload["success"] = readiness["success"] and bool(readiness["next_section"] or not readiness["remaining_sections"])
        if payload["success"] and readiness["next_section"]:
            payload.update(_resume.section_entry(planning_dir, readiness["next_section"], target_dir=target,
                                                profile=profile, max_words=getattr(args, "max_words", 2000)))
        elif payload["success"]:
            payload.update(_actions.implementation_commands(planning_dir, target_dir=target, profile=profile))
        else:
            payload["next_action"] = ("repair planning admission findings before implementation"
                                      if not readiness["admission"]["success"] else "resolve blocked section dependencies")
    except _models.PlanningDepthError:
        raise
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "planning_dir": str(planning_dir), "error": str(exc)}, 1)
    return _output.print_json(payload, 0 if payload["success"] else 1)


def path_keys(target: Path, names: Iterable[str]) -> set[str | tuple[int, int]]:
    """Treat linked names for an existing file as the same owner."""
    keys: set[str | tuple[int, int]] = set()
    for name in names:
        path = target / name
        # Plans can move to case-insensitive filesystems before these files exist.
        keys.add(os.path.normcase(os.path.realpath(path)).casefold())
        try:
            info = path.stat()
            if info.st_ino:
                keys.add((info.st_dev, info.st_ino))
        except OSError:
            pass  # Uncreated files still reserve their normalized absolute paths.
    return keys


def ownership_overlaps(left: set, right: set) -> bool:
    return bool(left.intersection(right)) or any(
        a.startswith(b + os.sep) or b.startswith(a + os.sep)
        for a in left if isinstance(a, str) for b in right if isinstance(b, str)
    )
