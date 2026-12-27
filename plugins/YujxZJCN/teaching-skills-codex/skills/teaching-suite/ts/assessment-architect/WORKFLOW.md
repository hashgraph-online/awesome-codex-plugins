---
name: assessment-architect
description: "Builds assessment instruments for university professors: test blueprints, exams, quizzes, question banks, A/B forms, rubrics, TILT project briefs, group projects with peer assessment, AI-resilience integrity audits, verified answer keys, item/grade analysis, and granted accommodations. Triggers on: exam, midterm, final, quiz, test questions, rubric, grading criteria, project brief, group project, peer assessment, question bank, answer key, item analysis, grade analysis, gradebook, cutoff, curve, accommodation, AI-resilience audit, AI-proof, 出题, 试卷, 考试, 测验, 评分标准, 评分量表, 课程项目, 小组作业, 同伴互评, 题库, 参考答案, 试卷参考答案, 考试参考答案, 试题分析, 成绩分析, 考核防作弊设计."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 3
  related_skills:
    - course-designer
    - lesson-builder
    - student-mentor
    - submission-auditor
    - teaching-pipeline
---

# Assessment Architect — Instrument Construction Team

Turns `assessment_plan[]` entries into valid, fair, verified instruments: exams, quizzes,
question banks, rubrics, TILT project & group briefs, AI-resilience audits, verified keys,
local privacy-stripped analytics, and granted accommodations.

> **Prime rule:** blueprint before items (Pedagogy Foundations §10). No exam/quiz item is
> drafted before the professor confirms the content × Bloom blueprint — ever.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Write the midterm for CS 201 — it's A1 in the passport (with A/B forms & Moodle GIFT export)
给我的数据结构课出一份期末A/B卷（中国高校A3双栏格式）及参考答案
Build a rubric and TILT brief for a 4-person group project with peer assessment
Audit my take-home final for AI vulnerability (L1–L5 scale + disclosure template)
我的期末成绩表在这里，帮我做成绩分布分析与优秀率测算
Make the 1.5×-time version of the midterm for a granted accommodation
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `exam` | "Write the midterm/final/exam" | `ts/assessment-architect/agents/exam_builder_agent.md` → `ts/assessment-architect/agents/answer_key_agent.md` → `ts/assessment-architect/agents/integrity_auditor_agent.md` | Blueprint → items + `questions.json` → verified key → integrity audit → logistics |
| `quiz` | Low-stakes retrieval quiz | `ts/assessment-architect/agents/exam_builder_agent.md` → `ts/assessment-architect/agents/answer_key_agent.md` | Mini-blueprint → short retrieval set + verified key + `questions.json` |
| `question-bank` | "Build a question bank / pool" | `ts/assessment-architect/agents/exam_builder_agent.md` → `ts/assessment-architect/agents/answer_key_agent.md` | Tagged item bank with family-ID parallel variants + `questions.json` |
| `rubric` | "Rubric / grading criteria / 评分量表" | `ts/assessment-architect/agents/assignment_rubric_agent.md` (Part A) | Analytic / specs / holistic / single-point rubric + TA calibration anchors |
| `project-brief` | "Design the project / assignment" | `ts/assessment-architect/agents/assignment_rubric_agent.md` (Part B; auto-routes teams to Part C) | TILT brief (Purpose/Task/Criteria) + milestones + AI disclosure |
| `group-assessment` | "Group project + peer assessment / 小组作业" | `ts/assessment-architect/agents/assignment_rubric_agent.md` (Part C + Part A) | Interdependent group brief + individual accountability + CATME peer form + rubric |
| `integrity-check` | "Audit AI vulnerability / 考核防作弊设计" | `ts/assessment-architect/agents/integrity_auditor_agent.md` | Read-only AI-resilience audit (`ts/shared/ai_era_integrity.md`), sets `ai_resilience` |
| `answer-key` | "Make/check the key / 试卷参考答案" | `ts/assessment-architect/agents/answer_key_agent.md` | Independently worked key (subagent + Python STEM verification) + discrepancy flags |
| `item-analysis` | "Analyze exam items / 试题分析" | `ts/assessment-architect/agents/assessment_analyst_agent.md` (Part A) | Local `analyze_scores.py --mode item` report + staged `iteration_evidence[]` |
| `grade-analysis` | "Close gradebook / cutoffs / 成绩分析" | `ts/assessment-architect/agents/assessment_analyst_agent.md` (Part B) | Local `analyze_scores.py --mode grades` report + what-if cutoffs + `iteration_evidence[]` |
| `accommodate` | "Make 1.5×-time / alt-format exam variant" | `ts/assessment-architect/agents/accommodation_designer_agent.md` | Rigor-preserving modified instrument for an *already-granted* accommodation |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| **Suspected student cheating, plagiarism, or live academic misconduct case** | **`student-mentor` (`integrity-case` mode) — ALWAYS route live cases there!** |
| Deciding course-level assessment types, weights, or timing | `course-designer` |
| Executable STEM starter code, synthetic datasets, or autograders | `lab-forge` |
| Checking student submissions against a spec/template | `submission-auditor` |
| Individual student feedback or borderline-student grade appeal | `student-mentor` |

