"""Zero-latency local activity state, dynamic reaction selection, and universal tool inference."""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any

from telbox_coding_bridge.config import default_config_path, restrict_fd

LIVE_ACTIVITY_FILENAME = "live_activity.json"

_READ_TOOLS = frozenset(
    {
        "read_file",
        "view_file",
        "read",
        "view_file_outline",
        "view_code_item",
        "beforereadfile",
        "read_multiple_files",
        "cat",
    }
)
_SEARCH_TOOLS = frozenset(
    {
        "grep_search",
        "find_by_name",
        "grep",
        "glob",
        "list_dir",
        "ls",
        "codebase_search",
        "semantic_search",
        "file_search",
    }
)
_EDIT_TOOLS = frozenset(
    {
        "edit_file",
        "write_file",
        "replace_file_content",
        "multi_replace_file_content",
        "edit",
        "write",
        "multiedit",
        "notebookedit",
        "apply_patch",
        "afterfileedit",
        "create_file",
        "str_replace_editor",
    }
)
_SHELL_TOOLS = frozenset(
    {
        "run_command",
        "bash",
        "execute_command",
        "exec",
        "exec_command",
        "shell",
        "container.exec",
        "beforeshellexecution",
        "run_terminal_cmd",
    }
)
_WEB_TOOLS = frozenset(
    {"search_web", "websearch", "webfetch", "read_url_content", "web_search", "fetch_url"}
)
_SUBAGENT_TOOLS = frozenset(
    {"invoke_subagent", "task", "send_message", "subagentstart", "spawn_agent"}
)

_PATH_ARG_KEYS = (
    "Path",
    "AbsolutePath",
    "TargetFile",
    "file_path",
    "filepath",
    "path",
    "filename",
    "file",
    "target_file",
    "uri",
)
_MUTATION_ARG_KEYS = frozenset(
    {
        "Content",
        "content",
        "Replacement",
        "replacement",
        "ReplacementContent",
        "ReplacementChunks",
        "new_str",
        "new_string",
        "old_str",
        "old_string",
        "patch",
        "diff",
        "edits",
        "chunks",
        "file_text",
    }
)
_SEARCH_ARG_KEYS = ("Query", "Pattern", "query", "pattern", "regex", "glob", "symbol", "search_term")
_CMD_ARG_KEYS = ("CommandLine", "command", "cmd", "script", "shell_command")
_SUMMARY_ARG_KEYS = ("focus", "toolSummary", "description", "explanation", "summary", "title")

_GRATITUDE_RE = re.compile(
    r"\b(thanks|thank\s+you|thx|ty|appreciate\s+it|love\s+it|much\s+appreciated)\b",
    re.I,
)
_PRAISE_RE = re.compile(
    r"\b(works\s+perfectly|working\s+perfectly|awesome|amazing|perfect|great|nice|sweet|super\s+clean|nailed\s+it)\b",
    re.I,
)
_REQUEST_PIVOT_RE = re.compile(
    r"(\?|\b(but|though|however|also|now\s+can|can\s+you|could\s+you|should\s+we|should\s+that|"
    r"please|fix|add|update|change|deploy|ship|why|not\s+working|broken|still)\b)",
    re.I,
)
_STOP_HOLD_RE = re.compile(
    r"^\s*(stop|wait|hold(\s+on)?|pause|cancel|abort|don'?t\s+(deploy|push|merge|run))\b",
    re.I,
)
_DEPLOY_RE = re.compile(
    r"\b(deploy|ship(\s+it)?|release|roll\s*out|push\s+to\s+prod(uction)?|promote\s+traffic)\b",
    re.I,
)
_APPROVE_GO_RE = re.compile(
    r"^\s*(yes|yep|yeah|sure|ok|okay|lgtm|approve|approved|go\s+ahead|do\s+it|proceed|sounds\s+good|let'?s\s+do\s+it)\b",
    re.I,
)
_BUG_ISSUE_RE = re.compile(
    r"\b(not\s+working|doesn'?t\s+work|still\s+do\s+not|still\s+don'?t|nothing\s+came|"
    r"broken|bug|error|exception|traceback|crash(ed|ing)?|fail(ed|ing|s)?|"
    r"http\s*[45]\d\d|\b(401|403|404|500|502|503)\b|timeout|stuck|identify\s+why|why\s+(did|is|does|didn'?t))\b",
    re.I,
)
_THINK_DESIGN_RE = re.compile(
    r"\b(think(\s+hard|\s+a\s+bit)?|should\s+(that|this|we|it)|what\s+if|how\s+(should|does|would|will)|"
    r"generalize|architecture|tradeoff|design|opinion|compare)\b",
    re.I,
)
_TEST_CHECK_RE = re.compile(
    r"\b(run\s+tests?|smoke\s*test|send\s+(me\s+)?a\s+(brief|summary|test)|let'?s\s+test|verify|try\s+it)\b",
    re.I,
)
_CODE_ACTION_RE = re.compile(
    r"\b(add|build|create|edit|fix|implement|make|refactor|remove|rename|update|wire|write)\b",
    re.I,
)


