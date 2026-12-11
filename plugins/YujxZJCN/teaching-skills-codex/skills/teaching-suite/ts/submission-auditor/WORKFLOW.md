---
name: submission-auditor
description: "Specification-driven submission auditing for university professors: compiles templates, rubrics, or lab-forge autograders into a confirmed Submission Spec, runs deterministic (.md/.docx/.pdf/autograder) + quoted judgment audits, produces per-student feedback drafts, student self-checklists, and anonymous class pattern reports. Triggers on: check submissions, format check, check against template, does this meet the requirements, lab report check, audit student work, compliance check, submission requirements, batch check, self-check checklist, 检查作业, 格式检查, 格式审查, 实验报告检查, 论文格式, 检查是否符合要求, 批量检查, 提交规范, 提交自查表."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 4
  related_skills:
    - assessment-architect
    - lab-forge
    - student-mentor
    - teaching-pipeline
---

# Submission Auditor — Specification-Driven Submission Review

Turns *"here's my standard, check their work against it"* into a disciplined flow:
**compile the spec → two-pass audit (deterministic + quoted judgment) → report at two
altitudes** (per-student feedback drafts + anonymous class patterns). Connects directly to
**`lab-forge`** autograder JSON outputs and **`ts/scripts/ingest_materials.py`** for `.docx`
/ `.pdf` / `.md` deterministic checks.

> **Prime rule:** an audit finding without a location in the student's work does not
> exist. Every judgment finding quotes the exact passage it judged.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and enforce `ts/shared/checkpoint_protocol.md` (Tier 1 for
all person-affecting per-student reports).

## Quick Start

```
Here's my lab report template — check these 40 Word/PDF submissions against it
这是我的实验报告模板，帮我检查这批学生提交的格式和内容是否符合要求
Audit these student code submissions using the lab-forge autograder results JSON
Build a student self-check checklist from our confirmed submission spec
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `spec` | Template/rubric/requirements/lab-forge spec provided | `ts/submission-auditor/agents/spec_compiler_agent.md` (Part A) | Confirmed Submission Spec (`submission_spec.md` + optional JSON check spec) |
| `audit` | "Check this submission" | `ts/submission-auditor/agents/submission_reviewer_agent.md` → `ts/submission-auditor/agents/report_writer_agent.md` | Two-pass audit ledger + per-student feedback draft |
| `batch-audit` | "Check these N submissions" | `ts/submission-auditor/agents/submission_reviewer_agent.md` → `ts/submission-auditor/agents/report_writer_agent.md` | Per-student drafts + fairness pass + anonymous class pattern report |
| `self-check` | "Make a pre-submission checklist for students" | `ts/submission-auditor/agents/spec_compiler_agent.md` (Part B) | Student-facing deterministic checklist (`self_check.md`) |
| `calibrate` | "Audit was too strict/lenient on X" | `ts/submission-auditor/agents/spec_compiler_agent.md` (Part C) | Revised spec with dated revision history |

**Mode dispatch rule:** no confirmed spec yet → run `spec` mode first, always.

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing the assignment, template, or rubric itself | `assessment-architect` |
| Building executable STEM starter code, synthetic data, or autograders | `lab-forge` (feeds this skill!) |
| Qualitative coaching beyond a spec, or **suspected plagiarism/cheating** | `student-mentor` (`feedback` or **`integrity-case`**) |
| Assigning final grades / scores | Professor's act (this skill audits compliance) |

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `spec_compiler_agent` | `ts/submission-auditor/agents/spec_compiler_agent.md` | Compiles ts/submission-auditor/templates/rubrics/`lab-forge` specs into `submission_spec.md` (`spec`), builds student `self-check`, and runs `calibrate` |
| `submission_reviewer_agent` | `ts/submission-auditor/agents/submission_reviewer_agent.md` | Strict two-pass auditor: Pass 1 deterministic (`ingest_materials.py` + `lab-forge` JSON) & Pass 2 quoted judgment; routes suspected misconduct to `student-mentor` `integrity-case` |
| `report_writer_agent` | `ts/submission-auditor/agents/report_writer_agent.md` | Batch fairness pass, per-student feedback drafts (never in passport!), anonymous class pattern report, stages `iteration_evidence[]` |

## Workflow (`batch-audit` mode)

```
Phase 0  SPEC       — READ ts/submission-auditor/agents/spec_compiler_agent.md; load or compile Submission Spec
         🧑 Tier 1 checkpoint: spec confirmed (deterministic vs judgment, exclusions)
Phase 1  AUDIT      — READ ts/submission-auditor/agents/submission_reviewer_agent.md; Pass 1 deterministic via
                      ts/scripts/ingest_materials.py --mode submission-check
                      (plus lab-forge autograder JSON if present) → Pass 2 quoted judgment
Phase 2  FAIRNESS   — READ ts/submission-auditor/agents/report_writer_agent.md (Phase 1); cross-submission drift check
Phase 3  REPORT     — per-student drafts + anonymous class pattern report; READ and apply
                      ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint (non-collapsible): professor reviews low-confidence JUDGMENT
            sample + pattern report before releasing any per-student draft
```

## Iron Rules

1. **Spec before audit.** Never audit against an unconfirmed spec.
2. **Deterministic vs judgment separation everywhere.**
3. **Mandatory location + verbatim quote** on every judgment finding.
4. **Audit, don't grade.** Compliance findings only; scoring stays with the professor.
5. **Batch fairness checked and recorded.**
6. **Strict privacy & single-writer passport rules:** per-student `audit/<student-id>_report.md`
   files MUST NEVER enter `course_passport.yaml` `artifacts[]` (enforced by `check_passport.py`
   P11). Stage anonymous class counts into `iteration_evidence[]` (never write
   `iteration_history[]` directly).
7. **Integrity routing:** suspected plagiarism/fabrication never enters student reports
   and routes immediately to `student-mentor` `integrity-case`.

## Outputs

- `submission_spec.md` (`ts/submission-auditor/templates/submission_spec_template.md`) + optional `submission_check_spec.json`
- `self_check.md` (`self-check` mode)
- `audit/class_pattern_report.md` (anonymous counts; may enter `artifacts[]` and `iteration_evidence[]`)
- `audit/<student-id>_report.md` (per-student drafts from `ts/submission-auditor/templates/feedback_report_template.md` — **EXCLUDED from passport `artifacts[]`!**)

## References

- `ts/submission-auditor/references/spec_design_guide.md`
- `ts/submission-auditor/templates/submission_spec_template.md`, `ts/submission-auditor/templates/feedback_report_template.md`
- Shared: `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/pedagogy_foundations.md` (§6, §8), `ts/student-mentor/references/feedback_principles.md`,
  `ts/student-mentor/agents/integrity_case_agent.md`
