---
name: bump-mastering-release
description: >-
  Master stereo tracks and verify music releases for Spotify, Apple Music, DistroKid, TuneCore and CD Baby via Bump.fm MCP: Track Report, Quick Master, EBU R128 LUFS Loudness Meter, Release Readiness & Split Sheet PDF, Cover Art Studio (3000x3000 & Canvas specs), MP3/WAV/FLAC/M4A Metadata Tagger, Lossless Audio Converter and Release Planner ICS calendars.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Mastering & Release Readiness (8 Tools)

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
| `bump_track_report` | Track Report | Full pre-release song check in one call: LUFS, true peak, clipping, stereo/mono, silence, Fake-FLAC cutoff, BPM, key and best 15s hook. |
| `bump_quick_master` | Quick Master | Stereo mastering chain (tone, glue compression, warmth, width, true-peak limiter) with Clean/Warm/Open/Loud presets and optional WAV output. |
| `bump_lufs_loudness_meter` | LUFS Loudness Meter | EBU R128 integrated/short-term LUFS, loudness range, 4x true peak, Spotify/Apple/YouTube/Tidal/Amazon/Deezer playback deltas and WAV normalization. |
| `bump_release_readiness_checker` | Release Readiness & Splits | Distributor master & cover audit (TuneCore/CD Baby/Spotify), streaming payout estimator, and printable 100% collaborator Split Sheet PDF. |
| `bump_cover_art_studio` | Cover Art Studio | Check JPG/PNG cover artwork against store rules (3000²/4000², CMYK, zoom, banned URLs/handles/prices/store names) + safe zones for all 7 social/Canvas sizes. |
| `bump_music_metadata_tagger` | Metadata & Cover Art | Read and write lossless MP3 ID3v2, WAV RIFF, FLAC Vorbis and M4A tags + embedded cover art without re-encoding audio. |
| `bump_audio_converter` | Lossless Audio Converter | Filtered WAV sample-rate conversion (44.1–96 kHz), 16-bit dithered / 24-bit depth conversion, mono/stereo fold-down and clipping guard. |
| `bump_release_planner` | Release Planner | Turn any release date into a dated rollout checklist (mix, upload, Spotify playlist pitch deadlines) and export an `.ics` calendar. |

## Recommended Agent Workflows

- Start with `bump_track_report` on `https://.../master.wav` to get loudness, true peak, stereo, cutoff, BPM, key and best 15s hook.
- Master to -14 LUFS / -1 dBTP with `bump_quick_master` (style: clean, warm, open or loud).
- Generate a 50/50 collaborator split sheet PDF with `bump_release_readiness_checker` and a 6-week rollout `.ics` calendar with `bump_release_planner`.
