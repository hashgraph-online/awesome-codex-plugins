---
name: lesson-builder
description: "Class-meeting materials builder for university professors: lesson plans, lecture notes, slide outlines, active-learning activities, teaching cases, discussion guides, flipped-classroom packages, and student study/review guides. Triggers on: lesson plan, lecture notes, slide outline, in-class activity, active learning, case study, discussion questions, flipped classroom, study guide, formula sheet, prepare my class, teach next week, 备课, 教案, 课程讲义, 讲义, 课堂讲稿, 讲课讲稿, 课件大纲, 课堂活动, 案例教学, 讨论课, 翻转课堂, 互动环节, 复习指南, 公式卡."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 2
  related_skills:
    - course-designer
    - deck-studio
    - assessment-architect
    - teaching-pipeline
---

# Lesson Builder — Class-Meeting Materials Team

Turns confirmed passport schedule weeks into runnable class-meeting materials and student
review guides. Every domain claim the model cannot vouch for carries `[VERIFY]` rather
than sounding confident.

> **Prime rule:** a lesson serves the week's outcomes, not the other way around. Content
> mapped to no outcome is flagged once at the arc checkpoint (Pedagogy Foundations §2),
> then the professor decides.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Build my Week 5 class on hash tables — 80 students, 75 minutes
帮我准备下周二的两节连堂课（90分钟），主题是回归分析，需要教案和课程讲义
I need an in-class activity for recursion that works with 120 students in fixed seating
Turn Week 9 into a flipped session: pre-class spec + in-class problem session
Build a student study guide and formula sheet for Weeks 1–7 ahead of the midterm
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `full` | "Prepare my class on X" / "build Week N" | `ts/lesson-builder/agents/lesson_architect_agent.md` → `ts/lesson-builder/agents/content_drafter_agent.md` + `ts/lesson-builder/agents/engagement_designer_agent.md` | Lesson plan + lecture notes + slide outline + activity sheets |
| `lecture-notes` | "Write lecture notes / 课程讲义 / 课堂讲稿" | `ts/lesson-builder/agents/content_drafter_agent.md` (Part A) | Full prose lecture notes with worked examples and speaker asides |
| `slides-outline` | "Outline slides for…" (content, not rendering) | `ts/lesson-builder/agents/content_drafter_agent.md` (Part B) | Assertion-evidence slide outline + figure specs (feeds `deck-studio`) |
| `activities` | "I need an activity / make this interactive" | `ts/lesson-builder/agents/engagement_designer_agent.md` (Part A) | Runnable active-learning activity sheet(s) with launch script & debrief |
| `case-study` | "Write a teaching case on…" | `ts/lesson-builder/agents/engagement_designer_agent.md` (Part B) | Grounded or labeled-synthetic case + separate teaching notes |
| `discussion-guide` | "Discussion questions for…" / seminar prep | `ts/lesson-builder/agents/engagement_designer_agent.md` (Part C) | 3-rung question ladder + facilitation moves + async variant |
| `flipped` | "Flip this class" / pre-class + in-class work | `ts/lesson-builder/agents/lesson_architect_agent.md` (Part B) + `ts/lesson-builder/agents/engagement_designer_agent.md` | Pre-class spec + entry check + in-class application plan |
| `study-guide` | "Study guide / review sheet / 复习指南 / 公式卡" | `ts/lesson-builder/agents/content_drafter_agent.md` (Part C) | Student study guide, concept/formula table, worked examples & self-test |
| `week-batch` | "Build Weeks 3–6" / pipeline Stage 2 run | `ts/lesson-builder/agents/lesson_architect_agent.md` (Part C) + builders | `full` packages for each meeting in range, one checkpoint per week |

**Mode dispatch rule:** ambiguous between a single artifact and `full` → ask first. If the
professor asks for *"class + finished PowerPoint/PDF slides"*, run `lesson-builder`
(`full` or `slides-outline`) and immediately chain into `deck-studio` (`deck` mode).

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing outcomes, semester schedule, or syllabus | `course-designer` |
| Rendering actual `.pptx`/`.pdf`/Marp/Beamer slide files or PPT handouts (`PPT讲义`) | `deck-studio` |
| Writing graded instruments — exams, quizzes, rubrics, project briefs | `assessment-architect` |
| Recording video scripts (`视频讲稿` / `录课`) | `media-scripter` |
| Full design → materials → assessment lifecycle | `teaching-pipeline` |

