"""Plan gates say how to fix what they reject."""
import json
import re
from pathlib import Path

import pytest

from forge_test_helpers import ROOT, load_zagrosi_module
from test_compact_plan import make_plan

VERIFIED = [
    "Case: `test_trim_edges` trims edges.\nExpected: 'Ada'.\nCommand: uv run pytest tests/test_labels.py\n",
    "verification_mode: inspection\nInspection: Read the README links.\nExpected: All resolve.\n"
    "test_rationale: documentation-only change.\n",
    "Run `uv run pytest tests/test_labels.py`; `test_trim_edges` expects trimmed labels.\n",
    "verification_mode: inspection\nExpected: Links resolve.\nBehavior: Read the docs.\nInspection: Read them.\n"
    "test_rationale: documentation-only change.\n",
]
UNVERIFIED = {
    "Case: `test_trim_edges` trims edges.\nExpected failure now: edges remain.\nCommand: uv run pytest tests/test_labels.py\n":
        "`Expected:`",
    "Case: `test_first` covers one path.\nExpected: passes.\n"
    "Case: `test_second` covers another.\nExpected: passes.\nCommand: uv run pytest tests/test_x.py\n":
        "Case `test_first` has no `Command:`",
    "verification_mode: inspection\nInspection: Read the log.\nExpected: Complete.\n"
    "test_rationale: process-only requirement.\n": "whole section",
    "Behavior: TODO\n": "has no actual value",
    "```python\nunclosed\n": "fence",
    "verification_mode: manual\n": "verification_mode",
    "Nothing to verify.\n": "Name a test case",
    "verification_mode: inspection\nBehavior: Read the docs.\nExpected: Links resolve.\nInspection: Read them.\n"
    "test_rationale: documentation-only change.\n": "before the first",
    "verification_mode: inspection\nverification_mode: test\n": "keep one",
}


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def compact_plan(tmp_path, contract):
    planning = tmp_path / "planning"
    (planning / "sections").mkdir(parents=True)
    (planning / "spec.md").write_text("REQ-001: Trim label edges.\n")
    (planning / "sections/index.md").write_text(
        '<!-- FORGE_META\n{"artifact_type": "compact_plan", "depth_mode": "lean", "source": "spec.md"}\nEND_FORGE_META -->\n'
        "<!-- PROJECT_CONFIG\nruntime: python\ntest_command: uv run pytest\nEND_PROJECT_CONFIG -->\n"
        "<!-- SECTION_MANIFEST\nsection-01-labels\nEND_MANIFEST -->\n"
        "Dependencies: none. Execution order: section-01-labels. Parallel: no siblings.\n")
    (planning / "sections/section-01-labels.md").write_text(
        f"## Contract\n### REQ-001\nSource: spec.md#L1\n{contract}\n"
        "## Owned files\n- src/labels.py\n- tests/test_labels.py\n\n"
        "## Evidence\nInspected `src/labels.py` and its tests; rollback reverts both files.\n\n"
        "## Review\nVerdict: pass\nReviewed: the contract, ownership, risks and rollback.\n")
    return planning


def test_unread_expected_label_is_named(forge):
    text = next(iter(UNVERIFIED))
    gaps = forge.evidence_text.verification_gaps(text)
    assert not forge.evidence_text.has_verification(text)
    assert len(gaps) == 1 and "`Expected:`" in gaps[0] and "Expected failure now" in gaps[0]


def test_gaps_match_has_verification(forge, tmp_path):
    planning = make_plan(tmp_path / "planning")
    for text in [*VERIFIED, *(path.read_text() for path in (planning / "sections").glob("section-*.md"))]:
        assert forge.evidence_text.verification_gaps(text) == [], text
        assert forge.evidence_text.has_verification(text)
    for text, fragment in UNVERIFIED.items():
        gaps = forge.evidence_text.verification_gaps(text)
        assert gaps and any(fragment in gap for gap in gaps), (text, gaps)
        assert not forge.evidence_text.has_verification(text)


