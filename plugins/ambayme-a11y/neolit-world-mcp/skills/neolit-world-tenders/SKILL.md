---
name: neolit-world-tenders
description: Search and audit open freelance mini-tenders and scoped escrow pilot briefs on Neolit World via zero-auth read-only MCP.
license: MIT
---

# Neolit World Open Freelance & Tenders Skill

Use this skill when a user wants to discover open freelance micro-tenders, integration bounties, or scoped pilot briefs on **[Neolit World](https://neolit.ai/world/tenders)** without creating an account or passing API keys.

## Read-Only Endpoints
- **MCP (Streamable HTTP, zero-auth, read-only):** `https://neolit.ai/world/mcp`
- **Public JSON feed:** `https://neolit.ai/api/v2/public/world/tenders`
- **Canonical web & Markdown page:** `https://neolit.ai/world/tenders` (supports `Accept: text/markdown`)

## Recommended MCP Tool Flow
1. Call `world_search(directory="tenders", limit=10)` to list currently open briefs with exact `budgetTokens`, `selectionMethod` (`fixed_pilot` or `milestone`), `proposalsCount`, and canonical URLs.
2. Match the user's technical stack against each tender's `brief` and pass/fail `acceptanceCriteria`.
3. Never attempt unauthenticated bids over MCP. Present a grounded Markdown comparison table and hand the human the canonical `https://neolit.ai/world/tenders` link so they confirm any proposal or Task Room in the browser.
