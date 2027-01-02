---
name: hpc-slurm
description: Write, validate and debug Slurm batch jobs for research computing. make_sbatch.py generates an sbatch script and checks it against the partition limits the user supplies; parse_sacct.py turns sacct output into a failure and efficiency report (TIMEOUT, OUT_OF_MEMORY, memory and time actually used). Use when the user says "sbatch", "slurm", "submit to the cluster", "array job", "my job was killed", "sacct", "squeue", "how much memory did it use", or needs GPU or long-running jobs on a university HPC. Not for recording hardware and package versions (use environment-capture), cloud GPU rental (use modal), or running R locally (use r-tidyverse-analysis).
license: MIT
compatibility: Python 3.11+ standard library for scripts; no Slurm needed to generate or parse. Submitting (sbatch) and reading accounting (sacct) happen on the user's cluster login node. No network or credentials.
metadata:
  version: '1.0'
  category: reproducibility-and-research-software
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: slurm, sbatch, sacct, HPC, cluster, GPU, array job, job accounting, reproducibility
---

# HPC with Slurm: generate, validate, debug

Slurm syntax is stable; cluster policy is not. Partition names, time and memory caps, GPU type strings,
accounts and QOS are local. This skill writes the script with a tool and checks it against limits the user
gives you. It never supplies those limits itself.

## When to use / when not

- Use to turn "run this on the cluster" into a validated `sbatch` script, including array jobs.
- Use to explain why a job died, from `sacct` output, and to right-size the next request.
- Use to report cpu-hours and peak memory for a methods or compute-budget section.
- Not for recording OS, GPU and package versions of the node: use `environment-capture` (run it inside the job).
- Not for serverless or rented GPUs: use `modal`.
- Not for the whole replication archive: use `replication-package`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Partition name | `#SBATCH --partition` | Ask. Never guess; names are site-specific |
| That partition's limits (time, cpus, memory, GPUs, nodes, array size) | validation | Ask the user to paste the cluster docs or `scontrol show partition <name>`. If they cannot, use `--allow-unchecked` and mark limits UNVERIFIED |
| Command to run, with seed and paths | the job body | Ask; do not invent a command |
| Resources: time, cpus, memory, GPUs | request | Ask; for a first run propose a small test job, not a guess at the full job |
| Account / QOS / GPU type string / modules | site-specific flags | Ask; omit the flag if the user does not use it |

## Rules

- MUST generate scripts with `python scripts/make_sbatch.py`; MUST read job outcomes with `python scripts/parse_sacct.py`. Do not hand-write `#SBATCH` lines or read numbers off `sacct` by eye.
- NEVER state a partition's time, memory, CPU or GPU limit from memory or "typical clusters". Limits come from the user's file or the cluster docs, or the result is `[UNVERIFIED: limits not supplied]`.
- NEVER submit, cancel or modify jobs yourself unless the user is on the cluster and asks. Print the `sbatch job.sbatch` command and stop.
- NEVER raise a request past a reported limit to make a job fit; report the finding and ask.
- NEVER delete checkpoints or logs when resubmitting.
- Do not state Slurm option behaviour or state codes from memory; use `references/facts.yaml` and re-check at the source. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Partition limits | cluster docs or `scontrol show partition <name>` | user supplies; write into limits JSON (see `references/limits_example.json`) | (site policy, not a fact here) |
| sacct needs a header and `-P` output | Slurm docs | https://slurm.schedmd.com/sacct.html | `slurm.sacct.parsable2`, `slurm.sacct.noheader` |
| Meaning of TIMEOUT / OUT_OF_MEMORY | Slurm docs | same page | `slurm.state.timeout`, `slurm.state.out_of_memory` |
| `--mem=0`, `#SBATCH --time` | sbatch docs | https://slurm.schedmd.com/sbatch.html | `slurm.sbatch.mem_all`, `slurm.sbatch.time_directive` |

## Procedure

Do not stop until step 6 passes or you have reported why it cannot.

1. **Collect intake.** Fill the table above. Missing partition or command = ask; do not continue.
2. **Write the limits file.** Create `limits.json` with the partition key and only the limits the user gave
   (keys `max_time`, `max_cpus_per_task`, `max_mem`, `max_gpus`, `max_nodes`, `max_array_size`). Omitted keys are not checked and will be listed as not checked in the output.
3. **Generate.** Read `references/patterns.md` first for arrays and checkpointing. Run
   `python scripts/make_sbatch.py --name <n> --partition <p> --time HH:MM:SS --cpus <c> --mem <M> [--gpus N --gpu-type <t>] [--array 1-20%5] --command "<cmd>" --limits limits.json --out job.sbatch --json job_check.json`.

   | Exit | Meaning | Action |
   |---|---|---|
   | 0 | script written, within limits | go to step 4 |
   | 1 | request exceeds a limit (`findings`) | report each finding; ask the user to reduce, split the job, or confirm the limit; max 2 loops |
   | 2 | bad input, partition not in limits file, or no limits | fix input; do not add limits you do not have |

