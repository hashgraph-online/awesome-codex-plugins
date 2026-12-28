---
name: shorts-safezone-ass-caption-engine
description: Engineer mathematically calibrated 1080x1920 (9:16) .ass kinetic captions with karaoke word highlights and dual-speaker colors locked outside YouTube Shorts, TikTok, and Instagram Reels UI danger zones, with automatic FFmpeg libass detection and safe sidecar fallback.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/podcast-srt-mcp (MIT Glama A-rated Podcast & SRT/ASS MCP)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Safe-Zone Proof MCP)
  - https://ffmpeg.org/ (Local FFmpeg burning / libass check)
source: https://shortscutai.com/skills/shorts-safezone-ass-caption-engine
---

# 9:16 Safe-Zone Kinetic .ASS Caption Engineering & libass QC Skill

When an AI agent or creator generates burned-in subtitles for **YouTube Shorts, TikTok, or Instagram Reels (`1080x1920`)**, default `SRT` burn-ins almost always land too low (buried behind captions/hashtags) or too far right (clipped by like/comment/share icons). Follow this exact `.ass` engineering standard.

## Safe-Zone Math for `1080x1920` (Strict Cross-Platform)
- **PlayRes:** `PlayResX: 1080`, `PlayResY: 1920`
- **Top Danger Zone:** `0px`–`269px` (top `14%` — search/tabs/camera)
- **Bottom Danger Zone:** `1459px`–`1920px` (bottom `24%` — title, handle, caption, audio pill)
- **Right Danger Zone:** `896px`–`1080px` (right `17%` — avatar, like, comment, share rail)
- **Safe Caption Anchor:** `Alignment=2` (bottom-center) with `MarginL=48`, `MarginR=190`, `MarginV=480` -> places text cleanly in the **`y ≈ 1180–1440px` sweet spot**!
- **Mobile Readability Rule:** Cap each cue to **`3–5 words` (`<= 28 chars`)** and **`<= 1.6s`** so eyes stay locked center-screen.

## 4-Step Safe-Zone .ASS Workflow

### Step 1: Generate Calibrated `.ass` Header + Dual-Speaker / Highlight Styles
Write `captions_safezone.ass` (or auto-generate from `.srt` via `podcast-srt-mcp`'s `export_safezone_ass` tool):
```ini
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ViralPop,Arial,74,&H00FFFFFF,&H0000D7FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,48,190,480,1
Style: SpeakerB,Arial,74,&H00FFE680,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,48,190,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.20,0:00:01.80,ViralPop,,0,0,0,,{\c&H0000D7FF&}STOP{\c&H00FFFFFF&} burying your captions
Dialogue: 0,0:00:01.85,0:00:03.40,SpeakerB,,0,0,0,,Keep MarginV at 480px
```
*(Note: ASS colors are BGR hex `&H00BBGGRR&`, so bright gold/yellow is `&H0000D7FF&`.)*

### Step 2: Check Local FFmpeg `libass` Support Before Burning
Many macOS Homebrew / minimal Linux FFmpeg builds omit `libass` (`ass`/`subtitles` filter). Always check first:
```bash
ffmpeg -hide_banner -filters | grep -E "\b(ass|subtitles)\b"
```
- **If `ass` filter is available:** Proceed to Step 3 to burn captions into a new MP4 (`-n` no-clobber).
- **If `ass` filter is missing:** Deliver the validated `captions_safezone.ass` sidecar cleanly (ready for CapCut/Premiere/DaVinci/Aegisub or a `libass`-enabled FFmpeg build) instead of failing mid-run.

### Step 3: Burn `.ass` Captions Non-Destructively (`-n`)
```bash
ffmpeg -n -i input_9x16.mp4 \
  -vf "ass=captions_safezone.ass" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a copy -movflags +faststart captioned_9x16.mp4
```

### Step 4: Visual Overlay Proof (Zero Guesswork)
Run `video-qc-mcp` (`render_safezone_proof`) or drop a frame into https://shortscutai.com/calculators/shorts-safe-zone-checker (also dedicated TikTok, YouTube Shorts, and Instagram Reels + 4:5 grid checkers) to visually confirm zero UI overlap.

## Want 20 Ready-to-Use Presets or 1-Click Cloud Captions?
- **20 pre-calibrated `.ass` presets + 4K transparent overlays ($15 one-time):** https://shortscutai.com/pro-pack
- **Zero-CLI animated captions + emojis + B-roll:** Submagic (https://shortscutai.com/compare/best-ai-caption-generators)
