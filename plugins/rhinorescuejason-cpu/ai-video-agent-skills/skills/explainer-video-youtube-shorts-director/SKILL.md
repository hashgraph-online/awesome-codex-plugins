---
name: explainer-video-youtube-shorts-director
description: "Direct deterministic 1080p YouTube explainers (16:9) and vertical Shorts (9:16) locally with doorlessai/explainer-video (MIT, 133 Three.js/WebGL/Canvas templates) at $0 AI video API cost, then verify -14 LUFS loudness and safe-zone polish with FFmpeg."
license: MIT
upstream_projects:
  - https://github.com/doorlessai/explainer-video (MIT — 133 Three.js, WebGL & Canvas explainer video templates; pinned commit ec2b64028ac3716a5dda559dec6551c40c164ba5)
  - https://doorlessai.github.io/explainer-video/ (Live visual catalog of all 133 styles)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe for non-destructive -14 LUFS verification and remuxing)
source: https://shortscutai.com/skills/explainer-video-youtube-shorts-director
---

# Explainer Video (MIT) 133-Template 16:9 & 9:16 Local Animation Director Skill

Use this workflow when a creator or coding agent wants **deterministic 1080p animated explainers (`16:9`) or vertical Shorts (`9:16`)** with **crisp typography, accurate charts, and `$0` AI video generation API fees** using **`doorlessai/explainer-video` (MIT)** in Claude Code, Codex, Antigravity, or Cursor—followed by a non-destructive (`-n`) FFmpeg loudness and delivery audit.

## Prerequisites & Guardrails (Confirm With User First)
1. **Confirm Local Install & Dependencies:** Ask the user before cloning `doorlessai/explainer-video`, running `npm install`, or installing the skill globally via `npx skills add doorlessai/explainer-video`.
2. **Verify Runtime Tools:** Confirm `node`, `npm`, `ffmpeg`, and `ffprobe` are installed before launching headless Chromium / Canvas frame captures.
3. **Non-Destructive Exports Only:** Write mastered or repackaged deliverables to a dedicated `./exports/` folder using FFmpeg `-n` (no-clobber) so original renders are never overwritten.

## Step 1: Install `doorlessai/explainer-video` (MIT)
Choose the one-line `skills.sh` installer or clone the full MIT engine locally:

```bash
# Option A: One-line skill install (Claude Code / Codex / Cursor / Antigravity)
npx skills add doorlessai/explainer-video

# Option B: Manual local clone for full template & style customization
git clone https://github.com/doorlessai/explainer-video.git
cd explainer-video
npm install

# Connect the skill to your agent (run only the line for your tool)
# Claude Code: ln -s "$PWD/skills/explainer-video" ~/.claude/skills/explainer-video
# Codex/Cursor: ln -s "$PWD/skills/explainer-video" ~/.codex/skills/explainer-video
# Antigravity:  agy plugin install .
```

## Step 2: Lock Aspect Ratio, Style Template & Script Beat Budget
Before rendering, pick **one concrete style ID** from the 133-template catalog (`https://doorlessai.github.io/explainer-video/`) and lock the delivery format:
- **YouTube Long-Form / Launch (`16:9`, `1920x1080`):** e.g., `kurzgesagt-cosmos`, `wealth-scale-skyscraper`, `saas-spatial-tour`, or `macbook-3d-showcase`.
- **YouTube Shorts / Reels / TikTok (`9:16`, `1080x1920`):** Keep total runtime `25–55s`, front-load the visual payoff in `0.0s–2.5s`, and keep captions and key data labels clear of the bottom `24%` and right-side action buttons.

Example agent prompt after install:
```text
Using explainer-video, direct a 35-second 9:16 vertical Short (1080x1920, 30fps) in the wealth-scale-skyscraper style comparing $1M vs $1B in physical height, with narration, safe-zone captions, and 1080p MP4 export into ./exports/draft_9x16.mp4.
```

## Step 3: Non-Destructive `-14 LUFS` Loudness & Web-Playback Mastering
Once `explainer-video` renders `./exports/draft_9x16.mp4`, inspect its stream properties and (if loudness drifts from `-14 LUFS` or `+faststart` is missing) master cleanly without re-encoding video unless needed:

```bash
mkdir -p exports
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate -of compact exports/draft_9x16.mp4

# Normalize audio to -14 LUFS / -1.0 dBTP (video stream copied losslessly; -n protects existing files)
ffmpeg -n -hide_banner -i exports/draft_9x16.mp4 \
  -c:v copy \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart exports/final_9x16_lufs14.mp4
```

## Step 4: Verify Loudness, Opening Hook & Safe Zones Before Uploading
```bash
ffmpeg -hide_banner -i exports/final_9x16_lufs14.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 18
```
- Confirm integrated loudness (`I:`) sits near `-14.0 LUFS`, true peak `<= -1.0 dBFS`, and `pix_fmt=yuv420p`.
- Drop `exports/final_9x16_lufs14.mp4` into the 0-upload browser grader at https://shortscutai.com/calculators/shorts-preflight-grader to verify 0s–3s opening frames and 9:16 UI safe zones.

## Prefer Zero-Code Cloud Explainers or Instant Viral Caption Polish?
- **Explainer Video (MIT) vs Fliki & Submagic (Full Comparison):** https://shortscutai.com/compare/explainer-video-vs-fliki-submagic
- **Zero-code browser script-to-video + stock footage + multilingual voices:** https://shortscutai.com/tools/fliki
- **Animated viral captions, auto B-roll & SFX for 9:16 Shorts:** https://shortscutai.com/tools/submagic
- **Studio-grade dramatic narration for explainer videos:** https://shortscutai.com/tools/elevenlabs
