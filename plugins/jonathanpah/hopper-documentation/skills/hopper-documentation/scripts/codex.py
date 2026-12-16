"""Codex adapter: checks through the `transcript_path` JSONL, copies through the app-server and calls the `codex exec`
writer. Reading through the app-server and checking the writer's catalog follow the design of the earlier Codex-only
plugin (2.1.0)."""

import json
import os
import re
import selectors
import subprocess
import time

import hopper_documentation as N

ZSTD = b"\x28\xb5\x2f\xfd"
INJECTED = (
    "# AGENTS.md instructions",
    "<environment_context>",
    "<user_instructions>",
    "<external_codex_apps_open_page>",
    "<turn_aborted>",
    "<subagent_notification>",
)
EXCLUDED = {
    "reasoning",
    "functionCallOutput",
    "hookPrompt",
    "contextCompaction",
    "subAgentActivity",
    "sleep",
    "enteredReviewMode",
    "exitedReviewMode",
}
REFUSALS = ("aborted by user", "rejected by user")
READ_FLAGS = ["--disable", "hooks", "--disable", "plugins"]
CODE_TOOLS = ("exec", "js")
ESCAPE = re.compile(r"\\(.)", re.S)
GZIP = b"\x1f\x8b"
WRITER_TOOL_TYPES = ("command_execution", "mcp_tool_call", "web_search", "file_change")
DISABLED = (
    "hooks",
    "plugins",
    "apps",
    "multi_agent",
    "browser_use",
    "computer_use",
    "image_generation",
    "shell_tool",
    "unified_exec",
)
USER_LAYERS = ("user", "sessionFlags")
# App-server deadlines, in seconds. Startup takes longer than the following requests.
STARTUP_DEADLINE = 120
REQUEST_DEADLINE = 30
END_DEADLINE = 5


# ---------------------------------------------------------------------------------------------------------------------
# App-server: JSON-RPC over standard input and output, read-only (C13).
# ---------------------------------------------------------------------------------------------------------------------
class RpcError(Exception):
    def __init__(self, code, message, method=""):
        super().__init__(message)
        self.code = code
        self.method = method

    def reason(self):
        return N.T["reason_app_server"].format(method=self.method, message=str(self) or self.code)


