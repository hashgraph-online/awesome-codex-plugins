# Agent Deck

[![MCP](https://img.shields.io/badge/MCP-compatible-blue)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Plumber Score](https://score.getplumber.io/github.com/not-so-fat/agent-deck.svg)](https://score.getplumber.io/github.com/not-so-fat/agent-deck)

Keep the way you work consistent across coding agents and workspaces. Agent Deck gives every agent the right playbooks, tools, and credentials from one governed source of truth.

[![One playbook across coding agents — Agent Deck](https://img.youtube.com/vi/DVC70PgMY80/maxresdefault.jpg)](https://www.youtube.com/watch?v=DVC70PgMY80)

[Watch the 100-second overview](https://www.youtube.com/watch?v=DVC70PgMY80) — one playbook across agents and workspaces.

[Why](#why) · [Quick Start](#quick-start) · [How learning works](#how-learning-works) · [Delegate](#delegate-to-another-agent) · [Everyday commands](#everyday-commands) · [Docs](#documentation)

> **Bringing a friend (or starting cold)?** Follow the [one-page friend path](docs/FRIEND_PATH.md): cold machine → first deck switch → first Dealer issue.

## Why

You teach one coding agent how you work: how to open a PR, write a ticket, check a release, or use your knowledge base. Then you switch to another agent and teach it all again.

- **Consistency across agents.** The same playbook can guide Claude Code, Codex, Cursor, or another MCP client. You maintain one procedure instead of separate copies for every agent.
- **Consistency across workspaces.** Reusable PR rules, ticketing procedures, UI principles, and knowledge-base workflows live in one collection. Attach them to the decks that need them instead of duplicating them across repositories.
- **One governed source of truth.** A deck bundles the MCP services, credentials, and playbooks for one context. The agent sees only that deck. Switch decks instead of rewiring agents; improve a playbook once and reuse the lesson everywhere.

One MCP endpoint, registered once.

The execution half is [agent-dealer](docs/DIRECTION.md): queue tasks against a deck, approve the plan before anything runs, execute headless under budget caps, review results, and gate every outbound send — Dealer runs consume deck playbooks and file patch proposals back.

## Quick Start

> The local desktop quick start uses macOS Keychain. For single-owner Linux hosting, see [Deployment](docs/DEPLOYMENT.md).

**Requirements:** Node.js 22+ · npm · Dashboard via `agent-deck start` / `agent-deck open` (listens on `127.0.0.1:1111`) · Agent Deck MCP `http://127.0.0.1:1110/mcp`

**1. Install and launch** (managed install — auto-updates, keeps existing `~/.agent-deck` data):

```bash
npx @agent-deck/cli@latest install
export PATH="$HOME/.local/bin:$PATH"
agent-deck start --daemon
```

**2. Register Agent Deck in your agent** (once per machine; `<client>` is `codex`, `cursor`, `claude`, or `muse`):

```bash
agent-deck setup --client <client>
```

Per-client details, restart and verify steps, and what `setup` installs: [Agent harness](docs/AGENT_HARNESS.md).

**3. Create a deck** in the dashboard (**My Decks** → create a deck → drag cards from **My Collection**), or ask the agent in chat to create one.

**4. Register playbooks (agent-first).** Describe the procedure in chat — e.g. *“Add a release checklist playbook with trigger ‘ship to npm’.”* Let the agent register it and attach it to your deck.

**5. Add external MCP servers and API keys** (Linear, Notion, Slack, …) in the dashboard — OAuth in the browser, API keys pasted once into Keychain — then drag the cards onto your deck.

**6. Check the session’s deck.** Tell the agent which deck — *“use the dev deck”*, or mid-session *“switch to my personal deck”* — and approve the switch as This session only or This workspace by default. The connection needs no per-folder setup: sessions without a folder pin bind to your default deck (`agent-deck default <deck>` sets it); existing `agent-deck use` pins stay valid and keep precedence. See [session binding](docs/MONOREPO_SCOPE.md).

Same decks on another machine: keep `~/.agent-deck/` in a private Git repository you own, push and pull it yourself, then run `agent-deck reindex` — see [Store format](docs/STORE_FORMAT.md).

## How learning works

When you correct a playbook-driven result, Agent Deck turns the lesson into a reviewable patch proposal so future sessions start from what you taught it. Corrections become **proposals** you review in the dashboard (Playbook patches); accepted changes update the deck. Every run makes the next one better.

Agents discover the bound deck’s triggers at runtime and fetch matching playbooks. Accepted edits require no stub refresh.

## Delegate to another agent

Agents delegate through Agent Deck MCP: from a bound session, `start_run` launches a signed-in client on the Agent Deck host in the session's launch workspace and deck, `get_run` pages its events to a terminal state, and `start_run` with `resumeSessionId` or `cancel_run` continues or stops it. The [`agent-deck-run` skill](skills/agent-deck-run/SKILL.md) is the protocol; [MCP_RUN_TOOLS.md](docs/MCP_RUN_TOOLS.md) is the tool contract.

On the host itself, an operator can also start a run from a terminal for installation checks, diagnostics, or recovery:

```bash
agent-deck run mydeck --client claude --cwd /path/to/repo --prompt-file ./brief.md --tools readonly
```

Per-client flags, resume, and trust behavior, and which path to use: [DELEGATION.md](docs/DELEGATION.md).

## Install as an agent plugin

The repo root is one plugin: one `skills/` folder (`agent-deck-session`, `agent-deck-playbooks`, `agent-deck-setup`, `agent-deck-run`), described by a manifest per client. The Codex, Claude, and Cursor manifests declare no MCP server (skills and guidance only); the connection is plain host MCP config written by `agent-deck setup` (global fallback) and `agent-deck use` (per-folder entry). Prerequisites for delegation: agent-deck >= 2.1.0 and the daemon running (see Quick Start), and the client CLI you delegate to, installed and signed in. The `agent-deck-setup` skill checks these and tells you what is missing.

| Client | Install | Manifest |
| --- | --- | --- |
| Claude Code | `/plugin marketplace add not-so-fat/agent-deck`, then `/plugin install agent-deck@agent-deck` | `.claude-plugin/plugin.json` + `marketplace.json` |
| Cursor | add `not-so-fat/agent-deck` as a plugin marketplace and install **agent-deck** | `.cursor-plugin/plugin.json` + `marketplace.json` |
| Codex | `codex plugin marketplace add not-so-fat/agent-deck`, then `codex plugin add agent-deck@agent-deck` | `.codex-plugin/plugin.json` (Codex reads the marketplace from `.claude-plugin/marketplace.json`) |
| muse | `agent-deck setup --client muse` (installs the four skills into `~/.config/muse/skills/`), or `muse plugins install <clone path>` (muse imports `.claude-plugin/plugin.json`) | `.claude-plugin/plugin.json` |

Skills are never copied by hand: the muse copies come from root `skills/` via `scripts/copy-muse-skills.mjs` at build time and `agent-deck setup --client muse` at install time.

### Codex: upgrade and local recovery

After a CLI upgrade, sync the plugin:

```bash
agent-deck setup --client codex   # registers a missing marketplace at the CLI tag; leaves a local registration intact
agent-deck upgrade                # refreshes Git markets and reinstalls a stale plugin
```

Verify installed version and enabled state (scoped, local-only):

```bash
codex plugin list --marketplace agent-deck --json
```

- Git marketplaces refresh with `codex plugin marketplace upgrade agent-deck`, then `codex plugin remove agent-deck@agent-deck` and `codex plugin add agent-deck@agent-deck`.
- Local marketplaces stay under your control: update the checkout at the reported root to the target tag first — reinstalling alone re-reads the same stale files — then remove/add. `marketplace upgrade` does not apply to local markets.
- Optional: to switch a local market to the official release, run `codex plugin marketplace remove agent-deck`, `codex plugin marketplace add https://github.com/not-so-fat/agent-deck.git --ref v<CLI>` and `codex plugin add agent-deck@agent-deck`.

### Cursor: setup and a test task

1. Install agent-deck and start it (Quick Start above): `npx @agent-deck/cli@latest install`, `agent-deck start --daemon`, then `agent-deck doctor`.
2. Install the **agent-deck** plugin from the Cursor Marketplace (or, for local testing, copy this repo to `~/.cursor/plugins/local/agent-deck` and run **Developer: Reload Window**). The plugin adds the four skills and declares no MCP server — Cursor connects over plain HTTP MCP (global fallback from `agent-deck setup --client cursor`, per-folder entry from `agent-deck use <deck>`), with no `agent-deck` CLI on `PATH`; the plugin stores no secrets.
3. Create a deck in the dashboard (`agent-deck open`), then reload Cursor. Per-folder pins are not needed for the connection: sessions without a pin bind to your default deck (`agent-deck default <deck>` sets it); if you already have a pin, it stays valid and keeps precedence. If you already have a project `agent-deck` entry, it needs enabling in Cursor Settings (Tools & MCP). See [folder pins](docs/MONOREPO_SCOPE.md#folder-pins).
4. **Test task:** open that folder and ask the agent: *"Use the agent-deck-setup skill to check my Agent Deck setup and tell me what is missing."* Expected: it runs read-only checks (`agent-deck --version`, `agent-deck status`, `agent-deck deck list`) and reports the result. Then try delegation: *"Use agent-deck-run to have a read-only claude session on deck <deck> list the files in this folder, and report its answer."* Expected: it calls `start_run` with `client: "claude"` and `tools: "readonly"`, polls `get_run` until the run is terminal, and reports the session's answer with the `runId`, `sessionId`, tool profile, and terminal state.

## Everyday commands

```bash
agent-deck start --daemon
agent-deck open             # re-open dashboard with a fresh auth cookie
agent-deck use <deck>       # optional: pin this folder to a deck (override)
agent-deck export all -o backup.agent-deck.json
agent-deck credential list
agent-deck exec --connections cred_id -- <command>
agent-deck upgrade
agent-deck stop
```

Port conflicts: `agent-deck status` · `agent-deck start --force`. Full environment reference: [Setup](docs/SETUP.md).

## Documentation

**Index:** [docs/README.md](docs/README.md) · **Security:** [SECURITY.md](SECURITY.md)

| Guide | Description |
|-------|-------------|
| [Friend path](docs/FRIEND_PATH.md) | Cold machine → first deck switch → first Dealer issue |
| [Direction](docs/DIRECTION.md) | Cross-product direction — agent_deck + agent-dealer |
| [Setup](docs/SETUP.md) | Ports, env vars, secrets, troubleshooting |
| [Agent harness](docs/AGENT_HARNESS.md) | What `setup` installs |
| [Delegation](docs/DELEGATION.md) | `agent-deck run` per-client reference |
| [Agent run API](docs/AGENT_RUN_API.md) | Same-host HTTP start, observe, cancel, and resume |
| [Playbooks vs Cursor skills](docs/PLAYBOOKS_AND_SKILLS.md) | Deck playbooks vs Cursor skills |
| [Store format](docs/STORE_FORMAT.md) | File-backed store layout, sync, reindex |
| [Architecture](docs/ARCHITECTURE.md) | Current design, storage, session binding, and delegation |
| [Development](docs/DEVELOPMENT.md) | Contributors |
| [Publishing](docs/PUBLISHING.md) | npm release |

## License

MIT — see [LICENSE](LICENSE).
