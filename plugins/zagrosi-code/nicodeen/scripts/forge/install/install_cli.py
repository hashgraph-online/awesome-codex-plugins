"""The options of the commands about nicodeen itself: install, updates, health, releases and what this machine offers."""

from __future__ import annotations

import argparse

from ..core.shared_options import add_depth, add_profile, add_quality_args, command_help


def _add_codex_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--plugin-root", default=".")
    p.add_argument("--config")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--no-backup", action="store_true")
    p.add_argument("--verify-codex", action="store_true",
                   help="Fail if the codex CLI is unavailable or the installed skills are not visible.")
    p.add_argument("--no-verify-codex", action="store_true", help="Skip codex debug prompt-input verification.")
    p.set_defaults(handler=("install.installation", "install_codex"))


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("doctor", help=command_help("doctor"))
    p.add_argument("--plugin-root")
    add_quality_args(p)
    p.set_defaults(handler=("install.doctor", "doctor"))

    _add_codex_args(sub.add_parser("install-codex", aliases=["install", "install-plugin"], help=command_help("install-codex")))
    _add_codex_args(sub.add_parser("self-update", help=command_help("self-update")))

    p = sub.add_parser("update-check", help=command_help("update-check"))
    p.add_argument("--plugin-root")
    p.add_argument("--config")
    p.set_defaults(handler=("install.installation", "update_check"))

    p = sub.add_parser("auto-update", help=command_help("auto-update"))
    p.add_argument("action", choices=("install", "status", "check", "uninstall"))
    p.set_defaults(handler=("install.automatic_updates", "run"))

    p = sub.add_parser("release-check", help=command_help("release-check"))
    p.add_argument("--plugin-root", default=".")
    p.add_argument("--run-tests", action="store_true")
    p.add_argument("--verbose", action="store_true", help="Include per-check commands and output tails on success.")
    p.set_defaults(handler=("install.installation", "release_check"))

    p = sub.add_parser("capability-inventory", help=command_help("capability-inventory"))
    p.add_argument("--plugin-root")
    p.add_argument("--config")
    p.add_argument("--planning-dir")
    p.set_defaults(handler=("install.capabilities", "capability_inventory"))

    p = sub.add_parser("review-capabilities", help=command_help("review-capabilities"))
    p.add_argument("--planning-dir")
    p.add_argument("--config")
    p.set_defaults(handler=("install.capabilities", "review_capabilities"))

    p = sub.add_parser("workflow-options", help=command_help("workflow-options"))
    p.add_argument("--brief")
    p.add_argument("--spec-file")
    p.add_argument("--planning-dir")
    add_depth(p, None)
    add_profile(p)
    p.set_defaults(handler=("install.capabilities", "workflow_options"))
