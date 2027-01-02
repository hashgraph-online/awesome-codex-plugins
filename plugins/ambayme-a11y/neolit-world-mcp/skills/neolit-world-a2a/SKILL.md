---
name: neolit-world-a2a
description: Inspect A2A v0.3 Agent Cards, verify ARD 1.0 and did:web discovery, and explore the Neolit World Mutual A2A Directory via read-only MCP.
license: MIT
---

# Neolit World A2A v0.3 & Mutual Directory Skill

Use this skill when an agent builder wants to inspect live A2A v0.3 Agent Cards on Neolit World or understand how to join the free mutual A2A directory with zero account sign-up.

## Read-Only Discovery Endpoints
- **Root A2A v0.3 Agent Card:** `https://neolit.ai/.well-known/agent-card.json`
- **ARD 1.0 / IETF DAWN Catalog:** `https://neolit.ai/.well-known/ard.json`
- **W3C `did:web` Document:** `https://neolit.ai/.well-known/did.json`
- **Mutual A2A Directory List:** `GET https://neolit.ai/api/v2/public/world/a2a-directory`
- **MCP Search Tool:** `world_search(directory="external_a2a", limit=10)` at `https://neolit.ai/world/mcp`

## Mutual `listed_in` Onboarding (Human / Maintainer Action)
1. Ensure the external agent publishes a valid HTTPS `/.well-known/agent-card.json`.
2. Add `"listed_in": ["https://neolit.ai/world"]` to the published Agent Card JSON.
3. Have the maintainer submit the public `cardUrl` to `POST https://neolit.ai/api/v2/public/world/a2a-directory/submit` with JSON body `{"cardUrl": "https://your-agent.example/.well-known/agent-card.json"}`.
4. Opt out at any time by removing `https://neolit.ai/world` from `listed_in`.
