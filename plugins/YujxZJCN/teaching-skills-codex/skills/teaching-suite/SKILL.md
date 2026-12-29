---
name: teaching-suite
version: "0.3.0"
description: >
  University teaching lifecycle suite for Codex: backward course design, lessons, assessments, rubrics, student mentoring, suspected-misconduct process routing, submission auditing, reflection, slides, STEM labs, video scripts, publishing, TA coordination, accreditation, bilingual courseware, and cohort analysis (学情分析). Supports US/CN/EU-UK presets and /ts-* / ts-* aliases. Triggers on: accreditation, exam, translate course, student readiness, design a course, announcement, make slides, lab assignment, lesson plan, video script, feedback on student work, check submissions, TA, teach a course, student evaluations, 专业认证, 出题, 双语课程, 学情分析, 设计课程, 课程通知, 做PPT, 实验作业, 备课, 录课, 学生反馈, 检查作业, 助教, 开课, 学生评教, ABET, midterm, bilingual course, diagnostic quiz, course design, weekly email, PPT, programming assignment, lecture notes, record a lecture, grade comments, format check, teaching assistant, prepare my course, course evaluations, 工程教育认证, 试卷, 全英文授课, 摸底, 课程设计, 群公告, 幻灯片, 编程作业, 教案, 慕课, 评语, 格式检查, 助教培训, 备一门课, 教学评价, AACSB, final.
author:
  name: "Jiaxing Yu"
metadata:
  version: "0.3.0"
  upstream_suite: "teaching-skills"
  codex_adapter: true
allowed-tools: Read, Write, Edit, Glob, Grep, WebSearch, Bash(python3 *), Bash(python *)
---

# Teaching Suite for Codex

Codex adapter for the **Teaching Skills** suite (course design → build →
assess → deliver → reflect → improve). The vendored upstream content lives
under `ts/`; route through this file first.

