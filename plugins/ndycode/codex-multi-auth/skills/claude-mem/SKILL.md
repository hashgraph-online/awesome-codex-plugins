---
name: claude-mem
description: Configure and use optional Claude-Mem persistent memory (local stdio MCP or hosted OAuth 2.1 Streamable-HTTP MCP, plus opt-in :37777 helper) alongside codex-multi-auth without altering OAuth or rate-limit behavior.
---

# claude-mem

Use this opt-in companion skill when you want persistent cross-session recall in Codex CLI sessions managed by `codex-multi-auth`.

`codex-multi-auth` leaves all memory features **disabled by default** and keeps OAuth login, token storage, and rate-limit/rotation behavior completely unchanged.

## Quick Setup (Opt-In MCP)

Add one of the pinned transports below to `~/.codex/config.toml` (see [`mcp.claude-mem.toml`](./mcp.claude-mem.toml)):

### Option A: Local stdio MCP (no API key for local SQLite/FTS5 reads)

Prerequisites: Node `^20.19.0 || >=22.12.0` and Bun `>=1.2.16`, plus one-time initialization:

```bash
npx claude-mem install
```

Register via Codex CLI or add to `~/.codex/config.toml`:

```bash
codex mcp add claude-mem -- npx -y claude-mem@17.18.1 mcp
```

```toml
[mcp_servers.claude_mem]
command = "npx"
args = ["-y", "claude-mem@17.18.1", "mcp"]

[mcp_servers.claude_mem.env]
CLAUDE_MEM_PROJECT = "your-project-slug"
```

### Option B: Hosted Streamable-HTTP MCP (OAuth 2.1 PKCE + RFC 7591 DCR)

Endpoint: `https://cmem.ai/api/mcp` (OAuth 2.1 PKCE + dynamic client registration at `https://cmem.ai/oauth/register`; no static API keys).

```toml
[mcp_servers.claude_mem]
url = "https://cmem.ai/api/mcp"
```

## 3-Step Progressive Disclosure Workflow

1. **Search index (`search`)**: Query compact observation summaries scoped strictly to `CLAUDE_MEM_PROJECT`.
2. **Timeline context (`timeline`)**: Expand surrounding events around a selected `anchor` observation ID or `query`.
3. **Full details (`get_observations`)**: Fetch full observation records only for the selected IDs.

## Companion TypeScript Helper (Disabled by Default)

For Node tooling that pairs with `codex-multi-auth` (`codex-multi-auth/claude-mem`), the optional loopback client stays disabled unless `CLAUDE_MEM_ENABLED=true` and `CLAUDE_MEM_PROJECT` are explicitly set:

- Writes (`POST /api/memory/save`) remain disabled (`allowSave: false`) unless explicitly opted in.
- `<private>` scopes and common credentials (`Bearer`, API keys, PEM keys) are scrubbed locally before any write, failing closed on oversized or un-scrubbable payloads.
- Loopback-only (`http://127.0.0.1:37777`) by default; non-loopback remotes require `allowRemote: true` with `https://`.

## Compliance & Boundaries

- Never store OAuth tokens, refresh tokens, `auth.json` contents, or `cma_local_*` secrets inside memory notes.
- Project homepage: `https://github.com/thedotmack/claude-mem` (`Apache-2.0`).
