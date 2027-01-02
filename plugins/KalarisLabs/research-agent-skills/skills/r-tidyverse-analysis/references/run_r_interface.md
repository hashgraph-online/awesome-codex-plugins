# `run_r.py` interface contract (schema `run_r/1`)

Other skills call this script by path: `r-tidyverse-analysis/scripts/run_r.py`. Keep this contract
stable. Any change to a field name, exit code or default is a breaking change: bump the schema to
`run_r/2` and update every caller.

## Command line

```text
python run_r.py --check [--rscript PATH] [--json FILE]
python run_r.py SCRIPT.R [--project DIR] [--out-dir DIR] [--log-dir DIR] [--timeout SEC]
                [--rscript PATH] [--vanilla] [--json FILE] [-- R_ARG ...]
```

| Option | Default | Meaning |
|---|---|---|
| `SCRIPT.R` | required unless `--check` | R file to run with `Rscript` |
| `--project` | folder of the script | working directory; `renv` activates from `.Rprofile` here |
| `--out-dir` | `<project>/outputs` | exported to R as `RUN_R_OUT_DIR`; files changed here are listed in `outputs` |
| `--log-dir` | `<out-dir>/logs` | receives `<stem>.stdout.txt` and `<stem>.stderr.txt` |
| `--timeout` | `1800` seconds | the whole process tree (Rscript + R) is killed after this |
| `--rscript` | `$RSCRIPT`, then `PATH`, then standard install folders | an explicit path never falls back to another R |
| `--vanilla` | off | passes `--vanilla`; this skips `.Rprofile`, so **renv does not activate** |
| `--json` | none | also write the result JSON to this file (always printed to stdout) |
| `-- ARGS` | none | passed to R; read them with `commandArgs(trailingOnly = TRUE)` |

## Exit codes

| Code | `status` values | Meaning |
|---|---|---|
| 0 | `ok` | Rscript exited 0 (or `--check` found Rscript) |
| 1 | `r_error`, `timeout` | the R script failed or was killed; outputs may be partial |
| 2 | `rscript_missing`, `bad_input` | no Rscript, or missing script/project; nothing ran |

## Result JSON fields

| Field | Type | Notes |
|---|---|---|
| `schema` | string | `"run_r/1"` |
| `ok` | bool | true only for exit 0 |
| `status` | string | see table above |
| `message` | string | human-readable summary, includes the install hint when R is missing |
| `rscript`, `r_version` | string or null | `r_version` parsed from `Rscript --version` |
| `script`, `cwd`, `command`, `args` | strings / lists | absolute paths; `command` is the exact argv |
| `exit_code` | int or null | Rscript return code |
| `timed_out`, `duration_s`, `started_utc` | bool, float, ISO 8601 UTC | |
| `stdout_file`, `stderr_file` | path | full logs; `stdout_tail`/`stderr_tail` hold the last 40 lines |
| `r_errors` | list | stderr lines starting with `Error` or `Execution halted` (max 20), then, only when R exited non-zero, stdout lines starting with `ERROR:` (package build failures, max 5) |
| `renv` | object | `lockfile`, `activate_script`, `vanilla_skips_renv` |
| `outputs` | list | `{path, bytes, sha256}` for files created or modified under `--out-dir`, relative paths |

## How callers should use it

1. Run `python <skills>/r-tidyverse-analysis/scripts/run_r.py --check`. Exit 2 means R is not
   installed: stop the R route and tell the user, do not simulate R output.
2. Run the script with `--json <out-dir>/run.json`.
3. Read numbers only from files listed in `outputs` (CSV, Markdown tables). Never copy numbers
   from `stdout_tail` into a report when a file exists.
4. Cite `run.json` (R version, sha256 of each output) as the provenance of every reported number.
