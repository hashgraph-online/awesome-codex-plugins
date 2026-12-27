---
name: environment-capture
description: Record the computational environment of a research project (OS, CPU, RAM, GPU/driver/CUDA, Python and packages, tool versions, git commit, lockfiles) into a JSON record plus a Markdown table, and check that the project environment is actually pinned (uv.lock, requirements ==, renv.lock, Docker digests, flake.lock). Use when the user says "record my environment", "what hardware did I run this on", "pin my dependencies", "make this reproducible", asks for the compute or software section of a methods or README, or runs capture_env.py or check_lockfiles.py. Not for running R code (use r-tidyverse-analysis), cluster job scripts (use hpc-slurm), or the full journal replication archive (use replication-package).
license: MIT
compatibility: Python 3.11+ standard library only. Reads nvidia-smi, nvcc, git, uv, conda, docker, Rscript if present; each is optional. No network, no credentials.
metadata:
  version: '1.0'
  category: reproducibility-and-research-software
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: reproducibility, environment, lockfile, uv, renv, docker, CUDA, GPU, hardware, provenance
---

# Environment capture and lockfile check

Two scripts, one job: say exactly what the work ran on, and prove the dependencies are pinned.
The record is written by a script from the real machine. You never describe hardware or versions from memory.

## When to use / when not

- Use before a paper or archive is released, to produce the "computational environment" paragraph or table.
- Use when a reviewer or data editor asks for software versions, hardware, or run time.
- Use to audit a repo for floating dependencies before tagging a release.
- Not for executing R analyses: use `r-tidyverse-analysis` (it owns Rscript and renv restore).
- Not for scheduler scripts or job accounting: use `hpc-slurm`.
- Not for the README, master script and data statements: use `replication-package` (it calls this skill).

## Intake

| Input | Why | If missing |
|---|---|---|
| Project folder | git commit and lockfile detection | Safe default: current folder; say so |
| Machine to describe | the record describes the machine the script runs on | Ask: is this the machine that produced the results? If not, stop; a record from another machine is not evidence |
| Is a GPU expected? | decides `--expect-gpu` | Ask for GPU jobs; default no |
| Share publicly? | hostname stays off by default | Never add `--include-hostname` unless asked |

## Rules

- MUST create the record with `scripts/capture_env.py` on the machine that ran the analysis. NEVER type OS, CPU, RAM, GPU, driver, CUDA or package versions yourself.
- MUST report the `git.dirty` flag. If true, say "results were not produced from a clean commit" in the output.
- NEVER describe an unpinned dependency as reproducible. Take the verdict from `check_lockfiles.py`.
- NEVER paste the environment variables of the user's machine. The script keeps a short allowlist; do not widen it.
- Driver CUDA version (from `nvidia-smi`) and toolkit version (`nvcc`) are different things. Report both labels as the JSON gives them.
- Do not state current versions of tools, drivers, or package-manager behaviour from memory; use `references/facts.yaml` and re-check at the source. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| This machine's hardware and versions | local machine | `python scripts/capture_env.py --json -` | (local) |
| uv writes a cross-platform `uv.lock` | uv docs | https://docs.astral.sh/uv/concepts/projects/layout/ | `uv.lockfile` |
| `uv run --locked` fails on a stale lock | uv docs | https://docs.astral.sh/uv/concepts/projects/sync/ | `uv.locked_flag` |
| `pylock.toml` is a final standard | PEP 751 | https://peps.python.org/pep-0751/ | `pep751.status` |
| Docker digest pinning | Docker docs | https://docs.docker.com/build/building/best-practices/ | `docker.digest_pin` |

## Procedure

Do not stop until step 5 passes or you have reported why it cannot.

1. **Capture.** Run
   `python scripts/capture_env.py --project <root> --json env/environment.json --md env/environment.md`.
   Add `--probe-torch` if the project uses PyTorch; add `--expect-gpu` if the results needed a GPU.
   Expect `wrote env/environment.json` and exit 0. Exit 1 = a GPU was expected but not seen: report it, do not hide it.
   Exit 2 = bad path: fix and re-run.
