---
name: podcast-splitscreen-916-reframe
description: Convert 16:9 two-speaker podcasts and interviews into 1080x1920 (9:16) stacked split-screen Shorts locally with FFmpeg—probing dimensions first, cropping left/right speakers to 1080x960 halves with a center divider, mastering to -14 LUFS, and verifying safe-zone framing non-destructively (-n).
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Video QC & 9:16 Safe-Zone MCP)
  - https://github.com/rhinorescuejason-cpu/podcast-srt-mcp (MIT Glama A-rated Podcast & SRT/ASS MCP)
source: https://shortscutai.com/skills/podcast-splitscreen-916-reframe
---

# Podcast 16:9 to 9:16 Stacked Split-Screen Reframe & Safe-Zone Skill

When the user has a widescreen `16:9` two-person podcast, remote interview (Zoom/Riverside/StreamYard), or side-by-side studio clip and wants a clean **`1080x1920` (`9:16`) stacked split-screen Short** locally with zero watermarks, follow this deterministic FFmpeg runbook.

## Prerequisites & Guardrails (Confirm With User First)
1. **Local CLI Tools:** Verify `ffmpeg` and `ffprobe` are on `PATH`.
2. **Confirm Layout Mode:** Ask whether the source is a **2-speaker side-by-side layout** (left half = Speaker A, right half = Speaker B) or a **single-speaker wide shot** (use center 9:16 crop fallback instead of stacking).
3. **Non-Destructive Writes:** Always pass `-n` (no-clobber) and write outputs under `./split_work/`—never overwrite the original master.
4. **Face Framing Rule:** Before rendering a full batch, extract 1 preview frame to confirm neither speaker's forehead or chin is clipped by the `1080x960` crop window.

## 4-Step Deterministic Split-Screen Pipeline

### Step 1: Probe Source Resolution, Aspect Ratio & Audio
```bash
ffprobe -v error -show_entries format=duration -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate -of json input_podcast.mp4
```
Confirm the video stream is landscape (`width > height`, e.g., `1920x1080`). For `1920x1080` side-by-side footage, each speaker half is `960x1080`; cropping to `960x854` (ratio `9:8`, matching `1080x960`) avoids any horizontal stretching!

### Step 2: Render a 1-Frame Alignment Proof First
Test the exact split crop on frame `t=2s` before encoding the full clip:
```bash
mkdir -p split_work
ffmpeg -n -ss 00:00:02 -i input_podcast.mp4 -frames:v 1 \
  -filter_complex "
    [0:v]crop=iw/2:min(ih\,iw*4/9):0:(ih-min(ih\,iw*4/9))/2,scale=1080:960:flags=lanczos,setsar=1[top];
    [0:v]crop=iw/2:min(ih\,iw*4/9):iw/2:(ih-min(ih\,iw*4/9))/2,scale=1080:960:flags=lanczos,setsar=1[bot];
    [top][bot]vstack=inputs=2,drawbox=x=0:y=957:w=1080:h=6:color=black@0.85:t=fill[v]
  " -map "[v]" split_work/frame_check.png
```
- Inspect `split_work/frame_check.png` (or pass it to `video-qc-mcp`'s `render_safezone_proof`) to verify both faces sit cleanly inside the top and bottom halves.

### Step 3: Render Final 1080×1920 Split-Screen Master With -14 LUFS Audio
```bash
ffmpeg -n -i input_podcast.mp4 \
  -filter_complex "
    [0:v]crop=iw/2:min(ih\,iw*4/9):0:(ih-min(ih\,iw*4/9))/2,scale=1080:960:flags=lanczos,setsar=1[top];
    [0:v]crop=iw/2:min(ih\,iw*4/9):iw/2:(ih-min(ih\,iw*4/9))/2,scale=1080:960:flags=lanczos,setsar=1[bot];
    [top][bot]vstack=inputs=2,drawbox=x=0:y=957:w=1080:h=6:color=black@0.85:t=fill[v]
  " \
  -map "[v]" -map 0:a:0 \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart split_work/podcast_split_9x16.mp4
```

### Step 4: Place Subtitles on the Safe Seam & Run Pre-Publish QC
1. **Seam Caption Sweet Spot:** On stacked `1080x1920` split-screens, anchor `.ass` captions near the center divider (`y ≈ 920–1040px`, i.e., `Alignment=5` or `MarginV=820`)—so captions never cover either speaker's face AND stay miles clear of TikTok/Shorts bottom UI (`bottom 24%`).
2. **Verify Stream & Loudness:**
   ```bash
   ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,pix_fmt -show_entries format=duration -of json split_work/podcast_split_9x16.mp4
   ```
   Verify `1080x1920`, `yuv420p`, and `-14 LUFS` (or run `video-qc-mcp` / https://shortscutai.com/calculators/shorts-safe-zone-checker).

## Prefer Automatic Browser Face-Tracking for 3+ Guests?
- **Multi-speaker podcasts with dynamic camera switching:** Vizard.ai (https://shortscutai.com/compare/opusclip-vs-vizard)
- **Fast animated word-by-word captions & B-roll:** Submagic (https://shortscutai.com/compare/klap-vs-submagic)
- **Compare open-source vs cloud clippers:** https://shortscutai.com/compare/neonclipping-peakcut-vs-opusclip-klap-vizard
