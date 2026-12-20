# TuneSizzle MCP

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://tunesizzle.com/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Ftunesizzle-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for TuneSizzle. Turn text prompts into AI-produced songs and complete music videos, search the public song catalog, read lyrics and style tags, manage your track library, check jobs, and retrieve release packages.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **TuneSizzle** remote MCP service (`io.github.PeacekeeperMCP/tunesizzle`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://tunesizzle.com/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://tunesizzle.com
- **Connection & Setup Docs:** https://tunesizzle.com/connect
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/tunesizzle`
- **Account & Pricing:** Browsing public tracks and your library is free; generating songs or music videos consumes TuneSizzle generation credits per your account plan.

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "tunesizzle": {
      "type": "http",
      "url": "https://tunesizzle.com/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "tunesizzle": {
      "type": "http",
      "url": "https://tunesizzle.com/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http tunesizzle https://tunesizzle.com/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/tunesizzle-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "tunesizzle": {
      "serverUrl": "https://tunesizzle.com/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http tunesizzle https://tunesizzle.com/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/tunesizzle-mcp
/plugin install tunesizzle@tunesizzle-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add tunesizzle --url https://tunesizzle.com/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/tunesizzle-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth tunesizzle https://tunesizzle.com/mcp
kimi mcp auth tunesizzle
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/tunesizzle-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-tunesizzle
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: tunesizzle
        transport: streamable-http
        url: https://tunesizzle.com/mcp
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "tunesizzle": {
      "serverUrl": "https://tunesizzle.com/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://tunesizzle.com/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "tunesizzle": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://tunesizzle.com/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "Search public TuneSizzle songs and show lyrics and style tags for the top match."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `search_public_songs` | Read-only | Search the published TuneSizzle song catalog with IDs and style tags. |
| `get_song` | Read-only | Retrieve full lyrics, prompt, style tags, and metadata for a song ID. |
| `list_my_songs` | Read-only | Browse tracks and release packages in your authenticated TuneSizzle library. |
| `generate_song` | Write (confirm) | Create an AI-produced song from a text prompt and style tags (uses generation credits). |
| `generate_music_video` | Write (confirm) | Produce a complete music video for a song (uses generation credits). |

> TuneSizzle exposes 9 MCP tools on its live endpoint (covering catalog search, song inspection, library management, visibility/release packages, job status, and song/video generation).

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://tunesizzle.com/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://tunesizzle.com/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://pdqbudpbnumcpctwzuqe.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Browsing public tracks and your library is free; generating songs or music videos consumes TuneSizzle generation credits per your account plan.

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://tunesizzle.com/privacy
- **Terms of Service:** https://tunesizzle.com/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted TuneSizzle service is governed by its [Terms of Service](https://tunesizzle.com/terms) and [Privacy Policy](https://tunesizzle.com/privacy).
