# Alignment Gate Protocol (Gate 1.5)

The first of two blocking gates in the teaching pipeline. Runs after Stage 1 (DESIGN) and
before Stage 2 (BUILD). Purpose: catch structural defects in the course design while they
are still cheap to fix — before lessons and assessments are built on top of them.

The gate is a deterministic checklist over the Course Passport, followed by a professor
acknowledgment checkpoint. It is **not skippable** inside the pipeline. Individual skills
invoked standalone may offer it as `align-check` mode.

## Checks

### A. Constructive alignment triangle (Pedagogy Foundations §2)

| # | Check | Severity |
|---|-------|----------|
| A1 | Every learning outcome has at least one entry in `assessed_by` (and `learning_outcomes` is non-empty) | BLOCK |
| A2 | Every learning outcome has at least one entry in `taught_in` (and `schedule` is non-empty) | BLOCK |
| A3 | Every assessment's `outcomes_assessed` is non-empty and references existing LO ids (and `assessment_plan` is non-empty) | BLOCK |
| A4 | Every schedule week maps to ≥1 outcome (or is explicitly tagged `logistics`, e.g. exam week, review week) | WARN |
| A5 | No outcome is assessed *before* the week it is first taught (assessments with no `assessments_due` week report `NOT_EVALUABLE`, never silently skipped) | WARN |

### B. Outcome quality (Pedagogy Foundations §3, §14)

| # | Check | Severity |
|---|-------|----------|
| B1 | Outcome statements use measurable verbs (EN banned: "know", "understand", "appreciate", "be familiar with", incl. "Students will understand…"; ZH banned: "了解", "掌握", "熟悉", "认识", "体会", "领会" — except CN compliant nested phrasing pairing the institutional prefix with an observable verb, per `ts/shared/regional_presets.md`) | WARN |
| B2 | Cognitive outcomes declare `bloom_level`; affective/psychomotor outcomes (`domain` set per §14) declare `domain_level` or `bloom_level` | BLOCK |
| B3 | Bloom distribution sanity: a course with zero cognitive outcomes above "understand" is flagged for review (may be legitimate in intro survey courses — professor decides) | WARN |
| B4 | Outcome count is reviewable (`3–8` typical per course; `<3` or `>12` flagged) | WARN |

### C. Assessment structure (Pedagogy Foundations §5, §10, §13)

| # | Check | Severity |
|---|-------|----------|
| C1 | When `policies.grading_model` is `weighted` (default): all weights are numeric and sum to 100%. Exempted for `specs`, `mastery`, `contract`, and `pass-fail` grading models (§13) | BLOCK |
| C2 | No single assessment exceeds the regional single-assessment cap (`40%` US default, `70%` CN, `80%` EU-UK — `ts/shared/regional_presets.md`; professor may override with logged reason) | WARN |
| C3 | At least one low-stakes assessment (`≤10%`, using `per_item_weight` / `weight÷count` for series, or `stakes: low` for non-weighted courses) precedes the first high-stakes one (`≥20%` or `stakes: high`) | WARN |
| C4 | Cognitive level of assessment types plausibly covers outcome levels (an "evaluate"/"create" cognitive outcome assessed only by exam/quiz → flag) | WARN |

### D. Workload audit (`ts/shared/workload_constants.md`)

| # | Check | Severity |
|---|-------|----------|
| D1 | `workload_audit.estimated_hours_per_week` is present (computed upstream by course-designer `blueprint_planner_agent` and persisted at the schedule checkpoint; the gate verifies presence, it does not compute it) | BLOCK (must be present, not that it must be in range) |
| D2 | Estimate within ±25% of `credit_hour_target` (adjusted for `course.region_preset` and `institution_constraints`) | WARN |
| D3 | No week with two major deliverables (`≥15%`, using milestone weight when `milestones[]` is present, or `stakes: high` when non-weighted) due simultaneously without professor sign-off | WARN |

Canonical constants live in `ts/shared/workload_constants.md` and `ts/shared/regional_presets.md`
so the script, the protocol, and the templates share one source.

## Gate behavior

1. Run all checks via `ts/scripts/check_passport.py` + `ts/scripts/check_alignment_gate.py`.
   Write findings to `gates.alignment_gate.findings[]` as
   `{check_id, severity, detail, affected_ids, snapshot?}`.
2. **Any BLOCK finding → status `fail`.** The pipeline returns to Stage 1 with the
   findings list (`gates.alignment_gate.round++`). Max 3 fix-and-rerun rounds before
   escalating the disagreement to the professor as a recorded design decision
   (`resolved: <decision>`), which suppresses re-raising that specific finding.
3. WARN findings never block. They are presented at the checkpoint with a one-line
   rationale and the Pedagogy Foundations citation; the professor may dismiss each with
   a reason (`dismissed: <reason>`). Dismissed warnings are not re-raised in later runs
   **unless** the underlying course-level metric materially worsens (e.g., D2 workload
   snapshot changes significantly after dismissal — preventing silent drift into extreme
   overload).
4. Professor acknowledgment closes the gate: status `pass`, `last_run` stamped, `round: 0`.

## Honesty rules

- Findings cite specific passport entries by id. "Some outcomes may be unassessed" is
  not a finding; "LO4 has empty assessed_by" is.
- The gate checks structure, not merit. It must not editorialize about topic choices,
  discipline conventions, or teaching style.
- If the passport lacks the data to run a check (e.g., no due weeks in schedule), report
  the check as `NOT_EVALUABLE` rather than passing it silently.
