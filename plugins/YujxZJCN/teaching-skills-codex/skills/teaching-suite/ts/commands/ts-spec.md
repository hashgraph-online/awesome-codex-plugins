---
description: "Compile requirements/rubric/autograder into a Submission Spec / 编译作业提交规范"
argument-hint: "[assignment brief, template, rubric, or lab-forge hooks]"
---

Trigger the `submission-auditor` skill in `spec` mode. Compiles templates, rubrics, exemplars, or `lab-forge` autograder hooks into a checkable Submission Spec (deterministic vs judgment checks + exclusions), confirmed before any audit.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/submission-auditor/WORKFLOW.md`.
