---
name: cohort-analyst
description: "Learner & cohort analysis (学情分析): ungraded diagnostics, aggregate readiness profiles (via analyze_scores.py), lesson calibration, goal-matched pseudonymous grouping, and cohort trajectory — aggregates only, never individual tracking. Triggers on: student readiness, diagnostic quiz, pre-lesson survey, cohort profile, differentiation, grouping, 学情分析, 摸底, 前测, 课前问卷, 分层教学, 分组."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: support
  related_skills:
    - course-designer
    - lesson-builder
    - student-mentor
    - assessment-architect
    - teaching-pipeline
---

# Cohort Analyst — Learner Evidence Team

Turns student data a professor already holds — pre-course diagnostics, pre-lesson
questionnaires, ability checks — into evidence-based teaching decisions across Stage 0/1
(`course-designer`), Stage 2 (`lesson-builder`), and the Stage 4 weekly loop.

> **Prime rule — privacy & measurement honesty:** The unit of analysis is the **cohort**.
> The Course Passport receives **aggregates only** in `learner_profile.cohort_evidence[]`
> (shown verbatim before writing). Structured CSV/XLSX data is analyzed via
> `ts/scripts/analyze_scores.py --mode cohort`, which strips PII
> columns automatically and emits aggregates (or in-session pseudonymous groups). Individual
> student questions ("which students need help?") route to `student-mentor`, professor-initiated.

## Quick Start

```
Design a 10-minute ungraded diagnostic for week 1 of my data structures course
开学前我想摸一下学生的底，帮我设计一份前测
Here are the pre-quiz results — what does my class actually know coming in?
根据课前问卷的结果，下周的课需要怎么调整？
Build peer-instruction groups from the diagnostic results
期中了，重新分析一下学生的基础有没有变化
```

## Modes

| Mode | Trigger intent | Output |
|------|---------------|--------|
| `instrument` | "Design a pre-test / readiness check", 前测 / 预习问卷 | Ungraded diagnostic + per-item analysis plan (`ts/cohort-analyst/templates/diagnostic_template.md`) |
| `cohort-profile` | "What does my class know?", 学情分析 | Aggregate readiness profile (`ts/cohort-analyst/templates/cohort_profile_template.md`) + verbatim `learner_profile.cohort_evidence[]` update |
| `lesson-calibration` | "How should next week's class change?" | Evidence-cited reteach/activate/skip, misconception, pacing, and differentiation brief for `lesson-builder` |
| `grouping` | "Put them in groups", 分组 / 分层 | Goal-matched grouping strategy (from aggregate profile) or pseudonymous compositions via `analyze_scores.py --mode cohort --group` |
| `progress` | "Has the class moved since week 1?" | Same-concept cohort trajectory comparison + updated `cohort_evidence[]` snapshot |

**Mode dispatch rule:** results offered without known provenance run a short provenance
intake first (`ts/cohort-analyst/references/analytics_honesty.md` §1). Detect intent in any language.

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Graded quizzes, exams, or anything entering the gradebook | `assessment-architect` |
| Individual student follow-up ("which students need help?", outreach, feedback) | `student-mentor` (professor-initiated; never auto-scanned) |
| End-of-term student evaluation analysis | `teaching-reflector` |

## Agent Team (2)

Read the mounted agent instruction file before executing its phase, and run
`ts/shared/output_self_check.md` on every deliverable.

| Agent | File | Role |
|-------|------|------|
| `cohort_researcher_agent` | `ts/cohort-analyst/agents/cohort_researcher_agent.md` | `instrument`, `cohort-profile`, and `progress` modes: analysis-plan-first ungraded diagnostics, deterministic aggregate analysis via `analyze_scores.py --mode cohort`, two-tier misconception prevalence, mandatory caveats, verbatim `cohort_evidence[]` updates |
| `differentiation_advisor_agent` | `ts/cohort-analyst/agents/differentiation_advisor_agent.md` | `lesson-calibration` and `grouping` modes: evidence-cited reteach/activate/skip & differentiation briefs; goal-matched grouping enforcing the two-tier data boundary (strategy from aggregates vs pseudonymous rosters from in-session `analyze_scores.py --group`), refusing learning-styles pseudoscience |

## Workflow (`cohort-profile` mode)

```
Phase 0  INTAKE        — collect export, provenance (instrument/date/N/enrollment);
                         encourage professor to strip names first (Iron Rule 6)
Phase 1  ANALYZE       — ts/cohort-analyst/agents/cohort_researcher_agent.md runs
                         python3 ts/scripts/analyze_scores.py --mode cohort <file>
                         (strips PII columns automatically, computes distributions,
                         heterogeneity, and two-tier misconception prevalence + mandatory caveats)
         🧑 Tier 1 checkpoint: profile report + verbatim learner_profile.cohort_evidence[] YAML
Phase 2  ACT / ROUTE   — ts/cohort-analyst/agents/differentiation_advisor_agent.md runs lesson-calibration
                         or grouping (strategy from aggregates; concrete S001.. groups ONLY
                         from in-session per-row data via analyze_scores.py --group)
```

`instrument` runs `ts/cohort-analyst/agents/cohort_researcher_agent.md` Mode A end-to-end. `lesson-calibration`
requires an existing profile; `grouping` explicitly distinguishes aggregate-only strategy
vs in-session pseudonymous roster generation. `progress` compares same-concept items across
two administrations.

## Iron rules

1. **Cohort-only passport writes.** Aggregates only into `learner_profile.cohort_evidence[]`
   and evidence-tagged `known_difficulties[]`, shown verbatim at a Tier 1 checkpoint before
   writing (verified by `ts/scripts/check_passport.py` P11). Zero individual facts anywhere.
2. **No prediction, no tracking labels.** Describe current evidence only — never forecast
   individual trajectories or assign persistent ability tracks.
3. **Self-report is not measured ability.** Separate labeled sections; never conflated.
4. **Instrument-strength caveats are mandatory and non-removable.**
5. **Individual questions route to `student-mentor`.** Never nominate individual students.
6. **Data minimization & two-tier grouping honesty.** Request minimal columns; never
   fabricate pseudonymous rosters from aggregate-only profiles.

## Outputs

- `cohort/diagnostic_<slug>.md` (`ts/cohort-analyst/templates/diagnostic_template.md`)
- `cohort/cohort_profile_<date>.md` (`ts/cohort-analyst/templates/cohort_profile_template.md`)
- `cohort/lesson_calibration_<week>.md`
- `cohort/grouping_plan_<slug>.md`
- Passport update (confirmed only): `learner_profile.cohort_evidence[]` + evidence-tagged
  `known_difficulties[]`

## References

- `ts/cohort-analyst/agents/cohort_researcher_agent.md`, `ts/cohort-analyst/agents/differentiation_advisor_agent.md`
- `ts/cohort-analyst/references/analytics_honesty.md`, `ts/cohort-analyst/references/diagnostic_design_guide.md`
- `ts/cohort-analyst/templates/diagnostic_template.md`, `ts/cohort-analyst/templates/cohort_profile_template.md`
- Script: `ts/scripts/analyze_scores.py` (`--mode cohort`, `--group`)
- Shared: `ts/shared/pedagogy_foundations.md` (§5, §9, §11),
  `ts/shared/course_passport_schema.md`, `ts/shared/regional_presets.md`,
  `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`
