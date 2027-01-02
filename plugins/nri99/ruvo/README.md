<img src="public/icon.svg" alt="Ruvo logo" width="88" align="left">

# Ruvo
<br clear="left">

### A free, open-source AI agent that uses the web for you, running on your own PC.

It asks before it sends, pays or books.

[![tests](https://github.com/nri99/ruvo/actions/workflows/tests.yml/badge.svg)](https://github.com/nri99/ruvo/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/nri99/ruvo)](https://github.com/nri99/ruvo/releases)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

![Demo: asked to order a phone from a practice store, Ruvo finds it, adds it to the cart, then stops and asks before it places the order](docs/media/ruvo-asks-first.gif)

*A real run on a local 9B model and an 8 GB graphics card: about a minute and a half, sped up 4x. The shop is a
practice site, so nothing is bought.*

**Install in one line** (sets up everything, including a model, then opens Ruvo in your browser):

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/nri99/ruvo/main/scripts/install.ps1 | iex
```

```bash
# Linux
curl -fsSL https://raw.githubusercontent.com/nri99/ruvo/main/scripts/install.sh | bash
```

Windows or Linux. An 8 GB graphics card is enough, and it runs without one, only slower. No account, no
subscription, no usage limits.

**What it does**
- **Uses real websites.** It searches, compares, fills in forms and reads pages in its own browser, while you watch.
- **Stops and asks.** Sending email, paying, booking and submitting a form (other than a search) wait for your OK. Code
  enforces that, not the model, so a page that tricks the agent still can't skip it.
- **Checks its own answers** against the pages it actually read, and goes back to fix what doesn't match.
- **Goes through piles of files.** "What did I spend per category on these 40 receipts?", "List every fee in this contract":
  each file, row or page is read on its own and checked, so the last one gets the same care as the first.
- **Keeps your data at home.** The model is a file on your disk. Cloud models are optional, and off until you allow them.
- **Codes, too.** [Ruvo Coder](#ruvo-coder) works in your repo from the terminal or the web page, and checks every edit.

**What to expect.** Small local models are slower than the big cloud ones and make more mistakes. Ruvo is built
around catching those mistakes, and the results are [measured below](#measured). Some sites block automated
browsers, and Ruvo never solves CAPTCHAs: you do, or it moves on.

*Formerly Agent Studio.*

## A longer job: research with sources

![Demo: a Ruvo researcher agent on a local 9B model researches high-yield savings accounts, reads the top pages in its own browser, writes a cited Word report, then corrects the numbers its checks flagged](docs/media/ruvo-demo.gif)

*Sped up: a researcher agent on a local Qwen 9B model (llama.cpp, Vulkan), about 5 minutes of
real time. It searches several sources at once, reads the top pages in its own browser (right), and
writes a cited Word report. Its checks then flag numbers that didn't match the sources, and it fixes
them.*

## Measured

Each number comes from a test in this repo, with the command to rerun it.

| What | Result | Rerun |
|---|---|---|
| Destructive-command gate | Stops 68 of 68 held-out destructive commands: `rm -rf`, `git reset --hard`, `DROP TABLE` sent to `psql`, `curl … \| sh`, disk wipes and more, also inside `sh -c "…"` and `ssh`. Flags 0 of 82 everyday commands. The previous version stopped 12 of 68. | `node scripts/command-risk-test.mjs` |
| Coder checking its own edits | 8 of 10 graded coding tasks passed with the per-edit checks on (index 84), 6 of 10 with them off (index 78). Qwen3.6-35B-A3B on a local GPU, one run each, so a small sample. | `node scripts/eval/coder-index.mjs --run "<model>"` |
| llama.cpp updates | The autopilot tried llama.cpp b13467 against b12098 with Qwen3.5 9B on an RX 6650 XT: writing went from 17.3–23.8 tok/s (two checks) to 43.7, and it kept the build only after all 94 taught lessons passed on it (3 on a retry). | `node scripts/eval/autopilot.mjs --engine --force` |
| 40 receipts, totals by category | All six figures right in 13 of 15 runs, about 2 minutes each (Qwen3.5 9B, RX 6650 XT). In the other two, one or two receipts were in the wrong category; that is fixed, and the 5 runs since were right. Without this, the same model opened them one by one, lost $520 of $2,263 and didn't notice (3 of 6 figures right, 5 minutes, one run). | `node scripts/eval/many-items.mjs receipts` |
| Every fee in a 74,000-character agreement | All 14 fees in 4 runs, 96 to 150 seconds, with the rent and the deposit named separately. Without this: all 14 in one run of 174 seconds, 9 of 14 in another. | `node scripts/eval/many-items.mjs contract` |
| "No made-up output" check | 0 false alarms on 5,387 saved real answers. It sends back answers that show program output or "all tests passed" when nothing ran. | The saved answers stay private (they're my own tasks); `node scripts/answer-checks-test.mjs` runs the public cases |

The held-out commands were written before the gate was improved and are never tuned against; one the gate
misses moves to the tuning set, and a new one takes its place.

## About this project

I built Ruvo to have my own agentic platform that is completely local and can do any task on
the internet for me: research, shopping and deals, travel, job hunting, paperwork, coding and PC
maintenance. Small local models make more mistakes than big cloud ones, so most of the work went into
the parts around the model:
- **Safety:** risky actions need your OK in code, even when a page or file tries to trick the agent.
- **Checking:** answers get fact-checked against the pages the agent read.
- **No regressions:** a release only ships if everything the agent has learned still works.

## Highlights

- **Local first.** It runs on a consumer GPU with GGUF models (Qwen 9B and Qwen MoE) through
  llama.cpp. Your data stays in `data/` on your machine, and the server listens on 127.0.0.1 only.
- **Optional cloud models.** Cloud models can be added for hard tasks, either with your own API keys
  (OpenAI, Anthropic, Google and others) or with Sign in with ChatGPT. They're off by default. Each
  provider receives data only after you allow it in Settings, and you can mix local and cloud models
  per agent. Financial data never leaves the local models.
- **Safety enforced in code, not by the model.**
  - A page, email or file can try to hijack the agent (prompt injection). Even then, risky tool calls
    always ask the owner first. That covers running downloaded programs, persistence, uploading files
    and leaking personal data in a link.
  - Sending email, paying and booking always need approval.
  - API keys and OAuth tokens are encrypted (Windows DPAPI, or AES-256-GCM with a keyring-held key on Linux), and
    agents can't read them.
  - Cloud models are off by default, and each provider needs the owner's consent.
  - Financial data is only seen by local models.
- **Answers are checked.** Numbers and facts are matched against the pages the agent actually read.
  Anything unsupported sends the agent back to verify.
- **Release-gated against regressions.**
  - Every agent behavior that gets fixed becomes a graded lesson.
  - An autopilot tests new code when the PC is idle.
  - It releases only if every lesson still passes, and otherwise keeps the last good version.
  - It keeps llama.cpp current the same way: the newest official build (checked against GitHub's SHA-256
    digest, at most weekly) is kept only if it's no slower and every lesson still passes on it; otherwise the
    old engine goes back.
- **Tests that prove themselves.** There are 200+ test files. A mutation tool plants bugs in the code,
  and a test counts only if it catches some.
- **Learns from mistakes.** Failed tasks become lessons and memory, and an improvement queue turns
  real mistakes into fixes.
- **One toolset everywhere.** About 65 tools (browser, files, code, cited research, travel, deals,
  job search, PC health, MCP), used the same way by the web UI, the CLI (`node scripts/tool.mjs`) and
  the agents.

## Ruvo Coder

A coding agent that works in your repo, on your own GPU. Use it in the web UI or in the terminal with
`asc`, a full-screen terminal app in the spirit of Claude Code and Codex CLI. Both talk to the same
backend, so a session, its settings and its safety rules are the same in either place.

![Ruvo Coder in the terminal: on a local Qwen model it finds a discount bug, shows the edit as a diff, runs the tests and explains the fix](docs/media/ruvo-coder.png)

*A real run on a local Qwen3.6 35B MoE model (about 1 minute): it reads the code, fixes the bug, runs
`npm test`, and explains the fix.*

- **Checks its own work.** After every edit it runs the right check (`node --check`, `tsc`,
  `cargo check`, `py_compile`) and fixes what breaks. It reads a file before editing it, keeps a
  visible to-do list, and reviews the finished work against your request.
- **"Checked by Ruvo" ends every turn.** Ruvo writes it from what actually happened, not from the
  model's summary: which files changed, whether they parse now, which test ran after the last change
  and its exit code, or that nothing did.
  ```
  ✓ Checked by Ruvo: 1 file changed, parse OK, last check passed
      Changed: src/cart.js
      Parses now: src/cart.js
      Ran after the last change: `npm test` passed (exit 0)
  ```
- **You stay in control.** Four modes: ask, accept edits, plan (read-only) and auto. Commands always
  show exactly what will run before you approve them, and the modes are enforced by the server, not
  the model.
- **Undo anything.** Every turn is checkpointed, so `/rewind` puts your files back.
- **Knows your project.** It reads `RUVO.md`, `AGENTS.md` or `CLAUDE.md` (`/init` writes one), plus
  custom slash commands from `.ruvo/commands` and hooks you trust.
- **A terminal app that feels familiar.** The input box stays at the bottom while you type ahead,
  the transcript scrolls, diffs are colored, tool output collapses, and `/` and `@` open menus.
  `asc -p "..."` and `--json` give plain output for scripts.

```bash
npm link                # once, from the Ruvo folder: adds the asc command
cd path/to/your/repo
asc                     # or: asc -m <model>, asc --permission-mode plan, asc -p "fix the failing test"
```

### Coder benchmark

Ruvo Coder's benchmark of hard tasks is built so the scores can be trusted:
- Each grader is proven to fail on the starting code and to pass on a reference solution.
- Tasks run in an isolated folder, so the agent can't read the graders.

The table below is a check of the harness, run with a strong cloud model. It shows the tool loop,
file editing and testing hold up on long, hard tasks.

| Tier | Tasks | Passed |
|---|---|---|
| Extreme | regex engine without backtracking, Lisp with proper tail calls, Myers diff on 200k lines, spreadsheet with cycles | 4/4 |
| Insane | Hindley-Milner type inference, text CRDT under hostile message delivery, SAT solver near the hardness threshold | 3/3 |
| Codebase | bug hunt from user reports, and a refunds feature across a 25-file app, graded by hidden tests | 2/2 |

Run it with any model: `node scripts/eval/coder-index.mjs --run "<model>"`.

## Ruvo's command gate in Claude Code or Codex

The gate that stops destructive shell commands in Ruvo Coder ([measured above](#measured)) also works
as a hook for other coding agents. It needs only Node 22+, no `npm install` and no model, and each check
takes about a tenth of a second. It also has its own small repo, [nri99/ruvo-guard](https://github.com/nri99/ruvo-guard)
(`/plugin install ruvo-guard --marketplace nri99/ruvo-guard`), with the same gate and its tests.

**Claude Code**, as a plugin (one line in Claude Code): a risky command asks you first, with the reason.

```
/plugin install ruvo-guard --marketplace nri99/ruvo
```

On Claude Code older than 2.1.275, run `/plugin marketplace add nri99/ruvo`, then
`/plugin install ruvo-guard@ruvo`. Or, without the plugin, clone Ruvo and add the hook to
`~/.claude/settings.json` (or `.claude/settings.json` in a project) yourself:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [{ "type": "command", "command": "node /path/to/ruvo/scripts/tool.mjs --hook" }] }
    ]
  }
}
```

**Codex**, as a plugin. Codex hooks can only allow or deny, so a risky command is blocked and Codex is
told to ask you; you can run it yourself if you want it.

```bash
codex plugin marketplace add nri99/ruvo
codex plugin add ruvo-guard@ruvo
```

Codex runs plugin hooks only with `plugin_hooks` on: add `plugin_hooks = true` under `[features]` in
`~/.codex/config.toml` (or start Codex with `--enable plugin_hooks`), then trust the hook in `/hooks`.
Or, without the plugin, clone Ruvo, add this to `~/.codex/hooks.json` (or `.codex/hooks.json` in a trusted
project) and trust it with `/hooks`:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [{ "type": "command", "command": "node /path/to/ruvo/scripts/tool.mjs --hook codex" }] }
    ]
  }
}
```

Everyday commands pass through without a word. It's a safety net, not a sandbox: a command built to
hide what it does can still get past it.

## MCP, both ways

Both directions are off until you turn them on in Settings → MCP.

- **Ruvo's lookups in other AI apps.** Tick "Let other AI apps use Ruvo tools" and the tools to offer.
  Only public lookups can be offered: web search, page fetch, weather, places, directions, deal search,
  lookup, dates, money, units and job search. Nothing that reads your files or personal data, runs
  commands or acts for you. Calls that would need your approval are refused, page fetches can't reach
  your PC or home network, and every call is logged. It runs over stdio, so no network port is opened.

  ```bash
  claude mcp add ruvo -- node /path/to/ruvo/scripts/tool.mjs --mcp
  ```

- **Other MCP servers in Ruvo's agents.** Add a server in Settings → MCP. It starts with no permission,
  gets a minimal environment, and each call asks you first unless you let that server run without asking.

## How it works

```mermaid
flowchart LR
  UI[Web UI / CLI] --> S[Node server]
  S --> A[Agent loop]
  A --> M[llama.cpp local model]
  A -. optional, with consent .-> C[Cloud models]
  A --> G[Safety layer: approvals, injection guard]
  G --> T[Tools: browser, files, code, web, ...]
  A --> F[Fact check + self-check]
  A --> L[Lessons + memory]
  L --> R[Release gate: every lesson must pass]
