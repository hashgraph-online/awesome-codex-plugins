"""How each host runs a worker, started by hand or unattended, and what its output tells about session, tokens and errors."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import shlex
import shutil
from typing import Any, NamedTuple

from .. import CLI_PATH
from ..core import recognize_tests as _recognize_tests
from ..core import wording as _wording
from ..core.command_args import INTERPRETER
from ..install import hosts as _hosts
from .parallel_cli import HOSTS

CLAUDE, CODEX, GEMINI = HOSTS
NAMES = {CLAUDE: "Claude Code", CODEX: "Codex", GEMINI: "Gemini CLI"}
# What a host tells the commands it runs about itself. A worker that inherits it would take itself for its coordinator's session.
OWN = re.compile(r"(?:CLAUDE|ANTHROPIC_|CODEX_|GEMINI_CLI|AI_AGENT$)")
KEPT = re.compile(r"ANTHROPIC_(?:API_KEY|AUTH_TOKEN|BASE_URL|CUSTOM_HEADERS|SMALL_FAST_MODEL_AWS_REGION|(?:BEDROCK|VERTEX|FOUNDRY|AWS)_\w+)"
                  r"|CLAUDE_CONFIG_DIR|CLAUDE_CODE_(?:OAUTH_TOKEN|CLIENT_CERT|CLIENT_KEY|CLIENT_KEY_PASSPHRASE|(?:USE|SKIP)_\w+)"
                  r"|CODEX_(?:HOME|API_KEY|CA_CERTIFICATE|SQLITE_HOME)")
LIMIT = re.compile(r"(?<!not your )\b(?:usage|session|rate|weekly|5-hour|spend|spending) limit\b|\bhit your [^.\n]{0,40}\b(?:limit|budget)\b|\bquota\b|\btoo many requests\b"
                   r"|\b429\b|\bout of (?:\w+ )?(?:usage|credits)\b|\busage credits (?:required|ran out)\b|\bcredit balance\b|\bspend cap\b", re.IGNORECASE)
ACCOUNT = re.compile(r"\bnot (?:logged|signed) in\b|/login\b|\b(?:log|sign) in again\b|\blogin expired\b|\b(?:invalid|incorrect) api key\b|\bapi key not valid\b|\b401\b"
                     r"|\bset an auth method\b|\bselected model\b|\bmodel is not supported\b", re.IGNORECASE)
# What Claude Code calls the same (https://code.claude.com/docs/en/agent-sdk/typescript, SDKAssistantMessageError).
ACCOUNT_FAULTS = {"authentication_failed", "oauth_org_not_allowed", "account_on_hold", "billing_error", "model_not_found", "cloud_credential_error"}
TASKS = {"gradle", "gradlew", "make", "mvn"}  # Every word after one of these is another thing that it does.
INTERPRETERS = {"bash", "bun", "deno", "node", "perl", "php", "python", "ruby", "sh", "zsh"}
ALONE = ("Agent", "Task", "Workflow", "SendMessage", "CronCreate", "ScheduleWakeup", "RemoteTrigger")  # Claude Code's ways to start others, or itself later.


class Told(NamedTuple):
    """What a host's output says about one worker."""
    session: str = ""
    begun: bool = False  # It did something, so that there is a conversation to go on with.
    model: str = ""
    read: int = 0  # Tokens that went in, those from a cache included, and that came out.
    cached: int = 0
    wrote: int = 0
    cost: float | None = None
    said: str = ""  # Its last words.
    error: str = ""
    fault: str = ""  # The host's own name for the kind of error.
    refused: tuple[str, ...] = ()  # What its permissions did not allow, as the rules that would.
    over: bool = False

    @property
    def barred(self) -> str:
        """Why the host works for nobody now, which is no fault of the worker, or nothing."""
        if not self.error:
            return ""
        if self.fault == "rate_limit" or LIMIT.search(self.error):
            return f"its host is at a limit: {self.error}"
        return f"its host needs you first: {self.error}" if self.fault in ACCOUNT_FAULTS or ACCOUNT.search(self.error) else ""


def prompt(page: Path) -> str:
    return f"Read {page} and do exactly what it says."


def go_on(page: Path, unsettled: Iterable[str]) -> str:
    """What an agent hears that has read its page already."""
    return "\n".join(["Your section is not in yet. Settle this in your folder, and report again:", "", *(f"- {item}" for item in unsettled), "",
                      f"Everything else in {page} still holds."])


def default() -> str:
    """The host this command runs in."""
    if (host := _hosts.detect_host()) in HOSTS:
        return host
    raise ValueError(f"Say with --host which host builds: {', '.join(HOSTS)}.")


def named() -> list[str]:
    """What names the host for a command that somebody may run where nothing tells which one it is, such as in a terminal: the first that is installed."""
    return [] if _hosts.detect_host() in HOSTS else [word for host in HOSTS if shutil.which(host) for word in ("--host", host)][:2]


