"""Antigravity adapter: reads `transcript_full.jsonl` from `transcriptPath` (C13), copies the messages and calls the
headless `agy` writer, with stream-json input."""

import json
import re

import hopper_documentation as N

MESSAGE_TYPES = ("USER_INPUT", "PLANNER_RESPONSE", "GENERIC")
MARKERS_WITH_CONTENT = re.compile(
    r"<(system[-_]reminder|timestamp|image_files|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE)>.*?</\1>", re.S
)
MARKERS_WITHOUT_CONTENT = re.compile(r"</?(?:user_query|USER_REQUEST)>")
# Input field of a shell call, like `run_command`.
COMMAND_FIELD = "CommandLine"
# Refusal text in a call's result. No real Antigravity refusal has been captured; the words come from the Codex text
# (`aborted by user`).
REFUSAL = re.compile(
    r"\b(?:rejected|declined|denied|aborted|canceled|cancelled)\b.{0,40}\buser\b"
    r"|\buser\b.{0,40}\b(?:rejected|declined|denied|aborted|canceled|cancelled)\b",
    re.I | re.S,
)
# Writer rules: no read, write, shell, MCP or network tool.
WRITER_RULES = {
    "permissions": {"deny": ["read_file(*)", "write_file(*)", "command(*)", "mcp(*)", "read_url(*)", "execute_url(*)"]}
}
SUCCESS = "SUCCESS"


# ---------------------------------------------------------------------------------------------------------------------
# Reading: volume, requests and format (C06, C09, C13, R09, R14, R17).
# ---------------------------------------------------------------------------------------------------------------------
def format_recognized(record):
    """C13: the 1st new record is an object with a text `type`. `step_index` is not checked, because a record without it
    at the start of the new part would block the conversation forever, and the copy already accepts it (`L<n>`)."""
    return isinstance(record, dict) and isinstance(record.get("type"), str)


def count_volume(record, c):
    """Volume of 1 line, the same as dev/acceptance/volume.py. A field in an unknown shape counts as text (R09 edge
    case)."""
    kind = record.get("type")
    if kind not in MESSAGE_TYPES:
        return
    fields = ["content", "thinking"] if kind == "PLANNER_RESPONSE" else ["content"]
    for field in fields:
        value = record.get(field)
        if isinstance(value, str):
            c.text(value)
        elif value is not None:
            c.unknown(value)
    if kind == "PLANNER_RESPONSE":
        for call in calls(record):
            c.call(call.get("name"), call.get("args"))
    media_items = record.get("media")
    c.images += len(media_items) if isinstance(media_items, list) else 0


def calls(record):
    listing = record.get("tool_calls")
    return [call_info for call_info in listing if isinstance(call_info, dict)] if isinstance(listing, list) else []


def call_command(call):
    hook_input = call.get("args")
    if isinstance(hook_input, str):
        try:
            hook_input = json.loads(hook_input)
        except ValueError:
            return ""
    command = hook_input.get(COMMAND_FIELD) if isinstance(hook_input, dict) else None
    return command if isinstance(command, str) else ""


def refused_one(record):
    """The result (GENERIC line) carries the user's refusal (C09)."""
    content = record.get("content")
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    return bool(REFUSAL.search(text))


def part_requests(records):
    """C09 requests in the shell calls of PLANNER_RESPONSE lines. The results (GENERIC lines) follow the order of the
    calls on the previous line, as in the captured histories (one step had 3 calls and 3 results): the k-th result
    belongs to the k-th call, and extra results go with the last call. A call whose result carries the user's refusal
    does not count. The history does not link a result to its call; the link by order comes from the captured
    histories."""
    requests, current_items = [], []

    def closes():
        requests.extend(code for code in current_items if code is not None)
        current_items.clear()

    results = 0
    for record in records:
        kind = record.get("type")
        if kind == "GENERIC":
            if current_items and refused_one(record):
                current_items[min(results, len(current_items) - 1)] = None
            results += 1
            continue
        closes()
        results = 0
        if kind == "PLANNER_RESPONSE":
            current_items.extend(N.request_code(call_command(call)) for call in calls(record))
    closes()
    return requests


