# MCP client snippets

## Add the Scalekit MCP server

For an agent the Scalekit CLI doesn't set up. The server is `https://mcp.scalekit.com/`, Streamable HTTP, named `scalekit`, with OAuth: no token, the agent opens a browser sign-in on first use.

- **Grok:** `grok mcp add --transport http scalekit https://mcp.scalekit.com/`. Then in the session, `/mcps`, press `r` to refresh, select `scalekit` and press `i` to sign in. Check with `grok mcp doctor scalekit`.
- **An agent with its own MCP add command** (`<agent> mcp add …`): use it with HTTP transport and the URL above.
- **An agent with a JSON config:** add under its `mcpServers` (or `servers`) block:

  ```json
  "scalekit": { "type": "http", "url": "https://mcp.scalekit.com/" }
  ```

- **A stdio-only agent:** bridge with `mcp-remote`, which also handles the sign-in:

  ```json
  "scalekit": { "command": "npx", "args": ["-y", "mcp-remote", "https://mcp.scalekit.com/"] }
  ```

Any command the user runs here goes in a separate terminal window. Most agents need a restart or a new session to load a new server.

# Tool pack snippets

Commands you can't run yourself go to the user in a separate terminal window, from inside the pack folder.

Fill `<name>`, `<url>` and `<token>` with the pack name, its `mcp_server_url` and the minted token. Give the user only the snippet for their client.

## Claude Code

```bash
claude mcp add --transport http <name> <url> --header "Authorization: Bearer <token>"
```

Run it from inside the pack folder: the default local scope ties the pack to that folder. Confirm with `claude mcp list` from the same folder.

## Claude (claude.ai or Desktop)

Settings → Connectors → Add custom connector. Enter `<url>`. Under Request headers add `Authorization` = `Bearer <token>`.

## Cursor

In `~/.cursor/mcp.json`, under `"mcpServers"`:

```json
"<name>": { "url": "<url>", "headers": { "Authorization": "Bearer <token>" } }
```

## VS Code (Copilot)

In `.mcp.json` at the workspace root, or `~/.copilot/mcp-config.json`, under `"mcpServers"`:

```json
"<name>": { "type": "http", "url": "<url>", "headers": { "Authorization": "Bearer <token>" } }
```

Keep the real token out of shared repositories.

## Grok

Run from inside the pack folder; `--scope project` writes `.grok/config.toml` there, so the pack loads in that folder:

```bash
grok mcp add --scope project --transport http <name> <url> --header "Authorization: Bearer <token>"
```

Confirm with `grok mcp doctor <name>` from the same folder.

## Codex CLI

```bash
export SCALEKIT_TOOLPACK_TOKEN=<token>
```

Then in `~/.codex/config.toml`:

```toml
[mcp_servers.<name>]
url = "<url>"
bearer_token_env_var = "SCALEKIT_TOOLPACK_TOKEN"
```

## Other

An MCP server over Streamable HTTP at `<url>`, with header `Authorization: Bearer <token>`.
