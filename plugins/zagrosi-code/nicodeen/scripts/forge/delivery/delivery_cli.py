"""The options of the commands about delivery: pull requests and their stages, signed statements, certificates and outcomes."""
from __future__ import annotations

import argparse

ARTIFACT_STAGES = ("build", "ci", "deploy", "live", "acceptance")


def add_commands(sub: argparse._SubParsersAction) -> None:
    _add_delivery(sub)
    _add_statements(sub)
    _add_outcomes(sub)


def _add_artifact(actions: argparse._SubParsersAction) -> None:
    parser = actions.add_parser("artifact", help="Record and verify exact release artifacts.")
    commands = parser.add_subparsers(dest="artifact_action", required=True)
    record = commands.add_parser("record", help="Record an artifact for a tracked PR revision.")
    record.add_argument("--target-dir", default=".")
    record.add_argument("--pr", required=True)
    record.add_argument("--sha", required=True, help="Full PR head or recorded landing commit.")
    record.add_argument("--name", required=True, help="Logical artifact name shown in the handoff.")
    record.add_argument("--stage", choices=ARTIFACT_STAGES, required=True)
    record.add_argument("--environment", required=True)
    record.add_argument("--source", required=True, help="Location of the original build or release evidence.")
    record.add_argument("--actor", required=True)
    record.add_argument("--observed-at", help="ISO 8601 timestamp with timezone, default now.")
    verify = commands.add_parser("verify", help="Compare local bytes or a supplied image reference with a receipt.")
    verify.add_argument("--receipt", required=True, help="JSON emitted by delivery artifact record.")
    for command in (record, verify):
        command.set_defaults(handler=("delivery.delivery_artifacts", "run"))
        subject = command.add_mutually_exclusive_group(required=True)
        subject.add_argument("--file", help="Local artifact file to hash.")
        subject.add_argument("--image", help="Published image digest or image name qualified by @sha256:….")


