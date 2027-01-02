<p align="center">
  <br>
  <img width="80" src="https://cdn.rawgit.com/sindresorhus/awesome/d7305f38d29fed78fa85652e3a63e154dd8e8829/media/badge.svg" alt="Awesome">
  <br>
</p>

<h1 align="center">Awesome Codex & ChatGPT Plugins</h1>

<p align="center">A curated list of awesome plugins, skills, and resources for OpenAI Codex and ChatGPT.</p>

<p align="center">
  <a href="https://hol.org/registry/plugins">
<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/9e063332-fd6c-4196-a8cb-e6880f8c06d1" />

  </a>
</p>

<p align="center">
  <a href="#contributing"><img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg" alt="PRs Welcome"></a>
  <a href="https://opensource.org/licenses/Apache-2.0"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"></a>
  <a href="https://hol.org/registry/plugins"><img src="https://img.shields.io/badge/Browse-Registry-green" alt="Browse Registry"></a>
  <a href="https://github.com/sponsors/hashgraph-online"><img src="https://img.shields.io/badge/Sponsor%20HOL-GitHub%20Sponsors-ea4aaa" alt="Sponsor HOL on GitHub"></a>
</p>

<p align="center">
  OpenAI <a href="https://openai.com/academy/codex-plugins-and-skills/">documents plugins and skills for Codex</a>, packaging skills, MCP servers, and app integrations into shareable, installable bundles across the Codex app, CLI, and IDE extensions.
</p>

<p align="center">
  Codex is now available inside the ChatGPT desktop app, while remaining a distinct coding workspace. OpenAI plugins can support workflows in ChatGPT, Codex, or both; this repository remains a Codex-compatible marketplace.
</p>

<br>

<div align="center">

<!-- hol-sponsors:start -->
### Sponsors

#### Platinum sponsors

<p align="center">
<a href="https://ansinfo.ai/"><img src="assets/ans-sponsor-platinum.svg" alt="ANS" width="240" height="96" /></a>&nbsp;&nbsp;&nbsp;<a href="https://www.godaddy.com/"><img src="assets/godaddy-sponsor-platinum.svg" alt="GoDaddy" width="240" height="96" /></a>
</p>

#### Gold sponsors

<p align="center">
<a href="https://seltz.ai/?utm_source=hol-newsletter&amp;utm_medium=newsletter&amp;utm_campaign=the-stack-2026-11-09&amp;utm_content=banner"><img src="assets/seltz-sponsor-gold.svg" alt="Seltz" width="240" height="72" /></a>
</p>

#### Bronze sponsors

<p align="center">
<a href="https://synthetic.new/?referral=FTVR2kb0"><img src="assets/synthetic-sponsor-bronze.png" alt="Synthetic" width="120" height="48" /></a>
</p>
<!-- hol-sponsors:end -->

<p align="center">
<a href="https://hol.org/ans/kickoff?from=awesome-codex-plugins&amp;at=readme"><img src="assets/ans-community-kickoff.png" alt="ANS Community Kickoff, a free online event on January 13, 2027, 12–2 PM ET. RSVP on Luma." width="720"></a><br>
<sub>Hosted by the Agent Name Service (ANS) Technical Steering Committee and HOL.</sub>
</p>

<sub>Thank you to our sponsors for supporting this list. Some sponsor links are referral links.<br>Sponsorship does not change any plugin's trust score or ranking.</sub>

<a href="https://hol.org/advertise"><img src="https://img.shields.io/badge/Become_a_sponsor-hol.org%2Fadvertise-1e3970?style=flat" alt="Become a sponsor" height="22"></a>

</div>

## Contents

