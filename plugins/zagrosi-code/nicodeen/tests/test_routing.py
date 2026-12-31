"""A planned delegation, a provider request and an observed result are different things."""
import json
import sys

import pytest
from forge_test_helpers import load_zagrosi_module, run_cmd
from test_project_commands import link_to_itself


@pytest.fixture
def runtime():
    return load_zagrosi_module()


@pytest.fixture
def policy(tmp_path):
    path = tmp_path / "choices.json"
    path.write_text(json.dumps({"tiers": {
        tier: {"model": model} for tier, model in
        [("fast", "small"), ("mid", "medium"), ("capable", "large")]
    }}))
    return path


@pytest.fixture
def route(runtime, capsys, policy):
    def invoke(*args, ok=True):
        code = runtime.entrypoint.main(["route-model", "--policy", str(policy), *map(str, args)])
        result = json.loads(capsys.readouterr().out)
        assert code == (0 if ok else 1), result
        assert result["success"] is ok
        return result

    return invoke


def test_lookup_and_high_risk_override_on_real_cli(policy):
    options = ["route-model", "--policy", str(policy), "--role"]
    lookup = run_cmd(*options, "lookup", "--preference", "speed")
    assert lookup["tier"] == "fast" and lookup["selected_model"] == "small"
    assert lookup["state"] == "selected" and lookup["observed_models"] == []
    assert lookup["cost_source"] == "unknown" and lookup["input_tokens"] is None
    risky = run_cmd(*options, "section-review", "--risk", "high", "--preference", "cost")
    assert risky["tier"] == "capable" and risky["selected_model"] == "large"
    assert "high risk" in risky["reason"]


@pytest.mark.parametrize("role,args,expected", [
    ("section-review", [], "medium"),
    ("whole-review", ["--preference", "cost"], "large"),
    ("debug", ["--preference", "speed"], "large"),
    ("test-author", [], "large"),
    ("section-review", ["--preference", "quality"], "large"),
    ("lookup", ["--complexity", "medium"], "medium"),
    ("lookup", ["--complexity", "medium", "--preference", "speed"], "small"),
    ("research", ["--complexity", "high", "--preference", "cost"], "large"),
    ("research", ["--risk", "medium", "--preference", "cost"], "medium"),
    ("writer", [], "host default"),
])
def test_tier_preferences_respect_capability_floors(route, role, args, expected):
    result = route("--role", role, *args)
    assert result["selected_model"] == expected
    assert result["state"] == "selected"


def test_an_input_that_loops_does_not_hide_why_a_route_is_blocked(route, tmp_path):
    link_to_itself(tmp_path / "loop")
    blocked = route("--role", "lookup", "--input", tmp_path / "loop", "--output", tmp_path / "route.json", ok=False)
    assert "require a named provider" in blocked["error"]


def test_policy_overrides_and_exact_cli_choice_take_priority(route, policy):
    policy.write_text(json.dumps({"preference": "quality", "roles": {
        "lookup": {"provider": "host", "model": "research-a"}
    }}))
    configured = route("--role", "lookup")
    assert configured["selected_model"] == "research-a" and configured["preference"] == "quality"
    override = route("--role", "lookup", "--model", "exact", "--available-model", "exact")
    assert override["selected_model"] == "exact" and "explicit" in override["reason"]
    rejected = route("--role", "lookup", "--model", "exact", "--available-model", "other", ok=False)
    assert rejected["state"] == "blocked" and "unavailable" in rejected["error"]


@pytest.mark.parametrize("bad", [
    {"prefer": "speed"}, {"tiers": {"fast": {"provider": "host"}}},
    {"roles": {"review": {"model": "x"}}}, {"preference": ["cost"]},
    {"tiers": {"mid": {"model": "x", "allow": True}}}, {"tiers": {"mid": {"model": "--help"}}},
])
def test_malformed_policy_cannot_silently_change_route(route, policy, bad):
    policy.write_text(json.dumps(bad))
    assert route("--role", "lookup", ok=False)["state"] == "blocked"


