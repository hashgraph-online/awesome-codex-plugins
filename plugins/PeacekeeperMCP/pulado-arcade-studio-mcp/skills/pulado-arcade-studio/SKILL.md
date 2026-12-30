---
name: pulado-arcade-studio
description: Use Pulado Arcade Studio remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# Pulado Arcade Studio MCP Skill

Connect to **Pulado Arcade Studio** (`https://www.pulado.com/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`list_games`, `get_game`, `describe_game`, `describe_mods`, `describe_scene`, `describe_mechanics`, `get_chat`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`create_game`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://www.pulado.com/connect
- Privacy Policy: https://www.pulado.com/privacy
- Support: `mcp@peacekeeper.com`
