<div align="center">
  <img src="./assets/logo.svg" width="60" height="60" alt="ap logo" />
  <h1>ap</h1>
  <p><strong>Labs RSI the Model Weights. <code>ap</code> RSIs the Execution Loop.</strong></p>
  <p>One zero-dependency Rust binary that turns noisy tool output, shell crashes, and harness friction into instant speedups, 1-second cross-agent handoffs, and declarative Mods.</p>
  <p>
    <a href="https://github.com/xgbtxy/ap/actions/workflows/ci.yml"><img src="https://github.com/xgbtxy/ap/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="https://github.com/xgbtxy/ap/releases/latest"><img src="https://img.shields.io/github/v/release/xgbtxy/ap?color=22c55e&label=download" alt="Latest Release" /></a>
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-0ea5e9" alt="Platform" />
    <img src="https://img.shields.io/badge/dependencies-0%20(single%20Rust%20binary)-f59e0b" alt="Zero Dependencies" />
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-64748b" alt="MIT License" /></a>
    <a href="https://glama.ai/mcp/servers/xgbtxy/ap"><img src="https://glama.ai/mcp/servers/xgbtxy/ap/badges/score.svg" alt="ap MCP server on Glama" /></a>
  </p>
  <p>
    <strong>English</strong> · <a href="./README.zh-CN.md"><strong>简体中文</strong></a> · <a href="./docs/BENCHMARKS.md">Benchmarks</a> · <a href="./CONTRIBUTING.md">Contribute</a> · <a href="https://github.com/xgbtxy/ap/releases/latest">Releases</a>
  </p>
  <img src="./assets/ap-demo.svg" width="640" alt="ap terminal demo: atlas, splice, sieve" />
  <img src="./assets/hero-comparison.svg" width="100%" alt="Without ap vs With ap comparison" />
</div>

---

## Proof Right Under the Fold

**Before vs. After (`cargo test` noise filtered by `ap` in `< 2 ms`, keeping every real failure):**

```text
BEFORE (raw build stream: 184 lines, ~2,400 tokens)        AFTER (ap sieve / ap mod filter: 4 lines, -95% tokens)
  Compiling serde v1.0.219 ...                           panicked at src/retry.rs:64:9: backoff overflow
  test net::pool::tests::keepalive ... ok                test result: FAILED. 18 passed; 1 failed
  ... (180+ passing lines & download noise) ...
```

**Unified Cross-Agent Scorecard (`ap gain` — sample output; 100% local, zero cloud upload):**

```text
+----------------------------------------------------------------------+
|  ap gain — Unified Process-RSI Scorecard (100% Local, Zero Upload)   |
+----------------------------------------------------------------------+
  Harnesses Detected   : codex, antigravity, pi, claude-code
  Tokens Saved         : ~186,800 (142,300 diet + 44,500 retry avoided)
  Est. USD Saved       : Gemini $0.2335 | GPT $0.4670 | Claude $0.5604 (+$1.84 KV cache)
  KV Prompt Cache Hit  : 96.4% (312 turns, 2 cold drops)
  Prevented Derailments: 19 total (11 Windows heals, 8 quality gates)
  Log Clutter Filtered : 612.4 KB -> 19.2 KB (-96.9%, ~18.4s wall time saved)
+----------------------------------------------------------------------+
```

---

## 15-Second Quickstart

No Python, no Node, no Docker. Install one binary and let your existing agents pick it up automatically:

