"""Architecture rules from project briefs: nicodeen's own rule files and scoped ADRs as rule sources, the project
postflight's `architecture` gate, and later units checking the project's rules at plan review and Finish."""

from __future__ import annotations

import json

import pytest

from forge_test_helpers import ROOT, load_zagrosi_module, run_cmd, run_raw, write_compact_project_fixture
from test_compact_plan import SECTION, make_plan
from test_rules import PLAN_LINE, check, git, invoke, labels_target, setup, verdict, write

OWN = ("---\nmetadata:\n  scope:\n    paths:\n      - 'src/**'\n      - '!src/db/**'\n---\n"
       "# Data access goes through src/db\n\nSettled by the brief at requirements.md#L6.\n\n### Rules\n\n"
       "- **ARCH-DB-01** MUST NOT: Import the database driver outside src/db.\n"
       "- **ARCH-DB-02** SHOULD: Name each query for the table it reads.\n")
BRIEF = ("# Requirements\n\nREQ-001: Add auth.\nREQ-002: Add billing.\n\n"
         "Architecture: services reach the database only through src/db.\n"
         "Hosting: the platform runs on the team's own cluster.\n")
TABLE = "# Architecture\n\n| Decision | Brief | Rules | Unenforced |\n|---|---|---|---|\n"
ENFORCED = "| Services reach the database only through src/db | requirements.md#L6 | ARCH-DB-01, ARCH-DB-02 | |\n"
HOSTED = "| Run on the team's own cluster | requirements.md#L7 | | Hosting is configured outside this repository. |\n"


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def scanned(forge, target):
    rules, warnings, unread = forge.rule_sources.scan(target)
    return [(rule["id"], rule["level"], rule["source"], rule["root"], rule["paths"]) for rule in rules], warnings, unread


# Rule sources -------------------------------------------------------------------------------------------------------

def test_own_rule_files_are_rule_sources(forge, tmp_path):
    write(tmp_path, ".nicodeen/rules/data-access.md", OWN)
    scope = ["src/**", "!src/db/**"]
    assert scanned(forge, tmp_path) == ([("ARCH-DB-01", "MUST NOT", ".nicodeen/rules/data-access.md", "", scope),
                                         ("ARCH-DB-02", "SHOULD", ".nicodeen/rules/data-access.md", "", scope)], [], [])
    selected, _ = forge.rule_matching.select(forge.rule_sources.load(tmp_path)[0], ["src/api/orders.py"], "", None)
    assert [(entry["id"], entry["verdict_required"]) for entry in selected] == [("ARCH-DB-01", True), ("ARCH-DB-02", False)]
    assert forge.rule_matching.select(forge.rule_sources.load(tmp_path)[0], ["src/db/orders.py"], "", None) == ([], [])


def test_rules_nicodeen_only_reads_keep_a_shared_id(forge, tmp_path):
    # A rule project wrote never hides one the team keeps, and a lesson never hides a rule project wrote.
    write(tmp_path, ".actual/rules/team.md", "### Rules\n\n- **ARCH-DB-01** MUST: Keep the team's rule.\n")
    write(tmp_path, ".nicodeen/rules/data-access.md", OWN)
    write(tmp_path, ".nicodeen/lessons.md", "## Name queries\nid: ARCH-DB-02\nlevel: must\npaths: src/**\n"
                                            "applies_when: writing queries\nretire_when: never\n")
    rules, warnings, unread = scanned(forge, tmp_path)
    assert [(identifier, source) for identifier, _, source, _, _ in rules] == [
        ("ARCH-DB-01", ".actual/rules/team.md"), ("ARCH-DB-02", ".nicodeen/rules/data-access.md")]
    assert unread == warnings == [
        ".nicodeen/rules/data-access.md line 14 repeats the id ARCH-DB-01 of .actual/rules/team.md; it is skipped.",
        ".nicodeen/lessons.md line 1 repeats the id ARCH-DB-02 of .nicodeen/rules/data-access.md; it is skipped."]


