<p align="center">
  <img src="assets/icon.png" alt="cachescope icon" width="120" />
</p>

<h1 align="center">cachescope</h1>

<p align="center">
  Prompt cache analyzer, token waste debugger, and 5m vs 1h TTL ROI simulator for <strong>Claude Code</strong>, <strong>Pi</strong>, and <strong>OpenAI Codex CLI</strong>.
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/cachescope"><img src="https://img.shields.io/npm/v/cachescope?style=flat-square" alt="npm version" /></a>
  <a href="https://www.npmjs.com/package/cachescope"><img src="https://img.shields.io/npm/dm/cachescope?style=flat-square" alt="npm monthly downloads" /></a>
  <a href="https://github.com/TranHoaiPhu/cachescope/actions/workflows/ci.yml"><img src="https://github.com/TranHoaiPhu/cachescope/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://glama.ai/mcp/servers/@TranHoaiPhu/cachescope"><img src="https://glama.ai/mcp/servers/@TranHoaiPhu/cachescope/badge" alt="cachescope MCP server on Glama" /></a>
  <a href="https://github.com/TranHoaiPhu/cachescope"><img src="https://img.shields.io/github/stars/TranHoaiPhu/cachescope?style=social" alt="Star cachescope on GitHub" /></a>
  <a href="https://github.com/sponsors/TranHoaiPhu"><img src="https://img.shields.io/badge/Sponsor-GitHub-ea4aaa?style=flat-square&logo=githubsponsors" alt="GitHub Sponsors" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="MIT License" /></a>
</p>

<div align="center">