def test_retry_requires_failed_task_and_explicit_consent_then_stops(route, tmp_path):
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    args = ["--role", "lookup", "--task", "find-users"]
    route(*args, "--outcome", "failed", "--output", first, ok=False)
    assert route(*args, "--retry-of", first, ok=False)["state"] == "blocked"
    next_args = ["--retry-of", first, "--allow-escalation"]
    route("--role", "lookup", "--task", "other", *next_args, ok=False)
    route(*args, *next_args, "--output", first, ok=False)
    failed = route(*args, *next_args, "--outcome", "failed", "--output", second, ok=False)
    assert failed["attempt"] == 2 and failed["selected_model"] == "large"
    assert "limit" in route(*args, "--retry-of", second, "--allow-escalation", ok=False)["error"]
    route(*args, "--outcome", "succeeded", "--output", first)
    route(*args, *next_args, ok=False)


def test_retry_cannot_drop_user_choice_and_cannot_treat_alias_as_success(route, tmp_path):
    first = tmp_path / "first.json"
    route("--role", "lookup", "--model", "pinned", "--outcome", "failed", "--output", first, ok=False)
    retry = route("--role", "lookup", "--retry-of", first, "--allow-escalation")
    assert retry["selected_model"] == "pinned"
    mismatch = route("--role", "lookup", "--model", "pinned", "--outcome", "succeeded",
                     "--observed-model", "different", ok=False)
    assert mismatch["state"] == "failed" and mismatch["observed_models"] == ["different"]


def test_unknown_estimate_and_zero_are_distinct(route):
    result = route("--role", "lookup", "--outcome", "succeeded", "--observed-model", "small",
                   "--seconds", "0", "--input-tokens", "0", "--estimated-cost-usd", "0.02")
    assert result["seconds"] == 0 and result["input_tokens"] == 0 and result["output_tokens"] is None
    assert result["cost_source"] == "estimated" and result["cost_usd"] == 0.02
    for extra in (["--seconds", "NaN"], ["--cost-usd", "-1"], ["--output-tokens", "-1"]):
        route("--role", "lookup", "--outcome", "succeeded", *extra, ok=False)
    route("--role", "lookup", "--seconds", "0", ok=False)


def test_external_permission_and_availability_before_request(route, runtime, monkeypatch, tmp_path):
    monkeypatch.setattr(runtime.providers, "execute", lambda *a, **kw: pytest.fail("Unapproved request"))
    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: None)
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    packet = tmp_path / "packet.txt"
    packet.write_text("Check only")
    options = ["--model", "exact", "--input", packet, "--output", tmp_path / "review.json"]
    for provider in ("claude", "grok"):
        args = ["--role", "whole-review", "--provider", provider, *options]
        assert "--allow-provider" in route(*args, ok=False)["error"]
        result = route(*args, "--allow-provider", provider, ok=False)
        assert result["state"] == "blocked" and "unavailable" in result["error"]
        assert result["provider"] == provider and result["selected_model"] == "exact"
    route("--role", "writer", "--provider", "claude", "--allow-provider", "claude", *options, ok=False)
    route("--role", "lookup", *options, ok=False)
    assert not (tmp_path / "review.json").exists()


def test_real_packet_route_records_report_and_matching_evidence(tmp_path, policy):
    packet, report, adapter = (tmp_path / name for name in ("packet.md", "report.json", "adapter.json"))
    packet.write_text("Only send this packet")
    adapter.write_text(json.dumps({"argv": [sys.executable, "-c", (
        "import json,sys; assert 'Only send this packet' in sys.stdin.read();"
        "print(json.dumps(dict(success=True,model=sys.argv[1],review='No findings.',"
        "usage=dict(input_tokens=24,output_tokens=8),cost_usd=0)))"), "{model}"]}))
    policy.write_text(json.dumps({"tiers": {"capable": {"model": "exact", "provider": "custom"}}}))
    args = ["route-model", "--policy", str(policy), "--role", "whole-review",
            "--allow-provider", "custom", "--adapter", str(adapter)]
    assert run_cmd(*args)["state"] == "selected"
    assert not report.exists()
    result = run_cmd(*args, "--input", str(packet), "--output", str(report))
    saved = json.loads(report.read_text())
    assert saved["review"] == "No findings." and saved["success"] is True
    assert saved["route"]["state"] == result["state"] == "succeeded"
    assert result["observed_models"] == ["exact"] and result["input_tokens"] == 24
    assert result["output_tokens"] == 8 and result["seconds"] >= 0
    assert result["cost_source"] == "reported" and result["cost_usd"] == 0


