---
name: teaching-pipeline
description: "Full teaching-lifecycle orchestrator for university professors driving 6 core sibling skills + 8 extensions over the Course Passport (US/CN/EU-UK presets): design → alignment gate → build → assess → quality gate → weekly delivery → reflection → next-term improvement, plus mid-entry syllabus ingestion and HTML course dashboard. Triggers on: teach a course, prepare my course, full course pipeline, course lifecycle, new semester, mid-entry, import my syllabus, course status, what's next for my course, course dashboard, course overview, 开课, 备一门课, 新学期, 整门课, 课程全流程, 教学流程, 导入大纲, 课程状态, 课程总览, 下一步."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: orchestrator
  related_skills:
    - course-designer
    - lesson-builder
    - assessment-architect
    - student-mentor
    - submission-auditor
    - teaching-reflector
---

# Teaching Pipeline — Course Lifecycle Orchestrator

Orchestrates the teaching lifecycle — design, build, assess, deliver, reflect, improve —
by dispatching the **six core sibling skills** plus **eight on-demand extensions** over a
single `course_passport.yaml` (`ts/shared/course_passport_schema.md`).

> **Prime rule:** teaching is cyclic and calendar-bound. Stage 4 is a weekly loop and
> Stage 6 feeds next term's Stage 1. The Course Passport plus today's calendar position —
> never chat history — determines what happens next.

## Execution & Mounting Rule

Before executing any mode or stage, **READ its assigned agent file in `agents/`** from
the table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow the two-tier cadence in
`ts/shared/checkpoint_protocol.md`.

## Quick Start

```
I'm teaching a new course on machine learning next semester — run the whole pipeline
新学期要开一门《数据结构》（中国高校16周），帮我把整门课准备出来
I already have last year's syllabus.docx — import it and pick up from there
It's week 6, what's next for my course?
给我生成当前课程的 HTML 总览仪表盘
Term just ended, here are my student evals — close out the semester
```

## Modes

| Mode | Trigger intent | Agent to read first | What it does |
|------|---------------|---------------------|--------------|
| `full` | "Prepare a whole course", new course from scratch | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` (Parts A & B) | Stage 0 → 6 lifecycle over Course Passport, gates at 1.5 & 3.5 (no duplicate intake/gate) |
| `mid-entry` | Arrives with existing syllabus/materials or mid-term | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` (Part C) | Ingest via `ingest_materials.py`, confirm passport, validate via `align-check`, enter at right stage |
| `status` | "What's next?", "course status", 课程状态 / 下一步 | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` (Part D) | Read-only status: stage, calendar week, gates, pending confirmations, next concrete action |
| `new-term` | "Teaching it again", new semester of existing course | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` (Part B) | Stage 6 → Stage 1 re-entry: loads `iteration_history` + redesign brief into `course-designer` `redesign` |
| `dashboard` | "Course overview / dashboard", 课程总览 | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` (Part D) | Runs `ts/scripts/build_dashboard.py <passport>` → single-file `course_dashboard.html` |

**Mode dispatch rule:** existing `course_passport.yaml` + vague request → run `status`
first; never restart `full` over an existing passport.

### Task-Oriented Shortcuts (Chaining Common Real-World Tasks)

| Professor says | Pipeline / skill chain |
|---|---|
| "Prepare next week's class + finished slides" | `lesson-builder` (`full`) → `deck-studio` (`deck`) |
| "Build Lab 3 and grade submissions" | `lab-forge` (`lab`) → `submission-auditor` (`spec` + `batch-audit`) |
| "Import old syllabus & redesign for CN/EU-UK" | `teaching-pipeline` (`mid-entry` via `ingest_materials.py`) → `course-designer` (`redesign`) |
| "Close out the semester" | `assessment-architect` (`grade-analysis`) + `teaching-reflector` (`eval-analysis`) → Stage 6 `iteration_coach_agent` |

## Stage Map

```
Stage 0  CONTEXT    — pipeline_controller intake (facts, region_preset, calendar)  🧑 Tier 1
Stage 1  DESIGN     — course-designer (skip_phase0_intake, skip_phase4_audit)      🧑 Tier 1/2
Gate 1.5 ALIGNMENT  — READ ts/teaching-pipeline/agents/gate_runner_agent.md; check_passport +           ✓ Tier 1 ack
                      check_alignment_gate (BLOCK → Stage 1, max 3 rounds)
