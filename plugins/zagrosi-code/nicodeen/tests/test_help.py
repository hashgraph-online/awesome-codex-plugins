"""Help suggests a next step without executing or admitting work."""
import json
import subprocess

import pytest
from forge_test_helpers import load_zagrosi_module, run_cmd, run_raw


def vitest_project(root):
    (root / "package.json").write_text(json.dumps({
        "name": "store", "devDependencies": {"vitest": "^4.0.0", "typescript": "^6.0.0"},
        "scripts": {"test": "vitest run", "postinstall": "do not execute"},
    }))
    (root / "price.ts").write_text("export const price = (cents: number) => cents / 100;\n")


def make_plan(root):
    sections = root / "sections"
    sections.mkdir(parents=True)
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\nruntime: python-uv\ntest_command: uv run pytest\nEND_PROJECT_CONFIG -->\n"
        "<!-- SECTION_MANIFEST\nsection-01-core\nsection-02-store\nEND_MANIFEST -->\n"
        "Dependencies: section-02-store depends on section-01-core.\n")
    for name in ("section-01-core", "section-02-store"):
        (sections / f"{name}.md").write_text("A contract")
    (root / "implementation").mkdir()
    (root / "implementation/zagrosi_implement_state.json").write_text(
        json.dumps({"completed_sections": {"section-01-core": {}}}))


def snapshot(root):
    return {p: (p.read_bytes() if p.is_file() else None) for p in root.rglob("*")}


def test_vitest_question_and_follow_up_on_real_cli(tmp_path):
    vitest_project(tmp_path)
    before = snapshot(tmp_path)
    args = ["help", "--target-dir", str(tmp_path)]
    result = run_cmd(*args, "--question", "How do I check this change?")
    assert result["topic"] == "verify" and "Vitest" in result["prompt"]
    assert "mutation-plan" in result["commands"]
    assert result["packages"][0]["runner"] == "vitest"
    assert result["packages"][0]["status"] != "ready"
    assert "stryker" in json.dumps(result["prerequisites"]).lower()
    review = run_cmd(*args, "--topic", "review", "--question", "What about a pull request?")
    assert review["topic"] == "review" and "review-diff" in review["commands"]
    assert snapshot(tmp_path) == before


