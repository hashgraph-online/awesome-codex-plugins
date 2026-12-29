---
name: modal
description: Run Python and GPU workloads on Modal (serverless cloud) with the Modal SDK. Use when deploying or serving ML models, running GPU training, fine-tuning or batch inference, building web endpoints, scheduling jobs, or fixing Modal errors (cold starts, CUDA OOM, image builds). Covers the former modal-serverless-gpu skill. Not for local-only GPU training (use pytorch-lightning) or renting raw GPU VMs (use cloud-gpu-orchestration when available).
license: Apache-2.0
compatibility: Python 3.10+, `modal` package, Modal account; needs MODAL_TOKEN_ID and MODAL_TOKEN_SECRET (network, paid GPU time)
metadata:
  version: '2.0'
  category: data-science-and-ml
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  openclaw:
    envVars:
    - name: MODAL_TOKEN_ID
      required: true
      description: Modal token id.
    - name: MODAL_TOKEN_SECRET
      required: true
      description: Modal token secret.
  tags: serverless GPU, cloud computing, model deployment, ML inference, modal-serverless-gpu
---

# Modal

Router for Modal. Pick the reference that matches the job, read it, then follow it. Do not write Modal API calls from memory.

## When to use / when not
- Use for any task that runs code on Modal: `modal run`, `modal deploy`, `modal serve`, `@app.function`, `modal.Cls`, Volumes, Secrets, web endpoints, schedules.
- Not for local training (use `pytorch-lightning`), not for managing your own cloud VMs.

## Which reference to read
| Task | Read |
|---|---|
| First app, install, auth | `references/getting-started.md` |
| General SDK: functions, images, volumes, secrets, scaling, scheduling, web endpoints, GPUs | `references/modal-sdk.md`, then the topic file (`functions.md`, `images.md`, `gpu.md`, `volumes.md`, `secrets.md`, `scaling.md`, `scheduled-jobs.md`, `web-endpoints.md`, `resources.md`, `examples.md`, `api_reference.md`) |
| ML workflow on GPUs (inference endpoint, batch, training, cost) | `references/modal-ml-gpu.md` |
| Multi-GPU, batching, advanced patterns | `references/modal-ml-gpu-advanced-usage.md` |
| Errors: OOM, cold start, build failure, timeout | `references/modal-ml-gpu-troubleshooting.md` |

## Rules
- MUST get credentials from the environment (`MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET`) or `modal setup`; never print or hard-code them.
- MUST run a small test (`modal run`, short timeout, cheapest GPU) before a full job; GPU time costs money. Tell the user the GPU type and expected cost class before launching.
- NEVER state the Modal version, GPU list, prices or free-credit amount from memory. Check `references/facts.yaml` (key `modal.latest_version`); if expired, re-check https://pypi.org/pypi/modal/json. If you cannot verify, write `[UNVERIFIED]`.
- NEVER invent decorator arguments. If an argument is not in the reference files, run `python -c "import modal; help(modal.App.function)"` or say it is unverified.

## Procedure
1. Read the matching reference above.
2. Run `modal --version`; if missing, `uv pip install modal`; auth per `references/getting-started.md`.
3. Write the app file; test with `modal run file.py` on the smallest GPU (or none).
4. Serve with `modal serve file.py`; ship with `modal deploy file.py` only when the user asks.
5. Done when `modal run` exits 0 and the output matches what the user asked for.

## Output contract
Report: file written, command run, exit status, GPU type used, and which claims (versions, limits) are `verified` or `unverified`.

## Stop and escalate
| Situation | Action |
|---|---|
| No tokens available | Ask the user to run `modal setup`; do not create accounts. |
| Job would use many GPUs or run for hours | State the cost class and ask for confirmation. |
| Error not covered by troubleshooting reference | Show the error, mark the cause `[UNVERIFIED]`, ask. |

## Related skills
| Skill | Switch when |
|---|---|
| pytorch-lightning | the training loop itself needs structure |
| llm-serving / vllm | serving an LLM at throughput (inside a Modal container) |