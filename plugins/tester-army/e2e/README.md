# e2e

[e2e](https://e2e.com) is an open source end-to-end testing framework
for web and mobile apps. A test mixes agent goals (`agent.act`) with exact
locator steps and assertions, and runs in a browser or on an iOS simulator,
Android emulator, or phone.

## Skills

- **e2e**: set up e2e in a project, migrate an existing suite, write and fix
  tests, run them, debug a failed run, drive the running app over the e2e MCP
  server, and explore an app toward a goal.
- **create-verification-skill**: generate a project-local `verify-<app>`
  skill and feature map on top of e2e. Invoke it with
  `/e2e:create-verification-skill` in Claude Code or
  `$e2e:create-verification-skill` in Codex. It loads only when invoked.

## What this plugin changes on your machine

Claude Code installs the locked e2e CLI in its plugin cache and starts the
local MCP server. Startup does not install packages, add hooks or edit your
project. For `--plugin-dir`, run `npm ci --ignore-scripts` in the plugin
directory only if you want MCP. This replaces its `node_modules/` and writes npm's cache.

MCP telemetry is off by default in Claude Code. Use `/plugin configure e2e@e2e`
and restart Claude Code to change it. Claude saves your choice in its plugin
settings. If you previously chose **Yes**, turn on the new switch to opt in
again. Only opting in lets the server save a random ID in
`~/.config/e2e/telemetry.json` and send [anonymous usage data](https://e2e.com/docs/telemetry).
Existing opt-outs still apply. This setting doesn't change the standalone CLI.

The skills ask first and wait for an explicit yes before installing tools,
browsers or engines (`~/.e2e/engines/`), editing `package.json`, lockfiles,
`e2e.config.ts`, `.gitignore`, tests, CI or `MIGRATION.md`, creating skills
under `.agents/skills/` or `.claude/skills/`, writing `.e2e/` results or
changing app data. Decline or don't answer to keep the task read-only.

## Install

The [e2e-inc/e2e](https://github.com/e2e-inc/e2e) repository is a
marketplace for Claude Code, Codex, and Cursor. All three marketplace files
point to `plugins/e2e`, and installation copies this directory into the
client's cache. Grok Build and GitHub Copilot CLI can read the Claude Code
marketplace.

Claude Code:

```bash
claude plugin marketplace add e2e-inc/e2e
claude plugin install e2e@e2e
```

Codex:

```bash
codex plugin marketplace add e2e-inc/e2e
codex plugin add e2e@e2e
```

GitHub Copilot CLI:

```bash
copilot plugin marketplace add e2e-inc/e2e
copilot plugin install e2e@e2e
```

For Cursor, copy the repository's `plugins/e2e` directory to
`~/.cursor/plugins/local/e2e`, then run **Developer: Reload Window**.
See the [Cursor install commands](https://e2e.com/docs/reference/cli#plugins-and-skill-registries).

On Teams and Enterprise, local plugins need the admin setting Allow Local
Plugin Imports, or an admin imports `e2e-inc/e2e` under Team Marketplaces
in the Cursor dashboard.

Devin reads `.devin-plugin/plugin.json`. In Devin, open **Customize →
Plugins → Add plugin → From repository**, enter `e2e-inc/e2e` with the
subdirectory `plugins/e2e`, then start a new session. With the Devin CLI,
run `devin plugins install --local ./plugins/e2e` from a clone of this
repository.

Start a new session after installing. The plugin and CLI have separate
versions. Update the plugin with `claude plugin marketplace update e2e` followed by
`claude plugin update e2e@e2e`, or in Codex with
`codex plugin marketplace upgrade e2e`, then start a new session. In
Cursor, replace the local copy and reload the window.

For local MCP previews, run `npm ci --ignore-scripts` in `plugins/e2e` first.
Claude Code doesn't install dependencies in the local marketplace's source tree.

To try local changes, run the same commands from the monorepo root with
`./` in place of `e2e-inc/e2e`. Claude Code reads a local marketplace
in place, so edits show at the next session start or `/reload-plugins`. For
a one-session preview, run `claude --plugin-dir ./plugins/e2e` or
`agent --plugin-dir ./plugins/e2e`.

The plugin is not listed in any client's public directory.

## Requirements

Node.js 24.8 or newer, or 22.22.3 or newer on Node.js 22. In a project that
does not use e2e yet, the skill asks before setting it up. For agent steps,
use an AI SDK provider key or [sign in with a ChatGPT subscription](https://e2e.com/docs/reference/cli#e2e-login).

## MCP server

Claude Code runs the CLI from `package.json` via `.claude-plugin/plugin.json`.

Grok Build prefers the root `plugin.json`, not Claude's launcher. Before first
start, configure the pinned `npx` command from `mcp.json` with
`E2E_TELEMETRY_DISABLED=1` in the MCP server's environment. Omit this setting
only if you explicitly opt in to [anonymous telemetry](#data) and saving an ID
in `~/.config/e2e/telemetry.json`. Keep any existing opt-outs in place.

In Codex, Cursor, GitHub Copilot and Devin, the
plugin uses `npx` to download and run the MCP server without prompting.
`mcp.json` and Devin's manifest pin the same CLI version as Claude Code.
Codex starts the plugin's server in the plugin's own directory, not the
project's, so the server finds no project config on its own. The agent opens
a session by passing the config's absolute path,
`open_session {config: "/path/to/project/e2e.config.ts"}`, or, in a project
with no e2e config, by naming the engine package:
`open_session {engine: {package: "@e2e-dev/web", options: {app: {url: "http://localhost:3000"}}}}`.

Writing and running tests through the CLI does not require an MCP connection.

## Data

- The e2e CLI sends anonymous usage telemetry (commands, engines, versions,
  failure codes; never test content, app content, or credentials) to a
  PostHog project run by the e2e maintainers. Turn it off with
  `E2E_TELEMETRY_DISABLED=1` or `DO_NOT_TRACK=1`, or
  [save your opt-out with the CLI](https://e2e.com/docs/telemetry#opt-out).
- The [feedback command](https://e2e.com/docs/reference/cli#e2e-feedback)
  sends a report to the same project. The skill shows the report first and
  sends it only when you agree.
- Agent steps send the redacted screen to the model provider you configure.
  See [Security](https://e2e.com/docs/reference/security) for what
  is redacted.

## Maintain the package

For Anthropic's directory, submit `e2e-inc/e2e` with plugin path
`plugins/e2e`. The repository root is the marketplace. Validate from the
repo root with `claude plugin validate --profile directory --strict plugins/e2e`.
The directory also runs a separate policy review and security scan.

Edit skill Markdown in the monorepo's `skills/` directory, then run
`pnpm plugins:sync`. Commit the generated copies with the source changes.
`pnpm plugins:check`, also part of `pnpm check` and CI, catches drift.

For each plugin release, bump `version` in `.codex-plugin/plugin.json` and
run `pnpm plugins:sync` at the repo root. Claude Code keeps the cached copy
until the plugin version changes.

To update the pinned CLI, wait for npm publication, then run
`npm install --package-lock-only --save-exact e2e@<version>` here before
releasing the plugin. Commit `package.json`, `package-lock.json` and the
generated manifests and launchers together.

The Codex manifest owns the plugin's metadata. The sync command generates
the Claude and Cursor manifests from it, the root `plugin.json` that
GitHub Copilot reads (the [Agent Plugins](https://agent-plugins.org)
format), and `.devin-plugin/plugin.json`, the card and MCP server Devin's
[marketplace](https://github.com/CognitionAI/devin-marketplace) reads, and
copies the root license. It also generates `mcp.json`, pinned to the runner
version, which Copilot finds by convention and the Codex and Cursor
manifests name; a root `plugin.json` cannot name MCP servers, so Copilot loses
the server without `mcp.json`. The skill copies leave out `metadata.openclaw`, which ClawHub
reads from `skills/`: the Agent Skills spec takes string metadata values only. Skill UI metadata in
`skills/*/agents/openai.yaml` and the plugin's assets are maintained here.
Keep every referenced file inside this plugin directory so cached installs
work without the rest of the monorepo. The repo's development `.mcp.json`
is outside this package.

The initial Codex manifest, icons, and skill UI metadata came from
[e2e-inc/plugins at 9954005](https://github.com/e2e-inc/plugins/tree/9954005c9688bb1928bdaad20cb8098160406931/plugins/e2e).
The shared skill content follows this monorepo's current sources.
Docs: <https://e2e.com/docs>.
