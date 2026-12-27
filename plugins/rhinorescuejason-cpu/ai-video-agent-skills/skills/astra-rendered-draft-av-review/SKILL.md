---
name: astra-rendered-draft-av-review
description: Audit rendered GPT-6.3 Astra v1 MP4 drafts locally via FFprobe/FFmpeg (or astra-video-guard MCP) for A/V drift, black frames, and trailing dead air, then execute a single capped pass-2 revision without burning 272K+ tokens.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT MCP Server & CLI)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Video QC MCP)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
source: https://shortscutai.com/skills/astra-rendered-draft-av-review
---

# GPT-6.3 Astra Rendered Draft A/V Sync & Pass-2 Review Skill

When **GPT-6.3 Astra** (in Codex Persistent Mode or ChatGPT) renders a draft video (`v1.mp4`), never publish it blindly—and never ask Astra to re-watch a full unchunked render in an open-ended loop. Follow this deterministic 3-step audit before issuing **at most one** targeted `v2.mp4` revision.

## Guardrails (Confirm With User First)
1. **Hard Revision Cap:** Limit Codex Persistent Mode self-review to **`<= 1` revision pass** after `v1.mp4` (`v1 -> local audit -> v2`).
2. **Non-Destructive Writes:** Never overwrite `v1.mp4`; always write fixes to `v2.mp4` with FFmpeg `-n` (no-clobber).
3. **Inspect the Rendered Export, Not Metadata:** Always probe the actual rendered MP4 file on disk.

## 3-Step Rendered Draft Audit

### Step 1: Run Deterministic A/V Sync, Black-Frame & Dead-Air Audit
Using the companion zero-dependency MCP/CLI (`astra-video-guard` v0.2.0):
```bash
node ./bin/astra-video-guard.mjs av-audit ./out/v1.mp4 --max-drift-ms 120 --json
```
Or directly with `ffprobe` + `ffmpeg`:
```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,pix_fmt,duration -of json ./out/v1.mp4
ffmpeg -hide_banner -i ./out/v1.mp4 \
  -vf "blackdetect=d=0.25:pix_th=0.10" \
  -af "silencedetect=noise=-35dB:d=0.40" \
  -f null -
```

### Step 2: Build a Bounded Timestamped Fix List for Astra Pass #2
Only feed Astra the structured defects found in Step 1:
- **A/V Duration Drift > `120ms`:** Re-cut with frame-accurate re-encoding (`-c:v libx264 -pix_fmt yuv420p -c:a aac -ar 48000 -shortest`) instead of `-c copy`.
- **Black Frames (`>= 0.25s`) at Splice Points:** Trim `0.15s`–`0.30s` across the boundary or verify exact keyframe seek order (`-ss` before `-i` vs accurate seek).
- **Trailing Dead Air (`>= 0.40s`):** Clamp output `-to` to the start of trailing silence.
- **9:16 Safe-Zone & Loudness:** Verify `-14 LUFS` (`<= -1.0 dBTP`) and overlay a `1080x1920` PNG check via https://shortscutai.com/calculators/shorts-safe-zone-checker (or `video-qc-mcp`).

### Step 3: Render `v2.mp4` Non-Destructively & Re-Verify
```bash
ffmpeg -n -i ./out/v1.mp4 -t <clean_end_sec> \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -shortest -movflags +faststart ./out/v2.mp4
```
Re-run `av-audit` on `./out/v2.mp4` and confirm `pass: true`.

## Prefer Zero-CLI Browser Finishing?
- **Fast animated captions, zooms & B-roll:** Submagic (https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki)
- **Multi-speaker podcasts & auto-reframing:** Vizard.ai (https://shortscutai.com/compare/gpt-6-3-astra-vs-opusclip-vizard)
