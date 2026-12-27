# GridRocket MCP

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://gridrocket.dev/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fgridrocket-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for GridRocket. Browse 45 cloud AI agent server plans across regions (Hermes, Paperclip, PasClaw, OpenClaw, OpenCode), inspect server status and health checks, launch, reboot, or destroy machines, and proxy authenticated HTTP requests to deployed agents.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **GridRocket** remote MCP service (`io.github.PeacekeeperMCP/gridrocket`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://gridrocket.dev/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://gridrocket.dev
- **Connection & Setup Docs:** https://gridrocket.dev/connect
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/gridrocket`
- **Account & Pricing:** Browsing server plans and listing your instances is free; launching dedicated cloud servers requires a paid GridRocket monthly subscription (starting at $99/mo).

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "gridrocket": {
      "type": "http",
      "url": "https://gridrocket.dev/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "gridrocket": {
      "type": "http",
      "url": "https://gridrocket.dev/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http gridrocket https://gridrocket.dev/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/gridrocket-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "gridrocket": {
      "serverUrl": "https://gridrocket.dev/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http gridrocket https://gridrocket.dev/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/gridrocket-mcp
/plugin install gridrocket@gridrocket-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add gridrocket --url https://gridrocket.dev/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/gridrocket-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth gridrocket https://gridrocket.dev/mcp
kimi mcp auth gridrocket
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/gridrocket-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-gridrocket
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: gridrocket
        transport: streamable-http
        url: https://gridrocket.dev/mcp
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "gridrocket": {
      "serverUrl": "https://gridrocket.dev/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://gridrocket.dev/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "gridrocket": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://gridrocket.dev/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List available GridRocket cloud agent server plans and check my provisioned servers."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `list_plans` | Read-only | Browse 45 cloud server plans including agent runtime, OS, vCPU/RAM, region, and pricing. |
| `list_my_servers` | Read-only | List your provisioned cloud AI agent servers, status, and health summaries. |

> GridRocket exposes 13 MCP tools on its live endpoint, including plan browsing, server status/health inspection, provisioning, rebooting, destroying instances, and agent HTTP request proxying with server-side token injection.

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://gridrocket.dev/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://gridrocket.dev/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://ytlusyqxrcdpheegtypn.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Browsing server plans and listing your instances is free; launching dedicated cloud servers requires a paid GridRocket monthly subscription (starting at $99/mo).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://gridrocket.dev/privacy
- **Terms of Service:** https://gridrocket.dev/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted GridRocket service is governed by its [Terms of Service](https://gridrocket.dev/terms) and [Privacy Policy](https://gridrocket.dev/privacy).
