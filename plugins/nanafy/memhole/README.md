<p align="center">
  <a href="https://memhole.dev">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/banner-phone.svg">
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
      <img alt="memhole. Your coding agents' memory, with receipts. For Claude Code, Codex, Antigravity, Hermes, pi and opencode." src="docs/assets/banner-light.svg" width="838">
    </picture>
  </a>
</p>

<h2 align="center">Stop writing handoff notes.</h2>

<p align="center">
  Every time you start a new chat or switch agents, you end up re-explaining everything.<br>
  memhole saves your chats on your PC word for word so any agent can search them and pull up what was actually&nbsp;said,&nbsp;with&nbsp;the&nbsp;date.
</p>

<p align="center">
  <a href="https://github.com/nanafy/memhole"><img alt="GitHub stars" src="https://img.shields.io/github/stars/nanafy/memhole?style=flat&color=C2540F"></a>
  <a href="https://www.npmjs.com/package/memhole"><img alt="npm version" src="https://img.shields.io/npm/v/memhole?color=C2540F"></a>
  <a href="#see-mem--sit-back-and-relax"><img alt="mem ✓" src="https://img.shields.io/badge/mem%20%E2%9C%93-167447"></a>
</p>

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/clips/forgot-the-name-phone.svg">
    <img alt="Real Claude Code in a new chat. Asked: we tried some search library ages ago and dropped it, what was it called, and why? It answers: it was Trieline, dropped on September 24. Its in-memory index took over half your one box's RAM and rebuilt on every start, so you switched to SQLite FTS5 with trigrams." src="docs/assets/clips/forgot-the-name.svg" width="764">
  </picture>
</p>

<p align="center">
  <a href="#set-it-up"><b>Set it up</b></a>&nbsp;·
  <a href="#see-it-work">See it work</a>&nbsp;·
  <a href="#built-for-a-huge-history">Huge histories</a>&nbsp;·
  <a href="#the-scoreboard">Scoreboard</a>&nbsp;·
  <a href="docs/REFERENCE.md">Reference</a>&nbsp;·
  <a href="https://memhole.dev/blog/raw-chats-vs-llm-memory/">The writeup</a>
</p>

<p align="center">
  <a href="#against-mempalace"><b>96.7% vs 71.7%</b> against MemPalace on long histories with the same 20 KiB reply limit</a><br>
  <a href="#the-scoreboard"><b>97.4%</b> accuracy on LongMemEval-S, the highest of the eight tools compared</a>
</p>

## Set it up

```bash
claude plugin marketplace add nanafy/memhole
claude plugin install memhole@nanafy
```

The first start takes a few minutes while it downloads the local models. After that, it indexes all the chats you already have and keeps up after every reply. You need Node 22 or newer.

<details>
<summary>Codex</summary>

```bash
codex plugin marketplace add nanafy/memhole
codex plugin add memhole@nanafy
```

