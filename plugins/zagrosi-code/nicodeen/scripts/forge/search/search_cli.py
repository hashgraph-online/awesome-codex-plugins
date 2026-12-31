"""The options of `agent-ready`, which tests how agents find code, and `where`, which finds it for them."""

from __future__ import annotations

import argparse

from ..core.shared_options import command_help

CHANGES = 300
PLACES, THEN = 5, 5  # How many places `where` tells about, and how many it only names after those.


def _count(value: str) -> int:
    if not (value.isdecimal() and int(value)):
        raise argparse.ArgumentTypeError(f"{value!r} is not a whole number from 1")
    return int(value)


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("agent-ready", help=command_help("agent-ready"))
    p.add_argument("--target-dir", default=".")
    p.add_argument("--changes", type=_count, default=CHANGES, help=f"How many past changes to replay. Defaults to {CHANGES}.")
    only = p.add_mutually_exclusive_group()
    only.add_argument("--issues", action="store_true", help="Ask GitHub for the issues that the changes closed, and search for the words of their titles as well.")
    only.add_argument("--split", metavar="FILE", help="How this file would split: groups of definitions that use one another.")
    only.add_argument("--keep", action="store_true", help="Write today's ceilings to .nicodeen/agent-ready.json. A later run only lowers them.")
    only.add_argument("--check", action="store_true", help="Fail when something grew past its ceiling, for CI or the finish check.")
    p.set_defaults(handler=("search.agent_ready", "run"))

    p = sub.add_parser("where", help=command_help("where"))
    p.add_argument("words", nargs="+")
    p.add_argument("--target-dir", default=".")
    p.add_argument("--limit", type=_count, default=PLACES, help=f"How many places to tell about; the next {THEN} are only named. Defaults to {PLACES}.")
    p.set_defaults(handler=("search.where", "run"))
