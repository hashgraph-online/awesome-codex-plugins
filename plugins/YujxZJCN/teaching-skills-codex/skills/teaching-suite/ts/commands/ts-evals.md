---
description: "Thematic, bias-caveated student evaluation analysis / 循证学生评教分析"
argument-hint: "[path/to/evals.csv|xlsx or raw comments, enrollment N]"
---

Trigger the `teaching-reflector` skill in `eval-analysis` mode. Runs `ts/scripts/analyze_scores.py --mode evals` (including straight-lining rate for CN 评教后查成绩) + thematic comment coding with mandatory bias/small-N caveats; stages aggregate findings to `iteration_evidence[]`.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/teaching-reflector/WORKFLOW.md`.
