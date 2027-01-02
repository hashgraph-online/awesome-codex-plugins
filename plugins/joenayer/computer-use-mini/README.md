<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero.svg" />
  <img src="docs/assets/hero.svg" alt="computer-use-mini" width="100%" />
</picture>

<p>
  <a href=".woodpecker/ci.yml"><img src="https://img.shields.io/badge/CI-Woodpecker-10704c?style=flat-square&logo=woodpeckerci&logoColor=white" alt="Woodpecker CI" /></a>
  <a href="Cargo.toml"><img src="https://img.shields.io/badge/Rust-1.85%2B-c23b19?style=flat-square&logo=rust&logoColor=white" alt="Rust 1.85+" /></a>
  <a href="Cargo.toml"><img src="https://img.shields.io/badge/unsafe__code-forbid-10704c?style=flat-square&logo=rust&logoColor=white" alt="unsafe_code = forbid" /></a>
  <a href="server.json"><img src="https://img.shields.io/badge/MCP-2025--06--18-202224?style=flat-square&logoColor=white" alt="MCP 2025-06-18" /></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/release-v0.10.29-c23b19?style=flat-square&logoColor=white" alt="v0.10.29" /></a>
  <a href="https://crates.io/crates/mini-mcpd"><img src="https://img.shields.io/crates/v/mini-mcpd?style=flat-square&color=c23b19&logo=rust&logoColor=white" alt="crates.io" /></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=computer-use-mini"><img src="https://img.shields.io/badge/MCP%20Registry-live-10704c?style=flat-square&logoColor=white" alt="Official MCP Registry" /></a>
  <a href="Cargo.toml"><img src="https://img.shields.io/badge/platforms-Linux%20%7C%20Windows%20%7C%20macOS-28292a?style=flat-square&logoColor=white" alt="Linux | Windows | macOS" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-63676c?style=flat-square&logoColor=white" alt="MIT OR Apache-2.0 License" /></a>
