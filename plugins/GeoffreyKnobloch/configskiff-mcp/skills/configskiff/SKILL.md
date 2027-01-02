---
name: configskiff
description: Convert eligible remote HTTPS MCP entries from Antigravity mcp_config.json into Codex config.toml blocks offline with explicit tool allowlists and approval prompts using ConfigSkiff MCP by NEANT TV. Use when auditing local Antigravity MCP registries or generating a reviewed Codex TOML block without migrating logins or credentials.
---

# ConfigSkiff MCP by NEANT TV

Use **ConfigSkiff MCP** (`configskiff-mcp`, built by [NEANT TV](https://neant.tv)) to inspect a local Antigravity MCP registry directory and convert an eligible remote HTTPS `/mcp` server entry into a Codex `config.toml` block offline, with zero runtime dependencies and zero network requests.

## Capabilities & Boundaries

- Reads `mcp_config.json` and `plugins/<id>/mcp_config.json` under a single trusted root directory (max file size 1 MiB; skips symlinks and junctions).
- Accepts remote entries with exactly one of `serverUrl`, `httpUrl`, or `url` using a lowercase HTTPS domain and path `/mcp` or `/mcp/` (strips a single simple `utm_source` query parameter; ignores `timeoutSeconds`, `disabled: false`, `enabled: true`, and `type`/`transport` set to `http`, `streamable-http`, or `streamableHttp`).
- Skips local `command` entries, disabled entries, custom headers, environment variables, embedded credentials, alternate paths, custom ports, IP addresses, localhost, tool restrictions, and other query strings.
- Never contacts discovered endpoints, never writes `~/.codex/config.toml` automatically, and never transfers OAuth tokens or secrets.

## Setup

### Local Stdio MCP Server

Configure a fixed, trusted registry directory at startup:

```json
{
  "mcpServers": {
    "configskiff": {
      "command": "node",
      "args": ["/absolute/path/configskiff-mcp/bin/handoff.mjs", "serve", "/absolute/path/registry"]
    }
  }
}
```

### CLI Usage (Node.js 22+)

```sh
# Run the built-in synthetic demo
configskiff demo

# List entry labels and eligibility statuses in a local registry directory
configskiff list /absolute/path/registry

# Render one TOML block for a verified entry and explicit tool allowlist
configskiff export /absolute/path/registry <source> <expected_url> <alias> <tool1,tool2>

# Start the read-only stdio MCP server pinned to a directory
configskiff serve /absolute/path/registry
```

## MCP Tools (Read-Only, Local-Only)

1. **`list_entries`** (`{}`):
   - Scans the startup registry directory and returns a JSON array of `{ "source": string, "status": string }` for up to 500 entries.
   - Possible statuses: `review` (eligible for export), `local-command`, `disabled`, `custom-settings`, `unsupported`, `custom-endpoint`, `invalid`, `invalid-name`, `invalid-file`, `unsafe-file`.
   - Never returns URLs, headers, or secrets. Treat returned labels as potentially private.

2. **`preview_toml`** (`{ source, endpoint, alias, tools }`):
   - `source` (string): Exact entry label returned by `list_entries` (for example `main/monitor` or `plugin/metrics/monitor`).
   - `endpoint` (string): Independently verified public HTTPS URL ending in `/mcp` or `/mcp/`. Must match the entry in the manifest.
   - `alias` (string): Unused Codex server alias matching `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}$`.
   - `tools` (array of 1 to 128 unique strings): Explicit tool names matching `^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$`.
   - Returns a `[mcp_servers.<alias>]` TOML block with `url`, `enabled_tools`, and `default_tools_approval_mode = "prompt"`.

## Recommended Workflow

1. Call `list_entries` (or run `configskiff list ROOT`) to identify entries with status `review`.
2. Independently verify the provider's exact HTTPS `/mcp` endpoint URL and the exact permissions of every tool name you plan to allowlist.
3. Call `preview_toml` (or run `configskiff export`) with the verified `source`, `endpoint`, unused `alias`, and explicit `tools` list.
4. Review the rendered TOML block and paste it manually into `~/.codex/config.toml`, keeping `default_tools_approval_mode = "prompt"` enabled.
5. Authenticate separately in Codex if required (`codex mcp login ALIAS`) and review the requested scopes. Never pass secrets, API keys, or cookies into any ConfigSkiff argument.

## Links

- **Official Docs:** https://neant.tv/tools/configskiff-mcp
- **Repository:** https://github.com/GeoffreyKnobloch/configskiff-mcp
- **Built by NEANT TV:** https://neant.tv
