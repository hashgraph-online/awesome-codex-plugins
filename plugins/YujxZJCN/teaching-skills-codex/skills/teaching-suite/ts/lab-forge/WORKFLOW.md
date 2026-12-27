---
name: lab-forge
description: "Executable STEM lab and programming assignment builder for university professors: lab handouts (TILT-compliant), seeded per-student synthetic datasets (ground truth isolated in instructor_only/), cold-tested starter repos, visible+hidden autograders feeding submission-auditor, coding-agent verification hooks, and independently executed reference solutions. Triggers on: lab assignment, programming assignment, problem set code, dataset for students, synthetic data, starter code, autograder, solution notebook, Jupyter, 实验作业, 编程作业, 数据集, 实验数据, 起始代码, 自动评分, 自动批改, 实验参考答案, 编程参考答案."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 2
  related_skills:
    - assessment-architect
    - submission-auditor
    - lesson-builder
    - teaching-pipeline
---

# Lab Forge — Executable Teaching-Artifact Team

Builds runnable STEM lab packages: dataset + starter scaffold + verified reference
solution + visible/hidden autograder + TILT handout (`## Criteria & Grading`) +
`verification_record.md`. Connects directly to `submission-auditor` via machine-readable
autograder JSON (`ts/scripts/ingest_materials.py --autograder-json`).

> **Prime rule:** executed, not assumed. Verification runs in-session and ships with the
> package; unexecuted steps carry `[VERIFY: ...]`.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Build the Week 6 regression lab for STAT 210 — it's A3 in the passport
给我的机器学习课做一个编程作业：起始代码 + 分学生随机数据集 + 自动评分 + 过程核验
Write the autograder for this starter repo and emit submission-auditor JSON hooks
Make 4 difficulty-equivalent variants of last year's pathfinding lab
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `lab` | "Build the lab / programming assignment" | `ts/lab-forge/agents/lab_builder_agent.md` → `ts/lab-forge/agents/solution_verifier_agent.md` → `ts/lab-forge/agents/autograder_agent.md` | Complete verified lab package + `instructor_only/` isolation + verification record |
| `dataset` | "Generate synthetic / per-student data" | `ts/lab-forge/agents/lab_builder_agent.md` (Part B) | Verified-recoverable dataset(s) + `instructor_only/ground_truth.md` |
| `starter-code` | "Starter code / scaffold repo" | `ts/lab-forge/agents/lab_builder_agent.md` (Part C) | Cold-tested scaffold repo with pinned env & fenced TODO zones |
| `autograder` | "Autograder / hidden+visible tests" | `ts/lab-forge/agents/autograder_agent.md` | Validated test suite + partial-credit map + `submission_spec_hooks.json` |
| `solution` | "Lab reference solution / 实验参考答案" | `ts/lab-forge/agents/solution_verifier_agent.md` | Cold-solved, executed solution (isolated subagent preferred) + grading notes |
| `variant` | "Make N equivalent lab variants" | `ts/lab-forge/agents/lab_builder_agent.md` (Part B) + `ts/lab-forge/agents/solution_verifier_agent.md` | N variants + equivalence argument + spot-solve record |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Exam/quiz written reference keys (`试卷参考答案`), rubrics, or non-executable briefs | `assessment-architect` |
| Auditing student submissions against the spec/autograder output | `submission-auditor` |
| Ungraded in-class exercises | `lesson-builder` |

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `lab_builder_agent` | `ts/lab-forge/agents/lab_builder_agent.md` | Lab arc & submission contract (Part A), verified synthetic datasets & `instructor_only/` ground-truth isolation (Part B), cold-tested starter repos (Part C) |
| `solution_verifier_agent` | `ts/lab-forge/agents/solution_verifier_agent.md` | **Independent solver** (isolated subagent preferred) from student-facing files only; executes every step, logs defects & friction |
| `autograder_agent` | `ts/lab-forge/agents/autograder_agent.md` | Visible + hidden suites validated against solution (pass) and starter (~0); emits `submission-auditor` JSON + coding-agent verification hooks |

## Workflow (`lab` mode)

```
Phase 0  INTAKE      — load passport assessment_plan[] entry + student environment
Phase 1  DESIGN      — READ ts/lab-forge/agents/lab_builder_agent.md (Part A); arc + submission contract
         🧑 Tier 1 checkpoint: arc, contract & variation plan confirmed
Phase 2  BUILD       — READ ts/lab-forge/agents/lab_builder_agent.md (Parts B & C); generate & test
                       dataset (ground_truth.md + seed map in instructor_only/) + starter repo
Phase 3  SOLVE       — READ ts/lab-forge/agents/solution_verifier_agent.md; dispatch isolated subagent
                       with student files ONLY; execute end-to-end; log real solve time
Phase 4  GRADE       — READ ts/lab-forge/agents/autograder_agent.md; validate tests on solution (pass)
                       and starter (~0); emit submission_spec_hooks.json + viva/diff hooks
Phase 5  PACKAGE     — handout from ts/lab-forge/templates/lab_handout_template.md (## Criteria & Grading)
                       + cold-start test; READ and apply ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint: package + verification_record.md → update passport artifact_ref
```

## Iron rules

1. **Executed, not assumed.** Unexecuted steps carry `[VERIFY: ...]`.
2. **True solution independence.** Dispatch `solution_verifier_agent` in isolation when
   supported; never patch around missing student instructions.
3. **Strict `instructor_only/` isolation.** `ground_truth.md`, `seed_map`, hidden tests,
   and `solution/` MUST reside under `instructor_only/` — never in student dirs,
   autograder error messages, `course_passport.yaml`, or student LMS packages.
4. **Variant fairness & synthetic honesty.** State equivalence arguments and label
   synthetic data clearly.
5. **Physical safety never invented.** Emit `[NEEDS PROFESSOR INPUT]` for lab safety rules.

## Outputs

- `labs/<id>_<slug>/handout.md`, `starter/`, `data/`, `verification_record.md`
- `labs/<id>_<slug>/instructor_only/` — `ground_truth.md`, `seed_map`, `solution/`, `hidden_tests/` (excluded from LMS upload!)
- `labs/<id>_<slug>/grader/submission_spec_hooks.json` (feeds `submission-auditor` via `ingest_materials.py --autograder-json`)

## References

- `ts/lab-forge/references/synthetic_data_patterns.md`, `ts/lab-forge/references/autograder_patterns.md`
- `ts/lab-forge/templates/lab_handout_template.md`
- Shared: `ts/shared/pedagogy_foundations.md`, `ts/shared/ai_era_integrity.md`,
  `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/course_passport_schema.md`
