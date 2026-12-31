"""The options of the commands about a whole project: setup, manifest, ledger, journeys, features, rules, lessons, notes, questions and help."""

from __future__ import annotations

import argparse

from ..core import policy as _policy
from ..core.shared_options import add_depth, add_flight_args, add_quality_args, command_help
from . import rule_limits as _rule_limits


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("project-setup", aliases=["project", "zagrosi-project-setup", "deep-project-setup"], help=command_help("project-setup"))
    p.add_argument("--file", help="Markdown requirements file. Optional when --brief is provided.")
    p.add_argument("--brief", help="Chat-supplied project brief to materialize into requirements.md.")
    p.add_argument("--planning-dir", help="Directory for generated project artifacts when using --brief.")
    add_depth(p)
    p.add_argument("--plugin-root")
    add_flight_args(p)
    p.set_defaults(handler=("project.project_setup", "project_setup"))

    p = sub.add_parser("project-create-dirs", aliases=["zagrosi-project-create-dirs", "deep-project-create-dirs"], help=command_help("project-create-dirs"))
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    add_flight_args(p)
    p.set_defaults(handler=("project.project_setup", "create_split_folders"))

    p = sub.add_parser("lint-interview")
    p.add_argument("--phase", choices=["project", "plan"], required=True)
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("project.projects", "lint_interview"))

    p = sub.add_parser("lint-project-manifest")
    p.add_argument("--planning-dir", required=True)
    add_quality_args(p)
    p.set_defaults(handler=("project.projects", "lint_project_manifest"))

    p = sub.add_parser("project-reverify", help=command_help("project-reverify"))
    p.add_argument("--planning-dir", required=True, help="The project directory, which holds project-manifest.md.")
    p.add_argument("--unit", required=True, help="The unit to re-verify, as the manifest names it.")
    p.add_argument("--section", action="append", default=[],
                   help="A recorded section to rerun; repeat for more. Default: the unit's failing sections, and its "
                        "stale ones that a rerun can settle.")
    p.add_argument("--timeout", type=float, default=540, help="Seconds before each check stops, from 1 to 86400 (default 540).")
    p.add_argument("--approve", metavar="SHA256", help="The checks_sha256 of the listing these reruns match.")
    p.set_defaults(handler=("adopt.adopt_rerun", "run"))

    p = sub.add_parser("project-settle", help=command_help("project-settle"))
    p.add_argument("--planning-dir", required=True, help="The project directory, which holds project-manifest.md.")
    p.add_argument("--change", action="append", required=True, metavar="CODE",
                   help="The code status gives a change in the brief; repeat for more.")
    how = p.add_mutually_exclusive_group(required=True)
    how.add_argument("--respecified", action="store_true", help="The specs now say what the brief says.")
    how.add_argument("--same-meaning", metavar="RULING", help="The user's words, when they rule that nothing has to change.")
    p.add_argument("--touches", action="append", default=[], metavar="REQ-ID",
                   help="Another requirement the new text changes, as the user says; repeat for more.")
    p.set_defaults(handler=("project.ledger", "settle"))

    p = sub.add_parser("journey-status", help="Show the current evidence for each acceptance journey.")
    p.add_argument("--planning-dir", required=True)
    p.add_argument("--target-dir")
    p.add_argument("--section", required=True)
    p.set_defaults(handler=("project.journeys", "status"))

    p = sub.add_parser("help", help="Explore workflows, missing tools and saved work without starting a task.")
    p.add_argument("--target-dir", default=".")
    p.add_argument("--planning-dir", dest="plan_path", help="Inspect this plan instead of discovering candidates.")
    p.add_argument("--question", default="", help="Describe the help you need in your own words.")
    p.add_argument("--topic", help="Select a topic from a previous answer.")
    p.set_defaults(handler=("project.help_project", "run"))

    _add_features(sub)
    _add_handover(sub)
    _add_rules(sub)
    _add_lessons(sub)
    _add_question(sub)


def _add_features(sub: argparse._SubParsersAction) -> None:
    command = sub.add_parser("features", help="Find a project entry point and its current journey evidence.")
    actions = command.add_subparsers(dest="feature_action", required=True)
    for action, help_text in (("check", "Check the map's paths and journey references without running checks."),
                              ("lookup", "Find a name, alias or exact UI route without running the driver.")):
        parser = actions.add_parser(action, help=help_text)
        parser.set_defaults(handler=("project.features", "run"))
        parser.add_argument("--target-dir", default=".", help=f"Project root holding {_policy.FEATURE_MAP}.")
        if action == "lookup":
            parser.set_defaults(handler=("adopt.adopt_lookup", "run"))
            parser.add_argument("query", help="Full feature name, alias or route, or an adopted area, way in or requirement.")


