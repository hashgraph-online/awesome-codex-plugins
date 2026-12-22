# Rush for agents

Hand Rush a task from your assistant: an agent does the work in its own cloud
computer and returns a pull request, a report, files or an answer, with a
record of every step. Rush is a hosted MCP server at
`https://api.phoenix.so/mcp`. Sign in with your Rush account; it uses OAuth
with dynamic registration and PKCE, so no API key is needed. Runs use the
Claude or ChatGPT account you connected to Rush, or Rush's models within the
free trial.

This plugin adds six skills on top of the server's tools:

- `get-started`: your first task, from asking to the result, in three turns.
- `hand-off-a-task`: write a task, start it, wait, read the result, continue or stop it.
- `fix-a-bug`: reproduce a bug, fix its cause and open a pull request with a test.
- `review-a-pr`: a review of one pull request, each finding with its file and line.
- `run-in-parallel`: many independent tasks at once, one cloud computer each.
- `save-an-agent`: a reusable agent with standing instructions, or one from Community.

## What it sends and where

The plugin runs no code on your machine. Your assistant calls Rush's tools at
`api.phoenix.so` with the task you give it, and Rush returns each session's
status and result. Signing in opens Rush's sign-in and consent pages on
`api.phoenix.so`, `cloud.getrush.ai` and `id.phoenix.so` in your browser. The
run card that Claude and ChatGPT draw opens a link only when you click it: the
session in the console (`cloud.getrush.ai`), its pull request on GitHub, or a
download link for a file it made.

## Claude Code

```sh
claude plugin install rush-cloud --marketplace phnx-labs/rush-mcp
```

On Claude Code before 2.1.292, add the marketplace first:
`claude plugin marketplace add phnx-labs/rush-mcp`, then
`claude plugin install rush-cloud@phoenix`. Restart Claude Code, open `/mcp`, and sign
in to Rush. For the tools alone:

```sh
claude mcp add --transport http rush https://api.phoenix.so/mcp
```

## Codex

The plugin, with its skills:

```sh
codex plugin marketplace add phnx-labs/rush-mcp
codex plugin add rush-cloud@phoenix
codex mcp login rush
```

For the tools alone: `codex mcp add rush --url https://api.phoenix.so/mcp`, then
`codex mcp login rush`.

## GitHub Copilot CLI

The plugin, with its skills:

```sh
copilot plugin marketplace add phnx-labs/rush-mcp
copilot plugin install rush-cloud@phoenix
```

`copilot mcp list` then shows `rush` under plugin servers. Sign in to Rush
when Copilot first calls one of its tools.

## Antigravity

The plugin, with its skills:

```sh
agy plugin install https://github.com/phnx-labs/rush-mcp/tree/main/plugins/rush-cloud
```

`agy plugin list` then shows `rush-cloud` with 6 skills and 1 MCP server. To
sign in to Rush, open `/plugin`, expand `rush-cloud` under Installed and choose
Sign in. For the tools alone: `agy mcp add rush https://api.phoenix.so/mcp`.

## Factory Droid

The plugin, with its skills:

```sh
droid plugin marketplace add https://github.com/phnx-labs/rush-mcp
droid plugin install rush-cloud@rush-mcp
```

Droid names the marketplace after the repository, so the plugin is
`rush-cloud@rush-mcp`. Sign in to Rush when Droid first calls one of its tools.

## Orca

This repository is an Orca plugin (`orca-plugin.json`) that adds the `rush`
server to every agent Orca launches. In Settings → Plugins choose Add plugin →
From a Git URL… and paste `https://github.com/phnx-labs/rush-mcp`, then sign in
under Settings → MCP servers → From plugins.

## claude.ai and ChatGPT

Add `https://api.phoenix.so/mcp` as a custom connector and sign in to Rush when
asked.

## Cursor

This repository is a Cursor plugin (`.cursor-plugin/plugin.json`) with the
skills. For the tools alone, add to `.cursor/mcp.json`, then sign in from MCP
settings:

```json
{"mcpServers":{"rush":{"url":"https://api.phoenix.so/mcp"}}}
```

## VS Code

```sh
code --add-mcp '{"name":"rush","type":"http","url":"https://api.phoenix.so/mcp"}'
```

## Gemini CLI

```sh
gemini extensions install https://github.com/phnx-labs/rush-mcp
```

## From your own server

Use an API key from the console's Developers page instead of signing in:
[developer API quickstart](https://getrush.ai/docs/quickstart/).

## Help

Email contact@phoenix.so. Privacy: https://getrush.ai/legal/privacy/.
Terms: https://getrush.ai/legal/terms/.

## Maintaining this repository

`source/plugin.json` is the one source. `bun scripts/build.ts` writes every
client's manifest from it; `bun scripts/build.ts --check` fails when one is out
of date. Edit skills under `plugins/rush-cloud/skills/` directly. Claude's plugin
lives in `plugins/rush-cloud/` because Anthropic's directory takes a folder that
holds only the plugin's own files; Codex and Cursor read the same skills there.