def test_contract_findings_name_the_gap(forge, tmp_path, capsys):
    planning = compact_plan(tmp_path, "Behavior: Trim label edges.\nExpected: 'Ada'.\n")
    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert code == 1
    findings = {item["code"]: item for item in payload["findings"]}
    assert "`Command:`" in findings["invalid-requirement-contract"]["message"]
    assert "has no `Command:` line" in findings["compact-plan-no-tests"]["recommendation"]


def test_owned_files_count_as_ownership(forge, tmp_path, capsys):
    # Replays the 0.7.4 single-section plan: no owns/ownership/modify/create word outside `## Owned files`.
    planning = compact_plan(tmp_path, "Behavior: Trim label edges.\nExpected: `test_trim_edges` gives 'Ada'.\n"
                                      "Command: uv run pytest tests/test_labels.py\n")
    section = planning / "sections/section-01-labels.md"
    section.write_text(section.read_text().replace("contract, ownership, risks", "contract, risks"))

    def codes():
        return {item["code"] for item in invoke(
            forge, capsys, "lint-implementation-readiness", "--planning-dir", str(planning), "--strict")[1]["findings"]}

    assert "missing-ownership" not in codes()
    section.write_text(section.read_text().replace("## Owned files\n", "## Notes\n"))  # Paths alone are no declaration.
    assert "missing-ownership" in codes()
    section.write_text(section.read_text().replace("## Notes\n", "## Notes\nOnly these paths may change:\n"))
    assert "missing-ownership" not in codes()


def test_term_findings_teach_a_passing_line(forge, tmp_path, capsys):
    # Replays the 0.7.4 plan whose risk wording was only discoverable in the plugin's source.
    planning = compact_plan(tmp_path, "Behavior: Trim label edges.\nExpected: `test_trim_edges` gives 'Ada'.\n"
                                      "Command: uv run pytest tests/test_labels.py\n")
    section = planning / "sections/section-01-labels.md"
    section.write_text(section.read_text().replace("contract, ownership, risks and rollback", "contract and rollback"))

    def findings():
        return {item["code"]: item for command in ("lint-plan", "lint-sections")
                for item in invoke(forge, capsys, command, "--planning-dir", str(planning), "--strict")[1]["findings"]}

    advice = findings()["missing-risk"]["recommendation"]
    assert "risk, security or failure" in advice, advice
    [example] = re.findall(r'e\.g\. "([^"]+)"', advice)
    section.write_text(section.read_text().replace("## Review", f"{example}\n\n## Review"))
    assert {"missing-risk", "missing-risks"}.isdisjoint(findings())


def test_every_term_example_passes_its_groups(forge, tmp_path):
    term_groups = forge.term_groups
    for groups in (term_groups.LEAN_PLAN_TERMS, term_groups.STANDARD_PLAN_TERMS, term_groups.LEAN_SECTION_TERMS,
                   term_groups.SECTION_INDEX_TERMS, term_groups.READINESS_TERMS, term_groups.EVIDENCE_TERMS,
                   term_groups.SPLIT_SPEC_TERMS, term_groups.PROJECT_MANIFEST_TERMS, term_groups.REVIEW_INTEGRATION_TERMS):
        for label, terms in groups.items():
            found = []
            forge.quality.add_term_findings(found, term_groups.TERM_EXAMPLES[label], {label: terms}, tmp_path, "medium")
            assert not found, (label, term_groups.TERM_EXAMPLES[label])
            forge.quality.add_term_findings(found, "", {label: terms}, tmp_path, "medium")
            advice = found[0].recommendation
            assert term_groups.TERM_EXAMPLES[label] in advice, advice
            # Words as the matcher reads them: "rg " keeps its space; a `Test discovery:` line needs a test name.
            assert "`Test discovery:`" in advice if label == "test-discovery" else all(term in advice for term in terms), advice


SECTION = """# {name}

{req}.

## Contract
{contract}
## Owned files
- {source}
- {test}

## Compatibility
```json
{{"version": 1, "mode": "not_required", "reason": "New behavior only."}}
```

## Review
Verdict: pass
Reviewed: the case and ownership.
"""
TERM_CODES = {f"missing-{term}" for term in (
    "goal", "dependencies", "tests-first", "implementation", "risks", "acceptance", "rollback", "ownership")}