def test_existing_plan_is_hint_only_no_subprocess_no_writes(tmp_path, monkeypatch, capsys):
    forge = load_zagrosi_module()
    plan = tmp_path / "docs/development/pricing"
    make_plan(plan)
    vitest_project(tmp_path)
    before = snapshot(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("Help may not run git, package tools or model probes")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(forge.storage, "write_json", forbidden)
    monkeypatch.setattr(forge.providers, "execute", forbidden)
    monkeypatch.setattr(forge.capabilities.shutil, "which", lambda name: None)
    assert forge.entrypoint.main(["help", "--target-dir", str(tmp_path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["topic"] == "resume" and result["plans"][0]["next_section"] == "section-02-store"
    assert "section-02-store" in result["prompt"] and "pricing" in result["prompt"]
    assert not result["tools"]["node"] and result["plans"][0]["readiness_verified"] is False
    assert snapshot(tmp_path) == before


def test_select_a_specific_plan_and_do_not_offer_ambiguous_resume(tmp_path):
    make_plan(tmp_path / "planning/first")
    make_plan(tmp_path / "planning/second")
    args = ["help", "--target-dir", str(tmp_path)]
    result = run_cmd(*args)
    assert len(result["plans"]) == 2 and "choose" in result["prompt"].lower()
    selected = run_cmd(*args, "--planning-dir", str(tmp_path / "planning/first"))
    assert len(selected["plans"]) == 1 and "first" in selected["prompt"]
    assert run_raw(*args, "--planning-dir", str(tmp_path / "missing")).returncode == 1


def test_damaged_plan_does_not_hide_help_or_leak_untrusted_content(tmp_path):
    plan = tmp_path / "planning"
    make_plan(plan)
    (plan / "implementation/zagrosi_implement_state.json").write_text('["SECRET"]')
    result = run_cmd("help", "--target-dir", str(tmp_path))
    assert "SECRET" not in json.dumps(result)
    assert "inspect" in result["plans"][0]["next_action"].lower()


@pytest.mark.parametrize("question,topic", [
    ("Can nicodeen find callers?", "impact"), ("What should I know before I change orders.py?", "impact"), ("Where is my inbox?", "team"),
    ("Can I rehearse a merge?", "delivery"), ("Which model is selected?", "routing"),
    ("How do I count database queries?", "performance"), ("Tell me about PR reviews", "review"),
    ("How do I investigate a failing test?", "debug"), ("What can nicodeen do?", "browse"),
    ("Can you redesign our landing page?", "design"), ("Design a site for my bakery", "design"), ("Design our homepage", "design"), ("How do I run design check?", "design"), ("How do I design a database schema?", "plan"), ("Plan this brief", "plan"),
    ("Can four agents build this plan at once?", "parallel"), ("Work on it in parallel", "parallel"), ("Show me what my change did to every screen", "screens"), ("Did this branch change the look of anything it shouldn't?", "screens"),
    ("Put before and after pictures in the pull request", "screens"), ("Which screens changed?", "screens"), ("Change the look of our website", "design"),
    ("What does this change do?", "explain"), ("Can you undo what you just did?", "undo"), ("Block force pushes to main", "guardrails"), ("Get my PR ready", "pull-request"),
    ("Answer the review comments", "pull-request"), ("Which PRs need me first?", "pull-request"), ("Explain this codebase", "explain"),
    ("How does the login work?", "explain"), ("How do I check this change?", "verify"), ("Our CLAUDE.md is out of date", "agents-md"),
    ("Is my app safe to launch?", "security"), ("Did I leak any API keys?", "security"), ("Keep the agent away from my secrets", "guardrails"),
    ("Is our repo AI-ready?", "agent-ready"), ("Make this codebase easy for agents to work in", "agent-ready"), ("Claude keeps opening the wrong files", "agent-ready"),
    ("Get our repo ready for Codex", "agent-ready"), ("Prepare a handover for Codex", "resume"), ("Get this plan ready for Claude", "plan"),
    ("Can it build overnight?", "overnight"), ("Keep building tonight and don't stop for questions", "overnight"),
    ("Can you work while I'm asleep?", "overnight"), ("What may you decide without asking me?", "overnight"),
    ("Keep going while we're out tonight", "overnight"), ("Do not stop for questions", "overnight"), ("Who decides what?", "overnight"),
    ("Keep building the shop while I am out", "overnight"), ("Keep coding until I'm back", "overnight"),
    ("It was working until I upgraded React", "browse"), ("Make it return without waiting for the response", "browse"),
    ("Find out who decides which discount applies", "browse"), ("Design a dashboard while I am out", "design"),
    ("Can it fix bugs without waiting for me?", "overnight"), ("Undo what it did overnight", "undo"),
    ("Finish this project tonight", "overnight"), ("Write unit tests for the cart tonight", "write-tests"),
    ("Continue building the plan I started", "resume"), ("Block force pushes without asking me", "guardrails"),
    ("Where did we leave off?", "resume"), ("Stop the agent from deleting my database", "guardrails"),
    ("Remember that dates are in UTC", "agents-md"), ("Remove the slop from my branch", "cleanup"),
    ("Is this npm package safe to add?", "packages"), ("Bring our dependencies up to date", "packages"), ("Update React to 19", "packages"),
    ("npm audit found 12 vulnerabilities", "packages"), ("How do I upgrade nicodeen?", "updates"), ("Can you undo the upgrade?", "undo"),
    ("Add tests to packages/api", "write-tests"), ("How does dependency injection work here?", "explain"), ("Which dependencies are outdated?", "packages"),
    ("Debug the circular dependency between cart and shop", "debug"),
])
def test_capability_topics_are_discoverable(question, topic, tmp_path):
    result = run_cmd("help", "--target-dir", str(tmp_path), "--question", question)
    assert result["topic"] == topic and result["prompt"] and result["follow_up"]
    assert {"help", "review", "user-testing", "debug", "nicodeen", "design"} <= set(result["skills"])


def test_a_missing_gh_is_named_where_it_is_needed(tmp_path, capsys, monkeypatch):
    runtime = load_zagrosi_module()
    monkeypatch.setattr(runtime.capabilities.shutil, "which", lambda name, **options: None if name == "gh" else f"/bin/{name}")
    for question, words in (("Build issue 42", "Issues are read through it."), ("Get my PR ready", "A remote status refresh")):
        assert runtime.entrypoint.main(["help", "--target-dir", str(tmp_path), "--question", question]) == 0
        assert f"GitHub CLI is missing from PATH. {words}" in " ".join(json.loads(capsys.readouterr().out)["prerequisites"])


def test_every_command_that_a_topic_names_can_be_run(capsys):
    runtime = load_zagrosi_module()
    named = {command for _, commands, _ in runtime.help_project.TOPICS.values() for command in commands}
    assert {"workflow brief", "workflow checks"} <= named
    for command in sorted(named):
        with pytest.raises(SystemExit) as ended:
            runtime.entrypoint.main([*command.split(), "--help"])
        assert ended.value.code == 0, command
    capsys.readouterr()


def test_state_first_discovery_and_pretty_next_step(tmp_path):
    plan = tmp_path / ".planning"
    plan.mkdir()
    (plan / "status.json").write_text(json.dumps({
        "version": 1, "mode": "state-first", "spec": "spec.md", "target_dir": "..", "sections": {
            "section-01-core": {"state": "done"}, "section-02-price": {"state": "pending"}}}))
    result = run_raw("help", "--target-dir", str(tmp_path), "--pretty")
    assert result.returncode == 0
    assert "section-02-price" in result.stdout and "status" in result.stdout and "resume" in result.stdout


def test_unrelated_help_never_inventories_sources(tmp_path, capsys, monkeypatch):
    runtime = load_zagrosi_module()

    def forbidden(target):
        pytest.fail("Don't scan a source tree for a routing question")

    monkeypatch.setattr(runtime.mutation_plan, "inspect_project", forbidden)
    assert runtime.entrypoint.main(["help", "--target-dir", str(tmp_path), "--topic", "routing"]) == 0
    assert json.loads(capsys.readouterr().out)["topic"] == "routing"


def test_browse_offers_actionable_examples_for_empty_project(tmp_path):
    result = run_cmd("help", "--target-dir", str(tmp_path))
    assert result["topic"] == "browse"
    assert "review" in result["examples"]["review"].lower()
    assert "plan" in result["examples"]["build"].lower()
    assert "project" in result["topics"] and "verify" in result["topics"]


def test_untrusted_plan_links_are_never_read(tmp_path):
    outside = tmp_path / "outside"
    project = tmp_path / "project"
    plan = project / "planning"
    make_plan(outside)
    plan.mkdir(parents=True)
    try:
        (plan / "sections").symlink_to(outside / "sections", target_is_directory=True)
    except OSError:
        pytest.skip("Directory links are unavailable on this host")
    result = run_cmd("help", "--target-dir", str(project))
    assert not result["plans"] or result["plans"][0]["next_section"] is None


def test_compact_and_readable_preflight_expose_missing_mutation_tools():
    forge = load_zagrosi_module()
    row = {"package": "app", "language": "typescript", "status": "missing", "action": "Install Stryker"}
    plan = {"packages": [row], "ready": False}
    preflight = {"phase": "plan", "stage": "preflight", "gates": [], "success": True, "mutation_plan": plan}
    payload = {"success": True, "preflight": preflight}
    assert forge.agent_view.agent_view(payload)["preflight"]["mutation_plan"] == plan
    for data in (plan, preflight, payload):
        assert "Install Stryker" in forge.readable.format_pretty(data)


def test_state_first_respects_plan_order_even_when_status_keys_are_sorted(tmp_path):
    plan = tmp_path / ".planning"
    plan.mkdir()
    names = ["section-02-prerequisite", "section-01-detail"]
    (plan / "status.json").write_text(json.dumps({
        "version": 1, "mode": "state-first", "spec": "spec.md", "target_dir": "..",
        "sections": {name: {"state": "pending"} for name in names}}, sort_keys=True))
    (plan / "plan.md").write_text("""## Goal
Verify section order.
## Acceptance
- Prerequisites first.
## Sections
| Section | Files |
| --- | --- |
| section-02-prerequisite | config.py |
| section-01-detail | client.py |
""")
    assert run_cmd("help", "--target-dir", str(tmp_path))["plans"][0]["next_section"] == names[0]
