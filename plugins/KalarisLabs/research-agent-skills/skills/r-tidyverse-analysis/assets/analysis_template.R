# Non-interactive analysis template: read -> tidy -> model -> tables -> files.
# Run with:  python scripts/run_r.py assets/analysis_template.R --project . -- data/input.csv outcome treatment
# Every output goes to RUN_R_OUT_DIR (set by run_r.py); nothing is printed only to the console.

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(readr)
  library(modelsummary)
  library(marginaleffects)
})

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 3) stop("usage: analysis_template.R <csv> <outcome> <predictor> [covariates...]")
input <- args[[1]]
outcome <- args[[2]]
predictor <- args[[3]]
covariates <- if (length(args) > 3) args[4:length(args)] else character(0)
out_dir <- Sys.getenv("RUN_R_OUT_DIR", "outputs")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
set.seed(20261218)  # record the seed in the README / methods

raw <- read_csv(input, show_col_types = FALSE)
needed <- c(outcome, predictor, covariates)
absent <- setdiff(needed, names(raw))
if (length(absent) > 0) stop("columns not in data: ", paste(absent, collapse = ", "))

# Report missingness before dropping anything; the count goes into the output, not just the console.
miss <- raw |>
  summarise(across(all_of(needed), ~ sum(is.na(.x)))) |>
  pivot_longer(everything(), names_to = "variable", values_to = "n_missing")
write_csv(miss, file.path(out_dir, "missingness.csv"))

analytic <- raw |> drop_na(all_of(needed))
write_csv(tibble(n_raw = nrow(raw), n_analytic = nrow(analytic)), file.path(out_dir, "sample_flow.csv"))

rhs1 <- predictor
rhs2 <- paste(c(predictor, covariates), collapse = " + ")
m1 <- lm(reformulate(rhs1, outcome), data = analytic)
m2 <- lm(reformulate(rhs2, outcome), data = analytic)
models <- list("Unadjusted" = m1, "Adjusted" = m2)

# Supported output extensions are listed in ?modelsummary (output argument).
modelsummary(models, output = file.path(out_dir, "table_models.md"), stars = FALSE)
modelsummary(models, output = file.path(out_dir, "table_models.csv"))

ame <- avg_slopes(m2, variables = predictor)
write_csv(as.data.frame(ame), file.path(out_dir, "average_marginal_effect.csv"))

writeLines(capture.output(sessionInfo()), file.path(out_dir, "sessionInfo.txt"))
cat("done:", nrow(analytic), "rows analysed\n")
