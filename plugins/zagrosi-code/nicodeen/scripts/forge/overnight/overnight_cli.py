"""The options of `overnight`: build a project while nobody watches, end that, and report what came of it."""

from __future__ import annotations

import argparse

HOURS, MOST_HOURS = 8.0, 168
SESSION_USD = 20.0


def dollars(text: str) -> float:
    if not (value := float(text)) >= .01:
        raise argparse.ArgumentTypeError("takes 0.01 or more")
    return value


def tokens(text: str) -> int:
    if (value := int(text)) < 1:
        raise argparse.ArgumentTypeError("takes 1 or more")
    return value


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("overnight", help="Build a project unit by unit while nobody watches, and report what came of it.")
    actions = parser.add_subparsers(dest="overnight_action", required=True)
    begin = actions.add_parser("start", help="Say what the run may do; with that approved, start it.")
    begin.add_argument("--host", choices=["claude", "codex"], help="Defaults to the host this runs in, else to one that is installed.")
    begin.add_argument("--model", help="The model of every session; the host's own default otherwise.")
    begin.add_argument("--allow", action="append", default=[], metavar="COMMAND",
                       help='A command sessions may run, with any arguments, such as "npm test"; repeat for each. The checks that the '
                            "project and its plans name are allowed already.")
    begin.add_argument("--sandbox", action="store_true", help="Claude Code: allow any command in its sandbox, which writes only in the "
                                                              "checkout and reaches no network. What you --allow runs outside it.")
    begin.add_argument("--network", action="store_true", help="Codex: let commands in its sandbox reach the network.")
    begin.add_argument("--hours", type=float, default=HOURS, help="How long it may go on. Default: %(default)g.")
    begin.add_argument("--until", metavar="HH:MM", help="When it ends at the latest, in place of --hours.")
    begin.add_argument("--max-usd", type=dollars, help="The most that all Claude Code sessions together may cost.")
    begin.add_argument("--max-tokens", type=tokens, help="The most tokens that all sessions together may use.")
    begin.add_argument("--session-usd", type=dollars, default=SESSION_USD,
                       help="The most one Claude Code session may cost. Default: %(default)g.")
    begin.add_argument("--each", choices=["unit", "section"], default="unit", help="What a fresh session is started for.")
    begin.add_argument("--foreground", action="store_true", help="Run here instead of in the background.")
    begin.add_argument("--approve", metavar="CODE", help="The approval that the preview of this very run shows.")
    end = actions.add_parser("stop", help="End the run that is going on. What it built stays.")
    end.add_argument("--after-session", action="store_true", help="Let the current session finish first.")
    told = actions.add_parser("report", help="Where the project is, on one page: what is built and proven, what waits for you, "
                                             "what was decided for you.")
    for action in (begin, end, told):
        action.add_argument("--path", help="The project's folder; needed only when the repository has several.")
        action.set_defaults(handler=("overnight.overnight_start", "run"))
    told.set_defaults(handler=("overnight.overnight_report", "run"))
