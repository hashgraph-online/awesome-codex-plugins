"""The options of the `adopt` commands, which take over an existing codebase area by area."""

from __future__ import annotations

import argparse

from ..core.shared_options import command_help


def add_commands(sub: argparse._SubParsersAction) -> None:
    command = sub.add_parser("adopt", help=command_help("adopt"),
                             description="Take over an existing codebase: list what it does, bind that to code and proof, and say what changed.")
    actions = command.add_subparsers(dest="adopt_action", required=True)

    parser = actions.add_parser("survey", help="List every way into the program, in suggested areas and with what a break would cost.")
    parser.set_defaults(handler=("adopt.adopt_survey", "run"))
    _add_target(parser)
    parser.add_argument("--area", action="append", metavar="NAME", help="List a suggested area way by way. Repeatable.")
    parser.add_argument("--covers", action="append", metavar="GLOB", help="List what a glob covers: files, addresses such as '/api/cart' with all below it, or names such as 'command *'. Repeatable.")
    parser.add_argument("--all", action="store_true", help="List every way in.")

    parser = actions.add_parser("structure", help="List what the code's structure keeps to today, and make a rule of what the user confirms.")
    parser.set_defaults(handler=("adopt.adopt_structure", "run"))
    _add_target(parser)
    parser.add_argument("--confirm", action="append", default=[], metavar="ID", help="Hold later work to this line, once the user has said that it is meant. Repeatable.")
    parser.add_argument("--all", action="store_true", help="List the weaker lines too.")

    parser = actions.add_parser("area", help="Note areas, or begin the list of one that waits.")
    parser.set_defaults(handler=("adopt.adopt_area", "run"))
    _add_list(parser)
    parser.add_argument("name", nargs="+", help="What a product person calls it, such as sign-in; several at once as 'cart=/api/cart,src/cart/**' 'sign-in=/login'.")
    parser.add_argument("--covers", action="append", metavar="GLOB", help="What belongs to it: files, addresses or names, as in survey. Repeatable.")
    parser.add_argument("--later", action="store_true", help="Only note them, to take them over another time.")

    parser = actions.add_parser("check", help="Say what the list and the code no longer have in common. Changes nothing.")
    parser.set_defaults(handler=("adopt.adopt_check", "run"))
    _add_list(parser)
    parser.add_argument("--area", help="Only this one, such as 01-cart.")

    parser = actions.add_parser("record", help="Bind an area's requirements to the code they cite, and protect it with a rule.")
    parser.set_defaults(handler=("adopt.adopt_check", "run"))
    _add_list(parser)
    _add_choice(parser, "A requirement whose code changed and whose sentence you checked against it, or an odd row that still happens.")

    parser = actions.add_parser("prove", help="Break the code behind each requirement, in a copy, and record whether its tests notice.")
    parser.set_defaults(handler=("adopt.adopt_proof", "run"))
    _add_list(parser)
    _add_choice(parser, "Only this requirement; one whose code changed is proven again only when you name it, having checked its sentence.")
    parser.add_argument("--budget", type=float, default=100, help="Seconds to spend. The default ends before Claude Code stops a command.")
    parser.add_argument("--each", type=int, default=8, metavar="N", help="Mistakes to try for each requirement, 8 unless you say more. Each costs a run of its tests.")
    parser.add_argument("--keep-env", action="append", default=[], metavar="NAME", help="Pass this variable to the copy although its name looks secret. Repeatable.")
    parser.add_argument("command_argv", nargs=argparse.REMAINDER, help="The test command, after --. {tests} in it stands for the test files that a requirement names, so that each runs only its own.")


def _add_target(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--target-dir", default=".", help="Folder of the codebase.")


def _add_list(parser: argparse.ArgumentParser) -> None:
    _add_target(parser)
    parser.add_argument("--planning-dir", help="Folder that holds the list, docs/product unless the project has another.")


def _add_choice(parser: argparse.ArgumentParser, named: str) -> None:
    parser.add_argument("--area", help="The area, such as 01-cart. Not needed with --req.")
    parser.add_argument("--req", action="append", default=[], metavar="ID", help=f"{named} Repeatable.")
