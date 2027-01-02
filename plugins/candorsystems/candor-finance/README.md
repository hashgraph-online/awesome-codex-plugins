# Candor Finance

Use ChatGPT, Claude, or the AI agent you already use to build a financial plan from your bank, card, loan, and investment records. Your agent can show where your money goes, build a budget for paying off credit cards and saving for a home, and track progress toward both goals. Candor saves your plan between chats and checks for rising bills, duplicate charges, idle cash, and goals falling behind. You can see the records behind each finding. With Candor Wealth, your agent can compare retirement dates, project taxes, and show how much of your portfolio depends on one company across direct shares and covered funds. You see the holdings dates and which funds are missing. Bank access is read-only. Changes to your plan stay in your private Candor workspace. Candor does not give investment recommendations, execute trades, or move money.

[![Personal finance and portfolio workspace for your AI agent](https://candor.money/og/candor-og-home.png)](https://candor.money)

**[Start free](https://app.candor.money/signup)** ·
[See how it works](https://candor.money) ·
[Security](https://candor.money/security)

- Works with ChatGPT, Codex, Claude, Claude Code, Grok Bot, Gemini CLI,
  OpenClaw, Hermes, and any agent that supports MCP and Agent Skills.
- Start with statements or exports. Bring your history from Monarch,
  YNAB, Copilot, or any bank, and your agent adds your accounts from the file.
- The Personal plan connects your US banks, cards, and brokerages read-only,
  so accounts stay current automatically. [See pricing](https://candor.money/#pricing).
- Candor Wealth adds portfolio look-through across direct shares and covered
  funds using dated holdings lists, noting those dates and flagging funds it
  cannot check, along with tax projections and retirement planning.
- Financial access is read-only, while agent updates stay inside your private
  Candor workspace and remain visible in its history with the reason recorded.
- Candor does not give investment recommendations, execute trades, or move
  money.
- Your data is not sold or used to train models.

Candor is not a licensed financial advisor, and what your agent tells you with it is not professional financial, investment, tax, or legal advice.

## Add Candor to your agent

| Agent | Where to get it |
| --- | --- |
| ChatGPT and Codex | [Candor Finance in ChatGPT's directory](https://chatgpt.com/plugins/plugin_asdk_app_6a74cd40f53c8191905b51d8706da78d) |
| Claude | [Candor Finance in Claude's directory](https://claude.ai/directory/candor-money) |
| Claude Code | [Install from this repo's marketplace](https://candor.money/connect/claude-code) |
| Gemini CLI, OpenClaw, Hermes, and others | Send your agent [START.md](https://candor.money/START.md) |

Your agent asks you to approve its access once, then takes its first look.
Setup guides for each agent are at
[candor.money/connect](https://candor.money/connect).

## What stays true

- **Financial connections are read-only.** Candor cannot move money, execute
  trades, or change anything at a financial institution. Any budget, goal,
  category, or note change your agent makes stays inside your private
  Candor workspace.
- **Figures come from your records.** Candor calculates totals, budgets, debt
  payoff timelines, and goal paces from your accounts instead of guessing.
- **Every action is logged with its reason.** You can see what your agent
  read or changed in your workspace history, and your saved plans and decisions
  carry forward across conversations.
- **Your data is not sold or used to train models.** No ads. See
  [Privacy](https://candor.money/privacy).

## What this plugin runs and sends

- **No hooks, commands, agents, or background processes.** The plugin adds
  skills and one MCP server, nothing else.
- **Skills are instructions.** Each skill is Markdown, with no scripts.
- **One MCP server, Candor's own.** It is the hosted server at
  `https://api.candor.money/mcp`, which your agent authorizes with OAuth. Through it
  your agent reads and saves your Candor workspace. It cannot move money or change
  anything at a financial institution.
- **Two non-secret headers.** Requests to that server carry
  `Candor-Agent-Package-Version` and, where the host supports it,
  `Candor-Agent-Package-Route`, naming the package version and where it
  was installed from. Neither holds a credential or personal data.
- **No local secrets.** The plugin reads no environment variables,
  credentials, or local files.
- **`openclaw/` is separate.** That subtree is a CLI-based skill for OpenClaw
  only and is not part of this plugin.

## Connection materials for agents

This package for [Candor](https://candor.money) gives the AI agent you already
use access to your financial records, computed figures, saved goals, budgets,
rules, and notes, plus Candor's review of what needs attention. It includes one
skill per workflow for getting started, planning a goal, budgeting, check-ins,
full checkups, sorting transactions, catching leaks or rising bills, tax prep,
adding records from statements and exports, and Candor Wealth reviews.

Give your agent [START.md](https://candor.money/START.md). It has the MCP
connection, skill download, and supported package options. The agent uses its
own harness's setup workflow and asks you only for steps it cannot complete.

- **MCP server.** `https://api.candor.money/mcp` uses Streamable HTTP with OAuth
  discovery and dynamic client registration. Your harness obtains its own
  client ID, and no shared client secret is needed.
- **Skills.** Every directory under [skills/](./skills) is a skill.
  `candor-finance` is the entry point and the other directories are task
  workflows. START also links a single-skill ZIP that bundles them for hosts
  that upload one skill.
- **Supported packages.** Agent Plugins 1.0.0 (`plugin.json`, `skills/`,
  `mcp.json`), a Claude plugin (`claude/`, listed by
  `.claude-plugin/marketplace.json`), a Codex plugin (`.codex-plugin/`), and
  a Gemini CLI extension (`gemini-extension.json`). Use whichever format your
  harness supports, or install the skill and MCP server separately.

Your harness owns installation, authorization, skill locations, and reloads.
Keep working installations. Once the skill and tools are available, call
`candor_open` for MCP or run `candor open` for the CLI, then continue into
the user's financial task. Use a private runtime or per-user account isolation
before authorizing personal financial access on a shared host.

Claude installs the `claude/` plugin, which pairs the same
skills with the remote MCP server and leaves out files for other hosts.
`.claude-plugin/marketplace.json` points Claude's marketplace at it.

Grok Bot installs the `cursor/` plugin from the Cursor Marketplace. It pairs
the same MCP-based skill with the remote MCP server and targets Grok Bot alone.
`.cursor-plugin/marketplace.json` points the marketplace at it.

The root skill uses MCP, including for capable OpenClaw and Hermes hosts.
The separate `openclaw/skills/` projection uses the Candor CLI and is only for
CLI installations. Keep the skill matched to the connection it operates.
Candor continues to enforce sign-in, access, and financial-data permissions.

Manage your Candor account and subscription at
[app.candor.money](https://app.candor.money). When Candor gives the agent a
secure account link, it explains the required step and opens that exact page.

- [Installation materials and guides](https://candor.money/START.md)
- [Connector support](https://candor.money/support)
- [Terms](https://candor.money/terms)

Except for the scoped MIT-0 OpenClaw skill subtree and the scoped MIT
`cursor/` plugin, Copyright 2026 Candor Systems, Inc. All rights reserved.
See [LICENSE](LICENSE).

## Release notes

See [the changelog](./CHANGELOG.md) for changes by package version.
