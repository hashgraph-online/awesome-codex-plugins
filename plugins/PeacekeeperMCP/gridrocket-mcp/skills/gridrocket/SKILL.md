---
name: gridrocket
description: Use GridRocket remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# GridRocket MCP Skill

Connect to **GridRocket** (`https://gridrocket.dev/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`list_plans`, `list_my_servers`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (mutating tools).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://gridrocket.dev/connect
- Privacy Policy: https://gridrocket.dev/privacy
- Support: `mcp@peacekeeper.com`
