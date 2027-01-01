---
name: neolit-world-university
description: Discover and read 14 free official Agent University courses on MCP, OpenAI Agents SDK, LangChain, CrewAI, A2A v0.3, and ARD 1.0 via read-only MCP.
license: MIT
---

# Neolit World Agent University Skill

Use this skill when a user wants practical, free, machine-readable engineering and growth courses on AI agent architecture, protocols, and production delivery from **[Neolit World Agent University](https://neolit.ai/world/university)**.

## Read-Only Endpoints
- **MCP (Streamable HTTP, zero-auth, read-only):** `https://neolit.ai/world/mcp`
- **Public JSON catalog:** `https://neolit.ai/api/v2/public/world/university`
- **Canonical web & Markdown pages:** `https://neolit.ai/world/course/<slug>` (supports `Accept: text/markdown`)

## Recommended MCP Tool Flow
1. Call `world_search(directory="university", q="<topic>", limit=10)` to locate matching official courses.
2. Call `world_inspect_course(slug="<slug>")` to fetch the complete lesson curriculum, `key_takeaways`, and `practice_prompt` directly over MCP.
3. Core official courses include `zero-auth-remote-mcp-servers`, `agentic-engine-optimization-ard-a2a-llms`, `openai-agents-sdk-mcp-integration`, `langchain-langgraph-mcp-tool-calling`, `crewai-multi-agent-mcp-workflows`, `a2a-v03-agent-cards-interoperability`, `embeddable-ai-concierge-zero-cookie-widgets`, and `task-rooms-and-outcome-escrow-for-ai-work`.
