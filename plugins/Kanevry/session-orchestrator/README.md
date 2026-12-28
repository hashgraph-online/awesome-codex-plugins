<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/mark-on-dark.svg">
  <img src="https://raw.githubusercontent.com/Kanevry/session-orchestrator/main/docs/img/mark-on-light.svg" alt="Session Orchestrator logo: a person at a workbench with three terminal modules" width="64" align="left" hspace="12">
</picture>

# Session Orchestrator

**Your AI coding agent, with a plan, a check and a memory.**

It agrees on a plan with you, runs your tests after each round of changes, and writes notes in your repo so the next session can continue.

[![Tests](https://github.com/Kanevry/session-orchestrator/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/Kanevry/session-orchestrator/actions/workflows/test.yml)
[![npm](https://img.shields.io/npm/v/session-orchestrator)](https://www.npmjs.com/package/session-orchestrator)
[![Version](https://img.shields.io/badge/version-5.24.0-blue.svg)](https://github.com/Kanevry/session-orchestrator/blob/main/CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Website](https://img.shields.io/badge/website-session--orchestrator.com-blue)](https://session-orchestrator.com)

<br clear="left">

Install in Claude Code (other platforms: [Install](#install)):

```text
/plugin marketplace add Kanevry/session-orchestrator
/plugin install session-orchestrator@kanevry
```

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
- One of Claude Code, Codex CLI (0.160 or later), Cursor IDE or Pi. Claude Code has no declared minimum version.
- Optional: `glab` for GitLab or `gh` for GitHub, only if you want issues and merge requests filed there.
- Nothing else to install or sign up for.

## Install

In Claude Code, run the two commands at the top of this README.

Not installed yet? Let your agent read the docs first through the public, read-only [docs server](https://session-orchestrator.com/mcp) `https://mcp.session-orchestrator.com/mcp` (MCP). It offers search, fetch, a skills list, a Session Config check and release notes; no login, nothing stored. Pick your client:

```bash
claude mcp add --transport http session-orchestrator-docs https://mcp.session-orchestrator.com/mcp
codex mcp add session-orchestrator-docs --url https://mcp.session-orchestrator.com/mcp
gemini mcp add -t http session-orchestrator-docs https://mcp.session-orchestrator.com/mcp
code --add-mcp '{"name":"session-orchestrator-docs","type":"http","url":"https://mcp.session-orchestrator.com/mcp"}'
```

Cursor: open this install link (GitHub does not render `cursor://` links, so copy it into your browser): `cursor://anysphere.cursor-deeplink/mcp/install?name=session-orchestrator-docs&config=eyJ1cmwiOiJodHRwczovL21jcC5zZXNzaW9uLW9yY2hlc3RyYXRvci5jb20vbWNwIn0=`

Codex CLI, Cursor IDE, Pi, upgrade and uninstall: [docs/install.md](docs/install.md). The guide also covers [installing the Lead add-on](docs/install.md#add-on-lead-session-orchestrator).

The npm release check installs the tagged version in a clean Node.js 24 environment and exercises the shipped Bash guard. [Public check runs](https://github.com/Kanevry/session-orchestrator/actions/workflows/publish.yml)

For releases published by the trusted workflow, the version's npm page links to the source commit and build workflow under Provenance. [npm package](https://www.npmjs.com/package/session-orchestrator)

**[Website](https://session-orchestrator.com)** ([Deutsch](https://session-orchestrator.com/de)) · **[Commands](https://session-orchestrator.com/commands)** · **[User guide](docs/USER-GUIDE.md)** · [Changelog](https://github.com/Kanevry/session-orchestrator/blob/main/CHANGELOG.md)

> **Beta:** 15 free seats in the agenticbuilders Pass for Session Orchestrator users. You learn to get real work done with Claude Code and agents. In return you tell me for 14 days what helped. Want a seat? [agenticbuilders.at/so](https://agenticbuilders.at/so?utm_source=session-orchestrator&utm_medium=readme#beta)

## How it works

- **`/session`** reads your repository, your open issues and the last session, proposes what to work on, and waits for your correction. Nothing changes in your code until you agree.
- **`/go`** runs the agreed work in waves: rounds of parallel agents, each with its own list of files. Your tests and typecheck run after each wave; failures become fix tasks for the next one.
- **`/close`** runs the full check (test, typecheck and lint), checks every planned item against what happened, commits, and files the rest as GitLab or GitHub issues.

| Without it | With it |
|---|---|
| You paste your working rules into every session | `/session` reads git, issues and the last session first |
| Two agents edit the same file | Each agent gets a declared file list; overlaps are rejected |
| "Done" before the tests ran | Tests and typecheck run after each wave |
| A crash loses the plan | Progress is written down after each wave; the next `/session` offers to resume |

## First session

1. **Run `/bootstrap --fast --no-interview` once in your project.** It adds a short Session Config block to your instruction file (`CLAUDE.md` or `AGENTS.md`).
2. **Set the three check commands** in that block to what your project uses, for example `test-command: npm test`, `typecheck-command: npm run typecheck`, `lint-command: npm run lint`. Every other key is optional ([reference](docs/session-config-reference.md)).
3. **Run `/session feature`** and describe the task. Correct the proposed scope, then run **`/go`** and, when the work is done, **`/close`**.

On Codex and in headless Claude Code (`claude -p`) some command names differ: [Codex](docs/codex-setup.md#usage) · [headless](docs/install.md#headless-claude-code-claude--p-two-commands-need-the-namespaced-form).

## What do you want to do?

| Situation | Type | You get |
|---|---|---|
| A new project idea | `/plan new` | Research, decisions, a PRD and issues (works out of the box; uses your [baseline](docs/USER-GUIDE.md#plan-mode) when configured) |
| A feature that is not clear yet | `/plan feature` | A bounded plan with acceptance criteria |
| A feature that is clear | `/session feature`, then `/go`, then `/close` | The agreed change, checked, committed, leftovers as issues |
| A big or unclear change | `/session deep` | It looks first, then builds |
| Tidy up | `/session housekeeping` | A short maintenance pass |
| Issues an agent could not start from | `/backlog` | A check of your GitLab issues (labels, readiness, size, dependencies) and fixes you approve |
| Look back on a phase | `/plan retro` | What worked, what to change |
| The same mistakes keep coming back | `/evolve`, then `/reconcile` | Lessons you approve become rules |

[All 34 commands by situation](https://session-orchestrator.com/commands)

The destructive-command guard has 18 rules. When its hook is active, 14 rules block a command and 4 issue a warning.

## It learns, with your yes

`/evolve` suggests lessons from your own session records; `/reconcile` turns the ones you approve into rule files that later sessions load. It never trains a model and never changes itself without your approval ([how it works](docs/USER-GUIDE.md#17-cross-session-learning)).

## Next step

- Plan your first session with the [free starter course for Session Orchestrator users](https://agenticbuilders.at/so?utm_source=session-orchestrator&utm_medium=readme).
- Run several sessions with [lead-session-orchestrator](https://session-orchestrator.com/lead?utm_source=session-orchestrator&utm_medium=readme). This separate npm package puts the sessions in order and collects their questions in one queue for you.

---

[User guide](docs/USER-GUIDE.md) · [Install](docs/install.md) · [Components](docs/components.md) · [Telemetry](docs/telemetry.md) (off unless you turn it on) · [Contributing](https://github.com/Kanevry/session-orchestrator/blob/main/CONTRIBUTING.md) · [Security](SECURITY.md) · [Issues](https://github.com/Kanevry/session-orchestrator/issues) · [MIT](LICENSE) · [Privacy](https://session-orchestrator.com/datenschutz) · [npm](https://www.npmjs.com/package/session-orchestrator) · [All docs](docs/README.md)

Provided as-is: a community project maintained by one person, with no SLA. Independent, and not affiliated with or endorsed by Anthropic, OpenAI or Cursor. The method is taught at [agenticbuilders.at](https://agenticbuilders.at/?utm_source=session-orchestrator&utm_medium=readme); the plugin is free and does not need the courses.
