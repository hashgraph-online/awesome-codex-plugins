"""The options of the commands that review a change: its diff, its map, findings, packet, reviewers and what prevents a repeat."""

from __future__ import annotations

import argparse

from ..core.shared_options import ALLOWANCE_HELP, command_help

ROLES = ("lookup", "research", "section-review", "whole-review", "test-author", "debug", "user-test", "writer")
PREFERENCES = ("balanced", "speed", "cost", "quality")
LEVELS = ("low", "medium", "high")
MANUAL = ("judgement", "deferred")
METHODS = ("architecture", "types", "static", "regression", *MANUAL)
PLAN_FOLDER_HELP = "Plan folder holding sections/index.md, such as planning/feature."


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("review-diff", help=command_help("review-diff"))
    p.add_argument("--target-dir", default=".")
    p.add_argument("--base", help="Baseline revision or PR target branch.")
    p.add_argument("--timeout", type=float, default=60, help="Seconds per check.")
    revisions = p.add_mutually_exclusive_group()
    revisions.add_argument("--head", help="Candidate revision. Defaults to the working tree.")
    revisions.add_argument("--pr", type=int, help="Read a remote pull request. Requires --base.")
    p.add_argument("--remote", default="origin")
    p.add_argument("--part", type=int, default=1, help="Which part of a large change to show. The first holds the riskiest files.")
    p.add_argument("--digest", help="Stop if the change is no longer the one with this digest, as its first part gave it.")
    p.add_argument("argv", nargs=argparse.REMAINDER, help="Explicit trusted probe after --, run in copies.")
    p.set_defaults(handler=("review.review_diff", "run"))

    p = sub.add_parser("impact", help=command_help("impact"))
    p.add_argument("--target-dir", default=".")
    p.add_argument("--file", dest="source", required=True, help="Source file, relative to the repository.")
    p.add_argument("--symbol", required=True)
    p.set_defaults(handler=("review.review_diff", "impact_command"))

    p = sub.add_parser("doc-check", help=command_help("doc-check"))
    p.add_argument("files", nargs="*", help="Pages to check. Defaults to agent instructions, READMEs and docs.")
    p.add_argument("--target-dir", default=".", help="The project the pages describe.")
    p.set_defaults(handler=("review.doc_check", "run"))

    p = sub.add_parser("review-map", help="Classify changed lines as proven, weak or unproven against the integration receipt.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--base", required=True, help="Commit to measure from, through its merge base with HEAD.")
    p.add_argument("--coverage", action="append", default=[], help="coverage.py JSON, Istanbul JSON or lcov report; repeat to merge.")
    p.add_argument("--mutations", help="Mutation results; default implementation/verification/mutation.json when present.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before a coverage command stops.")
    p.add_argument("--allowance-seconds", type=float, help="Optional total seconds for this plan's checks, as implement-verify takes it.")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="Coverage command after --; {coverage_dir} names its report folder.")
    p.set_defaults(handler=("review.review_map", "run"))

    _add_findings(sub)

    p = sub.add_parser("usertest-exhibit", help="Record a user-test screenshot, clip, transcript or response as a non-verifying exhibit.")
    p.add_argument("--planning-dir", required=True, help=PLAN_FOLDER_HELP)
    p.add_argument("--target-dir", help="Repository the test ran on; default: the plan's target.")
    p.add_argument("--evidence-dir", required=True, help="Evidence folder outside the repository; the file stays there.")
    p.add_argument("--file", dest="exhibit", required=True, help="Exhibit file, relative to --evidence-dir.")
    p.add_argument("--req", action="append", required=True, help="Requirement the exhibit shows, such as REQ-001; repeat for more.")
    p.add_argument("--commit", default="HEAD", help="Commit the test ran on; default HEAD.")
    p.set_defaults(handler=("review.exhibits", "record"))

    p = sub.add_parser("review-packet", help="Write the one-page human review packet from the plan's saved records.")
    p.add_argument("--planning-dir", required=True, help=PLAN_FOLDER_HELP)
    p.add_argument("--target-dir", help="Repository the plan built; default: the plan's target.")
    p.add_argument("--property-report", help="Include a bounded exploration or formal result in the packet.")
    p.add_argument("--outcome-report", help="Summarise local change observations without verification credit.")
    p.add_argument("--performance-report", help="Include a local performance comparison in the packet.")
    p.add_argument("--bundle", help="New or empty folder outside the repository for a shareable copy with its exhibits; nothing is uploaded.")
    p.set_defaults(handler=("review.review_packet", "build"))

    p = sub.add_parser("provider-status", help="Show optional reviewer availability without making model requests.")
    p.add_argument("--check-cli", action="store_true", help="Check native CLI version and review flags using bounded offline help probes.")
    p.add_argument("--check-auth", action="store_true", help="Ask native Codex/Claude CLIs for login status; never read credential stores.")
    p.set_defaults(handler=("review.providers", "provider_status"))

    p = sub.add_parser("provider-review", help="Review one bounded packet using an explicitly selected provider.")
    p.add_argument("--provider", required=True,
                   help="Reviewer from provider-status, or a name paired with --adapter.")
    p.add_argument("--model", help="Exact model ID. Required for API reviewers. Native CLIs may use their default.")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--adapter", help="Explicit JSON argv adapter for an additional provider.")
    p.set_defaults(handler=("review.providers", "provider_review"))

    _add_route_model(sub)
    _add_prevention(sub)


