# YYLO CLI

**An open-source Agent Harness with your choice of official coding-agent backends — without vendor lock-in.**

YYLO lets you run coding agents from the terminal or browser using **Pi**, **Antigravity**, **Claude Code**, or **Codex**. Bring your own subscription: YYLO runs each provider's **official** backend following each provider's terms and conditions. Pair it with **Workflows**, **YYLO Web**, and **YYLO Ledger** so your tasks, specs, sessions, and repeatable automation stay in a Git-native source of truth you own.

- **Package:** [`@yylo/cli`](https://www.npmjs.com/package/%40yylo%2Fcli)
- **Commands:** `yylo` or `yy` (`ypl` for live Pi, `ygl` for Pi + Antigravity, `ygg` for Antigravity stdout)
- **Source:** [yylo-dev/yylo](https://github.com/yylo-dev/yylo) · **Website:** [yylo.dev](https://yylo.dev)

## Why YYLO

- **Choose your backend:** Switch freely between **Pi**, **Antigravity**, **Claude Code**, and **Codex** from one consistent CLI and Web interface.
- **Bring your own subscription:** Authenticate directly with each provider's official CLI/agent runtime under your own account and their terms and conditions.
- **Own your source of truth:** Keep tasks, wikis, decisions, and repeatable workflows in **YYLO Ledger** (`yy ledger`) and **Workflows** (`yy loop` / YAML workflows) instead of locking project context inside one vendor's tool.
- **Terminal + Web:** Work interactively in the terminal (`ypl`, `ygl`, `yylo claude`, `yylo codex`) or manage projects and sessions in your browser with `yylo web`.

## Terminal preview

**Live interactive session** (`ypl` / `yy pi --live`):

![yylo live terminal session](assets/yylo-tui-live-session.png)

**Execution summary** (iterations, tool calls, cost, and session IDs):

![yylo execution summary](assets/yylo-execution-summary.png)

## Quick start

**Prerequisites:** Node.js 20.10+, npm, and Git.

```bash
npm install --global '@yylo/cli@latest'
yy --version
```

Run an agent in any repository (after signing in with your chosen official backend):

```bash
# Interactive Pi session
ypl 'Summarize this repository'

# Antigravity (interactive Pi UI or stdout)
ygl 'Explain the test suite'
ygg 'List the main modules'

# Claude Code or Codex
yylo claude 'Review the recent git diff'
yylo codex 'Write unit tests for src/utils.ts'
```

Launch the local Web UI for browser chat, named projects, and saved sessions:

```bash
yylo web enable
yylo web --help
```

Initialize a project workspace (Simple mode keeps code and Ledger in one checkout):

```bash
mkdir yylo-demo && cd yylo-demo
git init
yy init --mode simple
yy --help
```

## Supported backends (Bring Your Own Subscription)

YYLO delegates execution to each provider's official backend CLI/runtime. Install and sign in with the official tool for the backend(s) you use:

| Backend | Command / Shortcut | Notes |
| --- | --- | --- |
| **Pi** | `yy pi`, `ypl` (`yy pi --live`) | Multi-provider coding agent (`@mariozechner/pi-coding-agent`); supports session branching (`yy clone`, `yy branches`, `yy switch`). |
| **Antigravity** | `yylo antigravity`, `ygl`, `ygg` | Runs over official Antigravity ACP (`agy acp --login`). Use `ygl` for interactive Pi UI or `ygg` for clean stdout piping. |
| **Claude Code** | `yylo claude` | Runs your installed official Claude Code CLI with your subscription/auth. |
| **Codex** | `yylo codex` | Runs your installed official Codex CLI with your subscription/auth. |

For shell-safe prompts with backticks or `$()`, pass a file or stdin:

```bash
yy pi --prompt-file prompt.md
printf '%s\n' 'Explain the build' | yylo antigravity
```

## Web UI

`yylo web` serves a local browser interface over your projects, native Pi and Antigravity ACP chats, voice input, and persistent tmux sessions. See [Web UI documentation](docs/web.md) for setup, authentication, and configuration.

## Workflows and loops

Chain multiple backends and shell checks in repeatable loops. `-n/--iterations` bounds the outer loop, while `-i/--max-iterations` bounds iterations inside a single agent invocation.

**Inline loop:**

```bash
yylo loop -n 5 \
  --step 'yy pi "Implement the next increment"' \
  --step 'yy cc "Inspect and improve your work"' \
  --step 'npm test'
```

**Reusable YAML workflow (`flow.yaml`):**

```yaml
iterations: 5
continuity: iteration
on_error: continue
steps:
  - run: yy pi "Implement the next increment"
  - run: yy cc "Inspect and improve your work"
  - run: npm test
```

```bash
yylo loop --workflow flow.yaml
```

Each step receives one-based loop metadata via `YYLO_LOOP_ID`, `YYLO_ITERATION`, `YYLO_ITERATION_COUNT`, `YYLO_STEP`, and `YYLO_STEP_COUNT`.

For structured, receipt-backed multi-step pipelines with recovery, use the managed Workflow Runner (`.juno_task/scripts/workflow_runner.sh`).

## Ledger source of truth

[YYLO Ledger](https://github.com/yylo-dev/yylo-ledger) is an independent Git-native store for tasks, wikis, workflows, and artifacts. `yy ledger` delegates directly to your installed `yylo-ledger` CLI:

```bash
yy ledger create --title "Add rate limiting" --body "Enforce per-IP limits on /api" --status todo
yy ledger list --status todo --format table
yy ledger get TASK_ID
```

Reference any Ledger Record inside a prompt using `##ID`, `##slug`, or `##{slug}` — YYLO hydrates bounded context automatically without tying your project history to a single model vendor.

## Models and shortcuts

Run `yy pi --help` (or `yylo <backend> --help`) to inspect built-in model shortcuts. Common Pi shortcuts include:

| Shortcut | Resolved model |
| --- | --- |
| `:gpt`, `:astra` | `openai-codex/gpt-6.2-astra` (Pi default) |
| `:sol` | `openai-codex/gpt-6.2-sol` |
| `:luna` | `openai-codex/gpt-6-luna` |
| `:terra`, `:mini` | `openai-codex/gpt-6.1-terra` |
| `:sonnet` | `anthropic/claude-sonnet-4-6` |
| `:opus` | `anthropic/claude-opus-4-6` |
| `:neon` | `google-ai-ultra/gemini-4-neon` |
| `:carbon` | `google-ai-ultra/gemini-4-carbon` |
| `:hydro` | `google-ai-ultra/gemini-4-hydrogen` |

Set a per-project default or define custom aliases in `.juno_task/config.json`:

```bash
yy pi set-default-model :sol
```

## Workspace modes and task lifecycle

- **Simple mode** (`yy init --mode simple`): Code and Ledger live in one checkout. Ideal for solo developers and quick adoption. See [Simple and Advanced workspaces](docs/simple-workspaces.md).
- **Advanced mode** (`yy init --mode advanced`): Separates a metadata controller from isolated task worktrees and deterministic native Git merging:

```bash
yy task start TASK_ID
# Implement, test, and commit in the returned worktree
yy task finish TASK_ID --lease-token <token>
yy merge land TASK_ID
```

See [Controller generation upgrades](docs/controller-generation-upgrades.md), [Consumer upgrades](docs/consumer-upgrades.md), and [Machine output contract](docs/machine-output.md) for operator details.

## Companion packages and skills

YYLO CLI delegates to independently versioned companion packages:

```bash
# Pin exact CLI version
npm install -g @yylo/cli@0.2.19

# YYLO Ledger (exact Ledger compatibility policy `0.4.0`)
python3 -m pip install 'yylo-ledger==0.4.0'

# YYLO Benchmark
npm install --global '@yylo/benchmark@0.2.1'

# Agent skills (yylo-dev/yylo-skills, compatible with skills `^2.1.2`)
yy skills install
yy skills status
```

## Shell completion and help

```bash
yy completion install
yy --help
yy help
```

## Development

```bash
git clone https://github.com/yylo-dev/yylo.git
cd yylo
npm ci
npm test
npm run typecheck
npm run build
```

## Links

- **npm:** [@yylo/cli](https://www.npmjs.com/package/%40yylo%2Fcli)
- **GitHub:** [yylo-dev/yylo](https://github.com/yylo-dev/yylo)
- **Ledger:** [yylo-dev/yylo-ledger](https://github.com/yylo-dev/yylo-ledger) · [PyPI](https://pypi.org/project/yylo-ledger/)
- **Benchmark:** [yylo-dev/yylo-benchmark](https://github.com/yylo-dev/yylo-benchmark)
- **Skills:** [yylo-dev/yylo-skills](https://github.com/yylo-dev/yylo-skills)
- **License:** MIT