class AppServer:
    """`codex app-server --listen stdio://`, with a per-call deadline for an answer that never comes."""

    def __init__(self, exe, arguments, folder):
        self.sequence, self.buffer = 0, bytearray()
        environment = dict(os.environ, HOPPER_DOCUMENTATION_RUN="1", PYTHONDONTWRITEBYTECODE="1")
        try:
            self.process = subprocess.Popen(
                [exe, "app-server", "--listen", "stdio://"] + list(arguments),
                cwd=folder,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=environment,
            )
        except OSError as error:
            raise N.Failure(N.T["reason_executable"].format(name="codex") + f" ({error.strerror or error})")
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        try:
            self.call_method(
                "initialize",
                {
                    "clientInfo": {"name": "hopper_documentation", "version": N.VERSION},
                    "capabilities": {"experimentalApi": True},
                },
            )
            self.send({"method": "initialized"})
        except BaseException:
            self.close()
            raise

    def send(self, value):
        try:
            self.process.stdin.write((json.dumps(value) + "\n").encode("utf-8"))
            self.process.stdin.flush()
        except (BrokenPipeError, OSError):
            raise N.Failure(N.T["reason_reader"].format(detail=str(value.get("method"))))

    def call_method(self, method, params):
        self.sequence += 1
        ident = self.sequence
        self.send({"id": ident, "method": method, "params": params})
        end = time.monotonic() + (STARTUP_DEADLINE if method == "initialize" else REQUEST_DEADLINE)
        while True:
            while b"\n" in self.buffer:
                line, _, rest = bytes(self.buffer).partition(b"\n")
                self.buffer[:] = rest
                try:
                    value = json.loads(line.decode("utf-8", "replace")) if line.strip() else None
                except ValueError:
                    continue
                if not isinstance(value, dict) or value.get("id") != ident or "method" in value:
                    continue
                if "error" in value:
                    error = value["error"] if isinstance(value["error"], dict) else {}
                    raise RpcError(error.get("code"), N.redact(str(error.get("message", "")))[:300], method)
                if not isinstance(value.get("result"), dict):
                    raise N.UnrecognizedFormat()
                return value["result"]
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise N.Failure(N.T["reason_reader"].format(detail=method))
            if self.selector.select(remaining):
                chunk = os.read(self.process.stdout.fileno(), 1 << 20)
                if not chunk:
                    raise N.Failure(N.T["reason_reader"].format(detail=method))
                self.buffer.extend(chunk)

    def pages(self, method, params):
        """All pages of a method with `nextCursor`. A repeated cursor stops the read."""
        cursor, seen = None, set()
        while True:
            page = self.call_method(method, dict(params, cursor=cursor) if cursor else params)
            if not isinstance(page.get("data"), list):
                raise N.UnrecognizedFormat()
            yield page["data"]
            cursor = page.get("nextCursor")
            if not cursor:
                return
            key = json.dumps(cursor, sort_keys=True)
            if key in seen:
                raise N.UnrecognizedFormat()
            seen.add(key)

    def close(self):
        self.selector.close()
        try:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=END_DEADLINE)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
        finally:
            for stream in (self.process.stdin, self.process.stdout):
                try:
                    stream.close()
                except OSError:
                    pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def codex_executable(config=None):
    exe = N.executable("codex", config if config is not None else N.configuration()[0])
    if not exe:
        raise N.Failure(N.T["reason_executable"].format(name="codex"))
    return exe


def read_conversation(server, conversation, anchor_turn=None):
    """Conversation data and turns in order, each with its items. With `anchor_turn`, the read goes back from the newest
    turn to it; without it, it reads the whole conversation."""
    try:
        thread = server.call_method("thread/read", {"threadId": conversation, "includeTurns": False}).get("thread")
    except RpcError:
        raise N.HistoryNotFound()
    if not isinstance(thread, dict) or thread.get("id") != conversation:
        raise N.UnrecognizedFormat()
    mode = thread.get("historyMode", "legacy")
    if mode not in ("paginated", "legacy"):
        raise N.UnrecognizedFormat()
    turns, seen, found_it = [], set(), False
    params = {
        "threadId": conversation,
        "sortDirection": "desc",
        "limit": 100,
        "itemsView": "notLoaded" if mode == "paginated" else "full",
    }
    for page in server.pages("thread/turns/list", params):
        for turn in page:
            if not isinstance(turn, dict) or not turn.get("id"):
                raise N.UnrecognizedFormat()
            if turn["id"] in seen:
                continue
            seen.add(turn["id"])
            turns.append(turn)
            if anchor_turn and turn["id"] == anchor_turn:
                found_it = True
                break
        if found_it:
            break
    turns.reverse()
    for turn in turns:
        if mode == "paginated":
            items = []
            params = {"threadId": conversation, "turnId": turn["id"], "sortDirection": "asc"}
            for page in server.pages("thread/items/list", params):
                for hook_input in page:
                    if not isinstance(hook_input, dict) or hook_input.get("turnId", turn["id"]) != turn["id"]:
                        raise N.UnrecognizedFormat()
                    items.append(hook_input.get("item"))
        else:
            items = turn.get("items")
        if not isinstance(items, list):
            raise N.UnrecognizedFormat()
        unique, ids = [], set()
        for item in items:
            if not isinstance(item, dict) or not item.get("id"):
                raise N.UnrecognizedFormat()
            if item["id"] not in ids:
                ids.add(item["id"])
                unique.append(item)
        turn["items"] = unique
    return thread, turns


