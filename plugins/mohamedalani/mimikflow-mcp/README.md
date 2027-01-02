# MimikFlow MCP, plugins and agent skills

[![MimikFlow MCP connector](https://glama.ai/mcp/connectors/com.mimikflow/mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.mimikflow/mcp)

Homepage: https://mimikflow.com/features/mcp (EN) - https://mimikflow.com/fonctionnalites/mcp (FR)

MimikFlow is an AI SDR that finds hot leads (dated buying signals such as fundraising, hiring or a new role, people engaging with your posts or your competitors' posts, profile visitors) and works them across LinkedIn and email, finds their phone numbers for a call list, and books the meetings. An AI setter answers replies, handles objections and books meetings into your calendar.

This repository is the public distribution package for the **MimikFlow remote MCP server**: connector manifests, a plugin for Claude, Claude Code, Codex and Copilot, and three Agent Skills. It contains no application code.

## Install in one click

[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_MimikFlow-0098FF?style=flat-square&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522mimikflow%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fmimikflow.com%252Fapi%252Fmcp%2522%257D) [![Install in VS Code Insiders](https://img.shields.io/badge/VS_Code_Insiders-Install_MimikFlow-24bfa5?style=flat-square&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect?url=vscode-insiders%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522mimikflow%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fmimikflow.com%252Fapi%252Fmcp%2522%257D) [![Add MimikFlow MCP server to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9) [![Add MCP Server mimikflow to LM Studio](https://files.lmstudio.ai/deeplink/mcp-install-dark.svg)](https://lmstudio.ai/install-mcp?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9)

Each button opens the app with `https://mimikflow.com/api/mcp` prefilled. You confirm the install, then sign in to MimikFlow (OAuth) the first time a tool runs.

## Connect

| | |
|---|---|
| **Server URL** | `https://mimikflow.com/api/mcp` |
| **Transport** | Streamable HTTP |
| **Authentication** | OAuth 2.1 (PKCE, S256), discovered automatically |
| **Documentation** | https://mimikflow.com/features/mcp (EN) - https://mimikflow.com/fonctionnalites/mcp (FR) |
| **Privacy policy** | https://mimikflow.com/privacy |
| **Support** | hello@mimikflow.com |

Add the bare URL as a custom connector in any MCP client (Claude, ChatGPT, Cursor, Claude Code, Codex, Gemini CLI). The client discovers OAuth and opens a consent screen on mimikflow.com; there is no API key to paste.

## What the connector does

- **Hot leads**: who is hot right now and why (buying signal, post engagement, profile visit, with dates), and who to call first.
- **Multichannel**: follow a prospect across LinkedIn and email from one thread, with a call list of phone numbers found for the user to call; add hot leads to the email sequence, look up a phone number.
- **Decide**: drafts waiting for approval, conversations handed to a human, replies to send.
- **Monitor**: account overview, pipeline stats, campaigns, meetings booked.
- **Configure and feed**: targeting, campaign profile, pipeline settings; search prospects and add them to a campaign.

MimikFlow keeps prospecting on schedule; the assistant surfaces what needs a human decision. It never widens permissions, plan access or sending limits.

Every tool, grouped by what it can send, change or spend, with the access it needs and how access is authorized, reviewed and revoked: [TOOLS.md](TOOLS.md).

## Agent Skills

Three skills in [`skills/`](skills/), in the [Agent Skills](https://agentskills.io) format (`SKILL.md` with `name` and `description`). All need the MimikFlow connector above.

| Skill | What it does |
|---|---|
| [`mimikflow`](skills/mimikflow/SKILL.md) | Runs MimikFlow day to day: who to answer, call or write to, the drafts waiting and the calls to record; finds and adds people; sets up, rewrites or repairs a campaign (identity, offer, target, tone, first message, reminders, the AI that answers), each wish written in the one field that controls it; email, LinkedIn posts and custom agents; points to the plan or credits that unblock a real need. |
| [`hot-leads-daily-rundown`](skills/hot-leads-daily-rundown/SKILL.md) | Morning brief: hot leads and why, who to call, drafts to approve, conversations waiting for you, today's meetings. Read-only. |
| [`multichannel-follow-up`](skills/multichannel-follow-up/SKILL.md) | Work the approval inbox and replies on LinkedIn and email, log call outcomes. Asks for explicit confirmation before anything is sent or any credit is spent. |

They ship inside the Claude Code, Codex and GitHub Copilot CLI plugins below. To install only the skills in any agent that supports them:

```
npx skills add mohamedalani/mimikflow-mcp
```

## Install

### VS Code / GitHub Copilot

[Install in VS Code](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522mimikflow%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fmimikflow.com%252Fapi%252Fmcp%2522%257D) or [VS Code Insiders](https://vscode.dev/redirect?url=vscode-insiders%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522mimikflow%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fmimikflow.com%252Fapi%252Fmcp%2522%257D), or from a terminal:

```
code --add-mcp '{"name":"mimikflow","type":"http","url":"https://mimikflow.com/api/mcp"}'
```

Connector + the skills as an agent plugin: [Install the MimikFlow plugin in VS Code](https://vscode.dev/redirect?url=vscode%3A%2F%2Fchat-plugin%2Finstall%3Fsource%3Dmohamedalani%252Fmimikflow-mcp%26plugin%3Dmimikflow) (adds this repository as a plugin marketplace after you confirm).

Raw links, for your own buttons: `vscode:mcp/install?%7B%22name%22%3A%22mimikflow%22%2C%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fmimikflow.com%2Fapi%2Fmcp%22%7D` (Insiders: `vscode-insiders:` instead of `vscode:`), and `vscode://chat-plugin/install?source=mohamedalani%2Fmimikflow-mcp&plugin=mimikflow`.

### Claude: claude.ai and the desktop app (plugin: connector + skills)

In Claude, open **Customize > Plugins**, click **Add**, then **Add marketplace**, and paste:

```
mohamedalani/mimikflow-mcp
```

Install **MimikFlow** from the list, then sign in to MimikFlow when Claude asks. Skill only: download https://mimikflow.com/mimikflow-skill.zip and upload it in **Customize > Skills**.

### Claude Code (plugin: connector + skills)

```
/plugin marketplace add mohamedalani/mimikflow-mcp
/plugin install mimikflow@mimikflow
```

Then run `/mcp`, pick `plugin:mimikflow:mimikflow` and authenticate. Connector only: `claude mcp add --transport http mimikflow https://mimikflow.com/api/mcp`

### Codex (plugin: connector + skills)

```
codex plugin marketplace add mohamedalani/mimikflow-mcp
codex plugin add mimikflow@mimikflow
codex mcp login mimikflow
```

Connector only: `codex mcp add mimikflow --url https://mimikflow.com/api/mcp` then `codex mcp login mimikflow`.

### Cursor

[![Add MimikFlow MCP server to Cursor](https://cursor.com/deeplink/mcp-install-light.svg)](https://cursor.com/en/install-mcp?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9) (deeplink: `cursor://anysphere.cursor-deeplink/mcp/install?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9`), or add this to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "mimikflow": { "url": "https://mimikflow.com/api/mcp" }
  }
}
```

Cursor opens the OAuth screen on first use. A Cursor plugin manifest is also in [`.cursor-plugin/`](.cursor-plugin/).

### GitHub Copilot CLI (plugin: connector + skills)

```
copilot plugin install mohamedalani/mimikflow-mcp
```

The plugin registers the remote server `https://mimikflow.com/api/mcp` (OAuth 2.1) and the skills.

### Gemini CLI

```
gemini extensions install https://github.com/mohamedalani/mimikflow-mcp
```

Then run `/mcp auth mimikflow`.

### LM Studio

[![Add MCP Server mimikflow to LM Studio](https://files.lmstudio.ai/deeplink/mcp-install-light.svg)](https://lmstudio.ai/install-mcp?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9) (deeplink: `lmstudio://add_mcp?name=mimikflow&config=eyJ1cmwiOiJodHRwczovL21pbWlrZmxvdy5jb20vYXBpL21jcCJ9`), or add `"mimikflow": { "url": "https://mimikflow.com/api/mcp" }` under `mcpServers` in LM Studio's `mcp.json`. LM Studio opens the MimikFlow sign-in in your browser.

### Goose

Paste this link in your browser to open the Goose installer:

```
goose://extension?url=https%3A%2F%2Fmimikflow.com%2Fapi%2Fmcp&type=streamable_http&id=mimikflow&name=MimikFlow&description=Hot%20leads%2C%20multichannel%20follow-up%20and%20booked%20meetings
```

Or for one CLI session: `goose session --with-streamable-http-extension "https://mimikflow.com/api/mcp"`. In Goose Desktop: Extensions > Add custom extension > Remote Extension (Streamable HTTP).

### Other MCP clients

| Client | Where | Entry |
|---|---|---|
| Windsurf / Devin Desktop | `~/.codeium/windsurf/mcp_config.json` | `"mcpServers": { "mimikflow": { "serverUrl": "https://mimikflow.com/api/mcp" } }` |
| Zed | `settings.json` (or Settings > AI > MCP Servers > Add Remote Server) | `"context_servers": { "mimikflow": { "url": "https://mimikflow.com/api/mcp" } }` |
| JetBrains AI Assistant | Settings > Tools > AI Assistant > Model Context Protocol | No OAuth sign-in there yet, so use the bridge: `"mimikflow": { "command": "npx", "args": ["-y", "mcp-remote", "https://mimikflow.com/api/mcp"] }` |
| Warp | Settings > Agents > MCP servers > + Add > Streamable HTTP | `{ "mimikflow": { "url": "https://mimikflow.com/api/mcp" } }` |
| Raycast | Install MCP Server command, transport HTTP (Raycast asks you to sign in) | URL `https://mimikflow.com/api/mcp` |
| Msty Studio | Toolbox > Tools > Add New Tool > HTTP, authentication OAuth | URL `https://mimikflow.com/api/mcp` |
| BoltAI | Settings > Connectors > Add connector, authentication OAuth / Sign In | URL `https://mimikflow.com/api/mcp` |
| LibreChat | `librechat.yaml` | `mcpServers: { mimikflow: { type: streamable-http, url: "https://mimikflow.com/api/mcp", requiresOAuth: true } }` |
| Open WebUI | Admin Settings > Integrations > External Tool Servers > + Add Connection, type MCP (Streamable HTTP), auth OAuth 2.1 | URL `https://mimikflow.com/api/mcp` |

### Claude, ChatGPT and other clients

Add `https://mimikflow.com/api/mcp` as a custom connector. MimikFlow is also in the [ChatGPT apps directory](https://chatgpt.com/plugins/plugin_asdk_app_6a65bf81c31c81918cf1f3d1d5137041) and in the official MCP registry as `com.mimikflow/mcp`. More in [llms-install.md](llms-install.md).

## Requirements

A MimikFlow account: Pro, Pro Plus or Agence plan, or the 14-day free trial (no card). Pricing: https://mimikflow.com

## Repository layout

| Path | Used by |
|---|---|
| `server.json` | Official MCP registry |
| `plugin.json`, `mcp.json` | Portable [Agent Plugins](https://agent-plugins.org) manifest and MCP config (GitHub Copilot CLI, Codex) |
| `.claude-plugin/` | Claude Code marketplace + plugin manifest (plugin root = repo root) |
| `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` | Codex plugin and marketplace |
| `skills/` | Agent Skills |
| `TOOLS.md` | Tool reference: access per tool group, authorization, revocation |
| `.cursor-plugin/`, `plugins/mimikflow/` | Cursor plugin |
| `gemini-extension.json` | Gemini CLI extension |
| `assets/`, `logo*.png`, `logo.svg` | Logos |

## License

The manifests and skills in this repository are MIT licensed (see LICENSE). The MimikFlow service itself is proprietary: https://mimikflow.com/terms
