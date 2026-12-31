"""The options of `parallel` and `parallel-plan`: what is built at once, by which agents, and what settles their work."""

from __future__ import annotations

import argparse
from pathlib import PurePosixPath

from ..core.shared_options import command_help

HOSTS = ("claude", "codex", "gemini")
WAIVER = "When no check can fail first: why, and of which kind that is: docs, config, refactor or manual."
HOLDS = "What a worker says is held against its files and its recorded runs."


def _count(value: str) -> int:
    if not value.isdigit() or not 0 < int(value) < 100:
        raise argparse.ArgumentTypeError("give a number from 1 to 99")
    return int(value)


def _minutes(value: str) -> float:
    try:
        if 0 <= (minutes := float(value)) <= 1440:
            return minutes
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("give minutes, up to 1440")


def _path(value: str) -> str:
    """A file or folder as a plan names it."""
    return PurePosixPath(value.replace("\\", "/")).as_posix()


def _add(actions, name: str, act: tuple[str, str], text: str) -> argparse.ArgumentParser:
    parser = actions.add_parser(name, help=text, description=text)
    parser.set_defaults(handler=("parallel.parallel", "act"), act=act)
    return parser


def _add_plan(parser: argparse.ArgumentParser) -> None:
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--planning-dir", help="The admitted plan.")
    which.add_argument("--project-dir", help="A project of several plans instead: its ready units are taken together.")
    parser.add_argument("--target-dir", help="The checkout to build in. Defaults to the one the plan was set up for.")


def _add_choice(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workers", type=_count, help="How many at once. Defaults to as many as pay.")
    parser.add_argument("--share", action="append", type=_path, default=[], metavar="PATH",
                        help="Let sections that would both write this file or folder go on at once, and settle it when they are merged; repeat for more.")
    parser.add_argument("--apart", action="append", type=_path, default=[], metavar="PATH",
                        help="Never let two sections that would write this file or folder go on at once; repeat for more.")


def _add_host(parser: argparse.ArgumentParser, who: str = "Which agent builds; repeat to let several take turns. Defaults to this one.") -> None:
    parser.add_argument("--host", action="append", choices=HOSTS, help=who)
    parser.add_argument("--model", action="append", metavar="[HOST=]MODEL", help="The model that builds; with several hosts, one for each, as codex=NAME.")
    parser.add_argument("--minutes", type=_minutes, help="How long one attempt at a section may take. Defaults to 90.")
    parser.add_argument("more", nargs=argparse.REMAINDER, help="Options for the host itself, after --.")


def _add_hand_out(parser: argparse.ArgumentParser) -> None:
    _add_choice(parser)
    parser.add_argument("--setup", action="append", metavar="COMMAND",
                        help="What makes a new worktree able to run the checks. Defaults to the installs that this checkout has; repeat for more.")
    parser.add_argument("--worktrees", metavar="DIR", help="Where the worktrees go. Defaults to a folder beside this checkout.")
    parser.add_argument("--timeout", type=float, help="Seconds before a check on the merged result stops (default 540).")
    _add_host(parser)


def _add_section(parser: argparse.ArgumentParser, text: str, *, required: bool = False) -> None:
    parser.add_argument("--section", required=required, help=text)


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("parallel", help=command_help("parallel"))
    actions = parser.add_subparsers(dest="parallel_action", required=True)

    def add(name: str, module: str, text: str) -> argparse.ArgumentParser:
        found = _add(actions, name, (module, name), text)
        _add_plan(found)
        return found

    say = "Say which sections can be built at the same time, what the others wait for, and whether it pays."
    old = sub.add_parser("parallel-plan", help=command_help("parallel-plan"), description=say)
    old.set_defaults(handler=("parallel.parallel", "act"), act=("parallel", "plan"))
    _add_plan(old)
    for found in (add("plan", "parallel", say), old):
        _add_choice(found)

    found = add("run", "parallel_run", "Build with several agents at once until everything is in or somebody has to decide.")
    found.add_argument("--wait", type=_minutes, metavar="MINUTES", help="Answer once this time is over, after the step at hand. The agents go on, and so does the same command.")
    found.add_argument("--tries", type=_count, help="How often a worker goes on by itself before somebody has to look. Defaults to 2.")
    _add_hand_out(found)

    found = add("start", "parallel_run", "Hand out what can go on now, and print the exact line that starts each worker.")
    found.add_argument("--launch", action="store_true", help="Start the workers too, headless.")
    _add_hand_out(found)

    found = add("status", "parallel_view", "Show what runs, what waits on what, what came in and what it took.")
    found.add_argument("--ahead", action="store_true", help="Rehearse the merges to come, and name the clashes.")

    found = add("check", "parallel_claims", HOLDS)
    _add_section(found, "Check this one alone.")
    found.add_argument("--accept", action="append", metavar="ID", help="Settle this mismatch, because it is meant; repeat for more.")
    found.add_argument("--reason", help="Why it is meant.")

    found = add("merge", "parallel_run", "Bring in each section with nothing open: merge it, check the result and record it.")
    _add_section(found, "Bring in this one alone.")
    found.add_argument("--review-status", choices=("pass", "fixed"), help="How the review of its change ended, where the depth of the plan asks for one.")
    found.add_argument("--review-artifact", action="append", default=[], metavar="PATH")
    found.add_argument("--review-model", action="append", default=[], metavar="MODEL")
    found.add_argument("--red-waiver", nargs=2, metavar=("KIND", "REASON"), help=WAIVER)
    found.add_argument("--timeout", type=float, help="Seconds before a check on the merged result stops (default 540).")

    found = add("resume", "parallel_run", "Go on with a section: answer its question, send it back, or give it to another agent.")
    _add_section(found, "Which one.", required=True)
    found.add_argument("--say", metavar="TEXT", help="What to tell its agent.")
    found.add_argument("--fresh", action="store_true", help="Start a new conversation. What was built stays.")
    found.add_argument("--launch", action="store_true", help="Start it headless, although somebody else started it before.")
    _add_host(found, "Which agent goes on with it. Defaults to the one that had it.")

    found = add("stop", "parallel_run", "End the agents and keep what they did.")
    _add_section(found, "End this one alone.")
    found.add_argument("--give-up", action="store_true", help="Free the sections too. Work that only a worktree has stays there, for you to use or to remove.")
    add("clean", "parallel_cleanup", "Remove the worktrees of sections that are in. Work that is nowhere else stays.")

    found = _add(actions, "report", ("parallel_claims", "report"), f"A worker says that it is done or cannot go on. {HOLDS}")
    found.add_argument("--planning-dir", required=True, help="The worker's own copy of the plan.")
    found.add_argument("--status", required=True, choices=("done", "blocked"))
    found.add_argument("--summary", help="What works now, and what was decided on the way.")
    found.add_argument("--file", action="append", default=[], dest="changed", metavar="PATH", help="A file that it changed; repeat for each.")
    found.add_argument("--test", action="append", default=[], dest="ran", metavar="COMMAND", help="A check that it ran; repeat for each.")
    found.add_argument("--message", help="The subject of the commit that takes the change in.")
    found.add_argument("--question", help="What keeps it from going on.")
    found.add_argument("--red-waiver", nargs=2, metavar=("KIND", "REASON"), help=WAIVER)

    found = actions.add_parser("supervise")  # Started by the other commands alone, so it has no help.
    found.add_argument("--folder", required=True)
    found.set_defaults(handler=("parallel.parallel_worker", "supervise"))
