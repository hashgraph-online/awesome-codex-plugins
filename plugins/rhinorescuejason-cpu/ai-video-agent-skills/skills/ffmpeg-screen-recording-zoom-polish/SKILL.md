---
name: ffmpeg-screen-recording-zoom-polish
description: Polish raw desktop screen recordings (Clipy, OBS, QuickTime) into launch-grade 16:9 and 9:16 SaaS product demos locally with FFmpeg—adding gradient backdrop framing, timed UI zoom punch-ins, dead-air detection, and -14 LUFS voice mastering non-destructively (-n).
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Video QC MCP)
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT GPT-6.3 Astra A/V Sync Audit MCP)
source: https://shortscutai.com/skills/ffmpeg-screen-recording-zoom-polish
---

# Screen Recording to Launch-Grade SaaS Demo Polish (FFmpeg) Skill

When a developer or founder records a raw screen walkthrough (via **Clipy**, **QuickTime**, or **OBS**) and wants a crisp, Screen-Studio-style launch video for **Show HN, Product Hunt, GitHub READMEs, X, or YouTube Shorts** without paying for proprietary GUI renderers, follow this deterministic FFmpeg runbook.

## Prerequisites & Guardrails
1. **Local Binaries:** Confirm `ffmpeg` and `ffprobe` are installed.
2. **Never Blur UI Text:** Always use `flags=lanczos` when scaling screen captures and export H.264 `-crf 16`–`18` (`-pix_fmt yuv420p`) so code and UI fonts stay razor sharp.
3. **Non-Destructive Writes:** Always pass `-n` (no-clobber) and render into `./demo_work/`.
4. **Privacy Redaction Check:** Remind the user to confirm no API keys, private tabs, or emails appear in the raw capture before publishing.

## 4-Step Deterministic Demo Polish Pipeline

### Step 1: Probe Capture Specs & Detect Dead-Air Pauses
```bash
ffprobe -v error -show_entries format=duration -show_entries stream=codec_type,codec_name,width,height,r_frame_rate -of json raw_demo.mp4
ffmpeg -hide_banner -i raw_demo.mp4 -af "silencedetect=noise=-35dB:d=0.45" -f null -
```
Note long silent gaps (`> 0.8s`) where you waited for a build or page load so you can trim or speed them up.

### Step 2: Frame Capture on a Branded Canvas With Timed Punch-In Zoom (16:9 1920×1080)
Place the recording inside a sleek dark slate backdrop (`1920x1080`) with `60px` outer breathing room, and execute a clean `1.35x` punch-in zoom on the top-left/center UI window between `t=3s` and `t=7s` (adjust coordinates `x,y` to match your target UI button/panel):
```bash
mkdir -p demo_work
ffmpeg -n -i raw_demo.mp4 \
  -filter_complex "
    color=c=#0b1020:s=1920x1080:r=30[bg];
    [0:v]fps=30,split=2[src_base][src_zoom];
    [src_base]scale=1760:990:force_original_aspect_ratio=decrease:flags=lanczos,pad=1760:990:(ow-iw)/2:(oh-ih)/2:color=#0b1020,setsar=1[base];
    [src_zoom]crop=w='trunc(iw/1.35/2)*2':h='trunc(ih/1.35/2)*2':x='trunc(iw*0.10/2)*2':y='trunc(ih*0.08/2)*2',scale=1760:990:force_original_aspect_ratio=decrease:flags=lanczos,pad=1760:990:(ow-iw)/2:(oh-ih)/2:color=#0b1020,setsar=1[zoom];
    [base][zoom]overlay=0:0:enable='between(t,3,7)'[fg];
    [bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[v]
  " \
  -map "[v]" -map "0:a?" \
  -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart demo_work/launch_demo_16x9.mp4
```
*(Tip: If the screen capture has no narration track yet, drop `-af ... -c:a ...` and add `-an`, then voice it with ElevenLabs, Fish Audio, or local VoxCPM2.)*

### Step 3: Export a Matching 9:16 Vertical Teaser (1080×1920) for Shorts / TikTok / Reels
Frame the crisp UI window in the upper-middle safe zone (`y=420px`) over the branded backdrop, leaving room above for a headline banner and below for captions—clear of top `14%`, bottom `24%`, and right `17%` UI danger zones:
```bash
ffmpeg -n -i demo_work/launch_demo_16x9.mp4 \
  -filter_complex "
    color=c=#0b1020:s=1080x1920:r=30[vbg];
    [0:v]scale=980:-2:flags=lanczos[win];
    [vbg][win]overlay=(W-w)/2:460:shortest=1[v916]
  " \
  -map "[v916]" -map "0:a?" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a copy -movflags +faststart demo_work/launch_demo_9x16.mp4
```

### Step 4: Verify Crispness, Loudness & Safe Zones
- Run `ffprobe` or `video-qc-mcp` (`inspect_video` + `render_safezone_proof`) to confirm `yuv420p`, `-14 LUFS`, and zero caption/UI overlap.
- Preview 9:16 safe-zone margins free at [Shorts Safe-Zone Checker](https://shortscutai.com/calculators/shorts-safe-zone-checker).

## Prefer Zero-CLI Demo Editing or Studio Voiceovers?
- **Transcript-driven demo editing:** Descript (https://shortscutai.com/compare/opusclip-vs-descript)
- **3-minute Shorts captions & zooms:** Submagic (https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki)
- **Voiceover cost breakdown (ElevenLabs vs Fish Audio):** https://shortscutai.com/calculators/ai-voiceover-cost-calculator
