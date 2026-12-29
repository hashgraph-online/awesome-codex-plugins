---
name: bilingual-courseware
description: "Bilingual courseware (EN⇄zh-CN default, pair-agnostic): confirmed terminology glossary, glossary-bound translation with pedagogical equivalence, paired-version sync, and read-only term audit. Triggers on: translate course, bilingual course, EMI, terminology glossary, parallel syllabus, 双语课程, 全英文授课, 术语表, 翻译课件, 中英对照."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: support
  related_skills:
    - course-designer
    - lesson-builder
    - course-publisher
    - media-scripter
---

# Bilingual Courseware — Terminology & Paired-Version Team

Maintains bilingual course materials with terminology discipline. Other skills produce
the artifacts; this skill keeps their two language versions saying the same thing — same
terms every time, same pedagogical demand on both sides, and a recorded pairing so that
neither version quietly outruns the other. Default pair is EN ⇄ 简体中文; any pair works
with professor-supplied conventions.

> **Prime rule:** the glossary is the contract. No term-bearing material is translated
> until its domain terms are confirmed, and new terms encountered mid-translation pause
> for incremental confirmation rather than being improvised inconsistently.

## Quick Start

```
Build a terminology glossary for my machine learning course
Translate my syllabus into Chinese — the English version is the original
把这门课的教学大纲翻译成英文，专业术语要统一
I updated the English syllabus to v2 — bring the Chinese version up to date
检查我所有课件里的术语是否一致
```

## Modes

| Mode | Trigger intent | Output |
|------|---------------|--------|
| `glossary` | "Build/extend a glossary", new unit's terms, 术语表 | Confirmed, versioned `bilingual/glossary.md` (`ts/bilingual-courseware/templates/glossary_template.md`) |
| `translate` | "Translate X", 翻译课件 / 中文版 — one artifact | Glossary-bound `bilingual/<artifact>_<lang>.md` + divergence log + sync-register entry |
| `parallel` | "Update the other version", "keep both in sync", 中英对照 | Delta propagation (`sync_register.md`) or three-way `bilingual/drift_report.md` (never auto-merges) |
| `check` | "Are my terms consistent?", pre-semester sweep, 检查术语 | Read-only `bilingual/terminology_audit.md` — every finding located, no rewrites |

**Mode dispatch rule:** a translation request for an artifact whose domain terms are not
yet covered by a confirmed glossary routes through `glossary` first — on the new terms
only, incrementally. Detect intent in any language.

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Writing original materials (syllabus, lessons, exams, scripts) | Producing skill: `course-designer`, `lesson-builder`, `assessment-architect`, `media-scripter` |
| Translating student-facing communications (announcements, emails, FAQ) | `course-publisher`, binding to `bilingual/glossary.md` |
| General translation unrelated to a course | Out of scope |

## Agent Team (2)

Read the mounted agent instruction file before executing its phase, and run
`ts/shared/output_self_check.md` on every deliverable.

| Agent | File | Role |
|-------|------|------|
| `bilingual_producer_agent` | `ts/bilingual-courseware/agents/bilingual_producer_agent.md` | `glossary`, `translate`, and `parallel` modes: candidate extraction & batched confirmation, glossary-bound translation with pedagogical-equivalence checks and divergence logs, pairing registry, delta propagation, three-way drift reports |
| `terminology_auditor_agent` | `ts/bilingual-courseware/agents/terminology_auditor_agent.md` | Independent read-only auditor (`check` mode & Phase 2 term audit): glossary violations, intra-language inconsistency, untranslated strays, script/punctuation discipline — every finding located, zero rewrites |

## Workflow (`translate` mode)

```
Phase 0  GLOSSARY GATE — ts/bilingual-courseware/agents/bilingual_producer_agent.md (Mode A) checks confirmed
                         glossary coverage; missing terms pause for incremental confirmation
Phase 1  DRAFT         — ts/bilingual-courseware/agents/bilingual_producer_agent.md (Mode B) produces glossary-bound
                         translation + pedagogical-equivalence flags + divergence log
Phase 2  TERM AUDIT    — ts/bilingual-courseware/agents/terminology_auditor_agent.md (independent read-only) verifies
                         every confirmed term, strays, and punctuation discipline
         🧑 Tier 1 checkpoint: translation + divergence log + audit findings
Phase 3  REGISTER      — ts/bilingual-courseware/agents/bilingual_producer_agent.md (Mode C) updates
                         bilingual/sync_register.md and passport artifacts[]
```

`glossary` runs `ts/bilingual-courseware/agents/bilingual_producer_agent.md` Mode A end-to-end (extract → propose
→ 🧑 batched confirmation → version). `parallel` diffs single-sided updates through
Phases 1–2 or emits a three-way `drift_report.md` when both sides moved. `check` runs
`ts/bilingual-courseware/agents/terminology_auditor_agent.md` alone, read-only.

## Iron rules

1. **Glossary-first.** No translation of term-bearing material without confirmed glossary
   coverage. Mid-translation gaps pause for incremental confirmation.
2. **The professor confirms terminology.** Candidate pairs ship with authority notes and
   status `[NEEDS PROFESSOR INPUT]` until confirmed at a checkpoint.
3. **Pedagogical equivalence over literalism.** Same pedagogical demand, difficulty, and
   register function; every deliberate divergence is logged. Assessment difficulty shifts
   are equity defects.
4. **Version pairing is recorded.** Every translated artifact records the exact source
   version in `bilingual/sync_register.md`; three-way drift never auto-merges.
5. **Language-pair agnostic, EN⇄zh-CN tuned.** `ts/bilingual-courseware/references/emi_conventions.md` covers
   EN⇄zh-CN deeply; other pairs record professor-supplied conventions per course.

## Outputs

- `bilingual/glossary.md` (`ts/bilingual-courseware/templates/glossary_template.md`)
- `bilingual/<artifact>_<lang>.md` (with divergence log)
- `bilingual/sync_register.md` (`ts/bilingual-courseware/templates/sync_register_template.md`)
- `bilingual/drift_report.md` (`parallel` three-way drift)
- `bilingual/terminology_audit.md` (`check` read-only ledger)
- Passport: paired artifacts cross-referenced in `artifacts[]`

## References

- `ts/bilingual-courseware/agents/bilingual_producer_agent.md`, `ts/bilingual-courseware/agents/terminology_auditor_agent.md`
- `ts/bilingual-courseware/references/emi_conventions.md`
- `ts/bilingual-courseware/templates/glossary_template.md`, `ts/bilingual-courseware/templates/sync_register_template.md`
- Shared: `ts/shared/course_passport_schema.md`, `ts/shared/regional_presets.md`,
  `ts/shared/checkpoint_protocol.md`, `ts/shared/quality_gate_protocol.md`,
  `ts/shared/output_self_check.md`