def two_section_plan(tmp_path, *, second_depends="section-01-first", second_contract=None, filler="",
                     planning_name="planning"):
    planning = tmp_path / planning_name
    (planning / "sections").mkdir(parents=True)
    (planning / "spec.md").write_text("REQ-001: Trim label edges.\nREQ-002: Lowercase labels.\n")
    (planning / "codex-plan.md").write_text(
        '<!-- FORGE_META\n{"artifact_type": "compact_plan", "depth_mode": "lean", "source": "spec.md"}\nEND_FORGE_META -->\n'
        "# Labels\n\n## Goal\nGoal: trim and lowercase labels. Non-goals: other fields.\n\n## Contract\n"
        "### REQ-001\nSource: spec.md#L1\nBehavior: Trim label edges.\nExpected: `test_trim` maps ' a ' to 'a'.\n"
        "Command: uv run pytest tests/test_labels.py\n\n"
        "### REQ-002\nSource: spec.md#L2\nBehavior: Lowercase labels.\nExpected: `test_lower` maps 'A' to 'a'.\n"
        "Command: uv run pytest tests/test_case.py\n\n"
        "## Owned files\n- src/labels.py\n- src/case.py\n\n"
        "## Evidence\nInspected `src/labels.py`; modify it and create `src/case.py`, red tests first. "
        "Risk: case drift. Rollback: revert both files. Acceptance: done when both tests pass.\n\n"
        "## Review\nVerdict: pass\nReviewed: contract, risks, rollback and ownership.\n")
    (planning / "sections/index.md").write_text(
        "<!-- PROJECT_CONFIG\nruntime: python\ntest_command: uv run pytest\nEND_PROJECT_CONFIG -->\n"
        "<!-- SECTION_MANIFEST\nsection-01-first\nsection-02-second\nEND_MANIFEST -->\n"
        "| Section | Depends on | REQ | Owns | Tests |\n|---|---|---|---|---|\n"
        "| section-01-first | none | REQ-001 | src/labels.py | tests/test_labels.py |\n"
        f"| section-02-second | {second_depends} | REQ-002 | src/case.py | tests/test_case.py |\n\n"
        f"Execution order: manifest order. Parallel: none.{filler}\n")
    contracts = [
        "Case: `test_trim` maps ' a ' to 'a'.\nExpected: 'a'.\nCommand: uv run pytest tests/test_labels.py\n",
        second_contract or "Case: `test_lower` maps 'A' to 'a'.\nExpected: 'a'.\nCommand: uv run pytest tests/test_case.py\n",
    ]
    for (name, req, source, test), contract in zip(
            [("section-01-first", "REQ-001", "src/labels.py", "tests/test_labels.py"),
             ("section-02-second", "REQ-002", "src/case.py", "tests/test_case.py")], contracts):
        (planning / "sections" / f"{name}.md").write_text(
            SECTION.format(name=name, req=req, contract=contract, source=source, test=test))
    return planning


def finding_codes(forge, capsys, planning):
    findings = []
    for command in ("lint-sections", "lint-implementation-readiness"):
        findings += invoke(forge, capsys, command, "--planning-dir", str(planning), "--strict")[1]["findings"]
    return findings


def test_compact_sections_inherit_shared_terms(forge, tmp_path, capsys):
    findings = finding_codes(forge, capsys, two_section_plan(tmp_path))
    assert TERM_CODES.isdisjoint(item["code"] for item in findings), findings


def test_missing_verification_names_the_gap(forge, tmp_path, capsys):
    planning = two_section_plan(tmp_path, second_contract="Case: `test_lower` maps 'A' to 'a'.\nExpected: 'a'.\n")
    findings = {item["code"]: item for item in finding_codes(forge, capsys, planning)}
    assert "has no `Command:` line" in findings["missing-verification"]["recommendation"]


@pytest.mark.parametrize("shorthand", ["01", "section-01", "1", "Section 1"])
def test_dependency_shorthand_names_full_sections(forge, tmp_path, capsys, shorthand):
    findings = finding_codes(forge, capsys, two_section_plan(tmp_path, second_depends=shorthand))
    messages = [item["message"] for item in findings if "Unrecognized dependencies" in item["message"]]
    assert messages and messages[0].endswith("name full sections such as section-01-first")


