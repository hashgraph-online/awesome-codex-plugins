---
description: "Action-first student announcement draft (email / 微信群公告) / 学生课程通知草稿"
argument-hint: "[announcement topic, channel (LMS/email/WeChat)]"
---

Trigger the `course-publisher` skill in `announcement` mode. Drafts an action-first student announcement (LMS/email or CN 微信/QQ群公告 per `region_preset`) with every date and policy traced to `course_passport.yaml`; draft only — professor publishes.

User arguments: $ARGUMENTS

Mode reference: `ts/MODE_REGISTRY.md`. Skill entry: `ts/course-publisher/WORKFLOW.md`.
