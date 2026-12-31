<p align="center">
  <a href="https://agent.missionkit.io"><img src="assets/brand/agent-kit-readme-banner.png" alt="Agent Kit CLI: plan, build, ship and maintain software from the terminal. A terminal runs /agent-kit-onboard and /start-project next to the Mission Control board." width="100%"></a>
</p>

# Agent Kit CLI

[![npm version of @dadado/agent-kit-cli](https://img.shields.io/npm/v/%40dadado%2Fagent-kit-cli?label=npm&color=0C8DEB)](https://www.npmjs.com/package/@dadado/agent-kit-cli)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Node.js >=22.12](https://img.shields.io/badge/node-%3E%3D22.12-339933)](https://nodejs.org)
[![Latest release of the public agent-kit repository](https://img.shields.io/github/v/release/mission-kit/agent-kit?label=release&color=00D0E7)](https://github.com/mission-kit/agent-kit/releases/latest)
[![agent-kit trust badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dagent-kit-startup%252Fagent-kit%26metric%3Dtrust%26style%3Dflat)](https://hol.org/registry/plugins/agent-kit-startup%2Fagent-kit)

[Watch the demo on YouTube](https://www.youtube.com/watch?v=9mrAg6Mczfg) · [missionkit.io](https://missionkit.io) · [HOL Registry](https://hol.org/registry/plugins/agent-kit-startup%2Fagent-kit)

**Agent Kit CLI** is the building gear pack for AI coding agents: orchestrated plans with to-dos, human confirmation gates, and a staging-then-prod git flow. You describe the goal: it writes a plan, runs it one unit at a time, and never promotes to production without your explicit yes.

Agent Kit CLI is part of the [Mission Kit](https://missionkit.io) suite: [Colony IDE](https://colony.missionkit.io/), Agent Kit CLI, Mission Recipes ([night-shift](https://github.com/mission-kit/night-shift), [mini-runner](https://github.com/mission-kit/mini-runner), [local-recipes](https://github.com/mission-kit/local-recipes)) and [Oligarchy](https://oligarchy.missionkit.io/).

Ships as **Agent Kit CLI** on npm (`@dadado/agent-kit-cli`). The `missionkit` package runs it at the same version.

**Used to ship:** [Fish Thanks](https://fishthanks.app), an app for people who keep freshwater aquariums, reached production on the Android store 60 days after Mission Kit was installed in its repository, with one person operating between other projects. The first-person report by that operator, who also maintains Mission Kit, covers the cost, the stops, the cancelled to-dos and a corrected launch plan: https://doi.org/10.5281/zenodo.24801023

## Install

From your project root:

```bash
npx missionkit@latest install
```

In a terminal, `install` first shows what it will write (kit files by area and the root files it creates or updates) and asks before writing; `--dry-run` shows the same preview and writes nothing.

Node.js 22.12+. Git is recommended; the staging and prod routines depend on it. Use `@latest` so npx does not reuse a stale cached CLI. Pin `@x.y.z` when you need a reproducible install. Non-interactive: add `-y` and `--yes`.

`npx` is ephemeral, so bare `agent-kit` will not be on your PATH yet. If you hit `command not found`, run:

```bash
npx missionkit@latest setup-global
```

or keep prefixing commands with `npx missionkit@latest`.

Claude Code plugin (core skills only; the slash commands and project files still come from the install above):

```text
/plugin install agent-kit --marketplace mission-kit/agent-kit
```

On Claude Code before 2.1.275: `/plugin marketplace add mission-kit/agent-kit`, then `/plugin install agent-kit@agent-kit`.

## Pick your surface

- **Grok Build.** The desktop app reads the kit's `.cursor/` layout: slash commands land in `.cursor/commands/` (`/start-project`, `/continue-plan`, `/run-plan`, `/git-staging`, `/git-prod`, `/dashboard` and more), and confirmations use its Ask questions tool. The `grok` terminal UI reads the Claude Code files below once you trust the folder (`grok --trust`).
- **Claude Code.** `npx missionkit@latest install` detects it (`claude` on your PATH, or your own files in `.claude/`) and registers the slash commands and hooks; `--claude` forces that and `--no-claude` leaves it out. `CLAUDE.md` plus `/agent-kit` give you the same contracts. Confirmations fall back to numbered lists. `agent-kit launch` opens Claude Code on `/run-plan` with the session named after the active plan and Remote Control on (`--all` for `/run-plan-all`; `--harness pi` opens pi instead, named the same way, with the run state in pi's footer; `--harness codex` and `--harness grok` open the Codex CLI or the Grok Build TUI on the same run and say what they cannot do: name the session, remote control, status line); `agent-kit statusline` is a status line command that shows that plan, its to-do count and the run state in color; `install --claude-statusline` (or `update --claude-statusline`) writes it into `.claude/settings.json` and leaves a status line you already set alone.
- **Qwen Code.** `npx missionkit@latest install --qwen` (automatic when `qwen` is on your PATH) registers the slash commands, session context and shell guard in `.qwen/`. Works with a local model. See [docs/qwen-code-surface.md](docs/qwen-code-surface.md).
- **Codex.** `npx missionkit@latest install --codex` (automatic when `codex` is on your PATH) registers the kit's commands as skills, run as `$run-plan`, plus session context and shell guard. See [docs/codex-surface.md](docs/codex-surface.md).
- **Terminal.** `npx missionkit@latest mission-control` renders Mission Control as a live TUI in your terminal. `--once` prints a single frame and exits. Shipped in 5.6.0.
- **Browser.** `npx missionkit@latest dashboard` serves Mission Control on `127.0.0.1`. LAN sharing is opt-in and token-gated (`dashboard-broadcast`).

VS Code and Windsurf get partial config generators, not full parity.

In Grok Build, Claude Code, Qwen Code and Codex, a shell guard refuses commands that throw away uncommitted work, push to `main` or force a push: [what it covers and what it does not](docs/shell-guard.md).

## MCP server

Skills, plan files and HANDOFF notes for your coding agent. Read-only, no sign-in. Nothing to install: add this URL to any client that takes remote MCP servers over HTTP.

```
https://mcp.missionkit.io/mcp
```

In Claude Code:

```bash
claude mcp add --transport http mission-kit https://mcp.missionkit.io/mcp
```

| Tool | What it returns |
|------|-----------------|
| `search_kit` | Skills and packs that match a task, each with its install command |
| `get_skill` | The full `SKILL.md` playbook of one skill, to apply in the chat |
| `draft_plan_file` | A `.plan.md` file from the goal and phases you agreed on, and the path to save it under |
| `draft_handoff_file` | A `HANDOFF.md` for the next session, and the path to save it under |

The tools return text and write nothing to your repository. Setup for other clients and examples: [mcp/README.md](mcp/README.md).

## A normal day

```
/agent-kit-onboard  first run: readiness, safe fixes, one decision at a time
/start-project      describe a goal, approve the plan, approve the first unit
/continue-plan      confirm the next to-do, ship one unit, stop
/run-plan           run the active plan to the end or until blocked
/backlog-add        queue a plan for later without activating it
/git-staging        branch, PR, merge to staging
/git-prod           staging to main, only after you say yes
```

`install` ends with one `Next:` line naming the first command for your repository: `/agent-kit-onboard` while an essential readiness check is open, otherwise `/start-project`. Type it in your agent chat: the Grok Build desktop app, or Claude Code once its commands are installed (automatic when it is detected, or `--claude`).

Production promotion is never automatic. The kit asks; you answer.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Contribute

Skills, docs fixes, and CLI patches are welcome. Start at `docs/CONTRIBUTING.md`.

## Mission Control

A local dashboard over the same workspace state the CLI drives — current mission, checklist, crew activity, and the flight log.

<table>
<tr>
<td width="50%"><img src="assets/production/1-mission-control-current-mission.png" alt="Mission Control Current mission panel" width="100%"></td>
<td width="50%"><img src="assets/production/2-mission-control-check-list.png" alt="Mission Control Checklist panel" width="100%"></td>
</tr>
<tr>
<td width="50%"><img src="assets/production/3-mission-control-Crew-Monitor.png" alt="Mission Control Crew Monitor panel" width="100%"></td>
<td width="50%"><img src="assets/production/4-mission-control-flight-log.png" alt="Mission Control Flight Log panel" width="100%"></td>
</tr>
</table>


## Usage

1. **Prepare the repository:** `/agent-kit-onboard` - readiness, safe fixes, one decision at a time. Skip it when `install` names `/start-project` as the next step.
2. **Start a plan:** `/start-project` - describe a goal; confirm the plan, then the first unit.
3. **Work a phase:** the agent implements, saves resume state, and stops (manual mode).
4. **Continue later:** `/continue-plan` in a fresh chat.
5. **Ship to staging:** `/git-staging` - branch, commit, merge to `origin/staging`.

How to drive a plan:

- **`/continue-plan`** - you drive: one phase per chat.
- **`/run-plan`** - the kit drives: runs the plan to the end and stages finished work.
- **`/run-plan-all`** - queue several plans and run them in order after you confirm the queue. That confirm can ship one release per finished plan.

Short chooser: [Getting started](docs/getting-started.md#which-command-next).

**Production safety:** `/git-prod` promotes staging to `main` only after confirmation. Direct commits to `main` are blocked.

### Mission Control (local dashboard)

Mission Control is the Agent Kit CLI dashboard: a local panel over the kit's runtime state. It binds to loopback by default and serves only its own static files. It is a cockpit for one workspace, not a hosted multi-tenant control plane.

```bash
npx missionkit@latest dashboard
```

```bash
# Opt-in LAN broadcast (token-gated)
npx missionkit@latest dashboard-broadcast
```

`npx` is ephemeral: it never leaves an `agent-kit` bin on your `PATH`. Run `npm i -g @dadado/agent-kit-cli` once if you prefer the bare `agent-kit dashboard` form. Using mise with `node = "latest"` (or nvm, fnm)? Install it as a mise tool instead, or the next node patch drops it: [Getting started - node managers](docs/getting-started.md#how-to-invoke-them). Once installed, the kit tells you at session start when the CLI or a repo falls behind, and `agent-kit update --all` (typed in your own terminal) opens one update PR/MR per repo.

Open the **printed** URL if the browser did not open (with `PORT` unset, each workspace gets a stable port in `3333–3588`; do not assume `:3333`). In a Grok Build chat, `/dashboard` starts the same flow.

**If the `dashboard` subcommand says no `dashboard/start.mjs`:** upgrade to `@dadado/agent-kit-cli@latest` (the subcommand needs 4.8.2 or newer), or set `MISSION_CONTROL_KIT_ROOT` / `AGENT_KIT_HOME`. Install does not copy `dashboard/` into your app tree.

More: [Getting started - Mission Control](docs/getting-started.md#mission-control-production-ship-constraints) · [consumer configuration](docs/consumer-configuration.md).

## Docs

| Guide | What's in it |
|-------|--------------|
| [Getting started](docs/getting-started.md) | Install, commands, day-to-day workflow |
| [Repository readiness](docs/repository-readiness-onboarding.md) | Install discovery and `/agent-kit-onboard` |
| [Bootstrap](docs/bootstrap.md) | What lands in your project |
| [Domain packs](docs/domain-packs.md) | Optional skill packs |
| [Agent Personas](docs/personas-contract.md) | Mode-aware chat chrome |
| [External plan review](docs/external-plan-review.md) | Opt-in post-plan gap monitor |
| [Manifest](docs/agent-kit-manifest.md) | `.cursor/agent-kit.json` |
| [Contributing](docs/CONTRIBUTING.md) | Working on the kit |
| [Development](docs/DEVELOPMENT.md) | Factory topology and maintainer workflows |
| [Docs index](docs/README.md) | Everything else |

## Support

Agent Kit CLI is free and open source, and sponsorship through [GitHub Sponsors](https://github.com/sponsors/agent-kit-startup) pays for time to work on it. Updates are also on [Substack](https://missionkit.substack.com).

### Sponsors

There are no sponsors yet, and this section is where they are listed. The monthly Backer tier puts your name here; Team Backer puts your name or logo; Founding Sponsor and Founding Partner put your logo here and on missionkit.io. The [Sponsors page](https://github.com/sponsors/agent-kit-startup) has the current tiers, including one-time options. Sponsorship is recognition, not support or an SLA.

## Licensing

Agent Kit CLI (part of Mission Kit) is open source under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) (see [LICENSE](LICENSE) and [NOTICE](NOTICE)).

- Free for any use, including commercial use.
- Releases up to 5.18.0 keep the license they shipped with.
- The license does not cover the Mission Kit and Agent Kit names or the helmet logo. See [TRADEMARKS.md](TRADEMARKS.md).
- Contributions: [Developer Certificate of Origin](docs/CONTRIBUTING.md#contribution-license-dco), no CLA.

## Contribute

Want to improve skills, docs, or the CLI? Start at [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md). Factory and sync details live in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

Participation is covered by the [Code of Conduct](.github/CODE_OF_CONDUCT.md). Questions? [GitHub Discussions](https://github.com/orgs/mission-kit/discussions); bugs go to issues ([Support](.github/SUPPORT.md)). Found a vulnerability? Do not open an issue - follow the [security policy](SECURITY.md).
