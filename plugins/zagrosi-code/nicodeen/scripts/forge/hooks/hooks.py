"""Opt-in project hooks for Claude Code and Codex, answered from nicodeen's records and plain rules, never from a model.

Only the optional Stop gate, the finish check and the opt-in guard block. The other hooks allow a read-only helper
command, add context or save the files, and print nothing when there is nothing to add.

This module is the `hooks` command: `hook_install`, `hook_self_test`, and `hook_run`, which answers the host's events.
"""

from __future__ import annotations

import argparse

from ..core import output as _output
from .hook_run import answer_hook
from .hook_table import HookError


def run(args: argparse.Namespace) -> int:
    if args.hooks_action == "run":
        return answer_hook(args)
    from .hook_install import install, uninstall
    from .hook_self_test import self_test

    try:
        return {"install": install, "uninstall": uninstall, "self-test": self_test}[args.hooks_action](args)
    except HookError as exc:
        return _output.print_json({"success": False, "error_code": exc.code, "error": str(exc), **exc.details}, 1)
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "error_code": "hooks-failed", "error": str(exc)}, 1)
