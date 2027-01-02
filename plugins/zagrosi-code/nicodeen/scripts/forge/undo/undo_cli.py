"""The options of `undo`: list, show, restore and save a project's states, and find lost files."""

from __future__ import annotations

import argparse

DAYS = 30  # How far back session records are read.
VERSIONS = 20  # Copied for each file, the newest first; and past them the newest of each recent day and of each place.


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("undo", help="List a project's saved states, or put files back as one of them holds them.")
    actions = parser.add_subparsers(dest="undo_action", required=True)
    for action, text in (("list", "Show the saved states, newest first, and what changed after each."),
                         ("show", "Show what going back would change, without changing it."),
                         ("restore", "Save the present state, then put the files back."),
                         ("save", "Save the present state now.")):
        command = actions.add_parser(action, help=text)
        command.add_argument("--target-dir", default=".", help="The project folder; in a Git work tree, any folder of it.")
        command.set_defaults(handler=("undo.undo", "run"))
        if action == "save":
            command.add_argument("--label", default="", help="What the state is, for the list.")
        if action in ("show", "restore"):
            command.add_argument("id", nargs="?", type=int,
                                 help="A saved state from the list; by default, the start of the last turn that changed files.")
            command.add_argument("--passed", action="store_true",
                                 help="The newest saved state in which the finish check passed.")
            command.add_argument("--path", dest="only", action="append", default=[], metavar="PATH",
                                 help="Only this file or folder; repeat for more, each of which goes back to the last turn that "
                                      "changed it.")
        if action == "show":
            command.add_argument("--diff", action="store_true", help="Add the changes as a patch, to undo part of a file by hand.")

    command = actions.add_parser("find", help="Look for lost versions of a file in saved states, Git, session records and "
                                              "editor history, and copy them into a new folder.")
    command.add_argument("wanted", nargs="+", metavar="FILE",
                         help="A path from the project folder or from the top of its Git work tree, a folder, a bare name or a glob.")
    command.add_argument("--target-dir", default=".", help="The project folder, even one that is gone.")
    command.add_argument("--out", help="A new or empty folder for the copies; a temporary one by default.")
    command.add_argument("--days", type=int, default=DAYS, help="How many days of session records to read.")
    command.add_argument("--limit", type=int, default=VERSIONS, help="How many versions of each file to copy, 0 for all. The newest of "
                                                                     "each day and of each place come besides.")
    command.set_defaults(handler=("undo.lost_files", "run"))
