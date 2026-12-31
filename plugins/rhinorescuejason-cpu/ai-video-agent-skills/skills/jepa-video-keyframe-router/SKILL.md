---
name: jepa-video-keyframe-router
description: Two-tier MIT video keyframe extraction, visual dead-air pacing, 9:16 interaction-aware reframing, and VLM token-budget optimization via jepa-video-keyframe-mcp v0.4.0 — combining a 0-dependency CPU screencast router with Meta V-JEPA 2 / 2.1, -14 LUFS mastering, and CMX 3600 .edl export.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp (MIT Official MCP Registry server & CLI, v0.4.0, 0 npm deps)
  - https://github.com/rhinorescuejason-cpu/freefall-jepa (MIT Freefall reliability upgrades & Goal-Conditioned JEPA Vision Router)
  - https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp (MIT Glama A-rated CMX 3600 .edl & FCPXML v1.10 exporter)
source: https://shortscutai.com/skills/jepa-video-keyframe-router
---

# JEPA Video Keyframe Router & VLM Token-Budget Optimizer

Use this skill whenever an AI agent needs to inspect, summarize, chapterize, detect visual dead-air, or rough-cut a long video (10–90 minutes) without burning hundreds of thousands of VLM image tokens on static slides, blinking timecodes, audio VU meters, or camera flicker.

## Core Rule: Two-Tier Latent Surprise Over Uniform 1fps Sampling
Uniform 1fps sampling on a 30-minute tutorial sends **1,800 frames (~1.39M Gemini tokens)** to a VLM, even though only ~80 moments actually change slides, UI screens, or camera angles.

`jepa-video-keyframe-mcp` (`v0.4.0`, listed on the Official MCP Registry as `io.github.rhinorescuejason-cpu/jepa-video-keyframe-mcp`) ships two honest tiers:
1. **`fast-patch` (Default, 0 npm deps, ~0.2 ms/frame CPU):** 12×20 patch descriptor with chronic nuisance EMA suppression — best for screencasts, tutorials, and slide decks with blinking clocks or VU meters (`5/5` recall, `0/54` nuisance FP on synthetic UI streams; `1,800 -> 82` keyframes on a 30-min tutorial).
2. **`vjepa2` / `vjepa2-predictor` / V-JEPA 2.1 (Optional local PyTorch MPS/CUDA/CPU):** Real pretrained Meta V-JEPA 2 (326M, 50%-overlapped 3D-RoPE windows) and V-JEPA 2.1 (80M, 212.3 MB MPS VRAM) — handles global auto-exposure flicker (`F1 0.889` vs FFmpeg `scdet` `0.400`), 1.5s smooth cross-dissolves (`F1 0.889` vs `scdet` `0.154`), and off-center non-face 9:16 tracking (`81.73%` vs `21.84%` center crop).

*(Honest scope note: This is a local preprocessing, pacing, and QC harness — not a drop-in replacement for cloud LLM talking-head Shorts editors when you need 1-click comedic punchline ranking and burned animated captions.)*

## Step 1: Install & Verify `jepa-video-keyframe-mcp` (0 npm dependencies)
```bash
git clone https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp ~/Projects/jepa-video-keyframe-mcp
cd ~/Projects/jepa-video-keyframe-mcp
npm test

# Verify instant CPU JEPA benchmark (no FFmpeg or Python required)
node ./bin/jepa-video-keyframe-mcp.mjs benchmark --duration 60
```

## Step 2: Estimate Token & Cost Savings Before Running Any VLM
```bash
node ./bin/jepa-video-keyframe-mcp.mjs budget --duration 1800 --type tutorial --model gemini-3.5-flash
```
Supported models: `gemini-3.5-flash`, `gpt-6.3-astra`, `kimi-k2.7`, `gpt-4o`, `claude-sonnet`. Supported content types: `tutorial`, `podcast`, `lecture`, `screencast`, `vlog`.

## Step 3: Extract Semantic Keyframes, Pacing QC, or 9:16 Exports (`v0.4.0`)
Requires `ffmpeg` on PATH (`brew install ffmpeg` / `apt install ffmpeg`); optional `.venv-jepa` unlocks real Meta V-JEPA 2 / 2.1 & local Whisper:
```bash
# 1. Keyframes + CMX 3600 .edl + YouTube chapters (use --engine vjepa2 for real camera footage)
node ./bin/jepa-video-keyframe-mcp.mjs extract \
  --video ./recording.mp4 --fps 1 --sensitivity balanced --out ./keyframes --edl

# 2. Detect Visual Dead-Air spans (>=6s static stretches)
node ./bin/jepa-video-keyframe-mcp.mjs pacing --video ./podcast.mp4 --engine vjepa2 --dead-air-min 6

# 3. V-JEPA 2.1 9:16 reframe / highlights with default -14 LUFS mastering + optional --hd 1080x1920 & local Ollama rerank
node ./bin/jepa-video-keyframe-mcp.mjs highlights --video ./podcast.mp4 --clip-sec 15 --top-k 3 --whisper \
  --llm-base-url http://127.0.0.1:11434/v1 --llm-model qwen2.5:7b \
  --hd --lufs -14 --out-mp4 ./top_short_916_hd.mp4
```
- Send **only** the extracted `./keyframes/*.jpg` files (plus timestamps and `roiNorm` bounding boxes) to your VLM for chapter titling, highlight selection, or bug analysis.
- Drop the generated **CMX 3600 `.edl`** straight into Adobe Premiere Pro, DaVinci Resolve, or Final Cut Pro, or paste `youtubeChapters` into your YouTube description.

## Step 4: Wire as an MCP Server (Claude Code / Cursor / Antigravity / Cline)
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

## Companion Links
- **MCP Server & CLI (MIT, Official MCP Registry):** https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp
- **Klap Pro vs Local V-JEPA 2.1 Benchmark:** https://shortscutai.com/compare/klap-pro-vs-local-vjepa-2-1-whisper-benchmark
- **Freefall-JEPA M4 Max Benchmarks:** https://shortscutai.com/compare/freefall-jepa-vs-gemini-kimi-qwen-vl-macos-benchmarks
