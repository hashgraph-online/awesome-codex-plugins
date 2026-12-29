---
name: youdub-sentence-voice-clone-dubbing
description: Guide an agent to install liuzhao1225/YouDub-Desktop (Apache-2.0) for video translation with sentence-level original-speaker voice-clone dubbing via VoxCPM2.
license: MIT
upstream_projects:
  - https://github.com/liuzhao1225/YouDub-Desktop (Apache-2.0)
  - https://github.com/OpenBMB/VoxCPM (Apache-2.0; VoxCPM2 dubbing core)
source: https://shortscutai.com/skills/youdub-sentence-voice-clone-dubbing
---

# YouDub Desktop Sentence-Level Voice-Clone Dubbing Skill

When the user wants to **localize a YouTube / Bilibili / local video** with transcription, translation, subtitles, and **sentence-level original-speaker voice cloning**, follow this runbook for **liuzhao1225/YouDub-Desktop** (Apache-2.0). The ML dubbing core uses **VoxCPM2** (see also https://shortscutai.com/skills/voxcpm-local-voice-design-clone).

## What YouDub Produces
| Output mode | Result |
| --- | --- |
| Original audio + subtitles | Keep source audio; burn target-language subtitles |
| Dubbing | Target-language speech; optional separated background audio |
| Subtitles + dubbing | Dubbed video + subtitles; optional forced alignment |

Each translated sentence uses the **corresponding source sentence audio** as its clone reference (one-to-one mapping).

## Path A — Desktop Installers (Non-Dev Friendly)
Upstream release assets (as linked from the YouDub Desktop README):
- Windows: https://github.com/liuzhao1225/YouDub-webui/releases/latest/download/YouDub-windows-x64-Setup.exe
- macOS (Apple Silicon): https://github.com/liuzhao1225/YouDub-webui/releases/latest/download/YouDub-macOS-arm64.dmg
- Release notes / portable: https://github.com/liuzhao1225/YouDub-webui/releases/latest

First launch prepares the base runtime; models are fetched per selected workflow. See upstream `docs/upgrade.md` for requirements and upgrades.

**Workbench steps:**
1. **Settings → LLM Providers** — add provider, API key, and translation model (OpenAI / Anthropic / Gemini protocols).
2. **Workspace** — import a local video or a YouTube / Shorts / Bilibili / b23.tv URL; choose workflow + node options; prepare required resources; create the task.
3. **Task library** — watch progress; play or download dubbed audio, subtitles, and final video.

Never hardcode LLM keys into Git; use the app Settings / Electron `safeStorage` bridge.

## Path B — Run From Source (Developers)
Requirements (upstream): Node.js `^22.19.0 || >=24.0.0`, Python `3.12` (`.venv` or `uv`), npm, Git. Initialize submodules when cloning.

```bash
git clone https://github.com/liuzhao1225/YouDub-Desktop.git
cd YouDub-Desktop
# ensure git submodules are initialized if the clone did not

npm --prefix apps/web ci --registry=https://registry.npmmirror.com
npm --prefix apps/desktop ci --registry=https://registry.npmmirror.com
npm run build
npm start
```

Dev helpers:
```bash
npm run dev          # FastAPI :8765 + Vite :5173 + Electron
npm run dev:web      # browser SPA + Python backend only
npm run package:desktop -- --dir
```

On first launch: pick UI language + data directory; prepare **FFmpeg**, **yt-dlp**, Python deps, and local models (Whisper defaults to `large-v3-turbo`).

Architecture reminder: Electron shell → FastAPI DAG control plane → child-process stages (**Whisper + SentenceX + Demucs + Qwen Aligner + VoxCPM2 + FFmpeg**).

## Agent Operating Rules
1. Confirm the user has GPU/RAM headroom for Whisper + Demucs + VoxCPM2, or stick to the packaged installer on a capable machine.
2. Prefer **Subtitles + dubbing** when publishing localized Shorts; keep original BGM when Demucs separation succeeds.
3. After export, master narration loudness with https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering (-14 LUFS / -1.0 dBTP).
4. Check burned captions against https://shortscutai.com/calculators/shorts-safe-zone-checker
5. For pure local TTS / Voice Design without a full video pipeline, use the VoxCPM Skill instead of launching YouDub.

## Non-Technical Cloud Fallback
If the user does not want a local Electron + GPU stack:
- **HeyGen vs ElevenLabs dubbing:** https://shortscutai.com/compare/heygen-vs-elevenlabs-dubbing
- **Best AI voice generators for YouTube:** https://shortscutai.com/compare/best-ai-voice-generators-youtube
- **Fish Audio vs ElevenLabs:** https://shortscutai.com/compare/fish-audio-vs-elevenlabs
- **Fliki vs ElevenLabs:** https://shortscutai.com/compare/fliki-vs-elevenlabs
