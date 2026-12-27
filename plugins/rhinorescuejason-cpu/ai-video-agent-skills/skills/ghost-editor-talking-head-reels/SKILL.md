---
name: ghost-editor-talking-head-reels
description: Guide a local macOS coding agent (Claude Code or Codex) to install and run kurbaitaev/ghost-editor (MIT) for multi-take talking-head Reel editing across 19 visual styles with safe-zone and loudness QA.
license: MIT
upstream_projects:
  - https://github.com/kurbaitaev/ghost-editor (MIT)
source: https://shortscutai.com/skills/ghost-editor-talking-head-reels
---

# Ghost Editor (MIT) Claude Code Talking-Head Reels Skill

When the user wants a **local, MIT-licensed AI talking-head Reel editor** inside **Claude Code** or **Codex** (raw multi-take `.mov`/`.mp4` in, finished stylized vertical Reel out), follow this runbook for **kurbaitaev/ghost-editor** (MIT).

## Prerequisites & Tradeoffs (Confirm With User First)
1. **Local Execution Required:** Ghost Editor operates on local video files via Homebrew/Python/FFmpeg (macOS focused) inside Claude Code or Codex—it cannot run inside hosted Claude.ai or ChatGPT web chat.
2. **Disk & Assets:** Asset library setup downloads ~60 MB of free Mixkit SFX/music and Microsoft MIT Fluent emoji via upstream `library_restore.py`.
3. **Optional Gemini API Key:** Presets work without an API key, but adding a free-tier `GEMINI_API_KEY` (stored in gitignored `.env`) unlocks B-roll relevance checks, local footage search, and reference-reel style matching. Inform the user that frames checked by Gemini are sent to Google.
4. **Rights & Non-Destructive Rule:** Never overwrite raw source recordings; only process footage the user owns or has permission to edit.

## 4-Step Setup & Reel Editing Runbook
1. **Clone Into Local Agent Skills Directory (With User Confirmation):**
   ```bash
   git clone https://github.com/kurbaitaev/ghost-editor ~/.claude/skills/ghost-editor
   # If using Codex, also symlink:
   mkdir -p ~/.codex/skills && ln -sfn ~/.claude/skills/ghost-editor ~/.codex/skills/ghost-editor
   ```
2. **Run Preflight Diagnostics & Restore Free Asset Pack:**
   ```bash
   bash ~/.claude/skills/ghost-editor/scripts/doctor.sh
   python3 ~/.claude/skills/ghost-editor/scripts/library_restore.py
   bash ~/.claude/skills/ghost-editor/scripts/doctor.sh   # confirm 0 missing
   ```
   Install any missing dependencies only after confirming commands with the user (prefer a virtual environment for Python packages).
3. **Pick One of 19 Named Editorial Styles (or Reference Reel):**
   - Ask the user which style fits their clip—for example: `Clean OS` (Apple-style phone talking head), `Caption News` (bold chunked keyword blocks), `Whiteboard` (split-screen live marker notes), `Kinetic doc` (high-contrast monochrome + red accent), `Step Deck`, `Product page`, `Data Story`, or `make my video look like <reference.mp4>`.
   - Review the visual cut-sheet preview before final export so failed spoken takes are cleanly dropped.
4. **Final Safe-Zone & Loudness Audit:**
   - Verify exported `9:16` Reels stay clear of TikTok/Shorts/Reels UI danger zones (top 14%, bottom 24%, right 17%) using [TikTok Safe-Zone Checker](https://shortscutai.com/calculators/tiktok-safe-zone-checker) or [Instagram Reels Safe-Zone Checker](https://shortscutai.com/calculators/instagram-reels-safe-zone-checker).
   - Check audio loudness (`-14 LUFS`, `<= -1.0 dBTP`) via `ffmpeg` loudnorm or our **ffmpeg-lufs-voiceover-mastering** Skill (https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering).

## Non-Technical / Cross-Platform Cloud Fallback
If the user is on Windows, works with a non-technical team, or wants 3-minute browser editing without CLI dependencies:
- **Dedicated talking-head captions, B-roll & SFX:** Submagic (https://shortscutai.com/compare/ghost-editor-vs-submagic)
- **Long YouTube / podcast auto-clipping:** Klap or Vizard.ai (https://shortscutai.com/compare/klap-vs-vizard)
