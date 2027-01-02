"""One packet, one HTTPS request to an explicitly selected provider."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path
import re
import sys

from .. import CLI_PATH
from .provider_output import optional_object


@dataclass(frozen=True)
class Endpoint:
    credential_env: str
    host: str | None
    path: str


ENDPOINTS = {
    "grok": Endpoint("XAI_API_KEY", "api.x.ai", "/v1/responses"),
    "deepseek": Endpoint("DEEPSEEK_API_KEY", "api.deepseek.com", "/chat/completions"),
    "mistral": Endpoint("MISTRAL_API_KEY", "api.mistral.ai", "/v1/chat/completions"),
    "qwen": Endpoint("DASHSCOPE_API_KEY", None, "/compatible-mode/v1/chat/completions"),
    "kimi": Endpoint("MOONSHOT_API_KEY", "api.moonshot.ai", "/v1/chat/completions"),
    "zai": Endpoint("ZAI_API_KEY", "api.z.ai", "/api/paas/v4/chat/completions"),
}

QWEN_BASE_URL = "DASHSCOPE_BASE_URL"
QWEN_REGIONS = {"cn-beijing", "ap-southeast-1", "us-east-1", "cn-hongkong", "eu-central-1", "ap-northeast-1"}
QWEN_SHARED_HOSTS = {"dashscope.aliyuncs.com", "dashscope-intl.aliyuncs.com", "cn-hongkong.dashscope.aliyuncs.com"}


def qwen_host() -> str | None:
    """Accept only Model Studio workspace and shared pay-as-you-go endpoints."""
    match = re.fullmatch(r"https://([a-z0-9.-]+)/compatible-mode/v1/?", os.environ.get(QWEN_BASE_URL, ""))
    if not match:
        return None
    host = match[1]
    if host in QWEN_SHARED_HOSTS:
        return host
    workspace, _, domain = host.partition(".")
    region, _, suffix = domain.partition(".")
    if (region in QWEN_REGIONS and suffix == "maas.aliyuncs.com" and len(workspace) <= 63
            and re.fullmatch(r"(?:ws|llm)-[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", workspace)):
        return host
    return None


# Load the same manifest-verified package as the public CLI in a deadline-bound child.
WORKER = """import importlib, runpy, sys
entrypoint = runpy.run_path(sys.argv[1], run_name="nicodeen_entrypoint")
package = entrypoint["load_runtime"]()
module = ".review.provider_ollama" if sys.argv[2] == "ollama" else ".review.provider_http"
transport = importlib.import_module(module, package.__name__)
sys.exit(transport.worker(sys.argv[2], int(sys.argv[3])))
"""


class RequestFailure(ValueError):
    def __init__(self, kind: str, message: str, recovery: str):
        super().__init__(message)
        self.kind = kind
        self.recovery = recovery


def status() -> list[dict]:
    rows = []
    for name, endpoint in ENDPOINTS.items():
        row = {"provider": name, "credential_env": endpoint.credential_env,
               "credential_configured": bool(os.environ.get(endpoint.credential_env, "").strip()),
               "authentication": "unchecked"}
        if name == "qwen":
            row.update(endpoint_env=QWEN_BASE_URL, endpoint_configured=qwen_host() is not None)
        rows.append(row)
    return rows


def request_environment(provider: str) -> dict[str, str]:
    """Validate provider settings locally before a request or a retry reservation."""
    endpoint = ENDPOINTS[provider]
    key = os.environ.get(endpoint.credential_env, "").strip()
    if not key:
        raise RequestFailure("authentication", "The selected API credential is missing.",
                             f"Set {endpoint.credential_env} for the selected provider before retrying.")
    if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        raise RequestFailure("authentication", "The selected API credential is malformed.",
                             f"Check the value of {endpoint.credential_env} before retrying.")
    env = {endpoint.credential_env: key}
    if provider == "qwen":
        if qwen_host() is None:
            raise ValueError(f"Set {QWEN_BASE_URL} to the official Model Studio base URL for your workspace and region.")
        env[QWEN_BASE_URL] = os.environ[QWEN_BASE_URL]
    return env


def request(provider: str, model: str | None, instruction: str, packet: str,
            workspace: Path, timeout: float, output_limit: int, execute) -> dict:
    if not model or not model.strip():
        raise ValueError("Select an exact --model for an API review")
    env = request_environment(provider)
    messages = [{"role": "system", "content": instruction}, {"role": "user", "content": packet}]
    body = {"model": model, "stream": False}
    if provider == "grok":
        body.update(input=messages, store=False, tools=[])
    else:
        body["messages"] = messages
    if provider == "qwen":
        body["enable_search"] = False
    return run_worker(provider, body, env, workspace, timeout, output_limit, execute)


def run_worker(provider: str, body: dict, env: dict[str, str], workspace: Path,
               timeout: float, output_limit: int, execute) -> dict:
    # A fresh interpreter needs SystemRoot on Windows; other variables are opt-in.
    child_env = {"SystemRoot": os.environ["SystemRoot"]} if "SystemRoot" in os.environ else {}
    child_env.update(env)
    argv = [sys.executable, "-I", "-S", "-c", WORKER, str(CLI_PATH), provider, str(output_limit)]
    return execute(argv, workspace, prompt=json.dumps(body, ensure_ascii=False), timeout=timeout,
                   output_limit=output_limit, env=child_env, inherit_env=False)


def worker(provider: str, output_limit: int) -> int:
    """Write bounded response bytes on success. Failed requests emit only their HTTP status."""
    endpoint = ENDPOINTS[provider]
    host = endpoint.host or qwen_host()
    if host is None:
        return 1
    headers = {"Authorization": "Bearer " + os.environ[endpoint.credential_env],
               "Content-Type": "application/json"}
    try:
        # Direct TLS to the chosen host. HTTPConnection never follows redirects or retries requests.
        with closing(http.client.HTTPSConnection(host)) as connection:
            connection.request("POST", endpoint.path, body=sys.stdin.buffer.read(), headers=headers)
            with connection.getresponse() as response:
                return emit_response(response, output_limit)
    except (http.client.HTTPException, OSError, ValueError):
        return 1


def emit_response(response: http.client.HTTPResponse, output_limit: int) -> int:
    """Pass complete UTF-8 through to the parent. Error bodies may contain private data."""
    if response.status != 200:
        print(response.status)
        return 1
    body = response.read(output_limit + 1)
    if len(body) > output_limit:
        return 2
    if response.length:
        return 3
    try:
        body.decode("utf-8")
    except UnicodeDecodeError:
        return 3
    sys.stdout.buffer.write(body)
    return 0


def failure(provider: str, result: dict) -> RequestFailure:
    code = result["returncode"]
    if code == 2:
        return RequestFailure("output_limit", "Provider response exceeded the output limit.",
                              "Split the packet to request a shorter complete review.")
    if code == 3:
        return RequestFailure("invalid_output", "Provider response is incomplete or contains invalid UTF-8.",
                              "Check the provider's response format before retrying.")
    status_code = result["stdout"].strip()
    if not result.get("stdout_truncated") and status_code.isascii() and status_code.isdigit() and len(status_code) == 3:
        message = f"Provider returned HTTP {status_code}."
        if provider in ENDPOINTS and status_code in {"401", "403"}:
            return RequestFailure("authentication", message, f"Check {ENDPOINTS[provider].credential_env} and model access.")
    else:
        message = "Provider request failed."
    return RequestFailure("request_failed", message, "Check connectivity, service status and model access before retrying.")


def _grok_text(data: dict, usage: dict) -> str:
    if data.get("status") != "completed" or data.get("incomplete_details"):
        raise ValueError("Expected a completed Grok response")
    counts = optional_object(usage.get("server_side_tool_usage_details"), "server-side tool statistics")
    if usage.get("num_sources_used") or usage.get("num_server_side_tools_used") or any(counts.values()):
        raise ValueError("Packet review attempted tool activity")
    items = data.get("output")
    if not isinstance(items, list):
        raise ValueError("Expected Grok response items")
    text = []
    for item in items:
        if isinstance(item, dict) and item.get("type") == "reasoning":
            continue
        if not isinstance(item, dict) or item.get("type") != "message" or item.get("role") != "assistant":
            raise ValueError("Expected packet-only Grok response messages")
        if item.get("status") != "completed" or not isinstance(item.get("content"), list):
            raise ValueError("Expected a completed Grok response message")
        for part in item["content"]:
            if (not isinstance(part, dict) or part.get("type") != "output_text"
                    or not isinstance(part.get("text"), str) or part.get("annotations")):
                raise ValueError("Expected a text-only Grok response")
            text.append(part["text"])
    return "\n".join(text)


def _chat_text(data: dict) -> str:
    choices = data.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError("Expected one chat completion")
    message = choices[0].get("message")
    if choices[0].get("finish_reason") != "stop" or not isinstance(message, dict) or message.get("role") != "assistant":
        raise ValueError("Expected a completed assistant message")
    if any(message.get(field) for field in ("tool_calls", "function_call", "server_tool_calls", "annotations", "refusal")):
        raise ValueError("Expected a text-only review without tool activity or refusal")
    content = message.get("content")
    # Mistral can return typed thinking and text chunks instead of one string.
    if isinstance(content, list):
        text = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "thinking":
                continue
            if not isinstance(part, dict) or part.get("type") != "text" or not isinstance(part.get("text"), str):
                raise ValueError("Expected text in the chat completion")
            text.append(part["text"])
        return "\n".join(text)
    return content


def review_output(provider: str, raw: str) -> dict:
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Expected a successful API response")
    model = data.get("model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("API response omitted the model identifier")
    usage = optional_object(data.get("usage"), "token usage")
    if provider == "grok":
        review = _grok_text(data, usage)
        input_field, output_field = "input_tokens", "output_tokens"
    else:
        tool_counts = optional_object(usage.get("server_tool_use"), "server-side tool statistics")
        x_tools = optional_object(usage.get("x_tools"), "tool usage")
        if (any(tool_counts.values()) or data.get("web_search")
                or any(optional_object(detail, "tool usage detail").get("count") for detail in x_tools.values())):
            raise ValueError("Packet review attempted tool activity")
        review = _chat_text(data)
        input_field, output_field = "prompt_tokens", "completion_tokens"
    if not isinstance(review, str) or not review.strip():
        raise ValueError("Provider returned no review text")
    credential = os.environ.get(ENDPOINTS[provider].credential_env, "").strip()
    if credential and (credential in review or credential in model):
        raise ValueError("API response echoed its credential")
    details = optional_object(usage.get(input_field + "_details"), "input token details")
    counts = {"input_tokens": usage.get(input_field), "output_tokens": usage.get(output_field),
              "cached_input_tokens": details.get("cached_tokens")}
    return {"review": review, "observed_models": [model],
            "usage": {name: count for name, count in counts.items() if type(count) is int and count >= 0}}
