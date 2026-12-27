<!-- Figures are served from cocoindex-io/blobs (public/github/cocomem); the generator is in its _diagrams-src/cocomem-readme. The logo is assets/cocomem-logo.svg, served from the same place. -->
<!-- mcp-name: io.github.cocoindex-io/cocomem -->
<p align="center">
  <img src="https://cocoindex.io/blobs/github/cocomem/cocomem-logo.svg" alt="cocomem: coco in a space helmet" width="140"/>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/cover-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/cover-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/cover-light.svg" alt="After a compaction. Left: the agent alone has a summary in place of the earlier turns and cannot say why the merge queue failed. Right: with cocomem every turn is still on disk, and the agent reads the one it needs back." width="880"/>
  </picture>
</p>

<h1 align="center">The log <em>is</em> the memory.</h1>

<p align="center">
  <b>cocomem gives Claude Code, Codex, Gemini CLI, opencode, Cursor and Antigravity search over their own session history, fast and reliable. 2.4 - 4.7x answers right </b><br/>
  <sub>Nothing to curate &nbsp;·&nbsp; no model &nbsp;·&nbsp; runs on your machine</sub>
</p>

<p align="center">
  <a href="https://github.com/cocoindex-io/cocomem" title="Star cocomem on GitHub"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/star-btn-dark.svg"><source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/star-btn-light.svg"><img src="https://cocoindex.io/blobs/github/cocomem/star-btn-light.svg" alt="Star cocomem on GitHub" height="36"/></picture></a>
</p>

<p align="center">
  <a href="https://pypi.org/project/cocomem/"><img alt="pypi" src="https://img.shields.io/pypi/v/cocomem?style=flat-square&labelColor=1c1917&color=44403c&label=pypi"/></a>
  <a href="https://pepy.tech/projects/cocomem"><img alt="downloads" src="https://img.shields.io/pepy/dt/cocomem?style=flat-square&labelColor=1c1917&color=44403c&label=downloads"/></a>
  <img alt="python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-44403c?style=flat-square&labelColor=1c1917"/>
  <a href="https://opensource.org/licenses/Apache-2.0"><img alt="license Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-44403c?style=flat-square&labelColor=1c1917"/></a>
  <a href="https://discord.com/invite/zpA9S2DR7s"><img alt="discord" src="https://img.shields.io/discord/1314801574169673738?style=flat-square&labelColor=1c1917&color=44403c&label=discord"/></a>
  <a href="https://glama.ai/mcp/servers/cocoindex-io/cocomem"><img alt="MCP server on Glama" src="https://img.shields.io/badge/MCP-Glama-44403c?style=flat-square&amp;labelColor=1c1917"/></a>
</p>

<p align="center">
  <sub><a href="https://cocoindex.io/blogs/cocomem/">Announcement</a> &nbsp;·&nbsp; <a href="https://cocoindex.io">cocoindex.io</a> &nbsp;·&nbsp; <a href="https://discord.com/invite/zpA9S2DR7s">Discord</a> &nbsp;·&nbsp; <a href="https://x.com/cocoindex_io">X</a></sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/stats-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/stats-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/stats-light.svg" alt="2.4 to 4.7 times more questions answered right · already on disk: Claude Code and Codex log every turn · no model: SQLite with FTS5, no vector database · local: runs on your machine" width="880"/>
  </picture>
</p>

<br/>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/terminal-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/terminal-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/terminal-light.svg" alt="Animated terminal: `cocomem search merge queue failed` returns three ranked hits with session addresses, kinds and ages; `cocomem read 3f9a1c2b:212` prints the records around the hit." width="880"/>
  </picture>
</p>

<br/>

## Why cocomem

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/pillars-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/pillars-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/pillars-light.svg" alt="Three cards: Nothing to curate — the agent's own log is the memory; Survives compaction — the agent reads its earlier turns back; Local, no model — SQLite with FTS5, no vector DB, no cloud." width="880"/>
  </picture>
</p>

Claude Code and Codex already write every prompt, answer, tool call and tool result to disk. They just never read it back. In our benchmark runs, Claude Code alone opened its own logs in at most a third of the runs, and almost never on long histories. The rest of the time it answered as if the past had never happened.

