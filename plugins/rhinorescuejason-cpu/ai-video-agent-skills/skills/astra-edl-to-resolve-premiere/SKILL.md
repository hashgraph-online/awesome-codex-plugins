---
name: astra-edl-to-resolve-premiere
description: Convert GPT-6.3 Astra, Codex, or Claude Code JSON rough-cut EDLs into DaVinci Resolve, Adobe Premiere Pro, and Final Cut Pro timelines (CMX 3600 .edl, FCPXML v1.10 with hook markers, and YouTube chapters) via video-edl-nle-mcp.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp (MIT zero-dependency MCP & CLI)
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT 272K chunking guard)
source: https://shortscutai.com/skills/astra-edl-to-resolve-premiere
---

# GPT-6.3 Astra Rough Cut to DaVinci Resolve & Premiere Pro (EDL/FCPXML) Skill

When a creator or post-production team uses **GPT-6.3 Astra** to pick the best hooks and structure a rough cut from long footage—and then wants to **finish color, B-roll, and pacing in DaVinci Resolve, Adobe Premiere Pro, or Final Cut Pro**—follow this handoff pipeline.

## Prerequisites & Guardrails
1. **Match Master FPS & Filename:** Confirm the exact frame rate (`24`, `25`, `30`, or `60`) and exact filename of the untouched master footage via `ffprobe` before exporting an EDL/FCPXML so the NLE relinks media cleanly.
2. **Stay Under 272K Input Tokens:** If the raw recording exceeds 12 minutes, chunk analysis proxies first with `astra-video-guard` (https://github.com/rhinorescuejason-cpu/astra-video-guard) and ensure every `master_start`/`master_end` maps back to the original master timeline.
3. **Non-Destructive Exports:** Never overwrite existing `.edl` or `.fcpxml` timelines.

## 4-Step Astra-to-NLE Handoff

### Step 1: Require a Normalized JSON EDL From GPT-6.3 Astra
Save Astra's selected clips to `astra_work/edl.json`:
```json
[
  {
    "clip_id": "hook_01",
    "master_start": "00:01:12.000",
    "master_end": "00:01:48.500",
    "hook_line": "Opening 3-second verbal hook",
    "recommended_action": "Tighten pause at +14s; add lower-third"
  }
]
```

### Step 2: Validate SMPTE Timecodes & Overlap Warnings
```bash
node ./bin/video-edl-nle-mcp.mjs validate ./astra_work/edl.json --fps 30 --source input_master.mp4 --json
```

### Step 3: Export CMX 3600 `.edl` (Resolve / Premiere) and FCPXML v1.10 (FCP / Resolve)
```bash
# DaVinci Resolve / Premiere Pro / Avid (CMX 3600)
node ./bin/video-edl-nle-mcp.mjs to-cmx3600 ./astra_work/edl.json \
  --out ./astra_work/astra_rough_cut.edl --source input_master.mp4 --fps 30

# Final Cut Pro / DaVinci Resolve with preserved hook & action markers
node ./bin/video-edl-nle-mcp.mjs to-fcpxml ./astra_work/edl.json \
  --out ./astra_work/astra_rough_cut.fcpxml --source input_master.mp4 --fps 30 --width 1080 --height 1920
```

### Step 4: Generate YouTube Chapters & Client Review Shot Sheet
```bash
node ./bin/video-edl-nle-mcp.mjs to-chapters ./astra_work/edl.json --out ./astra_work/chapters.md
```
Import the `.fcpxml` or `.edl` via **File -> Import -> Timeline** in DaVinci Resolve (or **File -> Import** in Premiere Pro), relink `input_master.mp4`, and keep all captions inside the 9:16 safe-zone box (https://shortscutai.com/calculators/shorts-safe-zone-checker).

## Need Faster Cloud Rough Cuts Without Opening an NLE?
- **Transcript-based cloud editor:** Descript (https://shortscutai.com/compare/opusclip-vs-descript)
- **Multi-speaker podcasts to Shorts:** Vizard.ai (https://shortscutai.com/compare/gpt-6-3-astra-vs-opusclip-vizard)
