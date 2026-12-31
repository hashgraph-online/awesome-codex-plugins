"""The options of the commands that write a plan, check it, cut it into packets and score it."""

from __future__ import annotations

import argparse

from ..core.shared_options import add_depth, add_flight_args, add_profile, add_quality_args, command_help
from . import prompt_texts as _prompt_texts


def add_commands(sub: argparse._SubParsersAction) -> None:
    _add_writing(sub)
    _add_checks(sub)
    _add_packets(sub)
    _add_reports(sub)
    p = sub.add_parser("gate-batch")
    p.set_defaults(handler=("plan.gates", "gate_batch_worker"))


def _add_writing(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("plan-setup", aliases=["plan", "zagrosi-plan-setup", "deep-plan-setup"], help=command_help("plan-setup"))
    p.add_argument("--file", required=True)
    p.add_argument("--plugin-root")
    p.add_argument("--target-dir")
    p.add_argument("--write-evidence", action="store_true")
    p.add_argument("--for-detached", action="store_true", help="Prepare physical artifacts for detached implementation.")
    p.add_argument("--state-first", action="store_true", help="Opt into a lean plan kept as plan.md, status.json and notes.md.")
    p.add_argument("--review-mode", choices=["agent_review", "codex_review", "external_llm", "skip"], default="agent_review")
    p.add_argument("--model", action="append", help="The model writing the plan: the ID the host reports, else the model passed, else host default; repeat for each. Saved when the plan is new.")
    add_depth(p)
    p.add_argument("--sealed-tests", choices=["auto", "on", "off"],
                   help="Require acceptance tests sealed apart from the implementer; auto is on at standard and deep in Git.")
    add_flight_args(p)
    p.set_defaults(handler=("plan.plan_setup", "plan_setup"))

    p = sub.add_parser("codebase-evidence", help=command_help("codebase-evidence"))
    p.add_argument("--target-dir", default=".")
    p.add_argument("--planning-dir")
    p.add_argument("--max-tests", type=int, default=80)
    p.add_argument("--write", action="store_true")
    p.set_defaults(handler=("plan.evidence", "codebase_evidence"))

    p = sub.add_parser("extract-requirements")
    p.add_argument("--file", required=True)
    p.add_argument("--write", action="store_true")
    p.set_defaults(handler=("plan.prompts", "extract_requirements"))

    p = sub.add_parser("examples-round")
    p.add_argument("--planning-dir", required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidates", help="JSON file with interpretations and candidate examples.")
    source.add_argument("--show", action="store_true", help="Show the saved round again.")
    p.set_defaults(handler=("plan.example_rounds", "examples_round"))

    p = sub.add_parser("examples-record")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--answers", required=True, help="JSON file mapping each example ID to its answer.")
    p.set_defaults(handler=("plan.example_rounds", "examples_record"))

    p = sub.add_parser("plan-generate-section-prompts", help=command_help("plan-generate-section-prompts"),
                       aliases=["zagrosi-plan-generate-section-prompts", "deep-plan-generate-section-prompts"])
    p.add_argument("--planning-dir", required=True)
    add_depth(p)
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--all", action="store_true")
    p.set_defaults(handler=("plan.prompts", "deep_plan_generate_section_prompts"))

    p = sub.add_parser("plan-check-sections", aliases=["zagrosi-plan-check-sections", "deep-plan-check-sections"], help=command_help("plan-check-sections"))
    p.add_argument("--planning-dir", required=True)
    p.set_defaults(handler=("plan.prompts", "deep_plan_check_sections"))

    p = sub.add_parser("suggest-section-splits")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--max-files", type=int, default=8)
    p.add_argument("--max-words", type=int, default=700)
    p.set_defaults(handler=("plan.planning_tools", "suggest_section_splits"))

    p = sub.add_parser("write-governance-stubs")
    p.add_argument("--planning-dir", required=True)
    add_depth(p)
    p.set_defaults(handler=("plan.planning_tools", "write_governance_stubs"))

    p = sub.add_parser("migrate")
    p.add_argument("--planning-dir", required=True)
    add_depth(p)
    p.add_argument("--force", action="store_true")
    p.set_defaults(handler=("plan.planning_tools", "migrate"))


def _add_checks(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("preflight", help=command_help("preflight"))
    p.add_argument("--phase", choices=["project", "plan", "implement", "release"], required=True)
    p.add_argument("--file")
    p.add_argument("--brief")
    p.add_argument("--planning-dir")
    p.add_argument("--sections-dir")
    p.add_argument("--target-dir")
    p.add_argument("--plugin-root")
    add_depth(p)
    p.add_argument("--write-evidence", action="store_true")
    p.add_argument("--run-tests", action="store_true")
    add_quality_args(p)
    add_flight_args(p)
    p.set_defaults(handler=("plan.flights", "preflight"))

    p = sub.add_parser("postflight", help=command_help("postflight"))
    p.add_argument("--phase", choices=["project", "plan", "implement", "release"], required=True)
    p.add_argument("--file")
    p.add_argument("--planning-dir")
    p.add_argument("--sections-dir")
    p.add_argument("--target-dir")
    p.add_argument("--plugin-root")
    p.add_argument("--section-file")
    p.add_argument("--diff-file")
    p.add_argument("--staged", action="store_true")
    add_depth(p)
    p.add_argument("--write-report", action="store_true")
    p.add_argument("--run-tests", action="store_true")
    add_quality_args(p)
    add_flight_args(p)
    p.set_defaults(handler=("plan.flights", "postflight"))

    p = sub.add_parser("lint-plan", help=command_help("lint-plan"))
    p.add_argument("--planning-dir", required=True)
    add_depth(p, None)
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_plan"))

    p = sub.add_parser("lint-sections", help=command_help("lint-sections"))
    p.add_argument("--planning-dir", required=True)
    add_depth(p, None)
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_sections"))

    p = sub.add_parser("lint-evidence", help=command_help("lint-evidence"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--min-files", type=int, default=3)
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_evidence"))

    p = sub.add_parser("lint-plan-artifacts")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--for-detached", dest="allow_compact", action="store_false", help="Check physical plan/review compatibility before freezing detached inputs.")
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_plan_artifacts"))

    p = sub.add_parser("lint-artifact-schema")
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_artifact_schema"))

    p = sub.add_parser("lint-review-integration")
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("plan.validation", "lint_review_integration"))

    p = sub.add_parser("lint-implementation-readiness", help=command_help("lint-implementation-readiness"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--max-files", type=int, default=8)
    add_quality_args(p)
    p.set_defaults(handler=("plan.scoring", "lint_implementation_readiness"))

    p = sub.add_parser("planning-consistency", help=command_help("planning-consistency"))
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("plan.planning_tools", "planning_consistency"))

    p = sub.add_parser("traceability", help=command_help("traceability"))
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("plan.traceability", "traceability"))


def _add_packets(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("implementation-packet", help=command_help("implementation-packet"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--section", required=True)
    p.add_argument("--implementation-root", help="Existing external detached implementation root.")
    p.add_argument("--output-dir")
    p.add_argument("--max-words", type=int, default=2000)
    p.set_defaults(handler=("plan.context", "implementation_packet"))

    p = sub.add_parser("context-brief", help=command_help("context-brief"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--section")
    p.add_argument("--lines-per-artifact", type=int, default=20)
    p.add_argument("--max-words", type=int, default=2000)
    p.add_argument("--output")
    p.set_defaults(handler=("plan.context", "context_brief"))

    p = sub.add_parser("context-budget")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--max-words", type=int, default=3000)
    add_quality_args(p)
    p.set_defaults(handler=("plan.context", "context_budget"))

    p = sub.add_parser("assumption-ledger")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--write", action="store_true")
    p.set_defaults(handler=("plan.context", "assumption_ledger"))

    p = sub.add_parser("tdd-skeletons")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--framework", choices=["pytest", "vitest", "go", "rust"], default="pytest")
    p.add_argument("--implementation-root", help="Existing external detached implementation root.")
    p.add_argument("--output-dir")
    p.set_defaults(handler=("plan.context", "tdd_skeletons"))

    p = sub.add_parser("agent-prompts")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--type", choices=["all", *sorted(_prompt_texts.PROMPT_TYPES)], default="all")
    p.set_defaults(handler=("plan.prompts", "agent_prompts"))

    p = sub.add_parser("review-board-prompts")
    p.add_argument("--planning-dir", required=True)
    p.set_defaults(handler=("plan.planning_tools", "review_board_prompts"))


def _add_reports(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("score", aliases=["forge-score"], help=command_help("score"))
    p.add_argument("--planning-dir", required=True)
    add_depth(p)
    p.add_argument("--min-files", type=int, default=3)
    p.add_argument("--max-files", type=int, default=8)
    p.add_argument("--write-history", action="store_true")
    add_quality_args(p)
    p.set_defaults(handler=("plan.scoring", "forge_score"))

    p = sub.add_parser("report")
    p.add_argument("--planning-dir", required=True)
    add_depth(p)
    add_profile(p)
    p.add_argument("--output")
    p.set_defaults(handler=("plan.evaluations", "html_report"))

    p = sub.add_parser("trace-export")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--format", choices=["json", "csv", "md"], default="json")
    p.add_argument("--output")
    add_quality_args(p)
    p.set_defaults(handler=("plan.prompts", "trace_export"))

    p = sub.add_parser("plan-diff")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.set_defaults(handler=("plan.context", "plan_diff"))

    p = sub.add_parser("e2e-trial-record")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--target-repo")
    add_depth(p)
    add_profile(p)
    p.add_argument("--time-to-plan-minutes", type=float)
    p.add_argument("--implementation-success", choices=["unknown", "yes", "no", "partial"], default="unknown")
    p.add_argument("--rework-notes")
    p.add_argument("--notes")
    p.add_argument("--output-dir")
    p.set_defaults(handler=("plan.evaluations", "e2e_trial_record"))

    p = sub.add_parser("eval-suite", help=command_help("eval-suite"))
    p.add_argument("--examples-dir", default="examples")
    add_depth(p)
    add_profile(p)
    p.add_argument("--output")
    p.add_argument("--check-snapshots", action="store_true")
    p.add_argument("--update-snapshots", action="store_true")
    p.set_defaults(handler=("plan.evaluations", "eval_suite"))
