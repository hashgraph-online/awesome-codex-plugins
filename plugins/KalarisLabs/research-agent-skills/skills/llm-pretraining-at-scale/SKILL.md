---
name: llm-pretraining-at-scale
description: 'Large-scale LLM pretraining with Megatron-Core (tensor, pipeline, sequence, context and expert parallelism, FP8, MoE) or torchtitan (PyTorch-native 4D parallelism with FSDP2, TP, PP, CP, Float8, distributed checkpointing). Use when planning or launching multi-node pretraining, choosing TP/PP/DP/CP sizes, or choosing between Megatron-Core and torchtitan. Covers the former training-llms-megatron and distributed-llm-pretraining-torchtitan skills. Not for fine-tuning (use llm-finetuning-frontends or fine-tuning-with-trl) or single-node scaling libraries (use deepspeed, fsdp2 or accelerate).'
license: MIT
compatibility: Multi-GPU NVIDIA cluster (typically Slurm or containers), Python 3.10+, NVIDIA-specific stack for Megatron; pin versions per references/facts.yaml; extremely high compute cost.
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: pretraining, Megatron-Core, torchtitan, 4D parallelism, FSDP2, FP8, MoE
---

# LLM Pretraining at Scale

Pretraining is rarely the right tool for a research question. Confirm that fine-tuning cannot do the job before spending cluster time.

## When to use / when not
- Training a language model from scratch or continued pretraining across many GPUs.
- Not for fine-tuning, and not for small-scale scaling (`deepspeed`, `fsdp2`, `accelerate`).

## Which tool
| Situation | Tool | Read |
|---|---|---|
| NVIDIA stack, very large models, MoE, FP8 on H100, mature parallelism recipes | Megatron-Core | `references/training-llms-megatron.md` (+ `training-llms-megatron/parallelism-guide.md`, `training-recipes.md`, `production-examples.md`, `benchmarks.md`) |
| PyTorch-native stack, Llama-style or custom models, 8 to many GPUs, compile and Float8 | torchtitan | `references/distributed-llm-pretraining-torchtitan.md` (+ `distributed-llm-pretraining-torchtitan/fsdp.md`, `float8.md`, `checkpoint.md`, `custom-models.md`) |

## Intake

| Input | Why | If missing |
|---|---|---|
| Model size and token budget | Sets the parallelism arithmetic | Stop and ask |
| Cluster: GPU model, count, interconnect, scheduler | Layout must divide the GPU count | Stop and ask |
| Data location and licence | Pretraining data must be usable | Stop and ask |
| Deadline and GPU-hour budget | Approval for the full run | Stop and ask; no launch without it |

## Rules
- MUST first state the token budget, model size, cluster (GPU model, count, interconnect) and wall-clock limit; refuse to proceed with any unknown.
- MUST compute the parallelism layout with arithmetic (TP × PP × DP × CP = number of GPUs; each factor must divide model dimensions per the reference) and show it before launching.
- MUST smoke-test on 1 node for a few steps, check loss decreases and throughput is stable, and report an estimate of total GPU-hours (labelled estimate) for approval.
- NEVER quote throughput/MFU numbers from the references as results; measure.
- Versions per `references/facts.yaml` (verified 2026-12-22); flags change often, so check `--help` for the installed version. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Launcher flags for the installed version | the installed tool | `<launcher> --help` per the reference | - |
| megatron core: latest | https://pypi.org/pypi/megatron-core/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_pretraining_at_scale.megatron_core.latest` |
| torchtitan: latest | https://pypi.org/pypi/torchtitan/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_pretraining_at_scale.torchtitan.latest` |

## Procedure
1. Ask: model, tokens, data location and license, cluster, scheduler, deadline, budget.
2. Choose the tool; read its reference fully.
3. Compute the parallelism layout; write it down with the arithmetic.
4. Build the environment from the tool's container or lockfile; record image digest.
5. Smoke run on one node; then request approval for the full run.
6. Monitor: loss, grad norm, tokens/s; checkpoint and resume test once.
7. Run the gate.

## Verification gate
A resume-from-checkpoint test succeeds (loss continues from the saved step within noise), and loss on a held-out shard decreases over the smoke run. Max 2 fix loops per failure, then report. Check the resume with `ls checkpoints/` (a new step directory exists) and compare the last logged loss before and after the restart; the gate fails if loss jumps by more than run-to-run noise.

## Output contract
```
status per claim: verified | unverified | missing
tool+version/image | cluster | layout (TP,PP,DP,CP) with arithmetic | tokens planned vs done | measured tokens/s | GPU-hours | resume test pass/fail
Not checked: downstream benchmark quality, data contamination
```

## Stop and escalate
| Situation | Action |
|---|---|
| No cluster or budget approval | Stop; propose fine-tuning or a smaller model. |
| Training data license unclear | Stop; ask. |
| Loss spikes or NaNs | Stop the run; report logs; do not resume blindly. |

## Worked example
Input: "Pretrain a 1B model on 100B tokens on our 16-GPU cluster."
1. Intake: model size, token budget, GPU model and interconnect, scheduler, deadline, GPU-hour budget.
2. Show the layout arithmetic, for example TP 1 x PP 1 x DP 16 = 16 GPUs, and the dimensions each factor divides.
3. Smoke-run on one node, confirm loss falls and throughput is stable, then ask for approval with an estimated GPU-hour total labelled `estimate`.
Output: layout, container digest, smoke-run throughput measured here, resume test result.
Unverified case: "Will this reach 50% MFU?" Answer: unknown until measured on this cluster; status `unverified`.

## Known traps
- Checkpoint formats differ between the two stacks; conversion needs its own validation (observed 2026-12-22).
- Layouts that look valid on paper can fail on memory; the smoke test is the check (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| llm-finetuning-frontends | adapting an existing model is enough |
| llm-rl-frameworks | post-training with RL |
| cloud-gpu-orchestration | you need to rent the GPUs |
