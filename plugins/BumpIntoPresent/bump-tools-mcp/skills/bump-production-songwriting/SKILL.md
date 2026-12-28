---
name: bump-production-songwriting
description: >-
  Prepare multitrack stems, chop beats, transcribe audio to MIDI, generate chords, write rhymes, manage samples, review vocal takes and build practice speed-ramps via Bump.fm MCP: Stem Prep, Beat Chopper, Audio to MIDI, Chord Progressions, Lyric & Rhyme Studio, CrateVault, RawTake and SlowTab.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Stem Prep, Production & Songwriting (8 Tools)

Remote Streamable HTTP MCP skill powered by **[tools.bump.fm](https://tools.bump.fm)** — free with a **Bump.fm Artist Account**.

- **Remote MCP Endpoint:** `https://tools.bump.fm/api/mcp`
- **Connect Portal & Bearer Key:** `https://tools.bump.fm/mcp`
- **Free Bump.fm Artist Account:** `https://bumpstart.bump.fm/submit`
- **OAuth 2.1 Discovery:** `https://tools.bump.fm/.well-known/oauth-protected-resource`
- **Server Card:** `https://tools.bump.fm/.well-known/mcp/server-card.json`

## Authentication Workflow

1. Create a free Bump.fm Artist Account at https://bumpstart.bump.fm/submit.
2. Connect via OAuth 2.1 (automatic in Claude, ChatGPT, Cursor, VS Code) OR mint a `bump_mcp_v1...` Bearer token at https://tools.bump.fm/mcp.
3. Pass `Authorization: Bearer <token>` on `tools/call`. `initialize` and `tools/list` are open without auth.

## Included Tools (8)

| Tool Name | Title | Purpose |
| :--- | :--- | :--- |
| `bump_stem_prep` | Stem Prep | Audit multitrack stems for clipping, silence, DC offset, duplicates, rate/length mismatches; auto-group & rename files; generate mixer session sheets. |
| `bump_beat_chopper_sampler` | Beat Chopper | Slice WAV loops into 9 MPC pads via transient detection, equal grid or Rhythm Roulette with pad timings and chop exports. |
| `bump_audio_to_midi` | Audio to MIDI | Transcribe monophonic melodies and chords from WAV audio into quantized MIDI notes and Base64 Standard MIDI (`.mid`) files. |
| `bump_chord_progression_generator` | Chord Progressions | Generate voice-led genre chord progressions in any key and tempo with downloadable Standard MIDI (`.mid`) output. |
| `bump_lyric_rhyme_studio` | Lyric & Rhyme Studio | Count syllables per line, measure meter/cadence consistency, map rhyme schemes and find perfect/slant/multi-syllable rhymes (55k+ dictionary). |
| `bump_crate_vault` | CrateVault | Classify WAV samples (one-shot/loop, BPM, key), locate missing DAW samples across file lists and build non-destructive duplicate cleanup scripts. |
| `bump_raw_take` | RawTake Vocal Review | Review a solo vocal recording for per-note pitch accuracy, drift, scoops, vibrato (without penalizing vibrato) and mic/AGC problems. |
| `bump_slow_tab` | SlowTab Practice Plan | Build progressive tempo speed-ramp schedules, compute slowed/transposed tuning math and format structured practice sheets. |

## Recommended Agent Workflows

- Audit and rename my 24 multitrack stems and generate a mixer session sheet with `bump_stem_prep`.
- Transcribe a vocal melody WAV to quantized MIDI notes + `.mid` file with `bump_audio_to_midi`.
- Analyze lyric syllables, cadence and multi-syllable slant rhymes with `bump_lyric_rhyme_studio`.
