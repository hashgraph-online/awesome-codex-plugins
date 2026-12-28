---
name: bump-dj-live-stage
description: >-
  Convert DJ libraries across Rekordbox XML, Traktor NML, VirtualDJ XML, M3U8 and CSV with CDJ USB & Fake-FLAC checks (StickBridge) and transpose ChordPro/Nashville charts or synthesize split L-backing / R-click+chime live stems (StageCue) via Bump.fm MCP.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump DJ Libraries & Live Stage Rig (2 Tools)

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

## Included Tools (2)

| Tool Name | Title | Purpose |
| :--- | :--- | :--- |
| `bump_stick_bridge` | StickBridge | Convert DJ libraries between Rekordbox XML, Traktor NML, VirtualDJ XML, M3U8 and CSV; audit CDJ USB compatibility, FAT32 names and Fake-FLAC WAVs. |
| `bump_stage_cue` | StageCue | Transpose ChordPro/lyric charts, find capo positions, write Nashville numbers and synthesize stereo L-backing / R-click+chime live WAV stems. |

## Recommended Agent Workflows

- Convert my Rekordbox XML to Traktor NML and audit CDJ-2000NXS2 cue limits and FAT32 paths with `bump_stick_bridge`.
- Transpose a ChordPro chart up 2 semitones, suggest capo positions and render a stereo L-backing / R-click track with `bump_stage_cue`.
