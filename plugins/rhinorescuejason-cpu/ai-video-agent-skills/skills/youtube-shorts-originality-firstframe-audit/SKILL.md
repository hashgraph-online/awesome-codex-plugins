---
name: youtube-shorts-originality-firstframe-audit
description: Audit YouTube Shorts locally via FFmpeg for 2026 first-3-second swipe-away killers (black frames, dead air), render a 4-frame 0s-3s visual hook strip PNG, strip residual metadata, and export clean 1080x1920 H.264/AAC -14 LUFS Shorts (-n).
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/social-video-packager-mcp (MIT 4-platform FFmpeg MCP)
source: https://shortscutai.com/skills/youtube-shorts-originality-firstframe-audit
---

# YouTube Shorts 2026 Originality & First-3-Second Hook Audit Skill

YouTube Shorts' late-2026 algorithm prioritizes **low swipe-away rate in the first 3 seconds**, **strong completion in the 22–45s sweet spot**, and **originality compliance** (watermarked TikTok/CapCut re-uploads and static black-frame openings are throttled immediately). Run this local FFmpeg pre-flight check before uploading.

## Overview
- **First-3-Second Visual Strip:** Renders a 4-panel PNG showing frames across `0.0s–3.0s` so you (or a vision agent) can verify immediate visual motion and zero clipped hook text.
- **Opening Dead-Air & Black-Frame Scan:** Runs `blackdetect` and `silencedetect` on the opening `3.2s` to catch accidental fade-ins or pauses that spike swipe-aways.
- **Clean Native Shorts Packaging:** Strips foreign source metadata (`-map_metadata -1`), enforces `1080×1920`, `H.264`, `yuv420p`, `AAC -14 LUFS`, and `+faststart`.

## When to Use
- Auditing any Short before uploading to YouTube Studio.
- Converting repurposed podcast/talking-head clips so they open with immediate audio/visual energy and zero platform watermarks.

## Prerequisites
```bash
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && ffmpeg -version | head -n 1
```

## How It Works (3-Step Local Shorts Pre-Flight)

### Step 1: Scan First 3.2 Seconds for Black Frames & Opening Silence
```bash
ffmpeg -t 3.2 -i draft_short.mp4 -vf "blackdetect=d=0.12:pix_th=0.10" -af "silencedetect=noise=-35dB:d=0.25" -f null - 2>&1 | grep -E "black_start|silence_|Duration"
```
- **Rule:** If `black_start:0` or `silence_start:0` appears for `>0.25s`, trim the dead lead-in before publishing!

### Step 2: Export a 4-Frame Opening Hook Strip (`0s–3s`) for Instant Review
```bash
mkdir -p yt_shorts_out
ffmpeg -n -t 3.0 -i draft_short.mp4 \
  -vf "fps=1.34,scale=270:-2,tile=4x1:padding=8:color=0x111318" \
  -frames:v 1 yt_shorts_out/first3s_hook_strip.png
```
Inspect `yt_shorts_out/first3s_hook_strip.png`: confirm frame #1 has an active subject/hook, zero third-party corner watermarks, and text stays clear of the bottom `22%` (`422px`) and right `16%` (`173px`).

### Step 3: Export Clean, Metadata-Stripped YouTube Shorts Master (`-n` Safe)
```bash
ffmpeg -n -i draft_short.mp4 \
  -map_metadata -1 \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p" \
  -c:v libx264 -profile:v high -crf 20 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart yt_shorts_out/youtube_short_ready.mp4
```

## Examples
- **Opening silence detected (`0.00s` to `0.65s`):** Pass `-ss 0.60` before `-i draft_short.mp4` in Step 3 so the voiceover starts on frame 1.
- **Title packaging:** Keep the YouTube Shorts title `<= 58` characters so it never truncates on mobile feeds.

## Limitations
- Cannot legally grant rights to third-party copyrighted footage; stripping container metadata only cleans accidental export tags—always add genuine original commentary, visuals, or editing.

## Safety and Side Effects
- Non-destructive (`-n`): writes only inside `./yt_shorts_out/` and never touches `draft_short.mp4`.

## Sources and Related Skills
- **Free YouTube Shorts Safe-Zone Checker:** https://shortscutai.com/calculators/youtube-shorts-safe-zone-checker
- **Free YouTube Title & Thumbnail Mobile Previewer:** https://shortscutai.com/calculators/youtube-thumbnail-previewer
- **Companion MCP Server:** https://github.com/rhinorescuejason-cpu/social-video-packager-mcp