Stage 2  BUILD      — lesson-builder week-batch (just-in-time depth by default)    🧑 Tier 2 (Tier 1 on flags)
Stage 3  ASSESS     — assessment-architect per assessment_plan + integrity-check   🧑 Tier 1 blueprint + item
Gate 3.5 QUALITY    — READ ts/teaching-pipeline/agents/gate_runner_agent.md; check_quality_gate +       ✓ Tier 1 ack
                      check_content_markers --strict (BLOCK → Stage 2/3, max 3)
Stage 4  DELIVER    — weekly loop: JIT lessons · on-demand student-mentor &        🧑 Tier 2 weekly;
                      submission-auditor · proportional midcourse (30%–45% wks)       Tier 1 person-affecting
Stage 5  REFLECT    — teaching-reflector eval-analysis + triangulation             🧑 Tier 1
Stage 6  IMPROVE    — READ ts/teaching-pipeline/agents/iteration_coach_agent.md (sole writer of         🧑 Tier 1
                      iteration_history[]); prioritized changes + redesign brief
```

## Stage 4 — Weekly Delivery Loop

- **Resumable by calendar:** compute current week strictly from `term_calendar` + today.
- **On-demand student support only:** never auto-scan rosters or grades for struggling
  students; privacy is structural, not configurable.
- **Proportional midcourse window:** offer `teaching-reflector` `midcourse` ONCE at
  **30%–45% of `course.weeks`** (e.g. W3–W4 in 8-week terms, W5–W7 in 16-week terms).
- **Person-affecting hard rule:** feedback, letters, interventions, accommodations, and
  integrity cases follow Tier 1 checkpoints and NEVER enter `course_passport.yaml`.

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `pipeline_controller_agent` | `ts/teaching-pipeline/agents/pipeline_controller_agent.md` | State machine dispatch, passport custody/validation/resume, brownfield `mid-entry` ingestion, `status` & `dashboard` |
| `gate_runner_agent` | `ts/teaching-pipeline/agents/gate_runner_agent.md` | Executes Gate 1.5 & Gate 3.5 scripts + judgment checks; sole writer of `gates.*`; 3-round `resolved` escalation |
| `iteration_coach_agent` | `ts/teaching-pipeline/agents/iteration_coach_agent.md` | Stage 6 sole writer of `iteration_history[]`; consolidates `iteration_evidence[]`, evals, grades, patterns, cohort profiles |

## Extension Skills (8, On-Demand)

| Stage | Extension | When |
|-------|-----------|------|
| 1 / 6 | `accreditation-mapper` | Accreditation matrices (ABET/AACSB/CN 2024 11-req/ESG/QAA), evidence, self-study |
| 2 | `deck-studio` | Render slide decks (Marp/Pandoc/Beamer/python-pptx), themes, figures, restyle |
| 2 | `media-scripter` | Recorded mini-lecture scripts, storyboards, captions, podcast audio |
| 2–3 | `lab-forge` | Executable STEM labs, per-student datasets, autograders → `submission-auditor` |
| 4 | `course-publisher` | Announcements (email / 微信群), weekly emails, course site, full-course `.imscc` |
| 4 | `ta-coordinator` | TA handbooks, grading calibration, hours allocation, cross-TA consistency |
| any | `bilingual-courseware` | Professor-confirmed glossaries, glossary-bound translation, paired sync |
| 0–1 / 4 | `cohort-analyst` | Pre-term/pre-lesson diagnostics, aggregate readiness profiles, pseudonymous grouping |

## Iron Rules

1. **Passport is the single source of truth** (Schema v1.1).
2. **Gates are non-skippable in pipeline mode** (Tier 1 ack required; 3-round escalation
   via `resolved: <decision>`; standalone skills never force gates).
3. **Downward order enforced, zero duplicate passes** (Stage 0/1 intake and Gate 1.5 run
   once each in `full` mode; `mid-entry` validates rather than re-deriving).
4. **Single-writer `iteration_history[]`:** standalone skills stage aggregate evidence in
   `iteration_evidence[]`; only `iteration_coach_agent` writes `iteration_history[]`.
5. **Calendar & PII honesty:** never invent term dates; never store student PII or
   per-student artifact paths in `course_passport.yaml`.

## Does NOT Trigger

Single-artifact requests route directly to their specific skill (`course-designer`,
`lesson-builder`, `assessment-architect`, `student-mentor`, `submission-auditor`,
`teaching-reflector`, or the 8 extensions).

## References

- `ts/teaching-pipeline/references/pipeline_state_machine.md`
- Shared: `ts/shared/course_passport_schema.md`, `ts/shared/regional_presets.md`,
  `ts/shared/alignment_gate_protocol.md`, `ts/shared/quality_gate_protocol.md`,
  `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/ai_era_integrity.md`, `ts/shared/pedagogy_foundations.md`