def _add_handover(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("handover", help="Leave a note for the next session, or show the last one with what changed since.")
    actions = parser.add_subparsers(dest="handover_action", required=True)
    save = actions.add_parser("save", help="Save the note of this branch, in a folder that Git ignores.")
    save.add_argument("--target-dir", default=".")
    save.add_argument("--note", required=True, help="The file that holds it, or - for standard input.")
    show = actions.add_parser("show", help="Show the note of this branch, and what changed since.")
    show.add_argument("--target-dir", default=".")
    show.add_argument("--branch", help="Show the note of this branch instead.")
    for action in (save, show):
        action.set_defaults(handler=("project.handover", "run"))


def _add_rules(sub: argparse._SubParsersAction) -> None:
    command = sub.add_parser("rules", help="Select the rules covering touched files; check one verdict per MUST rule.")
    actions = command.add_subparsers(dest="rules_action", required=True)
    descriptions = {"select": "Print, as JSON, the rules, ADRs and lessons that cover the touched files and words, "
                              "MUST and MUST NOT ones first.",
                    "check": "Check one verdict per MUST or MUST NOT rule the plan's change selects at a stage."}
    for action in ("select", "check"):
        parser = actions.add_parser(action, description=descriptions[action])
        parser.set_defaults(handler=("project.rules", f"{action}_command"))
        parser.add_argument("--planning-dir", required=action == "check",
                            help="The plan's folder, whose section titles add words; goes with --stage.")
        parser.add_argument("--stage", choices=_rule_limits.STAGES, required=action == "check",
                            help="plan adds the files the plan's sections own; finish adds the files its change "
                                 "touched.")
        parser.add_argument("--target-dir",
                            help="The project folder; the plan's target, else the current folder, by default.")
        parser.add_argument("--words", default="", help="Text whose words unscoped rules match by title.")
        parser.add_argument("--limit", default=str(_rule_limits.DEFAULT_LIMIT), help=f"Rules to select, 1 to {_rule_limits.MAX_LIMIT}, or all.")
        parser.add_argument("--touched", action="append", default=[], help="A touched path; repeatable.")
        if action == "check":
            parser.add_argument("--verdicts", required=True, help='JSON file holding {"verdicts": [...]}.')


def _add_lessons(sub: argparse._SubParsersAction) -> None:
    lessons = sub.add_parser("lessons", help="Load the lessons a change needs, or add one.").add_subparsers(
        dest="lessons_action", required=True)
    addition = lessons.add_parser("add", description="Write one lesson, once it is known to load and is not said already.")
    addition.set_defaults(handler=("project.lesson_commands", "add_lesson_command"))
    addition.add_argument("--target-dir", help="The project folder that keeps the lessons; the current folder by default.")
    addition.add_argument("--title", required=True, help="The rule in one sentence.")
    addition.add_argument("--applies-when", required=True, help="The work this matters for.")
    addition.add_argument("--retire-when", required=True, help="What makes it needless.")
    addition.add_argument("--text", default="", help="The reason, and the right way.")
    addition.add_argument("--paths", help="Globs the rule covers, separated by commas; ! excludes.")
    addition.add_argument("--level", choices=_rule_limits.LEVELS, help="Make it a rule that plan review and Finish check. Needs --id.")
    addition.add_argument("--id", help="A short name no other rule has.")
    addition.add_argument("--file", help="The area it belongs to, such as jobs for lessons/jobs.md. Defaults to lessons.md.")
    selection = lessons.add_parser(
        "select", description="Print, as JSON, the lessons that apply to the touched files and words, MUST and "
                              f"MUST NOT ones first, within {_rule_limits.LESSON_BUDGET:,} bytes of lesson text.")
    selection.set_defaults(handler=("project.lesson_commands", "lessons_command"))
    selection.add_argument("--target-dir",
                           help="The project folder that keeps the lessons; the current folder by default.")
    selection.add_argument("--touched", action="append", default=[], help="A touched path; repeatable.")
    selection.add_argument("--words", action="append", default=[],
                           help="Text whose words unscoped lessons match by title and applies_when; repeatable.")


def _add_question(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("question", help="Ask the user without stopping, list what waits for them, answer, or say who decides what.")
    actions = parser.add_subparsers(dest="question_action", required=True)
    asked = actions.add_parser("ask", help="Save a question by the policy: only what it names waits for the answer.")
    asked.add_argument("name", help="A few words joined by hyphens, such as return-shipping.")
    asked.add_argument("--path", required=True, help="The project, unit or plan folder it is about.")
    asked.add_argument("--topic", required=True, help="What it is about, from `question policy`, such as money or interface.")
    asked.add_argument("--question", required=True)
    asked.add_argument("--option", action="append", default=[], help="A whole statement that could stand in the brief, then "
                       "'::' and what it changes. The first is your recommendation.")
    asked.add_argument("--requirement", action="append", default=[], help="A REQ-* it settles; repeat for each. Its unit waits.")
    asked.add_argument("--blocks", action="append", default=[],
                       help="Only this UNIT/section of it waits, or another UNIT does, too; repeat for each.")
    listed = actions.add_parser("list", help="What waits for the user, and what was assumed for now.")
    listed.add_argument("--path", help="The project or plan folder; needed only when the repository has several.")
    listed.add_argument("--all", action="store_true", help="Answered ones too.")
    told = actions.add_parser("answer", help="Answer one, or change what was decided for you: only what that changes is built again.")
    told.add_argument("name", help="The question's name, or a decision's DEC-* id.")
    told.add_argument("answer", nargs="+", help="A letter, or your own words.")
    told.add_argument("--path", help="The project, unit or plan folder; needed only when several have a question of that name.")
    told.add_argument("--requirement", action="append", default=[], help="The REQ-* it is about, where the question names none.")
    told.set_defaults(handler=("project.answers", "run"))
    policy = actions.add_parser("policy", help="Say in plain words who decides what here.")
    policy.add_argument("--path", help="A folder of the repository; this one otherwise.")
    for action in (asked, policy):
        action.add_argument("--target-dir", help="The repository whose .nicodeen/config.json holds the policy, if not that of --path.")
    for action in (asked, listed, policy):
        action.set_defaults(handler=("project.question_commands", "run"))
