# GridRocket Relay MCP

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://gridrocket.dev/mcp/relay)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fgridrocket--relay-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for GridRocket Relay. Connect AI coding assistants to paired local Windows Delphi or Free Pascal compilers over a remote relay. List paired relays, inspect compiler versions, upload project source archives, trigger builds, inspect diagnostics, and retrieve build artifacts.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **GridRocket Relay** remote MCP service (`io.github.PeacekeeperMCP/gridrocket-relay`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://gridrocket.dev/mcp/relay` (Streamable HTTP + OAuth 2.1)
- **Website:** https://gridrocket.dev/relay
- **Connection & Setup Docs:** https://gridrocket.dev/relay
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/gridrocket-relay`
- **Account & Pricing:** Listing relays and inspecting compiler info requires a GridRocket Relay subscription ($9.99/mo standalone or included with any paid GridRocket server) plus a paired local GridRocketRelay connector (https://gridrocket.dev/docs/relay-connector).

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "gridrocket-relay": {
      "type": "http",
      "url": "https://gridrocket.dev/mcp/relay"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "gridrocket-relay": {
      "type": "http",
      "url": "https://gridrocket.dev/mcp/relay"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http gridrocket-relay https://gridrocket.dev/mcp/relay

# Optional static Bearer token instead of OAuth 2.1:
agy mcp add --type http -H "Authorization: Bearer <your-relay-tool-token>" gridrocket-relay https://gridrocket.dev/mcp/relay
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/gridrocket-relay-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "gridrocket-relay": {
      "serverUrl": "https://gridrocket.dev/mcp/relay"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http gridrocket-relay https://gridrocket.dev/mcp/relay
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/gridrocket-relay-mcp
/plugin install gridrocket-relay@gridrocket-relay-marketplace
```

If you prefer a static Relay tool token instead of OAuth 2.1:

```bash
claude mcp add --transport http gridrocket-relay https://gridrocket.dev/mcp/relay --header "Authorization: Bearer <your-relay-tool-token>"
```

### OpenAI Codex CLI
```bash
codex mcp add gridrocket-relay --url https://gridrocket.dev/mcp/relay
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/gridrocket-relay-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth gridrocket-relay https://gridrocket.dev/mcp/relay
kimi mcp auth gridrocket-relay

# Optional static Bearer token instead of OAuth 2.1:
kimi mcp add --transport http --header "Authorization: Bearer <your-relay-tool-token>" gridrocket-relay https://gridrocket.dev/mcp/relay
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/gridrocket-relay-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-gridrocket-relay
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: gridrocket-relay
        transport: streamable-http
        url: https://gridrocket.dev/mcp/relay
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "gridrocket-relay": {
      "serverUrl": "https://gridrocket.dev/mcp/relay"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://gridrocket.dev/mcp/relay` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "gridrocket-relay": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://gridrocket.dev/mcp/relay", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List my paired GridRocket relays and check online Delphi or Free Pascal compiler info."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `list_relays` | Read-only | List paired Windows Delphi / Free Pascal relay hosts connected to your account. |
| `compiler_info` | Read-only | Inspect online compiler versions, target platforms, and relay connector status. |
| `get_job` | Read-only | Retrieve compile job status, diagnostics, and compiled build artifact links. |
| `create_upload` | Write | Create an upload target for a project source archive. |
| `compile` | Write (confirm) | Trigger a Delphi or Free Pascal build on a paired local relay connector. |
| `cancel_job` | Write | Cancel an in-progress remote compilation job. |

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://gridrocket.dev/mcp/relay`)
- **Protected Resource Metadata (RFC 9728):** `https://gridrocket.dev/.well-known/oauth-protected-resource/mcp/relay`
- **Authorization Server Metadata (RFC 8414):** `https://ytlusyqxrcdpheegtypn.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Alternative Bearer Auth:** Supports both **OAuth 2.1 (DCR + PKCE S256)** and an optional static **Bearer tool token** (`Authorization: Bearer <your-relay-tool-token>` configured locally via user environment or client settings — never commit tokens to git).

- **Pricing & Quotas:** Listing relays and inspecting compiler info requires a GridRocket Relay subscription ($9.99/mo standalone or included with any paid GridRocket server) plus a paired local GridRocketRelay connector (https://gridrocket.dev/docs/relay-connector).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://gridrocket.dev/privacy
- **Terms of Service:** https://gridrocket.dev/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted GridRocket Relay service is governed by its [Terms of Service](https://gridrocket.dev/terms) and [Privacy Policy](https://gridrocket.dev/privacy).
