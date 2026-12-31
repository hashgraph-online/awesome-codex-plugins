"""Start a Claude Code or Codex session that nobody watches, follow it from any process, and read how it ended.

A session outlives the process that started it. Its folder holds the prompt, what the host printed and the process, so
whoever comes next can go on from there. Nothing here knows about plans, units or policies.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import threading
import time
from typing import IO, Any

from . import storage as _storage

if os.name != "nt":
    import fcntl

HOSTS = {"claude": "Claude Code", "codex": "Codex"}
TURN_ENDS = ("result", "turn.completed", "turn.failed")  # The event with which either host says that its turn is over.
PROMPT, OUT, ERR, RECORD = "prompt.md", "out.jsonl", "err.txt", "session.json"
SEEN, UNSEEN = "seen", 10  # Whose time is the last look at a session at work, and for how many seconds it may have gone on after.
# What building takes. Claude Code's other tools message people, publish pages, schedule work or leave the checkout. On
# Windows it runs commands in the Bash that comes with Git, so that one set of rules holds everywhere.
TOOLS = ("Agent", "Bash", "Edit", "Glob", "Grep", "LSP", "NotebookEdit", "Read", "Skill", "TaskStop", "ToolSearch", "WebFetch",
         "WebSearch", "Write")

# A session started from inside another one would take over its identity, effort and models. What signs in or finds
# the host's own folders stays.
_FROM_HOST = re.compile(r"CLAUDE|CODEX_|AI_AGENT$|ANTHROPIC_DEFAULT_\w+_MODEL$")
_STAYS = re.compile(r"CLAUDE_CONFIG_DIR$|CODEX_(HOME|API_KEY)$|CLAUDE_CODE_(OAUTH_\w+|USE_\w+|SKIP_\w+_AUTH|CLIENT_\w+"
                    r"|CERT_STORE|GIT_BASH_PATH|PLUGIN_CACHE_DIR|SHELL)$")

_SPENT = re.compile(r"spend limit|credit balance|out of (\w+ )?credits|credits (ran out|required)|(shared|group's) budget", re.I)
_LIMIT = re.compile(r"hit your [\w ]*limit|usage limit", re.I)
_ACCOUNT = re.compile(r"/login|log(ged)? ?in|sign(ed)?[ -](in|out)|authenticat|unauthorized|api key|credential|organization"
                      r"|on hold|not (available|supported) (with|when)|selected model|model id|model .*not found", re.I)
_PASSING = re.compile(r"overloaded|(high|heavy) (load|demand)|time[ds]? ?out|connect|network|socket|stream|temporarily"
                      r"|unavailable|no response|stalled|asleep|to sleep|too many requests|\b(429|5\d\d)\b", re.I)
_RESET = re.compile(r"(?:resets|try again at)\s+(?:(?P<name>[A-Za-z]{3})[a-z]*\.?\s+(?:(?P<day>\d{1,2})(?:st|nd|rd|th)?,?\s+"
                    r"(?:(?P<year>\d{4}),?\s+)?(?:at\s+)?)?)?(?P<hour>\d{1,2})(?::(?P<minute>\d\d))?\s*(?P<half>[ap])\.?m", re.I)
_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


@dataclass(frozen=True)
class Ending:
    """How a session ended.

    finished: it ended its own turn. budget: it reached its own dollar cap. limit: the plan's usage ran out until
    `resets_at`. account: only the user can go on, by signing in or paying. unavailable: the service or the network
    failed. failed: the host refused or broke. cut: it stopped without a word, killed or switched off.
    `extra` says that the plan had run out and the account's usage credits paid for the rest.
    """
    how: str = "cut"
    said: str = ""
    session: str | None = None
    dollars: float | None = None
    tokens: int = 0
    resets_at: float | None = None
    denied: tuple[tuple[str, str], ...] = ()  # The tool of each refused call, and what it was about.
    error: str = ""
    extra: bool = False
    worked: bool = False  # It used a tool, so that what failed later is about its work and not about how it was started.


def installed(host: str) -> bool:
    return shutil.which(host) is not None


def program(host: str) -> str:
    if found := shutil.which(host):
        return os.path.abspath(found)
    raise ValueError(f"{HOSTS[host]} is not installed here: there is no `{host}` on the PATH.")


def environment(environ: Mapping[str, str]) -> dict[str, str]:
    """The user's own environment, without what a host session around this process added to it."""
    nested = environ.get("CLAUDECODE") or environ.get("CODEX_THREAD_ID")
    return {name: value for name, value in environ.items()
            if not nested or _STAYS.match(name) or not _FROM_HOST.match(name)}


