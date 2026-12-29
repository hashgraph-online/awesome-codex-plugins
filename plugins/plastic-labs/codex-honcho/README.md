# codex-honcho

[![codex-honcho](./assets/honcho_codex.png)](https://honcho.dev)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![npm](https://img.shields.io/npm/v/@honcho-ai/codex-honcho?color=blue)](https://www.npmjs.com/package/@honcho-ai/codex-honcho)
[![Honcho](https://img.shields.io/badge/Honcho-Memory%20API-blue)](https://honcho.dev)

**Persistent memory for [OpenAI Codex](https://developers.openai.com/codex), powered by [Honcho](https://honcho.dev) from Plastic Labs.**

Codex lifecycle hooks save conversations and restore context. A local MCP server lets Codex search that memory. Use one workspace across projects or give a directory its own workspace, peers, server and session strategy. The CLI, hooks, imports and MCP tools resolve the same settings.

## Install

Use Node.js 22 and npm with Codex. To install the published release, run

```bash
npm install -g @honcho-ai/codex-honcho
codex-honcho install
```

### Install from source

To try changes before they reach npm, run these commands in your checkout. They work in PowerShell and Unix shells.

```bash
npm ci
npm run build
node dist/codex-honcho.mjs install
node dist/codex-honcho.mjs status
```

On macOS and Linux, `./install.sh` combines the first three steps. The installer stages a standalone Node bundle under `~/.codex/honcho` and registers the hooks, local MCP server and memory skill even if you still need a key. Restart Codex and review the hooks with `/hooks` in the Codex CLI. Repeat the installation after updating the checkout.

The examples below use `codex-honcho` for the CLI. From a checkout substitute `node dist/codex-honcho.mjs`. You can also run the installed copy directly with `node ~/.codex/honcho/codex-honcho.mjs`.

### Connect to Honcho

Run `codex-honcho status` from your project to see which server, identity, credential and local settings apply. If you already have a working key, no setup is needed.

For Honcho Cloud, sign Codex in with your browser. `install` offers to do this when it finds no credential.

```bash
codex-honcho login
```

It prints a link and a code to approve at app.honcho.dev, and saves the sign-in in `hosts.codex.oauth`, where the hooks refresh it. The honcho CLI's own browser sign-in does not sign in Codex. When a sign-in expires, Codex shows a notice once and memory pauses until you run `codex-honcho login` again. `codex-honcho logout` removes it.

To use a key instead, get one from [app.honcho.dev](https://app.honcho.dev). Sign-in is for Honcho Cloud only, so a self-hosted server always uses a key. For self-hosting, configure your API origin first. A server change clears the saved Codex key and dashboard link. For example, to use a local instance, run the following command once.

```bash
codex-honcho set baseUrl http://localhost:8000 --yes
```

Pipe a single key from your password manager to `codex-honcho setup` on standard input. For example, with a temporary shell variable in Bash, use the following commands.

```bash
read -rsp "Honcho API key: " key
printf '%s' "$key" | codex-honcho setup
unset key
codex-honcho status
```

Setup writes only the global Codex block. It refuses a project-specific server or key. You can also set `HONCHO_API_KEY` in the environment of the Codex process. Never paste keys into chat, command arguments or tracked files.

## Configuration

The global file is `~/.honcho/config.json`. Use `HONCHO_CONFIG_DIR` to relocate that directory or `HONCHO_CONFIG_PATH` to select a file. The latter takes precedence. This example uses a self-hosted instance with a key supplied through the environment.

```json
{
  "hosts": {
    "codex": {
      "schemaVersion": 2,
      "baseUrl": "http://localhost:8000",
      "dashboardUrl": "http://localhost:3000/#/messages?ws={workspace}&session={session}",
      "workspace": "engineering",
      "peerName": "alice",
      "aiPeer": "codex",
      "sessionStrategy": "per-repo",
      "enabled": true,
      "saveMessages": true,
      "injectPerPrompt": false,
      "reasoningLevel": "low"
    }
  }
}
```

Older files can keep root-level defaults, `globalOverride`, `endpoint.baseUrl` and `endpoint.environment`. The Codex host block takes precedence. An explicit global edit migrates the resolved file settings into `hosts.codex` with `schemaVersion: 2`. After migration, that block owns Codex credentials, identity and server settings. Other hosts and root fields stay untouched. Existing Codex OAuth grants apply only to Honcho Cloud and refresh through Honcho's shared runtime.

### Repo-local configuration

Put a `.honcho/config.json` at the root of a project and add `.honcho/` to the repository's `.gitignore`. A committed file would apply to everyone who clones the repository, and it can name a server and hold that server's key. The nearest file wins, including in nested directories. The search stops below your home directory and skips a file owned by another user. Either flat fields or a `hosts.codex` block work. For a project that only needs its own workspace, use this file.

```json
{ "workspace": "payments" }
```

Settings resolve from environment variables, then the nearest project file, then global configuration, then defaults. `HONCHO_WORKSPACE`, `HONCHO_PEER_NAME`, `HONCHO_AI_PEER` and `HONCHO_BASE_URL` override their corresponding fields. File changes take effect on the next hook or MCP call. Restart Codex after changing its environment or installation.

- **Credentials** stay with their server. On the global server, `HONCHO_API_KEY` wins, followed by a matching project key and the global credential (the Codex sign-in, then `hosts.codex.apiKey`). A different project server requires its own `apiKey`, except when a Codex cloud grant applies to a cloud project. If the environment selects a different server from the project's, its explicit server key is ignored.
- **Dashboard links** use the cloud app for cloud sessions. Self-hosted servers only link when `dashboardUrl` is set. Use an HTTP(S) URL with optional `{workspace}` and `{session}` placeholders. Values are URL-encoded. A project may set a dashboard only for its own distinct server.
- **Privacy** controls apply to the whole project. Set `enabled` to false to disable memory access, or `saveMessages` to false to keep automatic capture and imports off while allowing recall. A project file can only turn these off: when the global config turns one off, a project cannot turn it back on. Disabled intervals only advance the local transcript position so later turns cannot replay them. Invalid JSON or an invalid API origin pauses memory in that project.
- **Trust** matters. A project supplying its own server and key can receive your chat messages. Session start and `codex-honcho status` name the server whenever a project file sends memory somewhere other than your global server, and warn when git tracks the file. Review project settings before working in an unfamiliar checkout. Keep credential-bearing files user-readable only. The plugin never edits project files.

### Session strategies

| Strategy | Session name |
| --- | --- |
| `per-directory` (default) | Directory name, anchored to the project root under a local config |
| `per-repo` | Nearest Git root within the project, falling back to the directory anchor |
| `git-branch` | Directory name and current branch, with a short SHA for detached HEAD |
| `chat-instance` | Directory name and complete Codex thread ID to distinguish chats started close together |

Names are lowercased and unsupported characters become hyphens. A project may pin a shared session with `sessionName` or enable `splitSubmodules` to anchor nested Git repositories separately. A project with neither a pin nor a strategy inherits the global strategy. Outside project overlays, a legacy `sessions[cwd]` mapping takes precedence.

On first use, a chat joins only the repository and machine scopes missing from its destination. This avoids requesting repeated history backfills. Linked worktrees share a repository scope while `per-repo` names each worktree separately. After a change of directory, session pin or strategy, writeback checks the new session before sending its first message. The machine scope uses the first part of the hostname.

## Commands

| Command | Effect |
| --- | --- |
| `codex-honcho install` | Register the local server, hooks and skill. Replaces a hosted `mcp.honcho.dev` entry from an earlier install or `honcho-cli install` |
| `codex-honcho install --no-mcp` | Register the hooks and skill only, leaving `config.toml`'s MCP servers alone |
| `codex-honcho install --no-login` | Install without offering to sign in |
| `codex-honcho login` | Sign Codex in to Honcho Cloud with a device code |
| `codex-honcho logout` | Remove Codex's sign-in |
| `codex-honcho status` | Show installation details, the credential in use, routing, scopes, and a dashboard link when available |
| `codex-honcho config` | Print effective settings and overrides as JSON without credentials |
| `codex-honcho setup` | Read a global Codex API key from stdin |
| `codex-honcho set FIELD VALUE` | Update a global setting. Use `--yes` for `baseUrl` or `workspace` |
| `codex-honcho import` | Preview historical transcripts and destinations |
| `codex-honcho remove` | Remove the registered components and staged copy |

The editable fields are `peerName`, `aiPeer`, `workspace`, `baseUrl` and `sessionStrategy`. A local or environment override blocks edits to that field. When `CODEX_THREAD_ID` is available, status includes the thread's pending count and can resolve a chat-specific link. Otherwise a chat-specific cloud link opens the workspace.

### Import past conversations

```bash
codex-honcho import --days 30
codex-honcho import --days 30 --yes
```

The importer scans `sessions` and `archived_sessions` in the Codex home for files modified in the last 30 days by default. It uses the working directory in each rollout, resolves that project's current settings, and preserves message timestamps. Review the preview before uploading. `--workspace NAME` changes the workspace on each project's own server. `--dry-run` forces preview even with `--yes`.

Live chats, disabled projects, unavailable credentials, missing directories and unidentifiable transcripts are skipped. A failed upload leaves the remaining messages queued. Rerun the same command to resume. A change to the import destination creates a separate record.

## MCP Tools

Codex uses the local MCP server for these Honcho tools.

| Tool                  | Description                                          |
| --------------------- | --------------------------------------------------- |
| `search`              | Semantic search across your session messages        |
| `chat`                | Ask Honcho a natural-language question about you     |
| `get_peer_context`    | Fetch the current model of you (representation + peer card) |
| `get_representation`  | Lightweight representation string                   |
| `create_conclusions`  | Save durable insights to memory                      |
| `list_conclusions`    | List saved conclusions                              |
| `query_conclusions`   | Semantic search across derived conclusions          |
| `delete_conclusion`   | Remove a conclusion by ID                           |
| `get_config` | Inspect the active settings and session link |
| `set_config` | Edit a global Codex field, with `confirm: true` required for server or workspace changes |

Use the optional `scope` argument on `chat` or `get_representation` to limit recall to one or more names from `get_config`. The MCP server stays in its launch directory. Open a new Codex project to switch its root.

## How it works

- `SessionStart` loads a short memory snapshot. Startup, resume, clear, compaction and fork are supported. `UserPromptSubmit` can reuse cached context when `injectPerPrompt` is enabled.
- Messages from a Codex sub-agent's rollout carry `subagent: true` and `parent_session_id` in their metadata, on the same peers. A forked sub-agent's copy of its parent's history is not saved again. Codex does not run hooks in a sub-agent's thread, so these reach Honcho through `import`.
- Requests send `X-Honcho-Host`, `X-Honcho-Plugin` and `X-Honcho-Agent-Model` headers with the Codex version, plugin version and model.
- `Stop`, `PreCompact` and `SessionEnd` capture new conversation turns and flush pending messages inline. Honcho failures leave unsent entries queued for retry.
- A single position per live transcript prevents replay across destination changes. Queue, context and membership records are isolated by API origin, workspace, peers, session and thread. If a hook omits the thread ID, the path of the project config keeps same-named projects separate. The local outbox retains message text under `~/.honcho/codex/queue`. Protect it like your transcripts.
- On upgrade, existing cursor counts are reused. Old queues lack a verifiable destination and remain on disk without automatic forwarding. Drain any pending messages with the previous version before switching when possible.

The installer stages the bundle under `~/.codex/honcho/`, merges hook registrations into `hooks.json`, enables the hooks feature and registers a local stdio server in `config.toml`. The skill lives under `skills/honcho-memory/`. Set `CODEX_HOME` to change this root. Removal leaves Honcho data, credentials and the shared hooks feature flag intact.

## Development

```bash
npm ci
npm run typecheck
npm test
npm run build
npm pack --dry-run
```

The tests use [Bun](https://bun.sh). They exercise hooks and the stdio server against a loopback Honcho fixture. For source development, `bun run bin/codex-honcho.ts status` runs directly in the checkout. For a portable build, run `npm pack` after building. Install the resulting archive with `npm install -g ./honcho-ai-codex-honcho-0.1.1.tgz` (adjust the version to match the filename) and run `codex-honcho install`.

### Releases

The npm publishing job is restricted to the upstream repository. Upstream maintainers cut releases from the `Release` workflow, which takes the version as a dispatch input:

```bash
gh workflow run release.yml -f version=0.2.0
```

The workflow runs the typecheck and tests, stamps the version into `package.json`, and stages it on npm through trusted publishing. No npm token is stored anywhere, and nothing in the repo needs a version bump. A staged version is not installable until a maintainer approves it with 2FA:

1. Wait for npm's malware scan to finish, then approve the staged version in the package's Staged Packages tab on npmjs.com, or run `npm stage list` and `npm stage approve <id>`.
2. Publish the draft GitHub Release `v0.2.0` that the workflow created. This creates the tag on the commit that was staged.

If the stage is rejected, delete the draft release. Prerelease versions (`0.2.0-rc.1`) stage under the `next` dist-tag. Re-dispatching a version that is already on npm only fills in a missing draft release. Release notes come from the version's section in `CHANGELOG.md`.

## License

MIT — see [LICENSE](LICENSE)

## Links

- **Honcho**: [honcho.dev](https://honcho.dev) — the memory API
- **Documentation**: [docs.honcho.dev](https://docs.honcho.dev)
- **Discord**: [Join the community](https://discord.gg/plasticlabs)
- **X**: [@honchodotdev](https://x.com/honchodotdev)
- **Plastic Labs**: [plasticlabs.ai](https://plasticlabs.ai)
