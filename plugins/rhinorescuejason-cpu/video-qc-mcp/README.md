# video-qc-mcp

[![CI](https://github.com/rhinorescuejason-cpu/video-qc-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/rhinorescuejason-cpu/video-qc-mcp/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/video-qc-mcp?style=social)](https://github.com/rhinorescuejason-cpu/video-qc-mcp/stargazers)
[![Glama MCP Server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-qc-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-qc-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](package.json)
[![MCP 2024-11-05](https://img.shields.io/badge/MCP-stdio%20JSON--RPC%202.0-purple.svg)](src/mcp-server.mjs)

**Zero-dependency local MCP Server & CLI for pre-publish AI video QC: inspect streams, measure & two-pass master `-14 LUFS` audio, detect dead air & black frames, and render visual `9:16` Shorts/TikTok/Reels safe-zone proof overlays—100% locally via FFmpeg.**

Built for **Claude Code, Codex (GPT-6.3 Astra), Cursor, Gemini CLI, and Antigravity** workflows generating or editing vertical videos with Remotion, HyperFrames, FFmpeg, or cloud video tools.

<p align="center">
  <img src="assets/safezone-proof-demo.png" width="240" alt="9:16 Safe-Zone Proof Overlay rendered by video-qc-mcp" />
</p>

> **Legend (rendered locally via `render_safezone_proof`):** **Red** = platform UI danger zones (top search/camera bar, bottom captions/title stack, right like/comment rail) · **Green** = safe content box · **Cyan** = recommended animated caption sweet spot (`56%–74%` height) · **Amber** = Instagram `4:5` profile grid crop (`1080×1350`).

---

## Why This Exists

AI coding agents can now generate, cut, and render MP4s autonomously—yet exports routinely ship with four silent conversion killers:
1. **Captions hidden behind platform UI** (TikTok bottom caption block, YouTube Shorts title bar, Instagram `4:5` profile grid crop).
2. **Quiet or clipped voiceovers** (raw TTS or mic takes at `-24 LUFS` instead of `-14 LUFS / <= -1.0 dBTP`).
3. **Awkward dead air or stray black frames** at the 0–3s hook or between cuts.
4. **Incompatible pixel formats** (non-`yuv420p` renders that look washed out or fail mobile playback).

`video-qc-mcp` gives any MCP-compatible agent deterministic, non-destructive local verification tools—with **zero npm dependencies**, **zero API keys**, and **zero file uploads**.

---

## Included MCP Tools (5 Tools · Stdio JSON-RPC 2.0)

| MCP Tool | What It Does | Key Output |
| :--- | :--- | :--- |
| **`inspect_video`** | Runs `ffprobe` stream health audit | Dimensions, `9:16` check, codec, `yuv420p`, fps, audio sample rate, A/V drift, `pass` |
| **`check_loudness`** | Measures EBU R128 loudness via FFmpeg `loudnorm` | `integratedLufs`, `truePeakDbtp`, `loudnessRangeLu`, `pass` vs `-14 LUFS / -1.0 dBTP` |
| **`master_loudness`** | Two-pass linear `loudnorm` mastering (`-n` no-clobber, video stream copied untouched) | `before` & `after` measured LUFS/dBTP + verified `pass` |
| **`detect_dead_air`** | Runs FFmpeg `silencedetect` + `blackdetect` | Exact `startSec`/`endSec` arrays for silent pauses (`>0.35s`) and black frames |
| **`render_safezone_proof`** | Extracts frame & burns platform danger zones + safe box + optional `4:5` grid via FFmpeg `drawbox` | Verified PNG proof path + exact pixel coordinates for `strict`, `tiktok`, `shorts`, `reels` |

---

## Requirements

- **Node.js** `>= 20` (zero `npm install` needed!)
- **FFmpeg & FFprobe** on `PATH`

---

## Quick Setup (MCP Server)

```bash
git clone https://github.com/rhinorescuejason-cpu/video-qc-mcp.git
cd video-qc-mcp
npm test   # runs real MCP stdio protocol test + 5-tool FFmpeg E2E test
```

### Claude Code
```bash
claude mcp add video-qc -- node /absolute/path/to/video-qc-mcp/bin/video-qc-mcp.mjs --mcp
```

### Cursor / Antigravity / Generic `mcp.json`
```json
{
  "mcpServers": {
    "video-qc": {
      "command": "node",
      "args": ["/absolute/path/to/video-qc-mcp/bin/video-qc-mcp.mjs", "--mcp"]
    }
  }
}
```

### Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.video_qc]
command = "node"
args = ["/absolute/path/to/video-qc-mcp/bin/video-qc-mcp.mjs", "--mcp"]
```

---

## Standalone CLI Usage (Every Command Supports `--json`)

```bash
# 1. Inspect stream health & social compatibility
node ./bin/video-qc-mcp.mjs inspect short_v1.mp4 --json

# 2. Check loudness vs -14 LUFS / -1.0 dBTP
node ./bin/video-qc-mcp.mjs loudness short_v1.mp4

# 3. Master audio to -14 LUFS non-destructively (copies video stream untouched)
node ./bin/video-qc-mcp.mjs master short_v1.mp4 --out short_v1_14lufs.mp4

# 4. Detect dead air (>0.35s silence) and accidental black frames
node ./bin/video-qc-mcp.mjs dead-air short_v1.mp4 --noise-db -35 --min-silence 0.35

# 5. Render a 9:16 safe-zone visual proof overlay (strict | tiktok | shorts | reels)
node ./bin/video-qc-mcp.mjs proof short_v1.mp4 --platform reels --grid-45 --out proof.png
```

---

## Security & Reliability Guarantees

- **0 third-party dependencies:** Uses only Node.js built-ins (`node:child_process`, `node:fs`, `node:path`, `node:readline`, `node:test`).
- **0 shell injection vectors:** Every `ffmpeg` / `ffprobe` call uses argument arrays via `execFileSync` / `spawnSync`.
- **Non-destructive by design:** Passes `-n` (no-clobber) and explicitly refuses overwriting existing media or proof images.
- **100% local & private:** Footage never leaves your machine.

---

## Glama MCP Server Listing

[![rhinorescuejason-cpu/video-qc-mcp MCP server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-qc-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-qc-mcp)

View the server listing on [Glama MCP Servers](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-qc-mcp) to browse the 5 local QC tools, check its quality score, or inspect the schema online using [MCP Inspector](https://glama.ai/mcp/inspector).

---

## Related Open-Source Tools & Free Browser Utilities

- **Companion GPT-6.3 Astra 272K Token Budget Guard CLI:** [rhinorescuejason-cpu/astra-video-guard](https://github.com/rhinorescuejason-cpu/astra-video-guard)
- **21 Free MIT Video Agent Skills (FFmpeg, WhisperX, HyperFrames, Remotion, VoxCPM2):** [rhinorescuejason-cpu/ai-video-agent-skills](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills)
- **Browser 1080×1920 Safe-Zone Checker + Transparent PNG Export (No CLI Needed):** https://shortscutai.com/calculators/shorts-safe-zone-checker
- **Free AI Video & Voice Cost Calculators:** https://shortscutai.com/calculators/

## Custom Pipelines & Support

- Need **4K transparent safe-zone overlays, 20 pre-calibrated `.ass` caption presets, and Remotion/FFmpeg starter kits**? See the [ShortsCutAI Creator Pro Pack](https://shortscutai.com/pro-pack).
- **Studios, Agencies & SaaS Teams:** Want a custom local FFmpeg / MCP / Codex batch video QC or automation pipeline? Email `hello@shortscutai.com`.

## Support

If `video-qc-mcp` saved you QC time, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/video-qc-mcp) — it helps others discover the project!

## License

[MIT](LICENSE)
