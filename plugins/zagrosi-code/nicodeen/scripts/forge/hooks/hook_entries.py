"""Render nicodeen's hook entries for Claude Code and Codex, and swap them in the settings without touching the user's own."""

from __future__ import annotations

import json
import os
import re
import shlex
from collections import Counter
from collections.abc import Collection
from pathlib import Path
from typing import Any

from ..core import command_args as _command_args
from ..core import policy as _policy
from ..core import wording as _wording
from .hook_launcher import LAUNCHER, entry_helper
from .hook_settings import hook_name, installed_entries
from .hook_table import BRIEF_SESSION_LIMIT, HOOKS, PROJECT, HookError

_SLOT = object()  # Where a replaced kind's first group stood in its event, until a fresh group of that kind takes it.


def swap_entries(document: dict[str, Any], kinds: Collection[str],
                 fresh: Collection[tuple[str, str, dict[str, Any]]] = ()) -> dict[str, Any]:
    """The document without nicodeen's entries of `kinds`, Forge-era ones included, and the groups and events they
    emptied, plus each fresh `(event, kind, group)` where the first group holding that kind in its event stood, or
    last in its event when none did. Every other group and event keeps its place, so reinstalling unchanged entries
    leaves the file as it was."""
    if "hooks" not in document and not fresh:
        return document
    original = document.get("hooks", {})
    hooks: dict[str, list[Any]] = {}
    slots: dict[tuple[str, str], int] = {}
    for event, groups in original.items():
        kept: list[Any] = []
        for group in groups:
            handlers = group.get("hooks") if isinstance(group, dict) else None
            names = [hook_name(handler) for handler in handlers] if isinstance(handlers, list) else []
            for name in dict.fromkeys(name for name in names if name in kinds):
                if (event, name) not in slots:
                    slots[event, name] = len(kept)
                    kept.append(_SLOT)
            others = [handler for handler, name in zip(handlers, names) if name not in kinds] if names else []
            if len(others) == len(names):
                kept.append(group)
            elif others:
                kept.append({**group, "hooks": others})
        hooks[event] = kept
    for event, kind, group in fresh:
        if (spot := slots.pop((event, kind), None)) is not None:
            hooks[event][spot] = group
        else:
            hooks.setdefault(event, []).append(group)
    left = {event: [group for group in groups if group is not _SLOT] for event, groups in hooks.items()}
    hooks = {event: groups for event, groups in left.items() if groups or not original.get(event)}
    if hooks or not original:
        return {**document, "hooks": hooks}
    return {key: value for key, value in document.items() if key != "hooks"}


def entry_counts(document: dict[str, Any], kinds: Collection[str]) -> Counter[str]:
    """How often each entry of `kinds` appears in the document, by its event, matcher and handler."""
    return Counter(json.dumps(entry[:3], sort_keys=True) for entry in installed_entries(document) if entry[3] in kinds)


def hook_argv(hook: str, where: Path, host: str | None = None, session_limit: int = BRIEF_SESSION_LIMIT,
              checks: Collection[str] = ()) -> list[str]:
    """The installed command: `where` is the run a context hook reads, or the project the guard or brief reads for
    `host`. Those name no run, so installing context hooks for another run keeps them, and Codex's trust in them."""
    argv = [_command_args.INTERPRETER, "-I", "-c", LAUNCHER, entry_helper(), "hooks", "run", hook]
    if hook in PROJECT:
        argv += ["--host", str(host), "--target-dir", str(where)]
        return [*argv, *(["--session-limit", str(session_limit)] if hook == "brief" else []),
                *(word for check in checks if hook == "check" for word in ("--check", check))]
    return argv if hook == "permission" else [*argv, "--planning-dir", str(where)]


def _cmd_line(argv: list[str]) -> str:
    """The Codex command of the hooks that read the project on Windows, where Codex runs it through `cmd /C`: each
    argument but plain words is double-quoted, so `&`, `|`, `<`, `>`, `^` and parentheses in paths stay literal. cmd
    has no quoting for `"`, `%` or, with delayed expansion on, `!`, so paths holding any of them are refused."""
    if unquotable := next((arg for arg in argv if set(arg) & set('"%!')), None):
        raise HookError("unquotable-path", f"{unquotable} holds \", % or !, which cmd /C cannot pass to a project "
                        f"hook unchanged; move the project or {_policy.PRODUCT} to a path without them, or put a check "
                        "in a script and pass its name.")
    return " ".join(arg if re.fullmatch(r"[\w.-]+", arg) else '"' + re.sub(r"(\\+)$", r"\1\1", arg) + '"'
                    for arg in argv)


def render_handler(host: str, hook: str, where: Path, session_limit: int = BRIEF_SESSION_LIMIT,
                   checks: Collection[str] = ()) -> dict[str, Any]:
    argv, timeout = hook_argv(hook, where, host, session_limit, checks), HOOKS[hook][3]
    if host == "claude":  # Exec form: no shell, so no quoting on any platform.
        return {"type": "command", "command": argv[0], "args": argv[1:], "timeout": timeout}
    if os.name == "nt":  # The context hooks keep their documented rendering, which `tests/test_hooks.py` pins.
        command = _cmd_line(argv) if hook in PROJECT else _wording.pretty_command(argv)
    else:  # Between single quotes the launcher's own would each need escaping, which nobody could review in /hooks.
        command = " ".join(f'"{arg}"' if arg == LAUNCHER else shlex.quote(arg) for arg in argv)
    return {"type": "command", "command": command, "timeout": timeout}


def render_group(host: str, hook: str, where: Path, session_limit: int = BRIEF_SESSION_LIMIT,
                 checks: Collection[str] = ()) -> dict[str, Any]:
    matcher = HOOKS[hook][1 if host == "claude" else 2]
    return {**({"matcher": matcher} if matcher else {}), "hooks": [render_handler(host, hook, where, session_limit, checks)]}