## Agent Team (6)

| Agent | File | Role |
|-------|------|------|
| `exam_builder_agent` | `ts/assessment-architect/agents/exam_builder_agent.md` | Blueprint-first `exam`/`quiz`/`question-bank` builder + `questions.json` emitter + CN A3/B4 print support |
| `answer_key_agent` | `ts/assessment-architect/agents/answer_key_agent.md` | **Independent solver** (isolated subagent + executable Python/SymPy STEM check); discrepancy & `[VERIFY]` honesty |
| `assignment_rubric_agent` | `ts/assessment-architect/agents/assignment_rubric_agent.md` | `rubric` (analytic/specs/holistic/single-point), TILT `project-brief`, and `group-assessment` with peer form |
| `integrity_auditor_agent` | `ts/assessment-architect/agents/integrity_auditor_agent.md` | Read-only AI-resilience auditor (`P/D/O` & `L1`–`L5`, 5-min viva, coding-agent checks; zero detectors) |
| `assessment_analyst_agent` | `ts/assessment-architect/agents/assessment_analyst_agent.md` | Local PII-stripped `item-analysis` & `grade-analysis` via `analyze_scores.py`; stages `iteration_evidence[]` |
| `accommodation_designer_agent` | `ts/assessment-architect/agents/accommodation_designer_agent.md` | Person-affecting operationalizer of already-granted accommodations with equivalent rigor |

## Workflow (`exam` mode)

```
Phase 0  INTAKE      — load passport assessment_plan[] entry + region_preset (or standalone intake)
Phase 1  BLUEPRINT   — READ ts/assessment-architect/agents/exam_builder_agent.md (Phase 1); build content × Bloom matrix
                       + time budget (ts/shared/workload_constants.md) — ZERO items drafted yet
         🧑 Tier 1 checkpoint: blueprint confirmed BEFORE any item exists
Phase 2  ITEMS       — READ ts/assessment-architect/agents/exam_builder_agent.md (Phase 2); draft tagged items +
                       assessments/<id>_questions.json (for LMS export / A-B variants)
Phase 3  KEY         — READ ts/assessment-architect/agents/answer_key_agent.md; dispatch isolated subagent (student
                       exam only) + run Python/SymPy verification for STEM items; surface ALL
                       discrepancies at checkpoint
Phase 4  INTEGRITY   — READ ts/assessment-architect/agents/integrity_auditor_agent.md; audit against ts/shared/ai_era_integrity.md
Phase 5  ASSEMBLE    — exam doc + A/B variants (export_lms.py --variants) + Quality Gate U3
                       extra-time note + DOCX/PDF export option (render_document.py);
                       READ and apply ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint: instrument confirmed → update passport artifact_ref, ai_resilience,
            artifacts[] (keep key & accommodation files OUT of student folders / passport)
```

## Iron rules

1. **Blueprint first, always.** Never draft items before the professor confirms the blueprint.
2. **Item–outcome traceability.** Every item carries an LO ID and Bloom/domain level.
3. **True key independence.** Dispatch `answer_key_agent` in isolation when supported, execute
   Python/SymPy for STEM calculations, and surface every discrepancy at the checkpoint.
4. **Integrity by design, never detection.** Never recommend AI detectors; never call any
   instrument "AI-proof"; route live misconduct suspicions strictly to `student-mentor` `integrity-case`.
5. **Single-writer & privacy discipline.** Analytics (`item-analysis`, `grade-analysis`) run
   locally via `analyze_scores.py`, output aggregates only, and stage into `iteration_evidence[]`
   (never writing `iteration_history[]` directly). Accommodation variants never name the
   student or condition and never enter passport `artifacts[]`.

## Outputs

- `assessments/<id>_blueprint.md`, `assessments/<id>_<slug>.md`, `assessments/<id>_questions.json`
- `assessments/<id>_key.md` (instructor-only, separate from student files)
- `assessments/<id>_rubric.md`, `assessments/<id>_forms/` (optional A/B variants)
- `integrity_audit.md`, `item_analysis_report.md`, `grade_report.md`
- `assessments/<id>_<accommodation>_variant.md` (person-affecting, NOT in passport `artifacts[]`)

## References

- `ts/assessment-architect/references/item_writing_rules.md`, `ts/assessment-architect/references/rubric_patterns.md`,
  `ts/assessment-architect/references/grade_analysis_guide.md`, `ts/assessment-architect/references/peer_assessment_guide.md`,
  `ts/assessment-architect/references/lms_export_format.md`, `ts/assessment-architect/references/exam_production_guide.md`
- `ts/assessment-architect/templates/test_blueprint_template.md`, `ts/assessment-architect/templates/project_brief_template.md`,
  `ts/assessment-architect/templates/group_project_template.md`, `ts/assessment-architect/templates/grade_report_template.md`,
  `ts/assessment-architect/templates/ai_declaration_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/workload_constants.md`,
  `ts/shared/pedagogy_foundations.md`, `ts/shared/ai_era_integrity.md`,
  `ts/shared/quality_gate_protocol.md`, `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`, `ts/shared/course_passport_schema.md`
