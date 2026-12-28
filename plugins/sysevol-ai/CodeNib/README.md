<!--
SPDX-FileCopyrightText: 2026 CodeNib Contributors

SPDX-License-Identifier: Apache-2.0
-->

# CodeNib for Claude Code, Codex and Grok Build

Ask about your repository and get answers tied to the exact lines. The plugin
connects Claude Code, Codex or Grok Build to CodeNib, which ranks source for a
question and follows the calls and references that compiler-grade indexers
recorded between files.

```bash
claude plugin marketplace add sysevol-ai/CodeNib
claude plugin install codenib@codenib
```

Codex installs the same plugin:

```bash
codex plugin marketplace add sysevol-ai/CodeNib --sparse .claude-plugin --sparse plugins/codenib
codex plugin add codenib@codenib
```

Grok Build reads it too:

```bash
grok plugin install "sysevol-ai/CodeNib#plugins/codenib"
```

CodeNib itself is a Python package (3.10 or later). Install it once, or let
the plugin run it through `uvx` if you have uv:

```bash
uv tool install "codenib[graph,mcp]"     # or: pipx install "codenib[graph,mcp]"
```

The plugin needs CodeNib 0.2.5 or later. It passes over an older `codenib` on
your path and uses `uvx`; without uv, it tells you to upgrade.

## What it adds

| Component | What it does |
| --- | --- |
| `plugin:codenib:codenib` MCP server | `explore_context`: ranked, verified source windows for a question, plus recorded references once the code graph is ready |
| `/codenib:explain` | Answers how code works, where it lives, or what calls it, citing `path:line` for each claim |
| `/codenib:impact` | Lists the tests a change can reach, with call paths, and runs them (preview, Python only) |
| `/codenib:thread` | Reads a GitHub issue or pull request in one step: discussion, review comments, failing checks, linked threads and the code they point at (preview, CodeNib 0.2.6) |
| `/codenib:setup` | Installs CodeNib and the language providers, and builds the search index and code graph |
| `/codenib:wiki` | Opens the repository's Wiki locally, where you can annotate pages and send questions and change requests to your Claude Code, or sets up publishing it on GitHub Pages |
| Parallel-agent hooks | When agents work in several worktrees of one repository, tells each one what the others are changing: at session start, and when its edits, by tool or shell command, meet another worktree's or will stop `git merge` (CodeNib 0.2.8) |
| Doc updates | Where you turned them on with `codenib docs watch on`, reads each session once it finishes and proposes edits to the repository's own docs for you to review with `codenib docs` |

The agent uses `explain`, `impact` and `thread` on its own when a question
fits; `setup` and `wiki` run only when you ask. In Codex the skills are named
`codenib:explain` and so on.

## Read an issue or pull request in one step

An agent that reads a GitHub thread itself spends a tool call on each piece:
the issue, its comments, the linked pull request, the reviews, the checks, a
log. `/codenib:thread 812` runs `codenib threads show 812`, which prepares all
of it once, with no model, inside a token budget. When the agent returns to
the thread, it gets only what changed.

On 76 pull requests taken over after a review or a failed check, the prepared
context cut Claude Code's input tokens by 45% against reading with `gh`. It
found the files to change about as often (0.80 against 0.83, a gap too small
to tell from chance at that size). See
[Thread context](https://docs.codenib.ai/threads/) for the method and the
commands for following many threads at once.

## Agents in several worktrees

Start an agent in each worktree of a repository and each one learns what the
others are changing, without calling anything: when its session starts, which
other worktrees have changes and what each is working on; when it edits a
function another worktree also changes, or lines that will stop `git merge`,
which one and the command that shows that change, whether it edited with a
tool or a shell command; and, once work is merged, that its own copy of that
code is out of date. A Claude Code session hears about a Codex session in another worktree
and the other way round. The hooks run `codenib work`, which reads git and
calls no model, and stay silent when an agent is alone. Codex runs them after
you trust them in `/hooks`. See
[Parallel agents](https://docs.codenib.ai/work/) for what agents are told and
the `codenib work` commands.

The same hooks keep the repository's docs current, in a repository where you
ran `codenib docs watch on`. When a session ends, or has been quiet for 15
minutes, your own Claude Code or Codex reads it in the background and proposes
edits to `CLAUDE.md`, `AGENTS.md` or `docs/`. The next session tells you when
edits are waiting; nothing is written until you apply it. See
[Doc updates](https://docs.codenib.ai/doc-updates/).

## What happens when it starts

In each Git checkout you open, the MCP server first builds or refreshes
CodeNib's search index, then starts. Indexes are stored under `~/.codenib`;
nothing is written into the checkout. For Python, the code graph is prepared
in the background as soon as the server starts; for other languages, on the
first question that needs references. Run `/codenib:setup` to build the graph
ahead of time. Outside a Git checkout, the server does not start.

The server and its index run locally and call no model. `/codenib:wiki` has
pages written only when you choose it: by your Claude Code, on your plan, or by
a model whose key you give it.

## Network and data

The MCP server reads the checkout and writes CodeNib's index under
`~/.codenib`. It calls no model and needs no key. If `codenib` is not
installed, the plugin runs it through `uvx`, which downloads the `codenib`
package from PyPI. `/codenib:setup` installs CodeNib and language indexers only
when you run it. `/codenib:wiki` sends source to a model only when you
choose model-written pages: to your own Claude Code, or to the provider whose
key you give it. In a local Wiki, a question or
change request you send runs your own `claude` CLI on this machine, with file
tools only; a change runs in a separate git worktree and reaches your working
tree only when you apply it. Notes and tasks are saved under `.codenib/` in the
repository. `/codenib:thread` reads the
issue or pull request from GitHub with your `GH_TOKEN` or signed-in `gh`, and
keeps what it read under `~/.codenib/threads`. The parallel-agent hooks keep what each worktree is working on, including the first prompt of each session, in the repository's `.git/codenib/work/`, where only agents in its other worktrees read it. Doc updates send a finished session's transcript only to your own Claude Code or Codex, and keep the proposed edits under `.codenib/doc-updates/` in the repository. What people wrote in the thread
reaches the agent, as it would if the agent read GitHub itself. The plugin has
no hooks.

The server is started by a Bash script, so on Windows it needs Git Bash or WSL.
See the [CodeGraph guide](https://docs.codenib.ai/codegraph/) for the tools,
their limits, and troubleshooting.
