---
name: mixed-effects-models
description: Fits and reports linear and generalized mixed-effects (LMM, GLMM, multilevel, hierarchical, repeated-measures) models with random intercepts and slopes for clustered data (subjects, participants, schools, sites) and continuous, binary, or count outcomes. Checks grouping structure, handles singular fits and convergence, compares fixed effects with ML (not REML), uses Kenward-Roger/Satterthwaite df for Gaussian LMMs (z tests or LRT for GLMMs; z tests in Python), checks lme4/lmerTest versions, and reports variance components, ICC, and contrasts. Use when modeling clustered, nested, crossed, or longitudinal data, or lme4, lmer, lmerTest, glmer, glmmTMB, pymer4, random slope, REML, ICC, singular fit, emmeans, or MixedLM. Not for meta-analysis, bayesian-workflow-stan, statistical-power, unclustered statistical-analysis, or r-tidyverse-analysis.
license: MIT
compatibility: R path needs R >= 4.0 with lme4, lmerTest, emmeans (and glmmTMB for non-Gaussian outcomes), run through the r-tidyverse-analysis skill's run_r.py; versions in references/facts.yaml. Python fallback (scripts/fit_lmm.py) needs Python >= 3.10, statsmodels, pandas, numpy; scripts/check_design.py needs only the standard library. No network.
metadata:
  version: '1.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: mixed models, lme4, lmer, glmmTMB, random effects, multilevel, repeated measures, ICC, emmeans, statsmodels MixedLM, hierarchical model
---

# Mixed-effects models

Fit a model whose random-effects structure matches the study design, and report it with the checks a reviewer will ask for.

## When to use / when not

- Use when observations are clustered or repeated (participants, schools, sites, litters, plates) and the clustering must be modelled.
- Use for random intercepts/slopes, crossed or nested factors, ICC, and contrasts on a fitted mixed model.
- Not for combining published effect sizes: use `meta-analysis`.
- Not for priors, posterior checks or divergences: use `bayesian-workflow-stan`.
- Not for planning sample size or simulation-based power: use `statistical-power`.
- Not for independent observations: use `statsmodels` or `statistical-analysis`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Data file (long format, one row per observation) | fitting | stop; ask |
| Outcome and its type (continuous, binary, count, proportion) | decides Gaussian LMM vs GLMM | ask; never guess |
| Grouping factor(s) and whether nested or crossed | the random-effects structure | run `check_design.py`, then confirm with the user |
| Predictors and which vary within groups | decides which random slopes are estimable | `check_design.py --predictors` reports it |
| Hypothesis (which fixed effect/contrast) | what to test and report | ask; do not test every term |
| Runtime: R available? | R path vs Python fallback | run `Rscript --version`; none means Python, Gaussian outcomes only |

## Rules

- MUST run `scripts/check_design.py` before any fit. NEVER fit a random effect on a grouping factor with fewer than 2 levels.
- MUST state the random-effects structure in words and in formula, and justify it from the design (what is sampled from a population).
- MUST NOT drop a random slope just because p > .05; simplify only when the fit is singular or fails to converge (step 4), and report every simplification.
- MUST NOT call a fit "converged" without reading `singular` and `converged` in the script output.
- NEVER compare models with different fixed effects using REML likelihoods; refit with ML (`--ml`).
- NEVER report Wald-z p-values from the Python fallback as exact when the number of groups is small; say so and use R df methods.
- NEVER treat a non-Gaussian outcome with the Gaussian fallback. Binary/count outcomes need R (`glmer`/`glmmTMB`); if R is missing, stop (see escalate).
- Do not state package versions, default arguments or df-method names from memory; read `references/facts.yaml` and re-check at the source after `expires`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed lme4 / glmmTMB / emmeans versions | CRAN | `Rscript -e 'packageVersion("lme4")'` and compare | `lme4.cran_version`, `glmmtmb.cran_version`, `emmeans.cran_version` |
| Df methods offered for p-values | lmerTest reference | read the `ddf` argument | `lmertest.ddf_options` |
| When Kenward-Roger is advisable | glmm FAQ | read "df alternatives" | `glmmfaq.kenward_roger` |
| Why a fit is singular | glmm FAQ | read "Singular fits" | `glmmfaq.singular_causes` |
| statsmodels / pymer4 versions | PyPI | `pip index versions statsmodels` | `statsmodels.pypi_version`, `pymer4.pypi_version` |

## Procedure

Do not stop until step 6 passes.

1. **Check the design.** `python scripts/check_design.py data.csv --group subject --predictors condition,time --json`
   (repeat `--group` for two factors). Expect levels, rows per level, `structure` (nested/crossed), and each predictor's `kind`.
   Exit 1 means a blocking problem: fix the data or the grouping column. Treat each `warnings` entry as a reporting item.
2. **Choose the family and runtime.**
   | Outcome | R path | Python fallback |
   |---|---|---|
   | continuous, roughly normal residuals | `lmer` (lmerTest) | `fit_lmm.py` |
   | binary / count / proportion | `glmer` or `glmmTMB`; read `references/glmm-and-contrasts.md` | none: stop |
   | heavy-tailed or skewed continuous | transform with a stated reason, or `glmmTMB` with a suitable family | none: stop |
