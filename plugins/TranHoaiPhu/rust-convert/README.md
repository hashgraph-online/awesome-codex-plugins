<p align="center">
  <img src="https://raw.githubusercontent.com/TranHoaiPhu/rust-convert/main/assets/logo-512.png" alt="rust-convert logo" width="128" height="128" />
</p>

<h1 align="center">rust-convert</h1>

<p align="center">
  <strong>Zero-dependency polyglot Rust migration triage, FFI-boundary analyzer, anti-test-weakening guard, and 3-loop differential oracle for Claude Code, Pi Coding Agent, Antigravity, Codex CLI, Cursor, Gemini CLI, OpenCode, and GitHub Copilot.</strong>
</p>

<p align="center">
  <a href="https://github.com/TranHoaiPhu/rust-convert/actions/workflows/ci.yml"><img src="https://github.com/TranHoaiPhu/rust-convert/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://www.npmjs.com/package/rust-convert"><img src="https://img.shields.io/npm/v/rust-convert?color=DC8621" alt="npm version" /></a>
  <a href="https://www.npmjs.com/package/rust-convert"><img src="https://img.shields.io/npm/dm/rust-convert?color=DC8621&label=npm%20downloads" alt="npm downloads" /></a>
  <a href="https://pypi.org/project/rust-convert/"><img src="https://img.shields.io/pypi/v/rust-convert?color=DC8621" alt="PyPI version" /></a>
  <a href="https://crates.io/crates/rust-convert"><img src="https://img.shields.io/crates/v/rust-convert?color=DC8621" alt="crates.io version" /></a>
  <a href="https://jsr.io/@tranhoaiphu/rust-convert"><img src="https://jsr.io/badges/@tranhoaiphu/rust-convert" alt="JSR" /></a>
  <a href="https://github.com/TranHoaiPhu/rust-convert/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-DC8621" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/dependencies-0-DC8621" alt="Zero Dependencies" />
  <a href="https://github.com/TranHoaiPhu/rust-convert"><img src="https://img.shields.io/github/stars/TranHoaiPhu/rust-convert?style=social" alt="Star rust-convert on GitHub" /></a>
  <a href="https://github.com/sponsors/TranHoaiPhu"><img src="https://img.shields.io/badge/sponsor-GitHub_Sponsors-db61a2?logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub" /></a>
</p>

<p align="center">
  <a href="#how-it-works">How It Works</a> &ensp;&middot;&ensp;
  <a href="#install">Install</a> &ensp;&middot;&ensp;
  <a href="#cli-quickstart">CLI Quickstart</a> &ensp;&middot;&ensp;
  <a href="#3-loop-verification-architecture">3-Loop Verification</a> &ensp;&middot;&ensp;
  <a href="https://github.com/TranHoaiPhu/rust-convert/blob/main/docs/harnesses.md">Supported Harnesses</a> &ensp;&middot;&ensp;
  <a href="https://github.com/TranHoaiPhu/rust-convert/blob/main/docs/traps-catalog.md">Detection Rules</a>
</p>

---

## Why `rust-convert`?

Porting Python, TypeScript, Go, Java, Ruby, PHP, C#, or C/C++ code to Rust usually fails for three engineering reasons rather than Rust syntax:

1. **Porting the wrong layers.** Teams rewrite UI components, I/O-bound ORM/CRUD glue, CLI orchestration, or PyTorch/Numba kernels that already execute compiled native code.
2. **Chatty per-item FFI boundaries.** Bridging an inner parser across PyO3, napi-rs, or cgo inside a hot streaming loop pays marshalling and GIL/V8 overhead on every token, erasing CPU gains and hurting latency.
3. **Weakened tests and silent wire drift.** When coding agents modify both ported code and tests, assertions get relaxed (`assert_eq!(rust_bytes, py_bytes)` -> `assert!(res.is_ok())` or `assert_eq!(res.is_ok(), true)`), tests get commented out or skipped, and subtle semantic mismatches slip through (Python `json.dumps` ASCII escaping `\ud83d\udd25` vs `serde_json` raw UTF-8, `round(2.5) == 2` vs `3.0`, `-7 // 2 == -4` vs `-3`, int64 precision, UTF-16 string offsets).

`rust-convert` pairs a **zero-dependency Node.js CLI** with **six coding-agent skills** and **four read-only reviewer personas**:

