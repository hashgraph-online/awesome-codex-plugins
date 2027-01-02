"""The command line: every command runs through `main` and `invoke_command` here.

A command's options stand in its folder's `<folder>_cli.py`, those of `workflow` in `plan/workflow_cli.py`; `handler` there
names the module and the function that answer it. Those modules import no handler, so that a command loads only the
code it runs.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from importlib import import_module
from typing import Any, NoReturn

from . import CLI_PATH, exact_handoff_cli_shape, selects_handoff
from .adopt import adopt_cli
from .changes import changes_cli
from .checks import checks_cli
from .core import agent_view as _agent_view
from .core import command_args as _command_args
from .core import command_catalog as _command_catalog
from .core import models as _models
from .core import output as _output
from .core import policy as _policy
from .core import session as _session
from .core import wording as _wording
from .core.shared_options import command_help
from .delivery import delivery_cli
from .design import design_cli
from .detached import detached_cli
from .hooks import hooks_cli
from .implement import implement_cli
from .implement import session_links as _session_links
from .install import install_cli
from .issues import issues_cli
from .parallel import parallel_cli
from .packages import packages_cli
from .overnight import overnight_cli
from .plan import plan_cli, workflow_cli
from .project import project_cli
from .pull_requests import pull_requests_cli
from .review import review_cli
from .search import search_cli
from .security import security_cli
from .team import command_guard as _command_guard
from .team import team_cli
from .testing import testing_cli
from .undo import undo_cli
from .undo import undo_marks as _undo_marks

# In the order `--help` lists their commands.
FOLDERS = (project_cli, adopt_cli, plan_cli, workflow_cli, implement_cli, parallel_cli, overnight_cli, detached_cli, testing_cli,
           checks_cli, changes_cli, review_cli, pull_requests_cli, issues_cli, delivery_cli, team_cli, search_cli, design_cli,
           security_cli, packages_cli, undo_cli, hooks_cli, install_cli)


def invoke_command(args: argparse.Namespace) -> int:
    module, handler = args.handler
    # Handoff answers in its closed canonical envelope, so its handler applies this rule itself.
    if getattr(args, "implementation_root", None) and module != "detached.handoff":
        from .detached import detached_contract

        try:
            detached_contract.require_detached_host()
        except _models.DetachedImplementationError as exc:
            return _output.print_json(_models.detached_error_payload(exc, mode="detached-frozen"), 1)
    try:
        if "NICODEEN_UNATTENDED" in os.environ:  # `unattended.MARKER`: nobody watches this session.
            from .implement import debugging
            from .overnight import unattended

            planning = None if getattr(args, "target_dir", None) else _command_guard.planning_from_args(args)
            unattended.check(args, planning and debugging.recorded_target(planning))
        _command_guard.check_command(args)
        code = getattr(import_module(f".{module}", __package__), handler)(args)
    except _models.TeamError as exc:
        return _output.print_json({"success": False, "error_code": exc.code,
                                   "error": str(exc), "details": exc.details}, 1)
    except (OSError, RuntimeError, UnicodeDecodeError, json.JSONDecodeError, _models.MutableStateError) as exc:
        # A path or file the command could not use, such as a closed spec. Up to Python 3.12, Path.resolve turns the
        # system's error for a looping link into a RuntimeError.
        cause = exc.__context__ if isinstance(exc, RuntimeError) else exc
        if not isinstance(cause, (OSError, ValueError)):
            raise
        return _output.print_json({"success": False, "error": str(cause)}, 1)
    _session_links.link(args)
    if code == 0:
        _undo_marks.mark(args)
    return code


def command_catalog(args: argparse.Namespace) -> int:
    phase = getattr(args, "phase", None)
    commands = []
    verbose = getattr(args, "verbose", False)
    for item in _command_catalog.COMMAND_CATALOG:
        if phase and item["phase"] != phase and item["phase"] not in {"all", "quality", "utility"}:
            continue
        if verbose:
            commands.append({key: value for key, value in item.items() if key != "verbose_only"})
        elif not item.get("verbose_only"):
            commands.append({key: item[key] for key in ("name", "phase", "summary")})
    start = {"examples_start_with": _wording.shell_command([_command_args.INTERPRETER, str(CLI_PATH)])} if verbose else {}
    return _output.print_json({"success": True, "phase_filter": phase, **start, "commands": commands})


class ZagrosiArgumentParser(argparse.ArgumentParser):
    def _print_message(self, message: str | None, file: Any = None) -> None:
        streams = _session._GATE_STREAMS.get()
        if streams is None:
            super()._print_message(message, file)
        elif message:
            streams[0 if file is sys.stdout else 1].write(message)

    def error(self, message: str) -> NoReturn:
        if self.prog.endswith(" implement-evidence-handoff"):
            raise SystemExit(2)
        super().error(message)


class VersionAction(argparse.Action):
    """`--version`: the release pyproject.toml holds, which both plugin manifests copy."""

    def __init__(self, option_strings: list[str], dest: str, **kwargs: Any) -> None:
        super().__init__(option_strings, dest, nargs=0, default=argparse.SUPPRESS, **kwargs)

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: Any,
        option_string: str | None = None,
    ) -> NoReturn:
        from .install.doctor import release_version
        from .core.storage import current_plugin_root

        findings: list[_models.Finding] = []
        version = release_version(current_plugin_root(), findings)
        if version is None:
            parser.exit(1, f"{findings[0].path}: {findings[0].message}\n")
        parser._print_message(f"{_policy.PRODUCT} {version}\n", sys.stdout)  # as argparse's own version action
        parser.exit()


def build_parser() -> argparse.ArgumentParser:
    parser = ZagrosiArgumentParser(description=f"Helpers for {_policy.PRODUCT} skills")
    parser.set_defaults(func=invoke_command)
    parser.add_argument("--pretty", action="store_true", help="Print a human-readable report instead of JSON.")
    parser.add_argument("--version", action=VersionAction, help=f"Print the {_policy.PRODUCT} version and exit.")
    sub = parser.add_subparsers(dest="command", required=True)
    for folder in FOLDERS:
        folder.add_commands(sub)
    p = sub.add_parser("commands", aliases=["help-commands"], help=command_help("commands"))
    p.add_argument("--phase", choices=sorted({item["phase"] for item in _command_catalog.COMMAND_CATALOG}))
    p.add_argument("--verbose", action="store_true", help="Include aliases and examples.")
    p.set_defaults(handler=("cli", "command_catalog"))
    return parser


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if selects_handoff(raw_args) and not exact_handoff_cli_shape(raw_args):
        return 2
    boundary = raw_args.index("--") if "--" in raw_args else len(raw_args)
    pretty = "--pretty" in raw_args[:boundary]
    full_output = "--full-output" in raw_args[:boundary]
    raw_args = [item for item in raw_args[:boundary] if item not in {"--pretty", "--full-output"}] + raw_args[boundary:]
    parser = build_parser()
    args = parser.parse_args(raw_args)
    local_gates = (
        args.command in _policy.LOCAL_GATE_COMMANDS
        or args.handler[1] in {"project_setup", "plan_setup"}
        or (args.command in {"preflight", "postflight"} and args.phase in {"project", "plan"})
        or (args.command == "preflight" and args.phase == "implement")
    )
    read_cache = local_gates
    pretty = pretty or getattr(args, "pretty", False)
    agent_view = None
    subcommand = raw_args[0]  # implement-progress --command reuses args.command.
    if (not (pretty or full_output) and subcommand in _agent_view.AGENT_VIEW_COMMANDS
            and not getattr(args, "implementation_root", None)):
        from .install.hosts import detect_host

        if detect_host() != "other":
            # Activation follows the setup or record entry that sent this section's packet; next-section always sends it.
            agent_view = {"repeat_packet": subcommand == "implement-setup" and bool(getattr(args, "section", None))}
    token = _session._CLI_CONTEXT.set({
        "parser": parser, "pretty": pretty,
        "full_output": full_output, "agent_view": agent_view,
        "local_gates": local_gates, "texts": {} if read_cache else None,
        "owned_paths": {} if read_cache else None,
    })
    try:
        return args.func(args)
    except _models.PlanningDepthError as exc:
        return _output.print_json({"success": False, "error": str(exc), "error_code": "invalid-planning-depth"}, 1)
    except _models.AmbiguousStateError as exc:
        return _output.print_json({"success": False, **_output.error_fields(exc)}, 1)
    finally:
        _session._CLI_CONTEXT.reset(token)
