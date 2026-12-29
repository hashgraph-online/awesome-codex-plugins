---
name: claude-code-splitscreen-shorts-renderer
description: "Turn raw vertical talking-head takes into split-screen paper-board Shorts, Reels, and TikToks locally with Melvynx/video-agent-skills (MIT: Node.js + Chrome + FFmpeg + whisper.cpp, -14 LUFS, 1.15x pace) inside Claude Code."
license: MIT
upstream_projects:
  - https://github.com/Melvynx/video-agent-skills (MIT Claude Code video production & split-screen short-editing engine)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT 9:16 safe-zone & -14 LUFS QC MCP)
  - https://ffmpeg.org/ (Required local FFmpeg/FFprobe on PATH)
source: https://shortscutai.com/skills/claude-code-splitscreen-shorts-renderer
---

# Claude Code Split-Screen Shorts Renderer Skill (Melvynx MIT Engine)

Use this workflow when turning raw webcam, phone, or camera talking-head takes into deterministic **1080×1920 split-screen Shorts, Reels, or TikToks** locally—textured paper visual boards on top, speaker card beneath a fixed seam, pauses over `0.3s` removed, `1.15x` delivery pace, 1–3 word captions on the seam, and `-14 LUFS` voice mastering—using **Melvynx/video-agent-skills** (`MIT`, Node.js + Chrome + FFmpeg + `whisper.cpp`).

## Prerequisites & Guardrails (Confirm With User First)
1. **Local Runtime Check:** Verify Node.js, FFmpeg/FFprobe, and Chrome are available locally before running `/studio-setup`:
```bash
node -v && command -v ffmpeg && command -v ffprobe
```
2. **Confirm Write Paths:** Upstream skills create a `video-agent/` folder at the project root (`takes/`, `edits/`, `styles/`, `broll/`, `.env`). Confirm the target project directory with the user before initializing.
3. **Optional Paid Integrations Stay Opt-In:** Core rendering (`short-editing`, `youtube-editing`, `broll`, `steal`) runs locally with no subscription. Optional add-ons—Treg for Instagram/YouTube/TikTok publishing, an ElevenLabs API key for `/short-translate`, or Codex image generation—must NEVER be invoked or billed without explicit user confirmation.
4. **Non-Destructive Rule:** Keep raw source footage untouched inside `video-agent/takes/`; never overwrite or delete original takes.

## Step 1: Install `Melvynx/video-agent-skills` (MIT) in the Project Folder
Confirm with the user whether to install project-local (recommended) or global (`-g`):
```bash
npx skills add Melvynx/video-agent-skills -a claude-code
```
*(Manual fallback on macOS/Linux: `git clone https://github.com/Melvynx/video-agent-skills.git && mkdir -p .claude/skills && cp -r video-agent-skills/skills/* .claude/skills/`.)*

## Step 2: One-Time Studio & Style Calibration (`/studio-setup`)
Inside Claude Code in the project directory:
1. Run `/studio-setup` once (~15 minutes) to verify local dependencies (Node, Chrome, FFmpeg, `whisper.cpp`), initialize `video-agent/`, generate `voice.md`, and configure `video-agent/style.json` (accent color, light/dark/cream paper, fonts, captions, sound, and real tool logos previewed on sample footage).
2. To update colors, paper texture, captions, or sound later without altering the split-screen layout, run `/studio-setup style`.

## Step 3: Render a Split-Screen Short From a Raw Take (`/short-editing`)
1. Copy (do not move/delete) the raw phone, webcam, or camera take into `video-agent/takes/`.
2. Run `/short-editing` inside Claude Code (or `/editing` if continuing a video in progress).
3. Upstream renders the finished bundle to `video-agent/edits/short-<slug>/output/`:
   - `short-<slug>.mp4` (`1080×1920`, hard cuts across split/paper/camera views, synced HTML motion boards on exact spoken words, 1–3 word captions on the seam, pauses `> 0.3s` trimmed, `1.15x` pace, `-14 LUFS` voice)
   - `.srt` captions (portable into CapCut or Premiere Pro)
   - `post.md` ready-to-edit social copy
4. Optional local extensions:
   - Run `/broll` to index a local B-roll folder with FFmpeg contact sheets.
   - Run `/steal` on a reference reel to measure cut cadence, spectrogram SFX, and zoom pacing into `video-agent/styles/<name>.md`, then apply it via `/short-editing <take> style <name>`.

## Step 4: Independent Post-Render QC & Safe-Zone Verification
Always verify the rendered MP4 independently before posting:
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate -of compact ./video-agent/edits/short-<slug>/output/short-<slug>.mp4
ffmpeg -hide_banner -i ./video-agent/edits/short-<slug>/output/short-<slug>.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 10
```
- Confirm `1080×1920`, `yuv420p`, integrated loudness near `-14 LUFS`, and zero opening black frames or dead air at https://shortscutai.com/calculators/shorts-preflight-grader.
- Verify captions and split-screen lower-card framing stay outside platform UI dead zones at https://shortscutai.com/calculators/shorts-safe-zone-checker.

## Want Viral Captions & B-Roll Without Local Node/Chrome/FFmpeg Setup?
- **3-minute browser animated captions + auto B-roll:** https://shortscutai.com/tools/submagic
- **Multilingual cloud narration & voice dubbing (also pairs with `/short-translate`):** https://shortscutai.com/tools/elevenlabs
- **Automated YouTube/livestream clipping on web & iOS/Android:** https://shortscutai.com/tools/klap
