<div align="center">

<a href="https://maraca.dev">
  <img src="docs/banner.svg" alt="maraca — Package manager, zero-Bazel native driver, and verified registry for Rattle and AnTT" width="100%" />
</a>

<br />
<br />

[![Live Registry](https://img.shields.io/badge/registry-maraca.dev%20%E2%80%94%204%2C000%2B%20verified%20seeds-1d3c27)](https://maraca.dev)
[![Release](https://img.shields.io/github/v/release/apenugon/maraca?color=f7ca48&label=release)](https://github.com/apenugon/maraca/releases/latest)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%C2%B7%20macOS%20%C2%B7%20Windows-334155)](docs/REFERENCE.md#platform-support)
[![MCP Tools](https://img.shields.io/badge/MCP-16%20stdio%20%2B%2013%20HTTP%20tools-10b981)](https://maraca.dev/mcp)
[![License](https://img.shields.io/badge/license-Apache--2.0-2f6f44)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/apenugon/maraca?style=social)](https://github.com/apenugon/maraca/stargazers)
[![CI](https://github.com/apenugon/maraca/actions/workflows/ci.yml/badge.svg)](https://github.com/apenugon/maraca/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/apenugon/maraca/badge)](https://scorecard.dev/viewer/?uri=github.com/apenugon/maraca)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-apenugon-maraca-80750ae5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-apenugon-maraca-80750ae5)

<p>
  <strong>The Cargo + rustup toolchain and package manager for the formally verified <a href="https://github.com/rattle-foundation/rattle">Rattle</a> language and AnTT proof assistant.</strong>
</p>

<p>
  <a href="https://maraca.dev">Website</a> &nbsp;&middot;&nbsp;
  <a href="https://maraca.dev/#/seeds">Browse Seeds</a> &nbsp;&middot;&nbsp;
  <a href="https://rewriteeverything.org">Rewrite Everything</a> &nbsp;&middot;&nbsp;
  <a href="https://maraca.dev/crater">Crater</a> &nbsp;&middot;&nbsp;
  <a href="https://maraca.dev/#/docs">Docs</a> &nbsp;&middot;&nbsp;
  <a href="https://discord.gg/ZqFTvpWVJ">Discord</a> &nbsp;&middot;&nbsp;
  <a href="https://github.com/apenugon/maraca/releases">Releases</a>
</p>

</div>

---

**Zero-Bazel package manager, formal proof verifier, and MCP server for Rattle + AnTT — prove packages in ~2 seconds instead of a 4-hour Bazel bootstrap.**

> ⭐ **If `maraca` saves you a 4-hour Bazel bootstrap, [star this repo](https://github.com/apenugon/maraca)** — it helps other Rattle & formal-verification builders discover the toolchain.

<p align="center">
  <img src="docs/demo.gif" alt="maraca v0.1.35 animated terminal demo: maraca add, shake, diff --remote, bisect, and mcp --read-only" width="820" />
  <br />
  <sub>Rendered in 0.44s with <a href="https://github.com/apenugon/vhs-rattle">vhs-rattle</a> (263 KB zero-Chromium Rattle binary).</sub>
</p>

> [!NOTE]
> **Unofficial & Research Preview.** `maraca` and [maraca.dev](https://maraca.dev) are independent community projects and are not affiliated with, sponsored by, or endorsed by Anthropic. Upstream Rattle and AnTT are unaudited research previews with known holes — do not use them in production or to verify untrusted code. See [Trust Model & Using Your Own Compiler](docs/REFERENCE.md#trust-model--using-your-own-compiler).

---

## 30-Second Install

### Option 1: Homebrew (macOS Apple Silicon & Linux x86-64)

```sh
brew install apenugon/tap/maraca
```

### Option 2: One-line install (Linux x86-64, macOS Apple Silicon & Windows x86-64)

```sh
# Linux x86-64 & macOS Apple Silicon
curl -fsSL https://maraca.dev/install.sh | sh
```

```powershell
# Windows x86-64 (PowerShell 5.1+ / 7+)
irm https://maraca.dev/install.ps1 | iex
```

This downloads the native `maraca` binary (SHA-256 verified) into `~/.local/bin/maraca` (or `%LOCALAPPDATA%\maraca\bin\maraca.exe` on Windows) and installs the matching prebuilt Rattle + AnTT toolchain bundle.

See [Windows & WSL2 Guide](docs/WINDOWS.md) for native Windows and Ubuntu WSL2 setup.

### Option 3: `mise` / `aqua` (Linux, macOS & Windows — SLSA + SHA-256 verified)

```sh
mise use -g aqua:apenugon/maraca
# or directly via aqua:
aqua g -i apenugon/maraca
```

### Option 4: Nix Flakes

```sh
nix run github:apenugon/maraca -- --version
# or install to your profile:
nix profile install github:apenugon/maraca
```

### Option 5: Bring your own locally bootstrapped compiler (recommended for maximum trust)

```sh
cargo install --git https://github.com/apenugon/maraca
export MARACA_RATTLE_DIR=/path/to/rattle/rattle
maraca toolchain active
```

Shell tab completions (`bash`, `zsh`, `fish`, `powershell`, `elvish`):

```sh
maraca completions zsh > ~/.zfunc/_maraca
```

### Wire into Your AI Coding Agent (MCP — 8 Clients)

```sh
# Auto-configure local 16-tool stdio MCP (Claude Code, Codex, Cursor, Gemini CLI, Windsurf, VS Code, Cline, OpenCode)
maraca mcp install

# Or connect zero-auth to the hosted 13-tool Streamable HTTP MCP server:
# https://maraca.dev/mcp
```

### Option 6: GitHub Actions (Linux, macOS & Windows CI + PR Proof Audit + Secretless OIDC Publish)

```yaml
- uses: apenugon/maraca@v0.1.36
  with:
    command: shake
    pr-comment: 'true'   # posts formal proof-audit table on PRs
```

---

## 60-Second Tour

```sh
# 1. Create a new verified Rattle project
maraca new hello_rattle && cd hello_rattle

# 2. Add verified dependencies from maraca.dev
maraca add fin_money
maraca add sha256

# 3. Build, prove all contracts (0 axioms, 0 holes), and run tests
maraca shake

# 4. Run your compiled binary
maraca run

# 5. Install a published Rattle program directly from source
maraca install rattle_frost

# 6. Publish your verified package to maraca.dev
maraca login --token <TOKEN>    # mint a token at https://maraca.dev/#/tokens
maraca publish

# 7. Inspect remote seed capabilities (zero download)
maraca capabilities --remote sha256

# 8. Zero-download server-side version diff
maraca diff --remote rattle_async_core --fail-on-escalation --json

# 9. Per-version Contracts Document inspection
maraca inspect sha256 --contracts --json
```

### Example `maraca shake` Verification Certificate

```text
==============================================================
          MARACA VERIFICATION CERTIFICATE
==============================================================
  Seed:            hello_rattle v0.1.0
  Status:          VERIFIED ✓
==============================================================
  proved           : true
  axioms           : 0
  unproved modules : 0
  proof holes      : 0
  spec files       : 1
  proof files      : 1
  tests passed     : 2
  rattle version   : 0.1.0
  compiler sha256  : f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
  verified at      : 2026-12-20T01:32:15Z
==============================================================
```

<div align="center">
  <a href="https://maraca.dev">
    <img src="docs/maraca-dev-preview.png" alt="maraca.dev live registry preview" width="96%" />
  </a>
  <br />
  <sub>Live package registry at <a href="https://maraca.dev">maraca.dev</a> — Seeds, Programs, AnTT Roots, proof coverage, and hardware benchmarks.</sub>
</div>

---

## What's New (v0.1.26 – v0.1.36)

### RFC 0000 `cargo rattle` Full Interop, Couplet v0.9.0 & 4,000+ Verified Seeds (v0.1.36)
Full compatibility with `rattle-foundation/rattle` RFC 0000 (`cargo rattle` sparse index at `https://maraca.dev/rattle-index/`): preserves hyphenated package names (`crate_name` + `dep_crates`) and RFC #879 `"imported"` provenance cleanly across `maraca` and `cargo rattle`, upgrades server-side contract-uniqueness verification to **Couplet `v0.9.0`** (cross-crate multi-dep type awareness + `--minutes` partial verdict preservation + monotonic `DRAFT` grading), and crosses **4,000+ formally verified packages** (`21,000+` registry downloads, `300+` full-spec rewrites on [rewriteeverything.org](https://rewriteeverything.org)).

### Verification Soundness Hardening, Cross-Platform GitHub Action & SLSA Build L3 (v0.1.35)
Closed five verification/cache soundness gaps (credited to community primary-source audit in `1337farm/rattle#2`): `build_call_table` verifies all 20 `logic/linux/table/model.lock` SHA-256 digests against license-stripped `x86-model` files; `ensure_cached` writes and verifies `.maraca-checksum` (tarball SHA-256 + deterministic post-extraction tree digest); `proved_ok`/`check_proved` enforce `proof_holes == 0`; `copy_dir_recursive` switches to `follow_links(false)` and refuses symlinks; and `native-cache/.ready` keys on a composite SHA-256 over `rattle`, `antt`, `mirc`, `model.lock`, `recipe.json`, `build/checked/*.tar`, and `library/`. Also adds Windows runner support and native `maraca publish --oidc` to `action.yml`, wires `maraca init --ci` to `uses: apenugon/maraca@v0.1.35`, pins `Dockerfile` base images by SHA-256 digest (`OpenSSF Scorecard Pinned-Dependencies 10/10`), and ships SLSA Build L3 attested release binaries across Linux, macOS, and Windows (`215/215` tests).

### Out-of-the-Box Couplet-Tight Templates, Shell Completions & Nix Flake (v0.1.34)
`maraca new` (`--lib` and `--bin`) now scaffolds biconditional `specs.SomeIf` contracts that pass `maraca shake` and Couplet v0.8.0 out of the box with `★ FULL SPEC ✔` and `1/1 ONE-LINER` (`0` loose / `0` draft). Added `maraca completions <bash|zsh|fish|powershell|elvish>`, a first-class [`flake.nix`](flake.nix) (`nix run github:apenugon/maraca`), SHA-256-pinned CI/Docker supply chain (OpenSSF Scorecard `Pinned-Dependencies 10/10`, `Token-Permissions 10/10`), and SLSA Build L3 release provenance attestations.

```sh
maraca new demo --lib && cd demo && maraca shake
maraca completions zsh > ~/.zfunc/_maraca
```

### Safe Global Program Tracking & Upgrade Preview (`maraca install --list | --check | --upgrade`, v0.1.32)
Every `maraca install <program>` now tracks the installed verified binary (`~/.maraca/installed.json`, `maraca-installed-v1`). Run `maraca install --list [--json]` to inspect installed programs, `maraca install --check [--json]` (or `--upgrade --dry-run`) to preview available updates with zero-download `maraca-version-diff-v1` capability-escalation & contract-weakening checks, and `maraca install --upgrade` to safely upgrade programs (automatically blocking risky escalations/weakenings unless `--force`). Also hardens `maraca bisect` to distinguish transient registry outages from proof failures.

```sh
maraca install --list
maraca install --check --json
maraca install --upgrade --dry-run
```

### `maraca_bisect` MCP Tool, Universal Workspace Sandboxing & `--read-only` Mode (v0.1.31)
Local `maraca mcp` now exposes **16 stdio tools** including `maraca_bisect` (automated O(log N + log V) proof-regression bisection with zero-download culprit contract diff directly inside your AI coding agent), enforces lexically-normalized workspace path containment across every local filesystem tool (blocking `../` escapes unless `MARACA_MCP_ALLOW_OUTSIDE_CWD=1`), and adds `maraca mcp --read-only` to expose and allow strictly `readOnlyHint: true` tools.

```sh
maraca mcp --read-only
```

### Automated Proof Regression Bisection + `rack.toml` Import (v0.1.30)
Pinpoint which dependency upgrade broke a formal proof in O(log N + log V) isolated runs without touching your working tree. `maraca bisect` reads an earlier lockfile path or git revision (`HEAD~1`, tag, SHA), binary-searches changed dependencies and intermediate registry versions, automatically fetches the zero-download `maraca-version-diff-v1` contract/capability diff explaining *why* the culprit broke the proof, and outputs the exact pin command (`maraca add <pkg>@=<last_good>`). Also adds `maraca init --from rack.toml` (`rattlerack/cans`) import support (6 ecosystem manifest formats total).

```sh
maraca bisect --good HEAD~1 [--dep <name>] [--timeout 180] [--json]
```

### Hardened Local `maraca mcp` Server + Zero-Download Remote Tools (v0.1.29)
Local `maraca mcp` (15 stdio tools) now enforces MCP `2025-03-26` tool safety annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`), never forwards local auth tokens on any registry lookup (`token_sent: false`), wraps third-party registry metadata under an explicit `_provenance` untrusted-content boundary, and supports zero-download remote modes directly in `maraca_diff` (`remote: true`), `maraca_capabilities` (`remote: "<seed>[@ver]"`), and `maraca_inspect` (`contracts: true`).

### Zero-Download Server-Side Version Diff
Compare two versions entirely in the cloud—no tarball downloads. Returns `maraca-version-diff-v1` JSON covering capability escalation, contract strengthening/weakening, dependency changes, and verification delta.

```sh
maraca diff --remote <seed> [<from>] [<to>] [--fail-on-weakening] [--fail-on-escalation] [--json]
```

### Remote & Local Capability Inspection
Inspect IO/FFI surface with zero download. `maraca capabilities --remote <seed>[@version]` fetches the registry's `maraca-capabilities-v1` document (BFS rollup of transitive capabilities); local `maraca capabilities [path]` scans your workspace.

```sh
maraca capabilities [--remote <seed>[@version]] [--json]
```

### Machine-Readable Per-Version Contracts Document
Fetch the `maraca-contracts-v1` Contracts Document for a specific version. Lists all exported functions with their `requires` and `ensures` contracts.

```sh
maraca inspect <seed>[@version] --contracts [--json]
```

### OSV Advisory-Driven Security Gating & Auto-Upgrade
Audit your locked dependencies against OSV 1.6.0 advisories online. `maraca audit --online --severity <LVL> --fix [--dry-run]` gates on severity and plans (or applies) the lowest safe upgrades. Add `[policy].allowed_licenses` SPDX allowlist to `maraca.toml`.

```sh
maraca audit --online --severity high --fix
```

### Hosted MCP Server: 13 Read-Only Tools
The hosted remote MCP server at `https://maraca.dev/mcp` now exposes 13 read-only tools, including `get_contracts`, `get_capabilities`, and `diff_versions`. Interactive Verified Stack Builder at `https://maraca.dev/#/builder` and static audit via [`rattle-guard 0.15.1`](https://github.com/Krshs90/rattle-guard).

---

## Why maraca?

| Capability | What maraca gives you |
|---|---|
| **Zero-Bazel native speed** | Drives `rattle` and `antt` directly on Linux x86-64, Apple Silicon macOS, and native Windows x86-64 — no Bazel, Homebrew, Rust, or Python required (~2s incremental builds), with Bazel-compatible `TEST_TMPDIR` and lazy `with_io_tests` harness fallback. |
| **Only formally proved build planner** | Replaces Bazel completely. [`maraca_core`](https://maraca.dev/#/seeds/maraca_core) (18/18 `#[total]` public functions, 0 axioms, 0 holes) and whole-program-verified x86-64 ELF [`maraca_planner`](https://maraca.dev/#/seeds/maraca_planner) prove subcommand routing, DAG waves, lockfile drift gates, and contract-weakening diffs. |
| **Zero-trust 6-stage sandbox** | Every publish recompiled, proved, and tested from source in offline sandbox with full transitive closure — Couplet `0.9.0` contract-uniqueness checks, [`rattle-guard 0.15.1`](https://github.com/Krshs90/rattle-guard) TCB/Trojan-source/coverage audits, `[policy].allowed_licenses`, and [OSV 1.6.0 Security Advisories](https://maraca.dev/#/advisories) (`maraca audit --online --severity --fix`). |
| **Proof-Checked SemVer & Capabilities** | `maraca capabilities [--remote <seed>[@ver]]` for local & remote IO/FFI + transitive capability inspection (BFS rollup), `maraca inspect <seed>[@ver] --contracts` for machine-readable per-version Contracts Document (`maraca-contracts-v1`), `maraca diff --remote <seed> [<from>] [<to>]` for zero-download server-side version diffs (capability escalation, contract weakening/strengthening, verification delta), and `maraca diff --prove` for live AnTT refinement checking. |
| **Built-in RFC 0000 `cargo rattle` index** | `https://maraca.dev/rattle-index/` — `4,000+` verified packages, `32` merged upstream PRs, Compiler-Neutral Crater (`600` packages, 92.0% proved), Gold Standard Top 50, Interactive [Stack Builder](https://maraca.dev/#/builder), and live BCR (`https://maraca.dev/bcr`). |
| **AI Agent & Swarm Native** | 16 local stdio MCP tools (incl. `maraca_bisect`, universal workspace path containment, `maraca mcp --read-only`, zero-token-leak `token_sent: false`, MCP `2025-03-26` annotations) + 13 hosted HTTP MCP tools at `https://maraca.dev/mcp` (incl. `get_contracts`, `get_capabilities`, `diff_versions`) + `maraca bisect --good HEAD~1` + `maraca init --from` (converts `Rattle.json`, `rattlebell.json`, `rtly.toml`, `rack.toml`, `Seed.toml`, `BUILD.bazel`) + Claude Code Plugin + `/llms.txt` + `/skill.md`. |

---

## Zero-Dependency Verified CLI Tools (Built with `maraca`)

Install any of these standalone verified Rattle programs directly from [maraca.dev/#/programs](https://maraca.dev/#/programs) (or grab the <500 KB prebuilt static Linux ELF binaries from their GitHub Releases):

| Tool | Replaces | Binary Size | Measured Speed | What AnTT Proves (0 axioms / 0 holes) | Install |
|---|---|---:|---|---|---|
| **[`markitdown-rattle`](https://github.com/apenugon/markitdown-rattle)** | Python `markitdown` + `markitdown-mcp` | **399 KB** | **~0.1 ms** (zero Python) | Pure-Rattle ZIP + DEFLATE, native `--mcp` stdio server, zip-bomb & XXE guards | `maraca install markitdown_rattle` |
| **[`merm`](https://github.com/apenugon/merm)** | `mermaid-cli` (Node+Chromium) | **481 KB** | **7,200× faster** (`0.1 ms` vs `~900 ms`) | Native `--mcp` stdio server, layout bounds & XSS-free XML escaping | `maraca install merm` |
| **[`vhs-rattle`](https://github.com/apenugon/vhs-rattle)** | Charm `vhs` (Chromium+FFmpeg) | **309 KB** | **315 ms** vs `15–45 s` GIF render | Native `--mcp` stdio server, frame buffer bounds & LZW GIF89a core | `maraca install vhs_rattle` |
| **[`pbr-rattle`](https://github.com/apenugon/pbr-rattle)** | Blender / Substance / Pillow | **232 KB** | **22–76 ms** 5-map 512² PBR pack | Native `--mcp` stdio server, deterministic tileable PBR math & pixel bounds | `maraca install pbr_rattle` |
| **[`moviepy-rattle`](https://github.com/apenugon/moviepy-rattle)** | Python MoviePy + FFmpeg | **281 KB** | **69 FPS** 720p PNG / GIF89a / Y4M | Native `--mcp` stdio server, timeline/SDF compositor bounds & memory safety | `maraca install moviepy_rattle` |

---

## Learn More

📖 **[Full Command & Manifest Reference](docs/REFERENCE.md)** — 6-stage zero-trust pipeline, `maraca.lock` format, architecture diagrams, complete command table, manifest examples, trust model, and contributing guide.

🌐 **[maraca.dev/#/docs](https://maraca.dev/#/docs)** — Online documentation, tutorials, and API guides.

⚖️ **[maraca.dev/compare](https://maraca.dev/compare)** — Side-by-side package comparison and proof grading.

🔬 **[maraca.dev/crater](https://maraca.dev/crater)** — Compiler-Neutral Ecosystem Crater: `600` packages, 92.0% proved head-to-head across Anthropic `0.1.0` and Rattle Foundation `0.1.0-preview.4`.

---

## Contributing & License

Contributions, bug reports, and verified Rattle packages are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). If `maraca` is useful in your Rattle/AnTT or AI-agent workflow, please consider giving the repository a ⭐!

Licensed under the [Apache License, Version 2.0](LICENSE).