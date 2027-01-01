---
description: "Audit student submission(s) against Submission Spec / 按规范审查学生作业"
argument-hint: "[spec path + submission file(s) or folder + optional --autograder-json]"
---

Trigger the `submission-auditor` skill in `audit` mode. Audits one submission (`audit`) or a batch (`batch-audit`) using `ts/scripts/ingest_materials.py --mode submission-check` + quoted judgment review, batch fairness pass, per-student drafts (excluded from passport `artifacts[]`), and anonymous class patterns.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/submission-auditor/WORKFLOW.md`.
