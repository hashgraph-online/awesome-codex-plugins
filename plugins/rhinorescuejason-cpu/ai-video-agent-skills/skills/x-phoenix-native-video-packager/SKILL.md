---
name: x-phoenix-native-video-packager
description: Transcode local videos into crisp X (Twitter) Phoenix 2026 native specs (H.264 High, yuv420p, <=40fps, -14 LUFS, +faststart, <=512MB check, -n no-clobber) and format link-free Post #1 + self-reply URL for maximum dwell time.
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/social-video-packager-mcp (MIT 4-platform FFmpeg MCP)
source: https://shortscutai.com/skills/x-phoenix-native-video-packager
---

# X (Twitter) Phoenix 2026 Native Video & Thread Packager Skill

X's open-source **Phoenix** ranking architecture heavily favors **dwell time**, **native video watch completion**, and **meaningful replies**, while penalizing posts that push users off-platform with external links in Post #1. Technically, X also aggressively re-encodes videos exceeding `40 fps` or using `10-bit` pixel formats (`yuv420p10le`), turning crisp screen recordings into blurry artifacts. Use this local FFmpeg runbook to ship razor-sharp native X videos.

## Overview
- **Anti-Muddy X Encoding:** Clamps frame rate to `30 fps` (`<= 40 fps` ceiling), forces `H.264 High Level 4.1` + `yuv420p` + `+faststart`, caps landscape at `1280px` wide (or vertical at `1080px` wide), and masters audio to `-14 LUFS`.
- **512 MB Compliance Check:** Verifies final file size via `ffprobe`/`stat` so standard uploads never bounce.
- **Phoenix Thread Structure:** Separates native media & value into Post #1 (zero external URLs) and places the destination link cleanly inside Self-Reply #2.

## When to Use
- Uploading coding demos, product launches, AI tool clips, or Shorts repurposes natively to X (Twitter).
- Fixing screen recordings (e.g., macOS 60fps Retina `.mov`) that look blurry or fail to upload on X.

## Prerequisites
```bash
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && ffmpeg -version | head -n 1
```

## How It Works (3-Step Local X Video Packager)

### Step 1: Transcode to Crisp X-Native Spec (Landscape `<=1280w` or Vertical `<=1080w`, `-n` Safe)
For landscape screen recordings (`16:9`):
```bash
mkdir -p x_video_out
ffmpeg -n -i demo_source.mov \
  -vf "scale='min(1280,iw)':-2:flags=lanczos,fps=30" \
  -c:v libx264 -profile:v high -level 4.1 -crf 20 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart x_video_out/x_native_landscape.mp4
```
*(For vertical `9:16` clips, change `min(1280,iw)` to `min(1080,iw)`. If the source has no audio track, replace `-af ... -c:a aac ...` with `-an`.)*

### Step 2: Verify Codec, FPS, Pixel Format & `<= 512 MB` Ceiling
```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,pix_fmt,width,height,avg_frame_rate -show_entries format=size \
  -of default=noprint_wrappers=1 x_video_out/x_native_landscape.mp4
```
Confirm: `codec_name=h264`, `pix_fmt=yuv420p`, `avg_frame_rate=30/1` (`<= 40`), and `size <= 536870912` bytes.

### Step 3: Structure Post #1 + Self-Reply #2 for Phoenix Dwell Time
- **Post #1 (Native Video, ZERO external URLs):** Open with a concrete outcome + attach `x_native_landscape.mp4` + 2–3 scannable bullet points + end with a discussion prompt to invite replies.
- **Self-Reply #2 (Posted immediately under Post #1):** Drop the GitHub repo, live demo, or landing page URL cleanly.

## Examples
- **macOS 60fps 4K Retina demo (`240 MB`):** Encoded down to crisp `1280×720` `30fps` `yuv420p` (`~14 MB`), uploads in seconds, and stays razor-sharp in X's timeline player.

## Limitations
- X Premium/Verified tiers allow longer runtimes and larger files, but keeping clips under `<= 512 MB` and `30 fps` ensures fast playback and universal upload compatibility across all accounts.

## Safety and Side Effects
- Non-destructive (`-n`): writes only to `./x_video_out/` and never touches original recordings.

## Sources and Related Skills
- **Companion MCP Server (`pack_x_native_video`):** https://github.com/rhinorescuejason-cpu/social-video-packager-mcp
- **Free Screen Recording Auto-Zoom Skill:** https://shortscutai.com/skills/ffmpeg-screen-recording-zoom-polish
