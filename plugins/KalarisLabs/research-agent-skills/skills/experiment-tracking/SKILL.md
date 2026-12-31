---
name: experiment-tracking
description: Log metrics, hyperparameters, artifacts and sweeps for ML training runs with Weights & Biases (wandb), MLflow, TensorBoard or SwanLab. Use when instrumenting a training script, comparing runs, running hyperparameter sweeps, versioning model artifacts, or choosing between W&B, MLflow, TensorBoard and SwanLab for a lab. Covers the former weights-and-biases, mlflow, tensorboard and experiment-tracking-swanlab skills. Not for statistical analysis of results (use statistical-power or exploratory-data-analysis) or for pipeline orchestration.
license: MIT
compatibility: Python 3.10+ and the chosen tracker package (pin per reference); W&B and hosted SwanLab need an account and network; MLflow, TensorBoard and local SwanLab can run offline.
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: experiment tracking, Weights & Biases, wandb, MLflow, TensorBoard, SwanLab, sweeps, artifacts
---

# Experiment Tracking

Router for four trackers. Choose one, read its reference, instrument the training script, and prove a run was logged.

## When to use / when not
- Adding logging to a training or evaluation script, comparing runs, sweeps, artifacts or a model registry.
- Not for statistics on the logged results (`statistical-power`), not for general LLM tracing (`llm-observability`).

## Which tool
| Need | Tool | Read |
|---|---|---|
| Hosted dashboards, team sharing, built-in sweeps and artifact lineage | Weights & Biases | `references/weights-and-biases.md` (+ `weights-and-biases/sweeps.md`, `artifacts.md`, `integrations.md`) |
| Self-hosted or offline, model registry and serving, autologging for sklearn/XGBoost | MLflow | `references/mlflow.md` (+ `mlflow/tracking.md`, `autologging.md`, `model-registry.md`, `deployment.md`) |
| Local curves only, no account, profiler traces, embedding projector | TensorBoard | `references/tensorboard.md` (+ `tensorboard/profiling.md`, `visualization.md`) |
| Open-source, cloud or local or self-hosted, media logging | SwanLab | `references/experiment-tracking-swanlab.md` (+ `experiment-tracking-swanlab/integrations.md`) |
| User has no preference and data is sensitive or offline | TensorBoard or MLflow local | read both references' install sections |

## Intake

| Input | Why | If missing |
|---|---|---|
| Offline or hosted tracking | Run data may contain paths or identifiers | Stop and ask before any hosted service |
| Solo or team; sweeps or registry needed | Chooses the tracker | Ask |
| Training script and entry point | Where logging is added | Ask for the path |
| Seed, package versions, git commit | Logged with each run for reproduction | Collect with `git rev-parse HEAD` and `uv pip freeze` |

## Rules
- MUST ask where data may be stored; never send run data, configs or code to a hosted service without the user's agreement (configs can contain paths, keys, patient or participant identifiers).
- MUST NOT log secrets, API keys or raw personal data; log config values by an allow-list.
- MUST log the random seed, package versions and git commit with each run so it can be reproduced.
- Do not write tracker API calls from memory; read the reference and check with `python -c "import <pkg>; help(<pkg>.<fn>)"`. Pricing and quotas in the references are unverified; say so. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed tracker API | the installed package | `python -c "import <pkg>; print(<pkg>.__version__)"` | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Ask: offline or hosted, team or solo, need sweeps or registry.
2. Pick one tracker from the table; read its reference.
3. Install pinned (`uv pip install <pkg>`) and confirm `python -c "import <pkg>; print(<pkg>.__version__)"`.
4. Add the minimal logging (init, config, per-step metrics, final artifact) to the script; do not rewrite the training loop.
5. Run a 1-minute smoke run (few steps, offline mode if available).
6. Run the gate.

## Verification gate
After the smoke run, the run must be visible: the local log folder exists and is non-empty (`runs/`, `mlruns/`, `swanlog/` or `wandb/`), and the tool's listing or UI shows the run with the config and at least 2 metric points. Max 2 fix loops, then report. Check the folder with `ls runs mlruns swanlog wandb` (whichever the tool writes) and open the run; the gate fails if fewer than 2 metric points are logged.

## Output contract
```
status per claim: verified | unverified | missing
tracker+version | where data is stored (local path or service) | run id/path | logged: config, metrics, artifacts, seed, commit | gate result
Not checked: sweep behaviour at scale, access control on the dashboard
```

## Stop and escalate
| Situation | Action |
|---|---|
| Data may include patient or participant information | Use a local tracker; ask before any hosted option. |
| No credentials for a hosted tracker | Ask the user to log in; do not create accounts or paste keys. |
| Team already uses another tracker | Use that one. |

## Worked example
Input: "Add logging to my training script so I can compare runs."
1. Intake: offline only, solo, no sweeps; entry point `train.py`.
2. Pick the offline tracker from the table, install it pinned, add init, config, per-step metrics and a final artifact.
3. Run a 1-minute smoke run and open the run.
Output: tracker and version, run folder, config logged with seed and git commit, metric points seen (n).
Unverified case: "Is the hosted plan free for our team?" Answer: pricing in the references is `unverified`; check the vendor page.

## Known traps
- `mlflow ui` and `tensorboard --logdir` read the log folder they are pointed at; a wrong path shows an empty dashboard rather than an error (observed 2026-12-22).
- Auto-logging can capture more than intended (parameters, environment); review what was logged (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| llm-observability | tracing LLM calls and prompts rather than training runs |
| pytorch-lightning | the loop uses Lightning loggers |
| environment-capture | you need full environment reproducibility, not just run logs |
