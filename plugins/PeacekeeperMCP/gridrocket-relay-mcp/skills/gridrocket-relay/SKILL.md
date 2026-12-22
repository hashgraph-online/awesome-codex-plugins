---
name: gridrocket-relay
description: Use GridRocket Relay remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# GridRocket Relay MCP Skill

Connect to **GridRocket Relay** (`https://gridrocket.dev/mcp/relay`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`list_relays`, `compiler_info`, `get_job`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`create_upload`, `compile`, `cancel_job`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://gridrocket.dev/relay
- Privacy Policy: https://gridrocket.dev/privacy
- Support: `mcp@peacekeeper.com`
