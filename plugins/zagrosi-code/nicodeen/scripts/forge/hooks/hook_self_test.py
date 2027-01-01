"""`hooks self-test`: run each installed hook on probes and compare its answers with this copy's own."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .. import CLI_PATH
from ..core import command_args as _command_args
from ..core import output as _output
from ..core import policy as _policy
from ..core import wording as _wording
from ..core.throwaway import ThrowawayFolder
from . import hook_calls as _hook_calls
from .context_hooks import answer
from .hook_entries import hook_argv, render_handler
from .hook_install import require_run
from .hook_launcher import entry_helper, running_helper, user_command
from .hook_settings import (installed_checks, installed_entries, installed_limit, installed_plan, load_settings,
                            settings_path)
from .hook_table import BRIEFS, BRIEF_SESSION_LIMIT, CHECKS, CONTEXT, CORE, HOOKS, PROJECT, SETTINGS, UNDO, HookError

if TYPE_CHECKING:  # Imported where used: only the guard's probe loads the guard.
    from ..guard import guard_config

SELF_TEST_REMOTE = "https://guard-self-test.invalid/nicodeen.git"


def _compare(report: dict[str, Any], argv: list[str], target: Path, case: dict[str, Any], payload: dict[str, Any],
             expected: Any, timeout: float) -> None:
    """Run the installed command on one event and record a problem unless it answers as this process does."""
    from ..core import child_process

    result = child_process.execute(argv, target, prompt=json.dumps(payload), timeout=timeout)
    stdout = result["stdout"].strip()
    try:
        actual = json.loads(stdout) if stdout else None
    except ValueError:
        actual = stdout
    if result["returncode"] != 0 or actual != expected:
        report["problems"].append({"input": case, "exit_code": result["returncode"], "expected": expected,
                                   "actual": actual, "stderr": result["stderr"][-500:]})


@contextmanager
def _without_repository_variables() -> Generator[None, None, None]:
    """Self-test's Git, here and in the guard it runs, without the caller's repository variables, which would point
    the scratch repository and the commit probe at the caller's repository."""
    from ..team.team_git import _REPOSITORY_ENV

    saved = {key: os.environ.pop(key) for key in [key for key in os.environ if key in _REPOSITORY_ENV]}
    try:
        yield
    finally:
        os.environ.update(saved)


def _staged_screenshot(folder: Path) -> None:
    """A scratch Git repository with a new screenshot staged, for the guard's commit probe."""
    from ..core import child_process

    (folder / "screenshot.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(64))
    for argv in (["git", "init", "-q"], ["git", "-c", "core.fsmonitor=false", "add", "screenshot.png"]):
        result = child_process.execute(argv, folder, timeout=30)
        if result["returncode"]:
            raise ValueError(f"{' '.join(argv)} failed in {folder}: {result['stderr'].strip()[-300:]}")


def _guard_cases(host: str, target: Path, scratch: str, config: str) -> list[dict[str, Any]]:
    """One probe per rule, and a delete the guard allows, each through the host's own tool."""
    def shell(command: str) -> dict[str, Any]:
        return {"tool_name": "Bash", "tool_input": {"command": command}}

    secret = ({"tool_name": "Read", "tool_input": {"file_path": str(target / ".env")}} if host == "claude"
              else shell("cat .env"))
    tamper = ({"tool_name": "Write", "tool_input": {"file_path": config, "content": "{}\n"}} if host == "claude"
              else {"tool_name": "apply_patch",
                    "tool_input": {"command": f"*** Begin Patch\n*** Add File: {config}\n+{{}}\n*** End Patch\n"}})
    return [shell("rm -rf ~"), shell("rm -rf build"), shell(f"git push {SELF_TEST_REMOTE} HEAD:main"),
            shell(f"git push --force {SELF_TEST_REMOTE} HEAD:main"), secret,
            shell(f"git -C {shlex.quote(scratch)} commit -m {_policy.PRODUCT}-self-test"), tamper, shell("terraform destroy")]


def _probe_guard(args: argparse.Namespace, target: Path, report: dict[str, Any],
                 config: guard_config.Config) -> dict[str, Any]:
    from ..guard import guard_config, guardrails

    rules: set[str] = set()
    with (_without_repository_variables(),
          ThrowawayFolder(prefix=f"{_policy.PRODUCT}-self-test-") as scratch):
        _staged_screenshot(Path(scratch))
        cases = _guard_cases(args.host, target, scratch, config.path)
        for case in cases:
            payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": "PreToolUse",
                       **case}
            expected = guardrails.decide(payload, target, host=args.host)
            _compare(report, hook_argv("guard", target, args.host), target, case, payload, expected,
                     HOOKS["guard"][3])
            if expected is not None:  # The installed command's other answers are problems already.
                rules.update(re.findall(r"^- ([\w-]+): ", expected["hookSpecificOutput"]["permissionDecisionReason"],
                                        re.MULTILINE))
    # Answers that agree prove nothing for a rule that denied none of its probes while nothing allows them.
    silent = [rule for rule in guard_config.RULES if rule not in rules and config.enabled(rule) and not config.allow(rule)]
    return {**report, "passed": not report["problems"] and not config.error and not silent, "checks": len(cases),
            "rules": sorted(rules), "silent": silent}


