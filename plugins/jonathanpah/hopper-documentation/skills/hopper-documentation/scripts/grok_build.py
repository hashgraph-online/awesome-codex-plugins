"""Grok Build adapter: the terminal, through the session's SQLite database, and the editor, through the
`transcript_path` JSONL, with the editor session's database for the volume (C13). `grok -p` writer with the C10
protections.

Neither history has a time per line: each record's time is that of the 1st check that read it (R28), from the times
the core keeps in the state (`read_times`)."""

import json
import os
import re
import sqlite3
import urllib.parse
from pathlib import Path

import hopper_documentation as N

MARKERS_WITH_CONTENT = re.compile(
    r"<(system[-_]reminder|timestamp|image_files|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE)>.*?</\1>", re.S
)
MARKERS_WITHOUT_CONTENT = re.compile(r"</?(?:user_query|USER_REQUEST)>")
IMAGE_FILES = re.compile(r"<image_files>(.*?)(?:</image_files>|\Z)", re.S)
IMAGE_ITEM = re.compile(r"\s*\d+\.\s+\S")
EDITOR_IMAGE = "[Image]"
SUMMARY = "[Previous conversation summary]"
INTERRUPTED = "composer_abort_controller_aborted"
VOLUME_ROLES = ("user", "assistant", "tool")

# Writer: tools removed by the name the service uses and by the call id, checked against grok 2.0.16.
SERVICE_NAMES = (
    "Shell,Execute,StrReplace,Delete,Write,Read,Grep,Glob,AskQuestion,GetDynamicTools,CallDynamicTool,"
    "SendToCall,SendToAgent,CreateGoal,EditNotebook,FetchMcpResource,GenerateImage,GenerateVideo,"
    "ReadLints,SendFeedback,SwitchMode,Task,UpdateGoal,XSearch,GetMcpTools,CallMcpTool"
)
IDENTIFIERS = (
    "shell_tool_call,read_tool_call,edit_tool_call,mcp_tool_call,grep_tool_call,glob_tool_call,"
    "ls_tool_call,delete_tool_call,sem_search_tool_call,read_lints_tool_call,web_search_tool_call,"
    "web_fetch_tool_call,update_todos_tool_call,connect_scm_tool_call,send_to_agent_tool_call"
)
DENY_RULES = ("Read", "Write", "Edit", "Bash", "Grep", "WebFetch", "MCPTool")
DISABLED_VARIABLES = (
    "GROK_VOICE_MODE",
    "GROK_WORKFLOWS",
    "GROK_BACKEND_SEARCH",
    "GROK_SEND_FEEDBACK_TOOL",
    "GROK_LSP_TOOLS",
    "GROK_MANAGED_MCP_GATEWAY_TOOLS_ENABLED",
)
TEXT_FIELD = "result"
OBJECT_END = re.compile(r"[\s}\]]*")
# The user's refusal in a call's result (C09). No real Grok Build refusal has been captured; the words come from the
# Codex text (`aborted by user`).
REFUSAL = re.compile(
    r"\b(?:rejected|declined|denied|aborted)\b.{0,40}\buser\b|\buser\b.{0,40}\b(?:rejected|declined|denied|aborted)\b",
    re.I | re.S,
)


def editor(ident_or_ctx):
    surface = ident_or_ctx["surface"] if isinstance(ident_or_ctx, dict) else ident_or_ctx.surface
    return surface == "grok-build-editor"


# ---------------------------------------------------------------------------------------------------------------------
# User text and tool lines, shared by the 2 readers (copy rules).
# ---------------------------------------------------------------------------------------------------------------------
def images_of_image_files(text):
    """Each file listed in an `<image_files>` block is 1 image, as in dev/acceptance/volume.py: the block has 1 sentence
    before and 1 after the list, and only the numbered lines ("1. <path>") are files."""
    return sum(1 for body in IMAGE_FILES.findall(text) for line in body.splitlines() if IMAGE_ITEM.match(line))


