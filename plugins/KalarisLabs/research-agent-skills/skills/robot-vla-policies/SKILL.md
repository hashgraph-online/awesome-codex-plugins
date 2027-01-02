---
name: robot-vla-policies
description: 'Fine-tune, serve and evaluate vision-language-action robot policies: OpenVLA-OFT (LIBERO and ALOHA), openpi (pi0, pi0-fast, pi0.5 on ALOHA, DROID, LIBERO) and NVIDIA Cosmos Policy (LIBERO and RoboCasa evaluation). Use when reproducing a VLA paper result, adapting a policy to a custom robot dataset, converting JAX checkpoints to PyTorch, running headless simulation evaluations, or serving a policy to a robot client. Covers the former fine-tuning-openvla-oft, fine-tuning-serving-openpi and evaluating-cosmos-policy skills. Not for generic RL (use llm-rl-frameworks or stable-baselines3) or classic robot control and simulation (use a simulation skill).'
license: MIT
compatibility: Linux with NVIDIA GPU (large VRAM), CUDA, EGL for headless rendering, Python 3.10+; each framework pins its own stack (use its container or lockfile); downloads checkpoints and datasets (network, tens of GB); real robots need safety review.
metadata:
  version: '1.0'
  category: multimodal-and-emerging
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: robotics, VLA, OpenVLA-OFT, openpi, pi0, Cosmos Policy, LIBERO, RoboCasa, ALOHA
---

# Robot VLA Policies

Simulation success rates do not predict real-robot success. Never move a real robot from this skill without a human safety plan.

## When to use / when not
- Reproducing or adapting a published VLA policy, or evaluating one in LIBERO or RoboCasa.
- Not for generic RL (`llm-rl-frameworks`, `stable-baselines3`) or controller design.

## Which tool
| Situation | Tool | Read |
|---|---|---|
| Fine-tune/evaluate OpenVLA-OFT (continuous action heads, LoRA, FiLM) on LIBERO or ALOHA | OpenVLA-OFT | `references/fine-tuning-openvla-oft.md` (+ `fine-tuning-openvla-oft/libero-workflow.md`, `aloha-workflow.md`, `config-troubleshooting.md`, `paper-and-checkpoints.md`) |
| Fine-tune and serve pi0 / pi0-fast / pi0.5 (JAX or PyTorch), remote client pattern, HPC use | openpi | `references/fine-tuning-serving-openpi.md` (+ `fine-tuning-serving-openpi/config-recipes.md`, `training-debugging.md`, `remote-client-pattern.md`, `checkpoints-and-env-map.md`, `pytorch-gotchas.md`, `for-hpc-cluster-users.md`) |
| Evaluate Cosmos Policy on LIBERO or RoboCasa, headless EGL, latency profiling | Cosmos Policy | `references/evaluating-cosmos-policy.md` (+ `evaluating-cosmos-policy/libero-commands.md`, `robocasa-commands.md`) |

## Intake

| Input | Why | If missing |
|---|---|---|
| Policy and benchmark | Chooses the framework | Ask |
| GPU and VRAM; headless or display | Rendering needs EGL or a display | Run `nvidia-smi`; ask |
| Goal: reproduce, adapt or serve | Different references | Ask |
| Dataset and checkpoint id | Checkpoint hash must be verified | Ask; stop if the id is unknown |

## Rules
- MUST record: framework commit/tag, checkpoint id and hash, simulator version, seeds, number of evaluation episodes. Report success rate with the number of episodes (for example 37/50), not only a percentage.
- NEVER quote benchmark numbers from the references as results of your run; they are `unverified` until you reproduce them.
- MUST run a one-episode smoke test before any long evaluation or training, and give a GPU-hour estimate (labelled estimate) for approval.
- NEVER run a policy on a physical robot; hand over to the user with a safety checklist.
- Do not write config keys or CLI flags from memory; read the reference and the repository's own `--help`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Checkpoint id or hash | the model repository | compare the id with the reference; stop if it differs | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Ask: policy, benchmark, dataset, GPU and VRAM, headless or display, goal (reproduce, adapt, serve).
2. Choose the tool; read its reference and its troubleshooting file.
3. Build the environment from the framework's container or lockfile; confirm GPU and EGL (`nvidia-smi`, the reference's EGL check).
4. Download the checkpoint; verify its hash or id against the reference.
5. Smoke test: 1 episode. Then the planned evaluation or training after approval.
6. Run the gate.

## Verification gate
A script prints per-task success counts with the episode count, seeds, and checkpoint id; the smoke episode completed without simulator errors; if reproducing a paper, the deviation from the paper's reported number is stated (with the paper's number cited from the paper itself, checked, not from memory). Max 2 fix loops, then report. Print per-task counts with `python -c "import json; print(json.load(open('results.json')))"` (your results file) and confirm the checkpoint id with `ls checkpoints/`; the gate fails on any simulator error.

## Output contract
```
policy+checkpoint id | benchmark+suite | seeds | episodes | success k/n per task | deviation vs paper (source) | GPU-hours
status: verified | unverified
Not checked: real-robot transfer, safety
```

## Stop and escalate
| Situation | Action |
|---|---|
| User wants to deploy on a physical robot | Stop; require a human safety plan and operator. |
| Checkpoint or dataset licence unclear | Ask before downloading. |
| Results differ strongly from the paper | Report the difference; check seeds and versions before concluding anything. |

## Worked example
Input: "Reproduce a published VLA result on a simulated benchmark."
1. Intake: policy, benchmark, GPU and headless setup, goal `reproduce`.
2. Build the environment from the framework's container, confirm GPU and EGL, verify the checkpoint id.
3. Smoke-test 1 episode, then run the planned episodes after approval.
Output: per-task success counts with episode count, seeds and checkpoint id, and the deviation from the published number.
Unverified case: "Does it work on my real robot?" Answer: cannot be said from simulation; status `unverified`.

## Known traps
- EGL/headless rendering failures look like policy failures; verify rendering first (observed 2026-12-22).
- JAX and PyTorch checkpoints for openpi are not interchangeable without the conversion step (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| llm-rl-frameworks | RL post-training of language models |
| vision-language-models | you need image labelling or captioning |
| cloud-gpu-orchestration | you need to rent the GPUs |
