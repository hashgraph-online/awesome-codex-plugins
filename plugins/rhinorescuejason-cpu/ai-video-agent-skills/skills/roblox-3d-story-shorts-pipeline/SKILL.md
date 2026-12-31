---
name: roblox-3d-story-shorts-pipeline
description: "Build and render narrated 9:16 procedural 3D Roblox-style story Shorts locally with Three.js and Remotion using Clara-Vale-Studio/roblox-animation (Apache-2.0)—no Blender, Roblox Studio, or AI video API required."
license: MIT
upstream_projects:
  - https://github.com/Clara-Vale-Studio/roblox-animation (Apache-2.0 Three.js + Remotion procedural 3D story shorts studio)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT 9:16 safe-zone & -14 LUFS QC MCP)
  - https://ffmpeg.org/ (Required local FFmpeg/FFprobe on PATH)
source: https://shortscutai.com/skills/roblox-3d-story-shorts-pipeline
---

# Procedural 3D Roblox-Style Story Shorts Pipeline Skill (Three.js + Remotion)

Use this workflow when turning a short suspense, mystery, or narrative script into a **vertical 9:16 narrated 3D blocky-character Short** entirely with code using **Clara-Vale-Studio/roblox-animation** (`Apache-2.0`)—Three.js builds every 3D scene and Remotion renders the final MP4 locally with zero Blender, Roblox Studio, or cloud AI video subscription.

## Prerequisites & Guardrails (Confirm With User First)
1. **Verified Local Toolchain (macOS / Linux):** Requires Bash, Node.js `22+` and `npm`, Python `3.12` with `venv`, `ffmpeg` + `ffprobe`, and a WebGL-capable Chrome binary:
```bash
node -v && python3 --version && command -v ffmpeg && command -v ffprobe
```
*(macOS Homebrew install if missing: `brew install node python@3.12 ffmpeg && brew install --cask google-chrome`.)*
2. **Non-Destructive Exports:** Preserve existing `projects/<SLUG>/` directories, `script.txt`, and `audio/voice.wav`. Never pass `--overwrite` unless the user explicitly confirms `<SLUG>` is a disposable draft.
3. **Browser & First-Run Downloads:** Confirm before running `install.sh` because the first setup installs npm/Python packages and Remotion may download a headless browser binary if local Chrome is not passed.

## Step 1: Install the Studio for Your Agent
Clone `Clara-Vale-Studio/roblox-animation` (`Apache-2.0`) and run ONE matching target installer:
```bash
git clone https://github.com/Clara-Vale-Studio/roblox-animation.git
cd roblox-animation
# Pick ONE matching your coding agent:
bash install.sh codex        # ~/.agents/skills/roblox-animation
bash install.sh claude       # ~/.claude/skills/roblox-animation
bash install.sh both         # Codex + Claude Code
bash install.sh antigravity  # Workspace .agents/skills/roblox-animation
bash install.sh studio       # Standalone CLI studio only
```

## Step 2: Smoke-Test With the Zero-API-Key Sample Project (`echo`)
Before writing a custom story, verify the local WebGL + Remotion render pipeline using the bundled sample project (`template/projects/echo` — *The Last Bus*, `110.6s`, `85` shots, `540×960`, `30fps`, `18` bundled SFX, `music/last-bus.flac`, and caption font—requires zero AI/TTS API keys):
```bash
.venv/bin/python scripts/produce.py echo --reuse
```

## Step 3: Stage, Storyboard-Audit & Render a Custom Story Short
1. **Quick script-to-MP4 prototype (Edge TTS):**
```bash
.venv/bin/python scripts/produce.py SLUG --script /absolute/path/story.txt --edge
```
2. **Production workflow (inspect storyboard beats BEFORE full render):**
   - Run `produce.py` with `--prepare-only` first to build narration, word timings, and `projects/SLUG/storyboard.json`.
   - Render low-scale JPEG contact frames to inspect hands, props, cropped heads, and reveal readability (on macOS with local Chrome, pass `--browser-executable="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`):
```bash
npx remotion render src/index.ts Final out/SLUG-board \
  --props=projects/SLUG/storyboard.json \
  --sequence --image-format=jpeg --scale=0.4 \
  --gl=angle --concurrency=3 --timeout=180000
```
   - Fix framing in `direction.json`, then render the final MP4 with `--reuse` (or `--reuse --remix` when adjusting only the audio/piano mix against an already-rendered picture track; add `--no-music` for dry delivery):
```bash
.venv/bin/python scripts/produce.py SLUG --reuse
```
   - Deliver `out/SLUG.mp4` (never `*-picture.mp4`, which is the silent intermediate).

## Step 4: Temporal Artifact Check, Loudness & Safe-Zone QA
1. Run upstream's frame-to-frame temporal checker and inspect `projects/SLUG/audit.json`, `frames.jpg`, `beats.md`, and `temporal.json`:
```bash
.venv/bin/python scripts/temporal.py projects/SLUG out/SLUG.mp4 projects/SLUG/temporal.json
```
2. Audit final codecs and `-14 LUFS` loudness independently:
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate -of compact ./out/SLUG.mp4
ffmpeg -hide_banner -i ./out/SLUG.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 10
```
3. Drop `out/SLUG.mp4` into https://shortscutai.com/calculators/shorts-preflight-grader to verify 0s–3s opening frames, loudness, and 9:16 safe-zone overlap locally before uploading.

## Prefer Commercial Storytelling Voices or Zero-Code Faceless Shorts?
- **Studio-grade multi-character narration & commercial voice rights:** https://shortscutai.com/tools/elevenlabs
- **Lower-cost expressive cloud narration API:** https://shortscutai.com/tools/fish-audio
- **No-code script-to-Short faceless video generator:** https://shortscutai.com/tools/fliki
- **Fast viral captions & B-roll finishing:** https://shortscutai.com/tools/submagic
