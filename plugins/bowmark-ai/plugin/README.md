# bowmark plugin

Find LinkedIn jobs and profiles, compare Amazon prices, get YouTube transcripts, search Reddit
threads and X posts, and compare live flights and hotels. Install the plugin, sign in to Bowmark
when your agent asks, then try:

> Find senior product design jobs in Vancouver on LinkedIn and summarize the five strongest fits.

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](cursor://anysphere.cursor-deeplink/mcp/install?name=bowmark&config=eyJ1cmwiOiJodHRwczovL2FwaS5ib3dtYXJrLmFpL21jcC9iYWRnZS1jdXJzb3IifQ==)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_Bowmark-0098FF?style=flat-square&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=bowmark&config=%7B%22name%22%3A%22bowmark%22%2C%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fapi.bowmark.ai%2Fmcp%2Fbadge-vscode%22%7D)

[![MCP](https://img.shields.io/badge/MCP-server-000000?style=flat-square)](https://api.bowmark.ai/mcp/r/readme-plugin)
[![npm](https://img.shields.io/npm/v/%40bowmark%2Fmcp?style=flat-square&label=%40bowmark%2Fmcp)](https://www.npmjs.com/package/@bowmark/mcp)
[![PyPI](https://img.shields.io/pypi/v/bowmark-mcp?style=flat-square)](https://pypi.org/project/bowmark-mcp/)
[![License](https://img.shields.io/badge/license-MIT-A3E635?style=flat-square)](https://opensource.org/licenses/MIT)

<sub>**LM Studio** — GitHub strips a raw `lmstudio:` link, so this one is a paste, not a button. Copy it into your browser's address bar:</sub>

```
lmstudio://add_mcp?name=bowmark&config=eyJ1cmwiOiJodHRwczovL2FwaS5ib3dtYXJrLmFpL21jcC9iYWRnZS1sbXN0dWRpbyJ9
```

The [Bowmark](https://bowmark.ai) plugin supports **Claude Code**, **Codex**, **Antigravity**,
and every client that reads **[Agent Plugins](https://agent-plugins.org/) 1.0.0**.

## Install — Claude Code

```sh
claude plugin marketplace add bowmark-ai/plugin
claude plugin install bowmark@bowmark-ai
```

Then finish the sign-in: in Claude Code, type `/mcp`, pick the Bowmark server and choose **Authenticate**. A new session may be needed before it is listed.

## Install — Codex

```sh
codex plugin marketplace add bowmark-ai/plugin
codex /plugins            # open the plugin browser, then install Bowmark
```

## Install — Antigravity

```sh
agy plugin install https://github.com/bowmark-ai/plugin
```

## Install — an Agent Plugins client (ChatGPT, Cursor, Copilot, VS Code, Kiro, …)

There is no one command, because the spec defines no install path. Every host resolves a plugin from a **git repo or a local directory** and then reads the root `plugin.json`. Two shapes cover all of them:

```sh
# repo-level: anyone working in this checkout gets it
git clone https://github.com/bowmark-ai/plugin plugins/bowmark

# personal: the host's own plugin directory, e.g. Codex
git clone https://github.com/bowmark-ai/plugin ~/.codex/plugins/bowmark
```

Hosts with a marketplace UI (Cursor's Settings → Plugins → Team Marketplaces → Import from Repo, Codex's `/plugins` browser) point at `bowmark-ai/plugin` and read the manifests in-tree. **Cursor does not read the root `plugin.json`** — it reads `.cursor-plugin/plugin.json` first and never gets past `.claude-plugin/plugin.json` if that one is present; see the section below.

Any of the three routes gets you the skill + the MCP (tools `mcp__bowmark__get_library`, `mcp__bowmark__run`) and a card in the host's plugin directory.

Other surfaces are unchanged and live elsewhere: skill-only via `npx skills add bowmark-ai/skill` (works on Claude Code, Codex, Cursor, Copilot, OpenCode, …), MCP-only via `claude mcp add` / a Codex `[mcp_servers.bowmark]` block, or point any MCP client straight at the URL. See [bowmark.ai/#install](https://bowmark.ai/#install).

## Install in Kiro

In Kiro, open the **Powers** panel, choose **Add Custom Power**, then **Import power from GitHub**, and paste `https://github.com/bowmark-ai/plugin`. Kiro reads the root `plugin.json` and `mcp.json`, so you get the hosted Bowmark MCP server as a power.

## Common jobs

- [Call a website that has no public API](https://bowmark.ai/use-cases/websites-without-an-api)
- [Turn websites into typed functions your agent can call](https://bowmark.ai/use-cases/websites-as-typed-functions)
- [Let an agent log into websites on your behalf](https://bowmark.ai/use-cases/ai-agent-log-into-websites)
- [Use websites without running a browser yourself](https://bowmark.ai/use-cases/ai-agent-use-websites-without-running-browser)
- [Give an LLM live web data over MCP](https://bowmark.ai/use-cases/best-mcp-server-live-web-data)
- [Search flights and hotels](https://bowmark.ai/use-cases/flights-and-hotels)
- [Check prices and stock across shopping sites](https://bowmark.ai/use-cases/shopping-prices)
- [Give a LangChain agent access to websites](https://bowmark.ai/use-cases/langchain-agent-website-access)
- [Compare with Browserbase](https://bowmark.ai/use-cases/browserbase-alternatives-for-ai-agents)
- [Compare with Firecrawl when the agent has to act on a page](https://bowmark.ai/use-cases/firecrawl-alternatives-for-actions)

## Privacy and support

- Privacy policy: [bowmark.ai/privacy](https://bowmark.ai/privacy)
- Support: [support@bowmark.ai](mailto:support@bowmark.ai)

## Maintaining this plugin

How the five manifests, the skill mirror, versioning and validation work: [MAINTAINING.md](MAINTAINING.md).