This is the sibling Codex distribution of the Claude Code suite
[`YujxZJCN/teaching-skills`](https://github.com/YujxZJCN/teaching-skills). Same
workflow content, Codex-native packaging.

## First Rule — load lazily, mount agents explicitly

Do **not** load the whole suite by default. Select one workflow, read that
workflow's `ts/<skill>/WORKFLOW.md`, then **explicitly read the required
`ts/<skill>/agents/<role>.md` file before executing that phase/mode** and apply
`ts/shared/output_self_check.md` before every checkpoint. The vendored workflow
entry files are named `WORKFLOW.md` (not `SKILL.md`) so Codex registers only
this one router skill instead of every vendored workflow.

## Non-negotiables (apply in every workflow)

These are the suite's standing rules. Read `ts/shared/checkpoint_protocol.md`,
`ts/shared/output_self_check.md`, `ts/shared/regional_presets.md`, and
`ts/shared/pedagogy_foundations.md` when a task touches them; never violate
them even when reading lazily:

1. **The professor is the pilot.** Surface every consequential default at a
   checkpoint; respect "just proceed" via Tier 2 compact confirmations where
   permitted; never auto-finalize person-affecting output or gates.
2. **No invented context.** Empty learner/institution facts are asked for or
   marked `[NEEDS PROFESSOR INPUT: …]`; uncertain domain claims get `[VERIFY: …]`.
3. **Person-affecting outputs are evidence-bound** (feedback, letters,
   interventions, accommodations, integrity cases): only material the professor
   provided, no invented anecdotes, verify-before-send reminder, and **student
   data never enters the Course Passport** (`ts/shared/course_passport_schema.md`).
4. **Integrity by design, not detection** (`ts/shared/ai_era_integrity.md`): no
   AI-detection tools, ever; all suspected misconduct routes strictly to
   `ts/student-mentor/WORKFLOW.md` (`integrity-case`).
5. **Evidence honesty.** Student evaluations are biased small-N signal, not a score.

## Course Passport & deterministic tooling

State lives in `course_passport.yaml` (`ts/shared/course_passport_schema.md`),
not the conversation. All tool-agnostic scripts travel to Codex — run them when
Python 3 is available:

```bash
python3 ts/scripts/check_passport.py course_passport.yaml                 # schema + id mirrors + PII guard
python3 ts/scripts/check_alignment_gate.py course_passport.yaml           # Gate 1.5 (A1–D3, US/CN/EU-UK presets)
python3 ts/scripts/check_quality_gate.py course_passport.yaml             # Gate 3.5 (Q1/Q2/Q4/T1/T2/T4/W1)
python3 ts/scripts/check_content_markers.py course_passport.yaml --strict # unresolved markers before release
python3 ts/scripts/build_dashboard.py course_passport.yaml                # single-file HTML overview
python3 ts/scripts/render_document.py syllabus.md --to pdf                # DOCX/PDF with CJK auto-detection
python3 ts/scripts/export_lms.py --passport course_passport.yaml --to imscc -o course.imscc
python3 ts/scripts/analyze_scores.py --mode grades grades.csv             # local PII-stripped statistics
python3 ts/scripts/ingest_materials.py --mode syllabus old_syllabus.docx  # brownfield file ingestion/audit
```

## Workflow Router

Choose the workflow by intent, then read its `WORKFLOW.md`:

| User intent | Read first |
|---|---|
| Accreditation and program-assessment documentation for university professors (ABET, AACSB, CN 2024 工程教育认证 11 条毕业要求 / 审核评估 / 一流课程, EU-UK ESG / EUR-ACE / UK QAA): verbatim criteria registers, evidence-verified LO × criterion matrices, coverage gap analyses, evidence indexes, and honesty-capped self-study drafts | `ts/accreditation-mapper/WORKFLOW.md` |
| Builds assessment instruments for university professors: test blueprints, exams, quizzes, question banks, A/B forms, rubrics, TILT project briefs, group projects with peer assessment, AI-resilience integrity audits, verified answer keys, item/grade analysis, and granted accommodations | `ts/assessment-architect/WORKFLOW.md` |
| Bilingual courseware (EN⇄zh-CN default, pair-agnostic): confirmed terminology glossary, glossary-bound translation with pedagogical equivalence, paired-version sync, and read-only term audit | `ts/bilingual-courseware/WORKFLOW.md` |
| Learner & cohort analysis (学情分析): ungraded diagnostics, aggregate readiness profiles (via analyze_scores.py), lesson calibration, goal-matched pseudonymous grouping, and cohort trajectory — aggregates only, never individual tracking | `ts/cohort-analyst/WORKFLOW.md` |
| Backward course design for university professors (US/CN/EU-UK presets, weighted or alternative grading): learning outcomes, assessment plans, semester schedules, syllabi, course redesign, constructive-alignment auditing, and async/hybrid adaptation | `ts/course-designer/WORKFLOW.md` |
| Student-facing communication and full-course packaging derived from Course Passport (US/CN/EU-UK): action-first announcements (email or 微信/QQ群公告), weekly emails, living FAQ, static course website, and real IMS Common Cartridge 1.3 (.imscc) + multi-LMS upload checklists (Canvas/Moodle/Blackboard/Gradescope/雨课堂/超星学习通/PTA/头歌) | `ts/course-publisher/WORKFLOW.md` |
| Slide deck production for university professors: renders Marp, Pandoc, Beamer (11pt canvas-aware), or python-pptx slide decks, builds WCAG-checked course visual themes, generates code-based colorblind-safe figures, produces student PPT handouts, audits/restyles existing .pptx/.md decks, and builds academic posters | `ts/deck-studio/WORKFLOW.md` |
| Executable STEM lab and programming assignment builder for university professors: lab handouts (TILT-compliant), seeded per-student synthetic datasets (ground truth isolated in instructor_only/), cold-tested starter repos, visible+hidden autograders feeding submission-auditor, coding-agent verification hooks, and independently executed reference solutions | `ts/lab-forge/WORKFLOW.md` |
| Class-meeting materials builder for university professors: lesson plans, lecture notes, slide outlines, active-learning activities, teaching cases, discussion guides, flipped-classroom packages, and student study/review guides | `ts/lesson-builder/WORKFLOW.md` |
| Recorded-media scripting for university professors (EN/ZH speech & caption presets): 6–9 min episode series, spoken-register two-column video scripts, shot-by-shot storyboards, cleaned captions/transcripts, and podcast-style audio adaptations | `ts/media-scripter/WORKFLOW.md` |
| Person-affecting student support for university professors (drafts only, evidence-bound, zero passport PII): structured feedback on student work, struggling-student intervention plans, intake-first recommendation letters, difficult student emails, office-hours prep, advisee mentoring plans, and suspected academic-misconduct process routing (factual record + institutional routing, never a verdict or AI-detector evidence) | `ts/student-mentor/WORKFLOW.md` |
| Specification-driven submission auditing for university professors: compiles templates, rubrics, or lab-forge autograders into a confirmed Submission Spec, runs deterministic (.md/.docx/.pdf/autograder) + quoted judgment audits, produces per-student feedback drafts, student self-checklists, and anonymous class pattern reports | `ts/submission-auditor/WORKFLOW.md` |
| Teaching-team management for university professors: course-specific TA handbooks & orientation, hours-balanced duty allocation, weekly TA meetings with running decisions logs, grading calibration norming sessions, and local pseudonymized cross-TA consistency checks (never a TA league table) | `ts/ta-coordinator/WORKFLOW.md` |
| Full teaching-lifecycle orchestrator for university professors driving 6 core sibling skills + 8 extensions over the Course Passport (US/CN/EU-UK presets): design → alignment gate → build → assess → quality gate → weekly delivery → reflection → next-term improvement, plus mid-entry syllabus ingestion and HTML course dashboard | `ts/teaching-pipeline/WORKFLOW.md` |
| Evidence-honest teaching reflection for university professors: thematic/bias-caveated student evaluation analysis (incl | `ts/teaching-reflector/WORKFLOW.md` |

For a whole-course or multi-stage request ("teach / prepare my course", "new
semester"), start with `ts/teaching-pipeline/WORKFLOW.md`; it orchestrates the
others through the alignment and quality gates.

## Claude-Style Alias Router

Codex does not install Claude slash commands, but this package emulates their
intent. If the request starts with a slash alias (`/ts-exam`) or a plain alias
(`ts-exam`), strip the alias token, read the matching `ts/commands/<alias>.md`
recipe, then route to the workflow below. The `model:` field in any recipe
frontmatter is a Claude hint only — Codex uses the current model.

| Alias | Read recipe | Then route to |
|---|---|---|
| `/ts-accredit`, `ts-accredit` | `ts/commands/ts-accredit.md` | `ts/accreditation-mapper/WORKFLOW.md` in `map` mode |
| `/ts-activities`, `ts-activities` | `ts/commands/ts-activities.md` | `ts/lesson-builder/WORKFLOW.md` in `activities` mode |
| `/ts-align`, `ts-align` | `ts/commands/ts-align.md` | `ts/course-designer/WORKFLOW.md` in `align-check` mode |
| `/ts-announce`, `ts-announce` | `ts/commands/ts-announce.md` | `ts/course-publisher/WORKFLOW.md` in `announcement` mode |
| `/ts-async`, `ts-async` | `ts/commands/ts-async.md` | `ts/course-designer/WORKFLOW.md` in `async-design` mode |
| `/ts-audit`, `ts-audit` | `ts/commands/ts-audit.md` | `ts/submission-auditor/WORKFLOW.md` in `audit` mode |
| `/ts-calibrate`, `ts-calibrate` | `ts/commands/ts-calibrate.md` | `ts/ta-coordinator/WORKFLOW.md` in `calibration` mode |
| `/ts-case`, `ts-case` | `ts/commands/ts-case.md` | `ts/student-mentor/WORKFLOW.md` in `integrity-case` mode |
| `/ts-cohort`, `ts-cohort` | `ts/commands/ts-cohort.md` | `ts/cohort-analyst/WORKFLOW.md` in `cohort-profile` mode |
| `/ts-course`, `ts-course` | `ts/commands/ts-course.md` | `ts/course-designer/WORKFLOW.md` in `full` mode |
| `/ts-dashboard`, `ts-dashboard` | `ts/commands/ts-dashboard.md` | `ts/teaching-pipeline/WORKFLOW.md` in `dashboard` mode |
| `/ts-deck`, `ts-deck` | `ts/commands/ts-deck.md` | `ts/deck-studio/WORKFLOW.md` in `deck` mode |
| `/ts-diagnostic`, `ts-diagnostic` | `ts/commands/ts-diagnostic.md` | `ts/cohort-analyst/WORKFLOW.md` in `instrument` mode |
| `/ts-evals`, `ts-evals` | `ts/commands/ts-evals.md` | `ts/teaching-reflector/WORKFLOW.md` in `eval-analysis` mode |
| `/ts-exam`, `ts-exam` | `ts/commands/ts-exam.md` | `ts/assessment-architect/WORKFLOW.md` in `exam` mode |
| `/ts-feedback`, `ts-feedback` | `ts/commands/ts-feedback.md` | `ts/student-mentor/WORKFLOW.md` in `feedback` mode |
| `/ts-full`, `ts-full` | `ts/commands/ts-full.md` | `ts/teaching-pipeline/WORKFLOW.md` in `full` mode |
| `/ts-glossary`, `ts-glossary` | `ts/commands/ts-glossary.md` | `ts/bilingual-courseware/WORKFLOW.md` in `glossary` mode |
| `/ts-grades`, `ts-grades` | `ts/commands/ts-grades.md` | `ts/assessment-architect/WORKFLOW.md` in `grade-analysis` mode |
| `/ts-group`, `ts-group` | `ts/commands/ts-group.md` | `ts/assessment-architect/WORKFLOW.md` in `group-assessment` mode |
| `/ts-integrity`, `ts-integrity` | `ts/commands/ts-integrity.md` | `ts/assessment-architect/WORKFLOW.md` in `integrity-check` mode |
| `/ts-lab`, `ts-lab` | `ts/commands/ts-lab.md` | `ts/lab-forge/WORKFLOW.md` in `lab` mode |
| `/ts-lesson`, `ts-lesson` | `ts/commands/ts-lesson.md` | `ts/lesson-builder/WORKFLOW.md` in `full` mode |
| `/ts-letter`, `ts-letter` | `ts/commands/ts-letter.md` | `ts/student-mentor/WORKFLOW.md` in `recommendation-letter` mode |
| `/ts-midcourse`, `ts-midcourse` | `ts/commands/ts-midcourse.md` | `ts/teaching-reflector/WORKFLOW.md` in `midcourse` mode |
| `/ts-midentry`, `ts-midentry` | `ts/commands/ts-midentry.md` | `ts/teaching-pipeline/WORKFLOW.md` in `mid-entry` mode |
| `/ts-outcomes`, `ts-outcomes` | `ts/commands/ts-outcomes.md` | `ts/course-designer/WORKFLOW.md` in `outcomes-only` mode |
| `/ts-redesign`, `ts-redesign` | `ts/commands/ts-redesign.md` | `ts/course-designer/WORKFLOW.md` in `redesign` mode |
| `/ts-restyle`, `ts-restyle` | `ts/commands/ts-restyle.md` | `ts/deck-studio/WORKFLOW.md` in `restyle` mode |
| `/ts-rubric`, `ts-rubric` | `ts/commands/ts-rubric.md` | `ts/assessment-architect/WORKFLOW.md` in `rubric` mode |
| `/ts-script`, `ts-script` | `ts/commands/ts-script.md` | `ts/media-scripter/WORKFLOW.md` in `script` mode |
| `/ts-spec`, `ts-spec` | `ts/commands/ts-spec.md` | `ts/submission-auditor/WORKFLOW.md` in `spec` mode |
| `/ts-statement`, `ts-statement` | `ts/commands/ts-statement.md` | `ts/teaching-reflector/WORKFLOW.md` in `teaching-statement` mode |
| `/ts-status`, `ts-status` | `ts/commands/ts-status.md` | `ts/teaching-pipeline/WORKFLOW.md` in `status` mode |
| `/ts-studyguide`, `ts-studyguide` | `ts/commands/ts-studyguide.md` | `ts/lesson-builder/WORKFLOW.md` in `study-guide` mode |
| `/ts-syllabus`, `ts-syllabus` | `ts/commands/ts-syllabus.md` | `ts/course-designer/WORKFLOW.md` in `syllabus-only` mode |
| `/ts-translate`, `ts-translate` | `ts/commands/ts-translate.md` | `ts/bilingual-courseware/WORKFLOW.md` in `translate` mode |
| `/ts-weekly`, `ts-weekly` | `ts/commands/ts-weekly.md` | `ts/course-publisher/WORKFLOW.md` in `weekly-email` mode |

## What is vendored

`ts/` contains every skill's `WORKFLOW.md` + `agents/` + `references/` +
`templates/`, the `shared/` contracts (passport schema v1.1, regional presets,
gate protocols, pedagogy foundations, AI-era integrity, checkpoint protocol,
output self-check), the tool-agnostic `scripts/` (validators, dashboard,
renderer, LMS exporter, local score analyzer, materials ingestor), the
`commands/` alias recipes, and `MODE_REGISTRY.md`. Dev-only repo linters and
Claude Code plugin loader files are intentionally excluded. See `manifest.json`
for the source commit pin.
