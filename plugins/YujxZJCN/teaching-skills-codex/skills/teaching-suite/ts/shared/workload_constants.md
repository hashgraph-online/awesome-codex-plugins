# Workload & Threshold Constants

Single source of truth for the numeric constants used by the Alignment Gate's workload
and assessment-structure checks and exam time budgets. `ts/scripts/check_alignment_gate.py`
imports these via its module constants; `ts/shared/alignment_gate_protocol.md`,
`ts/shared/regional_presets.md`, and `ts/assessment-architect/templates/test_blueprint_template.md`
cite this file rather than restating the numbers, so there is one place to adjust them.

These are evidence-informed defaults, not law — `course.region_preset`
(`ts/shared/regional_presets.md`), a professor's discipline norms, or an institution's
credit-hour policy override them. When overridden, record the change in
`workload_audit.constants_used`.

## Workload estimation (D1 / D2)

| Constant | Default (`US`) | Regional presets (`CN` / `EU-UK`) | Source / rationale |
|----------|----------------|-----------------------------------|--------------------|
| Out-of-class hours per contact hour | `2.0` | `CN`: `1.5` (adjustable `1.0–2.0`, 1 学分 = 16–18 学时) · `EU-UK`: derive from ECTS (`1 ECTS = 25–30` total term hrs) | Carnegie / 学时制 / ECTS conventions (`ts/shared/regional_presets.md`) |
| Workload tolerance band (D2) | `±25%` | `±25%` | Flag only outside this band around `credit_hour_target` |
| Reading rate (English dense technical) | `~100 wpm` | Rice range `67–500 wpm` by density & purpose | Rice University course-workload estimator |
| Reading rate (Chinese academic / textbook) | — | `~250–400 字/分` (`~200 字/分` for dense proofs/close reading) | Chinese university course-design baseline (`CN` preset) |
| Problem-set / lab multiplier (novice) | `×3` | `×3` | Professor's own solve-time × 3 for novices |
| Writing (English) | `0.5–5 hrs/page` | By genre: reflective < analytical < research | Rice estimator range |
| Writing (Chinese) | — | `~400–800 字/小时` (including drafting, citations, revision) | Chinese academic writing baseline (`CN` preset) |

## Assessment-structure thresholds (C2 / C3 / D3)

| Constant | Default (`US`) | Regional presets (`CN` / `EU-UK`) | Check |
|----------|----------------|-----------------------------------|-------|
| Single-assessment weight cap | `40%` | `CN`: `70%` (30/70 or 40/60 平时+期末) · `EU-UK`: `80%` (100% *Modulprüfung* allowed if declared in `institution_constraints`) | C2 — flag any single assessment above cap |
| Low-stakes ceiling | `≤10%` | `≤10%` (uses `per_item_weight` or `weight / count` for series, or `stakes: low` for non-weighted courses) | C3 — counts as low-stakes early calibration |
| High-stakes floor | `≥20%` | `≥20%` (or `stakes: high` for non-weighted courses) | C3 — a low-stakes item should precede the first of these |
| Major-deliverable floor | `≥15%` | `≥15%` (uses per-week `milestones[].weight` when defined) | D3 — two of these due the same week is a collision |

## Exam timing heuristics (Blueprint time budgets)

Cited by `ts/assessment-architect/templates/test_blueprint_template.md`. Target total
estimated time **≤ 90% of exam duration** (leaving 10% buffer for instructions,
reading, and verification). Adjust by discipline and language density:

| Item type | Typical student time (EN / CN) | Notes |
|-----------|-------------------------------|-------|
| Multiple choice (recall / conceptual) | `1.0–1.5 min` | Add `+0.5–1.0 min` for scenario/data-table stems or calculation MC |
| Multiple answer / matching | `1.5–2.5 min` | Higher cognitive load than single-best-answer MC |
| True / false with justification | `2.0–3.0 min` | Bare T/F ~`0.5–1.0 min` |
| Short answer (2–4 sentences / definition + example) | `3.0–5.0 min` | Scale up for synthesis or comparison prompts |
| Structured quantitative / coding / proof problem | `8.0–15.0 min` | Pilot-solve time × `2.5–3.0` for timed exam conditions |
| Essay / extended analysis | `20.0–30.0 min` | Includes ~5 min outlining and review |

## Outcome-count guidance (B4)

`3–8` outcomes typical per course; `<3` or `>12` flagged (`>12` usually indicates topics
restated as outcomes rather than course-level capabilities).
