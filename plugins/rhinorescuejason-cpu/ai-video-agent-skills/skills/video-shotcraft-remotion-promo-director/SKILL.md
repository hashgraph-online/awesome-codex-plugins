---
name: video-shotcraft-remotion-promo-director
description: "Direct cinematic, editable product promo videos in Remotion using Vincentwei1021/video-shotcraft (Apache-2.0, 124 shot recipe cards / 150 motion previews, beat sync & Motion Workbench), then audit and master exports to -14 LUFS via non-destructive FFmpeg."
license: MIT
upstream_projects:
  - https://github.com/Vincentwei1021/video-shotcraft (Apache-2.0 — 124 shot recipe cards, 150 motion previews, Ink Press template & Motion Workbench; pinned commit 7c8f06b6720833a48809f2201d8085b78fa4a486)
  - https://vincentwei1021.github.io/video-shotcraft/ (Interactive Gallery of all 150 shots)
  - https://www.remotion.dev/ (React video renderer — free for individuals and teams up to 3 people; company license required for 4+ person organizations)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe for non-destructive -14 LUFS mastering and 9:16 social checks)
source: https://shortscutai.com/skills/video-shotcraft-remotion-promo-director
---

# Video Shotcraft (Apache-2.0) 150-Shot Remotion Product Promo Director Skill

Use this workflow when a founder, developer, or coding agent wants **cinematic, frame-accurate product launch videos and feature promos** rendered in **Remotion**—using **`Vincentwei1021/video-shotcraft` (Apache-2.0)**'s library of **124 shot recipe cards (150 motion previews)**, beat-synced cutting, sound design, and Motion Workbench, followed by non-destructive (`-n`) FFmpeg delivery QC.

## Prerequisites & Guardrails (Confirm With User First)
1. **Confirm Local Install & Symlinks:** Ask the user before running `npx skills add Vincentwei1021/video-shotcraft`, cloning the repo, or linking into `~/.claude/skills/video-shotcraft` or `~/.codex/skills/video-shotcraft`.
2. **License Clarity:** `Vincentwei1021/video-shotcraft` is **Apache-2.0**. Its underlying renderer **Remotion** is free for individuals and teams up to 3 people, while organizations with 4+ people require a Remotion Company License—confirm team eligibility before shipping commercial renders.
3. **Non-Destructive Mastering:** Never overwrite Remotion's raw render (`out/promo.mp4`). Write normalized social masters into `./exports/` using FFmpeg `-n` (no-clobber).

## Step 1: Install `Vincentwei1021/video-shotcraft` (Apache-2.0)
```bash
# Option A: One-line install via skills.sh
npx skills add Vincentwei1021/video-shotcraft

# Option B: Manual clone + agent symlink
git clone https://github.com/Vincentwei1021/video-shotcraft.git
cd video-shotcraft
# Run only the symlink for your agent:
# Claude Code: ln -s "$(pwd)" ~/.claude/skills/video-shotcraft
# Codex:       ln -s "$(pwd)" ~/.codex/skills/video-shotcraft
```

## Step 2: Pick Verified Shot Cards From the 150-Shot Gallery
Instead of vague motion prompts, name concrete recipe cards from `https://vincentwei1021.github.io/video-shotcraft/` so your agent composes deterministic camera choreography:
- **Opening & Brand:** `text-as-mask`, `logo-shrink-wordmark-lockup`
- **Camera & 3D Depth:** `exploded-view`, `graze-face-tour`, `space-camera-moves`
- **Product Feature Reveals:** `spotlight-hero-card`, `deck-deal-flyin`, `row-embed`, `product-card-progressive-assemble`
- **Transitions & Kinetic Type:** `card-flock-tumble`, `flying-words`

Example fast-track prompts after install:
```text
Make a 30-second launch film for this repo with the Ink Press template using real page captures, beat sync, and sound design.
```
```text
Use the text-as-mask opening, exploded-view camera shot, and spotlight-hero-card close-up to cut a 25-second feature promo and export MP4.
```

## Step 3: Master Audio to `-14 LUFS` & Prepare Web/Social MP4 (Non-Destructive)
After Remotion exports `out/promo.mp4`, inspect resolution/frame rate and apply non-destructive `-14 LUFS` / `-1.0 dBTP` loudness normalization with `+faststart` for X, Product Hunt, YouTube, and Shorts:

```bash
mkdir -p exports
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate -of compact out/promo.mp4

ffmpeg -n -hide_banner -i out/promo.mp4 \
  -c:v copy \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart exports/promo_master_lufs14.mp4
```

## Step 4: Verify Loudness & Pre-Flight Read-Back
```bash
ffmpeg -hide_banner -i exports/promo_master_lufs14.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 18
```
- Confirm integrated loudness (`I:`) sits near `-14.0 LUFS`, true peak `<= -1.0 dBFS`, and `pix_fmt=yuv420p`.
- If cutting a 9:16 vertical promo for YouTube Shorts, Reels, or TikTok, run `exports/promo_master_lufs14.mp4` through https://shortscutai.com/calculators/shorts-preflight-grader to verify safe-zone margins and opening motion.

## Need Zero-Code Viral Captions, Voiceovers, or Cloud Explainers?
- **Viral animated captions, auto B-roll & SFX for product Shorts:** https://shortscutai.com/tools/submagic
- **Fast cloud narration & script-to-video promos without React/Remotion:** https://shortscutai.com/tools/fliki
- **Studio-grade launch voiceovers:** https://shortscutai.com/tools/elevenlabs
- **Compare local code explainers vs cloud studios:** https://shortscutai.com/compare/explainer-video-vs-fliki-submagic
