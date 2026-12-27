---
name: accreditation-mapper
description: "Accreditation and program-assessment documentation for university professors (ABET, AACSB, CN 2024 工程教育认证 11 条毕业要求 / 审核评估 / 一流课程, EU-UK ESG / EUR-ACE / UK QAA): verbatim criteria registers, evidence-verified LO × criterion matrices, coverage gap analyses, evidence indexes, and honesty-capped self-study drafts. Triggers on: accreditation, ABET, AACSB, EUR-ACE, QAA, ESG, program outcomes, curriculum map, self-study, continuous improvement report, 专业认证, 工程教育认证, 培养方案矩阵, 毕业要求, 指标点, 课程目标达成, 审核评估, 自评报告, 持续改进, 课程矩阵."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 1
  related_skills:
    - course-designer
    - teaching-pipeline
    - teaching-reflector
---

# Accreditation Mapper — Outcomes-to-Standards Documentation Team

Maps course outcomes → program outcomes → accreditation criteria across US (`ABET`, `AACSB`),
CN (`工程教育认证 2024 版 11 条毕业要求/指标点`, `本科教育教学审核评估`, `一流本科课程`),
and EU-UK (`ESG`, `EUR-ACE`, `UK QAA`) frameworks (`ts/accreditation-mapper/references/accreditation_frameworks.md`),
verifying every matrix cell against actual `course_passport.yaml` artifacts.

> **Prime rule:** the professor claims the mapping; this skill verifies the evidence chain
> (`CLAIMED` / `EVIDENCED` / `HOLLOW`) and caps self-study claims accordingly.

## Execution & Mounting Rule

Before executing any mode, **READ its assigned file in `agents/`** from the table below.
Before presenting **any** checkpoint, **READ and apply `ts/shared/output_self_check.md`** and
follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Map my CS 201 outcomes to our ABET student outcomes (2025-26 cycle criteria attached)
按《工程教育认证标准（2024版）》11条毕业要求与我院指标点，构建课程目标支撑矩阵
Identify weak or hollow coverage gaps across our mapped criteria
Assemble the evidence index and draft the continuous-improvement self-study section
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `map` | "Map course to program outcomes / 课程矩阵" | `ts/accreditation-mapper/agents/mapping_auditor_agent.md` (Part A) | Version-pinned criteria register + `outcome_matrix.md` (`CLAIMED`/`EVIDENCED`/`HOLLOW`) |
| `gap` | "Where is coverage weak / 差距分析" | `ts/accreditation-mapper/agents/mapping_auditor_agent.md` (Part B) | Prioritized `gap_analysis.md` routing design fixes to `course-designer` |
| `evidence` | "Assemble accreditation evidence package" | `ts/accreditation-mapper/agents/compliance_writer_agent.md` (Part A) | Aggregate-only `evidence_index.md` + missing-evidence cheapest honest fixes |
| `self-study` | "Draft self-study / 自评报告 / 持续改进" | `ts/accreditation-mapper/agents/compliance_writer_agent.md` (Part B) | Footnoted, evidence-capped `self_study_section.md` draft |

**Mode dispatch rule:** `gap`, `evidence`, and `self-study` require a confirmed, version-pinned
`outcome_matrix.md` (none → run `map` first).

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing or revising course learning outcomes / syllabi | `course-designer` |
| Analyzing student evaluations or building a personal career dossier | `teaching-reflector` |
| Whole-program degree restructuring | Out of scope (this skill audits and documents) |

## Agent Team (2)

| Agent | File | Role |
|-------|------|------|
| `mapping_auditor_agent` | `ts/accreditation-mapper/agents/mapping_auditor_agent.md` | Verbatim criteria register + evidence-verified `map` matrix (`CLAIMED`/`EVIDENCED`/`HOLLOW`) + read-only `gap` remediation routing |
| `compliance_writer_agent` | `ts/accreditation-mapper/agents/compliance_writer_agent.md` | Aggregate-only `evidence` package assembly + evidence-capped `self-study` & `iteration_history[]` continuous-improvement prose |

## Workflow (`map` → `gap` / `evidence` → `self-study`)

```
Phase 0  INTAKE      — collect current verbatim standard text + version/year (never guess!)
         🧑 Tier 1 checkpoint: standard version & verbatim text confirmed
Phase 1  REGISTER    — READ ts/accreditation-mapper/agents/mapping_auditor_agent.md (Part A); normalize register
         🧑 Tier 1 checkpoint: register & vague-criterion readings confirmed
Phase 2  MATRIX      — elicit professor strength claims; compute EVIDENCED/CLAIMED/HOLLOW
                       from course_passport.yaml; flag over-mapping
         🧑 Tier 1 checkpoint: matrix confirmed → save ts/accreditation-mapper/templates/outcome_matrix_template.md
Phase 3  DOWNSTREAM  — `gap` (mapping_auditor Part B) | `evidence` / `self-study`
                       (READ ts/accreditation-mapper/agents/compliance_writer_agent.md); READ and apply
                       ts/shared/output_self_check.md before every Tier 1 checkpoint
```

## Iron rules

1. **Current verbatim standard text comes from the professor** (never substitute reference shapes).
2. **Claims and evidence are strictly separated** (`EVIDENCED` / `CLAIMED` / `HOLLOW`).
3. **No compliance inflation:** self-study prose strength is capped by evidence status.
4. **Read-only on course design:** gaps route to `course-designer`.
5. **Version pinning & aggregate-only privacy:** no student PII enters accreditation indexes.

## Outputs

- `outcome_matrix.md` (`ts/accreditation-mapper/templates/outcome_matrix_template.md`), `gap_analysis.md`,
  `evidence_index.md` (`ts/accreditation-mapper/templates/evidence_index_template.md`), `self_study_section.md`

## References

- `ts/accreditation-mapper/references/accreditation_frameworks.md` (orientation only — ABET, AACSB, CN 2024 11-req
  / 审核评估 / 一流课程 / 教学创新大赛, EU-UK ESG / EUR-ACE / UK QAA / Advance HE)
- `ts/accreditation-mapper/templates/outcome_matrix_template.md`, `ts/accreditation-mapper/templates/evidence_index_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/course_passport_schema.md`,
  `ts/shared/alignment_gate_protocol.md`, `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`
