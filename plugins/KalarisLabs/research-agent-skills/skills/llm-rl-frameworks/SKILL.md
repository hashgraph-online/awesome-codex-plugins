---
name: llm-rl-frameworks
description: 'Pick and run a multi-GPU or multi-node RL post-training framework for LLMs: verl, OpenRLHF, slime, miles or torchforge. Use when single-node TRL is not enough and you need PPO, GRPO, RLOO or agentic RL with Ray, vLLM, SGLang, Megatron or TorchTitan backends, or when comparing these frameworks. Covers the former verl-rl-training, openrlhf-training, slime-rl-training, miles-rl-training and torchforge-rl-training skills. Not for single-node SFT, DPO, GRPO or SimPO (use fine-tuning-with-trl) or for config-driven SFT (use llm-finetuning-frontends).'
license: MIT
compatibility: Linux, multi-GPU NVIDIA cluster (often Docker, Ray or Slurm); Python 3.10+; each framework pins its own torch/CUDA stack, so use its container or lockfile; heavy compute cost.
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: reinforcement learning, RLHF, GRPO, PPO, verl, OpenRLHF, slime, miles, torchforge
---

# LLM RL Frameworks

Router for five RL post-training stacks. Start with the smallest tool that works; large frameworks cost days of setup and GPU time.

## When to use / when not
- Multi-node or large-model RL post-training with rollout engines, or a framework comparison.
- Not for single-node trainers: use `fine-tuning-with-trl` first (GRPO, PPO, DPO, SimPO there).

## Which framework
| Situation | Framework | Read |
|---|---|---|
| Flexible backends (FSDP/Megatron, vLLM/SGLang), many algorithms, multi-turn tool use, VLM RL | verl | `references/verl-rl-training.md` (+ `verl-rl-training/api-reference.md`, `troubleshooting.md`) |
| Ray + vLLM, PPO/GRPO/RLOO/DPO, hybrid engine, 7B-70B+ | OpenRLHF | `references/openrlhf-training.md` (+ `openrlhf-training/algorithm-comparison.md`, `custom-rewards.md`, `hybrid-engine.md`, `multi-node-training.md`) |
| Megatron-native training with SGLang rollouts, GLM models | slime | `references/slime-rl-training.md` (+ `slime-rl-training/api-reference.md`, `troubleshooting.md`) |
| Slime fork for large MoE, FP8/INT4, train-inference alignment | miles | `references/miles-rl-training.md` (+ `miles-rl-training/api-reference.md`, `troubleshooting.md`) |
| PyTorch-native, clean abstractions, Monarch + TorchTitan | torchforge | `references/torchforge-rl-training.md` (+ `torchforge-rl-training/api-reference.md`, `troubleshooting.md`) |

## Intake

| Input | Why | If missing |
|---|---|---|
| Model and size | Decides if one node suffices | Ask; route to `fine-tuning-with-trl` if one node does |
| Algorithm and reward source | Chooses the framework | Ask |
| Cluster and scheduler | Needed for the launch | Ask |
| Deadline and budget | User approves cost before the real run | Stop and ask |

## Rules
- MUST confirm cluster facts first (GPU model and count, interconnect, scheduler, container runtime) and refuse to start if they are unknown.
- MUST run a 1-step smoke test on the smallest model before any real run, and tell the user the GPU-hours the real run needs (estimate, labelled as an estimate).
- MUST define the reward function and a held-out evaluation before training; log reward and KL, and report held-out results, not training reward alone.
- NEVER cite scale or speed claims in the references (parameter counts tested, "N× faster") as results for the user's setup; they are `unverified` here.
- Framework APIs change quickly; do not write configs from memory. Read the reference, then the framework's own `--help` or example config at the pinned version. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Framework version and image digest | the framework container or lockfile | record from `docker image inspect` or the lockfile | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Ask: model and size, algorithm, reward source, cluster, deadline, budget.
2. If one node suffices, stop and route to `fine-tuning-with-trl`.
3. Pick the framework from the table; read its reference and its troubleshooting file.
4. Use the framework's container or lockfile; record versions and the image digest.
5. Run the smoke test (1-2 steps, tiny model); then the real run only after the user approves the cost.
6. Run the gate.

## Verification gate
The smoke run exits 0, writes a checkpoint, logs a finite reward and KL, and a separate evaluation script scores the checkpoint on a held-out set. For the real run, report held-out score vs the base model on the same set. Max 2 fix loops per failure, then report. After the smoke run, confirm exit status with `echo $?` (must be 0) and the checkpoint with `ls checkpoints/`; the gate fails on NaN reward or KL.

## Output contract
```
framework+version/image | cluster | algorithm | reward definition | steps | held-out score base vs trained | GPU-hours used
status: verified | unverified
Not checked: reward hacking, out-of-distribution behaviour, safety
```

## Stop and escalate
| Situation | Action |
|---|---|
| No multi-GPU cluster available | Stop; route to `fine-tuning-with-trl` on one node. |
| Reward can be gamed or is subjective and untested | Ask for a verifiable reward or a human-check plan. |
| Estimated cost is large or open-ended | State the estimate; ask for approval. |
| Framework error not in troubleshooting file | Show the log; mark cause `[UNVERIFIED]`. |

## Worked example
Input: "Run GRPO on a 7B model across 2 nodes."
1. Intake: model size, algorithm, reward source, cluster, budget; confirm one node does not suffice, otherwise route to `fine-tuning-with-trl`.
2. Use the framework's container, record versions and image digest.
3. Smoke-test 1-2 steps on a tiny model, then request cost approval.
Output: exit status, checkpoint path, finite reward and KL, held-out score vs the base model.
Unverified case: "Will reward keep rising?" Answer: unknown; status `unverified` until the real run is scored.

## Known traps
- These frameworks pin different torch/CUDA/vLLM versions; install each in its own container, not in a shared environment (observed 2026-12-22).
- Training reward rising is not evidence of better task performance; check held-out data (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| fine-tuning-with-trl | one node is enough, or you need DPO/SimPO/SFT |
| llm-serving | you need the rollout/serving engine alone |
| llm-pretraining-at-scale | you are pretraining, not post-training |
