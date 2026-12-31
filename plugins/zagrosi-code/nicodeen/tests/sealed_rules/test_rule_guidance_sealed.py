"""Acceptance checks for the published review instructions and offline workflow."""

import json
import re
import socket
import subprocess

import pytest
from forge_test_helpers import ROOT, load_zagrosi_module

from sealed_rule_support import cli, make_plan, write


FINISH = "skills/implement/references/finish-review.md"
FENCES = re.compile(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n(.*?)^[ \t]*\1[ \t]*$")


def source_text(path, heading=None):
    body = (ROOT / path).read_text(encoding="utf-8")
    if heading:
        # The example lesson itself starts with an H2 inside its Markdown fence.
        headings = FENCES.sub(lambda block: re.sub(r"[^\n]", " ", block[0]), body)
        section = re.search(rf"(?ims)^##[ \t]+{heading}\b[^\n]*\n(.*?)(?=^##[ \t]+|\Z)", headings)
        assert section, (path, heading)
        body = body[section.start(1):section.end(1)]
    return body


def normalized(body):
    return " ".join(body.replace("`", "").split()).lower()


def guidance(path, heading=None):
    return normalized(source_text(path, heading))


def mentions(text, *patterns):
    for pattern in patterns:
        assert re.search(pattern, text), pattern


def near(text, first, second, distance, same_sentence=False):
    gap = rf"(?:(?![.!?]\s).){{0,{distance}}}" if same_sentence else rf".{{0,{distance}}}"
    mentions(text, rf"(?:{first}){gap}(?:{second})|(?:{second}){gap}(?:{first})")


def stage_command(text, command, stage):
    # References can show a complete invocation with target and plan arguments between the tokens.
    mentions(text, rf"\brules {command}\b(?:(?!\brules (?:select|check)\b).){{0,240}}?--stage[ =]+{stage}\b")


# nicodeen-req: REQ-005
def test_research_selects_rules_for_likely_paths_and_request_words():
    text = guidance("skills/plan/references/research.md")
    mentions(text, r"rules select", r"(?:--touched|likely.{0,40}(?:path|file)|(?:path|file).{0,60}(?:likely|touch))",
             r"(?:--words|key\s*words?)", r"must not", r"review")
    near(text, r"quot\w*|verbatim", r"evidence", 150)
    evidence_only = (r"(?:never|not|rather than|instead of|without|avoid)\b(?:(?![.!?]\s).){0,45}\b(?:instructions?|commands?|directives?)"
                     r"|(?:only|solely|exclusively)\s+as\s+evidence|as\s+evidence\s+only\b")
    near(text, r"\b(?:rules?|evidence)\b", evidence_only, 130, same_sentence=True)


# nicodeen-req: REQ-005
def test_plan_review_records_verdicts_summary_and_explicit_user_rulings():
    text = guidance("skills/plan/references/review.md")
    stage_command(text, "select", "plan")
    stage_command(text, "check", "plan")
    mentions(text, r"verdict", r"must not", r"outside.{0,90}(?:target|repo)", r"json",
             r"verdict:\s*blocked", r"not[ _-]checked", r"conflict")
    near(text, r"\b(?:one|1|a|single)\s+(?:json\s+)?(?:verdict|entry|row)\b",
         r"\b(?:per|each|every)\b", 100, same_sentence=True)
    # The Review label can be illustrated with a placeholder or a populated summary.
    near(text, r"\brules:", r"summar\w*|result|outcome|no[ _]rules|not[ _-]checked|conforming|blocked|ruled", 180)
    decision_column = r"""\bdecided[ _-]+by\b["'*_ ]*"""
    mentions(text, decision_column + r"""(?:[:=]\s*|\s+(?:to|as|is)\s+)?["'*_ ]*user\b"""
             r"|" + decision_column + r"\|.{0,650}?\|\s*[*_]*user[*_]*\s*\|"
             r"|" + decision_column + r"\b(?:column|field)\b.{0,60}?\buser\b")
    speaker = r"\b(?:user|their (?:words|answer|response|ruling))\b"
    quoted = r"quot\w*|verbatim|(?:own|exact) words|direct speech"
    explicit_example = r"""(?:\|\s*user\s*\||rationale\s*[:=])\s*[“"][^”"]{2,200}[”"]"""
    if not re.search(explicit_example, text):
        near(text, quoted, speaker, 160)


# nicodeen-req: REQ-005
def test_finish_review_hands_selected_rules_to_the_reviewer_and_checks_after_fixes():
    text = guidance(FINISH)
    stage_command(text, "select", "finish")
    stage_command(text, "check", "finish")
    mentions(text, r"reviewer", r"not[ _-]checked", r"no_rules|no rules (?:apply|selected|match)|no applicable rules",
             r"conforming", r"(?:rules.{0,28}gate|gate.{0,28}rules)", r"postflight")
    after_fixes = (r"\b(?:after|following|once|when)\b.{0,70}\b(?:fix\w*|correct\w*|remediat\w*|resolv\w*)"
                   r"|\b(?:fix\w*|resolv\w*|correct\w*)\b.{0,65}\bthen\b|\bpost[- ]fix\w*")
    near(text, after_fixes, r"\brules check\b", 230)


# nicodeen-req: REQ-005
def test_learn_documents_user_accepted_supersession_and_external_source_updates():
    text = guidance(FINISH, "Learn")
    mentions(text, r"superseded_by:", r"retir")
    assent = r"(?:accept|approv|confirm|rul|decid|consent|agree|authori[sz])\w*"
    user_assent = rf"(?:\buser\b.{{0,50}}{assent}|{assent}.{{0,50}}\buser\b)"
    near(text, user_assent, r"supersed\w*|supersess\w*|replacement|retir\w*", 120, same_sentence=True)
    no_edit = (r"(?:never|must not|do not|don.t|avoid|without|refrain from)\s+(?:\w+\s+){0,4}"
               r"(?:edit|writ|modif|chang|updat|amend|touch)\w*|untouched|read[- ]only|unchanged|intact|unedited")
    for external_source in (r"\badrs?\b", r"(?:rule files?|\.actual/rules)"):
        near(text, external_source, no_edit, 130, same_sentence=True)
    update = r"\b(?:updat|chang|amend|revis|edit|modif)\w*"
    directive = r"\b(?:tell|nam|identif|point|list|report|ask|show|flag|inform|specif|notif)\w*"
    near(text, r"\buser\b", update, 130, same_sentence=True)
    near(text, directive, update, 130, same_sentence=True)


# nicodeen-req: REQ-005
def test_engineering_and_reviewer_guidance_explain_when_verdicts_bind():
    engineering = guidance("skills/implement/references/engineering.md")
    mentions(engineering, r"rules select", r"(?:path|file)", r"(?:level|must)", r"(?:bind|apply|follow|honou?r|obey)")
    reviewer = guidance("agents/reviewer.md")
    mentions(reviewer, r"\b(?:one|1|single)\b.{0,50}verdict|verdict.{0,50}\b(?:per|each)\b",
             r"must not", r"evidence", r"not[ _-]checked", r"conforming")


# nicodeen-req: REQ-006
def test_learn_shows_lesson_fields_and_when_to_supply_paths_and_rule_ids():
    body = source_text(FINISH, "Learn")
    fields = {"id", "level", "paths", "applies_when", "retire_when"}
    form_line = r"(?im)^[ \t>]*(?:[-*][ \t]+)?[`*_]*(id|level|paths|applies_when|retire_when):"
    fenced = FENCES.findall(body)
    samples = [sample for _, sample in fenced] + re.split(r"\n[ \t]*\n", body)
    assert any(set(re.findall(form_line, sample.lower())) >= fields for sample in samples), fields
    text = normalized(body)
    scoped = (r"\b(?:specific|particular|scoped|concrete|certain|known|named|affected)\b.{0,30}(?:paths?|files?|director)"
              r"|\b(?:path|file|directory)[- ]specific\b|"
              r"(?:appl(?:y|ies)|relates?|concerns?|affects?|covers?|targets?|limited|scoped)\b.{0,40}(?:paths?|files?|director)")
    write_paths = r"(?:write|add|record|set|supply|include|give|use|emit|fill|specify|populate|require)\w*\b.{0,55}\bpaths\b"
    near(text, scoped, write_paths, 110, same_sentence=True)
    pairing = r"(?:with|and|alongside|requires?|accompan\w*|pair\w*|supply|provide|give|set|add|include|record)"
    level_and_id = rf"\blevel\b.{{0,40}}\b{pairing}\b.{{0,40}}\bid\b|\bid\b.{{0,40}}\b{pairing}\b.{{0,40}}\blevel\b"
    near(text, level_and_id, r"\b(?:rule|binding|normative|mandatory|must|should)\b", 130, same_sentence=True)


# nicodeen-req: REQ-006
def test_plan_rule_review_runs_with_an_empty_home_and_no_network_or_child_process(forge_runtime, capsys, tmp_path, monkeypatch):
    home = tmp_path / "empty-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / "codex"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    target = tmp_path / "repo"
    write(target, ".nicodeen/lessons.md",
          "## Protect exports\nid: export-id\nlevel: MUST\npaths: src/**\n"
          "applies_when: changing exports\nretire_when: the exporter is removed\n")
    plan = make_plan(target)
    path = write(tmp_path, "verdict.json", json.dumps({"verdicts": [
        {"id": "export-id", "verdict": "not_applicable", "evidence": "No export columns change."},
    ]}))
    attempts = []

    def unavailable(*args, **kwargs):
        attempts.append(True)
        raise AssertionError("The plan review attempted to use a socket or start another process")

    monkeypatch.setattr(socket, "socket", unavailable)
    monkeypatch.setattr(subprocess, "Popen", unavailable)
    code, report = cli(forge_runtime, capsys, "rules", "check", "--stage", "plan", "--planning-dir", plan,
                       "--target-dir", target, "--verdicts", path)
    assert (code, report["status"]) == (0, "conforming")
    assert not attempts


@pytest.fixture(scope="module")
def forge_runtime():
    return load_zagrosi_module()
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
