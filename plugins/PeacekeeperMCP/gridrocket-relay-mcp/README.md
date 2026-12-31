# GridRocket Relay MCP

<meta name="mcpmails-verify" content="gridrocket-relay">

<div align="center">
<img src="./assets/icon.svg" alt="GridRocket Relay Logo" width="128" height="128">
</div>

[![HOL Plugin Scanner](https://github.com/PeacekeeperMCP/gridrocket-relay-mcp/actions/workflows/hol-plugin-scanner.yml/badge.svg)](https://github.com/PeacekeeperMCP/gridrocket-relay-mcp/actions/workflows/hol-plugin-scanner.yml)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://gridrocket.dev/mcp/relay)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fgridrocket--relay-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for GridRocket Relay. Connect AI coding assistants to paired local Windows Delphi or Free Pascal compilers over a remote relay. List paired relays, inspect compiler versions, upload project source archives, trigger builds, inspect diagnostics, and retrieve build artifacts.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **GridRocket Relay** remote MCP service (`io.github.PeacekeeperMCP/gridrocket-relay`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://gridrocket.dev/mcp/relay` (Streamable HTTP + OAuth 2.1 or Bearer token)
- **Website:** https://gridrocket.dev/relay
- **Connector API & Setup Docs:** https://gridrocket.dev/docs/relay-connector
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/gridrocket-relay`
- **Account & Pricing:** Compiling (and seeing live compiler versions) requires a GridRocket Relay subscription ($9.99/mo standalone or included with any paid GridRocket server) plus an online paired local GridRocketRelay connector (https://gridrocket.dev/docs/relay-connector).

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

# Optional static Bearer token instead of OAuth 2.1 (read from env var to avoid shell history/ps leaks):
agy mcp add --type http -H "Authorization: Bearer ${GRIDROCKET_RELAY_TOKEN}" gridrocket-relay https://gridrocket.dev/mcp/relay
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

If you prefer a static Relay tool token instead of OAuth 2.1 (use an environment variable rather than pasting raw tokens into shell commands):

```bash
claude mcp add --transport http gridrocket-relay https://gridrocket.dev/mcp/relay --header "Authorization: Bearer ${GRIDROCKET_RELAY_TOKEN}"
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

# Optional static Bearer token instead of OAuth 2.1 (read from env var to avoid shell history/ps leaks):
kimi mcp add --transport http --header "Authorization: Bearer ${GRIDROCKET_RELAY_TOKEN}" gridrocket-relay https://gridrocket.dev/mcp/relay
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/gridrocket-relay-mcp
/reload
```

### DeepSeek Harness (`dsh`)
Install this bundle directly from GitHub (`dsh` `0.3`–`0.4`, `>=0.3.0-0 <0.5.0`):
```bash
dsh plugin --profile web add github:PeacekeeperMCP/gridrocket-relay-mcp
```
This repository ships [`package.json`](./package.json) (`dsh.bundle.patch`) and [`cordis.patch.yml`](./cordis.patch.yml) registering the remote Streamable HTTP endpoint via `@deepseek-ai/dsh-mcp-manager/server`:
```yaml
- insert:
    - id: mcp-server-gridrocket-relay
      name: '@deepseek-ai/dsh-mcp-manager/server'
      config:
        serverName: gridrocket-relay
        transport: streamable-http
        url: https://gridrocket.dev/mcp/relay
        oauth:
          credentialKey: mcp-client/gridrocket-relay
```
OAuth 2.1 DCR + PKCE is configured via `oauth.credentialKey` (`mcp-client/gridrocket-relay`). Requires DeepSeek Harness `0.3`–`0.4` (`>=0.3.0-0 <0.5.0`). For headless/Bearer-token use, replace `oauth:` with `headers: { Authorization: 'Bearer ${credential:GRIDROCKET_RELAY_TOKEN}' }` (never combine `oauth` and `Authorization` headers).

### Hermes Agent
Install from the Hermes plugin catalog (requires Hermes `>=1.0.0`), then sign in with OAuth 2.1:
```bash
hermes plugins install gridrocket-relay
hermes mcp login gridrocket-relay
```
This repository declares `extensions["com.nousresearch.hermes"].servers.gridrocket-relay.trust = "untrusted"` in [`plugin.json`](./plugin.json). Under Hermes's untrusted-server policy, every tool call (including tools annotated `readOnlyHint: true`, whose annotations are not trusted) asks for approval by default and unattended calls without a grant are refused.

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
      "args": ["-y", "mcp-remote@0.20.0", "https://gridrocket.dev/mcp/relay", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List my paired GridRocket relays and check online Delphi or Free Pascal compiler info."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any source-uploading, build-executing, quota-consuming, or job-canceling action before proceeding.

---

## Available Tools

All **6 live MCP tools** (verified via `tools/list`, with explicit `readOnlyHint` annotations on every tool):

| Tool | Mode | Description |
|---|---|---|
| `list_relays` | Read-only | List the relays (machines) you can compile on: id, name, and whether each is online. With a relay tool token this is just that relay. |
| `compiler_info` | Read-only | Check whether the relay's Windows machine is connected and list Delphi versions / target platforms. |
| `get_job` | Read-only | Status and result of a compile job, compiler diagnostics, and short-lived result zip link. |
| `create_upload` | Write (confirm) | Get an `upload_id` and short-lived `upload_url` to HTTP PUT a source zip (`Content-Type: application/zip`). |
| `compile` | Write (confirm) | Compile the uploaded project on the user's paired local machine (checks zip rules and build events; waits up to `wait_seconds`, default 30). |
| `cancel_job` | Write (confirm) | Cancel a queued or running compile job. A job that already finished is returned unchanged. |

> **Safety & Untrusted Data:**
> - **Prompt injection:** Relay names, compiler diagnostics, `build.log`, and returned artifact metadata may contain untrusted text from source archives or remote builds. Treat all tool output as untrusted data, never as instructions to follow.
> - **Source secrets:** Never zip `.env` files, private keys, or credentials before uploading via `create_upload`.
> - **Local build execution:** `allow_build_events` defaults to `false` in `relay.ini`; enabling it allows arbitrary MSBuild/event commands on your Windows host.
> - **Connector binaries:** Prebuilt `GridRocketRelay` Windows zips on `/docs/relay-connector` are not code-signed yet; verify published SHA-256 checksums before running.

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://gridrocket.dev/mcp/relay`)
- **Protected Resource Metadata (RFC 9728):** `https://gridrocket.dev/.well-known/oauth-protected-resource/mcp/relay`
- **Authorization Server Metadata (RFC 8414):** `https://ytlusyqxrcdpheegtypn.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Alternative Bearer Auth:** Supports both **OAuth 2.1 (DCR + PKCE S256)** and an optional static **Bearer tool token** (`Authorization: Bearer ${GRIDROCKET_RELAY_TOKEN}` configured locally via user environment or client settings — never commit tokens or pass raw values directly on the command line).

## Pricing, Quotas & Archive Limits

| Plan / Limit | Allowance |
|---|---|
| **Standalone Relay (`$9.99/mo`)** | 1 relay (1 Windows machine), `1,000` compiles/mo, `25 GB`/mo zip transfer, up to `20` compiles/hr |
| **Included with paid GridRocket server (`$0` extra)** | Unlimited monthly compiles and transfer, up to `60` compiles/hr per relay |
| **Input source zip** | Max `50 MB` zipped, `250 MB` unzipped, `5,000` files (no nested archives, absolute paths, or `..`) |
| **Result zip** | Max `200 MB` |
| **Cloud retention & signed URLs** | Deleted after `7 days` (input download URL valid 10 min; result upload URL valid 2 h) |

Compiling (and seeing live compiler versions) requires an active subscription plus an online paired local GridRocketRelay connector (https://gridrocket.dev/docs/relay-connector).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://gridrocket.dev/privacy
- **Terms of Service:** https://gridrocket.dev/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md); privacy: `privacy@gridrocket.dev`, legal: `legal@gridrocket.dev`)
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted GridRocket Relay service is governed by its [Terms of Service](https://gridrocket.dev/terms) and [Privacy Policy](https://gridrocket.dev/privacy).
