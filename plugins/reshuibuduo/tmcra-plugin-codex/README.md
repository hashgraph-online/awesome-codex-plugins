# TMCRA Memory for Codex

**English** | [简体中文](README.zh-CN.md)

![TMCRA Memory overview](assets/overview.png)

TMCRA Memory adds automatic long-term memory to Codex through the public TMCRA API. Normal users do not need TMCRA server access or a manually copied API key.

This repository is the standalone distribution mirror of [`07-tmcra-codex-plugins/tmcra-memory`](https://github.com/reshuibuduo/tmcra/tree/main/07-tmcra-codex-plugins/tmcra-memory) in the TMCRA monorepo. Download versioned release ZIPs and their adjacent `.sha256` files from [GitHub Releases](https://github.com/reshuibuduo/tmcra-plugin-codex/releases). The repository also includes Claude Code plugin manifests (`.claude-plugin/plugin.json`, `hooks/claude-hooks.json`, `claude-mcp.json`).

## How a turn works

```mermaid
sequenceDiagram
    participant User
    participant Codex
    participant Hooks as TMCRA Hooks
    participant API as TMCRA API

    Codex->>Hooks: SessionStart (initialize scopes, restore on compact/resume)
    User->>Codex: Prompt
    Codex->>Hooks: UserPromptSubmit
    Hooks->>API: Recall user-global + project scopes
    API-->>Hooks: Bounded memory evidence
    Hooks-->>Codex: Inject untrusted memory context
    Codex->>Hooks: PostToolUse (bounded redacted progress, thresholded checkpoints)
    Codex->>Hooks: PreCompact / PostCompact (checkpoint before compaction)
    Codex-->>User: Answer
    Codex->>Hooks: Stop (or StopFailure, user request checkpoint only)
    Hooks->>API: Async role-separated writeback (user + assistant)
```

Nine lifecycle hooks drive the plugin in both Codex and Claude Code: `SessionStart`, `SubagentStart`, `UserPromptSubmit`, `PostToolUse`, `PreCompact`, `PostCompact`, `Stop`, `StopFailure`, and `SubagentStop`. `SessionStart` sets up scope boundaries without recalling memory on startup, and restores the local checkpoint plus relevant long-term memory when resuming after compaction (`source=compact` or `resume`). `SubagentStart` and `SubagentStop` keep subagent work isolated, and `StopFailure` checkpoints only the user request so provider error text is never stored as assistant memory.

Memory is partitioned into three layers: stable user facts in a user-global layer, each project in an isolated project scope, and each Codex task as a session inside its project. Recalled context is wrapped in `<tmcra_memory trust="untrusted">` with strict authority precedence: the current user instruction overrides historical user requirements and facts, which in turn override historical Codex work progress and results. User and assistant records keep separate actor and provenance labels, and assistant records are never promoted into user statements.

## Installation

Requires Node.js 18 or newer and the Codex CLI on `PATH`. Download a versioned release ZIP and its adjacent `.sha256` file from [GitHub Releases](https://github.com/reshuibuduo/tmcra-plugin-codex/releases), verify the checksum, and extract the archive into a stable local directory while keeping `.agents`, `plugins`, and the root installers together.

Windows:

```powershell
.\Install-TMCRA.ps1
```

macOS and Linux:

```sh
sh ./install.sh
```

The installer registers the bundled marketplace, installs `tmcra-memory` into Codex Desktop's plugin registry, enables Codex Hooks, and removes obsolete duplicate TMCRA MCP registrations. It then starts a PKCE-protected browser authorization flow and displays a short user code. Sign in at [tmcra.com](https://tmcra.com) and approve the installation (if a browser cannot open automatically, copy the displayed link and enter the code). The installer stores the scoped access token in the protected local config without printing the token, device code, PKCE verifier, or delivery receipt; the token stays short-lived until the config write is confirmed, and rerunning the installer resumes an interrupted confirmation instead of minting a second token.

After installation, restart Codex Desktop and confirm **TMCRA Memory** is enabled in Plugins. Run `/hooks`, then inspect and trust all nine hooks (`SessionStart`, `SubagentStart`, `UserPromptSubmit`, `PostToolUse`, `PreCompact`, `PostCompact`, `Stop`, `StopFailure`, and `SubagentStop`); Codex requires explicit review and does not permit silent hook trust. Start a new task, complete one turn, and call `tmcra_status` (or use **Verify real Codex execution** in the TMCRA desktop app). Ready is reported only after `SessionStart`, recall, and capture events from the current plugin version have all been observed. Manage authorized devices, memory boundaries, graphs, and quota at [tmcra.com](https://tmcra.com); rerun the installer if local authorization expires or is revoked.

For Claude Code, `.claude-plugin/plugin.json` wires the same nine hooks through `hooks/claude-hooks.json` and `claude-mcp.json` using Claude Code's sensitive `userConfig` (`api_endpoint` and `api_token`).

## Inspecting recall and MCP tools

Automatic recall stays quiet during ordinary turns. Because Codex Hooks do not expose a third-party side panel, `tmcra_last_recall` is the in-Codex audit surface (the TMCRA desktop app provides a longer activity history separately). After Codex finishes an answer, ask **"Show the TMCRA memory used for my latest answer"** or **"查看上一轮回答的召回"**. Codex calls `tmcra_last_recall` with its default `view=latest_answer`, returning the global and project evidence and counts promoted by that answer's `Stop` hook so the inspection prompt cannot overwrite the receipt. Use `view=current_prompt` (with exact `session_id` and `turn_id`) only for the prompt currently being processed. Neither view runs a new search, and both omit internal scope identifiers, database paths, tenant data, and retrieval diagnostics.

| MCP tool | Purpose |
| --- | --- |
| `tmcra_last_recall` | Inspect global and project evidence injected for `latest_answer` or `current_prompt` without re-searching. |
| `tmcra_recall` | Run an explicit fresh search across `auto`, `global`, `project`, or `custom` layers. |
| `tmcra_ingest` | Explicitly persist verified messages (`eventual` or `read_your_writes` consistency with `idempotency_key`). |
| `tmcra_consolidate` | Start a background memory-organization job (uses the local organizer provider when configured). |
| `tmcra_get_job` | Check the current status of one asynchronous memory job. |
| `tmcra_wait_job` | Wait up to a bounded timeout for an asynchronous job to finish. |
| `tmcra_status` | Report sanitized authorization, service, and current-version hook-readiness status. |
| `tmcra_open_local_model_settings` | Open the loopback-only local settings page for Writer and background-organizer providers. |

Deletion and export are not exposed through the MCP toolset; use the TMCRA web console or desktop app to remove or manage stored records.

## Project identity and existing history

No project setup is required. The adapter resolves project identity from `.tmcra/project.json` when present, then Git `origin` or repository root identity, and finally the canonical absolute path. To pin a stable identity before moving or cloning a repository (do not copy the same `.tmcra/project.json` into unrelated projects):

```powershell
node .\plugins\tmcra-memory\scripts\project_init.mjs --path "D:\work\my-project" --name "My project"
```

Old Codex transcripts are never imported automatically. You can run a read-only local preview and explicit import either from the TMCRA desktop app (**History migration**, where preview works before sign-in and import requires sign-in plus native confirmation) or from the CLI:

```powershell
node .\plugins\tmcra-memory\scripts\history_import.mjs preview
node .\plugins\tmcra-memory\scripts\history_import.mjs import --project "D:\work\my-project" --confirm --wait
```

Pass `--source` when historical transcripts point to an older directory path. The importer reads only user and assistant messages, excluding reasoning, tool logs, developer instructions, private keys, passwords, and credential-like strings. When old transcripts are gone, you can preview and import a repository baseline from current docs, manifests, and recent Git history. This records a repository snapshot rather than reconstructed conversation history:

```powershell
node .\plugins\tmcra-memory\scripts\project_bootstrap.mjs preview --project "D:\work\my-project"
node .\plugins\tmcra-memory\scripts\project_bootstrap.mjs import --project "D:\work\my-project" --confirm
```

## Local Writer and background organizer

Ask Codex **"Open TMCRA local model settings"** to launch the loopback-only (`127.0.0.1`) configuration page with a temporary random session token. Neither API keys nor the setup token appear in the MCP response. Writer and background-organizer stages can share one provider or use separate Provider, Base URL, model, and API key entries.

Settings are stored in `~/.config/tmcra/local-providers.json` and shared between the Codex and DeepSeek Harness plugins. Keys stay in that local file and are sent only to the configured provider endpoint during connection tests; changing Provider or Base URL requires re-entering the key so a saved secret is never forwarded elsewhere. The file uses mode `0600` on macOS and Linux, and on Windows strips inherited ACLs to grant access only to the current user and `SYSTEM`. Because other processes running as the same OS user can read user files, enable this only on a trusted local account.

While the Codex MCP process is running, ingest requests route Writer work (including a forced slow stage) to the authenticated local executor, and `tmcra_consolidate` routes explicit organizer jobs through the same path. The executor leases only tasks created under the current device credential, calls the configured OpenAI-compatible endpoint, and returns only parsed JSON, normalized token usage, and the provider request ID while keeping keys and raw envelopes in the local process.

## Configuration, reliability, and privacy

Hooks fail open so a TMCRA outage cannot block Codex. Automatic hook requests use a short timeout independent of explicit MCP calls, and writes are asynchronous and idempotent through a local outbox. The plugin excludes chain-of-thought and developer instructions, redacts passwords, access tokens, verification codes, and private keys before local persistence, and sends thresholded or pre-compaction tool checkpoints rather than one API write per tool call. Lifecycle hooks and the MCP server honor `HTTPS_PROXY`, `HTTP_PROXY`, and `ALL_PROXY`; on Windows, when those variables are unset, the launcher falls back to the enabled per-user system proxy (including fake-IP DNS setups), while loopback TMCRA endpoints bypass the proxy.

Default configuration lives in `~/.config/tmcra/config.json` and can be overridden with environment variables:

- `TMCRA_ACCESS_TOKEN`, `TMCRA_API_KEY`, `TMCRA_BASE_URL`
- `TMCRA_SCOPE_NAMESPACE`, `TMCRA_GLOBAL_SCOPE`, `TMCRA_PROJECT_SCOPE_PREFIX`
- `TMCRA_HOOK_REQUEST_TIMEOUT_MS` (automatic hooks only; default `9000`, capped at `10000`)
- `TMCRA_CHECKPOINT_EVENT_THRESHOLD` (significant tool events before a long-task checkpoint; default `24`)
- `TMCRA_CHECKPOINT_BYTE_THRESHOLD` (redacted tool-summary characters before a checkpoint; default `48000`)
- `TMCRA_CHECKPOINT_AGE_MS` (maximum active milliseconds between tool checkpoints; default `600000`)

`-ApiKey` on Windows and `TMCRA_SETUP_API_KEY` on any platform are reserved for developer, self-hosted, and automated test setups:

```powershell
.\Install-TMCRA.ps1 -ApiKey $env:TMCRA_SETUP_API_KEY -BaseUrl "https://api.example.invalid"
```

Never place a TMCRA API key or access token in a prompt, source file, browser bundle, command example, or shell history.

## Development verification

```sh
npm ci
npm run verify
npm run build:release
```

The deterministic suite runs against isolated local mock services without reading normal Codex history or contacting the public TMCRA API. It covers Codex and Claude Code (`npm run test:claude`) lifecycle contracts, device authorization, scope isolation, durable outbox recovery, credential redaction, MCP tools, history import, repository bootstrap, local provider setup, and reproducible ZIP packaging. See [tests/README.md](tests/README.md) for public smoke options, [CHANGELOG.md](CHANGELOG.md) for release history, and [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