def command(host: str, cwd: Path, *, settings: Path | None = None, plugin: Path | None = None, model: str | None = None,
            dollars: float | None = None, network: bool = False) -> list[str]:
    """The command of one session; its prompt comes through standard input. Whatever it would ask for is refused, and
    Codex passes over the user's own settings and rules, which could widen its sandbox or let commands out of it."""
    if host == "claude":
        return [program(host), "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
                "--permission-prompts", "none", "--strict-mcp-config", "--tools", ",".join(TOOLS),
                *(["--settings", str(settings)] if settings else []), *(["--plugin-dir", str(plugin)] if plugin else []),
                *(["--max-budget-usd", f"{dollars:g}"] if dollars else []), *(["--model", model] if model else [])]
    return [program(host), "exec", "--json", "-s", "workspace-write", "-c", 'approval_policy="never"',
            "-c", f"sandbox_workspace_write.network_access={'true' if network else 'false'}", "--ignore-user-config",
            "--ignore-rules", "-C", str(cwd),
            *(["-m", model] if model else []), "-"]


def spawn(argv: list[str], cwd: Path, env: Mapping[str, str], stdin: IO[bytes] | int, stdout: IO[bytes],
          stderr: IO[bytes]) -> subprocess.Popen[bytes]:
    """Start a process that goes on after this one has ended."""
    env = {**env, "PWD": str(cwd)}  # A shell and the guard name the folder by it, and it can name another one, or this one by a link.

    def begin(flags: int) -> subprocess.Popen[bytes]:
        return subprocess.Popen(argv, cwd=cwd, env=env, stdin=stdin, stdout=stdout, stderr=stderr, creationflags=flags,
                                start_new_session=os.name != "nt")

    if os.name != "nt":
        return begin(0)
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    try:  # A job can end its processes together with the one that made it.
        return begin(flags | subprocess.CREATE_BREAKAWAY_FROM_JOB)
    except PermissionError:
        return begin(flags)


def start(folder: Path, host: str, argv: list[str], cwd: Path, prompt: str, env: Mapping[str, str]) -> None:
    folder.mkdir(parents=True)
    record = {"host": host, "argv": argv, "cwd": str(cwd), "started_at": _storage.now_iso()}
    _storage.write_json(folder / RECORD, record)
    (folder / PROMPT).write_text(prompt, encoding="utf-8")
    with (folder / PROMPT).open("rb") as asked, (folder / OUT).open("ab") as out, (folder / ERR).open("ab") as err:
        if os.name != "nt":
            fcntl.flock(out, fcntl.LOCK_EX)  # The session keeps this lock through its own copy of `out`.
        process = spawn(argv, cwd, env, asked, out, err)
    _storage.write_json(folder / RECORD, {**record, "pid": process.pid})
    threading.Thread(target=process.wait, daemon=True).start()  # An ended child stays a process until it is waited for.


def running(folder: Path) -> bool:
    """Whether a session still has its output open. Unlike a process number, that can never belong to another program,
    and it holds from before the session's first moment."""
    return held(folder / OUT)


def held(path: Path) -> bool:
    """Whether a process has this file open and locked. To ask that writes nothing, so a sandbox allows it."""
    try:
        if os.name == "nt":
            os.rename(path, path)  # Windows refuses to rename a file that a program has open.
        else:
            with path.open("rb") as file:
                fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except (BlockingIOError, PermissionError):
        return True
    return False


def begun(folder: Path) -> bool:
    """Whether a session was started here. Whoever was about to can have been killed just before."""
    out = folder / OUT
    return "pid" in _record(folder) or running(folder) or out.is_file() and out.stat().st_size > 0


def seen(folder: Path) -> None:
    """Note that a session is at work now. It can change files for long without a word."""
    (folder / SEEN).touch()


def last_word(folder: Path) -> float:
    """Until when a session may have worked, as a file's time: when it last printed something, or shortly after someone last
    saw it at work. 0 for one that never began."""
    times = [0.0]
    for name, more in ((OUT, 0), (SEEN, UNSEEN)):
        with suppress(FileNotFoundError):
            times.append((folder / name).stat().st_mtime + more)
    return max(times)