def read(ident, position, state):
    """New part of the history after the byte position (C06): volume and requests."""
    reader = N.JsonlReader(ident.get("history") or "", position, state.get("fingerprint"))
    c = N.Tally()
    records, first_one, known = [], True, 0
    for record in reader.records():
        if first_one and not format_recognized(record):
            raise N.UnrecognizedFormat()
        first_one = False
        if not isinstance(record, dict):
            continue
        known += record.get("type") in MESSAGE_TYPES
        count_volume(record, c)
        records.append(record)
    if reader.without_json() or (records and not known):
        # New lines without any known message type: the types have changed, and the position does not move forward
        # silently.
        raise N.UnrecognizedFormat()
    return {
        "position": reader.position,
        "lines": reader.lines,
        "characters": c.characters,
        "images": c.images,
        "requests": part_requests(records),
        "project": "",
        "reason": reader.warning(),
        "extra": {"fingerprint": reader.fingerprint()},
    }


# ---------------------------------------------------------------------------------------------------------------------
# Copy: records and messages (R20 to R28).
# ---------------------------------------------------------------------------------------------------------------------
def copy_records(ctx):
    """1 record per step, with the `step_index` id (C11) and the `created_at` time (R28). A repeated step counts once
    (R26), by its 1st line."""
    reader = N.JsonlReader(ctx.history or "", 0, end=N.copy_limit(ctx))
    records, seen, first_one = [], set(), True
    for record in reader.records():
        if first_one and not format_recognized(record):
            raise N.UnrecognizedFormat()
        first_one = False
        if not isinstance(record, dict):
            continue
        step = record.get("step_index")
        if isinstance(step, int):
            if step in seen:
                continue
            seen.add(step)
            ident = str(step)
        else:
            ident = f"L{reader.lines}"
        timestamp = record.get("created_at")
        records.append({"_id": ident, "_hora": timestamp if isinstance(timestamp, str) else "", "line": record})
    if reader.without_json():
        raise N.UnrecognizedFormat()
    return records


def user_text(record):
    """Text of the USER_INPUT line without the markers the tool adds, with the fixed attached-image text for each
    `media` item."""
    content = record.get("content")
    text = content if isinstance(content, str) else ""
    text = MARKERS_WITHOUT_CONTENT.sub("", MARKERS_WITH_CONTENT.sub("", text)).strip()
    media_items = record.get("media")
    images = len(media_items) if isinstance(media_items, list) else 0
    return "\n\n".join(([text] if text else []) + [N.T["image"]] * images)


def tool_line_text(call):
    target = N.tool_target(call.get("args"))
    name = " ".join(str(call.get("name") or "?").split())
    return f"{N.T['tool']}{name} · {target}" if target else f"{N.T['tool']}{name}"


def copy_messages_list(records, ctx):
    """USER_INPUT becomes a user message. The `content` of consecutive PLANNER_RESPONSE lines and each `tool_calls` item
    make up 1 model message; GENERIC lines (results) and `thinking` stay out and do not interrupt the message."""
    messages, current = [], {}

    def closes():
        if current.get("parts"):
            messages.append(
                {
                    "author": ctx.author,
                    "text": N.redact("\n\n".join(current["parts"])),
                    "time": current["time"],
                    "first": current["first"],
                    "last": current["last"],
                }
            )
        current.clear()

    for r in records:
        line = r["line"]
        kind = line.get("type")
        if kind == "USER_INPUT":
            text = user_text(line)
            if text:
                # A USER_INPUT that becomes empty without the markers does not split the model's message.
                closes()
                messages.append(
                    {
                        "author": N.T["authors"]["user"],
                        "text": N.redact(text),
                        "time": r["_hora"],
                        "first": r["_id"],
                        "last": r["_id"],
                    }
                )
        elif kind == "PLANNER_RESPONSE":
            content = line.get("content")
            parts = [content.strip()] if isinstance(content, str) and content.strip() else []
            parts += [tool_line_text(call_info) for call_info in calls(line)]
            if not parts:
                continue
            if not current:
                current.update({"parts": [], "time": r["_hora"], "first": r["_id"]})
            current["parts"].extend(parts)
            current["last"] = r["_id"]
    closes()
    return messages


