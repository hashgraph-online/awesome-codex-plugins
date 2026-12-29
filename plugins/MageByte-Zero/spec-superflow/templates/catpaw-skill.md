---
name: spec-superflow
description: 用户明确要求使用 spec-superflow 或继续已有变更时，按需处理实施、交接或指定的专业任务。
---

# Spec Superflow

本包包含六个可独立调用的技能和配套 CLI，需要 Node.js 20+ 和 Git。
只读取当前请求需要的技能。可直接使用专业入口。

- [实施、交付核对与恢复](skills/workflow-start/SKILL.md)
- [澄清影响结果的需求分歧](skills/need-explorer/SKILL.md)
- [规格与架构设计](skills/spec-writer/SKILL.md)
- [复杂故障诊断](skills/bug-investigator/SKILL.md)
- [独立评审](skills/code-reviewer/SKILL.md)
- [长期规范同步](skills/spec-merger/SKILL.md)

需要命令时，将本文件所在的绝对目录作为 `<plugin-root>`，在项目工作目录用
`node "<plugin-root>/scripts/spec-superflow.mjs"` 替换 `SSF`。保留包内目录结构。
