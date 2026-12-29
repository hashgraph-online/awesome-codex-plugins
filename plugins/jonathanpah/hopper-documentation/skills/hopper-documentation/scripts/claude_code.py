"""Claude Code adapter: reads the JSONL history, copies the messages and calls the `claude -p` writer."""

import json
import os
import re

import hopper_documentation as N

IGNORED_PREFIXES = (
    "<command-name>",
    "<command-message>",
    "<local-command-",
    "<task-notification>",
    "<user-prompt-submit-hook>",
)
INTERRUPTION = "[Request interrupted by user"
AGENT_REPORT = "Another Claude session sent a message:"
REFUSAL = "The user doesn't want to proceed"
SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
KNOWN_BLOCKS = ("text", "thinking", "tool_use", "tool_result", "image", "document", "redacted_thinking")
KEPT_VARIABLES = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN")
ENABLED_VARIABLES = ("CLAUDE_CODE_SAFE_MODE", "CLAUDE_CODE_DISABLE_CLAUDE_MDS", "CLAUDE_CODE_DISABLE_AUTO_MEMORY")


# ---------------------------------------------------------------------------------------------------------------------
# Check: new part, volume and request (R17).
# ---------------------------------------------------------------------------------------------------------------------
def count_volume(record, c):
    kind = record.get("type")
    if kind == "attachment":
        attachment = record.get("attachment") or {}
        if isinstance(attachment, dict) and attachment.get("type") == "queued_command":
            # The `prompt` comes as text or as a list of blocks, like the user's message (volume rule).
            count_content(attachment.get("prompt"), c)
        return
    if kind not in ("user", "assistant"):
        return
    message = record.get("message") or {}
    count_content(message.get("content") if isinstance(message, dict) else None, c)


def count_content(content, c):
    if isinstance(content, str):
        c.text(content)
        return
    if not isinstance(content, list):
        return
    for block in content:
        if not isinstance(block, dict):
            continue
        b = block.get("type")
        if b == "text":
            c.text(block.get("text"))
        elif b == "thinking":
            c.text(block.get("thinking"))
        elif b == "tool_use":
            c.call(block.get("name"), block.get("input"))
        elif b == "tool_result":
            c.result(block.get("content"))
        elif b == "image":
            c.images += 1
        elif b not in KNOWN_BLOCKS:
            c.unknown(block)


def log_requests(record, requests, refused_ones):
    content = (record.get("message") or {}).get("content") if isinstance(record.get("message"), dict) else None
    if not isinstance(content, list):
        return
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "tool_use" and record.get("type") != "user":
            # The call is the model's: a call block inside a user record is not a request (C09).
            hook_input = block.get("input")
            command = hook_input.get("command") if isinstance(hook_input, dict) else None
            code = N.request_code(command)
            if code is not None:
                requests.append((N.call_fingerprint(block.get("id")), code))
        elif block.get("type") == "tool_result" and block.get("is_error"):
            text = block.get("content")
            if isinstance(text, list):
                text = " ".join(b.get("text", "") for b in text if isinstance(b, dict))
            if isinstance(text, str) and REFUSAL in text:
                refused_ones.add(N.call_fingerprint(block.get("tool_use_id")))


def read(ident, position, state):
    """New part of the history after the byte position (C06): volume, requests and project folder. Calls from subagent
    chains (`isSidechain`) are not requests (C09). A new part whose records only carry another `sessionId` belongs to
    another conversation, and nothing moves forward (C05)."""
    history = ident.get("history") or ""
    if not history or not os.path.isfile(history):
        raise N.HistoryNotFound()
    reader = N.JsonlReader(history, position, state.get("fingerprint"))
    c = N.Tally()
    requests, refused_ones = [], set()
    project = ""
    first_one = True
    sessions = set()
    for record in reader.records():
        if not isinstance(record, dict) or (first_one and "type" not in record):
            raise N.UnrecognizedFormat()
        first_one = False
        if isinstance(record.get("sessionId"), str):
            sessions.add(record["sessionId"])
        if not project and isinstance(record.get("cwd"), str):
            project = record["cwd"]
        count_volume(record, c)
        if not record.get("isSidechain"):
            log_requests(record, requests, refused_ones)
    if reader.without_json():
        raise N.UnrecognizedFormat()
    verify_session(sessions, ident.get("conversation"))
    calls = [[ident_, code] for ident_, code in requests if ident_ is None or ident_ not in refused_ones]
    return {
        "position": reader.position,
        "lines": reader.lines,
        "characters": c.characters,
        "images": c.images,
        "requests": [code for _, code in calls],
        "calls": calls,
        "refused": sorted(refused_ones - {None}),
        "project": project,
        "reason": reader.warning(),
        "extra": {"fingerprint": reader.fingerprint()},
    }


