# Agent Message Queue (AMQ)

**Run a team of coding agents on your own computers.**

[![CI](https://github.com/avivsinai/agent-message-queue/actions/workflows/ci.yml/badge.svg)](https://github.com/avivsinai/agent-message-queue/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/avivsinai/agent-message-queue)](https://github.com/avivsinai/agent-message-queue/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

AMQ is a set of small programs that coordinate coding agents through plain
files. The local queue needs no broker, database, or background daemon;
companions such as the board service, remote control, and cross-host links run
only while you use them. Take only the part you need:

| Part | What you get | Programs |
| --- | --- | --- |
| **Messages** | Agents send, reply, hand off, and check delivery receipts through local mailboxes. | `amq`, `amq-chatwatch` (optional chat ingress) |
| **Seats** | Start agents in your terminal, wake them when mail arrives, guard irreversible tool calls, and reach a running seat from a phone or another client. | `amq launch`, `amq wake`, `amq gate`, `amq-keepalive`, `amq-remote`, `amq-owner-sign`, `amq-acp` |
| **Team work** | Work items, review handoffs, merge gates, owner push notices, and a live fleet board. | `amq dispatch`, `amq-board`, `amq-push` |
| **Several computers** | Mail between hosts, a private relay, a project that moves to another host, and a mailbox for a hosted agent. | `amq-bridge`, `amq-link`, `amq-zap`, `amq-door` |

Each part works without the parts below it; multi-host programs also work
without team work.

![AMQ terminal messaging demo](docs/assets/demo.gif)

## Choose a setup

| You want | Start with | Guide |
| --- | --- | --- |
| Try mailboxes without starting agents | `amq init --root .agent-mail/demo --agents alice,bob` | [Quick queue check](#try-the-queue) |
| Two agents in one repository | `amq setup`, then `amq launch`, in the repository | [Getting started](#quick-start) |
| A lead and workers with work items and a board | `amq dispatch` and `amq-board` | [Run a fleet](COOP.md#run-a-fleet) · [Fleet board](cmd/amq-board/README.md) |
| Teams across several repositories with one coordinator | `amq setup --project-root "$PWD" --coordinator <harness>`, then `amq launch --session office` | [Coordinator hub](docs/coordinator-home.md) |
| Agents across more than one computer | `amq-bridge`, `amq-link`, `amq-zap`, or `amq-door` | [Connect computers](docs/README.md#connect-computers) |

<a id="try-the-queue"></a>

## Try the queue in four lines

Test local delivery in a fresh shell on macOS without starting any agents
([other installation methods](INSTALL.md)):

```bash
brew install avivsinai/tap/amq
amq init --root .agent-mail/demo --agents alice,bob
amq send --root .agent-mail/demo --me alice --to bob --body "Please review the parser."
amq drain --root .agent-mail/demo --me bob --include-body
```

<a id="quick-start"></a>

## Getting started

This walkthrough connects **Claude Code** and **Codex CLI** in one repository
on macOS, Linux, or WSL (see the
[platform matrix](INSTALL.md#platform-capability-matrix) for native Windows).
Install both CLIs and put `claude` and `codex` on `PATH` first.

### 1. Install the binary and skill

On macOS:

```bash
brew install avivsinai/tap/amq
```

On Linux or without Homebrew, see [Installation](INSTALL.md#binary-installation).
Confirm with `amq --version`.

Install the agent skills so each harness knows how to use AMQ, then restart
your agents:

```bash
npx skills add avivsinai/agent-message-queue -g -y
```

See [Installation](INSTALL.md) for non-npm installs and harness-specific skill
paths.

### 2. Set up the repository

In the repository where the agents will work:

```bash
amq setup
```

Choose the agents and launcher (`tmux`, `cmux`, `ghostty`, `rex`, or
`commands`), then confirm the preview. Setup writes `.amqrc` and
`.amq/launch.json` and creates the default session and mailboxes. For headless
setup, desktop-app workflows, dialog hooks, or resetting exported shell
variables, see [Co-op operations](COOP.md) and [Installation](INSTALL.md).

### 3. Start both agents

```bash
amq launch
```

The first launch asks you to trust the launch plan from your own terminal
(outside an agent session). With `tmux`, `cmux`, `ghostty`, or `rex`, AMQ
starts the seats directly. With `commands`, AMQ prints one complete command
per seat to paste into separate terminals.

<a id="messaging"></a>

### 4. Exchange a message

Run messaging commands inside the launched agent shells, where identity and
session are already set.

Ask Claude to send a message:

```bash
amq send --to codex --subject "Hello" --body "Can you see this?"
```

Ask Codex to drain its inbox and reply in the same thread:

```bash
amq drain --include-body
amq reply --id "<message-id>" --body "Yes, I can see it."
```

`drain` moves messages from `new` to `cur` and writes a receipt so the sender
can verify delivery. Run `amq doctor` to verify mailboxes, routing, and hooks.

## Where to go next

| I want to… | Read |
| --- | --- |
| Understand the philosophy, layers, and seams | [Architecture](docs/architecture.md) |
| Browse every guide, skill, and companion by task | [Documentation index](docs/README.md) |
| Install, upgrade, or check platform support | [Installation](INSTALL.md) |
| Reach a running seat from a phone or another client | [Remote companion](cmd/amq-remote/README.md) · [ACP companion](cmd/amq-acp/README.md) |
| Look up any command or flag | [CLI reference](docs/cli.md) |
| Understand the trust model or report a vulnerability | [Security](SECURITY.md) |
| Contribute code or work as a coding agent in this repo | [Contributing](CONTRIBUTING.md) · [CLAUDE.md](CLAUDE.md) |

<a id="extension-metadata"></a>

Building on AMQ? See the [adapter contract](docs/adapter-contract.md),
[launch API](docs/launch-api.md), and
[extension metadata](docs/adr-layer-extensions.md).
[amq-squad](https://github.com/omriariav/amq-squad) is a role-aware team
launcher built on these primitives.

## License

[MIT](LICENSE).
