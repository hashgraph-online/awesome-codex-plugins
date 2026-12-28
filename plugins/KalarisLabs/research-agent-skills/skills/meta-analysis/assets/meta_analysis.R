# Random-effects meta-analysis template (metafor). Run via the r-tidyverse-analysis skill:
#   python <r-tidyverse-analysis>/scripts/run_r.py meta_analysis.R --json
# Edit only the CONFIG block. Writes meta_results.json next to the input file.

suppressPackageStartupMessages({
  library(metafor)
  library(jsonlite)
})

# ---- CONFIG ---------------------------------------------------------------
input_csv   <- "es.csv"        # columns: study, yi, vi (+ moderators, + es_id for multilevel)
moderators  <- character(0)    # e.g. c("dose", "design")
multilevel  <- FALSE           # TRUE when studies contribute several effect sizes
small_k_test <- "knha"         # Knapp-Hartung CIs; set "z" only to match a protocol that says so
# ---------------------------------------------------------------------------

dat <- read.csv(input_csv)
stopifnot(all(c("yi", "vi") %in% names(dat)), all(dat$vi > 0))
form <- if (length(moderators)) as.formula(paste("~", paste(moderators, collapse = " + "))) else ~ 1

if (multilevel) {
  if (!"es_id" %in% names(dat)) dat$es_id <- seq_len(nrow(dat))
  res <- rma.mv(yi, vi, mods = form, random = ~ 1 | study/es_id, data = dat, method = "REML")
  rob <- robust(res, cluster = dat$study, clubSandwich = TRUE)
  out <- list(model = "rma.mv three-level", sigma2 = res$sigma2, coef = coef(rob), se = rob$se,
              pval = rob$pval, ci_lb = rob$ci.lb, ci_ub = rob$ci.ub, k = res$k,
              n_studies = length(unique(dat$study)))
} else {
  res <- rma(yi, vi, mods = form, data = dat, method = "REML", test = small_k_test)
  pr <- if (length(moderators)) NULL else predict(res)
  out <- list(model = "rma.uni REML", k = res$k, tau2 = res$tau2, se_tau2 = res$se.tau2,
              I2 = res$I2, H2 = res$H2, QE = res$QE, QEp = res$QEp, QM = res$QM, QMp = res$QMp,
              coef = coef(res), se = res$se, pval = res$pval, ci_lb = res$ci.lb, ci_ub = res$ci.ub,
              pred = if (is.null(pr)) NULL else unclass(pr)[c("pred", "ci.lb", "ci.ub", "pi.lb", "pi.ub")])
  if (!length(moderators) && res$k >= 10) {
    out$egger_lm <- unclass(regtest(res, model = "lm"))[c("zval", "pval", "dfs", "est", "ci.lb", "ci.ub")]
  }
  png(sub("\\.csv$", "_forest.png", input_csv), width = 1600, height = 200 + 60 * res$k, res = 200)
  forest(res); invisible(dev.off())
  png(sub("\\.csv$", "_funnel.png", input_csv), width = 1200, height = 1000, res = 200)
  funnel(res); invisible(dev.off())
}
out$metafor_version <- as.character(packageVersion("metafor"))
write_json(out, sub("\\.csv$", "_meta_results.json", input_csv), auto_unbox = TRUE, digits = 10)
