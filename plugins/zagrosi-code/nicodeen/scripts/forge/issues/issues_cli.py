"""The options of `issues`: read an issue, tie a plan to it, sort a tracker, and send drafts on the user's word."""

from __future__ import annotations

import argparse

MOST = 200  # Issues that `list` lists, unless --max says otherwise.


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("issues", help="Read GitHub issues, sort them, tie a plan to them, and file new ones on the user's word.")
    actions = parser.add_subparsers(dest="issues_action", required=True)

    def add(name: str, text: str, module: str, repo: bool = True) -> argparse.ArgumentParser:
        action = actions.add_parser(name, help=text)
        action.add_argument("--target-dir", default=".")
        if repo:
            action.add_argument("--repo", help="OWNER/NAME on this checkout's server, or HOST/OWNER/NAME. Defaults to the repository that the remotes here point at.")
        action.set_defaults(handler=(f"issues.{module}", "run"))
        return action

    command = add("read", "One issue part by part: who wrote what, whose word counts, and what calls for care.", "issues")
    command.add_argument("issue", help="A number, OWNER/NAME#NUMBER or a link.")
    command.add_argument("--full", action="store_true", help="Show long texts whole.")

    command = add("keep", "Tie each requirement of a plan's brief to the issue or comment it comes from.", "issue_source", repo=False)
    command.add_argument("--planning-dir", required=True)
    command.add_argument("--confirmed", nargs=2, action="append", default=[], metavar=("REQ", "WORDS"),
                         help="Requirements, with commas between, that no one with write access asked for, and the user's own words that confirm them.")

    command = add("changes", "What changed in a plan's issues since then, and which requirements rest on it.", "issue_source", repo=False)
    command.add_argument("--planning-dir", required=True)

    command = add("list", "The open issues that are not sorted yet, each with leads. Only those that moved are read again.", "issue_list")
    command.add_argument("--label", action="append", default=[], help="Only issues with this label. Repeat it for issues that have one or another.")
    command.add_argument("--max", type=int, default=MOST, dest="most", help=f"Issues to list, those updated last first. Defaults to {MOST}.")

    command = add("sort", "Keep a verdict on each listed issue, and print the six piles.", "issue_sort")
    command.add_argument("--from", dest="source", metavar="FILE", help="Verdicts as a JSON list; - reads them from standard input.")

    command = add("ready", "The issues that are ready to build now, those that others wait for first.", "issue_sort")
    command.add_argument("--brief", dest="out", metavar="FILE", help="Also write them as a new brief, for the project skill: one part for each issue, each requirement with its source.")

    command = add("left", "What a build left open, each with its place, as material for new issues.", "issue_left")
    command.add_argument("--planning-dir", required=True, help="A plan's folder, or a project's.")

    command = add("send", "Show drafts as they would be sent: new issues, comments, labels, assignments, closings. Only --approve sends.", "issue_send")
    command.add_argument("--from", dest="source", metavar="FILE", required=True, help="Drafts as a JSON list; - reads them from standard input.")
    command.add_argument("--approve", nargs="+", metavar="CODE", help="Send the drafts with these codes, which the user saw and said yes to.")