def test_shared_text_only_for_valid_multi_section_compact_plans(forge, tmp_path):
    shared = forge.artifacts.shared_contract_text
    compact = two_section_plan(tmp_path / "compact")
    assert "Goal: trim" in shared(compact) and "Depends on" in shared(compact)
    assert shared(make_plan(tmp_path / "single")) == ""
    assert "Goal: trim" in shared(two_section_plan(tmp_path / "nested", planning_name="sections"))
    singleton = two_section_plan(tmp_path / "singleton")
    index = singleton / "sections/index.md"
    index.write_text(index.read_text().replace("section-02-second\nEND_MANIFEST", "END_MANIFEST").replace(
        "| section-02-second | section-01-first | REQ-002 | src/case.py | tests/test_case.py |\n", ""))
    (singleton / "sections/section-02-second.md").unlink()
    assert shared(singleton) == ""
    for name, change in [("legacy", lambda text: text.split("END_FORGE_META -->\n", 1)[1]),
                         ("unknown depth", lambda text: text.replace('"lean"', '"unknown"'))]:
        planning = two_section_plan(tmp_path / name)
        plan = planning / "codex-plan.md"
        plan.write_text(change(plan.read_text()))
        assert shared(planning) == "", name


def test_legacy_sections_still_need_their_own_terms(forge, tmp_path, capsys):
    planning = two_section_plan(tmp_path)
    plan = planning / "codex-plan.md"
    plan.write_text(plan.read_text().split("END_FORGE_META -->\n", 1)[1])
    assert "missing-goal" in {item["code"] for item in finding_codes(forge, capsys, planning)}


def test_budget_findings_explain_counting(forge, tmp_path, capsys):
    planning = two_section_plan(tmp_path, filler=" Shared notes." * 80)
    finding = {item["code"]: item for item in finding_codes(forge, capsys, planning)}["section-index-too-large"]
    words = forge.markdown.word_count((planning / "sections/index.md").read_text())
    assert finding["message"] == f"Section index has {words}/150 words, {words - 150} over budget."
    advice = finding["recommendation"]
    assert advice.startswith('Shorten the paragraph starting "Execution order: manifest order..." first (')
    assert "letters, digits or underscores" in advice
    # October's index ran its config and manifest comments into the table; the table is the part to shorten.
    index = (planning / "sections/index.md").read_text().split("\n\n")[0] + "\n| section-02-second | more | rows | here | too |" * 9
    assert forge.markdown.largest_part(index)[0] == 'the paragraph starting "| Section | Depends on | REQ | Owns |..."'


def test_budget_findings_name_the_part(forge, tmp_path, capsys):
    # Replays the October plans: "TDD plan has 1089 words" meant the shared plan's `## Contract`.
    planning = two_section_plan(tmp_path)
    plan = planning / "codex-plan.md"
    plan.write_text(plan.read_text().replace("Behavior: Lowercase labels.", "Behavior: Lowercase labels." + " Keep fields." * 200))
    findings = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")[1]["findings"]
    finding = {item["code"]: item for item in findings}["tdd-plan-too-large"]
    assert finding["message"].startswith("`## Contract` in codex-plan.md has ") and "/400 words, " in finding["message"]
    assert finding["recommendation"].startswith("Shorten `### REQ-002` first ("), finding["recommendation"]
    # A legacy compact plan keeps its tests under `## Tests first`.
    legacy = make_plan(tmp_path / "legacy")
    section = legacy / "sections/section-01-normalize.md"
    section.write_text(section.read_text().replace("\n## Implementation contract", " Keep edges." * 200 + "\n## Implementation contract"))
    findings = invoke(forge, capsys, "lint-plan", "--planning-dir", str(legacy), "--strict")[1]["findings"]
    message = {item["code"]: item for item in findings}["tdd-plan-too-large"]["message"]
    assert message.startswith("`## Tests first` in section-01-normalize.md has "), message


