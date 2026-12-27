---
description: "Ingest existing syllabus/materials and enter mid-pipeline / 导入现有大纲中途接入"
argument-hint: "[path/to/syllabus.docx|pdf|md or existing course files]"
---

Trigger the `teaching-pipeline` skill in `mid-entry` mode. Ingests existing course materials via `ts/scripts/ingest_materials.py --mode syllabus` into a starter `course_passport.yaml`, runs validators, and enters the pipeline at the earliest incomplete stage.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/teaching-pipeline/WORKFLOW.md`.