# ---------------------------------------------------------------------------------------------------------------------
# Check: new part, volume and request (R17).
# ---------------------------------------------------------------------------------------------------------------------
def listing(value):
    return value if isinstance(value, list) else []


def count_volume(p, c):
    """Volume of 1 rollout `response_item`, the same as dev/acceptance/volume.py."""
    kind = p.get("type")
    if kind == "message":
        for item in listing(p.get("content")):
            if not isinstance(item, dict):
                continue
            if item.get("type") in ("input_text", "output_text"):
                c.text(item.get("text"))
            elif item.get("type") == "input_image":
                c.images += 1
            else:
                # Item of unknown type: its texts count as text, never as an image (R09 edge case).
                c.unknown(item)
    elif kind == "reasoning":
        for item in listing(p.get("summary")) + listing(p.get("content")):
            if isinstance(item, dict):
                c.text(item.get("text"))
    elif kind == "function_call":
        c.call(p.get("name"), p.get("arguments"))
    elif kind == "custom_tool_call":
        c.call(p.get("name"), p.get("input"))
    elif kind in ("function_call_output", "custom_tool_call_output"):
        c.result(p.get("output"))


def command_text(value):
    if isinstance(value, list):
        return " ".join(str(v) for v in value)
    return value if isinstance(value, str) else ""


def command_for_request(value):
    """The command as the request reads it (C09): an argument list stays a list; text stays text."""
    return value if isinstance(value, list) else command_text(value)


# In the JavaScript code of `exec`: an object's `cmd` or `command` key, unquoted, and the colon after a key.
COMMAND_KEY = re.compile(r"(?<![\w$.])(?:cmd|command)\s*:\s*")
COLON = re.compile(r"\s*:\s*")


def code_text(code):
    """The commands in the JavaScript code of `exec`: the value of each `cmd` or `command` key, with or without quotes
    on the key, without JavaScript escapes, 1 per line (C09). The code is read with its strings and comments, so a
    key inside a comment or another string that quotes the command does not count."""
    if not isinstance(code, str):
        return ""
    commands, i, n, expects_value = [], 0, len(code), False
    while i < n:
        c = code[i]
        if code.startswith("//", i):
            end = code.find("\n", i)
            i = n if end < 0 else end
        elif code.startswith("/*", i):
            end = code.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif c in "'\"`":
            end = i + 1
            while end < n and code[end] != c:
                end += 2 if code[end] == "\\" else 1
            literal, i = code[i : end + 1], end + 1
            after = COLON.match(code, i)
            if expects_value:
                expects_value = False
                commands.append(literal_value(literal))
            elif after and literal[1:-1] in ("cmd", "command"):
                expects_value, i = True, after.end()
        else:
            key = COMMAND_KEY.match(code, i)
            if key:
                expects_value, i = True, key.end()
            else:
                expects_value = expects_value and c.isspace()
                i += 1
    return "\n".join(commands)


def literal_value(literal):
    """The text of a JavaScript string, without the quotes and escapes."""
    if literal[:1] == '"':
        try:
            return json.loads(literal)
        except ValueError:
            pass
    return ESCAPE.sub(r"\1", literal[1:-1])


def command_from_arguments(name, arguments):
    """Command text of a `function_call`: `cmd` or `command` of the JSON arguments; for `js`, the code. Any other call
    is not a shell call (R17)."""
    if not isinstance(arguments, str):
        return ""
    try:
        value = json.loads(arguments)
    except ValueError:
        return ""
    if not isinstance(value, dict):
        return ""
    for key in ("cmd", "command"):
        if key in value:
            return command_for_request(value[key])
    return code_text(value.get("code")) if name in CODE_TOOLS else ""


def output_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(output_text(v) for v in value)
    if isinstance(value, dict):
        return " ".join(output_text(value.get(k)) for k in ("text", "content", "output") if k in value)
    return ""