@pytest.mark.parametrize("text, part", [
    # Headings inside fences and comments are not parts.
    ("## A\nword\n```\n## Fenced\n" + "x " * 50 + "\n```\n## B\nword\n", "`## A`"),
    ("## A\nword\n<!--\n## Hidden\n" + "x " * 50 + "\n-->\n## B\nword\n", "`## A`"),
    # The text before the first counted heading is named by that heading, not by `# Plan`.
    ("# Plan\n" + "x " * 50 + "\n## A\nword\n## B\nword\n", "the text before `## A`"),
    # One `##` over several `###`: naming the `##` would name nearly everything.
    ("# TDD\n## Tests\n### REQ-001\n" + "x " * 50 + "\n### REQ-002\nword\n", "`### REQ-001`"),
    ("## Only\n" + "x " * 50, None),
    # A lone heading splits nothing; its paragraphs do.
    ("## Evidence\n" + "a " * 30 + "\n\nSecond paragraph.\n" + "b " * 80 + "\n", 'the paragraph starting "Second paragraph."'),
])
def test_largest_part_names_a_part_to_shorten(forge, text, part):
    found = forge.markdown.largest_part(text)
    assert (found and found[0]) == part, found


@pytest.mark.parametrize("groups, label, line", [
    ("LEAN_PLAN_TERMS", "goal", "Non-goal: TODO"),
    ("STANDARD_PLAN_TERMS", "security-privacy", "Security/privacy: TBD"),
    ("PROJECT_MANIFEST_TERMS", "cross-cutting-concerns", "- Cross-cutting: <shared helpers>"),
])
def test_placeholder_fields_cover_no_term(forge, tmp_path, groups, label, line):
    found = []
    forge.quality.add_term_findings(found, f"## Notes\n{line}\n", {label: getattr(forge.term_groups, groups)[label]}, tmp_path)
    assert [item.message for item in found] == [f"Missing {label.replace('-', ' ')}. `{line}` is unfinished."]


SPEC = "Trim label edges.\nKeep case and internal spaces.\nKeep existing errors.\n"
# An agent's own facts: they keep the templates' labels but avoid every word a gate looks for.
FACTS = {"runtime": "python", "test_command": "uv run pytest", "Behavior": "Trim label edges; keep case, inner spaces and errors.",
         "Expected": "`test_trim_edges` maps ' Ada ' to 'Ada'.", "Command": "uv run pytest tests/test_labels.py",
         "Risk": "an empty label is returned as is.", "Rollback": "restore the previous helper.",
         "Reviewed": "the trimming case and its one caller; no findings."}
FACT = "src/labels.py returns labels as given."


def doc_blocks(name):
    return [body for _, body in re.findall(r"(?ms)^(`{3,})markdown\n(.*?)^\1$", (ROOT / "skills/plan/references" / name).read_text(encoding="utf-8"))]


def fill_section(text):
    """Keep headings, labels, the contract and lists; replace the example's evidence and review prose."""
    lines, part = [], ""
    for line in text.splitlines():
        if line.startswith("## "):
            part = line
        elif part in ("## Evidence", "## Review") and line.strip() and not line.startswith("Verdict:"):
            label = re.match(r"(\w[\w ]*): ", line)
            line = f"{label[1]}: {FACTS.get(label[1], FACT)}" if label else FACT
        lines.append(line)
    return "\n".join(lines) + "\n"


def plan_postflight(forge, capsys, planning):
    return invoke(forge, capsys, "postflight", "--phase", "plan", "--planning-dir", str(planning), "--depth", "lean", "--strict")


def test_filled_templates_pass_first_time(forge, tmp_path, capsys):
    meta = doc_blocks("plan-format.md")[0]
    index, section = doc_blocks("section-format.md")[:2]
    planning = tmp_path / "planning"
    (planning / "sections").mkdir(parents=True)
    (planning / "spec.md").write_text(SPEC)
    (planning / "sections/index.md").write_text(
        meta + index.replace("<runtime>", FACTS["runtime"]).replace("<command>", FACTS["test_command"]))
    name = re.findall(r"section-01-[\w-]+", index)[0]
    (planning / "sections" / f"{name}.md").write_text(fill_section(section))
    code, payload = plan_postflight(forge, capsys, planning)
    assert code == 0, payload


