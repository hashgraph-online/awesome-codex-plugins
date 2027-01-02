"""Opt-in safety guardrails: PreToolUse rules answered by code, never by a model.

The guard reads one host event and denies the call with a reason, or stays silent. It never allows or asks, so the
host's permissions and the other hooks decide everything it leaves alone. Shell analysis is best effort:
interpreters, scripts, MCP tools and calls a host never routes through PreToolUse stay unread, as the hooks
reference says.
"""

from __future__ import annotations

import json
import os
import re
import stat
import threading
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..core import policy as _policy
from .guard_config import RULES, Config, runtime
from .guard_context import PLAINLY, Context, Finding, acts, sentence
from .guard_delete import delete_rule, deletes
from .guard_secrets import secret_rule
from .guard_tamper import tamper_rule
from .guard_text import PLAIN_READERS, cli_words
from .shell_state import Shell
from .shell_words import GuardError

ERROR_RULE = "guard-error"
SELF_TEST_SESSION = _policy.SELF_TEST_SESSION
DEADLINE = 20.0  # Seconds, under the 30 s hook timeout install sets: a host timeout lets the call through.
INPUT_LIMIT = 32 * 1024 * 1024
LOGGED_INPUT = 2000

_WIPE_SAFE = (PLAIN_READERS | {"git"}) - {"sls"}  # `sls` is Serverless too.


def _error(detail: Any) -> Finding:
    return Finding(ERROR_RULE, f"the guard could not check this call: {sentence(detail)}", PLAINLY * isinstance(detail, GuardError)
                   + "the user fixes the cause, or removes the guard by running hooks uninstall --guardrails")


def _reason(tool: str, findings: list[Finding], config: Config | None, note: str) -> str:
    """`<product> guardrails denied this <tool> call:`, why `C` was ignored, one line per rule naming up to two more
    of its findings, then where the denial was logged."""
    lines = [f"{_policy.PRODUCT} guardrails denied this {tool} call:"]
    if config is not None and config.error:  # First, as it explains reasons that contradict the file.
        lines.append(f"config ignored: {sentence(config.error)}")
    by_rule: dict[str, list[Finding]] = {}
    for finding in findings:
        by_rule.setdefault(finding.rule, []).append(finding)
    for rule, group in by_rule.items():
        # A finding no allow entry can pass leads, so its hint holds for the whole group.
        lead = next((finding for finding in group if not finding.allow), group[0])
        others = [finding.reason.rstrip(".") for finding in group if finding is not lead]
        if len(others) > 2:
            others[2:] = [f"and {len(others) - 2} more"]
        also = f" Also: {'; '.join(others)}." if others else ""
        lines.append(f"- {rule}: {lead.reason}{also} To allow: {lead.how}.")
    lines.append(note)
    return "\n".join(lines)


def _deny(reason: str) -> dict[str, Any]:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def _append(state: str, line: bytes) -> str:
    """One append to `<state>/guardrails/denials.jsonl`, refusing links on every component below the run or project."""
    storage = runtime("core.storage")
    path = os.path.join(storage.ignored_folder(state, "guardrails"), "denials.jsonl")  # Git never lists the log.
    if storage.linked(path):
        raise ValueError(f"{path} is a symbolic link or junction")
    no_follow = getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | no_follow | getattr(os, "O_NONBLOCK", 0),
                         0o600)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError(f"{path} is not a regular file")
        os.write(descriptor, line)
    finally:
        os.close(descriptor)
    return path


def _record(event: dict[str, Any], findings: list[Finding], host: str | None) -> bytes:
    redact = runtime("core.redaction").redact
    tool_input = event.get("tool_input")
    text = json.dumps(tool_input, ensure_ascii=False) if tool_input is not None else ""
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
              "host": host, "session": event.get("session_id"), "tool": event.get("tool_name"),
              "folder": event.get("cwd"), "rules": sorted({finding.rule for finding in findings}),
              "input": redact(text)[:LOGGED_INPUT]}
    return (json.dumps(record, default=str) + "\n").encode("ascii")  # Escaped: lone surrogates stay encodable.


def _log(event: dict[str, Any], target_dir: str | os.PathLike[str], findings: list[Finding], host: str | None,
         run_dir: Callable[[], Path | None] | None) -> str:
    if event.get("session_id") == SELF_TEST_SESSION:
        return "Not logged: self-test probe."
    try:
        run = run_dir() if run_dir else None
        state = (os.fspath(runtime("core.storage").planning_state_dir(Path(run))) if run
                 else os.path.join(os.fspath(target_dir), _policy.STATE_DIRS[0]))
        return f"Logged to {_append(state, _record(event, findings, host))}."
    except Exception as exc:  # The deny stands; the reason says why nothing was logged.
        return f"Not logged: {sentence(exc)}"


def decide(event: Any, target_dir: str | os.PathLike[str], *, host: str | None = None,
           run_dir: Callable[[], Path | None] | None = None) -> dict[str, Any] | None:
    """The host JSON for one event: a deny naming each broken rule, or None for no decision.

    `run_dir` runs only on a deny and returns the active run, whose state folder then holds the log.
    """
    config = None
    try:
        if not isinstance(event, dict):
            raise GuardError("the hook input is not a JSON object")
        if "hook_event_name" not in event:
            raise GuardError("the event names no hook_event_name")
        if event["hook_event_name"] != "PreToolUse":
            return None
        context = Context(event, target_dir, host)
        config = context.config
        findings = _findings(context)
    except Exception as exc:  # Fail closed: a call no rule can judge is denied.
        findings = [_error(exc)]
    if not findings:
        return None
    event = event if isinstance(event, dict) else {}
    tool = event.get("tool_name")
    return _deny(_reason(tool if isinstance(tool, str) else "tool", findings, config,
                         _log(event, target_dir, findings, host, run_dir)))