# ---------------------------------------------------------------------------------------------------------------------
# `agy` writer (C10). `agy` reads `-p` as an option with a value and refuses `agy -p --model …`, so the call uses
# `-p ""` and sends the input as 1 stream-json event.
# ---------------------------------------------------------------------------------------------------------------------
def writer_command(exe, model, _effort, instruction, schema, files, temporary):
    """`agy` has no effort option; the level is part of the model name. The rules file is in the call's file folder,
    inside the data folder and outside the temporary folder."""
    rules = f"{files}/agy-rules.json"
    with open(rules, "w", encoding="utf-8") as file:
        json.dump(WRITER_RULES, file, ensure_ascii=False)
    return [
        exe,
        "-p",
        "",
        "--input-format",
        "stream-json",
        "--output-format",
        "stream-json",
        "--model",
        model,
        "--json-schema",
        json.dumps(schema, ensure_ascii=False),
        "--settings",
        rules,
        "--sandbox",
    ]


def writer_environment(environment):
    return dict(environment)


def full_input(hook_input, instruction, schema):
    """1 stream-json `user` event, with the instruction at the start of the text."""
    text = f"<instruction>{instruction}</instruction>\n\n{hook_input}"
    return json.dumps({"event": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n"


def input_size(hook_input):
    """Google's input budget: counts the whole event as it goes to `agy`, in UTF-8 bytes. A 184,049-byte event arrived
    whole, and a larger one was cut near 191 KB; 180,000 bytes stay within what was tested."""
    return len(hook_input.encode("utf-8"))


def size_in_text(text):
    """How much a segment takes inside the event: with JSON escaping (line breaks, quotes and backslashes become 2
    characters) and in UTF-8 bytes."""
    return len(json.dumps(text, ensure_ascii=False)[1:-1].encode("utf-8"))


def output_events(output):
    """1 JSON event per line. Only a line feed separates events: `splitlines` would also split on U+2028 and other
    characters JSON leaves raw inside a string."""
    events = []
    for line in output.split("\n"):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def tool_attempts(events):
    """Tool steps in the stream-json output: `step_update` events with `step_type` equal to `tool`, counted once per
    `step_index` (https://antigravity.google/docs/cli/headless.md). Empty when the output has no steps."""
    steps = [e.get("step_update") for e in events if e.get("event") == "step_update"]
    steps = [p for p in steps if isinstance(p, dict)]
    if not steps:
        return ""
    return len({p.get("step_index") for p in steps if p.get("step_type") == "tool"})


def parse_output(code, output, error, files, model):
    """Response in `structured_output` of the `result` event; the model comes from the `init` event, the output tokens
    from `usage` and the tool attempts from the tool `step_update` steps."""
    events = output_events(output)
    result, reported = None, ""
    for event in events:
        if event.get("event") == "init" and isinstance(event.get("init"), dict):
            name = event["init"].get("model")
            reported = name if isinstance(name, str) and name else reported
        elif event.get("event") == "result" and isinstance(event.get("result"), dict):
            result = event["result"]
    failed = result is not None and result.get("status") != SUCCESS
    if code != 0 or failed:
        details = []
        if result is not None and result.get("error"):
            details.append(str(result["error"]))
        if error.strip():
            details.append(N.tail(error))
        reason = N.T["reason_writer_error"].format(code=code)
        if details:
            reason += ": " + N.failure_detail(" · ".join(details))
        raise N.Failure(reason)
    response = result.get("structured_output") if result is not None else None
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            response = None
    if not isinstance(response, dict):
        raise N.Failure(N.T["reason_schema"])
    uso = result.get("usage") if isinstance(result.get("usage"), dict) else {}
    try:
        tokens = int(uso.get("output_tokens"))
    except (TypeError, ValueError):
        tokens = None
    # Without the `init` event, the requested model has no reported model; with it, the reported model counts, with its
    # tokens or with `None` when `usage` does not carry them.
    return (response, {reported: tokens} if reported else {model: N.T["not_reported"]}, tool_attempts(events))
