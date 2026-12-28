---
name: moneyprinterturbo-faceless-pipeline
description: Prepare high-retention scripts, visual search terms, and clean batch configs for harry0703/MoneyPrinterTurbo (MIT) faceless Shorts generation.
license: MIT
upstream_projects:
  - https://github.com/harry0703/MoneyPrinterTurbo (MIT)
source: https://shortscutai.com/skills/moneyprinterturbo-faceless-pipeline
---

# MoneyPrinterTurbo Faceless Shorts Automation Skill

When the user wants to generate faceless vertical videos using the MIT-licensed `MoneyPrinterTurbo` repository, prevent generic AI slop by enforcing strict pre-render inputs.

## Pre-Flight Checks
1. Confirm the user has a valid `config.toml` (never hardcode or commit API keys for LLMs, Pexels, Pixabay, or TTS).
2. Verify whether the user prefers local WebUI (`streamlit`) or headless FastAPI batch calls.

## Input Optimization Rules (Before Calling MoneyPrinterTurbo)
1. **Script Tightness**: Write a 115–140 word spoken script (45–55s) opening with a 3-second tension hook—never use default auto-generated filler intros.
2. **Concrete Stock Terms (`video_terms`)**:
   - Supply 6–10 **visual, literal English noun phrases** (e.g., `"person editing laptop desk"`, `"microphone podcast studio close up"`).
   - Ban abstract nouns (`"success"`, `"technology"`, `"innovation"`) that pull irrelevant stock clips.
3. **Aspect Ratio & Subtitle Guardrails**:
   - Lock `video_aspect = "9:16"`, clip segment length `3–5s` (`video_clip_duration`), and position subtitles inside the vertical safe zone (`subtitle_position = "custom"` ~70–74% height, large readable font with stroke).
4. **Voiceover Upgrade Option**:
   - For test batches, use lightweight TTS; for monetized flagship channels, generate the audio track via ElevenLabs and mux it cleanly so narration sounds human.

## Required Deliverables
- Clean JSON task payload (`video_subject`, `video_script`, `video_terms`, `video_aspect`, `subtitle_enabled`) ready for MoneyPrinterTurbo.
- Post-render 3-point QA checklist: hook clarity at 0–3s, stock relevance, and subtitle safe-zone clearance.
