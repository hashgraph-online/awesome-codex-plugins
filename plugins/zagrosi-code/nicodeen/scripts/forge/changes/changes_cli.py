"""The options of the commands about what changed: leftovers, scope, drift, loosened tests, and why a line is there."""

from __future__ import annotations

import argparse

from ..core import policy as _policy
from ..core.shared_options import add_quality_args, command_help


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("leftovers", help=command_help("leftovers"))
    p.add_argument("--target-dir", default=".")
    start = p.add_mutually_exclusive_group()
    start.add_argument("--base", help="Where the change starts. Defaults to where the branch left the default branch.")
    start.add_argument("--all", action="store_true", help="Look at the whole project instead of a change.")
    p.add_argument("--head", help="Candidate revision. Defaults to the working tree.")
    p.set_defaults(handler=("changes.leftovers", "run"))

    p = sub.add_parser("patch-scope")
    p.add_argument("--section-file", required=True)
    p.add_argument("--repo", default=".")
    p.add_argument("--diff-file")
    p.add_argument("--staged", action="store_true")
    add_quality_args(p)
    p.set_defaults(handler=("changes.diffs", "patch_scope"))

    p = sub.add_parser("implementation-drift")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--repo", default=".")
    p.add_argument("--diff-file")
    p.add_argument("--staged", action="store_true")
    add_quality_args(p)
    p.set_defaults(handler=("changes.diffs", "implementation_drift"))

    p = sub.add_parser("integrity-scan", help="List skipped, deleted or loosened tests and new suppressions since the implementation base.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--base", help="Commit the change starts from; saved for later scans and the final postflight.")
    p.add_argument("--justify", nargs=2, action="append", default=[], metavar=("ID", "REASON"),
                   help="Record why a flagged loosening is right.")
    p.set_defaults(handler=("changes.integrity", "integrity_scan"))

    p = sub.add_parser("commit-message")
    p.add_argument("--section-file", required=True)
    p.add_argument("--style", choices=["conventional", "simple"], default="conventional")
    p.set_defaults(handler=("changes.diffs", "commit_message"))

    p = sub.add_parser("why", help=f"Explain a line or a requirement from {_policy.PRODUCT} records.")
    p.add_argument("target", help="PATH:LINE, or a requirement ID such as REQ-12.")
    p.add_argument("--planning-dir", action="append", dest="planning_dirs",
                   help="Planning directory to read (repeatable); defaults to those found in the repository.")
    p.add_argument("--target-dir", help="Repository to explain; defaults to the current directory.")
    p.set_defaults(handler=("changes.why", "why_command"))

    p = sub.add_parser("provenance-record", help="Record or replace a finished plan's provenance map.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir", help="Implementation target; defaults to the plan's saved target.")
    p.add_argument("--base", help="Commit the map counts from, or root for the whole history.")
    p.set_defaults(handler=("changes.provenance", "record_command"))
