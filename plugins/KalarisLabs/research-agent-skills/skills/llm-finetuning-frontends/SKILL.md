---
name: llm-finetuning-frontends
description: 'Config-driven LLM fine-tuning front-ends: Unsloth (fast low-memory LoRA/QLoRA), Axolotl (YAML configs, DPO/KTO/ORPO/GRPO, multi-GPU), LLaMA-Factory (WebUI and CLI, 100+ models) and LitGPT (clean single-file implementations). Use when setting up a LoRA or QLoRA fine-tune of an open-weight model, choosing between Unsloth, Axolotl, LLaMA-Factory and LitGPT, or debugging such a run. Covers the former axolotl, llama-factory, unsloth and implementing-llms-litgpt skills. Not for TRL-based trainers (use fine-tuning-with-trl), large RL (use llm-rl-frameworks) or pretraining (use llm-pretraining-at-scale).'
license: MIT
compatibility: Linux or WSL with NVIDIA GPU; Python 3.10+; pin the front-end version per references/facts.yaml; downloads model weights and datasets (network, disk); GPU time costs money.
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: fine-tuning, LoRA, QLoRA, Unsloth, Axolotl, LLaMA-Factory, LitGPT
---

# LLM Fine-tuning Front-ends

Four wrappers over the same PEFT/TRL-style stack. Pick one, run a tiny smoke fine-tune first, and judge by held-out evaluation.

## When to use / when not
- Adapting an open-weight LLM to a dataset with LoRA/QLoRA or full fine-tuning through a config or UI.
- Not for programmatic TRL use (`fine-tuning-with-trl`), RL at scale (`llm-rl-frameworks`), or compressing a finished model (`llm-compression`).

## Which tool
| Situation | Tool | Read |
|---|---|---|
| One GPU, want less memory and faster LoRA/QLoRA | Unsloth | `references/unsloth.md` (+ `unsloth/llms-txt.md`, `llms-full.md`) |
| YAML-configured runs, preference tuning (DPO/KTO/ORPO/GRPO), multi-GPU, dataset formats | Axolotl | `references/axolotl.md` (+ `axolotl/dataset-formats.md`, `api.md`, `index.md`) |
| No-code WebUI, many model families, quantized QLoRA | LLaMA-Factory | `references/llama-factory.md` (+ `llama-factory/getting_started.md`, `advanced.md`) |
| Readable single-file model code, pretrained architectures, education | LitGPT | `references/implementing-llms-litgpt.md` (+ `implementing-llms-litgpt/training-recipes.md`, `custom-models.md`, `supported-models.md`, `distributed-training.md`) |

Default: Unsloth on a single GPU; Axolotl for multi-GPU or preference tuning.

## Intake

| Input | Why | If missing |
|---|---|---|
| Base model and licence | Fine-tunes may be restricted | Ask |
| Dataset: format, size, licence | Must be converted and validated | Stop and ask if the licence is unclear |
| GPU and VRAM | Decides LoRA/QLoRA and batch size | Run `nvidia-smi` |
| Eval metric and held-out data | Needed for the before/after gate | Ask; do not invent |

## Rules
- MUST define the evaluation first (held-out set and metric, or task prompts) and score the base model before training.
- MUST check the license of the base model and the dataset; do not train on data the user cannot use.
- MUST NOT use patient/participant data or private text on a hosted notebook without consent.
- Config keys change by version: check `references/facts.yaml` for current versions (verified 2026-12-22) and the tool's `--help` or schema before writing a config. Do not quote speed or memory claims from the references as measured. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed trainer version and config keys | the installed package | `<tool> --help` and the version command in the reference | - |
| axolotl: latest | https://pypi.org/pypi/axolotl/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_finetuning_frontends.axolotl.latest` |
| llamafactory: latest | https://pypi.org/pypi/llamafactory/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_finetuning_frontends.llamafactory.latest` |
| unsloth: latest | https://pypi.org/pypi/unsloth/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_finetuning_frontends.unsloth.latest` |
| litgpt: latest | https://pypi.org/pypi/litgpt/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_finetuning_frontends.litgpt.latest` |

## Procedure
1. Ask: base model, task, dataset (format, size, license), GPU and VRAM, eval metric.
2. Choose the tool; read its reference and `references/facts.yaml`.
3. Install pinned in a fresh venv (`uv venv; uv pip install <pkg>`); confirm the version.
4. Convert the dataset to the tool's format; validate 20 rows by eye.
5. Smoke run: 10-20 steps on a tiny subset; confirm loss is finite and a checkpoint is written.
6. Full run only after user approval of GPU hours; then run the gate.

## Verification gate
Score base model and fine-tuned model with the same eval script on the same held-out data; report both. Also confirm the saved adapter reloads and generates for 3 prompts. Max 2 fix loops (learning rate, rank, data format), then report. Reload the adapter and generate for 3 prompts with `python -c "from transformers import pipeline; print(pipeline('text-generation', model='OUT_DIR')('test'))"`; the gate fails if the held-out metric is below the base model's.

## Output contract
```
status per claim: verified | unverified | missing
tool+version | base model | method (LoRA/QLoRA/full) | data (n, license) | steps/epochs | base vs tuned held-out metric | GPU-hours | adapter path
Not checked: safety regression, out-of-domain behaviour
```

## Stop and escalate
| Situation | Action |
|---|---|
| License of model or data unclear | Stop; ask. |
| Tuned model is not better on held-out data | Report it; do not present training loss as success. |
| OOM after 2 fixes | Report; suggest smaller rank/sequence length or a bigger GPU. |
| Needs more than one node | Route to `llm-rl-frameworks` / `llm-pretraining-at-scale` as appropriate and ask. |

## Worked example
Input: "LoRA-tune an 8B model on 5k instruction pairs on a 24 GB card."
1. Intake: base model and licence, dataset format and licence, GPU from `nvidia-smi`, eval metric.
2. Convert the data to the tool's format and read 20 rows.
3. Smoke run of 10-20 steps, then the full run after the user approves GPU hours.
Output: base vs fine-tuned score on the same held-out data, adapter reload check, versions.
Unverified case: "Will it beat GPT-class models?" Answer: not measured; status `unverified`.

## Known traps
- Data-format mismatches (chat template vs plain text) silently degrade results; inspect samples after templating (observed 2026-12-22).
- Reference examples target older versions; verify keys against the installed version (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| fine-tuning-with-trl | you want TRL's SFT/DPO/PPO/GRPO API directly |
| llm-compression | quantizing the tuned model afterwards |
| llm-serving | serving the tuned model |
