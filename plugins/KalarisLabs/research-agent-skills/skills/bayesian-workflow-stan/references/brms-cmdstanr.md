# brms and cmdstanr (R)

Template, not run in CI (R and CmdStan absent). Verify argument names in the package help for the installed version
(`brms.cran_version` in facts.yaml) before use.

```r
library(brms)
fit <- brm(y ~ x + (1 | g), data = d, family = gaussian(), chains = 4, backend = "cmdstanr",
           seed = 1, file = "fit_brms")
```
For the gate, write sampler CSVs (cmdstanr `fit$save_output_files(dir = "out")` is a cmdstanr method; confirm in its reference) and run
`python scripts/diagnostics_gate.py out/*.csv`. Run R through the `r-tidyverse-analysis` skill's `run_r.py`.
