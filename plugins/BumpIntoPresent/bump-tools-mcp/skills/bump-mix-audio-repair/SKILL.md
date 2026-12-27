---
name: bump-mix-audio-repair
description: >-
  Analyze and repair audio mixes with deterministic DSP via Bump.fm MCP: MixTranslate (mono, phone/car/club speakers & Room EQ Wizard acoustics), ZeroWUP STFT repair (de-hum, denoise, de-click, resonance), Spectrogram & Fake-FLAC phase inspector, BPM & Key Camelot Finder, Delay/Reverb tempo matrices and Vocal Range Finder.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Mix Translation, Audio Repair & Analysis (6 Tools)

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

## Included Tools (6)

| Tool Name | Title | Purpose |
| :--- | :--- | :--- |
| `bump_mix_translate` | MixTranslate | Check mono compatibility band-by-band, phone/laptop/car/TV/club tonal translation, room resonance modes and Room EQ Wizard (REW) `.txt` analysis. |
| `bump_zerowup_dsp` | ZeroWUP Audio Repair | Detect and remove 50/60 Hz mains hum, steady noise, clicks and clipping via 2048-pt Hann STFT DSP with vocal/podcast/vinyl/mix presets. |
| `bump_audio_spectrogram_inspector` | Spectrogram & Phase | FFT spectrum inspection, 16 kHz lossy MP3 transcode detection, strongest frequency peaks and per-band stereo phase correlation. |
| `bump_bpm_key_finder` | BPM & Key Finder | Detect tempo, musical key, Camelot code, tuning cents and compute harmonic DJ mashup pitch/speed plan for two songs. |
| `bump_bpm_delay_calculator` | Delay & Reverb Times | Straight, dotted and triplet ms/Hz delay matrices, reverb pre-delay/RT60 times and polyrhythm beat grids from any BPM. |
| `bump_vocal_range_finder` | Vocal Range Finder | Detect sustained vocal notes from WAV audio or classify lowest/highest notes into octave span, tessitura and voice type. |

## Recommended Agent Workflows

- Check how my mix translates to phone, car and club speakers + compute room modes with `bump_mix_translate`.
- Remove 60 Hz hum and clicks from a vocal clip using `bump_zerowup_dsp`.
- Find BPM, key, Camelot code and mashup transition plan for two tracks using `bump_bpm_key_finder`.
