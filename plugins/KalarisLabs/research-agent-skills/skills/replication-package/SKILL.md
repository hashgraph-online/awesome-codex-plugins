---
name: replication-package
description: Assemble and audit a journal replication package, meaning a README that follows the Social Science Data Editors template (data availability and provenance, dataset list, computational requirements, instructions, list of tables and programs), a single master script, a license, and a clean-copy rerun that compares regenerated outputs with the paper's. rerun_check.py audits the structure and does the rerun. Use when the user says "replication package", "replication archive", "data editor", "AEA data and code", "make my code reproducible for the journal", "README for the replication files", or "will this rerun on a clean machine". Not for the journal's checklist statements (use reproducibility-statement), depositing files to a repository (use dataset-deposit), or capturing hardware and package versions (use environment-capture).
license: MIT
compatibility: Python 3.11+ standard library for rerun_check.py. The package's own software (R, Stata, Python, Julia, MATLAB) is needed only for the rerun and is run by the user's command, not installed by this skill. No network, no credentials.
metadata:
  version: '1.0'
  category: reproducibility-and-research-software
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: replication package, README, data editor, reproducibility, master script, data availability, AEA, social science
---

# Replication package

A replication package is a folder a stranger can run on a clean machine to get the paper's numbers.
The README guides them; a script rerun proves it. Both are checked by `scripts/rerun_check.py`, not by reading.

## When to use / when not

- Use to build or fix the README, master script, folder layout and license of a replication archive.
- Use to prove a package reruns in a clean copy and matches the paper's reported outputs.
- Use when a journal data editor returned the package with comments.
- Not for the venue's availability statements and checklists: use `reproducibility-statement`.
- Not for uploading to Zenodo/OSF/Dataverse or minting a DOI: use `dataset-deposit`.
- Not for recording software and hardware versions: use `environment-capture` (this skill embeds its output).
- R steps run through `r-tidyverse-analysis`; cluster steps through `hpc-slurm`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Target journal and its current replication policy | policies differ by journal and change | Ask; fetch the journal's data-editor page and quote it; otherwise `[UNVERIFIED: journal policy]` and use the template defaults |
| Package folder (code, data, outputs) | what is audited | Ask; stop if there is no code |
| Mapping of each paper table/figure to program and output file | the "List of tables and programs" | Ask; never infer a mapping from file names alone |
| Data access: which data are public, restricted, or proprietary | the data availability section | Ask per dataset; never assume public |
| Reference outputs the paper reports | the rerun comparison | Ask for them (CSV preferred); if none, the rerun can only show that it runs, say so |
| Rerun command and time budget | `--run` and `--timeout` | Ask; the command must be the single master command in the README |

## Rules

- MUST audit with `python scripts/rerun_check.py`; do not claim a package "reruns" unless the script's rerun exited 0 with a reference comparison.
- MUST get table/figure-to-program mappings from the user or from the code's own output statements; NEVER guess them.
- NEVER write data-rights, license, access cost or confidentiality statements for the user's datasets. Ask, and mark `[UNVERIFIED: ask authors]` until answered.
- NEVER ship restricted or proprietary data. List how to obtain it and where to place it.
- Before using `--run` on a package from an unknown source, ask the user to confirm: it executes the package's code.
- Do not state a journal's current replication rules, README format requirement or deposit venue from memory; get them from the journal's page and `references/facts.yaml`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| README template sections | Social Science Data Editors template | https://social-science-data-editors.github.io/template_README/ | `template.sections` |
| Which template release is current | template repository releases | https://github.com/social-science-data-editors/template_README/releases | `template.releases` |
| What the computational section must give | template README | same repo, `README.md` | `template.computational_elements` |
| Template license (reuse of its text) | template README | same repo | `template.license` |
| The target journal's own requirements | the journal's data-editor page | user-supplied URL, quote the sentence | (journal-specific; not stored) |

## Procedure

Do not stop until step 7 passes or you have reported why it cannot.

1. **Fix the layout.** Read `references/layout.md`. Expect `README.md`, `LICENSE`, `code/` with one master script
   (`main.*`, `master.*`, `run_all.*`, `run.*` or `Makefile`), `data/`, `output/`, and `env/` for the environment record.
2. **Capture the environment.** Run the `environment-capture` procedure and save `env/environment.md`.
   Run its `check_lockfiles.py`; packages must be pinned before the README can promise a rerun.
3. **Write the README.** Copy `assets/README_skeleton.md` to `README.md` and fill every `<...>` from intake and
   `env/environment.md`. Wall-clock time comes from step 6 (write `TBD` until then, never an estimate).
4. **Make the master script.** One command from the package root runs preparation then analysis, with a fixed seed
   written in the README's "Controlled Randomness". Paths are relative; no `setwd` to an absolute path.
