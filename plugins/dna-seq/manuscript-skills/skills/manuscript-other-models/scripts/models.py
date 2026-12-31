#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12"]
# ///
"""Run one simulated referee, reader, critic or skeptic on another AI model, through a command-line agent the
authors already use (Claude Code, Codex CLI, Gemini CLI, Antigravity's agy) and its own sign-in, not an API key: provider key
variables (ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, GOOGLE_API_KEY and the like) are removed from the
environment each CLI is started with, and seat-run.json names the ones removed, never their values.

    uv run --script models.py detect [--json]              # the CLIs installed here, the host, their models
    uv run --script models.py check codex [--model M]      # one tiny call: is it signed in, is the model accepted?
    uv run --script models.py run codex --workspace WS --brief BRIEF.md [--model M] [--effort high] [--timeout 3600]

`run` copies WS to a new temporary folder outside every project and starts a new session of the CLI there
(never a resumed or forked one), with BRIEF as its whole prompt. The session may write only inside that copy:
Claude Code gets the file tools and no shell, Codex its workspace-write sandbox without network, Gemini its
auto_edit mode. Reads are limited by the CLI only for Claude Code, which refuses a file outside the copy; Codex
and Gemini limit writes, not reads, so for them the brief's instruction to read nothing else is the only read
boundary. Antigravity by itself limits neither, so its session is given deny rules for every folder that stood beside
the copy when it started, and for the shell; its web search cannot be switched off, so the prompt forbids it and
seat-run.json counts any (`web_searches`). seat-run.json records which (read_isolation: enforced, deny-rules or
instruction-only). When it ends, the files it created are copied back into WS, and so is a file
it was given and must fill (--expect, a worksheet); any other file it was given and changed is reported, left as it
was, and the seat's version kept in WS/seat-changed/. Its last message is saved as WS/seat-answer.md, and
WS/seat-run.json (written as status `running`, with models.py's pid and machine, when the session starts) records the CLI and its version, the model, the exact command, the exit status, the
duration, the files returned, where the prompt as sent, the CLI's output and its errors were saved, and,
from a CLI whose event stream records them (Codex), the shell commands the seat ran and each that failed
(`commands`: run, failed with command, exit code and last output line), also said before "Seat finished".
The copy is then deleted. Working in a copy keeps the project's own instructions (CLAUDE.md, AGENTS.md,
GEMINI.md), its git history and the agent's memory of the project away from the seat. The authors' own setup in
their home folder is left out where the CLI allows it: Claude Code reads no user settings (`--setting-sources
project,local`, so not the user's CLAUDE.md, hooks or plugins), and Codex no user config (`--ignore-user-config`:
not its plugins, skills or MCP servers; its configured model and effort are named on the command line instead).
Gemini CLI still loads the user's GEMINI.md. seat-run.json says which (`standing_instructions`).

A Codex session gets a state directory of its own (CODEX_HOME in the seat's temporary folder, beside the copy),
holding only a copy of the sign-in files from the authors' Codex home (auth.json): inside a host's sandbox the
authors' ~/.codex is often read-only, and Codex fails at startup with "Read-only file system (os error 30)". The
copy is never written into the workspace, never logged, and is deleted with the folder; a sign-in Codex refreshed in
it is written back to the authors' Codex home when that is writable. --shared-state uses the authors' Codex home as
it is. When a session fails, the record and the message keep the last lines of the CLI's own error output, and a
read-only state directory is named as the cause.

The path of WS written in BRIEF (as the system writes it, or with forward slashes) is replaced by the copy's
path, so a brief that names its workspace works; otherwise the brief is sent as it is.

With --expect, a session that stopped (on a usage limit, a timeout or an error) after it had returned every
expected file, each .json among them parsing, is recorded as answered, with what stopped it under `stopped` and a
`note`; an expected .json that does not parse fails the seat (`unparsable` names each, a stray character after a
complete document said as such, so the reader can keep the document before it instead of running the seat again).

With --check COMMAND (repeatable), a session that answered has its files checked by each command, run from the
current folder with {workspace} replaced by the seat's copy (check_findings.py on its findings.json, say). When one
exits non-zero, the seat is asked once more in the same copy, with its brief and the check's output, to fix its own
files; the checks then run again, and `check` in seat-run.json keeps both rounds. A seat that still fails is
recorded as answered, with `check.passed` false, for the coordinator to read.

Exit codes: 0 the session finished and answered; 1 it ran but failed or gave no answer (seat-run.json says
why); 2 bad arguments, an unknown or missing CLI, or a workspace a seat already ran in; 3 it timed out; 4 the CLI
stopped on the account's usage or rate limit (status `limited`, with the reset time the CLI gave in seat-run.json's
`limit`): no fault of the seat, so wait for the reset and run it again in a fresh workspace.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

import typer

app = typer.Typer(add_completion=False, no_args_is_help=True)

RECORD, ANSWER = "seat-run.json", "seat-answer.md"
PARTIAL = "seat-partial"  # what a session that stalled had written, kept before the second start
CHANGED = "seat-changed"  # a file the seat was given and changed, kept here (the workspace keeps its own)


def shell_commands(stdout_text: str) -> dict | None:
    """The shell commands a seat ran, from the CLI's event stream (Codex `exec --json`: `item.completed` events of
    type `command_execution`): how many ran and each that exited non-zero, with its exit code and last output line.
    None when the stream records no commands (a CLI that runs none, or prints no events)."""
    run, failed = 0, []
    for line in stdout_text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get("item") if isinstance(event, dict) else None
        if event.get("type") != "item.completed" or not isinstance(item, dict) or item.get("type") != "command_execution":
            continue
        run += 1
        code = item.get("exit_code")
        if code not in (0, None):
            output = [l for l in str(item.get("aggregated_output") or "").splitlines() if l.strip()]
            failed.append({"command": str(item.get("command") or ""), "exit_code": code,
                           "last_line": output[-1][:300] if output else ""})
    return {"run": run, "failed": failed} if run else None
EXIT_CODES = {"answered": 0, "failed": 1, "timeout": 3, "limited": 4, "stalled": 5}
MODEL_NAME = re.compile(r"[\w.:@/\[\]-]+")
PING = "Reply with the single word READY and nothing else."
WINDOWS = os.name == "nt"

# Provider keys and tokens: with one of these set, a CLI can bill an API account instead of the authors' own
# sign-in. None is passed to any CLI. Only the names of those removed are recorded.
CREDENTIALS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY", "CODEX_API_KEY", "AZURE_OPENAI_API_KEY",
               "GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS")
# Not secrets, but each sends a CLI's requests another way than its own sign-in (a gateway, a cloud account). They
# are kept, since the authors may rely on them, and named in the record.
ROUTE_SETTINGS = {"claude": ("ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"),
                  "codex": ("OPENAI_BASE_URL",), "gemini": ("GOOGLE_GENAI_USE_VERTEXAI",)}


@dataclass(frozen=True)
class Cli:
    key: str
    name: str
    family: str  # the model family its subscription reaches
    host_env: tuple[str, ...]  # variables a session of this CLI sets for the commands it runs
    efforts: tuple[str, ...] = ()
    models_hint: str = ""
    # "enforced": the CLI itself refuses to read outside the copy; "instruction-only": it limits writes, and only the
    # brief's instruction keeps its reads inside the copy.
    read_isolation: str = "instruction-only"
    # What of the authors' own setup reaches a seat started by `run`: their instructions, memory and plugins.
    instructions: str = "loaded"


CLIS = {
    "claude": Cli("claude", "Claude Code", "Anthropic", ("CLAUDECODE",), ("low", "medium", "high", "xhigh", "max"),
                  "an alias (fable, opus, sonnet, haiku) or a full model id", "enforced",
                  "left out: no project folder above the copy (no CLAUDE.md, no memory of the project), and no user "
                  "settings (not the user's CLAUDE.md, hooks or plugins)"),
    "codex": Cli("codex", "Codex CLI", "OpenAI", ("CODEX_THREAD_ID", "CODEX_SESSION_ID"),
                 ("minimal", "low", "medium", "high", "xhigh"), instructions=(
                     "left out: no project folder above the copy (no AGENTS.md), no user config (not its plugins, "
                     "skills or MCP servers), and a state directory of its own holding only the sign-in (so not the "
                     "user's AGENTS.md in CODEX_HOME either, unless --shared-state)")),
    "gemini": Cli("gemini", "Gemini CLI", "Google", ("GEMINI_CLI",), (), "a Gemini model id, e.g. gemini-2.5-pro",
                  instructions="partly: no project folder above the copy, but the user's own GEMINI.md still loads"),
    "agy": Cli("agy", "Antigravity CLI", "Google", ("ANTIGRAVITY_CONVERSATION_ID",),
               ("low", "medium", "high", "xhigh", "max"),
               "a model id that `agy models` lists, e.g. gemini-4-carbon-high (a claude-* model there is Anthropic's)",
               "deny-rules", "partly: no project folder above the copy, but the user's own Antigravity settings and "
               "plugins still load, and Antigravity keeps the session in its own history"),
}
READS = {"enforced": "reads limited to the copy by the CLI",
         "deny-rules": "reads and writes refused by deny rules in every folder that stood beside the copy at the start",
         "instruction-only": "writes limited to the copy by the CLI; reads only by the brief's instruction"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def still_running(record: dict) -> bool:
    """Whether the models.py a `running` record names is alive: on this machine by its pid; on another machine it
    cannot be seen, so it counts as running."""
    if record.get("machine") != socket.gethostname():
        return bool(record.get("machine"))
    try:
        os.kill(int(record.get("pid") or 0), 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError, ValueError, OverflowError):
        return True
    return bool(record.get("pid"))


def host() -> str | None:
    """The CLI this command runs inside. Claude Code is checked last: a session started from it inherits CLAUDECODE,
    so the innermost host is the one whose own variable is set."""
    for key in ("codex", "gemini", "agy", "claude"):
        if any(os.environ.get(var) for var in CLIS[key].host_env):
            return key
    return None


def family_of(key: str, model: str | None) -> str:
    """The family of the model a seat ran on: Antigravity also serves Anthropic's models."""
    return "Anthropic" if key == "agy" and (model or "").lower().startswith("claude") else CLIS[key].family


