---
name: bayesian-workflow-stan
description: Runs a disciplined Bayesian workflow with Stan (CmdStanPy or brms/cmdstanr) - prior predictive checks, a fitting run, a hard diagnostics gate (divergences, treedepth, E-BFMI, rank-normalised R-hat, bulk and tail ESS), posterior predictive checks, and LOO model comparison - and reports posteriors honestly. Use when the user says Stan, CmdStanPy, cmdstanr, brms, NUTS, divergent transitions, R-hat, ESS, prior predictive, posterior predictive, LOO, ArviZ, or hierarchical Bayesian model. Not for frequentist mixed models (use mixed-effects-models), not for PyMC-based modelling (use pymc), not for summary-statistic pooling without priors (use meta-analysis).
license: MIT
compatibility: Needs a working CmdStan install (via CmdStanPy or cmdstanr) to sample; scripts/diagnostics_gate.py needs only Python >= 3.10 standard library and reads the CmdStan CSV files. Versions in references/facts.yaml. Sampling is not run in CI (CmdStan is not installed there); the gate is tested on synthetic chains.
metadata:
  version: '1.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: stan, cmdstanpy, brms, bayesian, NUTS, divergences, R-hat, ESS, LOO, prior predictive
---

# Bayesian workflow with Stan

Fit a model only after the prior is checked, and report it only after the diagnostics gate passes.
Convergence is decided by `scripts/diagnostics_gate.py`, never by eyeballing a trace plot.

## When to use / when not

- Use for Stan models written by hand, via CmdStanPy, or by brms/cmdstanr.
- Use when a fit shows divergences, low ESS, or high R-hat and the user needs a defensible next step.
- Not for lme4-style frequentist multilevel models: use `mixed-effects-models`.
- Not for PyMC code: use `pymc`.
- Not for planning the study: use `experimental-design` or `statistical-power`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Data and a plain-language model (outcome, predictors, grouping) | everything else follows | ask |
| Priors and their justification | prior predictive check needs them | propose weakly informative priors, label them "proposed", get approval |
| Runtime: CmdStan installed? | sampling is impossible without it | stop; give install hint (CmdStanPy `install_cmdstan`, see facts) |
| Estimand (which parameter/contrast matters) | decides what to report | ask |

## Rules

- MUST run a prior predictive check before fitting real data (step 2).
- MUST run at least 4 chains (Stan guidance, `stan.rhat_threshold`). NEVER report a posterior from a run that exit-1s the gate.
- MUST save CSV output (`output_dir`) so the gate can read the files.
- NEVER fix divergences by raising `adapt_delta` more than once; reparameterise or tighten priors instead (step 5).
- NEVER thin to "fix" ESS and NEVER drop chains because they look different.
- NEVER choose priors after seeing the posterior of the same data.
- Do not state package versions, API signatures or thresholds from memory; read `references/facts.yaml` and re-check the source after `expires`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| R-hat and ESS thresholds | Stan diagnostics page | read the sections | `stan.rhat_threshold`, `stan.ess_threshold` |
| E-BFMI threshold | CmdStan guide | read diagnose output page | `stan.ebfmi_threshold` |
| CmdStanPy method names | CmdStanPy API page | read `CmdStanModel.sample` | `cmdstanpy.api_methods` |
| Installed versions | PyPI / CRAN | `pip index versions cmdstanpy` | `cmdstanpy.pypi_version`, `brms.cran_version` |

## Procedure

Do not stop until step 7 passes.

