"""Pure Python core for the Context Attachment Manager Hermes Agent plugin.

Zero third-party dependencies so the logic works inside any Hermes Python
environment and can be unit-tested independently of Hermes itself.

Rule (matches ADAPTERS.md):
  - When a new turn starts, images from earlier turns leave the outgoing model
    request as concise placeholders naming their stable per-session IDs.
  - Long screenshot sequences retire in whole actions within the current turn.
  - Originals are cached per session under ``<cache_root>/<session_key>/`` so
    concurrent sessions never mix images and resumed sessions keep working.
  - When the model calls ``cam_view_image(ids=[...])``, the tool returns a
    Hermes multimodal result envelope for the current turn only; on the next
    turn that fetched copy leaves the request too.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import struct
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DATA_URL_RE = re.compile(r"^data:([^;,]+);base64,(.*)$", re.DOTALL)
IMAGE_ID_RE = re.compile(r"^IMG-\d{3,}$")
CONTENT_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
FETCHED_HEADER_RE = re.compile(
    r"^\[(?:Image|图片) (IMG-\d{3,}) (?:fetched original|取回的原图)(?:\s*\||｜)"
)

AUTO_NOTE = (
    "[Context Attachment Manager: older images and screenshots are omitted as placeholders "
    "to keep context lean. Only call cam_view_image(ids=[...]) when you need to "
    "re-inspect pixels that earlier text does not already answer; fetched copies "
    "stay for the current turn only.]"
)

_STORE_LOCK = threading.Lock()


def session_key_of(session_id: str) -> str:
    """Stable filesystem-safe per-session directory key."""
    return hashlib.sha256(f"hermes\n{session_id}".encode("utf-8")).hexdigest()[:32]


def _valid_base64(data: str) -> bool:
    try:
        # Wrapped Base64 carries the same bytes. Keep the original spelling on disk.
        encoded = data.encode("ascii").translate(None, b" \t\r\n")
        return bool(encoded) and bool(base64.b64decode(encoded, validate=True))
    except ValueError:
        return False


def image_dimensions(raw_b64: str) -> Tuple[Optional[int], Optional[int]]:
    """Read width/height from PNG, GIF, WEBP, or JPEG headers without decoding pixels."""
    try:
        # 96 KiB of base64 (~72 KiB raw) is plenty for standard image headers.
        sample = raw_b64[:98304]
        pad = (-len(sample)) % 4
        if pad:
            sample = sample[:- (4 - pad)] if len(sample) > 4 else sample
        data = base64.b64decode(sample, validate=False)
    except Exception:
        return None, None

    n = len(data)
    if n >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return w, h
    if n >= 10 and data[:3] == b"GIF":
        w, h = struct.unpack("<HH", data[6:10])
        return w, h
    if n >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return w, h
        if chunk == b"VP8 ":
            w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            return w, h
        if chunk == b"VP8L":
            bits = struct.unpack("<I", data[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        return None, None
    if n >= 4 and data[0] == 0xFF and data[1] == 0xD8:
        offset = 2
        while offset + 9 < n:
            if data[offset] != 0xFF:
                return None, None
            marker = data[offset + 1]
            if marker == 0xFF:
                offset += 1
                continue
            length = struct.unpack(">H", data[offset + 2 : offset + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[offset + 5 : offset + 9])
                return w, h
            if length < 2:
                return None, None
            offset += 2 + length
    return None, None


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the exclusive staging name short even for digest-named Windows paths.
    handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False)
    staged = Path(handle.name)
    try:
        with handle:
            handle.write(text)
        os.replace(staged, path)
    except Exception:
        try:
            staged.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _store_path(path: Path) -> Path:
    """Use extended Windows paths for deep profiles and digest-named originals."""
    if os.name != "nt":
        return path
    absolute = os.path.abspath(path)
    if absolute.startswith(("\\\\?\\", "\\\\.\\")) or len(absolute) + len("\\images\\") + 64 < 260:
        return path
    if absolute.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + absolute[2:])
    return Path("\\\\?\\" + absolute)


class SessionImageStore:
    """Per-session on-disk store for original base64 images and their stable IDs."""

    def __init__(self, cache_root: Path, session_id: str) -> None:
        self.session_id = session_id
        self.key = session_key_of(session_id)
        self.root = _store_path(cache_root / self.key)
        self.index_file = self.root / "index.json"
        self.images_dir = self.root / "images"
        # One store per request. Reuse the validated mapping across its images
        # until another writer atomically replaces the index.
        self._index_stamp = None
        self._images: Dict[str, Dict[str, Any]] = {}

    def _load_unlocked(self) -> Dict[str, Dict[str, Any]]:
        try:
            info = self.index_file.stat()
        except FileNotFoundError:
            # Orphaned originals may already have IDs in the transcript.
            # Restarting the counter would silently point those IDs elsewhere.
            if self.images_dir.is_dir() and any(self.images_dir.iterdir()):
                raise ValueError("missing session index for existing originals")
            return {}
        stamp = info.st_ino, info.st_mtime_ns, info.st_size
        if stamp == self._index_stamp:
            return self._images
        try:
            saved = json.loads(self.index_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"damaged session index: {exc}") from exc
        images = saved.get("images") if isinstance(saved, dict) else None
        if not isinstance(images, dict):
            raise ValueError("invalid session index shape")
        if not images and self.images_dir.is_dir() and any(self.images_dir.iterdir()):
            raise ValueError("empty session index for existing originals")
        ids = set()
        for digest, entry in images.items():
            image_id = entry.get("id") if isinstance(entry, dict) else None
            if (not CONTENT_DIGEST_RE.fullmatch(digest) or not isinstance(image_id, str)
                    or not IMAGE_ID_RE.fullmatch(image_id) or image_id in ids):
                raise ValueError("invalid session image mapping")
            ids.add(image_id)
        self._index_stamp = stamp
        self._images = images
        return images

    def has_blob(self, digest: str) -> bool:
        if not CONTENT_DIGEST_RE.match(digest):
            return False
        blob = self.images_dir / digest
        try:
            return blob.is_file() and blob.stat().st_size > 0
        except OSError:
            return False

    def remember(self, raw_b64: str, mime: str, turn: int) -> Optional[Dict[str, Any]]:
        """Persist raw base64 image once and return its stable session entry."""
        if not raw_b64 or not _valid_base64(raw_b64):
            return None
        encoded = raw_b64.encode("ascii")
        digest = hashlib.sha256(encoded).hexdigest()
        with _STORE_LOCK:
            images = self._load_unlocked()
            blob_path = self.images_dir / digest
            if not self.has_blob(digest):
                try:
                    _write_atomic(blob_path, raw_b64)
                except OSError:
                    return None
            elif blob_path.read_bytes() != encoded:
                return None
            existing = images.get(digest)
            if existing is not None:
                return dict(existing)
            w, h = image_dimensions(raw_b64)
            entry = {
                "id": f"IMG-{1 + max((int(e['id'][4:]) for e in images.values()), default=0):03d}",
                "mime": mime or "image/png",
                "turn": turn,
                "width": w,
                "height": h,
            }
            self._index_stamp = None
            images[digest] = entry
            _write_atomic(self.index_file, json.dumps({"images": images}, indent=2))
            return dict(entry)

    def lookup(self, image_id: str) -> Optional[Tuple[Dict[str, Any], str]]:
        """Return (entry, base64_data) for image_id inside this session only."""
        if not IMAGE_ID_RE.match(image_id):
            return None
        with _STORE_LOCK:
            try:
                images = self._load_unlocked()
            except (ValueError, OSError):
                return None
            for digest, entry in images.items():
                if isinstance(entry, dict) and entry.get("id") == image_id:
                    if not self.has_blob(digest):
                        return None
                    try:
                        data = (self.images_dir / digest).read_bytes().decode("utf-8")
                    except (OSError, UnicodeError):
                        return None
                    if not _valid_base64(data) or hashlib.sha256(data.encode("utf-8")).hexdigest() != digest:
                        return None
                    return dict(entry), data
        return None


def _size_label(entry: Dict[str, Any]) -> str:
    w, h = entry.get("width"), entry.get("height")
    return f"{w}x{h}" if isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0 else "unknown size"


def format_placeholder(entry: Dict[str, Any]) -> str:
    img_id = entry["id"]
    turn = entry.get("turn", 1)
    return (
        f"[Image {img_id} omitted | turn {turn} | {_size_label(entry)} — "
        f'call cam_view_image(ids=["{img_id}"]) if you need to inspect it again]'
    )


def format_fetched_copy_omitted(img_id: str, turn: int) -> str:
    return (
        f"[Image {img_id} fetched copy from turn {turn} omitted — "
        f'call cam_view_image(ids=["{img_id}"]) again if needed]'
    )


def format_fetched_header(entry: Dict[str, Any]) -> str:
    return f"[Image {entry['id']} fetched original | turn {entry.get('turn', 1)} | {_size_label(entry)}]"


def _accepts_ids(schema: Any) -> bool:
    """Check whether the advertised tool accepts our single-ID array call."""
    basic = {"type", "title", "description"}
    if (not isinstance(schema, dict) or schema.get("type", "object") != "object"
            or schema.keys() - basic - {"properties", "required", "additionalProperties", "$schema"}):
        return False
    required = schema.get("required", [])
    props = schema.get("properties", {})
    if not isinstance(required, list) or any(key != "ids" for key in required) or not isinstance(props, dict):
        return False
    ids = props.get("ids", schema.get("additionalProperties", True))
    if ids is True:
        return True
    if (not isinstance(ids, dict) or ids.get("type", "array") != "array"
            or ids.keys() - basic - {"items", "minItems", "maxItems"}):
        return False
    items = ids.get("items", True)
    if items is not True and (not isinstance(items, dict) or items.get("type", "string") != "string"
                              or items.keys() - basic):
        return False
    minimum, maximum = ids.get("minItems", 0), ids.get("maxItems", 1)
    return type(minimum) is int and type(maximum) is int and 0 <= minimum <= 1 <= maximum


def has_cam_tool(request: Dict[str, Any], api_mode: str = "chat_completions") -> bool:
    """True only when cam_view_image is declared and not blocked by tool_choice."""
    tools = request.get("tools")
    if not isinstance(tools, list) or not tools:
        return False
    declarations = 0
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        if api_mode == "chat_completions":
            fn = tool.get("function") if tool.get("type") == "function" else None
        elif api_mode == "codex_responses":
            fn = tool if tool.get("type") == "function" else None
        else:
            fn = tool if tool.get("type", "custom") == "custom" else None
        name = fn.get("name") if isinstance(fn, dict) else None
        if name == "cam_view_image":
            if any(not _accepts_ids(fn[key]) for key in ("parameters", "input_schema") if key in fn):
                return False
            declarations += 1
    if declarations != 1:
        return False

    choice = request.get("tool_choice")
    if choice is None or choice == "auto" or choice == "required" and api_mode != "anthropic_messages":
        return True
    if isinstance(choice, dict):
        ctype = choice.get("type")
        if api_mode == "anthropic_messages":
            return ctype in ("auto", "any") or ctype == "tool" and choice.get("name") == "cam_view_image"
        if ctype == "function":
            fn = choice.get("function") if api_mode == "chat_completions" else choice
            return isinstance(fn, dict) and fn.get("name") == "cam_view_image"
        if ctype == "allowed_tools":
            if api_mode not in ("chat_completions", "codex_responses"):
                return False
            chat = api_mode == "chat_completions"
            if ("allowed_tools" in choice) != chat or chat and ("mode" in choice or "tools" in choice):
                return False
            allowed = choice.get("allowed_tools") if chat else choice
            if not isinstance(allowed, dict) or allowed.get("mode") not in ("auto", "required"):
                return False
            entries = allowed.get("tools")
            if not isinstance(entries, list):
                return False
            for entry in entries:
                if not isinstance(entry, dict) or entry.get("type") != "function":
                    continue
                fn = entry.get("function") if chat else entry
                name = fn.get("name") if isinstance(fn, dict) else None
                if name == "cam_view_image":
                    return True
            return False
    return False


def _fetched_id_from_text(text: str) -> Optional[str]:
    match = FETCHED_HEADER_RE.match(text.lstrip())
    return match.group(1) if match else None


_CHAT = "chat_completions"
_RESPONSES = "codex_responses"
_MESSAGES = "anthropic_messages"
_SCREENSHOTS = {"screen", "screenshot", "capture_screen", "browser_screenshot", "browser_take_screenshot", "take_screenshot"}
_KEEP = 5
_BATCH = 10
# A location names a top-level message or one nested Messages tool_result.
_Location = Tuple[int, Optional[int]]


def _turns(items: List[dict], api: str) -> Tuple[List[int], Optional[int]]:
    """Group adjacent uploads with the question on either side, before any edits."""
    text = "input_text" if api == _RESPONSES else "text"
    image = {_RESPONSES: "input_image", _CHAT: "image_url", _MESSAGES: "image"}[api]

    def kind(item: dict):
        if item.get("role") != "user" or item.get("type", "message") != "message":
            return None
        content = item.get("content")
        if isinstance(content, str):
            return "prompt" if content.strip() else None
        if not isinstance(content, list) or any(b.get("type") == "tool_result" for b in content):
            return None
        if any(b.get("type") == text and isinstance(b.get("text"), str) and b["text"].strip() for b in content):
            return "prompt"
        return "upload" if any(b.get("type") == image for b in content) else None

    kinds = [kind(item) for item in items] + [None]
    turns = []
    prompt = None
    turn = 0
    while len(turns) < len(items):
        start = end = len(turns)
        if kinds[start] == "upload":
            while kinds[end + 1] == "upload":
                end += 1
            if kinds[end + 1] == "prompt":
                end += 1
            elif kinds[start - 1] != "prompt":
                turn += 1
                prompt = None
        if kinds[end] == "prompt":
            turn += 1
            prompt = end
        turns.extend([max(turn, 1)] * (end - start + 1))
    return turns, prompt


def _signed_prefix(items: List[dict]) -> int:
    # The request hook has no confirmation of which prefix produced a signature.
    # Freeze everything through the last protected item, including previous turns.
    for index in range(len(items) - 1, -1, -1):
        item = items[index]
        blocks = item.get("content")
        if ("signature" in item or "encrypted_content" in item or
                isinstance(blocks, list) and any(
                    b.get("type") in ("thinking", "redacted_thinking") or "signature" in b
                    for b in blocks
                )):
            return index + 1
    return 0


def _complete(block: dict) -> bool:
    return (
        block.get("status") in (None, "completed", "success")
        and not any(block.get(key) for key in (
            "error", "is_error", "isError", "willContinue", "will_continue", "partial",
            "partialArgs", "partial_args", "thought", "thoughtSignature", "thought_signature",
        ))
        and not any(key in block for key in ("signature", "timestamp_seconds", "timestampSeconds"))
    )


def _inline_image(block: dict, api: str) -> Optional[Tuple[str, str]]:
    if not _complete(block) or "file_id" in block:
        return None
    if api == _MESSAGES:
        source = block.get("source") if block.get("type") == "image" else None
        if not isinstance(source, dict) or source.get("type") != "base64" or not _complete(source):
            return None
        mime, data = source.get("media_type"), source.get("data")
    else:
        if block.get("type") != ("input_image" if api == _RESPONSES else "image_url"):
            return None
        url = block.get("image_url")
        if api == _CHAT and isinstance(url, dict):
            if not _complete(url):
                return None
            url = url.get("url")
        match = DATA_URL_RE.match(url) if isinstance(url, str) else None
        if not match:
            return None
        mime, data = match.groups()
    if not isinstance(mime, str) or not mime.startswith("image/") or not isinstance(data, str) or not data:
        return None
    return mime, data


def _tool_events(items: List[dict], api: str):
    """Normalize one model action and its contiguous results, retaining wire positions."""
    for index, item in enumerate(items):
        role, kind = item.get("role"), item.get("type")
        if api == _RESPONSES and kind == "reasoning":
            # Reasoning between parallel calls is not a new action.
            continue
        if api == _RESPONSES and kind in ("function_call", "custom_tool_call"):
            yield "call", item.get("call_id"), item, (index, None)
        elif api == _RESPONSES and kind in ("function_call_output", "custom_tool_call_output"):
            yield "result", item.get("call_id"), item, (index, None)
        elif api == _CHAT and role == "assistant":
            yield "boundary", None, item, (index, None)
            for call in item.get("tool_calls") or []:
                yield "call", call.get("id"), call, (index, None)
        elif api == _CHAT and role == "tool":
            yield "result", item.get("tool_call_id"), item, (index, None)
        elif api == _MESSAGES and isinstance(item.get("content"), list):
            blocks = item["content"]
            if role == "user" and blocks and all(b.get("type") == "tool_result" for b in blocks):
                for at, block in enumerate(blocks):
                    yield "result", block.get("tool_use_id"), block, (index, at)
            else:
                yield "boundary", None, item, (index, None)
                if role == "assistant":
                    for block in blocks:
                        if block.get("type") == "tool_use":
                            yield "call", block.get("id"), block, (index, None)
        else:
            yield "boundary", None, item, (index, None)


def _screenshot(call: dict, api: str) -> bool:
    if api == _CHAT and call.get("type") != "function":
        return False
    if api == _RESPONSES and call.get("type") != "function_call":
        return False
    fn = call.get("function") if api == _CHAT else call
    name = fn.get("name") if isinstance(fn, dict) else None
    if not isinstance(name, str) or not _complete(fn):
        return False
    if name.startswith("mcp__"):
        name = name.split("__")[-1]
    if name not in _SCREENSHOTS:
        return False
    args = fn.get("input") if api == _MESSAGES else fn.get("arguments")
    if isinstance(args, str) and api != _MESSAGES:
        try:
            args = json.loads(args)
        except ValueError:
            return False
    return isinstance(args, dict)


def _retired_results(items: List[dict], api: str, start: int, counts: Dict[_Location, int]) -> set:
    """Count only complete, uniquely matched actions with recoverable screenshots."""
    if sum(counts.values()) < _BATCH + _KEEP:
        return set()
    calls, results = [], []
    groups = []
    seen, duplicates = set(), set()
    valid = True

    def finish():
        if valid and calls and len(calls) == len(results) and set(calls) == {key for key, _ in results}:
            groups.append(results)

    for kind, key, block, loc in _tool_events(items, api):
        if kind == "boundary" or (kind == "call" and results):
            finish()
            calls, results = [], []
            valid = True
        if kind == "boundary":
            continue
        if not isinstance(key, str) or not key.strip():
            valid = False
            continue
        if (kind, key) in seen:
            duplicates.add(key)
        seen.add((kind, key))
        if loc[0] < start or not _complete(items[loc[0]]) or not _complete(block):
            valid = False
        if kind == "call":
            calls.append(key)
            valid = valid and _screenshot(block, api)
        else:
            results.append((key, loc))
            valid = valid and loc in counts
    finish()

    # Extend each ten-image batch through its final action. The newest five
    # eligible images must all fit outside that action.
    groups = [group for group in groups if not any(key in duplicates for key, _ in group)]
    remaining = sum(counts[loc] for group in groups for _, loc in group)
    retired, pending = set(), set()
    size = 0
    for group in groups:
        for _, loc in group:
            pending.add(loc)
            size += counts[loc]
        if size >= _BATCH:
            if remaining - size < _KEEP:
                break
            retired.update(pending)
            remaining -= size
            pending, size = set(), 0
    return retired


def _rewrite_history(items: List[dict], api: str, store: SessionImageStore) -> Optional[List[dict]]:
    if not items:
        return None
    turns, prompt = _turns(items, api)
    current = turns[-1]
    frozen = _signed_prefix(items)
    start = max(frozen, prompt + 1) if prompt is not None else len(items)
    edits = {}
    counts = {}
    text_type = "input_text" if api == _RESPONSES else "text"

    def inspect(parts: list, loc: _Location, tool: bool):
        turn = turns[loc[0]]
        changes = {}
        eligible = tool and loc[0] >= start
        for at, block in enumerate(parts):
            if tool and not _complete(block):
                return
            if block.get("type") == text_type:
                if tool and _fetched_id_from_text(block["text"]):
                    eligible = False
                continue
            image = _inline_image(block, api)
            if not image:
                if tool:
                    return
                continue
            mime, data = image
            prev = parts[at - 1] if tool and at else {}
            fetched = _fetched_id_from_text(prev["text"]) if prev.get("type") in ("text", "input_text") else None
            if fetched:
                eligible = False
                if turn == current:
                    continue
                found = store.lookup(fetched)
                if not found or found[1] != data or found[0].get("mime") != mime:
                    return
                text = format_fetched_copy_omitted(fetched, turn)
            else:
                entry = store.remember(data, mime, turn)
                if not entry or entry.get("mime") != mime:
                    if tool:
                        return
                    continue
                if turn == current:
                    if (not eligible or not entry.get("width") or not entry.get("height") or
                            mime not in ("image/png", "image/jpeg", "image/gif", "image/webp")):
                        eligible = False
                        continue
                text = format_placeholder(entry)
            replacement = {"type": text_type, "text": text}
            if "cache_control" in block:
                replacement["cache_control"] = block["cache_control"]
            changes[at] = (replacement, not fetched)
        if changes and (turn < current or eligible):
            edits[loc] = changes
            if eligible:
                counts[loc] = len(changes)

    for index in range(frozen, len(items)):
        item = items[index]
        if not _complete(item):
            continue
        role = item.get("role")
        output = api == _RESPONSES and item.get("type") == "function_call_output"
        tool = output or (api == _CHAT and role == "tool")
        if not tool and (role != "user" or item.get("type", "message") != "message"):
            continue
        parts = item.get("output" if output else "content")
        if not isinstance(parts, list):
            continue
        inspect(parts, (index, None), tool)
        if api == _MESSAGES:
            for at, block in enumerate(parts):
                if block.get("type") == "tool_result" and _complete(block) and isinstance(block.get("content"), list):
                    inspect(block["content"], (index, at), True)

    retired = _retired_results(items, api, start, counts)
    active = {loc: changes for loc, changes in edits.items() if turns[loc[0]] < current or loc in retired}
    if not active:
        return None
    note = True

    def render(parts: list, index: int, sub: Optional[int]) -> list:
        nonlocal note
        changes = active.get((index, sub), {})
        updated = []
        for at, part in enumerate(parts):
            if at in changes:
                part, plain = changes[at]
                if plain and note:
                    updated.append({"type": text_type, "text": AUTO_NOTE})
                    note = False
            elif sub is None and (index, at) in active:
                part = {**part, "content": render(part["content"], index, at)}
            updated.append(part)
        return updated

    out = items.copy()
    for index in sorted({loc[0] for loc in active}):
        item = items[index]
        field = "output" if api == _RESPONSES and item.get("type") == "function_call_output" else "content"
        out[index] = {**item, field: render(item[field], index, None)}
    return out


def rewrite_llm_request(
    request: Dict[str, Any],
    *,
    session_id: str,
    api_mode: str,
    cache_root: Path,
) -> Optional[Dict[str, Any]]:
    """Rewrite only full histories with an available retrieval tool."""
    if not isinstance(request, dict) or not session_id.strip() or api_mode not in (_CHAT, _RESPONSES, _MESSAGES):
        return None
    if not has_cam_tool(request, api_mode) or request.get("previous_response_id") or request.get("conversation"):
        return None
    field = "input" if api_mode == _RESPONSES else "messages"
    items = request.get(field)
    if not isinstance(items, list):
        return None
    try:
        rewritten = _rewrite_history(items, api_mode, SessionImageStore(cache_root, session_id))
    except (ValueError, OSError, TypeError, KeyError, AttributeError):
        # Damaged storage or an unrecognized history: leave the request intact.
        return None
    return {**request, field: rewritten} if rewritten is not None else None


def fetch_images(
    session_id: str,
    ids: List[str],
    cache_root: Path,
) -> Dict[str, Any] | str:
    """Return a Hermes multimodal tool result envelope for the requested image IDs."""
    if not session_id:
        return json.dumps({"error": "No active session id; cannot resolve session images."})
    if not isinstance(ids, list) or not ids:
        return json.dumps({"error": "ids must be a non-empty list of image IDs such as [\"IMG-001\"]."})

    store = SessionImageStore(cache_root, session_id)
    content_parts: List[Dict[str, Any]] = []
    summaries: List[str] = []
    missing: List[str] = []
    seen_ids = set()

    for raw_id in ids:
        img_id = str(raw_id or "").strip().upper()
        if not img_id or img_id in seen_ids:
            continue
        seen_ids.add(img_id)
        found = store.lookup(img_id)
        if not found:
            missing.append(img_id)
            continue
        entry, b64 = found
        header = format_fetched_header(entry)
        mime = entry.get("mime") or "image/png"
        content_parts.append({"type": "text", "text": header})
        content_parts.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
        summaries.append(header)

    if missing:
        note = f"Not found in this session: {', '.join(missing)}"
        content_parts.append({"type": "text", "text": note})
        summaries.append(note)

    if not any(part.get("type") == "image_url" for part in content_parts):
        return json.dumps({"error": "; ".join(summaries) or "No matching images found in this session."})

    return {
        "_multimodal": True,
        "content": content_parts,
        "text_summary": "\n".join(summaries),
    }
