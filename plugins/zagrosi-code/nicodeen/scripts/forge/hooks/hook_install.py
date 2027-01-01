"""Install and remove nicodeen's hooks in a project's host settings: `hooks install` and `hooks uninstall`."""

from __future__ import annotations

import argparse
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .. import CLI_PATH
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from . import hook_calls as _hook_calls
from .hook_entries import entry_counts, render_group, swap_entries
from .hook_launcher import copies_folder, user_command
from .hook_settings import (installed_entries, installed_limit, installed_plan, load_settings, names_version,
                            settings_path)
from .hook_table import BRIEFS, BRIEF_SESSION_LIMIT, CHECKS, CONTEXT, HOOKS, SETTINGS, UNDO, HookError
from .resume_brief import run_view


def require_run(planning: Path, find: str, again: str) -> None:
    """Refuse a path the context hooks would stay silent on, and say why: `status` reads a run at some of them."""
    from ..implement import status

    _storage.looked_up(planning / "sections")  # An installed hook may name a folder closed since.
    if run_view(planning) is not None:
        return
    silent = "so the context hooks would stay silent"
    if status.detached(str(planning)):
        raise HookError("no-resume-brief", f"The run at {planning} is detached, {silent}.",
                        next_action="read the run with status instead")
    payload = status.status_payload(str(planning), check_fresh=False) if planning.is_dir() else {}
    if payload.get("success"):
        raise HookError("no-resume-brief", f"The plan at {payload['planning_dir']} has no saved progress yet, {silent}.",
                        next_action=f"run plan-setup or implement-setup for the plan, then {again}")
    raise HookError("no-forge-run", f"No {_policy.PRODUCT} run at {planning}, {silent}.",
                    next_action=f"{find}, then {again}")


def _publish(args: argparse.Namespace, path: Path, original: str | None, document: dict[str, Any],
             summary: dict[str, Any], then: Callable[[], None] | None = None, review: str | None = None,
             steps: tuple[str, ...] = ()) -> int:
    """Write the settings file unless this is a dry run, then `then`, then print what changed. `content` is the file's
    text after the command, a dry run's included, and None only with no file and nothing to write; `changes` says
    whether the command changes the file, or would without --dry-run. `next_steps` holds `steps` after `review`, the
    check of the hooks in the host, which it holds only when the file changes."""
    content = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    absent = original is None and not document
    changed = content != original and not absent
    if changed and not args.dry_run:
        _storage.write_bytes(path, content.encode("utf-8"))
    if then is not None and not args.dry_run:
        then()
    if review or steps:
        summary = {**summary, "next_steps": [*([review] if review and changed else []), *steps]}
    return _output.print_json({"success": True, "host": args.host, "path": str(path), "dry_run": args.dry_run,
                               "changes": changed, "written": changed and not args.dry_run,
                               "content": None if absent else content, **summary}, text=_publish_text)


def _publish_text(payload: dict[str, Any]) -> list[str]:
    """Readable install and uninstall output: what the call wrote and what to do next, then the file's text."""
    written = ("yes" if payload["written"] else "no (no change)" if not payload["changes"] else
               "no (dry run; the file would change)")
    lines = [f"{_policy.PRODUCT} HOOKS", f"Status: {_wording.plain_status(payload['success'])}",
             f"Path: {payload['path']}", f"Written: {written}"]
    if hooks := [f"{item['hook']} on {item['event']}" for item in payload.get("hooks", [])]:
        lines.append(f"Hooks: {', '.join(hooks)}")
    for key, label in (("replaced_entries", "Replaced entries"), ("removed_entries", "Removed entries"),
                       ("brief_session_limit", "Brief session limit"), ("guardrails_config", "Guard config"),
                       ("undo_store", "Saved states")):
        if key in payload:
            lines.append(f"{label}: {payload[key]}")
    if payload.get("undo_left_out"):
        from ..undo import undo_plan

        lines.extend(f"Undo leaves out: {line}" for line in undo_plan.reasons(payload["undo_left_out"]))
    if payload.get("checks"):
        lines.append(f"Checked before the agent stops: {', '.join(payload['checks'])}")
    if "push_allow" in payload:
        lines.append(f"Pushes allowed to: {', '.join(payload['push_allow']) or 'none'}")
    if payload.get("push_allow_unlisted"):
        lines.append(f"Origin's push URLs it lacks: {', '.join(payload['push_allow_unlisted'])}")
    if "push_allow_skipped" in payload:
        lines.append(f"Push URLs not read: {payload['push_allow_skipped']}")
    lines.extend(f"Next: {step}" for step in payload.get("next_steps", []))
    if payload["content"] is not None:
        lines += ["", *payload["content"].removesuffix("\n").split("\n")]
    return _wording.printable_lines(lines)