2. **Read the record.** Open `env/environment.json`. Note `gpu.available`, `python.version`, `git.commit`, `git.dirty`, `lockfiles`.
3. **Check pinning.** Run `python scripts/check_lockfiles.py <root> --json`.

   | Exit | Meaning | Action |
   |---|---|---|
   | 0 | no errors (warnings allowed) | go to step 4 |
   | 1 | at least one `error` finding | fix per `message` (for example `uv lock`, `renv::snapshot()`, add `@sha256:` digest), re-run; max 2 loops |
   | 2 | folder missing | fix the path |

   Read `references/pinning.md` before editing any lockfile or Dockerfile.
4. **Write the paragraph.** Copy values from `env/environment.md`; do not rephrase numbers. Name the lockfile that pins packages.
5. **Gate.** Run both verification commands below.

## Verification gate

`python scripts/capture_env.py --project <root> --json env/environment.json` exits 0 AND
`python scripts/check_lockfiles.py <root>` exits 0. At most 2 fix-and-rerun loops; then report the remaining findings verbatim.

## Output contract

```markdown
## Environment
- Record: env/environment.json (captured <captured_utc>, schema capture_env/1)
- OS / CPU / RAM: <from record>   | GPU: <name, memory, driver, CUDA or "none detected">
- Python <version>; lockfile: <uv.lock | renv.lock | ...>; git <commit> (clean | DIRTY)

## Pinning check (check_lockfiles.py)
| File | Finding | Level | Status |
|---|---|---|---|
| requirements.txt:3 | pandas>=2.0 not pinned | error | missing (fix needed) |

## Not checked
- <system libraries, BIOS/firmware, other machines used, container contents, unlisted lockfile types>
```

Status values: verified (script output) | unverified | missing | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Results were produced on a different machine than the one you are on | Stop; ask the user to run the script there, or label every hardware line `unverified` |
| `git.dirty` is true | Report it; ask the user to commit or state the uncommitted changes before any release claim |
| GPU was used but `gpu.available` is false | Report the mismatch; check `nvidia-smi` access (containers need the NVIDIA runtime); do not write GPU specs from memory |
| `check_lockfiles.py` reports no environment spec at all | Stop the "reproducible" claim; offer `uv lock` / `renv::init()` and ask before creating files |
| Project mixes Python, R and Docker | Run the check once for the root; list each ecosystem's lockfile separately in the output |

## Worked example

Input: "Document the environment for the repo in `~/proj` before I submit; I trained on this box with one A100."

1. `python scripts/capture_env.py --project ~/proj --json env/environment.json --md env/environment.md --expect-gpu --probe-torch` exits 0.
2. Record shows `gpu.gpus[0].name = "NVIDIA A100-SXM4-80GB"`, `python.version = "3.13.1"`, `git.dirty = true`.
3. `check_lockfiles.py ~/proj --json` exits 1: `requirements.txt:3 unpinned`.
4. Fix the pin, re-run: exit 0. Report with the dirty-commit warning and the "Not checked" list.

Cannot-do case: "Also list the cluster node specs where the 2024 runs happened" when run on a laptop. Correct output:
"This machine is not the one used. No record exists for that cluster; hardware status `missing`. Run `capture_env.py` on a node of that cluster, or give me its output."

## Known traps

- Newer NVIDIA drivers print `KMD Version` and `CUDA UMD Version` instead of `Driver Version` and `CUDA Version`; the parser handles both (observed 2026-12-22).
- `nvcc` release is the toolkit; `nvidia-smi` CUDA is the maximum the driver supports. They often differ (observed 2026-12-22).
- A tag-only Docker `FROM` is mutable; only `@sha256:` pins the image (`docker.digest_pin`, verified 2026-12-22).
- A `uv.lock` older than `pyproject.toml` is only a warning here; confirm with `uv run --locked` (`uv.locked_flag`, verified 2026-12-22).
- Windows memory is read via `GlobalMemoryStatusEx`; on a VM it reports the VM's RAM, not the host's (observed 2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| `r-tidyverse-analysis` | you need to run R or restore renv |
| `hpc-slurm` | the job runs on a cluster and needs job-level resource accounting |
| `replication-package` | assembling the full archive; it embeds this record |
| `reproducibility-statement` | writing the journal's availability and checklist statements |
