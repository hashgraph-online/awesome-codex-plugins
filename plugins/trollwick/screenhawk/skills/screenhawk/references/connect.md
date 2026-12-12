# Connect the Screenhawk MCP

Server URL (Streamable HTTP): `https://screenhawk.dev/mcp`. The first call opens a Screenhawk sign-in in the
browser; a first sign-in opens a Free account. Restart or reload the agent after adding it.

| Client | Where | What |
| --- | --- | --- |
| Claude Code | a terminal, in the project folder | `claude mcp add --transport http screenhawk https://screenhawk.dev/mcp` |
| Claude Code (plugin) | inside Claude Code | `/plugin marketplace add trollwick/screenhawk` then `/plugin install screenhawk@screenhawk` (adds this skill and the MCP) |
| Codex | `~/.codex/config.toml` | `[mcp_servers.screenhawk]` then `url = "https://screenhawk.dev/mcp"` |
| Grok Build (formerly Cursor) | `~/.cursor/mcp.json` | `{ "mcpServers": { "screenhawk": { "url": "https://screenhawk.dev/mcp" } } }` |
| Antigravity CLI | a terminal | `agy mcp add screenhawk https://screenhawk.dev/mcp` |
| Antigravity CLI (plugin) | a terminal | `agy plugin install https://github.com/trollwick/screenhawk` (adds this skill and the MCP) |
| Any other MCP client | its MCP settings | the server URL above, transport Streamable HTTP |

Free MCP needs an account signed in with Google, GitHub or Microsoft; an account made with an email code can
link one of those, and the MCP's reply says how. Plans and every limit: https://screenhawk.dev/pricing.
