"""Exercise the public local reviewer against a loopback Ollama-compatible server."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from forge_test_helpers import ROOT


@pytest.fixture
def daemon():
    calls = []
    answer = {"status": {"cloud": {"disabled": True}}, "chat": {
        "model": "fixture:local", "message": {"role": "assistant", "content": "No findings."},
        "done": True, "done_reason": "stop", "prompt_eval_count": 10, "eval_count": 3,
    }}

    class Handler(BaseHTTPRequestHandler):
        def respond(self, value):
            raw = json.dumps(value).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            calls.append((self.path, None))
            self.respond(answer["status"])

        def do_POST(self):
            calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            assert self.headers.get("Authorization") is None
            self.respond(answer["chat"])

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .02}, daemon=True)
        thread.start()
        try:
            yield f"127.0.0.1:{server.server_port}", answer, calls
        finally:
            server.shutdown()
            thread.join()


def review(tmp_path, address, *args):
    packet = tmp_path / "packet.md"
    report = tmp_path / "review.json"
    packet.write_text("Check the empty case.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/zagrosi_skills.py"), "provider-review",
         "--provider", "ollama", "--input", str(packet), "--output", str(report), *args],
        env={**os.environ, "OLLAMA_HOST": address}, capture_output=True, text=True,
    )
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["success"] is (result.returncode == 0)
    return payload


def test_local_review_checks_server_before_sending_packet(tmp_path, daemon):
    address, _, calls = daemon
    report = review(tmp_path, address, "--model", "fixture:local")
    assert report["success"] and report["transport"] == "local"
    assert [call[0] for call in calls] == ["/api/status", "/api/chat"]
    request = calls[1][1]
    assert request["model"] == "fixture:local" and request["stream"] is False
    assert request["truncate"] is False and request["shift"] is False
    assert not request.get("tools") and request["messages"][1]["content"] == "Check the empty case."
    assert report["observed_models"] == ["fixture:local"] and report["review"] == "No findings."
    assert report["usage"] == {"input_tokens": 10, "output_tokens": 3}


@pytest.mark.parametrize("state", [{"cloud": {"disabled": False}}, {}, {"cloud": {"disabled": 1}}])
def test_cloud_enabled_or_unknown_never_receives_packet(tmp_path, daemon, state):
    address, answer, calls = daemon
    answer["status"] = state
    assert review(tmp_path, address, "--model", "fixture:local")["failure_kind"] == "local_configuration"
    assert calls == [("/api/status", None)]


@pytest.mark.parametrize("address", ["https://ollama.com", "example.org:11434", "http://user:secret@127.0.0.1", "127.0.0.1:80000", "http://localhost:11434/api"])
def test_external_or_ambiguous_address_fails_locally(tmp_path, address):
    report = review(tmp_path, address, "--model", "fixture:local")
    assert report["failure_kind"] == "local_configuration"
    assert "secret" not in json.dumps(report)


@pytest.mark.parametrize("change,kind", [
    ({"model": "routed"}, "model_mismatch"),
    ({"done": False}, "invalid_output"),
    ({"done_reason": "length"}, "invalid_output"),
    ({"message": {"role": "assistant", "content": "partial", "tool_calls": [{}]}}, "invalid_output"),
])
def test_partial_tool_using_and_wrong_model_results_fail(tmp_path, daemon, change, kind):
    address, answer, _ = daemon
    answer["chat"].update(change)
    assert review(tmp_path, address, "--model", "fixture:local")["failure_kind"] == kind


@pytest.mark.parametrize("model", ["untagged", "registry.example:8000/team/model", "model:", ":tag"])
def test_ollama_requires_explicit_tag_before_contacting_server(tmp_path, daemon, model):
    address, _, calls = daemon
    assert review(tmp_path, address, "--model", model)["failure_kind"] == "invalid_request"
    assert not calls
