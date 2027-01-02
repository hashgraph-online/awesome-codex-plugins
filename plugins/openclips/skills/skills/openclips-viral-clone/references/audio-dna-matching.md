# Audio DNA Matching & Sound Design Recipe

The offline Board can carry eight relative mix levels in dB, one per equal time window. Match the placement of quieter and louder moments with original material. Compare the draft's `mean_abs_delta_db` after rendering. These values describe the whole mix. They cannot separate dialogue, music and effects. An estimated BPM describes a repeating pulse and can be half or twice the musical tempo. When a tempo is missing, listen for rhythm and avoid guessing a number.

Load this reference during Step 3 and Step 4 of `openclips-viral-clone` so the cloned video and graduated **Board** match the acoustic energy, pacing, and sound archetype of the **Reference** without ever reusing copyrighted audio — using **only `OPENCLIPS_API_KEY`** (zero extra vendor keys required).

## 1. Separate local observations from listening decisions

- On `account scout deconstruct`, use `payload.telemetry_only: true` and `payload.deep_audio: true` with a local MP4 for a **$0.00** study. `reference_blueprint.audio_dna` stores available integrated loudness, loudness range and a spectral tempo estimate. Verify the pulse by listening, especially for voice-led edits.
- Offline analysis skips speech recognition. A skipped provider and `wpm: 0` leave spoken pace unknown. When reliable timed speech is available, use `words ≈ target_wpm × duration_s / 60` as a writing budget. Check the actual read aloud. Choose a permitted Account voice.
- Mixed frequency bands can contain voice, percussion and music together. Treat local labels for register, sound type, stem ratios and event counts as guesses. Confirm the presence of a music bed or drums by ear. Use an original score or licensed music and newly recorded or generated foley. Preserve silence when it matters.
- Decide how far to duck the bed after listening. Store the chosen setting in `manner_patch.sound.duck_db` and the energy in `music_energy` (`none`, `low`, `medium` or `high`). Keep time-specific cues in the Playbook and align them to the new action.

## 2. Audition Pacing Before Full Generation

- On voice-led clones (`> 25s`), verify the opening `0–3s` hook timing first: check the first spoken word against a verified Reference onset when available (cold-feed target `<= 1.0s` with zero dead intro silence).
- Enable `edit.tight_cut: true` (`pause_max_s: 0.16–0.22` for rapid reels, `0.24–0.34` for calm explainers) before generating any **Presenter Take** so avatar spend is never wasted on dead air.

## 3. Real-Material & Frame-Locked SFX Layering

- Start from bundled real-material **Kit** stems (`page-flip-1`, `scroll-1`, `pencil-glide-1`, `scribble-1`) when the reference uses paper/editorial foley, or generate custom SFX (`sfx` plan items, which automatically route through `openclips-sfx` using `OPENCLIPS_API_KEY`) naming material, action, and mic distance.
- Bound every UI/transition SFX cue (`end_s` or `max_duration_s` with `0.04s` fade-out) strictly inside its visual beat so typing/whoosh sounds never bleed across a cut.
- Keep SFX tucked roughly `10–17 dB` below voice (`~1 cue/s` max on dense motion explainers; zero synthetic whooshes/chimes in calm cinema styles).

## 4. Mandatory Sound & Speech Verification

- Master every delivery to **`-14.0 LUFS` (`±2.0 LU`)** and **`<= -1.5 dBTP`** (hard fail above `-1.0 dBTP`).
- When optional Critic credentials are configured (`context.capabilities.paid_layer2_review.ready`), run `render` (`action: verify`, `critic: true`, `critic_modes: ["speech", "sound"]`) on non-English spoken clones after approval.
- Automated checks never substitute for listening: always ask the person to listen before recording an accepted **Verdict**.
