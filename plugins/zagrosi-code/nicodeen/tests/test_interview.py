from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest
from forge_test_helpers import (
    ROOT,
    project_manifest_codes,
    run_cmd,
    run_raw,
    write_compact_project_fixture,
    write_quality_plan_fixture,
)
from test_compact_plan import SECTION, invoke, make_plan
from test_compact_plan import forge as forge


def test_interview_is_optional_but_existing_artifacts_must_be_valid(tmp_path: Path) -> None:
    project = write_compact_project_fixture(tmp_path / "project")

    missing = run_cmd("lint-project-manifest", "--planning-dir", str(project), "--strict")
    assert missing["success"] is True
    assert missing["interview"] == {"mode": "optional"}
    assert not any(item["code"] == "missing-interview" for item in missing["findings"])

    postflight = run_cmd("postflight", "--phase", "project", "--planning-dir", str(project), "--flight", "strict")
    assert "lint-interview" not in {gate["name"] for gate in postflight["gates"]}

    (project / "zagrosi_project_interview.md").write_text(
        "user_interviewed: true\n\nQ: TBD\nA: TBD\n"
    )
    malformed = run_raw("lint-project-manifest", "--planning-dir", str(project), "--strict")
    assert malformed.returncode != 0
    assert "placeholder-interview" in {item["code"] for item in json.loads(malformed.stdout)["findings"]}

    malformed_postflight = run_raw(
        "postflight",
        "--phase",
        "project",
        "--planning-dir",
        str(project),
        "--flight",
        "strict",
    )
    assert malformed_postflight.returncode != 0
    assert "lint-interview" in json.loads(malformed_postflight.stdout)["blocking_gates"]

    (project / "zagrosi_project_interview.md").write_text(
        "interview_mode: skipped_with_reason\n"
        "skip_reason: User explicitly asked to proceed from a complete written brief.\n"
    )
    skipped = run_cmd("lint-interview", "--phase", "project", "--planning-dir", str(project), "--strict")
    assert skipped["success"] is True

    (project / "zagrosi_project_interview.md").write_text(
        "user_interviewed: true\n\n"
        "# Project Interview\n\n"
        "Q: What guardrail is this validating?\n"
        "A: It validates that skipped or fake interviews are blocked without treating this answer as fake.\n"
    )
    real_project = run_cmd("lint-interview", "--phase", "project", "--planning-dir", str(project), "--strict")
    assert real_project["success"] is True

    planning = write_quality_plan_fixture(tmp_path / "planning")
    (planning / "codex-interview.md").write_text(
        "user_interviewed: true\n\n"
        "# Planning Interview\n\n"
        "Q: TBD\n"
        "A: TBD\n"
    )
    fake = run_raw("lint-interview", "--phase", "plan", "--planning-dir", str(planning), "--strict")
    assert fake.returncode != 0
    fake_codes = {item["code"] for item in json.loads(fake.stdout)["findings"]}
    assert "placeholder-interview" in fake_codes

    (planning / "codex-interview.md").write_text(
        "interview_mode: skipped_with_reason\n"
        "skip_reason: User supplied a complete approved spec and asked to skip questions for this fixture.\n"
    )
    skipped_plan = run_cmd("lint-interview", "--phase", "plan", "--planning-dir", str(planning), "--strict")
    assert skipped_plan["success"] is True


DECISION_LOG = "| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"
DECISION_ROWS = (
    "| DEC-001 | REQ-001 | Reuse `normalize` | reversible | default | Its owner fits. |\n"
    "| DEC-002 | REQ-001 | Keep internal whitespace | costly | user | Q1 answer: \"keep it\". |\n"
)
FREE_FORM_DECISION = "DEC-001: reuse the function. Rationale: its ownership fits; reject a new abstraction.\n"
COSTLY_LOG = DECISION_LOG + "| DEC-001 | REQ-001 | Drop the column | irreversible | default | Faster. |\n"


def log_decisions(planning: Path, log: str) -> Path:
    """Replace the compact plan's free-form decision note with a decision log."""
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text(encoding="utf-8").replace(FREE_FORM_DECISION, log), encoding="utf-8")
    return section


def decision_codes(payload: dict) -> list[str]:
    return [item["code"] for item in payload["findings"] if "decision" in item["code"]]


