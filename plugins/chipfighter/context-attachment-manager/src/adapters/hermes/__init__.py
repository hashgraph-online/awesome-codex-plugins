"""Context Attachment Manager plugin for Hermes Agent.

Copy (or symlink) this folder to ``$HERMES_HOME/plugins/context-attachment-manager/``
(default ``~/.hermes/plugins/context-attachment-manager/``) and enable it with:
    hermes plugins enable context-attachment-manager

Works in-process across every Hermes provider (OpenAI Chat, OpenAI Responses /
Codex, Anthropic Messages, OpenRouter, custom endpoints) and every Hermes
surface (CLI, TUI, Desktop, Gateway) with zero extra subprocess memory.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

from .offload import fetch_images, rewrite_llm_request

logger = logging.getLogger(__name__)

CAM_VIEW_IMAGE_SCHEMA: Dict[str, Any] = {
    "name": "cam_view_image",
    "description": (
        "Fetch the original image(s) for omitted earlier-turn image placeholders "
        "in this session (shown as \"[Image IMG-xxx omitted ...]\"). Only call this "
        "when you need to inspect pixels that earlier text does not already answer; "
        "fetched copies are included for the current turn only."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": 'One or more image IDs from the placeholders, e.g. ["IMG-001"].',
            }
        },
        "required": ["ids"],
    },
}


def _cache_root() -> Path:
    try:
        from hermes_constants import get_hermes_home

        return Path(get_hermes_home()) / "cache" / "cam"
    except Exception:
        hermes_home = os.environ.get("HERMES_HOME")
        base = Path(hermes_home) if hermes_home else Path.home() / ".hermes"
        return base / "cache" / "cam"


def _effective_session_id(session_id: str, task_id: str) -> str:
    return (session_id or "").strip() or (task_id or "").strip()


def _handle_cam_view_image(args: Dict[str, Any], **kwargs: Any) -> Dict[str, Any] | str:
    ids = args.get("ids") if isinstance(args, dict) else None
    if isinstance(ids, str):
        ids = [ids]
    if not isinstance(ids, list):
        single = args.get("id") if isinstance(args, dict) else None
        ids = [single] if isinstance(single, str) and single.strip() else []
    sid = _effective_session_id(str(kwargs.get("session_id") or ""), str(kwargs.get("task_id") or ""))
    return fetch_images(sid, [str(x) for x in ids], _cache_root())


def _llm_request_middleware(
    *,
    request: Dict[str, Any],
    session_id: str = "",
    task_id: str = "",
    api_mode: str = "chat_completions",
    **_: Any,
) -> Dict[str, Any] | None:
    try:
        sid = _effective_session_id(session_id, task_id)
        updated = rewrite_llm_request(
            request,
            session_id=sid,
            api_mode=api_mode or "chat_completions",
            cache_root=_cache_root(),
        )
        if updated is None:
            return None
        return {"request": updated}
    except Exception as exc:
        logger.debug("context-attachment-manager middleware skipped request: %s", exc)
        return None


def register(ctx: Any) -> None:
    """Hermes plugin entry point."""
    ctx.register_tool(
        name="cam_view_image",
        toolset="context-attachment-manager",
        schema=CAM_VIEW_IMAGE_SCHEMA,
        handler=_handle_cam_view_image,
        description="Fetch omitted earlier-turn images by ID for the current turn.",
        emoji="🖼️",
    )
    ctx.register_middleware("llm_request", _llm_request_middleware)