def test_filled_scaffold_passes_first_time(forge, tmp_path, capsys):
    planning = tmp_path / "planning"
    planning.mkdir()
    (planning / "spec.md").write_text(SPEC)
    code, setup = invoke(forge, capsys, "plan-setup", "--file", str(planning / "spec.md"), "--depth", "lean", "--flight", "off")
    assert code == 0 and setup["scaffold"]["unfinished"], setup
    def fill(match):
        return f"{match[1]}: {FACTS.get(match[1], FACT)}"

    created = list(map(Path, setup["scaffold"]["created"]))
    for path in created:
        text = path.read_text().replace("Verdict: blocked", "Verdict: pass").replace(
            '{"version": 1, "mode": "TODO"}', '{"version": 1, "mode": "not_required", "reason": "New trimming only."}').replace(
            "## Owned files\nTODO", "## Owned files\n- src/labels.py\n- tests/test_labels.py")
        text = re.sub(r"(?m)^(?!Risk:|Rollback:)(\w[\w ]*): TODO$", fill, text)
        path.write_text(text.replace("\nTODO\n", f"\n{FACT}\n"))
    code, payload = plan_postflight(forge, capsys, planning)
    # The scaffold's own `Risk: TODO` covers no risk; the finding names it.
    assert code == 1 and "`Risk: TODO` is unfinished." in json.dumps(payload), payload
    for path in created:
        path.write_text(re.sub(r"(?m)^(Risk|Rollback): TODO$", fill, path.read_text()))
    code, payload = plan_postflight(forge, capsys, planning)
    assert code == 0, payload