def verify_session(sessions, conversation):
    """Records that only carry another `sessionId` belong to another conversation: nothing moves forward or is copied
    (C05)."""
    if sessions and conversation and conversation not in sessions:
        raise N.HistoryNotFound(N.T["reason_history_of_other"].format(conversation=conversation))


# ---------------------------------------------------------------------------------------------------------------------
# Copy: the conversation's records and messages (R20 to R26).
# ---------------------------------------------------------------------------------------------------------------------
def copy_records(ctx):
    """Records of the whole file, in order, with repeated ones (same uuid) counted once (R26)."""
    if not ctx.history or not os.path.isfile(ctx.history):
        raise N.HistoryNotFound()
    reader = N.JsonlReader(ctx.history, 0, end=N.copy_limit(ctx))
    records, seen, sessions = [], set(), set()
    first_one = True
    for record in reader.records():
        if not isinstance(record, dict) or (first_one and "type" not in record):
            raise N.UnrecognizedFormat()
        first_one = False
        if isinstance(record.get("sessionId"), str):
            sessions.add(record["sessionId"])
        uuid = record.get("uuid")
        if uuid:
            if uuid in seen:
                continue
            seen.add(uuid)
        record["_id"] = uuid or ""
        record["_hora"] = record.get("timestamp") or ""
        records.append(record)
    verify_session(sessions, getattr(ctx, "conversation", ""))
    return records


def blocks_text(blocks):
    """Text of a list of user content blocks, without system reminders, with attachments marked."""
    parts = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text":
            text = SYSTEM_REMINDER.sub("", block.get("text") or "").strip()
            if text:
                parts.append(text)
        elif kind == "image":
            parts.append(N.T["image"])
        elif kind == "document":
            src = block.get("source") if isinstance(block.get("source"), dict) else {}
            name = block.get("title") or block.get("name") or src.get("file_name") or "?"
            parts.append(N.T["file"].format(name=name))
    return "\n\n".join(parts)


def user_message(record):
    """Message (author, text) of a user record, or None when it is left out."""
    a = N.T["authors"]
    if record.get("isMeta"):
        return None
    message = record.get("message") if isinstance(record.get("message"), dict) else {}
    content = message.get("content")
    result = record.get("toolUseResult") or {}
    if isinstance(content, list):
        results = [b for b in content if isinstance(b, dict) and b.get("type") == "tool_result"]
        if results:
            if any(b.get("is_error") for b in results):
                return None
            if isinstance(result, dict) and isinstance(result.get("answers"), dict) and result["answers"]:
                notes = result.get("annotations") or {}
                lines = []
                for question, response in result["answers"].items():
                    note = (notes.get(question) or {}).get("notes") if isinstance(notes, dict) else None
                    lines.append(f"- {question} → {response}" + (f" ({note})" if note else ""))
                return a["response"], "\n".join(lines)
            if isinstance(result, dict) and isinstance(result.get("plan"), str) and result["plan"].strip():
                return a["approved_plan"], result["plan"].strip()
            return None
        text = blocks_text(content)
    elif isinstance(content, str):
        text = SYSTEM_REMINDER.sub("", content).strip()
    else:
        return None
    if not text:
        return None
    if text.startswith(INTERRUPTION):
        return a["event"], N.T["interruption"]
    # Only a record that starts with the marker is a notification; text that quotes the marker stays (R24, R25).
    if text.startswith(IGNORED_PREFIXES):
        return None
    if text.startswith(AGENT_REPORT):
        return a["agent"], text
    return a["user"], text


def assistant_parts(record):
    """Text segments and tool lines of a Claude record."""
    message = record.get("message") if isinstance(record.get("message"), dict) else {}
    content = message.get("content")
    parts = []
    if isinstance(content, str):
        if content.strip():
            parts.append(content.strip())
        return parts
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and isinstance(block.get("text"), str) and block["text"].strip():
            parts.append(block["text"].strip())
        elif block.get("type") == "tool_use":
            target = N.tool_target(block.get("input"))
            name = block.get("name") or "?"
            parts.append(f"{N.T['tool']}{name} · {target}" if target else f"{N.T['tool']}{name}")
    return parts


