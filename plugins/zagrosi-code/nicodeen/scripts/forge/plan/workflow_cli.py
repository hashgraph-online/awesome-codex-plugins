"""The options of `workflow`: look ahead before an edit and run checks side by side after it."""

from __future__ import annotations

import argparse


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("workflow", help="Look ahead before an edit and run checks side by side after it.")
    actions = parser.add_subparsers(dest="workflow_action", required=True)

    def command(name: str, module: str, text: str) -> argparse.ArgumentParser:
        item = actions.add_parser(name, help=text)
        item.add_argument("--target-dir", default=".")
        item.set_defaults(handler=(module, "run"))
        return item

    brief = command("brief", "plan.workflow_brief", "Say who uses the files, which tests and examples exist, and what a rollout has to mind.")
    brief.add_argument("--file", dest="files", action="append", required=True, help="A file that will change. Repeat it for each.")
    brief.add_argument("--base", help="The accepted branch to take examples from. Defaults to the main branch.")
    brief.add_argument("--all", action="store_true", help="Name every user, test, note and gap instead of the first few.")
    checks = command("checks", "checks.workflow_checks", "Run a trusted plan's checks side by side in copies, then its integration command.")
    checks.add_argument("--plan", required=True, help="The plan, a JSON file outside the project.")
    checks.add_argument("--jobs", type=int, default=2, help="Checks that run at the same time, 1 to 8 (default 2).")
    checks.add_argument("--timeout", type=float, default=300, help="Seconds for each command, the integration command too (default 300).")
