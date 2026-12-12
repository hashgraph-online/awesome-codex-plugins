# Free Search — keyless multi-engine web search for Codex

Zero-config web search for OpenAI Codex and other MCP-compatible agent hosts. No API key, no account, no quota — works with any model, including small local ones. *(Unofficial community plugin, not affiliated with OpenAI.)*

## Install (Codex plugin — recommended)

```bash
codex plugin marketplace add terry2010/codex-free-search
codex plugin add free-search@codex-free-search
```

Or in the Codex app: **Add plugin marketplace** → `terry2010/codex-free-search` → install **free-search**.

Other MCP hosts (Claude Code, Cursor, Junie, Cline, Grok…): merge the `plugins/free-search/mcp.json` server entry into your MCP config — see the repo's `llms-install.md`.

Requires Node.js — the MCP server runs via npx. After a restart, the MCP server list should show it connected.

## Why this exists

Most agent hosts ship a single-backend built-in search (or none at all). When it rate-limits, region-blocks, or simply misses, the model has nowhere else to go. Free Search gives your agent a live multi-engine toolkit: 25 keyless engines with failure-aware fallback, parallel fan-out with consensus ranking, page fetching, and a health probe that shows which engines are alive right now.

## Tools

| Tool | What it does |
|---|---|
| `search` | Web search across keyless engines. Default: failure-aware fallback chain. Pin one with `engine`, or `engine: "all"` for parallel fan-out — URLs confirmed by multiple independent engines rank higher. |
| `fetch` | Fetch any URL as clean markdown of the main content. |
| `probe` | Live engine health report: per-engine latency, result counts, failure classes (quota exhausted, bot-walled, region-blocked). |

A bundled **consensus-search skill** teaches the agent when cross-engine verification matters — API signatures, version facts, anything where one wrong answer costs you an hour — and when it's the wrong tool, like breaking news where consensus structurally favors established pages.

## What fan-out looks like

`search` with `engine: "all"` fires every healthy engine at once and returns consensus-ranked results — URLs corroborated by multiple independent engines float to the top, with a per-engine breakdown of what each backend contributed:

```
1. awesome-opencode/awesome-opencode [exa,keenable,tavily] https://github.com/awesome-opencode/awesome-opencode
2. opencode.ai/docs [bing,parallel,you] https://opencode.ai/docs
...
exa: 8 ok
parallel: 7 ok
ddg: failed
```

## What it's good at

- **Consensus verification** — answers "how many independent engines agree on this?", which no single-backend search can.
- **Failure transparency** — the probe shows the live battlefield instead of silent degradation.
- **Zero keys forever** — no signup, no credit card, no vendor relationship, nothing to rotate.
- **Small-model friendly** — short tool names, engine errors spelled out in plain language.

## Honest limitations

Keyless engines rate-limit aggressively. The fallback chain absorbs this, but under heavy load results can be sparse or slow. This plugin is a resilience layer, not a replacement for a paid search API if you need guaranteed volume. Consensus fan-out costs latency — use it for facts worth verifying, not for every lookup.

Source and issue tracker: https://github.com/terry2010/codex-free-search — MIT licensed.