def _seed(target: Path, settings: Path) -> tuple[dict[str, Any], Callable[[], None] | None]:
    """The guard's config as install reports it and, while the config is absent, the write that creates it with
    `origin`'s push URLs, so the guard does not deny every push. When Git cannot read them, as without a repository
    or `origin`, it allows no push, as a missing config does, and the file the guard's denials name exists for the
    user to fill. An existing config is never rewritten, so neither a later install nor an agent changes what the
    user allows; the report names the `origin` URLs it lacks instead. Install runs the write after `settings` holds
    the guard, so a failed install never leaves a config alone."""
    from ..guard import guard_config, guard_push
    from ..guard.shell_words import GuardError

    config, rule = guard_config.load_config(target), guard_config.RULES[1]
    report: dict[str, Any] = {"guardrails_config": config.path, "push_allow": config.allow(rule)}
    if config.error:  # The guard ignores it until the user fixes it.
        return {**report, "push_allow_skipped": f"{config.path} is invalid and stays as it is: {config.error}"}, None
    try:
        urls = guard_push.unlisted_origin_urls(target)
    except GuardError as exc:
        urls, report = [], {**report, "push_allow_skipped": f"origin's push URLs could not be read: {exc}"}
    if os.path.lexists(config.path):
        return {**report, **({"push_allow_unlisted": urls} if urls else {})}, None
    content = json.dumps({"version": 1, "rules": {rule: {"allow": urls}}}, indent=2, ensure_ascii=False) + "\n"

    def create() -> None:
        try:
            _storage.write_bytes(Path(config.path), content.encode("utf-8"))
        except OSError as exc:
            raise HookError("guardrails-config-failed",
                            f"{settings} holds the guard, but {config.path} could not be created: {exc}. Until it "
                            "exists, the guard denies every push; install again with --guardrails to retry.",
                            path=str(settings)) from exc

    return {**report, "push_allow": urls}, create


def install(args: argparse.Namespace) -> int:
    if args.stop_gate and not args.planning_dir:
        raise HookError("stop-gate-needs-planning-dir", "The Stop gate reads a run: pass --planning-dir with --stop-gate.")
    if args.brief_session_limit is not None and not args.rule_briefs:
        raise HookError("brief-limit-needs-rule-briefs", "--brief-session-limit sets the rule briefs' limit: pass "
                                                         "--rule-briefs with it.")
    checks = tuple(check.strip() for check in args.check)
    if any(not check or "\n" in check for check in checks):
        raise HookError("check-not-one-line", "--check takes one command on one line, such as \"npm test\".")
    if not (args.planning_dir or args.guardrails or args.rule_briefs or args.undo or checks):
        raise HookError("nothing-to-install", "Pass --undo to save the files before each prompt, --check with a command that "
                                              "must pass before the agent stops, --guardrails to install the guard, "
                                              "--rule-briefs to install the rule briefs, --planning-dir to install the "
                                              "context hooks, or any of them together.")
    path = settings_path(args)
    target = path.parents[1]
    chosen: list[tuple[str, Path]] = []
    if args.planning_dir:
        planning = _storage.absolute_path_no_follow(args.planning_dir)
        require_run(planning, "pass --planning-dir the run's planning directory, the one status reads",
                    "install again")
        chosen += [(hook, planning) for hook in CONTEXT if hook != "stop" or args.stop_gate]
    if args.guardrails:
        chosen.append(("guard", target))
    if args.rule_briefs:
        chosen += [(hook, target) for hook in BRIEFS]
    if args.undo:
        chosen += [(hook, target) for hook in UNDO]
    if checks:
        chosen += [(hook, target) for hook in CHECKS]
    document, original = load_settings(path, args.host)
    # Only the kinds this install writes are replaced; each other kind keeps its entries.
    replaced = {*(CONTEXT if args.planning_dir else ()), *(("guard",) if args.guardrails else ()),
                *(BRIEFS if args.rule_briefs else ()), *(UNDO if args.undo else ()), *(CHECKS if checks else ())}
    session_limit = args.brief_session_limit
    if session_limit is None:  # A reinstall keeps the limit the installed brief carries.
        session_limit = next((installed_limit(handler) for *_, handler, hook in installed_entries(document)
                              if hook == "brief"), BRIEF_SESSION_LIMIT)
    installed = swap_entries(document, replaced, [(HOOKS[hook][0], hook, render_group(args.host, hook, where, session_limit, checks))
                                                  for hook, where in chosen])
    seeded, create_config = _seed(target, path) if args.guardrails else ({}, None)
    before = installed_entries(document)

    def written() -> None:
        _hook_calls.forget(target, args.host, {entry[3] for entry in installed_entries(installed) if entry not in before})
        if create_config is not None:
            create_config()

    review = ("Claude Code runs project hooks once the folder is trusted; check them with /hooks."
              if args.host == "claude" else
              "Codex skips new or changed hooks until you trust them by hash: open /hooks to review them.")
    self_test = user_command("self-test", "--host", args.host, "--target-dir", str(target))
    return _publish(args, path, original, installed, {
        "hooks": [{"hook": hook, "event": HOOKS[hook][0], "matcher": HOOKS[hook][1 if args.host == "claude" else 2]}
                  for hook, _ in chosen],
        # The entries of the kinds written, Forge-era ones included, that this install changed or dropped.
        "replaced_entries": (entry_counts(document, replaced) - entry_counts(installed, replaced)).total(),
        **({"brief_session_limit": session_limit} if args.rule_briefs else {}),
        **(_first_state(target, path, args.dry_run) if args.undo else {}),
        **(_first_check(target, path, checks, args.dry_run) if checks else {}),
        **seeded}, written, review, (f"Prove the hooks answer{', which runs the check once' if checks else ''}: {self_test}",))


