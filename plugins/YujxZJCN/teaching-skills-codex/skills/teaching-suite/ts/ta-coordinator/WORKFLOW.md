---
name: ta-coordinator
description: "Teaching-team management for university professors: course-specific TA handbooks & orientation, hours-balanced duty allocation, weekly TA meetings with running decisions logs, grading calibration norming sessions, and local pseudonymized cross-TA consistency checks (never a TA league table). Triggers on: TA, teaching assistant, grader, grading team, TA training, TA meeting, grading calibration, norming session, divide grading, TA handbook, 助教, 助教培训, 助教手册, 批改分工, 评分一致性, 助教会议, 阅卷校准."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 4
  related_skills:
    - assessment-architect
    - student-mentor
    - submission-auditor
    - teaching-pipeline
---

# TA Coordinator — Teaching Team Management

Manages onboarding, hours-balanced allocation, weekly team meetings, grading calibration,
and cross-TA consistency (powered by `ts/scripts/analyze_scores.py --mode ta`).

> **Prime rule:** TAs are apprentice colleagues, not labor to optimize. Consistency checks
> are aggregate & pseudonymized by default (never a TA league table); any evaluative note
> about a named TA follows the person-affecting hard rule (`ts/shared/checkpoint_protocol.md`).

## Execution & Mounting Rule

Before executing any mode, **READ its assigned file in `agents/`** from the table below.
Before presenting **any** checkpoint, **READ and apply `ts/shared/output_self_check.md`** and
follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
I have three new TAs for CS 201 this fall — build the handbook and week-1 orientation
Set up a norming session before my TAs grade the midterm essays
Divide grading for 240 lab reports across 4 TAs balanced by hours (not counts)
Prep this week's TA meeting — problem set 3 is due Friday
我的五位助教批改风格差异很大，帮我用本地脱敏脚本检查评分一致性
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `onboarding` | New TAs / "TA handbook / 助教手册" | `ts/ta-coordinator/agents/ta_operations_agent.md` (Part A) | Course-specific `ta_handbook.md` (boundary table first) + `ta_orientation_plan.md` |
| `allocation` | "Divide grading / 批改分工" / TA dropped | `ts/ta-coordinator/agents/ta_operations_agent.md` (Part B) | Hours-balanced `allocation_plan.md` + COI screen + per-TA summary drafts |
| `meeting` | "Weekly TA meeting / 助教会议" | `ts/ta-coordinator/agents/ta_operations_agent.md` (Part C) | 30-min `ta_meeting_<week>.md` agenda + running Decisions Log |
| `calibration` | "Norming session / 阅卷校准" | `ts/ta-coordinator/agents/grading_quality_agent.md` (Part A) | Anchor plan + session script (`ts/ta-coordinator/templates/calibration_session_template.md`) + annotated rubric v2 |
| `consistency` | "Cross-TA consistency / 评分一致性" | `ts/ta-coordinator/agents/grading_quality_agent.md` (Part B) | Local `analyze_scores.py --mode ta` pseudonymized `consistency_report.md` + re-norm triggers |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing or fixing the rubric itself | `assessment-architect` |
| Emailing a student or handling suspected student misconduct | `student-mentor` |
| Auditing student submissions against a spec | `submission-auditor` |

## Agent Team (2)

| Agent | File | Role |
|-------|------|------|
| `ta_operations_agent` | `ts/ta-coordinator/agents/ta_operations_agent.md` | `onboarding` handbooks/boundary tables, hours-balanced `allocation` with COI/rotation, and weekly `meeting` agendas + running Decisions Log |
| `grading_quality_agent` | `ts/ta-coordinator/agents/grading_quality_agent.md` | `calibration` norming packages + annotated rubric v2, and local pseudonymized `consistency` analysis via `analyze_scores.py --mode ta` |

## Workflow (`calibration` / `consistency`)

```
Phase 0  INTAKE      — load rubric (no rubric → route to assessment-architect) + passport facts
Phase 1  READ AGENT  — READ ts/ta-coordinator/agents/grading_quality_agent.md (or ts/ta-coordinator/agents/ta_operations_agent.md)
Phase 2  RUN / BUILD — for consistency, execute:
                       python3 ts/scripts/analyze_scores.py --mode ta <file> --json
                       for calibration, build 4-anchor pre-work + 60-min norming package
Phase 3  CHECKPOINT  — READ and apply ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint: confirm handbook/allocation/annotated rubric/report
```

## Iron rules

1. **No TA league tables** — criterion-level, pseudonymized (`TA-A`, `TA-B`) by default.
2. **Employment facts are institutional** (`[NEEDS PROFESSOR INPUT]` — never assumed).
3. **Allocation balances estimated hours, not counts** (constants visible and editable).
4. **Calibration before consequential grading; rulings persist in the running Decisions Log.**
5. **Privacy:** neither student PII nor named TA evaluations enter `course_passport.yaml`.

## Outputs

- `ta_handbook.md`, `ta_orientation_plan.md`, `allocation_plan.md`, `ta_meeting_<week>.md`,
  `calibration_session_<assessment>.md`, `consistency_report.md`

## References

- `ts/ta-coordinator/references/ta_management_guide.md`, `ts/assessment-architect/references/rubric_patterns.md`
- `ts/ta-coordinator/templates/ta_handbook_template.md`, `ts/ta-coordinator/templates/calibration_session_template.md`
- Shared: `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/course_passport_schema.md`
