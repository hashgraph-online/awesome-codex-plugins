"""Status, next-section and postflight resume a Direct record; other workflows refuse it by name."""

import pytest

from test_direct import CHECK, FIX, RULINGS, SUITE, forge, run, started, step, workspace


def finish(run, planning, root):
    assert step(run, planning, "red", *CHECK)[0] == 0
    (root / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0


def test_status_and_next_section_resume_from_the_record(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    saved = (planning / "status.json").read_bytes()
    code, payload = run("status", "--path", str(planning))
    assert code == 0 and payload["mode"] == "direct" and payload["steps"]["red"]["outcome"] == "failed"
    assert payload["steps"]["green"] is None and payload["changed_since_status"]["changed"] == ["src/labels.py"]
    assert payload["commands"]["next"][2:] == ["direct", "--planning-dir", str(planning), "--stage", "green", "--", *CHECK]
    assert payload["notes"][-1]["heading"].split(" | ")[1:3] == ["direct", "red"]
    assert run("next-section", "--planning-dir", str(planning)) == (0, payload)
    assert (planning / "status.json").read_bytes() == saved


def test_postflight_grades_the_record(run, workspace):
    planning = started(run, workspace)
    code, payload = run("postflight", "--phase", "plan", "--planning-dir", str(planning))
    assert code == 0 and payload["workflow"] == "direct"
    code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning))
    assert code == 1 and {"direct-proof", "final-verification", "whole-change-review"} <= set(payload["blocking_gates"])
    finish(run, planning, workspace)
    assert step(run, planning, "review", notes=RULINGS)[0] == 0
    code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning))
    assert code == 0 and payload["sections_recorded_complete"] is True


@pytest.mark.parametrize("command", [
    ("plan-setup", "--file", "{planning}/brief.md"),
    ("plan-setup", "--file", "{planning}/brief.md", "--state-first"),
    ("implement-setup", "--sections-dir", "{planning}/sections"),
    ("implement-progress", "--planning-dir", "{planning}", "--section", "section-01-direct", "--stage", "started"),
    ("implement-verify", "--planning-dir", "{planning}", "--", "python", "-c", "pass"),
])
def test_other_workflows_refuse_a_direct_record(run, workspace, command):
    planning = started(run, workspace)
    (planning / "brief.md").write_text("# Labels\n\nTrim label edges.\n")
    before = sorted(path.name for path in planning.iterdir())
    saved = (planning / "status.json").read_bytes()
    code, payload = run(*(part.format(planning=planning) for part in command))
    assert code == 1 and payload["error_code"] == "direct-route" and "direct --stage" in payload["error"]
    assert sorted(path.name for path in planning.iterdir()) == before
    assert (planning / "status.json").read_bytes() == saved


def test_pretty_status_lists_steps_and_scope(forge, run, workspace, capsys):
    planning = started(run, workspace)
    finish(run, planning, workspace)
    assert forge.entrypoint.main(["status", "--pretty", "--path", str(planning)]) == 0
    text = capsys.readouterr().out
    assert "nicodeen DIRECT" in text and "Scope: 2 of 100 lines in 1 file" in text.splitlines()
    assert "  red: failed" in text and "  integration: passed" in text and "Next action: review" in text


def test_status_shows_a_debug_case_beside_the_record(run, workspace):
    planning = started(run, workspace)
    code, payload = run("debug-record", "--planning-dir", str(planning), "--target-dir", str(workspace),
                        "--symptom", "Labels keep their edges", "--", *CHECK)
    assert code == 0, payload
    code, payload = run("status", "--path", str(planning))
    assert code == 0 and payload["mode"] == "direct" and payload["debug"]["state"] == "investigating"
    assert payload["next_action"] == payload["debug"]["next_action"]
