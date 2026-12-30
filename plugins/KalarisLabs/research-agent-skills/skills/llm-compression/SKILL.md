---
name: llm-compression
description: Post-training compression of LLMs so they fit and run on smaller GPUs, using bitsandbytes (8-bit/NF4, QLoRA), GPTQ, AWQ, HQQ quantization or Wanda/SparseGPT pruning. Use when a model does not fit in GPU memory, when choosing a quantization method, quantizing your own checkpoint, or pruning a model, and always with an eval-before/after check. Covers the former quantizing-models-bitsandbytes, gptq, awq-quantization, hqq-quantization and model-pruning skills. Not for GGUF/llama.cpp files (use llama-cpp) or for serving (use llm-serving).
license: MIT
compatibility: Linux with NVIDIA GPU (most methods); Python 3.10+; pin packages per references/facts.yaml; downloads model weights (network, disk).
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: quantization, bitsandbytes, GPTQ, AWQ, HQQ, pruning, Wanda, SparseGPT, QLoRA, model compression
---

# LLM Compression

Router for five compression methods. Pick one with the table, read its reference, compress, and prove quality with the before/after gate.

## When to use / when not
- A model is too big for the GPU, or inference must be cheaper, and some accuracy loss is acceptable.
- Not for GGUF (`llama-cpp`), serving (`llm-serving`), or training from scratch.

## Which method
| Situation | Method | Read |
|---|---|---|
| Quickest path, no calibration data, on-the-fly 8-bit/4-bit load, or QLoRA fine-tuning | bitsandbytes | `references/quantizing-models-bitsandbytes.md` (+ `quantizing-models-bitsandbytes/qlora-training.md`, `memory-optimization.md`, `quantization-formats.md`) |
| No calibration data, fast quantize, 4/3/2-bit | HQQ | `references/hqq-quantization.md` (+ `hqq-quantization/advanced-usage.md`, `troubleshooting.md`) |
| 4-bit with calibration, deploy via vLLM or Transformers | GPTQ | `references/gptq.md` (+ `gptq/calibration.md`, `integration.md`, `troubleshooting.md`) |
| 4-bit activation-aware, instruction-tuned or multimodal models | AWQ | `references/awq-quantization.md` (+ `awq-quantization/advanced-usage.md`, `troubleshooting.md`) |
| Remove weights (sparsity) without retraining | Wanda / SparseGPT pruning | `references/model-pruning.md` (+ `model-pruning/wanda.md`, `production-deployment.md`) |

Default when the user has no preference: bitsandbytes for a first fit-in-memory test, then GPTQ or AWQ if a deployable 4-bit checkpoint is needed.

## Intake

| Input | Why | If missing |
|---|---|---|
| Model id and licence | Derivatives may be restricted | Ask |
| GPU and VRAM | Decides which kernels and bit-widths work | Run `nvidia-smi`; stop if unsupported |
| Task, metric and accepted metric drop | Defines the before/after gate | Ask; do not invent a tolerance |
| Calibration data allowed? (source, privacy) | GPTQ and AWQ need it | Ask; default to a no-calibration method |

## Rules
- MUST evaluate before and after on the user's own task or a stated benchmark (same prompts, same decoding settings), and report both numbers. Do not claim "minimal accuracy loss" from a reference.
- MUST check package maintenance before installing: read `references/facts.yaml` and re-check at the PyPI link. As verified 2026-12-22, `auto-gptq` last released 2024-03-01 while `gptqmodel` is current; `autoawq` last released 2025-05-11. Say which package you used and its version.
- NEVER quote speedups, memory-saving percentages or leaderboard awards from the references as measured results; label them `unverified` or measure (`nvidia-smi`, tokens/s).
- Do not write method APIs from memory; read the reference and run `python -c "import <pkg>; help(<pkg>)"` when unsure. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed package version and maintenance status | PyPI and `references/facts.yaml` | `uv pip index versions <pkg>` | - |
| auto gptq: latest release | https://pypi.org/pypi/auto-gptq/json | re-open the source; recorded value `0.7.1, uploaded 2024-03-01` (verified 2026-12-22) | `compression.auto_gptq.latest_release` |
| gptqmodel: latest release | https://pypi.org/pypi/gptqmodel/json | re-open the source; recorded value `7.15.0, uploaded 2026-12-16` (verified 2026-12-22) | `compression.gptqmodel.latest_release` |
| autoawq: latest release | https://pypi.org/pypi/autoawq/json | re-open the source; recorded value `0.2.9, uploaded 2025-05-11` (verified 2026-12-22) | `compression.autoawq.latest_release` |
| llmcompressor: latest release | https://pypi.org/pypi/llmcompressor/json | re-open the source; recorded value `0.16.0, uploaded 2026-12-17` (verified 2026-12-22) | `compression.llmcompressor.latest_release` |

## Procedure
1. Ask: model id, GPU and VRAM, task and metric, whether calibration data is allowed, target (fit, speed, deploy format).
2. Pick the method; read its reference and `references/facts.yaml`.
3. Run the baseline evaluation on the unquantized (or largest fitting) model and save the numbers.
4. Compress with the reference's script; save to a new folder, never over the original.
5. Re-run the same evaluation; run the gate.

## Verification gate
Run: the same eval script on baseline and compressed model, then print both metrics, peak GPU memory (`torch.cuda.max_memory_allocated()`) and file size (`du -sh`). Pass only if the metric drop is within the tolerance the user stated (ask for one if none; do not invent it). Max 2 tuning loops (group size, bits, calibration set), then report.

## Output contract
```
method+package version | baseline metric | compressed metric | delta | peak memory before/after | size before/after | calibration data used (source)
status: verified | unverified
Not checked: long-context behaviour, safety behaviour, other tasks
```

## Stop and escalate
| Situation | Action |
|---|---|
| No GPU or unsupported GPU for the kernel | Stop; ask for hardware or use `llama-cpp`. |
| Calibration data would contain private text | Ask; use public data or skip calibration methods. |
| Metric drop exceeds tolerance after 2 loops | Report numbers; recommend a larger bit-width. |
| Model license forbids redistribution of derivatives | Do not upload the compressed model. |

## Worked example
Input: "Fit a 13B model on a 24 GB card." Baseline eval on a small subset, load 4-bit with bitsandbytes, re-evaluate, report memory and delta.
Unverified case: "Is AWQ better than GPTQ for my model?" Answer: unknown until both are run on the user's eval; report `not measured`.

## Known traps
- Several packages in the references are unmaintained or renamed (see facts); an old pin may not build on current CUDA/PyTorch.
- Quantized models can pass perplexity but fail on long context or tool use; the gate only covers the stated task.

## Related skills
| Skill | Switch when |
|---|---|
| llama-cpp | you need GGUF for CPU or Apple Silicon |
| llm-serving | the compressed model must be served at throughput |
| llm-finetuning-frontends | fine-tuning (including QLoRA) is the real goal |
