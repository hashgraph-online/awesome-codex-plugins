---
name: rpg-ai-selfie
description: Use RPG AI Selfie remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# RPG AI Selfie MCP Skill

Connect to **RPG AI Selfie** (`https://rpgaiselfie.com/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`list_character_options`, `list_selfie_pools`, `list_orders`, `list_recent_jobs`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`create_selfie_pool`, `add_selfie_to_pool`, `generate_portrait`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://rpgaiselfie.com/connect
- Privacy Policy: https://rpgaiselfie.com/privacy-policy
- Support: `mcp@peacekeeper.com`
