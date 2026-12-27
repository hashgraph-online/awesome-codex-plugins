---
name: llm-serving
description: Serve LLMs for high-throughput batch or API inference with vLLM (default), SGLang or TensorRT-LLM. Use when deploying a model behind an OpenAI-compatible endpoint, running large offline inference over a dataset, needing structured/constrained JSON output with prefix caching (SGLang), or squeezing latency on NVIDIA GPUs (TensorRT-LLM), including `vllm serve`. Covers the former serving-llms-vllm, sglang and tensorrt-llm skills. Not for CPU or Apple Silicon inference (use llama-cpp), not for schema-valid output from a hosted API (use structured-llm-output), not for fine-tuning.
license: MIT
compatibility: Linux with NVIDIA GPU and CUDA for all three engines; Python 3.10+; pin the engine version from the reference and the facts file; downloads model weights (network, disk).
metadata:
  version: '1.0'
  category: ml-inference-and-ops
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: LLM serving, vLLM, SGLang, TensorRT-LLM, batch inference, OpenAI-compatible
---

# LLM Serving

Router for three serving engines. Default to vLLM. Switch only for a reason in the table.

## When to use / when not
- Serving an open-weight model on your own NVIDIA GPU(s), or running batch inference over many prompts.
- Not for CPU/Apple Silicon (`llama-cpp`), hosted-API structured output (`structured-llm-output`), or serverless GPU rental (`modal`, `cloud-gpu-orchestration`).

## Which tool
| Need | Engine | Read |
|---|---|---|
| Default: OpenAI-compatible server, batch inference, quantized or multi-GPU models | vLLM | `references/serving-llms-vllm.md`, then `serving-llms-vllm/server-deployment.md`, `optimization.md`, `quantization.md`, `troubleshooting.md` |
| JSON/regex-constrained decoding, shared-prefix agent workloads, tool calls | SGLang | `references/sglang.md`, `sglang/structured-generation.md`, `radix-attention.md`, `deployment.md` |
| Lowest latency on NVIDIA A100/H100 and willing to compile engines | TensorRT-LLM | `references/tensorrt-llm.md`, `tensorrt-llm/serving.md`, `optimization.md`, `multi-gpu.md` |

## Intake

| Input | Why | If missing |
|---|---|---|
| Model id and licence | Gated or restricted weights must not be downloaded unasked | Ask |
| GPU model and VRAM (`nvidia-smi`) | Decides whether the model fits | Run `nvidia-smi`; stop if no NVIDIA GPU |
| Batch job or online server | Chooses offline batch vs `serve` | Ask; default to a localhost server |
| Max context and constrained-output need | Sets `--max-model-len` and engine choice | Ask; default to the smallest context that tests the path |

## Rules
- MUST confirm GPU and VRAM first (`nvidia-smi`); do not pick a model that cannot fit (weights ≈ parameters × bytes per parameter, plus KV cache) without quantization or tensor parallelism.
- MUST NOT quote speedups ("N× faster"), GPU-install counts or throughput from the references as results; measure on the user's prompts or label `unverified`.
- MUST NOT expose the server on a public interface without an API key; bind to localhost by default.
- Do not write engine flags or versions from memory; read the reference and run `<engine> --help` (for example `vllm serve --help`). If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Engine flags and installed version | the installed engine | `vllm serve --help`; `python -c "import vllm; print(vllm.__version__)"` | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Collect: model id, GPU(s) and VRAM, batch or online, max context, need for constrained output.
2. Choose the engine with the table; read its reference.
3. Install the engine in a fresh venv (`uv venv; uv pip install <engine>`), pinned as in the reference; confirm `<engine> --help` runs.
4. Start the server on localhost with the smallest model/context that tests the path (for vLLM: `vllm serve MODEL --max-model-len N`).
5. Send one request to the OpenAI-compatible endpoint (`curl http://localhost:8000/v1/models`, then a completion). Then scale to the real job.
6. Done when the gate passes.

## Verification gate
`curl -s localhost:<port>/v1/models` returns the model id AND one completion request returns non-empty text; for batch jobs, count outputs equals count of prompts. Max 2 fix loops (OOM: lower `--max-model-len` or add quantization / tensor parallelism per the reference), then report.

## Output contract
```
engine+version | model | GPU/VRAM | command used | gate result | measured throughput (tokens/s, from your own run) or "not measured"
Not checked: output quality vs reference, long-context behaviour
```

## Stop and escalate
| Situation | Action |
|---|---|
| No NVIDIA GPU available | Stop; point to `llama-cpp`. |
| Model gated or license unclear | Ask the user; do not download. |
| Needs multi-node or hours of GPU time | State the cost class and ask before launching. |
| Engine error not in the troubleshooting file | Show the error; mark cause `[UNVERIFIED]`. |

## Worked example
Input: "Serve Llama on my 24 GB card for 10k prompts." Check VRAM, choose vLLM, use a quantized or small variant that fits, `vllm serve`, gate, run offline batch, report count and measured tokens/s.
Unverified case: "Is SGLang 5× faster here?" Answer: unknown until measured on the same prompts; report `not measured`.

## Known traps
- Engine flags change between releases; the reference examples may be older than your installed version (check `--help`).
- Prefix caching and chunked prefill are flags to enable, not defaults, in the vLLM examples; confirm in `--help`.

## Related skills
| Skill | Switch when |
|---|---|
| llama-cpp | CPU, Apple Silicon or GGUF |
| llm-compression | the model does not fit and needs quantization first |
| structured-llm-output | you only need valid JSON from a hosted API |
