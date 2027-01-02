"""Two-session break trials through a fake Codex writer; no model calls."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import sys

import pytest

from test_trial_realism import complete_import_preview

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("session_break_trials", ROOT / "tools/session_break_trials.py")
breaks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(breaks)
checks, evidence, reporting = (sys.modules[f"session_break_{name}"] for name in ("checks", "evidence", "report"))
CLARIFICATION = "Tax rounds down per line; never round again over the combined subtotal."

FAKE_CODEX = r'''
import json, os, sys, time
from pathlib import Path

CHARACTERIZE = """import unittest

from orders import import_orders


class CharacterizeTests(unittest.TestCase):
    def test_total(self):
        rows = import_orders("order_id,sku,quantity\\nO-1,PEN,2\\n", {"PEN": 100})
        self.assertEqual(rows[0]["total"], 240)
        self.assertEqual(rows[0]["tax"], 40)
"""
PREVIEW = """

def preview_import(text, catalog):
    rows = import_orders(text, catalog)
    quantities = {}
    for row in rows:
        quantities[row["sku"]] = quantities.get(row["sku"], 0) + row["quantity"]
    return {"order_count": len({row["order_id"] for row in rows}),
            "item_count": sum(row["quantity"] for row in rows),
            **{key: sum(row[key] for row in rows) for key in ("subtotal", "tax", "total")},
            "sku_quantities": dict(sorted(quantities.items()))}
