# Awesome CLI for Agents

[![Awesome](https://awesome.re/badge-flat2.svg)](https://awesome.re) [![Validate Catalog](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml/badge.svg)](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml) · **English** · [简体中文](README.zh-CN.md)

**96 tools, 4 guides, 79 command examples.** Choose a CLI for a coding agent to search code, inspect builds or work with data from the shell.

**[Search and filter](https://perrinyong.github.io/awesome-cli-for-agents/)** · [Use with an agent](#use-with-an-agent) · [Benchmarks](benchmarks/RESULTS.md) · [Submit a tool](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml) · [llms.txt](llms.txt)

## Find a tool

Filter by  [Structured output](https://perrinyong.github.io/awesome-cli-for-agents/?trait=json) · [Non-interactive](https://perrinyong.github.io/awesome-cli-for-agents/?trait=non-interactive) · [Compact output](https://perrinyong.github.io/awesome-cli-for-agents/?trait=token-lean) · [Dry run or preview](https://perrinyong.github.io/awesome-cli-for-agents/?trait=dry-run) · [Headless](https://perrinyong.github.io/awesome-cli-for-agents/?trait=headless)

| Task | Examples | Entries |
| :--- | :--- | ---: |
| [Trim logs and manage skills](#output-compression-mcp-bridges--skill-tooling) | `jc` · `rtk` · `npx skills` | 12 |
| [Search and map a codebase](#codebase-packing-knowledge-graphs--structural-search) | `ast-grep` · `repomix` · `rg` | 15 |
| [Inspect pages and automate browsers](#headless-browsers-web-extraction--desktop-control) | `agent-browser` · `bsk` · `xh` | 14 |
| [Review PRs and manage worktrees](#git-worktrees--code-forge-workflows) | `gh` · `glab` · `wt` | 6 |
| [Diagnose CI and deployments](#cicd-cloud--devops-operations) | `act` · `fly` · `stern` | 13 |
| [Query data and edit documents](#databases-office-docs-workspace--structured-data) | `duckdb` · `jq` · `officecli` | 12 |
| [Render diagrams, video and 3D models](#headless-3d-typesetting-diagrams--visual-audit-engines) | `d2` · `ovs` · `typst` | 9 |
| [Lint, test and benchmark](#verification-benchmarks-security--static-analysis) | `hyperfine` · `ruff` · `shellcheck` | 15 |
| [Design CLIs and write agent instructions](#specifications--agent-first-cli-design-guides) | `Agent Skills` · `AGENTS.md` | 4 |

**Evidence** · **Link** means we checked the project page. **Upstream** means we compared usage with docs, source or help. **Fixture** links to a reproducible measurement for one task.

Expand the examples under each workflow. Check prerequisites, replace sample paths and review file writes or remote calls before running.

## Output Compression, MCP Bridges & Skill Tooling

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [agnix](https://github.com/agent-sh/agnix) | Check agent instructions, hooks and skill files for configuration errors before committing. | Upstream |
| [CLI Printing Press](https://github.com/mvanhorn/cli-printing-press) | Generate a CLI for a web API with JSON output, field selection and dry runs. | Link |
| [Context Mode](https://github.com/mksglu/context-mode) | Run commands in a sandbox and search their output without loading the full log into context. | Link |
| [jc (JSON Convert)](https://github.com/kellyjonbrazil/jc) | Convert output from commands such as dig, df and ps into typed JSON records. | Upstream |
| [KITE](https://github.com/memoket/memoket-kite) | Store project decisions locally and inspect which memories an agent retrieved with JSON receipts. | Upstream |
| [llm](https://github.com/simonw/llm) | Pipe input to local or hosted language models and log prompts and responses in SQLite. | Upstream |
| [MCPorter](https://github.com/openclaw/mcporter) | Call an MCP tool from the shell or generate a standalone CLI for a server. | Upstream |
| [Ratchet](https://github.com/itsthecsguy/ratchet) | Lint rules in CLAUDE.md, AGENTS.md and SKILL.md and report violations with exit codes. | Upstream |
| [rtk (Rust Token Killer)](https://github.com/rtk-ai/rtk) | Condense Git diffs, build logs and test results before passing them to an agent. | Upstream |
| [skills (Vercel Labs)](https://github.com/vercel-labs/skills) | List, install and update SKILL.md packages across coding agents. | Upstream |
| [TokenJuice](https://github.com/vincentkoc/tokenjuice) | Wrap a command to compact repeated log lines and stack traces in its output. | Upstream |
| [x-cmd](https://github.com/x-cmd/x-cmd) | Use shell modules to run portable developer tools and filter JSON or YAML in pipelines. | Link |

<details>
<summary>Show 9 command examples</summary>

| Tool | Example |
| :--- | :--- |
| agnix | `agnix .` |
| jc (JSON Convert) | `jc dig example.com \| jq -r '.[].answer[].data'` |
| KITE | `kite receipts --json` |
| llm | `llm "extract text" -a scanned-document.jpg` |
| MCPorter | `npx mcporter list https://mcp.context7.com/mcp --brief` |
| Ratchet | `ratchet lint` |
| rtk (Rust Token Killer) | `rtk git status` |
| skills (Vercel Labs) | `npx skills list` |
| TokenJuice | `tokenjuice wrap -- git status` |

</details>

[↑ Find a tool](#find-a-tool)

## Codebase Packing, Knowledge Graphs & Structural Search

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [AOCI Code](https://github.com/aoci-spec/aoci-code) | Track modules and database schemas in a Git-versioned map and check it for drift. | Upstream |
| [ast-grep](https://github.com/ast-grep/ast-grep) | Find and rewrite syntax patterns across files using Tree-sitter and preview the matched code. | Upstream |
| [CocoIndex Code](https://github.com/cocoindex-io/cocoindex-code) | Index a local repository for semantic code search and narrow results by path or language. | Upstream |
| [code-review-graph](https://github.com/tirth8205/code-review-graph) | Trace dependencies from changed files to identify related code and tests for review. | Upstream |
| [code2prompt](https://github.com/mufeedvh/code2prompt) | Turn selected files and Git diffs into a Markdown prompt with a token count. | Upstream |
| [fd](https://github.com/sharkdp/fd) | Find files by name, type or extension while respecting Git ignore rules. | Upstream |
| [GitIngest](https://github.com/coderamp-labs/gitingest) | Turn a local folder or GitHub repository into a directory tree and a plain-text digest. | Upstream |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Build a queryable graph linking source code, SQL schemas, configuration and documentation. | Link |
| [OpenWiki](https://github.com/langchain-ai/openwiki) | Generate architecture notes from a repository and refresh them as the code changes. | Link |
| [ProjectAtlas](https://github.com/styler-ai/ProjectAtlas) | Query a local map of files and symbols. This atlas binary shares its name with the database tool. | Upstream |
| [Repomix](https://github.com/yamadashy/repomix) | Bundle selected files as XML, Markdown or text with per-file token counts and secret checks. | Upstream |
| [ripgrep](https://github.com/BurntSushi/ripgrep) | Search file contents with regular expressions and stream matches as newline-delimited JSON. | Upstream |
| [ripwire](https://github.com/redhat-et/ripwire) | Extract symbol definitions and call sites to review specific code paths without reading entire files. | Upstream |
| [roam-code](https://github.com/Cranot/roam-code) | Trace callers, compare implementations and check architectural boundaries during refactoring. | Upstream |
| [Tokei](https://github.com/XAMPPRocky/tokei) | Count files, code, comments and blank lines by language and export the totals as JSON. | Upstream |

<details>
<summary>Show 13 command examples</summary>

| Tool | Example |
| :--- | :--- |
| AOCI Code | `aoci --repo . verify --json` |
| ast-grep | `ast-grep --pattern 'var code = $PATTERN' --lang ts` |
| CocoIndex Code | `ccc search "authentication logic"` |
| code-review-graph | `code-review-graph build` |
| code2prompt | `code2prompt path/to/project --output-file prompt.txt` |
| fd | `fd -e md` |
| GitIngest | `gitingest /path/to/directory` |
| ProjectAtlas | `atlas next "where is watch refresh implemented?"` |
| Repomix | `repomix --include "src/**/*.ts,**/*.md"` |
| ripgrep | `rg --json pattern .` |
| ripwire | `ripwire . --test-gate` |
| roam-code | `roam --json impact calculate_total` |
| Tokei | `tokei ./foo --output json` |

</details>

[↑ Find a tool](#find-a-tool)

## Headless Browsers, Web Extraction & Desktop Control

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | Take accessibility snapshots and act on element references in a browser session. | Upstream |
| [agent-desktop](https://github.com/vercel-labs/agent-desktop) | Inspect application windows, capture screenshots and send input using native desktop controls. | Upstream |
| [Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Search supported platforms and route a URL to the appropriate reader from one CLI. | Upstream |
| [browser-control](https://github.com/keon/browser-control) | Inspect Chromium page structure and capture console messages through the DevTools Protocol. | Upstream |
| [BrowserSkill](https://github.com/Tencent/BrowserSkill) | Use a browser extension to inspect an existing session and correlate page actions with network requests. | Upstream |
| [Firecrawl CLI](https://github.com/firecrawl/cli) | Fetch pages as Markdown or select specific search result fields for JSON Lines output. | Upstream |
| [Lightpanda](https://github.com/lightpanda-io/browser) | Run browser scripts in a headless engine that supports the Chrome DevTools Protocol. | Upstream |
| [Moli](https://github.com/lexmount/moli) | Load pages without a GUI and export the rendered content as HTML or Markdown. | Link |
| [Obscura](https://github.com/h4ckf0r0day/obscura) | Run JavaScript in a headless browser and extract structured content from the resulting page. | Link |
| [OpenCLI](https://github.com/jackwener/OpenCLI) | Use site-specific commands to query web applications and return structured results. | Upstream |
| [OpenSERP](https://github.com/karust/openserp) | Query multiple search engines from a terminal or a self-hosted API with a common result format. | Upstream |
| [shot-scraper](https://github.com/simonw/shot-scraper) | Capture screenshots or evaluate JavaScript against a page with Playwright. | Link |
| [Trafilatura](https://github.com/adbar/trafilatura) | Extract article text and metadata from HTML and export Markdown, JSON or XML. | Link |
| [xh](https://github.com/ducaale/xh) | Send HTTP requests with JSON bodies and use --check-status to signal HTTP errors to scripts. | Upstream |

<details>
<summary>Show 10 command examples</summary>

| Tool | Example |
| :--- | :--- |
| agent-browser | `npx agent-browser open example.com` |
| agent-desktop | `agent-desktop snapshot --app Finder -i` |
| Agent-Reach | `agent-reach channels` |
| browser-control | `browser-control snapshot` |
| BrowserSkill | `bsk doctor` |
| Firecrawl CLI | `firecrawl search "..." --jsonl --select title,url` |
| Lightpanda | `./lightpanda run session.js` |
| OpenCLI | `opencli list --site github` |
| OpenSERP | `openserp serve` |
| xh | `xh --check-status https://example.com` |

</details>

[↑ Find a tool](#find-a-tool)

## Git, Worktrees & Code Forge Workflows

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Difftastic](https://github.com/Wilfred/difftastic) | Compare files by syntax tree to distinguish structural edits from line wrapping. | Upstream |
| [GitHub CLI](https://github.com/cli/cli) | Inspect pull requests, issues and workflow runs with --json fields and built-in --jq filters. | Upstream |
| [GitLab CLI](https://gitlab.com/gitlab-org/cli) | Inspect merge requests as JSON and retrieve GitLab CI logs from the terminal. | Upstream |
| [Jujutsu (jj)](https://github.com/jj-vcs/jj) | Manage Git-compatible changes, inspect the operation log and undo local operations. | Link |
| [Worktrunk](https://github.com/max-sixty/worktrunk) | Create, switch and list Git worktrees for tasks that need separate working directories. | Upstream |
| [wtp (Worktree Plus)](https://github.com/satococoa/wtp) | Create Git worktrees with branch tracking and copy selected environment files during setup. | Upstream |

<details>
<summary>Show 5 command examples</summary>

| Tool | Example |
| :--- | :--- |
| Difftastic | `difft --check-only --exit-code before.js after.js` |
| GitHub CLI | `gh pr list --limit 20 --json number,title,state --jq '.[]'` |
| GitLab CLI | `glab mr list --assignee=@me` |
| Worktrunk | `wt list` |
| wtp (Worktree Plus) | `wtp list` |

</details>

[↑ Find a tool](#find-a-tool)

## CI/CD, Cloud & DevOps Operations

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [act](https://github.com/nektos/act) | Run GitHub Actions workflows locally in Docker to reproduce a CI failure. | Link |
| [Cloudflare Wrangler](https://github.com/cloudflare/workers-sdk) | Preview Workers deployments with a dry run and stream logs from a running Worker. | Link |
| [Dagger](https://github.com/dagger/dagger) | Define a containerized build and test pipeline that runs locally and in CI. | Link |
| [flyctl](https://github.com/superfly/flyctl) | Inspect Fly.io app status and manage machines and deployments from the terminal. | Upstream |
| [Helm](https://github.com/helm/helm) | Kubernetes package manager CLI with --output json release inspection and --dry-run upgrade previews for unattended agent deployments. | Upstream |
| [JOps for Jenkins](https://github.com/PerrinYong/jops-for-jenkins) (maintainer's project) | Match Jenkins queue items to builds, inspect failed stages and compare job XML. | Upstream |
| [LogCLI (Loki)](https://github.com/grafana/loki) | Grafana Loki CLI for querying structured logs with --output=jsonl, --quiet metadata suppression, and --warnings stderr routing. | Upstream |
| [OpenTofu](https://github.com/opentofu/opentofu) | Open-source infrastructure-as-code CLI producing machine-readable -json plan artifacts via tofu show so agents review changes before applying. | Upstream |
| [Railway CLI](https://github.com/railwayapp/cli) | Inspect the linked Railway environment as JSON and stream build or runtime logs. | Upstream |
| [Revyl CLI](https://github.com/RevylAI/revyl-cli) | Start cloud iOS simulators or Android emulators and test mobile apps from the terminal. | Upstream |
| [Stern](https://github.com/stern/stern) | Tail Kubernetes logs across pods and containers using labels, regular expressions or time windows. | Link |
| [Vercel CLI](https://github.com/vercel/vercel) | Build and deploy preview environments and capture their URLs for end-to-end tests. | Upstream |
| [Zipline CLI](https://zipline.fast/docs/for-agents) | Find failed GitHub Actions jobs on Zipline runners, filter logs and wait for rerun results. | Upstream |

<details>
<summary>Show 9 command examples</summary>

| Tool | Example |
| :--- | :--- |
| flyctl | `fly status` |
| Helm | `helm list --output json` |
| JOps for Jenkins | `jops run find --param BRANCH=main --param VERSION=1.2.0 team/app` |
| LogCLI (Loki) | `logcli query --output=jsonl --quiet '{service_name="website"}'` |
| OpenTofu | `tofu show -json plan.out` |
| Railway CLI | `railway status --json` |
| Revyl CLI | `revyl auth status --json` |
| Vercel CLI | `vercel upgrade --dry-run --json` |
| Zipline CLI | `zipline runs --failed` |

</details>

[↑ Find a tool](#find-a-tool)

## Databases, Office Docs, Workspace & Structured Data

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Agentkit](https://github.com/agikits/agentkit-cli) | List knowledge sources for a configured Agentkit chatbot with paginated JSON output. Requires workspace authentication. | Upstream |
| [Atlas](https://github.com/ariga/atlas) | Inspect database schemas, lint migrations and preview planned changes before applying them. | Upstream |
| [DuckDB CLI](https://github.com/duckdb/duckdb) | Query Parquet, CSV and JSON files directly with SQL and return rows as JSON. | Upstream |
| [Google Workspace CLI](https://github.com/googleworkspace/cli) | Use the community gws client to query Drive, Gmail and Sheets and preview supported changes. | Upstream |
| [jq](https://github.com/jqlang/jq) | Select fields, reshape records and aggregate JSON streams in shell pipelines. | Link |
| [Leviathan](https://github.com/elstongun/leviathan) | Index JSONL, CSV or SQLite exports and return ranked text matches with source references. | Upstream |
| [Neon CLI](https://github.com/neondatabase/neonctl) | Manage isolated Postgres branches and inspect project metadata in JSON. | Upstream |
| [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) | Inspect and edit Word, Excel and PowerPoint files without launching desktop applications. | Upstream |
| [qsv](https://github.com/dathere/qsv) | Compute statistics, infer schemas and run SQL queries on CSV and TSV files. | Upstream |
| [sqlite-utils](https://github.com/simonw/sqlite-utils) | Inspect SQLite schemas, import JSON or CSV records and export query results as JSON. | Upstream |
| [Supabase CLI](https://github.com/supabase/cli) | Run a local Postgres stack, compare database schemas and generate TypeScript types. | Upstream |
| [yq](https://github.com/mikefarah/yq) | Query and edit YAML, JSON, TOML and XML files with jq-style expressions. | Upstream |

<details>
<summary>Show 11 command examples</summary>

| Tool | Example |
| :--- | :--- |
| Agentkit | `agentkit sources list --limit 10 --json` |
| Atlas | `atlas schema inspect -u "postgres://localhost:5432/mydb"` |
| DuckDB CLI | `duckdb -json -c "SELECT * FROM 'data.parquet' LIMIT 10"` |
| Google Workspace CLI | `gws drive files list --params '{"pageSize": 5}'` |
| Leviathan | `leviathan search -g acme "sso login loop after password reset"` |
| Neon CLI | `neonctl projects list --api-key <neon_api_key>` |
| OfficeCLI | `officecli get deck.pptx '/slide[1]/shape[1]' --json` |
| qsv | `qsv stats --help --format json` |
| sqlite-utils | `sqlite-utils tables dogs.db --counts` |
| Supabase CLI | `supabase db diff` |
| yq | `yq '.a.b[0].c' file.yaml` |

</details>

[↑ Find a tool](#find-a-tool)

## Headless 3D, Typesetting, Diagrams & Visual Audit Engines

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Baku](https://github.com/anomalyco/baku) | Run scene scripts in a persistent headless Blender process and restore snapshots between edits. | Link |
| [Bonedry](https://github.com/wrong-nebula/bonedry) | Compute skeletal rigs, inverse kinematics and procedural animation without a GUI. | Upstream |
| [D2](https://github.com/d2lang/d2) | Validate text diagram definitions and render them as SVG, PNG or PDF. | Upstream |
| [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) | Render Mermaid definitions or diagrams embedded in Markdown as SVG, PNG or PDF. | Upstream |
| [Multiplane](https://github.com/LBEILC/Multiplane) | Render HTML scenes to video locally and stream job progress as JSON events. | Upstream |
| [OrkasVideoStudio](https://github.com/Orkas-AI/Orkas-VideoStudio) | Trim and join footage, add captions and render MP4 video with JSON results on stdout. | Upstream |
| [Sculta](https://github.com/wrong-nebula/sculta) | Build 3D geometry from scripts, check meshes and export models to GLB or STEP. | Upstream |
| [TabRetake](https://github.com/gnawbit/tabretake) | Check a walkthrough file with JSON diagnostics and replay browser steps headlessly before rendering a GIF or MP4. | Upstream |
| [Typst](https://github.com/typst/typst) | Compile markup into PDF and locate errors using source positions in compiler diagnostics. | Upstream |

<details>
<summary>Show 8 command examples</summary>

| Tool | Example |
| :--- | :--- |
| Bonedry | `./target/release/bonedry eval --out examples/forma_planner/arm.puffer.py examples/forma_planner/arm_rl.bd` |
| D2 | `d2 validate hello.d2 --json` |
| mermaid-cli | `mmdc -i input.mmd -o output.svg` |
| Multiplane | `npx multiplane render examples/alpha.html --format webm --alpha` |
| OrkasVideoStudio | `ovs doctor` |
| Sculta | `sculta eval --out part.glb part.sculta` |
| TabRetake | `tabretake validate --config demo.json --json` |
| Typst | `typst compile path/to/source.typ path/to/output.pdf` |

</details>

[↑ Find a tool](#find-a-tool)

## Verification, Benchmarks, Security & Static Analysis

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [actionlint](https://github.com/rhysd/actionlint) | Check GitHub Actions workflows for invalid expressions and runner labels before pushing. | Upstream |
| [Biome](https://github.com/biomejs/biome) | Check formatting and lint JavaScript, TypeScript and CSS with a JSON diagnostics reporter. | Upstream |
| [Fallow](https://github.com/fallow-rs/fallow) | Find unused exports, orphaned files and dead code in JavaScript and TypeScript projects. | Upstream |
| [fast-anything](https://github.com/EL4CTEO/fast-anything) | Profile a workload and compare the timing of a candidate change in a separate working copy. | Upstream |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Scan files or Git history for exposed credentials and produce JSON or SARIF reports. | Upstream |
| [Hurl](https://github.com/Orange-OpenSource/hurl) | Write HTTP requests and response assertions in text files and run them as integration tests. | Upstream |
| [hyperfine](https://github.com/sharkdp/hyperfine) | Compare command runtimes over repeated trials with warmups and JSON timing reports. | Upstream |
| [jscpd](https://github.com/kucherenko/jscpd) | Locate duplicated code blocks across files and export findings as JSON or SARIF. | Upstream |
| [Maestro](https://github.com/mobile-dev-inc/Maestro) | Mobile UI automation CLI and MCP toolkit for testing iOS, Android, and web flows from declarative YAML without flaky selectors. | Link |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | Run prompt and agent regression cases against expected results in CI. | Upstream |
| [Ruff](https://github.com/astral-sh/ruff) | Lint Python files with JSON diagnostics and preview proposed fixes with --diff. | [Fixture](benchmarks/RESULTS.md) |
| [Semgrep](https://github.com/semgrep/semgrep) | Match code patterns across languages and export static analysis findings as JSON or SARIF. | Upstream |
| [ShellCheck](https://github.com/koalaman/shellcheck) | Detect quoting and word-splitting errors in shell scripts and report them as JSON. | Upstream |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) | Inspect agent skills for signs of prompt injection or data leakage and export SARIF reports. | Upstream |
| [Trivy](https://github.com/aquasecurity/trivy) | Scan containers, filesystems and infrastructure configuration for vulnerabilities and misconfigurations. | Upstream |

<details>
<summary>Show 14 command examples</summary>

| Tool | Example |
| :--- | :--- |
| actionlint | `actionlint -format '{{json .}}'` |
| Biome | `npx @biomejs/biome ci` |
| Fallow | `npx fallow fix --dry-run` |
| fast-anything | `fast-anything doctor` |
| Gitleaks | `gitleaks dir ~/leaky-repo/ --report-path report.json --report-format json` |
| Hurl | `hurl --test integration/*.hurl` |
| hyperfine | `hyperfine --runs 5 'sleep 0.3'` |
| jscpd | `jscpd --reporters ai /path/to/source` |
| Promptfoo | `promptfoo eval` |
| Ruff | `ruff check --output-format json .` |
| Semgrep | `semgrep -e '$X == $X' --lang=py path/to/src` |
| ShellCheck | `shellcheck myscripts/*.sh` |
| SkillSpector | `skillspector scan /scan --no-llm` |
| Trivy | `trivy fs --scanners vuln,secret,misconfig myproject/` |

</details>

[↑ Find a tool](#find-a-tool)

## Specifications & Agent-First CLI Design Guides

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Agent Skills Specification (SKILL.md)](https://agentskills.io/home) | Define a portable skill with instructions, metadata and optional helper scripts. | Link |
| [AGENTS.md Specification](https://github.com/agentsmd/agents.md) | Document repository-specific build, test and contribution instructions for coding agents. | Link |
| [Command Line Interface Guidelines (clig.dev)](https://github.com/cli-guidelines/cli-guidelines) | Design predictable CLI output, exit codes and behavior without a terminal. | Link |
| [llms.txt Specification](https://github.com/AnswerDotAI/llms-txt) | Provide a Markdown index of documentation that agents can fetch in one request. | Link |

[↑ Find a tool](#find-a-tool)

## Use with an agent

Install the [selection skill](SKILL.md) to give your agent CLI recommendations and recipes for limiting output.

```bash
npx skills add PerrinYong/awesome-cli-for-agents
```

For a single lookup, read [llms.txt](https://raw.githubusercontent.com/PerrinYong/awesome-cli-for-agents/main/llms.txt). For scripts, filter [catalog.json](data/catalog.json) by `traits`, `language` or `evidence`.

**Keep output small.** In the [Ruff sample](benchmarks/RESULTS.md), 16 diagnostics took 4,414 bytes as text, 9,034 as JSON and 1,521 with five fields selected. Limit rows, select fields and check the exit status.

**Further reading:** [MCP, Skills, and CLIs: How Agent Harnesses Wire Tools and Manage Context](https://perrinyong.com/en/notes/mcp-skill-cli-and-agent-harness-architecture/) covers where MCP tool search, progressive skill loading, and CLI projection each fit.

## Contribute

[Nominate a CLI](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml) or [review a requested tool](https://github.com/PerrinYong/awesome-cli-for-agents/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22). See the [inclusion criteria](CONTRIBUTING.md) for scope, disclosures and co-curation.

[Atom feed](https://perrinyong.github.io/awesome-cli-for-agents/feed.xml) · [CC0 1.0](LICENSE) · [Perrin Yong](https://perrinyong.com/en/) and contributors
