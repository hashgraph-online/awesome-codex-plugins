# jepa-video-keyframe-mcp

> **Two-Tier MIT Video Keyframe, Visual Dead-Air Pacing & VLM Token-Budget MCP Server + CLI — combines a zero-dependency 0.2ms CPU Patch-EMA screencast gate (`fast-patch`) with real Meta V-JEPA 2 (`facebook/vjepa2-vitl-fpc64-256`, 326M 3D-RoPE overlapping windows + masked predictor surprise) to cut VLM video tokens by 80–95% and export CMX 3600 `.edl` & YouTube Chapters.**

[![CI](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/jepa-video-keyframe-mcp?style=social)](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp/stargazers)
[![Glama MCP Server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/jepa-video-keyframe-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/jepa-video-keyframe-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Zero npm Dependencies](https://img.shields.io/badge/npm%20dependencies-0-brightgreen.svg)](#)

📖 **Related M4 Max JEPA Benchmarks:** [shortscutai.com/compare/freefall-jepa-vs-gemini-kimi-qwen-vl-macos-benchmarks](https://shortscutai.com/compare/freefall-jepa-vs-gemini-kimi-qwen-vl-macos-benchmarks)  
🧩 **Codex Plugin & Official MCP Registry:** Ships `.codex-plugin/plugin.json`, `.mcp.json`, `assets/icon.svg`, and `SECURITY.md` alongside Official MCP Registry (`io.github.rhinorescuejason-cpu/jepa-video-keyframe-mcp`).  
⚡ **Companion Desktop Agent & JEPA Vision Router:** [rhinorescuejason-cpu/freefall-jepa](https://github.com/rhinorescuejason-cpu/freefall-jepa)

---

## Honest Two-Tier Architecture (Why Both Engines Exist)

Sending uniform 1fps frames from a 30-minute video to a VLM burns **1,800+ images (~1.39M tokens)** and slams straight into context/billing cliffs (like GPT-6.3 Astra's 272K tier). Rather than pretending a heuristic pixel filter is a neural world model—or forcing every user to install PyTorch just to scan a screencast—`v0.2.0` ships an honest **Two-Tier** design:

1. **Tier 1 — `fast-patch` (Default, 0 npm deps, ~0.2 ms/frame CPU)**:
   - A JEPA-inspired **12×20 patch 6-dim descriptor (`RGB + luma std + H/V edges`) with per-patch chronic nuisance EMA suppression**.
   - **Best for:** Screencasts, tutorials, slide decks, and NLE recordings with blinking corner clocks or audio VU meters (`5/5` recall, `0/54` nuisance FP on synthetic UI streams).
   - **Honest limit:** Collapses (`F1 = 0.000` below) under **global auto-exposure flicker** on real camera footage because all 240 patches get marked as chronic nuisance.
2. **Tier 2 — `vjepa2` & `vjepa2-predictor` (Real Meta V-JEPA 2 ViT-L, 326M params, 644.7 MB MPS VRAM)**:
   - Runs official **`facebook/vjepa2-vitl-fpc64-256`** via [`python/vjepa_worker.py`](./python/vjepa_worker.py) using **50%-overlapping 16-frame 3D-RoPE sliding windows** (eliminating chunk-boundary seam artifacts at 16s/32s/48s) and **prominence peak picking**; optional `--use-predictor` computes true **masked latent prediction error** in LayerNorm space.
   - **Best for:** Real camera footage, handheld vlogs, multi-scene podcasts, auto-exposure flicker, and smooth 1.5s cross-dissolves where FFmpeg `scdet` and hand-crafted patch filters fail.

---

## Reproducible 4-Way Real-Video Benchmark (Apple M4 Max, MPS FP16)

Benchmarked on **5 real Kinetics-mini action clips** stitched into 3 reproducible test suites with exact millisecond ground-truth boundaries (`benchmarks/run_4way_benchmark.py`, full raw JSON in [`benchmarks/benchmark_4way_m4max_20261217.json`](./benchmarks/benchmark_4way_m4max_20261217.json)):

| Suite (Real Footage) | **FFmpeg `scdet`** | **`fast-patch` (v0.1 CPU)** | **SigLIP-Base-224 (MPS)** | **Meta V-JEPA 2 Enc (MPS)** | **Meta V-JEPA 2 + Predictor (MPS)** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Real 50s Multi-Scene Action** (4 cuts) | F1 `0.400` (4 TP, 12 FP) · `0.12s` | F1 `0.615` (4 TP, 5 FP) · `0.16s` | F1 `0.615` (4 TP, 5 FP) · `0.19s` | **F1 `0.889`** (4 TP, 1 FP) · `0.89s` | **F1 `0.889`** (4 TP, 1 FP) · `7.61s` |
| **2. Real 50s + Exposure Flicker + Clock + VU** | F1 `0.400` (4 TP, 12 FP) · `0.11s` | F1 `0.000` (0 TP, 2 FP) · `0.16s` | F1 `0.667` (4 TP, 4 FP) · `0.19s` | **F1 `0.889`** (4 TP, 1 FP) · `0.89s` | **F1 `0.889`** (4 TP, 1 FP) · `7.58s` |
| **3. Real 44s Smooth 1.5s Cross-Dissolves** | F1 `0.154` (1 TP, 8 FP) · `0.11s` | F1 `0.727` (4 TP, 3 FP) · `0.15s` | F1 `0.727` (4 TP, 3 FP) · `0.18s` | F1 `0.750` (3 TP, 1 FP) · `0.74s` | **F1 `0.889`** (4 TP, 1 FP) · `6.32s` |

### Key Engineering Takeaways
- **Real V-JEPA 2 Encoder (`17.7 ms/frame` overlapped / `12.3 ms/frame` non-overlapped, `644.7 MB` MPS memory)** is **completely immune** to global auto-exposure flicker, blinking corner clocks, audio VU meters, and rapid intra-scene camera motion (`marching.mp4`, which triggered 12 FFmpeg FPs and 5 SigLIP FPs).
- **True Masked JEPA Predictor Surprise (`vjepa2-predictor`)** caught **4/4 smooth 1.5s cross-dissolves** (`F1 = 0.889`), outperforming FFmpeg `scdet` (`F1 = 0.154`), SigLIP (`0.727`), and even encoder-only V-JEPA 2 (`0.750`).
- **Critical V-JEPA 2 Engineering Gotcha Solved:** Non-overlapping 16-frame chunks reset 3D-RoPE coordinates at `t=0`, creating artificial spike seams at multiples of 16 frames (`16s`, `32s`, `48s`). Our `python/vjepa_worker.py` uses **50%-overlapping windows** and computes tubelet divergence strictly inside each shared RoPE window, eliminating 100% of chunk-seam false positives.

---

## V-JEPA 2.1 (80M, 212 MB) Interaction-Aware 9:16 Auto-Reframe Benchmark

On off-center action switching (0–5s left `x=0.22` → 5–10s right `x=0.78`, where face-only or center cropping cuts off the action) on Apple M4 Max MPS:

| Metric | Naive Center Crop | **V-JEPA 2 ViT-L (326M, 16×16)** | **V-JEPA 2.1 ViT-B (80M, 24×24 Dense)** |
| :--- | :---: | :---: | :---: |
| **MPS VRAM Allocated** | — | `622.7 MB` | **`212.3 MB` (-66% VRAM)** |
| **Spatial Sharpness (Peak/Mean)** | — | `3.935` | **`5.550` (+41% sharper)** |
| **9:16 Interaction Focus Captured** | `21.84%` | `39.66%` | **`81.73%` (+59.9% over center!)** |
| **Cut-Snap Gimbal Stability** | — | `0.0777` shift/step | **`0.0047` shift/step (tripod-steady + exact `t=5.0s` snap)** |

---

## Real-World Reality Check: 10-Min Keynote vs Klap Pro (What This Repo Is — And Is Not)

To avoid benchmark tunnel vision, we tested `v0.3.0` (V-JEPA 2.1 80M + FFmpeg audio RMS + local Whisper `small`) head-to-head against a paid cloud clipper (**Klap Pro**) on the exact same **10-minute 720p English conference keynote** (*Defining Sovereign AI*, FOSDEM 2026, CC-BY 2.0).

**Scope clarification:** This repository is an **open-source engineering harness & MCP server** built on top of Meta's pretrained V-JEPA 2 / V-JEPA 2.1 weights and OpenAI Whisper — it is **not** a custom-trained video model, and it is **not** a drop-in replacement for a finished consumer Shorts editor on talking-head content.

| Metric (10-min FOSDEM Keynote) | **Klap Pro (Cloud SaaS)** | **`jepa-video-keyframe-mcp v0.3.0` (Local M4 Max)** |
| :--- | :--- | :--- |
| **End-to-end time** | **8m 15s** (`1m 46s` upload + `6m 29s` processing) + ~15–20s HD export | **53.8s** (`11.48s` V-JEPA 2.1 + `33.09s` Whisper + export) |
| **Cost / Hardware** | Paid Pro plan (browser-only, zero local setup) | `$0` local (`212.3 MB` MPS VRAM; requires local Python + FFmpeg) |
| **Clips produced** | **12 finished Shorts** (`<30s` setting) | Top 5 ranked timestamps + 1 raw exported clip |
| **Story / Punchline selection** | **Clearly better:** cloud LLM understood the complete joke arc (ranked the Berlin EU-citizenship punchline **#1**) and wrote an intro hook banner | **Clearly weaker:** heuristic/regex + WPM scoring without an LLM ranked a routine mid-talk transition **#1** and placed the actual joke at **#4** |
| **Export polish (`#1` clip)** | **Publish-ready:** `1080×1920`, `30fps`, `3.56 Mbps` H.264, burned kinetic captions, intro hook text, no watermark | **Rough prototype:** `540×960`, `222 kbps` raw crop, no burned captions or title banner (exports separate `.srt`/`.ass`), and can crop slide text awkwardly on speaker+slide layouts |
| **Objective QC findings** | Audio passed through un-normalized at **`-25.7 LUFS`** (`11.7 dB` below `-14 LUFS` Shorts target); 1 static 6s span (`00:16–00:22`) | Audio also passed through at `-24.8 LUFS` (needs `-14 LUFS` pass before publishing); flags dead-air spans automatically |

### What Changed in `v0.4.0` (Directly Addressing Our Own `v0.3.0` Findings)
- **Default `-14 LUFS` Loudness Normalization + Verification on Export:** `reframe` and `highlights --out-mp4` now apply single-pass FFmpeg `loudnorm=I=-14:TP=-1.0:LRA=11` (`aac 192k 48kHz`, `+faststart`) by default and report measured `ebur128` integrated LUFS & true peak in `exportAudioLoudness` (opt out with `--no-normalize-audio` or set custom `--lufs`). Verified on M4 Max `suite6_real_3track_spoken.mp4`: `-16.1 LUFS` → `-13.8 LUFS` (`-1.0 dBFS` true peak).
- **Optional HD `1080×1920` Export Preset (`--hd`):** Upgrades exported 9:16 clips from fast `540×960` previews to Lanczos-scaled `1080×1920` (`H.264 High`, `CRF 20`, `yuv420p`, `48 kHz AAC`).
- **Optional OpenAI-Compatible / Local Ollama LLM Highlight Reranker (`--llm-base-url`, `--llm-model`):** Evaluates a wider non-overlapping candidate pool (`max(topK*4, 12)`) on standalone punchline, narrative arc, and 3-second verbal hook via stdlib HTTP (0 extra dependencies, API key read strictly from `--llm-api-key-env` env var, graceful fallback to heuristic order on outage). Note: live rerank quality depends on the LLM model you point it to; automated CI verifies the protocol, score blending, and HTTP 500 fallback against a deterministic local mock endpoint.

### Honest Takeaway: When to Use This Repo vs a Dedicated SaaS
- **Use `jepa-video-keyframe-mcp`** as a **local Agent preprocessing & QC harness**: cutting VLM image tokens by 80–95% on long visual/screencast/action videos, detecting smooth dissolves & visual dead-air, tracking off-center physical action where face-trackers fail, and exporting `.edl` / `.srt` / `.ass` into your own editing or LLM pipeline.
- **Do not expect it to beat Klap / Submagic / OpusClip for 1-click talking-head Shorts.** On speech-driven keynotes and podcasts, cloud LLM punchline selection + 1080p kinetic captions + finished layout polish matter far more than raw frame speed. If you just want publish-ready vertical clips fast, a dedicated tool like [Klap](https://klap.app/pricing?via=jason-rhinorescue) (affiliate link; code `SHORTSCUT30` for 30% off your first month on a monthly plan) is the more practical choice—just normalize audio to `-14 LUFS` before posting.

---

## MCP Tools Exposed (7 Tools)

1. **`extract_video_keyframes_jepa`**: Extract keyframes + VLM token savings via `engine: "fast-patch" | "vjepa2" | "vjepa2-predictor" | "auto"`.
2. **`analyze_visual_pacing`**: Detect **"Visual Dead-Air"** stretches (`>=6s` of static visual energy) and emit exact B-roll / jump-cut timecode recommendations.
3. **`reframe_video_916_vjepa21`**: Zero-training **Interaction-Aware 16:9 → 9:16 Auto-Reframer** powered by **Meta V-JEPA 2.1 (80M, 212 MB VRAM)** — tracks hands/objects/actions (not just faces), suppresses corner nuisance, snaps cleanly on hard cuts, and exports `-14 LUFS` normalized vertical `.mp4` (`540×960` fast or `--hd 1080×1920`) + dense heatmap storyboards.
4. **`score_shorts_highlights_jepa`**: **Multimodal Shorts Highlight Scorer** fusing **V-JEPA 2.1 (80M)** dense visual tracks + **FFmpeg 16kHz PCM audio RMS** + optional **local Whisper** (`--whisper` — sentence-boundary snapping, dead-intro penalty, 9:16 Safe-Zone `.srt` & `.ass` captions) + optional **OpenAI-compatible / Ollama LLM punchline reranker** (`--llm-base-url`, `--llm-model`), exporting Top #1 with default `-14 LUFS` normalization and optional `--hd 1080×1920`.
5. **`benchmark_jepa_synthetic_video`**: Instant zero-dependency synthetic screencast benchmark (blinking clock + VU meter + 5 cuts).
6. **`estimate_vlm_video_budget`**: Token & USD savings calculator across `gemini-3.5-flash`, `gpt-6.3-astra`, `kimi-k2.7`, `gpt-4o`, and `claude-sonnet`.
7. **`export_keyframes_to_edl`**: Export keyframes to **CMX 3600 `.edl`** (Premiere Pro, DaVinci Resolve, Final Cut Pro) and **YouTube Chapters**.

---

## Quick Start

### 1. Zero-Dependency MCP Server (Default `fast-patch` mode)
```json
{
  "mcpServers": {
    "jepa-video-keyframe": {
      "command": "node",
      "args": ["/path/to/jepa-video-keyframe-mcp/bin/jepa-video-keyframe-mcp.mjs", "--mcp"]
    }
  }
}
```

### 2. Optional: Enable Real Meta V-JEPA 2, V-JEPA 2.1 & Local Whisper (MPS / CUDA / CPU)
```bash
uv venv --python 3.11 .venv-jepa
uv pip install --python .venv-jepa/bin/python torch torchvision transformers timm einops numpy pillow safetensors huggingface_hub openai-whisper
```

### 3. CLI Examples
```bash
# Instant zero-dependency screencast benchmark
node ./bin/jepa-video-keyframe-mcp.mjs benchmark --duration 60

# Extract keyframes with REAL Meta V-JEPA 2 (auto-detects .venv-jepa & MPS/CUDA)
node ./bin/jepa-video-keyframe-mcp.mjs extract --video ./vlog.mp4 --engine vjepa2 --edl

# Detect Visual Dead-Air spans (>=6s without visual change) for Shorts retention
node ./bin/jepa-video-keyframe-mcp.mjs pacing --video ./podcast.mp4 --engine vjepa2 --dead-air-min 6

# Interaction-Aware 16:9 -> 9:16 Auto-Reframe using Meta V-JEPA 2.1 80M (212 MB VRAM)
node ./bin/jepa-video-keyframe-mcp.mjs reframe --video ./demo.mp4 --out-mp4 ./demo_916.mp4 --out-storyboard ./heatmap.png

# Full Shorts Pipeline with Whisper + Optional Local Ollama LLM Rerank + HD 1080x1920 + -14 LUFS
node ./bin/jepa-video-keyframe-mcp.mjs highlights --video ./podcast.mp4 --clip-sec 15 --top-k 3 --whisper \
  --llm-base-url http://127.0.0.1:11434/v1 --llm-model qwen2.5:7b \
  --hd --lufs -14 --out-mp4 ./top_short_916_hd.mp4

# Reproduce the 4-way M4 Max real-video benchmark
.venv-jepa/bin/python benchmarks/run_4way_benchmark.py
```

---

## Support

If `jepa-video-keyframe-mcp` saved you time or VLM tokens, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp) — it helps others discover the project!

## License

MIT License — see [LICENSE](LICENSE).