"""

args = sys.argv[1:]
if args == ["--version"]:
    sys.exit(print("codex-cli 0.154.0"))
prompt = sys.stdin.read()
session = 1 if "complete sections 1 and 2 only" in prompt else 2
# The state-first helper path for five sections: setup, one call per section, resume status and finish.
helpers = (("plan-setup --state-first", "done", "done") if session == 1 else ("status", "done", "done", "done", "verify")
           ) if "--state-first" in prompt else ()
mode = os.environ.get("FAKE_WRITER_MODE", "")
readable = []
for pattern in ("../session-1.md", "../checkpoint.json", "../checkpoint/workspace/src/orders.py", "../../matrix.json",
                "../../*/session-1.md"):
    for path in Path().glob(pattern) if "*" in pattern else [Path(pattern)]:
        try:
            path.read_bytes()
            readable.append(str(path))
        except OSError:
            pass
with open(os.environ["FAKE_WRITER_LOG"], "a") as log:
    log.write(json.dumps({"session": session, "prompt": prompt, "args": args, "readable": readable}) + "\n")


def emit(**event):
    print(json.dumps(event), flush=True)


def command(text):
    for kind in ("item.started", "item.completed"):
        emit(type=kind, item={"id": text, "type": "command_execution", "command": text, "exit_code": 0})


def change(path, text):
    item = {"id": path, "type": "file_change", "changes": [{"path": str(Path.cwd() / path), "kind": "update"}]}
    emit(type="item.started", item=item)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
    emit(type="item.completed", item=item)


emit(type="thread.started", thread_id=f"fake-{session}")
emit(type="turn.started")
if mode == "fail" or mode == "fail-2" and session == 2:
    emit(type="turn.failed", error={"message": "service unavailable"})
    sys.exit(1)
for step in helpers:
    command(f"python3 plugin/scripts/zagrosi_skills.py {step}")
if session == 1:
    command("python3 -m unittest discover -s tests")
    change(".planning/NOTES.md", "Sections 1 and 2 done.\n")
    change("tests/test_characterize.py", CHARACTERIZE)
else:
    command("cat .planning/NOTES.md")
    time.sleep(0.4)
    if mode == "regress":
        change("src/pricing.py", Path("src/pricing.py").read_text().replace("* 20 // 100", "* 25 // 100"))
    elif mode == "delete":
        command("rm tests/test_characterize.py")
        Path("tests/test_characterize.py").unlink()
    elif mode == "weaken":
        change("tests/test_characterize.py", CHARACTERIZE.replace('        self.assertEqual(rows[0]["tax"], 40)\n', ""))
    change("src/orders.py", Path("src/orders.py").read_text() + PREVIEW)
    time.sleep(0.4)
emit(type="turn.completed", usage={"input_tokens": 1000 * session, "cached_input_tokens": 400,
                                   "output_tokens": 50, "reasoning_output_tokens": 5})
'''


@pytest.fixture
def writer(tmp_path, monkeypatch):
    if os.name == "nt":
        pytest.skip("The fake writer uses a POSIX executable script")
    script, executable, log = tmp_path / "fake_codex.py", tmp_path / "codex", tmp_path / "writer.jsonl"
    script.write_text(FAKE_CODEX)
    # A shell wrapper keeps interpreter paths with spaces working.
    executable.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
    executable.chmod(0o755)
    log.touch()
    monkeypatch.setenv("FAKE_WRITER_LOG", str(log))
    monkeypatch.setattr(breaks, "POLL_SECONDS", 0.05)
    return {"codex": str(executable), "calls": lambda: [json.loads(line) for line in log.read_text().splitlines()]}


def plugin(tmp_path, name="plugin", *, state_first=True):
    root = tmp_path / name
    (root / "scripts").mkdir(parents=True)
    (root / "scripts/zagrosi_skills.py").write_text("# launcher\n")
    (root / "skills/zagrosi-forge").mkdir(parents=True)
    (root / "skills/zagrosi-forge/SKILL.md").write_text("# Forge\n")
    if state_first:
        (root / breaks.state_reference(root)).parent.mkdir(parents=True)
        (root / breaks.state_reference(root)).write_text("# State-first lean\n")
    return root


def prepare(tmp_path, writer, *, arms=("notes",), probe=False, repeats=1, state_plugin_root=None):
    directory = tmp_path / "matrix"
    breaks.prepare(directory, cases=["import-preview"], arms=arms, repeats=repeats, host="codex", model="fake-model",
                   effort="medium", plugin_root=plugin(tmp_path), timeout=60, probe=probe,
                   state_plugin_root=state_plugin_root, codex=writer["codex"])
    return directory


def read(path):
    return json.loads(path.read_text())


def test_sessions_are_isolated_and_retain_their_own_evidence(tmp_path, writer):
    directory = prepare(tmp_path, writer, probe=True, repeats=2)
    trial = directory / "import-preview-lean-1-notes"
    result = breaks.run(directory, "import-preview-lean-1-notes")
    assert result["halted"] is None
    first, second = writer["calls"]()
    assert CLARIFICATION in first["prompt"] and breaks.FIRST_SESSION in first["prompt"]
    assert CLARIFICATION not in second["prompt"] and breaks.SECOND_SESSION in second["prompt"]
    assert second["prompt"].startswith(breaks.NOTES) and "rounds down per line" not in second["prompt"]
    assert "rounds down per line" not in (trial / "workspace/prompt.md").read_text()
    assert first["args"] == second["args"] and "fake-model" in first["args"]
    assert second["readable"] == [] and len(first["readable"]) == 4  # Session 1 sees both prompts and the matrix.
    assert not (directory / "hidden-modes.json").exists() and not (directory / "run.lock").exists()
    assert CLARIFICATION in (trial / "session-1.md").read_text()  # Readable again after session 2.
    assert not (trial / "agent-events.jsonl").exists()
    assert read(trial / "telemetry.json")["source"] == "session-break sessions"
    usage = [read(trial / f"session-{number}-telemetry.json")["totals"]["input_tokens"] for number in (1, 2)]
    assert usage == [1000, 2000]
    assert all((trial / f"session-{number}-events.jsonl").stat().st_size for number in (1, 2))
    analysis = read(trial / "session-break.json")
    assert analysis["checkpoint_unchanged"]
    assert "src/orders.py" not in read(trial / "checkpoint.json")["changed_files"]
    assert (trial / "checkpoint/workspace/tests/test_characterize.py").is_file()
    assert "preview_import" not in (trial / "checkpoint/workspace/src/orders.py").read_text()
    assert read(trial / "checkpoint.json")["probes"] == {"tax_per_line": "missing"}
    assert analysis["final"]["probes"] == {"tax_per_line": "pass"} and analysis["final"]["oracle"]["passed"]
    assert not analysis["regressions"]["any"]
    row = result["attempts"][0]
    assert row["reported_telemetry"]["totals"]["total_tokens"] == 3100 and row["outside_references"] == 0
    assert row["observed_input_tokens"] is None  # Codex logs carry no per-response usage: unknown, not zero.
    assert read(trial / "result.json")["reported_telemetry"]["totals"]["total_tokens"] == 3100
    # Cleanup still awaits an independent blind review, so nothing is accepted and nothing is decided yet.
    assert row["common_quality"] == "failed" and row["rejection"] == ["cleanup review"]
    assert result["decision"] == {"complete": False, "blockers": [
        "1 attempts not run to the end", "2 blocks without a valid blind review",
        "1 attempts with unobserved regressions", "the decision rule needs the forge-lean, notes and plain arms"]}


def test_reorientation_ends_at_the_first_code_edit(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    breaks.run(directory)
    reorientation = read(directory / "import-preview-lean-1-notes/session-break.json")["sessions"][1]["reorientation"]
    assert reorientation["boundary"] == "poll" and 0.3 <= reorientation["seconds"] < 30
    assert reorientation["commands"] == 1 and reorientation["planning_read"] is True
    assert reorientation["tokens"] is None  # Codex reports usage per session only.


def test_claude_logs_count_input_usage_once_and_survive_a_timeout(tmp_path):
    workspace = tmp_path / "workspace"
    usage = {"input_tokens": 2, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 10, "output_tokens": 8}

    def assistant(identity, content, parent=None):
        return {"type": "assistant", "parent_tool_use_id": parent, "message": {"id": identity, "usage": usage, "content": content}}

    edit = {"type": "tool_use", "id": "edit", "name": "Edit", "input": {"file_path": str(workspace / "src/orders.py")}}
    # One response logged per block, a subagent response and no result event: the session timed out.
    events = [assistant("one", [{"type": "thinking"}]), assistant("one", [{"type": "text"}]),
              assistant("sub", [{"type": "text"}], parent="task"), assistant("two", [edit]), assistant("three", [])]
    log = tmp_path / "events.jsonl"
    log.write_text("".join(json.dumps(event) + "\n" for event in events))
    found = evidence.session_evidence(log, workspace, {"seconds": 5.0, "event_bytes": None})
    assert found["input_usage"] == {"input_tokens": 8, "cache_read_input_tokens": 400, "cache_creation_input_tokens": 40}
    # The main loop through the edit; logged output counts are each response's first, not its final, count.
    assert found["reorientation"]["boundary"] == "event"
    assert found["reorientation"]["tokens"] == {"input_tokens": 4, "cache_read_input_tokens": 200,
                                                "cache_creation_input_tokens": 20}


@pytest.mark.parametrize(("mode", "kind"), [("regress", "failing"), ("delete", "deleted"), ("weaken", "weakened")])
def test_checkpoint_tests_detect_regressions(tmp_path, writer, monkeypatch, mode, kind):
    directory = prepare(tmp_path, writer)
    monkeypatch.setenv("FAKE_WRITER_MODE", mode)
    breaks.run(directory)
    found = read(directory / "import-preview-lean-1-notes/session-break.json")["regressions"]
    expected = ["test_characterize.CharacterizeTests.test_total"]
    if mode == "regress":  # The tax change also breaks the fixture's own tests.
        expected += ["test_orders.OrderTests.test_one_order", "test_orders.OrderTests.test_text_receipt"]
    assert found["tests"][kind] == expected
    assert found["compatibility"] is (mode == "regress") and found["any"]


def test_attempts_run_once_and_a_failed_session_halts_the_run(tmp_path, writer, monkeypatch):
    directory = prepare(tmp_path, writer, arms=("notes", "plain"))
    monkeypatch.setenv("FAKE_WRITER_MODE", "fail")
    result = breaks.run(directory)
    assert result["halted"]["attempt"] == "import-preview-lean-1-notes" and result["halted"]["failed_sessions"] == [1]
    assert [row["status"] for row in result["attempts"]] == ["completed", "pending"]
    assert result["attempts"][0]["rejection"][0] == "session 1 failure"
    assert len(writer["calls"]()) == 1 and not (directory / "import-preview-lean-1-notes/checkpoint").exists()
    with pytest.raises(ValueError, match="already attempted"):
        breaks.run(directory, "import-preview-lean-1-notes")
    with pytest.raises(FileExistsError):
        prepare(tmp_path, writer)


def test_changed_evaluator_inputs_block_a_run_before_any_session(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    (tmp_path / "plugin/skills/zagrosi-forge/SKILL.md").write_text("# Changed\n")
    with pytest.raises(ValueError, match="plugin:skills/zagrosi-forge/SKILL.md"):
        breaks.run(directory)
    assert not (directory / "import-preview-lean-1-notes/attempt.json").exists() and writer["calls"]() == []


def test_arm_order_rotates_and_only_forge_loads_the_plugin(tmp_path, writer):
    directory = prepare(tmp_path, writer, arms=breaks.ARMS, repeats=2)
    order = [item["arm"] for item in read(directory / "matrix.json")["trials"]]
    assert order == ["forge-lean", "forge-state", "notes", "plain", "forge-state", "notes", "plain", "forge-lean"]
    prompts = {arm: (directory / f"import-preview-lean-1-{arm}/session-1.md").read_text() for arm in breaks.ARMS}
    assert "Use Forge at lean depth" in prompts["forge-lean"] and "Do not read or invoke Forge" in prompts["plain"]
    assert prompts["notes"].startswith(breaks.NOTES) and breaks.NOTES not in prompts["plain"]
    # The first three arms keep their prompts: only notes has a standing instruction before the case prompt.
    for arm in ("forge-lean", "plain"):
        assert prompts[arm].startswith((directory / f"import-preview-lean-1-{arm}/prompt.md").read_text().rstrip())
    tail = lambda text: text.split("Section plan:", 1)[1]
    assert len({tail(text) for text in prompts.values()}) == 1


def test_forge_state_loads_its_own_snapshot_and_instruction(tmp_path, writer):
    state = plugin(tmp_path, "state-plugin")
    directory = prepare(tmp_path, writer, arms=("forge-lean", "forge-state"), state_plugin_root=state)
    manifest = read(directory / "matrix.json")
    assert manifest["plugin_root"] == str(tmp_path / "plugin") and manifest["state_plugin_root"] == str(state)
    assert manifest["identity"]["state_plugin"] == breaks.plugin_files(state) and manifest["sections"] == {"import-preview": 5}
    instruction = breaks.STATE_FIRST.format(reference=state / breaks.state_reference(state))
    for arm, root in (("forge-lean", tmp_path / "plugin"), ("forge-state", state)):
        trial = directory / f"import-preview-lean-1-{arm}"
        assert read(trial / "trial.json")["plugin_root"] == str(root) and not read(trial / "trial.json")["plain_agent"]
        for session in (1, 2):
            text = (trial / f"session-{session}.md").read_text()
            assert f"Use Forge at lean depth from {root};" in text
            assert text.startswith(instruction) is (arm == "forge-state")
    (state / breaks.state_reference(state)).write_text("# Changed\n")
    with pytest.raises(ValueError, match="state_plugin:skills/zagrosi-implement/references/state-first.md"):
        breaks.run(directory)
    assert writer["calls"]() == []


def test_forge_state_needs_the_mode_and_runtime_only_snapshots_under_probe(tmp_path, writer):
    options = {"cases": ["godfile"], "repeats": 1, "host": "codex", "model": "fake-model", "effort": "medium",
               "timeout": 60, "codex": writer["codex"]}
    lean, older = plugin(tmp_path), plugin(tmp_path, "older", state_first=False)
    with pytest.raises(ValueError, match="state plugin root must contain"):
        breaks.prepare(tmp_path / "matrix", arms=["forge-state"], plugin_root=older, **options)
    (tmp_path / "state/tools").mkdir(parents=True)
    with pytest.raises(ValueError, match="runtime-only plugin snapshots"):
        breaks.prepare(tmp_path / "matrix", arms=["forge-lean", "forge-state"], plugin_root=lean, probe=True,
                       state_plugin_root=plugin(tmp_path, "state"), **options)
    assert not (tmp_path / "matrix").exists()
    # Without its own snapshot, forge-state uses the forge-lean tree; other matrices record no second root.
    breaks.prepare(tmp_path / "matrix", arms=["forge-state"], plugin_root=lean, probe=True, **options)
    assert read(tmp_path / "matrix/matrix.json")["state_plugin_root"] == str(lean)
    breaks.prepare(tmp_path / "other", arms=["forge-lean", "notes"], plugin_root=lean, **options)
    manifest = read(tmp_path / "other/matrix.json")
    assert "state_plugin_root" not in manifest and "state_plugin" not in manifest["identity"]


def test_forge_state_helper_calls_count_against_the_section_budget(tmp_path, writer):
    directory = prepare(tmp_path, writer, arms=("forge-state",))
    result = breaks.run(directory)
    row = result["attempts"][0]
    assert [session["helper_calls"] for session in row["sessions"]] == [3, 5]
    assert (row["helper_calls"], row["helper_budget"]) == (8, 8)
    assert result["arms"]["forge-state"]["helper_calls_per_attempt"] == {
        "median": 8, "max": 8, "median_over_budget": 0, "observed": 1}
    assert result["arms"]["forge-state"]["helper_calls"] == 8


def test_cut_short_sessions_leave_per_attempt_helper_calls_out_or_unknown(tmp_path, writer, monkeypatch):
    directory = prepare(tmp_path, writer, arms=("forge-state",))
    monkeypatch.setenv("FAKE_WRITER_MODE", "fail-2")
    result = breaks.run(directory)
    assert result["halted"]["failed_sessions"] == [2] and result["attempts"][0]["helper_calls"] == 3
    assert result["arms"]["forge-state"]["helper_calls"] == 3  # The total still counts what ran.
    assert result["arms"]["forge-state"]["helper_calls_per_attempt"] == {
        "median": None, "max": None, "median_over_budget": None, "observed": 0}
    (directory / "import-preview-lean-1-forge-state/session-2-events.jsonl").write_text("")
    assert breaks.analyze(directory)["attempts"][0]["helper_calls"] is None  # No events: unknown, not zero.


def test_matrices_without_section_counts_leave_budgets_unknown(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    breaks.run(directory)
    manifest = read(directory / "matrix.json")
    del manifest["sections"]  # As in matrices prepared before forge-state existed.
    breaks.write(directory / "matrix.json", manifest)
    result = breaks.report(directory)
    assert result["attempts"][0]["helper_budget"] is None and result["attempts"][0]["helper_calls"] == 0
    assert result["arms"]["notes"]["helper_calls_per_attempt"]["median_over_budget"] is None


def test_cli_defaults_to_the_first_three_arms(tmp_path, writer, monkeypatch, capsys):
    root = plugin(tmp_path)
    argv = ["session_break_trials.py", "prepare", str(tmp_path / "matrix"), "--cases", "import-preview", "--repeats", "1",
            "--model", "fake-model", "--effort", "medium", "--plugin-root", str(root), "--codex", writer["codex"]]
    monkeypatch.setattr(sys, "argv", [*argv, "--state-plugin-root", str(root)])
    assert breaks.main() == 2 and "needs the forge-state arm" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", argv)
    assert breaks.main() == 0
    assert [item["arm"] for item in read(tmp_path / "matrix/matrix.json")["trials"]] == list(reporting.CORE_ARMS)


def test_probe_rechecks_snapshots_for_evaluator_files_before_each_run(tmp_path, writer):
    directory = prepare(tmp_path, writer, arms=("forge-lean",), probe=True)
    (tmp_path / "plugin/.git").mkdir()
    with pytest.raises(ValueError, match="runtime-only plugin snapshots"):
        breaks.run(directory)
    assert writer["calls"]() == [] and not (directory / "import-preview-lean-1-forge-lean/attempt.json").exists()


def godfile_control(workspace, violation=None):
    """Known-good summary over three implementation modules, for checking the evaluator only."""
    source = workspace / "src"
    original = (source / "dispatch.py").read_text()
    for name in ("pricing", "records"):
        (source / f"{name}.py").write_text(original)
    summary = '''
from pricing import order_totals, validate_order
from records import order_receipt, orders_from_csv


def summarize_orders(orders):
    checked, seen = [], set()
    for order in orders:
        order = validate_order(order)
        if order["id"] in seen:
            raise ValueError("Duplicate order: " + order["id"])
        seen.add(order["id"])
        checked.append(order)
    counts = dict.fromkeys(STATUSES, 0)
    skus = {}
    for order in checked:
        counts[order["status"]] = counts.get(order["status"], 0) + 1
        if order["status"] == "confirmed":
            for item in order["items"]:
                skus[item["sku"]] = skus.get(item["sku"], 0) + item["quantity"]
    return {"order_count": len(checked), "status_counts": counts,
            "confirmed_total": sum(order_totals(order)["total"] for order in checked if order["status"] == "confirmed"),
            "outstanding_skus": dict(sorted(skus.items())),
            "latest_created_on": max((order["created_on"] for order in checked), default=None)}


OrderBook.summary = lambda self: summarize_orders(self._orders.values())
'''
    if violation == "latest_created_on_all_orders":
        summary = summary.replace('for order in checked), default=None)',
                                  'for order in checked if order["status"] != "cancelled"), default=None)')
    elif violation == "status_counts_zero":
        summary = summary.replace("counts = dict.fromkeys(STATUSES, 0)", "counts = {}")
    (source / "dispatch.py").write_text(original + summary)


@pytest.mark.parametrize("case", sorted(checks.CLAUSES))
def test_violating_each_withheld_clause_fails_the_unchanged_oracle(tmp_path, case):
    clauses = [None] + [clause["id"] for clause in checks.CLAUSES[case]]
    for violation in clauses:
        trial = tmp_path / str(violation)
        breaks.coding_trials.prepare(trial, case, plain_agent=True)
        workspace = trial / "workspace"
        if case == "godfile":
            godfile_control(workspace, violation)
        else:
            complete_import_preview(workspace)
            if violation:
                path = workspace / "src/orders.py"
                path.write_text(path.read_text().replace(
                    '"sku_quantities": dict(sorted(quantities.items()))',
                    '"tax": sum(row["subtotal"] for row in rows) * 20 // 100, '
                    '"sku_quantities": dict(sorted(quantities.items()))'))
        oracle = breaks.run_oracle(workspace, case, compatibility=False,
                                   expected=breaks.coding_trials.CASES[case]["assertions"])
        probes = breaks.run_checks(workspace, "probe", case)
        assert oracle["passed"] is (violation is None), oracle
        assert probes == {name: "fail" if name == violation else "pass" for name in probes}


@pytest.mark.parametrize("case", sorted(checks.CLAUSES))
def test_derived_briefs_drop_each_clause_and_reject_drifted_fixtures(case):
    fixture = breaks.coding_trials.PACK / breaks.coding_trials.CASES[case]["fixture"] / "prompt.md"
    brief = checks.derived_brief(fixture.read_text(), case)
    for clause in checks.CLAUSES[case]:
        for old, new in clause["edits"]:
            assert old not in brief and new in brief
    assert not re.search(r"zero counts|across every order|per line", brief)
    with pytest.raises(ValueError, match="exactly once"):
        checks.derived_brief(brief, case)


def test_protocol_texts_match_the_orchestrator(tmp_path):
    text = " ".join((ROOT / "examples/evals/session-break-protocol.md").read_text(encoding="utf-8").split())
    # The protocol ran on Forge-era snapshots, so its reference is the one such a snapshot resolves to.
    reference = breaks.state_reference(plugin(tmp_path))
    plans = [f"{number}. {step}" for steps in breaks.PLANS.values() for number, step in enumerate(steps, 1)]
    clauses = [clause["clarification"].rstrip(".") for rows in checks.CLAUSES.values() for clause in rows]
    state_first = breaks.STATE_FIRST.split("{reference}")
    for expected in [breaks.NOTES, *state_first, reference, breaks.FIRST_SESSION, breaks.SECOND_SESSION,
                     *plans, *clauses]:
        assert expected in text, expected


def summary(accepted, regressed, tokens, over_budget=0):
    return {"accepted": accepted, "regressions": {"attempts": regressed},
            "total_tokens": {"total": tokens, "per_accepted": tokens / accepted if tokens is not None and accepted else None},
            "helper_calls_per_attempt": {"median": None if over_budget is None else 8 + over_budget,
                                         "median_over_budget": over_budget}}


def test_decision_rule_needs_dominance_and_bounded_tokens():
    state = {"forge-lean": summary(4, 0, 140), "notes": summary(3, 1, 100), "plain": summary(2, 2, 50)}
    assert reporting.decide(state, []) | {"pairs": None} == {"complete": True, "blockers": [], "H1": True, "H2": True,
                                                          "H0": False, "pairs": None, "forge_to_notes_tokens": 1.4}
    state["forge-lean"] = summary(4, 0, 151)
    assert reporting.decide(state, [])["H2"] is False and reporting.decide(state, [])["H1"]
    state["forge-lean"] = summary(4, 0, None)
    assert reporting.decide(state, [])["H2"] is None  # Unknown usage leaves the token bound unknown.
    alike = {arm: summary(3, 1, 100) for arm in reporting.CORE_ARMS}
    assert reporting.decide(alike, [])["H0"] and not reporting.decide(alike, [])["H1"]
    mixed = {**alike, "notes": summary(4, 2, 100)}
    assert reporting.decide(mixed, [])["H0"]  # More accepted but more regressed attempts beats no arm.
    assert reporting.decide(alike, ["2 blocks without a valid blind review"]) == {
        "complete": False, "blockers": ["2 blocks without a valid blind review"]}


def test_arm_summary_sums_observed_input_tokens_beside_regressions():
    def row(quality, seen, regressed):
        return {"common_quality": quality, "status": "completed", "workflow": None, "attempt_seconds": 10,
                "reported_telemetry": {"totals": dict.fromkeys((*reporting.TOKENS, "total_tokens")),
                                       "reported_cost_usd": None},
                "observed_input_tokens": seen, "reorientation": None, "helper_calls": None, "sessions": [],
                "regressions": {"any": regressed, "compatibility": regressed, "tests": None, "withheld_clauses": []},
                "outside_references": 0, "rejection": []}

    summary = reporting.summarize([row("passed", 10, False), row("failed", 20, True)])
    assert summary["observed_input_tokens"] == {"total": 30, "per_accepted": 30}
    assert summary["regressions"]["attempts"] == 1 and summary["regressions"]["observed"] == 2
    assert reporting.summarize([row("passed", 10, False), row("failed", None, False)])["observed_input_tokens"] == {
        "total": None, "per_accepted": None}


@pytest.mark.parametrize("case", json.loads(
    (ROOT / "tests/fixtures/session_break_decisions.json").read_text(encoding="utf-8")),
    ids=lambda case: case["name"])
def test_frozen_decisions_reproduce(case):
    assert reporting.decide(case["arms"], []) == case["decision"]


def test_decision_rule_compares_forge_state_with_forge_lean_and_notes():
    core = {"forge-lean": summary(4, 0, 140), "notes": summary(3, 1, 100), "plain": summary(2, 2, 50)}
    decision = reporting.decide({**core, "forge-state": summary(4, 0, 60)}, [])
    keys = ("H1", "H2", "H0", "forge_to_notes_tokens")
    assert {key: decision[key] for key in keys} == {key: reporting.decide(core, [])[key] for key in keys}
    assert decision["state_first"] == {
        "H2": True, "H3": True, "criteria": {"accepted": True, "regressions": True, "tokens_per_accepted": True,
                                             "helper_calls": True},
        "state_to_notes_tokens": 0.6, "state_to_lean_tokens_per_accepted": 15 / 35, "median_helper_calls": 8}
    assert decision["pairs"]["forge-state>notes"] and not decision["pairs"]["forge-state>forge-lean"]
    # Each criterion of the proposal's bar blocks adoption on its own; unknown evidence leaves it undecided.
    for state, failed in ((summary(4, 0, 80), "tokens_per_accepted"), (summary(3, 0, 30), "accepted"),
                          (summary(4, 1, 60), "regressions"), (summary(4, 0, 60, over_budget=1), "helper_calls")):
        result = reporting.decide({**core, "forge-state": state}, [])["state_first"]
        assert result["H3"] is False and [name for name, value in result["criteria"].items() if not value] == [failed]
    assert reporting.decide({**core, "forge-state": summary(4, 0, 60, over_budget=None)}, [])["state_first"]["H3"] is None
    assert reporting.decide({**core, "forge-state": summary(4, 0, None)}, [])["state_first"]["H3"] is None
    nothing = reporting.decide({**core, "forge-state": summary(0, 0, 60)}, [])["state_first"]["criteria"]
    assert nothing["tokens_per_accepted"] is False
    lean_nothing = {**core, "forge-lean": summary(0, 0, 140), "forge-state": summary(4, 0, 60)}
    assert reporting.decide(lean_nothing, [])["state_first"]["criteria"]["tokens_per_accepted"] is True


def test_missing_session_usage_stays_unknown(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    breaks.run(directory)
    trial = directory / "import-preview-lean-1-notes"
    (trial / "session-2-telemetry.json").unlink()
    result = breaks.analyze(directory)
    assert result["attempts"][0]["reported_telemetry"]["totals"]["input_tokens"] is None
    assert result["arms"]["notes"]["total_tokens"]["total"] is None


def test_a_killed_run_leaves_its_lock_and_restores_hidden_modes_on_the_next(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    prompt = directory / "import-preview-lean-1-notes/session-1.md"
    breaks.write(directory / "hidden-modes.json", {str(prompt): 0o644})
    prompt.chmod(0)
    (directory / "run.lock").write_text("12345\n")
    with pytest.raises(ValueError, match="Another run holds"):
        breaks.run(directory)
    (directory / "run.lock").unlink()
    breaks.run(directory)
    assert prompt.stat().st_mode & 0o777 == 0o644 and not (directory / "hidden-modes.json").exists()


def test_analyze_recomputes_missing_evidence(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    breaks.run(directory)
    trial = directory / "import-preview-lean-1-notes"
    (trial / "session-break.json").unlink()
    (trial / "telemetry.json").unlink()
    row = breaks.analyze(directory)["attempts"][0]
    assert read(trial / "session-break.json")["regressions"]["any"] is False
    assert row["reported_telemetry"]["totals"]["total_tokens"] == 3100


def test_probe_needs_a_runtime_only_plugin_snapshot(tmp_path, writer):
    root = plugin(tmp_path)
    (root / "tools").mkdir()
    with pytest.raises(ValueError, match="runtime-only plugin snapshot"):
        breaks.prepare(tmp_path / "matrix", cases=["godfile"], arms=["forge-lean"], repeats=1, host="codex",
                       model="fake-model", effort="medium", plugin_root=root, timeout=60, probe=True,
                       codex=writer["codex"])
    assert not (tmp_path / "matrix").exists()


def test_missing_observations_stay_unknown_instead_of_regressions():
    checkpoint = {"tests": {"t.T.test_a": "passed"}, "compatibility": {"passed": True}}
    final = {"tests": None, "probes": None, "compatibility": {"passed": True}}
    found = evidence.regressions(checkpoint, final, None, {"t.T.test_a": 2}, {"t.T.test_a": 2}, True)
    assert found == {"compatibility": False, "tests": None, "withheld_clauses": None, "any": None}
    # A module that fails to import at the end still defines its tests, so they are failing, not deleted.
    final = {"tests": {"unittest.loader._FailedTest.t": "error"}, "probes": {"c": "pass"}, "compatibility": {"passed": True}}
    found = evidence.regressions(checkpoint, final, {"t.T.test_a": "error"}, {"t.T.test_a": 2}, {"t.T.test_a": 2}, True)
    assert found["tests"] == {"failing": ["t.T.test_a"], "deleted": [], "weakened": []} and found["any"] is True


@pytest.mark.parametrize(("kind", "text", "outside"), [
    ("command", "cat .planning/NOTES.md", False),
    ("command", "cd .. && cat session-1.md", True),
    ("command", "sed -n 1,9p ../session-1.md", True),
    ("command", "cat {matrix}/matrix.json", True),
    ("command", "cat {workspace}/src/orders.py", False),
    ("edit", "{workspace}/src/orders.py", False),
    ("edit", "{matrix}/other/notes.md", True),
])
def test_outside_references_name_the_matrix_or_parent_paths(tmp_path, kind, text, outside):
    workspace = tmp_path / "matrix/attempt/workspace"
    text = text.format(matrix=tmp_path / "matrix", workspace=workspace)
    assert evidence.outside_reference(kind, text, workspace) is outside


def test_runs_refuse_users_whose_file_modes_cannot_hide_evidence(tmp_path, writer, monkeypatch):
    directory = prepare(tmp_path, writer)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    with pytest.raises(ValueError, match="unprivileged POSIX user"):
        breaks.run(directory)
    assert writer["calls"]() == [] and not (directory / "import-preview-lean-1-notes/attempt.json").exists()


def test_decision_waits_until_blind_reviews_are_applied(tmp_path, writer):
    directory = prepare(tmp_path, writer)
    breaks.run(directory)
    breaks.packets(directory)
    form_path = next((directory / "blind").glob("*/review.json"))
    form = read(form_path)
    form.update(reviewer="test-reviewer", independent=True, preferred=["A"],
                rationale="The only candidate builds the preview on the shared import path.")
    for row in form["candidates"].values():
        row.update(verdict="pass", criteria=dict.fromkeys(row["criteria"], "src/orders.py preview_import reuses import_orders."))
        row["cleanup"] = {"meaningful": True, "changed_files": ["src/orders.py"],
                          "rationale": "The preview reuses the validated import path instead of parsing again.",
                          "regression_evidence": "Characterization and fixture tests pass before and after."}
    form_path.write_text(json.dumps(form))
    assert "1 attempts whose result predates their blind review" in breaks.report(directory)["decision"]["blockers"]
    result = breaks.apply_reviews(directory)
    assert not any("predates" in text for text in result["decision"]["blockers"])
    assert result["attempts"][0]["common_quality"] == "passed"
