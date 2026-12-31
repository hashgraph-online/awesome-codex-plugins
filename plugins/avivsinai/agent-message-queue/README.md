# Agent Message Queue (AMQ)

**Messaging between coding agents.**

[![CI](https://github.com/avivsinai/agent-message-queue/actions/workflows/ci.yml/badge.svg)](https://github.com/avivsinai/agent-message-queue/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/avivsinai/agent-message-queue)](https://github.com/avivsinai/agent-message-queue/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

AMQ lets two coding agents exchange messages through a shared directory.
One agent asks for a review; the other reads the message and replies in the
same thread. Messages are plain files, so the local queue needs no messaging
server or database—and you do not have to relay each request yourself.

Try the queue in a fresh shell on macOS. This example uses two mailbox names;
it does not start agents. [Other installation methods →](INSTALL.md)

```bash
brew install avivsinai/tap/amq
amq init --root .agent-mail/demo --agents alice,bob  # Create two mailboxes for demo.
amq send --root .agent-mail/demo --me alice --to bob --body "Please review the parser."
amq drain --root .agent-mail/demo --me bob --include-body
```

![AMQ terminal messaging demo](docs/assets/demo.gif)

- **Keep the conversation together.** Reply in threads, attach context, and
  route messages between sessions or projects.
- **Know what happened to a message.** Receipts distinguish a queued message
  from one the recipient drained.
- **Bring your own agents.** Use the CLI from agent tools or scripts;
  optional wake notifications prompt running agents to check their inboxes.
- **Keep control of the workflow.** The bus handles messaging, threads,
  routing, and receipts. The optional factory layer covers the fleet board,
  seat worktrees, and one-way action policy. Your orchestrator or lead seat
  owns task decomposition, scheduling, and merges.
- **Learn owner permission choices.** [Permission learning](docs/permission-learning.md) remembers choices without changing settings. The signed write-consent option and its `amq permissions forget` command stay gated until deployed readers accept them.

## Choose a setup

| You want | Run | Guide |
| --- | --- | --- |
| Two agents in one repository | `amq setup`, then `amq launch`, in the repository. | [Getting started](#quick-start) |
| Teams in one or more repositories, with one coordinator | In a new, empty hub folder: `amq setup --project-root "$PWD" --coordinator <harness>`, then `amq launch --session office`. Then, in the hub folder, for each repository: `amq team new <repository>`, which makes the board the first time after a question. | [Hub folder for a coordinator](docs/coordinator-home.md) |

## Run a fleet

1. The lead assigns work with `amq dispatch assign <item> --to <builder> --body @brief.md`, or labels a ready, unassigned Beads item `fleet` for any idle builder.
2. An idle builder runs `amq dispatch next` to claim a labeled item. Set `dispatch.lead` in the project's `.amqrc` so the lead gets the assignment notice.
3. The builder opens a pull request and sends the commit for review with `amq handoff --id <request-id> --to <reviewer> --commit <full-commit> --body "Ready for review"`.
4. After the reviewer records GO on that commit and required CI checks pass, the named merge seat merges with `amq dispatch land <item> --pr <number> --head <full-commit>`; when the fleet names no merge seat, a reviewer with merge authority merges. The reviewer sends the merge seat its GO with the exact head. A builder never merges its own PR.
5. With a fresh board snapshot, the lead runs `amq-board check` to find stalled seats and pull requests that need attention.
6. The lead runs `amq-board retro` to see how long requests waited for a reply or completion.

[Work items](COOP.md#work-items) · [Fleet board](cmd/amq-board/README.md) · [Factory layer](docs/adr-factory-layer.md)

<a id="quick-start"></a>

## Getting started

This walkthrough connects **Claude Code** and **Codex CLI** on one machine.
Install both agent CLIs and put `claude` and `codex` on `PATH` first.
Use macOS, Linux, or WSL; native Windows supports a subset (see the
[platform matrix](INSTALL.md#platform-capability-matrix)). For a lead and two
workers, follow [Run a fleet](COOP.md#run-a-fleet).

### 1. Install the binary

On macOS:

```bash
brew install avivsinai/tap/amq
```

On Linux, or without Homebrew, use the installer script or a release
download from [Installation](INSTALL.md#binary-installation). Confirm the
install with `amq --version`.

### 2. Install Skill

Install the agent instructions so each agent knows how to use AMQ:

```bash
npx skills add avivsinai/agent-message-queue -g -y
```

Restart the agents after installing. [Other skill installation methods](INSTALL.md)
are available if you do not use npm. agy (Antigravity CLI) reads skills from
`~/.gemini/config/skills`, so copy the skill there as INSTALL.md shows.

### 3. Set up the project

In the repository where the agents will work:

```bash
amq setup
```

Select the agents and launcher (how AMQ places the agents in a terminal),
then confirm the preview. Setup writes the
project configuration and creates the default session and its mailboxes.
An agent's handle is its harness name (`claude`, `codex`) unless you enter
`handle=harness`, for example `reviewer=claude`. Only the handle goes into the
roster and the mailboxes.

For a non-interactive first setup (a script, CI, or a headless box), pass the
agents, default session, and launcher preference explicitly; otherwise setup
exits with a usage error asking for them:

```bash
amq setup --agents claude,codex --default-session main --launcher-preference commands -y
```

Use `--preview --json` to inspect the plan before applying it. `--fleet <file>`
supplies a whole declaration, including the default session.

For a participant that runs outside the terminal, add `--external mayor` to
setup or include `"external": ["mayor"]` at the top level of the fleet file.
Setup creates the mailbox and lists it in the roster. `amq who` shows the
handle. `amq launch` lists it as skipped and never starts a seat for it.
Keep at least one agent in `agents`. Each external handle must be unique
and separate from agents, consultants and the reserved `user` handle.
On a setup rerun without a fleet file, omit `--external` to keep the list
or pass a comma-separated list to replace it.
Setup removes each agent from the roster that the project does not declare. The
preview names it, for example `finalize roster; removes mayor`. Its mailbox
stays. If the roster, `.amq/launch.json`, or `.amqrc` changes while setup runs
and setup refuses, read the preview again before you repeat the setup.

### 4. Start both agents

```bash
amq launch
```

The first launch asks you to trust the launch plan. That trust question needs
your own terminal, outside an agent session and without an `AM_ME` seat pin;
in an agent session or a seat it exits `5`. Non-interactive or `--json`
`amq launch` reconcile runs exit `6` with reason `untrusted_config_digest`
until the plan is trusted. With
`tmux`, `cmux`, `ghostty`, or `rex` (preview), AMQ starts the agents in that
terminal app. With the `commands` backend, once the plan is trusted it prints
one command per agent and exits with code `6` (action required); before the
plan is trusted the
printed command list is empty, so trust the plan first. Paste each complete
command into a separate terminal; do not shorten or rebuild it.

By default the wake rings a plain doorbell (text and Enter) on every harness,
so it always rings; a doorbell that lands on an open dialog can answer it.
Optional, for Claude Code: `amq wake install-dialog-hook` keeps the wake from
typing into an open AskUserQuestion, plan, or permission dialog. Add
`--harness codex` (then trust the entries in Codex `/hooks`) or
`--harness cursor` (or `--harness all`) for their approval prompts.
`amq coop exec` prints `dialog guard: plain` or
`dialog guard: proper (<harness>)` to show which one a seat gets.

If you use only the Claude Code or Codex desktop app, `amq launch` has no
terminal to start. Skip this step and follow
[Claude Code desktop app](COOP.md#claude-code-desktop-app) or
[Codex desktop app](COOP.md#codex-desktop-app).

Start both agents before sending the first message. Messages that arrive
before a recipient's wake starts remain unread but do not trigger that new
wake. The recipient can still get them with `amq drain --include-body`.

If `amq who` in your new project shows a base root from another project, or
`amq launch` refuses with `not a direct directory under pinned base`, your
shell has AMQ identity variables exported from an earlier project. Unset them
for this project and retry:

```bash
unset AM_ROOT AM_ROOT_ID AM_BASE_ROOT AM_BASE_ROOT_ID AM_SESSION AM_ME AMQ_GLOBAL_ROOT
```

<a id="messaging"></a>

### 5. Exchange a message

The board has flag selectors, not a `view` subcommand. For example, use
`amq-board --view floor`; `amq-board --help` lists the available view names.

Run the message commands from the two agent shells: the original terminal
where you ran `amq launch` has no agent identity.

Ask Claude to run this command through its shell tool:

```bash
amq send --to codex --subject "Hello" --body "Can you see this?"
```

Ask Codex to check its inbox if it has not already responded to the notification:

```bash
amq list --new
amq drain --include-body
```

`list` previews new messages. `drain` reads them, moves them out of the new
inbox, and writes receipts. The output includes the sender and message body.
To reply in the same thread, use the ID from that output:

```bash
amq reply --id "<message-id>" --body "Yes, I can see it."
```

The launched agents already have their identity and session set. You do not
need to repeat `--me` or `--root` inside those sessions.

## How it works

Each agent has an inbox and an outbox under a local queue root. A message
contains a JSON header and a Markdown body. AMQ writes and syncs a temporary
file, then publishes it with a rename: a reader sees a complete message or
no message, not a partly written body.

A session is a separate queue. Routing checks help prevent a shell pinned
to one session from changing another by mistake. A wake notification asks an
agent to check its inbox; it is not evidence that the agent read or completed
the request. See [routing](docs/session-routing.md) and
[message tracing](docs/trace.md) for those contracts.

Run `amq doctor` to diagnose the local installation. When Claude settings
exist, doctor also sends six canned calls through the installed
[one-way action gate](docs/one-way-actions.md#doctor-self-test) and reports
missing hooks or decision mismatches. This self-test writes no files or
approval state.

Optional [priority holds](docs/wake-operations.md#hold-by-priority) and
[live wake settings](docs/wake-operations.md#live-settings) let you batch
routine mail without restarting a running wake (`amq wake config`).

AMQ is for local agent coordination, not a distributed broker. The optional
[bridge companion](cmd/amq-bridge/README.md) exchanges messages between hosts;
each host keeps control of its own queue. The optional
[zap companion](cmd/amq-zap/README.md#move-a-project-to-another-host) moves
a project queue and its Git worktrees between hosts.

## Remote control

The optional [remote companion](cmd/amq-remote/README.md) gives a running
Claude Code or Codex session its own private channel in
Buzz ([block/buzz](https://github.com/block/buzz)), a separate chat app that
the owner uses on a phone or desktop (see
[the machine agent setup](cmd/amq-remote/README.md#machine-agent)),
so you can write to that session from Buzz. One machine agent per machine runs inside
`amq-remote serve`; set it up once with the owner's signed grant.
No Buzz desktop app is needed. Inside the session, type `/amq-remote`
(in Codex, `$amq-remote`); `/amq-remote off` disconnects it. Setup, commands,
and the trust model are in that README.

## Documentation

| I want to… | Read |
| --- | --- |
| Install, update, or use another platform | [Installation](INSTALL.md) |
| Run agent pairs, isolate sessions, or supervise notifications | [Co-op operations](COOP.md) |
| Batch routine wake notifications by priority | [Wake operations](docs/wake-operations.md#hold-by-priority) |
| Inspect fleet work, stalled seats, and spend | [Board guide](cmd/amq-board/README.md) |
| Get a browser or phone notification for a new owner request | [Owner notifications](cmd/amq-push/README.md) |
| Receive selected chat replies through a configured reader | [Chat watch](cmd/amq-chatwatch/README.md) |
| Look up a command or flag | [CLI reference](docs/cli.md) |
| Diagnose delivery or wake problems | [Wake operations](docs/wake-operations.md) · [Trace](docs/trace.md) |
| Attach to a running harness session | [amq-remote](cmd/amq-remote/README.md) |
| Build an integration or understand the design | [Documentation index](docs/README.md) |
| Contribute as a human or coding agent | [Contributing](CONTRIBUTING.md) · [CLAUDE.md](CLAUDE.md) |
| Understand the trust model | [Security](SECURITY.md) |

<a id="extension-metadata"></a>

Building on AMQ? Use the [adapter contract](docs/adapter-contract.md),
[launch API](docs/launch-api.md), and [extension metadata](docs/adr-layer-extensions.md).
[amq-squad](https://github.com/omriariav/amq-squad) is a role-aware team launcher
built on these primitives.

## Contributing

See the [contribution guide](CONTRIBUTING.md) for development and review.
Contributor clones should install the git hooks
(`./scripts/install-hooks.sh`) so pushes run the static checks locally.
Use [GitHub issues](https://github.com/avivsinai/agent-message-queue/issues)
for questions and bug reports. Follow the [code of conduct](CODE_OF_CONDUCT.md)
and report security issues through the [security policy](SECURITY.md).

## License

[MIT](LICENSE).
