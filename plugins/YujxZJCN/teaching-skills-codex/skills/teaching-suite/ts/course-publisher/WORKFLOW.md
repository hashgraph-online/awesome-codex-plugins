---
name: course-publisher
description: "Student-facing communication and full-course packaging derived from Course Passport (US/CN/EU-UK): action-first announcements (email or 微信/QQ群公告), weekly emails, living FAQ, static course website, and real IMS Common Cartridge 1.3 (.imscc) + multi-LMS upload checklists (Canvas/Moodle/Blackboard/Gradescope/雨课堂/超星学习通/PTA/头歌). Draft-only. Triggers on: announcement, weekly email, course website, course page, LMS, Canvas, Moodle, Blackboard, Gradescope, IMSCC, post materials, publish course, student FAQ, 课程通知, 群公告, 微信群公告, 周报, 课程网站, 课程主页, 学习平台, 雨课堂, 超星, 学习通, 发布课件, 课程公告, 常见问题."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 4
  related_skills:
    - teaching-pipeline
    - deck-studio
    - course-designer
    - assessment-architect
---

# Course Publisher — Student Communications & Packaging Team

Compiles announcements, weekly emails, living FAQs, static course sites, and importable
full-course LMS packages (`.imscc` via `ts/scripts/export_lms.py --passport ... --to imscc`)
strictly from `course_passport.yaml`. Draft-only — never sends or uploads.

> **Prime rule:** the passport is the only source of facts. Missing dates/rooms/policies
> ship visibly as `[NEEDS PROFESSOR INPUT: ...]`; instructor keys and `ground_truth.md`
> stay strictly isolated in `instructor_only/`.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and enforce Tier 1 checkpoints (`ts/shared/checkpoint_protocol.md`).

## Quick Start

```
Draft a 微信群课程公告: Thursday's lecture moves to room B204
Write this week's email for my course — it's week 6
Package my entire course from course_passport.yaml into an importable .imscc cartridge
为超星学习通/雨课堂整理前 4 周的课件发布包与核对清单
学生总在问迟交政策，帮我基于课程护照整理一份常见问题 FAQ
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `announcement` | One-off class announcement / 微信群公告 | `ts/course-publisher/agents/student_comms_agent.md` (Part A) | Action-first single-topic draft (`comms/announcement_<topic>.md`) |
| `weekly-email` | "This week's email / 课程周报" | `ts/course-publisher/agents/student_comms_agent.md` (Part B) | Week-N update + comms-calendar gap check (`comms/week_<N>_email.md`) |
| `faq` | Recurring student questions / 常见问题 | `ts/course-publisher/agents/student_comms_agent.md` (Part C) | Passport-grounded `comms/faq.md` + policy gaps routed to `course-designer` |
| `course-site` | "Static course website / 课程主页" | `ts/course-publisher/agents/distribution_builder_agent.md` (Part A) | Accessible HTML/Markdown `site/` with verbatim policies |
| `lms-package` | "Package for Canvas/Moodle/雨课堂/IMSCC" | `ts/course-publisher/agents/distribution_builder_agent.md` (Part B) | Full-course `.imscc` (`export_lms.py --passport`) + folder tree + LMS checklist + `instructor_only/` isolation |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Writing to an individual student | `student-mentor` |
| Building lesson plans, slide decks, or lab code | `lesson-builder` / `deck-studio` / `lab-forge` |
| Changing syllabus policies, outcomes, or weights | `course-designer` |

## Agent Team (2)

| Agent | File | Role |
|-------|------|------|
| `student_comms_agent` | `ts/course-publisher/agents/student_comms_agent.md` | `announcement` (email / CN 微信·QQ 群公告), `weekly-email`, `faq`, and `comms/comms_calendar.md` lead-time tracking |
| `distribution_builder_agent` | `ts/course-publisher/agents/distribution_builder_agent.md` | Accessible `course-site` compiler + `lms-package` builder (full-course `export_lms.py --passport --to imscc`, `instructor_only/` isolation, US/CN/EU LMS checklists) |

## Workflow (`weekly-email` / `lms-package`)

```
Phase 0  ORIENT      — load course_passport.yaml (term_calendar, schedule, assessment_plan, region_preset)
Phase 1  READ AGENT  — READ ts/course-publisher/agents/student_comms_agent.md OR ts/course-publisher/agents/distribution_builder_agent.md
Phase 2  BUILD       — compile draft or run:
                       python3 ts/scripts/export_lms.py --passport course_passport.yaml --to imscc -o lms_package/course.imscc
Phase 3  VERIFY      — cross-check shared facts vs syllabus (contradiction = BLOCK); verify
                       instructor_only/ exclusion; READ and apply ts/shared/output_self_check.md
         🧑 Tier 1 checkpoint (non-collapsible): professor reviews & publishes/uploads themselves
```

## Iron rules

1. **Passport facts only; zero invented dates or policies.**
2. **Draft-only, never sends or uploads.**
3. **Cross-channel consistency checked** (contradicting `syllabus.md` is BLOCK).
4. **Strict `instructor_only/` isolation** (answer keys, `ground_truth.md`, `*seed_map*`,
   and person-affecting files never enter student packages or `.imscc`).
5. **No surveillance/shaming framing; UDL accessibility by default.**

## Outputs

- `comms/announcement_<topic>.md`, `comms/week_<N>_email.md`, `comms/faq.md`, `comms/comms_calendar.md`
- `site/`, `lms_package/` (`course.imscc`, `upload_checklist.md`, separated `instructor_only/`)

## References

- `ts/course-publisher/references/student_comms_guide.md`
- `ts/course-publisher/templates/weekly_email_template.md`, `ts/course-publisher/templates/course_site_structure.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/course_passport_schema.md`,
  `ts/shared/checkpoint_protocol.md`, `ts/shared/output_self_check.md`,
  `ts/shared/quality_gate_protocol.md`, `ts/shared/pedagogy_foundations.md`