[![M8ven Score](https://m8ven.ai/badge/mcp/tranhoaiphu-cachescope-zfc89q?v=d06737fa60b6298448c76d0e7892ca24)](https://m8ven.ai/mcp/tranhoaiphu-cachescope-zfc89q?s=readme)

</div>

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-tranhoaiphu-cachescope-da14edea/badge.svg)](https://www.tensorblock.co/mcp/servers/github-tranhoaiphu-cachescope-da14edea)

Zero runtime dependencies. Works offline directly on local JSONL transcripts as a standalone CLI (`npx cachescope`), a [Pi package](https://pi.dev/packages) (`pi install npm:cachescope`), a **Claude Code plugin**, an **OpenAI Codex CLI plugin**, a **Cursor plugin**, a **Gemini CLI extension**, an **Agent Skill**, and a stdio **MCP server** for Cursor, Windsurf, VS Code, OpenCode, Cline, and Claude Code.

<p align="center">
  <img src="assets/demo.svg" alt="cachescope terminal prompt cache audit output" width="760" />
</p>

## Why cachescope?

Token counters like `ccusage` show *how much* you spent; `cachescope` shows *why* your prompt cache broke and what exact change saves money:

1. **Exact dollar waste vs savings** computed directly from local JSONL session logs (offline, no API keys required).
2. **Root-cause attribution** for every cache miss:
   - `ttl_expired` — idle gap exceeded the cache TTL (> 5m or > 1h)
   - `prefix_mutation` — previously cached prefix invalidated *within* TTL on the same model (dynamic system prompt timestamps, MCP tool list churn, mid-session rewrites, or eviction)
   - `uncached_tail` — large uncached input suffix re-billed across turns without a cache breakpoint (e.g., proxy/gateway stripping `cache_control`)
   - `model_switch` — model changed mid-session on a large context
3. **5m vs 1h TTL break-even simulator** — replays your actual Claude session timestamps and prompt sizes under 5m (1.25x write) vs 1h (2.0x write) pricing and tells you whether switching to 1h TTL (`PI_CACHE_RETENTION=long` / extended TTL) saves or loses money on your real idle cadence.

## How it works

```mermaid
flowchart LR
  subgraph Logs["Local Transcripts (Offline)"]
    CC["Claude Code (~/.claude/projects)"]
    PI["Pi Agent (~/.pi/agent/sessions)"]
    CX["Codex CLI (~/.codex/sessions)"]
  end

  subgraph Core["cachescope (Zero Deps)"]
    P["Parsers (Chunk Dedup + Tree Walk)"]
    E["Forensic Engine (4 Causes + 5m vs 1h Sim)"]
  end

  subgraph Interfaces["Harnesses & Outputs"]
    CLI["CLI / JSON / CI Gate (npx cachescope)"]
    EXT["Pi Package (Footer TTL + /cache-audit)"]
    MCP["MCP Server + Skill (Claude Code / Cursor / Codex)"]
  end

  CC --> P
  PI --> P
  CX --> P
  P --> E
  E --> CLI
  E --> EXT
  E --> MCP
```

## Measured Effectiveness & Benchmarks

Measured on a real multi-harness developer workload (**197 JSONL files**, **1.13 GB** raw logs, **164 sessions**, **19,881 turns**, Node.js 24, zero dependencies):

### 1. Speed & Deduplication Accuracy

| Metric | Measured Result |
| --- | --- |
| Full scan & parse throughput (1.13 GB, 197 files) | **10.7 s** (~105 MB/s) |
| Forensic analysis + 5m/1h TTL simulation (19,881 turns) | **55.8 ms** |
| Claude Code streaming chunk deduplication | **24,093 raw rows -> 9,573 real turns** (avoids **2.52x** naive overcount) |

### 2. Real Multi-Harness Waste Breakdown (164 Sessions / 19,881 Turns)

| Harness | Sessions | Turns | Hit Rate | Saved by Cache | Waste Found | 5m -> 1h TTL Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **Claude Code** | 43 | 9,573 | 95.0% | $8,885.43 | $277.93 | Switch to 1h saves **+$382.84** |
| **Pi** | 39 | 4,500 | 97.2% | $2,217.92 | $39.89 | Keep 5m (1h costs **+$16.80** extra) |
| **Codex CLI** | 82 | 5,808 | 96.7% | $1,072.86 | $18.20 | Automatic caching |
| **Total** | **164** | **19,881** | **96.0%** | **$12,176.21** | **$336.02** | **366 avoidable misses** in 5m..1h |

Root causes uncovered across those $336.02 in cache waste:
- **59.5% ($199.80)** — `uncached_tail` (64.3M tokens re-billed past the last cache breakpoint)
- **23.3% ($78.44)** — `ttl_expired` (29.1M tokens expired during idle pauses)
- **16.3% ($54.84)** — `prefix_mutation` (29.7M tokens invalidated within TTL)
- **0.9% ($2.94)** — `model_switch` (0.6M tokens)

Notice the simulator's contrast above: on Claude Code sessions with longer review pauses it proved 1h TTL saves **+$382.84**, while on tighter Pi sessions with built-in cache warming it proved 1h TTL would lose **$16.80** — preventing blind overpaying on either side.

## Install & Usage

### 1. Standalone CLI (Claude Code + Pi + Codex CLI)

```bash
npx cachescope
```

Or install via Homebrew (macOS / Linux):

```bash
brew install TranHoaiPhu/tap/cachescope
```

Also available for Python, Rust, and JSR runtimes:

```bash
# Python (PyPI: cachescope-cli)
uvx --from cachescope-cli cachescope
pipx install cachescope-cli

# Rust (crates.io: cachescope)
cargo install cachescope

# JSR (Deno / Node / Bun)
npx jsr add @tranhoaiphu/cachescope

# Scoop (Windows)
scoop bucket add tranhoaiphu https://github.com/TranHoaiPhu/scoop-bucket
scoop install cachescope

# Docker (GHCR)
docker run --rm -v ~/.claude:/root/.claude:ro ghcr.io/tranhoaiphu/cachescope --since 7d

# Nix
nix run github:TranHoaiPhu/cachescope
```

Filter by harness, time range, project, or enforce a CI waste gate:

```bash
npx cachescope --source claude-code --since 7d
npx cachescope --source pi --project my-app
npx cachescope --source codex --since 30d
npx cachescope ./path/to/session.jsonl --json
npx cachescope --since 24h --max-waste 2.00   # exits with code 2 if waste > $2.00
```

### 2. Pi Coding Agent (`pi-package`)

```bash
pi install npm:cachescope
```

Bundled resources auto-discovered by Pi:
- **Live footer indicator:** `cache 95.7% | waste $0.42 | ttl 3m 48s` showing session hit rate, dollar waste, and countdown before TTL expiry.
- **`/cache-audit` command:** inspect the active session branch, or run `/cache-audit all`, `/cache-audit pi`, `/cache-audit claude-code`, or `/cache-audit codex`.
- **`/cache-fix` prompt template** and **`cachescope` skill** for diagnosing and fixing waste directly inside Pi.

### 3. Claude Code Plugin

```bash
/plugin marketplace add TranHoaiPhu/cachescope
/plugin install cachescope@cachescope
```

Installs the `cachescope` skill, `/cachescope:cache-audit` and `/cachescope:cache-fix` commands, and registers the `cachescope` MCP server automatically via `.mcp.json`.

### 4. OpenAI Codex CLI Plugin

```bash
codex plugin marketplace add TranHoaiPhu/cachescope
codex plugin add cachescope@cachescope
```

Or register the MCP server directly:

```bash
codex mcp add cachescope -- npx -y cachescope --mcp
```

### 5. Gemini CLI Extension

```bash
gemini extensions install https://github.com/TranHoaiPhu/cachescope
```

Loads `GEMINI.md` context rules and auto-registers the `cachescope` stdio MCP server from `gemini-extension.json`.

### 6. Cursor Plugin & MCP Server (Cursor, Windsurf, VS Code, OpenCode, Cline)

Run directly over stdio with zero dependencies:

```bash
npx -y cachescope --mcp
```

Add to your MCP client config (`mcp.json` / `.mcp.json` / `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "cachescope": {
      "command": "npx",
      "args": ["-y", "cachescope", "--mcp"]
    }
  }
}
```

Exposed MCP tools (read-only, local-only):
- `audit_prompt_cache` — full cache audit, root-cause breakdown, 5m vs 1h TTL ROI, and concrete recommendations.
- `diagnose_cache_misses` — worst individual cache misses with idle durations and remediation advice.

You can also browse tool schemas, check quality scores, or inspect the server on [Glama (`@TranHoaiPhu/cachescope`)](https://glama.ai/mcp/servers/@TranHoaiPhu/cachescope).

### 7. Agent Skill (`skills.sh` / Codex / Cursor / Claude Code / OpenCode / Copilot)

```bash
npx skills add TranHoaiPhu/cachescope
```

### 8. GitHub Action (CI Waste Gate)

Enforce a prompt cache waste budget against archived or fixture session logs in CI:

```yaml
- uses: TranHoaiPhu/cachescope@main
  with:
    paths: ./logs/sessions
    max-waste: "2.00"
```

## Supported Session Logs

| Harness | Auto-discovered location | Accurate handling |
| --- | --- | --- |
| **Claude Code** | `~/.claude/projects/**/*.jsonl` (`$CLAUDE_CONFIG_DIR`) | Deduplicates streaming chunks by `message.id`, separates `isSidechain` subagents, tracks `compact_boundary` resets and 1h `ephemeral_1h_input_tokens` |
| **Pi** | `~/.pi/agent/sessions/**/*.jsonl` (`$PI_CODING_AGENT_DIR`) | Walks active leaf branch via `id` / `parentId`, handles `compaction` / `branch_summary` resets, tracks `cache_warm` refreshes and `responseModel` |
| **OpenAI Codex CLI** | `~/.codex/sessions/**/*.jsonl` (`$CODEX_HOME`) | Deduplicates `token_count` snapshots by cumulative totals, subtracts `cached_input_tokens` from `input_tokens`, tracks `turn_context` models and compaction resets |

## CLI Options

| Flag | Description |
| --- | --- |
| `--source <claude-code\|pi\|codex\|all>` | Limit scan to one harness or all (default: `all`) |
| `--since <duration\|date>` | Filter files by mtime (`30m`, `24h`, `7d`, `4w`, or ISO date) |
| `--project <substring>` | Match project name substring |
| `--top <n>` | Rows shown for top projects and largest misses (default: `5`) |
| `--ttl <5m\|1h>` | Assumed default TTL when logs do not specify 1h cache creation (default: `5m`) |
| `--noise-floor <tokens>` | Ignore misses at or below this size (default: `1024`) |
| `--max-waste <usd>` | Exit with code `2` when total waste exceeds `<usd>` |
| `--json` | Emit full machine-readable JSON report |
| `--mcp` | Run as a JSON-RPC 2.0 stdio MCP server |
| `--no-color` | Disable ANSI formatting |

## Programmatic API

```ts
import { discoverSessionFiles, parseDiscoveredFile, analyzeSessions } from "cachescope";

const files = discoverSessionFiles({ source: "all" });
const sessions = files.map(parseDiscoveredFile).filter((s) => s !== undefined);
const report = analyzeSessions(sessions);
console.log(report.totalWastedCost, report.ttlSimulation);
```

## Support

If `cachescope` saved you money on Claude Code, Pi, or Codex, consider giving it a star on [GitHub](https://github.com/TranHoaiPhu/cachescope) so other developers can discover it, or supporting development via [GitHub Sponsors](https://github.com/sponsors/TranHoaiPhu).

<p>
  <a href="https://github.com/TranHoaiPhu/cachescope"><img src="https://img.shields.io/badge/Star_on_GitHub-TranHoaiPhu%2Fcachescope-181717?style=for-the-badge&logo=github&logoColor=white" alt="Star cachescope on GitHub" /></a>
  <a href="https://github.com/sponsors/TranHoaiPhu"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub" /></a>
</p>

## License

MIT
