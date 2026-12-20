# ion7 MCP

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://ion7.com/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fion7-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for ion7. Build, preview, and deploy full-stack Object Pascal (Free Pascal + HTMX) and PHP web apps through your AI assistant. Inspect runtimes and projects, create apps, steer builds, approve plans, ask read-only codebase questions, check live previews, and publish live URLs.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **ion7** remote MCP service (`io.github.PeacekeeperMCP/ion7`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://ion7.com/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://ion7.com
- **Connection & Setup Docs:** https://ion7.com/docs/agent-integrations
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/ion7`
- **Account & Pricing:** Listing runtimes and inspecting projects is available on an ion7 account (free tier has limited access; paid plans start at $20/mo with monthly agent credits).

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "ion7": {
      "type": "http",
      "url": "https://ion7.com/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "ion7": {
      "type": "http",
      "url": "https://ion7.com/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http ion7 https://ion7.com/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/ion7-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "ion7": {
      "serverUrl": "https://ion7.com/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http ion7 https://ion7.com/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/ion7-mcp
/plugin install ion7@ion7-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add ion7 --url https://ion7.com/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/ion7-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth ion7 https://ion7.com/mcp
kimi mcp auth ion7
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/ion7-mcp
/reload
```

### DeepSeek Harness (`dsh`)
This repository includes [`.dsh/mcp.json`](./.dsh/mcp.json) in workspace MCP format, or you can configure the remote Streamable HTTP endpoint in **Settings -> MCP** (`Authenticate` for OAuth 2.1 DCR + PKCE) or in `cordis.patch.yml`:
```yaml
- insert:
    - id: mcp-ion7
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: ion7
        transport: streamable-http
        url: https://ion7.com/mcp
```

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "ion7": {
      "serverUrl": "https://ion7.com/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://ion7.com/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "ion7": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://ion7.com/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List available ion7 build runtimes and summarize my existing web app projects."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

| Tool | Mode | Description |
|---|---|---|
| `list_runtimes` | Read-only | List supported build stacks (such as fpc-httproute-htmx and php-htmx). |
| `list_my_projects` | Read-only | List projects in your authenticated ion7 workspace. |
| `get_my_project_summary` | Read-only | Read summary metadata, status, and links for a project. |
| `get_build_progress` | Read-only | Inspect current build status and logs for a project. |
| `get_preview` | Read-only | Retrieve the live preview URL for a project build. |
| `ask_project` | Read-only | Ask read-only questions about an existing project's codebase. |
| `create_project` | Write | Create or initialize a new Object Pascal or PHP web app project. |
| `send_message` | Write | Steer an active app build with new instructions. |
| `answer_question` | Write | Respond to a pending build or clarification prompt. |
| `approve_plan` | Write (confirm) | Approve a proposed app build plan to start generation. |
| `publish_project` | Write (confirm) | Publish the built web app to a live public URL. |

> ion7 exposes 14 MCP tools on its live endpoint (the 11 primary tools documented above plus workspace/project duplication utilities).

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://ion7.com/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://ion7.com/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://gxujhxtlfivbkeawbxup.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Listing runtimes and inspecting projects is available on an ion7 account (free tier has limited access; paid plans start at $20/mo with monthly agent credits).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://ion7.com/privacy
- **Terms of Service:** https://ion7.com/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted ion7 service is governed by its [Terms of Service](https://ion7.com/terms) and [Privacy Policy](https://ion7.com/privacy).
