# Screenhawk skill and plugin

[Screenhawk](https://screenhawk.dev/) is a design template library by Trollwick AS.
This plugin lets your coding agent fetch a template as code through MCP and adapt it to your project.

## Build a magazine dashboard

![June’s Harbor Press dashboard with today’s tasks and the Autumn issue project](https://screenhawk.dev/demo/home.webp)

[Compare the two Codex builds and open the matching task page](https://screenhawk.dev/demo).
The dashboard template is Free. The matching task template requires Pro or Team.

[Set up Codex](https://screenhawk.dev/setup/codex) or [Claude Code](https://screenhawk.dev/setup/claude-code).
Sign in with Google, GitHub or Microsoft for Free access, then try this prompt.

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

Your first call opens Screenhawk in the browser to sign in. See [plans and limits](https://screenhawk.dev/pricing).

## What is here

- `skills/screenhawk/` the skill (`SKILL.md`, `references/connect.md`, `agents/openai.yaml` for Codex).
- `.mcp.json` the MCP for Claude Code and Codex plugin installs; `mcp_config.json` for Antigravity CLI;
  `gemini-extension.json` for older Gemini CLI installs.
- `.claude-plugin/` (plugin and marketplace manifests), `.codex-plugin/` (plugin manifest), `.agents/plugins/` (Codex
  marketplace), `.cursor-plugin/` (Grok Build) and `.antigravity-plugin/` (Antigravity CLI).

No manifest holds a token: each client signs in over OAuth on first use.