```powershell
# Windows (PowerShell)
curl.exe -fsSL https://raw.githubusercontent.com/xgbtxy/ap/main/install.ps1 | iex
```

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/xgbtxy/ap/main/install.sh | sh
```

<details>
<summary><strong>More install options (Scoop, Homebrew, Docker, Official MCP Registry, Antigravity Plugin)</strong></summary>

- **Scoop (Windows):** `scoop bucket add xgbtxy-ap https://github.com/xgbtxy/ap && scoop install xgbtxy-ap/ap`
- **Homebrew (macOS/Linux):** `brew tap xgbtxy/ap https://github.com/xgbtxy/ap && brew install ap`
- **Docker / GHCR MCP (`linux/amd64` + `linux/arm64`):** `docker run -i --rm ghcr.io/xgbtxy/ap:latest`
- **Official MCP Registry:** `io.github.xgbtxy/ap` ([Glama](https://glama.ai/mcp/servers/xgbtxy/ap))
- **Antigravity Plugin:** run [`plugin/install.ps1`](./plugin/install.ps1) or [`plugin/install.sh`](./plugin/install.sh) from [`plugin/plugin.json`](./plugin/plugin.json)

</details>

Then run four everyday commands whenever you want:

```bash
ap init                          # Auto-wire detected agents, hooks & MCP profiles
ap gain                          # See tokens, USD, KV-cache hits & crashes avoided
ap relay pack && ap relay resume --to codex   # 1-second <=1,500c cross-agent handoff
ap mine                          # Find your top wasted-token friction & scaffold a Mod
```

---

## Three Clean Layers (Why `ap` Never Goes Obsolete)

### Layer 1 — Everyday Instant Speedup
Run one command (`ap init`) and keep talking to your agent normally. `ap` handles the physical bottlenecks underneath:
- **`init` / `relay` / `gain`**: Wire 15+ agents, pack `<=1,500`-char handoff capsules (`.ap/RELAY.md`), and track local ROI.
- **`atlas` / `undo` / `exec`**: Sub-50ms Tree-sitter code maps, non-Git edit checkpoints, and crash-free UTF-8/PowerShell command execution with log compression.
- **Built-in Specialist Tools**: `scan` (28 zero-FP security & PQC CBOM rules), `mcp` (39 typed MCP tools with slim `--profile` options), `read` (`.docx`/`.xlsx`/`.pdf`/binaries), `query` (zero-Python SQL), and `probe` (HTTP/WS/CDP/Win32).

### Layer 2 — Upgrade-Safe Harness Mods (`mods/harnesses/`)
Official CLIs update constantly—so `ap` never patches core agent binaries when an external slot works. [`mods/harnesses/`](./mods/harnesses) ships declarative adapters for **Codex**, **Antigravity**, **Pi**, **Claude Code**, and **OpenCode** (external hooks, extensions, and `.ap/RELAY.md` bridges that survive upstream updates).

### Layer 3 — Adapt ANY Tool or Model (`mods/tools/` & `mods/packs/`)
**Don't wait for labs. Mine friction with `ap mine`, verify with `ap mod verify`, ship a Mod.**
- **Tool Mods ([`mods/tools/`](./mods/tools))**: Wrap noisy CLIs, Chrome CDP DOM dumps, SQLite dumps, Office docs, and Cargo/pytest builds (`cli`, `browser`, `database`, `office`, `build`, plus `gui`, `debugger`, `cloud`, `mcp`, `custom`).
- **Model Packs ([`mods/packs/`](./mods/packs))**: Tune context budgets, strict JSON Schema rules, and reasoning presets per model family (`gpt-6-3`, `gemini-4`, `deepseek`).

---

## Let Your Agent Ship a Mod or PR for You

Copy and paste this into **Codex 6.3**, **Antigravity**, **Claude Code**, or **Pi** inside this repo:

> Read [`AGENTS.md`](./AGENTS.md) and [`docs/PROCESS_RSI_SPEC.md`](./docs/PROCESS_RSI_SPEC.md). Run `ap mine` to find the highest-friction tool or noisy output in my recent local sessions, scaffold a new Mod with `ap mod init`, add honest `before`/`after`/`negative_control` fixtures, and verify it passes `ap mod verify` (`>=60%` reduction, `>=80%` negative-control retention, `<5ms` p95, and zero privacy leaks) before preparing a clean PR.

---

## Deep Specs & Guides

| Guide | Audience & Purpose |
| :--- | :--- |
| [**`docs/PROCESS_RSI_SPEC.md`**](./docs/PROCESS_RSI_SPEC.md) · [中文](./docs/PROCESS_RSI_SPEC.zh-CN.md) | `ap relay`, `ap gain`, `ap mine`, full `ap-mod.toml` v1 schema, verification thresholds & PR Judge |
| [**`docs/ARCHITECTURE.md`**](./docs/ARCHITECTURE.md) · [中文](./docs/ARCHITECTURE.zh-CN.md) | 3-Layer Kernel, 7 isolated `crates/ap-*` + `ap-winjob`/`ap-hook`, 39 MCP tools & `ap scan` |
| [**`docs/BENCHMARKS.md`**](./docs/BENCHMARKS.md) | Full 17-row Windows 11 end-to-end A/B table + `ap mod verify --all` showcase gates |
| [**`AGENTS.md`**](./AGENTS.md) | Repo operating contract & mandatory CI gates for coding agents |
| [**`docs/PLAYBOOK.md`**](./docs/PLAYBOOK.md) · [中文](./docs/PLAYBOOK.zh-CN.md) | Everyday CLI & MCP recipes across 15+ agents |
| [**`docs/SECURITY_SCANNER.md`**](./docs/SECURITY_SCANNER.md) | Zero-token SAST, PQC CBOM, EU CRA packs & Pro Rulepack (`--rulepack`) |
| [**`CONTRIBUTING.md`**](./CONTRIBUTING.md) · [中文](./CONTRIBUTING.zh-CN.md) | 4-Source Recursive co-maintenance & PR workflow |

---

## Privacy & License

- **100% Local & Zero Upload**: `ap gain`, `ap mine`, `ap scan`, and `ap mod verify` run strictly offline on your machine. No prompts, code, host paths, or secrets leave your workstation.
- **License**: [MIT](./LICENSE)
