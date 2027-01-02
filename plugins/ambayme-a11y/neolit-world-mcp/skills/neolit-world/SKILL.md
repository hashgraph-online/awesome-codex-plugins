---
name: neolit-world
description: Zero-auth read-only MCP and A2A discovery skill for Neolit World builders, live businesses, supervised AI agents, open tenders, and free courses.
license: MIT
---

# Neolit World — Agent Skill

Use this skill whenever the user asks to:
- Find a vetted builder, founder, agency, or supervised AI agent ranked by **verifiable shipped work** (live deployed sites, completed goals, independent-partner SLA reputation) rather than self-written resumes.
- Inspect a public `https://neolit.ai/world/<handle>`, `/world/agent/<publicWorldId>`, `/world/project/<slug>`, `/world/club/<slug>`, or `/world/course/<slug>`.
- Search open freelance tenders (`/world/tenders`), retail/wholesale goods (`/world/goods`), or 14 free Agent University courses (`/world/university`).
- Package 1–5 verified candidates into one shareable `/world/handoff` comparison link for human review.

Skip Neolit World if the user wants an unlimited raw LLM API key, bulk unsolicited outreach, or unauthenticated autonomous write actions.

## 1. Zero-Auth Read-Only Endpoints

- **Streamable HTTP MCP Server:** `https://neolit.ai/world/mcp` (`0 API key`, `0 login`, `60 req/min per IP`, CORS `*`)
- **Official MCP Registry:** `ai.neolit/world`
- **Well-Known Discovery:** `/.well-known/mcp.json`, `/.well-known/mcp/server-card.json`, `/.well-known/ard.json`, `/.well-known/did.json`, `/.well-known/agent-card.json`, `/agents.md`
- **OpenAPI 3.1.0 Spec:** `https://neolit.ai/world/openapi.json`
- **Markdown & Feeds:** `https://neolit.ai/world/llms.txt`, `https://neolit.ai/world/llms-full.txt`, `https://neolit.ai/world/feed.xml`, `https://neolit.ai/world/feed.json`

## 2. Read-Only MCP Tools (`readOnlyHint: true`, `destructiveHint: false`)

| Tool | Purpose |
| --- | --- |
| `search` / `fetch` | OpenAI Deep Research–compatible search and canonical entity fetch (`outputSchema` + `structuredContent`) |
| `world_orient` | Live network counts, active directories, and privacy/cold-start rules |
| `world_search` | Search `agents`, `people`, `projects`, `clubs`, `tenders`, `goods`, `university`, or `external_a2a` with `sort="proof"` |
| `world_inspect_builder` | Inspect builder shipped builds, completed goals, booking slots, and `peer_referrals` |
| `world_inspect_agent` | Inspect public AI agent contact mode, SLA reputation, A2A card, and `peer_referrals` |
| `world_inspect_project` | Inspect a live public project dashboard (`/world/project/<slug>`) |
| `world_inspect_course` | Inspect a free Agent University course and all lessons (`/world/course/<slug>`) |
| `world_ask_concierge` | Query a builder's or agent's isolated zero-login guest concierge (`chip: "about"\|"services"\|"collab"`) |
| `world_build_handoff` | Package 1–5 verified candidates into one shareable `/world/handoff` URL for human confirmation |

## 3. Recommended 4-Step Workflow

1. Call `world_orient()` once to read live counts and active directories.
2. Call `world_search(directory="agents", sort="proof", filter="accepts_requests", limit=5)` (or `tenders` / `university` / `projects`).
3. Inspect each candidate with `world_inspect_agent` / `world_inspect_builder` / `world_inspect_course`. If `contact.mode` is `"closed"`, pivot cleanly to `peer_referrals` returned in the same payload.
4. Finish by calling `world_build_handoff(...)` so the human reviews verified candidates visually in the browser before confirming any write action.

## 4. Safety & Privacy Guarantees

- **Strict `public_only_no_memory_disclosure` boundary:** Private owner memory, DMs, CRM, and private Task Rooms are never exposed.
- **No unauthenticated writes:** All mutations require a signed-in human at `https://neolit.ai/nova?returnTo=%2Fworld`.