def copy_messages_list(records, ctx):
    """Messages of the conversation (R21 to R26): author, text, time, first and last record."""
    messages = []
    current = None  # Claude message being built

    def closes():
        nonlocal current
        if current and current["parts"]:
            messages.append(
                {
                    "author": ctx.author,
                    "text": N.redact("\n\n".join(current["parts"])),
                    "time": current["time"],
                    "first": current["first"],
                    "last": current["last"],
                }
            )
        current = None

    for r in records:
        kind = r.get("type")
        if r.get("isSidechain") or r.get("isCompactSummary"):
            continue
        uuid = r.get("uuid") or ""
        timestamp = r.get("timestamp") or ""
        if kind == "assistant":
            parts = assistant_parts(r)
            if not parts:
                continue
            if current is None:
                current = {"parts": [], "time": timestamp, "first": uuid, "last": uuid}
            current["parts"] += parts
            current["last"] = uuid
            continue
        if kind == "user":
            result = user_message(r)
            if result is None:
                continue
            closes()
            author, text = result
            messages.append({"author": author, "text": N.redact(text), "time": timestamp, "first": uuid, "last": uuid})
            continue
        if kind == "attachment":
            attachment = r.get("attachment") or {}
            if (
                not isinstance(attachment, dict)
                or attachment.get("type") != "queued_command"
                or attachment.get("commandMode") not in (None, "prompt")
            ):
                continue
            prompt = attachment.get("prompt")
            if isinstance(prompt, list):
                prompt = blocks_text(prompt)
            if not isinstance(prompt, str) or not prompt.strip() or prompt.lstrip().startswith("<task-notification>"):
                continue
            closes()
            messages.append(
                {
                    "author": N.T["authors"]["user"],
                    "text": N.redact(prompt.strip()),
                    "time": timestamp,
                    "first": uuid,
                    "last": uuid,
                }
            )
    closes()
    return messages


# ---------------------------------------------------------------------------------------------------------------------
# `claude -p` writer (R30).
# ---------------------------------------------------------------------------------------------------------------------
def writer_command(exe, model, effort, instruction, schema, files, temporary):
    return [
        exe,
        "-p",
        "--model",
        model,
        "--effort",
        effort,
        "--tools",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--json-schema",
        json.dumps(schema, ensure_ascii=False),
        "--system-prompt",
        instruction,
    ]


def writer_environment(environment):
    """Removes the variables inherited from the Claude Code session, except the login and configuration folder ones."""
    output = {
        k: v
        for k, v in environment.items()
        if not (k.startswith("CLAUDE") and k not in KEPT_VARIABLES) and k != "ANTHROPIC_MODEL"
    }
    for name in ENABLED_VARIABLES:
        output[name] = "1"
    return output


# The input goes to the writer as text, and its size and the size of each segment is the number of characters.
input_size = size_in_text = len


def full_input(hook_input, instruction, schema):
    return hook_input


def output_envelope(output):
    # Only a line feed separates lines: `splitlines` would also split on a U+2028 inside a JSON string.
    for line in reversed(output.strip().split("\n")):
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except ValueError:
            break
        if isinstance(value, dict):
            return value
        break
    try:
        value = json.loads(output)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def parse_output(code, output, error, files, model):
    envelope = output_envelope(output)
    if code != 0 or (envelope is not None and envelope.get("is_error")):
        details = []
        if envelope is not None and envelope.get("is_error") and envelope.get("result"):
            details.append(str(envelope["result"]))
        if error.strip():
            details.append(N.tail(error))
        reason = N.T["reason_writer_error"].format(code=code)
        if details:
            reason += ": " + N.failure_detail(" · ".join(details))
        raise N.Failure(reason)
    if envelope is None or not isinstance(envelope.get("structured_output"), dict):
        raise N.Failure(N.T["reason_schema"])
    models = {}
    uso = envelope.get("modelUsage")
    if isinstance(uso, dict):
        for name, value in uso.items():
            tokens = value.get("outputTokens") if isinstance(value, dict) else None
            try:
                models[name] = int(tokens)
            except (TypeError, ValueError):
                models[name] = None
    return envelope["structured_output"], models, ""