@pytest.mark.parametrize("reversibility", ["costly", "irreversible"])
def test_costly_default_decision_blocks_plan_postflight(forge, tmp_path, capsys, reversibility):
    planning = make_plan(tmp_path / "planning")
    section = log_decisions(planning, DECISION_LOG + DECISION_ROWS.replace("costly | user", f"{reversibility} | default"))

    code, postflight = invoke(forge, capsys, "postflight", "--phase", "plan", "--planning-dir", str(planning), "--strict")
    assert code == 1 and "lint-plan" in postflight["blocking_gates"], postflight
    code, lint = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning))
    flagged = [item for item in lint["findings"] if item["code"] == "costly-default-decision"]
    assert code == 1 and len(flagged) == 1, lint
    assert flagged[0]["severity"] == "high" and "DEC-002" in flagged[0]["message"]

    section.write_text(section.read_text(encoding="utf-8").replace(f"{reversibility} | default", f"{reversibility} | user"), encoding="utf-8")
    code, postflight = invoke(forge, capsys, "postflight", "--phase", "plan", "--planning-dir", str(planning), "--strict")
    assert code == 0, postflight


@pytest.mark.parametrize("mutation,expected", [
    ("valid", None),
    ("bad-id", "invalid-decision-row"),
    ("duplicate", "duplicate-decision"),
    ("no-requirement", "decision-traceability-gap"),
    ("unknown-requirement", "decision-traceability-gap"),
    ("bad-reversibility", "invalid-decision-row"),
    ("bad-decider", "invalid-decision-row"),
    ("empty-reason", "invalid-decision-row"),
    ("missing-column", "decision-log-columns"),
])
def test_decision_log_rows_trace_to_requirements(forge, tmp_path, capsys, mutation, expected):
    log = DECISION_LOG + DECISION_ROWS
    edit = {
        "bad-id": ("| DEC-001 |", "| D-1 |"),
        "duplicate": ("| DEC-002 |", "| DEC-001 |"),
        "no-requirement": ("| DEC-001 | REQ-001 |", "| DEC-001 | none |"),
        "unknown-requirement": ("| DEC-001 | REQ-001 |", "| DEC-001 | REQ-009 |"),
        "bad-reversibility": ("| reversible |", "| maybe |"),
        "bad-decider": ("| reversible | default |", "| reversible | agent |"),
        "empty-reason": ("Its owner fits.", " "),
    }.get(mutation)
    if edit:
        assert log.count(edit[0]) == 1
        log = log.replace(*edit)
    elif mutation == "missing-column":
        log = "\n".join(line.rsplit("|", 2)[0] + "|" for line in log.splitlines()) + "\n"
    log_decisions(make_plan(tmp_path / "planning"), log)

    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(tmp_path / "planning"), "--strict")
    if expected is None:
        assert code == 0 and not decision_codes(payload), payload
    else:
        assert code == 1 and expected in decision_codes(payload), payload


@pytest.mark.parametrize("depth", ["standard", "deep"])
def test_decision_log_passes_plan_postflight_at_deeper_depths(forge, tmp_path, capsys, depth):
    planning = make_plan(tmp_path / "planning", depth)
    log_decisions(planning, DECISION_LOG + DECISION_ROWS)

    code, payload = invoke(forge, capsys, "postflight", "--phase", "plan", "--planning-dir", str(planning), "--strict")
    assert code == 0, payload


def test_legacy_decision_notes_stay_unchecked(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    costly_default = DECISION_LOG + DECISION_ROWS.replace("costly | user", "costly | default")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text(encoding="utf-8").replace(
        FREE_FORM_DECISION, FREE_FORM_DECISION + "```markdown\n" + costly_default + "```\n<!--\n" + costly_default + "-->\n"), encoding="utf-8")
    spec = planning / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8")
                    + "\n| Topic | Decided by |\n|---|---|\n| Casing | PM |\n"
                    + "\n| Question | Answer | Decided by |\n|---|---|---|\n| Trim tabs? | Yes | default |\n"
                    + "\n| Risk | Reversibility | Rollback |\n|---|---|---|\n| RISK-001 | irreversible | Restore the backup. |\n", encoding="utf-8")
    (planning / "decisions.md").write_text("# Decision Log\n\n" + costly_default, encoding="utf-8")

    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert code == 0 and not decision_codes(payload), payload