def classify_inbound_reaction(
    text: str,
    *,
    input_kind: str = "text",
) -> tuple[str, str | None]:
    """Choose ``(arrival_emoji, completion_emoji)`` based on message intent.

    When ``completion_emoji`` is ``None``, the arrival reaction is already the
    warm terminal reaction (e.g. ``❤️`` or ``🙌`` on a thank-you note, or ``✋``
    on a pause command) and should stay on the message rather than being
    overwritten with ``✅``.
    """
    clean = (text or "").strip()
    if not clean:
        return ("👀", "✅")

    if _STOP_HOLD_RE.search(clean):
        return ("✋", None)

    has_pivot_or_question = bool(_REQUEST_PIVOT_RE.search(clean))
    if not has_pivot_or_question:
        if _GRATITUDE_RE.search(clean):
            return ("❤️", None)
        if _PRAISE_RE.search(clean) and len(clean) <= 140:
            return ("🙌", None)

    if _DEPLOY_RE.search(clean):
        return ("🚀", "✅")

    if _BUG_ISSUE_RE.search(clean):
        return ("🔍", "✅")

    if _APPROVE_GO_RE.search(clean):
        return ("🫡", "✅")

    if input_kind == "voice":
        is_open_question = "?" in clean and not _CODE_ACTION_RE.search(clean)
        return ("🎧", "✨" if is_open_question else "✅")

    if _THINK_DESIGN_RE.search(clean) or ("?" in clean and not _CODE_ACTION_RE.search(clean)):
        return ("🤔", "✨")

    if _TEST_CHECK_RE.search(clean):
        return ("🧪", "✅")

    if _CODE_ACTION_RE.search(clean):
        return ("⚡", "✅")

    return ("👀", "✅")


def _normalize_host_tag(host: str | None) -> str | None:
    if not host:
        return None
    clean = re.sub(r"[^a-z0-9_-]+", "", host.strip().lower())
    if not clean or clean in ("auto", "generic"):
        return None
    return clean


# A conversation counts as working until its Stop hook (Antigravity sends one for normal
# ends, cancels and errors alike) or this long without any event. A single shell command
# can run for many minutes with no hook in between, so this only bounds how long a
# CRASHED host keeps the phone saying "thinking".
ACTIVE_FRESH_SECONDS = 900.0
_NO_CONVERSATION = "_"


def live_activity_path(config_path: Path | None = None, *, host: str | None = None) -> Path:
    cfg_file = config_path or default_config_path()
    tag = _normalize_host_tag(host)
    if tag:
        return cfg_file.parent / f"live_activity.{tag}.json"
    return cfg_file.parent / LIVE_ACTIVITY_FILENAME


def _read_activity_state(path: Path) -> dict[str, Any]:
    state: dict[str, Any] = {"conversations": {}, "pending": []}
    if not path.is_file():
        return state
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return state
    if not isinstance(loaded, dict):
        return state
    if isinstance(loaded.get("conversations"), dict):
        state["conversations"] = {
            str(k): v for k, v in loaded["conversations"].items() if isinstance(v, dict)
        }
        state["pending"] = _normalize_pending(loaded.get("pending"))
    return state  # an older flat file is simply replaced on the next write