def _findings(context: Context) -> list[Finding]:
    """Each enabled rule's findings, once each; a disabled rule is never checked. While every finding of a rule
    can be allowed, its hint names the entries all of them need."""
    found = list(dict.fromkeys(finding for rule, check in _CHECKS.items() if context.config.enabled(rule)
                               for finding in check(context)))
    if context.env.get("NICODEEN_UNATTENDED"):  # `unattended.MARKER`: nobody watches this session.
        found += [Finding("unattended", *said) for said in runtime("overnight.overnight_guard").refused(context)]
    hints = {}
    for rule in dict.fromkeys(finding.rule for finding in found):
        group = [finding for finding in found if finding.rule == rule]
        if len(group) > 1 and all(finding.allow for finding in group):
            entries = dict.fromkeys(entry for finding in group for entry in finding.allow)
            hints[rule] = context.how_allow(rule, *entries)
    return [replace(finding, how=hints[finding.rule]) if finding.rule in hints else finding for finding in found]


def run_event(target_dir: str | os.PathLike[str], *, host: str | None = None,
              run_dir: Callable[[], Path | None] | None = None, deadline: float = DEADLINE) -> int:
    """Answer one event from stdin within `deadline` seconds; exit 0 with a deny, or with nothing printed."""
    answers: list[dict[str, Any] | None] = []

    def work() -> None:
        try:
            hook_calls = runtime("hooks.hook_calls")
            raw = hook_calls.read_event(INPUT_LIMIT)
            if len(raw) > INPUT_LIMIT:
                raise GuardError(f"the hook input is larger than {INPUT_LIMIT} bytes")
            event = json.loads(raw.decode("utf-8"))
        except Exception as exc:  # Unreadable input is denied, never passed.
            failure = [_error(f"the hook input could not be read: {exc}")]
            answers.append(_deny(_reason("tool", failure, None, _log({}, target_dir, failure, host, run_dir))))
            return
        answers.append(decide(event, target_dir, host=host, run_dir=run_dir))
        hook_calls.note(event, target_dir, host, "guard")

    worker = threading.Thread(target=work, name=f"{_policy.PRODUCT}-guard", daemon=True)
    worker.start()
    worker.join(deadline)
    if answers:
        answer = answers[0]
    else:
        detail = f"no answer within {deadline:g} s" if worker.is_alive() else "the check stopped without an answer"
        answer = _deny(_reason("tool", [_error(detail)], None, f"Not logged: {detail}."))
    if answer is not None:
        print(json.dumps(answer), flush=True)  # ASCII, so no console encoding can fail the deny.
    return 0


def _searches(shell: Shell) -> bool:
    """Whether `sls` is PowerShell's Select-String, which takes `-Pattern`, a path or a pipe, and not Serverless with
    its `--stage` or `-s`."""
    words = [word or "" for word in cli_words(shell)[1:]] if shell.program == "sls" else []
    options = [word for word in words if word.startswith("-")]
    return any(re.match("-[a-z]{2}", option) for option in options) or (
        shell.dialect == "pwsh" and not options and (shell.feed is not None or words[:1] == ["remove"] != words))


def _runs_git(context: Context, *commands: str) -> bool:
    """Whether a shell call runs one of these Git commands."""
    calls = map(context.git_call, context.commands) if context.shell_call else ()
    return any(call is not None and call.command in commands for call in calls)


# A rule that few calls can break loads its code only for those: the guard starts anew for every call.

def _delete_rule(context: Context) -> Iterator[Finding]:
    found = list(delete_rule(context))
    yield from found
    if all(finding.allow for finding in found) and (
            deletes(context) or _runs_git(context, "worktree", "clean", "rm", "submodule")):
        from .guard_checkouts import checkout_rule

        yield from checkout_rule(context)


def _push_remote_rule(context: Context) -> Iterator[Finding]:
    if _runs_git(context, "push", "send-pack"):
        from .guard_push import push_remote_rule

        yield from push_remote_rule(context)


def _force_push_rule(context: Context) -> Iterator[Finding]:
    if _runs_git(context, "push", "send-pack"):
        from .guard_push import force_push_rule

        yield from force_push_rule(context)


def _binary_rule(context: Context) -> Iterator[Finding]:
    if _runs_git(context, "commit"):
        from .guard_binary import binary_rule

        yield from binary_rule(context)


def _wipe_rule(context: Context) -> Iterator[Finding]:
    rule = RULES[6]
    commands = [shell for shell in context.commands if acts(shell) and shell.program not in _WIPE_SAFE
                and not _searches(shell)] if context.shell_call else []
    if not commands:
        return
    from . import guard_data

    for reason, entry in guard_data.wipes(context, commands):
        if not guard_data.allowed(entry, context.config.allow(rule)):
            yield context.allows(rule, reason, entry)


_CHECKS: dict[str, Callable[[Context], Iterator[Finding]]] = {
    RULES[0]: _delete_rule, RULES[1]: _push_remote_rule, RULES[2]: _force_push_rule, RULES[3]: secret_rule,
    RULES[4]: _binary_rule, RULES[5]: tamper_rule, RULES[6]: _wipe_rule}