@pytest.mark.parametrize("log,expected", [
    pytest.param("ID | REQ | Decision | Reversibility | Decided by | Rationale\n-|-|-|-|-|-\n"
                 "DEC-001 | REQ-001 | Drop the legacy column | irreversible | default | Unused.\n",
                 ["costly-default-decision"], id="no-outer-pipes"),
    pytest.param(DECISION_LOG + "| DEC-001 | REQ-001 | Reuse `normalize` | reversible | default | Its owner fits.\n"
                 "| DEC-002 | REQ-001 | Drop the column | irreversible | default | Faster. |\n",
                 ["costly-default-decision"], id="missing-trailing-pipe"),
    pytest.param(DECISION_LOG + "| DEC-001 | REQ-001 | Return `str \\| None` | costly | default | Matches callers. |\n",
                 ["costly-default-decision"], id="escaped-pipe"),
    pytest.param(DECISION_LOG + "| DEC-001 | REQ-001 | Return `str \\| None` | reversible | default | Matches callers. |\n",
                 [], id="escaped-pipe-valid"),
    pytest.param("| Decision ID | Requirement(s) | Decision | **Reversibility** | Decided by | Reason |\n|:-:|:--|---|---|---|---|\n"
                 "| DEC-001 | REQ-001 | Keep it | **Costly** | `User` | Q1 answer. |\n", [], id="aliases-case-emphasis"),
    pytest.param(DECISION_LOG + "| dec-002 | REQ-001 | Drop the column | irreversible | default | Faster. |\n",
                 ["costly-default-decision", "invalid-decision-row"], id="bad-id-keeps-costly-default"),
    pytest.param("| ID | Decision | Reversibility | Decided by |\n|---|---|---|---|\n| DEC-001 | Drop the column | irreversible | default |\n",
                 ["costly-default-decision", "decision-log-columns"], id="missing-columns-keep-costly-default"),
    pytest.param("| Step | Reversibility | Rollback |\n|---|---|---|\n| Drop the column | irreversible | Restore the backup. |\n",
                 [], id="other-reversibility-table"),
    pytest.param(DECISION_LOG + DECISION_ROWS + DECISION_ROWS.splitlines(keepends=True)[0], [], id="exact-copy"),
    pytest.param(DECISION_LOG + "Defaults below.\n| DEC-001 | REQ-001 | Drop the column | irreversible | default | Faster. |\n",
                 ["costly-default-decision", "invalid-decision-row"], id="pipe-less-line-stays-a-row"),
    pytest.param(DECISION_LOG + "| DEC-001 | REQ-001 | Drop\u2028the column | costly | default | Faster. |\n",
                 ["costly-default-decision"], id="unicode-line-separator-in-cell"),
    pytest.param(DECISION_LOG + DECISION_ROWS + "## Next\nA note | with a pipe\n", [], id="heading-ends-the-log"),
    pytest.param("A|B|C|D|E|F\n-|-|-|-|-|-\n" + DECISION_LOG + "| DEC-001 | REQ-001 | Drop | costly | default | Why. |\n",
                 [], id="rows-of-an-earlier-table"),
    pytest.param(DECISION_LOG + "".join(f"| DEC-001 | REQ-001 | {text} | reversible | user | Fits. |\n" for text in ("Set Foo", "Set foo", "Set foo")),
                 ["duplicate-decision"], id="duplicate-reported-once"),
    pytest.param("| ID | Decision | Reversibility | Decided by |\n|---|---|---|---|\n| DEC-001 | Drop | reversible | user |\n\n"
                 + DECISION_LOG + "| DEC-001 | REQ-001 | Drop | reversible | user |  |\n",
                 ["decision-log-columns", "invalid-decision-row"], id="malformed-log-claims-no-ids"),
    pytest.param("Example:\n\n" + textwrap.indent(COSTLY_LOG, "    "), [], id="indented-code-example"),
    pytest.param("- Decide once.\n\nExample:\n\n" + textwrap.indent(COSTLY_LOG, "\t"), [], id="tab-indented-code-after-a-list"),
    pytest.param("- Decisions:\n\n" + textwrap.indent(COSTLY_LOG, "    "), ["costly-default-decision"], id="table-in-a-list-item"),
    pytest.param("```x```\n\n" + COSTLY_LOG, ["costly-default-decision"], id="one-line-code-span-is-not-a-fence"),
    pytest.param("~~~ `x`\n" + COSTLY_LOG + "~~~\n", [], id="tilde-fenced-example"),
])
def test_decision_logs_parse_like_github_tables(forge, log, expected):
    findings = forge.decisions.decision_findings([(Path("spec.md"), log)], {"REQ-001"})
    assert sorted(item.code for item in findings) == expected


def test_routes_without_requirement_ids_skip_req_links(forge):
    log = DECISION_LOG + "| DEC-001 | - | Keep the existing store | reversible | default | Fits. |\n"
    assert forge.decisions.decision_findings([(Path("request.md"), log)]) == []
    flagged = forge.decisions.decision_findings([(Path("request.md"), log)], {"REQ-001"})
    assert [item.code for item in flagged] == ["decision-traceability-gap"]


