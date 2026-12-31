"""The options of `pr`: a pull request checked before review, what blocks one, the open ones sorted, splits and merges."""

from __future__ import annotations

import argparse


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("pr", help="Check a pull request before review, read what blocks it, or sort the open ones. It never posts.")
    actions = parser.add_subparsers(dest="pr_action", required=True)

    command = actions.add_parser("ready", help="Check this branch and its pull request text before a reviewer sees them.")
    command.add_argument("--target-dir", default=".")
    command.add_argument("--base", help="The branch it goes into. Defaults to the remote's default branch.")
    command.add_argument("--body-file", help="The pull request text, in Markdown.")
    command.add_argument("--title", default="")
    command.add_argument("--since", help="The commit reviewers saw: also check what changed after it.")
    command.set_defaults(handler=("pull_requests.pr_ready", "run"))

    command = actions.add_parser("split", help="Check a branch that was split into steps: nothing is lost, and each step works alone.")
    command.add_argument("--target-dir", default=".")
    command.add_argument("--whole", required=True, help="The branch that was split.")
    command.add_argument("--step", dest="steps", action="append", required=True, help="A step's branch. Repeat, in the order they land.")
    command.add_argument("--base", help="The branch they go into. Defaults to the remote's default branch.")
    command.add_argument("--timeout", type=float, default=900, help="Seconds the check may take on one step.")
    command.add_argument("command_argv", nargs=argparse.REMAINDER, help="The check to run on each step, after --.")
    command.set_defaults(handler=("pull_requests.pr_split", "run"))

    command = actions.add_parser("conflicts", help="Where a merge clashes and what each side wanted; once it is resolved, what either side lost.")
    command.add_argument("--target-dir", default=".")
    command.add_argument("--base", help="The branch that comes in. Defaults to the remote's default branch.")
    finished = command.add_mutually_exclusive_group()
    finished.add_argument("--commit", help="Check this finished merge commit, or a squashed one with the branch it took in as --base.")
    finished.add_argument("--before", help="Check a finished rebase: the commit where the branch stood before it, such as `@{1}` right after it.")
    command.set_defaults(handler=("pull_requests.pr_conflicts", "run"))

    for action, text in (("status", "Failing checks, open review threads and conflicts of one pull request."),
                         ("queue", "The open pull requests, sorted by who has to act and what to read first.")):
        command = actions.add_parser(action, help=text)
        command.add_argument("--target-dir", default=".")
        command.add_argument("--repo", help="OWNER/NAME on this checkout's server, or HOST/OWNER/NAME. Defaults to this repository's remote.")
        if action == "status":
            command.add_argument("number", nargs="?", type=int, help="Defaults to the pull request of the current branch.")
            command.add_argument("--logs", action="store_true", help="Add the end of each failing GitHub Actions job's log.")
        command.set_defaults(handler=("pull_requests.pull_requests", "run"))
