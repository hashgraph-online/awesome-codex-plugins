<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/mark-on-dark.svg">
  <img src="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/mark-on-light.svg" alt="Session Orchestrator logo: a person at a workbench with three terminal modules" width="64" align="left" hspace="12">
</picture>

# Session Orchestrator

**Your AI coding agent, with a plan, a check and a memory.**

It agrees on a plan with you, runs your tests after each round of changes, and writes notes in your repo so the next session can continue.

[![Tests](https://github.com/Kanevry/session-orchestrator/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/Kanevry/session-orchestrator/actions/workflows/test.yml)
[![npm](https://img.shields.io/npm/v/session-orchestrator)](https://www.npmjs.com/package/session-orchestrator)
[![Version](https://img.shields.io/badge/version-5.35.0-blue.svg)](https://github.com/Kanevry/session-orchestrator/blob/main/CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Website](https://img.shields.io/badge/website-session--orchestrator.com-blue)](https://session-orchestrator.com)

<br clear="left">

Install in Claude Code (other platforms: [Install](#install)):

```text
/plugin marketplace add Kanevry/session-orchestrator
/plugin install session-orchestrator@kanevry
```

Start a new Claude Code session in your project or run `/reload-plugins`, then follow [First session](#first-session).

## What runs and what leaves your machine

Runs on your machine. Two background checks are on by default: an update check against npm, and a security check that sends the package names and versions from your lockfile to OSV. You can switch off each one. Telemetry only with your consent.

[See what the hooks do, how to turn off each check and how to verify a release](https://session-orchestrator.com/trust) or read the [security policy](SECURITY.md#scope).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/lifecycle-dark.svg">
  <img src="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/lifecycle-light.svg" width="720" alt="Flow: /bootstrap once per repo, then /session proposes a scope; once you agree, /go runs waves of agents with tests and typecheck after each, the full check runs test, typecheck and lint, and /close commits and files the rest as issues; the next session resumes from there.">
</picture>

## Who it is for

- People who run Claude Code, Codex CLI, Cursor IDE or [the Pi coding agent](https://pi.dev) on a git repository and want an agreed plan before the agents start.
- People who want a check after each round of changes and a written handover to the next session.
- People who want it free (MIT) and local: it writes plain text into your repository, with no account and no server of its own. By default it makes two background connections, an update check against npm and a security check (Node release index, CISA KEV feed, and the names and versions of your lockfile packages sent to OSV; for GitHub remotes also `gh`); you can switch both off (see [SECURITY.md](SECURITY.md)). Usage telemetry stays off until you consent.

## What you need

- Node.js 24 or later.
- macOS or Linux (checked before every release). Windows: supported, but tested less than macOS and Linux. It has a native smoke test in CI, but no native acceptance check before each release; reported bugs get fixed (details in [docs/install.md](docs/install.md)).
- A git repository.
- One of Claude Code, Codex CLI (0.160 or later; 0.177.1 or later with a ChatGPT account), Cursor IDE or Pi. Claude Code has no declared minimum version, but one older than 2.1.119 may load none of the hooks, the guard included.
- Optional: `glab` for GitLab or `gh` for GitHub, only if you want issues and merge requests filed there.
- Nothing to sign up for. npm comes with Node.js. In Claude Code there is no further install step: current versions fetch the plugin's Node packages themselves (older ones did not, so [check once](docs/install.md#claude-code-check-the-node-dependencies)). Pi installs the plugin from npm with one command. Cursor IDE takes one npm command and one setup command per project. The Codex CLI path runs from a clone and includes an `npm install` step, the DeepSeek Harness preview an `npm ci` step and pnpm ([docs/install.md](docs/install.md)).

## Install

In Claude Code, run the two commands at the top of this README.

**Codex CLI** (check the version under [What you need](#what-you-need)):

```bash
git clone https://github.com/Kanevry/session-orchestrator.git ~/Projects/session-orchestrator && cd ~/Projects/session-orchestrator && npm install && node scripts/codex-install.mjs
```

Start a new Codex task, then review and approve the hooks with `/hooks`.

The npm package installs nothing in Codex. `npx session-orchestrator` only offers `doctor`, which checks an existing install. The short form `codex plugin marketplace add` skips the runtime packages. For the full plugin, use the command above.

**Cursor IDE**, once on your computer:

```bash
mkdir ~/.so-cursor && npm i --prefix ~/.so-cursor --ignore-scripts session-orchestrator
```

Then once per project. Keep `~/.so-cursor` in place:

```bash
node ~/.so-cursor/node_modules/session-orchestrator/scripts/cursor-install.mjs /path/to/your/project
```

**Which edition do I have?** Install the full plugin to run a session. The [OpenAI package with MCP](https://session-orchestrator.com/mcp#connect) and Claude Lite include four skills (`grill`, `eli5`, `deepen`, `debug`) and a public docs connection. Use the `debug` command from your Claude Lite README. For a plugin named `session-orchestrator-lite`, run `/session-orchestrator-lite:debug`. Claude Code uses `/debug` for its own logs. Connecting the docs server alone adds no skills. See the [local Codex test guide](https://github.com/Kanevry/session-orchestrator/blob/main/docs/distribution/openai-skills-only.md).

Want to try a question first? Connect your agent to the public, read-only [docs server](https://session-orchestrator.com/mcp) (MCP). Keep private settings local. The examples below use `so-docs` so the plugin's project tools keep their own name. If you already use `session-orchestrator-docs`, keep that name and skip setup.

Pick one command for your client. For Gemini CLI, use a project you trust. The VS Code example uses shell quoting for macOS and Linux.

```bash
claude mcp add --transport http so-docs https://mcp.session-orchestrator.com/mcp
codex mcp add so-docs --url https://mcp.session-orchestrator.com/mcp
pi mcp add so-docs --url https://mcp.session-orchestrator.com/mcp
gemini mcp add -t http so-docs https://mcp.session-orchestrator.com/mcp
code --add-mcp '{"name":"so-docs","type":"http","url":"https://mcp.session-orchestrator.com/mcp"}'
```

Cursor IDE also accepts [install links](https://cursor.com/docs/context/mcp/install-links). Copy this address into your browser and check the server URL before confirming. We tested the configuration in Cursor Agent CLI only.

`cursor://anysphere.cursor-deeplink/mcp/install?name=so-docs&config=eyJ1cmwiOiJodHRwczovL21jcC5zZXNzaW9uLW9yY2hlc3RyYXRvci5jb20vbWNwIn0=`

[Cursor setup and connection checks](https://session-orchestrator.com/mcp#connect) · [Deutsch](https://session-orchestrator.com/de/mcp#connect). Ask your agent to call `list_skills` with `{"query":"debug"}` and show the skill link. The [docs version](https://mcp.session-orchestrator.com/healthz) may lag behind the plugin.

Pi, more on Codex CLI and Cursor IDE, upgrade and uninstall: [docs/install.md](docs/install.md). [DeepSeek Harness](docs/install.md#deepseek-harness-local-checkout) (preview) runs `/session`, `/go` and `/close` from a local checkout, without the guard hooks. The guide also covers [installing the Lead add-on](docs/install.md#add-on-lead-session-orchestrator).

The npm release check installs the tagged version in a clean Node.js 24 environment and exercises the shipped Bash guard. [Public check runs](https://github.com/Kanevry/session-orchestrator/actions/workflows/publish.yml)

For releases published by the trusted workflow, the version's npm page links to the source commit and build workflow under Provenance. [npm package](https://www.npmjs.com/package/session-orchestrator)

**[Website](https://session-orchestrator.com)** ([Deutsch](https://session-orchestrator.com/de)) · **[Commands](https://session-orchestrator.com/commands)** · **[User guide](docs/USER-GUIDE.md)** · [Changelog](https://github.com/Kanevry/session-orchestrator/blob/main/CHANGELOG.md)

> **Beta:** 15 free seats in the agenticbuilders Pass for Session Orchestrator users. You learn to get real work done with Claude Code and agents. In return you tell me for 14 days what helped. Want a seat? [agenticbuilders.at/so](https://agenticbuilders.at/so?utm_source=session-orchestrator&utm_medium=readme#beta)

## How it works

In this overview, `/session` stands for `/session-orchestrator:session` in Claude Code.

- **`/session`** reads your repository, your open issues and the last session, proposes what to work on, and waits for your correction. Nothing changes in your code until you agree. In a project without setup it first writes and commits its own setup files.
- **`/go`** runs the agreed work in waves: rounds of parallel agents, each with its own list of files. Your tests and typecheck run after each wave; failures become fix tasks for the next one.
- **`/close`** runs the full check (test, typecheck and lint), checks every planned item against what happened, commits, and files the rest as GitLab or GitHub issues.

| Without it | With it |
|---|---|
| You paste your working rules into every session | A session reads git, issues and the last session first |
| Two agents edit the same file | Each agent gets a declared file list; overlaps are rejected |
| "Done" before the tests ran | Tests and typecheck run after each wave |
| A crash loses the plan | Progress is written down after each wave; the next `/session` offers to resume |

## First session

In the Claude Code prompt, run each command separately.

1. Run `/session-orchestrator:bootstrap --fast --no-interview` once in a new project. It adds a Session Config block to `AGENTS.md`.
2. **Set the three check commands** in that block to what your project uses, for example `test-command: npm test`, `typecheck-command: npm run typecheck`, `lint-command: npm run lint`. Every other key is optional ([reference](docs/session-config-reference.md)).
3. Run `/session-orchestrator:session feature` and describe the task. Review the plan before you approve it with `/session-orchestrator:go`. When the work is done, run `/session-orchestrator:close` to verify and commit it.

You can also skip step 1: a session started in a project without setup writes local defaults without asking, marks missing checks as `skip` with the reason, and works without a git remote.

For maintenance, start with `/session-orchestrator:session housekeeping`. See also [Codex commands](docs/codex-setup.md#usage) and [headless Claude Code](docs/install.md#headless-claude-code-claude--p-two-commands-need-the-namespaced-form).

## What do you want to do?

The names are for Claude Code, which has its own `/session`, `/plan` and `/debug`; ours need the prefix. On Cursor and Pi leave the prefix out, on Codex start with `$session-orchestrator:`.

| Entry point | What it does |
|---|---|
| `/session-orchestrator:session` | Start a session with `housekeeping`, `feature` or `deep`. Use `ultradeep` for the extended deep profile. |
| `/go` | Approve the plan and run it in waves. |
| `/close` | Verify the work, commit it and record what remains. |
| `/grill` | Have a plan attacked before you build it. |
| `/session-orchestrator:plan` | Plan a project (`new`) or a `feature`, or run a retrospective (`retro`). |
| `/audit` | Choose a check with `code`, `repo`, `harness`, `tests` or `public`. Omit the mode to see the choices. |
| `/test` | Run end-to-end tests (`e2e`, the default) or review a running web app (`ux`). |
| `/using-orchestrator` | Name the one command that fits next. |
| `/learn` | Find lessons (`analyze`, the default), propose `rules` or, with `retro`, point to `/session-orchestrator:plan retro`. |

### Common situations

| Situation | Type | You get |
|---|---|---|
| A new project idea | `/session-orchestrator:plan new` | Research, decisions, a PRD and issues (works out of the box; uses your [baseline](docs/USER-GUIDE.md#plan-mode) when configured) |
| A feature that is not clear yet | `/session-orchestrator:plan feature` | A bounded plan with acceptance criteria |
| A feature that is clear | `/session-orchestrator:session feature`, then `/go`, then `/close` | The agreed change, checked, committed, leftovers as issues |
| A big or unclear change | `/session-orchestrator:session deep` | It looks first, then builds |
| Tidy up | `/session-orchestrator:session housekeeping` | A short maintenance pass |
| Issues an agent could not start from | `/backlog` | A check of your GitLab issues (labels, readiness, size, dependencies) and fixes you approve |
| Look back on a phase | `/session-orchestrator:plan retro` | What worked, what to change |
| The same mistakes keep coming back | `/evolve`, then `/reconcile` | Lessons you approve become rules |

[All 40 commands by situation](https://session-orchestrator.com/commands)

The destructive-command guard has 21 rules. When its hook is active, 16 rules block a command and 5 issue a warning.

## It learns, with your yes

`/evolve` suggests lessons from your own session records; `/reconcile` turns the ones you approve into rule files that later sessions load. It never trains a model and never changes itself without your approval ([how it works](docs/USER-GUIDE.md#17-cross-session-learning)).

## Next step

- Plan your first session with the [free starter course for Session Orchestrator users](https://agenticbuilders.at/so?utm_source=session-orchestrator&utm_medium=readme).
- Run several sessions with [lead-session-orchestrator](https://session-orchestrator.com/lead?utm_source=session-orchestrator&utm_medium=readme). This separate npm package puts the sessions in order and collects their questions in one queue for you.

---

[User guide](docs/USER-GUIDE.md) · [Install](docs/install.md) · [Components](docs/components.md) · [Telemetry](docs/telemetry.md) (off unless you turn it on) · [Contributing](https://github.com/Kanevry/session-orchestrator/blob/main/CONTRIBUTING.md) · [Security](SECURITY.md) · [Issues](https://github.com/Kanevry/session-orchestrator/issues) · [MIT](LICENSE) · [Privacy](https://session-orchestrator.com/datenschutz) · [npm](https://www.npmjs.com/package/session-orchestrator) · [All docs](docs/README.md)

Provided as-is: a community project maintained by one person, with no SLA. Independent, and not affiliated with or endorsed by Anthropic, OpenAI or Cursor. The method is taught at [agenticbuilders.at](https://agenticbuilders.at/?utm_source=session-orchestrator&utm_medium=readme); the plugin is free and does not need the courses.
