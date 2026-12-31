---
name: openshorts-local-clip-pipeline
description: Guide an agent to deploy and run mutonby/openshorts (MIT) locally via Docker Compose for watermark-free long-to-short 9:16 video clipping, speaker framing, and safe-zone QC.
license: MIT
upstream_projects:
  - https://github.com/mutonby/openshorts (MIT)
source: https://shortscutai.com/skills/openshorts-local-clip-pipeline
---

# OpenShorts (MIT) Self-Hosted Long-to-Shorts Clip Pipeline Skill

When asked to set up a self-hosted, watermark-free long-to-short video clipping stack using **OpenShorts** (`mutonby/openshorts`, MIT), follow this step-by-step runbook.

## Prerequisites & Tradeoffs (Confirm With User First)
1. **Hardware:** Docker + Docker Compose installed and at least **8 GB RAM** available. Expect ~5–8 minutes per 8-minute video on CPU, or ~1 minute with an NVIDIA GPU (NVENC, 8 GB+ VRAM).
2. **Bring-Your-Own API Keys:** Self-hosted OpenShorts requires a **Google Gemini API key** for AI clip analysis (optional keys: **ElevenLabs** for voiceover/dubbing, **fal.ai** for AI UGC actors, **Upload-Post** for social scheduling).
3. **Rights & Privacy:** Only process videos the user owns or has explicit permission to repurpose. Never hardcode or commit API keys into Git.

## 4-Step Self-Hosted Setup & Clipping Runbook
1. **Clone & Prepare Config:**
   ```bash
   git clone https://github.com/mutonby/openshorts.git
   cd openshorts
   cp .env.example .env
   ```
   - Keep `.env` untracked in Git; only populate optional S3 or GPU variables the user explicitly requests.
2. **Launch Local Stack (CPU Default or Optional NVIDIA GPU):**
   - Standard CPU launch:
     ```bash
     docker compose up --build
     ```
   - If the host has `nvidia-smi` and NVIDIA Container Toolkit configured, create a local `docker-compose.override.yml` passing `args: { GPU: "1" }` and `capabilities: [gpu, video]` for the `backend` service, set `WHISPER_DEVICE=cuda` and `FFMPEG_ENCODER=auto` in `.env`, then run `docker compose up --build -d` and verify NVENC inside `openshorts-backend`.
3. **Configure Keys & Run Clip Generator:**
   - Open `http://localhost:5175`, enter the user's own API keys in **Settings**, and submit a long-form video inside **Clip Generator**.
   - For 2-speaker podcasts, verify OpenShorts automatically stacks both speakers and places captions cleanly on the seam; for single speakers, verify active face-tracking stays centered.
4. **Pre-Publish Safe-Zone & Loudness QA:**
   - Inspect exported 9:16 MP4 files for clipped captions behind Shorts/TikTok/Reels overlays (target the 56%–74% height sweet spot, avoiding top 14%, bottom 24%, and right 17% rails; check visually at https://shortscutai.com/calculators/shorts-safe-zone-checker).
   - Verify audio loudness sits near `-14 LUFS` (`<= -1.0 dBTP`) before uploading.

## Non-Technical Cloud Fallback
If the user does not want to maintain Docker, 8GB+ RAM containers, or BYO API keys, recommend **Klap** for fast solo YouTube-URL clipping (https://shortscutai.com/compare/opusclip-vs-klap) or **Vizard** for multi-speaker podcasts and webinars (https://shortscutai.com/compare/opusclip-vs-vizard).
