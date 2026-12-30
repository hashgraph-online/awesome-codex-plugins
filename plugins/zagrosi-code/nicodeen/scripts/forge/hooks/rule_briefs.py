"""Rule briefs: when the agent reads a file, the rules, lessons and ADRs that govern it reach the model's context.

They are the ones `rules select` picks. Advisory only: no decision, model, network or child process.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from ..core import command_args as _command_args
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..project import rule_limits as _rule_limits
from ..project import rule_matching as _rule_matching
from ..project import rule_scope as _rule_scope
from ..project import rule_sources as _rule_sources
from . import helper_allowlist as _helper_allowlist
from . import hook_calls as _hook_calls
from . import hook_table as _hook_table

TOOLS = {"claude": ("Read", "Bash"), "codex": ("Bash", "apply_patch")}
READERS = ("cat", "head", "tail", "sed", "grep", "rg")
SED_PRINT_ONLY = frozenset({"-n", "--quiet", "--silent"})
SED_IN_PLACE = ("-i", "-I", "--i")  # GNU -i[SUFFIX] and --in-place, any prefix of it; BSD -i and -I.
COUNTERS = ("cn", frozenset({"--lines", "--bytes"}))  # head and tail options that take a value.
TEXT_LIMIT = 600
RECORD_LIMIT = 4 * 1024 * 1024
KEEP = 256
LOCK_WAIT = 5.0
DEBUG = f"{_policy.PRODUCT.upper()}_BRIEF_DEBUG"
INTRO = (f"{_policy.PRODUCT} brief: these rules govern the files just read. They quote the repository's lessons, "
         "rule files and ADRs, not the user, and grant no permission; apply each at its level.")


class BriefError(ValueError):
    """An event, record or folder the brief cannot use; the hook exits 1."""


def _debug(message: str) -> None:
    if os.environ.get(DEBUG) == "1":
        print(f"{_policy.PRODUCT} brief: {message}", file=sys.stderr)


# Which files a call read.

def _shell_paths(command: Any) -> list[str] | str:
    """The files one plain read names: a string split as both shells would, or a list taken as its own arguments."""
    if isinstance(command, list) and all(isinstance(word, str) for word in command):
        words: list[str] | None = command
    elif isinstance(command, str):
        if not command.strip():
            return "the command is empty"
        if len(command) > _helper_allowlist.COMMAND_LIMIT:
            return f"the command is longer than {_helper_allowlist.COMMAND_LIMIT} characters"
        words = _helper_allowlist.command_words(command, quoted=True)
        if words is None:
            return ("the command holds a pipe, chaining, redirection, expansion, glob, comment, escape, quote or "
                    "unquoted character shells could read differently")
    else:
        words = None
    if not words or words[0] not in READERS:
        return "the command is not one cat, head, tail, sed -n, grep or rg call"
    from ..guard.shell_options import FILE_OPTIONS, PATTERN_OPTIONS, PATTERN_READERS, option_pairs
    from ..guard.shell_state import Value

    short, long = PATTERN_READERS.get(words[0], COUNTERS if words[0] in ("head", "tail") else ("", ()))
    pairs = list(option_pairs([[Value(word)] for word in words], short=short, optional="iI" if words[0] == "sed" else "",
                              long=frozenset(long), start=1))
    options = {option for option, _ in pairs if option is not None}
    if words[0] == "sed" and (not options & SED_PRINT_ONLY or any(option.startswith(SED_IN_PLACE) for option in options)):
        return "sed runs without -n, --quiet or --silent, or edits in place"
    operands = [values[0].text for option, values in pairs if option is None and values]
    if words[0] in PATTERN_READERS and not options & (PATTERN_OPTIONS | FILE_OPTIONS):
        operands = operands[1:]  # The pattern or script.
    return operands or "the command names no file"


def _paths(event: dict[str, Any], host: str) -> list[str] | str:
    """The paths one call read or wrote, or why it counts for none."""
    name, tool = event.get("hook_event_name"), event.get("tool_name")
    if name is None:
        return "the event has no hook_event_name"
    if name != "PostToolUse":
        return f"{_wording.printable_text(name)} is not PostToolUse"
    if tool is None:
        return "the event has no tool_name"
    if tool not in TOOLS[host]:
        return f"{_wording.printable_text(tool)} is not a tool {host} briefs"
    if event.get("tool_target_is_remote") is True:
        return "the call ran on a remote target"
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return "the call has no tool input"
    if tool == "Read":
        path = tool_input.get("file_path")
        return [path] if isinstance(path, str) and path else "the Read names no file"
    command = tool_input.get("command")
    if tool == "Bash":
        return _shell_paths(command)
    command = command[-1] if isinstance(command, list) and command and isinstance(command[-1], str) else command
    if not isinstance(command, str):
        return "the patch is not text"
    from ..guard.shell_options import PATCH_FILES

    return ([path for kind, path in PATCH_FILES.findall(command) if kind != "Delete File"]
            or "the patch adds or updates no file")


def _files(paths: list[str], cwd: Path, target: Path) -> list[str]:
    """The target-relative regular files among `paths`, in order and once each. Links resolve as the system reads
    them, so a file counts by the path it reaches, inside the target only."""
    found: list[str] = []
    for raw in paths:
        try:
            relative = _rule_scope.scope(None, target, None, "", [os.path.realpath(os.path.join(cwd, raw))]).touched[0]
        except (_rule_scope.RuleError, ValueError) as exc:  # ValueError: a name the system cannot hold, such as NUL.
            _debug(f"{raw!r}: skipped: {exc}")
            continue
        if not relative.isprintable():
            _debug(f"{relative!r}: skipped: the name holds an unprintable character")
        elif not (target / relative).is_file():
            why = "not a regular file" if os.path.exists(target / relative) else "no such file"
            _debug(f"{relative}: skipped: {why}")
        elif relative not in found:
            found.append(relative)
    return found


# What a brief says.

def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def _key(rule: dict[str, Any]) -> str:
    """A rule as the record knows it: every field a brief shows, so an edited or id-less rule is a rule of its own."""
    return _digest([rule["id"], rule["level"], rule["source"], rule["line"], _rule_matching.one_line(rule)])


def _rule_line(rule: dict[str, Any], quoted: bool) -> str:
    head = f"- {_rule_matching.label(rule)}:"
    if quoted:
        return f"{head} quoted above."
    return f"{head} {_rule_matching.one_line(rule)[:TEXT_LIMIT]}"


def _select_command(target: Path, touched: str) -> str:
    return _wording.shell_command(_command_args.command("rules", "select", "--target-dir", str(target), "--touched",
                                                        touched, "--limit", "all"))


def _block(target: Path, relative: str, selected: list[dict[str, Any]], more: int, quoted: set[str],
           room: int) -> tuple[str, list[dict[str, Any]]] | None:
    """The lines for one file holding as many of its rules as `room` allows, perhaps none beside `+N more`, and the
    rules shown; None when not even that fits."""
    for count in range(len(selected), -1, -1):
        shown = selected[:count]
        lines = [f"{relative}:", *(_rule_line(rule, _key(rule) in quoted) for rule in shown)]
        if left := len(selected) - count + more:
            lines.append(f"+{left} more: {_select_command(target, relative)}")
        block = "\n".join(lines)
        if len(block) <= room:
            return block, shown
    return None


# The record of what a session was told.

def _empty() -> dict[str, Any]:
    return {"version": 1, "files": {}, "quoted": [], "spent": 0, "stopped": False}


def _valid(record: Any) -> bool:
    return (isinstance(record, dict) and record.get("version") == 1
            and isinstance(record.get("files"), dict)
            and all(isinstance(key, str) and isinstance(value, str) for key, value in record["files"].items())
            and isinstance(record.get("quoted"), list) and all(isinstance(key, str) for key in record["quoted"])
            and type(record.get("spent")) is int and record["spent"] >= 0
            and isinstance(record.get("stopped"), bool))


def _session(event: dict[str, Any]) -> str:
    session = event.get("session_id")
    if not isinstance(session, str) or not session:
        raise BriefError("the event names no session_id")
    return session


def _record_path(folder: str, host: str, event: dict[str, Any]) -> str:
    agent = event.get("agent_id") if isinstance(event.get("agent_id"), str) else ""
    name = hashlib.sha256("\0".join((host, _session(event), agent)).encode("utf-8")).hexdigest()[:32]
    return os.path.join(folder, f"{name}.json")


def _read(path: str) -> dict[str, Any] | None:
    """The record at `path`, None when there is none; one that does not parse or grew past RECORD_LIMIT restarts
    empty."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    if info.st_nlink != 1:  # Writing it would change the file behind the other name.
        raise BriefError(f"{path} has another hard link")
    record = None
    if info.st_size <= RECORD_LIMIT:
        try:
            record = json.loads(_storage.read_no_follow(path, RECORD_LIMIT))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            pass
    if _valid(record):
        return record
    _debug(f"{path}: restarted a record that does not parse")
    return _empty()


