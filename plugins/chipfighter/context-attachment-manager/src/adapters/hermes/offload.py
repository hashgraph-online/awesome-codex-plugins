"""Pure Python core for the Context Attachment Manager Hermes Agent plugin.

Zero third-party dependencies so the logic works inside any Hermes Python
environment and can be unit-tested independently of Hermes itself.

Rule (matches ADAPTERS.md):
  - When a new turn starts, images from earlier turns leave the outgoing model
    request as concise placeholders naming their stable per-session IDs.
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
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DATA_URL_RE = re.compile(r"^data:([^;,]+);base64,(.*)$", re.DOTALL)
IMAGE_ID_RE = re.compile(r"^IMG-\d{3,}$")
CONTENT_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
FETCHED_HEADER_RE = re.compile(
    r"^\[(?:Image|图片) (IMG-\d{3,}) (?:fetched original|取回的原图)(?:\s*\||｜)"
)

AUTO_NOTE = (
    "[Context Attachment Manager: earlier turns' images are omitted as placeholders "
    "to keep context lean. Only call cam_view_image(ids=[...]) when you need to "
    "re-inspect pixels that earlier text does not already answer; fetched copies "
    "stay for the current turn only.]"
)

_STORE_LOCK = threading.Lock()


def session_key_of(session_id: str) -> str:
    """Stable filesystem-safe per-session directory key."""
    return hashlib.sha256(f"hermes\n{session_id}".encode("utf-8")).hexdigest()[:32]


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
    staged = path.parent / f"{path.name}.{uuid.uuid4().hex}.tmp"
    try:
        staged.write_text(text, encoding="utf-8")
        os.replace(staged, path)
    except Exception:
        try:
            staged.unlink(missing_ok=True)
        except OSError:
            pass
        raise


class SessionImageStore:
    """Per-session on-disk store for original base64 images and their stable IDs."""

    def __init__(self, cache_root: Path, session_id: str) -> None:
        self.session_id = session_id
        self.key = session_key_of(session_id)
        self.root = cache_root / self.key
        self.index_file = self.root / "index.json"
        self.images_dir = self.root / "images"

    def _load_unlocked(self) -> Dict[str, Dict[str, Any]]:
        if not self.index_file.is_file():
            return {}
        try:
            saved = json.loads(self.index_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"damaged session index: {exc}") from exc
        images = saved.get("images") if isinstance(saved, dict) else None
        if not isinstance(images, dict):
            raise ValueError("invalid session index shape")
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
        if not raw_b64:
            return None
        digest = hashlib.sha256(raw_b64.encode("utf-8")).hexdigest()
        with _STORE_LOCK:
            images = self._load_unlocked()
            blob_path = self.images_dir / digest
            if not self.has_blob(digest):
                try:
                    _write_atomic(blob_path, raw_b64)
                except OSError:
                    return None
            existing = images.get(digest)
            if isinstance(existing, dict) and IMAGE_ID_RE.match(str(existing.get("id", ""))):
                return dict(existing)
            w, h = image_dimensions(raw_b64)
            entry = {
                "id": f"IMG-{len(images) + 1:03d}",
                "mime": mime or "image/png",
                "turn": turn,
                "width": w,
                "height": h,
            }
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
            except ValueError:
                return None
            for digest, entry in images.items():
                if isinstance(entry, dict) and entry.get("id") == image_id:
                    if not self.has_blob(digest):
                        return None
                    try:
                        data = (self.images_dir / digest).read_text(encoding="utf-8")
                    except OSError:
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


def has_cam_tool(request: Dict[str, Any], api_mode: str = "chat_completions") -> bool:
    """True only when cam_view_image is declared and not blocked by tool_choice."""
    tools = request.get("tools")
    if not isinstance(tools, list) or not tools:
        return False
    names = set()
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        fn = tool.get("function") if tool.get("type") == "function" and isinstance(tool.get("function"), dict) else tool
        name = fn.get("name") if isinstance(fn, dict) else None
        if isinstance(name, str) and (name == "cam_view_image" or name.endswith("_cam_view_image")):
            names.add(name)
    if not names:
        return False

    choice = request.get("tool_choice")
    if choice == "none":
        return False
    if isinstance(choice, dict):
        ctype = choice.get("type")
        if ctype == "none":
            return False
        if ctype == "tool":
            return choice.get("name") in names
        if ctype == "function":
            fn = choice.get("function")
            chosen = fn.get("name") if isinstance(fn, dict) else choice.get("name")
            return chosen in names
        if ctype == "allowed_tools":
            if api_mode not in ("chat_completions", "codex_responses"):
                return False
            chat = api_mode == "chat_completions"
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
                if isinstance(name, str) and name in names:
                    return True
            return False
    return True


def _fetched_id_from_text(text: str) -> Optional[str]:
    match = FETCHED_HEADER_RE.match(text.lstrip())
    return match.group(1) if match else None


def _chat_has_own_text(msg: Dict[str, Any]) -> bool:
    content = msg.get("content")
    if isinstance(content, str):
        return bool(content.strip())
    if isinstance(content, list):
        return any(
            isinstance(part, dict)
            and part.get("type") == "text"
            and isinstance(part.get("text"), str)
            and part["text"].strip()
            for part in content
        )
    return False


def _rewrite_chat_messages(
    messages: List[Dict[str, Any]],
    store: SessionImageStore,
) -> Optional[List[Dict[str, Any]]]:
    turns = 0
    msg_turns: List[int] = []
    for msg in messages:
        if isinstance(msg, dict) and msg.get("role") == "user" and _chat_has_own_text(msg):
            turns += 1
        msg_turns.append(max(turns, 1))
    current = max(turns, 1)

    changed = False
    first_plain_omission_msg: Optional[int] = None
    out_messages: List[Dict[str, Any]] = []

    for msg_idx, msg in enumerate(messages):
        if (
            not isinstance(msg, dict)
            or msg.get("role") not in ("user", "tool")
            or not isinstance(msg.get("content"), list)
        ):
            out_messages.append(msg)
            continue

        turn = msg_turns[msg_idx]
        content = msg["content"]
        new_parts: List[Any] = []
        msg_changed = False

        for part_idx, part in enumerate(content):
            if not isinstance(part, dict) or part.get("type") != "image_url":
                new_parts.append(part)
                continue
            img_obj = part.get("image_url")
            url = img_obj.get("url") if isinstance(img_obj, dict) else (img_obj if isinstance(img_obj, str) else "")
            match = DATA_URL_RE.match(url or "")
            if not match:
                new_parts.append(part)
                continue

            mime, raw_b64 = match.group(1), match.group(2)
            prev = content[part_idx - 1] if part_idx > 0 else None
            fetched_of = (
                _fetched_id_from_text(prev["text"])
                if msg.get("role") == "tool"
                and isinstance(prev, dict)
                and prev.get("type") == "text"
                and isinstance(prev.get("text"), str)
                else None
            )

            if fetched_of:
                if turn < current:
                    new_parts.append({"type": "text", "text": format_fetched_copy_omitted(fetched_of, turn)})
                    msg_changed = True
                else:
                    new_parts.append(part)
                continue

            entry = store.remember(raw_b64, mime, turn)
            if entry is not None and turn < current:
                new_parts.append({"type": "text", "text": format_placeholder(entry)})
                msg_changed = True
                if first_plain_omission_msg is None:
                    first_plain_omission_msg = msg_idx
            else:
                new_parts.append(part)

        if msg_changed:
            changed = True
            updated = dict(msg)
            updated["content"] = new_parts
            out_messages.append(updated)
        else:
            out_messages.append(msg)

    if not changed:
        return None
    if first_plain_omission_msg is not None:
        target = dict(out_messages[first_plain_omission_msg])
        target["content"] = [{"type": "text", "text": AUTO_NOTE}, *target["content"]]
        out_messages[first_plain_omission_msg] = target
    return out_messages


def _rewrite_responses_input(
    items: List[Dict[str, Any]],
    store: SessionImageStore,
) -> Optional[List[Dict[str, Any]]]:
    turns = 0
    item_turns: List[int] = []
    for item in items:
        if (
            isinstance(item, dict)
            and item.get("type") == "message"
            and item.get("role") == "user"
            and isinstance(item.get("content"), list)
            and any(
                isinstance(p, dict) and p.get("type") == "input_text" and str(p.get("text", "")).strip()
                for p in item["content"]
            )
        ):
            turns += 1
        item_turns.append(max(turns, 1))
    current = max(turns, 1)

    changed = False
    first_plain_omission_idx: Optional[int] = None
    out_items: List[Dict[str, Any]] = []

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            out_items.append(item)
            continue
        itype = item.get("type")
        field = "content" if itype == "message" and item.get("role") == "user" else ("output" if itype == "function_call_output" else None)
        parts = item.get(field) if field else None
        if not isinstance(parts, list):
            out_items.append(item)
            continue

        turn = item_turns[idx]
        new_parts: List[Any] = []
        item_changed = False
        for p_idx, part in enumerate(parts):
            if not isinstance(part, dict) or part.get("type") != "input_image":
                new_parts.append(part)
                continue
            url = part.get("image_url") if isinstance(part.get("image_url"), str) else ""
            match = DATA_URL_RE.match(url)
            if not match:
                new_parts.append(part)
                continue
            mime, raw_b64 = match.group(1), match.group(2)
            prev = parts[p_idx - 1] if p_idx > 0 else None
            fetched_of = (
                _fetched_id_from_text(prev["text"])
                if field == "output"
                and isinstance(prev, dict)
                and prev.get("type") in ("input_text", "text")
                and isinstance(prev.get("text"), str)
                else None
            )
            if fetched_of:
                if turn < current:
                    new_parts.append({"type": "input_text", "text": format_fetched_copy_omitted(fetched_of, turn)})
                    item_changed = True
                else:
                    new_parts.append(part)
                continue
            entry = store.remember(raw_b64, mime, turn)
            if entry is not None and turn < current:
                new_parts.append({"type": "input_text", "text": format_placeholder(entry)})
                item_changed = True
                if first_plain_omission_idx is None:
                    first_plain_omission_idx = idx
            else:
                new_parts.append(part)

        if item_changed:
            changed = True
            updated = dict(item)
            updated[field] = new_parts
            out_items.append(updated)
        else:
            out_items.append(item)

    if not changed:
        return None
    if first_plain_omission_idx is not None:
        target = dict(out_items[first_plain_omission_idx])
        field = "content" if target.get("type") == "message" else "output"
        target[field] = [{"type": "input_text", "text": AUTO_NOTE}, *target[field]]
        out_items[first_plain_omission_idx] = target
    return out_items


def _anthropic_has_thinking_after(messages: List[Dict[str, Any]], start_idx: int) -> bool:
    for msg in messages[start_idx + 1 :]:
        if not isinstance(msg, dict) or msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") in ("thinking", "redacted_thinking"):
                    return True
    return False


def _rewrite_anthropic_messages(
    messages: List[Dict[str, Any]],
    store: SessionImageStore,
) -> Optional[List[Dict[str, Any]]]:
    turns = 0
    msg_turns: List[int] = []
    for msg in messages:
        if isinstance(msg, dict) and msg.get("role") == "user":
            content = msg.get("content")
            is_tool_only = isinstance(content, list) and any(
                isinstance(b, dict) and b.get("type") == "tool_result" for b in content
            )
            has_text = (
                isinstance(content, str) and bool(content.strip())
            ) or (
                isinstance(content, list)
                and any(isinstance(b, dict) and b.get("type") == "text" and str(b.get("text", "")).strip() for b in content)
            )
            if has_text and not is_tool_only:
                turns += 1
        msg_turns.append(max(turns, 1))
    current = max(turns, 1)

    changed = False
    first_changed_msg: Optional[int] = None
    first_plain_omission_msg: Optional[int] = None
    out_messages: List[Dict[str, Any]] = []

    def process_blocks(blocks: List[Any], turn: int, in_tool_result: bool) -> Tuple[List[Any], bool, bool]:
        new_blocks: List[Any] = []
        block_changed = False
        plain_omitted = False
        for b_idx, block in enumerate(blocks):
            if not isinstance(block, dict):
                new_blocks.append(block)
                continue
            if block.get("type") == "tool_result" and isinstance(block.get("content"), list):
                sub, sub_changed, sub_plain = process_blocks(block["content"], turn, True)
                if sub_changed:
                    nb = dict(block)
                    nb["content"] = sub
                    new_blocks.append(nb)
                    block_changed = True
                    plain_omitted = plain_omitted or sub_plain
                else:
                    new_blocks.append(block)
                continue
            source = block.get("source") if block.get("type") == "image" else None
            if not isinstance(source, dict) or source.get("type") != "base64" or not isinstance(source.get("data"), str):
                new_blocks.append(block)
                continue
            mime = str(source.get("media_type") or "image/png")
            raw_b64 = source["data"]
            prev = blocks[b_idx - 1] if b_idx > 0 else None
            fetched_of = (
                _fetched_id_from_text(prev["text"])
                if in_tool_result
                and isinstance(prev, dict)
                and prev.get("type") == "text"
                and isinstance(prev.get("text"), str)
                else None
            )
            if fetched_of:
                if turn < current:
                    new_blocks.append({"type": "text", "text": format_fetched_copy_omitted(fetched_of, turn)})
                    block_changed = True
                else:
                    new_blocks.append(block)
                continue
            entry = store.remember(raw_b64, mime, turn)
            if entry is not None and turn < current:
                new_blocks.append({"type": "text", "text": format_placeholder(entry)})
                block_changed = True
                plain_omitted = True
            else:
                new_blocks.append(block)
        return new_blocks, block_changed, plain_omitted

    for msg_idx, msg in enumerate(messages):
        if not isinstance(msg, dict) or msg.get("role") != "user" or not isinstance(msg.get("content"), list):
            out_messages.append(msg)
            continue
        new_content, msg_changed, plain_omitted = process_blocks(msg["content"], msg_turns[msg_idx], False)
        if msg_changed:
            changed = True
            if first_changed_msg is None:
                first_changed_msg = msg_idx
            if plain_omitted and first_plain_omission_msg is None:
                first_plain_omission_msg = msg_idx
            updated = dict(msg)
            updated["content"] = new_content
            out_messages.append(updated)
        else:
            out_messages.append(msg)

    if not changed:
        return None
    # Never alter earlier Anthropic messages when signed thinking blocks follow them.
    if first_changed_msg is not None and _anthropic_has_thinking_after(messages, first_changed_msg):
        return None
    if first_plain_omission_msg is not None:
        target = dict(out_messages[first_plain_omission_msg])
        target["content"] = [{"type": "text", "text": AUTO_NOTE}, *target["content"]]
        out_messages[first_plain_omission_msg] = target
    return out_messages


def rewrite_llm_request(
    request: Dict[str, Any],
    *,
    session_id: str,
    api_mode: str,
    cache_root: Path,
) -> Optional[Dict[str, Any]]:
    """Rewrite an outgoing Hermes api_kwargs payload; returns None when unchanged."""
    if not isinstance(request, dict) or not session_id:
        return None
    if not has_cam_tool(request, api_mode):
        return None

    store = SessionImageStore(cache_root, session_id)
    try:
        if api_mode == "codex_responses" and isinstance(request.get("input"), list):
            rewritten = _rewrite_responses_input(request["input"], store)
            if rewritten is None:
                return None
            next_req = dict(request)
            next_req["input"] = rewritten
            return next_req

        if api_mode == "anthropic_messages" and isinstance(request.get("messages"), list):
            rewritten = _rewrite_anthropic_messages(request["messages"], store)
            if rewritten is None:
                return None
            next_req = dict(request)
            next_req["messages"] = rewritten
            return next_req

        if isinstance(request.get("messages"), list):
            rewritten = _rewrite_chat_messages(request["messages"], store)
            if rewritten is None:
                return None
            next_req = dict(request)
            next_req["messages"] = rewritten
            return next_req
    except ValueError:
        # Damaged session index: fail open and forward the original request intact.
        return None
    return None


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
