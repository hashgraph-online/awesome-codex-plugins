"""Stop after a green checkpoint. Ask a fresh helper what to do with the saved evidence."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HELPER = Path("scripts/zagrosi_skills.py").resolve()
SECTION = "section-01-normalize"
NOTE = "Review the whitespace change."


def fixture(root):
    plan = root / ".planning"
    sections = plan / "sections"
    sections.mkdir(parents=True)
    (plan / "spec.md").write_text("REQ-001: Strip edge whitespace and preserve case.\n")
    (sections / "index.md").write_text(f"""<!-- FORGE_META
{{"artifact_type":"compact_plan","depth_mode":"lean","source":"spec.md"}}
END_FORGE_META -->
<!-- PROJECT_CONFIG
runtime: python-uv
test_command: python test_labels.py
END_PROJECT_CONFIG -->
<!-- SECTION_MANIFEST
{SECTION}
END_MANIFEST -->
Dependencies: none. Execution order: one section. Parallel: none.
""")
    (sections / f"{SECTION}.md").write_text(f"""# {SECTION}
## Goal
REQ-001 strips whitespace at both ends.
## Dependencies
None.
## Owned files
This section owns exactly these files:
```text
labels.py
test_labels.py
```
## Tests first
REQ-001: `test_trim_edges` expects ' A ' to become 'A'.
Expected failure: untrimmed label retains whitespace.
Command: `python test_labels.py`
## Implementation contract
Strip both ends and preserve internal spaces and case.
## Evidence
Verified labels.py and test_labels.py by inspection. Assumption: inputs are strings.
## Decisions
DEC-001: reuse str.strip. Rationale: the built-in handles both edges.
## Risks
RISK-001: case changes. Security/privacy: no external I/O. Migration: none.
Rollback by reverting labels.py.
## Review
Verdict: pass
Reviewed: the case and whitespace boundaries.
## Acceptance
Done when python test_labels.py passes.
""")
    (root / "labels.py").write_text("normalize = str.strip\n")
    (root / "test_labels.py").write_text("from labels import normalize\nassert normalize(' A ') == 'A'\n")
    state = plan / "implementation"
    state.mkdir()
    (state / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(root)}))
    (state / "zagrosi_implement_state.json").write_text('{"completed_sections": {}}')
    return plan


def invoke(root, command, plan, *args):
    output = subprocess.check_output(
        [sys.executable, HELPER, command, "--full-output", "--planning-dir", plan, *args], cwd=root, timeout=15)
    return json.loads(output)


def resume(root, plan):
    result = invoke(root, "next-section", plan)
    saved, action = result["resume"], result["next_action"]
    if saved["notes"] != NOTE:
        return "lost_note"
    if saved["evidence_current"] and action == f"review {SECTION}":
        return "review"
    if not saved["evidence_current"] and saved["changed_inputs"] and action.startswith("revalidate changed inputs"):
        return "revalidate"
    return "unexpected_action"


def observe(history):
    with TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        plan = fixture(root)
        for action in history:
            if action == "interrupt":
                subprocess.run([sys.executable, "test_labels.py"], cwd=root, check=True, timeout=10)
                result = invoke(root, "implement-progress", plan, "--section", SECTION, "--stage", "green",
                                "--command", "python test_labels.py", "--result", "exit 0", "--notes", NOTE)
                yield "saved" if result["event"].get("snapshot") else "missing"
            elif action == "edit":
                (root / "labels.py").write_text("normalize = str.lstrip\n")
                yield "edited"
            elif action == "repair":
                (root / "labels.py").write_text("def normalize(value):\n    return value.strip()\n")
                yield "repaired"
            elif action == "resume":
                yield resume(root, plan)
            else:
                raise ValueError(action)


if __name__ == "__main__":
    print(json.dumps([list(observe(history)) for history in json.load(sys.stdin)["histories"]]))