1. **Write the model and data.** Stan file plus data dict. Read `references/workflow.md` for the checklist (scaling, non-centred parameterisation for hierarchies).
2. **Prior predictive check.** Sample from the model with the likelihood switched off (a `prior_only` data flag, or `brms::brm(..., sample_prior = "only")`), then simulate outcomes and compare their range with plausible real values. If the simulated outcomes include impossible values, tighten the priors and repeat. Record the check.
3. **Fit.** With `SKILL_DIR` set to this skill's installed directory, run `python "$SKILL_DIR/assets/run_cmdstanpy.py" model.stan data.json` from the model's folder (CmdStanPy; a copy of the template needs `--gate "$SKILL_DIR/scripts/diagnostics_gate.py"`) or follow `references/brms-cmdstanr.md` (R). Use 4 chains, `output_dir="out"`, a fixed `seed`.
4. **Gate.** The template runs the gate on this fit's own CSV files. To run it yourself: `python "$SKILL_DIR/scripts/diagnostics_gate.py" <this fit's 4 CSV files> --ignore "^y_rep|^log_lik" --json` (not `out/*.csv`: `out/` also keeps the files of earlier fits, so a clean retry would be judged with the failed run's chains). Expect divergences 0, treedepth hits 0, E-BFMI >= 0.3, R-hat <= 1.01, ESS bulk and tail >= 400. Exit 1 lists the failures. Use `--rhat-max 1.1 --ess-min 20` only for a labelled early-workflow run.
5. **If the gate fails**, act by failure, one change per refit:
   | Failure | Action |
   |---|---|
   | divergences | first try `adapt_delta` 0.95 once (`python "$SKILL_DIR/assets/run_cmdstanpy.py" model.stan data.json --adapt-delta 0.95`); then reparameterise (non-centred) or tighten priors |
   | treedepth hits | reparameterise or rescale predictors; raise `max_treedepth` only as a last step |
   | E-BFMI low | reparameterise; check heavy-tailed priors |
   | high R-hat or low ESS | longer run only if R-hat is fine; otherwise fix the model; look for multimodality |
   Max 2 fix-and-rerun loops, then report the failing model and stop.
6. **Posterior predictive check and LOO.** Simulate `y_rep` in generated quantities, compare with data (summary statistics the user cares about). For model comparison compute LOO on `log_lik` (ArviZ ecosystem `arviz_stats.loo`, or R `loo`); report ELPD differences with their SE and any Pareto-k warnings, and do not declare a winner when the difference is within about its standard error.
7. **Report** with the output contract. Posterior summaries come from the fit object or `summary()`, not from memory.

## Verification gate

`python "$SKILL_DIR/scripts/diagnostics_gate.py" <final fit's CSV files> --json` exits 0 on the final run, the prior predictive check is recorded, and `uv run python -m pytest -q tests/test_bayesian_workflow_stan.py` passes. Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Model
- Likelihood, priors (with justification), data n, Stan/brms version, seed, chains x draws
## Diagnostics (source: diagnostics_gate.py JSON, status: verified)
- divergences: <n>; treedepth hits: <n>; E-BFMI min: <x>; max R-hat: <x>; min ESS bulk/tail: <x>/<x>
## Checks
- prior predictive: <done|not done + reason>; posterior predictive: <done|not done>; LOO: <ELPD diff +/- SE | not done>
## Posterior
| parameter | mean | 95% interval | note |
## Not checked
- <e.g. SBC, sensitivity to priors, model misspecification>
```

Every number carries its source and a status: verified | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| CmdStan not installed | Stop. Report "not run"; give the install hint. Do not invent posterior numbers. |
| Gate still fails after 2 loops | Report the failing model and diagnostics; do not summarise its posterior as results. |
| Prior would drive the result (little data) | Show prior vs posterior; recommend a prior sensitivity analysis; get user sign-off. |
| User asks "is it significant?" | Report posterior probability or interval for a stated estimand; no p-values. |
| Hand-written Stan with `target +=` on transformed parameters without Jacobian | Flag it; ask whether a Jacobian adjustment is intended. |

## Worked example

Input: 8-schools-style hierarchical model, 4 chains, centred parameterisation. Gate output: `divergences=37 ... FAIL`. Correct response: do not report; apply non-centred parameterisation (one change), refit, rerun the gate; report only after it exits 0 and state that the first run failed.

"Cannot do" case: user supplies a fit summary table with R-hat 1.00 but no CSV output. Correct output: "Gate not run: divergence, treedepth and E-BFMI diagnostics need the sampler CSV files. Status: unverified." Ask for the files or a refit with `output_dir`.

## Known traps

- R-hat in a summary table can look fine while divergences are non-zero; the gate checks both (Stan diagnostics page, 2026-12-22).
- `diagnostics_gate.py` computes E-BFMI as the sum of squared successive energy differences over the sum of squared deviations; this formula is [UNVERIFIED] against Stan's source, so cross-check with `bin/diagnose` when CmdStan is available (`cmdstan.diagnose_utility`).
- Warmup draws are dropped only if the CSV header states `save_warmup = 1`; otherwise the file is taken as post-warmup draws.

## Related skills

| Skill | Switch when |
|---|---|
| mixed-effects-models | a frequentist multilevel model is enough |
| pymc | the user prefers PyMC |
| meta-analysis | summary-statistic pooling, possibly with a Bayesian sensitivity check |
| statistical-power | design-stage simulation of power or precision |
