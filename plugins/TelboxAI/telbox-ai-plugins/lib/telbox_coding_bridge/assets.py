"""Host identity metadata and bot avatar loader.

Each host's chat shows that host's own app icon, so the user can tell the Antigravity,
Claude Code, Codex and Cursor chats apart. The icon identifies the product the chat
belongs to; Telbox's own brand is the Telbox logo."""

from __future__ import annotations

import base64
import hashlib
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HostBrand:
    key: str
    default_bot_name: str
    description: str
    avatar_color: str
    rgb: tuple[int, int, int]
    icon_filename: str


HOST_BRANDS: dict[str, HostBrand] = {
    "antigravity": HostBrand(
        key="antigravity",
        default_bot_name="Antigravity",
        description="Google DeepMind Antigravity coding agent: milestone check-ins and approvals.",
        avatar_color="#4285F4",
        rgb=(66, 133, 244),
        icon_filename="antigravity.png",
    ),
    "claude": HostBrand(
        key="claude",
        default_bot_name="Claude Code",
        description="Claude Code agent: milestone updates, walkie steering, and command approvals.",
        avatar_color="#D97757",
        rgb=(217, 119, 87),
        icon_filename="claude.png",
    ),
    "codex": HostBrand(
        key="codex",
        default_bot_name="Codex",
        description="OpenAI Codex coding agent: milestone check-ins, walkie briefings, and approvals.",
        avatar_color="#4F46E5",
        rgb=(79, 70, 229),
        icon_filename="codex.png",
    ),
    "cursor": HostBrand(
        key="cursor",
        default_bot_name="Cursor",
        description="Cursor coding agent: milestone updates and out-of-band phone approvals.",
        avatar_color="#18181B",
        rgb=(24, 24, 27),
        icon_filename="cursor.png",
    ),
    "generic": HostBrand(
        key="generic",
        default_bot_name="Telbox Dev Agent",
        description="Coding assistant connected via Telbox Coding Bridge.",
        avatar_color="#1E86FF",
        rgb=(30, 134, 255),
        icon_filename="telbox.png",
    ),
}


def resolve_host_brand(host: str | None) -> HostBrand:
    if not host:
        return HOST_BRANDS["generic"]
    norm = host.strip().lower()
    if norm in ("agy", "antigravity", "gemini"):
        return HOST_BRANDS["antigravity"]
    if norm in ("claude", "claude-code", "claudecode"):
        return HOST_BRANDS["claude"]
    if norm in ("codex", "openai-codex"):
        return HOST_BRANDS["codex"]
    if norm in ("cursor",):
        return HOST_BRANDS["cursor"]
    return HOST_BRANDS["generic"]


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def render_bot_avatar_png(rgb: tuple[int, int, int], size: int = 64) -> bytes:
    """Fallback PNG renderer used only if a bundled icon file is missing."""
    r_bg, g_bg, b_bg = rgb
    center = (size - 1) / 2.0
    radius = size * 0.44
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        dy = y - center
        for x in range(size):
            dx = x - center
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > radius + 1.0:
                rows.extend((0, 0, 0, 0))
                continue
            alpha = 255 if dist <= radius else max(0, min(255, int((radius + 1.0 - dist) * 255)))
            rows.extend((r_bg, g_bg, b_bg, alpha))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    compressed = zlib.compress(bytes(rows), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def load_brand_avatar_bytes(brand: HostBrand) -> bytes:
    """Load the bundled app icon PNG for ``brand``."""
    icon_path = Path(__file__).resolve().parent / "icons" / brand.icon_filename
    if icon_path.is_file():
        data = icon_path.read_bytes()
        if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) <= 256 * 1024:
            return data
    return render_bot_avatar_png(brand.rgb)


def avatar_sha256_short(brand: HostBrand) -> str:
    return hashlib.sha256(load_brand_avatar_bytes(brand)).hexdigest()[:16]


def avatar_image_payload(brand: HostBrand) -> dict[str, str]:
    png = load_brand_avatar_bytes(brand)
    return {
        "mime_type": "image/png",
        "data_base64": base64.b64encode(png).decode("ascii"),
    }
