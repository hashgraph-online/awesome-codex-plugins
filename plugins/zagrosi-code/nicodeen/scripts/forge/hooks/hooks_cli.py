"""The options of `hooks`, which installs, tests, removes and answers the project hooks, and of `resume`."""

from __future__ import annotations

import argparse

from ..core import policy as _policy
from .hook_run import limit_argument, run_arguments
from .hook_table import BRIEF_SESSION_LIMIT, SETTINGS


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("hooks", help=f"Install, test or remove {_policy.PRODUCT}'s opt-in project hooks.")
    actions = parser.add_subparsers(dest="hooks_action", required=True)
    for action, help_text in (("install", f"Merge {_policy.PRODUCT}'s hooks into the project's host settings."),
                              ("uninstall", f"Remove only {_policy.PRODUCT}'s hook entries."),
                              ("self-test", f"Run each installed {_policy.PRODUCT} hook and check its answer.")):
        command = actions.add_parser(action, help=help_text)
        command.add_argument("--host", choices=sorted(SETTINGS), required=True)
        command.add_argument("--target-dir", default=".", help="Project root that holds .claude/ or .codex/.")
        command.set_defaults(handler=("hooks.hooks", "run"))
        if action != "self-test":
            command.add_argument("--dry-run", action="store_true", help="Print the file without writing it.")
        if action == "install":
            command.add_argument("--planning-dir", help=f"The {_policy.PRODUCT} run the context hooks read.")
            command.add_argument("--stop-gate", action="store_true",
                                 help="Also block stopping while sections are unrecorded or receipts are stale.")
            command.add_argument("--guardrails", action="store_true",
                                 help="Install the guard, which denies risky tool calls by plain rules.")
            command.add_argument("--rule-briefs", action="store_true",
                                 help="Install rule briefs, which add the rules governing each file read.")
            command.add_argument("--undo", action="store_true",
                                 help="Install undo, which saves the project's files before each prompt and before "
                                      "shell commands that can discard work.")
            command.add_argument("--check", action="append", default=[], metavar="COMMAND",
                                 help="Install the finish check, which runs this command, such as \"npm test\", when the agent "
                                      "stops after changing files, and hands a failure back to it; repeat for more commands.")
            command.add_argument("--brief-session-limit", type=limit_argument,
                                 help=f"Characters of briefs per session and agent, {BRIEF_SESSION_LIMIT} by "
                                      "default; 0 for no limit.")
        elif action == "uninstall":
            command.add_argument("--guardrails", action="store_true", help="Remove the guard.")
            command.add_argument("--rule-briefs", action="store_true", help="Remove the rule briefs.")
            command.add_argument("--undo", action="store_true", help="Remove the undo hooks; saved states stay.")
            command.add_argument("--check", action="store_true", help="Remove the finish check.")

    command = run_arguments(actions.add_parser("run", help="Answer one host event read from stdin; hosts call this."))
    command.set_defaults(handler=("hooks.hooks", "run"))

    command = sub.add_parser("resume", help="Print the resume brief: section, next action, owned files and open rulings.")
    command.add_argument("--planning-dir", required=True)
    command.set_defaults(handler=("hooks.resume_brief", "resume"))
