---
name: bump-promo-clips-editing
description: >-
  Extract highest-energy 15s/30s/60s social hooks (Hook Clipper), generate synced LRC/SRT/VTT lyric captions (Music Visualizer), shift pitch/speed for Slowed+Reverb or Nightcore (Pitch/Speed Changer) and trim seamless crossfaded loops (Trimmer & Looper) via Bump.fm MCP.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Promo Clips, Lyric Captions & Editing (4 Tools)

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

## Included Tools (4)

| Tool Name | Title | Purpose |
| :--- | :--- | :--- |
| `bump_viral_hook_clipper` | Hook Clipper | Rank highest-energy 15s, 30s and 60s TikTok/Reels/Bumpstart promo hooks and export faded WAV clips. |
| `bump_music_visualizer` | Lyric Captions & Visualizer | Generate timed `.LRC`, `.SRT` and `.VTT` lyric captions plus 9:16/16:9 audio visualizer plans. |
| `bump_pitch_speed_changer` | Pitch, Speed & Reverb | Semitone/tempo transposition math (Slowed+Reverb, Nightcore) and WSOLA time-stretched WAV rendering. |
| `bump_audio_trimmer_looper` | Trimmer & Looper | Zero-crossing audio trimming, cosine fade-in/out curves and equal-power crossfaded seamless loops. |

## Recommended Agent Workflows

- Rank the top 15-second TikTok/Reels hooks in my WAV and return a faded clip with `bump_viral_hook_clipper`.
- Generate synced `.LRC`, `.SRT` and `.VTT` lyric captions with `bump_music_visualizer`.
- Render a clean zero-crossing seamless crossfaded loop with `bump_audio_trimmer_looper`.