</p>

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-joenayer-computer-use-mini-460036dd/badge.svg)](https://www.tensorblock.co/mcp/servers/github-joenayer-computer-use-mini-460036dd)

**One HTTPS link for local computer use and your real signed-in Chrome.**

Single safe Rust binary (`8.6 MB` Linux / `8.1 MB` Windows · `~8 MB` idle RAM · zero Node · zero Docker · zero `unsafe`).

**[Live Interactive Demo](https://joenayer.github.io/computer-use-mini/)** · **[Watch 27s Narrated Launch Video](https://joenayer.github.io/computer-use-mini/launch-video-16x9-narrated.mp4)** · **[Releases](https://github.com/joenayer/computer-use-mini/releases)**

[Quick Start](#quick-start) · [Beginner Guides](docs/guides/README.md) · [Clients](#connect-any-ai-client) · [Control Center](#control-center--chrome-bridge) · [Benchmarks](#benchmarks) · [21 Tools](#tool-surface-21-tools) · [Security](#security-model)

</div>

<p align="center"><img src="docs/assets/demo.gif" alt="computer-use-mini 20-second demo" width="840" /></p>

## Quick Start (3 Steps, ~2 Minutes)

### Package Managers (crates.io, Homebrew, Scoop, Nix, Arch AUR & Official MCP Registry)

```bash
# Any OS with Rust / Cargo (or prebuilt via cargo-binstall)
cargo install mini-mcpd
cargo binstall mini-mcpd
```

```bash
# macOS / Linux (Homebrew)
brew install joenayer/tap/computer-use-mini
```

```powershell
# Windows (Scoop)
scoop bucket add joenayer https://github.com/joenayer/scoop-bucket
scoop install computer-use-mini
```

```bash
# Nix / NixOS
nix run github:joenayer/computer-use-mini
```

```bash
# Arch Linux (AUR — PKGBUILD in packaging/aur/)
yay -S computer-use-mini-bin
# or: paru -S computer-use-mini-bin
```

Also listed in the **[Official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=computer-use-mini)** as `io.github.joenayer/computer-use-mini` (with [glama.json](glama.json) and [llms.txt](llms.txt) / [llms-install.md](llms-install.md)).

### Install the First-Party Agent Skill (or Paste Setup Prompt into Your Coding Agent)

```bash
# Install the first-party SKILL.md into Claude Code, Cursor, Codex, Gemini CLI, Windsurf, etc.
npx skills add joenayer/computer-use-mini
```

Or copy-paste this prompt into any coding agent to install, connect, and verify `mini-mcpd` automatically:

```text
Follow https://raw.githubusercontent.com/joenayer/computer-use-mini/main/llms-install.md to install `mini-mcpd`, run `mini-mcpd --init --preset gemini-safe` (least-privilege baseline for any client), preview my client config with `mini-mcpd connect <client> --dry-run` for my approval before running `mini-mcpd connect <client>`, and verify with `mini-mcpd --doctor --json`.
```

### 1. Install
Copy and paste one command for your computer:

```bash
# macOS or Linux
curl -fsSL https://raw.githubusercontent.com/joenayer/computer-use-mini/main/scripts/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/joenayer/computer-use-mini/main/scripts/install.ps1 | iex
```

### 2. Open the Setup Guide
Run `mini-mcpd --gui` (or open **computer-use-mini** from the Windows Start menu). In the setup guide:
- Pick your AI app (**Gemini**, **Claude**, **ChatGPT**, **Cursor**, etc.).
- Click **Start Quick Tunnel** if you're connecting a cloud AI app.
- Click **Copy URL** to copy your private link.

### 3. Paste & (Optional) Connect Chrome
Paste the link into your AI app's **MCP / Connectors** settings and ask **"What's running on my computer?"** to confirm it works. To let your AI use your signed-in Chrome tabs, click **Set up Chrome** in the Control Center.

New to MCP? See the plain-English **[Beginner Guides](docs/guides/README.md)** (2-minute Gemini setup, signed-in Chrome 2FA handoff, phone access, and folder locks).

<details>
<summary>Advanced / CLI options</summary>

Pin a specific release or custom directory with `MINI_MCP_VERSION=v0.10.29` and `MINI_MCP_INSTALL_DIR=...`, or configure from the terminal:

```bash
mini-mcpd --init --preset gemini-safe --client gemini
# Or one-command atomic registration (creates .bak backup; supports --dry-run, --rollback, --disconnect)
mini-mcpd connect <claude|claude-code|cursor|vscode|gemini|codex|opencode|windsurf|zed|cline>
mini-mcpd --mcp-config --client <claude|claude-code|cursor|vscode|gemini|codex|opencode|windsurf|zed|cline> --write
mini-mcpd --doctor
mini-mcpd failures --window 24h
```

</details>

> If `computer-use-mini` saved you from Docker/Node bloat or login-wall retries, consider starring the repo on GitHub. It helps more developers find it and unlocks community awesome-lists (`25★` / `50★` gates).

## Why `computer-use-mini`

Cloud AI apps (Gemini, Claude.ai, ChatGPT) usually accept a single remote HTTPS MCP URL and cannot run local `stdio` servers. Existing local computer-use stacks often glue together 3–5 Python, Node, and Docker processes that consume 500 MB–2 GB of RAM, burn 70,000+ schema tokens, hijack your mouse, and stall on login or 2FA screens.

`computer-use-mini` (`mini-mcpd`) consolidates the full stack into one zero-`unsafe` Rust binary:

- **One HTTPS URL, Zero OAuth Dance**: Constant-time high-entropy capability URLs paired with a built-in **1-click Cloudflare Quick Tunnel** (or your own permanent named tunnel). Paste one URL into Gemini, Claude.ai, ChatGPT, Cursor, or VS Code.
- **Real Signed-In Chrome + Live Human Takeover**: A lightweight Chrome MV3 extension with native CDP fallback (`profile="user"` + `profile="agent"`). Agent tabs live in color-coded Tab Groups with a floating **Control Pill** (`Working...` / `Take control` / `Done`) and toolbar popup. Click **Take control** to pause the agent for 2FA or CAPTCHAs, then **Done** to resume.
- **Fast, Small, and Token-Efficient**: 21 strict-schema tools (`< 5,000` tokens, 94% smaller than 92-tool stacks) covering Shell, Persistent PTYs, Ripgrep/Atomic FS (with 64 MB rollback), PDF/DOCX/XLSX/Image reads, Signed-In Browser, background Desktop GUI (`MainWindowHandle=0` on Windows, X11/AT-SPI2 on Linux), compound `batch`, and 5 built-in MCP Prompts. Snapshots run in **5.21 ms** (**1.58 ms / ~65 tokens** with `since="latest"` diffs), cutting end-to-end LLM tokens by **59%–72%** vs. Playwright MCP and Chrome DevTools MCP.
- **Loopback Control Center (`/ui`)**: Mint isolated links per agent (*Gemini Research — Read-Only*, *Claude Code — Shell + FS*, *Ops — Full*), toggle any of the 21 tools (`Off` / `RO` / `Scoped` / `Full`) with zero restart, and monitor live activity, `audit.jsonl`, and persistent `tool-failures.jsonl` patterns (`mini-mcpd failures`).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/architecture.svg" />
    <img src="docs/assets/architecture.svg" alt="computer-use-mini Architecture" width="100%" />
  </picture>
</p>

## Connect Any AI Client

| AI Client | Transport | Setup |
| :--- | :--- | :--- |
| **Gemini (Web / Custom MCP)** | Single HTTPS URL (Streamable HTTP) | Open `/ui`, pick **Gemini**, choose access & tunnel, paste the private URL |
| **Claude.ai / ChatGPT Connectors** | Single HTTPS URL (Streamable HTTP) | In Desk, choose **Link → Copy URL** and paste into Custom MCP / Connectors |
| **Gemini CLI** | Streamable HTTP (`httpUrl`) | `mini-mcpd --mcp-config --client gemini --write` |
| **Claude Desktop / Claude Code** | Streamable HTTP (`url`) | `mini-mcpd --mcp-config --client claude --write` |
| **OpenAI Codex** | Streamable HTTP (`~/.codex/mcp.json`) | `mini-mcpd --mcp-config --client codex --write` |
| **Cursor** | Streamable HTTP (`mcpServers`) | `mini-mcpd --mcp-config --client cursor --write` |
| **VS Code (Copilot MCP)** | Streamable HTTP (`servers`) | `mini-mcpd --mcp-config --client vscode --write` |
| **Windsurf / OpenCode / Zed / Cline** | Streamable HTTP | `mini-mcpd --mcp-config --client <windsurf\|opencode\|zed\|cline> --write` |

Full client setup guides and permanent Cloudflare Tunnel instructions: **[docs/CLIENTS.md](docs/CLIENTS.md)**. Copy-pasteable prompt recipes: **[docs/USE_CASES.md](docs/USE_CASES.md)**.

## Control Center & Chrome Bridge

Launch the localhost Control Center anytime with `mini-mcpd --gui` (opens `http://127.0.0.1:8790/ui` in Chrome/Edge app mode with zero console flash on Windows) or use the terminal UI with `mini-mcpd --tui`:

- **Desk & Console**: Share live agent records and per-tool permissions across 5 domains (Browser, Desktop, Files, Terminal, System). Cloud apps default to view-only permissions; pausing agents leaves the primary link active.
- **Activity & Audit Log**: Filter the last 50 live requests by agent, action, or outcome, and inspect persisted `audit.jsonl` events.
- **Settings & Connections**: Manage Chrome Bridge connection, preview per-agent tab colors and cursors, run host diagnostics (`--doctor`), and check/apply SHA-256 verified updates (`mini-mcpd --update` or automatic daily checks via `auto_update` in `policy.json`).
- **Interactive Local Demo**: Run `node scripts/portal_demo.cjs` and open `dist/portal/activity.html` or `dist/portal/setup.html` to explore the Control Center with sample data.
- **Chrome Bridge Extension (`extension/`)**: Connects over loopback WebSocket (`ws://127.0.0.1:8790/ws/ext`) with zero `--remote-debugging-port` flags. Package a store-ready zip anytime with `make ext-zip` (`docs/CHROME_WEB_STORE.md`).

## Benchmarks

### Live Linux & Windows Footprint (`v0.9.5`–`v0.10.x`)

Measured on Ubuntu 24.04 LTS x86_64 and headless Windows 11 x86_64 (`CREATE_NO_WINDOW`, `MainWindowHandle=0`):

| Metric | `computer-use-mini` | Legacy Multi-Process Stacks |
| :--- | :---: | :---: |
| **Windows 11 Headless Footprint** | **1 proc · `MainWindowHandle=0` · 10.8–13.3 MB PrivateMemory** | 3–6 procs / **176.8–753.7 MB RAM** |
| **Linux Warm `system_info` (p50)** | **0.22–0.57 ms** | 102.31 ms (**180x–463x faster**) |
| **Windows 11 Warm `system_info` (p50)** | **0.422 ms** | 228.57 ms (**541x faster**) |
| **Windows 11 4-Tool Parallel `batch`** | **29.16 ms** | 224.15 ms (**7.7x faster**) |
| **Verification Gate** | **43/43 E2E · 15/15 hostile-DOM E2E · 87/87 ext unit · 692+ Rust tests · 208/208 guardrails · 0 CVEs** | — |

### Same-Host Competing MCP Servers

| Metric | `computer-use-mini` | `@playwright/mcp` (`0.0.83`) | `chrome-devtools-mcp` (`1.2.0`) | `cua-driver` (`0.73.3`) |
| :--- | :---: | :---: | :---: | :---: |
| **Scope** | **Shell / PTY / FS / Browser / GUI / Batch** | Browser only | Browser only | Desktop GUI only |
| **Tools / Schema Tokens** | **21 / ~4,016 tok** (`16.1 KB`) | 25 / ~5,300 tok | 29 / ~5,823 tok | 66 / ~56,233 tok |
| **Idle / Warm RSS** | **~8–18.9 MB** (single Rust bin) | 116.3–325.6 MB | 387.9 MB (Node) | 229.3 MB (Rust) |
| **HN Snapshot Latency & Size** | **5.21 ms / ~2,533 tok** (**1.58 ms / ~65 tok** diff) | 32.4 ms / ~10,983 tok | 33.4 ms / ~8,979 tok | N/A |
| **HN Screenshot Latency & Size** | **23.32 ms / 66.2 KB** (WebP q=75) | 37.7 ms / 207.9 KB | 38.2 ms / 455.9 KB | N/A |
| **Static Read (`fast_fetch` ×4)** | **87.4 ms · 0 MB browser RAM** | ~1,005 MB Chromium | ~1,031 MB Chromium | N/A |

### Execution-Verified Benchmark (`gpt-6.2-sol`)

| MCP Server | Tools / Schema | Server RSS | Browser Pass (`T1–T5`) | Total Tokens (`T1–T5`) | `T3` Shadow DOM + Confirm |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`mini-mcpd` (browser-5 policy)** | **5 / 5.7k** | **10.82 MB** | **5/5 (100%)** | **64,924** | **12.18 s** |
| **`mini-mcpd` (full-21 unified)** | 21 / 17.6k | **11.69 MB** | **5/5 (100%)** *(6/6 all)* | 161,290 | 15.87 s |
| **`@playwright/mcp` 0.0.86** | 25 / 22.3k | 124.57 MB | 5/5 (100%) | 156,928 | 12.70 s |
| **`chrome-devtools-mcp` 1.15.0** | 33 / 34.7k | 125.30 MB | 5/5 (100%) | 233,700 | 12.99 s |

Full benchmark methodology and results: **[benchmarks/RESULTS.md](benchmarks/RESULTS.md)**.

### How `computer-use-mini` Compares to Computer-Use & Browser Agent Tools

Want **Gemini App computer use on Windows or Linux** (or outside the Apple Silicon Mac-only rollout)? Connect `mini-mcpd` as a custom Streamable HTTP MCP server in Gemini and control your real Windows 11, Linux, or macOS machine from any Gemini chat.

| Dimension | `computer-use-mini` | Gemini Computer Use | OpenAI Skydive | `browser-use` | Playwriter |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **OS & Availability** | **Windows, Linux, macOS (Intel + Apple Silicon), global** | Apple Silicon Mac only (macOS 15+, US/IN/JP/KR personal) | macOS (Windows planned), paid Pro/Business | Cross-platform (Python) | Cross-platform (Node.js) |
| **License & Control** | **MIT**, 100% local & self-hosted | Closed-source, Google Mac app | Closed-source, OpenAI-hosted | MIT (Python) | MIT (Node.js / TS) |
| **Runtime Footprint** | **Single ~8 MB Rust binary** (no Node, Python, or Docker) | Native Mac desktop app | Hosted / OpenAI client | Python + Playwright / Chromium | Node.js + Chrome extension |
| **Signed-In Chrome** | **MV3 extension + CDP fallback**, floating Control Pill (`Take control` / `Done`) | Virtual display over Mac apps | Managed browser session | Launches or attaches Chromium | Chrome extension + CDP relay |
| **Scope** | **Browser + background Desktop GUI + persistent PTY + FS + `batch`** | Mac GUI apps + files + web | Browser / computer-use sandbox | Browser automation | Browser automation |
| **Remote Access & Guardrails** | **Own Cloudflare Tunnel / Tailscale**, per-agent capability URLs, `/ui` tool gates, `audit.jsonl` | Same Wi-Fi/BT Mac app only | OpenAI-managed | Self-managed | Hosted relay (`playwriter.dev`) |
| **Clients** | **Any Streamable HTTP MCP client** (Gemini, Claude, ChatGPT, Codex, Cursor, OpenCode) | Gemini Mac app only | OpenAI ecosystem | Python SDK / MCP | CLI / MCP |

## Tool Surface (21 Tools)

<details open>
<summary><strong>Complete 21-tool matrix</strong></summary>

| Domain | Tools | Highlights |
| :--- | :--- | :--- |
| **System (2)** | `about_this_machine`, `system_info` | Live CPU, RAM, disks, listening ports, systemd/Windows services, Docker containers, Tailscale IP |
| **Shell & PTY (4)** | `shell_exec`, `pty_start`, `pty_io`, `pty_manage` | Audited `sudo --preserve-env`, child env scrubbing, process-group reaping, 512 KB ring buffer, `wait_for`, `wait_idle_ms`, signals |
| **Filesystem (5)** | `fs_list`, `fs_read`, `fs_search`, `fs_write`, `fs_edit` | `mode="outline"` symbol extractor, UTF-8 pagination, PDF/DOCX/XLSX/Image native blocks, ripgrep search, atomic multi-file `replace_all` + `dry_run` + 64 MB rollback |
| **Browser (5)** | `browser_tabs`, `browser_snapshot`, `browser_act`, `browser_eval`, `browser_inspect` | MV3 extension bridge + dual-profile CDP fallback, cross-origin `<iframe>` piercing (`[f<id>:<N>]` refs in both MV3 and CDP), stale-ref structural fingerprint auto-recovery, click hit-test occlusion guard (`occluded_by` / `force`), `wait_for` (`url_not_contains`, `blocker_cleared`), `downloads`/`wait_download` watcher, per-agent tab groups & cursors, `action="ask_user"` 2FA handoff, Shadow DOM, `since="latest"` diff (`~65 tok`), `mode="hybrid"` Set-of-Mark JPEG, `set_cookies`/`sync_cookies`, `mode="perf"`, SSRF-safe `fast_fetch` |
| **Desktop GUI (4)** | `desktop_observe`, `desktop_act`, `desktop_clipboard`, `desktop_advanced` | Non-focus-stealing X11/AT-SPI2 & Windows UIA (`CREATE_NO_WINDOW`), fail-closed `expected_title` window verification on `desktop_act`, `wait_ms` steps, zoom crops, system clipboard |
| **Orchestration (1)** | `batch` | Sequential or parallel fan-out, per-step `retries`/`retry_delay_ms`, `${{steps.<id>.<field>}}` chaining, native image block hoisting |

</details>

## Updating & Rollback

Upgrade to the latest release or pin/downgrade to a specific verified tag with SHA-256 verification:

```bash
mini-mcpd --update                     # latest release (backs up current binary to *.bak)
mini-mcpd --update --version v0.10.23  # pin or downgrade to a specific release tag
```

If an upgrade needs an immediate local rollback, restore the automatic `.bak` binary backup and restart the daemon:

```bash
# Linux
mv -f ~/.local/bin/mini-mcpd.bak ~/.local/bin/mini-mcpd && systemctl --user restart mini-mcpd
```

```powershell
# Windows
Move-Item -Force "$env:LOCALAPPDATA\computer-use-mini\bin\mini-mcpd.exe.bak" "$env:LOCALAPPDATA\computer-use-mini\bin\mini-mcpd.exe"
Start-ScheduledTask -TaskName "ComputerUseMiniMcp"
```

## Build from Source & Environment Variables

```bash
cargo build --release --locked
bash scripts/check_guardrails.sh   # 208/208 codified guardrails
make verify && make verify-win
make test-ext                      # tests/ext_unit_tests.mjs (extension JS unit tests)
make test-hostile-dom              # tests/hostile_dom_e2e.mjs (headless Chrome hostile-DOM E2E)
./target/release/mini-mcpd --check
```

| Variable | Default | Description |
| :--- | :--- | :--- |
| `MINI_MCP_HOST` / `MINI_MCP_PORT` | `127.0.0.1` / `8790` | Listen address and port |
| `MINI_MCP_SECRET_PATH` | auto-generated & persisted | High-entropy capability URL path (never logged) |
| `MINI_MCP_PUBLIC_URL` | *(optional)* | Permanent Cloudflare Tunnel base URL |
| `OAUTH_UPSTREAM` | *(unset)* | Optional upstream URL for `/mcp` & OAuth routes |
| `MINI_MCP_BROWSER_BIN` | auto-detect | Custom Chromium/Chrome/Brave/Edge binary for `agent` profile |
| `CUA_MCP_URL` | `http://127.0.0.1:8791/mcp` | Background X11/AT-SPI2 `cua-driver` endpoint |
| `RUST_LOG` | `mini_mcpd=info` | Tracing filter |

## Security Model

- **Zero `unsafe` Rust**: Compile-time `[lints.rust] unsafe_code = "forbid"`, enforced in CI.
- **Loopback-Only Control Center (`/ui`) & `/metrics`**: TCP loopback peer checks, strict `Host` and proxy-header rejection, CSP headers, and exact-match loopback SSRF protection on `/api/admin/test-link`.
- **Per-Agent Isolation & Env Scrubbing**: High-entropy capability URLs per agent, scoped `PermissionSet` (`allowed_paths`/`denied_paths`, `max_fs_depth`, `allow_sudo`, `allow_destructive`, `allow_network_fetch`), and child environment scrubbing.
- **Symlink-Aware Protected Path Guard**: Lexical `..` normalization + iterative symlink resolution (40-hop cap) across `fs_list`, `fs_read`, `fs_search`, `fs_write`, and `fs_edit`.
- **Hardened Command & SSRF Guards**: Blocks shell/PowerShell evasion vectors across `shell_exec`, `pty_io`, and desktop scripts; blocks loopback, private, link-local (`169.254.169.254`), CGNAT, and multicast IPs across requests and redirects.
- **Rotating Audit Log**: Bounded `sync_channel(4096)` writer to `audit.jsonl` with 10 MB rotation and dropped-event tracking.

See **[SECURITY.md](SECURITY.md)**, **[ARCHITECTURE.md](ARCHITECTURE.md)**, **[docs/BRAND.md](docs/BRAND.md)**, and **[CONTRIBUTING.md](CONTRIBUTING.md)**.

## Code Signing Policy

Free code signing for Windows release binaries is provided by **[SignPath.io](https://signpath.io/)**, using a certificate by the **[SignPath Foundation](https://signpath.org/)**.

- **Committers and reviewers:** [`joenayer`](https://github.com/joenayer)
- **Approvers:** [`joenayer`](https://github.com/joenayer)
- **Build provenance:** Signed Windows binaries are built exclusively from tagged releases in this public repository via automated GitHub Actions workflows (`.github/workflows/release-windows.yml`).
- **Privacy:** `computer-use-mini` runs strictly locally on loopback (`127.0.0.1`) and does not collect telemetry, analytics, or transmit user data to any external server unless explicitly configured or invoked by the user.

## License

Dual-licensed under **[MIT](LICENSE)** or **[Apache-2.0](LICENSE-APACHE)**. See [CITATION.cff](CITATION.cff) and [`llms.txt`](llms.txt).

If you find this useful, please **star** [`joenayer/computer-use-mini`](https://github.com/joenayer/computer-use-mini) so other builders can discover it.
