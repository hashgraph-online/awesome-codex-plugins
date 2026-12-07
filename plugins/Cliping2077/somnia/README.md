# Somnia

### Your AI coding agent forgets what you told it last week. Somnia remembers it, locally.

<img src="https://cliping2077.github.io/somnia/somnia-sleep-demo.gif" alt="Animated Somnia sleep indicators across DeepSeek Harness, Claude, Codex, Gemini, and Universal" width="560" />

<sub>While your agent is idle, Somnia tidies its memories in the background, and the client shows it napping. Type anything and it wakes up.</sub>

Some of your project's rules only ever exist in conversation: "we use pnpm, never npm", "don't hand-edit the generated files". Somnia captures them as you say them, keeps them in a folder on your computer with the quote they came from, and puts them back in front of the agent in later sessions. There is no rules file to write or keep up to date.

```sh
npx github:Cliping2077/somnia install
```

Works with **Claude Code · Codex · Gemini CLI · Cursor · Windsurf · DeepSeek Harness** and any MCP client. Needs Node.js 22+. By default Somnia calls no model and sends nothing anywhere (DeepSeek Harness uses the model you picked there). The installer lists every file it would change and asks first. In Claude Code and Codex, add `--hooks` for the automatic behavior in the demo below (see [Quick Start](#quick-start)).

[简体中文](README.zh.md) · **[✦ Interactive 3D Dream Galaxy](https://cliping2077.github.io/somnia/#en)** · [npm](https://www.npmjs.com/package/@cliping2077/somnia) · [![Somnia on Glama](https://glama.ai/mcp/servers/Cliping2077/somnia/badges/score.svg)](https://glama.ai/mcp/servers/Cliping2077/somnia)

<img src="docs/media/demo.gif" alt="Demo in three steps. 1: in session 1 the user types 'Always use pnpm in this project, never npm'. 2: the Dream Journal consolidates it into the memory 'This project uses pnpm. Never run npm or npx.' with the user's sentence as its source quote. 3: in a later session Somnia's hook adds that memory to the agent's context and the agent runs pnpm install." width="760" />

<sub>**What the demo shows.** Session 1: you state a rule. After the idle time (10 minutes by default) or one click on *Consolidate*, Somnia turns it into a memory that keeps your sentence as its source. Session 2: Somnia's hook puts the memory into the agent's context before it starts. The hook, the Dream Journal and the context block are Somnia's real output. The model that answers the consolidation request is a local stand-in, and the agent's `pnpm install` line is scripted, so the demo needs no paid call. Rebuild it with `node docs/media/demo/build.mjs`.</sub>

## Does it help?

We ran a small experiment. Three earlier sessions in which the user states eight house rules (pnpm only, never hand-edit generated files, add a CHANGELOG line for every user-facing change, and so on), then six new coding tasks that never mention the rules. Each task ran 3 times in four setups, so 18 runs each, all with `deepseek-flash`:

- **A:** no memory.
- **B:** Somnia's memory, built from the three earlier sessions.
- **C:** the same eight rules written by hand in an `AGENTS.md`, no Somnia.
- **D:** the `AGENTS.md` and Somnia together.

| | A: no memory | B: Somnia | C: `AGENTS.md` | D: both |
| --- | ---: | ---: | ---: | ---: |
| Rule violations (8 checks × 18 runs) | 27 | 5 | 2 | 4 |
| Runs with zero violations | 1/18 | 13/18 | 16/18 | 14/18 |
| Hidden functional tests passed | 18/18 | 18/18 | 18/18 | 18/18 |
| Agent input tokens (18 calls) | 33,090 | 44,007 | 40,740 | 51,657 |

**How to read it.** A rules file you have written already covers the rules you have written down, and in this run it did slightly better than Somnia alone (2 violations against 5). Adding Somnia on top of the file did not improve on the file (4 against 2). Somnia is for the rules you only said in conversation and never wrote down: it captured them automatically, with no file to maintain, and the agent with its memory broke 5 rules where the agent with no memory broke 27.

**Limits.** This is one small synthetic repo (14 files) with rules and tasks we wrote ourselves, so read it as "Somnia carried these stated rules into later sessions", not as a productivity number or a benchmark. The agent is a stripped-down single-call agent with no tool loop that never sees test output; a real agent that runs tests might catch some of these mistakes itself. It is 18 runs per setup with one model at temperature 0.7, and A/B were run in a different session and price window than C/D, so treat small gaps as noise. Memory also costs input tokens (B used about 33% more than A). Most of what A got wrong was `npm test` instead of `pnpm test`, plus missing CHANGELOG lines and hand edits to a generated file. The 5 violations that remained with Somnia were 3 edits to a generated file (the agent also ran the generator) and 2 missing CHANGELOG lines on a test-only task. The repo's own test suite passed 16 to 17 of 18 times in every setup, and the failures came from tests the agents wrote, not from the rules. Setup, scorer, raw answers and the rerun command: [`eval/ab-lab` at commit `8e5fb29` on the `ab-experiment` branch](https://github.com/Cliping2077/somnia/tree/8e5fb29/eval/ab-lab).

## Quick Start

Requires Node.js 22+. One command detects the AI clients on your computer, lists the files it would change, and asks before it installs anything:

```sh
npx github:Cliping2077/somnia install
```

### First 5 minutes

1. **Install.** Run the command above, choose your client, read the file list, and confirm. Then restart the client.
2. **Use it.** Work as usual. Ask your agent to remember something, for example "remember that this project uses pnpm, not npm", and later ask what it remembers about the project. The agent reads and writes memories through Somnia's `memory` tool.
3. **Look at it.** Run `npx github:Cliping2077/somnia ui` to open the Dream Journal on your computer. It shows each memory with its scope and, for consolidated memories, the quote it came from. You can pin, share with other clients, or remove memories, select several at once, and restore earlier snapshots.
4. **Know what leaves your computer.** By default nothing does, except with DeepSeek Harness, which uses the model you picked there. Consolidating idle conversations automatically needs a model that you turn on yourself. See [Privacy and data flow](#privacy-and-data-flow).

<details>
<summary><strong>Other install options</strong> (one client, plugin marketplaces, MCP config, ZIP downloads)</summary>

Install directly for a specific client (`claude`, `codex`, `gemini`, `dsh`, `cursor`, `windsurf`):

```sh
npx github:Cliping2077/somnia install --host claude --hooks
gemini extensions install https://github.com/Cliping2077/somnia
```

Claude Code plugin marketplace:

```text
/plugin marketplace add Cliping2077/somnia
/plugin install somnia@somnia-marketplace
```

Any MCP client that runs local stdio servers, from npm ([`@cliping2077/somnia`](https://www.npmjs.com/package/@cliping2077/somnia)):

```json
{ "mcpServers": { "somnia": { "command": "npx", "args": ["-y", "@cliping2077/somnia"] } } }
```

- **DeepSeek Harness standalone bundle**: [Download `somnia-dsh.zip`](https://github.com/Cliping2077/somnia/releases/latest/download/somnia-dsh.zip), extract it, and select the `dsh-memory` folder in **Plugins → Install local bundle** ([DSH guide](docs/install-dsh.md)).
- **Offline multi-client ZIP**: [Download `somnia-multi-client.zip`](https://github.com/Cliping2077/somnia/releases/latest/download/somnia-multi-client.zip) (includes Windows `install-windows.cmd`, macOS `install-macos.command`, Linux `install.sh`, and Chrome/Edge `packages/web-sleep` extension).
- **Dream Journal Web UI**: `npx github:Cliping2077/somnia ui` (add `--lang zh-CN` for Chinese).
- **Optional semantic recall** (off by default): `npx github:Cliping2077/somnia semantic on` (or `npx -y @cliping2077/somnia semantic on`) downloads a small embedding model once (~31 MB, stored in `~/.somnia/models`) so recall can also find memories that use related words. It runs on your computer and nothing leaves it; the download is the only network use. Turn it off with `semantic off`; if the model is missing, Somnia falls back to keyword search. It is weak for Chinese. Behind a proxy, set `HTTPS_PROXY` and `NODE_USE_ENV_PROXY=1` for the download. Details: [docs/semantic-recall.md](docs/semantic-recall.md).

</details>

## Privacy and data flow

- Memories, episodes, snapshots, and reports are plain files under `~/.somnia/memory` (or the folder you pass with `--dir`). Somnia has no server of its own.
- By default no model is called, so nothing is sent anywhere. The installer prints this notice, the MCP server prints one on stderr when a model is enabled, and the Dream Journal shows which case applies at the top of the page.
- **A model is used only if you turn one on.** `--provider env` (for `somnia mcp` and `somnia ui`) sends selected conversation excerpts and your existing memories to the provider behind the API key in your environment (`SOMNIA_API_KEY`, `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`). `--sampling` asks your MCP client's own model instead. To pick a different model only for consolidation, set `SOMNIA_CONSOLIDATION_MODEL` (see [docs/consolidation-cost.md](docs/consolidation-cost.md)).
- **DeepSeek Harness is different.** Its adapter consolidates with the model you selected in Harness. If that is a remote provider, selected excerpts and memory entries are sent to it.
- Common secrets, emails, and card numbers are redacted before anything is stored, but the filter is best-effort. Treat the store and its archives as sensitive.

## What Somnia is

Somnia is long-term memory for AI coding agents such as Claude Code, Codex, and Gemini CLI. It keeps memories in a folder on your computer, ties each consolidated memory to a quote from the conversation it came from, and lets you review, share, or remove them in a local journal. "Sleep" is only a name: it means consolidating memories while the agent is idle (10 minutes by default), by analogy with replay and consolidation during sleep. Somnia is not a sleep-health app. In Somnia, a dream is a background round of selecting episodes, applying memory updates, and writing a report you can review.

## Other agents

**`@somnia/core`** provides the host-independent memory engine. It takes a
storage directory and a `generate()` function. **`@cliping2077/somnia`** exposes memory
tools to compatible local clients. The DeepSeek Harness adapter connects the
core to the Harness lifecycle and interface.

To port, implement the six hooks in [docs/porting.md](docs/porting.md) and reuse
`packages/core/src/somnia.js`. The DSH adapter in `packages/dsh-memory/index.js` is
the reference implementation.

## What has been tested, and known limitations

**Tested**

- `npm test` runs the offline suite: the core engine, the host adapters, the installer, the Dream Journal server, and publication safety.
- `npm run eval` runs reproducible checks on bundled synthetic conversations ([`eval/fixtures/synthetic-conversations.json`](eval/fixtures/synthetic-conversations.json)). A scripted stand-in plays the model, including deliberately wrong answers, so the checks cover Somnia's own safeguards: quote verification, conflict handling, isolation between clients and workspaces, and a local consolidation keeping each memory's origin client. It prints PASS or FAIL per check and exits with an error if one fails. It does not call a real model or measure answer quality.
- The LoCoMo pilot and evidence-retrieval runs in [Research and design](docs/research-and-design.md#locomo-pilot-with-the-deepseek-api) are archived explorations with the caveats stated there.

**Known limitations**

- The pilot data is small (12 questions), and its consolidation prompt included examples that overlap the benchmark questions, so prompt leakage is possible. It cannot support claims that Somnia answers more accurately than another approach.
- Answer quality over long projects and long conversations has not been validated.
- Conflict handling is checked on scripted cases. How real models handle contradictory or ambiguous statements has not been validated.
- A wrong memory can be carried into later sessions, and into other clients if you share it. Quotes, scopes, the journal, host isolation, and snapshots help you catch and undo this, but their effectiveness at scale has not been validated.
- A verified quote shows that the words appear in the conversation. It does not show that the memory's interpretation of them is right.
- Redaction is pattern-based and can miss unusual secrets.
- What gets remembered depends on the model you choose for consolidation.

## More detail

Archived evaluation runs, adapter details, and development notes are in [Research and design](docs/research-and-design.md):

- [Legacy v1.2 DeepSeek Harness Migration](docs/research-and-design.md#legacy-v12-deepseek-harness-migration) — preview, apply, or roll back a v1.2 DeepSeek Harness memory store.
- [LoCoMo pilot with the DeepSeek API](docs/research-and-design.md#locomo-pilot-with-the-deepseek-api) — archived 12-question exploratory run, and how to start a new one.
- [Offline LoCoMo evidence retrieval](docs/research-and-design.md#offline-locomo-evidence-retrieval) — comparison of recent turns, standalone BM25, and Somnia episode recall on annotated evidence.
- [What a nap does (Sleep-Time Compute)](docs/research-and-design.md#what-a-nap-does-sleep-time-compute) — the idle consolidation pipeline.
- [DeepSeek Harness adapter](docs/research-and-design.md#deepseek-harness-adapter) — plugin files, store layout, and `memory` tool actions.
- [Why not just append?](docs/research-and-design.md#why-not-just-append) — why Somnia stores scope and source instead of only appending.
- [Design principles](docs/research-and-design.md#design-principles) — task first, record scope, review trail, local store, and redaction.
- [Review without the UI](docs/research-and-design.md#review-without-the-ui) — CLI commands for inspecting and restoring memory.
- [Development and release verification](docs/research-and-design.md#development-and-release-verification) — hooks, package archives, and keeping core copies in sync.
- [Current design and how to verify it](docs/research-and-design.md#current-design-and-how-to-verify-it) — memory operations, the file-backed store, and verification suites.

## License & Ownership

Copyright © 2026 [@Cliping2077](https://github.com/Cliping2077). Core sleep-consolidation engine (`packages/core`, `lib`, `bin`) is licensed under **MPL-2.0**; thin host adapters are licensed under **MIT**. See [`LICENSE`](LICENSE) and [`TRADEMARK.md`](TRADEMARK.md).
