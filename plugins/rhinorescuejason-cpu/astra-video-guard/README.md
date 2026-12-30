# astra-video-guard

[![CI](https://github.com/rhinorescuejason-cpu/astra-video-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/rhinorescuejason-cpu/astra-video-guard/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/astra-video-guard?style=social)](https://github.com/rhinorescuejason-cpu/astra-video-guard/stargazers)
[![Glama MCP Server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/astra-video-guard/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/astra-video-guard)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Node.js >= 20](https://img.shields.io/badge/node-%3E%3D20-brightgreen.svg)](package.json)

**Zero-dependency local FFmpeg MCP Server, CLI & Agent Skill for OpenAI GPT-6.3 Astra video workflows (`v0.2.0`).**

<p align="center">
  <img src="assets/demo-preview.svg" width="840" alt="astra-video-guard 272K token cliff comparison and 4-step local MCP pipeline" />
</p>

Keep long raw podcasts, interviews, and YouTube shoots **below GPT-6.3 Astra's 272K input-token 2x pricing cliff and ChatGPT's ~512 MB upload cap**, segment lightweight `720p` analysis proxies with exact keyframe boundaries, cut final clips directly from your **untouched high-res master** (`-n` no-clobber), audit rendered drafts for **A/V sync drift / black frames / trailing dead air**, and run **`-14 LUFS` + `9:16` safe-zone QC**—all 100% locally via **MCP (stdio)** or CLI with zero third-party npm packages and zero API keys required.

---

## Why This Exists

OpenAI's **GPT-6.3 Astra** (released Dec 11, 2026) ingests audio and video natively as joint tokens and runs multi-hour loops in Codex **Persistent Mode**. Two real-world pitfalls hit video pipelines fast:

1. **The 272K Input-Token Cliff:** Standard API rates are `$8.00 / 1M` input tokens (`$0.40` cached) and `$40.00 / 1M` output up to `272,000` input tokens. Crossing `272K` input tokens triggers a long-context tier that **doubles input rates (`$16.00 / 1M`)** across the entire request.
2. **Destructive / Low-Res Renders:** Cutting directly from compressed proxies ruins quality, while ad-hoc FFmpeg commands risk clobbering original masters or shipping quiet/clipped audio.

`astra-video-guard` wraps the deterministic local parts in **6 MCP tools + 6 CLI commands** (`probe`, `upload-plan`, `chunk`, `cut`, `av-audit`, `qc`)—ready for **Codex (GPT-6.3 Astra), Claude Code, Cursor, Antigravity, and Gemini CLI**.

## MCP Server Setup (Claude Code / Codex / Cursor)

```bash
git clone https://github.com/rhinorescuejason-cpu/astra-video-guard.git
claude mcp add astra-video-guard -- node /path/to/astra-video-guard/bin/astra-video-guard.mjs --mcp
```

| MCP Tool | Purpose |
| :--- | :--- |
| `astra_probe_budget` | Estimate 272K input-token cliff & API cost before vs after chunking |
| `astra_upload_plan` | Check BOTH 272K token cliff and ChatGPT ~512 MB direct upload cap |
| `astra_chunk_proxies` | Create non-destructive 720p analysis proxies + `masterOffsetSec` manifest |
| `astra_cut_master` | Cut final high-res clips straight from master via JSON EDL (`-n` no-clobber) |
| `astra_av_sync_audit` | Catch A/V duration drift, black frames & trailing silence for pass #2 fixes |
| `astra_qc_video` | Verify H.264 `yuv420p`, `-14 LUFS` loudness & `9:16` safe-zone box |

---

## Requirements

- **Node.js** `>= 20` (zero `npm install` dependencies!)
- **FFmpeg & FFprobe** available on `PATH`

---

## Quick Start

```bash
git clone https://github.com/rhinorescuejason-cpu/astra-video-guard.git
cd astra-video-guard
npm test   # runs unit tests + real FFmpeg 1080x1920 end-to-end test
```

### 1. Estimate Token Cliff & API Cost Before Uploading (`probe`)

```bash
node ./bin/astra-video-guard.mjs probe podcast_40min.mp4 --density standard --passes 2
```

Sample output on a 40-minute video (`10,000` est. tok/min planning model):
```text
Unchunked: peak 400,000 tok (OVER 272K CLIFF — 2x $16/1M tier!) -> est. $9.8400
Chunked:   4 x 600s proxies · peak 100,000 tok ($8/1M tier)      -> est. $5.4000
Savings:   ~$4.4400 per video by running `astra-video-guard chunk`
```

*(Prefer a visual browser estimator? Try our free 100% local [GPT-6.3 Astra API vs Video SaaS Cost Calculator](https://shortscutai.com/calculators/gpt-6-3-astra-video-cost-calculator).)*

### 2. Segment Lightweight `720p` Proxies With Exact Keyframes (`chunk`)

```bash
node ./bin/astra-video-guard.mjs chunk podcast_40min.mp4 --chunk-sec 600 --out-dir ./astra_work --json
```

- Uses `-force_key_frames "expr:gte(t,n_forced*600)"` so segment boundaries land accurately instead of drifting on default x264 GOP intervals.
- Writes `astra_work/proxies/chunk_000.mp4`, `chunk_001.mp4`, ... and `astra_work/manifest.json` with exact `masterOffsetSec` offsets for EDL mapping.
- Never overwrites existing proxies or your original master (`-n` no-clobber).

### 3. Let GPT-6.3 Astra Output a Master-Timestamp `edl.json`

Inspect one proxy chunk at a time (cap Persistent Mode to `<= 2` passes) and save master timestamps (see [`examples/sample-edl.json`](examples/sample-edl.json)):

```json
[
  {
    "clip_id": "clip_01_opening_hook",
    "master_start": "00:04:12.400",
    "master_end": "00:04:58.900",
    "hook_line": "Why unchunked 40-minute videos double your GPT-6.3 Astra bill",
    "recommended_action": "Extract clean opening hook from master"
  }
]
```

### 4. Cut Directly From the High-Res Master + Normalize Audio (`cut` & `qc`)

```bash
# Cut directly from untouched original master + optional -14 LUFS mastering
node ./bin/astra-video-guard.mjs cut podcast_40min.mp4 --edl ./astra_work/edl.json --normalize-lufs --json

# Audit rendered draft for A/V sync drift, black frames & trailing dead air
node ./bin/astra-video-guard.mjs av-audit ./astra_work/clips/clip_01_opening_hook.mp4 --json

# Audit H.264 yuv420p, integrated LUFS, true peak dBTP, and 9:16 safe-zone pixel box
node ./bin/astra-video-guard.mjs qc ./astra_work/clips/clip_01_opening_hook.mp4
```

---

## Use as an Agent Skill (Codex / Claude Code / Cursor)

This repo ships with a ready-to-use [`skills/astra-video-guard/SKILL.md`](skills/astra-video-guard/SKILL.md):

```bash
npx skills add rhinorescuejason-cpu/astra-video-guard --skill astra-video-guard -a codex
# or -a claude-code / -a cursor
```

---

## Architecture & Safety Guarantees

| Guarantee | Implementation |
| :--- | :--- |
| **Zero third-party dependencies** | Built strictly on Node.js standard library (`node:child_process`, `node:fs`, `node:path`, `node:test`) |
| **Zero shell injection** | Calls `ffmpeg`/`ffprobe` via `execFileSync` / `spawnSync` argument arrays—never shell string interpolation |
| **Non-destructive by default** | Passes `-n` (no-clobber) and explicitly refuses overwriting existing proxy chunks or master clips |
| **Machine-readable Agent output** | `--json` supported on `probe`, `chunk`, `cut`, and `qc` |
| **Honest planning assumptions** | OpenAI bills native video tokens dynamically by resolution and variable-FPS zoom; density presets (`light` 6K, `standard` 10K, `high` 16K tok/min) are transparent, customizable planning estimates paired with published Dec 2026 dollar rates |

---

## Related Open-Source Resources & Free Creator Tools

- **21 Free MIT Video Agent Skills (FFmpeg, WhisperX, HyperFrames, Remotion, VoxCPM2):** [rhinorescuejason-cpu/ai-video-agent-skills](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills)
- **Interactive GPT-6.3 Astra API vs Video SaaS Cost Calculator:** https://shortscutai.com/calculators/gpt-6-3-astra-video-cost-calculator
- **1080×1920 Shorts / TikTok / Reels Safe-Zone Checker + Transparent PNG Export:** https://shortscutai.com/calculators/shorts-safe-zone-checker
- **Independent Workflow Guide (GPT-6.3 Astra vs Submagic, Klap & Fliki):** https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki

## Custom Pipelines & Support

- Need **4K safe-zone overlays, 20 `.ass` caption presets, and Remotion/FFmpeg starter kits**? See the [ShortsCutAI Creator Pro Pack](https://shortscutai.com/pro-pack).
- **Studios & Agencies:** Want a custom GPT-6.3 Astra / FFmpeg / MCP batch video workflow built for your team? Email `hello@shortscutai.com`.

## Glama MCP Server Listing

[![astra-video-guard MCP server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/astra-video-guard/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/astra-video-guard)

Official Glama listing & inspection details: https://glama.ai/mcp/servers/rhinorescuejason-cpu/astra-video-guard

## Support

If `astra-video-guard` saved you time or tokens, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/astra-video-guard) — it helps others discover the project!

## License

[MIT](LICENSE)
