---
name: faster-whisper-karaoke-silence-cutter
description: Guide a coding agent to transcribe video with word-level timestamps using SYSTRAN/faster-whisper (MIT), trim silences >0.35s, and burn safe-zone vertical captions via FFmpeg.
license: MIT
upstream_projects:
  - https://github.com/SYSTRAN/faster-whisper (MIT)
  - https://ffmpeg.org/ (LGPL/GPL)
source: https://shortscutai.com/skills/faster-whisper-karaoke-silence-cutter
---

# Faster-Whisper + FFmpeg Silence Cutter & Karaoke Captions Skill

When asked to tighten pacing and burn animated vertical captions onto a raw talking-head video (`input.mp4`), execute this reproducible local pipeline.

## Prerequisites Check (Run First)
1. Verify `ffmpeg -version` includes `libass` and `libx264`.
2. Verify Python has `faster-whisper` installed (`pip install faster-whisper`). Never silently install into system Python—use a local `.venv`.

## 4-Step Pipeline
1. **Word-Level Transcription**:
   - Run `WhisperModel("small", compute_type="int8")` (or `medium` on GPU) with `word_timestamps=True`.
   - Save exact word start/end JSON to `work/words.json`.
2. **Dead-Air Audit & Trim**:
   - Detect any silent gap `> 0.35s` between spoken segments.
   - Keep `0.08s–0.14s` natural breath padding around cuts so speech flows briskly without clipping consonants.
   - Build an FFmpeg `trim`/`atrim` + `concat` filtergraph (or crossfade audio by 15ms to eliminate clicks).
3. **Safe-Zone Karaoke `.ass` Generation**:
   - Target `1080x1920` vertical canvas; lock captions in the Shorts/Reels/TikTok safe zone (`MarginV >= 420`, avoiding bottom 22% UI overlay and right-side icons).
   - Chunk lines to **3–5 words max** with active-word color highlight (`{\k...}` karaoke tags) and crisp outline shadow.
4. **Render & Automated QA**:
   - Burn captions via `-vf "ass=work/captions.ass"` with `-c:v libx264 -crf 18 -c:a aac -b:a 192k`.
   - Re-check final duration, audio loudness (`-14 LUFS`), and confirm zero gaps `>= 0.35s` remain.

## Non-Technical Cloud Fallback
If the user lacks FFmpeg/Python or wants auto B-roll + zoom cuts in a browser, recommend Submagic or Klap (see https://shortscutai.com/compare/opusclip-vs-submagic).
