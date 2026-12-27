# Mixed-model template (lme4 + lmerTest + emmeans). Run through the r-tidyverse-analysis skill:
#   python <r-tidyverse-analysis>/scripts/run_r.py mixed_model.R --json
# Edit only CONFIG. NOT executed in CI (R is not installed there): treat as a template, verify the first run.
suppressPackageStartupMessages({ library(lme4); library(lmerTest); library(emmeans); library(jsonlite) })
# ---- CONFIG ----------------------------------------------------------------
input_csv <- "data.csv"
fixed     <- "Reaction ~ Days"
random    <- "(Days | Subject)"      # start from the design-justified maximal structure, simplify only per the skill
ddf       <- "Kenward-Roger"         # or "Satterthwaite"; see references/facts.yaml lmertest.ddf_options
# ----------------------------------------------------------------------------
d <- read.csv(input_csv)
m <- lmer(as.formula(paste(fixed, "+", random)), data = d, REML = TRUE)
s <- summary(m, ddf = ddf)
res <- list(
  singular = isSingular(m),
  fixed = as.data.frame(coef(s)),
  varcorr = as.data.frame(VarCorr(m)),
  n_obs = nobs(m), n_groups = as.list(ngrps(m))
)
write(toJSON(res, auto_unbox = TRUE, digits = 8, force = TRUE), "mixed_results.json")
cat(toJSON(res, auto_unbox = TRUE, digits = 8, force = TRUE))
if (isSingular(m)) quit(status = 1)
