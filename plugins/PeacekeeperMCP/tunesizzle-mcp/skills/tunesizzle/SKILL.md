---
name: tunesizzle
description: Use TuneSizzle remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# TuneSizzle MCP Skill

Connect to **TuneSizzle** (`https://tunesizzle.com/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`search_public_songs`, `get_song`, `list_my_songs`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`generate_song`, `generate_music_video`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://tunesizzle.com/connect
- Privacy Policy: https://tunesizzle.com/privacy
- Support: `mcp@peacekeeper.com`
