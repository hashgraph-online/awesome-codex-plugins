"""Save a state for undo when a build starts and after each section it records."""

from __future__ import annotations

import sys
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage

# The commands that start a build and record a section of it, by their handlers.
BUILDS = frozenset({("implement.implement_setup", "implement_setup"), ("implement.record_section", "record_section")})


def mark(args: Any) -> None:
    """Save the state a build reaches at its start and after each recorded section, so that one section can be undone."""
    if tuple(args.handler) not in BUILDS or getattr(args, "implementation_root", None):
        return
    from ..checks import mutable_inputs
    from ..implement import state
    from .undo_pick import current_session
    from .undo_save import save
    from .undo_store import locate_store

    try:
        planning = _storage.resolve_path(args.sections_dir).parent
        if args.target_dir is None and not state.load_implementation_config(planning).get("target_dir"):
            return  # Setup, which notes the project that a plan builds, never ran, and the current folder may be another.
        target = mutable_inputs.target_directory(planning, args.target_dir)
        if args.handler[1] == "record_section":
            label = f"after {args.section}"
        elif state.load_implementation_state(planning).get("completed_sections"):
            return
        else:
            label = f"before the build of {planning.name}"
        store = locate_store(target)
        if store.in_git or store.log.exists():  # Else it would make a folder in the project, unasked.
            save(target, "section", label, current_session())
    except (OSError, ValueError) as exc:
        print(f"{_policy.PRODUCT}: this state was not saved for undo: {exc}", file=sys.stderr)
