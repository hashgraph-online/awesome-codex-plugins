"""Read what a provider's own command line printed as one review, never as an approval."""
from __future__ import annotations

import json
import re

from . import provider_antigravity

ERROR_LIMIT = 300


def optional_object(value, label: str) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"Invalid {label}")
    return value


def json_lines(raw: str) -> list:
    return [json.loads(line) for line in re.split(r"[\n\r\v\f\x1c-\x1e]", raw) if line.strip()]


def api_message(message: str) -> str:
    """Codex embeds the API error body as JSON text; prefer its message."""
    try:
        body = json.loads(message)
    except ValueError:
        return message
    error = body.get("error") if isinstance(body, dict) else None
    nested = error.get("message") if isinstance(error, dict) else None
    return nested if isinstance(nested, str) and nested.strip() else message


def provider_error(provider: str, raw: str) -> str | None:
    """Return the provider's own error report from a failed request's complete stdout."""
    try:
        if provider == "antigravity":
            messages = [provider_antigravity.error(json_lines(raw))]
        elif provider == "codex":
            # Earlier error events can be retry notices; the failed turn, then the last error, is final.
            failed, errors = [], []
            for event in json_lines(raw):
                if not isinstance(event, dict):
                    continue
                error = event.get("error")
                if event.get("type") == "turn.failed" and isinstance(error, dict):
                    failed.append(error.get("message"))
                elif event.get("type") == "error":
                    errors.append(event.get("message"))
            messages = [*failed, *reversed(errors)]
        else:
            data = json.loads(raw)
            if not isinstance(data, dict):
                return None
            error = data.get("error")
            messages = [data.get("result") if data.get("is_error") is True else None,
                        error.get("message") if isinstance(error, dict) else error]
    except (ValueError, RecursionError):
        return None
    message = next((item for item in messages if isinstance(item, str) and item.strip()), None)
    if message is None:
        return None
    text = "".join(character for character in api_message(message) if character.isprintable()).strip()
    return text[:ERROR_LIMIT] or None


def codex_output(raw: str) -> dict:
    events = json_lines(raw)
    if not events or any(not isinstance(event, dict) for event in events):
        raise ValueError("Expected Codex JSON event objects")
    if any(event.get("type") in {"error", "turn.failed"} for event in events):
        raise ValueError("Codex reported a failed turn")
    completed = [event for event in events if event.get("type") == "turn.completed"]
    if len(completed) != 1:
        raise ValueError("Expected one completed Codex turn")
    pending, finished, text = {}, set(), []
    started = ended = seen_item = False
    for event in events:
        kind, item = event.get("type"), event.get("item")
        if isinstance(item, dict) and item.get("type") not in {"agent_message", "reasoning"}:
            raise ValueError("Packet review attempted tool activity")
        if kind == "turn.started":
            if started or ended or seen_item:
                raise ValueError("Invalid Codex turn lifecycle")
            started = True
        elif kind == "turn.completed":
            if pending:
                raise ValueError("Codex returned unfinished review items")
            ended = True
        elif kind in {"item.started", "item.updated", "item.completed"}:
            if ended or not isinstance(item, dict):
                raise ValueError("Invalid Codex item lifecycle")
            seen_item = True
            identity = item.get("id")
            if identity is not None and (not isinstance(identity, str) or not identity or identity in finished):
                raise ValueError("Invalid Codex item identity")
            if identity in pending and pending[identity] != item["type"]:
                raise ValueError("Codex item type changed during review")
            if kind != "item.completed":
                if identity is None or (kind == "item.started" and identity in pending):
                    raise ValueError("Invalid Codex item lifecycle")
                pending[identity] = item["type"]
            else:
                if identity is not None:
                    pending.pop(identity, None)
                    finished.add(identity)
                if item.get("type") == "agent_message":
                    if not isinstance(item.get("text"), str):
                        raise ValueError("Invalid completed Codex review text")
                    text.append(item["text"])
    models = list(dict.fromkeys(event["model"] for event in events if isinstance(event.get("model"), str)))
    session = next((event.get("thread_id") for event in events if event.get("type") == "thread.started"), None)
    return {"review": "\n\n".join(text), "observed_models": models, "usage": completed[0].get("usage"),
            **({"native_session_id": session} if isinstance(session, str) and session else {})}


def review_output(provider: str, raw: str, requested_model: str | None = None) -> dict:
    if provider == "antigravity":
        result = provider_antigravity.review(json_lines(raw), requested_model)
    elif provider == "codex":
        result = codex_output(raw)
    else:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")
        if data.get("error") or data.get("is_error") or data.get("success") is False:
            raise ValueError("Provider reported an unsuccessful request")
        if provider == "claude":
            if data.get("type") != "result" or data.get("subtype") != "success":
                raise ValueError("Expected a successful Claude result")
            if data.get("permission_denials"):
                raise ValueError("Packet review attempted denied tool activity")
            models = optional_object(data.get("modelUsage"), "Claude model usage")
            result = {"review": data.get("result"),
                      "observed_models": list(models),
                      "usage": data.get("usage"), "cost_usd": data.get("total_cost_usd"),
                      **({"native_session_id": data["session_id"]} if isinstance(data.get("session_id"), str) else {}),
                      **({"modelUsage": models} if models else {})}
        elif provider == "gemini":
            stats = optional_object(data.get("stats"), "Gemini statistics")
            tool_stats = optional_object(stats.get("tools"), "Gemini tool statistics")
            calls = tool_stats.get("totalCalls")
            if calls is not None and type(calls) not in {int, float}:
                raise ValueError("Invalid Gemini tool call count")
            if calls:
                raise ValueError("Packet review attempted tool activity")
            models = optional_object(stats.get("models"), "Gemini model statistics")
            result = {"review": data.get("response"),
                      "observed_models": list(models), "usage": stats}
        else:
            if data.get("success") is not True:
                raise ValueError("Adapter must report success explicitly")
            if data.get("tool_calls"):
                raise ValueError("Packet review attempted tool activity")
            model = data.get("model")
            result = {"review": data.get("review"), "observed_models": [model] if isinstance(model, str) else [],
                      "usage": data.get("usage"), "cost_usd": data.get("cost_usd")}
    if not isinstance(result["review"], str) or not result["review"].strip():
        raise ValueError("Provider returned no review text")
    return result