def test_a_route_never_writes_over_an_input_spelled_in_another_letter_case(route, runtime, monkeypatch, tmp_path):
    packet = tmp_path / "packet.txt"
    packet.write_text("Inspect this")
    respelled = packet.with_name(packet.name.upper())
    if not respelled.exists():
        pytest.skip("Letter case tells files apart here.")
    monkeypatch.setattr(runtime.providers, "execute", lambda *_, **__: pytest.fail("The packet was sent."))
    refused = route("--role", "whole-review", "--provider", "claude", "--model", "exact", "--allow-provider", "claude",
                    "--input", packet, "--output", respelled, ok=False)
    assert "must differ from every input" in refused["error"] and packet.read_text() == "Inspect this", refused


def test_provider_mismatch_stops_without_fallback(route, runtime, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: name)

    def native(*args, **kwargs):
        calls.append(args)
        return {"returncode": 0, "timed_out": False, "seconds": 1,
                "stdout": json.dumps({"type": "result", "subtype": "success", "result": "No findings.",
                                      "modelUsage": {"actual": {"inputTokens": 12, "outputTokens": 4,
                                                               "cacheCreationInputTokens": 0, "cacheReadInputTokens": 2}}})}

    monkeypatch.setattr(runtime.providers, "execute", native)
    packet = tmp_path / "packet.txt"
    packet.write_text("Inspect this")
    options = ["--role", "whole-review", "--provider", "claude", "--model", "exact",
               "--allow-provider", "claude", "--input", packet, "--output", tmp_path / "report.json"]
    route(*options, "--outcome", "succeeded", ok=False)
    route(*options, "--output", packet, ok=False)
    assert packet.read_text() == "Inspect this"
    result = route(*options, ok=False)
    assert len(calls) == 1 and result["state"] == "failed"
    assert result["observed_models"] == ["actual"] and result["input_tokens"] == 14
    assert result["cost_source"] == "unknown" and "differs" in result["error"]


@pytest.mark.parametrize("role", ["lookup", "research"])
@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_readonly_packet_task_is_not_counted_as_review(route, tmp_path, runtime, monkeypatch, role, newline):
    packet = tmp_path / "sources.md"
    prompt = f"Where is “validation” called?{newline}src/view.ts:7 verify(input)"
    packet.write_bytes(prompt.encode("utf-8"))
    report = tmp_path / "analysis.json"
    monkeypatch.setenv("XAI_API_KEY", "synthetic")

    def request(provider, model, instruction, body, *args):
        assert provider == "grok" and model == "read-only"
        assert "Do not" in instruction and "lookup" in instruction and "No findings" not in instruction
        assert body == prompt
        return {"returncode": 0, "timed_out": False, "seconds": .2,
                "stdout": json.dumps({"status": "completed", "model": model, "output": [
                    {"type": "message", "role": "assistant", "status": "completed",
                     "content": [{"type": "output_text", "text": "src/view.ts:7"}]}]})}

    monkeypatch.setattr(runtime.provider_http, "request", request)
    result = route("--role", role, "--provider", "grok", "--allow-provider", "grok",
                   "--model", "read-only", "--input", packet, "--output", report)
    assert result["state"] == "succeeded"
    saved = json.loads(report.read_text())
    assert saved["schema"] == "nicodeen-provider-analysis-v1"
    assert saved["answer"] == "src/view.ts:7" and "review" not in saved
    observations = runtime.build_measurements.Observations()
    observations.observe("lookup", report, review=False)
    with pytest.raises(ValueError, match="--usage"):
        observations.observe("lookup", report, review=True)


