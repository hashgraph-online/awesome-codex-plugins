"""Options that several commands take, and each command's one-line help from the catalog."""

from __future__ import annotations

import argparse

from . import command_catalog as _command_catalog
from . import policy as _policy
from . import quality_profiles as _quality_profiles

ALLOWANCE_HELP = "Optional total seconds for this plan's checks; persists across calls. Raise the total to continue."


def command_help(name: str) -> str | None:
    return _command_catalog.COMMAND_SUMMARIES.get(name)


def add_depth(parser: argparse.ArgumentParser, default: str | None = _policy.DEFAULT_DEPTH) -> None:
    parser.add_argument("--depth", choices=sorted(_policy.DEPTH_MODES), default=default)


def add_profile(parser: argparse.ArgumentParser, default: str | None = "solo", help: str | None = None) -> None:
    parser.add_argument("--profile", choices=sorted(_quality_profiles.QUALITY_PROFILES), default=default, help=help)


def add_quality_args(parser: argparse.ArgumentParser) -> None:
    add_profile(parser)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--export")
    parser.add_argument("--export-format", choices=["jsonl", "sarif"], default="jsonl")


def add_flight_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--flight",
        dest="flight_mode",
        choices=["auto", "strict", "advisory", "off"],
        default="auto",
        help="Run phase-aware flight gates automatically.",
    )
