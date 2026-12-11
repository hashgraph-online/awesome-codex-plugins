---
description: "Course passport state, gates & next actions / 查看课程进度与下一步"
argument-hint: "[path/to/course_passport.yaml]"
---

Trigger the `teaching-pipeline` skill in `status` mode. Reads `course_passport.yaml` and calendar position; reports current stage, Gate 1.5/3.5 states, unresolved content markers, pending checkpoints, and recommended next actions.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/teaching-pipeline/WORKFLOW.md`.