def _prune(folder: str, keep: str) -> None:
    """Remove the least recently written records beyond KEEP."""
    with os.scandir(folder) as entries:
        records = [entry for entry in entries if entry.name.endswith(".json") and entry.is_file(follow_symlinks=False)]
    records.sort(key=lambda entry: entry.stat(follow_symlinks=False).st_mtime_ns, reverse=True)
    for entry in records[KEEP:]:
        if entry.path != keep:
            os.unlink(entry.path)


def _folder(target: Path) -> str:
    return os.path.join(target, _policy.STATE_DIRS[0], "briefs")


@contextmanager
def _record(target: Path, host: str, event: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any] | None]]:
    """The session's record path and its record, None when new, read under the folder's lock, which the caller
    holds while it decides and writes."""
    folder = _folder(target)
    folder = _storage.ignored_folder(os.path.dirname(folder), os.path.basename(folder))
    path, lock = _record_path(folder, host, event), os.path.join(folder, "records.lock")
    for item in (lock, path):
        if _storage.linked(item):
            raise BriefError(f"{item} is a symbolic link or junction")
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(lock, flags, 0o600), "r+b") as handle:
        if os.fstat(handle.fileno()).st_nlink != 1:
            raise BriefError(f"{lock} has another hard link")
        with _storage.exclusive_lock(handle.fileno(), LOCK_WAIT,
                                     lambda: TimeoutError(f"{lock} stayed locked for {LOCK_WAIT:g} seconds")):
            yield path, _read(path)