def test_gemini_metrics_include_cached_prompt_once_and_do_not_invent_missing_counts(runtime):
    model = {"tokens": {"input": 5, "cached": 12, "prompt": 17, "candidates": 3}}
    event = {"provider": "gemini", "usage": {"models": {"first": model, "second": model}}}
    assert runtime.build_measurements.provider_usage(event) == {
        "input_tokens": 34, "cached_input_tokens": 24, "output_tokens": 6}
    event["usage"]["models"]["first"] = {}
    assert set(runtime.build_measurements.provider_usage(event).values()) == {None}


def test_adapter_cannot_masquerade_as_known_provider(route, tmp_path):
    adapter = tmp_path / "adapter.json"
    adapter.write_text(json.dumps({"argv": [sys.executable, "{model}"]}))
    result = route("--role", "research", "--provider", "grok", "--allow-provider", "grok",
                   "--model", "research", "--adapter", adapter, ok=False)
    assert "distinct" in result["error"]


def test_distinct_low_cost_and_low_latency_choices(route, policy):
    choices = json.loads(policy.read_text())
    choices["tiers"]["economy"] = {"model": "local-small"}
    policy.write_text(json.dumps(choices))
    assert route("--role", "lookup", "--preference", "speed")["selected_model"] == "small"
    assert route("--role", "lookup", "--preference", "cost")["selected_model"] == "local-small"
    assert route("--role", "lookup", "--preference", "cost", "--risk", "high")["selected_model"] == "large"


def test_pretty_output_distinguishes_selection_from_execution(policy):
    from forge_test_helpers import run_text

    text = run_text("route-model", "--role", "lookup", "--policy", str(policy), "--pretty")
    assert "small" in text and "selected" in text and "unknown" in text and "bounded" in text


def test_malformed_retry_cannot_approve_escalation(route, tmp_path):
    previous = tmp_path / "prior.json"
    prior = route("--role", "lookup", "--outcome", "failed", ok=False)
    prior["attempt"] = True
    previous.write_text(json.dumps(prior))
    result = route("--role", "lookup", "--retry-of", previous, "--allow-escalation", ok=False)
    assert result["state"] == "blocked"


def test_concurrent_host_retries_share_one_claim_across_outputs(route, tmp_path, policy):
    from concurrent.futures import ThreadPoolExecutor

    from forge_test_helpers import run_raw

    first = tmp_path / "first.json"
    failed = route("--role", "lookup", "--outcome", "failed", "--output", first, ok=False)
    retry = ["--role", "lookup", "--retry-of", str(first), "--allow-escalation"]
    for _ in range(2):
        assert route(*retry)["state"] == "selected"

    def record(index):
        return run_raw("route-model", "--policy", str(policy), *retry, "--outcome", "succeeded",
                       "--output", str(tmp_path / f"record-{index}.json"))

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(record, range(2)))
    assert sorted(result.returncode for result in results) == [0, 1]
    [saved] = tmp_path.glob("record-*.json")
    assert json.loads(saved.read_text())["retry_of"] == failed["attempt_id"]
    assert "limit" in route(*retry, "--outcome", "failed", ok=False)["error"]
    assert route(*retry)["state"] == "selected"


