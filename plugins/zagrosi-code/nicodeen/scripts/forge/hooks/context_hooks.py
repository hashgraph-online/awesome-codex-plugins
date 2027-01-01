"""Answer the hooks that read a run: permission, compact, scope and the Stop gate."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from ..core import answer_time as _answer_time
from ..core import policy as _policy
from ..core import storage as _storage
from . import hook_calls as _hook_calls
from .helper_allowlist import allows
from .hook_table import HOOKS, INPUT_LIMIT
from .resume_brief import brief_text, run_view, scope_line, status_command
from .stop_gate import stop_check


def answer(hook: str, event: dict[str, Any], planning: Path | None) -> dict[str, Any] | None:
    """The host JSON for one event, or None for no decision and no context."""
    name = HOOKS[hook][0]
    if event.get("hook_event_name") != name:
        return None
    if hook == "permission":
        tool_input = event.get("tool_input")
        command = tool_input.get("command") if isinstance(tool_input, dict) else None
        allowed = event.get("tool_name") == "Bash" and isinstance(command, str) and allows(command)
        return {"hookSpecificOutput": {"hookEventName": name, "decision": {"behavior": "allow"}}} if allowed else None
    from ..parallel import parallel_marker

    if planning is None or (hook == "compact" and event.get("source") != "compact") or parallel_marker.read(Path.cwd()):
        return None  # A parallel worker has its own page: the run is its coordinator's.
    if hook == "stop":
        if event.get("stop_hook_active"):
            return None
        try:
            reason, note = stop_check(_storage.absolute_path_no_follow(planning))
        except Exception as exc:  # Fail closed, as the guard does: a record it cannot read may name unfinished work.
            reason, note = _unchecked(planning, str(exc) or type(exc).__name__), None
        if late := _answer_time.over():  # It may have found no more than a project that was not read yet.
            reason, note = _unchecked(planning, f"{late}. See what is left: {status_command(planning)}"), None
        if reason:
            return {"decision": "block", "reason": f"{reason} {note}" if note else reason}
        return {"systemMessage": note} if note else None  # A warning both hosts show; the stop goes ahead.
    # The scope line, given at each prompt, shows no next action, so it need not read the project for one.
    view = run_view(_storage.absolute_path_no_follow(planning), check_fresh=hook == "compact")
    if view and hook == "compact" and (late := _answer_time.over()):
        view["next_action"] = f"{late}, so run {status_command(view['planning_dir'])}"
    text = (brief_text(view) if hook == "compact" else scope_line(view)) if view else None
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}} if text else None


def _unchecked(planning: Path, cause: str) -> str:
    return f"{_policy.PRODUCT} cannot check whether run {planning} is finished: {cause}"


def answer_event(args: argparse.Namespace) -> int:
    """Exit 1 on an error, which both hosts report without blocking; never exit 2, which can block."""
    try:
        event = json.loads(_hook_calls.read_event(INPUT_LIMIT).decode("utf-8"))
        if not isinstance(event, dict):
            raise ValueError("the hook input is not a JSON object")
        with _answer_time.answer_within(HOOKS[args.hook][3] - 10):  # Before the host's own limit, after which an answer reaches nobody.
            result = answer(args.hook, event, Path(args.planning_dir) if args.planning_dir else None)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"{_policy.PRODUCT} {args.hook} hook: {exc}", file=sys.stderr)
        return 1
    if result is not None:
        print(json.dumps(result))
    return 0
