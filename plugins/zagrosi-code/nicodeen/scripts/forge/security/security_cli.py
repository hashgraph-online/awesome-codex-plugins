"""The options of `security-scan`, which looks for a web project's open doors."""

from __future__ import annotations

import argparse

from ..core.shared_options import command_help


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("security-scan", help=command_help("security-scan"))
    p.add_argument("--target-dir", default=".", help="The project to look through.")
    p.add_argument("--sheet", action="store_true", help="Keep one answer for each way in, and name those missing, unproven or older than the code.")
    p.set_defaults(handler=("security.security_scan", "run"))
