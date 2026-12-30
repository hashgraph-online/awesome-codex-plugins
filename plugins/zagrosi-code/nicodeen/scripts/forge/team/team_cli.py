"""The `team` commands with their options, the same for Codex and Claude Code, and the options of `section-group`."""
from __future__ import annotations

import argparse


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("team", help="Coordinate work with engineers using the same Git repository.")
    actions = parser.add_subparsers(dest="team_action", required=True)
    descriptions = {
        "request": "Ask a specific task to check a commit or section.",
        "inbox": "Show outstanding requests and sent results.",
        "ack": "Accept one addressed request.",
        "result": "Return one result for an accepted request.",
        "init": "Create a shared work board and discovery file.",
        "join": "Opt this clone into an existing board.",
        "status": "Read active tasks and visibility freshness.",
        "prepare": "Prepare a committed shared plan in a private execution workspace.",
        "start": "Announce work and atomically reserve its paths.",
        "update": "Refresh your task, scope or handoff note.",
        "check": "Check current ownership before work.",
        "finish": "Release your task and preserve its delivery note.",
        "recover": "Take an explicitly agreed handoff at an observed revision.",
        "retry": "Reconcile or retry the exact pending publication.",
        "leave": "Disconnect local participation; preserve remote history.",
        "migrate": "Move a Forge-era board to the current ref in one atomic push; teammates then need nicodeen.",
    }
    for action, help_text in descriptions.items():
        command = actions.add_parser(action, help=help_text)
        command.add_argument("--target-dir", default=".")
        command.set_defaults(handler=("team.team_commands", "run"))
        if action in {"init", "join"}:
            command.add_argument("--remote", default="origin")
            command.add_argument("--name", required=True)
        if action == "status":
            command.add_argument("--offline", action="store_true")
        if action == "leave":
            command.add_argument("--abandon", action="store_true", help="Forget local participation without releasing remote claims.")
        if action == "request":
            command.add_argument("--to", required=True, help="Recipient session ID.")
            command.add_argument("--to-generation", required=True, help="Recipient generation from team status.")
            command.add_argument("--key", required=True, help="Stable request key for retries.")
            link = command.add_mutually_exclusive_group(required=True)
            link.add_argument("--commit")
            link.add_argument("--section")
            command.add_argument("--enable-inbox", action="store_true")
            command.add_argument("--expect", help="Reviewed board revision for the first request.")
        if action in {"request", "result"}:
            command.add_argument("--text", required=True)
        if action in {"ack", "result"}:
            command.add_argument("--request", required=True)
        if action in {"update", "check", "finish", "recover", "inbox", "request", "ack", "result"}:
            command.add_argument("--session", required=True)
            command.add_argument("--generation", required=action != "recover")
        if action in {"start", "update", "check"}:
            command.add_argument("--path", action="append")
            command.add_argument("--planning-dir")
            selection = command.add_mutually_exclusive_group()
            selection.add_argument("--section")
            selection.add_argument("--sections", nargs="+", help="Reserve the union of these sections.")
        if action == "prepare":
            command.add_argument("--planning-dir", required=True)
        if action == "start":
            command.add_argument("--task", required=True)
        if action in {"start", "update"}:
            command.add_argument("--upgrade-protocol", action="store_true",
                                 help="Publish protocol v2; all participants need a compatible nicodeen client.")
            command.add_argument("--expect", help="Exact v1 board revision reviewed for this protocol upgrade.")
        if action in {"start", "update", "recover"}:
            command.add_argument("--host", choices=["codex", "claude", "other"], default=None)
        if action == "update":
            command.add_argument("--state", choices=["planning", "working", "blocked", "review", "handoff"])
        if action in {"update", "finish"}:
            command.add_argument("--note", required=action == "finish")
        if action == "migrate":
            command.add_argument("--expect", required=True, help="Exact Forge-era board revision reviewed for this move.")
        if action == "recover":
            command.add_argument("--expect", required=True, help="Exact board revision reviewed for this handoff.")
            command.add_argument("--reason", required=True)

    _add_section_group(sub)


def _add_section_group(sub: argparse._SubParsersAction) -> None:
    command = sub.add_parser("section-group", help="Hand off and verify selected sections on an exact Git tree.")
    actions = command.add_subparsers(dest="group_action", required=True)
    for action in ("create", "inspect", "verify"):
        parser = actions.add_parser(action)
        parser.set_defaults(handler=("team.section_groups", "run"))
        parser.add_argument("--target-dir", default=".")
        if action == "create":
            parser.add_argument("--planning-dir", required=True)
            parser.add_argument("--pr", help="Pull request identifier for reporting.")
            parser.add_argument("--sections", nargs="+", required=True)
        else:
            parser.add_argument("--handoff", required=True)
        if action == "verify":
            parser.add_argument("--omit-output", action="store_true", help="Omit stdout and stderr from the receipt.")
            parser.add_argument("--timeout", type=int, default=540)
            parser.add_argument("argv", nargs=argparse.REMAINDER)
