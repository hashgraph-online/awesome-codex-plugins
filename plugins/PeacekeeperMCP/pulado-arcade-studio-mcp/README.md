# Pulado Arcade Studio MCP

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://www.pulado.com/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fpulado--arcade--studio-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for Pulado Arcade Studio. Design, customize, play-test, and publish HTML5 browser arcade games through 35 MCP tools. Browse games, apply templates, edit player/enemy/level/power-up specs and mods, wire sprites and music, play-test drafts, and publish live pulado.app links.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **Pulado Arcade Studio** remote MCP service (`io.github.PeacekeeperMCP/pulado-arcade-studio`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://www.pulado.com/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://www.pulado.com
- **Connection & Setup Docs:** https://www.pulado.com/connect
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/pulado-arcade-studio`
- **Account & Pricing:** Free to start (includes starter credits, 3 free art generations, and up to 3 free games; paid plans from $10/mo founding price).

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "pulado-arcade-studio": {
      "type": "http",
      "url": "https://www.pulado.com/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "type": "http",
      "url": "https://www.pulado.com/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http pulado-arcade-studio https://www.pulado.com/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "serverUrl": "https://www.pulado.com/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http pulado-arcade-studio https://www.pulado.com/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/pulado-arcade-studio-mcp
/plugin install pulado-arcade-studio@pulado-arcade-studio-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add pulado-arcade-studio --url https://www.pulado.com/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth pulado-arcade-studio https://www.pulado.com/mcp
kimi mcp auth pulado-arcade-studio
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-pulado-arcade-studio
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: pulado-arcade-studio
        transport: streamable-http
        url: https://www.pulado.com/mcp
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "serverUrl": "https://www.pulado.com/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://www.pulado.com/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://www.pulado.com/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List my Pulado Arcade Studio games and inspect a game's scene, mechanics, and mods."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `list_games` | Read-only | Browse games in your authenticated Pulado Arcade Studio workspace. |
| `get_game` | Read-only | Retrieve full metadata and specification summary for a game ID. |
| `describe_game` | Read-only | Read the high-level design and configuration description of a game. |
| `describe_mods` | Read-only | Inspect gameplay mods attached to a game. |
| `describe_scene` | Read-only | Inspect level and scene composition details for a game. |
| `describe_mechanics` | Read-only | Inspect player, enemy, and power-up mechanics for a game. |
| `get_chat` | Read-only | Read studio design chat history for a game. |
| `create_game` | Write (confirm) | Create a new HTML5 browser arcade game draft from a template or specification. |

> Pulado Arcade Studio exposes 35 MCP tools on its live endpoint covering game templates, player/enemy/level/power-up specs, gameplay mods, sprite/music wiring, browser play-testing with sprite verification, and publishing live pulado.app links.

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://www.pulado.com/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://www.pulado.com/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://fpbsacuqptkezjjxdmqf.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Free to start (includes starter credits, 3 free art generations, and up to 3 free games; paid plans from $10/mo founding price).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://www.pulado.com/privacy
- **Terms of Service:** https://www.pulado.com/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted Pulado Arcade Studio service is governed by its [Terms of Service](https://www.pulado.com/terms) and [Privacy Policy](https://www.pulado.com/privacy).