4. **Add reproducibility to the job body.** The command should log the environment record
   (the `capture_env.py` script of the `environment-capture` skill) and use a fixed seed; for arrays derive seed from `$SLURM_ARRAY_TASK_ID`.
5. **Hand off.** Print `sbatch job.sbatch`. The user runs it on the cluster and later runs
   `sacct -j <id> -P -o JobID,JobName,Partition,State,ExitCode,ElapsedRaw,Timelimit,ReqMem,AllocCPUS,MaxRSS > acct.txt`.
6. **Diagnose.** Run `python scripts/parse_sacct.py acct.txt --json acct_summary.json`.

   | State in report | Action |
   |---|---|
   | COMPLETED | report cpu-hours and `mem_used_fraction`; suggest smaller memory only if under 25% |
   | TIMEOUT | add checkpoint/resume, or request more time within the limit; re-run step 3 |
   | OUT_OF_MEMORY | request more than `max_rss_mb`, within the limit; re-run step 3 |
   | FAILED | read the `.err` log and ExitCode; fix the command, not the resources |
   | CANCELLED / NODE_FAIL / PREEMPTED | follow `advice`; resubmit unchanged first |

## Verification gate

`python scripts/make_sbatch.py ... --limits limits.json` exits 0 before handing over a script, and
`python scripts/parse_sacct.py acct.txt` exits 0 (all COMPLETED) before claiming the jobs finished.
At most 2 fix-and-rerun loops, then report the remaining findings verbatim.

## Output contract

```markdown
## Job request
- Script: job.sbatch | Partition: <p> | limits_checked: true|false (limits from: <user file/doc>)
- Findings: none | <key requested > limit>

## Outcome (from parse_sacct.py, file acct_summary.json)
| Job | State | Elapsed / limit | Peak mem / requested | Status |
|---|---|---|---|---|
| 100 | COMPLETED | 3600 s / 7200 s | 2000 MB / 32768 MB | verified |

- Total cpu-hours: <n> (verified)

## Not checked
- <limits not supplied, GPU utilisation, I/O, queue wait, jobs outside the sacct window>
```

Status values: verified (script output) | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| User cannot give partition limits | Offer `--allow-unchecked`; label the script and every limit claim UNVERIFIED; suggest asking cluster support |
| Request exceeds a limit and splitting changes the science (e.g. one long chain) | Stop; ask whether to add checkpointing or use a longer partition/QOS |
| `OUT_OF_MEMORY` repeats after a raise | Stop raising; profile on a small input, or ask about a high-memory node |
| Job needs patient or confidential data on shared scratch | Stop; confirm the data-use agreement allows the cluster before writing any script |
| User asks you to submit or cancel jobs from here | Decline unless they are on the login node and confirm; provide the command |

## Worked example

Input: "Run `python train.py 1` (the argument is the seed) on partition `gpu` (limits: 48:00:00, 16 CPUs, 128G, 4 GPUs), 12 hours, 8 CPUs, 32G, 1 A100 (site writes it `a100`)."

1. `limits.json` = `{"gpu": {"max_time": "48:00:00", "max_cpus_per_task": 16, "max_mem": "128G", "max_gpus": 4}}`.
2. `python scripts/make_sbatch.py --name train --partition gpu --time 12:00:00 --cpus 8 --mem 32G --gpus 1 --gpu-type a100 --command "python train.py 1" --limits limits.json --out job.sbatch` exits 0.
3. Hand over `sbatch job.sbatch`. After the run, `parse_sacct.py acct.txt` reports COMPLETED, 3600 s of 43200 s, peak 2000 MB of 32768 MB; suggest 8G next time.

Cannot-do case: "Use the biggest partition and ask for the maximum it allows" with no limits given. Correct output:
"I do not know your partition's limits and will not guess them. Paste its limits from the cluster docs or `scontrol show partition <name>`. Until then any limit claim is `[UNVERIFIED: limits not supplied]`."

## Known traps

- `sacct` without `-P` pads columns and breaks parsing; `--noheader` removes the header the parser needs (`slurm.sacct.noheader`, verified 2026-12-22).
- MaxRSS appears on job step rows (`123.batch`), not the parent row; the parser folds steps into the parent (observed 2026-12-22).
- `ReqMem` ends in `n` (per node) or `c` (per CPU); a per-CPU value must be multiplied by AllocCPUS, which the parser does (observed 2026-12-22).
- A state such as `CANCELLED by 1000` has trailing text; only the first word is the state (observed 2026-12-22).
- `--mem=0` means all memory on the node and may be refused or exclusive on some sites (`slurm.sbatch.mem_all`, verified 2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| `environment-capture` | recording node hardware, CUDA and package versions inside the job |
| `r-tidyverse-analysis` | the job body is an R script |
| `replication-package` | the cluster run is part of a journal replication archive |
| `modal` | the user wants serverless GPUs, not a university cluster |