def item_requests(p, requests, refused_ones):
    kind = p.get("type")
    if kind in ("function_call_output", "custom_tool_call_output"):
        output = output_text(p.get("output")).lower()
        if any(refusal in output for refusal in REFUSALS):
            refused_ones.add(N.call_fingerprint(p.get("call_id")))
        return
    if kind == "function_call":
        command = command_from_arguments(p.get("name"), p.get("arguments"))
    elif kind == "custom_tool_call" and p.get("name") in CODE_TOOLS:
        command = code_text(p.get("input"))
    elif kind == "local_shell_call":
        step_action = p.get("action") if isinstance(p.get("action"), dict) else {}
        command = command_for_request(step_action.get("command"))
    else:
        return
    code = N.request_code(command)
    if code is not None:
        requests.append((N.call_fingerprint(p.get("call_id")), code))


def simple_jsonl(start):
    """The start of the file is plain JSONL: the 1st complete line is a JSON object. A 1st line without a line break yet
    counts as JSONL, because the file may still be being written."""
    if start.startswith(ZSTD) or start.startswith(GZIP):
        return False
    line, newline_at, _ = start.partition(b"\n")
    if not newline_at:
        return True
    try:
        return isinstance(json.loads(line.decode("utf-8")), dict)
    except (UnicodeDecodeError, ValueError):
        return False


def read(ident, position, state):
    """New part of the rollout after the byte position (C06). A file that is not plain JSONL, like a compressed one, is
    read through the app-server (C13)."""
    history = ident.get("history") or ""
    # After the 1st JSONL read, the first 4 bytes are enough to notice a switch to a compressed file.
    already_read = state.get("codex_reading") == "jsonl" and isinstance(position, int) and position > 0
    try:
        with open(history, "rb") as file:
            start = file.read(4 if already_read else 1 << 20)
    except OSError:
        raise N.HistoryNotFound()
    if not simple_jsonl(start):
        return read_via_app_server(ident, position, state)
    reader = N.JsonlReader(
        history, position if state.get("codex_reading", "jsonl") == "jsonl" else 0, state.get("fingerprint")
    )
    c = N.Tally()
    requests, refused_ones = [], set()
    project = ""
    first_one = True
    for record in reader.records():
        if not isinstance(record, dict) or (first_one and ("type" not in record or "payload" not in record)):
            raise N.UnrecognizedFormat()
        first_one = False
        p = record.get("payload") if isinstance(record.get("payload"), dict) else {}
        if record.get("type") == "session_meta" and not project and isinstance(p.get("cwd"), str):
            project = p["cwd"]
        if record.get("type") == "response_item":
            count_volume(p, c)
            item_requests(p, requests, refused_ones)
    if reader.without_json():
        raise N.UnrecognizedFormat()
    return {
        "position": reader.position,
        "lines": reader.lines,
        "characters": c.characters,
        "images": c.images,
        "requests": [code for call, code in requests if call is None or call not in refused_ones],
        "calls": [[call, code] for call, code in requests if call is None or call not in refused_ones],
        "refused": sorted(r for r in refused_ones if r),
        "project": project,
        "reason": reader.warning(),
        "extra": {"codex_reading": "jsonl", "fingerprint": reader.fingerprint()},
    }


def count_item(item, c):
    """Volume of 1 app-server item, for a compressed rollout (R09 edge case)."""
    kind = item.get("type")
    if kind == "userMessage":
        for block in listing(item.get("content")):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                c.text(block.get("text"))
            elif block.get("type") in ("image", "localImage"):
                c.images += 1
    elif kind in ("agentMessage", "plan"):
        c.text(item.get("text"))
    else:
        c.unknown({k: v for k, v in item.items() if k not in ("id", "type", "status")})


