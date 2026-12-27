<div align="center">

# Taskade MCP Server and Agent Plugin for Taskade Genesis

**The official Taskade MCP server and agent plugin connect Claude, ChatGPT, Codex, Grok Build (formerly Cursor), VS Code or any MCP client to your [Taskade](https://www.taskade.com/?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) workspace, so an AI agent can work on your projects, tasks, AI agents, automations, App Kits and [Taskade Genesis](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) apps.**

The hosted server works on every Taskade plan, Free included. Each plan sets a daily number of MCP calls for each person. [Compare plans](https://www.taskade.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Create a Taskade account](https://www.taskade.com/signup?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)

</div>

**Quick start.** Pick one path:

| Path | Start |
|---|---|
| **Hosted server**<br>For a client that connects to remote MCP servers. This is the case for most clients. | Add `https://www.taskade.com/mcp` to your client, then sign in to Taskade. You install nothing.<br>Claude Code: `claude mcp add --transport http taskade https://www.taskade.com/mcp`<br>Codex: `codex mcp add taskade --url https://www.taskade.com/mcp`, then `codex mcp login taskade`<br>Grok Build (formerly Cursor), VS Code and Claude: the install buttons in [Connect in one step](#connect-in-one-step) |
| **Local package**<br>For a client that runs only local stdio servers. | `npx -y @taskade/mcp-server`, with a [personal access token](https://www.taskade.com/settings/api) in `TASKADE_API_KEY`. The package forwards to the hosted server. The config file for each client is in [Local package (stdio)](#local-package-stdio). |
| **Agent plugin**<br>The hosted server and the Taskade skills, for a coding agent. | Claude Code: `claude plugin marketplace add taskade/mcp`, then `claude plugin install taskade@taskade`<br>Codex, GitHub Copilot CLI, Gemini CLI and more: [Agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor)<br>The skills only: `npx skills add taskade/skills`, from [taskade/skills](https://github.com/taskade/skills), their home |

Or paste this to your agent. It does the setup:

```text
Set up Taskade for me. Read and follow https://www.taskade.com/SKILL.md
```

**What an agent can do.** The hosted tools cover these areas. The full list is in [Hosted tools](#hosted-tools).

- **Projects and tasks:** search, read, create and change projects, tasks, notes, dates, assignees and custom fields (`search`, `read_project`, `create_task`, `update_task`)
- **AI agents:** create an agent, attach knowledge, and ask it a question (`create_agent`, `add_knowledge_project`, `prompt_agent`)
- **Automations:** create an automation, turn it On or Off, run it, and read its runs (`create_automation`, `switch_automation`, `run_flow`, `get_flow_runs`)
- **Taskade Genesis apps:** ask Taskade EVE to build an app, edit the app files, and check, restore or export an app (`build_app`, `write_file`, `list_my_apps`, `app_versions`, `export_app`)
- **App Kits:** find a kit, copy it into a workspace, and publish a version of your kit (`search_kits`, `clone_kit`, `publish_kit_version`)
- **Workspaces:** list workspaces, folders, media and templates, and read the guides of Taskade (`list_spaces`, `learn_taskade`)

**Docs and links.** [Taskade MCP](https://www.taskade.com/mcp) · [MCP docs](https://www.taskade.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Developer docs](https://docs.taskade.com) ([open source](https://github.com/taskade/docs)) · [Agent skills](https://github.com/taskade/skills)

**Find it in.** [Official MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.taskade%2Fmcp-server) (`io.github.taskade/mcp-server`) · [GitHub MCP Registry](https://github.com/mcp/taskade/mcp-server) · [Glama](https://glama.ai/mcp/servers/taskade/mcp) · [MCP.so](https://mcp.so/servers/mcp-taskade) · [Cursor Marketplace](https://cursor.com/marketplace/cursor/taskade) · [Gemini CLI extensions](https://geminicli.com/extensions/) · [Context7](https://context7.com/taskade/mcp) · [npm](https://www.npmjs.com/package/@taskade/mcp-server)

**For agents.** [`SKILL.md`](https://www.taskade.com/SKILL.md) · [Tool list (JSON)](https://www.taskade.com/.well-known/mcp/tools.json) · [Server card (JSON)](https://www.taskade.com/.well-known/mcp/server-card.json) · [`llms.txt`](https://www.taskade.com/llms.txt)

**On this page.** [Connect your client](#connect-in-one-step) · [What you can do](#what-you-can-do) · [Example prompts](#example-prompts) · [FAQ](#faq) · [Hosted tools](#hosted-tools)

## Connect in one step

The hosted server is `https://www.taskade.com/mcp`. You install nothing. Your client opens a Taskade sign-in page once.

**Claude Code**

```bash
claude mcp add --transport http taskade https://www.taskade.com/mcp
```

Then type `/mcp`, select the Taskade server, and sign in.

**Codex**

```bash
codex mcp add taskade --url https://www.taskade.com/mcp
codex mcp login taskade
```

**Grok Build (formerly Cursor)**

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/install-mcp?name=taskade&config=eyJ1cmwiOiJodHRwczovL3d3dy50YXNrYWRlLmNvbS9tY3AifQ%3D%3D)

Or add this to `~/.cursor/mcp.json`, then sign in from the MCP settings of Grok Build:

```json
{
  "mcpServers": {
    "taskade": {
      "type": "http",
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

**VS Code**

[![Install in VS Code](https://img.shields.io/badge/Install_in-VS_Code-007ACC?style=flat-square&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=taskade&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fwww.taskade.com%2Fmcp%22%7D)
[![Install in VS Code Insiders](https://img.shields.io/badge/Install_in-VS_Code_Insiders-24bfa5?style=flat-square&logo=visualstudiocode&logoColor=white)](https://insiders.vscode.dev/redirect/mcp/install?name=taskade&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fwww.taskade.com%2Fmcp%22%7D&quality=insiders)

Or run:

```bash
code --add-mcp '{"name":"taskade","type":"http","url":"https://www.taskade.com/mcp"}'
```

**Claude (desktop and web)**

[![Connect in Claude](https://img.shields.io/badge/Connect_in-Claude-D97757?style=flat-square)](https://claude.ai/directory/taskade-ai)

Open [Taskade AI in the Claude directory](https://claude.ai/directory/taskade-ai), connect it, and sign in to Taskade.

**Any of these clients, from a terminal**

```bash
npx @taskade/cli plug <client>
```

The client is `claude-code`, `codex`, `cursor`, `vscode` or `claude-desktop`. The [CLI](https://github.com/taskade/cli) shows the change and asks before it writes anything.

ChatGPT, Windsurf, a client with no sign-in page, and a client that runs only local servers: see [the setup for each client](#taskade-mcp-server-quick-start).

**Optional: Taskade skills for any coding agent**

```bash
npx skills add taskade/skills
```

This command installs skill files, not the server. It copies the Taskade skills from [taskade/skills](https://github.com/taskade/skills), their home, into the agents that you pick. Connect the hosted server to the agent with a step above.

<div align="center">

[![npm](https://img.shields.io/npm/v/@taskade/mcp-server?style=flat-square&color=FF2D60)](https://www.npmjs.com/package/@taskade/mcp-server)
[![GitHub stars](https://img.shields.io/github/stars/taskade/mcp?style=flat-square)](https://github.com/taskade/mcp)
[![License](https://img.shields.io/github/license/taskade/mcp?style=flat-square)](https://github.com/taskade/mcp/blob/main/LICENSE)
[![taskade/mcp MCP server](https://glama.ai/mcp/servers/taskade/mcp/badges/score.svg)](https://glama.ai/mcp/servers/taskade/mcp)
[![MCP Registry](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fregistry.modelcontextprotocol.io%2Fv0.1%2Fservers%2Fio.github.taskade%252Fmcp-server%2Fversions%2Flatest&query=%24.server.version&label=MCP%20Registry&style=flat-square&logo=modelcontextprotocol)](https://registry.modelcontextprotocol.io/?q=io.github.taskade%2Fmcp-server)

</div>

---

## What you can do

Describe the job in plain words. Your AI client picks the tools. Each row names the hosted tools that do the job. The full list is in [Hosted tools](#hosted-tools).

| Job | What happens | Tools |
|---|---|---|
| **Build an app with Taskade EVE** | `build_app` sends your request to Taskade EVE, the builder inside Taskade. Nothing runs until you click Run in the open Taskade tab, and the build uses AI credits. `get_build` reports the progress. | `build_app`, `get_build` |
| **Find and copy an App Kit** | `search_kits` finds a kit in the [Taskade App Factory](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp). `clone_kit` copies it into a workspace as a new app. It shows a preview first and copies only after you confirm. A paid kit must be bought on its kit page first. | `search_kits`, `clone_kit` |
| **Projects and tasks** | Read a project, create one from scratch or from a template, add tasks, set dates and notes, assign people, and complete or move tasks. | `list_spaces`, `list_projects`, `read_project`, `create_project`, `create_project_from_template`, `create_task`, `update_task`, `set_task_note`, `set_task_date`, `assign_task`, `move_task`, `complete_task` |
| **Search and read** | `search` finds the projects that you can read, by their text. `fetch` returns one project as text. | `search`, `fetch` |
| **AI agents** | Create an agent, attach a project or a media file as its knowledge, and ask it a question. `enable_public_agent_access` puts an agent on a public link, so anyone with the link can chat with it. | `create_agent`, `add_knowledge_project`, `add_knowledge_media`, `prompt_agent`, `enable_public_agent_access` |
| **Automations** | `create_automation` makes an automation that starts Off, and `add_automation_step` adds a step at its end. `switch_automation` turns it On or Off after a preview that you confirm. `run_flow` runs an automation that starts "When asked", and `get_flow_runs` reads its runs. | `list_automation_pieces`, `create_automation`, `add_automation_step`, `switch_automation`, `run_flow`, `get_flow_runs` |
| **App files and access** | `write_file` changes the source of a Taskade Genesis app. `app_access` reads who can use each list of an app, `app_users` sets its sign-up mode, and `set_app_list_private` makes one list more private. | `inspect_space`, `write_file`, `app_access`, `app_users`, `set_app_list_private` |
| **Check, back up and restore apps** | `list_my_apps` lists your apps with a short health line, or sums up one app. `app_versions` puts an app back to an earlier version after a preview that you confirm. `export_app` gives a link to the .tsk file of an app, a full backup. | `list_my_apps`, `app_versions`, `export_app` |
| **Learn how Taskade fits together** | `learn_taskade` returns fixed guides with step-by-step recipes. It reads no workspace data. | `learn_taskade` |

A tool that costs AI credits or acts outside the workspace is listed in [What costs or changes something](#what-costs-or-changes-something). You publish an app in Taskade, and you connect accounts there.

---

## Hosted server or local package

Taskade runs the hosted server. This repository does not build it. Most people need only the hosted server.

| | Hosted server | Local package (`@taskade/mcp-server`) |
|---|---|---|
| **Address or command** | `https://www.taskade.com/mcp` | `npx -y @taskade/mcp-server` |
| **Sign-in** | OAuth in your browser. A client with no OAuth sends a personal access token in the `Authorization: Bearer` header. | A personal access token in the `TASKADE_API_KEY` environment variable |
| **Install** | None | Node.js 18 or later. Your client starts the server on your computer over stdio. |
| **What it can do** | Read and change projects, tasks, custom fields and AI agents. Prompt an agent, attach knowledge to it, and turn on public access for it. Edit the source of a Taskade Genesis app, and read who can use it. Ask Taskade EVE to build or change an app: you click Run in the open Taskade tab, and the build uses AI credits. Create an automation, which starts Off, and add a step at its end. Run an automation that starts "When asked", and read its runs. Turn an automation on or off, and change the fields of its steps. Find and copy an App Kit, and publish a new version of your own App Kit. | By default, the same as the hosted server: the package forwards each request to `https://www.taskade.com/mcp`. With `--legacy`, the tools of version 0.2: read and change projects, tasks, custom fields, AI agents and media through REST API v1, generate an agent from a prompt, turn on public agent access, delete media, prompt an agent, and manage the legacy webhook subscriptions. |
| **Plan** | Every Taskade plan, Free included, with a daily number of MCP calls for each person. | By default, every Taskade plan, as the hosted server. With `--legacy`, any plan. On a Free workspace, the legacy calls count in the same daily limit of calls. Each legacy tool keeps the access rules of the API call that it makes. |
| **Use it when** | Your client connects to remote servers. This is the case for most clients. | Your client runs only local stdio servers, or you need a REST API v1 operation of legacy mode. |
| **Tool reference** | [Hosted tools](#hosted-tools) | [Hosted tools](#hosted-tools). With `--legacy`: [Local package tools](#local-package-tools) |

To call another MCP server from Taskade, use the [MCP Client connector](https://www.taskade.com/learn/connect/mcp-client-integration) in an automation. It runs on every plan. Help to choose: [Choose a Taskade MCP path](https://www.taskade.com/docs/mcp/choose)

This repository holds:

- The Taskade [agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor) and its skills, a generated copy of [taskade/skills](https://github.com/taskade/skills).
- [MCP Server](https://github.com/taskade/mcp/tree/main/packages/server) (`@taskade/mcp-server`): the local package.
- [OpenAPI Codegen](https://github.com/taskade/mcp/tree/main/packages/openapi-codegen) (`@taskade/mcp-openapi-codegen`): generate MCP tools from any OpenAPI spec, not only Taskade.

## Contents

- [Connect in one step](#connect-in-one-step)
- [What you can do](#what-you-can-do)
- [Hosted server or local package](#hosted-server-or-local-package)
- [Agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor)
- [Taskade MCP server: quick start](#taskade-mcp-server-quick-start) (Claude, Claude Code, Codex, ChatGPT, Grok Build (formerly Cursor), VS Code, Windsurf, Devin CLI, OpenCode, Amp, goose, Kiro, LM Studio, Warp, Zed, other clients)
- [Hosted tools](#hosted-tools)
- [Example prompts](#example-prompts)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)
- [Local package (stdio)](#local-package-stdio)
- [Local package tools](#local-package-tools)
- [Why Taskade MCP?](#why-taskade-mcp)
- [Agent Recipes](#agent-recipes)
- [OpenAPI Codegen](#openapi-codegen)
- [What is Taskade?](#what-is-taskade)
- [Privacy & Security](#privacy--security)
- [Support](#support)
- [Contributing](#contributing)
- [Listed in](#listed-in)
- [License](#license)

---

<a id="agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-cursor"></a>

## Agent plugin for Claude Code, Codex, Copilot, Gemini CLI and Grok Build (formerly Cursor)

The `taskade` plugin connects your AI tool to your Taskade workspace through the hosted server, and adds skills: a front door (`taskade`) and one skill for each job. The skills tell the agent which tools to call, in which order, and what to check before it reports back. The home of the skills is [taskade/skills](https://github.com/taskade/skills). It lists each skill, and it takes issues and pull requests for the skills. The [`skills/`](skills) folder of this repository holds a generated copy of each release.

To start, paste this to your agent:

```text
Set up Taskade for me. Read and follow https://www.taskade.com/SKILL.md
```

- **Plan:** MCP access is part of every Taskade plan, Free included, with a daily number of MCP calls for each person. Sign in once with your Taskade account.
- **What it does:** the front door connects Taskade, shows what is in your workspace, changes projects, tasks, fields, AI agents and Taskade Genesis app files, and picks the project view that answers a question. The job skills plan a new Taskade Genesis app for Taskade EVE, check and fix an app, fix its first screen, make it safe to share, make your automations work, clone an app kit, turn a spreadsheet into a project or app, back up and publish an app, build and test an AI agent, turn the plan of a code repository into a project, write a status report, and write a Markdown or CSV file for import.
- **What stays in Taskade:** for a new app, the plugin sends the request to Taskade EVE with `build_app`, and you click Run in an open Taskade tab to start the build. With no open tab, you get a link that fills in the request and starts nothing. The plugin can create an automation, which starts Off, and add steps at its end. The hosted server can turn an automation On or Off and change the fields of its steps. Each change shows a preview first, and it runs after you confirm. You connect accounts, publish an app, set who can use its data, and connect a domain in Taskade.

| Host | Install |
|---|---|
| Claude Code | `claude plugin marketplace add taskade/mcp`, then `claude plugin install taskade@taskade`. Run `/mcp`, select **taskade** and sign in. |
| Codex | `codex plugin marketplace add taskade/mcp`, then `codex plugin add taskade@taskade` |
| GitHub Copilot CLI | `copilot plugin marketplace add taskade/mcp`, then `copilot plugin install taskade@taskade` |
| Gemini CLI | `gemini extensions install https://github.com/taskade/mcp --ref main` |
| Qwen Code | `qwen extensions install taskade/mcp:taskade --ref main`. Run `/mcp` to sign in. |
| Devin | `devin plugins install taskade/mcp`. Sign in to Devin first with `devin auth login`. The plugin works in Devin CLI and Devin Desktop. Devin asks you to sign in to Taskade when it first uses the server. |
| VS Code | See below |
| Grok Build (formerly Cursor) | See below |
| Any other agent | `npx skills add taskade/skills` installs the skills from their home. It installs the skills only. Use one source, because the copy in this repository has the same skill names. Then add the hosted server `https://www.taskade.com/mcp` to the agent and sign in (see the [quick start](#taskade-mcp-server-quick-start)). |

**Gemini CLI and Qwen Code:** `--ref main` installs the current files of this repository. Without it, both tools install the files of the newest GitHub release of this repository, and those files can be older.

**VS Code:** turn on the `chat.plugins.enabled` setting. Then run **Chat: Install Plugin From Source** from the Command Palette and enter `https://github.com/taskade/mcp`.

**Grok Build (formerly Cursor):** the Cursor plugin `taskade` (`.cursor-plugin/`) in this repository adds the same hosted server and skills.

**Claude directory:** the directory listing reads the plugin from `plugins/taskade/`. The other hosts read the root files. The sync of each release of [taskade/skills](https://github.com/taskade/skills) writes `skills/` and `plugins/taskade/skills/`. The folder `plugins/taskade/skills/` holds a shorter `taskade` skill with no setup commands, and it does not hold `taskade-api`. Each other skill is the same file in both folders.

To add only the hosted server to Codex, run `codex mcp add taskade --url https://www.taskade.com/mcp`, then `codex mcp login taskade`.

---

## Demo

MCP-powered Taskade agent running inside Claude Desktop by Anthropic:

![Taskade MCP Demo: AI agent managing tasks and projects in Claude Desktop](https://github.com/user-attachments/assets/0cee987b-b0d4-4d10-bb7f-da49a080d731)

| Build Agents via MCP | Run Automations | Manage Projects |
|:---:|:---:|:---:|
| <img src="https://raw.githubusercontent.com/taskade/taskade/main/media/agents/agent-generator.gif" width="280" alt="Create AI agents from your IDE via Taskade MCP"> | <img src="https://raw.githubusercontent.com/taskade/taskade/main/media/automations/automation-flows.gif" width="280" alt="Run Taskade automations via Taskade MCP"> | <img src="https://raw.githubusercontent.com/taskade/taskade/main/media/genesis/create-app.gif" width="280" alt="Manage projects and apps via Taskade MCP"> |
| Create, train, deploy AI agents from Claude or Grok Build | List automations, run one, and read its runs | Full workspace management from your AI assistant *(every plan, Free included)* |

---

## Taskade MCP server: quick start

Every client uses the same server and the same two sign-in options. The reference for each command below is the public guide [Hosted Taskade MCP](https://www.taskade.com/docs/mcp/hosted-mcp).

| | |
|---|---|
| **URL** | `https://www.taskade.com/mcp` |
| **Transport** | Streamable HTTP |
| **Auth** | OAuth 2.0 with PKCE and dynamic client registration. Your client opens a Taskade sign-in page once. A client that sends only headers uses `Authorization: Bearer <personal access token>`. |
| **Plan** | MCP access is part of every Taskade plan, Free included. Each plan sets a daily number of MCP calls for each person. |
| **Discovery** | `https://www.taskade.com/.well-known/oauth-protected-resource/mcp` |
| **Registry name** | `io.github.taskade/mcp-server` in the [official MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.taskade%2Fmcp-server). It lists the hosted server and the npm package. |

An `initialize` request without a token returns `401` on purpose. The `401` tells your client where to start the OAuth sign-in. It names the same metadata at `https://www.taskade.com/mcp/.well-known/oauth-protected-resource`, the address that `doctor` prints.

### Claude (desktop and web)

The Claude directory lists the hosted server as **Taskade AI**. Open [Taskade AI in the Claude directory](https://claude.ai/directory/taskade-ai), connect it, and sign in to Taskade.

To add the server by hand as a custom connector:

1. In Claude, open **Settings** > **Connectors**.
2. Click **Add custom connector**.
3. Type `Taskade` as the name. Paste `https://www.taskade.com/mcp` as the URL. Click **Add**.
4. Click **Connect**, then sign in to Taskade and allow access.

The Claude labels can change between releases. If you do not see **Connectors**, search the Claude help for "custom connectors".

### Claude Code

```bash
claude mcp add --transport http taskade https://www.taskade.com/mcp
```

In Claude Code, type `/mcp`, select the Taskade server, and sign in. To share the server with your team, commit this `.mcp.json` file at the root of the repository:

```json
{
  "mcpServers": {
    "taskade": {
      "type": "http",
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

To add the server and the Taskade skills together, install the [agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor).

### Codex

```bash
codex mcp add taskade --url https://www.taskade.com/mcp
codex mcp login taskade
```

The login command opens Taskade in your browser. Sign in and allow access.

### ChatGPT

ChatGPT on the web adds the hosted server as a custom MCP server. It uses OAuth only. You do not need developer mode.

1. In ChatGPT, open **Plugins**.
2. Select the plus button, then select **Add custom MCP server**.
3. Type `Taskade` as the name and `https://www.taskade.com/mcp` as the server URL.
4. Select OAuth as the authentication.
5. Read the risk warning, select **I understand and want to continue**, then select **Create as a plugin**.
6. Sign in to Taskade when ChatGPT asks, and allow access.

Custom MCP servers are available on ChatGPT Business and Enterprise/Edu, on the web, and a workspace admin controls who can add one. The labels change often. The reference is the OpenAI help page [Connecting custom MCP servers in ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt).

<a id="cursor"></a>

### Grok Build (formerly Cursor)

Select **Add to Cursor** in [Connect in one step](#connect-in-one-step), or add this to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "taskade": {
      "type": "http",
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

Save the file. Open the MCP settings of Grok Build, find **taskade**, and sign in when Grok Build asks.

### VS Code

Select **Install in VS Code** or **Install in VS Code Insiders** in [Connect in one step](#connect-in-one-step), or run:

```bash
code --add-mcp '{"name":"taskade","type":"http","url":"https://www.taskade.com/mcp"}'
```

You can also add the server to `.vscode/mcp.json` in your workspace. The key is `servers`, not `mcpServers`:

```json
{
  "servers": {
    "taskade": {
      "type": "http",
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

Start the server from `mcp.json`, and sign in when VS Code asks. Use the Taskade tools in Copilot Chat agent mode.

### Windsurf

Windsurf is now Devin Desktop. Add this to `~/.config/devin/mcp_config.json` (`%AppData%\devin\mcp_config.json` on Windows):

```json
{
  "mcpServers": {
    "taskade": {
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

If Devin Desktop does not open a sign-in page, add the `headers` block from the next section.

An older Windsurf install reads `~/.codeium/windsurf/mcp_config.json`, and its field for the server address is `serverUrl`, not `url`.

### Devin CLI

```bash
devin mcp add -s user taskade https://www.taskade.com/mcp
```

Open the link that the command prints, sign in to Taskade, and allow access. `-s user` adds the server for all your projects, in `~/.config/devin/mcp_config.json`. To sign in again, run `devin mcp login taskade`. To add the Taskade skills too, install the [agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor).

### OpenCode

Add this to `opencode.json` at the root of your project (one project) or to `~/.config/opencode/opencode.json` (all projects). OpenCode 1 and OpenCode 2 both read this form:

```json
{
  "mcp": {
    "taskade": {
      "type": "remote",
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

Run `opencode mcp auth taskade`. It opens Taskade in your browser. Sign in and allow access.

### Amp

```bash
amp mcp add taskade https://www.taskade.com/mcp
```

The command adds the server to `~/.config/amp/settings.json`. When you start Amp, it opens the Taskade sign-in page in your browser. Sign in and allow access.

### goose

Run `goose configure`, select **Add Extension**, then **Remote Extension (Streamable HTTP)**, and enter `https://www.taskade.com/mcp`. Or add this to `~/.config/goose/config.yaml`:

```yaml
extensions:
  taskade:
    name: Taskade
    type: streamable_http
    uri: https://www.taskade.com/mcp
    enabled: true
    timeout: 300
```

goose registers itself with Taskade for the OAuth sign-in, so you set no client ID.

### Kiro

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=taskade&config=%7B%22url%22%3A%22https%3A%2F%2Fwww.taskade.com%2Fmcp%22%7D)

Or add this to `~/.kiro/settings/mcp.json` (all workspaces) or `.kiro/settings/mcp.json` (one workspace):

```json
{
  "mcpServers": {
    "taskade": {
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

When Kiro connects, it opens the Taskade sign-in page. Sign in and allow access. The sign-in works in the Kiro IDE and the Kiro CLI.

### LM Studio

[![Add to LM Studio](https://files.lmstudio.ai/deeplink/mcp-install-dark.svg)](https://lmstudio.ai/install-mcp?name=taskade&config=eyJ1cmwiOiJodHRwczovL3d3dy50YXNrYWRlLmNvbS9tY3AifQ%3D%3D)

Or open the **Program** tab in the right sidebar, click **Install** > **Edit mcp.json**, and add the `taskade` entry inside `mcpServers`:

```json
{
  "mcpServers": {
    "taskade": {
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

LM Studio opens the Taskade sign-in page in your browser. Sign in and allow access.

### Warp

In Warp, open **Settings** > **Agents** > **MCP servers**, click **+ Add**, and paste this:

```json
{
  "mcpServers": {
    "taskade": {
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

When the server starts, Warp opens the Taskade sign-in page in your browser. Sign in and allow access.

### Zed

In Zed, open **Settings** > **AI** > **MCP Servers**, click **Add Server**, then **Add Remote Server**. Or add this to your Zed settings file:

```json
{
  "context_servers": {
    "taskade": {
      "url": "https://www.taskade.com/mcp"
    }
  }
}
```

With no `Authorization` header, Zed asks you to sign in with OAuth. Sign in to Taskade and allow access.

### Other clients and servers (API token)

A client that cannot do OAuth sends a Taskade personal access token as a Bearer token. Create the token in [Taskade Settings > API](https://www.taskade.com/settings/api).

```json
{
  "mcpServers": {
    "taskade": {
      "type": "http",
      "url": "https://www.taskade.com/mcp",
      "headers": {
        "Authorization": "Bearer <paste-your-token-here>"
      }
    }
  }
}
```

Treat a config file that holds a token as a secret. Do not commit it. The token can do everything that your account can do.

A client that runs only local stdio servers can reach the hosted server through the `mcp-remote` bridge. It runs OAuth in your browser:

```json
{
  "mcpServers": {
    "taskade": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://www.taskade.com/mcp"]
    }
  }
}
```

Full guide: [Hosted Taskade MCP](https://www.taskade.com/docs/mcp/hosted-mcp).

---

## Hosted tools

Every hosted tool declares MCP tool annotations. Claude can run a read-only tool without a confirmation, and it asks before a tool that deletes or replaces data.

<!-- hosted-tools:start -->

| Area | Read-only tools | Write tools |
|---|---|---|
| Workspaces | `list_spaces`, `list_folders`, `list_media`, `list_templates`, `inspect_space`, `learn_taskade` | `write_file` (Taskade Genesis app source in `app/`) |
| Automations | `list_automations`, `get_flow_runs`, `list_automation_pieces` | `run_flow`, `switch_automation`, `edit_automation`, `create_automation`, `add_automation_step` |
| Apps | `list_my_apps`, `app_access`, `get_build`, `export_app` | `app_users`, `build_app`, `set_app_list_private`, `app_versions` |
| Projects | `list_projects`, `list_my_projects`, `get_project`, `read_project`, `list_fields`, `list_blocks`, `list_project_members`, `get_share_link`, `search`, `fetch` | `create_project`, `create_project_from_template`, `copy_project`, `rename_project`, `set_field`, `complete_project`, `restore_project`, `enable_share_link` |
| Tasks | `list_tasks` | `create_task`, `update_task`, `complete_task`, `uncomplete_task`, `delete_task`, `move_task`, `set_task_note`, `delete_task_note`, `set_task_date`, `delete_task_date`, `assign_task`, `unassign_task`, `set_task_field_value`, `delete_task_field_value` |
| AI agents | `list_agents`, `get_agent`, `list_conversations`, `get_conversation` | `create_agent`, `update_agent`, `delete_agent`, `prompt_agent`, `add_knowledge_project`, `remove_knowledge_project`, `add_knowledge_media`, `remove_knowledge_media`, `enable_public_agent_access` |
| App kits | `list_my_kits`, `search_kits` | `publish_kit_version`, `clone_kit` |

<!-- hosted-tools:end -->

- `get_flow_runs`: reads the recent runs of one automation, newest first. Each run has its status and times. A failed run also names the failed step and a short error. It needs edit rights on automations.
- `switch_automation`: turns one automation On or Off, like its switch in Taskade. The first call changes nothing. It shows how the automation starts, its steps, and what it spends or sends. A second call with `confirm: true` makes the change and returns an `undo` call. It needs edit rights on automations.
- `edit_automation`: reads the steps of one automation, and changes the text, number, date and fixed-choice fields of its existing steps. It shows a preview first, applies the change only with `confirm: true`, and returns an `undo` call. A field that can hold a secret reads only as "set" or "not set". It needs edit rights on automations.
- `app_access`: reads who can read, add and change the data of each list of an app. It returns no rows. Anyone who can edit the app can use it.
- `app_users`: lists the accounts of an app, and sets its sign-up mode (open to anyone, or by invitation) after a preview that you confirm. Only the workspace owner can use it.
- `list_automation_pieces`: lists the integrations that `create_automation` and `add_automation_step` can use, with their starts, steps and fields.
- `search_kits` and `clone_kit`: `search_kits` finds App Kits in the [Taskade App Factory](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp). `clone_kit` copies one into a workspace as a new app. It cannot copy a paid kit until you buy it on its kit page.
- `search` and `fetch`: `search` finds the projects that you can read, by their text, and returns titles and links. `fetch` returns one project as text, and cuts a long project at a line end with a note. ChatGPT deep research uses these two names.
- `set_app_list_private`: makes one list of an app readable only by signed-in users, after a preview that you confirm. Only the workspace owner can use it, and it can only make a list more private.
- `clone_kit`, `publish_kit_version` and `delete_agent`: the first call changes nothing and shows a preview. A second call with `confirm: true` makes the change.
- `learn_taskade`: returns fixed guides on how the parts of a workspace fit together, with step-by-step recipes. It reads no workspace data.
- `list_my_apps`: lists your Taskade Genesis apps with the workspace, the live link, the publish state and a short health line. With `app`, it sums up one app: its pages, lists, agents, automations, newest version and each health finding with a fix. It returns names and counts, never file contents or rows.
- `app_versions`: lists the versions of an app, newest first, or puts the app back to an earlier version. A restore shows what will change first, and applies it only with `confirm: true`. It adds a new version, so every version stays. It needs edit rights on the app.
- `export_app`: exports one app as a .tsk file, the same file as Publish > Download .tsk in Taskade, and returns a download link. The file holds the app code, projects with their rows, agents, automations and media. Only the workspace owner or an admin can use it, on a plan that includes app export.

The server also serves the resource `taskade://getting-started`, a short guide for the model. Taskade adds tools over time, and your client shows the current list after it connects. Each tool is described in [the MCP toolset](https://www.taskade.com/docs/mcp/hosted-mcp#the-mcp-toolset).

### What costs or changes something

Each tool below changes data or acts outside the workspace, so your AI app can ask you before it runs.

| Tool | What happens |
|---|---|
| `prompt_agent` | Runs the agent once and uses AI credits. The agent can use its own tools, for example web search. |
| `run_flow` | Starts one real run of an automation that is On and starts "When asked". It counts toward the monthly automation runs of your plan, and AI steps use credits. A step can send email or act in a connected app. |
| `switch_automation` | Turning On starts the automation on its own start, for example a schedule, a webhook or a form. Its AI steps use credits, and a step can send email or act in a connected app. Turning Off stops its start, and deletes the shared form link of the automation. |
| `edit_automation` | Replaces the field values of the steps. The next run uses the new values. |
| `write_file` | Changes or deletes a file of the app, and starts a new build. On a live app with **Auto Publishing**, the build goes live by itself. On an app with **Manual Publishing**, the change goes live when you click **Publish** or **Update** in Taskade. A new app that Taskade EVE builds starts on **Manual Publishing**. |
| `publish_kit_version` | Adds a kit version. People who add the kit from now on get it. People who added it before keep their copy. From the second version on, buyers get an email, at most once a day. Only the newest 20 versions keep their saved copy. |
| `build_app` | Sends your request to Taskade EVE in the open Taskade tab. Nothing runs until you click Run. Then Taskade EVE can change the app, its projects, agents and automations, and each run uses AI credits. |
| `clone_kit` | Adds a copy of an App Kit as a new app. The copy turns on each finished automation of the kit that starts on a schedule or on a Taskade event, so its AI steps can use credits. |
| `enable_public_agent_access` | Puts the agent on a public link. Anyone with the link can chat with the agent, and each chat uses AI credits of the workspace. You turn it off in the Share menu of the agent in Taskade. |
| `app_versions` | A restore adds a new version with the files of the version that you name. On an app that publishes on its own, the new version goes live when its build passes. |
| `export_app` | Returns a download link that works for 10 minutes. Anyone who has the link can download the whole app, with its projects and rows. |
| `delete_task` | Removes the task and every task under it. The hosted server cannot bring it back. |
| `delete_agent`, `delete_task_note`, `delete_task_date`, `delete_task_field_value` | Removes the item. |

### What stays in Taskade

- **A new app.** The hosted server does not build an app itself. `build_app` sends the request to Taskade EVE, and you click Run in an open Taskade tab. `get_build` reports the progress.
- **Parts of an automation.** `create_automation` creates an automation that starts Off, and `add_automation_step` adds a step at the end of an automation that is Off. The hosted server cannot remove a step, add a branch, loop, filter, wait or approval step, or connect an account. Taskade EVE does that inside Taskade. The server can turn an existing automation On or Off and change the fields of its steps, each time after a preview that you confirm.
- **Publishing and access.** You publish an app that is not live yet, and you set who can use the data of each list, in Taskade. The server reads those settings with `app_access`.
- **Media uploads.** Upload a file with the REST API or the Action API.

The hosted server can edit the source of an existing app. Each `write_file` starts a new build. On a live app with **Auto Publishing**, the build goes live by itself. On an app with **Manual Publishing**, click **Publish** or **Update** in Taskade to put the change live. A new app that Taskade EVE builds starts on **Manual Publishing**.

---

## Example prompts

1. **Weekly review.** "List my Taskade workspaces, read the Q4 Roadmap project, and give me the open tasks grouped by assignee."
   Tools: `list_spaces`, `list_projects`, `read_project`.
2. **Plan a launch.** "Create a project called Website Launch in my Marketing workspace with tasks for copy, design, QA and launch day, and set the launch task to November 3."
   Tools: `list_spaces`, `create_project`, `create_task`, `set_task_date`.
3. **Build a support agent.** "Create an agent called Help Bot in my Support workspace, add the FAQ project as its knowledge, then ask it how a customer resets a password."
   Tools: `create_agent`, `add_knowledge_project`, `prompt_agent`.
4. **Close out a sprint.** "In the Sprint 42 project, mark every task that mentions 'shipped' as complete, then mark the project as completed."
   Tools: `list_tasks`, `complete_task`, `complete_project`.
5. **Edit a Taskade Genesis app.** "In my CRM app, read `app/src/App.tsx` and change the page title to Acme CRM."
   Tools: `inspect_space`, `write_file`.
6. **Build an app with Taskade EVE.** "Build a client portal app in my Agency workspace where each client sees the status of their projects and sends a request. Send it to Taskade EVE."
   Tools: `list_spaces`, `build_app`, `get_build`. You click Run in the open Taskade tab, and the build uses AI credits.
7. **Copy an App Kit.** "Find an App Kit for a simple CRM and copy it into my Sales workspace."
   Tools: `search_kits`, `list_spaces`, `clone_kit`. The client shows a preview, and the copy starts after you confirm.
8. **Check your automations.** "Which of my automations in the Support workspace had a failed run lately? Show the failed step of each failed run."
   Tools: `list_automations`, `get_flow_runs`. The tool reads the recent runs of one automation.

---

## FAQ

### What is the Taskade MCP server?

The Taskade MCP server is the official server that lets an AI client work in your Taskade workspace. Taskade runs it at `https://www.taskade.com/mcp`. Your client signs in with OAuth, or sends a personal access token, then calls tools to read and change projects, tasks, AI agents, automations, App Kits and the files of a Taskade Genesis app. MCP is the Model Context Protocol, the open standard that connects an AI client to outside tools.

### What is Taskade Genesis?

[Taskade Genesis](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) builds apps with AI agents, automations and a workspace as the data layer. Taskade EVE, the builder inside Taskade, makes an app from your request. This repository lets your AI client send that request, copy an App Kit, and edit the files of an app.

### Which AI clients work with it?

Any client that connects to a remote MCP server over Streamable HTTP works, if it can sign in with OAuth or send a personal access token. This README has the setup for Claude (desktop and web), Claude Code, Codex, ChatGPT, Grok Build (formerly Cursor), VS Code, Windsurf, Devin CLI, OpenCode, Amp, goose, Kiro, LM Studio, Warp and Zed. The [agent plugin](#agent-plugin-for-claude-code-codex-copilot-gemini-cli-and-grok-build-formerly-cursor) also installs in GitHub Copilot CLI, Gemini CLI, Qwen Code and Devin. A client that runs only local stdio servers can use the [`mcp-remote` bridge](#other-clients-and-servers-api-token) or the [local package](#local-package-stdio).

### Do I need a paid plan?

No. The hosted server works on every Taskade plan, Free included. Each plan sets a daily number of MCP calls for each person: Free 100, Starter 1,000, Pro 2,000, Business 5,000, Max and Enterprise 10,000. On Free, the account needs a verified email address. Free has no monthly AI credits, so `prompt_agent` and `build_app` need credits that the user earns or buys. See [Compare plans](https://www.taskade.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp).

### What is the difference between the hosted server and the npm package?

The hosted server runs at Taskade, and you install nothing. The npm package `@taskade/mcp-server` runs on your computer over stdio. By default, it forwards each request to the hosted server with your personal access token. Use the package only when your client runs local servers only, or when you need a REST API v1 operation of legacy mode. The [comparison table](#hosted-server-or-local-package) has the details.

### How do I build a Taskade Genesis app from my AI client?

Connect Taskade, then describe the app in plain words. Your client sends the request to Taskade EVE with `build_app`. Nothing runs until you click Run in the open Taskade tab. With no open tab, you get a link to open Taskade. The client follows the build with `get_build`, and the build uses AI credits. When Taskade EVE finishes the first build of a new app, the app can go live once at its link, unlisted. After that, while the app is on **Manual Publishing**, each change waits until you click **Publish** or **Update** in Taskade. To start from a finished app, ask your client to find an App Kit with `search_kits`.

### What can the connection change, and is it safe?

The connection acts with your Taskade account, so it can do only what your role allows in each workspace. You sign in with OAuth in your browser, or a client with no OAuth sends a personal access token. The server does not read your chat history with the AI client. Each tool declares whether it only reads or can change data, so your client can ask before a change. These tools change nothing until you confirm a preview: `clone_kit`, `publish_kit_version`, `delete_agent`, `switch_automation`, `edit_automation`, `app_users` and `set_app_list_private`. `build_app` runs nothing until you click Run. Other write tools, for example `write_file` and `delete_task`, act when the client calls them. The table [What costs or changes something](#what-costs-or-changes-something) lists the tools that use credits or change data. A personal access token can do everything that your account can do, so keep it secret.

### Which actions use AI credits?

`build_app` and `prompt_agent` use AI credits. A run that `run_flow` starts uses credits for each AI step. `switch_automation` can turn on an automation whose AI steps use credits. A copy from `clone_kit` turns on each finished automation of the kit that starts on a schedule or on a Taskade event, so its AI steps can use credits. See [What costs or changes something](#what-costs-or-changes-something).

### Where can I learn more?

- [Taskade MCP docs](https://www.taskade.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp): the guides for the hosted server and the local package.
- [Taskade App Factory](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp): browse App Kits that you can copy.
- [taskade/app-kit-template](https://github.com/taskade/app-kit-template): an App Kit as files. Fork it to edit a kit in a repository, then import it into a workspace.
- [Create with Taskade EVE](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp): build a Taskade Genesis app from a prompt.
- [taskade/skills](https://github.com/taskade/skills): the home of the agent skills.
- [Pricing](https://www.taskade.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp): compare the Taskade plans.

---

## Troubleshooting

### First aid

Run this command first. It changes nothing on your machine:

```bash
npx @taskade/cli doctor
```

It checks your Node.js version, sends a request with no sign-in to the server, reads the sign-in metadata, and lists the clients on your machine that have a `taskade` entry. With a personal access token in `TASKADE_TOKEN`, it also sends an MCP `initialize` and a `tools/list` request with that token. Each line starts with `ok`, `fail` or `--` (skipped). A failed line gives the next step. A run with no token gives lines like these:

```text
ok    The server answers. Without sign-in it returns 401 and names its sign-in metadata.
ok    Sign-in metadata: https://www.taskade.com/mcp/.well-known/oauth-protected-resource
ok    Authorization server: https://www.taskade.com/.well-known/oauth-authorization-server

--    TASKADE_TOKEN is not set, so the token check is skipped. Clients that sign in need no token.

Clients (read only):
--    Cursor: installed, no taskade server found.
      Next: npx @taskade/cli plug cursor
```

### Failures and fixes

| What you see | Cause | Fix |
|---|---|---|
| The client cannot connect to `https://taskade.com/mcp` | The host has no `www`. That host answers `301` and points to `https://www.taskade.com/mcp`. The sign-in metadata names only the `www` address. | Use `https://www.taskade.com/mcp`. |
| `401` with `{"error":"Unauthorized"}` before you sign in | This is normal. Without a token, the server answers `401` with a `WWW-Authenticate` header that names its sign-in metadata. Your client reads it and opens the Taskade sign-in. | Finish the sign-in. If no sign-in page opens, update the client, or send a personal access token (see [other clients](#other-clients-and-servers-api-token)). |
| `401` with `{"error":"Unauthorized"}` from a client that sends a token | The server found no token. It reads a token only from the `Authorization` header, in the form `Bearer <token>`. It ignores a token in another header, a token without `Bearer`, and a token in the URL. | Send `Authorization: Bearer <token>`. |
| `401` with `{"error":"Invalid or expired token"}` | The server read the token and refused it. The token is wrong or revoked. | Create a new token in [Settings > API](https://www.taskade.com/settings/api), and update the header. |
| `list_spaces` returns no workspaces, or `MCP access is not available on this workspace's current plan.` | The list comes in pages, and one page can be empty while more pages remain. A workspace whose plan does not include MCP access does not show in `list_spaces`. | Page until `hasNextPage` is `false`. If the last page has `hiddenForPlan`, follow its `hint`, which links [the plans](https://www.taskade.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp). With the local package, you can also start it with `--legacy`. The tools of version 0.2 work with an API key on any plan. On a Free workspace, they count in the same daily limit of calls. |
| A write tool is refused with the code `mcp_daily_limit` | Each person has a daily number of MCP calls on the plan of the workspace: Free 100, Starter 1,000, Pro 2,000, Business 5,000, Max and Enterprise 10,000. At the limit, the write tools stop. The read tools go on until twice the limit. `list_spaces` and `learn_taskade` do not count. | Wait for the reset at midnight in the time zone of your Taskade account, or upgrade the workspace on [the plans](https://www.taskade.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp). |
| `MCP on a Free workspace needs a verified email address.` (code `email_unverified`) | On a Free workspace, the account needs a verified email address. | Open the link in the email from Taskade, or send a new link from Settings in Taskade. Then try again. |
| The client runs only local stdio servers | The hosted server uses Streamable HTTP. | Connect through the [`mcp-remote` bridge](#other-clients-and-servers-api-token), or use the [local package](#local-package-stdio). |
| The agent does not see the Taskade tools after an install | The client has not loaded the new server, or the sign-in is not done. | Restart the client, or open its MCP list: `/mcp` in Claude Code, the MCP settings in Grok Build (formerly Cursor), or start the server from `mcp.json` in VS Code. Then sign in. `npx @taskade/cli doctor` shows which clients have a `taskade` entry. |
| `Access denied: you are not a member of this space.` | Your account is not a member of the workspace. | Make sure that the workspace ID is correct, or ask for an invitation. |
| A tool returns "permission denied" | Your role in that workspace or project does not allow the action. | Ask a workspace owner for access. |
| The OAuth sign-in starts again and again | The browser is signed in to another Taskade account, or the stored credential is old. | Sign in to the right Taskade account in your browser. Remove the Taskade server from the client, then add it again. |
| Claude shows "Authorization with the MCP server failed" | The connector sign-in failed. | Remove the connector, add it again, and sign in to the correct Taskade account. |
| Each tool call of the local package returns `TASKADE_API_KEY environment variable is not set.` or `TASKADE_API_KEY appears to be invalid (too short).` In legacy mode, the package stops with this message. | The client did not pass a token to the local package. | Create a token in [Settings > API](https://www.taskade.com/settings/api), and set `TASKADE_API_KEY` in the `env` block of the client config. Then restart the server from your client. |
| Each tool call of the local package returns `The Taskade MCP server refused TASKADE_API_KEY (HTTP 401).` | By default, the local package forwards to the hosted server, and the hosted server refused the token. The token is wrong or revoked. The plan does not cause a 401. A token of a Free account signs in too. | Create a new token in [Settings > API](https://www.taskade.com/settings/api), and update `TASKADE_API_KEY`. Then restart the server from your client. |
| The local package stops with `The local package cannot reach the Taskade MCP server` | In the default mode, the package connects to the hosted server when it starts. The network is down, or the server answered with an HTTP error. | Check the network, then restart the server from your client. Legacy mode (`--legacy`) starts without the hosted server. |
| Each tool call of the local package returns `TASKADE_API_KEY holds a control character` | The package removes the spaces, tabs and line breaks around the token. A control character is still in the token, for example a line break inside it, often from a copy and paste. | Copy the token again, and paste it on one line. Then restart the server from your client. |

In the default mode, a token problem does not stop the local package. A token problem is a missing token, a short token, a control character in the token, or a token that the hosted server refused (401). The package writes the message to stderr one time. It then lists the hosted tools, prompts and resources from a copy that it holds. Each tool call returns the message, and the instructions of the server hold it too, so the model can tell you what to correct. No call reaches Taskade until you set a valid token and restart the server.

When the local package cannot reach the hosted server at its start in the default mode, it stops. It sends the message as the error of the `initialize` request, and writes it to stderr. In legacy mode, a start failure goes only to stderr, as in version 0.2. Many clients show only a failed state. The full message is then in the server log of the client, for example the MCP log of Claude Desktop or the Output panel of VS Code.

The full list of tool errors is in [Troubleshooting](https://www.taskade.com/docs/mcp/hosted-mcp#troubleshooting) of the hosted guide.

### Test the local package with the MCP Inspector

The [MCP Inspector](https://github.com/modelcontextprotocol/inspector) starts the local package and shows its tools. Check the Node.js version that its README asks for. This command opens the web UI, where you can list and call each tool:

```bash
npx @modelcontextprotocol/inspector -e TASKADE_API_KEY=your-api-key-here -- npx -y @taskade/mcp-server
```

For a check in a terminal, the CLI mode prints the tool list as JSON and exits:

```bash
npx @modelcontextprotocol/inspector --cli -e TASKADE_API_KEY=your-api-key-here --method tools/list -- npx -y @taskade/mcp-server
```

By default, the package connects to the hosted server when it starts. With a wrong token, it lists the hosted tools from its copy, and each call returns the 401 message in [Failures and fixes](#failures-and-fixes). So the tool list does not prove that the token works. To test the token, call a tool such as `list_spaces`. With `--legacy` after `@taskade/mcp-server`, the tool list does not call the Taskade API. To test the token in legacy mode, call a tool such as `workspacesGet`. The Inspector stores the `-e` values in the keychain of your system, or in a file when no keychain is available. See its README.

If the problem continues, open an [issue](https://github.com/taskade/mcp/issues) or email [support@taskade.com](mailto:support@taskade.com).

---

## Local package (stdio)

The local package runs on your computer with `npx` and needs Node.js 18 or later. It reads a personal access token from `TASKADE_API_KEY`. Guide: [Local Taskade MCP server](https://www.taskade.com/docs/mcp/local).

The package has two modes:

| Mode | Start | What it serves | Plan |
|---|---|---|---|
| Default | `npx -y @taskade/mcp-server` | The [hosted tools](#hosted-tools). The package connects to `https://www.taskade.com/mcp` with your token as a Bearer token, and forwards each request. Tool names, schemas, results and errors are the ones of the hosted server. | Every Taskade plan, Free included, as the hosted server. |
| Legacy | `npx -y @taskade/mcp-server --legacy`, or `TASKADE_MCP_LEGACY=1` | The [local package tools](#local-package-tools) of version 0.2, which call REST API v1 and v2. | Any plan. On a Free workspace, the same daily limit of calls as the hosted server. |

Use legacy mode when you need a REST API v1 operation that the hosted server does not expose. Examples are generate an agent from a prompt, delete media, and the legacy webhook subscription tools (`subscribeWebhook`, `unsubscribeWebhook`). Legacy mode stays for one major version. Then it goes away.

At each start in the default mode, the package writes one line about `--legacy` to stderr. It also adds one sentence about `--legacy` after the instructions of the hosted server, so the model can tell you about legacy mode.

Without a valid token, the default mode still starts. The package lists the hosted tools, prompts and resources from a copy that it holds, and each call returns a token error. A directory can thus read the tool list with no Taskade account. See [Failures and fixes](#failures-and-fixes).

What the default mode passes through, and what it does not:

- The package answers `initialize` and `ping` itself. It sends every other request of your client to the hosted server, for example `tools/list`, `tools/call`, `resources/read` and `prompts/get`. The answer comes back unchanged.
- A cancel from your client cancels the request on the hosted server.
- From the hosted server, only the notifications that a tool, resource or prompt list changed reach your client. Progress notifications, log messages and resource updates do not.
- The package offers no resource subscription. It does not send the roots, sampling or elicitation capabilities of your client to the hosted server, and it does not send a roots change of your client.

### Migrate from version 0.2

Version 0.2 served the legacy tools by default. A client config with `npx -y @taskade/mcp-server` and no version gets version 1.0.0 at the next start of the client. Version 1.0.0 serves the hosted names by default. To keep the behavior of version 0.2.1 with no other change, put `@taskade/mcp-server@0.2.1` in `args`.

A prompt, skill or script that names a tool of version 0.2 needs the hosted name, or `--legacy`:

| Version 0.2 tool | Hosted tool |
|---|---|
| `workspacesGet` | `list_spaces` |
| `workspaceFoldersGet` | `list_folders` |
| `projectGet` | `get_project` |
| `renameProject` | `rename_project` |
| `listTasks` | `list_tasks` |
| `createTask` | `create_task` |
| `taskPut` | `update_task` |
| `setTaskFieldValue` | `set_task_field_value` |
| `folderCreateAgent` | `create_agent` |
| `promptAgent` | `prompt_agent` |

The arguments of a hosted tool can differ from the arguments of the old tool. Your client reads the schema of each tool after it connects.

To start legacy mode from a client config, add `--legacy` to `args`. The other steps below do not change:

```json
"args": ["-y", "@taskade/mcp-server", "--legacy"]
```

### 1. Get your API key

Go to [Taskade Settings > API](https://www.taskade.com/settings/api) and create a personal access token.

### 2. Claude Desktop

Add the server to the Claude Desktop config file, then restart Claude Desktop.

| OS | File |
|---|---|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

```json
{
  "mcpServers": {
    "taskade": {
      "command": "npx",
      "args": ["-y", "@taskade/mcp-server"],
      "env": {
        "TASKADE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

### 3. Claude Code

```bash
claude mcp add --transport stdio taskade --env TASKADE_API_KEY=your-api-key-here -- npx -y @taskade/mcp-server
```

<a id="4-cursor"></a>

### 4. Grok Build (formerly Cursor)

Add this to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "taskade": {
      "command": "npx",
      "args": ["-y", "@taskade/mcp-server"],
      "env": {
        "TASKADE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

This file holds your token. A repository can commit a `.cursor/mcp.json` file, so do not put a token in one that you commit. If you use `.cursor/mcp.json` in a project, add that path to `.gitignore`.

### 5. Windsurf

Windsurf is now Devin Desktop. Add this to `~/.config/devin/mcp_config.json` (`%AppData%\devin\mcp_config.json` on Windows):

```json
{
  "mcpServers": {
    "taskade": {
      "command": "npx",
      "args": ["-y", "@taskade/mcp-server"],
      "env": {
        "TASKADE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

An older Windsurf install reads `~/.codeium/windsurf/mcp_config.json`. The block is the same.

### 6. Cline

In VS Code, open the Cline **MCP Servers** panel → **Configure MCP Servers** and add:

```json
{
  "mcpServers": {
    "taskade": {
      "command": "npx",
      "args": ["-y", "@taskade/mcp-server"],
      "env": {
        "TASKADE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

### 7. VS Code

Add `.vscode/mcp.json` to your workspace. VS Code uses the `servers` key. The `${input:…}` value asks for the token on the first run, so the file holds no secret:

```json
{
  "inputs": [
    {
      "type": "promptString",
      "id": "taskade_api_key",
      "description": "Taskade personal access token",
      "password": true
    }
  ],
  "servers": {
    "taskade": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@taskade/mcp-server"],
      "env": {
        "TASKADE_API_KEY": "${input:taskade_api_key}"
      }
    }
  }
}
```

### 8. Remote and HTTP clients

The npm package runs over stdio only. For a client that connects over HTTP, use the hosted server at `https://www.taskade.com/mcp` (see [Taskade MCP server: quick start](#taskade-mcp-server-quick-start)).

---

## Local package tools

The local package serves these tools in legacy mode only (`--legacy` or `TASKADE_MCP_LEGACY=1`). They map to the Taskade public API v1 and v2. In the default mode, the package serves the [hosted tools](#hosted-tools). The [Local Taskade MCP server](https://www.taskade.com/docs/mcp/local#full-tool-reference) guide has the same list.

### Workspaces

| Tool | Description |
|------|-------------|
| `workspacesGet` | List all workspaces |
| `workspaceFoldersGet` | List folders in a workspace |
| `workspaceCreateProject` | Create a project in a workspace |

### Projects

| Tool | Description |
|------|-------------|
| `projectGet` | Get project details |
| `projectCreate` | Create a new project |
| `projectCopy` | Copy a project to a folder |
| `projectComplete` | Mark project as completed |
| `projectRestore` | Restore a completed project |
| `projectMembersGet` | List project members |
| `projectFieldsGet` | Get custom fields for a project |
| `projectShareLinkGet` | Get the share link |
| `projectShareLinkEnable` | Enable the share link |
| `projectBlocksGet` | Get all blocks in a project |
| `projectTasksGet` | Get all tasks in a project |
| `listTasks` | List tasks in a project, with a filter for open or completed tasks (API v2) |
| `renameProject` | Rename a project (API v2) |
| `folderProjectsGet` | List projects in a folder |

### Tasks

| Tool | Description |
|------|-------------|
| `taskGet` | Get task details |
| `taskCreate` | Create one or more tasks |
| `createTask` | Create 1 to 20 tasks (API v2) |
| `taskPut` | Update a task |
| `taskDelete` | Delete a task |
| `taskComplete` | Mark task as complete |
| `taskUncomplete` | Mark task as incomplete |
| `taskMove` | Move a task within a project |
| `taskAssigneesGet` | Get task assignees |
| `taskPutAssignees` | Assign users to a task |
| `taskDeleteAssignees` | Remove assignees |
| `taskGetDate` | Get task due date |
| `taskPutDate` | Set task due date |
| `taskDeleteDate` | Remove task due date |
| `taskNoteGet` | Get task note |
| `taskNotePut` | Update task note |
| `taskNoteDelete` | Delete task note |
| `taskFieldsValueGet` | Get all field values |
| `taskFieldValueGet` | Get a specific field value |
| `taskFieldValuePut` | Set a text, number or Select field value |
| `setTaskFieldValue` | Set a text, number, Select or date field value (API v2) |
| `taskFieldValueDelete` | Delete a field value |

### AI Agents

Create, manage, and publish autonomous AI agents with custom knowledge and tools.

| Tool | Description |
|------|-------------|
| `folderAgentGenerate` | Generate an AI agent from a text prompt |
| `folderCreateAgent` | Create an agent with custom configuration |
| `folderAgentGet` | List agents in a folder |
| `agentGet` | Get agent details |
| `agentUpdate` | Update agent configuration |
| `deleteAgent` | Delete an agent |
| `agentPublicAccessEnable` | Publish agent publicly |
| `agentPublicGet` | Get public agent details |
| `agentPublicUpdate` | Update public agent settings |
| `agentKnowledgeProjectCreate` | Add a project as agent knowledge |
| `agentKnowledgeMediaCreate` | Add media as agent knowledge |
| `agentKnowledgeProjectRemove` | Remove project from knowledge |
| `agentKnowledgeMediaRemove` | Remove media from knowledge |
| `agentConvosGet` | List agent conversations |
| `agentConvoGet` | Get conversation details |
| `publicAgentGet` | Get agent by public ID |

### Templates

| Tool | Description |
|------|-------------|
| `folderProjectTemplatesGet` | List available project templates |
| `projectFromTemplate` | Create a project from a template |

### Media

| Tool | Description |
|------|-------------|
| `mediasGet` | List media files in a folder |
| `mediaGet` | Get media details |
| `mediaDelete` | Delete a media file |

### Personal

| Tool | Description |
|------|-------------|
| `meProjectsGet` | List all your projects |

### Agent Chat & Webhooks (API v2, beta)

These tools add what the v1 API does not have: a conversation with an AI agent, and the legacy webhook subscriptions. For signed webhooks, use the [Webhook Registration API](https://www.taskade.com/docs/guides/webhooks#webhook-registration-api).

| Tool | Description |
|------|-------------|
| `promptAgent` | Send a message to an AI agent and get its reply |
| `listConversations` | List an agent's conversations |
| `getConversation` | Get a conversation's messages |
| `subscribeWebhook` | Subscribe to real-time Taskade event webhooks |
| `unsubscribeWebhook` | Remove a webhook subscription |

---

## Why Taskade MCP?

Taskade MCP gives your AI assistant **access to your workspace**: projects, tasks, AI agents, knowledge, templates and automations. The hosted server works on every plan, Free included. Describe what you need in plain words, and the assistant calls the tools.

```
┌──────────────────────────────────────────────────────────┐
│                HOW TASKADE MCP WORKS                     │
└──────────────────────────────────────────────────────────┘

  You (in Claude, Grok Build or Windsurf):
  "Create a support agent trained on our docs project"
                         ↓
  ┌──────────────────────────────────┐
  │     Taskade MCP Server           │
  │     projects, tasks, agents      │
  └──────────────────────────────────┘
       ↓                  ↓                       ↓
  create_agent    add_knowledge_project   enable_public_agent_access
  (creates it)    (attaches docs)         (public link)
                         ↓
  Result: Live AI chatbot trained on your data
```

| What You Say | What Happens |
|-------------|-------------|
| "Show me all overdue tasks" | Reads projects → filters tasks → formats report |
| "Create a support agent trained on our docs" | Creates agent → attaches knowledge → publishes |
| "Set up next week's sprint from our template" | Copies template → populates tasks → assigns team |
| "Summarize the completed work in my Sprint project" | Reads completed tasks → generates a standup summary |

### Why MCP Instead of REST API?

| | REST API | MCP Server |
|-|----------|-----------|
| **Setup** | Write HTTP client, handle auth, parse JSON | Add `https://www.taskade.com/mcp` to your client and sign in |
| **Interface** | Code against endpoints | Natural language — describe what you need |
| **Chaining** | Manual orchestration | AI chains tools intelligently |
| **Error handling** | Write error handling code | AI interprets errors and retries |

### What Taskade MCP adds

Taskade MCP includes **AI agent management** (create, train, deploy agents), **knowledge base training** (attach docs, projects, media), and **Taskade Genesis app editing** (read and change the source of an app). This repository also holds **OpenAPI codegen**, which generates MCP tools from any API spec.

---

## Agent Recipes

The recipes use the tool names of the [local package in legacy mode](#local-package-tools). The hosted server and the default mode of the local package have other names (see [Hosted tools](#hosted-tools)).

<details>
<summary><b>Recipe 1: Daily Standup Summarizer</b></summary>
<br>

**Problem:** Team standup notes scattered across Slack, email, and docs.

```
You: "Check my Taskade workspace for yesterday's completed tasks,
      summarize them as a standup update, then create today's
      priority tasks based on what's still open."

Claude uses:
  1. meProjectsGet → find your active projects
  2. projectTasksGet → pull tasks from each project
  3. taskCreate → create today's priority tasks

Result: A formatted standup summary + fresh task list in Taskade.
```
</details>

<details>
<summary><b>Recipe 2: Knowledge Base Agent Builder</b></summary>
<br>

**Problem:** You have docs scattered across files and need an AI agent trained on them.

```
You: "Create an AI support agent called 'Help Bot' in my
      Customer Success folder, train it on our Documentation
      project, and publish it publicly."

Claude uses:
  1. workspaceFoldersGet → find "Customer Success" folder
  2. folderCreateAgent → create "Help Bot" with support instructions
  3. agentKnowledgeProjectCreate → attach Documentation project
  4. agentPublicAccessEnable → publish with shareable link

Result: Live AI chatbot trained on your docs, ready to embed.
```
</details>

<details>
<summary><b>Recipe 3: Sprint Planning Automation</b></summary>
<br>

**Problem:** Creating sprint projects manually every two weeks.

```
You: "Create a new sprint project from our 'Sprint Template',
      name it 'Sprint 2026-W15', move the top 10 backlog
      items into it, and assign them to the engineering team."

Claude uses:
  1. folderProjectTemplatesGet → find "Sprint Template"
  2. projectFromTemplate → create "Sprint 2026-W15"
  3. projectTasksGet → get backlog items
  4. taskMove → move top 10 tasks to new sprint
  5. taskPutAssignees → assign engineering team members

Result: Sprint ready to go, fully populated and assigned.
```
</details>

<details>
<summary><b>Recipe 4: Competitive Intelligence Agent</b></summary>
<br>

**Problem:** You need an agent that monitors competitors and reports findings.

```
You: "Generate an AI agent that researches our top 5 competitors.
      Train it on our Competitive Analysis project.
      Name it 'Market Intel Agent'."

Claude uses:
  1. folderAgentGenerate → generate agent from research prompt
  2. agentKnowledgeProjectCreate → connect Competitive Analysis project
  3. agentUpdate → refine instructions for research cadence

Result: AI research agent with domain knowledge, ready for briefings.
```
</details>

<details>
<summary><b>Recipe 5: Client Onboarding Pipeline</b></summary>
<br>

**Problem:** Each new client needs the same project structure, tasks, and materials.

```
You: "For our new client Acme Corp: create a project from
      the 'Client Onboarding' template, add tasks for
      kickoff meeting and SOW review, set due dates for
      the next 2 weeks, then share the project link."

Claude uses:
  1. projectFromTemplate → create "Acme Corp Onboarding"
  2. taskCreate → add kickoff, requirements, SOW tasks
  3. taskPutDate → set dates across next 2 weeks
  4. projectShareLinkEnable → generate share link

Result: Client onboarding project live and shareable.
```
</details>

---

## Use Cases

### Project Management with AI

Ask your AI assistant to manage your Taskade workspace:

- "Show me all my projects and their status"
- "Create a new project called Q1 Planning with tasks for each team"
- "Move all overdue tasks to the Backlog project"
- "Set due dates for all tasks in the Sprint project"

### AI Agent Creation

Build and deploy AI agents directly from your editor:

- "Create an AI agent called Customer Support Bot with knowledge from our docs project"
- "Generate an agent for code review using this prompt: ..."
- "Publish my agent publicly and give me the share link"
- "Add our API documentation project as knowledge to the agent"

### Template Workflows

Automate project creation from templates:

- "List all templates in my workspace"
- "Create 5 new client onboarding projects from the Client Template"
- "Copy the Sprint Retrospective project for this week"

---

## OpenAPI Codegen

Use our generator to build MCP tools from any OpenAPI spec — not just Taskade.

```bash
npm install --save-dev @taskade/mcp-openapi-codegen @readme/openapi-parser
```

```ts
import { dereference } from '@readme/openapi-parser';
import { codegen } from '@taskade/mcp-openapi-codegen';

const document = await dereference('your-api-spec.yaml');

await codegen({
  path: 'src/tools.generated.ts',
  document,
});
```

Works with any OpenAPI 3.0+ spec. Generate MCP tools for your own APIs in minutes. The [package README](https://github.com/taskade/mcp/tree/main/packages/openapi-codegen) shows how to connect the generated tools to an MCP server.

---

## What is Taskade?

[Taskade](https://www.taskade.com/?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) ([Y Combinator S19](https://www.ycombinator.com/companies/taskade)) is the AI-native workspace for building apps, deploying agents, and automating workflows from a single prompt. **150,000+ apps built.**

- **Taskade Genesis apps:** build complete apps from prompts. Dashboards, CRMs, portals and forms. [Try it →](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- **AI Agents:** custom agents with built-in tools, persistent memory, multi-agent teams, public embedding
- **Automations:** no-code workflow automation with 100+ integrations, branching, looping, filtering
- **Real-time Collaboration:** multiplayer workspace with chat, video, and multiple project views
- **Templates:** templates for project management, engineering, marketing, and more
- **API & MCP:** REST API v1, Action API v2, the hosted MCP server, this local package, the agent plugin, webhooks, OAuth 2.0

**Links:**
- App: [taskade.com](https://www.taskade.com/?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Create: [taskade.com/create](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Taskade App Factory: [taskade.com/apps](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [all categories](https://www.taskade.com/apps/categories?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Agents: [taskade.com/agents](https://www.taskade.com/agents?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Templates: [taskade.com/templates](https://www.taskade.com/templates?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Docs: [taskade.com/docs](https://www.taskade.com/docs?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [docs.taskade.com](https://docs.taskade.com)
- **Hosted MCP guide:** [taskade.com/docs/mcp/hosted-mcp](https://www.taskade.com/docs/mcp/hosted-mcp?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- **Local Taskade MCP server guide:** [taskade.com/docs/mcp/local](https://www.taskade.com/docs/mcp/local?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)
- Blog: [taskade.com/blog](https://www.taskade.com/blog?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)

---

## Roadmap

See [open issues](https://github.com/taskade/mcp/issues) for planned features and improvements.

---

## Privacy & Security

- **Hosted server.** Taskade runs it on `www.taskade.com`. It reads and writes only the workspaces that your Taskade account can access. The server does not read your chat history with the AI client. `prompt_agent` runs a Taskade agent, which can use its own tools, for example web search.
- **Agent plugin.** The plugin holds skills (text files) and the address of the hosted server. It runs no code of its own. The `taskade-publish-app` skill writes its backup of an app to a local folder (`./taskade-backup/` unless you name another one). The `taskade-repo-to-project` skill reads a local code repository and sends no source code to Taskade. The `taskade-api` skill can run the calls of the code that it writes, from your shell. Each API call goes over HTTPS to `https://www.taskade.com`, with the token of your environment variable and the data of the request. The skill asks for your yes before a call that writes.
- **Local package.** By default, the package sends your API token and each request to the hosted server (`https://www.taskade.com/mcp`). In legacy mode, your API token authorizes the server to call the Taskade public API (`https://www.taskade.com/api/v1` and `https://www.taskade.com/api/v2`) on your behalf. The package sends your data to no other service. Keep the token in an environment variable, and never commit it.
- **Privacy policy:** [taskade.com/privacy](https://www.taskade.com/privacy). **Terms:** [taskade.com/terms](https://www.taskade.com/terms).
- **Security and vulnerability reports:** see [SECURITY.md](./SECURITY.md).

---

## Support

- Help center: [help.taskade.com](https://help.taskade.com)
- Email: [support@taskade.com](mailto:support@taskade.com)
- Bugs and feature requests: [GitHub issues](https://github.com/taskade/mcp/issues)

---

## Contributing

Help us improve MCP tools, OpenAPI workflows, and agent capabilities.

- [Issues](https://github.com/taskade/mcp/issues) — Report bugs or request features
- [Pull Requests](https://github.com/taskade/mcp/pulls) — Contributions welcome
- [Apps](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) — Browse and clone community apps · [categories](https://www.taskade.com/apps/categories?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp)

---

## Listed in

- [Official MCP Registry](https://registry.modelcontextprotocol.io/?q=io.github.taskade%2Fmcp-server): `io.github.taskade/mcp-server`, with the hosted server and the npm package
- [GitHub MCP Registry](https://github.com/mcp/taskade/mcp-server): the server list that the MCP page of VS Code opens
- [npm](https://www.npmjs.com/package/@taskade/mcp-server): `@taskade/mcp-server`
- [Glama](https://glama.ai/mcp/servers/taskade/mcp)
- [MCP.so](https://mcp.so/servers/mcp-taskade)
- [Cursor Marketplace](https://cursor.com/marketplace/cursor/taskade): the `taskade` plugin for Grok Build (formerly Cursor)
- [Gemini CLI extensions gallery](https://geminicli.com/extensions/): the `taskade` extension of this repository
- [Context7](https://context7.com/taskade/mcp): the docs of this repository for coding agents

---

## More from Taskade

- [Agent skill (`SKILL.md`)](https://www.taskade.com/SKILL.md) · [llms.txt index](https://www.taskade.com/llms.txt) · [Developer docs](https://github.com/taskade/docs)
- [Awesome Vibe Coding](https://github.com/taskade/awesome-vibe-coding) — curated vibe-coding tools, MCP servers, and agent skills
- [Taskade Docs](https://docs.taskade.com) ([source](https://github.com/taskade/docs)) — developer documentation and API reference
- [Taskade integrations](https://github.com/taskade/integrations): the open source Taskade apps for Zapier, n8n and Make, built on the Taskade API and signed webhooks
- [Taskade node for n8n](https://github.com/taskade/n8n-nodes-taskade): the `n8n-nodes-taskade` community node, with Taskade actions and a Taskade Trigger
- [Taskade CLI](https://github.com/taskade/cli): `npx @taskade/cli plug <client>` connects a client to the hosted server, and `npx @taskade/cli doctor` checks the connection
- [Taskade on GitHub](https://github.com/taskade): org home and open source repos
- [Taskade](https://github.com/taskade/taskade): platform home, including Taskade Genesis, the AI app builder

---

## License

MIT

---

<div align="center">

[Taskade](https://www.taskade.com/?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Build an app from a prompt](https://www.taskade.com/create?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Taskade App Factory](https://www.taskade.com/apps?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [MCP docs](https://www.taskade.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Developer docs](https://www.taskade.com/docs?utm_source=github&utm_medium=readme&utm_campaign=taskade-mcp) · [Skills](https://github.com/taskade/skills) · [CLI](https://github.com/taskade/cli) · [Integrations](https://github.com/taskade/integrations) · [n8n node](https://github.com/taskade/n8n-nodes-taskade)

</div>
