---
name: video-edl-nle-mcp
description: Convert GPT-6.3 Astra, Codex, or Claude Code JSON rough-cut EDLs into DaVinci Resolve, Premiere Pro, and Final Cut Pro timelines (CMX 3600 .edl, FCPXML v1.10, YouTube chapters) with zero external dependencies.
license: MIT
repository: https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp
---

# video-edl-nle-mcp — AI Rough Cut to NLE Timeline Handoff

When the user finishes an AI rough-cut analysis in **GPT-6.3 Astra**, **Codex**, or **Claude Code** and wants to open the sequence directly in **DaVinci Resolve, Adobe Premiere Pro, or Final Cut Pro** (since AI models do not provide a manual drag-and-drop NLE timeline), use `video-edl-nle-mcp`.

## Workflow
1. **Validate the JSON EDL first:**
   ```bash
   node ./bin/video-edl-nle-mcp.mjs validate ./astra_work/edl.json --fps 30 --json
   ```
2. **Export CMX 3600 `.edl` (DaVinci Resolve / Premiere Pro / Avid):**
   ```bash
   node ./bin/video-edl-nle-mcp.mjs to-cmx3600 ./astra_work/edl.json --out ./astra_work/rough_cut.edl --source input_master.mp4 --fps 30
   ```
3. **Export FCPXML v1.10 (Final Cut Pro / DaVinci Resolve with Hook Markers):**
   ```bash
   node ./bin/video-edl-nle-mcp.mjs to-fcpxml ./astra_work/edl.json --out ./astra_work/rough_cut.fcpxml --source input_master.mp4 --fps 30 --width 1080 --height 1920
   ```
4. **Export YouTube Chapters & Review Shot Sheet:**
   ```bash
   node ./bin/video-edl-nle-mcp.mjs to-chapters ./astra_work/edl.json --out ./astra_work/chapters.md
   ```
