# GLMMs, df methods and contrasts (R)

| Task | R call (check argument names in the package help before use) |
|---|---|
| Binary outcome | `lme4::glmer(y ~ x + (1 | g), family = binomial, data = d)` or `glmmTMB::glmmTMB(..., family = binomial)` |
| Count outcome | `glmmTMB(..., family = poisson)`; check overdispersion; consider `nbinom2` |
| p-values for LMM | load `lmerTest` before `lmer`; `summary(m, ddf = "Kenward-Roger")` (options in `facts.yaml` `lmertest.ddf_options`) |
| Marginal means and contrasts | `emmeans::emmeans(m, ~ cond)` then `pairs(..., adjust = "holm")`; always name the adjustment |

These calls are templates: R is not installed in CI, so they are not executed by the tests. Verify the first run's output and
`isSingular(m)`. GLMM p-values are Wald or LRT based; df methods apply to Gaussian LMMs.
