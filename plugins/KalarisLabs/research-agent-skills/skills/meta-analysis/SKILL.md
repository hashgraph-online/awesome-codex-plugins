---
name: meta-analysis
description: Pools study results into a random-effects meta-analysis with REML, heterogeneity (Q, I2, tau2, prediction interval), meta-regression on moderators, three-level models for dependent effects, and small-study/publication-bias checks (funnel plot, Egger, PET-PEESE, RoBMA pointer), with forest and funnel plots. Converts reported statistics into effect sizes (Hedges' g from means/SDs, t or F; log OR; log RR; Fisher z; d-logOR-r conversions). Use when the user says meta-analysis, pooled effect, forest plot, I2, heterogeneity, metafor, escalc, rma, Egger test, or has an extraction sheet of study results. Not for searching or screening studies (use systematic-review-prisma), not for single-study power (use statistical-power), not for checking reported p-values (use statistical-consistency-check).
license: MIT
compatibility: Primary R path needs R >= 4.0 with metafor (CRAN 5.2-1 verified 2026-12-18) and jsonlite, run through the r-tidyverse-analysis skill's run_r.py. Python fallback (scripts/meta_pool.py, scripts/effect_sizes.py) needs only Python >= 3.10 standard library; matplotlib is optional for plots. No network or credentials.
metadata:
  version: '1.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-18'
  review-interval-days: '180'
  status: active
  tags: meta-analysis, metafor, random effects, REML, heterogeneity, forest plot, Egger, publication bias, effect size
---

# Meta-analysis

Turn an extraction sheet into a pooled estimate with honest heterogeneity and bias reporting.
Every number comes from a script run, never from mental arithmetic.

## When to use / when not

- Use for pooling effect sizes across studies, meta-regression, and bias diagnostics.
- Use to convert reported statistics (means/SDs, t, F with df1 = 1, 2x2 counts, r) into a common effect size.
- Not for finding or screening studies: use `systematic-review-prisma` first.
- Not for checking whether a paper's own p-values are internally consistent: use `statistical-consistency-check`.
- Not for planning sample size: use `statistical-power`. Individual-participant data with clustering: use `mixed-effects-models`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Extraction CSV (one row per effect size, with `study`) | source of every estimate | stop; ask for it |
| Effect measure (SMD, MD, OR, RR, ZCOR) | fixes formulas and scale | ask; default SMD for continuous, OR for binary only if the user agrees |
| Direction convention (which group is "1") | sign of every yi | ask; never infer from one study |
| Dependency: several effects per study? | decides two-level vs three-level | ask; if yes and R is missing, stop (see escalate) |
| Pre-specified moderators | meta-regression must be planned | analyse none; label any post hoc moderator "exploratory" |
| Design notes (paired, cluster, medians) | some inputs cannot use standard formulas | read `references/effect-size-formulas.md` decision table |

## Rules

- MUST compute every yi/vi with `scripts/effect_sizes.py` (or metafor `escalc`). NEVER compute effect sizes by hand.
- MUST use REML. Use DerSimonian-Laird only as a stated fallback (`--dl-reason`), e.g. REML non-convergence; report both if they differ.
- MUST report tau2, I2 and the 95% prediction interval with the pooled estimate. I2 is not an absolute measure of heterogeneity; the prediction interval is the interpretable spread.
- MUST NOT run Egger/PET-PEESE when k < 10; write "not assessed (k < 10)".
- NEVER pool several effects from the same study as independent. Use a three-level model (R) or one effect per study chosen by a pre-stated rule.
- NEVER pass standard errors as `vi`; `vi` is the variance (`sei` column is accepted).
- Do not state package versions, default arguments or reference values from memory; read `references/facts.yaml` and re-check at the source if it is past `expires`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| metafor version installed vs current | CRAN page | `Rscript -e 'packageVersion("metafor")'` | `metafor.cran_version` |
| rma default estimator | rma.uni reference page | read "method" argument | `metafor.rma_default_method` |
| PI distribution (normal vs t) | predict.rma reference | read "Note" | `metafor.prediction_interval_distribution` |
| Egger variant names | regtest reference | read "Note" | `metafor.egger_classical` |
| RoBMA availability | CRAN page | `Rscript -e 'packageVersion("RoBMA")'` | `robma.cran_version` |

## Procedure

Do not stop until step 6 passes.

1. **Check the runtime.** Run `Rscript --version`.
   | Result | Path |
   |---|---|
   | prints a version and `library(metafor)` loads | R path: steps 2-5 use `assets/meta_analysis.R` via `r-tidyverse-analysis` `run_r.py`; read `references/r-metafor.md` now |
   | not found | Python fallback: steps 2-5 use the scripts below; three-level models are unavailable |
2. **Compute effect sizes.** `python scripts/effect_sizes.py studies.csv --measure SMD --out es.csv --json`.
   Expect `computed N of N rows`; each row gets `yi`, `vi`, `route` (means, t, F(df1=1), d, cells). Exit 1 lists rows that
   failed; fix the extraction or exclude them with a written reason. Read `references/effect-size-formulas.md` before
   using any `--convert` option or when a study is paired, clustered, or reports medians.
3. **Fit the random-effects model.** `python scripts/meta_pool.py es.csv --test knha --json`.
   Use `--test knha` when k < 20 (default here; z intervals are too narrow with few studies). Read `tau2`, `I2`,
   `QE_p`, `coefficients[0]`, `pred.pi_lb/pi_ub`. Exit 1 means REML did not converge or k < 3: do not report the fit.
4. **Moderators (only pre-specified).** `python scripts/meta_pool.py es.csv --mods dose,design --json`.
   Report `QM`, `QM_p`, each coefficient and `R2`. Fewer than ~10 studies per moderator: label "underpowered, exploratory".
   Categorical moderators must be dummy-coded columns in Python (R takes `factor()`).
5. **Small-study effects and plots.** `python scripts/meta_pool.py es.csv --bias --forest forest.png --funnel funnel.png --json`
   (add `--transf exp` for OR/RR). Report `bias.egger_lm` (classical Egger) and `bias.pet_peese.selected` with its
   estimate. For SMDs, note that Egger is distorted (`references/r-metafor.md`). Selection models and RoBMA: R only.
6. **Sensitivity.** Rerun step 3 with `--method DL --dl-reason "sensitivity"` and without studies at high risk of bias
   or with converted effect sizes. Report whether conclusions change.

## Verification gate

`python scripts/meta_pool.py es.csv --json` exits 0, every study in the extraction sheet appears in `es.csv` or in a
written exclusion list, and `uv run python -m pytest -q tests/test_meta_analysis.py` passes (it checks the fallback against
metafor's published dat.bcg and dat.egger2001 output). Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Pooled result
- Measure: <SMD/log OR/...>, k = <k> effects from <n> studies, model: REML random effects, CI method: <knha|z>
- Estimate: <est> [<ci_lb>, <ci_ub>], p = <p>   (source: meta_pool.py JSON, status: verified)
- Heterogeneity: tau2 = <tau2> (SE <se_tau2>), I2 = <I2>%, Q(<df>) = <QE>, p = <QE_p>
- 95% prediction interval: [<pi_lb>, <pi_ub>]
- Moderators: <QM / coefficients or "none pre-specified">
- Small-study effects: <Egger t, df, p; PET-PEESE estimate> | not assessed (k < 10)
- Sensitivity: <DL estimate; leave-out results>
- Runtime: <R metafor x.y-z | Python fallback meta_pool.py>
## Not checked
- <e.g. three-level dependence (R unavailable), selection models, risk-of-bias weighting>
```

Every number carries its source (script JSON key or R object) and a status: verified | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Studies contribute multiple effects and R is unavailable | Stop pooling; explain that a three-level model is needed; offer one-effect-per-study with a stated selection rule as a labelled sensitivity analysis only. |
| Mixed designs (paired and independent) or F with df1 > 1 | Do not convert; ask for cell means/SDs or the pre-post correlation. |
| k < 5 | Pool only if the user agrees; report the PI and state that tau2 is very imprecise; no bias tests. |
| I2 > 75% with opposite-direction effects | Do not headline the pooled mean; report the PI and explore pre-specified moderators. |
| REML fails to converge | Report it; rescale moderators; use DL only with `--dl-reason` and say so in the methods. |

## Worked example

Input: dat.bcg (13 BCG trials, 2x2 counts). `effect_sizes.py --measure RR` then `meta_pool.py --transf exp --json` gives
tau2 = 0.3132, I2 = 92.22%, Q(12) = 152.23, pooled RR = 0.4894 [0.3441, 0.6962], 95% PI [0.1546, 1.5490]. Report: "The
average effect favours vaccination, but the prediction interval includes no effect; latitude (QM(2) = 12.20, p = .002 with
year) explains 64.6% of tau2." These match metafor's documentation (`references/validation.md`).

"Cannot do" case: user asks for a three-level model with 40 effects from 12 studies, R is not installed. Correct output:
"Not run: three-level models need R/metafor `rma.mv`; the Python fallback cannot fit them. Status: not-run." Then offer the
install hint (`install.packages("metafor")`) and the one-effect-per-study sensitivity analysis.

## Known traps

- `rma(yi, sei)` silently treats SEs as variances; use `sei =` or the `sei` column (metafor docs, observed 2026-12-18).
- metafor's default `test = "z"` gives too-narrow CIs with few studies; `test = "knha"` uses t with k-p df (rma.uni docs, 2026-12-18).
- `escalc` adds 0.5 to all cells only for studies with a zero cell (`to = "only0"`); double-zero studies are kept unless `drop00 = TRUE` (escalc docs, 2026-12-18).
- Exponentiated pooled log RR is the median, not mean, RR under heterogeneity (predict.rma docs, 2026-12-18).
- I2 depends on study precision; a large I2 with tiny tau2 can happen with very large studies (Higgins & Thompson, 2002, doi:10.1002/sim.1186).

## Related skills

| Skill | Switch when |
|---|---|
| systematic-review-prisma | studies are not yet searched, screened or extracted |
| r-tidyverse-analysis | you need to run the R template (`run_r.py`) |
| statistical-consistency-check | extracted statistics look internally inconsistent |
| statistical-power | planning a new study from the pooled effect |
| mixed-effects-models | you have individual-level data rather than summary statistics |
| bayesian-workflow-stan | a fully Bayesian meta-analysis with informative priors is required |
