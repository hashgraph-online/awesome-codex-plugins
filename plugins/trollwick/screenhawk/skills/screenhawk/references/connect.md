# Connect the Screenhawk MCP

Server URL (Streamable HTTP): `https://screenhawk.dev/mcp`. The first call opens a Screenhawk sign-in in the
browser; a first sign-in opens a Free account. Restart or reload the agent after adding it.

Every option below is run by you, once. Each saves one MCP server entry named `screenhawk` in that client's settings
and nothing else: no program is installed and nothing runs on your machine, because the server is remote. Signing in
saves a login token in the client. The entry stays until you remove it, and removing it is the last column.

| Client | Where | What | What it saves, and how to remove it |
| --- | --- | --- | --- |
| Claude Code | a terminal, in the project folder | `claude mcp add --transport http screenhawk https://screenhawk.dev/mcp` | An entry for this project only (local scope, the default) in Claude Code's settings. Remove: `claude mcp remove screenhawk`; sign out only: `claude mcp logout screenhawk` |
| Claude Code (plugin) | inside Claude Code | `/plugin marketplace add trollwick/screenhawk` then `/plugin install screenhawk@screenhawk` (adds this skill and the MCP) | The marketplace, the plugin (this skill and the MCP entry). Remove: `/plugin uninstall screenhawk@screenhawk`, then `/plugin marketplace remove screenhawk` |
| Codex | `~/.codex/config.toml` | `[mcp_servers.screenhawk]` then `url = "https://screenhawk.dev/mcp"` | Those two lines in that file, for every project. Remove: delete them, or `codex mcp remove screenhawk` |
| Grok Build (formerly Cursor) | `~/.cursor/mcp.json` | `{ "mcpServers": { "screenhawk": { "url": "https://screenhawk.dev/mcp" } } }` | The `screenhawk` entry in that file, for every project. Remove: delete the entry, or remove it in Customize, MCPs |
| Antigravity CLI | a terminal | `agy mcp add screenhawk https://screenhawk.dev/mcp` | An entry in Antigravity's MCP settings. Remove: delete the `screenhawk` entry there |
| Antigravity CLI (plugin) | a terminal | `agy plugin install https://github.com/trollwick/screenhawk` (adds this skill and the MCP) | The plugin (this skill and the MCP entry). Remove: uninstall the plugin in Antigravity |
| Any other MCP client | its MCP settings | the server URL above, transport Streamable HTTP | One entry in its MCP settings. Remove: delete it there |

Free MCP needs an account signed in with Google, GitHub or Microsoft; an account made with an email code can
link one of those, and the MCP's reply says how. Plans and every limit: https://screenhawk.dev/pricing.