def read_via_app_server(ident, position, state):
    """The position is the number of the conversation's items already read, in turn order (C13)."""
    try:
        with AppServer(codex_executable(), READ_FLAGS, str(N.data())) as server:
            thread, turns = read_conversation(server, ident["conversation"])
    except RpcError:
        raise N.UnrecognizedFormat()
    items = [item for turn in turns for item in turn["items"]]
    last_one = next((f"{turn['id']}/{turn['items'][-1]['id']}" for turn in reversed(turns) if turn["items"]), "")
    start = (
        position
        if (state.get("codex_reading") == "app-server" and isinstance(position, int) and 0 <= position <= len(items))
        else 0
    )
    c = N.Tally()
    requests, refused_ones = [], []
    for item in items[start:]:
        count_item(item, c)
        if item.get("type") == "commandExecution":
            call = N.call_fingerprint(item.get("id"))
            if item.get("status") == "declined":
                refused_ones.append(call)
                continue
            code = N.request_code(command_for_request(item.get("command")))
            if code is not None:
                requests.append([call, code])
    project = thread.get("cwd") if isinstance(thread.get("cwd"), str) else ""
    return {
        "position": len(items),
        "lines": len(items) - start,
        "characters": c.characters,
        "images": c.images,
        "requests": [code for _, code in requests],
        "calls": requests,
        "refused": [r for r in refused_ones if r],
        "project": project,
        "extra": {"codex_reading": "app-server", "last_item": last_one},
    }


# ---------------------------------------------------------------------------------------------------------------------
# Copy: the conversation's records and messages through the app-server (R20 to R26).
# ---------------------------------------------------------------------------------------------------------------------
def anchor_turn(ctx):
    folder = N.conversation_folder(ctx.doc_folder, ctx.code)
    written = N.Document2(folder / N.T["d2"]).messages() if folder else []
    return written[-1]["last"].split("/", 1)[0] if written else None


def copy_records(ctx):
    """1 record per item, with the id `<turn>/<item>`, and 1 `<turn>/status` record for a turn that was interrupted or
    failed, once it has ended."""
    try:
        with AppServer(codex_executable(ctx.config), READ_FLAGS, str(N.data())) as server:
            _, turns = read_conversation(server, ctx.conversation, anchor_turn(ctx))
    except RpcError as error:
        raise N.Failure(error.reason())
    records = []
    for i, turn in enumerate(turns):
        timestamp = turn.get("startedAt")
        for item in turn["items"]:
            records.append(
                {"_id": f"{turn['id']}/{item['id']}", "_hora": timestamp, "_turno": turn["id"], "item": item}
            )
        status = turn.get("status")
        error = turn.get("error") if isinstance(turn.get("error"), dict) else {}
        finished_at = (
            i < len(turns) - 1
            or type(turn.get("completedAt")) is int
            or (status == "failed" and bool(error.get("message")))
        )
        if status in ("interrupted", "failed") and finished_at:
            records.append(
                {
                    "_id": f"{turn['id']}/status",
                    "_hora": timestamp,
                    "_turno": turn["id"],
                    "status": status,
                    "error": str(error.get("message") or ""),
                }
            )
    return up_to_measured_item(ctx, records)


def up_to_measured_item(ctx, records):
    """A run's copy stops at the last item the run's own read measured, when that read went through the app-server and
    so measures on the same scale (C06). End-of-turn records right after that item, for an interruption or a failure,
    go with it (R24). If the read measured no item, the copy takes only the end-of-turn records at the start. When
    reading the JSONL, the 2 sources share no common point, and the copy takes everything."""
    extra = getattr(ctx, "read_extra", None) or {}
    if N.copy_limit(ctx) is None or extra.get("codex_reading") != "app-server":
        return records
    last_one = extra.get("last_item")
    end = next((i + 1 for i, record in enumerate(records) if record["_id"] == last_one), None) if last_one else 0
    if end is None:
        return records
    # End-of-turn records right after it, for an interruption or a failure, have no volume and go with it, including
    # those of turns without any item.
    while end < len(records) and "status" in records[end]:
        end += 1
    return records[:end]


def one_line(value):
    return " ".join(str(value or "").split())