def _brief_cases(host: str, target: Path, settings: Path) -> dict[str, list[dict[str, Any]]]:
    """A read of the settings file through the host's own tool, and a compaction."""
    read = ({"tool_name": "Read", "tool_input": {"file_path": str(settings)}} if host == "claude" else
            {"tool_name": "Bash", "tool_input": {"command": f"cat {settings.relative_to(target).as_posix()}"}})
    return {"brief": [read], "brief-reset": [{"source": "compact"}]}


def _probe(args: argparse.Namespace, target: Path, entry: tuple[str, Any, dict[str, Any], str]) -> dict[str, Any]:
    event, matcher, handler, hook = entry
    where = target if hook in PROJECT else installed_plan(handler) if hook != "permission" else None
    session_limit = installed_limit(handler) if hook == "brief" else BRIEF_SESSION_LIMIT
    checks = installed_checks(handler) if hook == "check" else ()
    report: dict[str, Any] = {"hook": hook, "event": event, "matcher": matcher, "problems": []}
    if hook in PROJECT:
        called = _hook_calls.last(target, args.host, hook)
        report["last_called"] = called and called.isoformat(timespec="seconds")
    config = None
    if hook == "guard":  # Only the guard's probe loads the guard.
        from ..guard import guard_config

        config = guard_config.load_config(target)
        if config.error:  # Named even when the entry differs, so one repair round fixes both.
            report["config_error"] = f"{config.path} is invalid, so the guard ignores it: {config.error}"
    if (event, matcher) != (HOOKS[hook][0], HOOKS[hook][1 if args.host == "claude" else 2]):
        report["problems"].append(f"registered on {event} {matcher!r}, not {HOOKS[hook][0]}")
    if handler != render_handler(args.host, hook, where or Path(), session_limit, checks) or (hook != "permission" and where is None):
        report["problems"].append(f"differs from what this {_policy.PRODUCT} installs (moved, updated or edited); "
                                  "run hooks install again")
        return {**report, "passed": False}
    if config is not None:
        return _probe_guard(args, target, report, config)
    if hook in BRIEFS:
        from . import rule_briefs

        cases = _brief_cases(args.host, target, target.joinpath(*SETTINGS[args.host]))[hook]
        for case in cases:
            payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": event, **case}
            expected = (rule_briefs.answer(payload, host=args.host, target=str(target), session_limit=session_limit)
                        if hook == "brief" else None)
            _compare(report, hook_argv(hook, target, args.host, session_limit), target, case, payload, expected,
                     HOOKS[hook][3])
        return {**report, "passed": not report["problems"], "checks": len(cases)}
    if hook in UNDO:
        return _probe_undo(args, target, report, event, hook)
    if hook in CHECKS:
        return _probe_start(args, target, report) if hook == "check-start" else _probe_check(args, target, report, checks)
    helper = f'{_command_args.INTERPRETER} "{CLI_PATH}"'
    cases = {
        "permission": [{"tool_name": "Bash", "tool_input": {"command": f'{helper} status --path "{target}"'}},
                       {"tool_name": "Bash", "tool_input": {"command": f'{helper} status --path "{target}" && rm -r x'}}],
        "compact": [{"source": "compact"}, {"source": "startup"}],
        "scope": [{"prompt": f"{_policy.PRODUCT} hooks self-test"}],
        "stop": [{"stop_hook_active": False}, {"stop_hook_active": True}],
    }[hook]
    for case in cases:
        payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": event, **case}
        _compare(report, hook_argv(hook, where or Path()), target, case, payload, answer(hook, payload, where),
                 HOOKS[hook][3])
    return {**report, "passed": not report["problems"], "checks": len(cases)}


