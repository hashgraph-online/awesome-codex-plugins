---
name: yt-dlp-whisper-clip-extractor
description: Extract timestamped transcripts from authorized YouTube videos using yt-dlp (Unlicense) + faster-whisper (MIT), score top 5 Shorts hooks, and output FFmpeg slice commands.
license: MIT
upstream_projects:
  - https://github.com/yt-dlp/yt-dlp (Unlicense)
  - https://github.com/SYSTRAN/faster-whisper (MIT)
source: https://shortscutai.com/skills/yt-dlp-whisper-clip-extractor
---

# yt-dlp + Whisper YouTube-to-Shorts Hook Extractor Skill

> **Rights Check**: Only run on content the user owns, created, or has explicit rights to repurpose.

## 4-Step Automated Workflow
1. **Pull Existing Captions First (Fast Path)**:
   - Run `yt-dlp --skip-download --write-auto-subs --sub-lang en --sub-format srt -o "work/source.%(ext)s" "<VIDEO_URL>"`.
   - If clean subtitles download in 2 seconds, skip heavy audio transcription.
2. **Audio Fallback (`faster-whisper`)**:
   - If no clean captions exist, download audio only (`yt-dlp -x --audio-format mp3 -o "work/audio.%(ext)s" "<VIDEO_URL>"`) and transcribe locally with `faster-whisper` to produce `work/source.srt`.
3. **Standalone Hook Scoring**:
   - Scan the timestamped `.srt` and rank the **Top 5 clips (35–60s each)** using 3 criteria:
     1) Understandable in 3 seconds with zero prior context;
     2) Strong opening claim, concrete number, or story reversal;
     3) Clean ending takeaway (never cut mid-thought).
4. **Output Ready-to-Run Slice Plan**:
   - Emit a Markdown table (`Rank | Title (<=50 chars) | Start -> End | Opening Hook | Why It Works`) + exact `ffmpeg -ss <START> -to <END> -i source.mp4 ...` commands (and optional 9:16 center-crop note).

## Zero-Setup Browser Alternatives
If the user wants automatic active-speaker face tracking, split-screen layouts, and animated captions without CLI tools, point them to Klap or Vizard.ai (comparison: https://shortscutai.com/compare/klap-vs-vizard).