def tool_line_text(item):
    kind = item.get("type")
    names = N.T["codex_tools"]
    target = ""
    if kind == "commandExecution":
        name, target = names[kind], command_text(item.get("command"))
    elif kind == "fileChange":
        name = names[kind]
        target = ", ".join(
            str(m.get("path")) for m in listing(item.get("changes")) if isinstance(m, dict) and m.get("path")
        )
    elif kind in ("mcpToolCall", "dynamicToolCall"):
        space = item.get("server" if kind == "mcpToolCall" else "namespace")
        name = (f"{space}." if space else "") + str(item.get("tool") or "")
    elif kind in ("collabAgentToolCall", "webSearch", "imageView"):
        field = {"collabAgentToolCall": "tool", "webSearch": "query", "imageView": "path"}[kind]
        name, target = names[kind], item.get(field)
    elif kind == "imageGeneration":
        name = names[kind]
    else:
        return None
    target = N.redact(one_line(target))[: N.TARGET_LIMIT]
    return N.T["tool"] + N.redact(one_line(name)) + (" · " + target if target else "")


def user_text(item):
    parts = []
    for block in listing(item.get("content")):
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text":
            text = block.get("text") if isinstance(block.get("text"), str) else ""
            if text.strip() and not text.lstrip().startswith(INJECTED):
                parts.append(text)
        elif kind in ("image", "localImage"):
            parts.append(N.T["image"])
        elif kind in ("audio", "localAudio"):
            parts.append(N.T["audio"])
        elif kind in ("mention", "skill"):
            name = block.get("name") or os.path.basename(str(block.get("path") or "")) or "?"
            parts.append(N.T["file" if kind == "mention" else "skill"].format(name=one_line(name)))
    return "\n\n".join(parts)


def author_and_text(item, ctx):
    """(author, text) of 1 item, or (None, "") when it is left out of document 2 (R25)."""
    kind = item.get("type")
    authors = N.T["authors"]
    if kind == "userMessage":
        return authors["user"], user_text(item)
    if kind == "agentMessage":
        return ctx.author, item.get("text") if isinstance(item.get("text"), str) else ""
    if kind == "plan":
        return authors["plan"], item.get("text") if isinstance(item.get("text"), str) else ""
    if kind in EXCLUDED:
        return None, ""
    line = tool_line_text(item)
    return (ctx.author, line) if line else (None, "")


def status_text(record):
    if record["status"] == "interrupted":
        return N.T["interruption"]
    error = N.redact(one_line(record["error"]))[:200]
    return (
        N.T["turn_failure"].format(reason=error) + "."
        if error
        else N.T["turn_failure"].format(reason="").rstrip(": ") + "."
    )


def copy_messages_list(records, ctx):
    """Consecutive Codex items in the same turn make up 1 message; each user item and each plan is 1 message."""
    messages = []
    current = None

    def closes():
        nonlocal current
        if current:
            messages.append(
                {
                    "author": current["author"],
                    "text": N.redact("\n\n".join(current["parts"]).strip("\n")),
                    "time": current["time"],
                    "first": current["first"],
                    "last": current["last"],
                }
            )
        current = None

    for r in records:
        if "status" in r:
            closes()
            messages.append(
                {
                    "author": N.T["authors"]["event"],
                    "text": status_text(r),
                    "time": r["_hora"],
                    "first": r["_id"],
                    "last": r["_id"],
                }
            )
            continue
        author, text = author_and_text(r["item"], ctx)
        if author is None or not text.strip():
            continue
        if current and (author != ctx.author or current["author"] != ctx.author or current["turn"] != r["_turno"]):
            closes()
        if current is None:
            current = {"author": author, "parts": [], "time": r["_hora"], "first": r["_id"], "turn": r["_turno"]}
        current["parts"].append(text)
        current["last"] = r["_id"]
    closes()
    return messages