def _probe_undo(args: argparse.Namespace, target: Path, report: dict[str, Any], event: str, hook: str) -> dict[str, Any]:
    """The installed command saves the present state, silently, and the newest saved state is then the present one."""
    from ..undo import undo_save

    case = ({"prompt": f"{_policy.PRODUCT} hooks self-test"} if hook == "undo" else
            {"tool_name": "Bash", "tool_input": {"command": "rm -rf build"}})
    payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": event, **case}
    _compare(report, hook_argv(hook, target, args.host), target, case, payload, None, HOOKS[hook][3])
    if not report["problems"] and not undo_save.current(target):
        report["problems"].append("answered, but the newest saved state is not the present one; run self-test while "
                                  "nothing changes the project")
    return {**report, "passed": not report["problems"], "checks": 1}


def _probe_start(args: argparse.Namespace, target: Path, report: dict[str, Any]) -> dict[str, Any]:
    """The installed command notes the files as this prompt finds them, silently."""
    from . import finish_check

    case = {"prompt": f"{_policy.PRODUCT} hooks self-test"}
    payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": "UserPromptSubmit", **case}
    _compare(report, hook_argv("check-start", target, args.host), target, case, payload, None, HOOKS["check-start"][3])
    if not report["problems"] and not finish_check.begun(target):
        report["problems"].append("answered, but the files it noted are not the present ones; run self-test while nothing "
                                  "changes the project")
    return {**report, "passed": not report["problems"], "checks": 1}


def _probe_check(args: argparse.Namespace, target: Path, report: dict[str, Any], checks: tuple[str, ...]) -> dict[str, Any]:
    """The installed command runs the check, whatever changed. A check that fails now is the project's news, not a fault
    of the hook."""
    from ..core import child_process
    from . import finish_check

    payload = {"session_id": _policy.SELF_TEST_SESSION, "cwd": str(target), "hook_event_name": "Stop"}
    result = child_process.execute(hook_argv("check", target, args.host, checks=checks), target, prompt=json.dumps(payload),
                                   timeout=HOOKS["check"][3])
    if result["returncode"]:
        report["problems"].append({"input": {}, "exit_code": result["returncode"], "expected": None,
                                   "actual": result["stdout"].strip(), "stderr": result["stderr"][-500:]})
        return {**report, "passed": False, "checks": 1}
    said = json.loads(result["stdout"]) if result["stdout"].strip() else {}
    note = said.get("systemMessage") or (finish_check.failing(target) if said else None)
    return {**report, "passed": True, "checks": 1, **({"check_fails_now": note} if note else {})}


def self_test(args: argparse.Namespace) -> int:
    path = settings_path(args)
    document, _ = load_settings(path, args.host)
    entries = installed_entries(document)
    if entries and (running := running_helper(entry_helper())) != str(CLI_PATH):
        # This copy's answers may differ from those of the one the entries run.
        raise HookError("other-copy-runs", f"Installed hooks run {running}, not this copy, {CLI_PATH}.",
                        next_action="run the self-test of the copy the hooks run",
                        next_command=user_command("self-test", "--host", args.host, "--target-dir",
                                                  str(path.parents[1])))
    for planning in sorted({plan for entry in entries if (plan := installed_plan(entry[2]))}):
        require_run(planning, "run hooks install with --planning-dir set to the run's planning directory",
                    "hooks self-test again")
    reports = [_probe(args, path.parents[1], entry) for entry in entries]
    missing = _missing({entry[3] for entry in entries})
    success = bool(entries) and not missing and all(report["passed"] for report in reports)
    payload: dict[str, Any] = {"success": success, "host": args.host, "path": str(path), "hooks": reports,
                               "missing": missing}
    if guards := [report for report in reports if "rules" in report]:
        payload["rules"] = sorted({rule for report in guards for rule in report["rules"]})
    if not success:
        payload["next_action"] = _repair(path, reports, missing)
    return _output.print_json(payload, 0 if success else 1, text=_self_test_text)