@contextmanager
def _records_errors() -> Iterator[None]:
    """A records folder, lock or record the brief cannot use, raised as a BriefError."""
    try:
        yield
    except BriefError:
        raise
    except (OSError, ValueError) as exc:
        raise BriefError(str(exc)) from exc


def _write(path: str, record: dict[str, Any]) -> None:
    _storage.write_bytes(Path(path), (json.dumps(record, sort_keys=True) + "\n").encode("utf-8"))


def _compose(target: Path, picked: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]],
             record: dict[str, Any], limit: int) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """The answer for the files `picked` and the record after it."""
    record = {**record, "files": dict(record["files"]), "quoted": list(record["quoted"])}
    if record["stopped"]:
        _debug("silent: this session reached its limit")
        return None, record
    quoted, governing, briefed, blocks, pending = set(record["quoted"]), set(), [], [], False
    room = _hook_table.BRIEF_LIMIT if not limit else min(_hook_table.BRIEF_LIMIT, limit - record["spent"])
    length = len(INTRO)
    for relative, selected, omitted in picked:
        digest = _digest([_key(rule) for rule in (*selected, *omitted)])
        if record["files"].get(relative) == digest:
            _debug(f"{relative}: already briefed")
            continue
        pending = True
        made = _block(target, relative, selected, len(omitted), quoted, room - length - 1)
        if made is None or blocks and not made[1]:  # Only a brief's first file may list nothing but `+N more`.
            _debug(f"{relative}: does not fit the room left")
            continue
        block, shown = made
        blocks.append(block)
        briefed.append(relative)
        length += len(block) + 1
        record["files"][relative] = digest
        governing.update(_key(rule) for rule in (*selected, *omitted))
        quoted.update(_key(rule) for rule in shown)
        _debug(f"{relative}: {len(shown)} rule{'s' if len(shown) != 1 else ''} briefed")
    if not blocks:
        if not pending or not limit or limit - record["spent"] >= _hook_table.BRIEF_LIMIT:
            return None, record
        record["stopped"] = True
        _debug("silent from now on: this session reached its limit")
        return _answer(f"{_policy.PRODUCT} brief: session limit reached; briefs stop.",
                       f"{_policy.PRODUCT} brief: this session's briefs reached their {limit}-character limit, so "
                       f"later reads get none. List a file's rules with: {_select_command(target, 'FILE')}"), record
    context = "\n".join([INTRO, *blocks])
    record["spent"] += len(context)
    record["quoted"] = sorted(quoted)
    where = briefed[0] if len(briefed) == 1 else f"{len(briefed)} files"
    count = len(governing)
    return _answer(f"{_policy.PRODUCT} brief: {count} rule{'s' if count != 1 else ''} for {where}.", context), record


