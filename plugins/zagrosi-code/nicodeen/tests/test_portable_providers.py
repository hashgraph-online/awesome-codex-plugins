"""Packet reviewer contracts for direct provider APIs, exercised without remote calls."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys
import threading

import pytest

from forge_test_helpers import load_zagrosi_module


VENDORS = {
    "grok": ("XAI_API_KEY", "api.x.ai", "/v1/responses"),
    "deepseek": ("DEEPSEEK_API_KEY", "api.deepseek.com", "/chat/completions"),
    "mistral": ("MISTRAL_API_KEY", "api.mistral.ai", "/v1/chat/completions"),
    "qwen": ("DASHSCOPE_API_KEY", "llm-fixture.ap-southeast-1.maas.aliyuncs.com", "/compatible-mode/v1/chat/completions"),
    "kimi": ("MOONSHOT_API_KEY", "api.moonshot.ai", "/v1/chat/completions"),
    "zai": ("ZAI_API_KEY", "api.z.ai", "/api/paas/v4/chat/completions"),
}


def completion(provider, *, model="exact", review="Check the caller."):
    if provider == "grok":
        return {"model": model, "status": "completed", "output": [
            {"type": "reasoning", "encrypted_content": "private trace"},
            {"type": "message", "role": "assistant", "status": "completed",
             "content": [{"type": "output_text", "text": review}]}],
            "usage": {"input_tokens": 10, "output_tokens": 4}}
    return {"model": model, "choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "content": review, "reasoning_content": "private trace"}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 4}}


@pytest.fixture
def forge():
    return load_zagrosi_module()


def test_status_lists_key_presence_offline(forge, monkeypatch, capsys):
    for key, _, _ in VENDORS.values():
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("XAI_API_KEY", "private-token")
    monkeypatch.delenv("DASHSCOPE_BASE_URL", raising=False)
    monkeypatch.setattr(forge.providers, "execute", lambda *a, **k: pytest.fail("Unexpected request"))
    assert forge.entrypoint.main(["provider-status"]) == 0
    raw = capsys.readouterr().out
    assert "private-token" not in raw
    status = json.loads(raw)
    native = status["providers"]
    assert [row["provider"] for row in native] == ["codex", "claude", "gemini", "antigravity"]
    antigravity = native[-1]
    assert antigravity["login_argv"] == ["agy"]
    assert antigravity["authentication"] == "unchecked"
    reviewers = {row["provider"]: row for row in status["api_reviewers"]}
    assert reviewers["qwen"]["endpoint_env"] == "DASHSCOPE_BASE_URL"
    assert reviewers["qwen"]["endpoint_configured"] is False
    for provider, (key, _, _) in VENDORS.items():
        assert reviewers[provider]["credential_configured"] is (provider == "grok")
        assert reviewers[provider]["credential_env"] == key
        assert reviewers[provider]["authentication"] == "unchecked"


@pytest.fixture
def review(forge, tmp_path, capsys):
    source, destination = tmp_path / "packet.md", tmp_path / "report.json"
    source.write_text("Review only this packet. £", encoding="utf-8")

    def run(provider, *args):
        code = forge.entrypoint.main(["provider-review", "--provider", provider,
                                    "--input", str(source), "--output", str(destination), *args])
        output = capsys.readouterr().out
        raw = destination.read_text(encoding="utf-8")
        assert "private-token" not in output + raw
        return code, json.loads(raw)

    return run


@pytest.fixture
def service(forge, monkeypatch):
    """Run the real child against loopback by replacing only its TLS connection in test code."""
    requests = []
    reply = {"status": 200, "body": b""}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            data = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append((self.path, self.headers, json.loads(data)))
            self.send_response(reply["status"])
            self.send_header("Location", "/unexpected-redirect")
            self.send_header("Content-Length", str(reply.get("length", len(reply["body"]))))
            self.end_headers()
            self.wfile.write(reply["body"])

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
    thread.start()
    execute = forge.providers.execute

    def loopback(argv, workspace, **kwargs):
        assert "private-token" not in str(argv) and "Review only this packet" not in str(argv)
        assert not kwargs["inherit_env"] and "OTHER_SECRET" not in kwargs["env"]
        assert set(kwargs["env"]) & {item[0] for item in VENDORS.values()} == {VENDORS[reply["provider"]][0]}
        host = reply.get("host", VENDORS[reply["provider"]][1])
        hook = ("import http.client\n"
                "def local_connection(host, *args, **kwargs):\n"
                f"    assert host == {host!r}\n"
                f"    return http.client.HTTPConnection('127.0.0.1', {server.server_port}, **kwargs)\n"
                "http.client.HTTPSConnection = local_connection\n")
        argv = list(argv)
        argv[argv.index("-c") + 1] = hook + argv[argv.index("-c") + 1]
        return execute(argv, workspace, **kwargs)

    monkeypatch.setattr(forge.providers, "execute", loopback)
    monkeypatch.setenv("OTHER_SECRET", "unrelated credential")
    monkeypatch.setenv("DASHSCOPE_BASE_URL", f"https://{VENDORS['qwen'][1]}/compatible-mode/v1")
    for key, _, _ in VENDORS.values():
        monkeypatch.setenv(key, "private-token")
    try:
        yield reply, requests
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.mark.parametrize("provider", list(VENDORS))
def test_one_request_preserves_model_and_review_only(provider, service, review, monkeypatch):
    reply, requests = service
    reply.update(provider=provider, body=json.dumps(completion(provider)).encode())
    monkeypatch.setenv("OPENAI_BASE_URL", "https://unexpected.invalid")
    code, report = review(provider, "--model", "exact")
    assert code == 0, report
    assert len(requests) == 1
    path, headers, body = requests[0]
    assert path == VENDORS[provider][2]
    assert headers["Authorization"] == "Bearer private-token"
    assert report["transport"] == "api"
    assert body["model"] == "exact" and not body.get("tools") and not body.get("stream")
    messages = body["input"] if provider == "grok" else body["messages"]
    assert [item["role"] for item in messages] == ["system", "user"]
    assert messages[1]["content"] == "Review only this packet. £"
    if provider == "grok":
        assert body["store"] is False
    if provider == "qwen":
        assert body["enable_search"] is False
    assert report["review"] == "Check the caller." and "private trace" not in json.dumps(report)
    assert report["model_identity"] == "reported" and report["observed_models"] == ["exact"]
    assert report["usage"]["input_tokens"] == 10 and report["usage"]["output_tokens"] == 4


def test_api_reviewer_requires_model_and_key_before_start(monkeypatch, forge, review):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.setattr(forge.providers, "execute", lambda *a, **k: pytest.fail("Unexpected request"))
    code, report = review("grok")
    assert code == 1 and "--model" in report["error"]
    code, report = review("grok", "--model", "exact")
    assert code == 1 and report["failure_kind"] == "authentication"
    assert "XAI_API_KEY" in report["recovery"]


@pytest.mark.parametrize("status,kind", [(401, "authentication"), (307, "request_failed"),
                                          (429, "request_failed"), (400, "request_failed")])
def test_api_errors_never_forward_error_body_or_retry(service, review, status, kind):
    reply, requests = service
    reply.update(provider="mistral", status=status, body=b'{"error":"private-token and private packet"}')
    code, report = review("mistral", "--model", "exact")
    assert code == 1 and report["failure_kind"] == kind
    assert str(status) in report["error"]
    assert len(requests) == 1 and "private packet" not in json.dumps(report)


def test_explicit_custom_grok_adapter_retains_its_contract(review, tmp_path, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    adapter = tmp_path / "adapter.json"
    program = "import json,sys; print(json.dumps(dict(success=True,model=sys.argv[1],review='custom')))"
    adapter.write_text(json.dumps({"argv": [sys.executable, "-c", program, "{model}"]}))
    code, report = review("grok", "--adapter", str(adapter), "--model", "exact")
    assert code == 0 and report["review"] == "custom" and report["transport"] == "adapter"


@pytest.mark.parametrize("provider,change,kind", [
    ("grok", {"status": "incomplete"}, "invalid_output"),
    ("grok", {"output": [{"type": "web_search_call"}]}, "invalid_output"),
    ("grok", {"usage": {"num_server_side_tools_used": 1}}, "invalid_output"),
    ("mistral", {"choices": [{"finish_reason": "length", "message": {"content": "partial"}}]}, "invalid_output"),
    ("deepseek", {"choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "server_tool_calls": [{"name": "search"}], "content": "partial"}}]}, "invalid_output"),
    ("mistral", {"model": None}, "invalid_output"),
    ("qwen", {"usage": {"x_tools": {"search": {"count": 1}}}}, "invalid_output"),
    ("zai", {"web_search": [{"title": "remote search result"}]}, "invalid_output"),
    ("kimi", {"choices": [{"finish_reason": "tool_calls", "message": {
        "role": "assistant", "tool_calls": [{"id": "search"}], "content": "partial"}}]}, "invalid_output"),
    ("deepseek", {"usage": {"server_tool_use": {"tool_fetch": 1}}}, "invalid_output"),
    ("deepseek", {"model": "routed"}, "model_mismatch"),
    ("grok", {"model": "routed"}, "model_mismatch"),
])
def test_incomplete_tool_using_and_wrong_model_reviews_fail(service, review, provider, change, kind):
    reply, requests = service
    reply.update(provider=provider, body=json.dumps(completion(provider) | change).encode())
    code, report = review(provider, "--model", "exact")
    assert code == 1 and report["failure_kind"] == kind
    assert len(requests) == 1


def test_http_body_limit_or_invalid_bytes_fail_closed(service, review, forge):
    reply, _ = service
    reply.update(provider="mistral", body=b"x" * (forge.providers.OUTPUT_LIMIT + 1))
    assert review("mistral", "--model", "exact")[1]["failure_kind"] == "output_limit"
    reply["body"] = json.dumps(completion("mistral")).encode().replace(b"caller", b"cal\xffler")
    assert review("mistral", "--model", "exact")[1]["failure_kind"] == "invalid_output"


def test_truncated_http_body_cannot_supply_review_even_if_prefix_is_json(service, review):
    reply, _ = service
    raw = json.dumps(completion("deepseek")).encode()
    reply.update(provider="deepseek", body=raw, length=len(raw) + 20)
    code, report = review("deepseek", "--model", "exact")
    assert code == 1 and report["failure_kind"] == "invalid_output"


def test_reflected_credential_never_enters_report(service, review):
    reply, _ = service
    reply.update(provider="grok", body=json.dumps(completion("grok", review="Found private-token")).encode())
    code, report = review("grok", "--model", "exact")
    assert code == 1 and report["failure_kind"] == "invalid_output"


def test_request_deadline_includes_worker_startup(service, review):
    reply, _ = service
    reply.update(provider="grok", body=json.dumps(completion("grok")).encode())
    code, report = review("grok", "--model", "exact", "--timeout", "0.001")
    assert code == 1 and report["failure_kind"] == "timeout" and report["timed_out"]


@pytest.mark.parametrize("host", [
    "ws-sample.cn-beijing.maas.aliyuncs.com", "llm-sample.ap-southeast-1.maas.aliyuncs.com",
    "ws-sample.us-east-1.maas.aliyuncs.com", "llm-sample.cn-hongkong.maas.aliyuncs.com",
    "ws-sample.eu-central-1.maas.aliyuncs.com", "llm-sample.ap-northeast-1.maas.aliyuncs.com",
    "dashscope.aliyuncs.com", "dashscope-intl.aliyuncs.com", "cn-hongkong.dashscope.aliyuncs.com",
])
def test_qwen_uses_the_selected_official_endpoint(service, review, monkeypatch, host):
    reply, requests = service
    reply.update(provider="qwen", host=host, body=json.dumps(completion("qwen")).encode())
    monkeypatch.setenv("DASHSCOPE_BASE_URL", f"https://{host}/compatible-mode/v1/")
    code, report = review("qwen", "--model", "exact")
    assert code == 0, report
    assert len(requests) == 1 and requests[0][0] == "/compatible-mode/v1/chat/completions"


@pytest.mark.parametrize("base_url", [
    "", "http://dashscope.aliyuncs.com/compatible-mode/v1",
    "https://llm-fixture.eu-west-3.maas.aliyuncs.com/compatible-mode/v1",
    "https://llm-fixture.eu-central-1.maas.aliyuncs.com.example.net/compatible-mode/v1",
    "https://dashscope-intl.aliyuncs.com@unexpected.invalid/compatible-mode/v1",
    "https://dashscope.aliyuncs.com:1234/compatible-mode/v1",
    "https://llm-.eu-central-1.maas.aliyuncs.com/compatible-mode/v1",
    "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1",
    "https://dashscope.aliyuncs.com/compatible-mode/v1?key=private-token",
])
def test_qwen_refuses_missing_or_unrecognised_endpoint_before_request(forge, monkeypatch, review, base_url):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "private-token")
    monkeypatch.setenv("DASHSCOPE_BASE_URL", base_url)
    monkeypatch.setattr(forge.providers, "execute", lambda *a, **kw: pytest.fail("Unexpected external request"))
    code, report = review("qwen", "--model", "exact")
    assert code == 1 and "DASHSCOPE_BASE_URL" in report["error"]
    assert report["failure_kind"] == "invalid_request"
