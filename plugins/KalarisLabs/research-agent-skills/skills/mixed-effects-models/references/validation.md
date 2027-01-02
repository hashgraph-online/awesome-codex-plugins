# Validation of the Python fallback

`tests/test_mixed_effects_models.py` reproduces the lme4 vignette's sleepstudy output
(https://cran.r-project.org/web/packages/lme4/vignettes/lmer.pdf, read 2026-12-22):

| Quantity | lme4 vignette | scripts/fit_lmm.py |
|---|---|---|
| Intercept (SE) | 251.41 (6.82) | 251.405 (6.825) |
| Days (SE) | 10.47 (1.55) | 10.467 (1.546) |
| Var Subject intercept / Days / corr | 612.1 / 35.1 / 0.07 | 612.10 / 35.07 / 0.07 |
| Residual variance | 654.9 | 654.94 |

Data: Rdatasets lme4/sleepstudy, stored as tests/fixtures/sleepstudy.csv. Fitted with statsmodels 0.15.0.