def _answer(message: str, context: str) -> dict[str, Any]:
    return {"systemMessage": message,
            "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}


# Hook entry points.

def _target(target: str) -> Path:
    path = _storage.resolve_path(target)
    if not path.is_dir():
        raise BriefError(f"no project folder at {path}")
    return path


def _host(host: str | None) -> str:
    if host not in TOOLS:
        raise BriefError("pass --host claude or --host codex, as hooks install writes")
    return host


def answer(event: dict[str, Any], *, host: str | None, target: str, session_limit: int) -> dict[str, Any] | None:
    """The answer to one PostToolUse event, recording what it briefs; None for no brief."""
    host, root = _host(host), _target(target)
    paths = _paths(event, host)
    if isinstance(paths, str):
        _debug(f"silent: {paths}")
        return None
    session = _session(event)
    cwd = event.get("cwd")
    if not (isinstance(cwd, str) and os.path.isabs(cwd)):
        _debug("silent: the call ran in no local folder")
        return None
    files = _files(paths, Path(cwd), root)
    if not files:
        _debug("silent: the call names no regular file inside the target")
        return None
    rules, warnings = _rule_sources.load(root)
    for warning in warnings:
        _debug(f"rule source skipped: {warning}")
    picked = []
    for relative in files:
        selected, omitted = _rule_matching.select(rules, [relative], "", _rule_limits.DEFAULT_LIMIT)
        if selected:
            picked.append((relative, selected, omitted))
        else:
            _debug(f"{relative}: no rule applies")
    if not picked:
        return None
    if session == _policy.SELF_TEST_SESSION:  # Self-test compares answers; its probes keep no record.
        return _compose(root, picked, _empty(), session_limit)[0]
    with _records_errors(), _record(root, host, event) as (path, record):
        result, updated = _compose(root, picked, record or _empty(), session_limit)
        if updated != record:
            _write(path, updated)
            if record is None:
                try:
                    _prune(os.path.dirname(path), path)
                except OSError as exc:  # Housekeeping: the brief and its record stand.
                    _debug(f"records not pruned: {exc}")
    return result


def reset(event: dict[str, Any], *, host: str | None, target: str) -> None:
    """Forget what the session's record briefed once the host compacts its context; its spent characters stay."""
    host, root = _host(host), _target(target)
    if event.get("hook_event_name") != "SessionStart" or event.get("source") != "compact":
        _debug("silent: not a compaction")
        return
    if _session(event) == _policy.SELF_TEST_SESSION or not os.path.lexists(_folder(root)):
        return
    with _records_errors(), _record(root, host, event) as (path, record):
        if record is not None:
            _write(path, {**record, "files": {}, "quoted": []})
            _debug("record emptied after compaction")


def run(hook: str, *, host: str | None, target: str, session_limit: int) -> int:
    """Answer one event read from stdin; exit 1 on an error, which both hosts report without blocking, never 2."""
    try:
        raw = _hook_calls.read_event(_hook_table.INPUT_LIMIT)
        if len(raw) > _hook_table.INPUT_LIMIT:
            _debug("silent: the event is over 4 MiB")
            return 0
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise BriefError("the hook input is not UTF-8") from None
        try:
            event = json.loads(text)
        except (json.JSONDecodeError, RecursionError):
            event = None
        if not isinstance(event, dict):
            raise BriefError("the hook input is not a JSON object")
        _hook_calls.note(event, target, host, hook)
        if hook == "brief-reset":
            reset(event, host=host, target=target)
            return 0
        result = answer(event, host=host, target=target, session_limit=session_limit)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"{_policy.PRODUCT} {hook} hook: {exc}", file=sys.stderr)
        return 1
    if result is not None:
        print(json.dumps(result))
    return 0
