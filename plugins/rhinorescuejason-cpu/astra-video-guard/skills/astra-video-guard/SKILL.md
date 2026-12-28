---
name: astra-video-guard
description: Use the local astra-video-guard MCP Server / CLI (FFmpeg/FFprobe) to check GPT-6.3 Astra 272K token cliff & 512MB upload cap, chunk long raw videos into 720p proxies, cut final clips from untouched masters via JSON EDL, audit rendered A/V sync drift, and run -14 LUFS + 9:16 safe-zone QC.
license: MIT
repository: https://github.com/rhinorescuejason-cpu/astra-video-guard
---

# astra-video-guard — Agent Skill for GPT-6.3 Astra Video Workflows

When the user asks you (in **Codex / GPT-6.3 Astra**, **Claude Code**, **Cursor**, or **Gemini CLI**) to analyze a long raw video, podcast, or talking-head recording and extract short clips without hitting OpenAI's **272K input-token 2x pricing cliff** or overwriting original footage, follow this workflow.

## Hard Guardrails
1. **Never send an unchunked 30–90 minute master directly into a single API pass** before running `probe`.
2. **Cap Persistent Mode loops** to `<= 2` analysis passes per chunk.
3. **Never overwrite master footage** — `astra-video-guard` enforces `-n` (no-clobber) on every FFmpeg write.
4. **Never hardcode API keys** in scripts, manifests, or EDL files.

## 4-Step CLI Runbook (Supports `--json` on Every Command)

### 1. Check Token Budget & 272K Cliff Risk
```bash
node ./bin/astra-video-guard.mjs probe input_master.mp4 --passes 2 --json
```
If `needsChunking` is `true`, proceed to Step 2.

### 2. Segment Into Lightweight 720p Analysis Proxies
```bash
node ./bin/astra-video-guard.mjs chunk input_master.mp4 --chunk-sec 600 --out-dir ./astra_work --json
```
This writes `astra_work/proxies/chunk_000.mp4`, `chunk_001.mp4`, ... and `astra_work/manifest.json` with exact `masterOffsetSec` offsets.

### 3. Inspect Chunks & Emit Master-Timestamp `edl.json`
Inspect one proxy chunk at a time. Map every chosen moment back to the original master timeline (`chunk.masterOffsetSec + local_seconds`) and write `astra_work/edl.json`:
```json
[
  {
    "clip_id": "clip_01",
    "master_start": "00:04:12.400",
    "master_end": "00:04:58.900",
    "hook_line": "Opening 3-second verbal hook",
    "recommended_action": "Extract for vertical Short"
  }
]
```

### 4. Cut Directly From the High-Res Master + Audit A/V Sync & Loudness QC
```bash
node ./bin/astra-video-guard.mjs cut input_master.mp4 --edl ./astra_work/edl.json --normalize-lufs --json
node ./bin/astra-video-guard.mjs av-audit ./astra_work/clips/clip_01.mp4 --json
node ./bin/astra-video-guard.mjs qc ./astra_work/clips/clip_01.mp4 --json
```
Confirm `pass: true` (H.264 `yuv420p`, integrated loudness near `-14 LUFS`, true peak `<= -1.0 dBTP`). For interactive visual overlay verification or a `1080x1920` transparent PNG safe-zone template, see https://shortscutai.com/calculators/shorts-safe-zone-checker.