def _first_check(target: Path, settings: Path, checks: tuple[str, ...], dry_run: bool) -> dict[str, Any]:
    """The finish check's start: the files as they stand count as checked, so the first run follows a change."""
    from . import finish_check

    if not dry_run:
        try:
            finish_check.start(target, checks)
        except (OSError, ValueError) as exc:
            raise HookError("check-cannot-start", f"The files of {target} could not be read into its state, so {settings} stays "
                                                  f"as it was: {exc}", **getattr(exc, "details", {})) from exc
    return {"checks": list(checks)}


def _first_state(target: Path, settings: Path, dry_run: bool) -> dict[str, Any]:
    """The project's first saved state, which reads every file; later ones read only what changed. Taken before the hooks
    are written, it also shows that they will work here."""
    from ..undo import undo_plan, undo_save

    if dry_run:
        return {}
    try:
        state, facts, store = undo_save.save(target, "saved", "undo turned on")
    except (OSError, ValueError) as exc:
        raise HookError("undo-cannot-save", f"No state of {target} could be saved, so {settings} stays as it was: {exc}",
                        **getattr(exc, "details", {})) from exc
    return {"undo_state": state["id"], "undo_store": str(store.folder), "undo_left_out": undo_plan.by_reason(facts["left_out"])}


def uninstall(args: argparse.Namespace) -> int:
    path = settings_path(args)
    document, original = load_settings(path, args.host)
    names = (*(("guard",) if args.guardrails else ()), *(BRIEFS if args.rule_briefs else ()),
             *(UNDO if args.undo else ()), *(CHECKS if args.check else ())) or tuple(HOOKS)
    return _publish(args, path, original, swap_entries(document, names),
                    {"removed_entries": sum(entry[3] in names for entry in installed_entries(document))},
                    lambda: _hook_calls.forget(path.parents[1], args.host, names))


def reinstall_notice(target: str) -> str:
    """What `team status`, the first command of a run in a Git project, says about hooks an older release installed
    there: their entries name one version's folder of this copy's plugin cache, which an update removes. Entries naming
    another host's cache are left to that host's copy, and settings it cannot read to self-test."""
    from ..project import help_project

    copies, notices = copies_folder(CLI_PATH), []
    for host in SETTINGS if copies else ():
        try:
            path = settings_path(argparse.Namespace(host=host, target_dir=target))
            entries = [(name, handler) for *_, handler, name in installed_entries(load_settings(path, host)[0])]
            pinned = {name for name, handler in entries if names_version(handler, copies.parents[1])}
            plan = next((plan for _, handler in entries if (plan := installed_plan(handler)) and (
                help_project.has_plan(plan) or (plan / "project-manifest.md").is_file())), None)
            kinds = {name for name, _ in entries if plan or name not in CONTEXT}  # `install` refuses a missing run.
            if not pinned & kinds:
                continue
            flags = [*(["--planning-dir", str(plan)] if plan else []), *(["--stop-gate"] if "stop" in kinds else []),
                     *(["--guardrails"] if "guard" in kinds else []),
                     *(["--rule-briefs"] if kinds & set(BRIEFS) else []), *(["--undo"] if kinds & set(UNDO) else [])]
            command = user_command("install", "--host", host, "--target-dir", str(path.parents[1]), *flags)
        except (OSError, ValueError, RuntimeError):
            continue
        notices.append(f"{_policy.PRODUCT}'s hooks in {path} name one version's folder and stop working once an update "
                       f"removes it. Ask the user to run this once; later updates need nothing: {command}")
    return "\n".join(notices)
