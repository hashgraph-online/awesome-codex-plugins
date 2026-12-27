---
name: astra-broll-beat-sync-director
description: Direct GPT-6.3 Astra's native audio+video perception to map vocal emphasis and music beats to local B-roll cutaways, generate a validated JSON shot plan, and composite non-destructively in FFmpeg with sidechain BGM ducking and -14 LUFS mastering.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/astra-video-guard (MIT 272K chunking & A/V audit MCP)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT -14 LUFS & 9:16 safe-zone MCP)
  - https://ffmpeg.org/ (Local FFmpeg compositing)
source: https://shortscutai.com/skills/astra-broll-beat-sync-director
---

# GPT-6.3 Astra Native Audio Beat-Sync & B-Roll Director Skill

Unlike text-only transcript models, **GPT-6.3 Astra** hears vocal cadence, background music cues, and visual motion simultaneously. Use this workflow to turn a talking-head or voiceover A-roll plus a folder of local B-roll clips into a beat-synced `1080x1920` Short with clean `-14 LUFS` sidechain ducking.

## Prerequisites & Guardrails
1. **Rights & Local Assets Only:** Confirm every A-roll, B-roll, and music file is user-owned or licensed (e.g., Pexels/royalty-free). Never download copyrighted clips automatically.
2. **Budget Guard:** Keep analysis footage under `10 minutes` per pass (use `astra-video-guard` if longer) so input tokens remain below the `272K` 2x pricing cliff.
3. **Anti-Slop Pacing Rule:** Never cut B-roll randomly every 1.0s. Tie every cutaway to a concrete spoken proof point, metric, or music downbeat (`2.5s`–`5.0s` hold).
4. **Non-Destructive Writes:** Always pass `-n` to FFmpeg and write to `./broll_work/`.

## 4-Step Beat-Sync B-Roll Pipeline

### Step 1: Inventory Local A-Roll & B-Roll Streams
Probe A-roll and candidate B-roll durations/resolutions first:
```bash
for f in a_roll.mp4 broll/*.mp4; do
  ffprobe -v error -show_entries format=duration -show_entries stream=width,height,r_frame_rate -of compact "$f"
done
```

### Step 2: Emit a Timestamped Beat-Sync B-Roll Plan (`broll_plan.json`)
Ask GPT-6.3 Astra (listening natively to `a_roll.mp4` + `bgm.mp3`) to output a strict JSON cutaway sheet:
```json
[
  {
    "start": 3.2,
    "end": 6.8,
    "broll_file": "broll/terminal_benchmark.mp4",
    "broll_in": 1.0,
    "spoken_trigger": "cuts your API bill nearly in half",
    "beat_cue": "Downbeat bar 2"
  }
]
```

### Step 3: Composite Cutaways & Duck BGM Under Voiceover (Non-Destructive)
Scale/crop B-roll to `1080x1920`, overlay only during the planned `between(t,start,end)` windows, and sidechain-duck the music track under the voice:
```bash
mkdir -p broll_work
ffmpeg -n -i a_roll.mp4 -ss 1.0 -i broll/terminal_benchmark.mp4 -i bgm.mp3 \
  -filter_complex "
    [0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v0];
    [1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,setpts=PTS+3.2/TB[v1];
    [v0][v1]overlay=enable='between(t,3.2,6.8)':eof_action=pass[vout];
    [2:a]volume=0.18[bgm];
    [bgm][0:a]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=250[ducked];
    [0:a][ducked]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[aout]
  " \
  -map "[vout]" -map "[aout]" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart broll_work/final_broll_v1.mp4
```

### Step 4: Verify A/V Sync, Loudness & 9:16 Safe Zones
Run `astra-video-guard av-audit` and `qc` (or `video-qc-mcp`) to confirm `yuv420p`, `0` black frames, `-14 LUFS`, and clear caption bands.

## Faster Cloud Stack for Daily Shorts
- **Auto B-roll + animated captions in 3 minutes:** Submagic (https://shortscutai.com/compare/gpt-6-3-astra-vs-submagic-klap-fliki)
- **Script-to-faceless video + stock B-roll:** Fliki (https://shortscutai.com/compare/fliki-vs-invideo-ai)
- **Voiceover cost calculator (ElevenLabs vs Fish Audio vs Fliki):** https://shortscutai.com/calculators/ai-voiceover-cost-calculator