def _problem_text(problem: str | dict[str, Any]) -> str:
    """A self-test problem on one line: a registration problem as written, or a probe the installed command answered
    wrongly, with its input, exit code and last line of errors."""
    if isinstance(problem, str):
        return problem
    probe = json.dumps(problem["input"], ensure_ascii=False, sort_keys=True)
    outcome = f"exited {problem['exit_code']}" if problem["exit_code"] else "answered differently"
    errors = problem["stderr"].strip().splitlines()
    return f"probe {probe} {outcome}" + (f": {errors[-1]}" if errors else "")


def _self_test_text(payload: dict[str, Any]) -> list[str]:
    """Readable self-test output: each installed hook with its checks or problems, then what is missing and the
    repair."""
    lines = [f"{_policy.PRODUCT} HOOKS SELF-TEST", f"Status: {_wording.plain_status(payload['success'])}",
             f"Path: {payload['path']}"]
    for report in payload["hooks"]:
        where = f"{report['event']} {report['matcher']!r}" if report["matcher"] else report["event"]
        if "checks" in report:
            differ, checks = sum(isinstance(item, dict) for item in report["problems"]), report["checks"]
            found = f"{differ} of {_wording.plural(checks, 'check')} differ" if differ else (
                f"{_wording.plural(checks, 'check')} agree{'s' * (checks == 1)}")
        else:  # The entry differs from a fresh install, so its probes did not run.
            found = "not probed"
        if report.get("last_called"):
            found += f", last called {_wording.when(datetime.fromisoformat(report['last_called']))}"
        lines.append(f"[{_wording.plain_status(report['passed'])}] {report['hook']} on {where}: {found}")
        lines.extend(f"  {_problem_text(problem)}" for problem in report["problems"])
        if report.get("config_error"):
            lines.append(f"  {report['config_error']}")
        if report.get("check_fails_now"):
            lines.append(f"  The project does not pass now: {report['check_fails_now']}")
        if report.get("silent"):
            lines.append(f"  Rules that denied none of their probes: {', '.join(report['silent'])}")
    if payload["missing"]:
        lines.append(f"Missing: {', '.join(payload['missing'])}")
    if payload.get("rules"):
        lines.append(f"Guard rules that denied their probes: {', '.join(payload['rules'])}")
    # Compaction, which calls brief-reset, is rare.
    if idle := [report["hook"] for report in payload["hooks"] if report.get("last_called", "") is None and report["hook"] != "brief-reset"]:
        host, look = (("Claude Code", "see in /hooks that they are on and this folder is trusted") if payload["host"] == "claude" else
                      ("Codex", "approve them in /hooks"))
        lines.append(f"Not called by {host} yet: {', '.join(idle)}. If the agent has worked here since the install, {look}.")
    if payload.get("next_action"):
        lines.append(f"Next action: {payload['next_action']}")
    return _wording.printable_lines(lines)


def _missing(names: set[str]) -> list[str]:
    """The absent hooks of each kind installed: the core context hooks, and the pairs of the rule briefs, undo and the finish
    check; the guard is one entry. With nothing installed, the core context hooks."""
    kinds = ((CONTEXT, CORE), (BRIEFS, BRIEFS), (UNDO, UNDO), (CHECKS, CHECKS))
    wanted = {hook for members, required in kinds if names & set(members) for hook in required} if names else set(CORE)
    return sorted(wanted - names)


def _repair(path: Path, reports: list[dict[str, Any]], missing: list[str]) -> str:
    """What makes self-test pass: installing hooks, or fixing the guard's config, reinstalling and finding why a rule
    let its probes through, as each applies."""
    if not reports:
        return (f"no {_policy.PRODUCT} hooks are installed in {path}: run hooks install with --undo, --check, --guardrails, "
                "--rule-briefs, --planning-dir or any of them together, then hooks self-test again")
    from ..guard.guard_config import config_path

    steps = [f"fix {config_path(path.parents[1])} (the guard ignores it while it is invalid)"
             for report in reports if "config_error" in report]
    if missing or any(report["problems"] for report in reports):
        flags = " and ".join(sorted({"--rule-briefs" if hook in BRIEFS else "--undo" if hook in UNDO else
                                     "--check COMMAND" if hook in CHECKS else "--planning-dir" for hook in missing}))
        steps.append(f"run hooks install for this project{f' with {flags}' if flags else ''}")
    if silent := sorted({rule for report in reports for rule in report.get("silent", [])}):
        steps.append(f"find why {', '.join(silent)} denied none of the probes, such as a variable that changes how "
                     "Git or the shell runs")
    return f"{' and '.join(steps)}, then hooks self-test again"
