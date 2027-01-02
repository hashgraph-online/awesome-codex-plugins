"""The options of the commands that build a plan: setup, the next section, progress, records, small changes, debugging and status."""

from __future__ import annotations

import argparse

from ..core import policy as _policy
from ..core.shared_options import (ALLOWANCE_HELP, add_depth, add_flight_args, add_profile, add_quality_args,
                                   command_help)

SAVED_PROFILE = "Use the saved mutable profile when omitted; new and detached workflows default to solo."


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("status", help=command_help("status"))
    p.add_argument("--path", "--planning-dir", dest="path", required=True,
                   help="A plan's planning directory, or a project's folder holding project-manifest.md for its ledger.")
    p.set_defaults(handler=("implement.status", "status"))

    p = sub.add_parser("implement-setup", aliases=["implement", "zagrosi-implement-setup", "deep-implement-setup"], help=command_help("implement-setup"))
    p.add_argument("--sections-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--section", help="Activate a ready mutable section; defaults to the next section.")
    p.add_argument("--plugin-root")
    p.add_argument("--implementation-root", help="External state/review/evidence/pinner root; activates detached frozen-planning mode.")
    p.add_argument("--admission-pinner", help="External canonical admission pinner required with --implementation-root.")
    p.add_argument("--expected-admission-pinner-sha256", help="Exact complete-file sha256 identity required for --admission-pinner.")
    p.add_argument("--expected-implement-tool-sha256", help="Exact complete-file sha256 of the running scripts/zagrosi_skills.py required in detached mode.")
    p.add_argument("--expected-implement-skill-sha256", help=f"Exact complete-file sha256 of skills/{_policy.SKILLS['implement']}/SKILL.md required in detached mode.")
    p.add_argument("--expected-implement-test-sha256", help="Exact complete-file sha256 of tests/test_zagrosi_skills.py required in detached mode.")
    add_depth(p)
    add_profile(p, None, SAVED_PROFILE)
    add_flight_args(p)
    p.set_defaults(handler=("implement.implement_setup", "implement_setup"))

    p = sub.add_parser("next-section", help=command_help("next-section"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    add_profile(p, None)
    p.add_argument("--max-words", type=int, default=2000, help="Complete section context budget; oversized packets include an adjusted retry.")
    p.add_argument("--implementation-root", help="External detached implementation root created by implement-setup.")
    p.set_defaults(handler=("implement.scheduling", "next_section"))

    p = sub.add_parser("implement-progress", help=command_help("implement-progress"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--implementation-root", help="External detached implementation root created by implement-setup.")
    p.add_argument("--section", required=True)
    p.add_argument("--stage", choices=["started", "red", "green", "refactor", "review", "verified", "recorded", "baseline", "done",
                                       "blocked", "disputed", "amended"],
                   required=True, help="baseline and done apply to state-first plans. blocked and disputed end an ordinary "
                                       "section unproven: they need --reason and --receipt, --requirement or both. amended "
                                       "records a contract change made after review or a ruling: it needs --reason, "
                                       "unless a rerun only binds the step an earlier run saved.")
    p.add_argument("--command")
    p.add_argument("--result")
    p.add_argument("--notes")
    p.add_argument("--reason", help="Blocked or disputed: one line, not a placeholder, saying why the section cannot "
                                    "be done as written. "
                                    "Amended: the review finding or ruling that changed the contract.")
    p.add_argument("--receipt", help="Blocked or disputed: this section's current implement-verify receipt, failed or "
                                     "timed out against current inputs.")
    p.add_argument("--requirement", help="Blocked or disputed: a REQ-* this section names that it cannot meet as written.")
    p.add_argument("--file", action="append", dest="files", default=[],
                   help="State-first done: files the section changed; defaults to files changed since the last status write.")
    p.add_argument("--review-status", choices=["pass", "fixed", "blocked"], help="State-first done: the review verdict.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before a state-first check stops.")
    p.add_argument("--allowance-seconds", type=float, help="Optional total seconds for this plan's checks; persists across calls.")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="State-first baseline or done: the check after --.")
    p.set_defaults(handler=("implement.progress", "implement_progress"))

    p = sub.add_parser("implement-record-section", help=command_help("implement-record-section"),
                       aliases=["zagrosi-implement-record-section", "deep-implement-record-section"])
    p.add_argument("--sections-dir", required=True)
    p.add_argument("--section", required=True)
    p.add_argument("--commit")
    p.add_argument("--notes")
    p.add_argument("--file", action="append", dest="files_changed", default=[])
    p.add_argument("--test-file", action="append", dest="test_files", default=[])
    p.add_argument("--review-artifact", action="append", dest="review_artifacts", default=[])
    p.add_argument("--review-status", choices=["pass", "fixed", _policy.DEFERRED_REVIEW, "blocked"],
                   help=f"{_policy.DEFERRED_REVIEW}: a lean plan with several sections leaves this section's fresh "
                        "review to the whole-change review.")
    p.add_argument("--model", action="append", help="The model that wrote the section: the ID the host reports, else the model passed, else host default; repeat for each.")
    p.add_argument("--review-model", action="append", help="The section reviewer's model: the ID the host reports, else the model passed, else host default; repeat for each.")
    p.add_argument("--evidence-row", action="append", dest="evidence_rows", default=[], help="Detached canonical evidence binding as lower_snake_name=path.")
    p.add_argument("--verification", action="append", default=[])
    p.add_argument("--verification-outcome", choices=["passed", "failed", "timed_out", "skipped", "pending"])
    p.add_argument("--verification-source", choices=["attestation", "inspection"])
    p.add_argument("--verification-receipt", help="Fresh section receipt produced by implement-verify.")
    p.add_argument("--red-waiver", nargs=2, metavar=("KIND", "REASON"),
                   help="Record why no captured red run precedes the green: KIND docs, config, refactor or manual.")
    p.add_argument("--commit-status")
    p.add_argument("--target-dir")
    add_depth(p)
    add_profile(p, None, SAVED_PROFILE)
    p.add_argument("--write-report", action="store_true")
    p.add_argument("--implementation-root", help="External detached implementation root created by implement-setup.")
    add_flight_args(p)
    p.set_defaults(handler=("implement.record_section", "record_section"))

    p = sub.add_parser("section-estimates")
    p.add_argument("--planning-dir", required=True)
    p.set_defaults(handler=("implement.scheduling", "section_estimates"))

    p = sub.add_parser("lint-implementation-state")
    p.add_argument("--sections-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("implement.state", "lint_implementation_state"))

    p = sub.add_parser("build-report", help="Summarize recorded checks, review rounds and model usage.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--section", action="append", default=[], help="Limit reporting to this section (repeatable).")
    p.add_argument("--group", action="append", default=[], metavar="HANDOFF", help="Select a section-group handoff or verification.")
    p.add_argument("--usage", nargs=2, action="append", default=[], metavar=("SCOPE", "FILE"))
    p.add_argument("--review", nargs=2, action="append", default=[], metavar=("SCOPE", "FILE"))
    p.set_defaults(handler=("implement.build_measurements", "run"))

    p = sub.add_parser("direct", help="Run a small change as one record: red, green, integration and review.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--stage", choices=["start", "red", "baseline", "green", "integration", "review", "convert"], required=True)
    p.add_argument("--request", help="start: the change, verbatim.")
    p.add_argument("--target-dir", help="start: the Git target; defaults to the current directory.")
    p.add_argument("--notes", help="review: 'Whole-change rulings: <model>: <rulings>' or 'Not reviewed: <reason>'; "
                   "captured stages: an optional note.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before a check stops.")
    p.add_argument("--allowance-seconds", type=float, help="Optional total seconds for this record's checks; persists across calls.")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help="red, baseline, green and integration: the check after --.")
    p.set_defaults(handler=("implement.direct_stages", "run"))

    p = sub.add_parser("debug-record", help=command_help("debug-record"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir", help="Where captured commands run; defaults to the implement-setup target, else the working directory.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before a captured command stops.")
    p.add_argument("--allowance-seconds", type=float, help=ALLOWANCE_HELP)
    entry = p.add_mutually_exclusive_group(required=True)
    for kind, text in (("symptom", "Expected against observed behavior; its failing command follows --."),
                       ("hypothesis", "A possible cause; needs --falsifier."),
                       ("evidence", "What you changed or observed; optionally --about and --verdict, and a command after --."),
                       ("cause", "The root cause and how it produces the symptom; needs --cites."),
                       ("fix", "A fix attempt; its check follows --, or --failed."),
                       ("escalation", "The decision after failed fixes; needs --route."),
                       ("lesson", "What would have caught this earlier; needs --applies-when.")):
        entry.add_argument(f"--{kind}", metavar="TEXT", help=text)
    p.add_argument("--falsifier", help="Hypothesis: an observation that would rule it out.")
    p.add_argument("--rank", type=int, help="Hypothesis: 1 is the most likely; defaults after the case's last.")
    p.add_argument("--about", help="Evidence: the hypothesis it tests, such as H1.")
    p.add_argument("--verdict", choices=["supports", "refutes"], help="Evidence: what it shows about --about.")
    p.add_argument("--cites", action="append", default=[], help="Cause: evidence that shows it, such as E2; repeatable.")
    p.add_argument("--failed", action="store_true", help="Fix: a failure seen without a capture, such as a broken check.")
    p.add_argument("--req", help="Fix: the requirement it restores, such as REQ-003; required with a check when the plan lists requirements.")
    p.add_argument("--spec-delta", action="store_true", help="Fix: the requirement itself changed under ## Spec deltas in the spec.")
    p.add_argument("--route", choices=["design", "model", "user"], help="Escalation: what happens next.")
    p.add_argument("--applies-when", help="Lesson: the code or situation it applies to.")
    p.add_argument("command_argv", nargs=argparse.REMAINDER, help=f"The command {_policy.PRODUCT} runs for --symptom, --evidence or --fix.")
    p.set_defaults(handler=("implement.debugging", "debug_record"))
