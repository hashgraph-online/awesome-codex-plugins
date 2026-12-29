---
name: ffmpeg-lufs-voiceover-mastering
description: Master spoken voiceovers and background music to -14 LUFS (-1.0 dBTP) with automatic FFmpeg sidechain ducking for YouTube Shorts, TikTok, and Reels.
license: MIT
upstream_projects:
  - https://ffmpeg.org/ (LGPL/GPL)
source: https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering
---

# FFmpeg -14 LUFS Voiceover & BGM Ducking Mastering Skill

When given a voiceover track (`voice.wav`/`.mp3`) and optional royalty-free background music (`bgm.mp3`), produce a crisp broadcast-ready mix for mobile speakers.

## Audio Mastering Standards
- **Integrated Loudness Target**: `-14.0 LUFS` (YouTube / TikTok / Reels sweet spot)
- **True Peak Ceiling**: `-1.0 dBTP` (prevents mobile speaker clipping)
- **Loudness Range (LRA)**: `<= 7 LU` (steady spoken presence)
- **BGM Ducking**: Keep music ~18–22 dB underneath speech and duck cleanly whenever narration enters.

## Exact 3-Step FFmpeg Workflow
1. **Voice Cleanup**:
   - Apply gentle high-pass (`highpass=f=80`) to strip rumble and light compression (`acompressor=threshold=-18dB:ratio=3:attack=10:release=120`) for even vocal body.
2. **Two-Pass EBU R128 Loudness Normalization**:
   - Pass 1: Measure `input_i`, `input_tp`, `input_lra`, `input_thresh` via `-af loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json -f null -`.
   - Pass 2: Apply exact measured offsets with `linear=true` for transparent loudness matching.
3. **Sidechain Music Ducking (Optional BGM)**:
   - Mix cleaned voice with low-level BGM using `sidechaincompress=threshold=0.02:ratio=6:attack=20:release=250` so music breathes down under every spoken word and lifts smoothly during short pauses.

## Final Audio Audit
Re-run `loudnorm` measurement on the exported file and report `Integrated LUFS`, `True Peak dBTP`, and `Duration` before handing off to the user.