def clean_user_text(text):
    """(text, images) without the markers the tool adds. In the editor, the `[Image]` lines at the start are the
    attached images, also listed in `<image_files>`."""
    images = images_of_image_files(text)
    lines = text.split("\n")
    marked = 0
    while lines and lines[0].strip() == EDITOR_IMAGE:
        lines.pop(0)
        marked += 1
    text = MARKERS_WITHOUT_CONTENT.sub("", MARKERS_WITH_CONTENT.sub("", "\n".join(lines)))
    return text.strip(), images or marked


def user_text(content):
    """Text of 1 user message, with the fixed attached-image text after the text, or "" when it is left out of document
    2 (compaction summary, R25). In the terminal, each `image` block is 1 image, and `<image_files>` only lists the
    same images; in the editor, which has no such block, `<image_files>` and `[Image]` count."""
    parts, image_blocks, listed = [], 0, 0
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    for block in blocks if isinstance(blocks, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            text, found_items = clean_user_text(block["text"])
            if text.startswith(SUMMARY):
                return ""
            listed += found_items
            if text:
                parts.append(text)
        elif block.get("type") == "image":
            image_blocks += 1
    return "\n\n".join(parts + [N.T["image"]] * (image_blocks or listed))


def tool_line_text(name, hook_input):
    target = N.tool_target(hook_input)
    name = " ".join(str(name or "?").split())
    return f"{N.T['tool']}{name} · {target}" if target else f"{N.T['tool']}{name}"


def input_command(hook_input):
    if isinstance(hook_input, str):
        try:
            hook_input = json.loads(hook_input)
        except ValueError:
            return ""
    command = hook_input.get("command") if isinstance(hook_input, dict) else None
    if isinstance(command, list):
        # An argument list goes to the request as a list (C09).
        return [str(c) for c in command]
    return command if isinstance(command, str) else ""


def read_time(times, position):
    """Time of the 1st check that read the line up to `position` (R28), or None when no check read it."""
    for until, timestamp in times if isinstance(times, list) else []:
        if isinstance(until, int) and position <= until and isinstance(timestamp, str):
            return timestamp
    return None


def copy_times(ctx, records):
    """Fills in the times of the records no check read with the time of this copy, and notes the fact in the runs log
    (R28; for example, the copy of `request --conversation` for a conversation whose hooks did not run)."""
    if any(r["_hora_lida"] is None for r in records):
        now = N.iso(N.now())
        for r in records:
            if r["_hora_lida"] is None:
                r["_hora_lida"] = now
        if N.T["reason_copy_time"] not in ctx.observations:
            ctx.observations.append(N.T["reason_copy_time"])
    return records


def new_messages():
    """Accumulates the copy's messages: consecutive Grok texts and tool lines make up 1 message."""
    messages = []
    current = {}

    def closes():
        if current.get("parts"):
            messages.append(
                {
                    "author": current["author"],
                    "text": N.redact("\n\n".join(current["parts"])),
                    "time": current["time"],
                    "first": current["first"],
                    "last": current["last"],
                }
            )
        current.clear()

    def adds(author, record, parts):
        if not parts:
            return
        if not current:
            current.update(
                {"author": author, "parts": [], "time": record["_hora"] or record["_hora_lida"], "first": record["_id"]}
            )
        current["parts"].extend(parts)
        current["last"] = record["_id"]

    def alone(author, record, text):
        closes()
        messages.append(
            {
                "author": author,
                "text": N.redact(text),
                "time": record["_hora"] or record["_hora_lida"],
                "first": record["_id"],
                "last": record["_id"],
            }
        )

    return messages, closes, adds, alone


# ---------------------------------------------------------------------------------------------------------------------
# Terminal: the session's SQLite database, opened read-only (C13).
# ---------------------------------------------------------------------------------------------------------------------
LOCK_TIME = 5


def sqlite_error(error):
    """A database locked by another process (Grok Build writing) is not an unknown format: nothing moves forward, and
    the next check reads again. Other SQLite errors are an unrecognized format (C13)."""
    text = str(error).lower()
    if isinstance(error, sqlite3.OperationalError) and ("locked" in text or "busy" in text):
        return N.HistoryBusy(str(error))
    return N.UnrecognizedFormat()


def open_sqlite(path):
    if not path or not os.path.isfile(path):
        raise N.HistoryNotFound()
    database = None
    try:
        database = sqlite3.connect(
            f"file:{urllib.parse.quote(os.path.abspath(path))}?mode=ro", uri=True, timeout=LOCK_TIME
        )
        columns = {line[1] for line in database.execute("PRAGMA table_info(cursorDiskKV)")}
    except sqlite3.Error as error:
        if database is not None:
            database.close()
        raise sqlite_error(error)
    if not {"key", "value"} <= columns:
        database.close()
        raise N.UnrecognizedFormat()
    return database


def sqlite_lines(path, since=0):
    """(messages, last rowid, starting rowid): the cursorDiskKV rows after `since`, in order. Only rows that are JSON
    objects with `role` are messages; the others (binary blobs) stay out, as in dev/acceptance/volume.py. A database
    whose largest rowid is smaller than `since` was rebuilt, and the read starts over (R09 edge case)."""
    database = open_sqlite(path)
    messages, objects, new_ones = [], 0, 0
    try:
        larger = database.execute("SELECT max(rowid) FROM cursorDiskKV").fetchone()[0] or 0
        since = since if 0 <= since <= larger else 0
        last_one = since
        for rowid, value in database.execute(
            "SELECT rowid, value FROM cursorDiskKV WHERE rowid > ? ORDER BY rowid", (since,)
        ):
            last_one = max(last_one, rowid)
            new_ones += 1
            if isinstance(value, bytes):
                try:
                    value = value.decode("utf-8")
                except UnicodeDecodeError:
                    continue
            if not isinstance(value, str) or not value.startswith("{"):
                continue
            try:
                message = json.loads(value)
            except ValueError:
                continue
            if isinstance(message, dict):
                objects += 1
                if "role" in message:
                    messages.append((rowid, message))
        # New rows without any message, in a database that also has no message before them: the messages changed shape
        # (binary, for example), and the check cannot move the position forward silently (C13).
        if new_ones and not messages and not has_message(database):
            raise N.UnrecognizedFormat()
    except sqlite3.Error as error:
        raise sqlite_error(error)
    finally:
        database.close()
    if objects and not messages:
        raise N.UnrecognizedFormat()
    return messages, last_one, since


def last_rowid(path):
    database = open_sqlite(path)
    try:
        return database.execute("SELECT max(rowid) FROM cursorDiskKV").fetchone()[0] or 0
    except sqlite3.Error as error:
        raise sqlite_error(error)
    finally:
        database.close()


def has_message(database):
    for (value,) in database.execute("SELECT value FROM cursorDiskKV"):
        if isinstance(value, bytes):
            try:
                value = value.decode("utf-8")
            except UnicodeDecodeError:
                continue
        if isinstance(value, str) and value.startswith("{"):
            try:
                message = json.loads(value)
            except ValueError:
                continue
            if isinstance(message, dict) and "role" in message:
                return True
    return False


def tool_context(message):
    """The user-role message with the context the tool adds before the 1st message (R25)."""
    options = message.get("providerOptions") if isinstance(message.get("providerOptions"), dict) else {}
    cursor = options.get("cursor") if isinstance(options.get("cursor"), dict) else {}
    return "requestContextCompleteness" in cursor


def count_terminal(message, c):
    """Volume of 1 SQLite message, the same as dev/acceptance/volume.py."""
    if message.get("role") not in VOLUME_ROLES:
        return
    content = message.get("content")
    if isinstance(content, str):
        c.text(content)
        return
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind in ("text", "reasoning"):
            c.text(block.get("text"))
        elif kind == "tool-call":
            c.call(block.get("toolName"), block.get("args", block.get("input")))
        elif kind == "tool-result":
            c.result(block.get("result", block.get("output")))
            # An image read by a tool only appears in `experimental_content`, whose text repeats `result`.
            for item in block.get("experimental_content") or []:
                if isinstance(item, dict) and item.get("type") == "image":
                    c.images += 1
        elif kind == "image":
            c.images += 1
        else:
            c.unknown(block)


def terminal_requests(message):
    """(call id, code) of each shell call with the request (C09)."""
    if message.get("role") != "assistant" or not isinstance(message.get("content"), list):
        return []
    requests = []
    for block in message["content"]:
        if isinstance(block, dict) and block.get("type") == "tool-call":
            code = N.request_code(input_command(block.get("args", block.get("input"))))
            if code is not None:
                requests.append((N.call_fingerprint(block.get("toolCallId")), code))
    return requests


def terminal_refusals(message):
    """Ids of the calls whose result carries the user's refusal, with `isError` (C09)."""
    if message.get("role") != "tool" or not isinstance(message.get("content"), list):
        return set()
    options = message.get("providerOptions") if isinstance(message.get("providerOptions"), dict) else {}
    cursor = options.get("cursor") if isinstance(options.get("cursor"), dict) else {}
    high_level = (
        cursor.get("highLevelToolCallResult") if isinstance(cursor.get("highLevelToolCallResult"), dict) else {}
    )
    refusals = set()
    for block in message["content"]:
        if not isinstance(block, dict) or block.get("type") != "tool-result":
            continue
        error = high_level.get("isError") is True or block.get("isError") is True
        text = json.dumps(
            [block.get("result", block.get("output")), high_level.get("output"), high_level.get("rawErrorMessages")],
            ensure_ascii=False,
        )
        if error and REFUSAL.search(text):
            refusals.add(N.call_fingerprint(block.get("toolCallId")))
    return refusals


def real_user(message):
    return message.get("role") == "user" and not tool_context(message) and bool(user_text(message.get("content")))


def sqlite_volume(path, since):
    messages, last_one, since = sqlite_lines(path, since)
    c = N.Tally()
    for _, message in messages:
        count_terminal(message, c)
    return messages, last_one, since, c


def late_read(users, restarted):
    """More than 1 user message in the new part: the lines were read after their turn (R28). A read that started over,
    because the history was rebuilt, is not a lost turn."""
    return N.T["reason_late_read"] if users > 1 and not restarted else ""


def read_terminal(ident, position, state):
    position = position if isinstance(position, int) else 0
    messages, last_one, since, c = sqlite_volume(ident.get("history") or "", position)
    calls = [request for _, message in messages for request in terminal_requests(message)]
    refused = set().union(*[terminal_refusals(message) for _, message in messages])
    accepted_calls = [[call, code] for call, code in calls if call is None or call not in refused]
    users = sum(1 for _, message in messages if real_user(message))
    return {
        "position": last_one,
        "lines": len(messages),
        "characters": c.characters,
        "images": c.images,
        "requests": [code for _, code in accepted_calls],
        "calls": accepted_calls,
        "refused": sorted(r for r in refused if r),
        "project": "",
        "time_from": since,
        "time_to": last_one,
        "reason": late_read(users, since != position),
    }


def terminal_records(ctx):
    messages, _, _ = sqlite_lines(ctx.history, 0)
    limit = N.copy_limit(ctx)
    if limit is not None:
        # A run's copy stops at the line the run measured (C06).
        messages = [(rowid, message) for rowid, message in messages if rowid <= limit]
    times = ctx.state.get("read_times")
    return copy_times(
        ctx,
        [
            {"_id": str(rowid), "_hora": None, "_hora_lida": read_time(times, rowid), "message": message}
            for rowid, message in messages
        ],
    )


def grok_parts(content, call_type, name_field, call_input):
    """Texts and tool lines of 1 Grok message; the reasoning (`reasoning`) stays out."""
    if isinstance(content, str):
        return [content.strip()] if content.strip() else []
    parts = []
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and isinstance(block.get("text"), str) and block["text"].strip():
            parts.append(block["text"].strip())
        elif block.get("type") == call_type:
            parts.append(tool_line_text(block.get(name_field), call_input(block)))
    return parts


def terminal_messages(records, ctx):
    """SQLite messages: each user message is 1 message; consecutive Grok messages make up 1 message, and tool results
    (`tool` role) in between do not interrupt it. The reasoning stays out."""
    messages, closes, adds, alone = new_messages()
    for r in records:
        message = r["message"]
        role = message.get("role")
        if role == "user":
            if tool_context(message):
                continue
            text = user_text(message.get("content"))
            if text:
                alone(N.T["authors"]["user"], r, text)
        elif role == "assistant":
            adds(
                ctx.author,
                r,
                grok_parts(message.get("content"), "tool-call", "toolName", lambda b: b.get("args", b.get("input"))),
            )
    closes()
    return messages


# ---------------------------------------------------------------------------------------------------------------------
# Editor: the `transcript_path` JSONL for the request, the time and the copy; the session database for the volume (C13).
# ---------------------------------------------------------------------------------------------------------------------
def editor_database(conversation):
    return str(Path.home() / ".grok" / "agent-host-daemon" / "sessions" / conversation / "session.sqlite")


def positions(position):
    """(bytes read from the JSONL, last rowid read from the database or None). A whole-number position is the JSONL's."""
    if isinstance(position, dict):
        jsonl, database = position.get("jsonl"), position.get("database")
        return (jsonl if isinstance(jsonl, int) else 0), (database if isinstance(database, int) else None)
    return (position if isinstance(position, int) else 0), None


def editor_format(record):
    return isinstance(record, dict) and (
        ("role" in record and isinstance(record.get("message"), dict)) or record.get("type") == "turn_ended"
    )


def editor_content(record):
    message = record.get("message") if isinstance(record.get("message"), dict) else {}
    return message.get("content")


def count_editor(record, c):
    """Volume of 1 JSONL line, the same as dev/acceptance/volume.py without the database. A block of unknown type counts
    as text (R09 edge case)."""
    if record.get("role") not in ("user", "assistant"):
        return
    content = editor_content(record)
    if isinstance(content, str):
        c.text(content)
        c.images += images_of_image_files(content)
        return
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            text = block.get("text") or ""
            c.text(text)
            c.images += images_of_image_files(text) if isinstance(text, str) else 0
        elif block.get("type") == "tool_use":
            c.call(block.get("name"), block.get("input"))
        else:
            c.unknown(block)


def editor_requests(record):
    if record.get("role") != "assistant" or not isinstance(editor_content(record), list):
        return []
    requests = []
    for block in editor_content(record):
        if isinstance(block, dict) and block.get("type") == "tool_use":
            code = N.request_code(input_command(block.get("input")))
            if code is not None:
                requests.append(code)
    return requests


def read_editor(ident, position, state):
    jsonl, database = positions(position)
    # The volume source is chosen on the conversation's 1st read and does not change back: the database, when it exists;
    # otherwise the JSONL. If the database is missing on some read, the volume moves to the JSONL from then on. The 2
    # sources share no common point, and going back to the database would lose or repeat lines (C13).
    jsonl_only = isinstance(position, dict) and position.get("read_from") == "jsonl"
    reader = N.JsonlReader(ident.get("history") or "", jsonl, state.get("fingerprint"))
    c = N.Tally()
    requests, users, first_one = [], 0, True
    for record in reader.records():
        if first_one and not editor_format(record):
            raise N.UnrecognizedFormat()
        first_one = False
        if not isinstance(record, dict):
            continue
        count_editor(record, c)
        requests.extend(editor_requests(record))
        if record.get("role") == "user" and user_text(editor_content(record)):
            users += 1
    if reader.without_json():
        raise N.UnrecognizedFormat()
    path = editor_database(ident["conversation"])
    busy = False
    counted_until = position.get("counted") if isinstance(position, dict) else None
    if counted_until is None and database:
        # A position written up to 3.3.2 has no `counted`: the database already counted what the JSONL had up to it.
        counted_until = jsonl
    if not jsonl_only and (not os.path.isfile(path) or (database is None and jsonl > 0)):
        jsonl_only = True
        counted = 0 if database == 0 and counted_until is None else counted_until
        if isinstance(counted, int) and not isinstance(counted, bool) and 0 <= counted < jsonl:
            # The database stayed locked on earlier reads and disappeared before counting: the volume of what the JSONL
            # received since the database's last count goes in now.
            c = N.Tally()
            for record in N.JsonlReader(ident.get("history") or "", counted, end=reader.position).records():
                if isinstance(record, dict):
                    count_editor(record, c)
    if jsonl_only:
        database = None
    else:
        try:
            _, database, _, c = sqlite_volume(path, database or 0)
            counted_until = reader.position
        except N.HistoryBusy:
            # The database is only used for volume (C13). When it is locked, its volume waits for the next check, which
            # reads from the same position; the request and the JSONL position go on, and the fact goes to the reason.
            busy = True
            database = database or 0
            c = N.Tally()
    new_position = {"jsonl": reader.position, "database": database}
    if jsonl_only:
        new_position["read_from"] = "jsonl"
    elif counted_until is not None:
        # How far the JSONL already had its volume counted by the database, so switching sources does not lose what came
        # after.
        new_position["counted"] = counted_until
    return {
        "position": new_position,
        "lines": reader.lines,
        "characters": c.characters,
        "images": c.images,
        "requests": requests,
        "project": "",
        "time_from": reader.start,
        "time_to": reader.position,
        "extra": {"fingerprint": reader.fingerprint()},
        "reason": N.join_reasons(
            late_read(users, reader.start != jsonl), N.T["reason_busy"] if busy else "", reader.warning()
        ),
    }


def editor_records(ctx):
    """1 record per JSONL line, with the id `L<line number>` (C11)."""
    reader = N.JsonlReader(ctx.history, 0, end=N.copy_limit(ctx, "jsonl"))
    times = ctx.state.get("read_times")
    records, first_one = [], True
    for record in reader.records():
        if first_one and not editor_format(record):
            raise N.UnrecognizedFormat()
        first_one = False
        if isinstance(record, dict):
            records.append(
                {
                    "_id": f"L{reader.lines}",
                    "_hora": None,
                    "_hora_lida": read_time(times, reader.position),
                    "line": record,
                }
            )
    if reader.without_json():
        raise N.UnrecognizedFormat()
    return copy_times(ctx, records)


def editor_messages(records, ctx):
    """As in the terminal, with the `turn_ended` line: it closes the Grok message and does not become a message, except
    for an interruption by the user (`composer_abort_controller_aborted`), which becomes 1 Event message (R24 edge
    case)."""
    messages, closes, adds, alone = new_messages()
    for r in records:
        line = r["line"]
        if line.get("type") == "turn_ended":
            closes()
            if line.get("status") == "error" and line.get("error") == INTERRUPTED:
                alone(N.T["authors"]["event"], r, N.T["interruption"])
        elif line.get("role") == "user":
            text = user_text(editor_content(line))
            if text:
                alone(N.T["authors"]["user"], r, text)
        elif line.get("role") == "assistant":
            adds(ctx.author, r, grok_parts(editor_content(line), "tool_use", "name", lambda b: b.get("input")))
    closes()
    return messages


# ---------------------------------------------------------------------------------------------------------------------
# Interface used by the core.
# ---------------------------------------------------------------------------------------------------------------------
def read(ident, position, state):
    return read_editor(ident, position, state) if editor(ident) else read_terminal(ident, position, state)


def copy_records(ctx):
    return editor_records(ctx) if editor(ctx) else terminal_records(ctx)


def copy_messages_list(records, ctx):
    return editor_messages(records, ctx) if editor(ctx) else terminal_messages(records, ctx)


# ---------------------------------------------------------------------------------------------------------------------
# `grok -p` writer (C10).
# ---------------------------------------------------------------------------------------------------------------------
def writer_command(exe, model, effort, instruction, schema, files, temporary):
    """The instruction and the schema go in the input: a system instruction did not take effect in testing."""
    argv = [
        exe,
        "-p",
        "-m",
        model,
        "--effort",
        effort,
        "--disable-web-search",
        "--no-subagents",
        "--output-format",
        "json",
        "--tools",
        "",
        "--disallowed-tools",
        SERVICE_NAMES,
        "--disallowed-tools",
        IDENTIFIERS,
    ]
    for rule in DENY_RULES:
        argv += ["--deny", rule]
    return argv + ["--permission-mode", "dontAsk"]


def writer_environment(environment):
    output = dict(environment)
    for name in DISABLED_VARIABLES:
        output[name] = "0"
    return output


# The input goes to the writer as text, and its size and the size of each segment is the number of characters.
input_size = size_in_text = len


def full_input(hook_input, instruction, schema):
    return (
        f"<instruction>{instruction}</instruction>\n\n<schema>{json.dumps(schema, ensure_ascii=False)}</schema>\n\n"
        f"{hook_input}\n\n{N.T['respond']}"
    )


def output_envelope(output):
    """The JSON envelope of `--output-format json`: the last line that is a JSON object, otherwise the whole output."""
    # Only a line feed separates lines: `splitlines` would also split on a U+2028 inside a JSON string.
    for line in reversed(output.strip().split("\n")):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    try:
        value = json.loads(output)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def text_object(text):
    """The JSON object that opens the response text. After it, only whitespace and stray closing braces or brackets;
    prose before it or other text after it refuses the response."""
    if not isinstance(text, str) or not text.lstrip().startswith("{"):
        return None
    start = len(text) - len(text.lstrip())
    try:
        value, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return None
    if not isinstance(value, dict) or OBJECT_END.fullmatch(text, end) is None:
        return None
    return value


def parse_output(code, output, error, files, model):
    """Response in the envelope's `result` field, the name `grok -p` uses. The models come from `modelUsage`. The output
    of `grok` 2.0.17 does not report tool attempts."""
    envelope = output_envelope(output)
    failed = envelope is not None and (envelope.get("type") == "error" or envelope.get("is_error") is True)
    if code != 0 or failed:
        details = []
        if envelope is not None and failed:
            details += [str(envelope[c]) for c in ("message", TEXT_FIELD) if envelope.get(c)]
        if error.strip():
            details.append(N.tail(error))
        reason = N.T["reason_writer_error"].format(code=code)
        if details:
            reason += ": " + N.failure_detail(" · ".join(details))
        raise N.Failure(reason)
    response = text_object(envelope.get(TEXT_FIELD)) if envelope is not None else None
    if response is None:
        raise N.Failure(N.T["reason_schema"])
    models = {}
    uso = envelope.get("modelUsage")
    for name, value in uso.items() if isinstance(uso, dict) else []:
        tokens = value.get("outputTokens") if isinstance(value, dict) else None
        try:
            models[name] = int(tokens)
        except (TypeError, ValueError):
            models[name] = None
    return response, models or {model: N.T["not_reported"]}, ""