def test_adr_front_matter_paths_scope_the_adr(forge, tmp_path):
    write(tmp_path, "docs/adr/0007-data-access.md", "---\nstatus: accepted\npaths:\n  - 'src/**'\n  - '!src/db/**'\n"
                                                    "---\n# Data access goes through src/db\n")
    write(tmp_path, "docs/adr/0008-queues.md", "---\nstatus: accepted\n---\n# Queue jobs through the outbox\n")
    assert scanned(forge, tmp_path) == ([("ADR-0007", "MUST", "docs/adr/0007-data-access.md", "", ["src/**", "!src/db/**"]),
                                         ("ADR-0008", "MUST", "docs/adr/0008-queues.md", None, [])], [], [])
    rules = forge.rule_sources.load(tmp_path)[0]
    assert [entry["id"] for entry in forge.rule_matching.select(rules, ["src/api/orders.py"], "", None)[0]] == ["ADR-0007"]
    assert forge.rule_matching.select(rules, ["src/db/orders.py"], "", None) == ([], [])

    write(tmp_path, "docs/adr/0009-bad.md", "---\npaths: /srv/**\n---\n# Serve from one host\n")
    rules, warnings, unread = scanned(forge, tmp_path)
    assert "ADR-0009" not in {rule[0] for rule in rules}
    assert unread == warnings == ["docs/adr/0009-bad.md is skipped: it has a path '/srv/**' that is absolute."]


def test_adr_paths_count_only_once_the_adr_governs(forge, tmp_path):
    # A proposed ADR's draft paths are never read, and the key reads in any case, as `status` does.
    write(tmp_path, "docs/adr/0010-draft.md", "---\nstatus: proposed\npaths: ./src/**\n---\n# Draft the queue\n")
    write(tmp_path, "docs/adr/0011-scoped.md", "---\nStatus: accepted\nPaths: src/**\n---\n# Scope the queue\n")
    assert scanned(forge, tmp_path) == ([("ADR-0011", "MUST", "docs/adr/0011-scoped.md", "", ["src/**"])], [], [])


# The project postflight's architecture gate --------------------------------------------------------------------------

def project(tmp_path, layout, *, marked=True, record=TABLE + ENFORCED + HOSTED):
    """A compact project whose brief settles two decisions, and the repository its units build."""
    target = tmp_path / "repo"
    planning = (target / "docs/plans/billing") if layout == "inside" else (tmp_path / "plans/billing")
    write_compact_project_fixture(planning)
    (planning / "requirements.md").write_text(BRIEF)
    session = {"initial_file": str(planning / "requirements.md"), "depth_mode": "lean",
               "contract_version": "compact-v1", **({"architecture_gate": True} if marked else {})}
    write(planning, ".zagrosi-project/session.json", json.dumps(session))
    write(target, ".nicodeen/rules/data-access.md", OWN)
    if record is not None:
        write(planning, "project-architecture.md", record)
    return planning, target


def postflight(forge, capsys, planning, target):
    """The postflight's exit code and output, the architecture gate, and that gate's findings."""
    code, payload = invoke(forge, capsys, "postflight", "--phase", "project", "--planning-dir", str(planning),
                           "--target-dir", str(target), "--flight", "strict")
    gate = next(item for item in payload["gates"] if item["name"] == "architecture")
    findings = [payload["diagnostics"][ref] for ref in gate.get("payload", {}).get("finding_refs", [])]
    return code, payload, gate, findings


def codes(findings):
    return [item["code"] for item in findings]


