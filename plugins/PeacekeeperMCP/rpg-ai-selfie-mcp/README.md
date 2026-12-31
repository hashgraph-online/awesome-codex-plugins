# RPG AI Selfie MCP

<div align="center">
<img src="./assets/icon.svg" width=20%> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://rpgaiselfie.com/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Frpg--ai--selfie-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for RPG AI Selfie. Create face-locked fantasy RPG portraits from selfies directly in chat, browse 39+ character races, 30 classes and scenes, and 8 poses, manage selfie pools, and monitor portrait orders and job outputs.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **RPG AI Selfie** remote MCP service (`io.github.PeacekeeperMCP/rpg-ai-selfie`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://rpgaiselfie.com/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://rpgaiselfie.com
- **Connection & Setup Docs:** https://rpgaiselfie.com/connect
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/rpg-ai-selfie`
- **Account & Pricing:** Listing presets, selfie pools, orders, and job statuses is free; generating custom portraits consumes RPG AI Selfie gold/credits.

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "rpg-ai-selfie": {
      "type": "http",
      "url": "https://rpgaiselfie.com/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "rpg-ai-selfie": {
      "type": "http",
      "url": "https://rpgaiselfie.com/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http rpg-ai-selfie https://rpgaiselfie.com/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/rpg-ai-selfie-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "rpg-ai-selfie": {
      "serverUrl": "https://rpgaiselfie.com/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http rpg-ai-selfie https://rpgaiselfie.com/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/rpg-ai-selfie-mcp
/plugin install rpg-ai-selfie@rpg-ai-selfie-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add rpg-ai-selfie --url https://rpgaiselfie.com/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/rpg-ai-selfie-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth rpg-ai-selfie https://rpgaiselfie.com/mcp
kimi mcp auth rpg-ai-selfie
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/rpg-ai-selfie-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-rpg-ai-selfie
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: rpg-ai-selfie
        transport: streamable-http
        url: https://rpgaiselfie.com/mcp
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "rpg-ai-selfie": {
      "serverUrl": "https://rpgaiselfie.com/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://rpgaiselfie.com/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "rpg-ai-selfie": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://rpgaiselfie.com/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List available RPG AI Selfie character races, classes, and poses, plus my recent portrait jobs."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `list_character_options` | Read-only | Browse 39+ character races, 30 classes/scenes, and 8 supported poses. |
| `list_selfie_pools` | Read-only | List saved selfie pools on your RPG AI Selfie account. |
| `list_orders` | Read-only | List custom portrait orders and order metadata. |
| `list_recent_jobs` | Read-only | Check recent portrait generation job statuses and output links. |
| `create_selfie_pool` | Write | Create a new selfie pool for face-locked character portrait runs. |
| `add_selfie_to_pool` | Write | Add an uploaded photo reference to an existing selfie pool. |
| `generate_portrait` | Write (confirm) | Generate a custom fantasy RPG portrait order (uses account gold/credits). |

> RPG AI Selfie exposes 9 MCP tools on its live endpoint (covering preset discovery, selfie pool management, portrait generation, and order/job tracking).

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://rpgaiselfie.com/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://rpgaiselfie.com/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://ikhiarvymqsrnscissqb.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Listing presets, selfie pools, orders, and job statuses is free; generating custom portraits consumes RPG AI Selfie gold/credits.

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://rpgaiselfie.com/privacy-policy
- **Terms of Service:** https://rpgaiselfie.com/terms-and-conditions
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted RPG AI Selfie service is governed by its [Terms of Service](https://rpgaiselfie.com/terms-and-conditions) and [Privacy Policy](https://rpgaiselfie.com/privacy-policy).
