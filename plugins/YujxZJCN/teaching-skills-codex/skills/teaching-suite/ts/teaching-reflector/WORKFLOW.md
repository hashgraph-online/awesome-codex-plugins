---
name: teaching-reflector
description: "Evidence-honest teaching reflection for university professors: thematic/bias-caveated student evaluation analysis (incl. CN 评教后查成绩 straight-lining check), mid-semester feedback, peer observation, teaching portfolios (US/EU/CN 教学创新大赛 & 一流课程), elicited teaching statements, and IRB-first SoTL designs. Triggers on: student evaluations, course evaluations, teaching feedback analysis, mid-semester feedback, peer observation, teaching portfolio, teaching statement, teaching philosophy, SoTL, scholarship of teaching, improve my course, 学生评教, 教学评价, 期中反馈, 同行听课, 教学档案, 教学理念, 教学陈述, 教学创新大赛, 一流课程申报, 教学研究, 课程改进."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 5
  related_skills:
    - course-designer
    - student-mentor
    - teaching-pipeline
---

# Teaching Reflector — Evidence Into Improvement and Career Artifacts

Turns teaching evidence into course improvement (`eval-analysis`, `midcourse`,
`peer-observation`) and career/research artifacts (`portfolio`, `teaching-statement`,
`sotl`). Uses local deterministic scalar statistics (`ts/scripts/analyze_scores.py --mode evals`)
and enforces Pedagogy Foundations §11 bias honesty throughout.

> **Prime rule:** evidence honesty. Student evaluations measure student *experience*, not
> teaching quality (§11). Career artifacts use ONLY real professor-supplied material.

## Execution & Mounting Rule

Before executing any mode, **READ its assigned file in `agents/`** from the table below.
Before presenting **any** checkpoint, **READ and apply `ts/shared/output_self_check.md`** and
follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Here are my course evals (evals.csv) for CS 201 — what should I actually change?
帮我分析这学期的学生评教结果（注意评教后查成绩的机械勾选情况）
Design a mid-semester feedback survey for my 8-week seminar
A colleague is observing my lecture next Tuesday; help me prepare
I'm going up for tenure / preparing a 教学创新大赛成果报告 — assemble my portfolio and statement
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `eval-analysis` | End-of-term evaluations in hand | `ts/teaching-reflector/agents/feedback_analyst_agent.md` (Part A) | `analyze_scores.py` scalars + thematic coding + triangulation → `eval_analysis_report.md` + `iteration_evidence[]` |
| `midcourse` | Mid-semester pulse check (30%–45% of term) | `ts/teaching-reflector/agents/feedback_analyst_agent.md` (Part B) | 3–5 item survey + fast analysis + 3-bin closing-the-loop announcement |
| `peer-observation` | Being observed or observing a colleague | `ts/teaching-reflector/agents/inquiry_observer_agent.md` (Part A) | `observation_brief.md` or `observation_protocol.md` (formative/evaluative kept separate) |
| `portfolio` | Tenure/promotion/award/Advance HE/一流课程/教学创新大赛 | `ts/teaching-reflector/agents/career_dossier_agent.md` (Part A) | Artifact-aligned `teaching_portfolio/` + explicit gap list |
| `teaching-statement` | "Write my teaching philosophy / statement" | `ts/teaching-reflector/agents/career_dossier_agent.md` (Part B) | Socratic elicitation → professor-voiced `teaching_statement.md` |
| `sotl` | "Study whether teaching change X worked" | `ts/teaching-reflector/agents/inquiry_observer_agent.md` (Part B) | IRB-first `sotl_design.md` with confounds + can/cannot-claim lists |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Acting on one identifiable student (feedback, outreach, letter, misconduct) | `student-mentor` |
| Redesigning course outcomes/assessments/schedule | `course-designer` (`redesign`) |
| Full multi-stage lifecycle | `teaching-pipeline` |

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `feedback_analyst_agent` | `ts/teaching-reflector/agents/feedback_analyst_agent.md` | `eval-analysis` (local `analyze_scores.py --mode evals`, CN straight-lining check, §11 caveat, thematic triangulation) & proportional `midcourse` loops; stages `iteration_evidence[]` |
| `career_dossier_agent` | `ts/teaching-reflector/agents/career_dossier_agent.md` | Evidence-bound `portfolio` (US/EU/CN genres) & Socratic-elicitation `teaching-statement` (zero boilerplate/fabrication) |
| `inquiry_observer_agent` | `ts/teaching-reflector/agents/inquiry_observer_agent.md` | Bidirectional `peer-observation` (formative vs evaluative) & IRB-first `sotl` inquiry design |

## Workflow (`eval-analysis` mode)

```
Phase 0  INTAKE        — collect comments + scalar export + course_passport.yaml (region_preset)
Phase 1  ANALYZE       — READ ts/teaching-reflector/agents/feedback_analyst_agent.md (Part A); run
                         python3 ts/scripts/analyze_scores.py --mode evals <file> --preset <preset> --json
                         and code open comments inductively (2 passes, verbatim quotes, filter abuse)
Phase 2  TRIANGULATE   — cross-check each theme vs grades/items/observation/prior evals
Phase 3  REPORT        — emit eval_analysis_report.md with §11 caveat block + 2–3 prioritized
                         changes; READ and apply ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint: report confirmed → stage aggregate summary into passport
            iteration_evidence[] (Stage 6 iteration_coach writes iteration_history[])
```

## Iron rules

1. **Mandatory §11 bias caveats** (plus CN straight-lining rate when applicable). Never
   rank colleagues on small-N scalars.
2. **Verbatim quotes, filtered abuse** (abusive comments reported as count + category only).
3. **Never average Likert scales without full distributions & ordinal-convention label.**
4. **Zero fabricated career material.** Portfolio and statement come solely from real
   professor-supplied evidence; gaps are `[NEEDS PROFESSOR INPUT]`.
5. **SoTL starts with ethics/IRB** before any study design is drafted.
6. **Single-writer passport staging:** stage aggregate findings in `iteration_evidence[]`;
   never write directly to `iteration_history[]`.

## Outputs

- `eval_analysis_report.md` (stages aggregate evidence into `iteration_evidence[]`)
- `midcourse_survey.md`, `midcourse_findings.md`, closing-the-loop announcement draft
- `observation_brief.md` or `observation_protocol.md`
- `teaching_portfolio/`, `teaching_statement.md`, `sotl_design.md`

## References

- `ts/teaching-reflector/references/eval_analysis_protocol.md`, `ts/teaching-reflector/references/teaching_statement_guide.md`
- `ts/teaching-reflector/templates/midcourse_survey_template.md`, `ts/teaching-reflector/templates/observation_brief_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/pedagogy_foundations.md` (§11),
  `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/course_passport_schema.md`
