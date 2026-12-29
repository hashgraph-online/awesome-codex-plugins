---
name: bump-royalty-music-business
description: >-
  Audit independent music royalties, detect Spotify playlist bots, build standalone smart links + Meta CAPI payloads and watermark/license beats via Bump.fm MCP: RoyaltyLedger (DistroKid/CD Baby/TuneCore/LANDR/RouteNote CSVs), Playlist Forensics, ClickBridge and DirectBeat.
license: MIT
compatibility: Works with any Streamable HTTP MCP client (Claude Code, Claude Desktop, ChatGPT, Cursor, Windsurf, VS Code Copilot, Codex, Antigravity, OpenClaw). Free Bump.fm Artist Account required for tool calls.
metadata:
  author: Bump.fm
  version: "3.1.0"
  homepage: https://tools.bump.fm/mcp
  repository: https://github.com/BumpIntoPresent/bump-tools-mcp
---

# Bump Music Business, Royalties & Smart Links (4 Tools)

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
| `bump_royalty_ledger` | RoyaltyLedger | Parse DistroKid/CD Baby/TuneCore/LANDR/RouteNote CSV/TSV statements, flag $0 payouts & YouTube Red gaps, reconcile splits, draft SoundExchange LOD & ISRC diffs. |
| `bump_playlist_forensics` | Playlist Forensics | Spotify for Artists daily CSV Z-score bot-spike audit, save-rate/SPL anomaly check, distributor/Spotify dispute drafts and playlist tracklist risk checks. |
| `bump_click_bridge` | ClickBridge | Compile a <15KB standalone release smart-link HTML page, audit store links, build Meta Pixel + CAPI deduplicated payloads and calculate Cost-Per-Stream. |
| `bump_direct_beat` | DirectBeat | Mix audible TagLock watermarks into WAV beat previews, measure separation resilience and generate 0%-commission lease/exclusive beat license templates. |

## Recommended Agent Workflows

- Parse my DistroKid TSV with `bump_royalty_ledger` to find $0 payouts, YouTube Red gaps and collaborator split totals.
- Check my Spotify for Artists daily CSV for bot spikes with `bump_playlist_forensics` and draft a distributor dispute note.
- Compile a standalone <15KB smart-link HTML page and Meta CAPI test event with `bump_click_bridge`.
