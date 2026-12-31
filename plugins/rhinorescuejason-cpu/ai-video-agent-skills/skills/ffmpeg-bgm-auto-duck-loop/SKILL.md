---
name: ffmpeg-bgm-auto-duck-loop
description: Loop any short BGM track (ACE-Music, Suno, stock loops) to match exact voiceover duration, apply smooth fade-out, dynamically sidechain-duck music under speech with FFmpeg sidechaincompress, and master the mix to -14 LUFS non-destructively (-n).
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT -14 LUFS loudness QC MCP)
source: https://shortscutai.com/skills/ffmpeg-bgm-auto-duck-loop
---

# FFmpeg Seamless BGM Loop & Sidechain Auto-Ducking Skill

Use this deterministic local FFmpeg workflow whenever you need to place a shorter background music clip (for example, a 15s–30s **ACE-Music V1 Flash** or stock instrumental loop) underneath a voiceover or talking-head video so the music **loops seamlessly to exact runtime**, **ducks automatically when speech occurs**, **fades out cleanly at the end**, and hits **YouTube / TikTok `-14 LUFS`** without clipping.

## Overview
- **No manual timeline trimming:** Automatically measures voiceover duration with `ffprobe` and loops the BGM with `-stream_loop -1`.
- **Speech-first intelligibility:** Uses `asplit` + `sidechaincompress` so music drops cleanly whenever the narrator speaks and gently recovers during natural pauses.
- **Broadcast loudness safety:** Applies a high-pass speech cleanup (`highpass=f=80`) and targets `-14 LUFS` / `-1.0 dBTP`.

## When to Use
- Mixing locally generated **ACE-Music V1 Flash** or royalty-free BGM under **ElevenLabs**, **Fish Audio**, **VoxCPM2**, or **HarmoChrono**-denoised voiceovers.
- Batch-finishing faceless YouTube Shorts, Reels, TikToks, or explainer videos from Claude Code, Codex, or Cursor.

## Prerequisites
Verify local `ffmpeg` and `ffprobe` are installed before running commands:
```bash
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && ffmpeg -version | head -n 1
```

## How It Works (3-Step Deterministic Pipeline)

### Step 1: Probe Exact Voiceover Duration & Compute Fade Start
```bash
VO_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 voiceover.wav)
FADE_START=$(awk -v d="$VO_DUR" 'BEGIN { s = d - 2.0; if (s < 0) s = 0; printf "%.3f", s }')
echo "Voiceover duration: ${VO_DUR}s | BGM fade-out starts at: ${FADE_START}s"
```

### Step 2: Loop BGM, Sidechain-Duck Under Speech, Fade Out & Master to `-14 LUFS`
Always write into `./audio_mix/` with `-n` (no-clobber) so source stems are never overwritten:
```bash
mkdir -p audio_mix
ffmpeg -n -i voiceover.wav -stream_loop -1 -i bgm_loop.wav \
  -filter_complex "
    [0:a]aresample=48000,highpass=f=80,asplit=2[vo_mix][vo_sc];
    [1:a]aresample=48000,atrim=0:${VO_DUR},asetpts=PTS-STARTPTS,volume=0.28,afade=t=in:st=0:d=0.6,afade=t=out:st=${FADE_START}:d=2.0[bgm_trimmed];
    [bgm_trimmed][vo_sc]sidechaincompress=threshold=0.03:ratio=6:attack=25:release=320:makeup=1[bgm_ducked];
    [vo_mix][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[out]
  " \
  -map "[out]" -c:a aac -b:a 192k -ar 48000 audio_mix/final_mix_lufs14.m4a
```
*(To mux directly onto a silent or existing MP4 video without re-encoding video frames, add `-i video.mp4` as input `2`, pass `-map 2:v:0 -map "[out]" -c:v copy -shortest -movflags +faststart`, and output `audio_mix/final_video_lufs14.mp4`.)*

### Step 3: Verify Exact Duration & Integrated Loudness (`-14 LUFS`)
```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 audio_mix/final_mix_lufs14.m4a
ffmpeg -i audio_mix/final_mix_lufs14.m4a -af loudnorm=I=-14:TP=-1.0:LRA=11:print_format=summary -f null - 2>&1 | tail -n 14
```
Confirm:
1. Output duration matches `$VO_DUR` within `<= 0.08s`.
2. `Input Integrated` is near `-14.0 LUFS` (`-15.0` to `-13.5`) and `Input True Peak` is `<= -1.0 dBTP`.

## Examples
- **10s BGM loop under 45s Shorts narration:** `-stream_loop -1` repeats the 10s track 5 times, `atrim=0:45.0` cuts cleanly at the exact end, `afade=t=out:st=43.0:d=2.0` fades out over the final 2 seconds, and `sidechaincompress` drops BGM gain whenever speech peaks above `threshold=0.03`.
- **Talking-head video mux:** Pass `-map 2:v:0 -c:v copy` to keep original H.264/HEVC frames untouched.

## Limitations
- Hard `-stream_loop -1` repeats from file end to sample `0`; for best musical transitions, trim your input BGM stem to a clean bar boundary first.
- Single-pass `loudnorm` is fast and accurate for 15–90s Shorts; for long-form broadcast podcasts (`>10 min`), run a two-pass linear `loudnorm` via `ffmpeg-lufs-voiceover-mastering`.

## Safety and Side Effects
- **Read-only on inputs:** Never modifies original `voiceover.wav`, `bgm_loop.wav`, or source MP4 files.
- **No-clobber (`-n`):** Refuses to overwrite existing files in `./audio_mix/`; increment filename suffixes (`_v2`) when iterating.
- **100% local:** No network requests, no API keys, and no cloud uploads.

## Sources and Related Skills
- **ACE-Music V1 Flash vs Suno & Fliki Comparison:** https://shortscutai.com/compare/ace-music-v1-flash-vs-suno-fliki
- **HarmoChrono vs Descript & ElevenLabs Voice Isolator:** https://shortscutai.com/compare/harmochrono-vs-descript-elevenlabs-voice-isolator
- **Free Browser LUFS Loudness Checker:** https://shortscutai.com/calculators/lufs-loudness-checker
- **Related Skill (Two-Pass Broadcast Loudnorm):** https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering
