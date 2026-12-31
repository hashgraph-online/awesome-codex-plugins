"""The Direct eval arm runs beside current lean and plain; defining it runs no model trial."""
import json
import sys

import pytest

from forge_test_helpers import ROOT
from runtime_support import load_runtime
from test_coding_trials import trials
from test_trial_matrix import matrix


def test_direct_arm_rotates_with_current_lean_and_plain():
    items = matrix.schedule(["summary", "retry-queue"], ["lean"], 2, True, previous=False, direct=True)
    assert len(items) == len({row["id"] for row in items}) == 12
    for start in range(0, len(items), 3):
        assert {row["arm"] for row in items[start:start + 3]} == {"direct", "current", "plain"}
    assert [items[index]["arm"] for index in (0, 3, 6)] == ["direct", "current", "plain"]


def test_compare_direct_defaults_to_small_cases_at_lean(tmp_path, monkeypatch):
    destination = tmp_path / "comparison"
    monkeypatch.setattr(matrix.sys, "argv", ["trial_matrix", "compare", str(destination),
                                             "--model", "exact-model", "--effort", "medium", "--direct", "--repeats", "1"])
    calls = []
    monkeypatch.setattr(matrix, "run_trial", lambda *args: calls.append(args))
    assert matrix.main() == 1  # Fake calls leave every attempt pending.
    manifest = json.loads((destination / "matrix.json").read_text())
    assert set(manifest["roots"]) == {"direct", "current", "plain"}
    assert {(row["case"], row["depth"]) for row in manifest["trials"]} == {("summary", "lean"), ("retry-queue", "lean")}
    assert len(calls) == 6


@pytest.mark.parametrize("extra", [["--depths", "standard"], ["--cases", "resume"]])
def test_compare_direct_refuses_other_depths_and_resume(tmp_path, monkeypatch, extra):
    destination = tmp_path / "comparison"
    monkeypatch.setattr(matrix.sys, "argv", ["trial_matrix", "compare", str(destination),
                                             "--model", "exact-model", "--effort", "medium", "--direct", *extra])
    with pytest.raises(SystemExit):
        matrix.main()
    assert not destination.exists()


def test_run_trial_asks_the_trial_for_direct(tmp_path, monkeypatch):
    evaluator = tmp_path / "evaluator"
    (evaluator / "tools").mkdir(parents=True)
    (evaluator / "tools/coding_trials.py").write_text(
        "import json, pathlib, sys\ntrial = pathlib.Path(sys.argv[2]); trial.mkdir()\n"
        "(trial / 'argv.json').write_text(json.dumps(sys.argv))\n")
    monkeypatch.setattr(matrix, "ROOT", evaluator)
    matrix.run_trial(tmp_path, ROOT, {"id": "one", "case": "summary", "depth": "lean", "arm": "direct"}, ["unused"], 20)
    arguments = json.loads((tmp_path / "one/argv.json").read_text())
    assert "--direct" in arguments and "--plain-agent" not in arguments


def test_direct_prompt_opts_in_and_records_the_arm(tmp_path):
    trial = tmp_path / "trial"
    trials.prepare(trial, "summary", "lean", direct=True)
    prompt = (trial / "prompt.md").read_text()
    direct = ROOT.resolve() / "skills/implement/references/direct.md"  # Native, like the prompt's other paths
    assert "Direct route" in prompt and str(direct) in prompt and "task below as --request" in prompt
    assert json.loads((trial / "trial.json").read_text())["direct"] is True
    for name, depth, options in (("standard", "standard", {}), ("plain", "lean", {"plain_agent": True}),
                                 ("resume", "lean", {})):
        with pytest.raises(ValueError):
            trials.prepare(tmp_path / name, "resume" if name == "resume" else "summary", depth, direct=True, **options)
        assert not (tmp_path / name).exists()


def test_a_finished_direct_record_passes_the_trial_workflow(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    trial = tmp_path / "trial"
    trials.prepare(trial, "summary", "lean", direct=True)
    workspace = trial / "workspace"
    planning = workspace / ".planning/direct"
    check = [sys.executable, "-c", "import pathlib; assert pathlib.Path('src/flag.py').is_file()"]

    def direct(stage, *extra):
        code = forge.entrypoint.main(["direct", "--planning-dir", str(planning), "--stage", stage, *extra])
        payload = json.loads(capsys.readouterr().out)
        assert code == 0, payload

    direct("start", "--request", "Add a flag module.", "--target-dir", str(workspace))
    direct("red", "--", *check)
    (workspace / "src/flag.py").write_text("FLAG = 1\n")
    direct("green", "--", *check)
    direct("integration", "--", sys.executable, "-c", "pass")
    assert not trials.workflow_verdict(workspace, "lean")["success"]
    direct("review", "--notes", "Not reviewed: trial fixture.")
    verdict = trials.workflow_verdict(workspace, "lean")
    assert verdict["success"], verdict
    assert verdict["report"]["planning_dir"] == str(planning) and verdict["report"]["route"] == "direct"


def test_default_direct_cases_fit_direct_when_started_with_their_request():
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    for case in matrix.DIRECT_CASES:
        assert forge.direct.entry_reasons(trials.CASES[case]["request"], team=False) == [], case


@pytest.mark.parametrize(("route", "passes"), [("direct", True), ("converted", True), ("state-first", False),
                                               ("standard", False)])
def test_the_direct_arm_counts_only_records_that_used_direct(tmp_path, monkeypatch, route, passes):
    report = {"success": True, "sections_recorded_complete": True, "route": route}
    monkeypatch.setattr(trials, "execute", lambda *args: {"returncode": 0, "stdout": json.dumps(report)})
    assert trials.workflow_verdict(tmp_path, "lean", direct=True)["success"] is passes
    assert trials.workflow_verdict(tmp_path, "lean")["success"] is True