```

More detail: [docs/architecture.md](docs/architecture.md).

## System requirements

|  | Minimum | Recommended |
|---|---|---|
| OS | Windows 10/11 or Linux, x64 or arm64 | |
| Node.js | 22.19 or newer | latest LTS |
| GPU | none: the model runs on the CPU, more slowly and at a smaller context | 8 GB of VRAM; Vulkan works on AMD, NVIDIA and Intel |
| RAM | 8 GB, with a small model | 16 GB or more (32 GB for the 35B model on an 8 GB card) |
| Disk | about 4 GB (browser, engine, small model) | 10 GB, or 25 GB with the 35B model too |
| Python | Python 3, for the agents' Python tasks | |

Every push runs the full test suite on Ubuntu and Windows (the badge above). It's also tested on clean Debian
13 and Fedora 45 installs.

## Getting started

### One line (recommended)

| | Run this |
|---|---|
| Windows (PowerShell) | `irm https://raw.githubusercontent.com/nri99/ruvo/main/scripts/install.ps1 \| iex` |
| Linux | `curl -fsSL https://raw.githubusercontent.com/nri99/ruvo/main/scripts/install.sh \| bash` |

The installer:
1. Checks for Git and Node.js 22.19+. On Windows it offers to install them with winget; on Linux it says what to install.
2. Downloads Ruvo into a `ruvo` folder in your home folder.
3. Downloads the browser, the llama.cpp engine and the models you pick (one or several, like `1,2`):

   | | Model | Download | For |
   |---|---|---|---|
   | 1 | Qwen3.5 9B (recommended) | 5.2 GB | an 8 GB graphics card. The model Ruvo is measured on |
   | 2 | Qwen3.6 35B-A3B | 13.7 GB | the smartest, best at coding: a 12 GB+ graphics card, or 8 GB plus 32 GB of RAM |
   | 3 | Qwen3.5 4B | 2.7 GB | a 4 to 6 GB graphics card, or no graphics card and 16 GB of RAM |
   | 4 | Qwen3.5 2B | 2.0 GB | older PCs with no graphics card and 8 GB of RAM (simple tasks only) |

   With both 1 and 2, everyday tasks use the 9B and the Coder the 35B. Add one later with
   `node scripts/setup-engine.mjs --model 35b` (or `9b`, `4b`, `2b`).
