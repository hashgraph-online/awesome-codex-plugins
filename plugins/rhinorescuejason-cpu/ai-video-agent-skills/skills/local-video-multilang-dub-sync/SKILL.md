---
name: local-video-multilang-dub-sync
description: Align locally generated or cloud-synthesized multilingual voiceover dubs (Mimvox, VoxCPM2, ElevenLabs, Fish Audio) back onto original video timelines using pitch-preserving FFmpeg atempo clamping (0.85x-1.25x), millisecond adelay cue placement, background ducking, and -14 LUFS + A/V drift verification.
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe CLI)
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT A/V sync drift auditor MCP)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT -14 LUFS loudness QC MCP)
source: https://shortscutai.com/skills/local-video-multilang-dub-sync
---

# Local Multilingual Video Dubbing & `atempo` Sync Guard Skill

When dubbing a video into another language (using **Mimvox**, **VoxCPM2**, **ElevenLabs**, or **Fish Audio**), translated sentences regularly run **15%–35% longer or shorter** than the original slot—causing overlapping speech or jarring drift. Follow this deterministic local FFmpeg alignment runbook.

## Guardrails (Confirm With User First)
1. **Consent & Rights:** Only dub videos and clone voices for which the user owns full rights or explicit written permission.
2. **Human Speech Naturalness Clamp:** Never stretch speech faster than **`1.25x`** or slower than **`0.85x`** with `atempo`. If a translation exceeds `1.25x` of the target slot, **shorten the translated script first** rather than producing chipmunk audio!
3. **Non-Destructive Writes:** Always pass `-n` (no-clobber) and write dubbed files to `./dub_work/`.

## 4-Step Deterministic Dub Alignment Pipeline

### Step 1: Measure Each Synthesized Dub Segment Against Its Target Cue Window
For every cue (`slot_duration_sec = cue_end - cue_start`), probe the generated TTS audio file:
```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 dub_work/seg_01.wav
```
Compute `ratio = tts_duration / slot_duration_sec`:
- If `ratio <= 1.0`: Keep `ratio = 1.0` (natural breathing room; never slow speech unnecessarily).
- If `1.0 < ratio <= 1.25`: Apply pitch-preserving `atempo=<ratio>` in Step 2.
- If `ratio > 1.25`: Flag the cue to rewrite the translation 15–25% tighter before rendering.

### Step 2: Time-Fit Each Dubbed Cue & Align to Exact Millisecond Offset
Example fitting a `3.90s` Spanish TTS cue into a `3.30s` slot (`ratio = 1.182`) starting at `t = 1.500s` (`1500ms`), mixed cleanly over a ducked original/music bed (`-18dB`):
```bash
mkdir -p dub_work
ffmpeg -n -i source_video.mp4 -i dub_work/seg_01.wav \
  -filter_complex "
    [0:a]volume=0.12[bed];
    [1:a]atempo=1.182,adelay=1500|1500,aresample=48000[dub1];
    [bed][dub1]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[aout]
  " \
  -map 0:v:0 -map "[aout]" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 \
  -shortest -movflags +faststart dub_work/dubbed_es_v1.mp4
```
*(For multi-cue videos, chain each `[i:a]atempo=...,adelay=<ms>|<ms>[dubi]` and sum all streams inside one `amix=inputs=N:duration=first:normalize=0` filtergraph before the single final `loudnorm` pass.)*

### Step 3: Audit A/V Duration Drift & Loudness
Verify the dubbed export has zero video re-encoding loss, `avDriftMs <= 120`, and `-14 LUFS` integrated loudness:
```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,duration -of json dub_work/dubbed_es_v1.mp4
```
Or run `astra-video-guard av-audit dub_work/dubbed_es_v1.mp4 --json` + `video-qc-mcp` (`check_loudness`).

### Step 4: Pair With Safe-Zone Translated Subtitles
If publishing dubbed Shorts/Reels, format translated `.ass` subtitles inside the `9:16` safe zone via [shorts-safezone-ass-caption-engine](https://shortscutai.com/skills/shorts-safezone-ass-caption-engine).

## Cloud Dubbing & Voiceover Benchmarks
- **Local Mimvox vs ElevenLabs & Fish Audio:** https://shortscutai.com/compare/mimvox-vs-elevenlabs-fish-audio
- **HeyGen Video Translation vs ElevenLabs Dubbing:** https://shortscutai.com/compare/heygen-vs-elevenlabs-dubbing
- **Estimate monthly voiceover costs locally:** https://shortscutai.com/calculators/ai-voiceover-cost-calculator
