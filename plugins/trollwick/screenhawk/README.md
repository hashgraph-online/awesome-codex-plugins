# Screenhawk skill and plugin

[Screenhawk](https://screenhawk.dev/) is a design template library by Trollwick AS.
This plugin lets your coding agent fetch a template as code through MCP and adapt it to your project.

## This hotel’s website took three prompts

![The home page of Telhado, a made-up hotel in Porto: a woman in a rooftop pool looks across the river at the old town](https://screenhawk.dev/og-demo.jpg)

[See the prompts and open the finished site](https://screenhawk.dev/demo). The agent built it from Stonecrop, a Pro design.

## Build a dashboard on Free

[Set up Codex](https://screenhawk.dev/setup/codex) or [Claude Code](https://screenhawk.dev/setup/claude-code).
Free works in your agent however you sign in: an email code, Google, GitHub or Microsoft. Then try this prompt.

> Build a responsive HTML dashboard for June at Harbor Press. Show her tasks due today, including Proof the cover, and the Autumn issue project. Use Screenhawk’s muster/home template. Keep its layout and styling.

## Install

Claude Code:

```text
/plugin marketplace add trollwick/screenhawk
/plugin install screenhawk@screenhawk
```

Codex: `codex plugin marketplace add trollwick/screenhawk`, then `codex plugin add screenhawk@screenhawk`.

Antigravity CLI: `agy plugin install https://github.com/trollwick/screenhawk`.

The skill alone, for a client that already has the MCP (any client that reads `SKILL.md` folders):
`npx skills add https://github.com/trollwick/screenhawk --skill screenhawk`.

The MCP alone, in any client: [skills/screenhawk/references/connect.md](skills/screenhawk/references/connect.md).

Four designs open without an account. For the rest, sign in to Screenhawk in the browser when your agent asks. See [plans and limits](https://screenhawk.dev/pricing).

## What is here

- `skills/screenhawk/` the skill (`SKILL.md`, `references/connect.md`, `agents/openai.yaml` for Codex).
- `skills/screenhawk-to-figma/` puts a Screenhawk page on the Figma canvas as editable layers. It also needs Figma's MCP
  (`https://mcp.figma.com/mcp`); tested with Claude Code.
- `.mcp.json` the MCP for Claude Code and Codex plugin installs; `mcp_config.json` for Antigravity CLI;
  `gemini-extension.json` for older Gemini CLI installs.
- `.claude-plugin/` (plugin and marketplace manifests), `.codex-plugin/` (plugin manifest), `.agents/plugins/` (Codex
  marketplace), `.cursor-plugin/` (Grok Build) and `.antigravity-plugin/` (Antigravity CLI).

No manifest holds a token: each client signs in over OAuth on first use.
