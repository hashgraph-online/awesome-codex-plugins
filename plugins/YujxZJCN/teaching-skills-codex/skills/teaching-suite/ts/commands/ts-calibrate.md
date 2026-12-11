---
description: "TA grading norming session package & agreement stats / 助教阅卷校准会方案"
argument-hint: "[assignment rubric + sample anchor scripts]"
---

Trigger the `ta-coordinator` skill in `calibration` mode. Builds a TA grading calibration package (anchor set, pre-work, facilitation script, annotated-rubric decisions log) and computes agreement via `ts/scripts/analyze_scores.py --mode ta`.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/ta-coordinator/WORKFLOW.md`.
