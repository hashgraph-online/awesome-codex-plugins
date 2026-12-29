# Estimator choices

Read `references/facts.yaml` for what each package documents; the table says what to use, not how the call is spelled.

| Need | Python | R |
|---|---|---|
| Group-time ATT and event study, staggered | diff-diff `CallawaySantAnna` | `did::att_gt` then `aggte(type = "dynamic")` |
| Interaction-weighted event study | diff-diff `SunAbraham`; pyfixest `SaturatedEventStudy` | `fixest::feols(y ~ sunab(cohort, year) | id + year)` [UNVERIFIED syntax; check the fixest walkthrough] |
| Imputation / two-stage | diff-diff `ImputationDiD`, `TwoStageDiD`; `pf.did2s()` | `didimputation` (CRAN 0.5.1, checked 2026-12-22) |
| Local-projection DiD | `pf.lpdid()` | - |
| Reversible treatment | diff-diff `ChaisemartinDHaultfoeuille` | - |
| Sensitivity to parallel-trend violations | diff-diff `HonestDiD`, `PreTrendsPower` | `HonestDiD` |

Cluster standard errors at the level of treatment assignment unless the user states otherwise, and say so in the output.
Function signatures change between releases: open the documentation URL in `facts.yaml` before writing a call.