def _add_delivery(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("delivery", help="Track PR stacks, tested commits and delivery evidence locally.")
    actions = parser.add_subparsers(dest="delivery_action", required=True)
    _add_artifact(actions)
    sync = actions.add_parser("sync", help="Read GitHub review, merge and CI evidence into a local PR record.")
    sync.set_defaults(handler=("delivery.delivery_sync", "run"))
    sync.add_argument("--target-dir", default=".")
    sync.add_argument("--pr", required=True, help="Previously tracked GitHub PR number.")
    sync.add_argument("--repo", required=True, help="Explicit GitHub.com OWNER/REPOSITORY.")
    sync.add_argument("--environment", help="Show existing observations for this environment.")
    for name, help_text in (
        ("rehearse", "Merge tracked heads in order on a disposable checkout and run a local check."),
        ("rehearsal-status", "Check whether the last rehearsal still matches the selected revisions."),
    ):
        command = actions.add_parser(name, help=help_text)
        command.set_defaults(handler=("pull_requests.rehearsal", "run"))
        command.add_argument("--target-dir", default=".")
        command.add_argument("--base-ref", required=True, help="Full branch or remote-tracking ref.")
        command.add_argument("--pr", action="append", required=True, help="Repeat in merge order.")
        if name == "rehearse":
            command.add_argument("--timeout", type=float, default=540, help="Check deadline in seconds.")
            command.add_argument("argv", nargs=argparse.REMAINDER, help="Local integration command after --.")
    for name, help_text in (
        ("track", "Register or retarget a PR and its expected base."),
        ("require", "Set the required CI checks or environment sign-offs."),
        ("test", "Record the exact checkout or CI merge tested."),
        ("observe", "Record one independent delivery observation."),
        ("status", "Compare current local refs with recorded evidence."),
    ):
        command = actions.add_parser(name, help=help_text)
        command.set_defaults(handler=("delivery.delivery", "run"))
        command.add_argument("--target-dir", default=".")
        command.add_argument("--pr", required=name != "status", help="Repository-local PR identifier.")
        if name == "track":
            command.add_argument("--head-ref", required=True, help="Full local branch or remote-tracking ref.")
            command.add_argument("--base-ref", required=True, help="Full local branch or remote-tracking ref.")
            command.add_argument("--expected-base", help="Full base commit observed when choosing these refs.")
            command.add_argument("--parent", help="Previously tracked parent PR. Omit for a stack root.")
        if name == "require":
            command.add_argument("--stage", choices=("ci", "acceptance"), required=True)
            selection = command.add_mutually_exclusive_group(required=True)
            selection.add_argument("--name", action="append", help="Required name. Repeat for the complete list.")
            selection.add_argument("--clear", action="store_true", help="Remove requirements from this scope.")
        if name == "test":
            subject = command.add_mutually_exclusive_group(required=True)
            subject.add_argument("--tested-sha", help="Exact commit exercised by the cited external check.")
            subject.add_argument("--group-report", help="Saved result of section-group verify for this PR.")
            subject.add_argument("--checkout", action="store_true", help="Read HEAD and require a clean checkout.")
            command.add_argument("--outcome", choices=("passed", "failed", "skipped"), help="Manual result, default passed. Group reports supply their outcome.")
            command.add_argument("--check", help="Stable name for a manual check, default pr.")
        if name == "observe":
            command.add_argument("--name", help="Required CI check or acceptance sign-off this observation covers.")
            command.add_argument("--stage", choices=("review", "merge", "ci", "deploy", "live", "acceptance"), required=True)
            command.add_argument("--outcome", required=True, help="Stage-specific outcome listed in docs/delivery.md.")
            command.add_argument("--sha", required=True, help="Exact observed commit (landing commit for a merge).")
            command.add_argument("--ref", help="CI run ref, either the tracked PR head or target ref.")
            command.add_argument("--base-sha", help="Exact base SHA used by review or PR CI, or the pre-merge base.")
            command.add_argument("--head-sha", help="Exact source PR head identified by merge evidence.")
        if name in ("test", "observe"):
            command.add_argument("--source", required=True, help="Evidence URL, file reference or other locator.")
            command.add_argument("--actor", required=True, help="Person or system that produced the observation.")
            command.add_argument("--observed-at", help="ISO 8601 timestamp with timezone, default now.")
        if name in ("require", "observe", "status"):
            command.add_argument("--environment", help="Named environment for deploy, live check and acceptance.")
        if name == "status":
            command.add_argument("--format", choices=("json", "markdown"), default="json")
            command.add_argument("--history", action="store_true", help="Include all previous tests and stage observations.")


def _add_statements(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("attest-build", help="Write an in-toto statement binding finished evidence to the Git tree.")
    p.add_argument("--planning-dir", required=True, help="Planning folder of the finished compact plan.")
    p.add_argument("--target-dir", help="Repository root; default: the plan's configured target or the current directory.")
    p.set_defaults(handler=("delivery.attestation", "build"))

    p = sub.add_parser("attest-verify", help="Check statements against the checkout and its records, offline.")
    selected = p.add_mutually_exclusive_group(required=True)
    selected.add_argument("--statement", help="Statement file to verify, relative to the current directory.")
    selected.add_argument("--changed-since", metavar="REV", help="Verify statements added or changed since the merge base.")
    p.add_argument("--target-dir", help="Repository root; default: the work tree holding the current directory.")
    p.add_argument("--require-records", action="store_true", help="Fail when records cannot be rechecked.")
    p.add_argument("--predicate-output", help="Write the verified predicate here for signing.")
    p.set_defaults(handler=("delivery.attestation", "verify"))

    p = sub.add_parser("certificate", help="Render a verified statement as a delivery certificate, or recheck one.")
    actions = p.add_subparsers(dest="certificate_action", required=True)
    p = actions.add_parser("build", help="Write one self-contained HTML certificate a client can read, offline.")
    p.add_argument("statement", help="Statement file, relative to the current directory.")
    p.add_argument("--output", help="Certificate file outside the checkout; default: beside the checkout, named "
                                    "after it and the statement, ending .certificate.html.")
    p.set_defaults(handler=("delivery.certificate", "build"))
    p = actions.add_parser("verify", help="Recheck a certificate's statement and records, then every byte of it.")
    p.add_argument("certificate", help="Certificate file, relative to the current directory.")
    p.add_argument("--statement", help="Check against this statement file instead of the embedded one.")
    p.set_defaults(handler=("delivery.certificate", "verify"))
    for p in actions.choices.values():
        p.add_argument("--target-dir", help="Repository root; default: the work tree holding the current directory.")


def _add_outcomes(sub: argparse._SubParsersAction) -> None:
    group = sub.add_parser("outcomes", help="Evaluate skill trials, measure changes and prepare local handoffs.")
    actions = group.add_subparsers(dest="action", required=True)
    for action, help_text in (
        ("design", "Schedule paired trials with an unrelated control."),
        ("compare", "Compare trial observations against their original design."),
        ("score", "Summarise reported change outcomes with denominators."),
        ("preview", "Draft a feature handoff without posting it."),
        ("intake", "Deduplicate local issue, alert and release events into bounded drafts."),
        ("reproduce", "Run a trusted local driver on disposable copies of one reviewed event's build."),
    ):
        parser = actions.add_parser(action, help=help_text)
        if action in {"design", "compare"}:
            parser.add_argument("--spec", required=True, help="Trial design JSON file.")
            if action == "compare":
                parser.add_argument("--runs", required=True, help="Observed assignments as a JSON array.")
        elif action == "score":
            parser.add_argument("--changes", required=True, help="Change observations as a JSON array.")
        else:
            parser.add_argument("--target-dir", default=".")
            if action in {"intake", "reproduce"}:
                parser.add_argument("--events", required=True, help="Local JSON array with kind, key and revision.")
            if action == "intake":
                parser.add_argument("--handled", help="JSON array of previously handled fingerprints.")
                parser.add_argument("--limit", type=int, default=3, help="Maximum number of drafts (1–25).")
            elif action == "reproduce":
                parser.add_argument("--fingerprint", required=True, help="One fingerprint returned by intake.")
                parser.add_argument("--driver", required=True, help="Reviewed Python file for control and reported cases.")
                parser.add_argument("--expect", required=True, help="Public failure label expected on stdout.")
                parser.add_argument("--proposal", required=True, help="Public proposed change for a confirmed failure.")
                parser.add_argument("--timeout", type=int, default=30, help="Seconds per case (1–60).")
                parser.add_argument("--status", action="store_true", help="Recheck the receipt without running code.")
            else:
                parser.add_argument("--feature", required=True)
                parser.add_argument("--request", required=True, help="Public issue or local request reference.")
                parser.add_argument("--decision", required=True, help="Open question for reviewers.")
        parser.set_defaults(handler=("delivery.outcomes", "run"))
