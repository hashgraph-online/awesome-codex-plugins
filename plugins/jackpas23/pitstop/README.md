# Pitstop for Claude Code

<!-- mcp-name: io.github.jackpas23/pitstop -->

**Keep Claude working when the context window fills.** Give `pitstop focus` one goal. It saves progress and continues from a checkpoint in a fresh session, skipping the wait for a summary at that switch.

For everyday chats, the **Claude Code plugin** offers a [`/compact` alternative](https://jackpas23.github.io/pitstop/claude-code-compact.html). For independent work, the **task queue** gives each job fresh context and keeps the answers on disk.

[![CI](https://github.com/jackpas23/pitstop/actions/workflows/ci.yml/badge.svg)](https://github.com/jackpas23/pitstop/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/pitstop-queue.svg)](https://pypi.org/project/pitstop-queue/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Zero core dependencies](https://img.shields.io/badge/Core_dependencies-0-brightgreen.svg)](pyproject.toml)

[<img src="assets/demo.gif" width="1080" alt="Pitstop for Claude Code keeps a corrected shipment total across a context switch, then queues quotes, meeting notes, receipts, translation, email and code review.">](https://jackpas23.github.io/pitstop/claude-code-long-tasks.html)

[Watch in 24 seconds](https://jackpas23.github.io/pitstop/claude-code-demo.html) · [Step through the demo](https://jackpas23.github.io/pitstop/claude-code-long-tasks.html) · [Try six jobs in your browser](https://jackpas23.github.io/pitstop/) · [Install the plugin](docs/install.md#install-the-claude-code-plugin) · [See the measurements](docs/benchmark.md)

## Quickstart

### One long task across context windows

On Linux or macOS, install Python 3.10+, tmux and Claude Code. Sign in to Claude once. From the folder containing your work, run the following commands.

```bash
uv tool install pitstop-queue
pitstop focus "Reconcile the invoices in receipts/. Save a discrepancy report. Do not send payments."
```

Pitstop opens Claude Code and records each milestone locally. You can use
plain language. Claude handles the checkpoints and Pitstop handles the
switches. No task list, permanent hook installation or manual `/compact` required.

**Skip the summary wait.** At a completed milestone above the token threshold,
Focus restores the goal, corrected facts and next action in a fresh session.
In [three live trials](docs/benchmark.md#one-task-across-context-windows),
all four refreshes took **0.52–1.10 seconds** from milestone report to the
next model request. Claude finished each trial with the correct total and
zero repeated reads. A large step can still trigger native compaction.
If it does, Focus restores the checkpoint alongside Claude’s summary.

**What goes back into context?** Focus reads a local JSON checkpoint. It
keeps the goal, saved facts, latest correction, next step and up to six
recent results in a [bounded brief](docs/focus.md#what-survives). There is
no semantic search. Keep older evidence in files Claude can read.

Run `pitstop focus --list` to find the task, then `pitstop focus --status ID`
to see what Claude recorded. After an interruption, check the files for
unfinished work before running `pitstop focus --resume ID`.

The default limit is 12 milestones per launch. Model usage and normal
permission checks apply. [How it works](docs/focus.md) · [Live test and evidence](docs/benchmark.md#one-task-across-context-windows)

Use `python3 -m pip install pitstop-queue` in a virtual environment if you prefer pip. The CLI includes both Focus and the queue.

### Install the Claude Code plugin for everyday chats

For quick handoffs in your regular `claude` session, install the plugin on Linux or macOS with Python 3.10+ and tmux. Skip the second line if you already use tmux.

```bash
claude plugin install pitstop --marketplace jackpas23/pitstop
tmux new -s work
claude
```

This bundles Pitstop's hook and `/pitstop:pitstop` skill, so a separate PyPI
install is unnecessary for handoffs. An eligible `/compact` starts one continuation turn
using your Claude account. [Plugin setup and limits](docs/install.md#install-the-claude-code-plugin).

### Alternative setup with the CLI

Use this if you want handoffs through the CLI. Skip it if you installed the plugin.
Only one set of hooks should handle each exchange.

```bash
pitstop integrate claude  # one-time user setup after installing the CLI
tmux new -s work
claude
```

If the conversation fits the checkpoint, `/compact` continues automatically.
Pitstop displays a `claude --resume` command for the previous chat. Type
`/pitstop Read PLAN.md and finish the outline.` to give your own instruction
(or `/pitstop:pitstop ...` with the plugin).
Pitstop keeps completed text exchanges within a 10,000-byte checkpoint.
Tool outputs and shell state stay behind. Claude handles compaction when the
checkpoint is incomplete, too large or the tmux pane cannot be verified.
[Setup, removal and limits](docs/install.md#use-pitstop-in-your-usual-claude-code-command)

### One conversation · No persistent integration

With [Claude Code and tmux installed](docs/install.md), run this in your terminal.

```bash
pitstop chat
```

Work as usual. When you want a fresh conversation, type this at the Claude Code prompt.

```text
/pitstop The venue is booked for Friday. Read guests.csv and draft an invitation.
```

Pitstop opens tmux if needed and loads the command for this session.
No queue, configuration file or separate hook installation required. It waits
for an idle prompt, clears the chat and gives Claude the note you wrote.
Claude then continues with your usual permissions.

[Using a custom Claude Code launcher](docs/install.md#use-your-usual-claude-code-launcher)

**What should survive the switch?** Include those facts in the note or point
to a saved file. Pitstop skips the summary step. A native summary remains
useful when decisions only exist in the old conversation. [How to choose](docs/alternatives.md).

### A list of jobs · Try the six-task demo

```bash
pitstop demo
cd pitstop-demo
pitstop list
```

The demo creates a new folder with [six fictional files](examples/everyday/),
local hooks and a ready queue. **No account, Git repository or model calls
needed to try these steps.**

With [Claude Code and tmux installed](docs/install.md), start the queue.

```bash
pitstop run
```

Pitstop opens Claude in tmux and asks it to start. Review the folder and
approve only the actions you want. This step uses your Claude account.
From another terminal in the same folder, `pitstop status` shows progress
and handoff times. Use `pitstop list` to read all six notes.

### Use your own list

In a different folder, put one request per line in `todo.txt` or use
a Markdown checklist like this one in `todo.md`.

```markdown
- [ ] Compare prices and delivery dates in quotes.csv.
- [x] Book the meeting room.
- [ ] Draft a reply to email.txt with both pickup times. Do not send.
```

```bash
pitstop setup todo.md --dry-run
pitstop setup todo.md
pitstop run
```

Only the two unchecked items run. No file handy? Type the tasks directly
with `pitstop setup -t "Summarize notes.md" -t "Translate invite.txt into Spanish"`.
Setup creates local hooks and a new queue. It leaves an existing run intact.

### Customize a workflow

| What you have | What to try in a new folder |
| --- | --- |
| A list of interview files | `pitstop setup files.txt --prompt-template "Extract three themes from {item}."` |
| A house style for every draft | `pitstop setup requests.txt --briefing-file style.md` |
| A script that emits one job per line | `python3 jobs.py \| pitstop setup -` |
| Different prompts and fields per task | `pitstop setup tasks.json` or `pitstop setup jobs.jsonl` |
| A dashboard or another tool | Read `pitstop status --json` for counts and timings, or `pitstop list --json` for results. |

[Customize a queue](docs/install.md#customize-a-queue) · [Add hooks to an existing setup](docs/install.md#wiring-the-hook) · [More recipes](examples/)

## What can I use Pitstop for?

Working across tools? [Pitstop Brief](docs/install.md#read-a-handoff-with-pitstop-brief)
lets GitHub Copilot CLI, Codex, Grok Build or Gemini CLI review a task or a paused Claude Code
checkpoint. For example, check which invoices Claude has reconciled before
you pick up the report in another editor.

| Goal | What to run |
| --- | --- |
| Finish a research report across sessions | `pitstop focus "Compare the papers in sources/. Save citations and draft the report."` |
| Audit expenses without losing corrections | `pitstop focus "Find duplicate receipts. Keep the exceptions in approved.csv. Do not submit anything."` |
| Migrate code one module at a time | `pitstop focus "Migrate the modules in PLAN.md. Preserve the public API and run tests after each change."` |
| Pick up a decision from a previous chat | In the plugin, use `/pitstop:pitstop We chose Oak Print at $84. Draft the order. Do not send it.` |
| Batch translations, draft replies and review a patch | [Preview the six-task example](examples/everyday/) or [bring your own checklist](examples/). |

[Setup and removal](docs/install.md) · [Compare workflows](docs/alternatives.md) · [Discussions](https://github.com/jackpas23/pitstop/discussions)

## How much context does Pitstop save?

**How long does a switch take?** In [two live comparisons](docs/benchmark.md#live-task-switches)
after reading a CSV, Claude answered an unrelated question in about **4 seconds**
with `/pitstop` and **30–39 seconds** with `/compact` followed by the question.
The question needed no earlier context. Timings vary with the conversation and model.

**Six tasks, five automatic clears, six saved notes.** Pitstop keeps prior
answers out of the next brief. In a [regression test](tests/test_machine.py),
adding **1 MB of notes** to the first five jobs added **zero bytes** to the
sixth handoff and brief. [Run the experiment](https://nbviewer.org/gist/jackpas23/837c2d002015105538472d4bcb23421a/pitstop-queue.ipynb) to inspect the exact text. In the sample queue, 0.1.9 also sends **37% less
brief text** than 0.1.8, measured in UTF-8 bytes.

Clearing unrelated work can save input tokens. You still pay for new prompts,
tools and any project instructions Claude loads. A long task can still compact.
[Estimate the difference for your queue](https://jackpas23.github.io/pitstop/#savings)
or [reproduce the measurements](docs/benchmark.md).

| Workflow | Best time to use it |
| --- | --- |
| Native queued message | Add a detail to the current request while Claude is working. |
| Native `/compact` | Preserve earlier decisions while you keep working on one problem. |
| **`pitstop focus`** | Carry one goal across many steps, skip summary requests at checkpoints and resume after interruptions. |
| Manual `/clear` | Switch topics once. You supply the next instructions. |
| **Direct Pitstop integration** | Turn `/compact` into a bounded handoff and continue unfinished work automatically. |
| **`/pitstop`** | Start fresh with one instruction or a pointer to your saved work. |
| **Pitstop queue** | Switch repeatedly. Set the order once, reuse your rules, skip summary requests and keep a record of each outcome. |
| `claude -p` in a loop | Run jobs from a script with no interactive terminal. |
| `/batch` | Run independent code changes in parallel across Git worktrees. |

[Compare workflows](docs/alternatives.md) · [Review pull requests](examples/pr-review.md) · [Migrate files](examples/type-hints.md) · [Update dependencies](examples/dependency-bump.md)

## How does it work?

Pitstop waits for a recorded outcome and an idle prompt in the pane it owns.
It sends `/clear`, waits for a new session ID and then sends one short line.

```text
pitstop: 7a2f91ab. Run `pitstop brief` and follow it.
```

The brief contains the current task, its data and your shared instructions.
The queue, notes, statuses and attempt counts live in `.pitstop/run.json`.
Keep this file private. A new conversation can still read the same files
and project instructions. If a later job needs a result, save it to a file
and name it in the next prompt.

An agent that finishes a turn without recording an outcome leaves the task
open. If a clear is due, Pitstop holds back the next brief until the switch.
If the prompt is busy, unreadable or already contains text, Pitstop waits.
See [how the handoff works](docs/how-it-works.md) for the checks behind each step.

<details>
<summary>Try both sides of a handoff yourself, without tmux or a model</summary>

### Try the queue without Claude Code

Run this in a shell. You play the agent for the first task, then inspect the
next brief and the saved note. It uses a temporary folder and needs no Git
repository, model access, hooks or tmux.

```bash
(
  unset TMUX TMUX_PANE
  cd "$(mktemp -d)" || exit 1
  pitstop init --briefing "Keep each answer to one sentence."
  pitstop add "Invitation" --prompt "Translate 'See you Friday' into Spanish."
  pitstop add "Meeting" --prompt "Who owns this action? Maya will book the hall."
  pitstop start
  pitstop done --note "Nos vemos el viernes."
  pitstop brief
  pitstop list
)
```

Look for **task 2 of 2** and **1 settled**. The meeting brief has your
one-sentence rule. The Spanish answer stays in the task list. In this example
you move through the queue manually.

</details>

## Commands

| Command | What it does |
|---|---|
| `pitstop chat` | Open Claude Code with the session-only `/pitstop` command |
| `pitstop integrate claude --auto` | Add direct `/compact` and turn-boundary handoffs to your usual Claude Code launcher |
| `pitstop demo` | Prepare six sample tasks in a new `pitstop-demo` folder |
| `pitstop setup <file>` | Create local hooks and a queue from your own list. Use `--dry-run` to preview |
| `pitstop run` | Launch Claude Code interactively and begin an idle queue |
| `pitstop init` | Start a run, optionally with a standing briefing |
| `pitstop add <title> --prompt <text>` | Append one task |
| `pitstop load <file>` | Append a checklist, JSON, JSONL or plain lines with an optional `--prompt-template` |
| `pitstop start` | Print the first brief and begin, no clear needed |
| `pitstop brief` | Print the current brief, which is what the agent reads |
| `pitstop done <id> --note <text>` | Settle a task and trigger the next lap |
| `pitstop defer <id> --reason <text>` | Park a task for another attempt |
| `pitstop fail <id> --note <text>` | Settle as failed and move on |
| `pitstop status` / `pitstop list` | See where the run is |
| `pitstop doctor` | Check every precondition and say which one is unmet |
| `pitstop reset --phase <phase>` | Clear an error and re-arm |

## FAQ

### How is this different from queuing prompts in Claude Code?

[Queue a message in Claude Code](https://code.claude.com/docs/en/interactive-mode#queue-messages-while-claude-works)
when you want to add something to the current conversation. For example,
ask Claude to make the invitation more formal while it writes the draft.
For a separate job like checking receipts, Pitstop waits for a recorded
outcome, clears the conversation and delivers the next brief from disk.

### Can I replace `/compact` in an ongoing project?

Install the plugin or run `pitstop integrate claude`, launch Claude inside tmux
and use `/compact` after a complete exchange. Pitstop can skip the summary
when the recorded text fits. [Compare what carries over](https://jackpas23.github.io/pitstop/claude-code-compact.html).
For an exact next step, use `/pitstop We picked Oak Print. Read quotes.csv and
draft a purchase request.` If the earlier backstory matters, put it in a file
or use native compaction when Pitstop has no safe checkpoint. After a successful
manual summary, Pitstop submits one continuation in the same verified pane.
Submitting your own request first cancels the pending continuation. Background
auto-compaction never triggers this extra turn.

### How do I stop Claude Code from auto-compacting?

For one session, `pitstop chat --auto` can clear **before the next user turn**
after a single completed exchange at 160,000 recent tokens. It carries the
new request along. The threshold cannot tell whether you changed tasks.
With earlier turns or a resumed conversation Pitstop leaves the chat intact.
Claude Code can still auto-compact **during** a large turn. If a task reaches
the context limit, split it into smaller pieces. See
[Claude Code's environment variables](https://code.claude.com/docs/en/env-vars).

### When should I use `/clear`, `/compact` or `/batch`?

Use `/clear` to start unrelated work. Use `/compact` to continue a long
conversation with a summary. Use `/batch` for parallel changes in separate
worktrees. Pitstop automates repeated `/clear` calls for a sequential queue
you can watch and steer in one pane. [Compare workflows](docs/alternatives.md).

### Can I monitor a Claude Code queue from another app?

Use the [read-only MCP server](docs/mcp.md) to ask how many jobs finished
or whether a handoff is pending. By default the app gets progress without
task text. You can opt in to share the current title and prompt.
To try it with six sample jobs, [connect Cline to a local queue](llms-install.md).

### Does this work with Codex, GitHub Copilot CLI, Grok Build or Gemini CLI?

Yes, for read-only handoffs. With `pitstop-queue` installed, add
[Pitstop Brief](docs/install.md#read-a-handoff-with-pitstop-brief)
to the client you use.

```bash
# Codex CLI
codex plugin marketplace add jackpas23/pitstop
codex plugin add pitstop-brief@pitstop-tools

# Gemini CLI
gemini extensions install https://github.com/jackpas23/pitstop --ref main

# GitHub Copilot CLI
copilot plugin marketplace add jackpas23/pitstop
copilot plugin install pitstop-brief@pitstop-tools

# Grok Build (review the source before granting trust)
grok plugin install jackpas23/pitstop --trust
```

Ask for the current Pitstop assignment or give a Focus ID. Automatic
continuation and the `/compact` integration still require Claude Code.

### My run is stuck. What now?

Check `pitstop status` for the phase and last error. Ask Claude to run
`pitstop doctor --scope local` if you used the local quickstart. Match the
scope to your installation. Check the queue with `pitstop list` before
using `pitstop reset` to re-arm it.

## Documentation and support

- [Install and remove hooks](docs/install.md) and [try a worked example](examples/)
- [How the handoff works](docs/how-it-works.md) and [design notes](docs/design.md)
- [Measure a run](docs/benchmark.md) and [compare alternatives](docs/alternatives.md)
- [Ask a question](https://github.com/jackpas23/pitstop/discussions) or [report a bug](https://github.com/jackpas23/pitstop/issues/new/choose)
- [Contribute](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Releases](docs/releasing.md) · [MIT license](LICENSE)