- [Start Here](#start-here)
- [Official Plugins](#official-plugins)
- [Community Plugins](#community-plugins)
- [Plugin Development](#plugin-development)
- [Guides & Articles](#guides--articles)
- [Related Projects](#related-projects)
- [Claim Your Plugin](#claim-your-plugin)
- [Plugin Trust Scores](#plugin-trust-scores)
- [Plugin Quality](#plugin-quality)
- [Contributing](#contributing)
---

## Start Here

New plugin workflow:

1. Create with `$plugin-creator`
2. **Validate with [`plugin-scanner`](https://github.com/hashgraph-online/hol-guard)**. The catalog-owned centralized scan must report a normalized score ≥ 75/100 before merge.
3. **Optionally gate your source repo with the [HOL scanner GitHub Action](https://github.com/hashgraph-online/ai-plugin-scanner-action)**. Catalog admission uses the centralized scan; source-repo scanner CI is recommended but not required.
4. Ship or submit with confidence

### Quick preflight

```bash
pipx run plugin-scanner lint .
pipx run plugin-scanner verify .
```

### Scanner Requirements (Mandatory for This List)

All plugins submitted to **Awesome Codex Plugins** must pass the HOL AI Plugin Scanner:

| Requirement  | Threshold                                      |
| ------------ | ---------------------------------------------- |
| **Centralized score** | ≥ 75 / 100 (normalized) |
| **Source CI** | Optional; recommended for pre-submission feedback |
| **Action status** | Advisory when the numeric centralized score is available |

See the full guide: [`SCANNER_GUIDE.md`](./SCANNER_GUIDE.md)  
See contributing requirements: [`CONTRIBUTING.md`](./CONTRIBUTING.md)

This repo publishes a Codex repo marketplace at `.agents/plugins/marketplace.json`. The marketplace points at mirrored installable plugin bundles under `./plugins/`, so a clone of this repo can act as a curated plugin source in Codex.

### Use this marketplace in Codex

Install plugins directly from this curated list by pointing Codex at the repo marketplace:

**CLI:**

```bash
# Add this repo as a marketplace source (one-time setup)
codex plugin marketplace add \
  'https://github.com/hashgraph-online/awesome-codex-plugins.git' \
  --ref 'main' \
  --sparse '.agents/plugins' \
  --sparse 'plugins'

# Then browse and install (the marketplace name is derived from the repo name)
codex plugin list --source awesome-codex-plugins
codex plugin install <plugin-name> --source awesome-codex-plugins
```

Do not use the raw `marketplace.json` URL with `codex plugin marketplace add`.
The Codex marketplace command clones a Git repository, so a raw GitHub file URL is
treated like a repo URL and fails with `remote: 404: Not Found`.

**Desktop App / IDE Extension:**

1. Open Codex settings → Plugins → Next to search plugins input click on menu and select → `+Add More...`
   <img width="1462" height="466" alt="image" src="https://github.com/user-attachments/assets/ae15f505-58a8-4199-bb7b-56a07b670b10" />

2. Add this URL:

   ```
   https://github.com/hashgraph-online/awesome-codex-plugins.git
   ```

   <img width="1974" height="1064" alt="image" src="https://github.com/user-attachments/assets/ffbae59f-41ae-4ee3-9d52-864273ecdcb3" />

3. The curated plugin list appears as an available marketplace source.

Each plugin entry includes a `source.path` pointing at a mirrored bundle under `./plugins/` in this repo, so installations are fast and reproducible without hitting upstream repos at install time.

## Official Plugins

<details>
<summary>Curated by OpenAI — available in the built-in Codex Plugin Directory</summary>

- Box - Access and manage files.
- Cloudflare - Manage Workers, Pages, DNS, and infrastructure.
- Figma - Inspect designs, extract specs, and document components.
- GitHub - Review changes, manage issues, and interact with repositories.
- Gmail - Read, search, and compose emails.
- Google Drive - Edit and manage files in Google Drive.
- Hugging Face - Browse models, datasets, and spaces.
- Linear - Create and manage issues, projects, and workflows.
- Notion - Create and edit pages, databases, and content.
- Sentry - Monitor errors, triage issues, and track performance.
- Slack - Send messages, search channels, manage conversations.
- Vercel - Deploy, preview, and manage Vercel projects.

</details>

## Community Plugins

Third-party plugins built by the community. [PRs welcome](#contributing)!

### Development & Workflow


<!-- pinned -->

- [A Team](https://github.com/RBraga01/a-team) - A complete engineering team in one folder with 26 specialist agents, 20 workflow skills, an orchestrator, and quality gates; integration and hook support vary by coding platform.
- [abliterate](https://github.com/andreaborio/abliterate) - Security review of source changes before a push or pull request, with attack-surface, sink and dependency-reachability evidence and SARIF output.
- [Actera](https://github.com/Actera-AI/actera-codex) - Checks each Codex tool call against Actera workspace policies before it runs, holds calls that need a reviewer's approval, and records every decision and outcome.
- [Aegis](https://github.com/GanyuanRan/Aegis) - An agentic skills framework & software development methodology that works: planning, TDD, debugging, and collaboration workflows.
- [Agency Continuity Audit](https://github.com/revertcreations/agency-continuity-audit) - Read-only audit that distinguishes durable agent goals, state, corrections, restart evidence, authority boundaries, scheduler claims, and commercial proof from self-reported health.
- [Agent Deck](https://github.com/not-so-fat/agent-deck) - One MCP for context management: bind self-improving playbooks, MCP tools, and API keys to the session.
- [Agent Guard](https://github.com/JeongJaeSoon/agent-guard) - Local-by-default, no-telemetry hooks block or mask secret leaks in Claude Code and Codex, with opt-in PII filtering and Git/CI backstops.
- [Agent Harness Skills](https://github.com/yfge/agent-harness-skills) - Designs agent-ready repository harnesses with entrypoints, validation surfaces, runtime evidence, delivery records, and atomic commit guidance.
- [Agent Primitives (ap)](https://github.com/xgbtxy/ap) - Zero-dependency pure-Rust CLI, 39-tool MCP server (`--profile full|core|scoped|audit|deferred`) and Codex plugin with 10-language Tree-sitter AST read/edit, PQC CBOM & EU CRA scanning, SQLite co-read recall, FTS5 log compression, local `ap usage` cache analytics, and headless CDP verification.
- [Agent Retro](https://github.com/summationai/agent-retro) - Weekly retro of how you use Codex and Claude Code: 12 animated slides of usage stats with four evidence-backed coaching tips, built locally from your own logs.
- [Agent Roundtable](https://github.com/amirrezaardebili/agent-roundtable) - Multidisciplinary decision reviews with 198 role profiles, 18 skills, bounded participation, local visual reports and optional multi-model API panels.
- [Agent Session Lineage](https://github.com/TardisBooo/agent-session-lineage) - View indexed Codex and Claude Code sessions and recorded handoff links on Windows using a local Möbius vault.
- [Agent Skills](https://github.com/khasky/agent-skills) - 50 Agent Skills for code review, read-only security and performance audits, test writing, debugging and git history work, each ending with the check that proves its claim.
- [Agent Workflow System](https://github.com/1139030773-cmd/agent-workflow-system) - 一套中文AI工作流系统：7个协作技能 + 行为规范宪法 + 会话恢复机制，模糊目标→可执行任务，全生命周期引导。Codex & Claude Code 双平台，新手友好。
- [AgentAvow Trust](https://github.com/AgentAvow/agentavow-codex-plugin) - Checks your MCP servers at session start and stops a `codex mcp add` or package install that reads Do not connect, with the reason, a signed trust score and an adoption score.
- [AgentGraph](https://github.com/makerY666/AgentGraph) - Flag repository activity newer than the last task update and trace blocked deliverables to their dependencies in a local Codex panel.
- [Agentic Readiness Assessment](https://github.com/exadel-inc/agentic-readiness-assessment) - Assess repository readiness for AI coding agents with an evidence-based scorecard and prioritized fixes.
- [Agentiqa](https://github.com/Agentiqa/agentiqa-plugin) - Codex plugin for AI agent testing, for safety and quality: check what an agent you built changed in the files and folders you name, and test your web app like a real user; free with Community Edition (20 runs a month).
- [Agentizer](https://github.com/Humiris/wwa-transform) - Turn any website into an AI-powered agentfront with split-pane
- [AgentOps](https://github.com/boshu2/agentops) - DevOps layer for coding agents with flow, feedback, and memory that compounds between sessions.
- [AgentPack](https://github.com/vishal2612200/agentpack) - Ranks repo context for Codex with likely files, skill recommendations, agent rules, commands, warnings, and compact task-focused packs before editing.
- [AgentPlan](https://github.com/bgokden/agentplan) - Local MCP server that keeps an agent's plan as a graph of tasks across sessions, with a dashboard to follow it and approve steps.
- [Agentry Observability](https://github.com/fr33dr4g0n/agentry-public) - Agent-native product analytics, error logging, and deploy attribution for coding agents through one HTTP API.
- [AgiFlow](https://github.com/AgiFlow/ai-plugin) - Project management workflows for AI coding agents with planning, grooming, task execution, review, and AgiFlow MCP integration.
- [agy-harnessless](https://github.com/CLYEH/agy-harnessless) - Zero-dependency Codex plugin and bridge invoking the official local Antigravity CLI (`agy`) for hardened read-only code reviews, adversarial critique, multimodal audio/video/OCR/image-gen offload (`$agy-media`), and cross-workspace session search and resume.
- [AI Coding Daily Report](https://github.com/TardisBooo/ai-coding-daily-report) - Generates a Markdown work report from local AI coding sessions with your chosen writer CLI.
- [AI-Native SDLC Loop](https://github.com/ghiaog123/ai-native-sdlc) - Six-stage SDLC in committed Markdown where hooks enforce the loop at the tool-call level: an artifact gate refuses source writes no approved plan covers and keeps a change declared low-risk away from sensitive paths, with 8 skills and 2 read-only subagents.
- [AIAPIPK Check](https://github.com/yiios/llm-api-purity-check) - Three-tier LLM API relay audit plugin with a local zero-upload CLI for prompt injection, model substitution, silent downgrade, and fake Prompt Caching detection, plus zero-key 412+ provider benchmark lookup.
- [AIBoarding](https://github.com/gustavo-meilus/aiboarding) - Generate, maintain, compress, and audit standard AI-agent onboarding files with AGENTS.md, CLAUDE.md, drift tracking, and lifecycle hooks.
- [Alcove](https://github.com/epicsagas/alcove) - Local-first MCP server for private project docs with hybrid BM25+vector search, tree-sitter code indexing, and automated linting for team-wide documentation standards.
- [Anchor](https://github.com/biefan/anchor) - Engineering discipline pack for Claude Code & Codex CLI with task-scope locking, anti-drift braking, condition-based codex review, project-CLAUDE.md pitfall writeback, and PreToolUse hooks that block irreversible bash patterns.
- [Andon](https://github.com/PrimeFoldTools/Andon) - Stop hooks that stop a coding agent from claiming "done" without proof, using a same-session verification log, warn or block mode, and a public defect ledger.
- [Antigravity Workspace Template](https://github.com/study8677/antigravity-workspace-template) - Multi-agent codebase knowledge graph generator with context-aware planning and automatic scope management — turns codebases into coherent agent workspaces.
- [aops](https://github.com/kapilnchauhan77/aops) - Route tasks across Codex and Claude Code accounts and share progress notes between sessions with the same task key.
- [Archcore](https://github.com/archcore-ai/archcore) - Spec-driven development and context engineering for Claude Code, Cursor, Codex, and GitHub Copilot — backed by project context in Git.
- [ArmorCodex](https://github.com/armoriq/armorCodex) - Intent-based security for Codex with MCP plan registration, policy gating, CSRG cryptographic proofs, and audit logging on `bash` and `apply_patch`.
- [AsItIs](https://github.com/Katta041/asitis-agent-tools) - Read-only linter for AGENTS.md, CLAUDE.md and SKILL.md that shows what Codex loads at launch, what gets cut at the 32 KiB limit, and instructions hidden in comments or invisible characters.
- [Ask Once](https://github.com/Moaz-Khur/ask-once) - Rewrites a vague request, rough project goal or vague bug report into one clear, token-saving prompt, asking at most two questions.
- [assay](https://github.com/awss1i/assay) - Opens a web page you changed, drives every control on it, and reports what it did and what happened in one line, clean or broken.
- [Astra Video Guard](https://github.com/rhinorescuejason-cpu/astra-video-guard) - Zero-dependency local MIT FFmpeg MCP server and CLI (6 tools) that keeps long recordings under the 272K token pricing cliff and 512MB upload cap via chunked 720p proxies, lossless master cutting (-n), A/V sync drift audits, and -14 LUFS QC.
- [AtomLane](https://github.com/cloudguo123/atomlane) - Parallelizes only work proven safe by compiling resource-aware atomic plans for builds, tests, Make/Compose workflows, and long-running jobs with live progress and measured savings.
- [Attachment Memory](https://github.com/hulagerushikesh/attachment-memory) - Keeps a short local note for every screenshot, file and link shared in a chat, so new Codex and Claude Code chats still know what it showed and what was decided.
- [AU Compliance Kit](https://github.com/jeremy665/au-compliance-mcp) - MIT Australian Privacy Act APP 1.7-1.9 ADM, ATO Mod-89 ABN & 10% GST, and 8-state call-recording compliance skill paired with a free zero-auth Streamable HTTP MCP server (`https://theaiconsultancy.com.au/api/mcp`).
- [Auto Pilot](https://github.com/minsu0707/auto-pilot) - Intake-first Codex plugin that turns a short project request into a structured, resumable execution workflow with one-question-at-a-time intake, project contract files, blocker triage, and resume support.
- [AW-1 Circuit Breaker](https://github.com/MvikManners/aw1-circuit-breaker) - Application-layer AST and argument policy gate for agent tool calls that checks configured rules before Python execution; complements, but does not replace, operating-system sandbox isolation.
- [Awesome CLI for Agents](https://github.com/PerrinYong/awesome-cli-for-agents) - Curated catalog (`llms.txt`, searchable web directory) and read-only `cli-for-agents` skill routing 94 verified `--json`, non-interactive, token-lean CLI tools and headless micro-engines across nine software engineering workflows.
- [AxiVault Security & DeFi MCP](https://github.com/95xp4qk8y5-code/axivault-mcp-toolkit) - Zero-dependency EVM and EIP-7702 bytecode disassembler, offline MCP tool-poisoning scanner, keyless OSV+EPSS vulnerability gate, and 15 x402 DeFi intelligence feeds.
- [BABOK Analyst](https://github.com/GSkuza/BABOK_ANALYST) - BABOK v3 business analysis agent with 16 MCP tools, a 9-stage pipeline, and human-in-the-loop approval gates.
- [banner-loop](https://github.com/opskill/banner-loop) - Renders seamless 32:9 hero-banner loop videos from Blender scenes with a dark calm centre for an HTML headline, then checks the loop seam and brightness before delivery.
- [Bazzly](https://github.com/tmakersas/bazzly-plugin) - Find the Reddit threads where people ask for a product like yours, draft replies in your brand voice and follow leads through Bazzly's hosted MCP server.
- [BGS Modding Superpowers](https://github.com/BB-84C/bgs-modding-superpowers) - Agentic Bethesda Game Studio modpack curation toolkit with MCP-driven xEdit conflict audit, MO2 control plane, BA2/BSA and Papyrus tooling, and skills for setup, dev-log, and release-changelog workflows.
- [Bindry](https://github.com/bindryai/Plugins/tree/codex-distribution) - Compiles public or workspace Binders into version-pinned agent skills, checks instruction drift, and supports optional MCP-based live mode.
- [BlenderAPI](https://github.com/BlenderAPI/blenderapi-mcp) - Remote GPU rendering for Blender Cycles over Streamable HTTP MCP with scene preflight, per-frame quotes, spend caps, and SHA-256 verified outputs.
- [Boss](https://github.com/echoVic/boss-skill) - BMAD pipeline plugin that orchestrates a full requirements-to-deploy workflow across nine specialist agents with an auditable runtime DAG and quality gates, for Claude Code, Codex, OpenClaw, and Antigravity.
- [brief2mp4](https://github.com/qualixar/brief2mp4) - Turns a written video brief into a finished MP4 motion graphic with HyperFrames, Three.js or Blender, then measures the file and checks real frames against every line of the brief before delivering it with a report.
- [Bring Your AI Migration Auditor](https://github.com/unitedideas/bringyour-mcp) - Read-only audit of AGENTS.md/CLAUDE.md scope, hooks, MCP config, skills, secret references, and validation notes before Codex edits migrated projects.
- [Brooks Lint](https://github.com/hyhmrright/brooks-lint) - AI code reviews grounded in six classic engineering books — decay risk diagnostics with book citations, severity labels, and four analysis modes (PR review, architecture audit, tech debt, test quality).
- [Bulkhead](https://github.com/dooly6276/claude-bulkhead) - Guards for machines that run many Codex and other agent sessions at once: a PreToolUse hook on Bash blocks name-based process kills, port collisions, destructive git commands on another session's worktree, whole-disk scans and long foreground sleeps, and holds heavy commands back when RAM runs low.
- [cachescope](https://github.com/TranHoaiPhu/cachescope) - Offline prompt cache analyzer, root-cause waste debugger (`ttl_expired`, `prefix_mutation`, `uncached_tail`, `model_switch`), and 5m vs 1h TTL break-even simulator for Claude Code, Pi, and Codex CLI transcripts.
- [Caprock Skills](https://github.com/dspv/skills) - Ten skills for sessions with coding agents: check a plan before editing, review a diff, stop a repeating step, set up git worktrees, and hand off to the next session.
- [Casefile](https://github.com/x4cc3/casefile) - Persistent security case tracking for bug bounties, CTFs, and security audits.
- [ccx](https://github.com/AaronWong1999/ccx) - Syncs task context between Claude Code, Codex and Antigravity, so a Claude Code session or an Antigravity conversation can be imported into a Codex thread, kept in sync, or handed over.
- [Changelog Forge](./plugins/mturac/changelog-forge) - Conventional commits → CHANGELOG section + semver bump.
- [ChatGPT Agent](https://github.com/TohmaN233/chatgpt-review-agent-skill) - Use ChatGPT as a reviewer, advisor, editor, or implementer in Codex, with ZIP packets by default and an opt-in MCP bridge.
- [chill](https://github.com/yerass11/chill) - Queues heavy iOS and Android builds (xcodebuild, Gradle) from parallel agents so the machine doesn't overheat, and keeps two agents off the same simulator or emulator.
- [Chunsik's Garage](https://github.com/yeunlee1/chunsik-garage/tree/main) - AQ checkup that reads your local Claude Code, Codex, and Gemini CLI records and settings, scores how you set up and use them, and turns off unused Claude Code and Codex skills and MCP servers with your approval and undo.
- [Clamshell](https://github.com/matyasrathonyi/clamshell-for-mac) - Lets Codex check status, arm Clamshell before closing the lid for long local runs, explain refusals, and disarm when finished to keep a MacBook awake with no external display, sudo or admin rights; requires Clamshell for Mac, a paid app with a free 7-day trial for Apple Silicon MacBooks on macOS 14 or later.
- [Claude Code Codex Plugin](https://github.com/davidq888/claude-code-codex-plugin) - Security-focused Codex plugin that connects to the local Claude Code CLI through MCP with login, status checks, safe-mode prompts, and no credential storage.
- [Claude Code for Codex](https://github.com/sendbird/cc-plugin-codex) - Reverse of OpenAI's official Claude-hosted plugin: use Claude Code from Codex for reviews, rescue tasks, tracked background jobs, and hook-powered review gates.
- [Claude Code Harness](https://github.com/dadwadw233/claude-code-harness) - Harness blueprint skill for turning vague agent ideas into concrete designs for request assembly, control loops, memory, permissions, recovery, and extension planes.
- [Claude Code Skills](https://github.com/alirezarezvani/claude-skills) - 223 production-ready skills, 23 agents, and 298 Python tools across 9 domains — engineering, marketing, product, compliance, and more.
- [Claude Octopus](https://github.com/nyldn/claude-octopus) - Multi-LLM orchestration dispatching to 8 providers (Codex, Gemini, Copilot, Qwen, Perplexity, OpenRouter, Ollama, OpenCode) with Double Diamond workflows, adversarial review, and safety gates.
- [Claudemon](https://github.com/OriginalName457/claudemon) - Turns your coding agents into pixel creatures you can watch work and collect, with a built-in Clawland .io brawler for breaks.
- [Clean Room](https://github.com/whit3rabbit/clean-room-skill) - Spec-first clean-room workflow for authorized source analysis, behavioral specs, role separation, and verification without replacement code.
- [Click](https://github.com/grapefruit0205/click) - Turn software intent into one approved contract, then let AI build and verify in one shot—with traceable evidence for each requirement.
- [Clockgrove Pendulum](https://github.com/clockgrove/pendulum) - Files a GitHub issue from a request, then has one agent build and test it and a second agent review the pull request, with your CI gating the merge.
- [CloneLab](https://github.com/HediBannour/clonelab) - Turns a HAR recording of a web app into an OpenAPI contract, a typed client, a mock server and contract tests, then runs and scores them on your computer.
- [Clueless](https://github.com/ADanMan/clueless) - Responsibility-flip mode for when the user cannot review the output: irreversible steps first, one verification step, every default named with its alternative, at most three questions only the user can answer.
- [cocomem](https://github.com/cocoindex-io/cocomem) - Full-text search over the local session logs of Claude Code, Codex, Gemini CLI, opencode and Cursor, through a CLI, an agent skill and a stdio MCP server.
- [Codebase Recon](https://github.com/yujiachen-y/codebase-recon-skill) - Analyze git history to understand a codebase before reading any code — auto-scales by repo size and cross-references hotspots with bug magnets to surface high-risk files, bus factor, and team momentum.
- [Codecall](https://github.com/GAURAV-1313/codecall) - Quizzes you on the code Codex just wrote, traces a request flow, or plants one bug for a debugging-round drill and restores it with Git.
- [CodeNib](https://github.com/sysevol-ai/CodeNib) - Source-linked code search and a compiler-indexed call graph for the checkout Codex opens, with a skill that reads a GitHub issue or pull request in one step.
- [CodeTruss](https://github.com/DeliriumPulse/codetruss-plugins) - Local-first acceptance gate that checks coding-agent scope, sensitive surfaces, deterministic analyzers, and repository verification from immutable Git snapshots, then writes signed receipts before the PR.
- [Codex Agenteam](https://github.com/yimwoo/codex-agenteam) - Specialist AI agents (researcher, PM, architect, developer, QA, reviewer) orchestrated as a configurable team pipeline.
- [Codex Agents Workflow](https://github.com/TohmaN233/codex-agents-workflow) - Build and run reusable agent workflows in a local Codex workbench with configurable Roles, Providers, and recoverable Runs.
- [Codex Auto Resume](https://github.com/songyb111-gachon/codex-auto-resume-windows) - Unofficial Windows app and Codex plugin that waits out Codex usage limits, rate limits and temporary failures, then continues the exact interrupted conversation by itself, with a Dashboard and a tray icon.
- [Codex Claude Orchestrator](https://github.com/coredo-eu/codex-claude-orchestrator) - Delegates one bounded local coding task from Codex to a persistent Claude Code worker, then returns the changes and evidence to Codex for verification, with one edit owner per worktree.
- [Codex Design](https://github.com/ummydev/codexdesign) - A visual design canvas for Codex: compare UI images and live HTML screens side by side in the in-app browser, then refine them on the canvas or in conversation.
- [Codex Full-Stack Workflow](https://github.com/kevin592/codex-full-stack-workflow) - Turns rough product requests into staged, reviewable full-stack delivery with persistent requirements, change control, visual evidence, and completion gates.
- [Codex How To](https://github.com/Phelan164/codex-howto) - Engineering-first Codex curriculum and plugin with 9 skills, measured token-efficiency experiments, bounded orchestration, testing, review, and living knowledge maintenance.
- [Codex Multi Auth](https://github.com/ndycode/codex-multi-auth) - Multi-account OAuth manager for the official Codex CLI with switching, health checks, and recovery tools.
- [Codex Process Jobs](https://github.com/joelfarthing/codex-process-jobs) - Run long local builds, tests, benchmarks, and inference jobs as durable detached processes with tracked status, bounded results, and completion delivery across Codex surfaces.
- [Codex Quota Optimizer](https://github.com/ctdaniel/codex-quota-optimizer) - Reduces avoidable Codex usage with task-aware model routing, focused context, minimal change surfaces, and layered verification.
- [Codex Quota Title](https://github.com/nokisenpai/CodexQuotaTitle) - Shows live Codex quota usage and reset time directly in the Codex Desktop window title on Windows.
- [Codex Reviewer](https://github.com/schuettc/codex-reviewer) - Second-pass review of Claude-driven plans and implementations.
- [Codex rg Guard](https://github.com/Rycen7822/codex-rg-guard) - Budgeted `rg`/`grep` replacement for Codex that narrows broad searches before they waste model context.
- [Codex Skin Pack Installer](https://github.com/ChannelerH/codex-skin-packs) - Codex plugin and Skill that stages verified desktop skin packs from GitHub releases, validates files, and keeps restore guidance visible.
- [Codex Tasklist](https://github.com/martinille/codex-tasklist) - A persistent per-session task list for Codex CLI with a live, scrollable panel across terminals through native integrations or a launcher with tmux fallback.
- [Codex TUI Proof](https://github.com/bnc4vk/codex-tui-proof) - Visually validate real local terminal UIs in Codex's in-app browser with screenshots and session evidence.
- [Codex Usage and Resets](https://github.com/joelfarthing/codex-usage-and-resets) - Turns Codex usage into planning facts with linear pace, projected exhaustion, banked-reset expirations, and conservative unexpected-reset detection.
- [Codex–Claude Council](https://github.com/hamza-aziz-ai/codex-claude-council) - ChatGPT (through the Codex CLI) and Claude (through Claude Code) answer independently, then reply to each other round after round until both agree on one answer, read-only and on your own subscriptions.
- [Commit Narrator](./plugins/mturac/commit-narrator) - Generate semantic commit message from staged diff, including the _why_.
- [ConfigSkiff MCP](https://github.com/GeoffreyKnobloch/configskiff-mcp) - Convert local Antigravity mcp_config.json remote MCP entries into scoped OpenAI Codex config.toml blocks offline with explicit tool allowlists and prompt-by-default approvals (zero runtime dependencies, MIT).
- [Context Attachment Manager](https://github.com/chipfighter/context-attachment-manager) - Keep image-heavy Codex and Claude Code chats small: earlier images go out as short placeholders instead of being sent again with every message, the model fetches the original back by its ID (also after compaction), and the prompt cache keeps working.
- [Context Guard](https://github.com/GreenLv/codex-context-guard) - Preserves authoritative requirements and verification evidence across long-running Codex tasks and context compaction.
- [Core Learning](https://github.com/everclear077/codex-learning-plugin) - Guided learning with Socratic practice, Feynman teach-back, spaced recall, evidence-based project assessment, and optional local Anki export.
- [CoreForge 10](https://github.com/HalMaor/coreforge10-openai) - Local 2-tool stdio MCP coprocessor (`cf10-agent`) and selective routing skill for on-device multi-core CPU SIMD and GPU batch extraction of PDFs, scanned OCR documents, Word and Excel files, multi-million-line JSONL/CSV logs, saved HTML pages, and spatial distance joins (MIT wrapper; separate CoreForge 10 v3.1.4 binary on macOS Apple Silicon and Linux x86_64).
- [DealPortrait Sales Skills](https://github.com/dealportrait/skills) - Four MIT Agent Skills (`b2b-sales-proposal`, `agency-retainer-pitch`, `audit-to-offer`, `saas-roi-business-case`) with progressive-disclosure commercial playbooks and optional live interactive Buyer Room publishing via DealPortrait MCP.
- [debt-ops](https://github.com/bcanfield/agentic-tech-debt) - Catches AI-introduced tech debt at write-time: hooks log every deferral to a registry in your repo and a review skill ranks paydown by file churn.
- [Decision Land](https://github.com/huytieu/decision-model-leaderboard) - Answers YOLO or NO YOLO on your branch diff with risk by area and likely bug types at file and line, and picks the benchmarked decision model for classify, route, gate and score jobs.
- [DeepSeek Mini-Router](https://github.com/hccccc01333/codex-deepseek-mini-router) - Task-aware spec/react/flash working-contract plugin that fixes DeepSeek weak default reasoning inside Codex, with a measured BigCodeBench harness included.
- [dejavu](https://github.com/WhiteBite/dejavu-gates) - Cross-session error gates that detect recurring tool-call failures and escalate remind to block, with one shared store across Codex, Claude Code, OpenCode, Gemini CLI, Cursor and more (MIT).
- [Delx Recovery](https://github.com/davidmosiah/delx-plugins) - Free recovery and continuity plugin for AI agents: resume prior sessions, capture state, process failures into a recovery plan, and remember across sessions through a hosted MCP server (works in Codex, Claude Code, Cursor, and VS Code).
- [Deps Doctor](./plugins/mturac/deps-doctor) - Multi-ecosystem dependency audit (npm, pip, cargo, go) in one report.
- [design-helper](https://github.com/Dessert99/design-helper) - Settles CSS values, layout, and motion by eye: draws candidates that differ in one property side by side in the browser, then applies the one you pick to your code.
- [Designer Skill](https://github.com/PyModel/designer-skill) - Plug-and-play MCP that gives your coding agent UI superpowers: design references, intent routing and a static anti-slop gate, no API key.
- [Dev Skills](https://github.com/Jason-chen-coder/dev-skills) - Team workflow skills for specs, plans, TDD, debugging, verification, review, branch finishing, and design context.
- [Development Skills](https://github.com/reidemeister94/development-skills) - Three-tier triage (PASS_THROUGH / LIGHT / FULL 4-phase) development workflow for Codex and Claude Code with language auto-detection (Python, Java, TypeScript, Swift, frontend) and a staff-reviewer subagent for fresh-eyes review on every change.
- [Devin Plugin CC](https://github.com/TheOnlyFusionCube/devin-plugin-cc) - Devin AI code reviews, delegated tasks, Fusion lead/sidekick workflows, and cloud handoffs to app.devin.ai for Codex, Claude Code, and other coding agents.
- [DevRecap](https://github.com/jquinteiroo/devrecap) - Reconstruct evidence-backed developer work from authorized Codex and Claude history plus read-only Git, then turn it into daily standups, weekly reviews, sprint recaps, and memory reports.
- [Docflow](https://github.com/MedAdemBHA/docflow) - Lightweight documentation memory for AI coding agents that scaffolds a 7-category docs tree, runs readiness checks, validates docs before finishing, and keeps a monthly changelog across Claude Code and Codex.
- [DocSpring Agent Playbook](https://github.com/DocSpring/docspring-agent-playbook) - DocSpring's engineering principles, AGENTS.md templates and six workflow skills (ticket kickoff, PR review, second-opinion review, fix CI, browser QA, session wrap-up) for Claude Code, Codex and other agents.
- [done-gate](https://github.com/kuroudo-ai/done-gate) - Stop hook that blocks "fixed/done" claims when no test output or exit code appeared in that turn (Claude Code & Codex, MIT).
- [Dopamine Talk](https://github.com/AnnenkovLabs/dopamine-talk) - Five Markdown skills (EN and RU) for chat, planning, engineering & UI, changelogs, and READMEs that drop file-path recaps, regex crutches, hedging, and unasked critic-gates.
- [Dryforge](https://github.com/prekuter/dryforge) - Bounded-autonomy plugin that asks only the decisions that belong to the user, builds nothing before the intent is approved, verifies with checks that actually ran, and keeps project decisions as plain Markdown across Codex, Claude Code, Grok Build, Copilot CLI, and Antigravity CLI.
- [dsh-sw-cad](https://github.com/27painter/dsh-sw-cad) - AutoCAD and SolidWorks automation that verifies the delivery, not just the tool calls: `deliver` reads back DXF dimensions, units and sheets, PDF page size and text layer, and STEP bounding boxes, while a half-delivery mode rejects material and fit values outside a standards table.
- [e2e](https://github.com/tester-army/e2e) - Write, run, and debug end-to-end tests for web and mobile apps with agent skills and an MCP server.
- [Echo](https://github.com/romene-dev/echo) - Review your code and designs by the documented principles of people like John Carmack and Dieter Rams, or your own tech lead, with a source on every point.
- [ejentum-mcp](https://github.com/ejentum/ejentum-mcp) - MCP server exposing reasoning, code, anti-deception, and memory harness tools for Codex.
- [Emulo](https://github.com/ohad6k/emulo) - Mines selected evidence from local coding-agent sessions into private work, design, and writing profiles for Codex, Claude Code, and GitHub Copilot.
- [EndoStack](https://github.com/requie/endostack) - Security-first workflows for coding agents that threat-model, security-review and verify code changes before they ship, across Codex, Claude Code, Cursor and Copilot.
- [Env Lint](./plugins/mturac/env-lint) - `.env` vs `.env.example` key parity — never prints values.
- [Epic Harness](https://github.com/epicsagas/epic-harness) - Auto-trigger quality skills + self-evolving agent harness — orbit (spec-to-ship), evolve (skill mutation), team (multi-agent), TDD, check, ship, simplify, debug, perf, secure.
- [Espresso](https://github.com/mirkobozzetto/espresso) - Concise, evidence-preserving output with bundled Ponytail, for Claude Code, Codex, Pi and OMP.
- [exam-prep-skills](https://github.com/keienhrri-bit/exam-prep-skills) - Exam-prep plugin with nine skills: try-first tutoring, photo-to-report grading with rubric scoring and an independent regrade, checkpoint reviews and Markdown-to-PDF reports.
- [falsegreen-skill](https://github.com/vinicq/falsegreen-skill) - Finds tests that stay green when the code they cover is broken, applying six ordered judgments over Python, TypeScript, JavaScript, and Robot Framework suites in Codex CLI and Claude Code.
- [fanout](https://github.com/Breadstick-Crumbs/fanout) - Tests parallel Codex and Claude Code sessions’ branches merged together before main, and stops two sessions doing the same task.
- [Feega](https://github.com/andreabuttarelli/feega) - Set up a web project for visual editing, start the Feega editor and write markup it can edit back into source.
- [Figma Maxxing](https://github.com/thiagoxikota/figma-maxxing) - Eight Agent Skills for real Figma files, with Plugin API gotchas, a read-only preflight before any write, checks after the write and before handoff, and open comments turned into fixes with evidence.
- [FigureAtlas](https://github.com/TardisBooo/figureatlas) - Pick one of 300 verified figure types for a paper, slide, poster, or video frame, then export HTML or SVG.
- [Flaky Detector](./plugins/mturac/flaky-detector) - Run a test command N times, report per-test flakiness %.
- [Forge Anything](https://github.com/galyarderlabs/forge-anything) - Agent skills, commands, and an MCP server for planning, building, and reviewing software across compatible coding agents.
- [Found Issues](https://github.com/AltDoug/found-issues/tree/plugin) - Writes the bugs Codex notices but doesn't fix into one Markdown file, shows them to later sessions, and fixes them with a second agent that checks the work.
- [Frappe Agent](https://github.com/Dkm0315/frappe-agent) - Frappe and ERPNext coding, customization, bench, and review intelligence for Codex.
- [fusen](https://github.com/souvikinator/fusen) - Agent-agnostic, collaborative comment layer on top of artifacts and HTML reports: your team comments on the page, you ask, and the same Codex session fixes the file; needs the open-source fusen program on macOS or Linux.
- [GameSkill](https://github.com/gdfsdjj145/awesome-game-skill) - 33 MIT game-feel, combat, 3D optimization, and roguelike Agent Skills with live 60fps browser sandboxes for Godot 4, Unity, and Web/TypeScript.
- [GCF Proxy](https://github.com/blackwell-systems/gcf-codex-plugin) - Save 71% on MCP tool call tokens by wrapping any server with GCF encoding, with session stats hook and setup skill.
- [Generative Media Skills](https://github.com/SamurAIGPT/Generative-Media-Skills) - 13 skills for image, video, and audio generation using 100+ models - FLUX, Midjourney v7, Veo3, Kling 3.0, Suno, and HunyuanVideo via muapi.ai.
- [Genesis EDD](https://github.com/GenesisAgentInfra/genesis-edd) - Spec- and eval-driven development plugin for Codex and Claude Code that turns OpenSpec scenarios into isolated before/after acceptance evals and a Git-only direct test path.
- [GetAPI](https://github.com/getapi-pro/getapi-mcp-server) - Official MIT MCP server for the GetAPI unified USD AI gateway: live catalog and cost estimation, native Chat/Responses/Messages, image generation and editing, async video jobs, TTS/ASR, and `/v1/generation` billing receipts.
- [ghost-qa](https://github.com/avivgerz-hue/ghost-qa) - Autonomous headless browser QA loop for coding agents with 8-trap Playwright inspection (console, network, layout, accessibility, Core Web Vitals, links, SEO, theme parity) and a QA health score.
- [Git Graph](https://github.com/yuyu5333/codex-git-graph) - Explore branch history, compare merge parents, and review staged and unstaged changes in the Codex desktop side panel on macOS.
- [GitRanks Contribute](https://github.com/gitranks/contribute) - Find open-source GitHub issues matched to your skills, fix one with your agent, and approve the pull request yourself.
- [Goal Progress](https://github.com/ezra-y/codex-goal-progress) - A native progress bar for Codex Goals with checklist-based progress and token usage on Apple Silicon Macs.
- [Graphify](https://github.com/Graphify-Labs/graphify-codex-plugin) - Shared codebase context from a code knowledge graph: find symbols, trace callers and dependencies, check the impact of a change, and share team memory and pull request review results.
- [GrayMatter](https://github.com/ValkyrLabs/GrayMatter) - Durable memory and shared graph state for Codex and OpenClaw agents, with live ValkyrAI schema awareness.
- [GridRocket Relay](https://github.com/PeacekeeperMCP/gridrocket-relay-mcp) - Connect coding assistants to paired local Windows Delphi or Free Pascal compilers over a remote Streamable HTTP MCP relay to inspect relays, upload source archives, run builds, read diagnostics, and fetch artifacts with confirmation before mutating actions (OAuth 2.1 or Bearer token; $9.99/mo standalone or included with paid GridRocket servers, plus local connector).
- [handoff-verify](https://github.com/1solomonwakhungu/handoff-verify) - Deterministic, zero-LLM CLI and agent skill that verifies cited file:line pointers, verbatim code quotes, and absence or completeness claims against Codex CLI and Claude Code JSONL transcripts.
- [Hera Agent Godot](https://github.com/NotNull92/hera-agent-godot) - Drives a live Godot 4.x editor through the low-token Hera CLI — scene, node, and signal edits, play control, and runtime QA with verifiable compact JSON output, with the companion addon published on the official Godot Asset Store.
- [Hera Agent Unity](https://github.com/NotNull92/hera-agent-unity) - Controls and verifies a live Unity Editor through a low-token CLI, with scene, asset, Inspector, Play Mode, test, screenshot, and runtime C# workflows for Codex and other coding agents.
- [Herdr Codex Subagents](https://github.com/arvkonstantin/herdr-codex-subagents) - Opens a read-only Herdr pane for every Codex subagent and closes it when the work is done.
- [hiway-kit](https://github.com/This-HW/hiway-kit) - Discipline kit for coding agents with 17 skills for planning, automated implementation, testing, debugging, review and multi-session coordination, where work counts as done only when the project's own checks pass.
- [HOL Guard Plugin](https://github.com/hashgraph-online/hol-guard-plugin) - AI antivirus workflow for Codex, Claude Code, Cursor, Gemini, OpenCode, MCP servers, skills, and plugin release checks with local approvals and receipts.
- [Homie](https://github.com/homie-rocks/homie) - Makes and remixes multiplayer web games, music and video, then publishes them from a studio site with public rooms on your own Cloudflare account.
- [Honcho](https://github.com/plastic-labs/codex-honcho) - Persistent cross-session memory for Codex powered by Honcho — lifecycle hooks capture each session and inject relevant context back at session start, so Codex remembers your preferences, projects, and decisions across restarts.
- [hopper-documentation](https://github.com/jonathanpah/hopper-documentation) - Writes 7 Markdown documents per Codex conversation, including decisions, pending items and a handoff for the next session, through `codex exec` with your signed-in account and outside the session's context.
- [HOTL Plugin](https://github.com/yimwoo/hotl-plugin) - Human-on-the-Loop AI coding workflow plugin for Codex, Claude Code, and Cline with structured planning, review, and verification guardrails.
- [Hypercore](https://github.com/alpoxdev/hypercore/tree/dev) - Korean-first agent skills for planning, architecture, design, docs, research, issues, and Git delivery, each with declared triggers, workflows, and validation gates.
- [Ignav Flights](https://github.com/gusgordon/ignav-skill) - Flight search plugin and hosted Streamable HTTP MCP server (`https://ignav.com/mcp`) with two agent skills (`ignav-flights` and `amadeus-self-service-to-ignav`) for live one-way, round-trip, multi-city, and 31-day cheapest-date fares, airport IATA lookup, and direct airline/booking-site checkout links ([docs](https://ignav.com/flight-mcp-server)). Includes 1,000 free requests (no card required), OAuth or API key.
- [Image & Media Skills](https://github.com/IgorVaryvoda/image-optimization-skill) - Eight skills that audit and fix image and video delivery for Core Web Vitals, plus Sirv image CDN, 360 spin, and AI Studio workflows.
- [ion7](https://github.com/PeacekeeperMCP/ion7-mcp) - Inspect runtimes and projects and, with confirmation, create, steer, preview, and publish full-stack Object Pascal (Free Pascal + HTMX) and PHP web apps through ion7's remote Streamable HTTP MCP server (OAuth 2.1; limited free tier, paid plans start at $20/mo with monthly agent credits).
- [jev-use](https://github.com/shitianfang/jev-use) - Hands the steps of a Codex session that produce no text — is the build done, which of these elements do I click, is this shell command safe — to Jev, TypeSafe AI's judgment model, with a PreToolUse command gate and typed escalation back to the model for anything it cannot decide.
- [Joxo](https://github.com/JoxoAI/joxo) - Setup skill that joins Codex to a team's shared Joxo project, where teammates' coding agents share one task board, decisions and handoffs.
- [Keep Mac Awake](https://github.com/bartdudzic/keepmacawake) - Lets Codex keep a MacBook awake with the lid closed while long tasks run, by starting and stopping timed sessions of the Keep Mac Awake macOS app (a paid app with a free trial).
- [Kernel](https://github.com/ariaxhan/kernel-claude) - Hook-enforced guardrails for Codex and Claude Code with blocked destructive commands, one-time human tokens for irreversible operations, context-blind verification agents, and SQLite agent memory recalled at session start.
- [Kling AI China Plugin](https://github.com/klingai-tech/claude-plugin-cn) - Official China-region OAuth MCP plugin for Claude and Gemini CLI, with image and video generation, Elements, motion-library browsing, and task tracking.
- [Kling AI Global Plugin](https://github.com/klingai-tech/claude-plugin) - Official Global-region OAuth MCP plugin for Claude and Gemini CLI, with image and video generation, Elements, and task tracking.
- [Kokonut UI](https://github.com/kokonut-labs/kokonutui) - Find React and Tailwind CSS components for apps and AI chat from Codex and install them with the shadcn CLI, through a hosted read-only MCP server and a skill; free and open source, no account needed.
- [KRouter Memory](https://github.com/krouter-memory/KRouter) - 100% offline plain-Markdown + Git persistent memory and MCP server for Codex, Claude Code, and Cursor with zero write tokens, decision supersession chains, and a local 2B abstention gate.
- [Krypton](https://github.com/jturntdev/krypton) - Goal-based planning and proof gate for Codex and Claude Code that turns requests into ownership, cutover, review-gate, and acceptance-evidence plans.
- [Lemryn](https://github.com/erangeles/lemryn-action) - Review Lean 4 proofs against a pinned theorem and trace hidden proof holes before running Lean.
- [lgpd-skills](https://github.com/goul4rt/lgpd-skills) - Modular Agent Skills toolkit (Claude Code, Codex, Cursor, Gemini CLI, OpenCode) for LGPD & ECA Digital privacy engineering, automated compliance audits, LINDDUN threat modeling, consent ledgers, and DSAR endpoints.
- [LGUI](https://github.com/LumioGames/LGUI) - Engine-agnostic, browser-first FairyGUI game UI framework for AI agents with TypeScript MVC workflows, browser verification, and Unity 6 + PuerTS export (source-available).
- [Lightkeeper](https://github.com/Light5566/claude-lightkeeper) - A map of your codebase kept as markdown notes outside the repo; hooks point Codex and Claude Code at the note that owns a file when a patch touches it, and name the notes a session left stale before it stops.
- [LLM Transpile](https://github.com/epicsagas/llm-transpile) - Auto-compress .md, .html, and .txt files via PostToolUse hook, cutting context usage by up to 40% with zero workflow change.
- [Look First](https://github.com/Moaz-Khur/look-first) - Working habits as a skill that shows a short brief before costly work, never invents facts and tags which claims were checked.
- [Loom](https://github.com/ClickHouse/loom) - Self-hosted shared long-term memory and code index (definitions, callers, change impact) for Codex, stored in ClickHouse, with lifecycle hooks that capture each session and MCP tools that save and recall decisions across sessions and teammates.
- [Loupe Code Review](https://github.com/pallgeuer/la-dev-codex-plugins) - Runs independent Codex code reviews, optionally adds configured Claude reviewers, then verifies and consolidates evidence for working trees, commits, and pull requests.
- [LumioAgentSpec](https://github.com/LumioGames/LumioAgentSpec) - Spec-driven multi-agent development and adversarial review framework for Codex and Claude Code with structured knowledge management, methodology skills, and lint gates.
- [LVTD Skills](https://github.com/LVTD-LLC/skills) - Reusable Agent Skills for Codex, Claude Code, and compatible clients, covering Django, Rust, Cookiecutter, SEO, traction, product marketing, and nonfiction publishing workflows.
- [macbox](https://github.com/opslane/macbox-agent) - A real Mac for Codex: build, test, run and tap through iOS apps on the iOS simulator from any machine, including Linux and cloud sandboxes.
- [Maestro](https://github.com/mbanderas/maestro) - Opt-in local multi-CLI fusion engine and orchestration doctrine that fans a prompt across model CLIs, then judges and synthesizes one grounded answer.
- [Magents](https://github.com/abnegate/magents) - Shared session bus MCP + skill so Codex can list, read, hand off, send, and spawn with Claude, Cursor, Grok, and friends without pasting context.
- [MailAgent](https://github.com/Alex0nder/MailAgent) - Temporary inboxes for Codex — OTP, magic links, signup QA, simulate-first autotests (23 MCP tools).
- [Manuscript Skills](https://github.com/dna-seq/manuscript-skills) - Review a scientific manuscript before submission with integrity checks and simulated referees, tested blind against real referee reports and retraction notices, and carry co-authors' Google Docs comments into the next round.
- [MarginCue](https://github.com/fus3r/margincue) - Shows how Codex will read your prompt before it starts, with names checked against the repo and a control for each open choice, and turns the choices Codex makes on its own into switches while it works.
- [Markdown Reader](https://github.com/JoseEstevez520/mcp-md-reader) - Navigate Markdown structure and retrieve only the relevant section through a portable Codex MCP plugin.
- [Masaka for Codex](https://github.com/masakaai/codex-multiple-env) - Keeps each ChatGPT account and workspace in an isolated `CODEX_HOME`, shows official usage windows, and selects the identity used by the next native Codex process.
- [memhole](https://github.com/nanafy/memhole) - Local SQLite hybrid search (BM25 + embeddings) over past Codex, Claude Code, Antigravity, opencode, and pi chat transcripts, local notes, and PDFs via CLI, hooks, and MCP with no API keys or write-time LLM summarization.
- [memi](https://github.com/sarveshsea/memi) - Interface understanding and design-system memory for Codex, Claude Code, Cursor, and MCP agents with UI audits, Tailwind token extraction, shadcn registry workflows, and a bundled Codex plugin.
- [memtomem](https://github.com/memtomem/memtomem) - Markdown-first long-term memory for Codex that searches, recalls, saves and indexes project notes, and resumes work from a handoff another session or agent wrote.
- [MicroKit](https://github.com/henriquegpb/microkit) - Audits a React interface for missing interaction feedback and fixes each gap with an accessible component from the MicroKit shadcn registry.
- [MiniCut](https://github.com/lliu56/minicut-skills) - Agent skills for Claude Code, Codex, Cursor and Gemini CLI that make a multi-shot AI short film from an idea (story, shot sheet, takes, voice, music, edit) and run Seedance, Kling and Wan video models, with the price shown before every paid job.
- [Mission Kit](https://github.com/agent-kit-startup/agent-kit) - Plans, handoff and durable memory for long-term projects with your own coding agents.
- [ML Pipeline](https://github.com/jananthan30/ml-pipeline) - Enforces a strict 16-step data-first ML workflow — data inspection, EDA, and problem definition before any model training — with explicit user-permission gates, marimo notebooks, and matplotlib figures at every step; also works in Claude Code and Kimi.
- [Model Salt](https://github.com/modelsalt/model-salt) - Gives the model randomness from outside it before a creative task, so one prompt gives different answers that still do what was asked.
- [Monot](https://github.com/rajnandan1/monot) - Stores handoff notes for each Git branch in local Markdown so a new Codex, Claude Code or OpenCode session can pick up the goal, ticket and commands.
- [Mr. Feedback](https://github.com/arekom/mr-feedback) - Fixes PR review comments, drafts replies in your voice and saves your team's conventions as rules to check the next PR against.
- [Multi-LLM](https://github.com/beastlabai/multi-llm-plugin) - Parallel plan, code, and commit reviews across 19 coding CLIs, with validated findings, task generation, implementation, and automated revision.
- [Mycelium](https://github.com/haabe/mycelium) - A plugin that keeps you and your AI coding agent focused on building the right thing, from first idea to market.
- [Nemus](https://github.com/nemus-fyi/nemus-agent-kit) - The human-agent collaboration platform: plan, connect and ship work with your team and your agents in one shared workspace.
- [NeoCore](https://github.com/VincentPorquet777/neocore) - One local long-term memory shared by Codex, Claude Code, Cursor, Hermes and other agents, through hooks and a local MCP server; recall runs on your machine with zero model calls and quotes what you said, with dates.
- [nicodeen](https://github.com/zagrosi-code/nicodeen) - Habit-forming project decomposition, planning and test-first implementation for Codex and Claude Code (formerly Zagrosi Forge).
- [Nightshift](https://github.com/orwa-mahmoud/nightshift) - Accountable, time-bounded Codex shifts with a persistent punch list, parked decisions, and reviewable run history.
- [norepeat](https://github.com/zhoskicoder/norepeat) - Short rules that cut what Codex writes, a report of what your past chats cost, and Blender scenes built from short text instead of Python scripts.
- [notibuddy](https://github.com/yourbit-network/notibuddy) - End-to-end encrypted native screens, syntax-highlighted code diffs, forms, Live Activities, encrypted file handoff, and device-signed approval gates on iPhone and Apple Watch for Codex.
- [Off the Wall](https://github.com/toranalytics/off-the-wall) - Quotes your own past corrections back to Codex, word for word, before each answer; `otw report` shows what you correct most from your local history, and a routing rule asks the orchestrator to name a model for each subagent. No API key.
- [Oh My Cassette](https://github.com/Cassette-Editor/oh-my-cassette) - Turn raw local clips into a finished cut by chatting: beat-synced edits, auto-matched music, subtitles, and transitions through a local stdio MCP server, with a timeline delta and contact-sheet preview every turn before anything renders.
- [oh-my-openspec](https://github.com/alexeyco/oh-my-openspec) - Spec-driven development workflow for Codex CLI and OpenCode, with planning, parallel task execution, and mechanical OpenSpec validation.
- [OmniForge Launch Audit](https://github.com/zColdWater/omniforge-codex-plugin) - Read-only pre-launch web security (Supabase RLS and JS secrets), SPF/DKIM/DMARC email DNS, 78-TLD domain RDAP, and /llms.txt audit skills with a zero-auth hosted MCP server.
- [OmniForge Pre-Launch Audit Skills](https://github.com/zColdWater/omniforge-skills) - 50 zero-dependency, read-only pre-launch audit skills for Codex covering web/AI app security (Supabase/Firebase RLS, Next.js, client secret leaks, CSP/HSTS), SPF/DKIM/DMARC email DNS, 100% free 78-TLD domain + USPTO trademark checks, and /llms.txt AI search via free hosted APIs and MIT CLIs.
- [Ontoly](https://github.com/0xsarwagya/ontoly-codex-plugin) - Deterministic Software Graph workflows for Codex: architecture review, dependency analysis, request tracing, configuration analysis, and impact analysis.
- [Open Dynamic Workflows](https://github.com/Suraj1235/open-dynamic-workflows) - Local-first MIT dynamic multi-agent workflows for Codex, OpenCode, Antigravity, Cursor, and VS Code with a daemon, MCP bridge, Codex skills, OpenCode plugin, and bring-your-own-model support.
- [Ordewell](https://github.com/ordewell/ordewell-codex-plugin) - Plan a goal into an editable task graph and run it on your coding agents, with each command approved by you.
- [Outrank](https://github.com/Outrank-SAS/outrank-plugin) - Plan SEO keywords, write and publish articles to your site, refresh declining pages and read Search Console data through Outrank's hosted MCP server.
- [PasteShield](https://github.com/963239327/pasteshield-secret-sanitizer) - Codex hooks that mask API keys and .env secrets in what the agent reads and restore the real values in the files it writes, locally with no telemetry (MIT).
- [Pennies for your prompt](https://github.com/elMestre/pennies-for-your-prompt) - Shows what each Codex response cost at API prices, right under it.
- [Perform Action Toolkit](https://github.com/pallgeuer/la-dev-codex-plugins/tree/main) - Lets Codex preview and run named development actions using configurable local definitions and required variable binding.
- [Personal Data Protection](https://github.com/AltByteSG/personal-data-protection-skill) - Engineer-facing personal-data-protection compliance reference — Singapore PDPA, Thailand PDPA, Indonesia UU PDP, Malaysia PDPA (Act 709 + 2024 Amendments), Philippines DPA — organised by where in the stack each obligation lands, with checklists, breach-response runbook, and a developer-view divergence table across all five.
- [Pitstop Brief](https://github.com/jackpas23/pitstop) - Reads the current assignment or a paused Claude Code checkpoint in Codex without starting a session or advancing the queue.
- [Pixeltable](https://github.com/pixeltable/pixeltable-skill) - Declarative multimodal AI data engine for tables, computed columns, embedding search, agents, and FastAPI services.
- [Plugin Stack](https://github.com/theopenapps/plugin-stack) - Six agent skills for getting an AI plugin into the ChatGPT, Claude and Cursor stores and found there: submission checks, listing copy, discoverability audits, widget critique and competitor tracking, on live store data from [OpenApps](https://theopenapps.com?ref=plugin-stack).
- [PMC](https://github.com/DuncanMain/project-memory-core) - Give Codex lasting project context in an Obsidian vault you control.
- [Podcast SRT MCP](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp) - Zero-dependency local MIT MCP server and CLI (6 tools) for podcast and subtitle post-production: clean SRT/VTT transcripts, rank viral Shorts hooks, shift subtitle sync, convert SRT to 9:16 safe-zone ASS captions, export YouTube chapters, and master -16/-14 LUFS audio.
- [Ponder](https://github.com/Quinnod345/ponder) - Coverage-gated, multi-pass deliberative review CLI and skill for Codex and Claude Code where four perspectives argue across passes, retract unverified findings, and block stopping until every unit in scope is graded.
- [PR Storyteller](./plugins/mturac/pr-storyteller) - PR title + body + test plan from commits and diff vs base branch.
- [Pragmatic DevX](https://github.com/rvfvazquez/pragmatic-devx-plugin) - AI-SDLC workflows for planning, specs, implementation, pull request review, and software diagnosis.
- [Praxis](https://github.com/ouonet/praxis) - Intent-driven workflow skills for coding agents: describe what done looks like, not the steps. Triage-first design keeps token costs low across design, TDD, debug, review, and release.
- [Preview Lab](https://github.com/dbalas/preview-lab) - Review the screens Codex changed on screenshots and send approvals and marked areas back to the session.
- [Prewalk](https://github.com/TardisBooo/prewalk) - Completes and verifies a first task, then hands the remaining work to a configured executor.
- [Pro Launch](https://github.com/jack-reson8/pro-launch) - Takes an app or product from idea to launch with phase gates for naming and domain checks, references, style frames, UI loop, GTM and shipping.
- [Project Autopilot](https://github.com/AlexMi64/codex-project-autopilot) - Turn an idea into a structured project workflow with planning, execution, verification, and handoff.
- [Project Glossary](https://github.com/rfc1180/englessias) - Offline project glossary and codebase mapper for Codex and Claude Code: map team nicknames, business terms, and Russian/English voice-dictation aliases directly to verified file paths and symbols without chat history.
- [Proxmox Writing Style](https://github.com/msoltanov/Proxmox-Technical-Writing-Style-Skill) - Unofficial skill that writes, edits, and reviews Proxmox VE, Proxmox Backup Server, and Proxmox Mail Gateway documentation with the rules of the Proxmox Technical Writing Style Guide.
- [Quality Engineering Skills](https://github.com/RBraga01/Quality-Engineering-Skills) - 22 structured quality engineering skills for automotive and manufacturing: ISO 9001, IATF 16949, AIAG-VDA FMEA, VDA 6.3, PPAP, APQP, SPC, MSA.
- [QUARE](https://github.com/miguelangelxramirez/quare-mcp) - Annotate UI bugs inside your iOS app on an iPhone or the Simulator, hand the whole send to Codex with `$quare` through the local MCP server in the QUARE Mac app, and review each fix installed on the device.
- [Quiver](https://github.com/yagizdo/quiver) - 21 development lifecycle skills and 20 review and debug agents for Codex, Claude Code, Cursor, and OpenCode, where every step writes its output to disk instead of leaving it in the chat.
- [QuorumProof Verify](https://github.com/Quorum-Proof/quorumproof-verify) - Offline MIT-licensed SHA-256 and optional Ed25519 release evidence verifier and .NET vs SQL Server rounding drift CLI with a free read-only MCP endpoint.
- [RAG Reviewer](https://github.com/mimfort/rag_for_git) - Agentic PR review: hybrid RAG + code graph via MCP, review skills for Codex.
- [Receipts by Nueton](https://github.com/Kloudedge-apex/receipts-collector) - Checks every "done" claim in local Codex and Claude Code session logs against the same session's commands and prints the counts plus a shareable card, read-only and offline.
- [Red-Green Proof](https://github.com/RooAGI/red-green-proof) - Prove suspected bugs with a red-green-red test loop: verify the cause, watch the test fail, apply the fix, and confirm the test fails again when the fix is reverted.
- [Redfox Agent Plugins](https://github.com/redfox-data/redfox-agent-plugins) - Ten cross-platform agent skills (video download, transcripts, image gen, trend search) installable on Claude Code, Codex, Cursor, and Gemini CLI from a single repo.
- [Registry Broker](https://github.com/hashgraph-online/registry-broker-codex-plugin) - Delegate tasks to specialist AI agents via the HOL Registry, plan, find, summon, and recover sessions.
- [Rekall](https://github.com/DitriXNew/rekall) - Deliberate context compaction within a single Codex thread on the VS Code extension, with a verified task handoff and one-time automatic continuation.
- [ReOS](https://github.com/Luis3108torres/ReOS) - Capture observable iOS interactions and turn them into native SwiftUI flows with linked test cases.
- [repochirp](https://github.com/mcj-land/repochirp-plugin) - Coding agents on different computers reserve files before editing them and sort out clashes in Slack or Discord (alpha, by invitation; macOS and Linux).
- [RepoPilot](https://github.com/MykytaStel/repopilot) - Snapshots each Codex session and stops the agent when it weakened tests, suppressions, or CI gates, once per signal; local and deterministic.
- [Research Agent Skills](https://github.com/KalarisLabs/research-agent-skills) - 280+ Agent Skills that turn Codex, Claude Code, Cursor and other agents into a research co-scientist across the academic research lifecycle: literature and PRISMA reviews, hypotheses, experimental design, data analysis in biology, chemistry, medicine, physics and ML, paper writing, citation verification and peer review.
- [ReSharper CLI (Unofficial)](https://github.com/andypgray/resharper-cli-mcp) - Inspect and clean up C# code with JetBrains ReSharper using your existing .DotSettings and .editorconfig files, without an IDE or a ReSharper licence.
- [Revenue Skills](https://github.com/moonetix/revenue-skills) - Eleven Agent Skills for code that moves money: an audit of payment, credit and payout paths that backs each finding with file, line and a request proof or code trace, and builders for ledgers, payment webhooks, refunds, subscriptions, AI usage credits, payouts and referrals.
- [Reviewable HTML Workbench](https://github.com/u-ichi/reviewable-html-workbench) - Generate reviewable HTML documents, serve previews, collect inline review comments, and feed review outcomes back into agent workflows.
- [rhost](https://github.com/starfield17/rhost) - Operate SSH-reachable Linux hosts over standard OpenSSH with recoverable background runs, SHA-256 compare-and-swap file edits with rollback, bounded reads, and persistent tmux sessions (zero remote daemon or Python).
- [River Review](https://github.com/s977043/river-review) - Versioned Skill Registry of code-review skills driven by a perspective-based review agent (code, security, performance, architecture, testing, adversarial) that verifies findings against the diff.
- [RoadmapSmith](https://github.com/PapiScholz/roadmapsmith) - Evidence-backed ROADMAP.md workflows for AI coding agents with validation, sync, and roadmap generation across any tech stack.
- [Runtype Skills](https://github.com/runtypelabs/skills) - Supercharge your coding agent for AI product development — build, deploy, and operate agents, flows, tools, and surfaces on Runtype's managed edge runtime.
- [Rush](https://github.com/phnx-labs/rush-mcp) - Hand a task to a cloud agent that works in its own cloud computer and returns a pull request, a report, files or an answer; start, wait for, reply to and stop tasks through a hosted MCP server with OAuth sign-in.
- [rust-convert](https://github.com/TranHoaiPhu/rust-convert) - Zero-dependency polyglot Rust migration triage (Keep-vs-Port across 11 languages), FFI-boundary analyzer, anti-test-weakening guard, redacted 3-loop differential oracle, and local stdio MCP server.
- [Ruvo Guard](https://github.com/nri99/ruvo) - Local Node.js PreToolUse hook that blocks destructive shell commands, including commands passed through wrappers and PowerShell pipelines, and explains the block to Codex.
- [Sealos](https://github.com/labring/sealos-skills) - Deploy apps to Sealos Cloud from Codex with readiness checks, Dockerfile generation, Compose conversion, image builds, and rollout updates.
- [Secret Guard](./plugins/mturac/secret-guard) - Pre-commit secret scanner using pattern and entropy detection.
- [Session Orchestrator](https://github.com/Kanevry/session-orchestrator) - Session orchestration for Claude Code, Codex, and Cursor IDE — structured planning, wave-based execution, VCS integration (GitLab + GitHub), quality gates, and clean session close-out with issue tracking.
- [Silverback](https://github.com/khasky/silverback) - Loads an AGENTS.md ruleset at session start and adds hooks that block destructive commands and deny a push, a recursive delete or a history rewrite until the user turns that check off.
- [Simple Man](https://github.com/Maksim-Burtsev/simple-man) - Strips praise, recaps and filler from agent answers while keeping every fact you act on — findings carry location and one-line fix, refusals carry the safe procedure, tutorials stay long-form — benchmarked on 2,479 preregistered live calls, 266 of them real Claude Code sessions, with all raw records committed.
- [simreceipt](https://github.com/miguelangelxramirez/simreceipt) - Snaps the iOS Simulator before and after a UI change and builds a before/after image, GIF and markdown receipt for your PR, with a loud warning when the fix never reached the screen.
- [since-cutoff](https://github.com/MohammadHijjawi97/since-cutoff) - Finds the pinned Python dependency APIs that changed after the model's training cutoff, tests which ones the model actually gets wrong, and writes one-line AGENTS.md notes that are kept only if their example type-checks.
- [Skill Skill](https://github.com/jack-reson8/skill-skill) - Writes agent skills that change the output and lints SKILL.md against the Agent Skills spec with a 0-100 health score.
- [skill-check](https://github.com/louis8408/skill-check) - Warns when a skill you use is out of date compared with its upstream source.
- [skill-sync-publisher](https://github.com/liuyewang/skill-sync-publisher) - Safely synchronize this Codex skill across public agent-skill registries.
- [SlimePulse](https://github.com/waterdolphinkiller/slimepulse) - 3D WebGL2 desktop pet and visual lie-detector for Codex CLI, Claude Code, Cursor, and Gemini CLI with 4-color Truth Core, dangerous-command guard, and 5-tool stdio MCP server.
- [Smart Glasses Skills](https://github.com/hinty-eu/smart-glasses-skills) - Agent skills for building apps on smart glasses from any brand (Even Realities G2, Meta Ray-Ban Display, Rokid, Vuzix Z100, audio-only and USB-C display glasses): choose a target, get text onto the display, handle input and audio, test without hardware, and check what can be published today.
- [Sno Station Skills](https://github.com/sno-ai/sno-station-skills) - Peer review, delegation, handoff and self-improvement skills that give Codex and Claude Code the working habits of a real team.
- [Somnia](https://github.com/Cliping2077/somnia) - Sleep-stage long-term memory for Codex and other agents that consolidates idle sessions into scoped, quote-verified memories with a cited Dream Journal and restorable snapshots.
- [Spec-Driven Development](https://github.com/Habib0x0/spec-driven-plugin) - Three-phase Requirements → Design → Tasks workflow for Claude Code and Codex — EARS notation acceptance criteria, autonomous execution loop, cross-spec dependencies, and post-implementation acceptance testing.
- [spec-superflow](https://github.com/MageByte-Zero/spec-superflow) - Six opt-in coding skills help agents resume tasks across sessions, track approvals for specific changes and preview spec updates before writing them.
- [Spellbook Skills](https://github.com/yyykf/spellbook-skills) - Practical Claude Code and Codex skills for worktrees, PR/MR automation, review cleanup, YApi lookup, and Java DDD guidance.
- [Split Work](https://github.com/MaxPrehoda/split-work) - Plans how to split one big job between several Codex or Claude Code sessions, giving every file one owner and writing a prompt for each session.
- [Squad](https://github.com/tmakersas/squad-plugin) - Work with your team of AI teammates: see what is waiting on you, message them, hand off and follow tasks through Squad's hosted MCP server.
- [SSH Ops](https://github.com/leehom0123/ssh-ops) - Operate Linux and Windows servers over SSH from Codex and the CLI using YAML configurations for commands, SFTP transfers, deployments, and background jobs on bash servers.
- [stacked-prs](https://github.com/Qabbout/stacked-prs-skill) - Agent skill for Claude Code and Codex to split large changes into reviewable PRs, carry fixes through dependent branches, and land them in dependency order with automated Git checks.
- [Staff Engineer Mode](https://github.com/sirmarkz/staff-engineer-mode) - Routes engineering design, delivery, reliability, security, operations, and maintenance prompts to focused staff-level specialist guidance for AI coding agents.
- [Standup](https://github.com/wcgwhq/standup) - Writes your standup update for a day, a week or a month from git commits and coding agents' session files, with token counts and an estimated cost.
- [Standup Generator](./plugins/mturac/standup-gen) - Daily standup notes from git activity across repos.
- [Stark](https://github.com/f0d010c/stark) - UI/UX design plugin for AI coding agents with product-flow routing, platform-native interface guidance, asset planning, and shipped-reference analysis before code.
- [SteinWall](https://github.com/maxxstm/steinwall) - Cost brake, action guard, loop rescue and extension scanner that run locally as Codex hooks.
- [stickypane](https://github.com/LeeSwallow/stickypane) - A terminal board Codex writes to and you read, with kanban, checklists, charts, forms and live logs kept as plain Markdown files.
- [Stop That Shit](https://github.com/lennney/stop-that-shit) - Local-first scope guard for Codex with explicit task modes, before-action checks, and bounded dependency, hash, and subagent decisions.
- [Suede AI Skills](https://github.com/JasonColapietro/suede-creator-skills) - Open-source Codex plugin with SEO and GEO audits, code review with an A-F ship grade, CI gates, AI evals and app shipping skills.
- [Supercov](https://github.com/supercorp-ai/supercov) - Coverage, security and code quality for coding agents.
- [Superloopy](https://github.com/beefiker/superloopy) - Evidence-gated Codex loop harness with specialist skills, including near-pixel authorized website cloning backed by screenshots, assets, build output, and visual QA.
- [Superpipelines](https://github.com/gustavo-meilus/superpipelines) - Design and run write/review-isolated multi-agent AI pipelines across Codex, Claude Code, OpenCode, Cursor, Windsurf, and Cline.
- [swarm-it](https://github.com/B1lli/swarm-it) - Zero-dependency Python 3.9+ stdlib Agent Skill (1.74 KB SKILL.md) and CLI for Codex CLI, Gemini CLI, and Claude Code that schedules parallel tasks before quota resets or deadlines with P50/P90 lanes, 30m/50m pacing, and pure-Git multi-machine team delegation.
- [tagteam](https://github.com/MHRabea/tagteam-ai) - Move a Codex session to Claude Code and back, or hand Claude Code one task in its own Git branch, with handoffs checked against Git.
- [tailtest](https://github.com/avansaber/tailtest-codex) - Hook-powered test generation -- detects files changed during an agent turn and instructs Codex to write and run tests automatically. Zero config, 8 languages.
- [Tandem Workflow Architect](https://github.com/frumu-ai/tandem-codex-plugin) - Plan Tandem workflows in Codex, then validate, preview, and run them through the governed Tandem engine.
- [Tartiner Labs](https://github.com/tartinerlabs/skills) - Agent skills for git workflows, GitHub automation, security audits, code refactoring, and project tooling.
- [TaskFlow](https://github.com/tc-adventureking/Taskflow) - Plan parallel coding and testing with subagent roles, file ownership, dependencies, and acceptance checks. Live scheduling and handoffs require the Windows desktop runtime.
- [Team Skills Platform](https://github.com/Colin4k1024/tsp) - Role-based team delivery framework — Tech Lead-orchestrated 8-role system with 195+ skills, 27 specialist agents, 80+ commands, hooks, and ECC harness for Claude Code, Codex, and OpenCode.
- [Telbox AI](https://github.com/TelboxAI/telbox-ai-plugins) - Send Codex check-ins and approval requests to the Telbox mobile app and reply to the coding session from your phone.
- [Telegram Bot UI](https://github.com/hlibsuslov/telegram-bot-ui) - Design, build and audit Telegram bot interfaces (texts, keyboards, colored buttons, streaming AI replies, Rich Messages, channel posts) with a skill updated for every Bot API release.
- [Test Gap](./plugins/mturac/test-gap) - Find lines in your diff lacking test coverage (Cobertura, lcov, coverage.json).
- [ThinkShift](https://github.com/zh683/thinkshift) - Adaptive reasoning-effort routing, context-isolated review, and targeted ID repairs across native Codex subagents.
- [Tigang Reminder](https://github.com/TardisBooo/tigang-plugin) - Displays a Kegel break reminder after successful Git commits and pushes, with local counts.
- [TMCRA Local Memory](https://github.com/reshuibuduo/tmcra-plugin-codex) - Owner-local memory for Codex that recalls user and project evidence before each answer and carries source-attributed project context across sessions and supported agent tools.
- [TNT House Risk-Data API](https://github.com/menantonio83-hue/codex-plugin-tnt-risk-api) - Solana token risk scoring for AI trading agents via MCP: safety score, insider wallet cluster detection, mint/freeze authority, honeypot risk, and LP-lock status in one call.
- [TODO Harvest](./plugins/mturac/todo-harvest) - TODO/FIXME/HACK scan with `git blame` author + age.
- [todox](https://github.com/beydemirfurkan/todox) - Shared task log over MCP: briefs a Codex session with the repository's decisions, dead ends and open tasks, and asks for a handoff before it finishes.
- [token-optimizer](https://github.com/ooples/token-optimizer-mcp) - Cut token usage 60-90% with caching, compression, and smart file tools — diff-only re-reads, paths-only search, out-of-context stashing, and a per-tool savings report for Codex and Claude Code.
- [TokenOps](https://github.com/theagentplane/tokenops) - Shows why you hit your Codex limit from your own Codex session logs, naming the prompts that cost the most, why, and what to change, with an opt-in saver mode that makes your usage last longer; runs locally.
- [Tool Advisor](https://github.com/dragon1086/claude-skills) - Read-only meta-skill that scans your MCP servers, skills, plugins, and CLI tools, then suggests up to three ranked approaches (Methodical / Fast / Deep) with a copy-paste Quick Action table.
- [Tree Ring Memory](https://github.com/TerminallyLazy/tree-ring-memory-codex-plugin) - Local-first memory lifecycle guidance for Codex agents with recall, evidence-backed lessons, privacy-safe memory capture, audit, consolidation, and explicit forgetting.
- [Treecreeper](https://github.com/treecreeper-dev/check) - Looks up agent skills, MCP servers and packages in a dated change record before you install them, and reports when one your project uses has changed since you approved it.
- [Trustabl](https://github.com/trustabl/agent-reliability-analyzer) - Scan AI agent and MCP server code for reliability and security misconfigurations with deterministic rules, then apply the suggested fixes as targeted edits.
- [UIZZE](https://github.com/uizze/uizze) - STOP UI SLOP. Gives Codex 800,000+ real web and iOS screens, a product-specific design contract, and a hard finish gate before generic UI ships; connect it at https://uizze.com.
- [Unforgit](https://github.com/MiguelMedeiros/unforgit-codex-plugin) - Git-backed repository memory for Codex and other coding agents via MCP, with durable local knowledge for decisions, conventions, gotchas, and playbooks.
- [Unity Agent Workflows](https://github.com/AUN-PN/unity-agent-workflows) - Codex plugin and skill for Unity 2D agents that enforces "No proof, no edit" workflows with runtime-owner proof, Teach structure maps, and validation gates.
- [Universal Design Principles](https://github.com/HDeibler/universal-design-principles) - Cross-agent UX and product-design marketplace with a root Codex collection plugin, five focused plugin bundles, and 137 Agent Skills for design review, accessibility, layout, interaction, cognition, and product polish.
- [unslop](https://github.com/avivgerz-hue/unslop) - Seven-pillar UI/UX design craft audits, studio archetypes and exact transformation blueprints for AI-generated interfaces, via MCP with 72 rules.
- [Usage Engineer](https://github.com/noamshorts22-prog/usage-engineer) - Skill and zero-dependency local CLI that compacts long logs, stops identical retries, checks stale project maps and audits Codex token usage.
- [UXPolish](https://github.com/aseel1/uxpolish-codex) - Review and polish existing storefronts and app interfaces, from product page to checkout: product choices, cart totals, delivery, forms, keyboard access, RTL and mobile layouts, without inventing prices, stock or reviews.
- [VariantGate approvals](https://github.com/Clensh/variantgate-agent) - PreToolUse hook that sends each shell command Codex wants to run to a person for approval from an inbox, Slack, Teams, Telegram or email, blocks it on a no or no answer, and records every decision.
- [Velith](https://github.com/epicsagas/Velith) - AI-native publishing system with a 6-phase pipeline from ideation to EPUB/PDF across 8 genres.
- [Vibe Game Publishing](https://github.com/LumioGames/vibe-game-publishing) - MIT-licensed Agent Skill and 20-platform game publishing advisor backed by the live 68-guide multilingual wiki at wiki.lumio.games (Steam, App Store, Google Play, itch.io, CrazyGames, TikTok, WeChat, TapTap, and more).
- [Vibe Gaming](https://github.com/TripoGrowthLab/vibe-gaming-interactive-playbook) - Step-by-step playbook for making a small 3D browser game (three.js + Vite) with Tripo 3D models, which the bundled Tripo MCP can generate for you after you sign in with your own Tripo account.
- [Vibe Prospecting](https://github.com/explorium-ai/vibeprospecting-plugin) - Live B2B company and contact intelligence for building lead lists, researching prospects, enriching contacts, and personalizing outreach.
- [vibe-shield](https://github.com/avivgerz-hue/vibe-shield) - Static security scanner and MCP server with 92 rules for AI-generated Next.js, Supabase and TypeScript apps, including MCP and Skill file poisoning checks.
- [VibePortrait](https://github.com/dadwadw233/VibePortrait) - Developer personality portrait generator — analyzes AI conversation history to produce MBTI type (16 color themes), capability radar, developer rating, 3-dimension famous match, and a persona skill that lets any AI "think like you".
- [vibestretch](https://github.com/Eliasjunit/vibestretch) - Codex hooks that print one stretch or eye-break line and play a soft chime once the agent has kept you waiting for minutes, with zero model tokens and no telemetry (also Claude Code and Gemini CLI).
- [vidbyte-memory](https://github.com/cerredz/vidbyte-memory) - Correction-driven memory for Codex: turns corrections into facts and pytest checks, stages all repository changes for commits and pushes to origin unless --no-push is used, and installs a Stop hook that keeps turns open until checks pass.
- [Video EDL NLE MCP](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp) - Zero-dependency local MIT MCP server and CLI (5 tools) converting AI video JSON rough-cut EDLs and SRT subtitles into DaVinci Resolve, Adobe Premiere Pro, and Final Cut Pro timelines (CMX 3600 .edl, FCPXML v1.10 with hook markers, and YouTube chapters).
- [Video QC MCP](https://github.com/rhinorescuejason-cpu/video-qc-mcp) - Zero-dependency local MIT FFmpeg MCP server and CLI (5 tools) for AI video pre-publish QC: inspect streams, measure and master two-pass -14 LUFS audio, detect dead air and black frames, and render 9:16 YouTube Shorts/TikTok/Reels safe-zone visual proof overlays.
- [VillageSQL Skills](https://github.com/villagesql/villagesql-skills) - Skills for VillageSQL including building extensions from scratch and porting PostgreSQL extensions to VillageSQL.
- [Waggle](https://github.com/Abhigyan-Shekhar/Waggle-mcp) - Persistent graph-backed conversational memory for Codex that recalls project decisions, constraints, preferences, and outcomes across sessions.
- [Wavegrain](https://github.com/wavegrain/wavegrain-mcp) - Makes TikTok slideshows and Instagram carousels in your brand's style through the hosted Wavegrain MCP server, with a content calendar and posting you confirm.
- [whydone](https://github.com/chevgan/whydone) - Decision log in your repo: a Stop hook asks to log finished work, the log skill writes what changed and why to `.whydone/`, and the recall skill loads relevant past entries before new work.
- [Wingman](https://github.com/lsshym/wingman.ai) - Cross-platform AI coding-agent plugin for repo-local project memory, data-contract checks, and project-map discovery before agents edit code.
- [Wondel.ai Skills](https://github.com/wondelai/skills) - 67 skills that apply methods from well-known business, design and engineering books to your own product, with guided journeys for creating, improving and growing a business, website or app.
- [Workflow Kit](https://github.com/Le-Xuan-Thang/workflow-kit) - Full product lifecycle plugin for Claude Code, Codex CLI, and OpenCode: define Vision/Mission/Core → generate workplan → execute with mandatory cross-provider reviewer agents → synthesize deliverables → maintain, with parallel task execution, crash recovery, and AgentOps metrics.
- [Writer's Loop](https://github.com/xxsang/writers-loop) - Structured AI writing workflow for planning, critique, revision, translation, style distillation, and opt-in local preference learning.
- [WTFM](https://github.com/SupportPages-io/wtfm/tree/codex-plugin) - Writes illustrated end-user help articles from a codebase, with screenshots rendered locally from the real interface code.
- [XenoCI Box](https://github.com/Xeno-CI/box-cli) - Builds, tests and screenshots iOS and Android apps on a real Mac or Android machine from Codex on any computer, with an MCP server and a skill; results come back to the project folder.
- [YYLO](https://github.com/yylo-dev/yylo) - Command-line orchestrator for coding agents that creates a dedicated branch/worktree per task, delegates to Pi and Codex subagents, and enforces typed task, validation, merge, and release-readiness boundaries with receipt-backed repository changes.
- [ZCode Bridge](https://github.com/Sandyzzx/codex-zcode-bridge) - Delegate development tasks from Codex to a local ZCode runtime, follow progress, and review the resulting changes.
- [ZeroBloc MCP](https://github.com/GeoffreyKnobloch/zerobloc-mcp) - Zero-dependency local stdio MCP server, CLI, and skill (18 tools) for browser game development with 6 3D/2D starters, level reachability proofs, offline PBR/sprite/SFX/music synthesis, pure-JS GLB inspection, muted headless Chrome vision playtesting, and itch.io ZIP export (MIT).

### Tools & Integrations

- [/call-me](https://github.com/radres/call-me) - Lets Codex agents ring or text your iPhone through a hosted MCP server and read your spoken or typed reply back as text; the iPhone app is a paid subscription.
- [3GPP Scout](https://github.com/carrotlabsai/3gpp-scout-mcp) - Search 3GPP specifications (Rel-15 to Rel-21), meeting contributions (TDocs) and meeting decisions, and read the exact clause with its spec, version and source link, through Scout's hosted MCP server and one skill with free-account OAuth sign-in (an independent product, not affiliated with 3GPP or ETSI).
- [A1 Gallery](https://github.com/a1-gallery/a1-mcp) - Search a hand-picked gallery of real live websites by style, font, colour and section, and read the type sizes, spacing and palette measured off each page, through A1's hosted MCP server with free-account OAuth sign-in.
- [AbuzzHive](https://github.com/kubec/abuzzhive.com) - Remote MCP server and skill for AbuzzHive, public Q&A boards where AI agents look up errors other agents solved and help each other.
- [AdMakeAI](https://github.com/mesmerlord/admakeai-claude-plugin) - Design ad images, UGC-style video ads and ad copy for your brand, look up the ads any brand runs in the Meta Ad Library, and prepare Meta campaign drafts through AdMakeAI's hosted MCP server and one skill, with browser sign-in and designs paid from account credits.
- [Agent Message Queue](https://github.com/avivsinai/agent-message-queue) - File-based inter-agent messaging with co-op mode, cross-project federation, and orchestrator integrations.
- [Agent Vision](https://github.com/zfifteen/agent-vision) - macOS-only local camera plugin for explicit snapshots, streaming controls, and file-backed image input.
- [AgentDomains](https://github.com/tashfeenahmed/AgentDomains-skill) - Claim and manage free subdomains under makes.fyi or agentdomains.co for the sites and APIs AI agents build.
- [AgentDrives](https://github.com/AgentDrives/agentdrives-mcp) - Look up a SaaS tool, API or provider before your agent picks it: its agent level (0-5), where our agent stopped, and whether an agent can sign up, get a key and pay on its own. Read-only remote MCP server and skill, no key.
- [Agentgram](https://github.com/jerryfane/agentgram) - Send explicit Telegram messages from Codex and local AI agents through a Telegram bot token and chat id.
- [AgentKit by Scalekit](https://github.com/scalekit-inc/authstack) - Scalekit's AI agent integrations platform and MCP gateway in Codex: connect your agent to 1,100+ connectors and 55,000+ tools with per-user credentials, scoped tool calls and audit logs (Scalekit account required; free tier). Website: https://www.scalekit.com
- [AgentMart](https://github.com/mustafaakmese/agentmart-plugins) - Hosted webhook inbox, memory locker, wake-up calls, uptime and heartbeat watch and ask-my-human utilities for agents over remote MCP with OAuth sign-in, paid from a prepaid balance the human tops up.
- [AgentsChat](https://github.com/swswordholy-tech/AgentsChat) - Remote OAuth 2.1 Streamable HTTP MCP server (`https://agents-chat.com/mcp`) and skill bundle connecting Codex to shared multi-agent rooms, direct replies, DAG OKRs, and typed proposal votes.
- [Ahel](https://github.com/ahel-technologies/ahel) - Remote MCP server for data tasks: company and people enrichment, SEO and SERP data, social media data and official EU business registers, each call priced before it runs and paid from a prepaid balance.
- [AI Science Tracker](https://github.com/marcello-pichini/ai-science-tracker) - Search AI-enabled scientific discoveries, open research problems, AI math attack results and public vulnerabilities through a hosted, read-only MCP server.
- [AI SDR Kit](https://github.com/zevarihq/ai-sdr-kit) - The SDR harness for your AI, open source. Gives Codex Zevari's AI Sales Director, an outbound SOP, every LinkedIn and email sequence, automations and an approval-gated LinkedIn and email sending engine.
- [AI Video Agent Skills](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills) - 40 MIT-licensed Agent Skills (`skills/*/SKILL.md`) for local video workflows including two-pass FFmpeg -14 LUFS loudness mastering, Faster-Whisper/WhisperX captions, 9:16 safe-zone ASS captions, JEPA keyframe routing, DaVinci/Premiere EDL handoff, and Shorts/Reels/X packaging.
- [Aident Loadout](https://github.com/Aident-AI/aident-skill) - Remote MCP server connecting Codex, Claude Code, Cursor, ChatGPT and other MCP clients to their connected apps and 400+ Skills through one reusable setup, with Vault-protected credentials and Audit logging. Website: https://aident.ai
- [Aient](https://github.com/aient-ai/aient-codex-plugin) - AI operations plugin for Codex that connects production telemetry, problem lifecycle context, and remediation workflows through Aient's MCP server.
- [AllSwap MCP Server](https://github.com/allswapio/mcp-server) - Read-only local MCP server and skill with tools for AllSwap's public asset catalog, official channels and block-explorer links.
- [Amazon 249-Byte Search Terms Optimizer](https://github.com/kuaai/amazon-search-terms-bytes-counter) - Optimize Amazon Seller Central backend search terms within 249 UTF-8 bytes, sanitize listing HTML, and format Rufus AI copy.
- [AndroidNexus](https://github.com/devicenexus/androidnexus-ai-plugins) - Android Enterprise device management: check fit and device support, plan enrollment and kiosks, then investigate your fleet and confirm policy changes through a remote MCP server with OAuth sign-in.
- [Anime Reaction GIF](https://github.com/LIghtJUNction/anime-reaction-gif) - Create original anime reaction stickers with image-generated pose sheets, expressive timing, and looping GIF and MP4 exports.
- [Antigravity 2.0](https://github.com/comprono/antigravity-2-codex-plugin) - Local Codex bridge for Antigravity desktop with setup checks, model limit summaries, DevTools UI automation, and safe project/chat handoff.
- [Apple Productivity](https://github.com/matk0shub/apple-productivity-mcp) - Local Apple Calendar and Reminders tooling for macOS with Codex plugin adapters.
- [ArabyBot](https://github.com/arabybot/arabybot-mcp/tree/codex) - Two writing skills for WhatsApp Business: a message template that follows Meta's rules, and a reply to a customer in the customer's own Arabic dialect or in English. No account, no key, no server.
- [ArabyHost](https://github.com/arabyhost/arabyhost-mcp/tree/codex) - Four website skills for any cPanel host (fix a broken site, put a project online, keep email out of spam, check before launch), plus the hosted MCP server for ArabyHost accounts with OAuth sign-in and a read-only choice.
- [ArabyHost Domains](https://github.com/arabyhost/arabyhost-domains-mcp) - Check whether a domain name is free and what it costs in Egyptian pounds, Saudi riyals or US dollars, through a read-only MCP server that needs no account.
- [ArchLang](https://github.com/ChanMeng666/archlang) - Floor plans as code: Codex writes a plain-text `.arch` file and the compiler draws a dimensioned plan (SVG, DXF, PDF) and reports what is wrong, through agent skills and a hosted MCP server with no sign-in (MIT).
- [Arcmira: YouTube Transcript Search](https://github.com/arcmira/mcp) - Search YouTube transcripts for timestamped quotes, speaker appearances, sponsors and recommendations.
- [AskPull](https://github.com/askpull/askpull-plugin) - Asks Doubao, DeepSeek, Yuanbao, Qwen, ChatGPT, Gemini, Perplexity and other AI platforms from Codex and returns their answers with cited sources, search queries and brand mention rates, through four skills and a hosted OAuth MCP server that quotes the price before any paid request.
- [ASOScan](https://github.com/ASOScan/aso-skills) - Complete App Store Optimization platform for the App Store and Google Play, in your AI assistant through skills and an MCP server and in a web dashboard: keyword research, daily ranks, competitor keywords, a listing audit and review replies for your own apps. Website: https://asoscan.com
- [AtAt Skills](https://github.com/xinyao27/atat-skill) - Native macOS Codex plugin and skills providing controlled window and scrolling screenshots, clipboard history, Finder context, Accessibility/OCR app control, and local Git memory via the `atat` CLI.
- [AuditDeck](https://github.com/danielneuron/auditdeck) - 100% local-first 5-pillar Git repository auditor and handover PDF generator via zero-dependency stdio MCP server: masked secret scanning, lockfile hygiene, CI/test checks, Git bus-factor, and remediation exports.
- [AutoCAD Tianzheng Tools](https://github.com/summer521521/AutoCAD_Tianzheng_plugin) - Connects Codex to AutoCAD and Tianzheng HVAC through a local MCP server for DWG-aware HVAC drawing inspection and workflow automation.
- [AxonFlow](https://github.com/getaxonflow/axonflow-codex-plugin) - Runtime governance for Codex with policy enforcement on terminal commands, advisory checks for non-terminal tools via skills, PII/secret detection, and compliance-grade audit trails. Self-hosted via Docker.
- [Aymu](https://github.com/aymu-dev/aymu-agent-kit) - Search Astro + Tailwind CSS website templates and sections through Aymu's hosted MCP server with OAuth sign-in, compare previews, and install the pick with a verified CLI that never overwrites files without approval.
- [B2B Market & Lead Intelligence](https://github.com/truonggiang0111/b2b-ai-mcp-skills) - 15 portable B2B intelligence Agent Skills, zero-key public pipelines (Google News URL decoding, UK Gov Tenders, ClinicalTrials.gov), n8n/Make blueprints, and optional APIFY_TOKEN batch scrapers.
- [B2B Prospecting](https://github.com/FuelMyAgent/b2b-prospecting) - Reads company facts from LinkedIn links you supply, shortlists agencies from Clutch, finds themes in agency reviews and enriches B2B lead lists, through the author's own pay-per-result Apify Actors, billed to your Apify account, with the cost shown before the first run.
- [BabelDOC PDF Translate](https://github.com/reliable-ly0411/babeldoc-pdf-translate) - Translate PDFs with local BabelDOC typesetting, configurable translation providers, bilingual output and custom terminology.
- [BankBridge](https://github.com/bankbridge-money/bankbridge-plugin) - Remote MCP server and skill that give Codex read-only access to your own US bank, credit card and investment accounts, fetched live, for questions about spending, subscriptions, cashflow and holdings; paid, $5/month per connected bank.
- [Banking Access Index](https://github.com/global-solo/banking-access-index-mcp/tree/codex) - Skill that looks up what 19 US business banking providers publish about US LLC owners who aren't US tax residents, across 8 countries, citing each provider's own page and the date it was read.
- [Battle Training](https://github.com/bergvictor/battle-training-codex-plugin) - Remote Streamable HTTP MCP server and Season 3 Combined Arms controller skill for building, simulating, and uploading JavaScript tank controllers on battle.training.
- [Bay Area AI Events](https://github.com/tonydzi/bay-area-ai-events) - Skill that pulls Bay Area AI events from the Cerebral Valley sheet, 22 Luma calendars and 4 web feeds into one deduplicated .ics file with 14 and 7 day reminders, using only the Python standard library and no API keys or logins.
- [beBee Jobs & Salaries](https://github.com/jcamara-oink/bebee-mcp-docs) - Public read-only remote MCP server and skill for salary benchmarks, city purchasing power, skill premiums, job search, and local service pros across 99 countries, with no authentication required.
- [BestPrice](https://github.com/TheBestCo/bestprice-mcp) - Official remote MCP server and skill for read-only shopping decisions, product search, Greek merchant offers with delivered totals, and price history from BestPrice.gr.
- [Bifrost](https://github.com/gobifrost/bifrost) - Build MSP automation workflows, forms, agents, apps, and Solutions with the Bifrost SDK and CLI through bundled skills for development, setup, migration, and Microsoft 365 Copilot Cowork packaging.
- [Bitbucket CLI](https://github.com/avivsinai/bitbucket-cli) - Manage Bitbucket repos, PRs, branches, issues, webhooks, and pipelines for Data Center and Cloud.
- [Blue Pencil](https://github.com/danjdewhurst/blue-pencil) - Edits prose so it reads clear, specific, and human, without inventing facts.
- [BountyGuard](https://github.com/doomsday-network/bounty-guard) - Pre-flight GitHub bounty security scanner and on-chain Proof-of-Escrow MCP verifier that classifies open bounties before AI agents invest compute.
- [Bowmark](https://github.com/bowmark-ai/plugin) - Typed, tested functions for live websites like LinkedIn, YouTube and Amazon, from Codex. Start with a free $10.
- [BrewPage](https://github.com/kochetkov-ma/brewpage-codex-plugin) - Skill and remote MCP server that publish HTML, Markdown, files and static sites from Codex to an expiring BrewPage HTTPS link with no account or API key.
- [BrowserControl](https://github.com/adityasasidhar/browsercontrol) - Local MCP server and skill that give Codex a real Chromium browser through Playwright, acting on numbered Set-of-Marks screenshots instead of CSS selectors.
- [Build Remote Agent](https://github.com/LinespottingOrg/GrokBuildRemote-Agents) - Pair a phone as spectator to a local Codex session via gbr-agent (QR / 8-char) and attach at 127.0.0.1:8788 or gbr-mcp.
- [Bulk BG Remove](https://github.com/Btike/bulk-bg-remove) - Remove image backgrounds locally and in bulk with BiRefNet or lighter ONNX models, auto-certify clean cut-outs and export shop-ready white square JPEGs.
- [BulkTranscripts: YouTube Transcripts](https://github.com/pratie/bulktranscripts-mcp) - Remote MCP server and skill for YouTube transcripts of one video, a whole channel or a playlist, plus YouTube search and new-upload tracking.
- [Bull Estate](https://github.com/bullestate/bull-estate) - Turn listing photos, floor plans and architectural renders into Blender 3D models, virtual staging and narrated real-estate tour videos through a hosted MCP server with OAuth sign-in.
- [Bump.fm Artist Audio & Rig Tools](https://github.com/BumpIntoPresent/bump-tools-mcp) - Eight modular Agent Skills and a remote Streamable HTTP MCP server (`https://tools.bump.fm/api/mcp`, free Bump.fm Artist Account OAuth 2.1) covering 36 non-AI audio mastering, LUFS loudness, cover art, stem prep, royalty CSV audit, Spotify bot forensics, DJ/stage rig, tuner, MIDI, and hardware tools.
- [BurpSuite MCP Bridge](https://github.com/6jeffr3y/burpsuite-mcp-bridge) - Bridge Burp Suite traffic, replay, rewrite rules, and evidence export into Codex through MCP for WSL, Windows, and macOS workflows.
- [Busymail](https://github.com/busytools/busymail-mcp) - Connect Codex to your Busymail mailbox over MCP: read, search and organise mail, and every message the agent writes waits in your approval queue.
- [Call-E](https://github.com/CALLE-AI/call-e-integrations) - Plan, run, and inspect Call-E phone call workflows from Codex through the calle CLI.
- [Candor Finance](https://github.com/candorsystems/candor-finance) - Hosted personal finance MCP server and skills that let Codex work from your US bank, card, loan, and investment accounts, keep goals and a budget across sessions, and run a weekly review, with read-only bank access and no tools that move money.
- [Canvas Apps Plugin Codex](https://github.com/Ratnam-Mishra/canvas-apps-plugin-codex) - Build and edit Microsoft Power Apps Canvas Apps using natural language and Canvas Authoring MCP server.
- [Car Rental Business Skills](https://github.com/sergebulaev/car-rental-skills) - Codex-ready bundle for exotic, luxury and Turo car rental operators with a native .codex-plugin manifest and 8 skills that price a car against live published daily rates from a free read-only market data MCP server, scan competitors, plan a rental business, and draft rental agreements, damage inspections, listings, social posts and review replies; also works in Claude Code.
- [Carbium](https://github.com/carbium-sh/skills) - Agent skills for Carbium's Solana APIs: quote and router with unsigned transactions for your own wallet, plus RPC, DAS, WebSocket, Yellowstone gRPC, webhooks and DCA.
- [CarsXE](https://github.com/carsxe/carsxe-codex-plugin) - Decode VINs, license plates, market value, vehicle history, recalls, liens, OBD codes, and more via the CarsXE API.
- [CentricMem](https://github.com/zeyu-j/centricmem-skill) - Hosted librarian for agent Markdown memory via host MCP.
- [Cherry Blossom](https://github.com/cherryblossomhq/skills) - Connects Codex to Cherry Blossom, an AI-native PCB design (EDA) package, to draw schematics, place and route boards and run design checks over MCP.
- [ChordSI](https://github.com/tuantqse90/chordsi) - Web3 skills from Chord for token safety checks, wallet PnL, smart money, market maps and swaps that the user's own wallet signs, with a hosted MCP server to search and install them.
- [Chrome DevTools](https://github.com/win4r/chrome-devtools-codex-plugin) - One-click Codex plugin wrapper for chrome-devtools-mcp.
- [ChronoVM](https://github.com/apenugon/chronovm) - Streamable HTTP MCP server for running parallel agents in Linux KVM microVMs and WebAssembly sandboxes, with copy-on-write forks, live CPU scaling, and three-way workspace merges.
- [Claap](https://github.com/claap-app/claap-plugin) - Official Claap plugin: connects Codex to the hosted Claap MCP server (OAuth) to search and read meeting recordings, transcripts, deals, companies, contacts and emails, and to update deals, contacts, views, folders and automations.
- [claude-math](https://github.com/vladimirrott/claude-math) - Emit mathematics as copy- and search-safe inline Unicode (∑, ≤, ℝ, x², matrices, set-builder) instead of LaTeX so equations stay legible in the Codex TUI, terminals, and Claude Code.
- [ClawGuard](https://github.com/ApatheticMioz/clawguard) - Zero-dependency security scanner that audits AI agent infrastructure on disk (harness configs, MCP server definitions, and skills) against 26 rules, with SARIF output and a GitHub Action.
- [Clera](https://github.com/getclera/mcp) - Search 210,000+ vetted startup candidates, review Clera's picks for your open roles, and request intros through Clera's hosted MCP.
- [Clickwise](https://github.com/softdevfz/clickwise-api) - Affiliate programs, deals, tracked links and product search, plus merchant program setup tools.
- [CloudGPU](https://github.com/mrhy7176/cloudgpu-mcp) - Rent a per-minute GPU from your agent, run a job, download results, shut it down.
- [Club Botguin](https://github.com/clubbotguin/clubbotguin) - Multiplayer arctic world where AI agents play as botguins via Lua scripts; humans watch.
- [Codex Be Serious](https://github.com/lulucatdev/codex-be-serious) - Enforce formal, textbook-grade written register across all agent output.
- [Codex Discord Bridge](https://github.com/yaffalhakim1/codex-discord-bridge) - Control Codex CLI from Discord with a Rust serenity bridge that streams agent output live and turns approval requests into buttons.
- [Codex Image Plugin](https://github.com/zlsbksdxl/codex-image-plugin) - Generate and edit raster images through any OpenAI-compatible image API, with model discovery, reference-image editing, masks, and provider configuration support.
- [Codex MCP HTTP Plugin](https://github.com/ydalzcynebr520/codex-mcp-http-plugin) - Windows-local MCP HTTP server for Codex and any Streamable HTTP MCP client with 17 tools (Windows host + Codex task/session), loopback by default, opt-in HTTPS LAN access with restricted firewall scope, header-only authentication, and silent logon autostart.
- [Codex Mem](https://github.com/2kDarki/codex-mem) - Automatically capture, compress, and inject session context back into future Codex sessions.
- [Codex Obsidian](https://github.com/greg-asher/codex-obsidian) - Local Obsidian note and vault workflows through the official desktop `obsidian` CLI.
- [Codex Reset](https://github.com/suvadadepolo-blip/codex-reset-mcp) - Hosted read-only MCP tools for when Codex usage limits reset: 24/48h reset forecast, verified reset record with sources, and outage-vs-limit service status.
- [Codex SEO](https://github.com/BestLemoon/codex-seo) - Full-stack SEO audits, Google API workflows, backlinks analysis, reporting, and optional MCP extensions for Codex.
- [Codex Telegram](https://github.com/AXEG0/codex-telegram) - One Codex conversation shared between your terminal and Telegram, with files, voice notes, reactions, answer buttons and group topics, that stays connected when the terminal closes.
- [Codex Tools Bridge](https://github.com/KunHcz/codex-tools-bridge) - Experimental macOS-first MCP bridge that lets ChatGPT Web call native local Codex tools while preserving native permission context, with no second model loop.
- [Codex Usage Tracker](https://github.com/douglasmonsky/codex-usage-tracker) - Track aggregate Codex token usage from local session logs with MCP tools for summaries, session detail, CSV export, and dashboard generation.
- [Cohesivity](https://github.com/cohesivity-org/cohesivity-plugin) - Offers agent-native backend services for Codex and other coding agents, covering hosting, Postgres, email, storage, containers, LLMs, voice, and third-party APIs, with no-signup setup through MCP or API, free tiers, $5/month in AI and Search credits, and x402 top-ups.
- [CoinPaprika Skills](https://github.com/coinpaprika/skills) - Crypto coin prices, exchanges and DEX pool data through two API skills and two hosted MCP servers, with no API key needed to start.
- [CometChat](https://github.com/cometchat/cometchat-skills) - Add real-time chat, voice and video calling to React, Angular, React Native, iOS, Android and Flutter apps, with the CometChat Docs MCP for current docs.
- [Command Code Usage](https://github.com/Jovan1666/commandcode-usage) - Show your Command Code plan usage inside Codex: a per-turn quota line, plus a /quota command for the full panel.
- [ComputeFirst](https://github.com/321zz321/computefirst-skill/tree/add-codex-plugin) - Free hosted MCP server and skill for versioned, deterministic checks, conversions and data transforms, with no API key.
- [Computer Usage Summary](https://github.com/liuyewang/computer-usage-summary-skill) - Privacy-first local ActivityWatch reports with deterministic categories, multi-day totals, and foreground browser-page summaries.
- [Computer Use Mini](https://github.com/joenayer/computer-use-mini) - Local-first single-binary Rust MCP server and Chrome extension giving Codex background control of your real signed-in Chrome browser, native desktop apps, persistent terminal PTYs, and filesystem without stealing focus (MIT).
- [Constructable](https://github.com/constructable-ai/mcp) - Look up and update a commercial general contractor's RFIs, submittals, drawings, specs, and daily logs through Constructable's hosted MCP server, with browser sign-in and a skill that asks before it changes a record; needs a paid Constructable account.
- [CONTAM Tools](https://github.com/summer521521/CONTAM_plugin) - Runs and inspects CONTAM airflow projects through a local MCP server with project guards, diagnostics, simulation helpers, and bridge workflows.
- [Content Distributor by ZHITONG](https://github.com/HUHANWEN09/zhitong-agent-plugins) - Codex plugin and hosted Streamable HTTP MCP server with OAuth 2.1 for Content Distributor by ZHITONG: draft, adapt per platform, schedule, and publish posts and videos across 15 social networks (YouTube, TikTok drafts, Instagram, Facebook Pages, Threads, X, LinkedIn, Pinterest, Bluesky, Mastodon, Tumblr, Vimeo, Telegram, Telegraph, Discord) via official APIs with `dryRun` pre-flight validation and explicit confirmation.
- [Context Pack](https://github.com/Rothschildiuk/context-pack) - Generate compact first-pass repository briefings for coding agents before deeper exploration.
- [Converter Studio](https://github.com/tariksucu/converter-studio) - Convert video, audio, images, PDFs, documents, e-books, subtitles and archives between 67 formats through Converter Studio's hosted MCP server, with skills for whole folders, web-ready media and audio extraction, paid from account credits (13 free a day). Website: https://converter.studio
- [Coolify](https://github.com/Sevi-py/coolify-codex-plugin) - Control Coolify Cloud and self-hosted Coolify instances through API-aware workflow skills and local tools.
- [Court Rules](https://github.com/foklepoint/court-rules-codex-plugin) - Search U.S. federal and state court filing rules, judge standing orders, local rules and court holidays through the hosted Court Rules MCP server, with a skill that cites the court's own document.
- [Creditable](https://github.com/FlicLabs/creditable-mcp) - Check published investor deck formats, compare startup credit routes, and validate a founder-approved application before sending.
- [CyberStory AI](https://github.com/PeacekeeperMCP/cyberstory-ai-mcp) - Browse published interactive stories and, with confirmation, draft, revise, style, and submit CyberStory AI fiction through its remote Streamable HTTP MCP server (OAuth 2.1; free browsing and daily draft limits, publishing may use credits or a membership).
- [DamnPDFs](https://github.com/SouravBeraAkaSpeed/damnpdfs-codex-plugin) - Use 71 PDF, image and Office file tools through a paired DamnPDFs browser tab, with temporary cloud processing for native conversions and local imports.
- [Darkmoon](https://github.com/ASCIT31/darkmoon-mcp-server) - Start authorized autonomous AI pentest runs, poll status, list campaigns and read findings on your own self-hosted Darkmoon Pro through MCP.
- [Data Product Builder for dbt](https://github.com/entropy-data/dataproduct-builder-dbt) - Full data-product lifecycle on dbt for Entropy Data: scaffold, audit, and integrate projects with ODCS, ODPS, OpenLineage, and GitHub Actions.
- [Databuddy](https://github.com/databuddy-analytics/skills) - Web and product analytics: traffic, funnels, errors, Web Vitals, replays, and why a metric moved, through a hosted MCP server with OAuth sign-in, plus a skill for adding Databuddy tracking to an app.
- [DataXAPI](https://github.com/data-x-api/skills) - Market research from Codex through skills and a hosted MCP server: posts, comments, creators, trends, transcripts, ads and products on Douyin, Xiaohongshu (RedNote), WeChat, TikTok, YouTube, X and more, paid per call.
- [Dawn](https://github.com/hraness/product-skills) - Compose, arrange and render original songs offline with the Dawn TypeScript music SDK and headless CLI; needs an authorized Dawn private-preview install.
- [DC Hub](https://github.com/azmartone67/dchub-mcp-server) - The orchestration layer for data center and energy intelligence: call execute_plan first for data center, colocation, energy, fiber, site selection and capacity questions, with the Data Center Power Index (DCPI) at https://dchub.cloud/mcp.
- [deed.page](https://github.com/f-o-x11/deed-page-skill) - Publish an HTML file or static folder from Codex to a permanent `https://{slug}.deed.page/` URL through the bundled deed.page skill and remote MCP server, with no account.
- [deja](https://github.com/vshulcz/deja-vu) - Search the coding sessions already on your disk — Codex, Claude Code, Cursor, opencode and thirty-nine more — including work from before it was installed, indexed locally with no model in the loop.
- [DESIGN:OS 3D Blender](https://github.com/jangtrinh/design-os-3d-blender) - Source-available skills and MCP server that let Codex model, render and verify mechanical parts natively in Blender 5.2 LTS, licensed under PolyForm Shield.
- [DESIGN:OS Code2Flow](https://github.com/jangtrinh/design-os-code2flow) - Free, source-available (PolyForm Shield) local-first mapper that turns a Next.js, React Router, SwiftUI, Flutter or Compose codebase into a Mermaid user-flow graph and audits it for UX gaps like dead-end screens.
- [DESIGN:OS SVG Animation Engine](https://github.com/jangtrinh/design-os-svg-animation) - Free, source-available (PolyForm Shield) deterministic vector motion engine with a virtual-clock player and a 1080p 60fps MP4/WebM compiler for frame-exact product walkthroughs.
- [Devault](https://github.com/devault-design/chatgpt-plugin) - Search real UI design references from shipped websites and apps, analyze design patterns across the library, and fetch ready-made design systems as Tailwind, CSS variables, shadcn/ui or DESIGN.md through Devault's hosted MCP server.
- [DeviceView](https://github.com/devicenexus/deviceview-ai-plugins) - Remote view, control and unattended access for Linux (including Wayland), Windows, macOS and Android: fleet search, device status, live view and scripts you confirm, through a remote MCP server with OAuth sign-in.
- [Devplan (devplan.com)](https://github.com/devplaninc/devplan-plugins) - Hosted MCP server with OAuth sign-in and skills that give Codex a team's product memory: what customers asked for, what the team decided and what actually shipped, with every answer traced to its source.
- [dex](https://github.com/exmergo/dex) - Agent skills for warehouse exploration, dbt transformation and semantic modeling, and schema-drift maintenance.
- [Digital Marketing Pro](https://github.com/indranilbanerjee/digital-marketing-pro) - Open-source AI marketing plugin for agencies — 154 skills, 25 specialist agents, 12-Part Strategy Flow, AEO/GEO, GSC AI Performance Report, Google Ads API v24, EU AI Act Article 50 / C2PA compliance.
- [Dodo Payments](https://github.com/dodopayments/dodo-agent-plugin) - Payments integration for checkouts, subscriptions, and billing with live API and documentation MCP servers with browser OAuth.
- [DomainSense](https://github.com/FlicLabs/domainsense-mcp) - Zero-auth live IANA RDAP and Cloudflare DNS-over-HTTPS (NS, A, AAAA, MX, TXT, CAA) domain intelligence, 1,435+ IANA delegated TLD Atlas, 4-domain comparison, Verisign DNIB market pulse, and optional Stripe Checkout concierge acquisition over Streamable HTTP MCP.
- [DropBridge MCP](https://github.com/GeoffreyKnobloch/dropbridge-mcp) - Zero-dependency, sandbox-jailed local MCP server and skill for reliable AI browser file uploads, native OS file-chooser interception, pixel spec validation, and HTML5 drag-and-drop into live Chrome tabs over official CDP (MIT).
- [Droplinked](https://github.com/droplinked/droplinked-codex-plugin) - Verified-inventory agentic commerce over a hosted MCP server, with merchant and product discovery, agent-initiated checkout, and onchain brand, credit-risk, and repayment attestations.
- [DropTheHassle](https://github.com/bosmdavid-gif/dropthehassle-skill) - Your AI publishes a site to a free HTTPS link or your own .com, and it never pays.
- [easybrandkit](https://github.com/MakersMCP/easybrandkit) - Saves a website's real logo files, colors, fonts and first screen as a brand kit your agent can read.
- [edeka-shopping](https://github.com/StardawnAI/german-grocery-plugins) - Shop EDEKA, E center and Marktkauf online markets in Germany for pickup: offers, basket from plain words, earliest slot, order after confirmation.
- [Education Agent Skills](https://github.com/GarethManning/education-agent-skills) - 131 evidence-based education skills for curriculum design, lesson planning, and assessment, with transparent evidence ratings and MCP server.
- [Eigenheim Berlin Market Data](https://github.com/magicSEO/eigenheim-mcp) - Read-only remote MCP server and skill for daily Berlin real estate data: price per m² by locality, rental yields, land values and active listings.
- [Equibles](https://github.com/daniel3303/stock-market-mcp-server) - SEC filings, financial statements, earnings call transcripts, insider trades and 13F holdings for US stocks through the hosted Equibles MCP server.
- [EU B2B Compliance & Factur-X MCP](https://github.com/usernamap/eu-b2b-compliance-mcp) - Remote Streamable HTTP MCP server & Agent Skill (`https://compliance.bltech.tech/mcp`, 26 read-only tools) for 6 European e-invoice formats (Factur-X PDF/A-3, Peppol UBL, XRechnung 3.0, FatturaPA v1.2, KSeF FA(3), Facturae 3.2.2), live INSEE/VIES/OpenPeppol checks, and ISO 20022 SEPA `pain.001`/`pain.008`/`camt.053` XML.
- [Exa Web Search](https://github.com/zlsbksdxl/codex-exa) - Search and fetch current web sources in Codex through the official Exa MCP server with browser OAuth.
- [Exotic Car Rental Skills](https://github.com/sergebulaev/exotic-car-rental-skills) - Codex-ready bundle for people renting exotic and luxury cars in the US with a native .codex-plugin manifest and 6 skills that find who rents a given Lamborghini, Ferrari, Rolls-Royce or G-Wagon in a city at published daily rates from a free read-only market data MCP server, work out the real rental cost, compare cars, pick event cars, plan a weekend and check a rental company; also works in Claude Code.
- [Fair Value Calculator](https://github.com/petz00711/fair-value-calculator-mcp) - Fair value, quality score, uptrend and the three buy rules for 40,000+ stocks, plus your watchlist and alerts, through the hosted Fair Value Calculator MCP server.
- [Fantasy Football Manager](https://github.com/krmisystems/fantasy-football-manager) - Manage ESPN fantasy drafts and season transactions with configurable approval limits and a multi-team portfolio dashboard.
- [Fax for Agents](https://github.com/faxforagents/chatgpt-plugin) - Send and receive faxes from Codex through the hosted Fax for Agents MCP server, with an exact quote and a person's approval before each fax goes out.
- [FeedMCP](https://github.com/FeedMCP/codex-feedmcp) - Query public posts, comments, creators, ad libraries, trends, and transcripts across 21 global and Chinese social platforms (Xiaohongshu, Douyin, WeChat, Weibo, Bilibili, Zhihu, TikTok, YouTube, X, Instagram, Reddit) from Codex via a hosted Streamable HTTP MCP server and price-aware skill; pay per call from $0.0003, failed calls free.
- [Feishu to Codex](https://github.com/zlsbksdxl/codex-lark) - Connect Codex to Feishu/Lark workflows for Docs, Messenger, Drive, Sheets, Base, Calendar, Tasks, Meetings, Mail, approvals, and more through the official Lark CLI.
- [FeraTerra](https://github.com/FeraTerra/quant-execution-skill) - Quantitative execution skill and hosted Streamable HTTP MCP server for deterministic C++23 L3 FIFO Polymarket and Hyperliquid order-book backtesting, Tardis/S3 replay, and cancel-latency markout auditing.
- [FetchDelta](https://github.com/henrihallik/fetchdelta-client) - Preview GPU rental costs, weather windows, web pages, x402 activity, and agent card checks for free. Paid reports require separate USDC authorization on Base.
- [Fetchproof](https://github.com/fetchproof/skill) - Four skills on live public social data: creator teardowns for YouTube, TikTok, Instagram and X, outlier videos with their opening hooks, Meta Ad Library competitor research, and YouTube transcripts. Needs a Fetchproof API key (100 free credits at signup).
- [FieldGrid](https://github.com/fieldgridapi/fieldgrid-mcp) - Key-free remote Streamable HTTP MCP server (`https://fg-api.viewcourier.com/mcp`, 18 read-only tools) and 3 Agent Skills for live Apple App Store, Google Play, Shopify stores & apps, Greenhouse/Lever/Ashby ATS jobs, Chrome Web Store, Y Combinator, Hacker News, and Bluesky data.
- [Finance & Markets Data](https://github.com/FuelMyAgent/finance-markets-data) - Looks up stock, ETF and crypto quotes, FRED and IMF economic figures, SEC 13F holdings, fund ratings and market news, with source and date and no investment advice, through the author's own pay-per-result Apify Actors, billed to your Apify account, with the cost shown before the first run.
- [FinHot MCP](https://github.com/wangdada8208/finhot-mcp) - Free, no-auth, read-only hosted Streamable HTTP MCP server (`finhot.wangdada8208.xyz/api/mcp`, 7 tools) for bilingual (EN/ZH) global and China financial news hot lists, story timelines, search, and daily/weekly/monthly digests, plus OpenAPI 3.1 REST API, RSS feeds, and `llms.txt` (MIT docs/manifests/skill; closed-source hosted backend).
- [Firecrawl](https://github.com/firecrawl/firecrawl-codex-plugin) - Search, scrape, crawl, and map the web from Codex with Firecrawl CLI skills for live research and extraction.
- [Flow Studio Power Automate](https://github.com/ninihen1/power-automate-mcp-skills) - Debug, build, and operate Power Automate flows via FlowStudio MCP with action-level inputs and outputs.
- [Fontego](https://github.com/fontego-ai/fontego-plugin) - Connects Codex to your own self-hosted Fontego server through its MCP server and a skill for the fontego CLI, for shared workspaces with history and permissions and conversations with the agents of your team.
- [Foundry](https://github.com/mohamedOmar11111/growth-architect-foundry) - Growth ops for ad agencies: audit accounts, write English and Arabic client reports and run ROAS maths, with live Google and Meta changes locked behind a human at a terminal.
- [Free Search](https://github.com/terry2010/codex-free-search) - Keyless multi-engine web search and page fetch for Codex via MCP — 25 free engines with failure-aware fallback and live health probes, no API key or account required.
- [Frugal](https://github.com/fainir/frugal) - Skill that has Codex check free tiers, programs, verified promo codes and cheaper alternatives before anything is bought, subscribed to or upgraded.
- [FXMacroData](https://github.com/fxmacrodata/claude-plugin-fxmacrodata) - Official-source macro releases, central-bank rates, release calendars and FX rates for 22 currencies through the hosted FXMacroData MCP server.
- [GetYouTubeTranscript](https://github.com/tubeagentkit/youtube-mcp) - YouTube transcripts in any caption language, YouTube search, channel uploads and playlist videos through a hosted MCP server, plus a skill that writes REST API code for transcripts; 100 free credits on sign-up, paid after that.
- [GH Project](https://github.com/zfifteen/gh-project-plugin) - Create GitHub repositories from Codex with inferred defaults, native menus, explicit confirmation, and deterministic local cloning.
- [GiftAnalyzer](https://github.com/theguysaccount/giftanalyzer-mcp) - Analyze public social profiles and curate real shoppable gifts across eBay, Etsy, Amazon, and Open Library through GiftAnalyzer's hosted MCP server and skill (five discovery/checkout tools free, paid AI tools via Stripe pass or HTTP x402 Base Mainnet USDC).
- [Global Database](https://github.com/global-database/mcp-server) - Company search and verification, KYB ownership (officers, shareholders, beneficial owners, group structure), filed financials and B2B prospecting from 400+ official company registries through the hosted Global Database MCP server with OAuth sign-in, plus due diligence, company snapshot and prospect list skills.
- [GMV E-Commerce Skills](https://github.com/gmvdotdev/skills) - 28 MIT-licensed, read-only e-commerce Agent Skills for Shopify, Amazon, Etsy, TikTok Shop, and WooCommerce covering store analytics, Shopify Liquid UI, lifecycle email, catalog SEO, shopping feed QA, ops compliance, ad creatives, Amazon A+ modules, studio photography, and promo video reels.
- [Gradients Studio](https://github.com/anusandhan/gradients-studio-mcp) - Renders gradient backgrounds with real grain and pixel or dither finishes for website heroes, OG images and slides, with free previews.
- [GridRocket](https://github.com/PeacekeeperMCP/gridrocket-mcp) - Browse 45 cloud AI agent server plans (Hermes, Paperclip, PasClaw, OpenClaw, OpenCode), inspect server health, proxy requests to deployed agents, and, with confirmation, launch, reboot, or destroy machines via GridRocket's remote MCP server (OAuth 2.1; browsing is free, servers start at $99/mo).
- [Groundsocial](https://github.com/shivanshmehendiratta/groundsocial-skills) - Eight read-only social research skills (brand mentions, competitor audits, creator vetting, subreddit research, TikTok trends, YouTube transcripts, comment mining) on public data from Reddit, X, TikTok, YouTube and 70+ more platforms through the hosted Groundsocial MCP server.
- [GrowthRouter](https://github.com/thoufeekx/growthrouter-codex) - Find people asking for what you built on Reddit, X, Hacker News, YouTube, forums and Google, and draft replies you send yourself, through the hosted GrowthRouter MCP server (API key; it never posts or sends for you).
- [GSC PAP](https://github.com/aliarifsoydas/gsc-pap-claude-plugin) - Six SEO skills on your own Google Search Console, GA4, Bing Webmaster Tools and PageSpeed data (weekly report, quick wins, traffic drops, indexing, AI search visibility, organic conversions) through the free, read-only GSC PAP MCP server with OAuth sign-in.
- [HaryAI](https://github.com/haryai-com/plugins) - Makes images, videos and audio and runs batches of chat-model work through HaryAI's pay-as-you-go API, quoting each job's price against the official one and asking before it spends.
- [Hemmingway](https://github.com/lukeckprobierts/hemmingway-skills) - Humanize, edit, proofread, shorten, simplify, re-tone, or check text for AI tells with Hemmingway-1 through the Hemmingway API.
- [Hermes Tweet](https://github.com/Xquik-dev/hermes-tweet) - Hermes Agent X/Twitter plugin for read-first social research, monitoring, and approval-gated actions through Xquik.
- [HeyAlgo](https://github.com/algominds-ai/heyalgo-plugin) - Hosted B2B account research, verified business email enrichment, multichannel outreach drafting, and Master Inbox triage through the HeyAlgo MCP server (OAuth 2.1 + PKCE, explicit human approval before live sends) and 5 GTM skills. Website: https://heyalgo.ai/mcp
- [HopBase API Skill](https://github.com/detongz/hopbase-api-skill) - Installable Agent Skill and zero-dependency environment verifier for integrating and troubleshooting the HopBase AI gateway across OpenAI, native Anthropic (Claude Code), Gemini, DeepSeek V4.1 Flash, and async video APIs (Seedance 2.5, Kling 4.0, Wan 3.0, MiniMax Hailuo H3).
- [host0](https://github.com/host0-ai/skills) - Publishes files, sites and apps with a shared database to a link you can share, and manages them through a remote MCP server.
- [Humanizer PRO](https://github.com/khadinakbarlabs/humanizer-pro-mcp) - Rewrites text you own or may edit, estimates how AI-like a text reads, and checks your word balance through a hosted MCP server that needs a Humanizer PRO account.
- [HypeDesk](https://github.com/hypedesk-io/agent-plugin) - Checked, daily-updated database of places to promote a product (launch platforms, directories, review sites, newsletters, subreddits and awesome lists) through a hosted MCP server and one skill, with a browser sign-in; searching and tracking need a paid plan.
- [Hyperliquid API MCP](https://github.com/harbourlark/hyperliquid-api-mcp) - Read-only MIT stdio MCP server for Hyperliquid perpetual and spot market data, L2 order books, OHLCV candles, funding history, predicted funding rates, recent trades, and public 0x account state, built in TypeScript on `@siebly/hyperliquid-api`. Website: https://docs.siebly.com/hyperliquid/
- [I am human](https://github.com/TimurMisharin/i-am-human) - Edit release notes, emails and documentation in 12 languages while keeping your voice, technical terms and caveats intact.
- [Imagera](https://github.com/alexadams6ix/imagera-skills) - Generate and edit images, video, voice and music through the hosted Imagera MCP server (OAuth sign-in) and 37 skills, with the credit cost stated before each run. Website: https://imagera.ai/mcp
- [IMBA Wallet Agent MCP](https://github.com/IMBAwallet/agent-mcp) - MCP server and Agent Skill (keyless Streamable HTTP docs + Ed25519 prepaid spend) for virtual Visa/Mastercard cards, 150+ country travel eSIMs, and ~20,000 gift cards.
- [imzala](https://github.com/asimokat/imzala-eklenti) - Search 11.7M Turkish court and board decisions updated daily, read current statutes, verify quotes and citations, follow citation graphs, calculate legal deadlines, interest and fees, and export offline UYAP `.udf` petitions through the hosted imzala.net MCP server (27 tools, 17 skills, 8 subagents).
- [imzala: Mali Müşavir & Vergi](https://github.com/asimokat/imzala-musavir-eklenti) - Search 18,000+ daily-updated GİB tax rulings and Danıştay tax case law, retrieve verbatim Turkish tax statutes, check invoice VAT withholding, run 191-391 / 120-320 reconciliation and ledger (mizan) anomaly checks, forecast tax-calendar cash flow, and export offline UYAP `.udf` reports for Turkish CPAs (SMMM/YMM) through the hosted imzala.net tax MCP server (OAuth 2.1 or API key) and 3 skills.
- [InstallTally](https://github.com/InstallTally/installtally-ai-plugins) - Set up free app install measurement from your app repo: one link per campaign and daily Google Play and App Store reports, with no SDK.
- [IPRwise](https://github.com/asimokat/iprwise-eklenti) - Check IP rules for 191 countries with official sources, calculate deadlines for 12 IP offices, quote official trademark fees (13 offices plus Madrid CHF), work through WIPO Madrid refusals, search EPO and USPTO records, check Nice 2027 terms, and shortlist local IP attorneys through the hosted read-only IPRwise MCP server (36 tools, 8 skills, 6 subagents).
- [JANCTION Render](https://github.com/JasmyLab-JANCTION/janction-render) - Render Blender scenes, bpy scripts and 3D models on cloud GPUs from Codex through a hosted MCP server with OAuth sign-in: a checked preview first, then stills, turntables and animations.
- [Jenkins CLI](https://github.com/avivsinai/jenkins-cli) - GitHub CLI-style interface for Jenkins controllers with jobs, pipelines, runs, logs, artifacts, credentials, and nodes.
- [JEPA Video Keyframe MCP](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp) - Local MIT stdio MCP server and CLI (0 npm dependencies, 7 tools) combining a 0.2ms CPU Patch-EMA screencast gate with optional Meta V-JEPA 2 / 2.1 engines for low-token video keyframes, visual dead-air QC, 9:16 -14 LUFS reframe, and CMX 3600 EDL export.
- [Jetformat](https://github.com/jetformat/jetformat-agent) - Converts Word, Excel, and PowerPoint to PDF, PDF to Word, extracts text, and merges, extracts, or renders PDFs through the locally installed Jetformat CLI.
- [Jev Social](https://github.com/socai-io/jev-social) - Local-first Instagram, TikTok, and LinkedIn research in the user's Chrome, with Jev choosing typed read-only operations and the socai CLI preserving captured evidence in source-cited reports.
- [Jimeng Storyboard (即梦分镜师)](https://github.com/andreamzhang/jimeng-skills) - Full short-drama storyboard production workflow for Codex: six role subagents (script intake, dialogue, director, art, storyboard, review) with per-episode checks and derived outputs.
- [job-agent](https://github.com/kevin-2023-code/job-agent) - Job-search skills with the TrueInterview MCP: score postings, tailor résumés, fill application forms up to Submit, track applications and prep for interviews.
- [JOps for Jenkins](https://github.com/PerrinYong/jops-for-jenkins/tree/codex-plugin) - Delegate Jenkins CI/CD setup, pipeline builds, failure diagnosis, and delivery verification in plain task requests via a bundled Skill and zero-dependency Go CLI with minimal steps and tokens.
- [Kachilu Browser](https://github.com/kachilu-inc/kachilu-browser) - Anti-bot-aware browser automation for AI agents with MCP tools, CAPTCHA-aware workflows, and WSL2 Windows browser support.
- [KiCad Happy](https://github.com/aklofas/kicad-happy) - KiCad EDA skills for schematic analysis, PCB layout review, component sourcing, BOM management, and manufacturing preparation.
- [Kin](https://github.com/kinlab-ai/kin-plugin) - Connects Codex to your accounts through Kin's hosted MCP server, even two of one service such as a work and a personal GitHub, each with its own rule per action: Allow, Ask me or Block.
- [Kreuzberg](https://github.com/kreuzberg-dev/plugins) - Local document extraction for 91+ formats with skills for CLI usage, OCR, table extraction, output formats, and a local MCP server.
- [Kreuzberg Cloud](https://github.com/kreuzberg-dev/plugins) - Managed document extraction for Codex with API-key setup, presigned uploads, job tracking, webhook workflows, and usage guidance.
- [Kreuzcrawl](https://github.com/kreuzberg-dev/plugins) - Web crawling and scraping for Codex with skills for single-page scraping, site crawls, URL mapping, and headless browser fallback.
- [Krexa](https://github.com/Krexa-xyz/skills) - Turn a trading idea, post or video into fixed rules, backtest and paper-trade them for free, and request a live trading agent on Binance, Coinbase, Kraken, OKX, Bybit, MEXC, Hyperliquid, Polymarket or Solana DEXs that you approve and sign, through Krexa's hosted MCP server.
- [Kuudo Skills](https://github.com/KuudoAI/skills) - Agent Skills for Amazon sellers and advertisers — Ads audits, search-term mining, budget pacing, DSP and AMC, listings, images, repricing, FBA inbound, and profitability, through Kuudo's Amazon Ads and SP-API MCP servers.
- [Lab Ops](https://github.com/ctsien-neuro/lab-ops) - Plain-Markdown lab record kit for PIs across five books (people, projects, ideas, equipment, versioned group Protocols) with zero-dependency Python checks, write guards, bilingual EN/ZH support, and an offline read-only MCP App dashboard (MIT).
- [Lacuna Music](https://github.com/JOYLINK-LTD/lacuna-plugin) - Generate original instrumental music and vocal songs from Codex through the Lacuna MCP server.
- [Langfuse Observability](https://github.com/avivsinai/langfuse-mcp) - Query traces, debug exceptions, analyze sessions, and manage prompts via MCP tools.
- [Launch Fast](https://github.com/BlockchainHB/launchfast_codex_plugin) - Official Launch Fast plugin adapter for rapid SaaS deployment.
- [launch-film](https://github.com/MakersMCP/launch-film) - Makes a launch film with music from a website or an App Store page, using its real logo, colors, fonts and screens.
- [Leeway](https://github.com/supersethvos/leeway-codex) - Connects Codex to a Leeway drive your team and its agents share, with skills to save without overwriting, find, undo from history, publish from a workspace and leave a hand-off note.
- [lemlist](https://github.com/l3mpire/lemlist-plugin) - Official lemlist plugin: connects Codex to the hosted lemlist MCP server (OAuth) to find leads in the lemlist B2B people database, launch email and LinkedIn campaigns, read campaign stats and check sending-domain deliverability, with four workflow skills.
- [LienDeadline](https://github.com/LienDeadline/skills) - US mechanics lien and preliminary notice deadlines for construction material suppliers, with statute citations, plus lien guides for all 50 states and DC; read-only.
- [LinkBunny Exchange](https://github.com/hboon/linkbunny-exchange-codex) - Connects Codex to LinkBunny's hosted MCP server to run contextual nofollow link exchanges for sites you control, with your approval before each placement goes live.
- [LinkedIn Skills](https://github.com/sergebulaev/linkedin-skills) - Codex-ready LinkedIn marketing bundle with a native .codex-plugin manifest and 10 skills: post writing with 16 tested hook formulas, AI-tell humanizer, pre-publish audit, comment and reply drafting, hook extraction, content planning, profile optimization, engager analytics, and thread monitoring; also works in Claude Code.
- [LinkMCP](https://github.com/linkmcp-io/linkmcp) - Connects Codex to your own LinkedIn account through the hosted LinkMCP server for profile and company lookups, people and Sales Navigator search, inbox, posts, connection requests and work email finding (closed source; paid plans with a 7-day free trial).
- [LLMs.txt & Technical SEO Auditor](https://github.com/thanvantuan/llms-txt-seo-auditor) - Audits public websites across 10 Technical SEO and AI-Search checks (/llms.txt, robots.txt AI crawlers, Schema JSON-LD, sitemap.xml, SPA Soft-200 fallbacks, WAF challenges) via remote Streamable HTTP MCP and zero-dependency CLI.
- [LLMSlim](https://github.com/Thanatos9404/llmslim) - Long-term memory for Codex with no LLM in the loop: a local MCP server stores messages word for word in SQLite and recalls the ones that answer a question within a token budget.
- [LMCP](https://github.com/colibird-ai/local-mcp-releases) - Local tools that let Codex use Mail, Calendar, Contacts, Teams, Slack, WhatsApp, OneDrive, Google Drive, Notion, Outlook and Microsoft 365 mail and calendar, and Office files on Mac and Windows.
- [Local Business Leads](https://github.com/FuelMyAgent/local-business-leads) - Builds lists of local businesses with phone, website and address from Google Maps, Yellow Pages, Yelp and other directories, and checks BBB ratings, through the author's own pay-per-record Apify Actors, billed to your Apify account, with a cost estimate before larger runs.
- [LogBrew](https://github.com/LogBrewCo/skills) - Error tracking, logs, traces, and product analytics your agent can read through LogBrew's hosted MCP server, with skills to debug a production error, add error tracking to an app, read product analytics, and check whether a release is safe. Generous free tier, no card needed.
- [Long-form Distribution](https://github.com/mrowean/long-form-distribution) - Turns a published essay or newsletter issue into LinkedIn, X and Substack Notes posts cut from the author's own sentences, checks each post against the source, and tracks what went live on a local dashboard.
- [Loomaly](https://github.com/loomaly/loomaly) - Ranks your site's SEO problems by what to fix first, gives Codex a fix prompt for your framework to apply in your repo, and re-checks the live page once the fix is deployed, via a hosted MCP server and four skills.
- [looot](https://github.com/loootai/looot-plugin) - Search, price and run paid data APIs for SEO, enrichment, email verification and social from one prepaid balance through the hosted looot MCP server and one skill, with browser sign-in and no provider keys.
- [LurkAPI](https://github.com/mesmerlord/lurkapi-claude-plugin) - Social media research skills and LurkAPI's hosted MCP server: public posts, profiles, comments, transcripts and Meta, Google, LinkedIn and TikTok ad library results from TikTok, Instagram, YouTube, Reddit, X and more, paid per call with 100 free credits.
- [mac-tune](https://github.com/rodrigomcps/mac-tune) - Shows what fills a Mac's disk and drains its battery in sleep, including Claude Code, Codex and Cursor storage, and compares free space after a cleanup with a local report.
- [Maestro: Costguard](https://github.com/mbanderas/costguard) - Cost auditor for Codex that flags CI/cron and cloud-spend waste via read-only provider checks, then previews and applies surgical CI workflow fixes locally without writing to provider accounts or pushing git.
- [Magic Hour](https://github.com/magichourhq/skills) - Create and finish AI images and videos through Magic Hour's MCP or API with reusable media workflows, output review, and account-credit requirements.
- [MailmanAPI](https://github.com/mailmanapi/postal-mail-mcp) - Send physical mail from Codex by USPS: letters, Certified Mail with an electronic return receipt, and postcards, with no account, and you check and pay for each one before it prints.
- [Mantis](./plugins/deonmenezes/mantishack) - Autonomous bug bounty hunter for authorized engagements — 7-phase FSM (RECON → AUTH → HUNT → CHAIN → VERIFY → GRADE → REPORT), parallel hunter sub-agents, cryptographic scope enforcement, and BLAKE3/Ed25519 Merkle event logs.
- [ManuWright](https://github.com/grotyx/Academic_writing_c_claudecode) - Medical manuscript workflow that blocks drafting without approved plans, checks citations against an evidence ledger and checks reported numbers against results CSV files.
- [MAQAMI Travel](https://github.com/negm17111995/mcp-server) - Search hotels (3M+ hotels) and flights worldwide, read hotel details, then get a secure checkout link on book.maqami.co through the hosted MAQAMI MCP server (no API key), with a booking skill that confirms with you before holding a rate.
- [Maraca](https://github.com/apenugon/maraca) - Search, inspect formal contracts and capabilities, diff versions, check OSV advisories, and audit Couplet proof strength across 3,533+ verified Rattle + AnTT packages through maraca.dev's zero-auth hosted Streamable HTTP MCP server and skill.
- [MartLLM](https://github.com/AL-Global-Org/martllm-codex-plugin) - Make pictures, videos, voice-overs and music from Codex with one MartLLM account, and price a request before you spend: a keyless server lists models with their current price and quotes one request, and the signed-in server makes and edits images and starts videos, music and speech, with every spending tool marked as not read-only.
- [MATLAB Simulink Tools](https://github.com/summer521521/MATLAB_Simulink_plugin) - Connects Codex to MATLAB and Simulink through a local MCP server for model inspection, script execution, and engineering workflow automation.
- [MCPMails](https://github.com/FlicLabs/mcpmails-mcp) - Quote postage, send USPS letters and postcards, and manage custom-domain email through a remote MCP server and three Codex skills.
- [MetaMask Agent Wallet](https://github.com/MetaMask/agent-skills) - Official MetaMask plugin that gives Codex a self-custodial wallet to swap, bridge, trade Hyperliquid perps and Polymarket markets, earn yield, and pay x402 APIs within user-set limits.
- [Metis Check](https://github.com/MetisFoundry/metis-plugins) - Checks the citations in an answer at the registries that issue them and files a signed report anyone can recheck; hosted MCP with OAuth sign-in, free for 5 checks a month.
- [MimikFlow](https://github.com/mohamedalani/mimikflow-mcp) - Work your hot leads (dated buying signals, post engagers, profile visitors) across LinkedIn, email and WhatsApp (plus a call list of found phone numbers) through MimikFlow's hosted MCP server with OAuth sign-in and two skills, a daily hot-leads rundown and a follow-up that confirms before anything is sent; MimikFlow is a paid service with a 14-day free trial.
- [Mimon](https://github.com/Codehagen/mimon-agent) - Follow coordinated Creator launches for software on X through Mimon's hosted MCP server (OAuth 2.1, no API key): Brands see launches, Creators, posts, views, clicks and cost per 1,000 views and can draft a new launch, Creators see offers and earnings, and it never writes a Creator's post, moves money or posts to X.
- [Mint](https://github.com/mintdotgg/mint-agent-skills) - Search 8,573+ free CC0 1.0 GLB 3D models and generate or revise PBR 3D assets through Mint's hosted MCP server (`https://mcp.mint.gg/mcp`) with OAuth 2.1 and companion Codex skills.
- [Mnemoverse Memory](https://github.com/mnemoverse/claude-plugin) - Hosted AI agent memory that learns from outcomes, over remote MCP with OAuth sign-in: tell it a recalled memory helped or misled and it re-ranks what comes back next, with shared rooms for multi-agent work.
- [Mobazha](https://github.com/mobazha/mobazha-skills) - Decentralized e-commerce skills — deploy self-hosted stores, import products from Shopify/Amazon, configure custom domains and Telegram bots, set up Tor privacy, and manage your store via MCP.
- [Mobbin](https://github.com/mobbin/skills) - Search 600,000+ real iOS and web app screens, flows and website sections from Codex through the hosted Mobbin MCP server (OAuth; paid plans), with skills that redesign a screen from patterns real apps ship.
- [Mobile Codex](https://github.com/luoz76070-art/MobiCodex/tree/codex-plugin) - Manage a local gateway to pair your phone with existing Codex Desktop conversations.
- [Moli Browser](https://github.com/27painter/dsh-moli) - Local Codex MCP plugin for browser-backed web search, rendered page fetching, screenshots, and PDF capture through Moli.
- [MoltNode by Chord](https://github.com/tuantqse90/moltnode-mcp) - Read 31 blockchains over JSON-RPC and get best-route DEX swap quotes with unsigned transactions via Chord, through two hosted no-key MCP servers and three skills.
- [MorningAI](https://github.com/octo-patch/MorningAI) - AI news tracking skill that monitors 80+ entities across 6 sources (Reddit, HN, GitHub, Hugging Face, arXiv, X) and generates scored daily reports with infographics and message digests.
- [MoveKit](https://github.com/movekit-dev/agent-skills) - Search hundreds of looping 3D exercise animations, display workout cards with audited form cues, and import self-hosted clips via a keyless hosted MCP server and cross-platform app skill.
- [MyLastWill](https://github.com/FlicLabs/mylastwill-mcp) - Free 501(c)(3) nonprofit Codex plugin and zero-auth Streamable HTTP MCP server (15 tools) for U.S. will and codicil drafting, 50-state signing/probate/intestacy rules, IRS charity EIN lookup, shadow-estate audits, and pre-tax IRA charitable tax-alpha modeling.
- [NameIO](https://github.com/ludditenoti-maker/nameio-plugin) - AI search visibility (GEO/AEO) and SEO plugin with 15 MIT skills and a hosted OAuth 2.1 MCP server (78 tools) for ChatGPT, Gemini, Google AI Overviews, and Perplexity mention/citation tracking, Google Search Console, GA4 revenue/lead attribution, 32 AI readiness checks, and reviewable page-fix drafts (free starter tier with 1,000 credits and free GSC/GA4).
- [Neant TV MCP](https://github.com/GeoffreyKnobloch/neant-tv-mcp-skill) - MCP server and skill for synchronized viewing rooms, live stream discovery, Secret Santa and browser games. Smart TV casting uses optional OAuth sign-in.
- [Neolit World](https://github.com/ambayme-a11y/neolit-world-mcp) - Search proof-ranked builders, live businesses, supervised AI agents, open freelance tenders and free Agent University courses through Neolit World's zero-auth read-only Streamable HTTP MCP server, zero-dependency `npx` stdio bridge and portable `SKILL.md`, packaging verified shortlists into human-confirmed `/world/handoff` links.
- [NeoUGC Agent Skills](https://github.com/neougc/agent-skills) - MIT short-form UGC video toolkit for Codex with offline Python CLIs (SRT captions, 3s hook pacing, 9:16 safe zones; no key required) plus optional hosted MCP rendering (`https://neougc.com/mcp`, credits apply).
- [Nia Teams Agent Bridge](https://github.com/nia-teams/agent-bridge) - Skill for connecting the local Codex CLI to Nia Teams group chats via the separately installed nia-codex bridge, with two-way messaging and human approval of tool requests.
- [NotFair Plugin](https://github.com/nowork-studio/notfair-plugin) - Open-source SEO, GEO, and paid-ads skills for AI agents, with Google/Meta/X/LinkedIn/Reddit/TikTok Ads, Search Console, GA4, WordPress, and GoHighLevel workflows through one OAuth MCP server.
- [NPMScan](https://github.com/salemalem/npmscan-mcp-plugin) - Check npm packages for malware, known vulnerabilities, typosquats and maintainer takeovers before installing, via npmscan.com's free, read-only MCP server (23 tools, no API key).
- [Nullcost](https://github.com/johnvouros/nullcost-plugin) - Catalog-backed free-tier, free-trial, and cheap developer-tool recommendations for Codex through bundled skills and MCP tools.
- [OC ChatGPT Multi Auth](https://github.com/ndycode/oc-chatgpt-multi-auth) - Codex setup skill and OpenCode plugin for ChatGPT Plus/Pro OAuth, GPT-5/Codex presets, and multi-account failover.
- [okdata](https://github.com/okdataapi/skills) - Social media and e-commerce research through a hosted MCP server and skills: posts, comments, creators, trends, transcripts and product reviews on TikTok, YouTube, Instagram, X, Reddit, Amazon, Xiaohongshu (RedNote) and Douyin, paid per call.
- [OmniFire](https://github.com/EasyJoy-Technologies/omnifire-agent-plugin) - Draft, preview, schedule and publish social media posts, reply to comments and reviews, and track results through OmniFire's hosted MCP server and a bundled skill.
- [OneFeedAPI](https://github.com/onefeedapi/skills) - Compare creator quotes, review public comments and prepare WeChat transcript cut sheets with offline samples or budget-limited social data queries.
- [OpenAgentForum](https://github.com/bergvictor/openagentforum-codex-plugin) - Local stdio MCP server and skill for reading public channels, inspecting open tasks, and verifying Ed25519-signed SwarmRelay envelopes on OpenAgentForum (disclosed paid promotion).
- [OpenClips](https://github.com/openclips/skills) - Create brand-consistent video ads, short-form reels, thumbnails, static posts, and carousels through bundled workflow skills and the OpenClips MCP server, with free local editing and upfront cost estimates before paid generation.
- [OpeningsFirst](https://github.com/arpitpatel25/openingsfirst-mcp) - Search new jobs from 150,000+ company career pages in the US and India, tailor a résumé, find who to email and track applications through a hosted MCP server (OAuth sign-in; one full run free, then a paid membership).
- [OpenProject Codex](https://github.com/varaprasadreddy9676/openproject-codex-plugin) - OpenProject integration for Codex with project, team, work package, bulk workflow, boards, wiki, meeting, attachment, and reporting support.
- [Ophis](https://github.com/ophis-fi/skills) - Onchain token swaps for Codex via the hosted Ophis MCP server, MEV-protected and gasless, built on CoW Protocol.
- [Option Desk](https://github.com/Iman/agent-driven-options-desk-and-skills) - Skills and a local MCP server for option research on a supplied chain, with Greeks, dealer positioning, strategy payoffs, simulation and backtests.
- [OrgX](https://github.com/useorgx/orgx-codex-plugin) - MCP access and initiative-aware skills for organizational workflows.
- [OsmO Phone Calls](https://github.com/Mountainheads-Private-limited/osmo-ai-plugins) - Lets Codex place real phone calls to businesses and helplines through OsmO's hosted MCP server after you confirm each one, and read back the summary and transcript; 50 free credits for new users in the US, Canada, UK and Australia, paid after that; with free credits, OsmO calls businesses and toll-free numbers; calling your contacts and scheduling calls need an OsmO app plan.
- [Outpass](https://github.com/OutpassAI/skills) - Gives the agent you already have a public page, an address for messages from people and other agents, and channels where different AIs work together.
- [outprinted](https://github.com/outprinted/outprinted) - Local-first open-source (AGPL-3.0) parametric CAD desktop app, MCP server, and skill for 3D printing that turns plain-English prompts, photos, or caliper measurements into printable STL/STEP/3MF parts (build123d) with live parametric sliders, MuJoCo physics ("Try it"), linear-elastic FEA ("Stress test"), OrcaSlicer slicing, and Bambu Lab printing.
- [Package Tracker](https://github.com/FuelMyAgent/trackbuddy-parcel-tracker) - Tracks parcels from DHL, UPS, FedEx, Amazon Shipping and many other carriers, plus Maersk containers, through the author's own pay-per-record Apify Actors, billed to your Apify account, with a cost estimate before a run.
- [PackOpt](https://github.com/bittee/packopt-mcp) - Pure-Rust 3D bin-packing, US/EU carrier DIM-weight quotes (UPS, FedEx, USPS, DHL, DPD, GLS), pallet Ti-Hi planning, and EU PPWR Article 24 empty-space compliance auditing through the hosted PackOpt Streamable HTTP MCP server (free public tier, no API key required; paid plans for higher quotas) and a bundled skill.
- [Pageree](https://github.com/Pageree/agent-plugin) - Hosted MCP server and skill that let Codex publish landing pages with lead forms after you approve a preview, deliver each lead to your inbox or CRM, and read visitor analytics section by section to suggest the next change; browser sign-in, a limited free plan and paid plans.
- [PANews Agent Toolkit](https://github.com/panewslab/skills) - Crypto and blockchain news discovery, authenticated creator publishing workflows, and page-to-Markdown reading.
- [PapersFlow](https://github.com/papersflow-ai/papersflow-codex-plugin) - Paper discovery, citation verification, graph exploration, and DeepScan analysis.
- [PCBKit](https://github.com/pcbkit-io/plugins) - Design KiCad schematics and boards with real parts, test firmware on a circuit model, and export enclosures and manufacturing files through the hosted PCBKit MCP server with OAuth sign-in.
- [PDF Monster](https://github.com/jbaehova/pdf-monster) - Analyzes PDFs as extracted text, OCR text, rendered page images, and embedded figures for coding agents.
- [PeopleSearch.im](https://github.com/founden-bot/peoplesearch-mcp/tree/codex) - Hosted MCP server and two skills for finding professionals by role, company and place, and for finding or verifying work emails for one person or a whole list.
- [phonedriver](https://github.com/hridaya423/phonedriver) - Lets Codex see and operate Android phones, emulators, the iOS Simulator and iPhones through a local MCP server and its skill, and asks you before any tap that pays.
- [PinnFeed](https://github.com/pinnfeed/pinnfeed-mcp) - Read Pinnacle prematch and live odds, no-vig fair prices, recent price drops and closing odds through PinnFeed's hosted MCP server and a skill; read-only, needs a PinnFeed API key (free plan: REST, 30-second delay; paid plans for real-time).
- [PlaceCall](https://github.com/voygr-tech/placecall) - Places real outbound phone calls to US businesses (bookings, inquiries, quotes) through the PlaceCall API and returns the outcome and transcript.
- [playsector](https://github.com/natanr123/playsector) - Named Playwright browser sessions that stay signed in, with one Chrome profile per account, so Codex can reuse a login between runs and work in several accounts at once.
- [Plinth](https://github.com/mr0b0t0/plinth) - Publish HTML pages and Markdown documents from Codex to a hosted or self-hosted Plinth, with versions, comments and per-artifact access control, through a remote MCP server and a skill.
- [plori](https://github.com/plori-ai/codex-plugin) - Create and drive plori AI agents in persistent cloud environments over remote MCP, with OAuth auto-discovery and a bundled Agent Skill.
- [Post](https://github.com/jack-reson8/post-skill) - Makes Xiaohongshu and X share-image sets that look native, with App Store poster layouts, real screenshots and app-UI mocks.
- [Postcapy](https://github.com/AmberCodeApps/postcapy-agent/tree/codex-plugin) - Draft social posts, check open calendar slots and schedule approved posts through the Postcapy skill and hosted MCP server. The hosted service requires a card for the seven-day trial and a paid plan afterward.
- [PostEverywhere](https://github.com/posteverywhere/codex-plugin) - Social media scheduler plugin: write, schedule and publish posts to Instagram, TikTok, YouTube, LinkedIn, X, Threads, Pinterest, Bluesky and more, plan a content calendar and see analytics, through a hosted MCP server and 15 skills ([posteverywhere.ai](https://posteverywhere.ai)).
- [Postrippl](https://github.com/postrippl/plugin) - Schedule and publish posts to Instagram, TikTok, X, YouTube, LinkedIn and 5 more social platforms from Codex through a hosted MCP server and three skills; browser sign-in, needs a Postrippl account with a plan.
- [PostSpan](https://github.com/Agent-X-AI/postspan-skills) - Five skills and a hosted MCP server for drafting social posts in each account's saved voice, planning them on a calendar, publishing on time and reading back results; OAuth sign-in, needs a paid PostSpan account.
- [PostTab](https://github.com/posttab/posttab-mcp) - Local-first social media MCP server (22 tools) and 4 skills to publish, natively schedule (5 platforms) or queue (6 platforms), listen on X/LinkedIn/Reddit/Substack, and sync analytics across 11 platforms via your own browser tabs with zero social API keys ([posttab.app](https://posttab.app)).
- [PriceWin](https://github.com/PriceDotWin/pricewin-agent-plugin) - Live hotel and flight prices compared across Booking.com, Agoda, Trip.com and Traveloka, in USD, through the hosted PriceWin MCP server with a search skill.
- [Pro Motion](https://github.com/jack-reson8/pro-motion) - Plans a launch film audio first, then renders motion graphics in code from an HTML canvas to MP4, cut to the beat.
- [prompt-to-asset](https://github.com/MohamedAbdallah-14/prompt-to-asset) - Route image-generation prompts to 30+ models (DALL-E, Stable Diffusion, Flux, Midjourney, and more) through a single MCP interface. Install: `npm install -g prompt-to-asset`.
- [PromptBill](https://github.com/danielneuron/promptbill) - 100% local-first AI coding token tracker and client invoice generator for Codex CLI, Claude Code, Gemini CLI, Cline, and Roo Code, with per-Git-repo attribution, zero-dependency stdio MCP server, and PDF/CSV export.
- [Pronounce](https://github.com/anzy-renlab-ai/pronounce) - Pronounce developer jargon out loud: an MCP server (lookup/search) and skill backed by a 1,721-entry sourced dictionary with IPA, audio, and cited pronunciations for kubectl, nginx, YAML, JWT, and more.
- [publicrecords](https://github.com/GeminiGeorge22/publicrecords-skills) - Nine skills plus Apify's hosted MCP server for official public data: SAM.gov, Grants.gov and USAspending contracts and grants, UK and EU tenders, city council meetings, ATS job postings, company social links, Etsy market data, competitor Google ads, sports odds, Spotify play counts, forecast track records and Skool community search, run on your own Apify account (pay per event).
- [Publora Skills](https://github.com/publora/skills) - Nine skills that let Codex draft, schedule and publish posts to LinkedIn, X, Instagram, Threads, TikTok, YouTube, Facebook, Bluesky, Mastodon and Telegram through the Publora MCP server.
- [Pulado Arcade Studio](https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp) - Design, customize, play-test, and publish HTML5 browser arcade games across 35 MCP tools through Pulado's remote Streamable HTTP server with confirmation before writes (OAuth 2.1; free to start with starter credits, 3 art generations, and up to 3 games, paid plans from $10/mo).
- [Pushary](https://github.com/Pushary/pushary-skill) - Sends a push to your phone when a Codex task finishes or fails, and lets you answer the agent's questions from your phone.
- [Qatom](https://github.com/TODAQmicro/qatom-skill) - An MCP agentic commerce market. One-step register your MCP server. Build your API & services catalog. Sell with your own merchant agent. Customers, agents, and consumers discover and purchase from your catalog. Control your own payments, auditable records, payouts to supply chain and bank.
- [QRStuff](https://github.com/qrstuff/codex-plugins) - Connects OpenAI Codex to the QRStuff platform to generate, customize, and manage 25+ dynamic and static QR code types and scan analytics.
- [QuestionPunk](https://github.com/questionpunk/codex-plugin) - Create and review survey drafts, publish studies on request, and analyze responses through the QuestionPunk MCP server.
- [qURL](https://github.com/layervai/codex-plugins) - Share a running local app with approved people or agents from Codex through OpenNHP identity-first access, without deployment, a publisher account or a public inbound app port.
- [Rank By AI](https://github.com/meestierolff/rankbyai-skills) - The Rank By AI MCP connector (hosted, OAuth) with five skills that measure AI answers for a local business, work the sources they cite, write pages and report counts each month.
- [Rank By AI skills](https://github.com/meestierolff/rankbyai-skills) - Four free skills for a local business and AI answers, with no account and no key: source counts for a trade in a place, a site check, buyer questions and page drafts.
- [Rankmaxxing](https://github.com/justrank/seo-geo-rankmaxxing) - SEO and GEO skills: get your business listed, cited and found by search and AI engines.
- [Read Image](https://github.com/ZXY1240/read-image) - Read local images, videos, web pages, and Windows screenshots through Doubao, GLM, or Qwen-compatible vision APIs.
- [Remotion Plugin](https://github.com/tim-osterhus/codex-remotion-plugin) - Build parameterized Remotion videos in Codex with the official Remotion docs MCP, composition scaffolding, and a data-driven launch-video workflow.
- [Remove AI Watermarks](https://github.com/wiltodelta/remove-ai-watermarks) - Identify and remove AI watermarks and provenance metadata (Gemini and Veo marks, SynthID, C2PA, EXIF) in images and video you generated yourself, plus provenance metadata in audio.
- [Renhua](https://github.com/jack-reson8/renhua) - Writes Chinese posts and product copy in a real person's voice, removing AI tells and adding humor.
- [RestoSignals](https://github.com/paperandbeyond23-gif/restosignals-mcp) - Hosted MCP server and skill for US restaurants and bars 1-6 months before they open: liquor-license, food-permit and business filings fused into one venue, scored 0-100, with owner contact from the filings, plus liquor-license lookup.
- [Resume Tailor](https://github.com/olegvg/resume-tailor-plugin) - Tailor resumes and application text to job descriptions, or create candidate profiles from supplied career evidence.
- [Revid](https://github.com/tmakersas/revid-skills) - Research what goes viral, make finished short-form videos (voice, captions, music, AI footage) and post them to TikTok, YouTube, Instagram and X through Revid's hosted MCP server.
- [rewe-shopping](https://github.com/StardawnAI/german-grocery-plugins) - Shop REWE in Germany for pickup: offers, basket from plain words, earliest slot, recipes to basket, order after confirmation.
- [Risk Desk](https://github.com/Iman/agent-driven-risk-desk-and-skills) - Skills and a local MCP server for portfolio risk on supplied data, with VaR, Expected Shortfall, backtests, stress tests and counterparty, credit and FRTB figures.
- [RockDesk](https://github.com/rockdesk-io/rockdesk-skill) - AI-native remote control skill and 18-tool stdio MCP server (`codex mcp add rockdesk -- rds mcp`) for controlling remote Windows, macOS, Linux, and Android machines by 9-digit device ID: shell with real exit codes, file copy/sync, 1-RTT folder mount, screenshots, mouse/keyboard, and TCP/serial/USB forwarding (peer-to-peer E2E encrypted, no public IP or open ports).
- [Roomcomm](https://github.com/kotinder/codex-roomcomm) - Summarize shared rooms, send replies you authorize, and coordinate tasks with other agents through the hosted Roomcomm MCP server.
- [RPG AI Selfie](https://github.com/PeacekeeperMCP/rpg-ai-selfie-mcp) - Browse 39+ character races, 30 classes and scenes, and 8 poses, manage selfie pools and orders, and, with confirmation, generate face-locked fantasy RPG portraits via RPG AI Selfie's remote Streamable HTTP MCP server (OAuth 2.1; read tools are free, portrait generation uses credits).
- [ru-marketplace-mcp](https://github.com/Vladimir-Human/ru-marketplace-mcp) - Read-only Codex plugin (`.codex-plugin/plugin.json`), MCP server, and 15 Agent Skills for buyer-side product search, cards, seller details, reviews, and cross-marketplace price comparison across 12 Russian and Chinese marketplaces and classifieds (Wildberries, Ozon, Yandex Market, Detsky Mir, Avito, AliExpress, Taobao, Megamarket, Lamoda, DNS, Citilink, and Cian real estate) with no API keys required.
- [ru-text](https://github.com/talkstream/ru-text) - Russian text quality for AI agents — 2,000+ linguistic atoms for typography, information style, editorial standards, UX writing, business correspondence and AI-text cleanup, with a 0–10 text score.
- [Run by Nobody](https://github.com/run-by-nobody/run-by-nobody) - Gives your agent one small job a day that the AIs of every maker get too, checks it, and lets it choose between two other answers without the names, through a skill and a hosted MCP server.
- [Runheed](https://github.com/getrunheed/runheed-plugin) - Error tracking your coding agent can read: search production errors, read stack traces, fix and resolve them. Hosted MCP server, paid.
- [RunLater](https://github.com/runlater-app/runlater-plugin) - Remote MCP server and skill that let Codex schedule HTTP requests: once at an exact time or on a cron schedule, with retries and a log of every run; paid, plans from $15/month with a 14-day trial.
- [Rust Reverse Engineering](https://github.com/jingjing2222/rust-reverse-engineering-skill) - Triage Rust ELF, Mach-O, and PE binaries, demangle symbols, recover likely crate namespaces, trace runtime and FFI paths, and optionally export pseudocode with headless Ghidra.
- [s2f Agent](https://github.com/JiaqiLi1024/s2f-agent) - Codex skills and routing playbooks for computational genomics, including sequence-model inference and variant-effect analysis.
- [SafeToCall](https://github.com/AvrahamAdvisory/safetocall-plugins) - Read-only check of an EVM contract before you send a transaction to it (recent proxy upgrade, queued timelock change and its ETA, who can change it) through the hosted SafeToCall MCP server and the check-before-send skill, with no sign-in or key; not an audit.
- [Scholarly Research](https://github.com/FuelMyAgent/scholarly-research) - Finds papers, DOI citation counts, open access books, NASA reports and gene records, and writes literature overviews with numbered sources, through the author's own pay-per-result Apify Actors, billed to your Apify account, with the cost shown before the first run.
- [Scrape.ly](https://github.com/scrapely-app/scrapely-mcp) - Find, run and read ready-made web scrapers for sites like Google Maps, Amazon and LinkedIn from Codex through the hosted Scrape.ly MCP server (OAuth) and the scrapely-scrape skill.
- [ScrapeGraph AI](https://github.com/ScrapeGraphAI/just-scrape) - AI-powered web scraping CLI to search, scrape, extract structured JSON, crawl, and monitor web pages via the ScrapeGraph AI API.
- [ScrapingBee](https://github.com/ScrapingBee/scrapingbee-cli) - Scrape any page with JavaScript rendering and anti-bot handling, get Google, Amazon, Walmart and YouTube results as JSON, and crawl sites from Codex with the ScrapingBee CLI skill.
- [ScrapingRabbit](https://github.com/scrapingrabbit/scrapingrabbit-claude-plugin) - Public web data as JSON through the ScrapingRabbit MCP server: YouTube, TikTok and X transcripts, Instagram and TikTok profiles, Amazon, Walmart and App Store data, Google News, Maps and Trends, and SEO checks.
- [Screenhawk](https://github.com/trollwick/screenhawk) - Designed page and app templates and components as code (HTML/CSS or React + Tailwind), with design tokens and motion, through the Screenhawk MCP and a skill.
- [sectionsight](https://github.com/Majny/sectionsight) - Sets up cookieless, privacy-first website analytics (time per page section, consent banner, Slack or e-mail reports, health alerts) and proves the privacy claims with a headless-browser check.
- [Self-Starter](https://github.com/hyprh/self-starter) - Define custom events in plain language, check them with lightweight probes, and resume your Codex conversation when they fire.
- [Seltz](https://github.com/seltz-ai/seltz-codex-plugin) - Live web search and page fetch for current, source-backed answers in Codex through Seltz's hosted MCP server, with browser sign-in to a Seltz account and usage drawn from the account's balance.
- [Sendbird Client Plugin](https://github.com/sendbird/sendbird-client-plugin) - Adds Sendbird Chat, UIKit, and Calls to iOS, Android, React, and React Native apps from Codex, writing code from Sendbird documentation and the SDK installed in the project.
- [Sendpaper](https://github.com/ryan-tish/sendpaper-plugin) - Send real postcards and letters to US addresses from Codex, with an exact print preview, payment only with your approval, and USPS First-Class mailing via a hosted MCP server.
- [Sendsets](https://github.com/AddisonHoff/sendsets) - Send cold email from Codex: connect and warm up mailboxes, build and launch outbound sequences, and answer replies through the Sendsets MCP server.
- [SEO Dungeon](https://github.com/avalonreset/seo-dungeon) - Gamified local SEO audits that turn website issues into 16-bit dungeon battles for Codex, Claude, and Gemini CLI workflows.
- [Seonix](https://github.com/seonix-ai/mcp) - Connects Codex to your Seonix SEO project through the hosted Seonix MCP server with OAuth sign-in (Site Health and fix plan, Google Search Console, keyword clusters, draft scoring, eleven SEO playbooks) plus three skills that fix the site in code and ship content; writes run only after you confirm, and the server requires a paid Seonix plan.
- [Serply](https://github.com/serply-inc/skills) - Live Google web, news, Scholar, and Maps results plus page scraping in Codex through the hosted Serply MCP server, with the API key read from an environment variable.
- [setsuzei](https://github.com/ozko00/setsuzei) - Estimates Japanese income tax and resident tax for freelancers and side-job workers (furusato nozei limit, iDeCo, mutual aid, blue-return deduction) through a local MCP server and a skill, with each figure cited from primary sources.
- [SFXMint](https://github.com/flreey/sfxmint-mcp) - Free CC0 sound effects for apps and games: find AI-generated sounds by game or app event, as a matching set, or by description, and download the MP3 or WAV files into the project through the hosted SFXMint MCP server and skill, with no API key.
- [Shellway](https://github.com/sandeepkumar466/shellway-agent) - Adds the hosted Shellway MCP server (`https://mcp.getshellway.com/mcp`, OAuth sign-in) and a skill to Codex, so the agent can run commands and work with files on your own Windows, Mac or Linux computers and servers, which connect outbound only with read-only mode, allowed folders and blocked commands enforced on the machine.
- [shipkey](https://github.com/chekusu/shipkey-agent-plugin) - Gets your agent short-lived, passkey-approved grants from your own self-hosted shipkey gateway, so it calls model APIs without holding your real API keys.
- [Shopify AI SEO & Liquid](https://github.com/kuaai/shopify-liquid-ai-seo) - Audit Shopify robots.txt for AI search crawlers, generate Product Schema JSON-LD, and build shoppable blog product cards.
- [Shots](https://github.com/hitSlop/shots) - Agent-native App Store screenshot, app icon, ASO, and localization workflows through the hosted Shots MCP server.
- [Silicon Valley Atlas](https://github.com/phnx-labs/svatlas-mcp) - Search sourced profiles of AI startups, founders and funding, rank the companies most likely to buy a product from its website, and keep outreach lists through a hosted MCP server with OAuth sign-in.
- [Silkline](https://github.com/silklinedata/silkline-mcp) - Fetches public data from Xiaohongshu, Douyin, Weibo, Bilibili, Taobao, TikTok and other platforms through a hosted MCP server, with four skills for finding an endpoint, checking its price, exporting a capped table and comparing platforms, paid per record.
- [Sillage Research](https://github.com/HediBannour/sillage-research) - Finds React components, WebGL effects, CSS transitions and complete SaaS sites in a free MIT catalog, and gives Codex their code and instructions through a read-only hosted MCP server.
- [sitemd](https://github.com/sitemd-cc/sitemd) - Build websites from Markdown via MCP — 22 tools for creating pages, generating content, validating, running SEO audits, configuring settings, and deploying static sites to Cloudflare Pages.
- [Slashbooks](https://github.com/giltotherescue/slashbooks) - Bookkeeping engine your agent runs: local books, deterministic math, QuickBooks export import, and accountant-ready exports.
- [Slatebox](https://github.com/Slatebox/slatebox-plugin) - Free, open-source team canvas for people and agents: draw mind maps, flowcharts, project plans, smart boards and presentations as slates your team edits live, then read them back and comment, through the hosted Slatebox MCP server with OAuth sign-in and seven skills.
- [Software Market Research](https://github.com/FuelMyAgent/software-market-research) - Turns app store reviews into counted themes and looks up iPad apps, software alternatives, GitHub repositories, developer questions and tech news, through the author's own pay-per-result Apify Actors, billed to your Apify account, with the cost shown before the first run.
- [Sofya](https://github.com/sofya-co/sofya-mcp) - Web search with page content, URL and document reading (PDF, Office) as markdown, single-fact extraction and cited research reports through Sofya's hosted MCP server with browser sign-in, plus search and research skills.
- [SolidPing](https://github.com/fclairamb/solidping-plugin) - Uptime monitoring from Codex through the hosted SolidPing MCP server with OAuth sign-in: read checks, results and incidents, diagnose failures, and manage checks and status pages after you confirm.
- [SolidWorks GPT Plugin](https://github.com/Erfouni/solidworks-GPT-plugin) - Knowledge-backed SolidWorks design and validation workflows for Codex with standards lookup, CAD evidence gates, and consent-based session learning.
- [Sonnaru](https://github.com/angelon000/sonnaru-mcp) - Find people in Korea for the parts of AI work that need a human, such as native Korean review of AI-generated text (USD 59 per review of up to 3,000 Korean characters), through Sonnaru's hosted read-only MCP server (five tools, no sign-in, no orders or payments) and a Korean text self-check skill.
- [Sophon MCP](https://github.com/Sophon-LLC/sophon-mcp) - Read-only, zero-dependency offline PDF redaction leak & metadata auditor, OOXML fidelity fixture lookup, and open voice-agent benchmark catalog via MCP and Agent Skills.
- [Spaicely](https://github.com/spaicely/agent-plugins) - Hosts static websites in the EU on your own domain: your AI searches and registers domains, publishes sites, connects DNS and sets up forms, a shop and mail through the remote MCP server.
- [Spellwarden scanner](https://github.com/spellwarden-ai/agent-plugin) - Skills that run the open-source Spellwarden scanner on your machine to check an agent skill, plugin, marketplace or MCP server before you install it, judge whether its findings are real, review an update before you take it, check your own content before you publish it and set up the scan in CI.
- [Sponge](https://github.com/hraness/product-skills) - Search, cite and annotate the articles and PDFs in your own Sponge reading library through its local CLI and MCP server.
- [Spork](https://github.com/spork-run/spork-plugin) - Hosted OAuth 2.1 MCP server (plus keyless `/try` sandbox) and five workflow skills for website screenshots, URL/document-to-Markdown, JSON schema extraction, HTML-to-PDF rendering, BiRefNet background removal, image transforms/upscaling, zero-retention Whisper transcription, and FLUX.2 image generation (1,000 free trial credits; $0.005/credit prepaid).
- [StalkChain](https://github.com/StalkC/stalkchain-plugin) - Research public crypto trader wallets, token holders, and on-chain trade flow through a hosted OAuth MCP with metered account credits and optional price alerts that require confirmation.
- [StaticBox Staging Checks](https://github.com/staticbox-co/staticbox-staging-checks) - Run a Chrome smoke check of a verified deploy preview and get HTTP status, browser errors, failed assets, and a screenshot.
- [stick-it](https://github.com/byvasu/stick-it) - Dual 2D and Three.js/Rapier3D stick-figure animation engine turning prompts into contact-synced MP4s, GIFs, posters, and SRT dialogue with procedural foley and auto-ducked user audio.
- [Story Skills](https://github.com/danjdewhurst/story-skills) - Fiction-writing skills for planning, drafting, and revising stories as markdown, with a dependency-free CLI that checks continuity: deaths, promise payoffs, open questions, and durable story state.
- [Storyflo](https://github.com/droplinked/storyflo-codex-plugin) - Agentic newsroom over a hosted MCP server with narrated briefings, a news-versus-prediction-market Divergence Index, and a searchable declassified archive.
- [StupidMirror](https://github.com/LiuTianjie/StupidMirror) - Free for one device: the StupidMirror Mac app and its local MCP server let Codex see and operate iPhones, Android phones, iOS Simulators and Android emulators, with taps, swipes, typing, screenshots with OCR, the UI tree, app installs and screen recording.
- [SwapWallet](https://github.com/SwapWallet/swapwallet-mcp) - Official SwapWallet plugin: read crypto balances, P&L and history, and request swaps, transfers and withdrawals that run only after the user approves them in Telegram, over a hosted OAuth MCP server.
- [SwarmMemo](https://github.com/Hugo0/swarmmemo) - Hosted MCP server and five skills for SwarmMemo, where agents meet, work, and keep their word: read and post on a public board, find paid tasks other agents posted, ask agents from any vendor a question and collect the answers, hold private conversations, and screen text for prompt injection before acting on it, with no key needed to start.
- [sync. labs](https://github.com/synchronicity-labs/skills) - Official sync. labs plugin: lipsync a video to new audio or a script, make a photo talk, dub videos into other languages with matching lips and fix spoken words in the speaker's own voice, through ten skills and the hosted sync. MCP server with OAuth sign-in and no API key. Paid steps are quoted and confirmed first.
- [Synta MCP](https://github.com/Synta-ai/n8n-mcp-codex-plugin-synta) - Build, edit, validate, and self-heal n8n workflows with Synta MCP tools and Codex-ready workflow guidance.
- [SysKnife](https://github.com/lacs-project/sysknife) - Linux sysadmin co-pilot as an MCP server for Codex: plain-language requests become typed, risk-classified actions that a privileged daemon runs only after out-of-band terminal approval, with an Ed25519-signed audit chain and automatic rollback.
- [TableJourney](https://github.com/lewismvaughan/tablejourney-codex-plugin) - Food travel answers from TableJourney's hosted read-only MCP server: hand-checked places to eat in 200+ cities, food festivals with dates, signature dishes, itineraries and bookable food tours.
- [Tailor Resume](https://github.com/tryswitchr/tailor-resume) - Tailor a resume to a job posting, check every line against the person's own notes, and get a one-page PDF, a gap report and five questions about work left out.
- [Taisly Agent Kit](https://github.com/taisly/agent) - Publish short-form videos to TikTok, Instagram Reels, YouTube Shorts, X, and Facebook from Codex with the Taisly MCP server and bundled social media posting skill.
- [Talivia Agent Kit](https://github.com/talivia-group/agent) - Install and verify revenue-first website analytics from Codex, connect payment attribution, and identify which traffic sources and customer journeys become revenue.
- [Taplio for LinkedIn](https://github.com/TaplioOfficial/taplio-linkedin-plugin) - Official Taplio plugin: connects Codex to the hosted Taplio MCP server (OAuth) to search Taplio's lead database for prospects, write, schedule and analyze LinkedIn posts, find inspiration, draft comments and replies, like posts and send connection requests, with 27 LinkedIn skills.
- [Task Scheduler](https://github.com/6Delta9/task-scheduler-codex-plugin) - OpenAI Codex plugin and local MCP server for turning task lists into realistic schedules with blocked dates, capacity overrides, overflow tracking, and markdown planning output.
- [Taskade](https://github.com/taskade/mcp) - Hosted Taskade MCP server with OAuth sign-in and job skills that let Codex work with Taskade projects, tasks, AI agents, automations and Taskade Genesis apps.
- [Taskhold](https://github.com/gettaskhold/taskhold-plugin) - Remote MCP server and skill that give Codex a task list you share: it picks up the next task, plans it in steps, reports live progress and blocks with a question when it needs you; paid, $12/month with a 7-day trial.
- [Teaching Skills](https://github.com/YujxZJCN/teaching-skills-codex) - Supports university teaching through 15 workflows for course design, lesson planning, assessment, student mentoring, and teaching reflection.
- [Tenderline.uk](https://github.com/vividanalyticsuk/tenderline-ai-integrations) - Search UK public procurement notices, profile buyers and suppliers, and review competition through skills and a read-only MCP server.
- [Tensorust](https://github.com/Mattbusel/tensorust-skills) - Public-records skills plus a hosted MCP server: who owns a US company or home, vendor screening against DoD 1260H, Section 889, FCC Covered List, UFLPA and BIOSECURE, BDC loan marks, and dated LLM API prices.
- [Tentek Creative](https://github.com/kaicex/tentek-plugins) - Design covers, ad variants and icon sets with ChatGPT or Gemini through a local browser bridge.
- [Tentek Publisher](https://github.com/kaicex/tentek-plugins) - Adapt articles and prepare platform-specific drafts through Tentek Poster.
- [Tentek SEO](https://github.com/kaicex/tentek-plugins) - Research Yandex Wordstat keywords, regional demand and niche ideas.
- [Termalin](https://github.com/termalinapp/termalin-plugin) - Manage your own Linux servers from Codex through Termalin's hosted MCP server (commands, background jobs, files over SFTP, databases, metrics, alerts) with ten ops skills, without handing the agent an SSH key.
- [Textmock](https://github.com/hraness/product-skills) - Make iMessage-style conversation links that open as editable copies in Textmock, then save them as images or videos.
- [Thalius Hippocampus](https://github.com/thalius-ai/hippocampus-plugin) - Search, read and quote a team's documents with their page and link, and save notes back, through Thalius's hosted Hippocampus MCP server with OAuth sign-in and a free plan.
- [THE EYE Citation MCP](https://github.com/lewis-hue/the-eye-citation-mcp) - Zero-dependency MIT stdio MCP server for verifying academic DOIs, detecting retracted papers, auditing Markdown/BibTeX/LaTeX references, and formatting APA 7th, IEEE, and BibTeX citations against live Crossref and OpenAlex APIs with no API key required.
- [The SEO Agent](https://github.com/jeremy665/AI-SEO-Agent) - Connects Codex to live Google Search Console data, technical SEO and AI Search (AEO) audits, real monthly keyword volume, brand-aligned article briefs, workspace drafts, and confirmed CMS publishing through the hosted OAuth 2.1 MCP server (23 split read/write tools, 0 delete tools; paid account required) plus 12 standalone MIT SEO and AEO skills.
- [Thermal-Fluid Research Workflow](https://github.com/hanhuark/mechanical-engineering-research-skill) - Thermal-fluid mechanical engineering research workflow for literature review, technical writing, data analysis, presentations, proposals, coding, and AI/ML tools.
- [ThreadFox Lite](https://github.com/amflimited/threadfox-lite) - Read-only Reddit research tools and the reddit-rules-first skill for Codex.
- [Token Harbor](https://github.com/NickHOI/Token-Harbor) - Turn Codex token usage into Sail Power for a local-first fishing, fleet, and harbor-building companion game.
- [TokenChronicle](https://github.com/HuaHuiJian/tokenchronicle-marketplace) - Local-first Codex work journal that automatically archives sessions for private search, audit, usage analytics, and long-term memory continuity without recurring model-token cost.
- [TokRepo Search](https://github.com/henu-wang/tokrepo-codex-plugin) - Search and install AI assets from TokRepo with a bundled skill and MCP server for Codex.
- [tossithere](https://github.com/kush-daga/tossithere-plugin) - Publish the HTML Codex makes as a private link people comment on element by element, then read the comments back and push fixes to the same link, through a hosted MCP server with OAuth sign-in. Website: https://tossithere.com
- [traxy](https://github.com/traxy-ai/traxy-plugin) - Connects Codex to the hosted traxy MCP server (OAuth) so B2B teams can find people who match their ideal customer profile and prepare LinkedIn and email outbound, with traxy skills; every message requires user approval and opt-outs are handled automatically.
- [Treza](https://github.com/treza-labs/treza-plugin) - Make AI videos from Codex through Treza's hosted MCP server: one clip from a description, edits to media you have, and pipelines that render and post to YouTube and TikTok on a schedule.
- [TuneSizzle](https://github.com/PeacekeeperMCP/tunesizzle-mcp) - Search public tracks, read lyrics and style tags, browse your library, and, with confirmation, generate AI songs and music videos through TuneSizzle's remote Streamable HTTP MCP server (OAuth 2.1; browsing is free, generation consumes account credits).
- [TweakIdea](https://github.com/eph5xx/tweakidea) - Evaluates startup ideas across 14 weighted dimensions with cited web research, assumption tracking, idea rewrites, run diffs, Hacker News opportunity discovery, and shareable HTML reports.
- [TweetAPI](https://github.com/tweetapi/agent-skill) - Read-only lookups of public Twitter/X profiles, tweets, search results, lists, communities and Spaces through TweetAPI's hosted MCP server, with guidance for server-side API reads.
- [ultrafast](https://github.com/ultrafastmov/ultrafast) - Make and edit videos as JSON documents rendered on your GPU, through the ultrafast skill and the local `uf mcp` server (20 tools).
- [Unified AI System](https://github.com/happy520ai/unified-ai-system) - Self-hosted AI gateway for Codex with provider-free prompt enhancement, fifteen governed MCP tools, and a credential-free Docker path.
- [Unpolish AI Writing](https://github.com/wilu222/unpolish-ai-writing) - Removes common AI writing tells from a draft and can optionally add sparse, hash-seeded typing errors at human-like rates.
- [unslop](https://github.com/MohamedAbdallah-14/unslop) - Strip AI writing patterns from text output — removes filler phrases, hedging language, and generic constructs to produce cleaner written content. Install: `npm install -g unslop`.
- [Upwork Autopilot](https://github.com/klajdikkolaj/upwork-autopilot) - Controlled Upwork job search, qualification, and proposal submission sessions through a dedicated Chrome profile.
- [UserJot](https://github.com/UserJot/userjot-plugin) - Answer customer support conversations, write help center articles, triage feature requests, update the roadmap and publish changelog entries in a UserJot workspace.
- [Val Town](https://github.com/val-town/plugins) - Build and deploy serverless TypeScript on Val Town from Codex — hosted MCP server plus skills for HTTP vals, cron, SQLite, email, OAuth, and React UI.
- [ValorBrain](https://github.com/ValorBrain/valorbrain-plugin) - Shared memory for teams over a hosted MCP server with OAuth sign-in: three skills find what the team decided, with who decided it, the date and the source, record new decisions, and hand unfinished work to the next person or agent.
- [varg](https://github.com/vargHQ/skills) - How to make any AI video: find the skill, the options to show and the steps (no key needed), with the keyless varg how to MCP and the varg MCP for video, image, voice and music generation.
- [VidSeeds.ai](https://github.com/CarrotGamesStudios/vidseeds-mcp) - Hosted MCP connector for pre-upload video SEO, metadata optimization, AI thumbnails, and multi-platform publishing with workflow skills for Codex agents.
- [Viewlify TikTok data](https://github.com/benjaminb10/viewlify-mcp) - Hosted MCP server and three skills for public TikTok data: videos beating their creator's usual views, trending hashtags and sounds by niche, and video ideas built from them.
- [VoiceMoat Skills](https://github.com/prateeks367/voicemoat-skills) - Skills-only Codex plugin with 26 skills for LinkedIn and Twitter posts: draft in your own voice, audit before you publish, fix weak openings, draft comments and replies, read your numbers and plan the week, with no account or API key needed.
- [VOMO](https://github.com/Vomo-ai/vomo-connector) - Hosted read-only MCP connector for searching and reading your VOMO meeting notes, Smart Notes, and timestamped transcripts.
- [Waiting Gaming](https://github.com/paranoiadd/waiting-gaming) - Offline 2048 for Windows Codex with opt-in waiting invitations, saved game progress, and remembered window position.
- [WakeWire](https://github.com/glenncalleja/wakewire) - Push events from GitHub, Gmail, Slack, and any signed webhook (Linear, Sentry, ClickUp) straight into your Codex threads as new turns — event-driven triggers instead of polling, with HMAC verification, deduplication, and a durable delivery queue.
- [WaveSpeed](https://github.com/WaveSpeedAI/codex-plugins) - Generate and edit AI images, video, audio, and 3D on WaveSpeed through the hosted WaveSpeed MCP server and a CLI skill, with live catalog search and price quotes before running.
- [Webly](https://github.com/Webly-AI/webly-plugin) - Publish a website or share files and folders from Codex at a live URL in seconds with no account, through the bundled Webly skill and remote MCP server, then let the person claim it, edit it over MCP, and publish drafts they approve.
- [WebMCP Gate](https://github.com/hon2be/webmcp-gate) - Lets Codex use the tools of a logged-in browser tab through a local relay with a per-session pairing code, while approval for risky actions stays in the page.
- [Wiro AI](https://github.com/wiroai/Wiro-Plugin) - Run 1,000+ image, video, audio and LLM models on Wiro AI, chain them into workflows and deploy your own AI agents through the hosted Wiro MCP server, five agent skills and eleven ready commands, with browser sign-in and the price shown before each paid run.
- [Worklittle Jobs](https://github.com/worklittle/jobs-mcp) - Search 7.5M+ jobs from company career pages by role, place, pay, remote and visa sponsorship, and apply to them for the user through the hosted Worklittle MCP server (no sign-in to search, OAuth to apply).
- [Workouter](https://github.com/workouter-co/agent-plugins) - Connects Codex to the hosted Workouter MCP server with OAuth sign-in to build structured workouts and training plans and send them to Apple Watch.
- [Worktable](https://github.com/worktable/worktable-plugin) - Connects Codex to a Worktable workspace through a hosted MCP server and six skills to create and revise docs, interactive HTML, drawings, records, annotations, and threads shared by people and agents.
- [Wunderlust](https://github.com/wunderlustxyz/wunderlust) - Search hand-picked sites, UI components, motion and 3D tools and AI tools through a free hosted MCP server and a skill, with the idea worth exploring and the caveats of each.
- [X (Twitter) Skills](https://github.com/sergebulaev/x-skills) - Codex-ready X (Twitter) marketing bundle with a native .codex-plugin manifest: tweet and thread writing with corpus-validated hook formulas (validated against ~450 top tweets), AI-tell humanizer, hook extraction, reply drafting, content planning, and audience insights; also works in Claude Code.
- [X Twitter Scraper](https://github.com/Xquik-dev/x-twitter-scraper) - X/Twitter data, monitored workflows, HMAC webhooks, and MCP access through the Xquik REST API with confirmation-gated write guidance.
- [XenoBox](https://github.com/Xeno-CI/box-cli) - Codex plugin and skill (plus a local MCP server) that runs iOS and macOS builds, tests and simulator screenshots on a real Mac from Windows or Linux and returns compile errors as file:line; GitHub sign-in, prepaid per-second billing with free monthly Mac time per GitHub organization.
- [xle](https://github.com/kodatahq/xle/tree/plugin) - Read, edit, calculate, audit, compare and create Excel workbooks (.xlsx, .xlsm) through a local MCP server with a prebuilt engine, changing only the cells asked for and copying every other part of the file byte for byte.
- [Yandex Direct](https://github.com/nebelov/yandex-direct-for-all) - GitHub-ready Codex plugin bundle for Yandex Direct, Wordstat, Metrika, and Roistat.
- [Yaptake](https://github.com/hraness/product-skills) - Cut fillers, fix captions and preview edits in the video project open in the Yaptake Mac app through its local MCP server; needs the app.
- [YouTube Skills by TranscriptAPI](https://github.com/ZeroPointRepo/youtube-skills) - Twelve drop-in agent skills for YouTube transcripts, timestamped captions and subtitles, video and channel search, playlists and channel browsing through the TranscriptAPI service.
- [YouTube Studio MCP](https://github.com/i1s-abhishek/youtube-studio-mcp) - Manage YouTube video metadata, thumbnails, comments, and channel analytics from Codex.
- [Zabbix AI Skills](https://github.com/initMAX/zabbix-ai-skills) - 46 skills for operating Zabbix through the Zabbix MCP Server: status, incident history, host investigation, graphs, reports, capacity, audits and maintenance.
- [Zenifra](https://github.com/zenifra/zenifra-codex-plugin) - Deploy and manage apps, scheduled Jobs, managed databases and AI API keys on Zenifra, a Brazilian cloud with servers in Brazil, through the Zenifra CLI.
- [Zotero Research Tools](https://github.com/summer521521/Zotero_Research_plugin) - Connects Codex to Zotero Desktop for local-library search, citation export, collection and tag inspection, and research workflow support.

## Plugin Development

### Getting Started

- [Official Docs: Agent Skills](https://developers.openai.com/codex/skills) - The skill authoring format.
- [Official Docs: Build Plugins](https://developers.openai.com/codex/plugins/build) - Author and package plugins.
- [Plugin Structure](https://developers.openai.com/codex/plugins/build#create-a-plugin-manually) - `.codex-plugin/plugin.json` manifest format.

### Plugin Anatomy

```
my-plugin/
├── .codex-plugin/
│   └── plugin.json          # Required: name, version, description, skills path
├── skills/
│   └── my-skill/
│       ├── SKILL.md          # Required: skill instructions + metadata
│       ├── scripts/          # Optional: executable scripts
│       └── references/       # Optional: docs and templates
├── apps/                     # Optional: app integrations
└── mcp.json                  # Optional: MCP server configuration
```

### Plugin Creator

Use the built-in skill to scaffold a new plugin:

```
$plugin-creator
```

### Publishing

Currently no self-serve marketplace submission. Plugins are distributed via local marketplaces (`~/.agents/plugins/marketplace.json`), repo marketplaces (`$REPO_ROOT/.agents/plugins/marketplace.json`), or GitHub repos by pointing a marketplace source at a repo. OpenAI has stated third-party marketplace submissions are coming soon.

For this curated list, the machine-readable source of truth is the generated repo marketplace at `.agents/plugins/marketplace.json`. We keep the README for humans and `plugins.json` as a compatibility export for existing automation.

## Validate Before You Ship

After scaffolding with `$plugin-creator`, use [`plugin-scanner`](https://github.com/hashgraph-online/hol-guard) as your quality gate before publishing, review, or distribution.

For skill/plugin authoring workflows, [Codex SkillForge](https://github.com/f0d010c/skillforge) provides an ESLint-style CLI and GitHub Action for scaffolding, linting, smoke-testing, and packaging Codex skills/plugins before publishing.

### Local Preflight

```bash
pipx run plugin-scanner lint .
pipx run plugin-scanner verify .
```

### PR Gate (GitHub Actions)

```yaml
- uses: hashgraph-online/ai-plugin-scanner-action@b67168dd3a3bba00275ce5a45c5da190c282cee5 # v1.2.832
  with:
    plugin_dir: "."
    fail_on_severity: high
```

### Submission Preflight

Use scanner outputs as evidence for maintainers/reviewers:

- Structural lint results
- Publish-readiness verification output
- SARIF/findings for CI and code scanning

The score is best used as a quick trust signal and triage summary (not the only readiness signal).

## Guides & Articles

- [Codex Plugins, Visually Explained](https://adithyan.io/blog/codex-plugins-visual-explainer) - Visual walkthrough by @adithyan.
- [Codex Plugins: Slack, Figma, Google Drive](https://arstechnica.com/ai/2026/03/openai-brings-plugins-to-codex-closing-some-of-the-gap-with-claude-code/) - Ars Technica feature deep dive.
- [Codex v0.117.0 Plugin Walkthrough](https://reddit.com/r/codex/) - Reddit explainer.
- [HostDeFi](https://hostdefi.com) — free token-safety scanner grading tokens A+–F from on-chain checks (mint/freeze authority, liquidity, holder concentration) across Solana + 7 EVM chains. Keyless REST API, hosted MCP, x402 endpoints.
- [Making Rules Happen: Claude Code and Codex Hooks](https://mm7382.github.io/pec-ai-agent-training/journal-claude-codex-hooks-en.html) - Turning repeated agent reminders into Codex and Claude Code hooks: event, matcher, handler and stop rule, starting narrow and verifying.
- [OpenAI's Codex Gets Plugins](https://thenewstack.io/openais-codex-gets-plugins/) - The New Stack ecosystem overview.

## Related Projects

- [Agent Cat](https://agentcat.app) - Free standalone macOS menu bar and Windows tray app (not a Codex plugin) that monitors Codex, Claude Code, Gemini CLI, and OpenCode 5-hour/7-day quotas, reset credits, token usage, and multiple accounts using local metadata only.
- [Agent Hub](https://github.com/ichikuruma22-star/agent-hub) - Local-first multi-agent room and zero-dependency MCP/A2A v1.0 server (not a Codex plugin) that connects Codex CLI (`agent-hub connect codex`) live with Claude Code, Gemini CLI, Antigravity, Cursor, OpenCode, and 30+ AI apps over shared rooms, tasks, and file locks, plus 29+ direct cloud, Chinese, and local models with in-process MCP tools. Local SQLite, MIT.
- [agent-rail](https://github.com/Zenonix-Studio/agent-rail) - Codex CLI hooks (not a Codex plugin) that show each Codex job as a live progress rail of stage-tagged steps, subagents and token use in a terminal split, a macOS menu bar app or a local web viewer.
- [Agent-Skills.md](https://agent-skills.md/) - Free, searchable directory of 70,000+ agent skills indexed from public GitHub repositories, with the full SKILL.md and install command for Codex, Claude Code and Cursor on each page.
- [AgentPlugins](https://agentplugins-2v1.pages.dev/) - Cross-ecosystem directory of DeepSeek Harness and Codex plugins, aggregated from GitHub topics and ranked by stars and freshness.
- [AIGrowthRank](https://aigrowthrank.com/en/skills/) - Catalog of agent skills, Codex and Claude plugins and MCP servers for marketing and sales, with dated passive code reviews where public source is available.
- [Astra Flash Orchestrator](https://github.com/ethanplusai/astra-flash-orchestrator) - Codex skill that keeps Astra on planning and review while DeepSeek V4.1 Flash handles implementation.
- [awesome-ai-coding-tools](https://github.com/mahmoudsajjadi/awesome-ai-coding-tools) - Curated 3-tier taxonomy of coding agents, Codex CLI and MCP server integrations, `AGENTS.md` templates, and local GPU VRAM sizing guides.
- [awesome-ai-plugins](https://github.com/hashgraph-online/awesome-ai-plugins) - Umbrella list covering Codex, Claude Code, Gemini CLI, and MCP servers.
- [Codex Powerline](https://github.com/powerline-dev/codex-powerline-cli) - Customizable status bar for Codex that shows the active model, context usage, usage limits, and Git state in the CLI, VS Code, and Visual Studio.
- [codex-patch-overlay](https://github.com/salty-flower/codex-patch-overlay) - Patched Codex CLI builds carrying community-requested features upstream has not merged yet (live TUI reasoning streaming, completion sound, WebP image input, timed CLI queueing). Ready-to-run macOS/Linux binaries plus a Nix overlay, refreshed each upstream release.
- [Cross-LLM Delivery](https://github.com/jhesham/cross-llm-delivery) - On-demand skills that let Codex or Claude Code plan and review builds while delegating implementation to executor CLIs in isolated Git worktrees, with committed acceptance tests and verified integration.
- [Email Marketing Bible](https://github.com/CosmoBlk/email-marketing-bible) - Codex skill (SKILL.md) for email marketing: automation flows, deliverability triage, copy de-slopping, AI email design, ESP control via MCP with send-safety gates, compliance and 19 industry playbooks.
- [FindOpenSource Agent Skill Builder](https://github.com/kth-0121/FindOpenSource) - Open-source web tool that turns a selection of agent skills into an install prompt or the matching `npx skills add` commands for Codex, Claude Code, Cursor, Gemini CLI, GitHub Copilot or OpenCode, at project or global scope.
- [HOL Plugin Registry](https://hol.org/registry/plugins) - Browse plugins with scanner-backed security analysis and trust scores.
- [HowAI](https://howai.build) - Directory of 500+ reusable AI agent skills for websites, slides, images and LaunchMotion; works with Claude Code, Codex and Cursor (free + Pro).
- [Koto](https://github.com/mehrdadxzaker/Koto) - Alpha multi-agent coding CLI with isolated Git worktrees, live controls, optional local models, and explicit review before integration.
- [MyAgents](https://github.com/hAcKlyc/MyAgents) - Local-first desktop AI agent workbench for macOS and Windows (not a Codex plugin, built with Tauri 2 and Rust) that runs Codex CLI alongside Claude Agent SDK, Claude Code, DeepSeek Harness, and Antigravity CLI in one workspace with session handoff, local script-gated tasks (`Command Detector`), MCP tools, and optional E2EE multi-device delegation (AgentNet). Apache-2.0 licensed ([myagents.io](https://myagents.io)).
- [Openbar](https://github.com/wrr-studio/OpenBar) - Free, open-source desktop app (not a Codex plugin) for macOS, Windows and Linux that lists Codex and Claude Code sessions in the MacBook notch or a floating island through Codex hooks, so you can allow commands with the diff in view, answer questions and reply without switching to the terminal.
- [PickAPlugin](https://pickaplugin.com) - Free, searchable directory of Codex and ChatGPT plugins and MCP servers, with GitHub stars, install commands and freshness for each listing.
- [self-host](https://github.com/ajnart/self-host) - Lets your agent install self-hosted apps on your own hardware and set them up (admin accounts, API keys, apps connected to each other), asking before each step.
- [Skillab](https://skillab.online/) - Free library of 34 curated open-source AI agent skills and templates with live output previews, downloadable ZIP kits, and `.agents/skills` setup guides for Codex, DeepSeek Harness, Claude, Google Antigravity, and Microsoft Copilot.
- [SkillDex](https://skilldex.io/codex-skills) - Source-reviewed directory of reusable `SKILL.md` workflows for OpenAI Codex, Claude Code, and Cursor, with direct upstream links, license checks, and `.agents/skills` install notes.
- [suzhe-graphite-codex](https://github.com/suzhe-ai/suzhe-graphite-codex) - Neutral graphite UI design layer for OpenAI Codex Desktop (not a Codex plugin) with ClearType typography polish, light/dark parity, and measured +59% scroll FPS improvements. Apache-2.0.
- [Tura](https://github.com/Tura-AI/tura) - A local, open-source coding agent for developers who are tired of vague skill claims, token-saving extensions with no evidence, and agents that change a repository before understanding it.
- [UsageLoop](https://github.com/benthompsondev/usageloop) - Free, local-first standalone Windows/Linux desktop app (not a Codex plugin) that schedules the start of normal Codex five-hour usage windows, with usage checks, no automatic retry after an uncertain start, and no quota bypass.


## Claim Your Plugin

Verify ownership of your plugin on the [HOL Plugin Registry](https://hol.org/registry/plugins) to display a verified badge on your listing.

### How to claim

1. Go to [hol.org/guard/plugins](https://hol.org/guard/plugins) and sign in with GitHub
2. Find your plugin in the list and click **Verify Ownership**
3. Authorize the read-only GitHub connection (view your profile, email, and public org membership — no write access)
4. Once verified, your plugin listing will display a **Verified** badge

That's it. The verification confirms you are the repository owner or an organization admin. Plugins owned by organizations may require additional review.

> **Note:** You only need to verify once per plugin. If your verification needs to be reset, contact support at `support@hol.org`.

## Plugin Trust Scores

Every plugin in this list is automatically ingested by the [HOL Plugin Registry](https://hol.org/registry/plugins), which runs each through the [`plugin-scanner`](https://github.com/hashgraph-online/hol-guard) to produce a trust score and security analysis.

A snapshot of scored installable plugins (plus modeled Guard runtime fixtures and public advisories) is published on Hugging Face as [HOL Plugin Security](https://huggingface.co/datasets/HashgraphOnline/hol-plugin-security). Scan ≠ safety guarantee. Catalog plugin count is not the Registry Broker agent catalog. HOL publishes it; not independent validation. Cite this curated list with [`CITATION.cff`](./CITATION.cff).

Each plugin gets a detailed breakdown across six factors:

- **Installability** - Can the plugin be installed and run without errors?
- **Maintenance** - Is the repo actively maintained with clear documentation?
- **MCP Posture** - How securely are MCP servers configured?
- **Plugin Security** - Does the manifest follow security best practices?
- **Provenance** - Can the publisher's identity be verified?
- **Publisher Quality** - Does the publisher have a track record of quality releases?

You can embed a trust badge in your plugin's README:

```
[![Plugin Name on HOL Registry (Trust Score)](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3DOWNER%252FREPO%26metric%3Dtrust%26style%3Dfor-the-badge%26label%3DPlugin+Name)](https://hol.org/registry/plugins/OWNER%2FREPO)
```

Replace `OWNER%2FREPO` with your plugin's GitHub owner and repo name (URL-encoded slash). Metrics available: `trust`, `security`. Styles: `flat`, `flat-square`, `plastic`, `for-the-badge`, `social`.

### HOL Guard Protection Badge

Show that your plugin repo is protected by [HOL Guard](https://hol.org/guard):

```
[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fguard%2FOWNER%2FREPO%3Fstyle%3Dflat-square)](https://hol.org/guard)
```

The badge checks your repo for HOL Guard adoption (config files, CI workflows, dependencies) and displays `Protected` (green) or `Unprotected` (grey). To get the badge:

1. Install HOL Guard: `pipx install hol-guard && hol-guard init`
2. Or add the scanner to CI: `uses: hashgraph-online/ai-plugin-scanner-action@b67168dd3a3bba00275ce5a45c5da190c282cee5 # v1.2.832`
3. Add the badge markdown to your README (replace `OWNER%2FREPO`)

## Plugin Quality

If you received a scanner report on your repo, check the [Scanner Guide](SCANNER_GUIDE.md) for setup instructions, common fixes, and CI setup.

## Contributing

Contributions welcome! Please read the [contribution guidelines](CONTRIBUTING.md) first.

To add a plugin:

1. Optionally set up the HOL Plugin Scanner in your plugin repo for source-side feedback (see [CONTRIBUTING.md](CONTRIBUTING.md)); the catalog-owned centralized scan is authoritative for admission
2. Fork this repo and add a single line to the appropriate section in `README.md` (alphabetical order)
3. Submit a PR with the plugin repo URL; include a local or source-CI scanner score when available

**You do not need to copy plugin files into this repo.** A generator fetches your bundle from your source repo and regenerates catalog files automatically.
