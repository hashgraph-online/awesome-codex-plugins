"""The options of the `packages` commands, apart from their code, because every command of the helper loads this file."""

from __future__ import annotations

import argparse

from ..core.shared_options import command_help


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("packages", help=command_help("packages"))
    actions = parser.add_subparsers(dest="packages_action", required=True)
    check = actions.add_parser("check", help="Say of each package: fine, look first, stop or not checked, and why.")
    check.add_argument("names", nargs="*", metavar="NAME", help="react, react@^19, requests==2.31, npm:chalk or pypi:rich")
    check.add_argument("--changed", action="store_true", help="Check every package that the lockfiles and manifests gained since --base.")
    check.add_argument("--base", help="Commit or branch to compare with; the one this branch left by default.")
    outdated = actions.add_parser("outdated", help="List what to fix first, what can move together, and what needs a step of its own.")
    outdated.add_argument("names", nargs="*", metavar="NAME", help="Only these packages.")
    upgrade = actions.add_parser("upgrade", help="Plan the steps from the version in use to a newer one, with what each needs and what the project uses.")
    upgrade.add_argument("name", metavar="NAME", help="next, npm:next or pypi:django")
    upgrade.add_argument("--to", metavar="VERSION", help="15.5.29, 15 or a range; the newest good version by default.")
    step = actions.add_parser("step", help="Run the project's own checks before and after a step, and tell what the step broke from what failed before.")
    step.add_argument("when", choices=("begin", "end"), help="begin, before anything changes; end, once the new packages are installed.")
    step.add_argument("--check", action="append", default=[], metavar="COMMAND", help="One of the project's own checks, such as 'npm test'; repeat it for more. For begin only.")
    step.add_argument("--timeout", type=float, metavar="SECONDS", help="Seconds before a check stops, 540 by default. At the end, another number than the one the step began with.")
    for command in (check, outdated, upgrade):
        command.add_argument("--ecosystem", choices=("npm", "pypi"), help="Registry of names without a prefix, where the project has both.")
        command.add_argument("--public", action="store_true", help="The user said that the names given here are public: look them up, although a private registry supplies them.")
        command.add_argument("--fresh", action="store_true", help="Ask again instead of using answers that are less than six hours old.")
    for command in (check, outdated, upgrade, step):
        command.add_argument("--target-dir", default=".")
        command.set_defaults(handler=("packages.package_commands", "run"))