# ---------------------------------------------------------------------------------------------------------------------
# `codex exec` writer (R30).
# ---------------------------------------------------------------------------------------------------------------------
def writer_options():
    options = [
        "-c",
        'web_search="disabled"',
        "-c",
        "project_doc_max_bytes=0",
        "-c",
        "memories.use_memories=false",
        "-c",
        "memories.generate_memories=false",
    ]
    for feature in DISABLED:
        options += ["--disable", feature]
    return options


def marketplace(exe, temporary, folder, extra):
    """Skills, layered configuration and MCP servers the writer would see, through the app-server with the same options.
    The app-server does not accept `--ignore-rules` and runs outside the temporary folder, which stays empty."""
    try:
        with AppServer(exe, writer_options() + extra, folder) as server:
            skills = server.call_method("skills/list", {"cwds": [temporary], "forceReload": True})
            config = server.call_method("config/read", {"cwd": temporary, "includeLayers": True})
            statuses = [s for page in server.pages("mcpServerStatus/list", {}) for s in page]
    except RpcError as error:
        raise N.Failure(N.T["reason_catalog"] + ": " + error.reason())
    except N.UnrecognizedFormat:
        raise N.Failure(N.T["reason_catalog"])
    lines = skills.get("data")
    if not isinstance(lines, list) or not lines:
        raise N.Failure(N.T["reason_catalog"])
    skill_list = []
    for line in lines:
        if not isinstance(line, dict) or line.get("errors") or not isinstance(line.get("skills"), list):
            raise N.Failure(N.T["reason_catalog"])
        for skill in line["skills"]:
            if (
                not isinstance(skill, dict)
                or not isinstance(skill.get("path"), str)
                or type(skill.get("enabled")) is not bool
            ):
                raise N.Failure(N.T["reason_catalog"])
            skill_list.append(skill)
    if not isinstance(config.get("layers"), list) or not isinstance(config.get("config"), dict):
        raise N.Failure(N.T["reason_catalog"])
    return skill_list, config, statuses


def non_user_servers(config):
    """MCP servers from the layers that `--ignore-user-config` does not remove."""
    names = set()
    for layer in config["layers"]:
        source = layer.get("name") if isinstance(layer, dict) and isinstance(layer.get("name"), dict) else {}
        if source.get("type") not in USER_LAYERS:
            servers = (layer.get("config") or {}).get("mcp_servers") if isinstance(layer, dict) else None
            names.update(servers if isinstance(servers, dict) else {})
    return names


def disable_skills_and_mcp(exe, temporary, folder):
    """`-c` options that turn off each skill and MCP server outside the user layer, checked in a 2nd read of the
    catalog. If any stays on, the run fails without calling the model."""
    skills, config, _ = marketplace(exe, temporary, folder, [])
    paths = sorted({s["path"] for s in skills})
    servers = non_user_servers(config)
    extra = ["-c", "skills.config=[" + ",".join("{path=" + json.dumps(c) + ",enabled=false}" for c in paths) + "]"]
    for name in sorted(servers):
        excerpt = name if re.fullmatch(r"[A-Za-z0-9_-]+", name) else json.dumps(name)
        extra += ["-c", f"mcp_servers.{excerpt}.enabled=false"]
    skills, config, statuses = marketplace(exe, temporary, folder, extra)
    if any(s["enabled"] for s in skills):
        raise N.Failure(N.T["reason_skill_active"])
    servers |= non_user_servers(config)
    effective = config["config"].get("mcp_servers") if isinstance(config["config"].get("mcp_servers"), dict) else {}
    active_ones = [
        n for n in servers if not isinstance(effective.get(n), dict) or effective[n].get("enabled") is not False
    ]
    active_ones += [
        s.get("name")
        for s in statuses
        if isinstance(s, dict)
        and s.get("name") in servers
        and (s.get("runtimeStatus") is not None or s.get("tools") or s.get("resources"))
    ]
    if active_ones:
        raise N.Failure(N.T["reason_mcp_active"])
    return extra