class Watch:
    """What a session has done so far. Each look reads on from the last one."""

    def __init__(self, folder: Path):
        self.path, self.read = folder / OUT, 0
        self.over: float | None = None  # Since when it has said nothing after the result of a turn.
        self.paying = False  # Usage credits pay for it, now that the plan has run out.
        self.used: set[str] = set()  # The tools that did something for it. A host may refuse a wrong call before hooks see it.
        self._calls: dict[str, str] = {}

    def look(self) -> None:
        try:
            with self.path.open("rb") as out:
                out.seek(self.read)
                said = out.read()
        except FileNotFoundError:
            return
        said = said[:said.rfind(b"\n") + 1]
        self.read += len(said)
        for event in _parsed(said.decode("utf-8", "replace").split("\n")):
            self.over = time.monotonic() if event.get("type") in TURN_ENDS else None
            self.paying |= bool((event.get("rate_limit_info") or {}).get("isUsingOverage"))
            for part in _content(event):
                if part.get("type") == "tool_use":
                    self._calls[part["id"]] = part["name"]
                elif (part.get("type") == "tool_result" and (name := self._calls.pop(part["tool_use_id"], None))
                      and not part.get("is_error")):
                    self.used.add(name)


def _record(folder: Path) -> dict[str, Any]:
    try:
        return _storage.load_json(folder / RECORD)
    except FileNotFoundError:
        return {}


def _family(pid: int) -> set[int]:
    """The processes below one. A host can give a command a group of its own, which the host's group signal misses."""
    try:
        listed = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return set()  # Small containers have no `ps`; the group signal still reaches the host itself.
    parents = {int(row[0]): int(row[1]) for line in listed.splitlines() if len(row := line.split()) == 2}
    found, level = set(), {pid}
    while level := {child for child, parent in parents.items() if parent in level} - found:
        found |= level
    return found


def stop(folder: Path, patience: float = 10) -> None:
    """End a session and what it started, asking first so that the host can still write down what it did."""
    if not running(folder):
        return
    if not (pid := _record(folder).get("pid")):  # Whoever started it was killed at that very moment.
        raise OSError(f"A session is at work in {folder}, and its process number is not known: end it yourself.")
    seen(folder)
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=60)
        return
    family = _family(pid)
    with suppress(ProcessLookupError, PermissionError):
        os.killpg(pid, signal.SIGTERM)
    until = time.monotonic() + patience
    while running(folder) and time.monotonic() < until:
        seen(folder)
        time.sleep(.05)
    for number in (pid, *family):
        with suppress(ProcessLookupError, PermissionError):
            os.kill(number, signal.SIGKILL)


def reset_time(text: str, now: datetime) -> float | None:
    """When a limit ends, from the host's own words, which give the local time and only sometimes a day."""
    if not (found := _RESET.search(text)):
        return None
    hour = int(found["hour"]) % 12 + (12 if found["half"].lower() == "p" else 0)
    name = (found["name"] or "").lower()
    try:
        when = now.replace(hour=hour, minute=int(found["minute"] or 0), second=0, microsecond=0)
        if name in _MONTHS and found["day"]:
            when = when.replace(month=_MONTHS.index(name) + 1, day=int(found["day"]), year=int(found["year"] or now.year))
            if not found["year"] and when < now - timedelta(days=1):
                when = when.replace(year=now.year + 1)
        elif name in _DAYS:
            when += timedelta(days=(_DAYS.index(name) - now.weekday()) % 7)
            when += timedelta(days=7 if when < now else 0)
        elif when < now:
            when += timedelta(days=1)
    except ValueError:
        return None
    return when.timestamp()


def _failure(text: str, status: int | None = None, *, limited: bool = False) -> str:
    """What kind of failure the host's own words describe."""
    if _SPENT.search(text):
        return "account"
    if limited or _LIMIT.search(text):
        return "limit"
    if status in (401, 403) or _ACCOUNT.search(text):
        return "account"
    return "unavailable" if status == 429 or (status or 0) >= 500 or _PASSING.search(text) else "failed"


def _parsed(lines: Iterable[str]) -> Iterator[dict[str, Any]]:
    """The events in these lines, without one that was cut in the middle."""
    for line in lines:
        with suppress(ValueError):
            if isinstance(event := json.loads(line), dict):
                yield event