cocomem indexes those logs on your machine, with no model and nothing for you to write down, and the agent searches them itself. Memory systems that extract facts or write summaries decide at write time what a future question will need, and lose the rest. Searching the raw log defers that decision to query time. [The bitter lesson for agent memory](https://hatchery.build/blog/the-bitter-lesson-for-agent-memory) found that an agent with SQL and full-text search over its own event log "sets the Pareto frontier on cost and accuracy". cocomem is that idea, packaged for coding agents.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/compaction-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/compaction-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/compaction-light.svg" alt="Two timelines of turns. In the agent's context, a compaction squashes the first ten turns into a summary and keeps the last four. On disk, every turn stays in the log; a magnifier sweeps it and an arrow reads an earlier turn back into the agent." width="880"/>
  </picture>
</p>

## Benchmarks

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/numbers-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/numbers-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/numbers-light.svg" alt="2.4 to 4.7 times more questions answered right. A chart of score against median cost per run for Opus 5.5 on four benchmarks: alone, with cocomem, and told where the logs are. With cocomem the score sits by the hinted agent's at half to nine tenths of its cost." width="880"/>
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/bench-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/bench-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/bench-light.svg" alt="Bar chart for Sonnet 5.5 and Opus 5.5 on LongMemEval V1-S, V1-M, BEAM 1M and BEAM 10M: Claude Code alone scores 18 to 38 percent of the maximum; with cocomem it scores 59 to 97 percent." width="880"/>
  </picture>
</p>

The gain holds for both models on all four benchmarks. Against an agent told in the prompt exactly where the raw logs are, Opus 5.5 with cocomem scores about the same on three of the four at **half to nine tenths** of the cost per run, and Sonnet 5.5 trails the hinted agent by more as the history grows.

<details>
<summary><b>Exact numbers</b> — score and median cost per run</summary>
<br/>

LongMemEval scores are correct answers out of 60. BEAM scores are the official 0–1 score over 100 questions. Each question ran three times; the score is the mean, the cost the median per run.

| Benchmark | Model | Claude Code alone | with cocomem | told where the logs are |
|---|---|---|---|---|
| LongMemEval V1-S (about 50 sessions) | Sonnet 5.5 | 12.0 · $0.008 | **56.3** · $0.020 | 56.3 · $0.033 |
| | Opus 5.5 | 22.7 · $0.016 | **58.0** · $0.049 | 58.3 · $0.055 |
| LongMemEval V1-M (10× the history) | Sonnet 5.5 | 11.7 · $0.008 | **54.0** · $0.025 | 56.3 · $0.042 |
| | Opus 5.5 | 22.3 · $0.016 | **57.3** · $0.065 | 57.7 · $0.074 |
| BEAM 1M (about 1M tokens of history) | Sonnet 5.5 | 0.283 · $0.009 | **0.693** · $0.053 | 0.737 · $0.088 |
| | Opus 5.5 | 0.313 · $0.018 | **0.739** · $0.120 | 0.741 · $0.187 |
| BEAM 10M (about 10M tokens) | Sonnet 5.5 | 0.183 · $0.009 | **0.589** · $0.056 | 0.685 · $0.104 |
| | Opus 5.5 | 0.220 · $0.017 | **0.673** · $0.121 | 0.713 · $0.239 |

The histories were saved as Claude Code session files. The prompt mentioned an earlier conversation but gave no path to the logs. `CLAUDE.md` files and auto memory were off, so the logs were the only history. Runs used cocomem 0.1.2 and Claude Code headless, with Sonnet 5.5 and Opus 5.5 at high effort. Section 18 of [specs/benchmark_plan.md](https://github.com/cocoindex-io/cocomem/blob/main/specs/benchmark_plan.md) has the 95% intervals, and the harness is in [`bench/longmemeval/`](https://github.com/cocoindex-io/cocomem/tree/main/bench/longmemeval). The [announcement post](https://cocoindex.io/blogs/cocomem/) walks through the results; its cost ratios are geometric means per question, which put cocomem at 0.5 to 0.8× the hinted agent's cost with Opus 5.5, while the ratios above use the medians in this table.

</details>

## Get started

You need Python 3.11 or later, on macOS or Linux.

```bash
uv tool install cocomem
cocomem init
```

`init` finds your agents' session folders, builds the index, starts a background process that keeps it current, and offers to connect your agents.

| Agent | Sessions read from | `cocomem install <agent>` adds |
|---|---|---|
| Claude Code (`claude-code`) | `~/.claude/projects` | A skill, and two hooks in `settings.json` |
| Codex (`codex`) | `~/.codex/sessions` and `archived_sessions` | An MCP server in `config.toml`, a section in `AGENTS.md` |
| Gemini CLI (`gemini-cli`) | `~/.gemini/tmp/*/chats` | An MCP server in `settings.json`, a section in `GEMINI.md` |
| opencode (`opencode`) | `~/.local/share/opencode/opencode.db` | An MCP server and an instructions file in `~/.config/opencode` |
| Cursor (`cursor`) | Cursor's `globalStorage/state.vscdb` | An MCP server in `~/.cursor/mcp.json`, a skill in `~/.cursor/skills` |
| Antigravity (`antigravity`) | `~/.gemini/antigravity/brain/*/.system_generated/logs` | An MCP server in `~/.gemini/config/mcp_config.json`, a skill in `~/.gemini/config/skills`, a section in `GEMINI.md` |

cocomem only reads these logs and databases. Sessions kept in a database (opencode, Cursor) are checked for changes every second. The benchmarks above were run with Claude Code.

<details>
<summary><b>Or install it as a plugin or extension</b></summary>
<br/>

These add what `cocomem install <agent>` adds, so use one or the other. The `cocomem` command itself still comes from `uv tool install cocomem`, and `cocomem init` builds the index.

| Agent | Command | Adds |
|---|---|---|
| Claude Code | `/plugin install cocomem --marketplace cocoindex-io/cocomem` | The skill and the two hooks |
| Codex | `codex plugin marketplace add cocoindex-io/cocomem`, then pick cocomem in the plugin directory | The MCP server and the skill |
| Gemini CLI | `gemini extensions install https://github.com/cocoindex-io/cocomem` | The MCP server, the instructions and the skill |

</details>

<details>
<summary><b>Or run it in Docker</b></summary>
<br/>

The image holds cocomem, its index and the MCP server; your agents' session folders come in as read-only mounts at the places the agents keep them:

```bash
docker build -f docker/Dockerfile -t cocomem .
docker run -i --rm \
  -v ~/.claude:/root/.claude:ro \
  -v ~/.codex:/root/.codex:ro \
  -v ~/.gemini:/root/.gemini:ro \
  -v cocomem-data:/var/cocomem \
  cocomem
```

Mount only the folders you have; for opencode mount `~/.local/share/opencode` at `/root/.local/share/opencode`, and for Cursor its `User/globalStorage` folder at `/root/.config/Cursor/User/globalStorage`. The first start indexes the mounts before the server answers, and later starts reuse the index in the `cocomem-data` volume. That `docker run` line is an MCP server of type stdio for any agent, and any other cocomem command runs the same way, for example `docker run --rm -v ... cocomem search --all "retry logic"`.

</details>

Then ask about earlier work in your usual prompt:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/ask-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/ask-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/ask-light.svg" alt="In Claude Code: the question Why did we add the retry logic in src/client.py? The agent runs cocomem search retry --file src/client.py, gets three hits, and answers that the merge queue dropped the first request when e2e ran cold, citing records 3f9a1c2b:212 and 3f9a1c2b:230." width="880"/>
  </picture>
</p>

The agent searches, finds the earlier session, and answers with the records it came from. You can run the same commands yourself.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/flow-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/flow-light.svg">
    <img src="https://cocoindex.io/blobs/github/cocomem/flow-light.svg" alt="Architecture: Claude Code and Codex session files are watched live, parsed by an adapter per agent and normalised into turns with secrets redacted, by one cocomem daemon, the only writer. It fills a SQLite store with sessions, events (FTS5), turns, file_touches, commands and links. The cocomem CLI and MCP server read it read-only for the agent." width="880"/>
  </picture>
</p>

- **One writer.** A background daemon watches the session folders (and polls the databases of opencode and Cursor), parses each session with an adapter for its agent, and writes rows to one SQLite database under `~/.cocomem`. It starts on first use and stops after three idle hours.
- **Incremental.** Built on [CocoIndex](https://github.com/cocoindex-io/cocoindex): an ultra performant incremental process engine that materialize over unstructured data like sessions, codebase, meeting notes. Only process what changed for both source and code, and adapts to agent speed.
- **Plain text, labeled.** Every event keeps its kind: `prompt`, `answer`, `tool_call`, `tool_result`. Search ranks what people and agents said above tool output. Known secret formats are replaced with `[redacted]`, in `read --raw` too; long tool output is cut at 4,000 characters, and `read --raw` still shows it whole.
- **Full-text search and SQL.** No embeddings, no vector database. FTS5 over the events, and read-only SQL over all six tables.
- **Your agent's tools.** The CLI, an MCP server (`cocomem mcp`), a skill, and two Claude Code hooks: a brief at session start and a pointer after compaction. Other agents get the MCP server with instructions on when to use it.

## Search and read your history

Commands cover the project of your current directory. Add `--all` for every project. A project is one git repository, across all its worktrees and clones.

```bash
cocomem search merge queue failed        # ranked hits; all words must match
cocomem read 3f9a1c2b:212                # that record and three on each side
cocomem read 3f9a1c2b                    # a session's header and its turns
cocomem search '"exit code 137"'         # a phrase
cocomem search retry --file src/client.py        # turns that touched this file
cocomem search retention --kind prompt --sort newest   # what you said last about it
cocomem search --instructions            # your prompts worded as rules
cocomem sessions --file src/client.py    # which sessions changed this file
cocomem brief                            # recent work, edited files, commands that work
cocomem query "<SQL>"                    # read-only SQL; `cocomem describe` lists the tables
```

Every hit has an address, `<session>:<seq>`, a kind, a time and the session title. Your earlier prompts can hold instructions that still apply ("use pnpm", "keep commits small"); the brief and the skill tell the agent to check them on the topic of a new request. Everything else it finds is a record, not an order, and every result says which it is.

## Your data

- **The index follows the source.** cocomem keeps no copy of your logs. When an agent deletes a session, cocomem forgets it, so each agent's own retention (Claude Code: `cleanupPeriodDays`) sets how far back you can search.
- **Leave things out** with `cocomem exclude add path '~/private/*'`, `exclude add project <id>` or `exclude add session <id>`. The session files are never touched.
- **Everything is under `~/.cocomem`**, readable only by you. `cocomem reindex` throws the index away and builds it again.
- **Telemetry.** cocomem sends nothing of its own. CocoIndex sends a few anonymous usage events when the daemon starts, except a daemon started through the plugin's `mcp.json` (Hermes, Codex plugin installs), which turns them off; its [telemetry page](https://cocoindex.io/docs/about/telemetry/) says what they contain and how to turn them off.

## Manage your setup

```bash
cocomem status | doctor                  # background process, sources, index; check the setup
cocomem sources list|add|remove|enable|disable
cocomem install|uninstall <agent>        # claude-code, codex, gemini-cli, opencode, cursor, antigravity
cocomem daemon status|stop|restart|install|uninstall
```

Not yet: Windows, GitHub Copilot, the Cursor CLI.

## Development

```bash
uv sync
uv run pytest               # about a minute; starts real daemons in temporary folders
uv run ruff check && uv run mypy src
```

See [`specs/`](https://github.com/cocoindex-io/cocomem/tree/main/specs) for the [proposal](https://github.com/cocoindex-io/cocomem/blob/main/specs/product_proposal.md), [design](https://github.com/cocoindex-io/cocomem/blob/main/specs/design.md), [testing plan](https://github.com/cocoindex-io/cocomem/blob/main/specs/testing_plan.md) and [observed log formats](https://github.com/cocoindex-io/cocomem/blob/main/specs/session_formats.md).

<br/>

<p align="center">
  <a href="https://github.com/cocoindex-io/cocomem" title="Star cocomem on GitHub"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cocoindex.io/blobs/github/cocomem/appreciate-star-dark.svg"><source media="(prefers-color-scheme: light)" srcset="https://cocoindex.io/blobs/github/cocomem/appreciate-star-light.svg"><img src="https://cocoindex.io/blobs/github/cocomem/appreciate-star-light.svg" alt="Appreciate a star if you like it: the cursor clicks the Star button for cocoindex-io/cocomem and the star fills." width="620"/></picture></a>
</p>

## Community & Support
- Discord: Join the community on [discord](https://discord.com/invite/zpA9S2DR7s)
- Privacy: See the [telemetry](https://cocoindex.io/docs/about/telemetry/) docs for what anonymous usage data cocoindex collects and how to opt out.
- Social: we are on [x](https://x.com/cocoindex_io).

## License

Apache-2.0 · built with ❤️ on [CocoIndex](https://github.com/cocoindex-io/cocoindex)

## Acknowledgement

The idea comes from [The bitter lesson for agent memory](https://hatchery.build/blog/the-bitter-lesson-for-agent-memory) by Arjun Kumar at Hatchery. We like it: it makes sense, plain and simple.

Whatever a specialised memory system holds was derived from the sessions in the first place. A memory store, or a dreaming pass that consolidates one, keeps some of what the sessions already contain and drops the rest. Once the model is strong enough, it can work that out from the raw sessions on its own. So give the model a database and a simple, robust materialisation of its sessions into it, and get out of the way.
