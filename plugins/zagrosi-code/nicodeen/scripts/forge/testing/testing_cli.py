"""The options of the commands that test the tests: sealed tests, planted mistakes, and generated or modelled inputs."""

from __future__ import annotations

import argparse

ADAPTERS = ("project", "tlc", "lean")


def add_commands(sub: argparse._SubParsersAction) -> None:
    _add_sealed_tests(sub)

    p = sub.add_parser("mutation-plan", help="Check planned packages, test runners and mutation tools without running them.")
    p.add_argument("--target-dir", default=".")
    p.add_argument("--file", dest="planned_files", action="append", help="Planned source path, relative to the target. Repeat for more.")
    p.set_defaults(handler=("testing.mutation_plan", "run"))

    p = sub.add_parser("mutation-gate", help="Mutate changed lines in a copy of the target; gate the score at the sealed threshold.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--report", help="Report the command writes, relative to the target: Stryker JSON, PIT mutations.xml or cosmic-ray dump.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds for the baseline or the tool run.")
    p.add_argument("--estimate", action="store_true", help="Count mutants and project the time without writing a record.")
    p.add_argument("--allow-download", action="store_true",
                   help="Allow a temporary npm install of compatible stable Stryker tools for Vitest after approval.")
    p.add_argument("--keep-env", action="append", default=[], metavar="NAME",
                   help="Pass this variable to the copy although its name looks secret; repeat for more (recorded by name).")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="Test command, or the mutation tool's with --report, after --.")
    p.set_defaults(handler=("testing.mutation", "run"))

    p = sub.add_parser("test-gaps", help="Make small mistakes in changed lines, in a copy, and list those no test notices.")
    p.add_argument("--target-dir", default=".")
    p.add_argument("--base", help="Where the change starts. Defaults to where the branch left the default branch.")
    p.add_argument("--file", dest="places", action="append", default=[], metavar="PATH[:FIRST-LAST]",
                   help="Try this whole file, or these lines of it, instead of the change. Repeat for more.")
    p.add_argument("--budget", type=float, default=100, help="Seconds to spend. The default ends before Claude Code stops a command.")
    p.add_argument("--keep-env", action="append", default=[], metavar="NAME",
                   help="Pass this variable to the copy although its name looks secret; repeat for more.")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="The test command, after --.")
    p.set_defaults(handler=("testing.mutation_gaps", "run"))

    _add_properties(sub)


def _add_sealed_tests(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("sealed-tests", help="Seal acceptance tests at Plan; reveal, run and gate them at Finish.")
    actions = parser.add_subparsers(dest="sealed_action", required=True)
    for action, help_text in (("seal", "Archive staged tests and their run command; record only a commitment and counts."),
                              ("reveal", "At Finish, check the commitment and leaks, then write the sealed tests."),
                              ("run", "Run the sealed command over the revealed tests.")):
        p = actions.add_parser(action, help=help_text)
        p.add_argument("--planning-dir", required=True)
        p.add_argument("--target-dir")
        p.set_defaults(handler=("testing.sealed", action))
        if action == "seal":
            p.add_argument("--from", dest="staging", required=True, help="Folder outside the repository holding the staged tests.")
            p.add_argument("--author", required=True, help="Provider and model or agent that wrote the tests.")
            p.add_argument("--reseal-reason", help="Required after implementation starts; recorded in the plan.")
            p.add_argument("--mutation-threshold", type=float, help="Mutation score the Finish gate requires (default 0.6).")
            p.add_argument("command_argv", nargs=argparse.REMAINDER, help="Sealed-test command after --; it must name every sealed file.")
        if action == "run":
            p.add_argument("--timeout", type=float, default=540)


def _add_properties(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("properties", help="Explore a statechart, check a model or inspect local evidence.")
    actions = parser.add_subparsers(dest="property_action", required=True)
    for name, help_text in (
        ("explore", "Exercise bounded histories through a trusted driver."),
        ("formal", "Invoke a project's model checker against an explicit scope."),
        ("replay", "Replay a saved counterexample through a trusted driver."),
        ("status", "Check a local report for source drift without running the driver."),
    ):
        action = actions.add_parser(name, help=help_text)
        action.set_defaults(handler=("testing.properties", "run"))
        action.add_argument("--target-dir", default=".")
        if name in ("explore", "formal"):
            action.add_argument("--spec", required=True, help="Repo-relative statechart JSON.")
        else:
            action.add_argument("--report", required=True, help="JSON saved from a previous check.")
        if name == "formal":
            action.add_argument("--adapter", choices=ADAPTERS, default="project",
                                help="Use a project JSON checker, TLC output or Lean's named axiom report.")
        if name == "explore":
            action.add_argument("--depth", type=int, default=3, help="Maximum actions per history (1–16).")
            action.add_argument("--budget", type=int, default=100, help="Maximum histories (1–1024).")
            action.add_argument("--seed", type=int, default=0, help="Unsigned 32-bit ordering seed.")
        if name != "status":
            action.add_argument("--timeout", type=float, default=60, help="Seconds per invocation (up to 3600).")
            action.add_argument("argv", nargs=argparse.REMAINDER, help="Explicit trusted command after --.")