- **`assess`:** Classifies every module into `port-hot-path`, `port-batch-ffi`, `keep-in-host`, or `blocked` with `file:line` evidence, Tarjan SCC cycle detection, and 17 detection rules. Running `assess .` on `rust-convert` itself returns `do-not-convert`.
- **`guard`:** Locks test file hashes, strict vs. weak assertion counts (comment-aware, balanced-paren parser catching commented assertions, `.is_ok(), true` laundering, tautologies, `#[cfg(any())]`, `xfail`/`skipif`/`.only`), and streaming golden fixture SHA-256 hashes (unlimited size, binary-safe, CRLF-normalized for cross-OS CI). Supports `--against <git-ref>` so re-locking cannot hide test edits in CI.
- **`oracle` + `memory`:** Compares legacy baseline vs. Rust candidate (CLI or HTTP with manual redirects and header checks) using an exact JSON tokenizer (preserving int64 and `1.0` vs. `1` lexemes), byte-level `firstDiffByte` fingerprinting, `--redact` privacy mode (salted hashes, redacted JSON keys, no raw payload excerpts), and a Loop-3 rule ledger injected into future sessions.

---

<p align="center">
  <img src="https://raw.githubusercontent.com/TranHoaiPhu/rust-convert/main/assets/demo.svg" alt="rust-convert terminal preview showing Keep-vs-Port triage and guard verify catching assertion weakening" width="820" />
</p>

## How It Works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/TranHoaiPhu/rust-convert/main/assets/workflow-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/TranHoaiPhu/rust-convert/main/assets/workflow-light.svg" />
    <img src="https://raw.githubusercontent.com/TranHoaiPhu/rust-convert/main/assets/workflow-light.svg" alt="rust-convert 4-stage workflow: Triage and Plan, Lock Tests, 3-Loop Differential Oracle with Memory Ledger, Safe Cutover" width="880" />
  </picture>
</p>

Paste into your coding agent (Claude Code, Pi, Antigravity, Codex, Cursor, or Gemini CLI) to run an honest triage before writing any Rust:

```text
Run `npx rust-convert assess .` and `npx rust-convert plan .`. Tell me honestly which modules should move to Rust, which must stay in the host language, and lock tests with `npx rust-convert guard lock .` before writing any Rust code.
```

---

## Install

### Package Managers & Native Binaries (Node, Python, Rust, Homebrew, JSR)

```bash
# Node.js (npm)
npx rust-convert assess .

# Python (PyPI / uv)
uvx rust-convert assess .
pip install rust-convert

# Rust (crates.io — also installs `cargo rust-convert` subcommand)
cargo install rust-convert

# Homebrew (macOS / Linux)
brew install TranHoaiPhu/tap/rust-convert

# Deno / JSR
deno add jsr:@tranhoaiphu/rust-convert
```

### MCP Server (Claude Code, Cursor, Windsurf, VS Code, Codex)

Runs offline as a zero-dependency stdio JSON-RPC 2.0 MCP server (`assess_rust_portability`, `plan_rust_migration`, `verify_test_guard`, `run_diff_oracle`, `manage_memory_rules`):

```json
{
  "mcpServers": {
    "rust-convert": {
      "command": "npx",
      "args": ["-y", "rust-convert", "--mcp"]
    }
  }
}
```

### Claude Code

```bash
claude plugin marketplace add TranHoaiPhu/rust-convert
claude plugin install rust-convert@rust-convert
```

### Pi Coding Agent (`pi.dev/packages`)

Includes 5 native Pi tools (`rust_convert_assess`, `rust_convert_plan`, `rust_convert_guard`, `rust_convert_oracle`, `rust_convert_memory`), 3 TUI slash commands (`/rust-convert-assess`, `/rust-convert-plan`, `/rust-convert-guard`), prompt templates, and all six skills:

```bash
pi install npm:rust-convert
# or from GitHub:
pi install git:github.com/TranHoaiPhu/rust-convert
# or try once:
pi -e npm:rust-convert
```

### Antigravity

```bash
agy plugin install https://github.com/TranHoaiPhu/rust-convert
```

### OpenAI Codex CLI

```bash
codex plugin marketplace add TranHoaiPhu/rust-convert
codex plugin add rust-convert@rust-convert
```

### Gemini CLI

```bash
gemini extensions install https://github.com/TranHoaiPhu/rust-convert
```

### Vercel Agent Skills (`skills.sh`)

```bash
npx skills add TranHoaiPhu/rust-convert
```

### Multi-Harness CLI Installer (Cursor, OpenCode, GitHub Copilot, `.agents/skills`)

```bash
npx rust-convert install
npx rust-convert install --agent cursor --agent opencode --scope project
npx rust-convert install --list
```

