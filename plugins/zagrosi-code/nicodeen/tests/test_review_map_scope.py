"""The review map counts its lines in plain English and lists only the change, never nicodeen's own records."""
import pytest

from forge_test_helpers import ROOT
from runtime_support import load_runtime
from test_compact_plan import make_plan
from test_proof_inputs import git, write
from test_review_map import build, change, integrate, review, saved_map


@pytest.fixture(scope="module")
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def test_one_changed_code_line_is_singular(forge):
    one = build(forge, changes=[change("src/plain.py", [1])], texts={"src/plain.py": ["x = 1"]},
                coverage={"src/plain.py": {"executed": {1}, "missing": set(), "contexts": {}}}, mutations=None)
    assert one["summary"]["measured"] == 1
    assert "unproven of 1 changed code line." in forge.review_map.render_markdown(one)
    assert "unproven of 1 changed code line ·" in forge.review_map.pr_snippet(one)
    many = build(forge)
    assert "unproven of 13 changed code lines." in forge.review_map.render_markdown(many)
    assert "unproven of 13 changed code lines ·" in forge.review_map.pr_snippet(many)


def test_plan_at_target_root_maps_only_the_change(forge, capsys, tmp_path):
    # Replays the first-task run of 2026-12-03: its brief sat at the repository root, so the plan did too.
    target = tmp_path / "repo"
    target.mkdir()
    git(target, "init", "-q")
    write(target, "src/billing.py", "def refund(amount):\n    return amount\n")
    write(target, "src/__pycache__/legacy.cpython-311.pyc", "tracked bytecode\n")
    planning = make_plan(target)
    git(target, "add", "src", "spec.md")
    git(target, "commit", "-qm", "base")
    write(target, "src/billing.py", "def refund(amount):\n    if amount < 0:\n        raise ValueError(amount)\n"
                                    "    return amount\n")
    write(target, "src/__pycache__/legacy.cpython-311.pyc", "tracked bytecode, rebuilt\n")
    write(target, "__pycache__/billing.cpython-315.pyc", "untracked bytecode\n")
    write(target, ".pytest_cache/v/cache/lastfailed", "{}\n")
    write(target, "node_modules/left-pad/index.js", "module.exports = 1;\n")
    # What nicodeen generates beside the code at a root plan, and an attestation statement, stay out.
    for name in (".nicodeen/packets/section-01-packet.md", "sections/.prompts/section-01-prompt.md",
                 ".prompts/agents/reviewer.md", "reviews/.prompts/context.md", ".nicodeen/evidence/run.intoto.json"):
        write(target, name, "generated\n")
    git(target, "add", ".nicodeen/evidence/run.intoto.json")
    # Files a user may keep at the root under names a plan also uses stay in the map, and so do a script named
    # like an environment folder and sourceless bytecode, which Python can import.
    write(target, "decisions.md", "# Team decisions\n")
    write(target, "traceability.md", "# Requirements matrix\n")
    write(target, ".nicodeen/lessons.md", "- Keep labels trimmed.\n")
    write(target, "spec.md", (target / "spec.md").read_text() + "Also trim tabs.\n")
    write(target, "bin/venv", "#!/bin/sh\nexec python3 -m venv .venv\n")
    write(target, "src/legacy.pyc", "sourceless bytecode\n")
    project = (planning, target, git(target, "rev-parse", "HEAD").strip())
    integrate(forge, capsys, project)
    code, result = review(forge, capsys, project)
    assert code == 0, result
    saved = saved_map(planning)
    assert [entry["path"] for entry in saved["files"]] == ["src/billing.py"]
    assert sorted(item["path"] for item in saved["unscored"]) == [
        ".nicodeen/lessons.md", "bin/venv", "decisions.md", "spec.md", "src/__pycache__/legacy.cpython-311.pyc",
        "src/legacy.pyc", "traceability.md"]
    names = forge.sections.check_section_progress(planning)["sections"]
    assert planning / "traceability.md" in forge.mutable_inputs.planning_records(planning, names)
    assert planning / "traceability.md" not in forge.mutable_inputs.written_records(planning, names)
