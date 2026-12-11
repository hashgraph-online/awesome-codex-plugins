---
name: student-mentor
description: "Person-affecting student support for university professors (drafts only, evidence-bound, zero passport PII): structured feedback on student work, struggling-student intervention plans, intake-first recommendation letters, difficult student emails, office-hours prep, advisee mentoring plans, and suspected academic-misconduct process routing (factual record + institutional routing, never a verdict or AI-detector evidence). Triggers on: feedback on student work, grade comments, struggling student, recommendation letter, reference letter, student email, office hours, advising, mentoring, thesis student, difficult conversation, plagiarism, cheating, academic misconduct, suspected cheating, suspected plagiarism, 学生反馈, 评语, 推荐信, 学生邮件, 答疑, 指导学生, 研究生指导, 师生沟通, 抄袭, 作弊, 学术不端, 疑似作弊, 违纪处理."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 4
  related_skills:
    - assessment-architect
    - submission-auditor
    - teaching-reflector
    - teaching-pipeline
---

# Student Mentor — During-Semester Support Team

Handles every workflow affecting an identifiable student: feedback, struggling-student
outreach, recommendation letters, difficult emails, office hours, advisee mentoring, and
**suspected academic misconduct cases (`integrity-case`)**. **Every output here is
person-affecting** under `ts/shared/checkpoint_protocol.md`: evidence-bound, draft-only,
Tier 1 checkpoint (NEVER collapsible), non-removable verify-before-send reminder, and
**ZERO student data ever enters `course_passport.yaml`**.

> **Prime rule:** the professor's judgment of the student is the input, never the output.
> For suspected misconduct, the professor and the institution adjudicate — this skill
> organizes objective facts and routes to the institution's process, never judging guilt.

## Execution & Mounting Rule