Open `/hooks` after installing and trust memhole's hooks so it keeps indexing while you chat. To show `mem ✓` in Codex's footer, add the two settings listed in [Codex footer](docs/REFERENCE.md#codex-footer).

</details>

<details>
<summary>Antigravity CLI (agy)</summary>

```bash
npm i -g memhole
memhole hooks add antigravity
```

Restart `agy` after running this. It installs the MCP server, hooks, status line, and bundled skills. If `agy` asks you to review the sidecar, run `/plugin enable` once. You can also allow `mcp(memhole_memhole/*)` in `settings.json` so it doesn't ask before each tool call.

</details>

<details>
<summary>Hermes Agent</summary>

```bash
npm i -g memhole
hermes plugins install nanafy/memhole/integrations/hermes
hermes memory setup
```

Pick `memhole` in `hermes memory setup` and restart Hermes. Profiles stay isolated by default, with an opt-in shared index in [integrations/hermes](integrations/hermes/README.md).

</details>

<details>
<summary>pi</summary>

```bash
npm i -g memhole
pi mcp add memhole --exposure direct -- memhole mcp
memhole hooks add pi
```

Restart `pi` or run `/reload` so it indexes after every reply. The add-on also gives pi `memhole_forget`, which forgets this chat or selected parts.

</details>

<details>
<summary>opencode</summary>

```bash
npm i -g memhole
memhole hooks add opencode
```

Add this to your `opencode.json` and restart opencode:

```json
{ "mcp": { "memhole": { "type": "local", "command": ["memhole", "mcp"] } } }
```

The opencode V1 add-on also gives you `memhole_forget` for this chat or selected parts. V2 setup does not register this tool.

</details>

<details>
<summary>Cursor, Claude Desktop, and other MCP clients</summary>

```bash
npm i -g memhole
```

Add `memhole mcp` to your client's MCP config:

```json
{
  "mcpServers": {
    "memhole": { "command": "memhole", "args": ["mcp"] }
  }
}
```

It indexes on startup and searches the same local database as your other coding agents. It does not read chats inside Cursor or Claude Desktop.

</details>

On Linux x64, use `ONNXRUNTIME_NODE_INSTALL=skip npm i -g memhole` for the global npm install. See [Features by agent](docs/REFERENCE.md#features-by-agent) for what each client supports and what has been tested.

## See `mem ✓`, sit back and relax

After each reply, your footer changes from `mem: indexing` to `mem ✓` with the time. Once that checkmark shows up, the reply is saved. You can close the terminal, run `/clear`, or switch agents without writing a handoff note.

<p align="center">
  <img alt="Real Claude Code. The person says in passing that staging moved to port 8443 and asks about something else. The footer changes from mem: indexing to mem with a tick and the time. Then a new chat is asked which port staging is on, and answers: 8443, you mentioned the move earlier today." src="docs/assets/clips/saves-itself.svg" width="544">
</p>

## See it work

Real Claude Code and Codex sessions, each starting in a fresh chat.

<p align="center">
  <img alt="Same bug comes back. Told that the payments webhook is throwing ECONNRESET again and asked what fixed it last time, it answers: on October 4, setting the HTTP agent's keepAliveTimeout to 4000 ms, below the provider's 5-second idle close, plus one retry on ECONNRESET fixed it." src="docs/assets/clips/same-bug-again.svg" width="410"> &nbsp;
  <img alt="Fixed it in Codex, asked in Claude Code. In Codex, the person says uploads over 1 MB failed with a 413 behind nginx until client_max_body_size went to 20m, and asks for a commit message. Then Claude Code, in a new chat, is asked how that was fixed, and answers: you set client_max_body_size 20m in nginx's /uploads location and reloaded it." src="docs/assets/clips/fixed-in-codex.svg" width="410">
</p>

<p align="center">
  <img alt="Catch a change of plan. Told that ramen broth is on again tonight and asked how long it should go, it answers: go 100 minutes at high pressure. On December 7 you did 90, called the broth great, and said you'd go 100 next time." src="docs/assets/clips/not-just-code.svg" width="410"> &nbsp;
  <img alt="One line in 246,000 messages. Asked over an index of 246,000 messages what the playlist made on Spotify was called, it answers: probably Summer Vibes, the chill one for relaxing or working out that you said you created on Spotify." src="docs/assets/clips/one-line-in-a-pile.svg" width="410">
</p>

<p align="center">
  <img alt="Pick up a project after a break. Asked where did we leave off, it answers: two days ago I added the gift card field to checkout, with tests and lint reported passing, but src/ is still uncommitted. Left: show the card's remaining balance after the order, and add the gift card to the email receipt." src="docs/assets/clips/new-chat-picks-up.svg" width="410"> &nbsp;
  <img alt="Turns repeated asks into rules. The person runs /memhole:repeats. It answers: I drafted two rules, each from 11 chats: commit-message-style (plain English, subject under 50 characters, no emoji) and test-and-lint-first (run both, fix failures before finishing). Keep both, one, or neither?" src="docs/assets/clips/learns-your-habits.svg" width="410">
</p>

## Use it

You can ask for the original message and anything that changed later, then check the real chat yourself.

| When | Ask your agent |
|---|---|
| You're back after a week | "Where did we leave off on the checkout page?" |
| The same bug is back | "How did we fix the webhook ECONNRESET last time?" |
| You can't remember why | "What did we try first, and why did we drop it?" |
| You forgot what it was called | "What was that PDF library we looked at a while back?" |
| You fixed it in another project | "Didn't we fix dropped connections like this in the other repo?" |
| You fixed it in another agent | "How did we fix the 413 in Codex?" |
| A long chat lost context | "What did we decide earlier in this chat about the cache?" |
| You changed your mind | "What's the latest we decided about the rate limits?" |

**Try this in a fresh chat:**

> Pick up where we left off. Check the branch against our last chat. Show me the last
> failing test, how to rerun it, and what we already tried.

Claude Code and Codex open with a timeline of your last session when the hooks are on.
The checkpoint skill compares your branch and working tree against it.
If a long chat gets summarized, the hooks bring back references to your earlier searches.

## Built for a huge history

After a few months you have thousands of chats, and what you need is usually one line in an old session.
Here is a real search across every chat in LongMemEval-S, a public benchmark.

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/archive-phone.svg">
    <img alt="246,738 messages from 23,867 chats in one search index, each dot one message. One question goes in: What is the name of the playlist I created on Spotify? 30 dots light up and the view zooms into a message from 21 May 2023 that mentions the playlist while asking about something else: called Summer Vibes. One search found this in 246,738 messages. It came back #3 out of 30 results." src="docs/assets/archive.svg" width="838">
  </picture>
</p>

Before 1.23, memhole searched 1,800-character chunks, which buried short mentions inside long messages.
Now it searches sentence by sentence.

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/gains-phone.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/gains-dark.svg">
    <img alt="memhole 1.23 against 1.22 on 246,738 messages. 8.2x finer search, searches every sentence: 2,582,881 sentences instead of 313,597 blocks. 24% more right messages, 30 results a search, up from 20: 61.0%, up from 49.2%. 4.7x faster on a GPU indexing short texts: 825 a second, up from 177. 3.6x smaller index in RAM in a default search: 268 MB, down from 972 MB. 29% less to read for your agent: 14,449 characters, down from 20,325." src="docs/assets/gains-light.svg" width="838">
  </picture>
</p>

Tested on 479 questions across the full index: 100 improved and 6 regressed. [How it was measured](docs/BENCHMARKS.md#sentence-search-on-one-large-index)

### Against MemPalace

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/growth-phone.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/growth-dark.svg">
    <img alt="When history grows 10x. Same 60 questions, same 20 KiB reply limit, from 39 to 54 chats up to 461 to 485 chats. memhole goes from 98.3% to 96.7%, 59 to 58 right. MemPalace goes from 91.7% to 71.7%, 55 to 43 right." src="docs/assets/growth-light.svg" width="838">
  </picture>
</p>

Both tools got the same 60 [LongMemEval](https://github.com/xiaowu0162/LongMemEval) questions under the same 20 KiB reply limit.
On long histories they disagreed on 15 questions, and memhole got all 15 right. [Full test](docs/BENCHMARKS.md#one-search-per-tool-on-short-and-long-histories)

On all 23,867 benchmark chats in one index with no search limit and Claude Sonnet 5.6 answering, memhole got **24 of 30 right vs 18 for MemPalace**, using **56% fewer tokens** and half the tool calls. [Full test](docs/BENCHMARKS.md#one-archive-of-23867-chats-on-sonnet-56)

## How a search works

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/how-phone.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/how-dark.svg">
    <img alt="How a search works on your PC with no LLM. You ask in plain words. memhole searches by meaning, one sentence at a time, and by exact word. What you asked and what was answered count together when it ranks the hits. Your agent gets exact sentences with dates, and opens the rest of the message when needed." src="docs/assets/how-light.svg" width="838">
  </picture>
</p>

**When you change your mind**, your agent sees both messages with their dates. If you switched from Redis to SQLite,
a later chat asking about Redis won't overwrite that. memhole pulls newer messages on the same topic by default so the
agent sees what actually won out.
On LongMemEval-S questions where a fact changed later, memhole got **77 of 78** right. [Full breakdown](docs/BENCHMARKS.md#whole-messages-on-longmemeval-s)

**Why not grep your chat files?** Grep only finds exact matches in one agent's folder, and half the hits are raw tool output.
memhole searches across all your agents from whatever rough wording you remember, and skips tool output unless you turn it on.

## The scoreboard

LongMemEval-S is a public benchmark of 500 questions about past chats.
This is the score each project reports.

| Memory tool | Accuracy | Answered by |
|---|---:|---|
| **memhole** | [**97.4%**](docs/BENCHMARKS.md#whole-messages-on-longmemeval-s) | Claude Sonnet 5.5 |
| agentmemory (JordanMcCann) | [96.2%](https://github.com/JordanMcCann/agentmemory/blob/main/LEGITIMACY.md) on the easier oracle set | Claude Opus 4.6 |
| Maximem Synap | [95.6%](https://github.com/maximem-ai/maximem_synap_sdk) | Gemini 3.8 Flash |
| Agent Zero Memory | [95.6%](https://arxiv.org/abs/2608.29606) | GPT-5.5 |
| Mastra | [94.9%](https://mastra.ai/research/observational-memory) | GPT-5 mini |
| Hindsight | [94.6%](https://vectorize.io/benchmarks) | Not stated there |
| Mem0 | [94.4%](https://github.com/mem0ai/mem0) | Not stated there |
| Supermemory | [94.0%](https://supermemory.ai/research/) | Claude Sonnet 5.5 |

Self-reported scores as of 2026-12-22. Each project used its own model and setup, and agentmemory ran on the easier [oracle split](https://github.com/xiaowu0162/LongMemEval#readme). Open an issue if I missed a higher score.

<details>
<summary>Every number against MemPalace</summary>

<br>

| Benchmark | memhole | MemPalace | Gap |
|---|---:|---:|---:|
| LongMemEval-M, same 20 KiB budget | **96.7%** | 71.7% | +25.0 pts (15-0 wins) |
| LongMemEval-M updated facts, same 20 KiB budget | **100%** | 60.0% | +40.0 pts |
| LongMemEval-M evidence recall, same 20 KiB budget | **93.7%** | 62.1% | +31.6 pts |
| Uncapped native MCP accuracy (450 runs) | **91.8%** | 90.0% | +1.8 pts (within noise) |
| Uncapped native MCP reader tokens | **20.1M** | 31.3M | -35.8% (cheaper in 94.7% of cases) |
| Uncapped native MCP tool calls | **577 (0 failed)** | 791 (4 failed) | -27.1% |
| 23,867-chat archive, right answers (30 questions, 1.23) | **24** | 18 | 6-0 wins |
| 23,867-chat archive, reader tokens (1.23) | **1.85M** | 4.18M | -55.8% |
| 23,867-chat archive, tool calls (1.23) | **52** | 100 | -48.0% |
| A right chat in the top five, LongMemEval-S (500 histories) | **99.0%** | 96.6% (plain search) | +2.4 pts |
| LongMemEval-S one-search accuracy (500 histories) | **97.4%** | Not reported | - |

</details>

You can [rerun the search test](docs/BENCHMARKS.md#repeat-the-search) yourself with zero LLM calls.
Full methodology, caveats, and raw CSVs are in [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Everything else it does

| Feature | What you get |
|---|---|
| **Forget a chat or part of it** | Forget the current chat, a topic, or the last few minutes, with a preview before anything is deleted. [What each agent keeps](docs/REFERENCE.md#forgetting-and-private-turns) |
| **Decisions in order** | Ask how a decision changed over time. It pulls the matching chats oldest first, with dates. |
| **A file across a project** | Give it a file path, line number, ticket, or PR to pull its git history and the chats that mentioned it. |
| **Repeats** | Turns asks you repeat across 10+ chats into a skill, rule, or note for you to approve. [Repeats](docs/REFERENCE.md#repeats) |
| **Refusal shield** | Filters false model refusals and retry loops out of search and session recaps. [Refusal shield](docs/REFERENCE.md#refusal-shield) |
| **Notes and PDFs** | Point it at a notes folder or an Obsidian vault and your agent searches it with your chats. PDFs get searched separately. |
| **All your machines** | Sync your index across your machines with a self-hosted sync server. [Sync](docs/REFERENCE.md#sync-across-machines) |
| **Backup** | Write the index into a folder your cloud drive syncs, encrypted with a key file if you ask, and build it again on a new machine. [Backup](docs/REFERENCE.md#back-up-and-restore-the-index) |
| **Local** | The index stays on your machine with no account and no API key. [Privacy](docs/REFERENCE.md#privacy) |
| **Nothing to maintain** | No markdown memory files to edit by hand, and no LLM calls to save or search your chats. |

## License

Apache 2.0, free for personal or commercial use. See [LICENSE](LICENSE).

I built this solo and use it every day. Pull requests are welcome.
