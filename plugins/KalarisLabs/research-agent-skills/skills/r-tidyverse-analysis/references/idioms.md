# R idioms for non-interactive analysis scripts

Read this before writing or editing an `.R` file in step 4 of the procedure. Every idiom here writes
its result to a file under `Sys.getenv("RUN_R_OUT_DIR")`. Check argument names in the installed
package's help (`?modelsummary`) when in doubt; package versions are in `facts.yaml`.

## Script skeleton

```r
suppressPackageStartupMessages({ library(dplyr); library(tidyr); library(readr) })
args <- commandArgs(trailingOnly = TRUE)          # arguments after `--` in run_r.py
out_dir <- Sys.getenv("RUN_R_OUT_DIR", "outputs")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
set.seed(20261218)                                # one seed, set once, reported in the README
# ... work ...
writeLines(capture.output(sessionInfo()), file.path(out_dir, "sessionInfo.txt"))
```

- Use `stop("message")` for a fatal problem. Rscript then exits non-zero and `run_r.py` reports `r_error`.
- Use relative paths from the project root. Never `setwd("C:/Users/...")`.
- Never call `install.packages()` inside an analysis script. Install once with `assets/bootstrap_renv.R`.

## dplyr / tidyr

| Task | Idiom |
|---|---|
| Keep columns | `select(df, id, starts_with("score_"))` |
| Filter rows, logging the count | `n0 <- nrow(df); df <- filter(df, age >= 18); message(n0 - nrow(df), " rows dropped")` |
| New or changed columns | `mutate(df, bmi = weight / height^2, group = factor(group))` |
| Grouped summary | `df |> group_by(arm) |> summarise(n = n(), mean_y = mean(y, na.rm = TRUE), .groups = "drop")` |
| Same summary for many columns | `summarise(df, across(c(x1, x2), list(mean = ~ mean(.x, na.rm = TRUE), sd = ~ sd(.x, na.rm = TRUE))))` |
| Wide to long | `pivot_longer(df, cols = starts_with("wave_"), names_to = "wave", values_to = "score")` |
| Long to wide | `pivot_wider(df, names_from = wave, values_from = score)` |
| Join and check cardinality | `left_join(a, b, by = "id", relationship = "many-to-one")` (errors if `b` has duplicate ids) |
| Drop incomplete cases on named columns | `drop_na(df, all_of(c("y", "x")))` |
| Recode | `case_when(score < 10 ~ "low", score < 20 ~ "mid", .default = "high")` |

Traps: `na.rm` defaults to `FALSE`, so a single `NA` makes `mean()` return `NA`. `group_by()` stays
active after `mutate()`; end with `ungroup()` or `.groups = "drop"`. `left_join()` without
`relationship =` silently duplicates rows on many-to-many keys.

## Models, tables and marginal effects

```r
library(modelsummary); library(marginaleffects)
m1 <- lm(y ~ treat, data = d)
m2 <- lm(y ~ treat + age + sex, data = d)
modelsummary(list("(1)" = m1, "(2)" = m2), output = file.path(out_dir, "table2.md"))
modelsummary(list("(1)" = m1, "(2)" = m2), output = file.path(out_dir, "table2.csv"))
datasummary_skim(d, output = file.path(out_dir, "table1_skim.md"))
ame <- avg_slopes(m2, variables = "treat")            # average marginal effect
write_csv(as.data.frame(ame), file.path(out_dir, "ame_treat.csv"))
cmp <- avg_comparisons(m2, variables = "treat")        # contrast between levels
pred <- avg_predictions(m2, by = "sex")
```

- `modelsummary(output = <file>)` picks the format from the extension; the allowed extensions are in
  `facts.yaml` (`modelsummary.output_extensions`).
- For robust or clustered standard errors use the `vcov` argument (`vcov = "HC3"` or
  `vcov = ~ cluster_id`) and say which in the table note. Do not mix robust and classical SEs in one table.
- For a logit/probit, report `avg_slopes()` (probability scale) next to the odds ratios; never call a
  log-odds coefficient a "percentage point" effect.

## gt tables

```r
library(gt)
tab <- gt(summary_df) |> fmt_number(columns = where(is.numeric), decimals = 2) |>
  tab_header(title = "Table 1. Sample characteristics")
gtsave(tab, file.path(out_dir, "table1.html"))
```

`gtsave()` file types are listed in `facts.yaml` (`gt.gtsave_extensions`); `.docx` and `.rtf` work
without extra tools, PNG/PDF need a headless browser and may fail on servers.

## Plots

```r
library(ggplot2)
p <- ggplot(d, aes(x, y)) + geom_point(alpha = 0.5) + geom_smooth(method = "lm")
ggsave(file.path(out_dir, "fig1.png"), p, width = 6, height = 4, dpi = 300)
```

Never rely on a plot window: in `Rscript` there is none, and a bare `print(p)` writes `Rplots.pdf`
into the working directory instead.
