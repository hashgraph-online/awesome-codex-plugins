# Awesome CLI for Agents

[![Awesome](https://awesome.re/badge-flat2.svg)](https://awesome.re) [![Validate Catalog](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml/badge.svg)](https://github.com/PerrinYong/awesome-cli-for-agents/actions/workflows/validate.yml) · **English** · [简体中文](README.zh-CN.md)

**112 tools, 4 guides, 97 command examples.** Choose a CLI for a coding agent to search code, inspect builds or work with data from the shell.

**[Search and filter](https://perrinyong.github.io/awesome-cli-for-agents/)** · [Use with an agent](#use-with-an-agent) · [Benchmarks](benchmarks/RESULTS.md) · [Evaluations](EVALUATIONS.md) · [Submit a tool](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml) · [llms.txt](llms.txt)

## Find a tool

Filter by  [Structured output](https://perrinyong.github.io/awesome-cli-for-agents/?trait=json) · [Non-interactive](https://perrinyong.github.io/awesome-cli-for-agents/?trait=non-interactive) · [Compact output](https://perrinyong.github.io/awesome-cli-for-agents/?trait=token-lean) · [Dry run or preview](https://perrinyong.github.io/awesome-cli-for-agents/?trait=dry-run) · [Headless](https://perrinyong.github.io/awesome-cli-for-agents/?trait=headless)

| Task | Examples | Entries |
| :--- | :--- | ---: |
| [Trim logs and manage skills](#output-compression-mcp-bridges--skill-tooling) | `jc` · `rtk` · `npx skills` | 12 |
| [Search and map a codebase](#codebase-packing-knowledge-graphs--structural-search) | `ast-grep` · `repomix` · `rg` | 16 |
| [Inspect pages and automate browsers](#headless-browsers-web-extraction--desktop-control) | `agent-browser` · `bsk` · `xh` | 15 |
| [Review PRs and manage worktrees](#git-worktrees--code-forge-workflows) | `gh` · `glab` · `wt` | 6 |
| [Diagnose CI and deployments](#cicd-cloud--devops-operations) | `act` · `fly` · `stern` | 19 |
| [Query data and edit documents](#databases-office-docs-workspace--structured-data) | `duckdb` · `jq` · `officecli` | 14 |
| [Render diagrams, video and 3D models](#headless-3d-typesetting-diagrams--visual-audit-engines) | `d2` · `ovs` · `typst` | 9 |
| [Lint, test and benchmark](#verification-benchmarks-security--static-analysis) | `hyperfine` · `ruff` · `shellcheck` | 21 |
| [Design CLIs and write agent instructions](#specifications--agent-first-cli-design-guides) | `Agent Skills` · `AGENTS.md` | 4 |

**Evidence** · **Link** means we checked the project page. **Upstream** means we compared usage with docs, source or help. **Fixture** links to a reproducible measurement for one task.

Expand the examples under each workflow. Check prerequisites, replace sample paths and review file writes or remote calls before running.

## Output Compression, MCP Bridges & Skill Tooling

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [agnix](https://github.com/agent-sh/agnix) | Catch broken AGENTS.md, hook and SKILL.md metadata before committing so agent configs actually load as intended. | Upstream |
| [CLI Printing Press](https://github.com/mvanhorn/cli-printing-press) | When a web API lacks an agent-friendly CLI, generate one with JSON output, field selectors and --dry-run support. | Link |
| [Context Mode](https://github.com/mksglu/context-mode) | Keep massive command logs out of the context window by running commands in a sandbox and searching output on demand. | Link |
| [jc (JSON Convert)](https://github.com/kellyjonbrazil/jc) | Turn classic Unix command output like dig, df and ps into typed JSON so agents parse values instead of brittle regex. | Upstream |
| [KITE](https://github.com/memoket/memoket-kite) | When debugging why an agent recalled stale facts, store project decisions locally and inspect retrieval receipts as JSON. | Upstream |
| [llm](https://github.com/simonw/llm) | Pipe shell data straight to local or remote models for one-off extraction, with prompts and outputs logged in SQLite. | Upstream |
| [MCPorter](https://github.com/openclaw/mcporter) | Use MCP servers from the shell without idle schema bloat by calling tools directly or emitting a standalone CLI. | Upstream |
| [Ratchet](https://github.com/itsthecsguy/ratchet) | Catch broken rules in CLAUDE.md, AGENTS.md and SKILL.md before merging, failing CI cleanly with exit codes. | Upstream |
| [rtk (Rust Token Killer)](https://github.com/rtk-ai/rtk) | Wrap noisy Git, build and test commands so repeated boilerplate is stripped before entering an agent context window. | Upstream |
| [skills (Vercel Labs)](https://github.com/vercel-labs/skills) | Install, list and update reusable SKILL.md packages across multiple coding agents from one shared CLI. | Upstream |
| [TokenJuice](https://github.com/vincentkoc/tokenjuice) | Shrink noisy command output by wrapping existing tools to fold repeated log lines and trim stack traces. | Upstream |
| [x-cmd](https://github.com/x-cmd/x-cmd) | Bootstrap portable developer tools and slice JSON or YAML in CI pipelines using self-contained shell modules. | Link |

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
| [AOCI Code](https://github.com/aoci-spec/aoci-code) | Keep an architecture and database-schema map versioned in Git, checking for drift after agents refactor code. | Upstream |
| [ast-grep](https://github.com/ast-grep/ast-grep) | Search and safely rewrite code patterns by syntax tree instead of fragile regex, previewing matches before editing files. | Upstream |
| [CocoIndex Code](https://github.com/cocoindex-io/cocoindex-code) | When keyword grep misses conceptually related code, query a local semantic index filtered by path or language. | Upstream |
| [code-review-graph](https://github.com/tirth8205/code-review-graph) | Before reviewing a PR, trace dependencies from changed files to pinpoint the callers and tests that actually matter. | Upstream |
| [code2prompt](https://github.com/mufeedvh/code2prompt) | Turn a chosen subset of files and Git diffs into one Markdown prompt with a token breakdown before pasting to an LLM. | Upstream |
| [fd](https://github.com/sharkdp/fd) | Map matching filenames, extensions or types quickly while skipping ignored build folders and VCS internals. | Upstream |
| [GitIngest](https://github.com/coderamp-labs/gitingest) | Hand an agent a compact directory tree and plain-text digest of any local folder or GitHub repo with a token estimate. | Upstream |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Answer cross-layer questions across code, SQL schemas, configs and docs by querying a single linked graph. | Link |
| [OpenWiki](https://github.com/langchain-ai/openwiki) | Onboard agents to an unfamiliar codebase with generated architecture notes that refresh incrementally as code changes. | Link |
| [ProjectAtlas](https://github.com/styler-ai/ProjectAtlas) | Locate entry points and symbol relations locally without reading whole files. Uses atlas (projectatlas.exe on Windows). | Upstream |
| [Repomix](https://github.com/yamadashy/repomix) | Pack a curated subset of files into XML or Markdown with per-file token counts and secret scanning before sharing context. | Upstream |
| [ripgrep](https://github.com/BurntSushi/ripgrep) | Locate exact lines and patterns across large repos fast, respecting .gitignore and bounding matches before reading files. | Upstream |
| [ripwire](https://github.com/redhat-et/ripwire) | Read only the symbol definitions and call sites on a specific code path instead of loading entire source files. | Upstream |
| [roam-code](https://github.com/Cranot/roam-code) | Before renaming or splitting a module, trace callers, compare implementations and check architecture boundaries. | Upstream |
| [sd](https://github.com/chmln/sd) | Replace text across files with standard regex instead of tricky sed escaping, and preview diffs safely with --preview. | Upstream |
| [Tokei](https://github.com/XAMPPRocky/tokei) | Size up an unfamiliar repository before editing by counting code, comment and blank lines per language as JSON. | Upstream |

<details>
<summary>Show 14 command examples</summary>

| Tool | Example |
| :--- | :--- |
| AOCI Code | `aoci --repo . verify --json` |
| ast-grep | `ast-grep --pattern 'var code = $PATTERN' --lang ts` |
| CocoIndex Code | `ccc search "authentication logic"` |
| code-review-graph | `code-review-graph build` |
| code2prompt | `code2prompt path/to/project --output-file prompt.txt --token-map` |
| fd | `fd -e md` |
| GitIngest | `gitingest /path/to/directory` |
| ProjectAtlas | `atlas next "where is watch refresh implemented?"` |
| Repomix | `repomix --include "src/**/*.ts,**/*.md"` |
| ripgrep | `rg --json pattern .` |
| ripwire | `ripwire . --test-gate` |
| roam-code | `roam --json impact calculate_total` |
| sd | `sd --preview 'old_name' 'new_name' file.txt` |
| Tokei | `tokei ./foo --output json` |

</details>

[↑ Find a tool](#find-a-tool)

## Headless Browsers, Web Extraction & Desktop Control

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | Drive interactive web apps without pixel guessing by reading compact accessibility snapshots and acting on element refs. | Upstream |
| [agent-desktop](https://github.com/vercel-labs/agent-desktop) | Automate native desktop apps that lack a web UI by inspecting window trees, capturing screenshots and sending input. | Upstream |
| [Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Pull readable content from different social and web platforms through one CLI that routes each URL to the right reader. | Upstream |
| [browser-control](https://github.com/keon/browser-control) | Debug live Chromium pages from the terminal by reading page structure and console errors over the DevTools Protocol. | Upstream |
| [BrowserSkill](https://github.com/Tencent/BrowserSkill) | Debug logged-in web workflows without re-authenticating by pairing page actions with network logs inside your browser. | Upstream |
| [Firecrawl CLI](https://github.com/firecrawl/cli) | Read dynamic web pages as clean Markdown or select specific search result fields into compact JSON Lines. | Upstream |
| [Keenable CLI](https://github.com/keenableai/keenable-cli) | When an agent needs web search or clean article Markdown without setting up API keys, query with --json, --fields and --jq. | Upstream |
| [Lightpanda](https://github.com/lightpanda-io/browser) | Run automated CDP browser scripts fast with low memory when booting full Chromium would bottleneck agent loops. | Upstream |
| [Moli](https://github.com/lexmount/moli) | Fetch JS-rendered pages without a desktop GUI and save clean HTML or Markdown for downstream extraction. | Link |
| [Obscura](https://github.com/h4ckf0r0day/obscura) | Execute page JavaScript headlessly and pull structured fields out of dynamic sites without shipping raw HTML. | Link |
| [OpenCLI](https://github.com/jackwener/OpenCLI) | Query supported web apps through site-specific subcommands returning structured data instead of ad-hoc scraping. | Upstream |
| [OpenSERP](https://github.com/karust/openserp) | Give agents multi-engine search in one uniform JSON format from the terminal or a self-hosted API without vendor lock-in. | Upstream |
| [shot-scraper](https://github.com/simonw/shot-scraper) | Verify visual layout changes or evaluate DOM JavaScript on a target URL headlessly with Playwright in one command. | Link |
| [Trafilatura](https://github.com/adbar/trafilatura) | Strip navigation bars, ads and boilerplate from raw HTML so agents read clean article text and metadata as JSON or Markdown. | Upstream |
| [xh](https://github.com/ducaale/xh) | Test REST APIs cleanly with JSON bodies and pass --check-status so HTTP 4xx/5xx failures break scripts loudly. | Upstream |

<details>
<summary>Show 12 command examples</summary>

| Tool | Example |
| :--- | :--- |
| agent-browser | `npx agent-browser open example.com` |
| agent-desktop | `agent-desktop snapshot --app Finder -i` |
| Agent-Reach | `agent-reach channels` |
| browser-control | `browser-control snapshot` |
| BrowserSkill | `bsk doctor` |
| Firecrawl CLI | `firecrawl search "..." --jsonl --select title,url` |
| Keenable CLI | `keenable search "AI news" --json` |
| Lightpanda | `./lightpanda run session.js` |
| OpenCLI | `opencli list --site github` |
| OpenSERP | `openserp serve` |
| Trafilatura | `trafilatura --output-format json -i page.html` |
| xh | `xh --ignore-stdin --check-status https://example.com` |

</details>

[↑ Find a tool](#find-a-tool)

## Git, Worktrees & Code Forge Workflows

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Difftastic](https://github.com/Wilfred/difftastic) | Tell real logic edits apart from formatting or line-wrap churn by comparing code by syntax tree instead of plain lines. | Upstream |
| [GitHub CLI](https://github.com/cli/cli) | Check PRs, issues and failed CI runs with --json fields and built-in --jq filtering instead of scraping ASCII tables. | Upstream |
| [GitLab CLI](https://gitlab.com/gitlab-org/cli) | Review GitLab merge requests as JSON and fetch failed CI job logs right from the shell without opening a browser. | Upstream |
| [Jujutsu (jj)](https://github.com/jj-vcs/jj) | Give agents fearless Git-compatible editing with an operation log and instant local undo when an experiment goes wrong. | Link |
| [Worktrunk](https://github.com/max-sixty/worktrunk) | Run multiple coding agents in parallel on the same repo by giving each task its own isolated Git worktree directory. | Upstream |
| [wtp (Worktree Plus)](https://github.com/satococoa/wtp) | Spin up isolated Git worktrees with branch tracking and auto-copied .env files so parallel tasks start ready to run. | Upstream |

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
| [act](https://github.com/nektos/act) | Reproduce failing GitHub Actions workflows locally in Docker before pushing another blind fix commit. | Link |
| [Cloudflare Wrangler](https://github.com/cloudflare/workers-sdk) | Rehearse Cloudflare Workers deployments with a dry run and tail live runtime errors without leaving the terminal. | Link |
| [Dagger](https://github.com/dagger/dagger) | Avoid 'works on my machine' CI loops by defining containerized build and test pipelines shared by local runs and CI. | Link |
| [flyctl](https://github.com/superfly/flyctl) | Check Fly.io app health, inspect machines and verify deployments from non-interactive shell commands. | Upstream |
| [Helm](https://github.com/helm/helm) | When managing Kubernetes releases without interactive prompts, inspect charts as JSON and rehearse upgrades with --dry-run. | Upstream |
| [JOps for Jenkins](https://github.com/PerrinYong/jops-for-jenkins) (maintainer's project) | Trace Jenkins queue items straight to their builds, slice failing stage logs and diff job XML without clicking through the UI. | Upstream |
| [just](https://github.com/casey/just) | Expose vetted project commands in a justfile so agents discover and run build, lint and test recipes instead of guessing flags. | Upstream |
| [kubeconform](https://github.com/yannh/kubeconform) | Validate Kubernetes YAML manifests offline before touching a cluster, catching schema and CRD mistakes with JSON diagnostics. | Upstream |
| [LogCLI (Loki)](https://github.com/grafana/loki) | When triaging backend errors in Grafana Loki, stream structured JSONL logs while silencing metadata noise with --quiet. | Upstream |
| [OpenTofu](https://github.com/opentofu/opentofu) | Before applying infrastructure changes, render OpenTofu plan artifacts with -json so agents verify exact diffs first. | Upstream |
| [otel-cli](https://github.com/equinix-labs/otel-cli) | Emit OpenTelemetry spans and events from CI jobs or shell scripts to verify trace propagation without writing app code. | Upstream |
| [promtool](https://github.com/prometheus/prometheus) | Validate Prometheus alert rules and scrape configs offline before deploying monitoring changes, catching syntax errors fast. | Upstream |
| [Railway CLI](https://github.com/railwayapp/cli) | Inspect linked Railway services as JSON and pull build or runtime logs when diagnosing failing cloud deploys. | Upstream |
| [Revyl CLI](https://github.com/RevylAI/revyl-cli) | When local machines lack simulators, boot cloud iOS or Android devices from the terminal to test mobile changes. | Upstream |
| [Stern](https://github.com/stern/stern) | Debug microservices in Kubernetes by tailing logs across matching pods and containers using labels, regex or time windows. | Link |
| [uv](https://github.com/astral-sh/uv) | Run Python scripts, linters and temporary CLI tools in isolated environments via uv run and uvx without polluting global state. | Upstream |
| [Vercel CLI](https://github.com/vercel/vercel) | Spin up preview deployments for a branch and capture the preview URL so automated E2E checks test real builds. | Upstream |
| [XcodeGen](https://github.com/yonaskolb/XcodeGen) | Regenerate fragile .xcodeproj bundles from a readable YAML spec so agents never hand-edit XML project files. | Upstream |
| [Zipline CLI](https://zipline.fast/docs/for-agents) | When GitHub Actions jobs fail on Zipline runners, locate failing steps, filter logs and wait for reruns from the CLI. | Upstream |

<details>
<summary>Show 15 command examples</summary>

| Tool | Example |
| :--- | :--- |
| flyctl | `fly status` |
| Helm | `helm list --output json` |
| JOps for Jenkins | `jops run find --param BRANCH=main --param VERSION=1.2.0 team/app` |
| just | `just --dump --dump-format json` |
| kubeconform | `kubeconform -output json -summary deploy.yaml` |
| LogCLI (Loki) | `logcli query --output=jsonl --quiet '{service_name="website"}'` |
| OpenTofu | `tofu show -json plan.out` |
| otel-cli | `otel-cli span --service ci --name build --start 1 --end 2` |
| promtool | `promtool check rules alerts.yml` |
| Railway CLI | `railway status --json` |
| Revyl CLI | `revyl auth status --json` |
| uv | `uv run --no-project python -c "print('ok')"` |
| Vercel CLI | `vercel upgrade --dry-run --json` |
| XcodeGen | `xcodegen generate --spec project.yml` |
| Zipline CLI | `zipline runs --failed` |

</details>

[↑ Find a tool](#find-a-tool)

## Databases, Office Docs, Workspace & Structured Data

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Atlas](https://github.com/ariga/atlas) | Preview database schema diffs and lint risky SQL migrations before an agent applies changes to a real database. | Upstream |
| [DuckDB CLI](https://github.com/duckdb/duckdb) | Aggregate or filter large CSV, JSON and Parquet files locally with SQL so raw tables never flood agent context. | Upstream |
| [Google Workspace CLI](https://github.com/googleworkspace/cli) | Read Drive files, Gmail threads and Sheets from the terminal via community gws, previewing supported writes safely. | Upstream |
| [gron](https://github.com/tomnomnom/gron) | Flatten deeply nested JSON into grep-friendly path assignments when jq filters get messy, then rebuild JSON with --ungron. | Upstream |
| [jq](https://github.com/jqlang/jq) | Trim huge JSON responses down to the few fields an agent actually needs so raw API payloads never drown the context window. | Upstream |
| [Leviathan](https://github.com/elstongun/leviathan) | Search large JSONL, CSV or SQLite exports locally and return only ranked matching snippets with source citations. | Upstream |
| [Miller (mlr)](https://github.com/johnkerl/miller) | Filter, join, reshape and convert streaming CSV, TSV, JSON and JSONL records in one pass without loading tables into context. | Upstream |
| [Neon CLI](https://github.com/neondatabase/neonctl) | Create isolated Postgres branches for risky schema tests or agent experiments and inspect metadata as JSON. | Upstream |
| [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) | Read and patch Word, Excel and PowerPoint files in automated workflows without opening heavy desktop Office apps. | Upstream |
| [Pandoc](https://github.com/jgm/pandoc) | Convert DOCX, HTML, LaTeX and EPUB files into clean Markdown or JSON AST so agents read documents without binary parsers. | Upstream |
| [qsv](https://github.com/dathere/qsv) | Profile messy CSV and TSV files for nulls, schemas, outliers and SQL slices before pulling rows into context. | Upstream |
| [sqlite-utils](https://github.com/simonw/sqlite-utils) | Query, inspect schemas and load CSV/JSON into local SQLite databases in one command with compact JSON output. | Upstream |
| [Supabase CLI](https://github.com/supabase/cli) | Test migrations safely against a local Postgres stack, diff schemas and regenerate TypeScript types after edits. | Upstream |
| [yq](https://github.com/mikefarah/yq) | Read and patch YAML, TOML, XML and JSON config files surgically with jq-style expressions instead of brittle string edits. | Upstream |

<details>
<summary>Show 14 command examples</summary>

| Tool | Example |
| :--- | :--- |
| Atlas | `atlas schema inspect -u "postgres://localhost:5432/mydb"` |
| DuckDB CLI | `duckdb -json -c "SELECT * FROM 'data.parquet' LIMIT 10"` |
| Google Workspace CLI | `gws drive files list --params '{"pageSize": 5}'` |
| gron | `gron data.json \| grep tested` |
| jq | `jq -c '[.categories[].items[] \| {name,language}] \| .[:5]' data/catalog.json` |
| Leviathan | `leviathan index tickets.jsonl && leviathan search "sso login loop"` |
| Miller (mlr) | `mlr --icsv --ojson filter '$stars > 40000' tools.csv` |
| Neon CLI | `neonctl projects list --api-key <neon_api_key>` |
| OfficeCLI | `officecli get deck.pptx '/slide[1]/shape[1]' --json` |
| Pandoc | `pandoc report.docx -t gfm` |
| qsv | `qsv stats --help --format json` |
| sqlite-utils | `sqlite-utils tables dogs.db --counts` |
| Supabase CLI | `supabase db diff` |
| yq | `yq '.a.b[0].c' file.yaml` |

</details>

[↑ Find a tool](#find-a-tool)

## Headless 3D, Typesetting, Diagrams & Visual Audit Engines

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Baku](https://github.com/anomalyco/baku) | Iterate on 3D scenes safely in a persistent headless Blender worker, rolling back snapshots when an edit misses. | Link |
| [Bonedry](https://github.com/wrong-nebula/bonedry) | Automate skeletal rigging, inverse kinematics and procedural animation from headless scripts without a 3D GUI. | Upstream |
| [D2](https://github.com/d2lang/d2) | Validate architecture diagrams stored as text and compile them cleanly to SVG, PNG or PDF inside CI or docs pipelines. | Upstream |
| [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) | Render standalone Mermaid files or diagrams embedded in Markdown into SVG, PNG or PDF without opening a browser UI. | Upstream |
| [Multiplane](https://github.com/LBEILC/Multiplane) | Turn HTML animations into video locally while monitoring deterministic JSON progress events from a script. | Upstream |
| [OrkasVideoStudio](https://github.com/Orkas-AI/Orkas-VideoStudio) | Automate clipping, stitching, captioning and MP4 export from scripts with structured JSON results on stdout. | Upstream |
| [Sculta](https://github.com/wrong-nebula/sculta) | Generate parametric 3D geometry from code, validate meshes and export GLB or STEP assets without a CAD GUI. | Upstream |
| [TabRetake](https://github.com/gnawbit/tabretake) | Validate scripted browser walkthroughs as JSON and replay steps headlessly before rendering polished GIF or MP4 demos. | Upstream |
| [Typst](https://github.com/typst/typst) | Generate crisp PDFs from clean markup fast, returning exact source-line compiler errors when formatting breaks. | Upstream |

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
| [actionlint](https://github.com/rhysd/actionlint) | Catch broken GitHub Actions expressions, runner labels and invalid action inputs locally before wasting a push-and-wait loop. | Upstream |
| [Biome](https://github.com/biomejs/biome) | Replace separate JS/TS/CSS formatter and linter stacks with one fast check emitting structured JSON diagnostics. | Upstream |
| [Fallow](https://github.com/fallow-rs/fallow) | Spot unused exports, orphaned files and dead code in JS/TS repos before refactoring or shipping bloated bundles. | Upstream |
| [fast-anything](https://github.com/EL4CTEO/fast-anything) | Verify a performance optimization idea by profiling baseline speed and testing candidate changes in an isolated copy. | Upstream |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Block accidental API keys and tokens in working trees or Git history with machine-readable JSON or SARIF findings. | Upstream |
| [hadolint](https://github.com/hadolint/hadolint) | Catch unpinned base tags, unsafe RUN steps and inline bash bugs in Dockerfiles before slow image builds, with JSON output. | Upstream |
| [Hurl](https://github.com/Orange-OpenSource/hurl) | Keep API smoke tests as plain-text request and assertion files an agent can run, read and edit with clear exit codes. | Upstream |
| [hyperfine](https://github.com/sharkdp/hyperfine) | Prove whether a refactor actually got faster across warmed-up runs, and export structured timing stats to JSON. | Upstream |
| [jscpd](https://github.com/kucherenko/jscpd) | Find copy-pasted code blocks before refactoring or PR review, exporting duplicate locations as JSON or SARIF. | Upstream |
| [Maestro](https://github.com/mobile-dev-inc/Maestro) | When testing mobile or web user flows end to end, describe steps in readable YAML without brittle element selectors. | Link |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | Catch prompt and agent regressions automatically in CI by scoring outputs against repeatable test cases. | Upstream |
| [Pyright](https://github.com/microsoft/pyright) | Catch Python type mismatches that linters like Ruff miss, emitting compact --outputjson diagnostics with exact line spans. | Upstream |
| [Ruff](https://github.com/astral-sh/ruff) | Catch Python lint errors in milliseconds with JSON diagnostics, preview fixes with --diff, and project only needed fields. | [Fixture](benchmarks/RESULTS.md) |
| [Semgrep](https://github.com/semgrep/semgrep) | Enforce custom security and code-quality patterns across languages, exporting actionable JSON or SARIF findings. | Upstream |
| [ShellCheck](https://github.com/koalaman/shellcheck) | Catch subtle quoting, globbing and word-splitting bugs in shell scripts before CI runs, with JSON or gcc diagnostics. | Upstream |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) | Audit third-party SKILL.md packages for prompt injection or data leaks before trusting them in an agent workflow. | Upstream |
| [SQLFluff](https://github.com/sqlfluff/sqlfluff) | Lint and auto-format SQL across dialects like Postgres, BigQuery and Snowflake, reporting rule violations as JSON. | Upstream |
| [syft](https://github.com/anchore/syft) | Generate CycloneDX or SPDX JSON software bills of materials from repos or containers before compliance reviews or vuln scans. | Upstream |
| [tflint](https://github.com/terraform-linters/tflint) | Catch invalid Terraform instance types, unused variables and deprecated syntax early with structured JSON diagnostics. | Upstream |
| [Trivy](https://github.com/aquasecurity/trivy) | Catch dependency CVEs, secrets and container misconfigurations in one scan with structured JSON or SARIF output. | Upstream |
| [zizmor](https://github.com/zizmorcore/zizmor) | Audit GitHub Actions workflows for security risks like pull_request_target injection or excessive permissions with JSON findings. | Upstream |

<details>
<summary>Show 20 command examples</summary>

| Tool | Example |
| :--- | :--- |
| actionlint | `actionlint -format '{{json .}}'` |
| Biome | `npx @biomejs/biome ci` |
| Fallow | `npx fallow fix --dry-run` |
| fast-anything | `fast-anything doctor` |
| Gitleaks | `gitleaks dir ~/leaky-repo/ --report-path report.json --report-format json` |
| hadolint | `hadolint -f json Dockerfile` |
| Hurl | `hurl --test integration/*.hurl` |
| hyperfine | `hyperfine --runs 5 'sleep 0.3'` |
| jscpd | `jscpd --reporters ai /path/to/source` |
| Promptfoo | `promptfoo eval` |
| Pyright | `pyright --outputjson src/` |
| Ruff | `ruff check --output-format json .` |
| Semgrep | `semgrep -e '$X == $X' --lang=py path/to/src` |
| ShellCheck | `shellcheck myscripts/*.sh` |
| SkillSpector | `skillspector scan /scan --no-llm` |
| SQLFluff | `sqlfluff lint --dialect postgres --format json query.sql` |
| syft | `syft dir:. -o cyclonedx-json -q` |
| tflint | `tflint --format json` |
| Trivy | `trivy fs --scanners vuln,secret,misconfig myproject/` |
| zizmor | `zizmor --offline --format json .github/workflows/` |

</details>

[↑ Find a tool](#find-a-tool)

## Specifications & Agent-First CLI Design Guides

| Project | What it does | Evidence |
| :--- | :--- | :--- |
| [Agent Skills Specification (SKILL.md)](https://agentskills.io/home) | Package reusable agent instructions, metadata and helper scripts once so workflows load progressively across tools. | Link |
| [AGENTS.md Specification](https://github.com/agentsmd/agents.md) | Give coding agents one predictable place in a repo to read build, test and style rules before touching code. | Link |
| [Command Line Interface Guidelines (clig.dev)](https://github.com/cli-guidelines/cli-guidelines) | Use practical design patterns for predictable exit codes, help text and stdout behavior when building new CLIs. | Link |
| [llms.txt Specification](https://github.com/AnswerDotAI/llms-txt) | Publish a compact Markdown index of your docs so agents find the right pages in one fetch instead of crawling HTML. | Link |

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

[Nominate a CLI](https://github.com/PerrinYong/awesome-cli-for-agents/issues/new?template=submit-cli.yml) or [review a requested tool](https://github.com/PerrinYong/awesome-cli-for-agents/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22). See the [inclusion criteria](CONTRIBUTING.md) and [scoring rubric](RUBRIC.md) for scope, hands-on evaluations and disclosures.

[Atom feed](https://perrinyong.github.io/awesome-cli-for-agents/feed.xml) · [CC0 1.0](LICENSE) · [Perrin Yong](https://perrinyong.com/en/) and contributors
