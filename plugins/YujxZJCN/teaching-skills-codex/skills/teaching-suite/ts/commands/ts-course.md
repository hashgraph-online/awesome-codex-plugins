---
description: "Backward course design (outcomes → assessments → schedule → syllabus) / 完整反向课程设计"
argument-hint: "[course topic, level, enrollment, region preset (US/CN/EU-UK)]"
---

Trigger the `course-designer` skill in `full` mode. Complete backward design: outcomes → assessment plan → schedule → syllabus, honoring `course.region_preset` (`US`/`CN`/`EU-UK`) and `policies.grading_model`. Initializes or updates `course_passport.yaml` with checkpoints at each phase.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/course-designer/WORKFLOW.md`.