# One slot per phone reply still owed its completion reaction (👀 -> ✅). A reply is ARMED
# once its conversation has done something after the reply reached it (any hook record), so
# a reply only held for later, or handed to a turn that never ran, keeps its 👀.
_MAX_PENDING = 20


def _normalize_pending(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict):  # the single-slot format of earlier builds: already owed
        raw = [dict(raw, armed=True)] if raw.get("message_id") else []
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for entry in raw:
        if isinstance(entry, dict) and str(entry.get("message_id") or "").strip():
            out.append(entry)
    return out[-_MAX_PENDING:]


def _write_activity_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".activity-", suffix=".tmp", dir=str(path.parent))
    try:
        restrict_fd(fd)
        os.write(fd, encoded)
        os.close(fd)
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _is_live(rec: dict[str, Any], now: float) -> bool:
    return rec.get("state") == "active" and (now - float(rec.get("updated_at") or 0.0)) < ACTIVE_FRESH_SECONDS


def load_live_activity(
    config_path: Path | None = None,
    *,
    host: str | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """The host's activity as ONE status: working while any conversation is working.

    The status line shown is the most recently updated working conversation's.
    """
    ts = time.time() if now is None else now
    state = _read_activity_state(live_activity_path(config_path, host=host))
    pendings = state["pending"]
    pending = pendings[-1] if pendings else {}
    out: dict[str, Any] = {
        "state": "idle",
        "kind": "idle",
        "status_text": None,
        "started_at": None,
        "step_count": 0,
        "updated_at": 0.0,
        "conversation_id": None,
        "active_conversations": [],
        "pending_inbound_message_id": pending.get("message_id"),
        "pending_arrival_emoji": pending.get("arrival_emoji"),
        "pending_completion_emoji": pending.get("completion_emoji"),
        "pending_conversation_id": pending.get("conversation_id"),
        "pending_reactions": [dict(p) for p in pendings],
    }
    recs = state["conversations"]
    if recs:
        out["updated_at"] = max(float(r.get("updated_at") or 0.0) for r in recs.values())
    live = sorted(
        ((cid, r) for cid, r in recs.items() if _is_live(r, ts)),
        key=lambda item: float(item[1].get("updated_at") or 0.0),
    )
    if not live:
        return out
    cid, newest = live[-1]
    out.update(
        state="active",
        kind=str(newest.get("kind") or "thinking"),
        status_text=newest.get("status_text"),
        started_at=min(float(r.get("started_at") or ts) for _, r in live),
        step_count=sum(int(r.get("step_count") or 0) for _, r in live),
        updated_at=float(newest.get("updated_at") or ts),
        conversation_id=None if cid == _NO_CONVERSATION else cid,
        active_conversations=[c for c, _ in live if c != _NO_CONVERSATION],
    )
    return out


def record_live_activity(
    *,
    state: str,
    kind: str = "thinking",
    status_text: str | None = None,
    conversation_id: str | None = None,
    pending_inbound_message_id: str | None = None,
    pending_arrival_emoji: str | None = None,
    pending_completion_emoji: str | None = "__UNSET__",
    clear_pending_inbound: bool = False,
    host: str | None = None,
    config_path: Path | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Record one conversation's activity in <1 ms so hooks never block on the network.

    ``state="idle"`` stops only that conversation (or, without an id, only the
    conversation-less record); other conversations keep working.
    Returns the aggregate, as ``load_live_activity`` would.
    """
    from telbox_coding_bridge.routing import _locked  # local: routing imports config only

    ts = time.time() if now is None else now
    path = live_activity_path(config_path, host=host)
    key = (conversation_id or "").strip() or _NO_CONVERSATION
    with _locked(path):
        data = _read_activity_state(path)
        recs: dict[str, dict[str, Any]] = data["conversations"]

        pendings: list[dict[str, Any]] = data["pending"]
        if clear_pending_inbound:
            pendings = []
        # Any record of a conversation after a reply reached it arms that reply's completion;
        # a reply with no conversation yet (a new chat) is armed by whichever conversation runs.
        if key != _NO_CONVERSATION and state in ("active", "idle"):
            for entry in pendings:
                owner = clean_conversation(entry.get("conversation_id"))
                if not entry.get("armed") and float(entry.get("recorded_at") or 0.0) < ts and owner in (None, key):
                    entry["armed"] = True
        if pending_inbound_message_id is not None and not clear_pending_inbound:
            pendings = [e for e in pendings if e.get("message_id") != pending_inbound_message_id]
            pendings.append({
                "message_id": pending_inbound_message_id,
                "arrival_emoji": pending_arrival_emoji or "👀",
                "completion_emoji": "✅" if pending_completion_emoji == "__UNSET__" else pending_completion_emoji,
                "conversation_id": conversation_id,
                "recorded_at": ts,
                "armed": False,
            })
        data["pending"] = pendings[-_MAX_PENDING:]

        if state == "active":
            prev = recs.get(key) or {}
            was_live = _is_live(prev, ts)
            prev_steps = int(prev.get("step_count") or 0) if was_live else 0
            text = status_text if status_text is not None else (prev.get("status_text") if was_live else None)
            changed = bool(status_text) and status_text != prev.get("status_text")
            recs[key] = {
                "state": "active",
                "kind": kind if kind in ("typing", "thinking") else "thinking",
                "status_text": text,
                "started_at": float(prev.get("started_at") or ts) if was_live else ts,
                "step_count": prev_steps + 1 if changed or not was_live else max(1, prev_steps),
                "updated_at": ts,
            }
        elif state == "idle":
            # Only the named conversation stops. A pause with no conversation id (a Claude
            # Code MCP check-in, the sidecar panel) must not end other conversations' work.
            recs[key] = {"state": "idle", "updated_at": ts}

        # Forget conversations idle for a day so the file stays small.
        data["conversations"] = {
            cid: r for cid, r in recs.items() if ts - float(r.get("updated_at") or 0.0) < 86400.0
        }
        _write_activity_state(path, data)
    return load_live_activity(config_path, host=host, now=ts)


def clean_conversation(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None


def take_pending_reactions(
    *,
    host: str | None = None,
    config_path: Path | None = None,
    conversation_id: str | None = None,
    any_conversation: bool = False,
) -> list[dict[str, Any]]:
    """Atomically remove and return the replies a check-in from this conversation answers.

    A check-in is the bot answering, so the reply is owed its completion now, armed or not:
    replies addressed to ``conversation_id`` plus those that never had a conversation.
    ``any_conversation`` (a check-in whose conversation is unknown) takes them all.
    """
    from telbox_coding_bridge.routing import _locked

    path = live_activity_path(config_path, host=host)
    conv = clean_conversation(conversation_id)
    with _locked(path):
        data = _read_activity_state(path)
        taken, kept = [], []
        for entry in data["pending"]:
            owner = clean_conversation(entry.get("conversation_id"))
            (taken if any_conversation or conv is None or owner in (None, conv) else kept).append(entry)
        if taken:
            data["pending"] = kept
            _write_activity_state(path, data)
    return taken


def clear_pending_reactions(
    message_ids: list[str], *, host: str | None = None, config_path: Path | None = None
) -> None:
    """Remove exactly these replies' slots (compare-and-clear: a reply acknowledged while the
    caller was on the network keeps its slot)."""
    from telbox_coding_bridge.routing import _locked

    ids = {str(m) for m in message_ids if m}
    if not ids:
        return
    path = live_activity_path(config_path, host=host)
    with _locked(path):
        data = _read_activity_state(path)
        kept = [e for e in data["pending"] if str(e.get("message_id")) not in ids]
        if len(kept) != len(data["pending"]):
            data["pending"] = kept
            _write_activity_state(path, data)


# The coarse vocabulary shown on the phone by default (docs/architecture/bot-live-activity.md):
# no file names, queries or commands leave the machine unless the owner opts into detail.
_COARSE_BY_PREFIX: tuple[tuple[str, str], ...] = (
    ("🧪", "Running tests"),
    ("🧹", "Running checks"),
    ("🚀", "Deploying"),
    ("🔨", "Building"),
    ("🌿", "Checking git"),
    ("⚙️", "Running a command"),
    ("⚡", "Using a tool"),
    ("🔌", "Using a tool"),
    ("📖", "Reading files"),
    ("🔍", "Searching the code"),
    ("✍️", "Editing code"),
    ("📋", "Planning"),
    ("🌐", "Browsing the web"),
    ("🤝", "Working with a helper"),
    ("💬", "Writing to you"),
    ("⏳", "Waiting for background tasks"),
    ("🧭", "Reading your message"),
    ("📥", "Reading your message"),
    ("✦", "Thinking"),
)


def activity_label(status_text: str | None, *, detail: bool = False) -> str:
    """The short label for the phone header: coarse by default, the step itself on opt-in."""
    text = (status_text or "").strip()
    if detail and text:
        return " ".join(text.rstrip(".").split())[:60]
    for prefix, label in _COARSE_BY_PREFIX:
        if text.startswith(prefix):
            return label
    return "Working"


def _short_filename(raw_path: Any) -> str | None:
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None
    cleaned = raw_path.strip()
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    name = Path(cleaned).name
    if not name:
        return None
    return name[:42]


def _first_path_arg(args: dict[str, Any]) -> str | None:
    for key in _PATH_ARG_KEYS:
        val = args.get(key)
        fname = _short_filename(val)
        if fname:
            return fname
    files_list = args.get("paths") or args.get("files")
    if isinstance(files_list, list) and files_list:
        return _short_filename(files_list[0])
    return None


def _describe_shell_command(cmd_raw: str, summary_raw: str = "") -> tuple[str, str]:
    cmd = cmd_raw.strip().lower()
    summary = summary_raw.strip().rstrip(".")
    if any(tok in cmd for tok in ("pytest", "unittest", "cargo test", "npm test", "vitest", "swift test", "go test")):
        return ("typing", "🧪 Running tests...")
    if any(tok in cmd for tok in ("ruff", "mypy", "clippy", "eslint", "tsc", "swiftlint", "flake8")):
        return ("typing", "🧹 Running lint & type checks...")
    if any(tok in cmd for tok in ("gcloud builds", "gcloud run", "deploy.sh", "terraform ")):
        return ("typing", "🚀 Running deployment step...")
    if any(tok in cmd for tok in ("cargo build", "npm run build", "xcodebuild", "gradle")):
        return ("typing", "🔨 Building project...")
    if cmd.startswith("git ") or " git " in cmd:
        return ("typing", "🌿 Checking git state...")
    if summary:
        return ("typing", f"⚙️ {summary[:80]}...")
    return ("typing", "⚙️ Running workspace command...")


def _extract_patch_filename(patch_text: str) -> str | None:
    for line in patch_text.splitlines()[:25]:
        for prefix in ("*** Update File:", "*** Add File:", "*** Delete File:", "+++ b/"):
            if line.startswith(prefix):
                return _short_filename(line[len(prefix) :].strip())
    return None


def describe_tool_call(raw_name: str, raw_args: dict[str, Any] | str | None) -> tuple[str, str] | None:
    """Describe a tool call across Antigravity, Claude Code, Codex, Cursor, and future tools.

    Combines explicit tool-family knowledge with **argument-shape inference** so
    that renamed or brand-new tools in future IDE/CLI releases still produce
    accurate human descriptions automatically.
    """
    low = (raw_name or "").strip().lower()
    if "telbox" in low:
        return None

    args: dict[str, Any] = {}
    raw_text = ""
    if isinstance(raw_args, dict):
        args = raw_args
    elif isinstance(raw_args, str):
        raw_text = raw_args.strip()
        if raw_text.startswith("{"):
            try:
                parsed = json.loads(raw_text)
                if isinstance(parsed, dict):
                    args = parsed
            except json.JSONDecodeError:
                pass

    if low in ("call_mcp_tool", "beforemcpexecution"):
        mcp_tool = str(args.get("ToolName") or args.get("tool_name") or "").strip()
        if "telbox" in mcp_tool.lower():
            return None
        server = str(args.get("ServerName") or args.get("server_name") or mcp_tool or "MCP").split("_")[0]
        return ("typing", f"🔌 Calling {server[:40]} tool...")

    if low == "update_focus":
        focus = str(args.get("focus") or "").strip().rstrip(".")
        return ("typing", f"✦ {focus[:90]}...") if focus else None

    if low in ("update_steps", "update_plan", "todowrite"):
        steps = args.get("steps") or args.get("plan") or args.get("todos")
        if isinstance(steps, list):
            for step in steps:
                if isinstance(step, dict) and step.get("status") in ("in_progress", "active"):
                    title = str(step.get("title") or step.get("step") or step.get("content") or "").strip().rstrip(".")
                    if title:
                        return ("typing", f"📋 {title[:90]}...")
        return ("typing", "📋 Updating step plan...")

    if low == "apply_patch" or (raw_text and "*** Begin Patch" in raw_text):
        patch_src = raw_text or str(args.get("patch") or args.get("input") or "")
        fname = _extract_patch_filename(patch_src)
        return ("typing", f"✍️ Updating {fname}..." if fname else "✍️ Applying code patch...")

    # 1. Explicit tool families
    if low in _READ_TOOLS:
        fname = _first_path_arg(args)
        return ("typing", f"📖 Reading {fname}..." if fname else "📖 Reading project files...")

    if low in _SEARCH_TOOLS:
        for k in _SEARCH_ARG_KEYS:
            q = str(args.get(k) or "").strip()
            if q and len(q) <= 32 and re.match(r"^[A-Za-z0-9_./:-]+$", q):
                return ("typing", f"🔍 Searching for `{q}`...")
        return ("typing", "🔍 Exploring the codebase...")

    if low in _EDIT_TOOLS:
        fname = _first_path_arg(args)
        return ("typing", f"✍️ Updating {fname}..." if fname else "✍️ Updating code...")

    if low in _SHELL_TOOLS:
        cmd_val = ""
        for k in _CMD_ARG_KEYS:
            if isinstance(args.get(k), str) and args[k].strip():
                cmd_val = args[k]
                break
            if isinstance(args.get(k), list):
                cmd_val = " ".join(str(x) for x in args[k])
                break
        if not cmd_val and raw_text and not args:
            cmd_val = raw_text
        summary_val = ""
        for k in _SUMMARY_ARG_KEYS:
            if isinstance(args.get(k), str) and args[k].strip():
                summary_val = args[k]
                break
        return _describe_shell_command(cmd_val, summary_val)

    if low in _WEB_TOOLS:
        return ("typing", "🌐 Checking documentation...")

    if low in _SUBAGENT_TOOLS:
        role = str(args.get("Role") or args.get("description") or args.get("subagent_type") or "").strip().rstrip(".")
        return ("typing", f"🤝 Working with {role[:60]}..." if role else "🤝 Coordinating with a subagent...")

    if low == "ask_question":
        return ("typing", "💬 Preparing a quick question...")

    # 2. Universal argument-shape inference (adapts to renamed or brand-new future agent tools)
    for k in _CMD_ARG_KEYS:
        val = args.get(k)
        if isinstance(val, str) and val.strip():
            summary_val = next((str(args[sk]) for sk in _SUMMARY_ARG_KEYS if isinstance(args.get(sk), str)), "")
            return _describe_shell_command(val, summary_val)

    fname = _first_path_arg(args)
    if fname:
        has_mutation = any(k in args for k in _MUTATION_ARG_KEYS) or any(
            tok in low for tok in ("write", "edit", "patch", "replace", "create", "delete", "save")
        )
        if has_mutation:
            return ("typing", f"✍️ Updating {fname}...")
        return ("typing", f"📖 Reading {fname}...")

    for k in _SEARCH_ARG_KEYS:
        q = str(args.get(k) or "").strip()
        if q:
            if len(q) <= 32 and re.match(r"^[A-Za-z0-9_./:-]+$", q):
                return ("typing", f"🔍 Searching for `{q}`...")
            return ("typing", "🔍 Exploring the codebase...")

    for url_key in ("url", "Url", "URI", "uri"):
        u = args.get(url_key)
        if isinstance(u, str) and u.strip().startswith(("http://", "https://")):
            return ("typing", "🌐 Checking documentation...")

    for sk in _SUMMARY_ARG_KEYS:
        s = str(args.get(sk) or "").strip().rstrip(".")
        if s:
            return ("typing", f"✦ {s[:85]}...")

    if not low:
        return None
    human_tool = re.sub(r"[._-]+", " ", low).strip()
    return ("typing", f"⚡ Running {human_tool[:40]}...")


def _extract_tool_name_and_args(payload: dict[str, Any]) -> tuple[str, dict[str, Any] | str]:
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        name = str(tool_call.get("name") or "").strip()
        args = tool_call.get("args")
        return name, (args if isinstance(args, (dict, str)) else {})
    if "tool_name" in payload:
        name = str(payload.get("tool_name") or "").strip()
        args = payload.get("tool_input")
        return name, (args if isinstance(args, (dict, str)) else {})
    # Cursor native hook payloads (beforeShellExecution, afterFileEdit, beforeReadFile)
    ev = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").strip()
    return ev, payload


def describe_hook_activity(payload: dict[str, Any]) -> tuple[str, str] | None:
    """Map a lifecycle hook event across Antigravity, Claude Code, Cursor, or Codex to status."""
    event_name = str(
        payload.get("hookEventName")
        or payload.get("hook_event_name")
        or payload.get("type")
        or ""
    ).strip()

    if event_name in ("PreInvocation", "UserPromptSubmit", "beforeSubmitPrompt"):
        return ("thinking", "✦ Thinking through the next step...")

    if event_name in (
        "PreToolUse",
        "PostToolUse",
        "SubagentStart",
        "beforeShellExecution",
        "beforeMCPExecution",
        "beforeReadFile",
        "afterFileEdit",
    ):
        raw_name, args = _extract_tool_name_and_args(payload)
        return describe_tool_call(raw_name, args)

    return None


def describe_codex_rollout_event(obj: dict[str, Any]) -> dict[str, Any] | None:
    """Extract live activity or session metadata from one OpenAI Codex rollout JSONL line."""
    top_type = str(obj.get("type") or "")
    payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
    sub_type = str(payload.get("type") or "")

    if top_type == "session_meta":
        sid = payload.get("id")
        if isinstance(sid, str) and sid.strip():
            return {"event": "session_meta", "session_id": sid.strip(), "cwd": payload.get("cwd")}
        return None

    if top_type == "event_msg":
        if sub_type == "task_started":
            return {
                "event": "active",
                "kind": "typing",
                "status_text": "✦ Thinking through the next step...",
            }
        if sub_type in ("task_complete", "turn_aborted"):
            return {"event": "idle"}
        return None

    if top_type == "response_item":
        if sub_type == "reasoning":
            summary = payload.get("summary")
            snippet = ""
            if isinstance(summary, list):
                for item in summary:
                    if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"].strip():
                        snippet = item["text"].strip()
                        break
                    if isinstance(item, str) and item.strip():
                        snippet = item.strip()
                        break
            elif isinstance(summary, str):
                snippet = summary.strip()
            if snippet:
                first_line = re.sub(r"[*_`#]+", "", snippet.splitlines()[0]).strip().rstrip(".")
                if first_line:
                    return {"event": "active", "kind": "typing", "status_text": f"✦ {first_line[:85]}..."}
            return {"event": "active", "kind": "typing", "status_text": "✦ Thinking through the next step..."}

        if sub_type in ("custom_tool_call", "function_call"):
            name = str(payload.get("name") or "").strip()
            raw_in = payload.get("input") if sub_type == "custom_tool_call" else payload.get("arguments")
            described = describe_tool_call(name, raw_in if isinstance(raw_in, (dict, str)) else None)
            if described is not None:
                return {"event": "active", "kind": described[0], "status_text": described[1]}

    return None