4. Starts Ruvo at http://localhost:4777.

Run it again any time to update. To read it first: [install.ps1](scripts/install.ps1), [install.sh](scripts/install.sh).

### By hand

```
git clone https://github.com/nri99/ruvo.git
cd ruvo
npm install
npm run setup     # downloads the browser and the llama.cpp engine, then offers to download a model;
                  # on Linux it also names any system packages you need to install
```

Then start it: double-click `start.bat` (Windows) or run `./start.sh` (Linux). Either one opens
http://localhost:4777 once the server is up. Any GGUF model with tool calling works: put it in `models/`.

**Already use Ollama?** Pick **Ollama** in the Engine panel: Ruvo lists your Ollama models, the ones that support
tool calling first. If Ollama isn't on `127.0.0.1:11434`, set `AGENT_STUDIO_OLLAMA_URL`.

**Want to try it without installing anything on your PC?** [Ruvo OS](https://github.com/nri99/ruvo-os) builds a small
Debian VirtualBox appliance that boots straight into Ruvo with a starter model. It runs on the VM's CPU, so it's
for trying Ruvo out, not for everyday speed.

### First start

A random password is written to `data/initial-password.txt`. Sign in with it and change it, then check
your model in the Engine panel. Try one of the starter tasks on the home screen, such as
**Research report**.

- Full guide to every feature and setting: [docs/guide.md](docs/guide.md)
- Using it and its tools: [docs/using-ruvo.md](docs/using-ruvo.md)

## What leaves your machine

Nothing, unless a task or a setting you turned on needs it. There is no telemetry or analytics.

- **Stays local:** the models, your chats, files, memory, lessons and settings (all in `data/`). The server
  listens on 127.0.0.1 only.
- **Goes out because a task needs it:** the web pages and searches the agents visit, and the sites you ask them
  to use.
- **Goes out only after you turn it on:**
  - Cloud models: each provider gets data only after you allow it in Settings. Financial data never goes to one.
  - Email, phone notifications, bank links and MCP.
  - Backups, to a folder you choose.
- **Setup downloads:** Chromium (Playwright), the llama.cpp engine (GitHub) and the model you pick.
- **Engine updates:** when the autopilot tests new code, it asks GitHub for the newest llama.cpp release, and
  downloads a newer one at most once a week.

## Troubleshooting

| You see | What to do |
|---|---|
| "needs Node.js 22.19 or newer" | Install the current Node.js LTS from [nodejs.org](https://nodejs.org). |
| "running scripts is disabled on this system" (PowerShell) | Windows blocks `npm.ps1`. Type `npm.cmd` instead of `npm`, or use the one-line installer. |
| "Port 4777 is already in use" | Ruvo is probably already running: open http://localhost:4777. To use another port, set `"port"` in `data/settings.json`. |
| Linux: "missing system libraries" | Run `npm run setup-engine`. It prints the exact `apt`, `dnf`, `pacman` or `zypper` command. |
| No models to choose from | Run `node scripts/setup-engine.mjs --model 9b` (`4b` or `2b` without a graphics card), or put a `.gguf` file in `models/`, then reload the page and pick it in the Engine panel. |
| Answers are slow; a notice says the model is "in system RAM" | Other programs hold video memory. Close the ones the notice names, or pick a smaller model. |
| No GPU, or the GPU driver fails | Ruvo falls back to the CPU on its own and re-checks automatically if the GPU/driver changes (delete `data/fit-cache.json` to force a re-test). A smaller model (1.7B to 4B) keeps it usable. |
| "The task no longer fits the model's context" | Agents need about 16K of context. Free memory (8 GB of RAM or a GPU), or pick a smaller model. |

**Does it need the internet?** Only for web tasks and the first setup. The model runs offline. **Does it need a
cloud account?** No. **macOS?** It isn't tested there. `npm run setup` explains how to point it at your own
llama.cpp (`brew install llama.cpp`).

## How Ruvo compares

| | Main focus | Runs as | Models |
|---|---|---|---|
| **Ruvo** | Errands on the web *and* coding, on your own PC | Native app (Node), Windows and Linux | Local by default; cloud optional, per provider |
| [Open Interpreter](https://github.com/openinterpreter/open-interpreter) | Running code on your computer from a chat | Terminal / Python | Local or cloud |
| [OpenHands](https://github.com/All-Hands-AI/OpenHands) | Software development agents | Web app, Docker sandbox | Local or cloud |
| [AnythingLLM](https://github.com/Mintplex-Labs/anything-llm) | Chatting with your documents (RAG), agent skills | Desktop app or Docker | Local or cloud |
| [Agent Zero](https://github.com/agent0ai/agent-zero) | A general agent with its own Linux computer | Docker container | Local or cloud |

What Ruvo adds is built around making small local models dependable:
- Risky actions need your approval, and that's enforced in code.
- Answers are checked against the pages the agent read.
- Every fixed mistake becomes a graded lesson that future releases must still pass.

## Tech

Node.js (ES modules, Express), a plain HTML/JS web UI, llama.cpp (Vulkan), Playwright and Patchright
(Chromium), WebSockets. Keys are encrypted with Windows DPAPI on Windows and with AES-256-GCM and the system
keyring on Linux.

## License

MIT. See [LICENSE](LICENSE).

<sub>[简体中文](docs/README.zh-CN.md)</sub>
