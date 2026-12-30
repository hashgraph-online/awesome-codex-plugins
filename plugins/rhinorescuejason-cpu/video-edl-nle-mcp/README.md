# video-edl-nle-mcp

[![CI](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/video-edl-nle-mcp?style=social)](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp/stargazers)
[![Glama MCP Server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-edl-nle-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-edl-nle-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Node.js >= 20](https://img.shields.io/badge/node-%3E%3D20-brightgreen.svg)](package.json)

**Zero-dependency local MCP Server & CLI that turns GPT-6.3 Astra, Codex, and Claude Code JSON rough cuts into DaVinci Resolve, Adobe Premiere Pro, and Final Cut Pro timelines.**

<p align="center">
  <img src="assets/demo-preview.svg" width="840" alt="video-edl-nle-mcp JSON EDL to FCPXML v1.10, CMX 3600 EDL, and YouTube Chapters" />
</p>

> Prefer a zero-install browser preview? Try our 100% local [AI JSON EDL to DaVinci / FCPXML Web Converter](https://shortscutai.com/calculators/edl-to-resolve-fcpxml-converter).

OpenAI's **GPT-6.3 Astra** excels at native audio+video rough-cut analysis, but it is **not a drag-and-drop NLE timeline**. `video-edl-nle-mcp` bridges that exact gap locally with zero third-party npm packages:

- **Validate & normalize AI JSON EDLs** (`edl_validate`): SMPTE non-drop-frame timecodes, timeline offsets, overlap checks.
- **Export CMX 3600 `.edl`** (`edl_to_cmx3600`): Direct import into **DaVinci Resolve, Adobe Premiere Pro & Avid Media Composer**.
- **Export FCPXML v1.10 `.fcpxml`** (`edl_to_fcpxml`): Direct import into **Final Cut Pro & DaVinci Resolve** with Astra hook/edit notes preserved as timeline `<marker>` tags.
- **Export YouTube Chapters & Shot Sheet** (`edl_to_youtube_chapters`): Paste-ready `00:00` timestamps + Markdown agency review table.
- **Bootstrap EDLs from SRT/VTT** (`srt_to_edl_draft`): Group local captions by pause gaps & target duration before Astra refinement.

---

## MCP Server Setup (Claude Code / Codex / Cursor)

```bash
git clone https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp.git
claude mcp add video-edl-nle -- node /path/to/video-edl-nle-mcp/bin/video-edl-nle-mcp.mjs --mcp
```

## CLI Quick Start

```bash
cd video-edl-nle-mcp
npm test

# 1. Validate a GPT-6.3 Astra JSON EDL
node ./bin/video-edl-nle-mcp.mjs validate ./examples/sample-astra-edl.json --fps 30

# 2. Export CMX 3600 .edl for DaVinci Resolve / Premiere Pro
node ./bin/video-edl-nle-mcp.mjs to-cmx3600 ./examples/sample-astra-edl.json \
  --out ./out/rough_cut.edl --source podcast_master.mp4 --fps 30

# 3. Export FCPXML v1.10 with hook markers for Final Cut Pro / DaVinci Resolve
node ./bin/video-edl-nle-mcp.mjs to-fcpxml ./examples/sample-astra-edl.json \
  --out ./out/rough_cut.fcpxml --source podcast_master.mp4 --fps 30 --width 1080 --height 1920

# 4. Generate YouTube Chapters & Markdown Shot Sheet
node ./bin/video-edl-nle-mcp.mjs to-chapters ./examples/sample-astra-edl.json
```

## Companion Open-Source Video MCPs & Free Creator Tools

- **[`astra-video-guard`](https://github.com/rhinorescuejason-cpu/astra-video-guard)** — GPT-6.3 Astra 272K token cliff & 512MB upload guard, proxy chunking, master cutting & A/V sync audit (MCP + CLI)
- **[`video-qc-mcp`](https://github.com/rhinorescuejason-cpu/video-qc-mcp)** — Pre-publish FFmpeg QC, `-14 LUFS` mastering & 9:16 safe-zone proofs (Glama A-rated)
- **[`podcast-srt-mcp`](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp)** — Podcast SRT/VTT cleaner, viral hook ranker & safe-zone `.ass` captions (Glama A-rated)
- **[`ai-video-agent-skills`](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills)** — 24 free MIT Agent Skills for Shorts, podcasts & GPT-6.3 Astra workflows
- **Web Hub & Free Browser Tools:** https://shortscutai.com/open-source

## Glama MCP Server Listing

[![video-edl-nle-mcp MCP server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-edl-nle-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-edl-nle-mcp)

Official Glama listing & inspection details: https://glama.ai/mcp/servers/rhinorescuejason-cpu/video-edl-nle-mcp

## Support

If `video-edl-nle-mcp` saved you timeline work, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp) — it helps others discover the project!

## License

[MIT](LICENSE)