def writer_command(exe, model, effort, instruction, schema, files, temporary):
    """The schema and the response stay outside the temporary folder, which stays empty (R31)."""
    temporary = os.path.realpath(temporary)
    extra = disable_skills_and_mcp(exe, temporary, files)
    schema_path = os.path.join(files, "esquema.json")
    with open(schema_path, "w", encoding="utf-8") as file:
        json.dump(schema, file, ensure_ascii=False)
    return (
        [
            exe,
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            "-s",
            "read-only",
            "-C",
            temporary,
            "-m",
            model,
            "-c",
            f'model_reasoning_effort="{effort}"',
        ]
        + writer_options()
        + extra
        + ["--json", "--output-schema", schema_path, "-o", os.path.join(files, "resposta.json"), "-"]
    )


def writer_environment(environment):
    return dict(environment)


# The input goes to the writer as text, and its size and the size of each segment is the number of characters.
input_size = size_in_text = len


def full_input(hook_input, instruction, schema):
    """`codex exec` has no system instruction option; the instruction goes at the start of the input, between markers."""
    return f"<instruction>{instruction}</instruction>\n\n{hook_input}"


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


def error_message(events):
    """Message of the `turn.failed` event, otherwise the one of the last `error` event."""
    for event in reversed(events):
        if event.get("type") == "turn.failed" and isinstance(event.get("error"), dict):
            if event["error"].get("message"):
                return str(event["error"]["message"])
    for event in reversed(events):
        if event.get("type") == "error" and event.get("message"):
            return str(event["message"])
    return ""


def tool_attempts(events):
    """Tool items reported by the `--json` events, counted once per id."""
    seen = set()
    for event in events:
        item = event.get("item") if isinstance(event.get("item"), dict) else {}
        if str(event.get("type", "")).startswith("item.") and item.get("type") in WRITER_TOOL_TYPES:
            seen.add(item.get("id") or len(seen))
    return len(seen)


def event_models(events, model):
    """Model and output tokens from the `--json` events. The known events do not carry the model: an event with a
    `model` field counts; without it, the requested model stays, not reported. The output tokens come from the
    `usage` of the `turn.completed` events."""
    if not any(isinstance(e.get("model"), str) and e["model"] for e in events):
        return {model: N.T["not_reported"]}
    # Each turn's tokens go to the model reported before the end of that turn; a turn without a reported model gets the
    # requested model, not reported.
    models, current, last_one = {}, "", ""
    for event in events:
        if isinstance(event.get("model"), str) and event["model"]:
            current = event["model"]
        if event.get("type") != "turn.completed":
            continue
        uso = event.get("usage") if isinstance(event.get("usage"), dict) else {}
        tokens = uso.get("output_tokens")
        tokens = tokens if isinstance(tokens, int) and not isinstance(tokens, bool) else None
        if current:
            N.add_models(models, {current: tokens})
        else:
            N.add_models(models, {model: N.T["not_reported"]})
        # The model applies to the turn in which it was reported: the next turn without a model is not reported.
        last_one, current = current, ""
    return models or {current or last_one: None}


def parse_output(code, output, error, files, model):
    """The response comes from the `-o` file, and the model from the `--json` events, when one of them reports it."""
    events = output_events(output)
    if code != 0 or any(e.get("type") == "turn.failed" for e in events):
        details = [d for d in (error_message(events), N.tail(error)) if d]
        reason = N.T["reason_writer_error"].format(code=code)
        if details:
            reason += ": " + N.failure_detail(" · ".join(details))
        raise N.Failure(reason)
    try:
        with open(os.path.join(files, "resposta.json"), encoding="utf-8") as file:
            response = json.loads(file.read())
    except (OSError, ValueError):
        raise N.Failure(N.T["reason_schema"])
    if not isinstance(response, dict):
        raise N.Failure(N.T["reason_schema"])
    attempts = tool_attempts(events) if any(e.get("type") == "turn.completed" for e in events) else ""
    return response, event_models(events, model), attempts