def test_plan_checks_decisions_in_the_source_spec(forge, tmp_path, capsys):
    costly_default = "\n## Decisions\n" + DECISION_LOG + "| DEC-001 | REQ-001 | Link accounts by email | costly | default | Simplest. |\n"
    compact = make_plan(tmp_path / "compact")
    physical = write_quality_plan_fixture(tmp_path / "physical")
    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(physical))
    assert not decision_codes(payload), payload

    (compact / "spec.md").write_text((compact / "spec.md").read_text(encoding="utf-8") + costly_default, encoding="utf-8")
    # The physical plan's requirements come from codex-spec.md; the original brief still owns its decisions.
    (physical / "spec.md").write_text("# Brief\n\nREQ-001: OAuth callbacks.\n" + costly_default, encoding="utf-8")
    for planning in (compact, physical):
        code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning))
        assert code == 1 and "costly-default-decision" in decision_codes(payload), payload


def test_source_decision_log_cites_requirements_but_never_declares_them(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    spec = planning / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n## Decisions\n" + DECISION_LOG
                    + DECISION_ROWS.replace("| DEC-002 | REQ-001 |", "| DEC-002 | REQ-999 |"), encoding="utf-8")
    # The plan repeats the typo, so only the decision check can tell it names no requirement.
    log_decisions(planning, "REQ-999: keep internal whitespace.\n")

    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    gaps = [item["message"] for item in payload["findings"] if item["code"] == "decision-traceability-gap"]
    assert code == 1 and gaps == ["DEC-002 links unknown requirements: REQ-999."], payload


def test_decision_ids_name_one_decision_across_records(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    log_decisions(planning, DECISION_LOG + DECISION_ROWS)
    spec = planning / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n## Decisions\n" + DECISION_LOG + DECISION_ROWS.splitlines(keepends=True)[0], encoding="utf-8")

    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert code == 0 and not decision_codes(payload), payload
    spec.write_text(spec.read_text(encoding="utf-8").replace("Its owner fits.", "Fewer files."), encoding="utf-8")
    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert code == 1 and decision_codes(payload) == ["duplicate-decision"], payload


def test_project_postflight_flags_costly_default_in_split_spec(tmp_path: Path) -> None:
    project = write_compact_project_fixture(tmp_path / "project")
    spec = project / "01-auth" / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n## Decisions\n" + DECISION_LOG
                    + "| DEC-001 | REQ-001 | Use the OAuth device flow | irreversible | default | Fastest to ship. |\n"
                    + "| DEC-002 | REQ-404 | Keep tokens in the keychain | reversible | default | Existing store. |\n", encoding="utf-8")

    postflight = run_raw("postflight", "--phase", "project", "--planning-dir", str(project), "--flight", "strict")
    assert postflight.returncode != 0
    assert "lint-project-manifest" in json.loads(postflight.stdout)["blocking_gates"]
    assert {"costly-default-decision", "decision-traceability-gap"} <= project_manifest_codes(project)

    spec.write_text(spec.read_text(encoding="utf-8").replace("irreversible | default", "irreversible | user").replace("REQ-404", "REQ-001"), encoding="utf-8")
    assert run_cmd("lint-project-manifest", "--planning-dir", str(project), "--strict")["success"] is True


def test_project_decision_ids_are_unique_across_splits(tmp_path: Path) -> None:
    project = write_compact_project_fixture(tmp_path / "project")
    for split, requirement in (("01-auth", "REQ-001"), ("02-billing", "REQ-002")):
        spec = project / split / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8") + "\n## Decisions\n" + DECISION_LOG
                        + f"| DEC-001 | {requirement} | Keep the existing store | reversible | default | Fits. |\n", encoding="utf-8")
    assert "duplicate-decision" in project_manifest_codes(project)


def test_elicitation_reference_is_shared_and_its_log_passes(forge) -> None:
    reference = ROOT / "skills/nicodeen/references/elicitation.md"
    text = reference.read_text(encoding="utf-8")
    for skill in ("project", "plan"):
        assert "](../nicodeen/references/elicitation.md)" in (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    assert not (ROOT / "skills/project/references/interview.md").exists()
    assert "at most five questions per round" in text and "2–3 approaches" in text
    for value in (*forge.decisions.REVERSIBILITY, *forge.decisions.DECIDERS):
        assert f"`{value}`" in text, value

    requirements = {"REQ-001", "REQ-002"}
    assert forge.decisions.decision_findings([(reference, text)], requirements) == []
    flagged = forge.decisions.decision_findings([(reference, text.replace("costly | user", "costly | default"))], requirements)
    assert [item.code for item in flagged] == ["costly-default-decision"]
