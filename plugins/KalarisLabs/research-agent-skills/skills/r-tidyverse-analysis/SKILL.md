---
name: r-tidyverse-analysis
description: Run R analyses non-interactively and reproducibly. Detects R/Rscript, bootstraps a project library with renv (renv.lock), runs .R scripts through the run_r.py bridge with a timeout and captures stdout, stderr, exit code and output files as JSON, and gives dplyr/tidyr, modelsummary/gt and marginaleffects idioms that write tables to files. Use when the user wants to run an R script, set up renv, make tidyverse code reproducible, produce regression tables with modelsummary, or when another skill (meta-analysis, mixed-effects-models, bayesian-workflow-stan, causal-inference-panel) needs Rscript. Not for pure Python statistics (use statsmodels or statistical-analysis), Stata, or freezing a whole machine image (use environment-capture).
license: MIT
compatibility: Python 3.11+ standard library for scripts. R (Rscript on PATH or --rscript) for running analyses; renv and CRAN packages install from the network on first bootstrap. No credentials.
metadata:
  version: '1.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-18'
  review-interval-days: '180'
  status: active
  tags: R, Rscript, renv, tidyverse, dplyr, tidyr, modelsummary, marginaleffects, gt, reproducibility
---

# R tidyverse analysis (Rscript + renv runtime)

This skill is the R runtime the other R-based skills call. Its job is narrow: get R code to run
unattended, with pinned packages, and leave every result in a file with provenance. Numbers in a
report come from those files, never from memory or from a console transcript you did not capture.

## When to use / when not

- Use to run any `.R` file non-interactively, bootstrap `renv`, or check an `renv.lock`.
- Use as the execution layer for `meta-analysis`, `mixed-effects-models`, `bayesian-workflow-stan` and
  `causal-inference-panel`; they call `r-tidyverse-analysis/scripts/run_r.py`.
- Not for Python-only statistics: use `statsmodels` or `statistical-analysis`.
- Not for recording OS, GPU and Python environments: use `environment-capture`.
- Not for packaging a paper's full replication archive: use `replication-package` (it calls this skill for R steps).

## Intake

| Input | Why | If missing |
|---|---|---|
| Project root folder | renv activates from `.Rprofile` there; paths are relative to it | Ask; default to the folder holding the script |
| R script or analysis goal | what to run | Stop and ask; do not write an analysis from a vague goal |
| Data file path and column names | the script must check them | Ask; never invent column names |
| Packages needed | bootstrap and lockfile | Safe default: `dplyr tidyr readr modelsummary marginaleffects gt` |
| Time budget | `--timeout` | Safe default 1800 s; ask for jobs expected to run longer, or move to `hpc-slurm` |

## Rules

- MUST run R through `python scripts/run_r.py`, never by pasting code into an interactive session you cannot capture.
- MUST read reported numbers from files listed in the run JSON `outputs`, and cite that JSON (R version, sha256).
- MUST write all outputs under `RUN_R_OUT_DIR` with relative paths; NEVER `setwd()` to an absolute path.
- NEVER call `install.packages()` inside an analysis script; install once with `assets/bootstrap_renv.R`, then `renv::snapshot()`.
- NEVER pass `--vanilla` in an renv project: it skips `.Rprofile`, so the project library is ignored.
- If `run_r.py --check` exits 2, R is not installed. Say so and stop the R route; NEVER simulate R output or write "expected" results.
- Do not state package versions, R release numbers or function arguments from memory; get them from `references/facts.yaml` (and re-check at the source) or from `renv_lock_check.py` output. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Is R installed, which version | local machine | `python scripts/run_r.py --check` | (local, not a fact) |
| Current R release | CRAN banner | https://cran.r-project.org/banner.shtml | `r.latest_release` |
| renv version and snapshot types | CRAN / renv reference | https://cran.r-project.org/package=renv | `renv.cran_version`, `renv.snapshot_types` |
| What renv does not pin | renv vignette, Caveats | https://rstudio.github.io/renv/articles/renv.html | `renv.does_not_pin_r_version` |
| modelsummary / gt output formats | package reference | `?modelsummary`, `?gtsave` | `modelsummary.output_extensions`, `gt.gtsave_extensions` |
| Package versions actually used | the project lockfile | `python scripts/renv_lock_check.py renv.lock --json` | (local) |

## Procedure

Do not stop until step 6 passes or you have reported why it cannot.

1. **Detect R.** Run `python scripts/run_r.py --check`.
   - Exit 0: note `rscript` and `r_version` from the JSON. Done.
   - Exit 2 (`rscript_missing`): tell the user R is missing, give the install hint from `message`, and stop.
2. **Bootstrap renv (first time only).** If `renv.lock` is absent in the project root, run
   `python scripts/run_r.py assets/bootstrap_renv.R --project <root> --timeout 3600 -- dplyr tidyr readr modelsummary marginaleffects gt`.
   Expect exit 0, a new `renv.lock`, `.Rprofile` and `renv/activate.R`. If it exits 1, read `r_errors`
   (usually a missing system library such as libcurl or a compiler) and report it; do not retry more than once.
   If `renv.lock` already exists, run `Rscript -e "renv::restore(prompt = FALSE)"` through a one-line script instead.
3. **Check the lockfile.** Run `python scripts/renv_lock_check.py renv.lock --require <pkgs> --json`.
   Exit 0 = every needed package is locked. Exit 1 = read `findings`; add missing packages with step 2 and re-run.
