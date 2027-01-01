# Feega for Claude Code

Design in your codebase. This plugin gives Claude Code a skill to set up a web project for [Feega](https://www.feega.app), start the visual editor, and write markup Feega can edit back into source.

Install:

```
/plugin marketplace add andreabuttarelli/feega
/plugin install feega@feega
```

The same folder is a plugin for other tools. The manifests share two skills (`skills/feega`, `skills/feega-test`) and one MCP URL:

| Tool | Manifest | Docs |
|---|---|---|
| Cursor | `.cursor-plugin/plugin.json` | https://docs.feega.app/integrations/cursor-plugin/ |
| Codex | `.codex-plugin/plugin.json` | https://docs.feega.app/integrations/codex-plugin/ |
| Antigravity | `.antigravity-plugin/plugin.json`, `mcp_config.json` | https://docs.feega.app/integrations/antigravity/ |
| GitHub Copilot | the Claude layout, unchanged | https://docs.feega.app/integrations/github-copilot/ |
| Kiro | `POWER.md`, `mcp.json` | https://docs.feega.app/integrations/kiro/ |

## What it does

- A skill that sets up Next.js, Vite, SvelteKit, Nuxt, Astro and React Router projects for Feega, starts the editor with `npx feega`, and teaches Claude to write markup Feega can edit back into source.
- A `feega-test` skill that tests your app with AI personas: it opens Feega on the project, finds the main flows, uses the personas in `.feega/personas/` or drafts some, runs a few teams with Feega's swarm tools, and reports blockers, buy verdicts and top fixes. Runs use your agent tokens.
- A `/feega` command that runs `npx feega` on the current repo, and `/feega-test` that starts the persona test.
- The Feega connector, a remote MCP server at `https://oh.feega.app/mcp`. Claude can list your projects, see who is working on one, read files from its GitHub repo, commit edits, and ask an open Feega session for the selected element, its changes and a screenshot.

## Data

The plugin runs no code on its own and sends nothing anywhere. The connector asks you to sign in to Feega with OAuth the first time. Claude then acts as you, on the projects of your Feega teams, and only on GitHub repos where you installed the Feega GitHub App. File contents and edits pass through Feega to answer Claude and are not stored. The connector never reads `.env`, `.git` or key files, and never writes to `package.json`, `.npmrc` or CI and editor configuration. Privacy policy: https://www.feega.app/privacy. Support: support@feega.app.

Docs: https://docs.feega.app. License: Apache-2.0.
