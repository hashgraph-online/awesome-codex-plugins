# LogBrew

[LogBrew](https://logbrew.co) is an observability platform for developers and AI agents. It collects errors and issues, logs, distributed traces, metrics, and product analytics in one place, with native OpenTelemetry OTLP/HTTP ingestion.

This plugin connects the [hosted LogBrew MCP server](https://logbrew.co/en/mcp-server) (`https://logbrew.co/mcp`) and adds 4 skills.

## What this plugin includes

| Skill | What it does | Example prompt |
| --- | --- | --- |
| [`debug-production`](skills/debug-production/SKILL.md) | Finds the failing issue, reads the stack trace and first-seen release, pulls related logs, distributed traces, and metrics, checks user impact, proposes a fix, and confirms that new events stop. | "Why did checkout break after the last deploy?" |
| [`instrument-app`](skills/instrument-app/SKILL.md) | Detects your framework, installs the matching LogBrew SDK or configures OpenTelemetry OTLP/HTTP export for errors, logs, traces, and metrics, sets service, environment, and release, sends a test event, and reads it back. | "Add error tracking to this app." |
| [`product-analytics`](skills/product-analytics/SKILL.md) | Finds traffic sources, measures conversion and drop-off, checks returning cohorts, and backs each number with example sessions, period comparison, and sample size. | "Which campaign brought the most signups?" |
| [`verify-release`](skills/verify-release/SKILL.md) | Compares issues, error logs, and trace error rate for a new release against the previous release, then recommends go, rollback, or wait. | "Is the latest release safe to keep?" |

## Install and sign in

1. Install the plugin in Google Antigravity:

```bash
agy plugin install https://github.com/LogBrewCo/observability/tree/main/plugins/logbrew
```

2. Enter `/plugin` in Google Antigravity.
3. Open `logbrew` under Installed.
4. Select Sign in.
5. Approve only the LogBrew projects that your agent needs.

This plugin also works with Claude Code, Codex, Gemini CLI, Grok Build (formerly Cursor), OpenCode, Kiro, Tessl, and any other AI agent that supports MCP (`https://logbrew.co/mcp`) and Agent Skills (indexed on [skills.sh](https://www.skills.sh/logbrewco/observability)).

In Claude Code:

```text
/plugin install logbrew --marketplace LogBrewCo/observability
```

In Codex:

```bash
codex plugin marketplace add LogBrewCo/observability
```

In Gemini CLI (omit `--ref` so Gemini CLI installs the packaged GitHub release archive with all 4 skills):

```bash
gemini extensions install https://github.com/LogBrewCo/observability
```

In Grok Build (formerly Cursor):

```bash
grok mcp add --transport http logbrew https://logbrew.co/mcp
```

In any other agent that reads skills:

```bash
npx skills add LogBrewCo/observability
```

To install the `logbrew` CLI, run `npm install -g logbrew-cli@latest`, or with Homebrew run:

```bash
brew tap LogBrewCo/tap
brew trust --formula LogBrewCo/tap/logbrew
brew install LogBrewCo/tap/logbrew
```

Then run `logbrew login`, or run `logbrew mcp install` to configure `https://logbrew.co/mcp` for Claude Code, Cursor and Grok Build, VS Code and GitHub Copilot, Codex, OpenCode, Gemini CLI, Google Antigravity, Windsurf, Cline, Kiro, and Zed.

See the [AI agents guide](https://docs.logbrew.co/guides/ai-agents) for setup steps across Grok Build (formerly Cursor), OpenCode, Kiro, Tessl, the `logbrew` CLI, and OpenTelemetry OTLP/HTTP ingestion, or go directly to the guides for [Claude Code](https://docs.logbrew.co/guides/claude-code-mcp), [Google Antigravity](https://docs.logbrew.co/guides/antigravity), [OpenCode](https://docs.logbrew.co/guides/opencode), and [LLM observability](https://docs.logbrew.co/guides/llm-observability).

## Workflow and editor integrations

Connect LogBrew to editors, workflow engines, and AI platforms without installing an application SDK.

| Integration | Package or source | What it does |
| --- | --- | --- |
| [n8n](https://docs.logbrew.co/guides/n8n) | [`n8n-nodes-logbrew`](https://github.com/LogBrewCo/sdk/tree/main/apps/n8n) | Self-hosted community node for issue and alert triggers, log sending, issue resolution, and AI Agent tools. |
| [VS Code](https://docs.logbrew.co/guides/vscode) | [`logbrew.logbrew`](https://github.com/LogBrewCo/sdk/tree/main/apps/vscode) ([Marketplace](https://marketplace.visualstudio.com/items?itemName=logbrew.logbrew)) | Extension for VS Code, Grok Build (formerly Cursor), Windsurf, and Open VSX editors showing unresolved issues and recent errors. |
| Zapier | [`apps/zapier`](https://github.com/LogBrewCo/sdk/tree/main/apps/zapier) | Issue and alert triggers, plus actions to send logs and resolve issues. |
| Make | [`apps/make`](https://github.com/LogBrewCo/sdk/tree/main/apps/make) | Issue and alert triggers, plus modules to send logs, resolve issues, and call the API. |
| Dify | [`apps/dify`](https://github.com/LogBrewCo/sdk/tree/main/apps/dify) | Read project issues, logs, and traces in Dify agents and workflows with a project read key. |
| Raycast | [`apps/raycast`](https://github.com/LogBrewCo/sdk/tree/main/apps/raycast) | Search unresolved issues, inspect recent errors, and track new issues in the menu bar. |
| Hugging Face | [`apps/huggingface`](https://github.com/LogBrewCo/sdk/tree/main/apps/huggingface) | Gradio MCP Space that reads project issues, logs, and traces with a project read key. |
| Open WebUI | [`apps/open-webui`](https://github.com/LogBrewCo/sdk/tree/main/apps/open-webui) | Chat tool (`logbrew.py`) that reads project issues, logs, and traces with a project read key. |

## Pricing

LogBrew starts with a generous free tier, no card needed: 100,000 errors, 50 GB of logs and actions, 50 GB of app metrics, and 50 million trace spans per month, with 30-day retention and unlimited team members and projects. Every plan includes errors, logs, distributed traces, metrics, product analytics, and the [hosted MCP server](https://logbrew.co/en/mcp-server). See [LogBrew pricing](https://logbrew.co/en/pricing) for Pro, Business, and Enterprise volume tiers.

## Privacy and support

The skills send no telemetry on their own and ask before they make changes. The hosted MCP server reads only the projects that you approve during sign-in, and it changes data only when you grant the `write` scope.

- [Documentation](https://docs.logbrew.co/introduction) and [AI agents guide](https://docs.logbrew.co/guides/ai-agents)
- [Hosted MCP server](https://logbrew.co/en/mcp-server) (`https://logbrew.co/mcp`)
- [skills.sh listing (`logbrewco/observability`)](https://www.skills.sh/logbrewco/observability)
- [Privacy policy](https://logbrew.co/en/privacy-policy)
- [Terms of service](https://logbrew.co/en/terms)
- Support email: [support@logbrew.co](mailto:support@logbrew.co)
- Issue tracker: [LogBrewCo/observability](https://github.com/LogBrewCo/observability/issues)
