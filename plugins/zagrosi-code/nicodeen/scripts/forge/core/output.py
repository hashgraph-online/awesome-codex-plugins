"""Print a command's result: JSON for agents, readable text for people with --pretty."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any

from . import session as _session


def error_fields(exc: Exception) -> dict[str, str]:
    """The failure message, plus its stable code when the error defines one."""
    code = getattr(exc, "code", None)
    return {"error": str(exc), **({"error_code": code} if isinstance(code, str) else {})}


def print_pretty(value: str) -> None:
    """Keep readable output usable on redirected streams with a legacy encoding."""
    try:
        print(value)
    except UnicodeEncodeError:
        encoding = getattr(sys.stdout, "encoding", None) or "ascii"
        plain = value.replace(" → ", " -> ").replace(" · ", " | ").replace(" — ", " - ")
        print(plain.encode(encoding, errors="backslashreplace").decode(encoding))


def print_json(payload: dict[str, Any], exit_code: int = 0,
               text: Callable[[dict[str, Any]], list[str]] | None = None) -> int:
    """Print JSON, or text with --pretty: `text` renders a payload `format_pretty` does not know."""
    streams = _session._GATE_STREAMS.get()
    context = _session._CLI_CONTEXT.get()
    pretty = context["pretty"] if context is not None else _session.PRETTY_OUTPUT
    view = (context or {}).get("agent_view")
    flights = [payload, payload.get("preflight"), payload.get("postflight")]
    if pretty:
        flights.append(payload.get("admission"))
    if (streams is None and not (context or {}).get("full_output")
            and any(isinstance(item, dict) and item.get("success") is False and "gates" in item for item in flights)):
        from .diagnostics import failure_summary

        payload = failure_summary(payload, pretty=pretty)
    elif streams is None and view is not None and payload.get("success") is True:
        from .agent_view import agent_view

        payload = agent_view(payload, repeat_packet=view["repeat_packet"])
    if streams is None and pretty and text:
        print_pretty("\n".join(text(payload)))
    elif streams is None and pretty:
        from .readable import format_pretty

        print_pretty(format_pretty(payload))
    else:
        print(json.dumps(payload, sort_keys=True, separators=(",", ":")), file=streams[0] if streams else None)
    return exit_code
