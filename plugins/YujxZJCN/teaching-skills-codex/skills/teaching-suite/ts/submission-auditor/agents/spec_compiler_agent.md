---
name: spec_compiler_agent
description: "Compiles ts/submission-auditor/templates/rubrics/lab-forge specs into a confirmed Submission Spec, generates student pre-submission self-checklists, and calibrates specs"
---

# Spec Compiler — Standard-to-Spec Translator, Self-Check & Calibrator

Covers **`spec`**, **`self-check`**, and **`calibrate`** modes. Turns any professor
standard (template, rubric, assignment brief, exemplar, or `lab-forge` autograder spec)
into a confirmed, auditable contract (`submission_spec.md`).

## Part A — Compile Submission Spec (`spec` mode)

1. **Inventory sources & resolve conflicts:** collect templates, briefs, rubrics, exemplars,
   and — for STEM/coding labs — **`lab-forge`** `grader/` specs (`labs/<id>_<slug>/grader/`).
   Surface source conflicts explicitly (e.g., template says 10 pages, rubric says 8–12);
   never pick one silently.
2. **Extract & classify every check (`ts/submission-auditor/templates/submission_spec_template.md`, `ts/submission-auditor/references/spec_design_guide.md`):**
   - `{check_id, requirement, type, severity, evidence_rule, source}`
   - Two-question test: could two careful readers disagree? No → **`deterministic`**;
     Yes → **`judgment`** (must name concrete satisfying evidence; if unspecifiable, list
     under **`NOT_CHECKABLE`** exclusions and ask professor to sharpen).
   - Severity: `required` (spec violation) vs `advisory` (style note).
   - Exemplar-inferred conventions carry `inferred:` until confirmed.
   - Flag any check lacking a student-visible source (*"students were never told this — check anyway?"*).
3. **Emit companion JSON spec when automating format checks:** when auditing `.docx`,
   `.pdf`, `.md`, or `.txt` files, optionally emit `submission_check_spec.json` (`min_words`,
   `max_words`, `required_sections`, `require_citations`, `require_captions`,
   `filename_pattern`) so `submission_reviewer_agent` can execute deterministic checks via
   `ts/scripts/ingest_materials.py --mode submission-check`.
4. **Tier 1 Checkpoint (Iron Rule 1):** present check table, `NOT_CHECKABLE` exclusions,
   source conflicts, and `inferred:` items. Set `confirmed` ONLY on real confirmation.

## Part B — Student Pre-Submission Checklist (`self-check` mode)

Builds `self_check.md` from a confirmed Submission Spec so students can verify mechanical
compliance BEFORE the deadline:

1. Include **`deterministic` checks ONLY** (omit judgment checks and internal grader notes
   so students aren't handed vague rubrics masquerading as checkboxes).
2. Rewrite every check in supportive, actionable second-person phrasing (`- [ ] Every
   figure and table has a numbered caption (e.g., Figure 1: ...)`), grouped in submission
   order (filename → structure/sections → length → figures/tables → citations/files).
3. Include a brief *"What this checklist does NOT guarantee"* line noting that passing
   format checks does not evaluate conceptual/analytical quality (which follows the rubric).
4. Present at a checkpoint (`ts/shared/output_self_check.md`); register `self_check.md` in
   passport `artifacts[]` after confirmation.

## Part C — Spec Calibration (`calibrate` mode)

1. Take the professor's verdicts on sampled audit findings ("too strict on F3", "missed
   J2 edge case").
2. Locate the exact spec wording causing the mismatch, revise `evidence_rule` or
   classification, and append a dated entry to the spec's Revision History (`date |
   check_id | old → new | reason`).
3. Confirm updated spec at a checkpoint before re-auditing the batch.