def _content(event: Mapping[str, Any]) -> list[dict[str, Any]]:
    """What a message of a Claude Code session is made of, such as text and calls of tools."""
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []


def _events(path: Path) -> Iterator[dict[str, Any]]:
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            yield from _parsed(stream)
    except FileNotFoundError:
        return


def _refused(denial: dict[str, Any]) -> tuple[str, str]:
    """The tool of a refused call, and the command or the file it was about."""
    asked = denial.get("tool_input")
    asked = asked if isinstance(asked, dict) else {}
    about = next((str(asked[key]) for key in ("command", "file_path", "notebook_path", "url", "skill") if asked.get(key)), "")
    return str(denial.get("tool_name") or "tool"), about


def _failed(ending: Ending, error: str, now: datetime, status: int | None = None, *, limited: bool = False) -> Ending:
    """This ending with the failure its error describes; what the host's events gave for the reset stays."""
    how = _failure(error, status, limited=limited)
    resets_at = (ending.resets_at or reset_time(error, now)) if how == "limit" else None
    return replace(ending, how=how, error=error, resets_at=resets_at)


def _claude(events: Iterator[dict[str, Any]], now: datetime) -> Ending:
    seen, result, limited = Ending(), None, False
    for event in events:
        seen = replace(seen, session=event.get("session_id") or seen.session, worked=seen.worked or any(
            part.get("type") == "tool_use" for part in _content(event)))
        if event.get("type") == "rate_limit_event":
            info = event.get("rate_limit_info") or {}
            limited = info.get("status") == "rejected"
            seen = replace(seen, extra=seen.extra or bool(info.get("isUsingOverage")),
                           resets_at=info.get("resetsAt") if limited or info.get("isUsingOverage") else None)
        elif event.get("type") == "result":
            result = event
    if result is None:
        return replace(seen, how="limit") if limited else seen
    models = (result.get("modelUsage") or {}).values()
    denials = [row for row in result.get("permission_denials") or [] if isinstance(row, dict)]
    seen = replace(seen, said=str(result.get("result") or ""), dollars=result.get("total_cost_usd"),
                   denied=tuple(_refused(row) for row in denials),
                   tokens=sum(int(row.get(key) or 0) for row in models for key in
                              ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")))
    subtype = str(result.get("subtype") or "")
    if subtype == "error_max_budget_usd" or result.get("terminal_reason") == "budget_exhausted":
        return replace(seen, how="budget")
    if subtype == "success" and not result.get("is_error"):
        return replace(seen, how="finished")
    error = seen.said or "; ".join(map(str, result.get("errors") or [])) or subtype
    return _failed(replace(seen, said=""), error, now, result.get("api_error_status"), limited=limited)


def _codex(events: Iterator[dict[str, Any]], now: datetime) -> Ending:
    seen, ended = Ending(), None
    for event in events:
        kind, item = event.get("type"), event.get("item") or {}
        if kind == "thread.started":
            seen = replace(seen, session=event.get("thread_id"))
        elif kind == "item.completed" and item.get("type") == "agent_message":
            seen = replace(seen, said=str(item.get("text") or ""))
        elif kind == "item.completed" and item.get("status") == "declined":
            seen = replace(seen, denied=(*seen.denied, ("Bash", str(item.get("command") or item.get("type")))))
        elif kind == "item.completed" and item.get("type") not in ("reasoning", "error"):
            seen = replace(seen, worked=True)
        elif kind in ("turn.completed", "turn.failed"):
            usage = event.get("usage") or {}
            tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
            seen, ended = replace(seen, tokens=seen.tokens + tokens), event
    if ended is None:
        return seen
    if ended["type"] == "turn.completed":
        return replace(seen, how="finished")
    return _failed(seen, str((ended.get("error") or {}).get("message") or "The turn failed."), now)


def read(folder: Path) -> Ending:
    """How the session in this folder ended. A host that never got as far as an event says why in its other output."""
    now = datetime.now()
    ending = (_codex if _record(folder).get("host") == "codex" else _claude)(_events(folder / OUT), now)
    if ending.how != "cut":
        return ending
    try:
        error = (folder / ERR).read_text(encoding="utf-8", errors="replace").strip()[-2000:]
    except FileNotFoundError:
        error = ""
    return _failed(ending, error, now) if error and not ending.session else replace(ending, error=error)