def installed(host: str) -> str:
    """The host's program."""
    if not (program := shutil.which(host)):
        raise ValueError(f"{NAMES[host]} is not installed here: `{host}` is not found.")
    return program


def others(host: str) -> list[str]:
    """The hosts that are installed here beside one of them."""
    return [name for name in HOSTS if name != host and shutil.which(name)]


def by_hand(host: str, folder: Path, page: Path, model: str, more: Iterable[str]) -> dict[str, str]:
    """The exact lines that start a worker: for an agent that starts others itself, and for a person at a terminal."""
    ask = prompt(page)
    line = {CLAUDE: ["claude", ask], CODEX: ["codex", "-C", str(folder), ask], GEMINI: ["gemini", "-i", ask]}[host]
    line += [*(["--model", model] if model else []), *more]  # After the words to it, as one of these options may take every word that follows.
    go = f"cd {'/d ' if os.name == 'nt' else ''}{_wording.pretty_command([str(folder)])} && "
    return {"agent": ask, "terminal": ("" if host == CODEX else go) + _wording.pretty_command(line)}


def _runner(check: list[str]) -> list[str]:
    """A check up to the words that run its tests, which the names of others can follow. Nothing where these are not known, as in `npm run check`, or where
    what follows is one more thing to do, as in `make test deploy`, or a program of its own, as in `uv run --with pytest python check.py`."""
    def runs(words: list[str]) -> bool:
        return _recognize_tests.is_test_command(shlex.join(words))

    starts = [at for at in range(len(check)) if not at or not check[at - 1].startswith("-") or check[at - 1] == "-m"]  # And no value of an option.
    found = next((check[:end] for start in starts if runs(check[start:]) for end in range(start + 1, len(check) + 1) if runs(check[start:end])), [])
    names = [_recognize_tests.program_name(word) for word in check[:len(found) + 1]]
    return [] if not TASKS.isdisjoint(names[:len(found)]) or not INTERPRETERS.isdisjoint(names[len(found):]) else found


def _allowed(checks: Iterable[list[str]]) -> tuple[list[str], list[str]]:
    """What an agent may run without asking: how the commands begin that any words may follow, which are nicodeen's helper and what runs the tests of its
    section, and its checks, each as it stands."""
    begins, whole = [f'{INTERPRETER} "{CLI_PATH}"'], []
    for check in checks:
        words = check
        while words and (words[0] == "env" or _recognize_tests.ENV_ASSIGNMENT.fullmatch(words[0])):
            words = words[1:]
        whole += [_wording.pretty_command(check), _wording.pretty_command(words)]
        begins += [_wording.pretty_command(runner)] if (runner := _runner(words)) else []
    return list(dict.fromkeys(begins)), list(dict.fromkeys(whole))


def unattended(host: str, *, session: str, again: bool, model: str | None, checks: Iterable[list[str]], more: Iterable[str]) -> list[str]:
    """The command that runs a worker with nobody watching. It reads its prompt from stdin, and may write in its worktree alone."""
    chosen, (begins, whole) = ["--model", model] if model else [], _allowed(checks)
    if host == CLAUDE:
        argv = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--permission-prompts", "none",
                "--allowedTools", *(f"Bash({name} *)" for name in begins), *(f"Bash({name})" for name in whole), "--disallowedTools", *ALONE,
                "--resume" if again else "--session-id", session, *chosen, *more]
    elif host == CODEX:
        argv = ["codex", "exec", *(["resume"] if again else []), "--json", "-c", 'sandbox_mode="workspace-write"', "-c", 'approval_policy="never"',
                "-c", "agents.enabled=false", *chosen, *more, *([session] if again else []), "-"]
    else:  # Gemini CLI knows only beginnings. Its agent runs any other check through nicodeen's helper, which records it.
        argv = ["gemini", "--output-format", "stream-json", "--approval-mode", "auto_edit", "--skip-trust",
                *(word for name in begins for word in ("--allowed-tools", f"run_shell_command({name})")),
                "--resume" if again else "--session-id", session, *chosen, *more, "--prompt", ""]
    return [installed(host), *argv[1:]]


def environment(inherited: dict[str, str]) -> dict[str, str]:
    return {key: value for key, value in inherited.items() if not OWN.match(key) or KEPT.fullmatch(key)}


def _events(path: Path) -> Iterator[dict[str, Any]]:
    try:
        with path.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    event = json.loads(line)
                except (ValueError, RecursionError):
                    continue  # A line that is still being written, or a warning in between.
                if isinstance(event, dict):
                    yield event
    except FileNotFoundError:
        return


def _counts(usage: Any, *names: str) -> int:
    return sum(value for name in names if isinstance(usage, dict) and isinstance(value := usage.get(name), int))


