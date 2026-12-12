# Screenhawk skill and plugin

Screenhawk is a library of designed page and app templates, and their sections, that your coding agent reads as
code through the Screenhawk MCP. This plugin adds the MCP and one skill, `screenhawk`, that has the agent start each
page from the closest template's code: search, look at the previews, fetch the code, build in the template's own
tokens, then check the result. It runs when you name Screenhawk or ask to start from a template; without the MCP it says so once and the agent carries on as usual.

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

The first call opens a Screenhawk sign-in in the browser; a first sign-in opens a Free account. Plans and limits:
https://screenhawk.dev/pricing.

## What is here

- `skills/screenhawk/` the skill (`SKILL.md`, `references/connect.md`, `agents/openai.yaml` for Codex).
- `.mcp.json` the MCP for Claude Code and Codex plugin installs; `mcp_config.json` for Antigravity CLI;
  `gemini-extension.json` for older Gemini CLI installs.
- `.claude-plugin/` (plugin and marketplace manifests), `.codex-plugin/` (plugin manifest), `.agents/plugins/` (Codex
  marketplace), `.cursor-plugin/` (Grok Build) and `.antigravity-plugin/` (Antigravity CLI).

No manifest holds a token: each client signs in over OAuth on first use.
