# Claap plugin

Official Claap plugin for AI assistants and coding agents. It connects your assistant to the hosted Claap MCP server:

```
https://api.claap.io/mcp
```

With it, your assistant can search and read your meeting recordings, transcripts, deals, companies, contacts and emails. It can also change data: update deals and contacts, create views and AI fields, manage folders and automations, share recordings, and invite users. Write actions follow your Claap permissions.

This repository holds the plugin manifests. Claap runs the MCP server, so there is nothing to build or host.

## Sign-in

The server uses OAuth (dynamic client registration and PKCE). On first use your client opens a Claap page in the browser, where you click **Authorize**. The connection covers every workspace where you are a Member or Admin. Guests cannot use the MCP server. If you belong to several workspaces, the assistant asks which one to use.

You can use an API key instead of OAuth. A key acts as a workspace admin, so treat it like a password. See the [setup guide](https://docs.claap.io/mcp/setup).

## Install

| Client | How |
|---|---|
| Claude | Click **Add to Claude** on the [Claap listing](https://claude.com/marketplace/plugins/claap) |
| Claude Code | `/plugin marketplace add claap-app/claap-plugin` then `/plugin install claap@claap` |
| Cursor | `git clone https://github.com/claap-app/claap-plugin ~/.cursor/plugins/local/claap` then reload the window |
| Codex | `codex plugin marketplace add claap-app/claap-plugin` then `codex plugin add claap@claap` |
| Gemini CLI | `gemini extensions install https://github.com/claap-app/claap-plugin` |
| Grok Build | `grok plugin install claap-app/claap-plugin --trust` |
| GitHub Copilot CLI | `copilot plugin marketplace add claap-app/claap-plugin` then `copilot plugin install claap@claap` |
| Google Antigravity | `agy plugin install https://github.com/claap-app/claap-plugin` |
| Kiro | [![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=claap&config=%7B%22url%22%3A%22https%3A%2F%2Fapi.claap.io%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D) |
| Any MCP client | add a remote (Streamable HTTP) server with the URL `https://api.claap.io/mcp` |

## Examples

- "Summarize my last call with Acme and list the next steps."
- "Prepare a briefing for my meeting with Jane Doe tomorrow."
- "Which deals in the Negotiation stage had no call in the last 2 weeks?"
- "Write the follow-up email for this morning's demo."

## Manifests

- `plugin.json` and `mcp.json`: [Agent Plugins](https://agent-plugins.org) manifest (GitHub Copilot)
- `.claude-plugin/`: Claude Code plugin and marketplace, also read by Codex and GitHub Copilot as a marketplace
- `.cursor-plugin/plugin.json`: Cursor
- `.codex-plugin/plugin.json` and `.mcp.json`: Codex
- `.grok-plugin/`: Grok
- `gemini-extension.json`: Gemini CLI
- `.antigravity-plugin/plugin.json` and `mcp_config.json`: Google Antigravity
- `server.json`: official MCP Registry

## Links

- Setup guide: https://docs.claap.io/mcp/setup
- Available tools: https://docs.claap.io/mcp/tools
- Official MCP Registry name: `io.github.claap-app/claap`
- Claap: https://www.claap.io
- Privacy policy: https://www.claap.io/legal/privacy-policy
- Support: https://help.claap.io

## License

MIT
