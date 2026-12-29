"""Read the marked comment blocks in a plan's Markdown: its metadata, numbered manifests and project configuration."""

from __future__ import annotations

import json
import re
from typing import Any

from . import policy as _policy

CONFIG_RE = re.compile(r"^[a-z][a-z0-9_]*:\s*.+$")

_META_STARTS = tuple(start for start, _ in (*_policy.META_BLOCKS, _policy.LEGACY_META_BLOCK))
_META_OPENER = re.compile(r"<!--\s*(?:" + "|".join(_META_STARTS) + r")\b")


def meta_block(text: str) -> str | None:
    """The plan metadata block; the current name wins over the Forge-era one (DEC-003)."""
    return next((raw for start, end in _policy.META_BLOCKS if (raw := extract_block(text, start, end)) is not None), None)


def has_meta_marker(text: str) -> bool:
    return any(start in text for start in _META_STARTS)


def opens_meta_block(line: str) -> bool:
    """A line opening any family's metadata comment (DEC-003)."""
    return _META_OPENER.match(line) is not None


def parse_forge_meta(text: str) -> tuple[dict[str, Any] | None, list[str]]:
    raw = meta_block(text)
    if raw is None:
        raw = extract_block(text, *_policy.LEGACY_META_BLOCK)
    marker = _policy.META_BLOCKS[0][0]
    if raw is None:
        return None, [f"Missing {marker} block"]
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, [f"Invalid {marker} JSON: {exc}"]
    if not isinstance(payload, dict):
        return None, [f"{marker} must contain a JSON object"]
    return payload, []


def extract_block(text: str, start: str, end: str) -> str | None:
    pattern = re.compile(rf"<!--\s*{re.escape(start)}\s*\n(.*?)\n{re.escape(end)}\s*-->", re.S)
    match = pattern.search(text)
    if not match:
        return None
    return match.group(1).strip()


def parse_numbered_manifest(text: str, block: str, item_re: re.Pattern[str], prefix: str = "") -> tuple[list[str], list[str]]:
    raw = extract_block(text, block, "END_MANIFEST")
    if raw is None:
        return [], [f"Missing {block} block"]

    items: list[str] = []
    errors: list[str] = []
    for line_no, raw_line in enumerate(raw.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if not item_re.match(line):
            errors.append(f"Line {line_no}: invalid item {line!r}")
            continue
        items.append(line)

    expected = 1
    for item in items:
        number_part = item.removeprefix(prefix).split("-", 1)[0]
        actual = int(number_part)
        if actual != expected:
            errors.append(f"Expected {expected:02d}, got {actual:02d} in {item}")
        expected += 1

    if not items and not errors:
        errors.append(f"{block} block is empty")
    return items, errors


def parse_project_config(text: str) -> tuple[dict[str, str], list[str]]:
    raw = extract_block(text, "PROJECT_CONFIG", "END_PROJECT_CONFIG")
    if raw is None:
        return {}, ["Missing PROJECT_CONFIG block"]

    config: dict[str, str] = {}
    errors: list[str] = []
    for line_no, raw_line in enumerate(raw.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if not CONFIG_RE.match(line):
            errors.append(f"Line {line_no}: invalid config entry {line!r}")
            continue
        key, value = line.split(":", 1)
        config[key.strip()] = value.strip()

    for key in ("runtime", "test_command"):
        if key not in config:
            errors.append(f"PROJECT_CONFIG missing required field: {key}")
    return config, errors
