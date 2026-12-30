# Methods paper, lab protocol paper, study protocol paper

Three related types. Decide which one first:

| The paper's main contribution is | Subtype | Typical venues (check current scope) |
|---|---|---|
| A new or improved method, tested against alternatives | Methods paper | Methods journals, "Methods" or "Resource" article types |
| A step-by-step procedure others can repeat at the bench or keyboard | Lab protocol paper | Protocol journals and protocol article types |
| The plan of a study not yet completed (trial, cohort, review) | Study protocol paper | Trials/BMJ Open-type protocol sections |

A Stage 1 registered report is not a study protocol paper; use `registered-reports`.

## Reporting guideline

- Study protocol for a trial: SPIRIT 2025 (`select_reporting_guidelines.py select --study-design randomized_trial --protocol`).
- Protocol for a systematic review: PRISMA-P (check current version at prisma-statement.org; not in the bundled registry).
- Methods paper: no single guideline. Report the benchmark so that a reader could rerun
  it: datasets with versions, baselines with versions and settings, seeds, hardware,
  metrics with uncertainty. Use the design guideline for any human or animal study inside it.
- Lab protocol: follow the target journal's template (sections such as materials,
  equipment, procedure with timing, troubleshooting, expected results). Fetch it.

## Research before writing

1. Methods paper: get the benchmark logs and configs; record seeds and versions as `N`/`M`
   IDs. Confirm baselines were tuned with the same budget as the new method; if not,
   say so in the paper.
2. Lab protocol: get the user's lab notebook or SOP. Every step, volume, time and
   temperature comes from it. Verify reagent and resource identifiers (RRIDs,
   catalogue numbers) against the vendor or registry page; mark unverifiable ones
   `[UNVERIFIED]`.
3. Study protocol: get the registration record, ethics approval reference, sample-size
   calculation (rerun it by script and store the output) and the version/date of the
   protocol.

## Section contracts

```yaml
section: comparison_with_existing_methods
purpose: "Reader can judge when to use this method instead of the alternatives"
required_moves: [baselines_and_versions, equal_tuning_budget_statement, metrics_with_uncertainty, failure_cases]
required_inputs: [benchmark_logs, baseline_configs]
forbidden: [baseline numbers copied from other papers without saying so, cherry-picked datasets, "state of the art" without a dated comparison]
checks: [check_consistency, every_number_has_N_id]
---
section: procedure
purpose: "A trained reader can perform the protocol without contacting the authors"
required_moves: [numbered_steps, timing_per_step, pause_points, critical_steps, safety_notes]
required_inputs: [lab_notebook_or_SOP]
forbidden: [steps not in the user's SOP, invented volumes or times, unverified catalogue numbers]
checks: [every_parameter_traced_to_SOP]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/select_reporting_guidelines.py check reporting_coverage.json   # protocols with SPIRIT
python3 scripts/section_budget.py manuscript.md --limits limits.json --json
```
