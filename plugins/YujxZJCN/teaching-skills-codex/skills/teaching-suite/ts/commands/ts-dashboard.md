---
description: "Generate single-file HTML course dashboard / 生成单文件HTML课程总览看板"
argument-hint: "[path/to/course_passport.yaml]"
---

Trigger the `teaching-pipeline` skill in `dashboard` mode. Runs `python3 ts/scripts/build_dashboard.py <passport>` to generate `course_dashboard.html` next to the passport with live Gate 1.5/3.5 checks, content markers, calendar, alignment matrix, and clickable local links.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/teaching-pipeline/WORKFLOW.md`.
