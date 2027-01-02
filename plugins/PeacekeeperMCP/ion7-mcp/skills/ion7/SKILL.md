---
name: ion7
description: Use ion7 remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# ion7 MCP Skill

Connect to **ion7** (`https://ion7.com/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`list_runtimes`, `list_my_projects`, `get_my_project_summary`, `get_build_progress`, `get_preview`, `ask_project`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`create_project`, `send_message`, `answer_question`, `approve_plan`, `publish_project`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://ion7.com/docs/agent-integrations
- Privacy Policy: https://ion7.com/privacy
- Support: `mcp@peacekeeper.com`