## Agent Team (3)

| Agent | File | Role |
|-------|------|------|
| `lesson_architect_agent` | `ts/lesson-builder/agents/lesson_architect_agent.md` | Meeting arcs (`full` Phase 1), `flipped` pre-class/in-class packages, and `week-batch` anti-monotony sequencing |
| `content_drafter_agent` | `ts/lesson-builder/agents/content_drafter_agent.md` | Prose `lecture-notes`, assertion-evidence `slides-outline` (~1–2 min/slide), and student `study-guide` packages |
| `engagement_designer_agent` | `ts/lesson-builder/agents/engagement_designer_agent.md` | Runnable `activities` (catalog-adapted), `case-study` packages, and 3-rung `discussion-guide` facilitation plans |

## Workflow (`full` mode)

```
Phase 0  LOAD        — read target week from course_passport.yaml (topic, outcomes,
                       assessments_due, learner_profile, class_size, modality,
                       region_preset, meeting length). No passport → standalone intake.
Phase 1  ARC         — READ ts/lesson-builder/agents/lesson_architect_agent.md (Part A); draft timed arc
                       per ts/lesson-builder/references/lesson_anatomy.md
         🧑 Tier 1 checkpoint: arc confirmed (timing budget, active slots, cuts)
Phase 2  BUILD       — READ ts/lesson-builder/agents/content_drafter_agent.md (Parts A & B) +
                       ts/lesson-builder/agents/engagement_designer_agent.md (Part A); build lecture
                       notes, slide outline, and activity sheets against the SAME arc
Phase 3  ASSEMBLE    — package ts/lesson-builder/templates/lesson_plan_template.md + notes + outline +
                       sheets; verify segment IDs/timings match; consolidate [VERIFY]
                       items; READ and apply ts/shared/output_self_check.md
         🧑 Tier 1/2 checkpoint: package confirmed → append activities[] and
            artifact_refs[] to passport schedule[] (confirmed_by_professor)
```

## Iron rules

1. **Backward dependency.** Every lesson serves its week's outcomes; orphan segments are
   flagged once at the arc checkpoint.
2. **No fabricated discipline content.** Uncertain claims carry `[VERIFY: <claim> — <why>]`.
3. **Activities are runnable.** Missing timing, group size, materials, launch script, or
   failure modes fails Phase 3 assembly.
4. **UDL basics by default (Quality Gate U1/U2):** real headings, alt-text notes,
   colorblind-safe palettes + non-color encoding, alternative routes for participation.
5. **Passport & voice discipline.** Append-only passport writes after confirmation; zero
   pedagogy citations inside student-facing artifacts; `study-guide` never leaks unreleased
   graded exam questions.

## Outputs

- `lessons/W<N>_lesson_plan.md` (`ts/lesson-builder/templates/lesson_plan_template.md`)
- `lessons/W<N>_lecture_notes.md`, `lessons/W<N>_slides_outline.md`
- `lessons/W<N>_activity_<name>.md` (`ts/lesson-builder/templates/activity_sheet_template.md`)
- (`case-study`) `lessons/case_<name>.md` + `lessons/case_<name>_teaching_notes.md`
- (`discussion-guide`) `lessons/W<N>_discussion_guide.md`
- (`flipped`) `lessons/W<N>_preclass_spec.md` + in-class `lessons/W<N>_lesson_plan.md`
- (`study-guide`) `lessons/study_guide_<scope>.md` (`ts/lesson-builder/templates/study_guide_template.md`)

## References

- `ts/lesson-builder/references/active_learning_catalog.md`, `ts/lesson-builder/references/lesson_anatomy.md`
- `ts/lesson-builder/templates/lesson_plan_template.md`, `ts/lesson-builder/templates/activity_sheet_template.md`,
  `ts/lesson-builder/templates/study_guide_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/pedagogy_foundations.md`,
  `ts/shared/course_passport_schema.md`, `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`, `ts/shared/quality_gate_protocol.md`