5. **Static audit.** Run `python scripts/rerun_check.py <pkg> --json audit.json`.

   | Exit | Meaning | Action |
   |---|---|---|
   | 0 | README sections, license, master script and every listed file present | go to step 6 |
   | 1 | `findings` with level `error` | fix each (`missing-section`, `listed-file-missing`, `no-license`, `no-master-script`); re-run; max 2 loops |
   | 2 | bad path | fix |

6. **Clean-copy rerun.** Put the paper's reference outputs in a folder `ref/` (same relative paths as in the package).
   Run `python scripts/rerun_check.py <pkg> --run "<master command>" --timeout <s> --expected-dir ref/ --tol 1e-6 --json rerun.json`.
   Read `rerun.comparisons`: `identical` and `within_tolerance` pass; `different`, `missing` fail. A failure is a finding to report, not something to hide by loosening `--tol`. Record `rerun.seconds` as the wall-clock time and put it in the README.
7. **Report.** Fill the output contract below from `audit.json` and `rerun.json`.

## Verification gate

`python scripts/rerun_check.py <pkg> --run "<master command>" --expected-dir ref/` exits 0. At most 2
fix-and-rerun loops; then report each remaining finding verbatim. If no reference outputs exist, the gate is
the static audit plus a rerun with exit 0, and the report says "outputs not compared".

## Output contract

```markdown
## Replication package audit
- Package: <path> | README: README.md | Template: SSDE (release checked: <v>, source: facts.yaml)
- Static audit (audit.json): ok | N errors: <codes>
- Rerun (rerun.json): status <ok|command_failed|timeout|cannot_start|no_reference_files>, <seconds> s

## Output comparison
| Output file | Result | Status |
|---|---|---|
| output/table1.csv | within_tolerance (tol 1e-6) | verified |

## Data access
| Dataset | Provided | Access route | Status |
|---|---|---|---|
| data/in.csv | yes | authors collected | unverified (ask authors: rights) |

## Not checked
- <journal-specific rules not fetched, restricted data not available for rerun, other OS, long-running steps>
```

Status values: verified (script output) | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Part of the data is confidential or licensed and cannot be in the package | Stop writing availability text; ask for the data-use terms and the access procedure; give the README an "access route" row marked unverified |
| Rerun differs from the paper's numbers | Report `different` files; do not edit expected outputs or raise `--tol`; ask the authors whether the paper or the code is stale |
| Rerun needs more than the timeout, a licensed tool or a cluster | Report `timeout`/`cannot_start`; switch to `hpc-slurm` or ask for a licence-holder to run it; mark rerun not-applicable |
| Code has manual steps (copy files, click in a GUI) | List each in "Instructions to Replicators" as a manual step and flag it; the template asks to avoid them |
| Journal's policy page cannot be fetched | `[UNVERIFIED: journal policy]`; continue with the template structure only |

## Worked example

Input: "Check my package `pkg/` for the journal: master is `python code/main.py`, Table 1 is `output/table1.csv`, reference in `ref/`."

1. `python scripts/rerun_check.py pkg/ --json audit.json` exits 1: `missing-section: computational requirements`, `no-license`.
2. Add the section from `env/environment.md` and a LICENSE; re-run: exit 0.
3. `python scripts/rerun_check.py pkg/ --run "python code/main.py" --expected-dir ref/ --tol 1e-6 --json rerun.json` exits 0; `table1.csv` is `within_tolerance`; `seconds` 41.2.
4. Report the table above and put "about 41 s on the machine in env/environment.md" in the README.

Cannot-do case: "Confirm this will pass the AEA data editor's check" with no policy page and no reference outputs. Correct output:
"I can show the package runs (rerun exit 0) but outputs were not compared, and I did not fetch the data editor's current rules: `[UNVERIFIED: journal policy]`. I cannot promise it will pass."

## Known traps

- The template's default branch is `development`; the site shows a release candidate that is newer than tag v1.1 (`template.releases`, verified 2026-12-22).
- The template README is CC-BY-NC; copy structure, write your own text (`template.license`, verified 2026-12-22).
- On Windows `--run` is split without a POSIX shell: quote the interpreter path, and do not use `&&`, pipes or redirects; wrap them in the master script (observed 2026-12-22).
- A rerun in a temp copy cannot see files outside the package: absolute paths in code fail there, which is the point (observed 2026-12-22).
- Numeric CSV comparison uses one tolerance for relative and absolute difference; compare estimates, not timestamps (observed 2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| `environment-capture` | recording hardware/software and pinning dependencies |
| `r-tidyverse-analysis` | the master script drives R |
| `hpc-slurm` | the rerun must run on a cluster |
| `dataset-deposit` | the package is ready to deposit and needs metadata and a DOI |
| `reproducibility-statement` | writing the journal's availability statements and checklists |