4. **Write or adapt the script.** Read `references/idioms.md` first. Start from `assets/analysis_template.R`
   when the task is "read a CSV, fit models, write tables". The script must: check that required
   columns exist (`stop()` otherwise), write missingness and sample counts to CSV, set one seed,
   write tables with `modelsummary(output = <file>)`, and save `sessionInfo.txt`.
5. **Run it.** `python scripts/run_r.py analysis.R --project <root> --out-dir outputs --json outputs/run.json -- <args>`.

   | Exit | status | Action |
   |---|---|---|
   | 0 | ok | go to step 6 |
   | 1 | r_error | read `r_errors` and `stderr_file`, fix the script, re-run (max 2 loops) |
   | 1 | timeout | raise `--timeout` once if the user agrees, else move the job to `hpc-slurm` |
   | 2 | bad_input / rscript_missing | fix the path or stop (step 1) |

6. **Check outputs.** Open `outputs/run.json`. Every table or figure the user asked for must appear in
   `outputs` with a sha256. Read numbers from those files (for example `table_models.csv`), not from `stdout_tail`.

## Verification gate

`python scripts/run_r.py <script> --project <root> --json outputs/run.json` exits 0, AND
`python scripts/renv_lock_check.py renv.lock --require <pkgs>` exits 0. At most 2 fix-and-rerun loops;
then report the remaining `r_errors` verbatim.

## Output contract

```markdown
## R run summary
- Script: analysis.R  | Command: <command from run.json>
- R version: 4.x.y (source: run.json r_version)  | renv.lock: present, N packages (renv_lock_check.py)
- Status: ok | r_error | timeout | rscript_missing
- Outputs (from run.json): table_models.csv (sha256 abcd...), average_marginal_effect.csv (...)

## Results
| Quantity | Value | Source file | Status |
|---|---|---|---|
| AME of treat | 0.12 (SE 0.03) | outputs/average_marginal_effect.csv | verified |

## Not checked
- <e.g. model assumptions, system libraries outside renv, R version pinning>
```

Status values: verified (read from a listed output file) | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| `run_r.py --check` exits 2 and the user expects numbers | Stop; report R is missing; offer the Python route via `statistical-analysis` only if the user agrees |
| `renv::restore()` fails to compile a package (missing system library, wrong compiler) | Report the package and error line; point to `environment-capture` (Docker) rather than editing renv.lock by hand |
| Lockfile R version differs in major.minor from the installed R | Report both versions; ask before restoring (packages may not build) |
| Script needs more than the timeout or memory of this machine | Move to `hpc-slurm`; do not raise the timeout repeatedly |
| Data contain direct identifiers | Stop; route to `deidentification-anonymization` before analysis output is shared |

## Worked example

Input: "Run my `analysis.R` on `data/trial.csv` (outcome `y`, treatment `treat`, covariate `age`) and give me the adjusted effect."

1. `python scripts/run_r.py --check` gives exit 0 and `"r_version": "4.6.2"`.
2. `renv.lock` exists; `renv_lock_check.py renv.lock --require dplyr,modelsummary,marginaleffects` exits 0.
3. `python scripts/run_r.py assets/analysis_template.R --project . --json outputs/run.json -- data/trial.csv y treat age`
   exits 0; `outputs` lists `table_models.csv`, `average_marginal_effect.csv`, `sample_flow.csv`.
4. Report the AME row from `average_marginal_effect.csv`, the n from `sample_flow.csv`, each with its file and status `verified`.

Cannot-do case: the same request on a machine where `--check` exits 2. Correct output: "R/Rscript is not
installed here (run_r.py status `rscript_missing`). No results were computed. Install R, then re-run step 1."
Status of every requested number: `missing`.

## Known traps

- `Rscript --vanilla` ignores `.Rprofile`, so renv silently does not activate and the user library is used (observed 2026-12-18).
- R writes `Rscript --version` to stderr, not stdout; `run_r.py` reads both (observed 2026-12-18).
- On Windows, killing `Rscript.exe` alone can leave the child `Rterm`/`R` process running; `run_r.py` kills the whole tree with `taskkill /T` (observed 2026-12-18).
- `print(ggplot)` in Rscript writes `Rplots.pdf` to the working directory; use `ggsave()` (observed 2026-12-18).
- renv records the R version but does not install it; a lockfile from R 4.6 restored on 4.4 may fail to build (`renv.does_not_pin_r_version`, verified 2026-12-18).
- R from a Linux package manager (e.g. `apt install r-base`) has a site library only root can write, and Rscript cannot answer `install.packages()`'s "use a personal library?" question, so installing renv failed; `assets/bootstrap_renv.R` now creates `R_LIBS_USER` in that case (observed 2027-01-02, Ubuntu, R 4.5.2).
- On Linux, `gt` needs `fs`, which builds against libuv: without its headers (`libuv1-dev` on Debian/Ubuntu) the bootstrap stops with `ERROR: configuration failed for package 'fs'` (`uv.h: No such file or directory`) (observed 2027-01-02).

## Related skills

| Skill | Switch when |
|---|---|
| `environment-capture` | you need OS, GPU, Docker or conda pins beyond R packages |
| `replication-package` | assembling a journal replication archive with a master script |
| `hpc-slurm` | the R job needs a cluster, arrays or more than a few hours |
| `meta-analysis`, `mixed-effects-models`, `bayesian-workflow-stan`, `causal-inference-panel` | the analysis method itself is the question; they call this skill to run R |
| `statistical-analysis` | the user wants Python instead of R |
