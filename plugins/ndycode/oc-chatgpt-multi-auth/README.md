# oc-codex-multi-auth

[![npm version](https://img.shields.io/npm/v/oc-codex-multi-auth.svg)](https://www.npmjs.com/package/oc-codex-multi-auth)
[![npm downloads](https://img.shields.io/npm/dw/oc-codex-multi-auth.svg)](https://www.npmjs.com/package/oc-codex-multi-auth)
[![CI](https://github.com/ndycode/oc-codex-multi-auth/actions/workflows/ci.yml/badge.svg)](https://github.com/ndycode/oc-codex-multi-auth/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/npm/l/oc-codex-multi-auth.svg)](LICENSE)

<img width="1227" height="702" alt="oc-codex-multi-auth OpenAI accounts picker in OpenCode — add accounts, check quotas, and per-account health" src="https://github.com/user-attachments/assets/b796eb2f-282e-468a-ba6a-acadf09d731b" />

`oc-codex-multi-auth` is an OpenCode plugin that runs Codex-style GPT models on your ChatGPT Plus/Pro subscription over OAuth. It keeps a named pool of ChatGPT accounts on your machine, rotates across them per request with health- and quota-aware selection, shows quota in the TUI prompt line, and ships a 25-tool `codex-*` command kit plus a standalone CLI. Account state stays local under `~/.opencode`.

Use it when one ChatGPT account is not enough: you hit rate limits or quota windows, you split work across accounts and projects, or you run unattended agents that need JSON diagnostics and safe repair commands instead of one opaque auth file.

Using the official Codex CLI rather than OpenCode? The sibling project [`codex-multi-auth`](https://github.com/ndycode/codex-multi-auth) manages the same kind of account pool for `codex` itself.

## What it does

- **Account pool** — OAuth login for multiple ChatGPT accounts, stored locally under `~/.opencode`, with a shared global pool by default; set `CODEX_AUTH_PER_PROJECT_ACCOUNTS=1` to opt into per-project pools under `projects/<project-key>/`.
- **Rotation** — health-scored hybrid selection picks the best enabled account per request, with cooldowns, automatic token refresh, and failover on rate limits.
- **Model catalog** — 15 base models covering 84 variants: GPT-6.1 Sol/Terra, GPT-6 Astra/Sol/Luna, the GPT-5.6 tiers, GPT-5.5, and more, routed through the stateless Codex contract (`store: false` + `reasoning.encrypted_content`).
- **Quota in the prompt** — the TUI prompt line shows remaining quota for the serving account, the whole pool, or banked reset credits, with rotating screens.
- **`codex-*` tools** — 25 in-session tools for switching, labeling, tagging, limits, diagnostics, and repair.
- **Standalone CLI** — the same package runs `status`, `list`, `limits`, `doctor`, and friends directly — no agent, no token cost.
- **OpenCode V2** — OpenCode 2.0.16+ loads the plugin through a V2 adapter that shares the account pool and request pipeline.
- **Keychain option** — `CODEX_KEYCHAIN=1` stores the pool in macOS Keychain, Windows Credential Manager, or Linux libsecret.

## Install

Requires Node.js `>=22.19` and [OpenCode](https://opencode.ai).

```bash
npx -y oc-codex-multi-auth@latest
```


With no flag, the installer only registers the plugin: it adds the plugin entry to `~/.config/opencode/opencode.json`, enables the TUI quota plugin in `~/.config/opencode/tui.json`, and refreshes the cached package. Your existing `provider.openai` model config is left alone. Add a flag to also install a model catalog:

This README and the docs write the OpenCode config directory as `~/.config/opencode`. If `XDG_CONFIG_HOME` is set to an absolute path, OpenCode reads `$XDG_CONFIG_HOME/opencode` instead, and the installer writes there. Files that an earlier version wrote to `~/.config/opencode` are not moved or deleted; see [Upgrade](docs/upgrade.md#update) if you installed before with that variable set.

| Flag | Effect |
| --- | --- |
| (none) / `--plugin-only` | Register the plugin entries only |
| `--modern` | Also install the compact catalog: 15 base models with 84 variants |
| `--full` | Also install the compact bases plus 84 explicit selector IDs (`openai/gpt-5.5-medium`) |
| `--legacy` | Install the explicit-only catalog (84 entries) |
| `--v2` | Register for OpenCode V2 instead (plugin only; see below) |
| `--dry-run` | Show what would change without writing |
| `--no-cache-clear` | Skip clearing the OpenCode plugin cache |
| `--version` | Print the installed version |

Both `opencode.json` and `opencode.jsonc` are supported, comments and trailing commas included. Changed files are backed up first, and the installer refuses to overwrite a config it cannot parse.

To update later without touching either config file:

```bash
npx -y oc-codex-multi-auth@latest update
```

Removal is manual — see [Uninstall / disable](docs/getting-started.md#uninstall--disable).

## Quick start (5 minutes)

```bash
# 1. Sign in a ChatGPT account (browser OAuth, loopback callback on localhost:1455)
opencode auth login            # choose OpenAI, then a Codex OAuth method

# 2. Repeat login per account, then inspect the pool
oc-codex-multi-auth status
oc-codex-multi-auth limits

# 3. Diagnose anything off
oc-codex-multi-auth doctor

# 4. Run a first prompt (catalog installs only)
opencode run "Explain this repository" --model=openai/gpt-5.5 --variant=medium
```

Headless or remote shell? Four OAuth methods are available (browser, open URL manually, device code, manual URL paste) — see [Getting Started](docs/getting-started.md).

## OpenCode V2

OpenCode V2 loads the plugin through its `setup` hook; the account pool, OAuth login, and request pipeline are shared with the V1 adapter.

The V2 plugin service does not open a browser. Interactive `opencode auth login` opens the authorization URL; in the TUI, press `o` or open the displayed URL yourself. If the client and service run on different machines, forward the service's callback port 1455 or choose **Device Code** or **Manual URL Paste** before starting login. See [remote login](docs/getting-started.md#remote-or-headless-login).

```bash
npx -y oc-codex-multi-auth@latest --v2
opencode service restart
opencode auth login   # OpenAI -> Codex OAuth (Add account — ChatGPT Plus/Pro)
```

`--v2` writes only a `plugins` entry and no model catalog. It refuses to run when `opencode.jsonc` exists or when `opencode.json` still has V1 `plugin` registrations. If `opencode.jsonc` exists, edit its `plugins` list manually instead of rerunning. Otherwise move/remove the V1 registrations yourself, then rerun the installer. In V2, tool names normalize to `codex_list`, `codex_switch`, and so on; `/codex-accounts` and the **Codex accounts** palette command list the pool, and **Codex quota details** shows quota. See [Troubleshooting](docs/troubleshooting.md) for V2-specific issues.

Use `/codex-switch` or **Switch Codex account** in the V2 TUI to open the account picker. To select directly, use `/codex-switch 2` with the 1-based number shown by `/codex-accounts`. Both run without a model call. The selection applies to the plugin's account pool; it does not pin a session or override rotation and model-pool rules.

### Subscription image generation

On OpenCode 2.2.7+ hosts with the native `@opencode/ai/providers/openai/images` driver,
select a **Codex OAuth** connection under OpenAI. When `generate_image` is called
without a model, the plugin selects `openai/gpt-image-2` and routes generation and
edits to Codex's subscription endpoint. An explicit image model choice is
preserved. Images use the host's selected OpenAI account and its token refresh;
they do not rotate through the chat account pool.

`gpt-image-2` is the built-in subscription model. Additional subscription models
must be listed in the selected connection's model inventory. API-key connections retain the standard
image API route and separate API billing. The newer **Sign in with ChatGPT**
token-sharing flow is separate and currently excludes image generation.

Image requests retain the native provider (including JSON image edits), not
the plugin's language-model bridge. A subscription image request should use
`https://chatgpt.com/backend-api/codex`, not `https://api.openai.com/v1`.
Account and workspace permissions still apply; a rejection is not retried with
another account or billing route.

References: [Codex image generation](https://developers.openai.com/codex/image-generation),
[token-sharing limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

## Command map

Two surfaces: **25 `codex-*` tools** inside an OpenCode session, and a standalone CLI for everything else. The full argument reference is in [docs/tools-and-cli.md](docs/tools-and-cli.md).

| Group | Tools | Purpose |
| --- | --- | --- |
| Setup | `codex-setup`, `codex-help`, `codex-next` | guided first-run checklist, help by topic, suggested next action |
| Accounts | `codex-status`, `codex-list`, `codex-switch`, `codex-enable`, `codex-remove` | inspect the pool, pin or switch the active account, re-enable or drop entries |
| Identity | `codex-label`, `codex-tag`, `codex-note` | name accounts, group them with tags, attach private notes |
| Quota | `codex-limits`, `codex-warm`, `codex-reset` | per-account and pool quota, open usage windows, banked reset credits |
| Health | `codex-health`, `codex-doctor`, `codex-diag`, `codex-dashboard`, `codex-metrics`, `codex-refresh` | health view, diagnostics plus safe repairs, redacted snapshots, counters |
| Routing | `codex-pool` | pin models to preferred accounts |
| Backup | `codex-export` / `codex-import`, `codex-diff`, `codex-keychain` | export/restore storage (import previews with `dryRun=true`), compare snapshots, manage the credential backend |

Everyday standalone commands:

```bash
oc-codex-multi-auth status      # pool summary + storagePath
oc-codex-multi-auth list        # accounts, --tag <name> to filter
oc-codex-multi-auth limits      # 5h/weekly usage; --sort account|usage|reset --asc|--desc --refresh
oc-codex-multi-auth warm        # open every enabled account's usage window
oc-codex-multi-auth doctor      # diagnostics; --deep, --fix
oc-codex-multi-auth diag        # alias for doctor --deep
oc-codex-multi-auth health      # local token/account health
oc-codex-multi-auth dashboard   # dashboard guidance
```

These accept `--json` and `--config-path <file>` (`install`/`update` reject `--config-path`); `status`/`list`/`limits` redact identifiers unless `--include-sensitive` is passed. Via npx: `npx -y oc-codex-multi-auth@latest status --json`.

## Rotation, in one paragraph

Each request picks the healthiest enabled account (`rotationStrategy`, default `hybrid`): health scores drop on failures and rate limits, cooldowns keep a burned account out of the running, tokens refresh as needed, and failover walks the pool within a bounded retry budget. Logging into the same account again updates its entry rather than duplicating it. The shared global pool is the default. Set `CODEX_AUTH_PER_PROJECT_ACCOUNTS=1` to opt into per-project pools; the plugin then walks up from the working directory looking for a project marker (`.git`, `package.json`, `.opencode`, and friends), stopping at your home directory. Without that opt-in, it uses `~/.opencode/oc-codex-multi-auth-accounts.json`.

Accounts whose plan quota is used up are left alone until it resets, even when they hold Codex credits. Set `spendCredits: true` to spend those credits once no account has plan quota left; a toast names the account and its remaining balance. See [Spending Codex credits](docs/configuration.md#spending-codex-credits).

## Models

`--modern` and `--full` install **15 base models** covering **84 variants** (selectable via `--variant`); `--legacy` installs the 84 as explicit IDs.

Unknown backend-style model IDs are sent unchanged after removing the provider prefix. The backend may reject an unavailable ID, and configured fallback policies can still apply. Known model aliases and their effort suffixes continue to resolve through the model map.

| Base | Notes |
| --- | --- |
| `gpt-6.1-sol` | current workhorse and catalog default |
| `gpt-6.1-terra` | distinct model with low, medium, high, xhigh, max, and ultra efforts; default low |
| `gpt-6.3-astra` | GPT-6.3 frontier model; same efforts as 6.2 Astra plus `persistent`. Not yet served to ChatGPT accounts, so requests fall back to `gpt-6.2-astra` until OpenAI enables it. A `persistent` request does not fall back; it returns the unsupported-model error |
| `gpt-6.2-astra` | GPT-6.2 frontier model; low through max plus the client-side ultra tier |
| `gpt-6.2-sol` | GPT-6.2 everyday-work model; low through max plus the client-side ultra tier |
| `gpt-6-astra` | frontier model |
| `gpt-6-sol` | workhorse coding model |
| `gpt-6-luna` | fast, affordable |
| `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna` | GPT-5.6 tiers; entitlement-gated |
| `gpt-5.5`, `gpt-5.5-fast` | general-purpose GPT-5.5 models |
| `gpt-5.4-nano` | |
| `gpt-5.1` | |

GPT-6 and GPT-5.6 models use the responses-lite request shape and the `opencode` client identity; other models use `codex_cli_rs`. Requests stay stateless: `store: false` with `reasoning.encrypted_content` for multi-turn continuity.

The Daybreak-gated tiers (`gpt-daybreak-blue-latest`, `gpt-daybreak-red-latest`, `gpt-5.6-cyber`) are routed but deliberately not shipped; add them by hand if your workspace is approved. Full chain details live in [docs/configuration.md](docs/configuration.md).

## Quota status

The TUI prompt line shows quota for the account that served the current session's last request (OpenCode V2: the last request overall). `quotaStatus.mode` in `~/.opencode/openai-codex-auth-config.json` controls it:

- `active` (default): the serving account's remaining quota
- `overview`: the whole pool on one line, weighted by plan
- `resets`: banked rate-limit reset credits
- `credits`: accounts that still hold Codex credits once plan quota is gone

Pass a list (`["overview", "resets"]`) to rotate screens every `rotateMs` (default 5s). Percentages read as headroom left; set `quotaDisplay: "used"` to show consumption. All layout and forecast options are documented in [docs/configuration.md](docs/configuration.md).

## Where state lives

| File | Path |
| --- | --- |
| Per-project accounts | `~/.opencode/projects/<project-key>/oc-codex-multi-auth-accounts.json` |
| Global accounts | `~/.opencode/oc-codex-multi-auth-accounts.json` |
| Flagged accounts | `oc-codex-multi-auth-flagged-accounts.json`, beside the active accounts file |
| Pre-write snapshots | `backups/codex-credential-snapshot-*.json`, beside the active accounts file |
| Plugin config | `~/.opencode/openai-codex-auth-config.json` |
| OpenCode config | `~/.config/opencode/opencode.json` (or `opencode.jsonc`) |
| Request logs | `~/.opencode/logs/codex-plugin/`, when logging is enabled |

Plugin settings are re-read per request — most edits need no restart. Boolean env overrides are truthy only for the literal `"1"`. Common ones:

| Setting | Effect |
| --- | --- |
| `CODEX_AUTH_PER_PROJECT_ACCOUNTS=1` | Opt into per-project account pools |
| `CODEX_KEYCHAIN=1` | Store accounts in the OS keychain |
| `CODEX_AUTH_ROTATION_STRATEGY=hybrid\|sticky\|round-robin\|custom` | Account selection strategy |
| `CODEX_AUTH_SPEND_CREDITS=1` | Spend Codex credits once no account has plan quota left |
| `CODEX_AUTH_QUOTA_DISPLAY=free\|used` | Quota percentages as headroom (default) or consumption |
| `CODEX_RETRY_ALL_UNBOUNDED=1` | Let "wait as long as the backend asks" apply when every account is rate-limited; otherwise capped at 10 minutes |
| `ENABLE_PLUGIN_REQUEST_LOGGING=1` | Write request metadata logs |
| `CODEX_PLUGIN_LOG_BODIES=1` | Also log raw bodies (sensitive) |

Full reference, field by field: [docs/configuration.md](docs/configuration.md).

For trusted JavaScript policies and offline validation, see [Custom account rotation](docs/custom-rotation.md).

## Troubleshooting in 60 seconds

```bash
oc-codex-multi-auth doctor --fix
opencode auth login
```

Most issues resolve by signing in again or running `codex-doctor fix=true` inside a session. The callback listener needs port 1455 free. Symptom-by-symptom fixes: [docs/troubleshooting.md](docs/troubleshooting.md); common questions: [docs/faq.md](docs/faq.md).

## Documentation

| Doc | What it covers |
| --- | --- |
| [docs/index.md](docs/index.md) | Product overview — what it does at runtime and who needs it |
| [docs/README.md](docs/README.md) | Documentation portal and page inventory |
| [docs/getting-started.md](docs/getting-started.md) | Install, login methods, first prompt, uninstall |
| [docs/tools-and-cli.md](docs/tools-and-cli.md) | Full tool/CLI argument reference |
| [docs/configuration.md](docs/configuration.md) | Every config key and env var |
| [docs/upgrade.md](docs/upgrade.md) | Updating and removing the plugin |
| [docs/architecture.md](docs/architecture.md) | How the pieces fit |
| [docs/troubleshooting.md](docs/troubleshooting.md) / [docs/faq.md](docs/faq.md) | Recovery playbooks and common questions |
| [docs/privacy.md](docs/privacy.md) | What is stored and where |
| [config/README.md](config/README.md) | Modern vs. legacy catalog templates |
| [docs/development/](docs/development/ARCHITECTURE.md) | Maintainer docs |


## Terms and license

`oc-codex-multi-auth` uses OAuth account credentials and is intended for personal development use with your own ChatGPT Plus/Pro subscription. It is an independent open-source project, not an official OpenAI product; for production or commercial workloads, use the OpenAI Platform API. "ChatGPT", "Codex", and "OpenAI" are trademarks of OpenAI.

MIT license — see [LICENSE](LICENSE).
