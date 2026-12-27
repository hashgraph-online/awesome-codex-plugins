---
name: astra-persistent-batch-video-guard
description: Safely run GPT-6.3 Astra 24-hour Persistent Mode autonomous batch video workflows with JSON checkpoint resume, 272K token & 512MB proxy ceilings, cumulative spend circuit breakers, and strict -n no-clobber protection.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT GPT-6.3 Astra budget & proxy MCP/CLI)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
source: https://shortscutai.com/skills/astra-persistent-batch-video-guard
---

# GPT-6.3 Astra 24-Hour Persistent Mode Batch Video Guard Skill

**GPT-6.3 Astra** (released Dec 11, 2026) combines **native audio-video comprehension** with **24-hour Persistent Mode** in Codex and the Responses API. Leaving an autonomous video agent running unattended overnight without hard guardrails can silently burn hundreds of dollars on retries or overwrite master footage. Use this deterministic runbook to keep long-horizon video batches safe, resumable, and cost-capped.

## Overview
- **Idempotent JSON Checkpointing:** Records every completed clip (`status: pending | proxied | analyzed | cut | verified | failed`) in `./astra_batch/checkpoint.json` so crashes or restarts never re-bill finished videos.
- **Per-Request Cliff Protection:** Guarantees every proxy chunk stays strictly under **272K input tokens** (avoiding the 2× long-context pricing cliff) and under **512 MB**.
- **Spend Circuit Breaker:** Halts the batch immediately if cumulative estimated cost exceeds the user-approved `MAX_BATCH_USD` cap or if `3` consecutive items fail.

## When to Use
- Processing 5–100 podcasts, webinars, or creator episodes overnight using GPT-6.3 Astra Persistent Mode.
- Building automated Codex / Claude Code batch video editing scripts that need safe resume semantics.

## Prerequisites
```bash
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && command -v node >/dev/null && echo "READY"
```

## How It Works (4-Step Persistent Guard Loop)

### Step 1: Initialize Batch Manifest & Spend Cap (Zero API Calls)
Before sending a single byte to Astra, scan `./inbox/` locally with `ffprobe` and create `./astra_batch/checkpoint.json`:
```bash
mkdir -p astra_batch/proxies astra_batch/renders
node -e '
  const fs = require("node:fs");
  const path = require("node:path");
  const { execFileSync } = require("node:child_process");
  const inbox = "./inbox";
  const files = fs.existsSync(inbox) ? fs.readdirSync(inbox).filter(f => /\.(mp4|mov|mkv)$/i.test(f)).sort() : [];
  const jobs = files.map((file) => {
    const full = path.resolve(inbox, file);
    const dur = Number(execFileSync("ffprobe", ["-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", full], { encoding: "utf8" }).trim() || 0);
    return { file, full, durationSec: +dur.toFixed(2), status: "pending", chunks: [], estTokens: Math.ceil(dur * 260), retries: 0 };
  });
  const state = { maxBatchUsd: 25, spentUsdEstimate: 0, maxConsecutiveFailures: 3, jobs };
  fs.writeFileSync("./astra_batch/checkpoint.json", JSON.stringify(state, null, 2));
  console.log("Indexed jobs:", jobs.length);
'
```

### Step 2: Generate Lightweight 720p Proxies (<= 10-Min Chunks, `-n` Safe)
Never feed raw 4K masters into a Persistent Mode loop. Transcode each job into <= 600s 720p proxy segments with forced keyframes (`-g 60`):
```bash
ffmpeg -n -i "./inbox/episode_01.mp4" \
  -vf "scale=-2:720" -c:v libx264 -crf 28 -preset veryfast -g 60 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -ar 48000 \
  -f segment -segment_time 600 -reset_timestamps 1 \
  "./astra_batch/proxies/episode_01_part_%03d.mp4"
```
Update `status: "proxied"` in `checkpoint.json` immediately after each proxy succeeds.

### Step 3: Enforce Circuit Breaker Before Every Persistent API Call
1. Read `./astra_batch/checkpoint.json`. Skip any job where `status === "verified"`.
2. Verify `spentUsdEstimate + nextJobEstUsd <= maxBatchUsd`. If exceeded, **stop cleanly** and print a summary report for human sign-off.
3. Verify every proxy chunk is `< 500 MB` and `< 240,000` estimated tokens before calling Astra.
4. Save the returned JSON EDL to `./astra_batch/edls/<stem>.edl.json`, then cut the untouched high-res master locally with `ffmpeg -n` (or `astra-video-guard cut-master`).

### Step 4: Audit Rendered Cuts Before Marking `verified`
Confirm video/audio stream presence, `yuv420p`, and A/V sync drift `<= 120ms` before flipping `status: "verified"` in `checkpoint.json`.

## Examples
- **Overnight 12-episode podcast clip batch:** Stops safely at episode 9 if `MAX_BATCH_USD=25` is hit; resuming the next morning skips episodes 1–8 with zero duplicate API billing.

## Limitations
- Token estimates (`~260 tokens/sec` at 1fps 720p + audio) are conservative planning heuristics; always log actual `usage.input_tokens` from API responses into `checkpoint.json` when available.

## Safety and Side Effects
- **No-clobber (`-n`):** Never overwrites source files in `./inbox/` or finished exports in `./astra_batch/renders/`.
- **Hard spend stop:** Prevents runaway Persistent Mode retry loops.

## Sources and Related Skills
- **GPT-6.3 Astra Video Cost Calculator (Free Local):** https://shortscutai.com/calculators/gpt-6-3-astra-video-cost-calculator
- **GPT-6.3 Astra vs Submagic, Klap & Fliki:** https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki
- **Companion MCP Server:** https://github.com/rhinorescuejason-cpu/astra-video-guard