@pytest.mark.parametrize("layout", ["outside", "inside"])
def test_project_postflight_passes_when_each_decision_has_a_rule_or_a_reason(forge, capsys, tmp_path, layout):
    planning, target = project(tmp_path, layout)
    code, payload, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 0 and payload["success"] and gate["success"], payload
    assert gate["payload"]["state"] == "2 decisions: 1 enforced by rules, 1 unenforced", gate

    named = "| Name each query for its table | requirements.md#L6 | `ARCH-DB-02` | |\n"
    for record, state in ((TABLE + ENFORCED, "1 decision: 1 enforced by rules, 0 unenforced"),
                          (TABLE + ENFORCED + named + HOSTED, "3 decisions: 2 enforced by rules, 1 unenforced"),
                          (TABLE, "no settled decisions recorded")):
        write(planning, "project-architecture.md", record)
        code, _, gate, _ = postflight(forge, capsys, planning, target)
        assert code == 0 and gate["payload"]["state"] == state, gate


UNMAPPED = "| Run on the team's own cluster | requirements.md#L7 | | |\n"
CASES = {
    "missing": (None, "missing-architecture"),
    "no table": ("# Architecture\n\nServices reach the database only through src/db.\n", "architecture-table"),
    "neither": (TABLE + ENFORCED + UNMAPPED, "architecture-unmapped"),
    "placeholder": (TABLE + ENFORCED + UNMAPPED.replace("| |\n", "| TBD |\n"), "architecture-unmapped"),
    "short reason": (TABLE + ENFORCED + UNMAPPED.replace("| |\n", "| Later. |\n"), "architecture-unmapped"),
    "unknown rule": (TABLE + ENFORCED.replace("ARCH-DB-02", "ARCH-DB-09") + HOSTED, "architecture-unknown-rule"),
    "advisory rule": (TABLE + ENFORCED.replace("ARCH-DB-02", "queries") + HOSTED, "architecture-advisory-rule"),
    "unscoped rule": (TABLE + ENFORCED.replace("ARCH-DB-02", "ADR-0008") + HOSTED, "architecture-unscoped-rule"),
    "no link": (TABLE + ENFORCED.replace("requirements.md#L6", "the brief") + HOSTED, "architecture-brief-link"),
    "other file": (TABLE + ENFORCED.replace("requirements.md#L6", "01-auth/spec.md#L1") + HOSTED,
                   "architecture-brief-link"),
    "past the end": (TABLE + ENFORCED.replace("#L6", "#L60") + HOSTED, "architecture-brief-link"),
    "blank line": (TABLE + ENFORCED.replace("#L6", "#L5") + HOSTED, "architecture-brief-link"),
    "no decision": (TABLE + ENFORCED.replace("Services reach the database only through src/db", "") + HOSTED,
                    "invalid-architecture-row"),
}


@pytest.mark.parametrize("layout", ["outside", "inside"])
@pytest.mark.parametrize("case", CASES)
def test_project_postflight_fails_for_an_unmapped_decision(forge, capsys, tmp_path, layout, case):
    record, code_name = CASES[case]
    planning, target = project(tmp_path, layout, record=record)
    write(target, "docs/adr/0008-queues.md", "---\nstatus: accepted\n---\n# Queue jobs through the outbox\n")
    write(target, ".nicodeen/lessons.md", "## Name queries\nid: queries\napplies_when: writing queries\nretire_when: never\n")
    code, payload, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and "architecture" in payload["blocking_gates"], payload
    assert codes(findings) == [code_name], gate
    assert gate["payload"]["next_action"].startswith("Map each settled decision"), gate


