"""The options of `implement-evidence-handoff`, the one command that only a detached build has."""

from __future__ import annotations

import argparse

from ..core.shared_options import command_help


class SingleHandoffSectionAction(argparse.Action):
    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str,
        option_string: str | None = None,
    ) -> None:
        if getattr(namespace, self.dest, None) is not None:
            parser.error("privileged evidence handoff accepts exactly one section selector")
        setattr(namespace, self.dest, values)


def add_commands(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("implement-evidence-handoff", help=command_help("implement-evidence-handoff"))
    p.add_argument("--implementation-root", required=True)
    p.add_argument(
        "--section",
        required=True,
        choices=("S26", "S28"),  # Matches the entrypoint's frozen wire selectors.
        action=SingleHandoffSectionAction,
    )
    p.set_defaults(handler=("detached.handoff", "detached_implement_evidence_handoff"))
