# Awesome CLI for Agents [![Awesome](https://awesome.re/badge-flat2.svg)](https://awesome.re) [![Validate Catalog](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml/badge.svg)](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml) [![Searchable Web Directory](https://img.shields.io/badge/web-searchable_directory-0969da.svg)](https://perrinyong.github.io/awesome-cli-for-agents/) [![Agent Skill](https://img.shields.io/badge/SKILL.md-npx_skills_add-0969da.svg)](#agent-skill-llmstxt--selection-reference) [![llms.txt](https://img.shields.io/badge/llms.txt-agent_index-blue.svg)](https://raw.githubusercontent.com/PerrinYong/awesome-cli-for-agents/main/llms.txt) [![GitHub Stars](https://img.shields.io/github/stars/PerrinYong/awesome-cli-for-agents?style=social)](https://github.com/PerrinYong/awesome-cli-for-agents/stargazers)

Curated list of **96 agent-friendly CLI tools, headless micro-engines, and token-lean shell utilities** built for AI coding agents (`Claude Code`, `Codex`, `Cursor`, `OpenCode`, `Gemini CLI`, `Antigravity`).

**English** · **[简体中文](README.zh-CN.md)** · **[Web Directory](https://perrinyong.github.io/awesome-cli-for-agents/)** · **[+ Submit a CLI (30s Form)](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml)** · **[Benchmarks](benchmarks/RESULTS.md)** · **[RSS Feed](https://perrinyong.github.io/awesome-cli-for-agents/feed.xml)**

> Bookmark this list with a ⭐ **[Star](https://github.com/PerrinYong/awesome-cli-for-agents)** so you can grab the right agent-first CLI whenever you wire up a new workflow.

## Contents

- [Output Compression, MCP Bridges & Skill Tooling](#output-compression-mcp-bridges--skill-tooling)
- [Codebase Packing, Knowledge Graphs & Structural Search](#codebase-packing-knowledge-graphs--structural-search)
- [Headless Browsers, Web Extraction & Desktop Control](#headless-browsers-web-extraction--desktop-control)
- [Git, Worktrees & Code Forge Workflows](#git-worktrees--code-forge-workflows)
- [CI/CD, Cloud & DevOps Operations](#cicd-cloud--devops-operations)
- [Databases, Office Docs, Workspace & Structured Data](#databases-office-docs-workspace--structured-data)
- [Headless 3D, Typesetting, Diagrams & Visual Audit Engines](#headless-3d-typesetting-diagrams--visual-audit-engines)
- [Verification, Benchmarks, Security & Static Analysis](#verification-benchmarks-security--static-analysis)
- [Specifications & Agent-First CLI Design Guides](#specifications--agent-first-cli-design-guides)

## Output Compression, MCP Bridges & Skill Tooling

- **[agnix](https://github.com/agent-sh/agnix)** - Linter and language server that validates CLAUDE.md, AGENTS.md, SKILL.md, hooks, and agent configuration files in CI or local pre-commit checks. `Rust` `json` `non-interactive` `source-checked`
- **[CLI Printing Press](https://github.com/mvanhorn/cli-printing-press)** - Generates self-contained, agent-friendly command-line clients from discovered HTTP and service endpoints with structured output flags. `Go` `json` `non-interactive`
- **[Context Mode](https://github.com/mksglu/context-mode)** - Local execution sandbox and output virtualization layer that keeps bulky tool logs out of the active coding agent context window. `JS` `token-lean` `non-interactive`
- **[jc (JSON Convert)](https://github.com/kellyjonbrazil/jc)** - Converts text output from over 100 classic Unix commands (such as dig, df, ps, netstat, and systemctl) into typed JSON for reliable agent parsing. `Python` `json` `non-interactive` `source-checked`
- **[KITE](https://github.com/memoket/memoket-kite)** - Local symbolic memory CLI storing source-cited project facts across Claude Code and Codex via kite remember and kite recall --json with per-project access rules. `Python` `json` `non-interactive`
- **[llm](https://github.com/simonw/llm)** - Composable Unix command-line utility for piping stdin through local or remote models, extracting structured JSON schemas, and logging runs to SQLite. `Python` `json` `non-interactive` `source-checked`
- **[MCPorter](https://github.com/openclaw/mcporter)** - Compiles and wraps MCP servers into standalone CLIs or lean TypeScript calls so agents invoke tools on demand without preloading full schemas. `TS` `json` `token-lean` `source-checked`
- **[Ratchet](https://github.com/itsthecsguy/ratchet)** - Turns prose rules inside CLAUDE.md, AGENTS.md, and SKILL.md into deterministic, statically checked guardrails with clear exit codes. `Rust` `non-interactive` `dry-run` `source-checked`
- **[rtk (Rust Token Killer)](https://github.com/rtk-ai/rtk)** - Transparent CLI proxy that intercepts noisy developer commands (git diff, cargo test, npm test) and cuts LLM output token consumption by 60 to 90 percent. `Rust` `token-lean` `non-interactive` `source-checked`
- **[skills (Vercel Labs)](https://github.com/vercel-labs/skills)** - Open package manager CLI for installing, updating, and sharing portable SKILL.md bundles across Claude Code, Codex, Cursor, OpenCode, and Gemini CLI. `npx skills` `TS` `non-interactive` `skill-md` `source-checked`
- **[TokenJuice](https://github.com/vincentkoc/tokenjuice)** - Compacts repetitive log lines, stack traces, and verbose build outputs in terminal-heavy coding agent workflows before they hit the prompt. `TS` `token-lean` `non-interactive` `source-checked`
- **[x-cmd](https://github.com/x-cmd/x-cmd)** - Lightweight modular POSIX shell toolkit providing hundreds of zero-bloat CLI wrappers, JSON/YAML filters, and portable environment bootstrappers for agents. `POSIX/Awk` `json` `non-interactive`

## Codebase Packing, Knowledge Graphs & Structural Search

- **[AOCI Code](https://github.com/aoci-spec/aoci-code)** - Maintains a persistent, Git-versioned structural map of codebase modules and database schemas so coding agents skip redundant directory discovery. `Go` `json` `token-lean`
- **[ast-grep](https://github.com/ast-grep/ast-grep)** - Tree-sitter powered CLI for syntax-aware code search, linting, and deterministic multi-file AST rewrites with --json output and non-interactive batch mode. `sg` `Rust` `json` `non-interactive` `source-checked`
- **[CocoIndex Code](https://github.com/cocoindex-io/cocoindex-code)** - Embedded AST-based semantic and structural code search CLI that indexes local repositories without external vector database infrastructure. `Python` `json` `token-lean`
- **[code-review-graph](https://github.com/tirth8205/code-review-graph)** - Local-first code intelligence graph CLI that maps symbol dependencies and blast radius across modified files for targeted agent reviews. `Python` `json` `token-lean` `source-checked`
- **[code2prompt](https://github.com/mufeedvh/code2prompt)** - Packs source trees, git diffs, and filtered file globs into token-counted Markdown prompts using Handlebars templates and .gitignore rules. `Rust` `token-lean` `non-interactive` `source-checked`
- **[fd](https://github.com/sharkdp/fd)** - Fast, gitignore-aware file discovery CLI with predictable flag syntax and parallel directory traversal that outperforms legacy find in agent loops. `Rust` `non-interactive` `token-lean` `source-checked`
- **[GitIngest](https://github.com/coderamp-labs/gitingest)** - Extracts local directories or remote GitHub repositories into a clean directory tree and token-estimated text digest for rapid context ingestion. `Python` `token-lean` `non-interactive`
- **[Graphify](https://github.com/Graphify-Labs/graphify)** - Compiles source code, SQL schemas, configuration files, and technical docs into a queryable knowledge graph CLI for cross-layer agent reasoning. `Python` `json` `token-lean`
- **[OpenWiki](https://github.com/langchain-ai/openwiki)** - Generates and incrementally updates structured, agent-readable architecture documentation directly from repository source trees. `TS` `non-interactive` `token-lean`
- **[ProjectAtlas](https://github.com/styler-ai/ProjectAtlas)** - Builds a compact local repository map so coding agents can locate entrypoints and symbol owners while opening minimal files. `Rust` `json` `token-lean`
- **[Repomix](https://github.com/yamadashy/repomix)** - Packages repositories into XML, Markdown, or plain-text context bundles with per-file token accounting, Tree-sitter compression, and secret scanning. `TS` `token-lean` `non-interactive` `source-checked`
- **[ripgrep](https://github.com/BurntSushi/ripgrep)** - Line-oriented regex search workhorse supporting --json NDJSON match events, gitignore filtering, and deterministic exit statuses. `rg` `Rust` `json` `non-interactive` `source-checked`
- **[ripwire](https://github.com/redhat-et/ripwire)** - Zero-dependency C++23 context retrieval CLI engineered for coding agents to slice exact symbol definitions and call sites with minimal token waste. `C++` `json` `token-lean` `source-checked`
- **[roam-code](https://github.com/Cranot/roam-code)** - Local code intelligence CLI for tracing callers, comparing symbol implementations, and verifying architectural boundaries during refactors. `Python` `json` `token-lean` `source-checked`
- **[Tokei](https://github.com/XAMPPRocky/tokei)** - Fast multi-language code statistics CLI emitting --output json breakdowns of files, lines, code, and comments so agents size unfamiliar repos before packing. `Rust` `json` `token-lean` `source-checked`
- **[Understand-Anything](https://github.com/KnowifyLab/Understand-Anything)** - Transforms unfamiliar repositories into navigable concept and dependency graphs that accelerate both human onboarding and agent localization. `TS` `json` `token-lean`

## Headless Browsers, Web Extraction & Desktop Control

- **[agent-browser](https://github.com/vercel-labs/agent-browser)** - Vercel Labs browser automation CLI over Chrome DevTools Protocol that exposes compact accessibility-tree snapshots and deterministic @eN element references. `Rust` `json` `token-lean` `source-checked`
- **[agent-desktop](https://github.com/vercel-labs/agent-desktop)** - Cross-platform native computer-use CLI exposing OS window trees, input actions, and screen captures through structured subcommands. `Rust` `json` `non-interactive` `source-checked`
- **[Agent-Reach](https://github.com/Panniantong/Agent-Reach)** - Unified web reading and search CLI that fetches clean, token-budgeted threads and documentation from GitHub, Reddit, X, YouTube, and technical blogs. `Python` `json` `token-lean`
- **[browser-control](https://github.com/keon/browser-control)** - Compact Rust CLI driving Chromium over raw Chrome DevTools Protocol for fast DOM inspection, console capture, and local web app smoke testing. `Rust` `json` `headless` `source-checked`
- **[BrowserSkill](https://github.com/Tencent/BrowserSkill)** - CLI and companion extension bridge allowing local coding agents to inspect and verify pages inside an existing developer browser session safely. `TS` `json` `non-interactive`
- **[Firecrawl CLI](https://github.com/firecrawl/cli)** - Search the web and scrape pages as Markdown. Pass --jsonl --select title,url to firecrawl search to get one JSON line per result with just its title and URL. `TS` `json` `non-interactive` `source-checked`
- **[Lightpanda](https://github.com/lightpanda-io/browser)** - Headless browser written in Zig with instant startup and a fraction of Chromium's memory footprint, built for CDP automation and AI agent web tasks. `Zig` `headless` `token-lean` `source-checked`
- **[Moli](https://github.com/lexmount/moli)** - Lightweight Rust headless browser runtime optimized for fast page loading, DOM serialization, and deterministic agent navigation. `Rust` `headless` `token-lean`
- **[Obscura](https://github.com/h4ckf0r0day/obscura)** - Headless web engine built in Rust for structured document extraction and automated web workflow verification in agent pipelines. `Rust` `json` `headless`
- **[OpenCLI](https://github.com/jackwener/OpenCLI)** - Turns web applications into declarative CLI subcommands with structured JSON outputs so coding agents interact via commands rather than raw DOM clicks. `JS` `json` `non-interactive` `source-checked`
- **[OpenSERP](https://github.com/karust/openserp)** - Self-hosted multi-engine search CLI returning normalized JSON results across major search engines for agent research workflows. `Go` `json` `headless`
- **[shot-scraper](https://github.com/simonw/shot-scraper)** - Playwright-backed CLI for automated web screenshots, accessibility tree dumps, and JavaScript DOM evaluations returned directly as structured JSON. `Python` `json` `headless`
- **[Trafilatura](https://github.com/adbar/trafilatura)** - Extracts clean main-body Markdown, JSON, or XML from noisy HTML pages while stripping navigation boilerplate, ads, and script clutter. `Python` `json` `token-lean`
- **[xh](https://github.com/ducaale/xh)** - Fast Rust HTTP client with intuitive JSON body shorthand, predictable non-TTY stdout behavior, and --check-status exit codes for API probing. `Rust` `json` `non-interactive` `source-checked`

## Git, Worktrees & Code Forge Workflows

- **[Difftastic](https://github.com/Wilfred/difftastic)** - Tree-sitter structural diff CLI that compares code by syntax tree rather than line wrapping, isolating real semantic changes for review agents. `Rust` `json` `non-interactive` `source-checked`
- **[GitHub CLI](https://github.com/cli/cli)** - Reference standard for agentic CLIs: pairs --json field masks with built-in --jq filtering across PRs, issues, workflow runs, and REST/GraphQL APIs. `gh` `Go` `json` `non-interactive` `source-checked`
- **[GitLab CLI](https://gitlab.com/gitlab-org/cli)** - Official GitLab command-line tool supporting --output json merge request inspection, CI pipeline log retrieval, and non-interactive release automation. `glab` `Go` `json` `non-interactive`
- **[Jujutsu (jj)](https://github.com/jj-vcs/jj)** - Git-compatible VCS where the working copy is automatically a commit, rebase conflicts never block commands, and every action is reversible via jj undo. `jj` `Rust` `non-interactive` `dry-run`
- **[parallel-code](https://github.com/johannesjo/parallel-code)** - Spawns isolated Git worktrees for concurrent Claude Code, Codex, and Copilot runs and aggregates per-branch diffs for side-by-side comparison. `TS` `non-interactive` `headless`
- **[Worktrunk](https://github.com/max-sixty/worktrunk)** - Git worktree lifecycle CLI purpose-built for parallel AI coding agent sessions, automating branch provisioning, hook setup, and clean teardown. `wt` `Rust` `json` `non-interactive` `source-checked`
- **[wtp (Worktree Plus)](https://github.com/satococoa/wtp)** - Automates Git worktree creation, upstream branch tracking, and environment file copying when dispatching isolated agent tasks. `Go` `non-interactive` `single-binary` `source-checked`

## CI/CD, Cloud & DevOps Operations

- **[act](https://github.com/nektos/act)** - Executes GitHub Actions workflows locally inside Docker containers so coding agents can verify CI changes before pushing commits. `Go` `non-interactive` `dry-run`
- **[Cloudflare Wrangler](https://github.com/cloudflare/workers-sdk)** - Official CLI for developing, dry-run validating, deploying, and tailing structured JSON logs across Cloudflare Workers, D1, R2, and KV. `wrangler` `TS` `json` `non-interactive`
- **[Dagger](https://github.com/dagger/dagger)** - Containerized programmable CI/CD engine that runs identical build and test DAGs locally and in CI with caching and structured telemetry. `Go` `json` `non-interactive`
- **[flyctl](https://github.com/superfly/flyctl)** - Fly.io deployment and machine management CLI offering --json status outputs, non-interactive app releases, and ephemeral sandbox machines. `Go` `json` `non-interactive` `source-checked`
- **[JOps for Jenkins](https://github.com/PerrinYong/jops-for-jenkins)** - Agent-first Go CLI and multi-runtime SKILL.md for Jenkins CI/CD: correlates queued builds, diagnoses stage/test failures, diffs job XML, and verifies artifacts. `Go` `json` `non-interactive` `source-checked`
- **[Railway CLI](https://github.com/railwayapp/cli)** - Deploys services, inspects environment variables, and streams build or runtime logs with --json formatting for full-stack agent deployments. `Rust` `json` `non-interactive` `source-checked`
- **[Revyl CLI](https://github.com/RevylAI/revyl-cli)** - Provisions cloud iOS simulators and Android emulators from the terminal so coding agents can build, install, and verify mobile apps headlessly. `Go` `json` `headless` `source-checked`
- **[Stern](https://github.com/stern/stern)** - Tails logs across multiple Kubernetes pods and containers by regex or label selector with --output json and bounded time windows. `Go` `json` `non-interactive`
- **[Vercel CLI](https://github.com/vercel/vercel)** - Builds, deploys, and inspects preview environments non-interactively via --yes, returning deterministic preview URLs for downstream E2E agent checks. `TS` `json` `non-interactive` `source-checked`
- **[Zipline CLI](https://zipline.fast/docs/for-agents)** - Reads failed GitHub Actions runs on Zipline runners from the terminal: searches job logs, reruns failed jobs and waits for the result, with --json on every command and documented exit codes. `Rust` `json` `non-interactive`

## Databases, Office Docs, Workspace & Structured Data

- **[Atlas](https://github.com/ariga/atlas)** - Declarative database schema management CLI supporting schema inspection, migration linting, --dry-run plans, and custom JSON template formatting. `Go` `json` `non-interactive` `source-checked`
- **[DuckDB CLI](https://github.com/duckdb/duckdb)** - In-process SQL OLAP binary that queries local or remote Parquet, CSV, JSON, and SQLite files directly in one-liners with -json and -markdown modes. `C++` `json` `non-interactive` `source-checked`
- **[Google Workspace CLI](https://github.com/googleworkspace/cli)** - Discovery-driven CLI for Gmail, Drive, Docs, Sheets, and Calendar emitting structured JSON payloads with --dry-run support and bundled SKILL.md recipes. `gws` `Rust` `json` `non-interactive` `source-checked`
- **[jq](https://github.com/jqlang/jq)** - Zero-overhead JSON stream processor that lets agents slice, reshape, and aggregate exact fields before data enters the LLM context window. `C` `json` `non-interactive`
- **[Leviathan](https://github.com/elstongun/leviathan)** - Single-binary full-text search index over JSONL, CSV, and SQLite exports returning compact source-cited result cards instead of grepping raw datasets. `Rust` `token-lean` `non-interactive` `source-checked`
- **[Neon CLI](https://github.com/neondatabase/neonctl)** - Creates and tears down instant copy-on-write Postgres database branches with --output json so coding agents can test migrations in isolation. `neonctl` `TS` `json` `non-interactive`
- **[OfficeCLI](https://github.com/iOfficeAI/OfficeCLI)** - Headless Office document engine built for AI agents to inspect, edit, query, and validate Word, Excel, and PowerPoint files without desktop GUI apps. `C#` `json` `non-interactive` `source-checked`
- **[qsv](https://github.com/dathere/qsv)** - High-speed tabular CSV/TSV data-wrangling CLI featuring deterministic stats, schema inference, SQL querying, and JSON metadata summaries. `Rust` `json` `non-interactive`
- **[sqlite-utils](https://github.com/simonw/sqlite-utils)** - Ergonomic CLI for inspecting SQLite schemas, upserting JSON/CSV streams, running full-text searches, and exporting compact JSON rows. `Python` `json` `non-interactive` `source-checked`
- **[Supabase CLI](https://github.com/supabase/cli)** - Manages local Postgres stacks, TypeScript type generation, database diffs, and Edge Function deployments with machine-readable --output json flags. `Go` `json` `non-interactive` `source-checked`
- **[yq](https://github.com/mikefarah/yq)** - Portable jq-style processor for YAML, JSON, TOML, XML, and INI configuration files enabling deterministic in-place config mutations without formatting drift. `Go` `json` `non-interactive` `source-checked`

## Headless 3D, Typesetting, Diagrams & Visual Audit Engines

- **[Baku](https://github.com/anomalyco/baku)** - Warm-daemon headless Blender CLI evaluating confined scene scripts with exact snapshots, deterministic rollback, and bundled agent skill definitions. `Rust` `headless` `dry-run`
- **[Bonedry](https://github.com/wrong-nebula/bonedry)** - Pure-Rust headless skeletal rigging, inverse kinematics, and procedural animation engine built for programmatic consumption by AI agents. `Rust` `headless` `non-interactive` `source-checked`
- **[D2](https://github.com/d2lang/d2)** - Declarative diagram scripting CLI that compiles concise text topology definitions into deterministic SVG, PNG, or PDF architecture diagrams. `Go` `headless` `non-interactive` `source-checked`
- **[mermaid-cli](https://github.com/mermaid-js/mermaid-cli)** - Compiles Mermaid Markdown blocks into validated SVG, PNG, or PDF artifacts from non-interactive agent documentation pipelines. `mmdc` `JS` `headless` `non-interactive` `source-checked`
- **[Multiplane](https://github.com/LBEILC/Multiplane)** - Local headless HTML-to-video rendering CLI where AI agents compose motion graphics as plain web pages driven by declarative JSON shot manifests. `JS` `json` `headless` `source-checked`
- **[OrkasVideoStudio](https://github.com/Orkas-AI/Orkas-VideoStudio)** - Headless video editing CLI a coding agent can use to trim and join local footage, add captions, and render MP4s, with JSON results on stdout. `ovs` `TS` `json` `non-interactive` `source-checked`
- **[Sculta](https://github.com/wrong-nebula/sculta)** - 1.2 MB pure-Rust 3D modeling engine for AI agents featuring compact Sculta-Pipe syntax, watertight manifold checks, automatic transactional rollback, and GLB/STEP export. `Rust` `json` `headless` `source-checked`
- **[Typst](https://github.com/typst/typst)** - Millisecond document typesetting CLI with clean markup and clear compiler error spans, replacing multi-pass LaTeX logs for agent-authored PDFs. `Rust` `headless` `non-interactive` `source-checked`

## Verification, Benchmarks, Security & Static Analysis

- **[actionlint](https://github.com/rhysd/actionlint)** - Static checker for GitHub Actions workflows with -format '{{json .}}' output that catches expression type errors and invalid runner keys pre-push. `Go` `json` `non-interactive` `source-checked`
- **[Biome](https://github.com/biomejs/biome)** - Unified web formatter and linter emitting --reporter=json diagnostics in milliseconds for tight TypeScript, JavaScript, and CSS agent edit loops. `Rust` `json` `non-interactive` `source-checked`
- **[Fallow](https://github.com/fallow-rs/fallow)** - Rust static analyzer that detects dead code, unused exports, and orphaned files across TypeScript and JavaScript repositories after large agent refactors. `Rust` `json` `non-interactive` `source-checked`
- **[fast-anything](https://github.com/EL4CTEO/fast-anything)** - Profiles performance bottlenecks, tests candidate optimizations inside an isolated copy, and produces reproducible timing proof diffs. `Rust` `json` `non-interactive` `source-checked`
- **[Gitleaks](https://github.com/gitleaks/gitleaks)** - Scans working trees and Git commit history for hardcoded secrets with SARIF/JSON reports to block accidental credential leaks by autonomous agents. `Go` `json` `non-interactive` `source-checked`
- **[Hurl](https://github.com/Orange-OpenSource/hurl)** - Runs chained HTTP requests and response assertions defined in concise plain-text files, giving agents deterministic API integration verification. `Rust` `json` `non-interactive` `source-checked`
- **[hyperfine](https://github.com/sharkdp/hyperfine)** - Statistical command-line benchmark runner with warmup passes, cache-clearing hooks, and --export-json timing reports to prove performance gains. `Rust` `json` `non-interactive` `source-checked`
- **[jscpd](https://github.com/kucherenko/jscpd)** - Detects copy-pasted duplicate code blocks across 220+ languages with JSON and SARIF reporters to curb clone bloat in AI-authored pull requests. `Rust/TS` `json` `non-interactive` `source-checked`
- **[Promptfoo](https://github.com/promptfoo/promptfoo)** - Local-first evaluation and red-teaming CLI for testing prompts, agent tool-call trajectories, and regression matrices with JSON/CI exit gates. `TS` `json` `non-interactive` `source-checked`
- **[Ruff](https://github.com/astral-sh/ruff)** - Sub-100ms Python linter and formatter supporting --output-format json and --diff so coding agents self-correct imports, types, and style in one pass. `Rust` `json` `non-interactive` `benchmarked`
- **[Semgrep](https://github.com/semgrep/semgrep)** - Syntax-aware multi-language static analysis CLI outputting --json and --sarif findings with --autofix --dryrun patch previews for deterministic code checks. `Python` `json` `dry-run` `source-checked`
- **[ShellCheck](https://github.com/koalaman/shellcheck)** - Static analysis CLI with --format=json that catches quoting bugs, word-splitting traps, and unsafe shell constructs in agent-generated scripts. `Haskell` `json` `non-interactive` `source-checked`
- **[SkillSpector](https://github.com/NVIDIA/SkillSpector)** - NVIDIA's hybrid AST, YARA, and semantic security scanner CLI (with SARIF output) that audits SKILL.md packages for prompt injection and data exfiltration. `Python` `json` `non-interactive` `source-checked`
- **[Trivy](https://github.com/aquasecurity/trivy)** - Comprehensive security scanner CLI producing JSON, CycloneDX, and SARIF reports across filesystems, lockfiles, containers, and IaC configs. `Go` `json` `non-interactive` `source-checked`

## Specifications & Agent-First CLI Design Guides

- **[Agent Skills Specification (SKILL.md)](https://agentskills.io/home)** - Open portable format for packaging domain instructions, CLI invocation invariants, and helper scripts loaded on demand by coding agents. `skill-md`
- **[AGENTS.md Specification](https://github.com/agentsmd/agents.md)** - Repository-level convention providing coding agents with exact build, test, lint, and architectural boundary commands alongside human READMEs. `token-lean`
- **[Command Line Interface Guidelines (clig.dev)](https://github.com/cli-guidelines/cli-guidelines)** - Foundational guide covering Unix stdout/stderr separation, --json flags, environment variables, no-TTY detection, and predictable exit codes. `non-interactive`
- **[llms.txt Specification](https://github.com/AnswerDotAI/llms-txt)** - Standardizes /llms.txt Markdown index files so CLI fetchers and coding agents retrieve concise documentation maps without HTML clutter. `token-lean`

<details>
<summary><strong>Copy-Paste Starter Commands (62 source-checked / benchmarked entries)</strong></summary>

| Tool | Evidence | Example Command (from upstream docs or checked-in fixture) |
| :--- | :--- | :--- |
| **agnix** | `source-checked` | `agnix .` |
| **jc (JSON Convert)** | `source-checked` | `jc dig example.com \| jq -r '.[].answer[].data'` |
| **llm** | `source-checked` | `llm "extract text" -a scanned-document.jpg` |
| **MCPorter** | `source-checked` | `npx mcporter list https://mcp.context7.com/mcp --brief` |
| **Ratchet** | `source-checked` | `ratchet lint` |
| **rtk (Rust Token Killer)** | `source-checked` | `rtk init -g --agent claude` |
| **skills (Vercel Labs)** | `source-checked` | `npx skills add vercel-labs/agent-skills --skill web-design-guidelines -a claude-code` |
| **TokenJuice** | `source-checked` | `tokenjuice wrap -- git status` |
| **ast-grep** | `source-checked` | `ast-grep --pattern 'var code = $PATTERN' --rewrite 'let code = new $PATTERN' --lang ts` |
| **code-review-graph** | `source-checked` | `code-review-graph build` |
| **code2prompt** | `source-checked` | `code2prompt path/to/project --output-file prompt.txt` |
| **fd** | `source-checked` | `fd -e h -e cpp -x clang-format -i` |
| **Repomix** | `source-checked` | `repomix --include "src/**/*.ts,**/*.md"` |
| **ripgrep** | `source-checked` | `rg --json pattern` |
| **ripwire** | `source-checked` | `ripwire . --test-gate` |
| **roam-code** | `source-checked` | `roam --json impact calculate_total` |
| **Tokei** | `source-checked` | `tokei ./foo --output json` |
| **agent-browser** | `source-checked` | `npx agent-browser open example.com` |
| **agent-desktop** | `source-checked` | `agent-desktop snapshot --app Finder -i` |
| **browser-control** | `source-checked` | `browser-control snapshot` |
| **Firecrawl CLI** | `source-checked` | `firecrawl search "..." --jsonl --select title,url` |
| **Lightpanda** | `source-checked` | `./lightpanda run session.js` |
| **OpenCLI** | `source-checked` | `opencli list --site github` |
| **xh** | `source-checked` | `xh --check-status https://example.com` |
| **Difftastic** | `source-checked` | `difft --check-only --exit-code before.js after.js` |
| **GitHub CLI** | `source-checked` | `gh pr list --limit 20 --json number,title,state --jq '.[]'` |
| **Worktrunk** | `source-checked` | `wt switch -x claude -c feature-c -- 'Write tests for the API'` |
| **wtp (Worktree Plus)** | `source-checked` | `wtp add -b feature/new-feature --exec "npm test"` |
| **flyctl** | `source-checked` | `fly deploy` |
| **JOps for Jenkins** | `source-checked` | `jops run find --param BRANCH=main --param VERSION=1.2.0 team/app` |
| **Railway CLI** | `source-checked` | `railway code --railway --connection-json` |
| **Revyl CLI** | `source-checked` | `revyl auth status --json` |
| **Vercel CLI** | `source-checked` | `vercel upgrade --dry-run --json` |
| **Atlas** | `source-checked` | `atlas schema inspect -u "postgres://localhost:5432/mydb"` |
| **DuckDB CLI** | `source-checked` | `duckdb -json -c "SELECT * FROM 'data.parquet' LIMIT 10"` |
| **Google Workspace CLI** | `source-checked` | `gws drive files list --params '{"pageSize": 5}'` |
| **Leviathan** | `source-checked` | `leviathan search -g acme "sso login loop after password reset"` |
| **OfficeCLI** | `source-checked` | `officecli get deck.pptx '/slide[1]/shape[1]' --json` |
| **sqlite-utils** | `source-checked` | `sqlite-utils tables dogs.db --counts` |
| **Supabase CLI** | `source-checked` | `supabase db diff` |
| **yq** | `source-checked` | `yq '.a.b[0].c' file.yaml` |
| **Bonedry** | `source-checked` | `./target/release/bonedry eval --out examples/forma_planner/arm.puffer.py examples/forma_planner/arm_rl.bd` |
| **D2** | `source-checked` | `d2 validate hello.d2 --json` |
| **mermaid-cli** | `source-checked` | `mmdc -i input.mmd -o output.svg` |
| **Multiplane** | `source-checked` | `npx multiplane render examples/alpha.html --format webm --alpha` |
| **OrkasVideoStudio** | `source-checked` | `ovs doctor` |
| **Sculta** | `source-checked` | `sculta eval --out part.glb part.sculta` |
| **Typst** | `source-checked` | `typst compile path/to/source.typ path/to/output.pdf` |
| **actionlint** | `source-checked` | `actionlint -format '{{json .}}'` |
| **Biome** | `source-checked` | `npx @biomejs/biome ci` |
| **Fallow** | `source-checked` | `npx fallow fix --dry-run` |
| **fast-anything** | `source-checked` | `fast-anything scan --script bench` |
| **Gitleaks** | `source-checked` | `gitleaks dir ~/leaky-repo/ --report-path report.json --report-format json` |
| **Hurl** | `source-checked` | `hurl --test integration/*.hurl` |
| **hyperfine** | `source-checked` | `hyperfine --runs 5 'sleep 0.3'` |
| **jscpd** | `source-checked` | `jscpd --reporters ai /path/to/source` |
| **Promptfoo** | `source-checked` | `promptfoo eval` |
| **Ruff** | `benchmarked` | `ruff check --output-format json --select F401,F821 -` |
| **Semgrep** | `source-checked` | `semgrep -e '$X == $X' --lang=py path/to/src` |
| **ShellCheck** | `source-checked` | `shellcheck myscripts/*.sh` |
| **SkillSpector** | `source-checked` | `skillspector scan /scan --no-llm` |
| **Trivy** | `source-checked` | `trivy fs --scanners vuln,secret,misconfig myproject/` |

</details>

---

## Agent Skill, `llms.txt` & Selection Reference

Install [`SKILL.md`](SKILL.md) so coding agents pick `--json`, non-interactive CLIs automatically, fetch the plain-Markdown catalog in one request, or filter by tag on the **[interactive web directory](https://perrinyong.github.io/awesome-cli-for-agents/)** (see reproducible stdout-compaction measurements in [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md)):

```bash
# Install as an on-demand Agent Skill (Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Pi)
npx skills add PerrinYong/awesome-cli-for-agents

# Or fetch the raw machine-readable index in one request
curl -sL https://raw.githubusercontent.com/PerrinYong/awesome-cli-for-agents/main/llms.txt
```

<details>
<summary><strong>Quick-Pick Matrix &amp; CLI vs. MCP Token Efficiency Reference (2026/2027)</strong></summary>

### Quick-Pick CLI Tools for Coding Agents

| Agent Task | Recommended Agent-First CLIs | Key Agent Ergonomics |
| :--- | :--- | :--- |
| Cut noisy shell & test output by 60-90% | `rtk`, `context-mode`, `tokenjuice` | Transparent command hooks & output compaction |
| Parse legacy Unix command text into JSON | `jc`, `jq`, `yq` | Converts 100+ classic CLI outputs into typed JSON |
| Map or refactor codebases via AST/graphs | `ast-grep`, `graphify`, `repomix`, `tokei` | Tree-sitter rewrites, symbol graphs & fast JSON repo sizing |
| Drive browsers & web UIs in minimal tokens | `agent-browser`, `Lightpanda`, `shot-scraper` | Compact AXTree `@eN` refs, fast CDP & JSON DOM scraping |
| Isolate parallel coding agents across branches | `worktrunk`, `jj`, `gh` | Conflict-tolerant VCS, `jj undo`, & worktree automation |
| Diagnose CI/CD builds & cloud deployments | `dagger`, `act`, `wrangler`, `jops` *(maintainer's tool)* | Local CI parity, JSON deploy logs, Jenkins queue/log correlation |
| Edit Office docs, Workspace, or large datasets | `OfficeCLI`, `gws`, `duckdb`, `leviathan` | Headless `.docx`/`.xlsx` edits, Discovery JSON & ranked indexing |
| Model 3D geometry, diagrams, or render video | `Sculta`, `ba` (Baku), `Typst`, `Multiplane`, `OrkasVideoStudio` | Headless 3D kernels with rollback, fast PDFs & MP4 rendering |
| Audit `SKILL.md` files, benchmarks, or SAST | `SkillSpector`, `semgrep`, `hyperfine`, `hurl` | Static/SARIF scanning, HTTP assertions & `--export-json` timings |

### CLI vs. MCP Token Efficiency: Agent-Friendly CLI (+ `SKILL.md`) vs. Multi-Tool MCP Server

| Dimension | Agent-First CLI (+ `SKILL.md`) | Multi-Tool MCP Server |
| :--- | :--- | :--- |
| **Idle Context Cost** | On-demand `--help` or `SKILL.md` frontmatter (varies by skill size) | High when schemas are eagerly loaded (e.g., Anthropic reported ~55k tokens for 5 servers / 58 tools); lower with deferred tool search |
| **Composability** | Unix pipes (`jq`, `rg`, `duckdb`), files, exit codes | Isolated JSON-RPC calls; server-side filtering keeps intermediates off context |
| **Best Fit** | Developer inner loop (local code, git, builds, browsers, DBs) | Enterprise outer loop (multi-tenant OAuth, hosted gateways, no-shell clients) |

### Output Projection & Cap Checklist (Avoiding JSON Bloat)

Unfiltered JSON is often **larger** than human text (e.g., in the checked-in [Ruff `0.17.8` fixture](benchmarks/RESULTS.md), raw JSON is `9,034 B` vs `4,414 B` full text, while 5-field projected JSON drops to `1,521 B`). When evaluating or building agent-first CLIs, check for:

- **Field projection**: `--select`, `--json field1,field2`, or `--jq` so agents request only the fields needed for the current step.
- **Hard caps & truncation markers**: `--limit`, `--max-bytes`, or `--tail N` that bound stdout predictably and emit an explicit truncated flag/cursor.
- **Compact summary modes**: terse pass/fail summaries for large suites and `--jsonl` streaming for large lists.
- **Clean stdout/stderr & exit codes**: machine-readable stdout, human diagnostics on stderr, deterministic non-zero exit codes.

*(Scope & verification note: This repository tracks **CLI tools for AI agents to invoke**, not coding agent runtimes themselves. Listings are **link- and metadata-checked** (HTTP reachability, non-archived status, license/flags docs) — not runtime-benchmarked unless a reproducible fixture appears in [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md). Entries failing checks are removed. Tag legend: `json` structured output · `non-interactive` zero TTY prompts · `token-lean` low context footprint · `dry-run` safe rehearsal/rollback · `headless` no desktop GUI · `skill-md` ships `SKILL.md`.)*

</details>

## Submit a CLI, Co-Curate & Badge

- **30-Second No-Code Submission**: **[Fill out the Submit CLI Issue Form](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml)** and our bot will validate the repository, sort `data/catalog.json`, and open a Pull Request automatically.
- **Pull Requests & Wanted Tools**: Direct PRs editing [`data/catalog.json`](data/catalog.json) are welcome (see [CONTRIBUTING.md](CONTRIBUTING.md) and open **[`good first issue` curation requests](https://github.com/PerrinYong/awesome-cli-for-agents/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22)**).
- **Category Co-Curators**: Contributors who submit or review 2+ curated, link-checked tools in any workflow domain are invited to join as credited **[Category Co-Curators](CONTRIBUTING.md#category-co-curators)**.
- **Mentioned Badge**: If your project is listed here, you get a dedicated highlight card (`https://perrinyong.github.io/awesome-cli-for-agents/#tool-<name>`) and can add the badge to your README:

```markdown
[![Mentioned in Awesome CLI for Agents](https://awesome.re/mentioned-badge.svg)](https://github.com/PerrinYong/awesome-cli-for-agents)
```

## License

Released under [CC0 1.0 Universal](LICENSE) by [Perrin Yong](https://perrinyong.com/en/) ([`@PerrinYong`](https://github.com/PerrinYong)). If this directory saves you context tokens or research time, a ⭐ **[Star on GitHub](https://github.com/PerrinYong/awesome-cli-for-agents)** is appreciated.