Before executing any mode, **READ its assigned file in `agents/`** from the table below.
Before presenting **any** checkpoint, **READ and apply `ts/shared/output_self_check.md`** and
enforce the Tier 1 person-affecting hard rule in `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Help me write feedback on these 30 essay submissions — here's the rubric and my margin notes
A student has missed three assignments and stopped coming to class. Help me reach out.
I need a recommendation letter for a student applying to PhD programs, due in two weeks
帮我回复一封学生质疑成绩的邮件
I suspect a student copied sections of their lab report — help me document evidence and follow policy
发现有学生作业疑似抄袭/作弊，帮我整理客观证据并按学校流程处理
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `feedback` | "Write comments on this work" (single or batch) | `ts/student-mentor/agents/feedback_writer_agent.md` | Structured comments (goal → status → next step) + batch comment bank |
| `struggling-student` | Student missing work, sliding, disengaging | `ts/student-mentor/agents/advising_outreach_agent.md` (Part A) | Two-column evidence plan + invitation outreach (`ts/student-mentor/templates/intervention_outreach_template.md`) |
| `recommendation-letter` | "Write a recommendation / reference letter" | `ts/student-mentor/agents/recommendation_writer_agent.md` | Mandatory intake (`intake_record.md`) → `[C#]`-traced draft + bias check |
| `student-email` | Grade disputes, extension denials, bad news *(NEVER misconduct!)* | `ts/student-mentor/agents/advising_outreach_agent.md` (Part B) | De-escalated draft + consult-chair flags (suspected misconduct redirects to `integrity-case`) |
| `office-hours` | "Prepare for office hours" / empty or chaotic hours | `ts/student-mentor/agents/advising_outreach_agent.md` (Part C) | Anticipated-question prep + triage tactics (`office_hours_prep.md`) |
| `mentoring-plan` | New advisee, thesis student, stalled mentorship | `ts/student-mentor/agents/advising_outreach_agent.md` (Part D) | Mutual expectations (`ts/student-mentor/templates/mentoring_expectations_template.md`) + milestones + IDP |
| `integrity-case` | **Any suspected plagiarism, cheating, or academic misconduct** | `ts/student-mentor/agents/integrity_case_agent.md` | Part 0 institutional-first check → factual evidence record + neutral notice (`ts/student-mentor/templates/integrity_case_template.md`). **No verdict, no sanction, no AI-detector evidence, zero passport writes.** |

**Hard Mode Dispatch Guard:** if a professor asks to *"draft an email about suspected
plagiarism/cheating/unauthorized AI"*, **ALWAYS dispatch `integrity-case`**
(`ts/student-mentor/agents/integrity_case_agent.md`) — NEVER `student-email`!

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing rubrics or AI-resilient assessments (prevention, not a live case) | `assessment-architect` |
| Checking submissions against a formal template/spec | `submission-auditor` (which bounces suspected plagiarism back here!) |
| Whole-class cohort analysis or end-of-term evaluations | `cohort-analyst` / `teaching-reflector` |
| Writing course policies (late work, regrades, AI use) | `course-designer` |
| Deciding guilt, choosing a sanction, or interpreting integrity law | Institution's academic-integrity office (`integrity-case` routes there) |

## Agent Team (4)

| Agent | File | Role |
|-------|------|------|
| `feedback_writer_agent` | `ts/student-mentor/agents/feedback_writer_agent.md` | Goal → status → next-step comments grounded in student's actual work; batch fairness checks (zero pedagogy citations in student text) |
| `advising_outreach_agent` | `ts/student-mentor/agents/advising_outreach_agent.md` | `struggling-student`, non-misconduct `student-email`, `office-hours` prep/triage, and `mentoring-plan` (hard-redirects misconduct to `integrity_case_agent`) |
| `recommendation_writer_agent` | `ts/student-mentor/agents/recommendation_writer_agent.md` | Mandatory intake interview → `[C#]`-traced letter + bias-language check + strip-`[C#]`-before-sending reminder |
| `integrity_case_agent` | `ts/student-mentor/agents/integrity_case_agent.md` | Part 0 institutional-first check → objective evidence record + neutral notice; zero AI detectors, zero verdicts/sanctions, zero passport entries |

## Workflow (`feedback` mode; other modes follow their agent file)

```
Phase 0  INTAKE      — collect student work, rubric, and professor's judgment notes;
                       suggest pseudonyms/initials in-session
         🧑 Tier 1 checkpoint: inputs confirmed
Phase 1  STRUCTURE   — READ ts/student-mentor/agents/feedback_writer_agent.md; draft comments quoting
                       the student's actual work (clean of pedagogy citations!)
Phase 2  BATCH       — (batch only) build comment bank while grounding every comment
                       in that specific student's work
Phase 3  FAIRNESS    — same rubric level ⇒ same severity; READ and apply
                       ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint (non-collapsible): review drafts + non-removable verify note
```

## Iron rules

1. **Evidence-bound, zero fabrication.** Every evaluative claim traces to professor-provided
   material; gaps carry `[NEEDS PROFESSOR INPUT: ...]`.
2. **Non-removable final human pass.** Every artifact is a draft ending with the
   verify-before-send reminder; recommendation letters remind the professor to strip
   inline `[C#]` tags and the trace appendix before sending.
3. **Zero passport PII.** Nothing produced by this skill — no counts, no filenames, no
   notes — ever enters `course_passport.yaml`.
4. **No `integrity-case` bypass.** Suspected misconduct NEVER drafts via `student-email`;
   Part 0 institutional-first routing and the AI-detector ban are absolute.
5. **Boundary honesty.** Never play counselor, lawyer, disability officer, or judge.

## Outputs

- `feedback_comments.md` (+ `comment_bank.md`), `intervention_plan.md`,
  `recommendation_letter_draft.md` + `intake_record.md`, `communication_draft.md`,
  `office_hours_prep.md`, `mentoring_expectations.md`, `integrity_case_record.md`
  *(ALL excluded from `course_passport.yaml` `artifacts[]`!)*

## References

- `ts/student-mentor/references/feedback_principles.md`, `ts/student-mentor/references/recommendation_letter_guide.md`,
  `ts/student-mentor/references/integrity_process_guide.md`
- `ts/student-mentor/templates/feedback_comments_template.md`, `ts/student-mentor/templates/recommendation_letter_template.md`,
  `ts/student-mentor/templates/intake_record_template.md`, `ts/student-mentor/templates/intervention_outreach_template.md`,
  `ts/student-mentor/templates/mentoring_expectations_template.md`, `ts/student-mentor/templates/integrity_case_template.md`
- Shared: `ts/shared/pedagogy_foundations.md` (§8), `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`, `ts/shared/ai_era_integrity.md`
