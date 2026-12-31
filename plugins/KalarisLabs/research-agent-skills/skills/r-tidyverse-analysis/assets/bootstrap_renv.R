# Bootstrap a project-local R library with renv and write renv.lock.
# Run from the project root:   Rscript assets/bootstrap_renv.R dplyr tidyr readr modelsummary marginaleffects gt
# (or through the bridge:      python scripts/run_r.py assets/bootstrap_renv.R --project . -- dplyr tidyr ...)
# Re-running is safe: packages already in the project library are not reinstalled.

args <- commandArgs(trailingOnly = TRUE)
pkgs <- if (length(args) > 0) args else c("dplyr", "tidyr", "readr", "modelsummary", "marginaleffects", "gt")
repos <- c(CRAN = Sys.getenv("RUN_R_CRAN", "https://cloud.r-project.org"))
options(repos = repos)

if (!requireNamespace("renv", quietly = TRUE)) {
  install.packages("renv")
}

if (!file.exists("renv.lock")) {
  # bare = TRUE: create the project library without scanning or installing anything yet.
  renv::init(bare = TRUE, restart = FALSE)
}
renv::load()

missing <- pkgs[!vapply(pkgs, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing) > 0) {
  renv::install(missing)
}

# type = "all" records every package in the project library, including ones no script uses yet.
renv::snapshot(type = "all", prompt = FALSE)

cat("R version:", as.character(getRversion()), "\n")
cat("renv version:", as.character(packageVersion("renv")), "\n")
for (p in pkgs) cat(sprintf("%s %s\n", p, as.character(packageVersion(p))))