def test_packet_retry_claim_precedes_dispatch_and_fails_closed_when_read_only(
        route, runtime, monkeypatch, tmp_path):
    from pathlib import Path

    packet, first = tmp_path / "packet.txt", tmp_path / "first.json"
    packet.write_text("Check only")
    route("--role", "whole-review", "--outcome", "failed", "--output", first, ok=False)
    args = ["--role", "whole-review", "--provider", "claude", "--model", "exact", "--allow-provider", "claude",
            "--input", packet, "--retry-of", first, "--allow-escalation"]
    calls = []

    def native(*args, **kwargs):
        calls.append(args)
        return {"returncode": 1, "timed_out": False, "seconds": 1, "stdout": ""}

    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: name)
    monkeypatch.setattr(runtime.providers, "execute", native)
    original_open = Path.open

    def readonly(path, mode="r", *args, **kwargs):
        if mode == "xb":
            raise PermissionError("read-only directory")
        return original_open(path, mode, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", readonly)
        blocked = route(*args, "--output", tmp_path / "no.json", ok=False)
        assert blocked["state"] == "blocked" and "read-only" in blocked["error"] and not calls
    assert route(*args, "--output", tmp_path / "retry.json", ok=False)["state"] == "failed"
    assert route(*args, "--output", tmp_path / "again.json", ok=False)["state"] == "blocked"
    assert len(calls) == 1


def test_unusable_output_ancestor_blocks_packet_and_write_error_retains_full_response(
        route, runtime, monkeypatch, tmp_path):
    packet = tmp_path / "packet.md"
    packet.write_text("Check")
    calls = []

    def native(*args, **kwargs):
        calls.append(args)
        return {"returncode": 0, "timed_out": False, "seconds": 1,
                "stdout": json.dumps({"type": "result", "subtype": "success", "result": "Review evidence."})}

    def no_space(*args):
        raise OSError("disk full")

    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: name)
    monkeypatch.setattr(runtime.providers, "execute", native)
    args = ["--role", "whole-review", "--provider", "claude", "--model", "exact", "--allow-provider", "claude",
            "--input", packet]
    blocked = route(*args, "--output", packet / "sub" / "result.json", ok=False)
    assert blocked["state"] == "blocked" and not calls
    monkeypatch.setattr(runtime.storage, "write_json", no_space)
    result = route(*args, "--output", tmp_path / "result.json", ok=False)
    assert len(calls) == 1 and result["state"] == "save_failed"
    assert result["save_error"] == "disk full" and result["report"]["review"] == "Review evidence."
    assert result["report"]["route"]["state"] == "succeeded"


def test_invalid_packet_does_not_consume_only_retry(route, runtime, monkeypatch, tmp_path):
    first, packet = tmp_path / "first.json", tmp_path / "missing.txt"
    route("--role", "whole-review", "--outcome", "failed", "--output", first, ok=False)
    args = ["--role", "whole-review", "--provider", "claude", "--model", "exact", "--allow-provider", "claude",
            "--input", packet, "--retry-of", first, "--allow-escalation", "--output", tmp_path / "reply.json"]
    calls = []

    def native(*args, **kwargs):
        calls.append(args)
        return {"returncode": 1, "timed_out": False, "seconds": 1, "stdout": ""}

    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: name)
    monkeypatch.setattr(runtime.providers, "execute", native)
    assert route(*args, ok=False)["state"] == "blocked"
    packet.write_text("Check the diff")
    assert route(*args, ok=False)["state"] == "failed"
    assert route(*args, ok=False)["state"] == "blocked"
    assert len(calls) == 1


@pytest.mark.parametrize("provider,invalid_model", [
    ("ollama", "llama3"),
    ("grok", "exact"),
    ("antigravity", "exact"),
])
def test_invalid_provider_settings_leave_retry_available(route, runtime, monkeypatch, tmp_path, provider, invalid_model):
    first, packet = tmp_path / "first.json", tmp_path / "input.txt"
    packet.write_text("Review locally supplied evidence")
    route("--role", "whole-review", "--outcome", "failed", "--output", first, ok=False)
    args = ["--role", "whole-review", "--provider", provider, "--allow-provider", provider,
            "--retry-of", first, "--allow-escalation"]
    request = ["--input", packet, "--output", tmp_path / "reply.json"]
    calls = []

    def dispatch(*args, **kwargs):
        calls.append(args)
        return {"returncode": 1, "timed_out": False, "seconds": 1, "stdout": "", "stderr": ""}

    monkeypatch.setattr(runtime.providers, "execute", dispatch)
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    monkeypatch.setenv("XAI_API_KEY", "invalid key")
    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: "agy.cmd")
    invalid = [*args, "--model", invalid_model]
    assert route(*invalid, ok=False)["state"] == "blocked"
    assert route(*invalid, *request, ok=False)["state"] == "blocked"
    assert not calls
    monkeypatch.setenv("XAI_API_KEY", "synthetic")
    monkeypatch.setattr(runtime.providers.shutil, "which", lambda name: name)
    corrected = [*args, "--model", "llama3:8b" if provider == "ollama" else "exact", *request]
    assert route(*corrected, ok=False)["state"] == "failed"
    assert route(*corrected, ok=False)["state"] == "blocked"
    assert len(calls) == 1
