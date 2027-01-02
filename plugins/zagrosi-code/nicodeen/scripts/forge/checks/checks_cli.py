"""The options of the commands that run a plan's checks: captures, reanchoring, differential probes and performance."""

from __future__ import annotations

import argparse

from ..core.shared_options import ALLOWANCE_HELP, command_help


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("implement-verify", help="Capture checks for mutable workflows; detached-frozen retains its separate pinned evidence contract.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--section", help="Omit for the required final integration receipt.")
    p.add_argument("--journey", help="Capture one declared acceptance journey with its explicit check argv.")
    p.add_argument("--stage", choices=["baseline", "candidate"], help="Capture the declared caller checks before or after source changes.")
    p.add_argument("--before", nargs="?", const="", metavar="COMMIT",
                   help="Run the check on the source as it was before the section's change, in a copy of this checkout: from COMMIT, or the one its history tells.")
    p.add_argument("--integration", action="store_true", help="With --section, also record final integration from this same full-suite run.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before the check stops; the default stays under 10-minute host command limits.")
    p.add_argument("--allowance-seconds", type=float, help=ALLOWANCE_HELP)
    p.add_argument("--source", choices=["attestation", "inspection"])
    p.add_argument("--outcome", choices=["passed", "failed", "timed_out", "skipped", "pending"])
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="Explicit argument vector after --; never read from the plan.")
    p.set_defaults(handler=("checks.implement_verify", "implement_verify"))

    p = sub.add_parser("implement-reanchor", help="Re-anchor a required section's compatibility pair after review "
                                                  "changed its Compatibility declaration.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--section", required=True)
    p.add_argument("--reason", required=True, help="The review finding or ruling that changed the declaration: one "
                                                   "printable line, not a placeholder.")
    p.add_argument("--base", help="Only when the declaration adds source paths: the commit holding their original "
                                  "source, HEAD or an ancestor authored and committed before activation that "
                                  "reproduces every source hash the pair recorded.")
    p.set_defaults(handler=("checks.reanchor", "implement_reanchor"))

    p = sub.add_parser("differential-check", help="Run the declared probes on the base and the change in copies; record divergences.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--base", help="Ref to compare with, through its merge base with HEAD; default the remote default branch.")
    p.add_argument("--timeout", type=float, default=120, help="Seconds per probe run unless the probe sets its own.")
    p.add_argument("--keep-env", action="append", default=[], metavar="NAME",
                   help="Pass this variable to the copies although its name looks secret; repeat for more (recorded by name).")
    p.add_argument("--approve", metavar="SHA256", help="Digest of the probes checked in the listing; nothing runs without it.")
    p.set_defaults(handler=("checks.differential", "run"))

    p = sub.add_parser("performance", help=command_help("performance"))
    p.add_argument("--target-dir", default=".")
    p.add_argument("--base", required=True, help="Baseline revision or PR target branch.")
    p.add_argument("--timeout", type=float, default=60, help="Seconds per check.")
    p.add_argument("--head", help="Candidate revision. Defaults to the working tree.")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--max-memory-bytes", type=int, help="Budget for workload-reported peak memory_bytes.")
    p.add_argument("--max-queries", type=int)
    p.add_argument("--max-network-calls", type=int)
    p.add_argument("--max-slowdown-pct", type=float)
    p.add_argument("argv", nargs=argparse.REMAINDER, help="Explicit trusted probe after --, run in copies.")
    p.set_defaults(handler=("checks.performance", "run"))
