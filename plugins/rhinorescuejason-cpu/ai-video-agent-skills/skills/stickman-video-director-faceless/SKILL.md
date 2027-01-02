---
name: stickman-video-director-faceless
description: Guide an agent to install kaomei/stickman-video-director (MIT) and produce animated stickman faceless YouTube videos via Model Engine or Code Engine.
license: MIT
upstream_projects:
  - https://github.com/kaomei/stickman-video-director (MIT)
source: https://shortscutai.com/skills/stickman-video-director-faceless
---

# Stickman Video Director Faceless Animation Skill

When the user wants **animated stickman storytelling** for a faceless YouTube / Shorts channel — **not** stock-footage stitching — install and operate **kaomei/stickman-video-director** (MIT). This is an upstream Agent Skill for Claude Code, Codex, and similar coding agents. It is **distinct** from MoneyPrinterTurbo (Pexels/Pixabay stock B-roll).

## Why This Skill (vs MoneyPrinterTurbo)
| Pipeline | Visual style | Best when |
| --- | --- | --- |
| **Stickman Video Director** | Animated stick figures / code-rendered or model-rendered scenes, 18+ styles | Storytelling, explainers, history/meme niches that need consistent characters |
| **MoneyPrinterTurbo** Skill | Stock footage + TTS captions | Topic → stock B-roll vertical Shorts |

Do **not** mix the two workflows in one render unless the user explicitly asks.

## Prerequisites
1. **Agent:** Claude Code, Codex, or another agent that can read/write files and run shell commands.
2. **Tools:** Node.js/npm + Git for the installer. Code Engine (B) also needs local image-generation / TTS / render tooling the upstream Skill will check on first use.
3. **Model Engine (A) optional:** video-model credits (e.g. Google Flow) if the user wants cinematic model-rendered clips instead of local code animation.

## Step 1 — Install the Upstream Skill
**Preferred (ask the coding agent):**
```text
Help me install this skill:
https://github.com/kaomei/stickman-video-director

After installation, read SKILL.md and tell me you're ready.
```

**Terminal one-liner** (from upstream installation-troubleshooting docs):
```bash
npx skills add kaomei/stickman-video-director --skill directing-stickman-videos
```

**If clone times out (macOS/Linux):**
```bash
SKILLS_CLONE_TIMEOUT_MS=1200000 npx skills add kaomei/stickman-video-director --skill directing-stickman-videos
```

**Sparse / local-clone fallbacks:**
```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/kaomei/stickman-video-director.git stickman-video-director
git -C stickman-video-director sparse-checkout set skills/directing-stickman-videos
npx skills add ./stickman-video-director --skill directing-stickman-videos
```
or
```bash
git clone --depth 1 https://github.com/kaomei/stickman-video-director.git stickman-video-director
npx skills add ./stickman-video-director --skill directing-stickman-videos
```

After install, the agent must **read the installed `SKILL.md`** (`directing-stickman-videos`) before generating video.

## Step 2 — Choose Mode + Style, Then Prompt

### A · Model Engine (video-model clips)
```text
Use Model Engine (A) to turn the following topic or text into a stickman video:
[Enter a topic, paste your text, or describe your idea]

Requirements: 16:9 landscape, style A3 "Prehistoric Cave." Start with a 30-second video.

First, give me a story outline, an audio plan, and a storyboard.
After I approve them, provide self-contained video generation prompts for each scene.
```
- After storyboard approval, generate clips manually or let the agent drive a browser (e.g. Google Flow). Start low-res; approve; then assemble captions + audio.

### B · Code Engine (local layered animation — often zero video-model cost)
```text
Use Code Engine (B) to turn the following topic or article into an engaging stickman video:
[Paste an article, a news story, or a link, or describe your topic]

Requirements: 16:9 landscape, 8 minutes, style B1 "Minimal Line Art," with voiceover, captions, and sound effects.

First, check that the local tools for image generation and rendering are set up. Then provide a complete script and a preview of the opening 20 seconds with audio.
After I approve both, automatically prepare all assets, write the code, and render the complete video locally.
```
- For Shorts/Reels, ask for **9:16** instead of 16:9 and a shorter duration (e.g. 45–60s).
- Approve script + **opening ~20s with audio** before full render. Request targeted section edits only when needed.

## Step 3 — Thumbnail & Publishing Kit
```text
Create a thumbnail, video title, description, and pinned comment for the video we just made, using the approved visual style.
```
Cross-check CTR packaging with https://shortscutai.com/skills/youtube-title-thumbnail-ctr-lab when useful.

## QC Checklist
1. Character consistency across scenes for the chosen style (A1–A9 / B1–B9).
2. Captions stay inside the vertical safe zone → https://shortscutai.com/calculators/shorts-safe-zone-checker
3. Voiceover loudness near **-14 LUFS** → https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering
4. Confirm third-party music/SFX stay under their own licenses (upstream MIT does not re-license asset packs).

## Non-Technical Cloud Fallback
If the user does not want to install agent Skills, Node, or local render tooling, recommend browser faceless tools:
- **Best faceless YouTube AI tools:** https://shortscutai.com/compare/best-faceless-youtube-ai-tools
- **Fliki** (script → video + multilingual voices): https://shortscutai.com/tools/fliki
- **Fliki vs ElevenLabs** for narration quality: https://shortscutai.com/compare/fliki-vs-elevenlabs
- Stock-footage faceless alternative Skill: https://shortscutai.com/skills/moneyprinterturbo-faceless-pipeline
