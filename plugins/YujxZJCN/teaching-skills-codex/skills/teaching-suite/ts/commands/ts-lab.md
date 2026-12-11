---
description: "Build executable STEM lab package + verified solution / 构建可执行实验包"
argument-hint: "[lab topic, language/runtime, passport path]"
---

Trigger the `lab-forge` skill in `lab` mode. Builds a complete executable lab package: TILT handout, runnable starter repo, seeded synthetic dataset (ground truth isolated in `instructor_only/`), independently executed reference solution, and autograder feeding `submission-auditor`.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/lab-forge/WORKFLOW.md`.