See [docs/harnesses.md](https://github.com/TranHoaiPhu/rust-convert/blob/main/docs/harnesses.md) for the full support matrix.

---

## CLI Quickstart

Requires Node.js 20+. Zero runtime dependencies; no Rust toolchain is needed to assess, plan, lock tests, or run differential oracles.

```bash
# 1. Assess any repository (try the bundled runnable example)
npx rust-convert assess examples/polyglot-service

# 2. Generate a wave-ordered migration plan + Keep-in-Host ledger + crate matrix
npx rust-convert plan examples/polyglot-service -o RUST-MIGRATION-PLAN.md

# 3. Lock pre-port test hashes, strict assertion counts, and golden fixtures
npx rust-convert guard lock .

# 4. Run CLI differential oracle with byte-offset fingerprinting and --redact privacy mode
npx rust-convert oracle \
  --baseline "python3 legacy/cli.py" \
  --candidate "./target/release/app" \
  --cases ./oracle/cases.jsonl \
  --stderr ignore \
  --repeat 3 \
  --redact

# 5. Run HTTP shadow differential oracle (manual redirects, header checks, redacted diffs)
npx rust-convert oracle --http \
  --baseline-url http://127.0.0.1:8000 \
  --candidate-url http://127.0.0.1:8001 \
  --cases ./oracle/http-cases.jsonl \
  --redact

# 6. Verify test integrity locally or anchored against base branch in CI
npx rust-convert guard verify . --against origin/main

# 7. Record a Loop-3 invariant for future coding-agent sessions
npx rust-convert memory add . \
  --rule "Match Python json.dumps ensure_ascii=True surrogate escaping in tool payloads" \
  --category byte-parity \
  --trap PY-JSON-ASCII
```

### Real Output on `examples/polyglot-service`

Reproduce directly with `node bin/rust-convert.js assess examples/polyglot-service` (verified in CI by `tests/assess-and-plan.test.js`):

```text
rust-convert assess v1.0.0
Recommendation: selective-migration
Languages: python(5), typescript(1)
Units: 6 total | port-hot-path: 1 | port-batch-ffi: 2 | keep-in-host: 2 | blocked: 1
Files: 6 source, 1 test, 0 UI | 143 LOC
Start here: src/stream_router, src/batch_packer, src/text_codec

Unit Verdicts:
  [PORT-HOT-PATH] wave=1 src/stream_router (python, 30 LOC, density=61.67, score=61/100, tests=1)
    Strategy: full-hot-path (standalone binary / axum or clap front-door)
    Traps:    FFI-CHATTER-STREAM(2), PY-FLOOR-DIV(2), PY-JSON-ASCII(2), PY-BANKER-ROUND(1)
  [PORT-BATCH-FFI] wave=1 src/batch_packer (python, 50 LOC, density=19.2, score=80/100, tests=0)
    Strategy: coarse-batch-ffi (PyO3 (maturin))
    Traps:    PY-FLOOR-DIV(1)
  [PORT-BATCH-FFI] wave=1 src/text_codec (typescript, 39 LOC, density=92.56, score=80/100, tests=0)
    Strategy: coarse-batch-ffi (napi-rs / wasm-bindgen)
    Traps:    JS-UTF16-INDEX(3)
  [KEEP-IN-HOST] wave=1 src/embeddings (python, 9 LOC, density=0, score=25/100, tests=0)
    Why:      Already executes compiled native kernels (Numba/Cython/PyTorch/JAX/NumPy C-ops); Rust speedup is usually negligible.
  [KEEP-IN-HOST] wave=1 src/db (python, 9 LOC, density=0, score=20/100, tests=0)
    Why:      Tightly coupled to host-only framework/runtime dependency (django).
  [BLOCKED] wave=1 src/plugins (python, 6 LOC, density=0, score=15/100, tests=0)
    Why:      Uses dynamic code execution or runtime evaluation (eval/exec/new Function/importlib).
```

---

## 3-Loop Verification Architecture

| Loop | Command | Purpose |
| --- | --- | --- |
| **Loop 1: Inner Sandbox** | `npx rust-convert oracle` | Deterministic local byte-level comparison grouping mismatches into ranked `distinctDifferences` clusters (`JSON_ASCII_ESCAPE_MISMATCH`, `JSON_NUMERIC_FORMAT_MISMATCH`, `JSON_KEY_ORDER_MISMATCH`, `RAW_BYTE_MISMATCH`). |
| **Loop 2: Outer Shadow (`--redact`)** | `npx rust-convert oracle --http --redact` | Privacy-preserving replay against baseline and candidate servers without logging raw inputs, outputs, or object key names. |
| **Loop 3: Memory Ledger** | `npx rust-convert memory add` + `hooks/session-context.js` | Persists PR review fixes and parity invariants to `.rust-convert/RULES.md`, automatically injected on SessionStart. |

---

## Agent Skills, Slash Commands & Reviewer Personas

| Skill | Slash Command | Responsibility |
| --- | --- | --- |
| [`rust-convert-assess`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-assess/SKILL.md) | `/rust-convert:assess` | Keep-vs-Port triage, FFI crossing economics, and hard gate against premature code generation. |
| [`rust-convert-plan`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-plan/SKILL.md) | `/rust-convert:plan` | Wave-ordered migration roadmap, Keep-in-Host ledger, crate substitution matrix, equivalence contract, and kill-switch design. |
| [`rust-convert-port`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-port/SKILL.md) | - | Faithful-first Rust translation with [language trap reference](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-port/references/semantic-traps.md), zero silent `unwrap()`, and optional `rust-anything` interop. |
| [`rust-convert-oracle`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-oracle/SKILL.md) | `/rust-convert:oracle` | 3-loop differential verification, `--redact` diagnosis, and Loop-3 memory capture. |
| [`rust-convert-guard`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-guard/SKILL.md) | `/rust-convert:guard` | Hard prohibition against weakening assertions, deleting/skipping tests, re-locking, or editing golden fixtures. |
| [`rust-convert-cutover`](https://github.com/TranHoaiPhu/rust-convert/blob/main/skills/rust-convert-cutover/SKILL.md) | `/rust-convert:cutover` | Verification-before-completion gate: `guard verify`, `cargo clippy -D warnings`, oracle parity, end-to-end benchmarks, and rollback proof. |

Read-only reviewer personas in `agents/`: [`portability-skeptic.md`](https://github.com/TranHoaiPhu/rust-convert/blob/main/agents/portability-skeptic.md), [`semantic-parity-auditor.md`](https://github.com/TranHoaiPhu/rust-convert/blob/main/agents/semantic-parity-auditor.md), [`test-integrity-reviewer.md`](https://github.com/TranHoaiPhu/rust-convert/blob/main/agents/test-integrity-reviewer.md), and [`ffi-boundary-architect.md`](https://github.com/TranHoaiPhu/rust-convert/blob/main/agents/ffi-boundary-architect.md).

---

## GitHub Actions & `pre-commit` CI Integration

Commit `.rust-convert/guard-lock.json` on your main branch before opening migration PRs, then enforce the gate with the bundled composite GitHub Action (`action.yml`):

```yaml
name: Rust Migration Integrity Gate
on: [pull_request]

jobs:
  rust-convert-guard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: TranHoaiPhu/rust-convert@v1
        with:
          mode: guard
          against: origin/main
```

Or run locally on every commit via [`pre-commit`](https://pre-commit.com) (`.pre-commit-hooks.yaml`):

```yaml
repos:
  - repo: https://github.com/TranHoaiPhu/rust-convert
    rev: v1.1.0
    hooks:
      - id: rust-convert-guard
```

## Support & Sponsor

`rust-convert` is free, zero-dependency, and MIT-licensed. If it saved your team from a bad rewrite or caught a production parity regression, consider giving it a star on [GitHub](https://github.com/TranHoaiPhu/rust-convert) so other engineers can discover it, or sponsoring ongoing maintenance on [GitHub Sponsors](https://github.com/sponsors/TranHoaiPhu).

<p>
  <a href="https://github.com/TranHoaiPhu/rust-convert"><img src="https://img.shields.io/badge/Star_on_GitHub-TranHoaiPhu%2Frust--convert-DC8621?style=for-the-badge&logo=github&logoColor=white" alt="Star rust-convert on GitHub" /></a>
  <a href="https://github.com/sponsors/TranHoaiPhu"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-db61a2?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub" /></a>
</p>

## Acknowledgments

Skill structure, anti-rationalization tables, and TDD-style pressure-testing conventions draw inspiration from [obra/superpowers](https://github.com/obra/superpowers).

## Related Tools

- [cachescope](https://github.com/TranHoaiPhu/cachescope) — Offline prompt cache analyzer, miss debugger, and 5m vs 1h TTL ROI simulator for Claude Code, Pi, and Codex CLI.
- [hardenship](https://github.com/TranHoaiPhu/hardenship) — Zero-dependency defensive SAST, secret scanner, `dist/` release-artifact gate, and 5-layer hardening plugin.

## License

MIT © [Tran Hoai Phu](https://github.com/TranHoaiPhu)