def _used(usage: Any) -> Counter[str]:
    """The tokens of a request or a call of Claude Code, by the names that a `Told` has for them."""
    cached = _counts(usage, "cache_read_input_tokens")
    return Counter(read=_counts(usage, "input_tokens", "cache_creation_input_tokens") + cached, cached=cached, wrote=_counts(usage, "output_tokens"))


def _rule(denied: dict[str, Any]) -> str:
    """The rule that allows what Claude Code refused."""
    given = denied.get("tool_input")
    return f"Bash({given['command']})" if isinstance(given, dict) and given.get("command") else str(denied.get("tool_name"))


def _claude(events: Iterable[dict[str, Any]]) -> Told:
    counted: Counter[str] = Counter()  # Of the turns that ended. One call can have several, each with a result of its own.
    seen: dict[str, Counter[str]] = {}  # Of each request since.
    told, words = Told(), ""
    for event in events:
        told = told._replace(session=event.get("session_id") or told.session, model=(event.get("subtype") == "init" and event.get("model")) or told.model)
        message = event.get("message")
        if event.get("type") == "assistant" and isinstance(message, dict):
            seen[str(message.get("id"))] = _used(message.get("usage"))
            texts = [part["text"] for part in message.get("content") or [] if isinstance(part, dict) and isinstance(part.get("text"), str)]
            words = "\n".join(texts) or words
            told = told._replace(over=False, begun=told.begun or not event.get("error"), fault=str(event.get("error") or ""))
        elif event.get("type") == "result":
            counted += +_used(event.get("usage")) or sum(seen.values(), Counter())
            seen = {}
            failed = event.get("is_error") or event.get("subtype") != "success"
            said = str(event.get("result") or "") or "; ".join(map(str, event.get("errors") or []))
            refused = tuple(dict.fromkeys(_rule(row) for row in event.get("permission_denials") or [] if isinstance(row, dict)))
            told = told._replace(over=True, cost=event.get("total_cost_usd"), error=(said or str(event.get("subtype"))) if failed else "", refused=refused)
            words = said or words
    used = sum(seen.values(), counted)
    return told._replace(said=words, read=used["read"], cached=used["cached"], wrote=used["wrote"])


def _codex(events: Iterable[dict[str, Any]]) -> Told:
    told = Told()
    for event in events:
        kind, item = event.get("type"), event.get("item")
        if kind == "thread.started":
            told = told._replace(session=str(event.get("thread_id") or ""))
        elif kind == "item.completed" and isinstance(item, dict) and item.get("type") != "error":  # Those are warnings.
            told = told._replace(begun=True, said=str(item.get("text") or "") if item.get("type") == "agent_message" else told.said)
        elif kind == "turn.completed":
            usage = event.get("usage")  # Of the whole conversation so far, also of what was said before it was taken up again.
            told = told._replace(over=True, error="", read=_counts(usage, "input_tokens"), cached=_counts(usage, "cached_input_tokens"), wrote=_counts(usage, "output_tokens"))
        elif kind in {"turn.failed", "error"}:
            error = event.get("error")
            told = told._replace(over=told.over or kind == "turn.failed", error=str((error.get("message") if isinstance(error, dict) else event.get("message")) or kind))
    return told


def _gemini(events: Iterable[dict[str, Any]]) -> Told:
    told = Told()
    for event in events:
        kind = event.get("type")
        if kind == "init":
            told = told._replace(session=str(event.get("session_id") or ""), model=str(event.get("model") or ""))
        elif kind == "message" and event.get("role") == "assistant":
            told = told._replace(begun=True, said=(told.said if event.get("delta") else "") + str(event.get("content") or ""))
        elif kind == "result":
            stats, error = event.get("stats"), event.get("error")
            told = told._replace(over=True, read=_counts(stats, "input_tokens"), cached=_counts(stats, "cached"), wrote=_counts(stats, "output_tokens"),
                                 error=str((error.get("message") if isinstance(error, dict) else error) or "") if event.get("status") != "success" else "")
    return told


def read(host: str, output: Path, errors: Path) -> Told:
    """What one worker's output says so far. Where the host never came to a word, what it wrote as errors counts."""
    return _read(host, output, errors, tuple((stat.st_size, stat.st_mtime_ns) if (stat := _stat(path)) else None for path in (output, errors)))


def _stat(path: Path) -> os.stat_result | None:
    try:
        return path.stat()
    except OSError:
        return None


@lru_cache(maxsize=256)
def _read(host: str, output: Path, errors: Path, _now: tuple) -> Told:
    """Read once for each state of the files: a build looks at every worker each second."""
    told = {CLAUDE: _claude, CODEX: _codex, GEMINI: _gemini}[host](_events(output))
    if not told.over and not told.error and not told.begun and errors.is_file():
        last = errors.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]
        told = told._replace(error=" ".join(last)[-400:])
    return told