def _add_findings(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("review-findings", help="Check that each review finding cites a location and matching evidence.")
    actions = p.add_subparsers(dest="findings_action", required=True)
    for action, text in (("check", "Mark findings whose location, quotes or receipts do not match the files unsupported."),
                         ("confirm", "Reproduce a finding with a failing check and its expected diagnostic.")):
        p = actions.add_parser(action, help=text)
        p.add_argument("--report", required=True, help="Saved review under the plan's implementation/code_review folder.")
        p.add_argument("--planning-dir", required=True, help=PLAN_FOLDER_HELP)
        if action == "check":
            p.add_argument("--target-dir", help="Repository the findings cite; default: the plan's target.")
        if action == "confirm":
            p.add_argument("--target-dir", required=True, help="Repository the check runs in, as for check.")
            p.add_argument("--finding", required=True, help="Finding ID from check, such as F2.")
            p.add_argument("--expect-failure", help="Exact product failure line (8–500 characters) needed for confirmation.")
            p.add_argument("--timeout", type=float, default=540, help="Seconds before the check stops.")
            p.add_argument("--allowance-seconds", type=float, help=ALLOWANCE_HELP)
            p.add_argument("command_argv", nargs=argparse.REMAINDER, help="Check argv after --; never read from a report.")
        p.set_defaults(handler=("review.review_findings", action))


def _add_route_model(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("route-model", help="Select one model, record a host result or run one approved packet review.")
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--task", help="Stable task or section label for this delegation.")
    parser.add_argument("--complexity", choices=LEVELS, default="low")
    parser.add_argument("--risk", choices=LEVELS, default="low")
    parser.add_argument("--preference", choices=PREFERENCES)
    parser.add_argument("--policy", help="Explicit JSON with preference, tiers and role overrides.")
    parser.add_argument("--model", help="Explicit choice, overriding the policy. Defaults to the active host.")
    parser.add_argument("--provider", help="Pair with --model for a specific reviewer.")
    parser.add_argument("--available-model", action="append", help="Exact model the host permits, repeatable.")
    parser.add_argument("--retry-of", help="A saved failed first attempt for the same task.")
    parser.add_argument("--allow-escalation", action="store_true", help="Approve the single retry.")
    parser.add_argument("--output", help="Save the route or the packet review with its route.")
    packet = parser.add_argument_group("external read-only packet")
    packet.add_argument("--allow-provider", help="One provider the user and host permit to receive this packet.")
    packet.add_argument("--input", help="Send this bounded packet once. Omit for selection only.")
    packet.add_argument("--adapter", help="Explicit adapter for a custom provider.")
    packet.add_argument("--timeout", type=float, default=120)
    observation = parser.add_argument_group("host observation")
    observation.add_argument("--outcome", choices=("succeeded", "failed"))
    observation.add_argument("--observed-model", help="Exact model ID reported by the host, if known.")
    observation.add_argument("--seconds", type=float)
    observation.add_argument("--input-tokens", type=int)
    observation.add_argument("--output-tokens", type=int)
    cost = observation.add_mutually_exclusive_group()
    cost.add_argument("--cost-usd", type=float)
    cost.add_argument("--estimated-cost-usd", type=float)
    parser.set_defaults(handler=("review.routing", "run"))


def _add_prevention(sub: argparse._SubParsersAction) -> None:
    command = sub.add_parser("prevention", help="Link corrections to checks and compare project diagnostics.")
    actions = command.add_subparsers(dest="prevention_action", required=True)
    status_parser = actions.add_parser("status", help="Show current and stale links and recurring causes.")
    status_parser.set_defaults(handler=("review.prevention", "status"))
    parser = actions.add_parser("record", help="Link a confirmed finding to a control or explain the remaining work.")
    parser.set_defaults(handler=("review.prevention", "record"))
    for action in (status_parser, parser):
        action.add_argument("--planning-dir", required=True)
        action.add_argument("--target-dir")
    parser.add_argument("--report", required=True, help="Saved review passed to review-findings check.")
    parser.add_argument("--finding", required=True, help="Confirmed finding ID in the review, e.g. F1.")
    parser.add_argument("--method", required=True, choices=METHODS)
    for field in ("cause", "area", "owner"):
        parser.add_argument(f"--{field}", required=True)
    parser.add_argument("--gap", required=True, help="Remaining risk, or reason and removal condition for a deferral.")
    parser.add_argument("--expect-failure", required=True, help="Exact output line identifying the counterexample.")
    parser.add_argument("--section", help="Section with the captured rerun, required for automated checks.")
    parser.add_argument("--expect-pass", help="Exact line reporting the passing control on the rerun.")
    parser = actions.add_parser("ratchet", help="Fail on new project diagnostics, even when others were fixed.")
    parser.set_defaults(handler=("checks.debt", "ratchet"))
    parser.add_argument("--baseline", required=True, help="Approved project diagnostics JSON.")
    parser.add_argument("--current", required=True, help="Current diagnostics JSON from the same project check.")
