"""Review with an Ollama daemon that confirms it has disabled cloud inference."""
from __future__ import annotations

from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import re
import sys

from . import provider_http


def address() -> tuple[str, int]:
    value = os.environ.get("OLLAMA_HOST") or "127.0.0.1:11434"
    # Use a numeric loopback address even when the operator supplied localhost.
    match = re.fullmatch(r"(http://)?(127\.0\.0\.1|localhost|\[::1\])(?::([0-9]{1,5}))?/?", value)
    if match:
        host = "::1" if match[2] == "[::1]" else "127.0.0.1"
        port = int(match[3]) if match[3] else (80 if match[1] else 11434)
        if 0 < port <= 65535:
            return host, port
    raise provider_http.RequestFailure("local_configuration", "Ollama requires a loopback HTTP address.",
                                       "Set OLLAMA_HOST to 127.0.0.1:11434 or another local port.")


def status() -> dict:
    """Describe the local route without starting a daemon or probing the network."""
    try:
        host, port = address()
    except provider_http.RequestFailure:
        return {"provider": "ollama", "address": None, "cloud_disabled": "unchecked"}
    return {"provider": "ollama", "address": f"[::1]:{port}" if host == "::1" else f"{host}:{port}",
            "cloud_disabled": "unchecked"}


def validate_model(model: str | None) -> None:
    if not model or not re.fullmatch(r"[^:\s/]+:[^:\s/]+", model.rsplit("/", 1)[-1]):
        raise ValueError("Select an exact local Ollama --model including its tag")


def request(provider: str, model: str | None, instruction: str, packet: str,
            workspace: Path, timeout: float, output_limit: int, execute) -> dict:
    validate_model(model)
    host, port = address()
    env = {"OLLAMA_HOST": f"[::1]:{port}" if host == "::1" else f"{host}:{port}"}
    body = {"model": model, "stream": False, "truncate": False, "shift": False, "messages": [
        {"role": "system", "content": instruction}, {"role": "user", "content": packet},
    ]}
    return provider_http.run_worker(provider, body, env, workspace, timeout, output_limit, execute)


def worker(provider: str, output_limit: int) -> int:
    host, port = address()
    try:
        with closing(http.client.HTTPConnection(host, port)) as connection:
            connection.request("GET", "/api/status")
            with connection.getresponse() as response:
                limit = 8192
                data = response.read(limit + 1)
                if response.status != 200 or len(data) > limit or response.length:
                    return 4
                state = json.loads(data)
                cloud = state.get("cloud") if isinstance(state, dict) else None
                if not isinstance(cloud, dict) or cloud.get("disabled") is not True:
                    return 4
            connection.request("POST", "/api/chat", body=sys.stdin.buffer.read(),
                               headers={"Content-Type": "application/json"})
            with connection.getresponse() as response:
                return provider_http.emit_response(response, output_limit)
    except (ValueError, RecursionError):
        return 4
    except (http.client.HTTPException, OSError):
        return 1


def failure(provider: str, result: dict) -> provider_http.RequestFailure:
    if result["returncode"] == 4:
        return provider_http.RequestFailure(
            "local_configuration", "The Ollama server did not confirm that cloud inference is disabled.",
            "Start Ollama with OLLAMA_NO_CLOUD=1, then check its /api/status endpoint.",
        )
    if result["returncode"] == 1 and not result["stdout"].strip():
        return provider_http.RequestFailure("request_failed", "Could not reach the local Ollama server.",
                                            "Check OLLAMA_HOST and start the local server before retrying.")
    return provider_http.failure(provider, result)


def review_output(provider: str, raw: str) -> dict:
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get("error") or data.get("done") is not True
            or data.get("done_reason") != "stop"):
        raise ValueError("Expected a completed local Ollama response")
    model = data.get("model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Ollama did not report its model ID")
    message = data.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant" or message.get("tool_calls"):
        raise ValueError("Expected a tool-free assistant message from Ollama")
    review = message.get("content")
    if not isinstance(review, str) or not review.strip():
        raise ValueError("Ollama returned no review text")
    tokens = {"input_tokens": data.get("prompt_eval_count"), "output_tokens": data.get("eval_count")}
    return {"review": review, "observed_models": [model],
            "usage": {k: v for k, v in tokens.items() if type(v) is int and v >= 0}}
