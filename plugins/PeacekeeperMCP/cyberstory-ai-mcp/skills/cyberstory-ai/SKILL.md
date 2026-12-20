---
name: cyberstory-ai
description: Use CyberStory AI remote MCP tools safely with read-first discovery and confirmation before mutating or credit-spending actions.
---

# CyberStory AI MCP Skill

Connect to **CyberStory AI** (`https://cyberstory.ai/mcp`) over Streamable HTTP + OAuth 2.1.

## Workflow

1. **Start with read-only tools** (`search_stories`, `list_my_stories`, `list_my_adventures`, `get_story_draft`) to inspect existing state, options, or catalogs.
2. **Confirm before mutating or spending credits:** Ask the user for explicit confirmation before calling write/generation/deployment tools (`create_story_draft`, `revise_story_draft`, `set_story_image_style`, `submit_story_for_review`).
3. **Never ask for or store passwords in files:** Authentication happens through the MCP host's OAuth 2.1 flow.

## Reference

- Setup & docs: https://cyberstory.ai/connect
- Privacy Policy: https://cyberstory.ai/privacy
- Support: `mcp@peacekeeper.com`
