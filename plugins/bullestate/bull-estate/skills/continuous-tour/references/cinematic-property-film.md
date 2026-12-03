# Cinematic property film — music-first test

Version 1.60 | 2026-12-01

**Current override:** use a continuous one-shot with music-driven speed and gaze, no montage cuts, as specified in [music-driven one-shot](music-driven-one-shot.md).

## Product separation
The apartment tour is a continuous navigation deliverable. The cinematic film is a deliberately choreographed marketing film using selected spaces and designed reveals, with continuous movement and no cuts. Both must preserve the property and approved design. Keep the source tour and cinematic exports separately versioned. Default to a 30–60-second cinematic film if the user has not given a duration; use their brief and reference when supplied.

## Reference analysis (pilot)
The pilot user supplied their own reference edit. Container ffprobe confirmed 35.833333 seconds, video 24 fps, audio 48 kHz. Local mono STFT energy analysis and spectral-onset autocorrelation found periodicity near 99–100 BPM (also 50/199 BPM candidates), low bass in the opening, strong bass at 9–10 seconds, bass removed around 24–28 seconds, strong bass again around 28–33 seconds, near silence from 34 seconds. These are measured broad patterns, not exact beat grid, key or instrumentation identification. Do not reproduce a reference's melody or recording; create original music using its energy profile. No human-style listening claim.

## Test 01: original score
Tool: `generate_music`; model `music/elevenlabs-music-v2.5`. A target 100 BPM cinematic electronic instrumental, restrained filtered motif, atmospheric pads, syncopated percussion, deep kick and bass, no vocals. The `extras.composition_plan` section durations (ms) were 6000, 3600, 14400, 4800, 7033; total 35833. Intended cues: 0–6 intro, 6–9.6 build, 9.6–24 first drop/groove, 24–28.8 breakdown/rebuild, 28.8–35.833 second drop and resolved tail. The job completed for 18 credits. The output's beat grid, events and sound were not verified at the time.

## Workflow
1. Choose product, duration, audience, music direction, and property hero beats. Show the initial model without waiting for music.
2. Analyze the user's reference when provided; distinguish observations from creative choices. Generate one original score with scoped authorization, preview for user when appropriate. Use live model parameter discovery; a composition plan uses 1–30 chunks, each 3–120 seconds, no vocals via negative styles, and no force_instrumental flag with a plan.
3. Verify actual audio duration, BPM, beat grid, drops, breakdown, final impact and audio quality; use local analysis when available or a future dedicated tool, never invent timings. Build the edit cue sheet from actual output, not only intended prompts.
4. Plan camera and shot durations to measured musical events. Hero reveals can align to drops; private rooms can use calmer passages. For the cinematic mode, use one uninterrupted camera path and movement-led transitions, not cuts; intentional edits require an explicitly different mode. Check architecture, safe movement, and transitions. Speed ramps and time remapping need an actually supported tool or Blender camera retiming; do not claim those capabilities as already exposed.
5. Assemble and mix the music using the actual film timeline; verify no clipped audio, abrupt unwanted cuts, or missing coverage. Preserve both the silent and scored review if useful. Deliver final only after quality gates. Beat detection, cue sheet, speed ramp, timeline editor and beat sync tools are proposals, not available tools.

## V1.60 score and delivery clarification
In the pilot, Track 01 was rejected as uninteresting; Track 02 used a free prompt; Track 03 used a timed plan at 120 BPM but the user reported weak musical change; Track 04 (structured local/global positive and negative style instructions mapped to supported chunks, context_adherence medium) was liked except for a fade ending. Track 05 regenerated the full score with a requested climactic button ending, and the user selected it as the basis of the camera test. The measured cue map and continuous camera implementation are documented in [music-driven one-shot](music-driven-one-shot.md); the prompt grid is not the actual waveform. For a decisive final rise, use the measured final transient/stop candidates and verify by playback. For cross-model comparison and delivery, see [temporal references and model comparison](temporal-reference-one-shot.md).