def version(binary: str) -> str:
    try:
        done = subprocess.run([binary, "--version"], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return (done.stdout or done.stderr).strip().splitlines()[0] if (done.stdout or done.stderr).strip() else "unknown"


def codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def codex_effort() -> str | None:
    """Codex's configured reasoning effort, which a seat run without the user config would otherwise lose."""
    try:
        return tomllib.loads((codex_home() / "config.toml").read_text(encoding="utf-8")).get("model_reasoning_effort")
    except (OSError, tomllib.TOMLDecodeError):
        return None


def codex_models() -> tuple[str | None, list[str]]:
    """Codex's configured default model and the models it lists for this account (its own cache)."""
    default = None
    try:
        default = tomllib.loads((codex_home() / "config.toml").read_text(encoding="utf-8")).get("model")
    except (OSError, tomllib.TOMLDecodeError):
        pass
    try:
        cache = json.loads((codex_home() / "models_cache.json").read_text(encoding="utf-8"))
        listed = [m["slug"] for m in cache.get("models", []) if m.get("visibility") == "list" and m.get("slug")]
    except (OSError, ValueError, AttributeError, TypeError):
        listed = []
    return default, listed


def codex_cache_version() -> str:
    """The Codex CLI version that wrote its model list: an older CLI is offered fewer, older models."""
    try:
        return str(json.loads((codex_home() / "models_cache.json").read_text(encoding="utf-8")).get("client_version") or "")
    except (OSError, ValueError, AttributeError):
        return ""


# ChatGPT plans of a work workspace. A personal plan (free, plus, pro, go) is offered fewer and older models in Codex.
WORK_PLANS = ("business", "team", "enterprise", "edu")


def codex_account() -> dict[str, str]:
    """How Codex CLI is signed in, from its auth.json and without any secret: `auth_mode` (chatgpt, or apikey for a
    key it stores), and for a ChatGPT sign-in the plan its token names and whether that is a work workspace or a
    personal plan. Only the token's claims are decoded; the token itself is never kept or shown."""
    try:
        auth = json.loads((codex_home() / "auth.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(auth, dict):
        return {}
    out = {"auth_mode": str(auth.get("auth_mode") or ("apikey" if auth.get("OPENAI_API_KEY") else ""))}
    token = str((auth.get("tokens") or {}).get("id_token") or "")
    try:
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        plan = str((claims.get("https://api.openai.com/auth") or {}).get("chatgpt_plan_type") or "")
    except (IndexError, ValueError, TypeError, AttributeError):
        plan = ""
    if plan:
        out |= {"plan": plan, "workspace": "work" if any(word in plan.lower() for word in WORK_PLANS) else "personal"}
    return out


def codex_account_line(account: dict[str, str]) -> str:
    if not account:
        return "Codex sign-in: not found (codex login)."
    if account.get("auth_mode") == "apikey":
        return "Codex sign-in: an API key it stores (codex login --with-api-key); the key's account is billed."
    if account.get("workspace") == "work":
        return f"Codex sign-in: ChatGPT, a work workspace (plan {account['plan']})."
    if account.get("workspace") == "personal":
        return (f"Codex sign-in: ChatGPT, a personal plan ({account['plan']}), which Codex offers fewer and older "
                "models than a work workspace. Where the authors have a work workspace, they sign in to it: "
                "codex logout, then codex login, choosing the work workspace.")
    return f"Codex sign-in: {account.get('auth_mode') or 'unknown'}."


# Codex's words when the server will not run a model for this CLI or this sign-in.
REFUSED_MODEL = re.compile(r"not supported when using Codex|model_not_found|model .* (?:does not exist|not supported)",
                           re.IGNORECASE)


def codex_refusal_advice(error: str, cli_version: str, model: str | None = None,
                         default_model: str | None = None) -> str:
    """What to do when Codex refused a model. Both causes seen so far leave a weaker model looking like the only
    choice: a CLI older than the model (its error blames "a ChatGPT account"), and a personal plan. When the CLI's
    default model answered the same check, the CLI is not too old: the name given is no model id ("gpt-6", a family)."""
    if not REFUSED_MODEL.search(error):
        return ""
    if model and default_model:
        return (f"Codex refused \"{model}\" but answered with its default model, {default_model}: the CLI is not too "
                f"old, and \"{model}\" is probably a family or a short name rather than a model id. Name an exact id "
                f"(models.py detect lists the ones this CLI knows), or leave --model out to use {default_model}.")
    return (f"Codex refused this model. Before choosing an older one, update Codex CLI (this one is "
            f"{cli_version or 'of unknown version'}; codex update, or the package manager it came from): a CLI too old "
            f"for a model is refused with the words \"not supported when using Codex with a ChatGPT account\" even on "
            f"a work workspace. Then check the sign-in below. A weaker model is the authors' choice, never a silent "
            f"fallback.")


# --- how each CLI is started, and how its answer is read ------------------------------------------------------

@dataclass
class Outcome:
    answer: str = ""
    error: str = ""
    models: list[str] = field(default_factory=list)
    session: str = ""
    usage: dict[str, Any] = field(default_factory=dict)


def claude_argv(model: str | None, effort: str | None, last: Path) -> list[str]:
    # File tools only, no shell; acceptEdits lets it write inside the copy, and a read or write outside it is refused
    # in print mode. No MCP servers, skills or saved session.
    # No user settings: the authors' CLAUDE.md, hooks and plugins stay out of a seat (their sign-in does not live
    # there). Name the model: the user's default lives in those settings.
    # Events, not one JSON object at the end: a session waiting on the account's limit prints nothing in the second
    # form, and looks the same as one that hangs.
    argv = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--tools", "Read,Glob,Grep,Write,Edit",
            "--permission-mode", "acceptEdits", "--strict-mcp-config", "--disable-slash-commands",
            "--no-session-persistence", "--setting-sources", "project,local"]
    return argv + (["--model", model] if model else []) + (["--effort", effort] if effort else [])


def events_of(stdout: str) -> list[dict[str, Any]]:
    """The JSON events of a CLI's output, one a line; other lines are left out."""
    out = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            out.append(event)
    return out


def service_lines(stdout: str) -> str:
    """A Claude Code stream without what the model wrote and read: only the service's and the client's own words, so a
    paper that mentions "HTTP 429" is not read as a usage limit."""
    kept = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if isinstance(event, dict) and (
                event.get("type") in ("user", "stream_event") or (event.get("type") == "assistant" and not event.get("error"))
                or (event.get("type") == "result" and not event.get("is_error"))):
            continue
        kept.append(line)
    return "\n".join(kept)


def held_by_limit(stdout: str) -> dict[str, Any] | None:
    """The usage or rate limit a session was waiting on when its events ended, as `usage_limit` gives it: a refused
    `rate_limit_event`, a retry after a 429, or an error event in the limit's words, with no answer of the model
    after it. None when it was not waiting on one."""
    held: dict[str, Any] | None = None
    reset = None
    for event in events_of(stdout):
        kind = event.get("type")
        if kind == "rate_limit_event":
            info = event.get("rate_limit_info") or {}
            if isinstance(info.get("resetsAt"), (int, float)):
                reset = datetime.fromtimestamp(info["resetsAt"]).astimezone().strftime("%Y-%m-%d %H:%M %Z")
            if info.get("status") == "rejected":
                window = str(info.get("rateLimitType") or "usage").replace("_", " ")
                held = {"line": f"the account's {window} limit refused the request", "reset": reset}
        elif kind == "system" and event.get("subtype") == "api_retry":
            if event.get("error_status") == 429 or "rate_limit" in str(event.get("error") or ""):
                held = held or {"line": "the service answered 429 (rate limit) and the CLI was retrying", "reset": reset}
        elif event.get("error") or kind in ("error", "turn.failed"):
            held = usage_limit(json.dumps(event)) or held
        elif kind in ("assistant", "user", "item.completed"):
            held = None
    return held


def claude_read(stdout: str, stderr: str, last: Path) -> Outcome:
    try:
        whole = json.loads(stdout)
    except ValueError:
        whole = None
    events = [whole] if isinstance(whole, dict) else events_of(stdout)
    data = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if data is None:
        return Outcome(error="Claude Code ended before it gave an answer." if events else
                       "Claude Code did not return JSON: " + stdout.strip()[:300])
    result = str(data.get("result") or "")
    out = Outcome(models=list(data.get("modelUsage") or {}), session=str(data.get("session_id") or ""),
                  usage={k: data[k] for k in ("total_cost_usd", "num_turns", "duration_ms") if k in data})
    if data.get("is_error") or data.get("subtype") not in (None, "success"):
        out.error = result or str(data.get("subtype") or "Claude Code reported an error.")
    else:
        out.answer = result
    return out


def inside_codex() -> bool:
    """Whether this script runs inside a Codex session, whose own sandbox a Codex child cannot nest in."""
    return bool(os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SESSION_ID"))


def codex_sandbox() -> str:
    """workspace-write, or, inside a Codex session, no sandbox of the child's own: Codex cannot build its sandbox
    inside Codex's (bubblewrap refuses), and the outer sandbox still confines what the child writes."""
    return "danger-full-access" if inside_codex() else "workspace-write"


def codex_argv(model: str | None, effort: str | None, last: Path) -> list[str]:
    # workspace-write: it may write inside the copy (and its temporary folder), with no network for commands.
    # No user config: the authors' plugins, skills and MCP servers stay out of a seat; auth still comes from
    # CODEX_HOME, and the configured model and effort are passed by `session`.
    argv = ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "-s", codex_sandbox(),
            "--json", "-o", str(last)]
    argv += ["-m", model] if model else []
    argv += ["-c", f"model_reasoning_effort={effort}"] if effort else []
    return argv + ["-"]


def codex_read(stdout: str, stderr: str, last: Path) -> Outcome:
    out = Outcome()
    errors = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "thread.started":
            out.session = str(event.get("thread_id") or "")
        elif kind == "turn.completed":
            out.usage = event.get("usage") or {}
        elif kind in ("error", "turn.failed"):
            message = event.get("message") or (event.get("error") or {}).get("message") or ""
            try:  # Codex wraps the provider's JSON error in a string
                message = json.loads(message)["error"]["message"]
            except (ValueError, KeyError, TypeError):
                pass
            if message and message not in errors:
                errors.append(str(message))
    out.answer = last.read_text(encoding="utf-8").strip() if last.is_file() else ""
    if not out.answer:
        out.error = "; ".join(errors) or "Codex gave no final message."
    return out


def gemini_argv(model: str | None, effort: str | None, last: Path) -> list[str]:
    # auto_edit approves its file edits; a headless run has no one to approve a shell command, so it cannot run one.
    return ["gemini", "-o", "json", "--approval-mode", "auto_edit"] + (["-m", model] if model else [])


def gemini_read(stdout: str, stderr: str, last: Path) -> Outcome:
    data: Any = None
    for stream in (stdout, stderr):  # its answer comes on stdout, its error object on stderr after the startup log
        start = re.search(r"^\{", stream, re.MULTILINE)
        try:
            data = json.loads(stream[start.start():]) if start else None
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            break
    if not isinstance(data, dict):
        return Outcome(error="Gemini CLI did not return JSON: " + stdout.strip()[:300])
    out = Outcome(session=str(data.get("session_id") or ""),
                  models=list((data.get("stats") or {}).get("models") or {}))
    if data.get("error"):
        out.error = str(data["error"].get("message") if isinstance(data["error"], dict) else data["error"])
    else:
        out.answer = str(data.get("response") or "")
    return out


AGY_NOTE = """
Use your file tools only: shell commands are refused here, and do not search or open the web, since this work must rest
on the files you were given.
"""


def agy_argv(model: str | None, effort: str | None, last: Path) -> list[str]:
    # accept-edits approves its file edits; the prompt comes on stdin. Its settings file (deny rules) is written by
    # `session`, which knows the copy.
    return (["agy", "--mode", "accept-edits", "--output-format", "stream-json", "--disable-slash-commands",
             "--settings", str(last.parent / "settings.json")]
            + (["--model", model] if model else []) + (["--effort", effort] if effort else []))


def beside(copy: Path) -> list[Path]:
    """Every folder and file that is not on the way to COPY, each named as high up as can be: together all of the disk
    outside it, as it stands now. A folder above it that cannot be listed adds nothing: `agy_settings` denies the
    home folder and the project by name."""
    way = {copy, *copy.parents, copy.resolve(), *copy.resolve().parents}
    out = []
    for folder in way - {copy, copy.resolve()}:
        try:
            out += [entry for entry in folder.iterdir() if entry not in way]
        except OSError:
            continue
    return sorted(out)


def agy_settings(copy: Path, *also: Path) -> dict[str, Any]:
    """One session's deny rules: agy reads and writes anywhere otherwise. A denied folder covers what is under it, and a
    denial wins over an allowance. A command refused by a rule lets the session go on; one refused because nobody can
    approve it ends the session without an answer."""
    named = {form for path in (Path.home(), *also) for form in (path, path.resolve())
             if not any(c.is_relative_to(form) for c in (copy, copy.resolve()))}
    return {"permissions": {"deny": ["command(*)", "mcp(*)", "read_url(*)",
                                     *(f"{tool}({path})" for path in sorted({*beside(copy), *named}) for tool in ("read_file", "write_file"))]}}


def agy_read(stdout: str, stderr: str, last: Path) -> Outcome:
    events = events_of(stdout)
    start = next((e["init"] for e in events if isinstance(e.get("init"), dict)), {})
    # its stream wraps the result in an event; an error before the session starts comes bare
    data = next((e.get("result") or e for e in reversed(events) if isinstance(e.get("result"), dict) or "status" in e), None)
    if data is None:
        return Outcome(error="Antigravity ended before it gave an answer: " + (stderr.strip() or stdout.strip())[:300])
    out = Outcome(session=str(data.get("conversation_id") or ""), usage=data.get("usage") or {},
                  models=[str(start["model"])] if start.get("model") else [])
    answer = str(data.get("response") or "").strip()
    if data.get("status") != "SUCCESS" or data.get("error"):
        out.error = str(data.get("error") or f"Antigravity ended with status {data.get('status')}.").splitlines()[0]
    elif not answer and (denied := [str(d.get("action")) for d in data.get("denied_actions") or [] if isinstance(d, dict)]):
        out.error = f"Antigravity ended without an answer because a tool was refused ({', '.join(denied)})."
    out.answer = "" if out.error else answer
    return out


def web_searches(stdout: str) -> int:
    """How often an Antigravity seat searched the web, from its events."""
    steps = [e["step_update"] for e in events_of(stdout) if isinstance(e.get("step_update"), dict)]
    return sum(s.get("tool_name") == "search_web" and s.get("state") == "DONE" for s in steps)


def limit_text(key: str, stdout: str) -> str:
    """What of a CLI's output may say that the account's limit was reached: never the model's own words where its events
    tell the two apart."""
    if key == "agy":
        return agy_read(stdout, "", Path()).error
    return service_lines(stdout) if key == "claude" else stdout


ADAPTERS: dict[str, tuple[Callable[[str | None, str | None, Path], list[str]], Callable[[str, str, Path], Outcome]]] = {
    "claude": (claude_argv, claude_read),
    "codex": (codex_argv, codex_read),
    "gemini": (gemini_argv, gemini_read),
    "agy": (agy_argv, agy_read),
}


def environment(key: str, state_dir: Path | None = None) -> dict[str, str]:
    """The environment a CLI is started with: the session's own, without provider keys, so that the CLI uses its
    own sign-in; for Codex with a state directory of its own, CODEX_HOME pointing there."""
    env = {name: value for name, value in os.environ.items() if name.upper() not in CREDENTIALS}
    if key == "claude":
        env.pop("CLAUDECODE", None)  # Claude Code refuses to start inside a variable it set for its own session
    if key == "agy":
        env.pop("ANTIGRAVITY_CONVERSATION_ID", None)  # the outer session's, when run from inside Antigravity
    if key == "codex" and state_dir is not None:
        env["CODEX_HOME"] = str(state_dir)
        env["TMPDIR"] = str(state_dir / "tmp")  # its sockets and scratch files in a private folder, mode 0700
    return env


CODEX_SIGN_IN_FILES = ("auth.json",)  # what a Codex session needs from the authors' home to be signed in


def private_codex_home(folder: Path) -> dict[str, Any]:
    """A writable Codex state directory in FOLDER holding a copy of the sign-in files only (readable by the user
    alone). Returns what the record says of it: never a path inside the workspace, never a secret."""
    folder.mkdir(parents=True, exist_ok=True)
    # Codex's sandbox (bubblewrap) refuses a state or socket directory that is not the user's own with mode 0700.
    for private in (folder, folder / "tmp"):
        private.mkdir(parents=True, exist_ok=True)
        try:
            private.chmod(0o700)
        except OSError:
            pass
    copied = []
    for name in CODEX_SIGN_IN_FILES:
        source = codex_home() / name
        if source.is_file():
            target = folder / name
            shutil.copy2(source, target)
            try:
                target.chmod(0o600)
            except OSError:
                pass
            copied.append(name)
    return {"state": "a directory of its own beside the copy, deleted after the session", "sign_in_copied": copied}


def return_sign_in(folder: Path) -> str | None:
    """A sign-in Codex refreshed in the private state directory goes back to the authors' Codex home, so the one
    there is not left with a used refresh token; a note when it could not be written."""
    for name in CODEX_SIGN_IN_FILES:
        fresh, home = folder / name, codex_home() / name
        if not fresh.is_file() or (home.is_file() and digest(home) == digest(fresh)):
            continue
        try:
            temporary = home.with_name(home.name + ".manuscript-seat")
            shutil.copy2(fresh, temporary)
            os.replace(temporary, home)
        except OSError:
            return ("Codex refreshed its sign-in during the session and the authors' Codex home is not writable here; "
                    "if Codex later asks to sign in again, run `codex login`.")
    return None


READ_ONLY = re.compile(r"read-only file system|os error 30\b|\bEROFS\b", re.IGNORECASE)
PATH_IN_ERROR = re.compile(r"(?:(?<=\s)|(?<=[\"'`(]))(/[^\s\"'`:,)]+|[A-Za-z]:\\[^\s\"'`:,)]+)")


def error_tail(text: str, lines: int = 12) -> list[str]:
    """The last lines of a CLI's error output, as it wrote them (no secret is put there by this script)."""
    return [line.rstrip() for line in text.strip().splitlines()[-lines:] if line.strip()]


NESTED_SANDBOX = re.compile(r"bubblewrap|bwrap|socket directory must be|user namespaces?|unshare", re.IGNORECASE)


def read_only_cause(*texts: str) -> str | None:
    """When a CLI failed because it could not write its state directory, or its own sandbox could not start inside
    the host's: that, with what to do."""
    for text in texts:
        for line in text.splitlines():
            if NESTED_SANDBOX.search(line) and "error" in line.lower():
                return ("The CLI's own sandbox could not start inside the host's sandbox (" + line.strip()[:160] + "). "
                        "A Codex session started from inside Codex's sandbox cannot sandbox itself; run the coordinating "
                        "session with its sandbox off for this step, or run the seats on another CLI.")
            if READ_ONLY.search(line):
                where = PATH_IN_ERROR.search(line)
                return ("The CLI could not write its state directory: a read-only file system (OS error 30, EROFS)"
                        + (f" at {where.group(1)}" if where else "") + ". The host's sandbox lets it write only some "
                        "folders; allow writes to the system's temporary folder (where the seat's copy and its own "
                        "state directory live), or run this command outside the sandbox.")
    return None


# A usage or rate limit, in the words each CLI writes it: Claude Code's `api_error_status 429` and "You've hit your
# 5-hour limit", Codex's `usage_limit_reached` / `rate_limit_exceeded` / "You've hit your usage limit", Gemini's
# `RESOURCE_EXHAUSTED` / "Quota exceeded", and an HTTP 429 or "Too Many Requests" from any of them.
LIMIT = re.compile(
    r"usage[_ ]limit[_ ]reached|rate[_ ]limit[_ ](?:reached|exceeded|error)|\bRESOURCE_EXHAUSTED\b|too many requests"
    r"|quota (?:exceeded|exhausted)|exceeded your (?:current )?quota"
    r"|hit (?:your|the) (?:[\w-]+ ){0,3}(?:usage |rate )?limit"
    r"|(?:status|code)[\"'\s:=_]*429\b|\bHTTP[/\d.]*\s*429\b|\b429\b[\s:()-]*(?:too many|rate|quota|usage)",
    re.IGNORECASE)
# The time the limit lifts, as the CLI gives it: "resets 9:50pm (Europe/Berlin)", "try again at 9:50 PM",
# "try again in 2h 3m", "retry after 30 seconds", Codex's "resets_in_seconds": 1234, Gemini's "retryDelay": "30s".
RESET = (
    re.compile(r"\bresets?\s+(?:at\s+|on\s+|in\s+)?([^\"\n.·|;]*?\d[^\"\n.·|;]*?(?:\([^)\n]*\))?)(?=\s*(?:[\"\n.·|;]|$))",
               re.IGNORECASE),
    re.compile(r"try again (?:at|in|after)\s+([^\"\n.|;]*?\d[^\"\n.|;]*?)(?=\s*(?:[\"\n.|;,]|$))", re.IGNORECASE),
    re.compile(r"retry (?:after|in)\s+([^\"\n.|;]*?\d[^\"\n.|;]*?)(?=\s*(?:[\"\n.|;,]|$))", re.IGNORECASE),
)
RESET_SECONDS = re.compile(r"(?:resets_in_seconds|retry_after_seconds|retry_after)[\\\"']*\s*[:=]\s*[\\\"']*(\d+)",
                           re.IGNORECASE)
RETRY_DELAY = re.compile(r"retryDelay[\\\"']*\s*[:=]\s*[\\\"']*(\d+(?:\.\d+)?)s", re.IGNORECASE)


def usage_limit(*texts: str) -> dict[str, Any] | None:
    """When the CLI stopped on the account's usage or rate limit: the line that says so and the reset time the CLI
    gave (None when it gave none). A limit is the host's, not the seat's: the seat failed for no fault of its own,
    and rerunning at once fails the same way."""
    for text in texts:
        found = LIMIT.search(text or "")
        if not found:
            continue
        start = text.rfind("\n", 0, found.start()) + 1
        end = text.find("\n", found.end())
        line = text[start:end if end >= 0 else len(text)].strip()[:300]
        reset = None
        for every in texts:
            for pattern in RESET:
                if match := pattern.search(every or ""):
                    reset = match.group(1).strip()
                    break
            if reset is None and (match := RESET_SECONDS.search(every or "") or RETRY_DELAY.search(every or "")):
                reset = f"in {round(float(match.group(1)))} seconds"
            if reset:
                break
        return {"line": line, "reset": reset}
    return None


def limit_advice(limit: dict[str, Any]) -> str:
    return ("The CLI stopped on the account's usage or rate limit"
            + (f"; it resets {limit['reset']}" if limit.get("reset") else "; it gave no reset time")
            + ". This is no fault of the seat: wait until the limit resets, then run the seat again in a fresh "
            "workspace (a referee's or the defender's: `workspaces.py again WORK SEAT`; another seat's: the command "
            "that built this one, which names the next free folder, e.g. skeptic.2); this workspace keeps the "
            "attempt's record and is refused. Rerunning before then fails the same way.")


def again_command(workspace: Path) -> str | None:
    """The one command that builds a peer-review seat's or the defender's workspace again, when this is one: its
    work folder's builds.json lists it."""
    work = workspace.parent.parent if workspace.parent.name == "seats" else workspace.parent
    try:
        builds = json.loads((work / "builds.json").read_text(encoding="utf-8"))
        rel = workspace.resolve().relative_to(work.resolve()).as_posix()
    except (OSError, ValueError):
        return None
    if not any(isinstance(b, dict) and b.get("workspace") == rel for b in builds):
        return None
    return (f"uv run --script ../manuscript-peer-review/scripts/workspaces.py again {work} {workspace.name}")


def sign_in(key: str) -> dict[str, Any]:
    """How the CLI was signed in, without any secret: the key variables removed and the route settings left that
    this CLI reads (a gateway for Claude Code says nothing about how Codex reached its model)."""
    names = {name.upper() for name in os.environ}
    return {"route": "the CLI's own sign-in", "credential_variables_removed": [n for n in CREDENTIALS if n in names],
            "route_settings_kept": [n for n in ROUTE_SETTINGS.get(key, ()) if os.environ.get(n)]}


# --- one session in a throwaway copy -----------------------------------------------------------------------------

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def validate(key: str, model: str | None, effort: str | None) -> Cli:
    if key not in CLIS:
        raise typer.BadParameter(f"Unknown CLI {key!r}; use one of {', '.join(CLIS)}.")
    cli = CLIS[key]
    if model is not None and not MODEL_NAME.fullmatch(model):
        raise typer.BadParameter("--model may contain letters, digits and . _ : @ / [ ] - only.")
    if effort is not None and effort not in cli.efforts:
        raise typer.BadParameter(f"{cli.name} takes no --effort." if not cli.efforts
                                 else f"--effort for {cli.name} is one of {', '.join(cli.efforts)}.")
    if shutil.which(key) is None:
        raise typer.BadParameter(f"{cli.name} ({key}) is not installed or not on PATH.")
    return cli


def group_options() -> dict[str, Any]:
    """Start the CLI in a process group of its own, so that stopping it also stops what it started."""
    if WINDOWS:
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}
    return {"start_new_session": True}


def stop(process: subprocess.Popen) -> None:
    """Stop the CLI and everything it started: on Windows the whole tree with taskkill, elsewhere its process group,
    politely first."""
    if WINDOWS:
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass
        try:
            process.kill()
            process.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            pass
        return
    for sig, wait in ((signal.SIGTERM, 10), (getattr(signal, "SIGKILL", signal.SIGTERM), 5)):
        try:
            os.killpg(process.pid, sig)
        except (ProcessLookupError, PermissionError):
            return
        try:
            process.wait(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue


def fresh_copy(workspace: Path, copy: Path) -> None:
    """The seat's copy of its workspace, without an earlier session's record or partial files, and writable: a file
    the run has registered is read-only, and a worksheet must be filled."""
    shutil.copytree(workspace, copy, ignore=shutil.ignore_patterns("seat-run.*", PARTIAL))
    for path in (copy, *copy.rglob("*")):
        path.chmod(path.stat().st_mode | stat.S_IWUSR)


def keep_partial(workspace: Path, copy: Path, given: dict[str, str]) -> None:
    """Keep what a stalled session had written, in the workspace's PARTIAL folder, before its copy goes."""
    for name, sha in snapshot(copy).items():
        if given.get(name) != sha:
            target = workspace / PARTIAL / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(copy / name, target)


def activity(paths: list[Path], copy: Path) -> tuple[int, float]:
    """What a running seat has done so far: the bytes its streams hold, and the newest change to a file of its copy."""
    size = sum(p.stat().st_size for p in paths if p.is_file())
    newest = 0.0
    for item in copy.rglob("*"):
        try:
            newest = max(newest, item.stat().st_mtime)
        except OSError:
            continue
    return size, newest


def wait_or_stall(process: subprocess.Popen, timeout: float, idle: float, streams: list[Path], copy: Path) -> str:
    """Wait for the session: 'done', 'timeout' after TIMEOUT seconds, or 'stalled' when neither its output nor any file
    of its copy changed for IDLE seconds (0: never)."""
    started = last_seen = time.monotonic()
    seen = activity(streams, copy)
    step = min(15.0, idle / 4) if idle else 15.0
    while True:
        left = timeout - (time.monotonic() - started)
        if left <= 0:
            return "timeout"
        try:
            process.wait(timeout=min(step, left))
            return "done"
        except subprocess.TimeoutExpired:
            pass
        now_seen = activity(streams, copy)
        if now_seen != seen:
            seen, last_seen = now_seen, time.monotonic()
        elif idle and time.monotonic() - last_seen >= idle:
            return "stalled"


def session(key: str, copy: Path, prompt: str, model: str | None, effort: str | None, timeout: float,
            stdout_path: Path, stderr_path: Path, state_dir: Path | None = None, idle: float = 0) -> dict[str, Any]:
    """Start one fresh session of the CLI in COPY with PROMPT on stdin and wait for it, at most TIMEOUT seconds. For
    Codex, STATE_DIR (outside the workspace) becomes its own CODEX_HOME with a copy of the sign-in."""
    build, read = ADAPTERS[key]
    last = Path(tempfile.mkdtemp(prefix="manuscript-seat-last-")) / "last-message.txt"
    # Codex without a model runs the default the authors configured: name it on the command line, so the command the
    # record keeps says which model was asked for, as `codex exec --model gpt-6.1-sol` would.
    configured = codex_models()[0] if key == "codex" and not model else None
    effort = effort or (codex_effort() if key == "codex" else None)
    argv = build(model or configured, effort, last)
    argv[0] = shutil.which(argv[0]) or argv[0]
    if key == "agy":
        (last.parent / "settings.json").write_text(json.dumps(agy_settings(copy, stdout_path.parent, Path.cwd())), encoding="utf-8")
    state = private_codex_home(state_dir) if key == "codex" and state_dir is not None else None
    started = time.monotonic()
    record: dict[str, Any] = {"command": argv, "started_at": now()}
    if key == "codex":
        record["codex_state"] = state or {"state": "the authors' Codex home (--shared-state)"}
    with stdout_path.open("wb") as out, stderr_path.open("wb") as err:
        process = subprocess.Popen(argv, cwd=copy, stdin=subprocess.PIPE, stdout=out, stderr=err,
                                   env=environment(key, state_dir if state else None), **group_options())
        try:
            process.stdin.write(prompt.encode("utf-8"))
            process.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        ended = wait_or_stall(process, timeout, idle, [stdout_path, stderr_path], copy)
        timed_out, stalled = ended == "timeout", ended == "stalled"
        if timed_out or stalled:
            stop(process)
    record |= {"finished_at": now(), "seconds": round(time.monotonic() - started, 1),
               "exit_code": process.returncode}
    stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace")
    stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace")
    outcome = read(stdout_text, stderr_text, last)
    shutil.rmtree(last.parent, ignore_errors=True)
    if state is not None and (note := return_sign_in(state_dir)):
        record["codex_state"]["note"] = note
    tail = error_tail(stderr_text)
    held = (held_by_limit(stdout_text) or usage_limit(stderr_text)) if stalled or timed_out else None
    if held:
        status, error = "limited", (f"{limit_advice(held)} The session was waiting on it when it was stopped: "
                                    f"{held['line']}")
        record["limit"] = held
    elif stalled:
        status, error = "stalled", (f"No output and no file written for {idle:g} seconds; the session was stopped as "
                                    "hung.")
        if key == "claude" and not any(e.get("type") == "assistant" for e in events_of(stdout_text)):
            error += (" The model had not answered once, so a usage limit or an outage is as likely as a hang: check "
                      "the account's limits before running it again.")
    elif timed_out:
        status, error = "timeout", f"No answer within {timeout:g} seconds; the session was stopped."
    elif outcome.answer and process.returncode == 0:
        status, error = "answered", ""
    else:
        status = "failed"
        error = outcome.error or f"{CLIS[key].name} exited with status {process.returncode} and no answer."
        cause = read_only_cause(stderr_text, stdout_text)
        if cause:
            error = f"{cause} ({error})"
        if tail and not (outcome.error and outcome.error in stderr_text):
            error += " Its error output ended: " + " | ".join(tail[-3:])
        if limit := usage_limit(outcome.error, stderr_text, limit_text(key, stdout_text)):
            status, error = "limited", f"{limit_advice(limit)} The CLI said: {limit['line']}"
            record["limit"] = limit
    if status != "answered" and tail:
        record["stderr_tail"] = tail
    reported = outcome.models[0] if outcome.models else None
    return record | {"status": status, "error": error, "answer": outcome.answer, "session_id": outcome.session,
                     "model_requested": model, "models_reported": outcome.models, "usage": outcome.usage,
                     "model": f"{key}/{reported or model or configured or 'default'}", "sign_in": sign_in(key)}


FIX_BRIEF = """

---

You already did this work in this folder, and the files you wrote fail a check that every seat's files must pass.
The check's output follows. Fix your own files in place so that they pass: fill what is missing from your own
reading, keep every finding you made, and change nothing else. Reply with one line saying what you fixed.

"""


def run_checks(commands: list[str], copy: Path) -> list[dict[str, Any]]:
    """Each check command, run from the current folder with {workspace} the seat's copy: its exit and its output's
    last lines."""
    results = []
    for command in commands:
        argv = [part.replace("{workspace}", copy.as_posix()) for part in shlex.split(command, posix=not WINDOWS)]
        try:
            done = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=900, check=False)
            code, output = done.returncode, (done.stdout + done.stderr).strip()
        except (OSError, subprocess.TimeoutExpired) as exc:
            code, output = -1, f"The check could not run: {exc}"
        output = output.replace(copy.as_posix(), "{workspace}").replace(str(copy), "{workspace}")
        results.append({"command": command, "exit_code": code, "output": "\n".join(output.splitlines()[-40:])})
    return results


def checked(key: str, copy: Path, prompt: str, commands: list[str], model: str | None, effort: str | None,
            timeout: float, workspace: Path, state_dir: Path | None) -> dict[str, Any]:
    """The checks on a seat's answer, and when one fails, one more session in the same copy to fix its files."""
    first = run_checks(commands, copy)
    record: dict[str, Any] = {"commands": commands, "first": first, "passed": all(r["exit_code"] == 0 for r in first)}
    if record["passed"]:
        return record
    failures = "\n\n".join(f"$ {r['command']}\n(exit {r['exit_code']})\n{r['output']}" for r in first if r["exit_code"])
    fix = session(key, copy, prompt + FIX_BRIEF + failures + "\n", model, effort, timeout,
                  workspace / "seat-run.fix.stdout.txt", workspace / "seat-run.fix.stderr.txt", state_dir)
    record["fix"] = {k: fix.get(k) for k in ("status", "error", "seconds", "session_id", "answer")}
    record["after"] = run_checks(commands, copy)
    record["passed"] = all(r["exit_code"] == 0 for r in record["after"])
    return record


def emit(result: dict[str, Any], as_json: bool, lines: list[str]) -> None:
    typer.echo(json.dumps(result, indent=2) if as_json else "\n".join(lines))


# --- commands -----------------------------------------------------------------------------------------------------

@app.command()
def detect(as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """List the supported CLIs installed here, which one this command runs inside, and the models each offers."""
    current = host()
    clis = []
    for key, cli in CLIS.items():
        path = shutil.which(key)
        entry: dict[str, Any] = {"cli": key, "name": cli.name, "family": cli.family, "installed": bool(path),
                                 "path": path, "version": version(path) if path else None, "host": key == current,
                                 "other_family": current is not None and cli.family != CLIS[current].family,
                                 "efforts": list(cli.efforts), "models": cli.models_hint, "notes": []}
        if key == "codex" and path:
            default, listed = codex_models()
            account, written_by = codex_account(), codex_cache_version()
            entry["default_model"], entry["models"], entry["sign_in"] = default, listed or entry["models"], account
            entry["notes"].append(codex_account_line(account))
            if written_by and entry["version"] and written_by not in entry["version"]:
                entry["notes"].append(f"Its list of models was written by Codex CLI {written_by}, not by this one "
                                      f"({entry['version']}); `check` asks the server itself.")
            if default and listed and default not in listed:
                entry["notes"].append(f"Its configured default model, {default}, is not among the models it lists for "
                                      f"this sign-in ({', '.join(listed)}). Run `check codex` first: an older Codex CLI "
                                      "and a personal ChatGPT plan are each offered fewer models, and updating the CLI "
                                      "or signing in to a work workspace keeps the default. Pass an older model with "
                                      "--model only when the authors choose it.")
        clis.append(entry)
    notes = []
    if os.environ.get("CODEX_SANDBOX_NETWORK_DISABLED") == "1":
        notes.append("This command runs in Codex's sandbox without network: run `models.py check` and `run` with "
                     "escalated permissions (Codex asks you to approve), or the other CLI cannot reach its model.")
    result = {"host": current, "host_family": CLIS[current].family if current else None, "clis": clis, "notes": notes}
    lines = [f"Host: {CLIS[current].name} ({CLIS[current].family})" if current else
             "Host: not recognised (no Claude Code, Codex, Gemini CLI or Antigravity session variable set)"]
    for e in clis:
        if not e["installed"]:
            lines.append(f"- {e['cli']}: not installed")
            continue
        relation = "the host" if e["host"] else "another model family" if e["other_family"] else (
            "same family as the host: another model, not another family" if current else e["family"])
        models = ", ".join(e["models"]) if isinstance(e["models"], list) else e["models"]
        lines.append(f"- {e['cli']}: {e['name']} {e['version']}, {e['family']}; {relation}"
                     + (f"; models: {models}" if models else ""))
        lines.extend(f"  note: {n}" for n in e["notes"])
    lines.extend(f"Note: {n}" for n in notes)
    emit(result, as_json, lines)


@app.command()
def check(cli: str, model: Annotated[str | None, typer.Option()] = None,
          effort: Annotated[str | None, typer.Option()] = None,
          timeout: Annotated[float, typer.Option(help="Seconds")] = 180,
          shared_state: Annotated[bool, typer.Option("--shared-state", help="Codex: use the authors' Codex home as "
                                                     "its state directory, not one of its own")] = False,
          as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """One tiny call in an empty folder: is the CLI signed in, and does it accept the model? Sends no manuscript."""
    info = validate(cli, model, effort)
    with tempfile.TemporaryDirectory(prefix="manuscript-seat-check-") as folder:
        base = Path(folder)
        (base / "copy").mkdir()
        result = session(cli, base / "copy", PING, model, effort, timeout, base / "stdout", base / "stderr",
                         None if shared_state else base / "codex-home")
    result = {"cli": cli, "name": info.name, "version": version(cli)} | result
    ok = result["status"] == "answered"
    default_model = None
    if cli == "codex" and not ok and model and REFUSED_MODEL.search(result["error"]):
        # Before blaming the CLI's age, see whether its default model answers: a name that is no model id is refused
        # with the same words.
        with tempfile.TemporaryDirectory(prefix="manuscript-seat-check-") as folder:
            base = Path(folder)
            (base / "copy").mkdir()
            fallback = session(cli, base / "copy", PING, None, effort, timeout, base / "stdout", base / "stderr",
                               None if shared_state else base / "codex-home")
        if fallback["status"] == "answered":
            default_model = fallback.get("model") or "its default"
            result["default_model_answered"] = default_model
    advice = (codex_refusal_advice(result["error"], result["version"], model, default_model)
              if cli == "codex" and not ok else "")
    if cli == "codex":
        result["account"] = codex_account()
    emit(result | ({"advice": advice} if advice else {}), as_json,
         [f"{info.name}: {'ready' if ok else result['status']}, model {result['model']}"
          + ("" if ok else f". {result['error']}"), *([advice] if advice else []),
          *(["Its error output:", *(f"  {line}" for line in result.get("stderr_tail", []))]
            if not ok and result.get("stderr_tail") else []),
          *([codex_account_line(result["account"])] if cli == "codex" else []), *sign_in_lines(result["sign_in"])])
    raise typer.Exit(EXIT_CODES.get(result["status"], 1))


@app.command()
def run(cli: str,
        workspace: Annotated[Path, typer.Option(help="The seat's workspace: everything it may read")],
        brief: Annotated[Path, typer.Option(help="The seat's brief, sent as its whole prompt; the workspace's "
                                                 "path in it is replaced by the copy's")],
        model: Annotated[str | None, typer.Option()] = None,
        effort: Annotated[str | None, typer.Option()] = None,
        timeout: Annotated[float, typer.Option(help="Seconds before the session is stopped")] = 3600,
        idle: Annotated[float, typer.Option(help="Seconds with no output and no file written before a session is "
                                                 "stopped as hung and started once more (0: never). Claude Code prints "
                                                 "nothing until it ends, so keep it above one model call")] = 1800,
        shared_state: Annotated[bool, typer.Option("--shared-state", help="Codex: use the authors' Codex home as "
                                                   "its state directory, not one of its own")] = False,
        expect: Annotated[list[str] | None, typer.Option("--expect", help="A file the seat must write (repeat): a "
                                                          "session that returns none of them failed, whatever it "
                                                          "answered")] = None,
        check: Annotated[list[str] | None, typer.Option("--check", help="A command that checks the seat's files "
                                                         "({workspace} is its copy), repeatable: on a failure the "
                                                         "seat is asked once to fix them")] = None,
        as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """Run one seat as a fresh session of CLI in a copy of WORKSPACE; copy back the files it wrote."""
    info = validate(cli, model, effort)
    workspace = workspace.expanduser().resolve()
    if not workspace.is_dir():
        raise typer.BadParameter(f"{workspace} is not a folder.")
    if (workspace / RECORD).exists():
        try:
            prior = json.loads((workspace / RECORD).read_text(encoding="utf-8"))
            earlier = prior.get("status")
        except (OSError, ValueError, AttributeError):
            prior, earlier = {}, None
        if earlier == "running":
            if still_running(prior):
                raise typer.BadParameter(
                    f"A seat is running in {workspace} now (models.py pid {prior.get('pid')} on this machine, since "
                    f"{prior.get('started_at')}); wait for it, or prepare a fresh workspace for another attempt.")
            raise typer.BadParameter(
                f"A seat started in {workspace} at {prior.get('started_at')} and never finished: the models.py that "
                f"ran it ({prior.get('machine')}, pid {prior.get('pid')}) stopped before it recorded an end, and none "
                "of the seat's files came back. Build the seat again in a fresh workspace (`workspaces.py again WORK "
                "SEAT`, or the command that built this one) and run there.")
        raise typer.BadParameter(
            f"A seat already ran in {workspace} ({RECORD}, status {earlier or 'unknown'}); prepare a fresh workspace "
            "for each seat, model and attempt ("
            + (f"`{command}`" if (command := again_command(workspace)) else
               "the command that built this one names the next free folder, e.g. skeptic.2")
            + "), and run there. "
            + ("Its record says it wrote every file it had to: use them as they are." if earlier == "answered" else
               "Files it returned stay here for reading; the new attempt starts from the fresh workspace only."))
    if not brief.is_file() or not brief.read_text(encoding="utf-8").strip():
        raise typer.BadParameter(f"{brief} is not a non-empty brief.")
    given = snapshot(workspace)
    searched = 0  # an Antigravity seat's web searches, a stalled first session's included
    parent = Path(tempfile.mkdtemp(prefix="manuscript-seat-"))
    copy = parent / "workspace"
    try:
        fresh_copy(workspace, copy)
        text = brief.read_text(encoding="utf-8")
        named = {str(workspace): str(copy), workspace.as_posix(): copy.as_posix()}  # the same on POSIX
        prompt = text
        for given_path, copy_path in named.items():
            prompt = prompt.replace(given_path, copy_path)
        if cli == "agy":
            prompt = prompt.rstrip("\n") + "\n" + AGY_NOTE
        (workspace / "seat-run.prompt.md").write_text(prompt, encoding="utf-8")
        # Written before the session starts, so a seat that is still running, or whose models.py was killed, is seen
        # (runs.py times, a second run in the same workspace); the end replaces it with the whole record.
        (workspace / RECORD).write_text(json.dumps(
            {"cli": cli, "name": info.name, "model": model, "effort": effort, "status": "running",
             "started_at": now(), "pid": os.getpid(), "machine": socket.gethostname(),
             "workspace": str(workspace), "brief": str(brief.resolve()), "prompt": "seat-run.prompt.md"},
            indent=2) + "\n", encoding="utf-8")
        result = session(cli, copy, prompt, model, effort, timeout,
                         workspace / "seat-run.stdout.txt", workspace / "seat-run.stderr.txt",
                         None if shared_state else parent / "codex-home", idle)
        if result["status"] == "stalled":  # a hung session (a host's stall): one fresh start in a fresh copy
            searched = web_searches((workspace / "seat-run.stdout.txt").read_text(encoding="utf-8", errors="replace"))
            keep_partial(workspace, copy, given)
            shutil.rmtree(copy, ignore_errors=True)
            fresh_copy(workspace, copy)
            first = {k: result[k] for k in ("started_at", "seconds", "error")}
            result = session(cli, copy, prompt, model, effort, timeout,
                             workspace / "seat-run.stdout.txt", workspace / "seat-run.stderr.txt",
                             None if shared_state else parent / "codex-home", idle)
            result["restarted_after_stall"] = first
        if check and result["status"] == "answered":
            result["check"] = checked(cli, copy, prompt, check, model, effort, timeout, workspace,
                                      None if shared_state else parent / "codex-home")
        after = snapshot(copy)
        returned, changed, kept = [], [], []
        wanted = {Path(name).as_posix() for name in expect or []}
        for name, sha in after.items():
            if name not in given or (sha != given[name] and name in wanted):
                # a new file, or a worksheet the seat was given to fill (one it must write, --expect)
                target = workspace / name
                if target.exists() and name not in given:  # never overwrite: report it instead
                    changed.append(name)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.unlink(missing_ok=True)  # a filled worksheet takes the empty one's place, read-only or not
                shutil.copy2(copy / name, target)
                returned.append(name)
            elif sha != given[name]:  # kept apart, so the seat's version is never lost with the copy
                changed.append(name)
                target = workspace / CHANGED / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(copy / name, target)
                kept.append((CHANGED + "/" + name))
        deleted = [name for name in given if name not in after]
    finally:
        shutil.rmtree(parent, ignore_errors=True)
    answer = result.pop("answer")
    if answer:
        (workspace / ANSWER).write_text(answer + "\n", encoding="utf-8")
    # a file it must write that it was given and left as it was is not written (an unfilled worksheet)
    missing = [name for name in expect or [] if not (workspace / name).is_file()
               or (Path(name).as_posix() in given and Path(name).as_posix() not in returned)]
    unparsable = {name: problem for name in expect or [] if name not in missing
                  and (problem := json_problem(workspace / name)) is not None}
    if unparsable:
        result["unparsable"] = unparsable
    if result["status"] in ("limited", "timeout", "failed") and expect and not missing and not unparsable \
            and all(name in returned for name in expect):
        # The session stopped (a usage limit at its very end, most often) after it had written every file it must:
        # the work is there, and a rerun would only redo it.
        result["stopped"] = {"status": result["status"], "error": result["error"]}
        result |= {"status": "answered",
                   "error": "",
                   "note": f"The session ended with status {result['status']} after it had written every file it "
                           f"must ({', '.join(expect)}); they are used as written."}
    if result["status"] == "answered" and unparsable and not missing:
        result |= {"status": "failed",
                   "error": "The session answered, but a file it must write does not parse: "
                            + "; ".join(f"{name}: {problem}" for name, problem in unparsable.items())}
    if result["status"] == "answered" and missing:
        stderr_text = (workspace / "seat-run.stderr.txt").read_text(encoding="utf-8", errors="replace")
        cause = read_only_cause(stderr_text, (workspace / "seat-run.stdout.txt").read_text(encoding="utf-8",
                                                                                          errors="replace"))
        stdout_text = (workspace / "seat-run.stdout.txt").read_text(encoding="utf-8", errors="replace")
        tail = error_tail(stderr_text)
        result |= {"status": "failed",
                   "error": (f"The session answered but wrote none of what it must ({', '.join(missing)})."
                             + (f" {cause}" if cause else "")
                             + (" Its error output ended: " + " | ".join(tail[-3:]) if tail and not cause else ""))}
        if limit := usage_limit("" if cli == "agy" else answer, stderr_text, limit_text(cli, stdout_text)):
            result |= {"status": "limited", "limit": limit,
                       "error": f"{limit_advice(limit)} The CLI said: {limit['line']}"}
        if tail:
            result["stderr_tail"] = tail
    commands = shell_commands((workspace / "seat-run.stdout.txt").read_text(encoding="utf-8", errors="replace")
                              if (workspace / "seat-run.stdout.txt").is_file() else "")
    if commands is not None:
        result["commands"] = commands
    for stream in (workspace / "seat-run.stdout.txt", workspace / "seat-run.fix.stdout.txt"):
        if stream.is_file():
            searched += web_searches(stream.read_text(encoding="utf-8", errors="replace"))
    if searched:
        result["web_searches"] = searched
    # An empty stream leaves no file: runs.py add registers no empty evidence, and the record says the stream was empty.
    streams = {}
    for key in ("stdout", "stderr"):
        stream = workspace / f"seat-run.{key}.txt"
        if stream.is_file() and stream.stat().st_size == 0:
            stream.unlink()
        streams[key] = stream.name if stream.is_file() else None
    record = {"cli": cli, "name": info.name, "family": family_of(cli, result["model"].partition("/")[2]), "version": version(cli), "host": host()} | result | {
        "read_isolation": info.read_isolation, "write_isolation": ("by the host's Codex sandbox (the seat runs inside it, without a sandbox of its own)"
                            if cli == "codex" and inside_codex() else
                            "by deny rules over every folder that stood beside the copy at the start" if cli == "agy" else "enforced"),
        "standing_instructions": info.instructions,
        "workspace": str(workspace), "brief": str(brief.resolve()),
        "workspace_path_in_brief_replaced": sum(text.count(given_path) for given_path in named),
        "prompt": "seat-run.prompt.md", "answer": ANSWER if answer else None,
        "stdout": streams["stdout"], "stderr": streams["stderr"],  # None: the stream was empty, and no file is kept
        "returned": returned, "changed_not_returned": changed, "changed_kept_in": kept, "deleted_in_copy": deleted}
    (workspace / RECORD).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    lines = [f"{info.name} ({record['model']}): {record['status']} in {record['seconds']} s"
             + (f". {record['error']}" if record["error"] else ""),
             f"Isolation: {READS[info.read_isolation]}; the authors' own instructions, memory and plugins "
             f"{info.instructions}."]
    if cli == "codex" and record["status"] != "answered" and (advice := codex_refusal_advice(record["error"],
                                                                                          record["version"])):
        lines[1:1] = [advice, codex_account_line(codex_account())]
    lines += sign_in_lines(record["sign_in"])
    if returned:
        lines.append("Returned: " + ", ".join(returned))
    if changed:
        lines.append(f"Changed in the copy (the workspace keeps its own; the seat's versions are in {CHANGED}/): "
                     + ", ".join(changed))
    if record.get("note"):
        lines.append(record["note"])
    for name, problem in (record.get("unparsable") or {}).items():
        lines.append(f"{name} does not parse: {problem}")
    if commands is not None:
        failed = commands["failed"]
        lines.append(f"Shell commands: {commands['run']} run, {len(failed)} failed"
                     + (": " + "; ".join(f"{f['command'][:80]} (exit {f['exit_code']})" for f in failed[:3])
                        + (f"; {len(failed) - 3} more in the record" if len(failed) > 3 else "") if failed else ""))
    if searched:
        lines.append(f"It searched the web {'once' if searched == 1 else f'{searched} times'}, although its prompt forbade "
                     "it: its findings may rest on more than the files it was given, and its queries left this machine.")
    if record.get("check"):
        verdict = record["check"]
        lines.append("Check: " + ("passed" if verdict["passed"] and "fix" not in verdict else
                                  "failed, then passed after the seat fixed its files" if verdict["passed"] else
                                  "still fails after the seat was asked once to fix its files; read check.after in "
                                  f"{RECORD} before merging"))
    if answer:
        lines.append(f"Answer: {workspace / ANSWER}")
    lines.append(f"Record: {workspace / RECORD}")
    # One fixed last line to wait on ("exit" alone also appears in other lines).
    if record["status"] == "limited":
        command = again_command(workspace)
        lines.append("Wait until the limit resets"
                     + (f" ({record['limit']['reset']})" if record["limit"].get("reset") else "")
                     + (f", then build a fresh workspace with `{command}` and run the seat there with the brief it "
                        "prints." if command else
                        ", then build a fresh workspace (the command that built this one names the next free "
                        "folder, e.g. skeptic.2) and run the seat there."))
    elif record["status"] != "answered" and (command := again_command(workspace)):
        lines.append(f"To run it again, build a fresh workspace with `{command}` and run the seat there with the brief "
                     "it prints" + (" (add --keep-answers to go on from the concerns it answered)."
                                    if workspace.name.startswith("defender") else "."))
    lines.append(f"Seat finished: {record['status']} ({workspace.name})")
    emit(record, as_json, lines)
    raise typer.Exit(EXIT_CODES.get(record["status"], 1))


def json_problem(path: Path) -> str | None:
    """Why a .json file a seat wrote does not parse, said so that the fix is plain; None when it parses (or is no
    .json file). A complete document followed by stray text (a closing brace too many) is named as such, with the
    stray text: the reader decides whether to keep the document before it, and the seat's own file stays as written."""
    if path.suffix.lower() != ".json":
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return f"cannot be read ({exc})"
    try:
        json.loads(text)
        return None
    except json.JSONDecodeError as exc:
        try:
            _, end = json.JSONDecoder().raw_decode(text.lstrip())
        except json.JSONDecodeError:
            return f"not JSON ({exc.msg}, line {exc.lineno} column {exc.colno})"
        after = text.lstrip()[end:]
        rest = after.strip()
        line = text.count("\n", 0, len(text) - len(text.lstrip()) + end + len(after) - len(after.lstrip())) + 1
        return (f"one complete JSON document, then stray text after it from line {line}: {rest[:40]!r}. The "
                f"document before it is whole; a reader may keep it (a copy without the stray text) and say so.")


def sign_in_lines(route: dict[str, Any]) -> list[str]:
    lines = []
    if route["credential_variables_removed"]:
        lines.append("Not passed to the CLI, so that it used its own sign-in: "
                     + ", ".join(route["credential_variables_removed"]) + ".")
    if route["route_settings_kept"]:
        lines.append("Note: " + ", ".join(route["route_settings_kept"]) + " is set, so the CLI may have sent its "
                     "requests that way rather than through its own sign-in.")
    return lines


def utf8_streams() -> None:
    """A CLI's answer can hold any character; a Windows console's code page would otherwise fail on it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    utf8_streams()
    app()