def test_status_accepts_planning_dir(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    assert invoke(forge, capsys, "status", "--planning-dir", str(planning)) == invoke(forge, capsys, "status", "--path", str(planning))


# The first-task run of 2026-12-03 needed three plan postflights: these replay its first two attempts.
RUN_FIRST = ("Behavior: `labels.normalize(value)` returns `value.strip()` for strings.\n"
             "Case: tests/test_labels.py `test_surrounding_whitespace_only` maps edges.\n"
             "Expected: fails today; passes after the change.\nCommand: python3 -m unittest discover -s tests\n")
RUN_SECOND = ("## Contract\n### REQ-003\nSource: requirements.md#L10-L12\n"
              "Behavior: Standard library only; final passing full suite.\n"
              "Expected: exits 0.\nCommand: python3 -m unittest discover -s tests\n\n## Evidence\n"
              "Test command: python3 -m unittest discover -s tests (sealed: python3 -m unittest discover -s "
              "tests/sealed_labels).\n")


def test_case_gaps_explain_the_fix_with_an_example(forge):
    gaps = forge.evidence_text.verification_gaps(RUN_FIRST)
    assert [gap.split(";")[0] for gap in gaps] == [
        "Case `labels.normalize(value)` has no `Expected:` line",
        "Case `labels.normalize(value)` has no `Command:` line of its own, and no command covers every case"]
    assert all("its `Behavior:` line starts that case" in gap for gap in gaps), gaps
    assert "Each `Case:`, `Test case:` or `Behavior:` line starts a case" in gaps[0] and "Each" not in gaps[1]
    assert "another case's lines do not count" in gaps[0]  # The run's only `Command:` belongs to its second case.
    example = re.findall(r"`([^`]+)`", gaps[0].split("For example, on three lines: ", 1)[1])
    assert len(example) == 3 and forge.evidence_text.has_verification("\n".join(example)), example
    assert example[0].startswith("Behavior: ")  # Requirement blocks need a `Behavior:` line.


def test_case_help_names_only_commands_the_parser_reads(forge):
    behavior, command = "Behavior: `test_trim_edges` trims edges.\n", "uv run pytest tests/test_labels.py"
    case = behavior + "Expected: 'Ada'.\n"
    for cover in (f"Run `{command}`.\n", f"```bash\n{command}\n```\n"):
        assert forge.evidence_text.verification_gaps(case + cover) == [], cover
    for text in (case + f"```\n{command}\n```\n", case + f"```text\n{command}\n```\n",
                 behavior + f"Expected: 'Ada' from `{command}`.\n"):  # Read as prose, or as the case's own line.
        [gap] = forge.evidence_text.verification_gaps(text)
        assert "has no `Command:` line of its own, and no command covers every case" in gap, gap
    assert "a fence tagged with its shell" in forge.evidence_text.CASE_HELP, forge.evidence_text.CASE_HELP
    assert "or a code block" not in forge.evidence_text.CASE_HELP
    # Without a case line the gap names the same places, never backticks on a labeled line.
    assert forge.evidence_text.verification_gaps(f"Test `test_trim_edges` trims edges.\nExpected: 'Ada' from `{command}`.\n") == [
        "Give the test command on a `Command:` line, in backticks on a line with no label, or in a fence tagged with "
        "its shell."]


def test_repeated_label_names_its_case_and_heading(forge):
    [gap] = forge.evidence_text.verification_gaps(RUN_SECOND)
    assert gap.startswith("`Test command:` counts as `Command:`, so `Command:` and `Test command:` give one case two "
                          "different values."), gap
    for part in ("under `## Evidence`", "case `Standard library only; final passing full`", "its `Behavior:` line",
                 "under `### REQ-003`", "even under a later heading", "reword that line without its label"):
        assert part in gap, (part, gap)
    [gap] = forge.evidence_text.verification_gaps("Case: `test_a` runs.\nExpected: passes.\nCommand: pytest a\nCommand: pytest b\n")
    assert "case `test_a`, started by its `Case:` line: start the next case" in gap and "later heading" not in gap, gap


@pytest.mark.parametrize(("text", "parts", "absent"), [
    ("Case: `test_a` runs.\nCommand: pytest a\n", ["has no `Expected:` line", "its `Case:` line starts that case"], []),
    ("Expected: passes.\nBehavior: `test_x` trims.\nCommand: pytest -q\n",
     ["an `Expected:` above the first case counts only in inspection mode"], []),
    ("Case: `test_a` runs.\nExpected: passes.\nCommand: pytest a\nTest command: pytest b\n",
     ["`Test command:` counts as `Command:`, so `Command:` and `Test command:` give one case two different values.",
      "Both belong to case `test_a`, started by its `Case:` line"], ["appears twice"]),
    ("Command: pytest a\nTest command: pytest b\n",
     ["`Test command:` counts as `Command:`, so `Command:` and `Test command:` give the text two different values; "
      "keep one."], []),
    ("Behavior: x\nExpected: y\nCommand: pytest a\n## Evidence\nCommand: pytest b\n",
     ["`Command:` appears twice in one case", "started by its `Behavior:` line: "], ["under ``"]),
    ("### REQ-001\nBehavior: Trim.\nExpected: a.\nCommand: pytest a\n### REQ-002\nExpected: b.\nCommand: pytest b\n",
     ["If `### REQ-002` starts a case, give it its own `Case:` or `Behavior:` line"], []),
    # A heading may sit up to three spaces in, as CommonMark reads it; four make indented code.
    ("### REQ-001\nBehavior: Trim.\nExpected: a.\nCommand: pytest a\n   ### REQ-002\nExpected: b.\nCommand: pytest b\n",
     ["If `### REQ-002` starts a case, give it its own `Case:` or `Behavior:` line"], []),
    ("### REQ-001\nBehavior: Trim.\nExpected: a.\nCommand: pytest a\n\n    ### REQ-002\n\nExpected: b.\n"
     "Command: pytest b\n", ["Both belong to case"], ["REQ-002"]),
    ("Case: `test_a` runs.\nExpected: a.\nCommand: pytest a\nCase: `test_a` runs.\nExpected: b.\n",
     ["A `Case:` line with the same text as case `test_a` continues that case"], ["start the next case"]),
])
def test_gaps_explain_each_case_shape(forge, text, parts, absent):
    gap = " ".join(forge.evidence_text.verification_gaps(text))
    assert all(part in gap for part in parts) and not any(part in gap for part in absent), gap