def test_a_rule_file_project_wrote_must_read_cleanly(forge, capsys, tmp_path):
    # Every later unit's rules gate fails closed on a rule file it cannot read, so project postflight does first.
    planning, target = project(tmp_path, "outside")
    write(target, ".nicodeen/rules/broken.md", "### Rules\n\n- ARCH-X-01 MUST: Missing its bold id.\n")
    code, _, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and codes(findings) == ["architecture-unread-rules"], gate
    assert findings[0]["message"] == (
        ".nicodeen/rules/broken.md line 3 is not a `- **ID** LEVEL: statement` rule; it is skipped.")

    # So does a rule skipped for an id it shares, whichever source keeps the id.
    (target / ".nicodeen/rules/broken.md").unlink()
    for path, text, skipped in (
            (".nicodeen/lessons.md", "## Data access\nid: ARCH-DB-01\nlevel: must\npaths: src/**\n",
             ".nicodeen/lessons.md line 1 repeats the id ARCH-DB-01 of .nicodeen/rules/data-access.md; it is skipped."),
            (".actual/rules/team.md", "### Rules\n\n- **ARCH-DB-02** SHOULD: Keep the team's rule.\n",
             ".nicodeen/rules/data-access.md line 15 repeats the id ARCH-DB-02 of .actual/rules/team.md; it is skipped.")):
        write(target, path, text)
        code, _, gate, findings = postflight(forge, capsys, planning, target)
        assert code == 1 and [(item["code"], item["message"]) for item in findings] == [
            ("architecture-unread-rules", skipped)], gate
        (target / path).unlink()

    # A rule file nicodeen only reads is the user's to fix, so it warns: later units' rules gates fail closed on it.
    write(target, ".actual/rules/team.md", "### Rules\n\n- a note the team keeps\n")
    code, payload, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 0 and gate["success"], gate
    assert payload["warnings"] == [
        ".actual/rules/team.md line 3 is not a `- **ID** LEVEL: statement` rule; it is skipped."], payload


