---
name: freefall-skydive-screen-tutorial-to-shorts
description: Convert macOS voice-and-screen agent recordings (Freefall Guide/Background mode or OpenAI Skydive) into crisp 9:16 Shorts, Reels & X tutorial videos locally with FFmpeg focus-zooms, -14 LUFS mastering, safe-zone framing, and video-qc-mcp verification (-n).
license: MIT
upstream_projects:
  - https://github.com/walidboulanouar/freefall (MIT open-source alternative to OpenAI Skydive with MCP server)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Video QC & 9:16 Safe-Zone MCP)
  - https://github.com/rhinorescuejason-cpu/social-video-packager-mcp (MIT Glama A-rated 4-Platform Packager MCP)
source: https://shortscutai.com/skills/freefall-skydive-screen-tutorial-to-shorts
---

# Freefall & OpenAI Skydive Screen Tutorial to 9:16 Shorts Pipeline

When a user records a macOS software walkthrough using **Freefall** (`walidboulanouar/freefall`, Guide or Background mode) or **OpenAI Skydive** and wants to publish a crisp, high-retention **9:16 vertical tutorial** for **YouTube Shorts, Instagram Reels, TikTok, or X** without leaking private desktop windows or blurry UI fonts, follow this deterministic workflow.

## Pre-Flight Privacy & Capture Guardrails
1. **Mask Sensitive Windows First:** Before recording with Freefall, enable **Private mode** (single app window only) or pass `--exclude-app <bundle-id>` so email, chat, API keys, and financial apps never appear in the recording.
2. **Keep Dry-Run / Guide Mode for Live Demos:** Use Freefall's **Guide mode** (visual pointers and spoken explanation, zero unintended clicks) when filming tutorials so nothing destructive runs on camera.
3. **Non-Destructive Outputs Only:** Always pass `-n` (no-clobber) to FFmpeg and write derivatives into `./shorts_tutorial_out/`.
4. **Preserve UI Sharpness:** Always scale desktop captures with `flags=lanczos`, `yuv420p`, and `-crf 17`–`18` so small menus and terminal text stay legible on phones.

## Optional Multi-MCP Setup (Claude Code / Codex / Cursor)
Chain Freefall's local desktop agent with ShortsCutAI's Glama A-rated media verification servers:
```bash
# 1. Freefall local desktop MCP (requires Freefall installed locally)
claude mcp add freefall -- freefall mcp

# 2. Pre-publish video QC & 9:16 safe-zone visual proof
git clone https://github.com/rhinorescuejason-cpu/video-qc-mcp
claude mcp add video-qc -- node ./video-qc-mcp/bin/video-qc-mcp.mjs --mcp

# 3. Platform-specific Shorts / Reels / X packaging
git clone https://github.com/rhinorescuejason-cpu/social-video-packager-mcp
claude mcp add social-packager -- node ./social-video-packager-mcp/bin/social-video-packager-mcp.mjs --mcp
```

## 4-Step Local Tutorial-to-Shorts Pipeline

### Step 1: Inspect Recording & Flag Dead-Air Wait Gaps
Desktop agents often pause 1–3 seconds while a model plans. Detect dead-air gaps so you know where to trim or tighten pacing:
```bash
ffprobe -v error -show_entries format=duration -show_entries stream=codec_type,codec_name,width,height,r_frame_rate -of json raw_freefall_demo.mov
ffmpeg -hide_banner -i raw_freefall_demo.mov -af "silencedetect=noise=-35dB:d=0.50" -f null -
```

### Step 2: Build a Legible 9:16 Vertical Tutorial With Timed UI Focus Zoom
Place the 16:9 capture cleanly inside the central safe zone (`y=430px`, safely below YouTube/TikTok top `14%` chrome and above bottom `24%` caption bars), with a `1.45x` punch-in focus zoom on the active UI area during key action windows (adjust `between(t,4,10)` and `x/y` offsets to match your screen region):
```bash
mkdir -p shorts_tutorial_out
ffmpeg -n -i raw_freefall_demo.mov \
  -filter_complex "
    color=c=#0d1117:s=1080x1920:r=30[bg];
    [0:v]fps=30,split=2[src_base][src_zoom];
    [src_base]scale=980:552:force_original_aspect_ratio=decrease:flags=lanczos,pad=980:552:(ow-iw)/2:(oh-ih)/2:color=#0d1117,setsar=1[base];
    [src_zoom]crop=w='trunc(iw/1.45/2)*2':h='trunc(ih/1.45/2)*2':x='trunc(iw*0.12/2)*2':y='trunc(ih*0.10/2)*2',scale=980:552:force_original_aspect_ratio=decrease:flags=lanczos,pad=980:552:(ow-iw)/2:(oh-ih)/2:color=#0d1117,setsar=1[zoom];
    [base][zoom]overlay=0:0:enable='between(t,4,10)'[ui];
    [bg][ui]overlay=(W-w)/2:430:shortest=1[v]
  " \
  -map "[v]" -map "0:a?" \
  -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart shorts_tutorial_out/tutorial_9x16_master.mp4
```
*(Note: Always quote `"0:a?"` in zsh so the shell does not glob `?`. If the capture has no mic track, omit `-af` / `-c:a` and pass `-an`, then add clean narration with ElevenLabs, Fish Audio, or local VoxCPM2.)*

### Step 3: Export Platform-Ready Variants (X Phoenix <=40fps & Shorts First-3s Check)
- For **X (Twitter) Phoenix** native video (<=40fps, `yuv420p`, `-14 LUFS`) or **Instagram Reels** (4:5 `1080x1350` profile cover PNG), run `social-video-packager-mcp` (`pack_x_native_video` / `pack_ig_reels_loop`).
- Verify the first 3 seconds visually with `audit_shorts_first_3s` or `video-qc-mcp`'s `render_safezone_proof` before uploading.

### Step 4: Verify Safe Zones & Caption Placement
- Check your rendered frame interactively at https://shortscutai.com/calculators/shorts-safe-zone-checker (and preview viral caption styles at https://shortscutai.com/calculators/viral-captions-style-previewer).

## Prefer Zero-CLI Editing & Studio Voiceovers?
- **Full comparison (Freefall vs OpenAI Skydive for creators):** https://shortscutai.com/compare/freefall-vs-openai-skydive-for-video-creators
- **3-minute Shorts captions & dynamic zooms:** Submagic (https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki)
- **Auto-clipping long tutorials into Shorts:** Vizard.ai (https://shortscutai.com/compare/gpt-6-3-astra-vs-opusclip-vizard)
- **Voiceover cost calculator (ElevenLabs vs Fish Audio):** https://shortscutai.com/calculators/ai-voiceover-cost-calculator