3. **Set the starting structure.** Read `references/random-effects-structure.md` now. Random intercept for each sampled grouping factor;
   add a random slope for each predictor that varies within that factor (from `kind` in step 1) and is part of the hypothesis.
4. **Fit.** Python: `python scripts/fit_lmm.py data.csv --formula "y ~ x" --group g --re "~x" --json`. R: copy `assets/mixed_model.R`,
   edit CONFIG, run via `r-tidyverse-analysis`. If `singular` is true or `converged` is false, simplify in this order, one change per refit,
   and log each: (a) remove correlation between random terms, (b) remove the random slope with the smallest variance, (c) keep random intercept.
   Stop simplifying as soon as the fit is non-singular and converged.
5. **Inference.** Python: Wald z from the script plus the `notes` caveat. R: Kenward-Roger or Satterthwaite df per `references/facts.yaml`;
   Kenward-Roger when groups are few and data size permits. Likelihood-ratio tests need `--ml` fits (Python) or `REML = FALSE` (R).
   Contrasts and marginal means: read `references/glmm-and-contrasts.md` (emmeans, multiplicity adjustment named).
6. **Report.** Fill the output contract. Include ICC only for random-intercept-only models (`icc` in the JSON), and say which structure it describes.

## Verification gate

`python scripts/check_design.py data.csv --group <g> --json` exits 0.

`python scripts/fit_lmm.py ... --json` exits 0 (converged, non-singular). If the final fit is still singular, add the `--allow-singular` option to that fit command and list the singularity under "Not checked".

`uv run python -m pytest -q tests/test_mixed_effects_models.py` passes (reproduces lme4's published sleepstudy output). Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Model
- Outcome ~ fixed: <formula>; random: <formula in words and code>; estimator: <REML|ML>; runtime: <R lme4 x.y-z | Python statsmodels x.y.z>
- Data: <n_obs> observations, <n_groups per factor> groups; rows per group min/median/max <..>
## Fixed effects (source: script JSON or R object, status: verified)
| term | estimate | SE | test statistic | df method | p |
## Random effects
| group | term | variance | SD | corr |   residual variance: <..>   ICC: <value|not applicable>
## Fit checks
- converged: <yes/no>; singular: <yes/no>; simplifications applied: <list or none>
## Not checked
- <e.g. residual diagnostics, df method (Wald z only), outlier influence>
```

Every number carries its source (script JSON key or R object) and a status: verified | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Binary or count outcome and R is unavailable | Stop. Report "not run: needs glmer/glmmTMB". Give the install hint (`install.packages("lme4")`). Do not use the Gaussian fallback. |
| Fewer than 5 levels for a grouping factor | Warn; report as fixed effect or discuss risk; get user confirmation before a random effect (`glmmfaq.singular_causes`). |
| Singular fit persists after step 4(c) | Report the simplest structure and say "singular, variance components not interpretable"; do not claim a null random effect. |
| Predictor constant within every group but random slope requested | Refuse the slope; it is not estimable. |
| Exchangeable clusters but user wants population-averaged effects | Mention GEE as an alternative; do not switch silently. |
| User wants causal claims from observational clustered data | Hand over to `causal-inference-panel` or flag as association only. |

## Worked example

Input: `sleepstudy.csv` (18 subjects, 10 days each; outcome Reaction). `check_design.py --group Subject --predictors Days` gives 18 levels,
10 rows each, Days within-group. `fit_lmm.py --formula "Reaction ~ Days" --group Subject --re "~Days"` gives converged, non-singular,
Intercept 251.41 (SE 6.82), Days 10.47 (SE 1.55), random variances 612.1 and 35.1 (corr 0.07), residual 654.9. These match lme4's
vignette (`references/validation.md`). Report: "Reaction time rises about 10.5 ms per day of deprivation (Wald z; df methods not applied)."

"Cannot do" case: binary outcome `passed` clustered in 12 schools, R missing. Correct output: "Not run: a logistic mixed model needs
`lme4::glmer` or `glmmTMB`; the Python fallback is Gaussian only. Status: not-run." Plus the install hint.

## Known traps

- statsmodels MixedLM reports Wald z with no small-sample df correction; lmerTest p-values use Satterthwaite or Kenward-Roger (lmerTest docs, 2026-12-22).
- Singular fits arise with few random-effect levels or over-complex structures (glmm FAQ, 2026-12-22).
- The ICC from a random-slope model is not a single number; the script returns it only for intercept-only structures.
- Rows with missing values are dropped silently by the fitters; compare `n_obs` with the rows in your file (script observed 2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| meta-analysis | the "clusters" are studies and you have only summary statistics |
| bayesian-workflow-stan | priors, partial pooling with few groups, or divergences matter |
| statistical-power | you need power for a multilevel design |
| r-tidyverse-analysis | you need to run the R template |
| causal-inference-panel | repeated measures over units and time with treatment timing |
