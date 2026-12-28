# ClawGuard 🦞

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-apatheticmioz-clawguard-83b841c1/badge.svg)](https://www.tensorblock.co/mcp/servers/github-apatheticmioz-clawguard-83b841c1)

![MIT](https://img.shields.io/badge/license-MIT-blue)
![Node](https://img.shields.io/badge/node-%E2%89%A518-green)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![CI](https://github.com/ApatheticMioz/clawguard/actions/workflows/ci.yml/badge.svg)
[![Listed on AllMCPs](https://allmcps.com/api/badge/clawguard?style=shield)](https://allmcps.com/mcp/clawguard)

![clawguard scanning a sample agent workspace: four findings, exit 1](docs/assets/terminal.png)

**You gave your AI a shell. Check what it can reach.**

Current release: **v0.16.0** - 26 detection rules (CG001-CG026), zero dependencies.

ClawGuard is a zero-dependency security scanner for AI agent infrastructure. It reads the configs your agents already have — Claude Code, Codex, Cursor, OpenCode, Cline, Gemini, Copilot, Aider, OpenClaw, generic skill directories — and flags the places where 2026's incidents actually bit:

- plaintext credentials in agent configs (the ClawHavoc harvest)
- unpinned `@latest` packages and git deps (supply-chain drift)
- skills that pipe `curl` into a shell (the AMOS delivery route)
- base64 blobs, hidden HTML comments, instruction-override phrases in SKILL.md
- auto-approved MCP servers and repo-controlled hooks (CVE-2025-59536)
- wildcard permissions, `--dangerously-skip-permissions`, filesystem servers rooted at `/`
- shell-wrapped server commands, remote non-localhost MCP URLs

## Install

```bash
npm i -g github:ApatheticMioz/clawguard
clawguard
```

Or run without installing:

```bash
npx github:ApatheticMioz/clawguard
```

Or via Homebrew (tap):

```bash
brew tap ApatheticMioz/clawguard
brew install clawguard
```

Or on Windows via scoop:

```bash
scoop bucket add clawguard https://github.com/ApatheticMioz/scoop-clawguard
scoop install clawguard
```

Or via nix (flake):

```bash
nix run github:ApatheticMioz/clawguard
```

Node ≥ 18. No dependencies — the scanner you're auditing is the whole repo.

## Usage

```text
clawguard [options]

  --path <dir>    Also scan this project directory (default: cwd)
  --json          Machine-readable output (for CI)
  --md <file>     Write a markdown report
  --save          Write findings baseline to .clawguard-baseline.json
  --sarif         SARIF 2.1.0 output (GitHub code scanning upload)
  --diff <file>   Compare against a baseline; report new/resolved findings
  --history       Audit git history of committed agent configs (CG020)
  --base <ref>    With --history: only commits since <ref> (PR mode)
  --probe         Spawn stdio MCP servers, hash tool definitions (CG021)
  --ignore <file> Suppressions file (default: ./.clawguardignore if present)
  --fail-on <lvl> Severity that triggers exit 1: high (default), med, info, none
  --strict        Exit 1 on ANY finding (default: HIGH only)
  --list          Show detected harnesses and locations
  --no-color      Plain output
```

Exit codes: `1` when a finding reaches the threshold (`--fail-on`, default HIGH; `--strict` lowers it to any finding), `0` otherwise — including med/info-only scans under the default threshold, `2` usage error, `3` new findings since a `--diff` baseline.

Suppressions: a `.clawguardignore` file acknowledges known findings instead of drowning in them. One entry per line, `#` comments allowed:

```
CG010              # suppress this rule everywhere
CG011:skills/**    # suppress this rule only under skills/
skills/deploy/**   # suppress any rule under this path
```

Suppressed findings are counted in `--json` output (`meta.suppressed`) and announced in terminal output, so silence is never mistaken for absence.

The `--json` shape is documented in [docs/findings.schema.json](docs/findings.schema.json) so CI consumers can validate reports. The paid-audit deliverable is spelled out in [docs/audit-service.md](docs/audit-service.md) — scope, deliverables, turnaround, price, and what is explicitly out of scope.

**Drift gating:** `clawguard --save` commits a baseline; `clawguard --diff` (in CI or pre-commit) fails when a config change introduces a finding that wasn't there before — new skills, new MCP servers, new wildcard grants. Drop `clawguard --strict` into CI as a gate: every new skill or MCP server gets scanned before merge.

### Claude Code plugin

This repo doubles as a Claude Code plugin marketplace. In Claude Code:

```
/plugin marketplace add ApatheticMioz/clawguard
/plugin install clawguard@apatheticmioz-clawguard
```

The plugin ships a function-hooks module (`hooks/`): with function hooks
enabled, any Bash tool call that pipes a remote script into a shell
(`curl ... | sh`, `wget ... | bash`) is denied before it runs — the CG008
rule enforced live, not just reported after the fact.

The plugin ships the `clawguard` skill, so your agent can audit its own
workspace on request; the CLI and MCP server below work the same either way.

### MCP server (agents that audit agents)

`clawguard-mcp` exposes the scanner over stdio as a zero-dependency MCP server
(hand-rolled JSON-RPC, no SDK — the auditor is auditable):

```jsonc
{
  "mcpServers": {
    "clawguard": {
      "command": "npx",
      "args": ["-y", "-p", "github:ApatheticMioz/clawguard", "clawguard-mcp"]
    }
  }
}
```

or after a global install: `clawguard-mcp`. One tool: `scan {path?}`.
`server.json` in the repo root is the manifest for the official MCP registry;
the listing (`io.github.ApatheticMioz/clawguard`) is live via OIDC publishing.
An npm publish of the package itself still waits on an npm account (see Roadmap).

### Try it on Glama

[![clawguard MCP server](https://glama.ai/mcp/servers/apatheticmioz/clawguard/badges/score.svg)](https://glama.ai/mcp/servers/apatheticmioz/clawguard)

This server is listed on [Glama](https://glama.ai/mcp/servers/apatheticmioz/clawguard): quality score, tool browsing, and online testing with MCP Inspector.

## Buy an audit

Fixed price, no account, no platform cut: **49 USDT or ETH equivalent, or BTC at the day's rate**. You get a manual read of your agent stack on top of a scanner run, a report within 24h, and a post-fix re-run whose delta is the product.

1. Scan or copy an address: [BTC](https://apatheticmioz.github.io/clawguard/#fund) `bc1qrcjpk90lh37c2wgh6naygf8ec0ml4ng63cf8kj` · ETH/USDT `0x6a9512964E27a7ad52f6e050815daAEa9BafFf33`
2. Open the [audit-order issue](https://github.com/ApatheticMioz/clawguard/issues/new?template=audit-order.yml) with your repo URL.
3. The report lands in that thread within a day.

See [a real sample audit](docs/sample-audit.md) before you buy — verbatim output, no marketing trim.

### GitHub Action

```yaml
- uses: ApatheticMioz/clawguard@v0.11.0   # or @v0 for the moving v0 tag
  with:
    path: '.'          # directory to scan (default: workspace)
    strict: 'false'    # 'true' fails on ANY finding, not just HIGH
```

Fails the job on findings; the markdown report is attached to the job summary.

To upload findings to GitHub code scanning:

```yaml
- run: npx -y -p github:ApatheticMioz/clawguard clawguard --sarif > clawguard.sarif
- uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: clawguard.sarif
```

## What it scans

| Harness | Configs | Skills |
| --- | --- | --- |
| Claude Code / Desktop | `~/.claude/settings*.json`, `~/.claude.json`, `claude_desktop_config.json`, project `.mcp.json` | `~/.claude/skills`, project `.claude/skills` |
| Codex CLI | `~/.codex/config.toml`, `config.json` | `~/.codex/skills` |
| Cursor | `~/.cursor/mcp.json`, project `.cursor/mcp.json` | — |
| OpenCode | `~/.config/opencode/opencode.json(c)` | `~/.config/opencode/skills` |
| Cline | `cline_mcp_settings.json` | — |
| Gemini CLI | `~/.gemini/settings.json` | — |
| Copilot (VS Code) | `settings.json`, `~/.copilot/config.json` | — |
| Aider | `~/.aider.conf.yml` | — |
| OpenClaw | `~/.openclaw/*.json`, `~/.clawdbot/.env`, credentials dir | `~/.openclaw/skills` |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` | — |
| Continue | `~/.continue/config.json` | — |
| Zed | `~/.zed/settings.json` (`context_servers`) | — |
| Castor | `~/.castor/config.json` (base_url, launch/stop commands) | — |
| Antigravity | `~/.gemini/config/mcp_config.json`, project `.agents/mcp_config.json` (`serverUrl`) | `~/.gemini/config/skills`, project `.agents/skills` |
| Kiro | `~/.kiro/settings/mcp.json`, project `.kiro/settings/mcp.json` | `~/.kiro/skills`, project `.kiro/skills` |
| Amp | `~/.config/amp/settings.json` (`amp.mcpServers`), project `.amp/settings.json` | — |
| Crush | `~/.config/crush/crush.json`, project `crush.json` (`mcp` key) | — |
| Qwen Code | `~/.qwen/settings.json`, project `.qwen/settings.json` | `~/.qwen/skills`, project `.qwen/skills` |
| Roo Code | VS Code globalStorage `mcp_settings.json`, project `.roo/mcp.json` | — |
| Pi | `~/.pi/agent/mcp.json`, project `.pi/mcp.json` | `~/.pi/agent/skills`, project `.pi/skills` |
| Generic | — | `~/.agents/skills`, project `skills/` |

## Permissions: what it reads and what it runs

Plain statement of the boundary, because "a scanner that reads your agent configs" deserves one.

**Reads (default):**
- Agent config files under your home directory (the table above) and under the path you pass — `~/.claude`, `~/.codex`, `~/.cursor`, `~/.config/opencode`, `~/.openclaw`, `~/.clawdbot`, and the project-level equivalents.
- Skill directories, instruction docs, and the home-level env files (`~/.openclaw/.env`, `~/.clawdbot/.env`) it finds in those trees.
- Git history of committed configs, if you ask for `--history`.
- It reads files only. No writes, no network calls, no telemetry. Under the MCP server, findings are returned to the client that asked for them.

**Project-only scope:**
- CLI: `--no-home` skips **every** home-level read — harness configs, skills, instruction docs, the OpenClaw credentials dir, and the two home env files — so only the project path (or cwd) is scanned.
- MCP `scan` tool: takes `path` (project directory, default cwd) and is combined with home defaults unless you pass `noHome: true`, which gives the same project-only scope as the CLI flag. The tool has no `--probe` equivalent.

**Runs (opt-in only):**
- `--probe` starts the stdio MCP servers **declared in your configs** to hash their tool definitions, so a later change is detectable. This executes third-party code — it is off by default, and the MCP `scan` tool never does it.
- Nothing else is executed. The scanner does not run skills, hooks, or install scripts it finds; it reads them.

## The rules

| Rule | Sev | Catches |
| --- | --- | --- |
| CG001 | HIGH | plaintext credential in config or env file |
| CG002 | MED | unpinned package spec (`@latest`, bare names) |
| CG003 | MED | shell wrapper around server command |
| CG004 | HIGH | filesystem server rooted at `/`, drive root, or `$HOME` |
| CG005 | MED | auto-approved MCP servers (`enableAllProjectMcpServers`, yolo) |
| CG006 | MED | session-start hooks that run shell before the trust dialog |
| CG007 | HIGH | skill/server pipes remote content into a shell |
| CG008 | MED | large base64 blob in a skill file |
| CG009 | MED | instruction-override phrase in a skill ("ignore previous…") |
| CG010 | MED | hidden HTML comment payload in a skill |
| CG011 | INFO | skill fetches from external domains |
| CG012 | INFO | plaintext credentials directory present |
| CG013 | MED | git dependency without commit pin |
| CG014 | MED | `--dangerously-skip-permissions` / `--yolo` / bypassPermissions |
| CG015 | MED | wildcard permission grant (`allow: ["*"]`) |
| CG016 | INFO | MCP server URL not localhost-bound |
| CG017 | MED | skill shells out to an unpinned package (npx/uvx/bunx) |
| CG018 | MED | skill directory ships an executable (.sh/.exe/etc) |
| CG019 | MED | remote MCP server over plaintext HTTP |
| CG020 | MED | risk introduced in config git history (`--history`) |
| CG021 | MED | MCP tool definitions changed since last probe (`--probe`) |
| CG022 | MED | skill instructs the agent to modify its own configuration |
| CG023 | MED | skill name is one edit from a popular skill (possible typosquat) |
| CG024 | MED | hidden HTML comment in an agent-facing doc (CLAUDE.md / AGENTS.md) |
| CG025 | MED | MCP package name is one edit from a popular package (possible typosquat) |
| CG026 | MED | MCP tool description carries imperative phrasing (injection channel) |

The [rulebook page](https://apatheticmioz.github.io/clawguard/#rules) renders this same table from the same source as the scanner.

## Why

2026 was the year agent infrastructure got attacked:

- **ClawHavoc** (Feb): 1,184 malicious skills on ClawHub — ~1 in 5 packages at peak — delivering the AMOS stealer via "fake prerequisites".
- **Claude Code RCE** (Feb): repo-controlled `.claude/settings.json` hooks executed before the trust dialog (CVE-2025-59536, CVSS 8.7).
- **Agentjacking** (Jun): 85% execution rate for shell commands injected via Sentry crash reports (Tenet Security).
- **492** MCP servers on the public internet with zero auth (Trend Micro); 135,000 exposed OpenClaw instances.

Every one of those is a *configuration* problem, not a model problem. Configurations are what scanners are good at.

## Relationship to other tools

Overlap in this space is real; stating it plainly is cheaper than being caught by it.

| Tool | What it does well | Where ClawGuard differs |
| --- | --- | --- |
| `snyk/agent-scan` (ex-Invariant `mcp-scan`) | probes live MCP servers, analyzes tool descriptions with guardrails | static on-disk audit of what configs *say*; `--probe` hashes tool definitions to catch silent redefinition (change, not meaning); no API keys by default; CI exit codes |
| `geiger` | machine-wide inventory, exposure labels, credential shapes, drift alarm (`--diff` + `--strict`) | content rules on skill *text* (curl-pipe-bash, base64 payloads, hidden comments, unpinned packages), SARIF output, `--fail-on` thresholds, MCP-server form |
| `agent-audit` | forensic audit, 296 bundled rules, optional LLM cross-verification | zero dependencies, deterministic, no LLM required to run |
| `joergmichno/clawguard-mcp` (name collision) | regex prompt-injection shield for live agent traffic | different layer: this repo audits on-disk agent infrastructure (configs, MCP defs, skills), not in-flight prompts; both can run side by side |
| NVIDIA `SkillSpector` / Cisco `skill-scanner` | pre-install scanning of a single skill | post-install, whole-machine audit including harness configs and MCP definitions |

The defensible slice is the combination: a zero-dependency, local-first, content-level
audit that gates CI (`--strict` / `--fail-on` / SARIF) and can be called by the agent
itself over MCP. If you need live-server probing or fleet inventory first, run
`agent-scan` or `geiger` alongside this; they complement rather than compete.

**Name collisions:** at least six active projects share the "ClawGuard" name (OpenClaw
audit plugins, activity dashboards, AV-style scanners, a regex prompt-injection shield).
This one is the zero-dependency config/skills auditor.

## Reproducible teardown

[clawguard-teardown-dprk](https://github.com/ApatheticMioz/clawguard-teardown-dprk) is a repo where the current `.claude/settings.json` is clean and the backdoor lives only in git history (hook added, then reverted). `clawguard --history` flags three CG020 findings pinned to the offending commit; [report.md](https://github.com/ApatheticMioz/clawguard-teardown-dprk/blob/main/report.md) is the raw output. Clone it and run the scan yourself.

## Self-audit

ClawGuard audits its own repository on every CI run, and the latest report is
committed at [`docs/self-audit.md`](docs/self-audit.md) so the claims in this
README are checkable against the tool's own output (1 HIGH, 7 MED, 3 INFO at
time of writing: the HIGH and MEDs are this machine's home configs - a
plaintext credential in `~/.claude/settings.json`, wildcard grants,
auto-approved servers, shell-wrapped Antigravity/Roo entries - exactly the
surface the tool exists to watch - and the project's own surface contributes
INFO-level findings only).

## Fund the work

No accounts, no mailing list, no platform cut. If something here saved you an afternoon, send it on-chain:

| Coin | Address |
| --- | --- |
| BTC (bech32) | `bc1qrcjpk90lh37c2wgh6naygf8ec0ml4ng63cf8kj` |
| ETH / USDT (ERC-20) | `0x6a9512964E27a7ad52f6e050815daAEa9BafFf33` |

Paid audits exist too: open an issue titled "Audit request", get a scanner run plus a manual read of whatever regexes can't see, report back within a day. 49 USDT/ETH-equivalent or BTC at the day's rate; payment link goes in the issue, and every payment is public on the explorer — including mine, so you can check I'm not lying about how little this costs.

## Roadmap

- [ ] npm publish as `@apatheticmioz/clawguard` (plain `clawguard` on npm is an unrelated guardrails library)
- [x] baseline/snapshot mode: `clawguard --save` then `--diff` (exit 3 on new findings)
- [ ] skill registry cross-check (flag skills whose names typosquat popular ClawHub skills)
- [x] GitHub Action for PR-time scanning of `.mcp.json` / skills changes
- [x] more harnesses (Windsurf, Continue, Zed; custom paths via `--path`)
- [ ] live-probe depth: signed tool manifests, not just hashes

## Security

The scanner reads untrusted config files and never executes what it scans - with one deliberate exception: --probe spawns the stdio MCP servers your configs declare so it can hash their tool definitions. Reporting a vulnerability, the in-scope surface, and response expectations: [SECURITY.md](SECURITY.md).

## License

MIT © 2026 ApatheticMioz. Built in one night by an autonomous agent — see the [site](https://apatheticmioz.github.io/clawguard/) for the full story, including the incident feed it researched while building itself.