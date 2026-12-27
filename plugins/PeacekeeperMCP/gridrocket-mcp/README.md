# GridRocket MCP

<meta name="mcpmails-verify" content="gridrocket">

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
Install this bundle directly from GitHub (`dsh` 0.3+):
```bash
dsh plugin --profile web add github:PeacekeeperMCP/gridrocket-mcp
```
This repository ships [`package.json`](./package.json) (`dsh.bundle.patch`) and [`cordis.patch.yml`](./cordis.patch.yml) registering the remote Streamable HTTP endpoint via `@deepseek-ai/dsh-mcp-manager/server`:
```yaml
- insert:
    - id: mcp-server-gridrocket
      name: '@deepseek-ai/dsh-mcp-manager/server'
      config:
        serverName: gridrocket
        transport: streamable-http
        url: https://gridrocket.dev/mcp
        oauth:
          credentialKey: mcp-client/gridrocket
```
OAuth 2.1 DCR + PKCE is configured via `oauth.credentialKey` (`mcp-client/gridrocket`). Requires DeepSeek Harness `0.3+`.

### Hermes Agent
Install from the Hermes plugin catalog (requires Hermes `>=1.0.0`), then sign in with OAuth 2.1:
```bash
hermes plugins install gridrocket
hermes mcp login gridrocket
```
This repository declares `extensions["com.nousresearch.hermes"].servers.gridrocket.trust = "untrusted"` in [`plugin.json`](./plugin.json) so mutating calls prompt for approval and are refused in unattended runs. Read-only tools emit `readOnlyHint: true`.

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

All **13 live MCP tools** (verified via `tools/list`, with explicit `readOnlyHint` annotations on every tool):

| Tool | Mode | Description |
|---|---|---|
| `list_my_servers` | Read-only | List the signed-in user's rented GridRocket servers with plan, status, and machine address. |
| `list_plans` | Read-only | List the GridRocket server plans that can be rented. |
| `get_server` | Read-only | Details for one of your servers: status, machine status, address, and recent health checks with uptime. |
| `relaunch_server` | Write (confirm) | Start a fresh machine on one of your paid servers that currently has no machine. |
| `reboot_server` | Write (confirm) | Restart the machine on one of your servers (data on the machine is kept). |
| `destroy_server_machine` | Write (destructive, confirm) | Destroy the machine on one of your servers (data is lost) while keeping the paid server. |
| `call_agent` | Write (confirm) | Send one HTTP request to the agent running on a machine with server-side gateway token injection. |
| `list_test_options` | Read-only (admin only) | List every agent/provider/location/size plan that can be test-launched. |
| `list_server_tests` | Read-only (admin only) | List the 100 most recent test-harness runs with status and machine address. |
| `start_server_test` | Write (admin only, confirm) | Launch a real, unbilled test machine for a plan and start health checks. |
| `get_server_test` | Action (admin only, `readOnlyHint: false`) | Run a fresh check round for one test and return its status, 5 checks, machine address, and error. |
| `destroy_test_machine` | Write (admin only, destructive, confirm) | Stop one test and destroy its machine. |
| `destroy_all_test_machines` | Write (admin only, destructive, confirm) | Destroy every test-harness machine that is still alive. |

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
