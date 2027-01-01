"""Answer one host event, as `hooks run` does: hand it to the hook it names. The guard runs before every tool call, so this stays light."""

from __future__ import annotations

import argparse
from contextlib import suppress
from pathlib import Path

from ..core import storage as _storage
from .hook_table import BRIEFS, BRIEF_SESSION_LIMIT, CHECKS, HOOKS, INPUT_LIMIT, SETTINGS, UNDO


def limit_argument(value: str) -> int:
    if not (value.isascii() and value.isdigit()):
        raise argparse.ArgumentTypeError(f"{value!r} is not a whole number of characters, 0 or more")
    return int(value)


def run_arguments(command: argparse.ArgumentParser) -> argparse.ArgumentParser:
    command.add_argument("hook", choices=sorted(HOOKS))
    command.add_argument("--planning-dir")
    command.add_argument("--host", choices=sorted(SETTINGS), help="The host the guard or brief answers.")
    command.add_argument("--target-dir", default=".", help="The project the guard or brief reads.")
    command.add_argument("--session-limit", type=limit_argument, default=BRIEF_SESSION_LIMIT,
                         help="Characters of briefs per session and agent; 0 for no limit.")
    command.add_argument("--check", action="append", default=[], help="A command the finish check runs.")
    return command


def run_guard(argv: list[str]) -> int:
    """`hooks run guard ARGV`, parsed on its own. The guard answers every matched tool call, so it skips building
    the other commands' parsers and importing their modules."""
    return _answer_guard(run_arguments(argparse.ArgumentParser(prog="hooks run")).parse_args(["guard", *argv]))


def run_light(argv: list[str]) -> int:
    """`hooks run HOOK ARGV` for the other hooks that need no run, parsed on its own as the guard's is. Bad arguments
    exit 1, which both hosts report and go on, where argparse would exit 2."""
    try:
        args = run_arguments(argparse.ArgumentParser(prog="hooks run")).parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1
    return answer_hook(args)


def answer_hook(args: argparse.Namespace) -> int:
    if args.hook in BRIEFS:
        from . import rule_briefs

        return rule_briefs.run(args.hook, host=args.host, target=args.target_dir, session_limit=args.session_limit)
    if args.hook in UNDO:
        from ..undo import undo_hooks

        return undo_hooks.run_hook(args, INPUT_LIMIT)
    if args.hook in CHECKS:
        from . import finish_check

        return finish_check.run_hook(args, INPUT_LIMIT)
    if args.hook == "guard":
        return _answer_guard(args)
    from . import context_hooks

    return context_hooks.answer_event(args)


def _answer_guard(args: argparse.Namespace) -> int:
    """The guard reads its own input and exits 0, printing a deny or nothing; it denies what it cannot check."""
    from ..guard import guardrails

    target = args.target_dir
    with suppress(OSError):  # In an unknown user's home it stays relative, and the guard denies every call.
        target = _storage.absolute_path_no_follow(target)
    return guardrails.run_event(target, host=args.host, run_dir=lambda: _guard_run(
        _storage.absolute_path_no_follow(target), args.host))


def _guard_run(target: Path, host: str | None) -> Path | None:
    """The one run this host's installed context hooks read, unless detached; its state folder then holds the guard's
    log. None, which logs under the project, when there is no such run, or the settings, the run or its state folder
    cannot be read."""
    from ..implement import status
    from .hook_settings import installed_entries, installed_plan, load_settings

    if host is None:
        return None
    try:
        document, _ = load_settings(target.joinpath(*SETTINGS[host]), host)
        plans = {plan for _, _, handler, _ in installed_entries(document) if (plan := installed_plan(handler))}
        plan = plans.pop() if len(plans) == 1 else None
        if plan is None or not plan.is_dir() or status.detached(str(plan)):
            return None
        _storage.planning_state_dir(plan)  # Outputs in both state folders leave none to log in.
        return plan
    except (OSError, ValueError, TypeError, RuntimeError):  # The deny stands either way; only its log moves.
        return None