def test_a_rule_project_wrote_that_another_source_hides_blocks(forge, capsys, tmp_path):
    # An ADR keeps an id a rule project wrote also uses, and a linked rule folder is never read.
    planning, target = project(tmp_path, "outside")
    write(target, "docs/adr/0007-data-access.md", "---\nstatus: accepted\n---\n# Data access goes through src/db\n")
    write(target, ".nicodeen/rules/adr.md", "### Rules\n\n- **ADR-0007** MUST: Repeat the ADR.\n")
    code, _, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and [(item["code"], item["message"]) for item in findings] == [(
        "architecture-unread-rules",
        ".nicodeen/rules/adr.md line 3 repeats the id ADR-0007 of docs/adr/0007-data-access.md; it is skipped.")], gate

    outside = tmp_path / "shared-rules"
    (target / ".nicodeen/rules").rename(outside)
    try:
        (target / ".nicodeen/rules").symlink_to(outside, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    code, _, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and "architecture-unread-rules" in codes(findings), gate
    assert any(item["message"].startswith(".nicodeen/rules is skipped") for item in findings), findings


@pytest.mark.parametrize("name, cell", [
    ("Product Brief.md", "`Product Brief.md#L6`"), ("Product Brief.md", "Product Brief.md#L6-L7"),
    ("Product Brief.md", "[brief](<Product Brief.md#L6>)"),
    ("Product Brief.md", "[brief](Product%20Brief.md#L6), Product Brief.md#L7"), ("PRD.MD", "PRD.MD#L6"),
    ("Brief, v2.md", "`Brief, v2.md#L6`; [Brief, line 7](<Brief, v2.md#L7>)")])
def test_brief_links_read_as_source_links(forge, capsys, tmp_path, name, cell):
    # Any brief name project setup takes links as a contract's Source line does, or as a Markdown link's target.
    planning, target = project(tmp_path, "outside", record=TABLE + ENFORCED.replace("requirements.md#L6", cell))
    (planning / "requirements.md").rename(planning / name)
    session = planning / ".zagrosi-project/session.json"
    session.write_text(json.dumps({**json.loads(session.read_text()), "initial_file": str(planning / name)}))
    code, _, gate, _ = postflight(forge, capsys, planning, target)
    assert code == 0 and gate["success"], gate

    write(planning, "project-architecture.md", TABLE + ENFORCED.replace("requirements.md#L6", f"{cell} and L9"))
    code, _, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and codes(findings) == ["architecture-brief-link"], gate


def test_a_record_or_session_it_cannot_read_blocks_without_a_traceback(tmp_path):
    planning, target = project(tmp_path, "outside")
    command = ("postflight", "--phase", "project", "--planning-dir", str(planning), "--target-dir", str(target))

    def blocks_naming(name):
        # The finding names the file that cannot be read, and so does the next action.
        result = run_raw(*command)
        assert result.returncode == 1 and not result.stderr, result.stderr
        payload = json.loads(result.stdout)
        gate = next(item for item in payload["gates"] if item["name"] == "architecture")
        findings = [payload["diagnostics"][ref] for ref in gate["payload"]["finding_refs"]]
        assert codes(findings) == ["architecture-unreadable"], gate
        unreadable = (planning / name).resolve()
        assert findings[0]["message"].startswith(f"{unreadable} cannot be read: "), findings
        assert gate["payload"]["next_action"] == f"Fix or restore {unreadable}, then run project postflight again."

    for name, content in ((".zagrosi-project/session.json", b"[]"), ("project-architecture.md", b"\xff\xfe broken"),
                          ("requirements.md", b"\x93 broken")):
        original = (planning / name).read_bytes()
        (planning / name).write_bytes(content)
        blocks_naming(name)
        (planning / name).write_bytes(original)

    # A legacy session is named as itself, never as the session nicodeen writes today.
    (planning / ".zagrosi-project/session.json").unlink()
    write(planning, ".deep-project/session.json", "[]")
    blocks_naming(".deep-project/session.json")


def test_an_unreadable_file_is_named_as_its_error_names_it(forge, tmp_path):
    # A brief the manifest names, read while resolving it, is the file to fix, not the manifest.
    brief = tmp_path / "brief.md"
    with pytest.raises(forge.architecture._Unreadable) as raised:
        forge.architecture._attempt(tmp_path / "project-manifest.md", lambda: brief.read_text(encoding="utf-8"))
    assert raised.value.path == brief
    with pytest.raises(forge.architecture._Unreadable) as raised:
        forge.architecture._attempt(brief, lambda: b"\x93".decode("utf-8"))
    assert raised.value.path == brief


def test_a_repository_architecture_note_is_not_the_record(forge, capsys, tmp_path):
    # The planning folder may hold the repository's own architecture notes, such as docs/architecture.md.
    planning, target = project(tmp_path, "inside", marked=False, record=None)
    write(planning, "architecture.md", "# Architecture\n\nThe services talk over queues.\n")
    code, _, gate, _ = postflight(forge, capsys, planning, target)
    assert code == 0 and gate["payload"]["state"].startswith("pre-gate:"), gate


@pytest.mark.parametrize("mention, refused", [("`../project-architecture.md`", False),
                                              ("[architecture](../project-architecture.md)", True)])
def test_split_specs_name_the_record_in_a_code_span(forge, tmp_path, mention, refused):
    # A unit's plan reads no link that leaves its folder, so a split spec names the project's record instead.
    unit = make_plan(tmp_path / "project/01-labels")
    write(tmp_path / "project", "project-architecture.md", TABLE + HOSTED)
    with (unit / "spec.md").open("a", encoding="utf-8") as spec:
        spec.write(f"\nSettled architecture: {mention}.\n")
    if refused:
        with pytest.raises(ValueError, match="leaves the planning directory"):
            forge.mutable_inputs.contract_inputs(unit, SECTION)
    else:
        forge.mutable_inputs.contract_inputs(unit, SECTION)


def test_a_target_that_is_no_folder_blocks(forge, capsys, tmp_path):
    planning, _ = project(tmp_path, "outside")
    code, _, gate, findings = postflight(forge, capsys, planning, tmp_path / "missing")
    assert code == 1 and codes(findings) == ["architecture-bad-target"], gate


def test_project_create_dirs_checks_the_target_it_names(tmp_path):
    # Its postflight reads the current folder's rules unless --target-dir names the repository.
    planning, target = project(tmp_path, "outside")

    def architecture(*extra, cwd):
        result = run_raw("project-create-dirs", "--planning-dir", str(planning), *extra, cwd=cwd)
        return next(item for item in json.loads(result.stdout)["postflight"]["gates"] if item["name"] == "architecture")

    assert architecture(cwd=target)["success"]
    assert not architecture(cwd=tmp_path)["success"]
    assert architecture("--target-dir", str(target), cwd=tmp_path)["success"]


@pytest.mark.parametrize("session", ["unmarked", "none"])
def test_projects_set_up_before_the_gate_pass_without_the_record(forge, capsys, tmp_path, session):
    planning, target = project(tmp_path, "outside", marked=False, record=None)
    if session == "none":
        (planning / ".zagrosi-project/session.json").unlink()
    code, payload, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 0 and gate["success"], payload
    state = "pre-gate: no project-architecture.md"
    assert gate["payload"]["state"] == state and payload["warnings"] == [state], payload

    # A record that exists is checked either way.
    write(planning, "project-architecture.md", TABLE + ENFORCED + UNMAPPED)
    code, _, gate, findings = postflight(forge, capsys, planning, target)
    assert code == 1 and codes(findings) == ["architecture-unmapped"], gate


def test_project_setup_marks_new_sessions_only(tmp_path):
    brief = tmp_path / "plans" / "requirements.md"
    brief.parent.mkdir(parents=True)
    brief.write_text(BRIEF)
    run_cmd("project-setup", "--file", str(brief), "--flight", "off")
    session = brief.parent / ".zagrosi-project" / "session.json"
    assert json.loads(session.read_text())["architecture_gate"] is True

    earlier = {"initial_file": str(brief), "depth_mode": "lean", "contract_version": "compact-v1"}
    session.write_text(json.dumps(earlier))
    run_cmd("project-setup", "--file", str(brief), "--flight", "off")
    assert json.loads(session.read_text()) == earlier


# Later units --------------------------------------------------------------------------------------------------------

LABELS = ("---\nmetadata:\n  scope:\n    paths:\n      - 'src/**'\n---\n# Label helpers stay pure\n\n### Rules\n\n"
          "- **ARCH-LABELS-01** MUST: Keep label helpers free of input and output.\n")


def test_later_units_check_project_rules(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/rules/labels.md", LABELS)
    git(target, "add", "-A")
    git(target, "commit", "-qm", "architecture rules")

    code, payload = check(forge, capsys, planning, target, "plan", [])
    assert code == 1 and payload["status"] == "not_checked" and [item["id"] for item in payload["results"]] == [
        "ARCH-LABELS-01"], payload
    code, payload = check(forge, capsys, planning, target, "plan", [verdict("ARCH-LABELS-01", "conflicting", PLAN_LINE)])
    assert code == 1 and payload["status"] == "blocked", payload
    code, payload = check(forge, capsys, planning, target, "plan", [verdict("ARCH-LABELS-01", "followed", PLAN_LINE)])
    assert code == 0 and payload["status"] == "conforming", payload

    setup(forge, capsys, planning, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.strip()  # no reads or writes\n")
    quoted = "return value.strip()  # no reads or writes"
    code, payload = check(forge, capsys, planning, target, "finish", [verdict("ARCH-LABELS-01", "conflicting", quoted)])
    assert code == 1 and payload["status"] == "blocked", payload
    code, payload = check(forge, capsys, planning, target, "finish", [verdict("ARCH-LABELS-01", "followed", quoted)])
    assert code == 0 and payload["status"] == "conforming", payload


# Guidance -----------------------------------------------------------------------------------------------------------

def test_project_skill_documents_architecture_rules():
    skill = (ROOT / "skills/project/SKILL.md").read_text(encoding="utf-8")
    assert "project-architecture.md" in skill and ".nicodeen/rules/" in skill
    assert "postflight --phase project" in skill and '--target-dir "{target_dir}"' in skill
    assert ("Relay each warning; for a rule source one names, tell the user which file to fix, as nicodeen never "
            "edits one.") in " ".join(skill.split())
    reference = (ROOT / "skills/project/references/architecture-rules.md").read_text(encoding="utf-8")
    for term in ("| Decision | Brief | Rules | Unenforced |", "MUST", "SHOULD", "paths", "requirements.md#L"):
        assert term in reference, term
