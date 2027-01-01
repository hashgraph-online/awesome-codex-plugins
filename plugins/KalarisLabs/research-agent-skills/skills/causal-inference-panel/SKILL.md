---
name: causal-inference-panel
description: Estimates treatment effects from panel data with difference-in-differences and event studies - checks the panel design, chooses an estimator that is valid under staggered adoption (Callaway-Sant'Anna, Sun-Abraham, imputation) instead of plain two-way fixed effects, runs pre-trend and sensitivity checks, and reports effects with the assumptions stated. Use when the user says difference-in-differences, DiD, event study, staggered adoption, TWFE, parallel trends, pre-trend, synthetic control, pyfixest, fixest, did package, diff-diff, HonestDiD, or has unit-by-period data before and after a policy, campaign or treatment rollout that only some sites or areas got, or that they got at different times. Not for randomised experiments (use statistical-analysis), not for instrumental-variable or regression-discontinuity designs with no panel, not for repeated-measures mixed models (use mixed-effects-models).
license: MIT
compatibility: Python path needs pyfixest (Python >= 3.11) or diff-diff; R path needs did, fixest, HonestDiD and runs through the r-tidyverse-analysis skill's run_r.py. scripts/panel_check.py and scripts/pretrend_check.py need only Python >= 3.10 standard library. Versions in references/facts.yaml. No network.
metadata:
  version: '1.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: difference-in-differences, event study, staggered adoption, parallel trends, pyfixest, fixest, Callaway-Sant'Anna, HonestDiD, causal inference
---

# Causal inference with panel data

Turn a unit-by-period dataset with a treatment rollout into a causal estimate whose assumptions are stated and checked.
Design checks and pre-trend summaries come from scripts; estimators come from the packages in `references/facts.yaml`.

## When to use / when not

- Use for DiD and event studies with one or many adoption dates, with or without a never-treated group.
- Use to audit an existing TWFE estimate that may be biased by staggered timing.
- Not for randomised experiments: use `statistical-analysis`.
- Not for clustered observational data without a treatment timing: use `mixed-effects-models`.
- Not for causal discovery or machine-learning effect estimators: say it is out of scope.

## Intake

| Input | Why | If missing |
|---|---|---|
| Panel CSV with unit, period, outcome, treatment status | all steps | stop; ask |
| Treatment definition and adoption date source | cohort variable | ask; never infer dates from the outcome |
| Anticipation plausible? | sets the reference period | ask; default reference is the last pre-period (-1) and say so |
| Estimand (ATT overall, by cohort, by event time) | picks aggregation | ask; default event-time ATT |
| Runtime: Python (pyfixest/diff-diff) or R (did/fixest) | route | check `python -c "import pyfixest"` and `Rscript --version` |

## Rules

- MUST run `scripts/panel_check.py` before any estimate. NEVER run plain TWFE on a staggered design and report it as the effect; the output must name the estimator and the comparison group.
- MUST report pre-trend coefficients and the `pretrend_check.py` output. NEVER write "parallel trends hold" or "validated"; write that the test did not reject, plus sensitivity results.
- MUST state the assumptions (parallel trends, no anticipation, treatment absorbing, SUTVA) in the output.
- NEVER drop or reshape cohorts silently; list every exclusion with the reason.
- NEVER interpret an event-study coefficient from the reference period; it is zero by construction.
- Do not state package versions, function names or arguments from memory; read `references/facts.yaml` and re-check the documentation after `expires`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| pyfixest DiD functions | pyfixest reference | read "Difference in differences" | `pyfixest.did_functions` |
| diff-diff estimators list | diff-diff docs | read the estimator table | `diffdiff.estimators` |
| did `att_gt` arguments and control groups | did docs | read basics article | `did.att_gt_usage`, `did.control_group` |
| fixest `sunab` | fixest walkthrough | search "sunab" | `fixest.sunab` |
| Installed versions | PyPI / CRAN | `pip index versions pyfixest` | `pyfixest.pypi_version`, `did.cran_version` |

## Procedure

Do not stop until step 6 passes.

1. **Check the panel.** `python scripts/panel_check.py data.csv --unit id --time year --treat treated --json`.
   Expect cohort counts, never-treated count, `timing`, and `estimator_family`. Exit 1: fix duplicates or treatment coding first.
2. **Choose the estimator** from `estimator_family` and read `references/estimators.md` now.
   | Design | Estimator |
   |---|---|
   | single adoption date | two-way fixed effects event study is valid; still report pre-trends |
   | staggered, absorbing, never-treated exists | Callaway-Sant'Anna (`did::att_gt`, diff-diff `CallawaySantAnna`) or Sun-Abraham (`fixest::sunab`) |
   | staggered, no never-treated | CS with `control_group = "notyettreated"` or an imputation estimator; say the last cohort has no controls |
   | treatment switches off | reversible-treatment estimator (`ChaisemartinDHaultfoeuille` in diff-diff); do not use CS |
3. **Estimate.** Python: adapt `assets/event_study.py`. R: adapt `assets/did_template.R` via `r-tidyverse-analysis` `run_r.py`. Export the event-study table to CSV with columns `event_time,coef,se` (reference period se 0).
4. **Pre-trends.** `python scripts/pretrend_check.py es.csv --vcov es_vcov.csv --json` (omit `--vcov` only if unavailable; the output then says approximate). Exit 1 flags a pre-trend: do not proceed to a causal claim without step 5.
5. **Sensitivity.** Run HonestDiD (R `HonestDiD`, or diff-diff `HonestDiD`/`PreTrendsPower`) on the event-study coefficients; report the breakdown value or the robust interval. Also rerun with a different valid estimator and compare.
6. **Report** using the output contract; include the estimator, comparison group, cluster level for standard errors, and exclusions.

## Verification gate

`python scripts/panel_check.py ...` exits 0, `python scripts/pretrend_check.py ...` was run on the same event-study table that is reported, and `uv run python -m pytest -q tests/test_causal_inference_panel.py` passes. Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Design
- Units, periods, treated units, cohorts (first-treated period: n units), never-treated n; estimator: <name, package, version>; comparison group: <never|not-yet>
## Effect (source: estimator output, status: verified)
- <ATT / event-time ATT> = <est> (SE <se>, cluster: <level>), 95% CI [<lo>, <hi>]
## Assumption checks
- pre-trends: <pretrend_check.py JSON summary>; sensitivity: <HonestDiD breakdown or robust CI | not run + reason>
- anticipation: <assumed none | discussed>; absorbing treatment: <yes/no from panel_check>
## Not checked
- <e.g. spillovers, composition changes, covariate-conditional parallel trends>
```

Every number carries its source and a status: verified | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Only treated units exist, or every treated unit is treated in period 1 | Stop. DiD needs untreated outcomes; offer an alternative design discussion. |
| Treatment switches on and off | Do not use CS/Sun-Abraham; use a reversible-treatment estimator or ask the user for the design. |
| Pre-trends flagged and sensitivity not run | Do not give a causal headline; report only as association with the violation. |
| Very few treated units (one or two) | Say inference is fragile; suggest synthetic control or randomisation inference; user decides. |
| Package or function in the plan is not documented in facts.yaml | Mark `[UNVERIFIED]`, read the package docs first; do not guess arguments. |

## Worked example

Input: county-year panel, minimum wage adopted in 2004, 2006 and 2007 by different counties, 200 never-treated counties. `panel_check.py` shows 3 cohorts and `staggered: avoid plain TWFE`. Estimate with CS (`att_gt`, `aggte(type = "dynamic")`), export `es.csv`, run `pretrend_check.py` (not flagged), run HonestDiD, report ATT by event time with cluster = county, and say the test did not reject but does not prove parallel trends.

"Cannot do" case: the user asks for a DiD effect from a cross-section with no pre-period. Correct output: "Not run: no pre-period for any treated unit; DiD is not identified. Status: not-applicable." Offer other designs.

## Known traps

- The fixest docs describe sunab() as the unbiased method for staggered DiD, which implies plain TWFE can be biased under staggered rollout (fixest walkthrough, 2026-12-22).
- `did::att_gt` stops when the never-treated group is too small and suggests `control_group = "notyettreated"` (did docs, 2026-12-22).
- A pre-trend p-value depends on power; low power means non-rejection is weak evidence (`PreTrendsPower` exists in diff-diff, 2026-12-22).
- The reference period's coefficient is zero by construction; `pretrend_check.py` ignores coefficients with se 0.

## Related skills

| Skill | Switch when |
|---|---|
| statistical-analysis | randomised experiment with no panel timing |
| mixed-effects-models | repeated measures where treatment timing is not the identification strategy |
| r-tidyverse-analysis | you need to run the R template |
| statistical-consistency-check | verify that reported effect numbers match the estimator output |
