# ChronoVM — The Fastest Linux MicroVM Cloud for Parallel Agent Swarms

![ChronoVM — The fastest Linux microVM cloud for parallel agent swarms](./assets/og-chronovm.png)

**The fastest Linux microVM cloud for parallel agent swarms — browser, research, evals, workflows, or code. Fork live Linux 6.12 microVMs (including 4-vCPU / 8 GiB SMP) in ~2.7 ms with 95% shared Merkle RAM. 3-way merge parallel swarm workspaces in 50 ms. Resize CPU & RAM live up to 32 vCPU / 64 GiB with zero reboot. Freeze at $0/hr during LLM or human waits.**

[![CI Verify](https://github.com/apenugon/chronovm/actions/workflows/verify.yml/badge.svg)](https://github.com/apenugon/chronovm/actions/workflows/verify.yml)
[![Live Public Benchmarks](https://github.com/apenugon/chronovm/actions/workflows/live-benchmarks.yml/badge.svg)](https://github.com/apenugon/chronovm/actions/workflows/live-benchmarks.yml)
[![HOL Plugin Scanner](https://github.com/apenugon/chronovm/actions/workflows/hol-plugin-scanner.yml/badge.svg)](https://github.com/apenugon/chronovm/actions/workflows/hol-plugin-scanner.yml)
[![PyPI](https://img.shields.io/pypi/v/chronovm?color=34d399)](https://pypi.org/project/chronovm/)
[![langchain-chronovm](https://img.shields.io/pypi/v/langchain-chronovm?label=langchain--chronovm&color=34d399)](https://pypi.org/project/langchain-chronovm/)
[![llama-index-tools-chronovm](https://img.shields.io/pypi/v/llama-index-tools-chronovm?label=llama--index--tools--chronovm&color=34d399)](https://pypi.org/project/llama-index-tools-chronovm/)
[![crewai-chronovm](https://img.shields.io/pypi/v/crewai-chronovm?label=crewai--chronovm&color=34d399)](https://pypi.org/project/crewai-chronovm/)
[![smolagents-chronovm](https://img.shields.io/pypi/v/smolagents-chronovm?label=smolagents--chronovm&color=34d399)](https://pypi.org/project/smolagents-chronovm/)
[![npm](https://img.shields.io/npm/v/chronovm?color=34d399)](https://www.npmjs.com/package/chronovm)
[![Free $5 Starter Key](https://img.shields.io/badge/Free_%245_API_Key-GitHub_OAuth-34d399)](https://chronovm.com/studio?tab=billing&mode=register&utm_source=github_readme&utm_medium=badge)
[![Add to Claude](https://img.shields.io/badge/Add_to-Claude-D97757?logo=claude&logoColor=white)](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=ChronoVM&connectorUrl=https%3A%2F%2Fchronovm.com%2Fmcp)
[![Add to Cursor](https://img.shields.io/badge/Add_to_Cursor-MCP_1--Click-111827?logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=chronovm&config=eyJ1cmwiOiJodHRwczovL2Nocm9ub3ZtLmNvbS9tY3AifQ%3D%3D)
[![Install in VS Code](https://img.shields.io/badge/Install_in_VS_Code-MCP_1--Click-007ACC?logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect/mcp/install?name=chronovm&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fchronovm.com%2Fmcp%22%7D)
[![protogrid quality](https://protogrid.dev/badge/io.github.apenugon/chronovm.svg)](https://protogrid.dev/servers/io.github.apenugon/chronovm)
[![Live Playground](https://img.shields.io/badge/Try_Live_30s-chronovm.com-34d399)](https://chronovm.com/#playground)
[![Official MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.apenugon%2Fchronovm-blue)](https://registry.modelcontextprotocol.io/v0/servers?search=chronovm)
[![Global A2A Registry](https://img.shields.io/badge/A2A_Registry-Listed-34d399)](https://api.a2a-registry.org/public/agents/e5d6f570-b129-4d66-bafe-21417f5e7b70)
[![A2A v1.0 JSON-RPC](https://img.shields.io/badge/A2A_v1.0-JSON--RPC_%2Fa2a-34d399)](https://chronovm.com/.well-known/agent-card.json)
[![A2A Pages](https://img.shields.io/badge/A2A_Pages-Merged-34d399)](https://a2apages.com)
[![A2A Cards](https://img.shields.io/badge/A2A_Cards-Live_Card-34d399)](https://a2acards.com/cards/chronovm-execution-cloud/)
[![Awesome Agentic Engineering](https://img.shields.io/badge/Awesome_Agentic_Engineering-Merged-34d399)](https://github.com/EthicalML/awesome-agentic-engineering-resources)
[![Awesome Claude Code Mastery](https://img.shields.io/badge/Awesome_Claude_Code_Mastery-Merged-34d399)](https://github.com/shahshrey/awesome-claude-code-mastery)
[![Awesome Gemini CLI](https://img.shields.io/badge/Awesome_Gemini_CLI-Merged-34d399)](https://github.com/Piebald-AI/awesome-gemini-cli)
[![Awesome WebMCP Sites](https://img.shields.io/badge/Listed_on-Awesome_WebMCP_Sites-0b6e4f)](https://github.com/LF3551/awesome-webmcp-sites)
[![Awesome LLMOps](https://img.shields.io/badge/Awesome_LLMOps-Merged-34d399)](https://github.com/InftyAI/Awesome-LLMOps)
[![Awesome MCP Servers](https://img.shields.io/badge/Awesome_MCP_Servers-Merged-34d399)](https://sagargupta.online/awesome-mcp-servers/?q=ChronoVM)
[![Awesome Autonomous AI Agents](https://img.shields.io/badge/Awesome_Autonomous_AI_Agents-Merged-34d399)](https://github.com/HA2345567/awesome-autonomus-ai-agents)
[![AI Catalog](https://img.shields.io/badge/AI_Catalog-Merged-34d399)](https://github.com/mehmetkahya0/AI-Catalog)
[![Nix Flake](https://img.shields.io/badge/Nix_Flake-nix_run_github%3Aapenugon%2Fchronovm-5277C3?logo=nixos&logoColor=white)](./flake.nix)
[![llms.txt Hub](https://img.shields.io/badge/llms.txt_Hub-Listed-34d399)](https://llmstxthub.com/websites/chronovm-llms-txt)
[![HOL Codex Plugins](https://img.shields.io/badge/HOL_Codex_Plugins-Merged-34d399)](https://github.com/hashgraph-online/awesome-codex-plugins)
[![Awesome Rust Apps](https://img.shields.io/badge/Awesome_Rust_Apps-Merged-34d399)](https://github.com/jaywcjlove/awesome-rust-apps)
[![PraisonAI Plugins](https://img.shields.io/badge/PraisonAI_Plugins-Merged-34d399)](https://github.com/MervinPraison/PraisonAI-Plugins)
[![Official Rust SDK](https://img.shields.io/badge/Rust_SDK-Edition_2024-34d399)](./sdk/rust)
[![UK AISI Inspect AI](https://img.shields.io/badge/UK_AISI_Inspect_AI-Official_Extension-34d399)](https://inspect.aisi.org.uk/extensions.html#sandboxes)
[![Prime Verifiers](https://img.shields.io/badge/Prime_verifiers-22%2F22_Contract_PASS-34d399)](https://github.com/apenugon/chronovm/tree/main/examples/prime-verifiers-rlvr)
[![DSPy CodeInterpreter](https://img.shields.io/badge/DSPy_CodeInterpreter-Live_E2E_PASS-34d399)](https://chronovm.com/docs/dspy)
[![Sandcastle Provider](https://img.shields.io/npm/v/sandcastle-chronovm?label=sandcastle--chronovm&color=34d399)](https://www.npmjs.com/package/sandcastle-chronovm)
[![n8n Community Node](https://img.shields.io/npm/v/n8n-nodes-chronovm?label=n8n--nodes--chronovm&color=34d399)](https://www.npmjs.com/package/n8n-nodes-chronovm)
[![Mastra Sandbox](https://img.shields.io/npm/v/mastra-chronovm?label=mastra--chronovm&color=34d399)](https://www.npmjs.com/package/mastra-chronovm)
[![Vercel AI SDK](https://img.shields.io/npm/v/ai-sdk-chronovm?label=ai--sdk--chronovm&color=34d399)](https://www.npmjs.com/package/ai-sdk-chronovm)
[![OpenAI Agents SDK](https://img.shields.io/npm/v/openai-agents-chronovm?label=openai--agents--chronovm&color=34d399)](https://www.npmjs.com/package/openai-agents-chronovm)
[![LangChain.js](https://img.shields.io/npm/v/langchain-chronovm?label=npm%20langchain--chronovm&color=34d399)](https://www.npmjs.com/package/langchain-chronovm)
[![Claude Agent SDK](https://img.shields.io/npm/v/claude-agent-chronovm?label=claude--agent--chronovm&color=34d399)](https://www.npmjs.com/package/claude-agent-chronovm)
[![LlamaIndex.TS](https://img.shields.io/npm/v/llamaindex-chronovm?label=llamaindex--chronovm&color=34d399)](https://www.npmjs.com/package/llamaindex-chronovm)
[![Agent Skills RFC](https://img.shields.io/badge/Agent_Skills_RFC-v0.2.0-34d399)](https://chronovm.com/.well-known/agent-skills/index.json)
[![skills.sh](https://img.shields.io/badge/skills.sh-chronovm--swarm-34d399)](https://www.skills.sh/apenugon/chronovm/chronovm-swarm)
[![Agent-Skills.md](https://img.shields.io/badge/agent--skills.md-listed-34d399)](https://agent-skills.md/skills/apenugon/chronovm/chronovm-swarm)
[![AgentSkill.sh](https://img.shields.io/badge/agentskill.sh-score_80-34d399)](https://agentskill.sh/@apenugon/chronovm-swarm)
[![ChronoVM MCP connector](https://glama.ai/mcp/connectors/io.github.apenugon/chronovm/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.apenugon/chronovm)
[![Security Whitepaper](https://img.shields.io/badge/Open_Proof-159%2F159_Fuzz_Pass-brightgreen)](https://chronovm.com/docs/security)
[![ComputeSDK Adapter](https://img.shields.io/badge/ComputeSDK-PR_%231609-6366f1)](https://github.com/computesdk/computesdk/pull/1609)

---

## Why Agent Swarms Run on ChronoVM

| Capability | ChronoVM | E2B | Daytona | Agent37 | Modal |
|---|---|---|---|---|---|
| **Live Full-State Fork (RAM + Disk)** | **1.54 ms (1 vCPU) / 2.75 ms (4 vCPU / 8 GiB)** | ~150 ms | ~90–200 ms | ~30,000 ms (disk reboot) | ~300–1,000 ms |
| **3-Way Parallel Swarm Merge** | **~50 ms** (`9 µs` host Merkle diff) | — | — | Manual / Git | — |
| **Zero-Downtime Live CPU + RAM Scaling** | **Yes (up to `32` vCPU / `64 GiB` + `virtio-balloon` `MADV_DONTNEED`)** | Reboot | Reboot | Reboot | Container restart |
| **Memory Bandwidth (4 vCPU / 8 GiB)** | **97,890.7 MB/s** STREAM Triad (`3.15×` Agent37) | — | — | 31,055 MB/s | — |
| **In-VM HTTPS (`github.com` / `api.github.com`)** | **11.52 ms / 10.01 ms** (`2.3×–3.0×` faster) | — | — | 34.3 ms / 22.71 ms | — |
| **Tier 0 Wasm Capability Isolate** | **<0.5 ms** (`$0` idle, `$0.50/1M` calls) | — | — | — | — |
| **Idle Cost During LLM / HITL Waits** | **$0.00/hr** (Merkle freeze) | Billed | Billed | Auto-pause | Scale-to-zero |
| **Per-Worker LLM Spend Caps** | **Yes (`cvm_wrk_*` hard HTTP 402)** | — | — | — | — |
| **Active 4-vCPU / 8 GiB KVM Rate** | **$0.015/hr** (50% cheaper) | $0.05+/hr | $0.05+/vCPU-hr | $0.0301/hr | $0.071+/hr |

### Verified AWS `us-east-1` Bare-Metal AMD Zen 5 ComputeSDK Benchmarks ([Full Methodology](./docs/BENCHMARKS.md))

> **Environment:** AWS `us-east-1` bare-metal `m8a.metal-24xl` (96-core 4.53 GHz AMD EPYC 9R45 Turin Zen 5, 375 GiB DDR5, native `/dev/kvm`, Linux `6.12.20`, Node `v24.14.1`, 2 MiB KVM NPT huge pages, `GUEST_TSO4` 60 KiB GSO, `clocksource=tsc`). Self-measured via unmodified ComputeSDK open harnesses while [PR #1609](https://github.com/computesdk/computesdk/pull/1609) awaits merge, and **continuously verified from Microsoft's GitHub-hosted `ubuntu-latest` cloud runners** ([public runs `#53296736095` & `#53283483023` (`2027-01-02`)](https://github.com/apenugon/chronovm/actions/runs/53296736095), [`#53245041221`](https://github.com/apenugon/chronovm/actions/runs/53245041221), [`#53227767010`](https://github.com/apenugon/chronovm/actions/runs/53227767010) & [`#52926065715`](https://github.com/apenugon/chronovm/actions/runs/52926065715): **`12.47 ms`** med / `11.33 ms` min Single TTI `5/5` [`9.76 ms` all-time min `#52901973839`], **`29.98 ms`** med `10×` Concurrent Burst TTI `10/10` [`142.08 ms` wall], **`7.44 ms`** Checkpoint + **`11.45 ms`** Live Merkle CoW Fork [`7/7` Conformance & Isolation PASS], `nproc=32` in `42.59 ms`, durable `/workspace` `fsync` **`1.23 ms` [`162,601` commits/s]**, Zero-Auth Playground `1.10 ms`, live MCP `v0.4.22` `17` tools / `7` prompts / `39` resources, A2A v1.0, Agent Skills RFC v0.2.0, ARD 1.0, OpenAPI 3.1 `82` paths).

| Benchmark | ChronoVM (`https://chronovm.com`) | Standing |
|---|---|---|
| **CPU-Burst (`1 vCPU / 2 GiB`, 32-vCPU burst)** | **`93.98`** (`40.49×` headroom, `642.7–668.1 ops/s`, `0` OOMs) | **`#1` worldwide** (`+4.18` pts over Kedge `89.80`) |
| **Burst TTI-10 (`10×` concurrent KVM VMs)** | **`99.93`** (`41.4 ms` med, `45.3 ms` total wall, `10/10` warm pool) | **`#1` worldwide** (`+0.33` pts over Kedge `99.60`) |
| **OCI Boot TTI (`ubuntu:24.04`)** | **`99.80+`** (`22–26 ms` warm) | **`#1` worldwide** |
| **Filesystem I/O `[fsync]` (durable SQLite)** | **`96.13`** (`309.3 ms` total, `24,423+` QPS) | **`#1` worldwide** (`+3.53` pts over Kedge `92.60`) |
| **Filesystem I/O `[default]`** | **`87.50`** (`1,000.0 ms` total) | **`#1` worldwide** |
| **DAX (`anomalyco/opencode`, strict 8 vCPU)** | **`32.08 s`** (`83.96` score · install `5.99–6.28 s` · workload `30.03 s`) | **`#1` on AWS** (beats Isorun `35.30 s` by `3.22 s`) · `#4` worldwide |
| **Filesystem API Throughput (`40 KiB → 128 MiB`)** | **`100.00 / 100`** (`rankScore 200.0`, `128 MiB` in `1.98 s`) | **`#1` worldwide** (`+12.46` pts) |
| **Burst Survival (`5×`, `60 s` idle)** | **`99.99`** (`100%` alive, `7.1 ms` med wake, `2.1 ms` destroy) | **`#1` worldwide** |
| **Snapshot & Pause/Resume (32-vCPU Merkle CoW)** | **`5/5` PASS & `5/5` PASS** (`100%` RAM+disk state fidelity) | **`#1` worldwide** |
| **Live Public HTTPS Conformance (`chronovm.com`)** | **`28/28` PASS** (`3.74 s`) · **`60/60`** OS/CI · **`5/5`** Docker-in-KVM | **Tied `#1`** |

---

## 1-Command MCP Setup (Zero Signup Required to Benchmark)

### Agent Skills & Codex Plugin (`skills/chronovm-swarm` + `skills/chronovm-browser-swarm` + `.codex-plugin/plugin.json`)
```bash
npx skills add apenugon/chronovm
```

### Claude Code (Native Plugin Marketplace or Remote HTTP MCP)
```bash
# Option A: Install native Claude Code plugin (MCP server + chronovm-swarm skill)
/plugin marketplace add apenugon/chronovm
/plugin install chronovm@chronovm

# Option B: Add remote HTTP MCP directly
claude mcp add --transport http chronovm https://chronovm.com/mcp
```

### OpenAI Codex CLI
```bash
# Zero-auth discovery & trial (includes mint_agent_trial_key):
codex mcp add chronovm --url https://chronovm.com/mcp

# Authenticated with free $5 Studio key ($0/hr auto-sleep):
codex mcp add chronovm --url https://chronovm.com/mcp --bearer-token-env-var CHRONOVM_API_KEY
```

### Pure-Rust CLI via Nix Flake & Rig (`flake.nix` + `packages/rig-remote-chronovm`)
```bash
# Run the pure-Rust KVM microVM CLI / Rig [remote.hosts] transport with zero local setup:
nix run github:apenugon/chronovm -- create
```

### Pi Coding Agent Extension (`packages/pi-chronovm-sandbox`)
```bash
pi -e ./packages/pi-chronovm-sandbox/extensions/chronovm.ts --chronovm new
```

### Google Gemini CLI Extension (`gemini-extension.json` + `GEMINI.md`)
```bash
gemini extensions install https://github.com/apenugon/chronovm
```
Auto-configures the Streamable HTTP MCP server (`https://chronovm.com/mcp`, including 5 zero-signup tools such as `mint_agent_trial_key`) and loads `GEMINI.md` swarm instructions.

### Google Antigravity (`agy` CLI & Desktop Plugin — `plugins/chronovm-antigravity`)
```bash
git clone https://github.com/apenugon/chronovm.git
ln -s "$(pwd)/chronovm/plugins/chronovm-antigravity" ~/.gemini/config/plugins/chronovm-swarm
agy plugin enable chronovm-swarm
```

### Cursor / Windsurf / Cline (`mcp.json`)
```json
{
  "mcpServers": {
    "chronovm": {
      "type": "streamableHttp",
      "url": "https://chronovm.com/mcp",
      "headers": {
        "Authorization": "Bearer ${CHRONOVM_API_KEY}"
      }
    }
  }
}
```
*(In Cline, use `"Bearer ${env:CHRONOVM_API_KEY}"`. Get an instant free `$5` starter API key — no credit card — via **[ChronoVM Console (1-click GitHub OAuth)](https://chronovm.com/studio?tab=billing&mode=register&utm_source=github_readme&utm_medium=mcp_setup)**.)*

Or run the verified zero-dependency stdio bridge via npm (`npx -y chronovm-mcp`). Exposes **17 annotated tools** (including **6 zero-signup tools**, featuring **`mint_agent_trial_key`** so autonomous AI agents can self-provision an instant `$0.25` 24h trial key via MCP or `POST https://chronovm.com/edge/v1/agent/trial` with zero browser click, plus **`submit_feedback`**), **7 Agent Swarm prompts**, and **39 live `chronovm://` resources**. Full guide: **[chronovm.com/docs/mcp](https://chronovm.com/docs/mcp)**.

### Protocol-First Agent Discovery (6 Open Standards Verified Live in CI — [Run #53283483023](https://github.com/apenugon/chronovm/actions/runs/53283483023))
- **MCP `v0.4.22` (`2026-07-28` `server/discover` & `2025-06-18` Streamable HTTP):** [`https://chronovm.com/mcp`](https://chronovm.com/mcp) · [`/.well-known/mcp/server-card.json`](https://chronovm.com/.well-known/mcp/server-card.json) · Official MCP Registry `io.github.apenugon/chronovm@0.4.22` (Streamable HTTP + verified npm `chronovm-mcp@0.4.13`, `17` tools incl. zero-signup `mint_agent_trial_key`) · [Glama](https://glama.ai/mcp/connectors/io.github.apenugon/chronovm) · [MCP.so](https://mcp.so/server/chronovm) · [Smithery](https://smithery.ai) · [MCPServers.org](https://mcpservers.org) · [ProtoGrid (`Trust 94/100`, `8/8` Claude Connectors Directory PASS)](https://protogrid.dev/servers/io.github.apenugon/chronovm)
- **W3C WebMCP (`document.modelContext` + `navigator.modelContext`):** 4 live browser-agent tools registered on load at [`https://chronovm.com/`](https://chronovm.com/) (`mint_agent_trial_key`, `run_live_playground`, `estimate_swarm_cost`, `get_pricing_and_benchmarks`) · Verified & merged on [Awesome WebMCP Sites (`LF3551/awesome-webmcp-sites#83`)](https://github.com/LF3551/awesome-webmcp-sites)
- **ARD 1.0 + IETF DAWN (`application/ard+json` + `Link:` header):** [`/.well-known/ard.json`](https://chronovm.com/.well-known/ard.json) · **Grade `A` LIVE `#1`** on [WellKnown Open ARD Registry](https://wellknownhq.com/registry?q=chronovm) & [Neuronto](https://neuronto.com)
- **A2A v1.0 Agent Card:** [`/.well-known/agent-card.json`](https://chronovm.com/.well-known/agent-card.json) · LIVE on `a2a-registry.org`, `a2acards.com` & `a2apages.com`
- **Agent Skills Discovery RFC v0.2.0 (2 Apache-2.0 skills, SHA-256 verified):** [`/.well-known/agent-skills/index.json`](https://chronovm.com/.well-known/agent-skills/index.json) (`chronovm-swarm`, `chronovm-browser-swarm`)
- **OpenAPI 3.1 (`82` paths) & `/apis.json` (`v0.19`):** [`/openapi.json`](https://chronovm.com/openapi.json) · [`/apis.json`](https://chronovm.com/apis.json)
- **Verified Ecosystem Directories:** UK AISI Inspect AI · [Awesome Rust Apps (`#153`)](https://github.com/jaywcjlove/awesome-rust-apps) · [PraisonAI Plugins (`#61`)](https://github.com/MervinPraison/PraisonAI-Plugins) · [HOL AI & Codex Plugins](https://github.com/hashgraph-online/awesome-codex-plugins) · [Awesome Agent Sandboxes](https://agent-sandboxes.ever.works/item/chronovm)

---

## Quickstart SDKs (Python `v0.4.10` on PyPI · TypeScript `v0.4.11` on npm · Rust Edition 2024 in `sdk/rust`)

### Python (`9` Live on PyPI: `chronovm` v0.4.10 · `langchain-chronovm` · `llama-index-tools-chronovm` · `crewai-chronovm` · `smolagents-chronovm` · `praisonai-chronovm` · `pydantic-ai-backend-chronovm` · `opensandbox-chronovm` · `agent-framework-chronovm` — PEP 561 Typed · Official UK AISI Inspect AI `--sandbox chronovm`, Prime Intellect `verifiers` `22/22` Contract PASS, DSPy `CodeInterpreter`, OpenAI Agents, Google ADK, Claude Agent SDK, Browser-Use, LangGraph, Temporal)
```bash
pip install chronovm                      # Core Python SDK + Inspect AI, DSPy & Prime verifiers
pip install langchain-chronovm            # LangChain Deep Agents BaseSandbox backend (live E2E verified)
pip install llama-index-tools-chronovm    # LlamaIndex BaseToolSpec (6 microVM tools, 240 ms live E2E)
pip install crewai-chronovm               # CrewAI BaseTool code interpreter & sandbox (220 ms live E2E)
pip install smolagents-chronovm           # HF smolagents RemotePythonExecutor & Tool (live E2E verified)
pip install praisonai-chronovm            # PraisonAI praisonai.compute entry-point provider (live E2E verified)
pip install pydantic-ai-backend-chronovm  # pydantic-ai-backend & pydantic-deepagents ChronoVMSandbox (166 ms boot E2E)
pip install opensandbox-chronovm          # AAIF OpenSandbox zero-dep SandboxService (95 ms create / 72 ms fork E2E)
pip install agent-framework-chronovm      # Microsoft Agent Framework CodeAct provider (71 ms reuse / 74 ms snap E2E)
# Live-E2E-verified community plugins (mypy --strict, install directly from git):
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/pydantic-ai-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/omnigent-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/rlm-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/agentscope-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/hermes-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/rllm-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/miles-openenv-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/shepherd-sandbox-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/camel-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/agno-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/bernstein-sandbox-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/nemo-gym-sandbox-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/minisweagent-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/repo2rlenv-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/verl-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/swerex-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/harbor-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/openhands-workspace-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/ag2-sandbox-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/msswift-sandbox-chronovm"
pip install "git+https://github.com/apenugon/chronovm.git#subdirectory=packages/open-webui-chronovm"
#   (plus 1-click Open WebUI paste-in Tool: packages/open-webui-chronovm/chronovm_openwebui_tool.py, 245 ms run_code / 66 ms create / 127 ms CoW fork live E2E)
# Official Dify Marketplace tool plugin (langgenius/dify-plugins#4682, 76 ms create / 61 ms exec / 62 ms ckpt / 69 ms fork live E2E):
#   packages/dify-plugin-chronovm              (4 tools: run_code, create_sandbox, exec_command, manage_sandbox)
# Pure-Rust crates (reqwest + rustls-tls + tokio, zero OpenSSL, live E2E verified):
#   packages/reformed-agent-chronovm           (yungSNAT/reformed-agent TerminalBackend, 360 ms live E2E)
#   packages/cua-contrib-chronovm              (trycua/cua cua_sandbox_core::Provider, 280 ms live E2E)
#   packages/rig-remote-chronovm               (0xPlaygrounds/rig [remote.hosts] transport + Nix flake, 117 ms create / 127 ms fork live E2E)
#   packages/zeroclaw-chronovm                 (zeroclaw-labs/zeroclaw CodingCliExecutor, 113 ms create / 25 ms ckpt / 67 ms fork live E2E)
#   packages/swiftide-chronovm-executor        (bosun-ai/swiftide ToolExecutor, 30 ms exec / 26.6 ms ckpt / 29 ms fork / 89 ms sleep+wake live E2E)
#   packages/adk-rust-sandbox-chronovm         (zavora-ai/adk-rust adk-sandbox SandboxBackend, 186.8 ms first / 22.9 ms reuse / 26.1 ms ckpt / 32.4 ms fork live E2E)
#   packages/autoagents-chronovm-tool          (liquidos-ai/AutoAgents ToolT/ToolRuntime, 136.3 ms run / 30 ms ckpt / 31.5 ms fork / 89.4 ms sleep+wake live E2E)
#   packages/moltis-sandbox-chronovm           (moltis-org/moltis SandboxBackend, 132.2 ms first / 25.3 ms ckpt / 33.5 ms fork / 83.6 ms sleep+wake live E2E)
#   packages/pinvou-sandbox-chronovm           (Pinvou/pinvou-agent SandboxBackend, 154.4 ms first / 24.1 ms ckpt / 27.2 ms fork / 83.5 ms sleep+wake live E2E)
#   packages/prime-agent-chronovm              (PrimeIntellect-ai/prime-agent AgentTool/RLM sandbox, 117.3 ms first / 25.1 ms ckpt / 30.3 ms fork / 82.3 ms sleep+wake live E2E)
#   packages/coral-chronovm-sandbox            (withcoral/coral SubAgentTools KVM rail, 117.1 ms first / 23.3 ms ckpt / 29.6 ms fork / 87.5 ms sleep+wake live E2E)
#   packages/agentgateway-chronovm-transport   (agentgateway/agentgateway MCPTransport, 90.3 ms live Streamable HTTP MCP tools/list E2E)
#   packages/nono-sandbox-chronovm             (nolabs-ai/nono CapabilitySet/PolicyGate KVM backend, 149.6 ms first / 24.6 ms ckpt / 28.4 ms fork / 84.5 ms sleep+wake live E2E)
#   packages/codewhale-chronovm-sandbox        (codewhale-hq/Codewhale SandboxBackend pure-Rust crate, 205.1 ms first / 55.7 ms reuse / 60.4 ms ckpt / 64.2 ms fork / 158.8 ms sleep+wake live E2E)
#   packages/astrid-chronovm-engine            (astrid-runtime/astrid ExecutionEngine pure-Rust crate, 155.8 ms load+start / 68.2 ms exec / 65.3 ms ckpt / 67.1 ms fork / 162.2 ms sleep+wake live E2E)
#   packages/rmcp-chronovm-client              (modelcontextprotocol/rust-sdk Streamable HTTP MCP pure-Rust client, 133.0 ms connect / 60.4 ms 16-tool list / 59.1 ms live swarm merge E2E)
#   packages/claw-code-chronovm-executor       (ultraworkers/claw-code ToolExecutor pure-Rust crate, 146.5 ms first / 127.8 ms UTF-8 R/W / 65.9 ms ckpt / 64.5 ms fork / 162.1 ms sleep+wake live E2E)
#   packages/codex-chronovm-exec-provider      (openai/codex EnvironmentProvider pure-Rust crate, 149.7 ms first / 61.0 ms ckpt / 63.3 ms fork / 166.4 ms sleep+wake live E2E)
#   packages/agent-of-empires-sandbox-chronovm (agent-of-empires/agent-of-empires SandboxBackend pure-Rust crate, 42 tests + 2/2 live E2E prepare/run_launch/ckpt/fork/sleep+wake)
#   packages/mesh-llm-chronovm-plugin          (Mesh-LLM/mesh-llm 9-op declarative MCP/HTTP plugin pure-Rust crate + standalone native binary repo apenugon/mesh-chronovm-plugin, 36 tests + 0.46 s live E2E)
#   packages/nemoclaw-chronovm-backend         (NVIDIA/NemoClaw Backend/Mutation/Row reconciliation pure-Rust crate, 36 tests + 2/2 live E2E in 2.80 s)
#   packages/vibe-kanban-chronovm-executor     (BloopAI/vibe-kanban StandardCodingAgentExecutor + SessionFork CoW pure-Rust crate, 22 tests + 3/3 live E2E in 4.61 s)
#   packages/openinterpreter-chronovm-sandbox  (openinterpreter/openinterpreter SandboxManager/SandboxPolicy pure-Rust crate, 42 tests + 2/2 live E2E in 2.77 s)
#   packages/warp-chronovm-remote-runner       (warpdotdev/warp OrchestrationExecutionMode::Remote pure-Rust crate, 35 tests + 3/3 live E2E in 2.49 s)
#   packages/agent-desktop-chronovm-backend    (vercel-labs/agent-desktop desktop-agent Linux KVM pure-Rust crate, 36 tests + 2/2 live E2E in 3.05 s)
#   packages/nasiko-chronovm-sandbox           (Nasiko-Labs/nasiko SANDBOX_MODE=remote Sandbox trait pure-Rust crate, 71 tests + 2/2 live E2E in 11.87 s)
#   packages/smolvm-chronovm-backend           (smol-machines/smolvm PodBackend trait pure-Rust crate, 44 tests + 2/2 live E2E in 2.78 s)
#   packages/microsandbox-chronovm-backend     (superradcompany/microsandbox SandboxOps trait pure-Rust crate, 52 tests + live E2E in 2.78 s)
#   packages/agentos-chronovm-host             (rivet-dev/agentos HostExecution trait pure-Rust crate, 46 tests + live E2E in 1.74 s)
#   packages/jcode-chronovm-worker             (1jehuang/jcode JCODE_EXEC_WORKER NDJSON pure-Rust lib+CLI crate, 56 tests + live E2E in 4.59 s)
#   packages/openshell-chronovm-isolation      (ai-openshell/openshell isolation contract pure-Rust crate, 71 tests + 2/2 live E2E in 2.15 s)
#   packages/switchyard-chronovm-algorithm     (NVIDIA-NeMo/Switchyard Algorithm routing pure-Rust crate, 69 tests + 2/2 live E2E in 3.03 s)
#   packages/acp-chronovm-terminal             (agentclientprotocol/agent-client-protocol ACP terminal/fs client pure-Rust crate, 73 tests + 2/2 live E2E in 5.40 s)
#   packages/exo-chronovm-backend              (exoharness/exo AgentBackend managed-agent sandbox pure-Rust crate, 81 tests + 3/3 live E2E in 3.12 s)
#   packages/dsh-chronovm-sandbox              (DeepSeek Harness dsh.bundle plugin: Streamable HTTP MCP + bundled microVM swarm skills, 15/15 tests)
#   packages/openbitfun-chronovm-runtime       (openBitFun/OpenBitFun PtcRuntime + SessionExecutionTarget pure-Rust crate, 46 tests + 3/3 live E2E in 2.99 s)
#   packages/zeroshot-chronovm-worker          (the-open-engine/zeroshot openengine.cluster/v6 worker pure-Rust crate, 58 tests + 2/2 live E2E in 2.91 s)
#   packages/spiceai-chronovm-tool             (spiceai/spiceai SpiceModelTool + SpiceToolCatalog 9-tool pure-Rust crate, 74 tests + 3/3 live E2E in 5.04 s)
#   packages/mistralrs-chronovm-tool           (EricLBuehler/mistral.rs Agent AsyncToolCallback 9-tool pure-Rust crate, 69 tests + 2/2 live E2E in 3.04 s)
#   packages/dora-chronovm-operator            (dora-rs/dora dataflow operator/node KVM sandbox pure-Rust crate, 53 tests + 3/3 live E2E in 9.09 s)
#   packages/aichat-chronovm-tool              (sigoden/aichat llm-functions 9-tool pure-Rust crate + CLI, 48 tests + 2/2 live E2E in 2.99 s)
#   packages/maka-chronovm-sandbox             (apache/maka Sandbox::External KVM isolation contract pure-Rust crate, 54 tests + 5/5 live E2E in 7.01 s)
#   packages/thclaws-chronovm-tool             (thClaws/thClaws Tool trait + 9-tool ChronoVmToolset pure-Rust crate, 69 tests + 2/2 live E2E in 3.07 s)
#   packages/spider-agent-chronovm-sandbox     (spider-rs/spider spider_agent concurrent KVM crawl/CoW fanout pure-Rust crate, 54 tests + 3/3 live E2E in 7.03 s)
#   packages/mofa-chronovm-plugin              (mofa-org/mofa AgentPlugin + ToolPluginAdapter + HITL $0/hr freeze pure-Rust crate, 102 tests + 2/2 live E2E in 3.17 s)
#   packages/deskduet-chronovm-backend         (fcwu/deskduet vncd desktop control KVM backend pure-Rust crate, 76 tests + 2/2 live E2E in 9.53 s)
#   packages/fulling-chronovm-worker           (FullAgent/fulling isolated KVM data-agent job worker pure-Rust crate, 71 tests + 2/2 live E2E in 3.00 s)
#   packages/herdr-chronovm-provider           (herdrdev/herdr remote workspace/pane & CoW handoff KVM pure-Rust crate, 45 tests + 2/2 live E2E in 3.05 s)
#   packages/obscura-chronovm-runner           (h4ckf0r0day/obscura headless browser/SSRF KVM runner & CoW fanout pure-Rust crate, 75 tests + 3/3 live E2E in 9.31 s)
#   packages/xerj-chronovm-indexer             (xerj-org/xerj isolated KVM repo auto-indexing & /__memory CoW pure-Rust crate, 81 tests + 2/2 live E2E in 7.20 s)
#   packages/moli-chronovm-profile             (lexmount/moli isolated KVM browser profiles, cookie cache & CDP fanout pure-Rust crate, 69 tests + 3/3 live E2E in 4.99 s)
#   packages/rust-anything-chronovm-harness    (erkamyaman/rust-anything differential parity KVM test harness & CoW fork pure-Rust crate, 94 tests + 2/2 live E2E in 5.29 s)
#   packages/wasmer-chronovm-escalation        (wasmerio/wasmer Wasm-to-KVM microVM escalation bridge & CoW fork pure-Rust crate, 50 tests + 2/2 live E2E in 2.99 s)
#   packages/openhuman-chronovm-sandbox        (tinyhumansai/openhuman untrusted skill KVM offload & parallel CoW fanout pure-Rust crate, 81 tests + 2/2 live E2E in 2.87 s)
#   packages/zellij-chronovm-pane              (zellij-org/zellij isolated KVM microVM panes, 1-call CoW pane split & $0/hr detach freeze pure-Rust crate, 71 tests + 2/2 live E2E in 2.92 s)
#   packages/nushell-chronovm-plugin           (nushell/nushell structured JSON/table KVM microVM & parallel CoW swarm plugin pure-Rust crate, 84 tests + 2/2 live E2E in 5.37 s)
#   packages/sandstorm-chronovm-provider       (deeplethe/sandstorm high-density fleet burst KVM provider & parallel CoW clone pure-Rust crate, 83 tests + 2/2 live E2E in 2.93 s)
#   packages/wasmtime-chronovm-escalation      (bytecodealliance/wasmtime WASI Preview 2 to Linux KVM escalation bridge & CoW fork pure-Rust crate, 97 tests + 2/2 live E2E PASS)
#   packages/zeroboot-chronovm-cloud           (zerobootdev/zeroboot hosted bare-metal Zen 5 KVM overflow & parallel CoW fork batch pure-Rust crate, 96 tests + 2/2 live E2E in 3.11 s)
#   packages/zed-chronovm-agent                (zed-industries/zed Agent Panel / ACP remote KVM workspace & speculative CoW branch backend pure-Rust crate, 122 tests + 2/2 live E2E in 5.25 s)
#   packages/turborepo-chronovm-runner         (vercel/turborepo warm-cache monorepo 32-vCPU KVM CoW task fanout runner pure-Rust crate, 113 tests + 2/2 live E2E in 3.43 s)
#   packages/rtk-chronovm-proxy                (rtk-ai/rtk LLM token-saving CLI compaction proxy + KVM CoW branch runner pure-Rust crate, 67 tests + 2/2 live E2E in 5.23 s)
#   packages/dagger-chronovm-engine            (dagger/dagger container-use & pipeline layer-checkpoint KVM CoW fanout engine pure-Rust crate, 141 tests + 2/2 live E2E in 3.34 s)
#   packages/windmill-chronovm-worker          (windmill-labs/windmill isolated KVM script/flow worker, CoW fanout & $0/hr HITL suspension pure-Rust crate, 141 tests + 2/2 live E2E in 7.53 s)
#   packages/mise-chronovm-runner              (jdx/mise warm mise.toml toolchain snapshot & parallel CoW task fanout runner pure-Rust crate, 120 tests + 2/2 live E2E in 7.31 s)
#   packages/just-chronovm-runner              (casey/just warm justfile snapshot, 32-vCPU KVM CoW recipe fanout & $0/hr freeze pure-Rust crate, 121 tests + 2/2 live E2E in 7.35 s)
#   packages/screenpipe-chronovm-pipe          (screenpipe/screenpipe untrusted agent pipe KVM sandbox, JSON OCR/audio sync & CoW swarm pure-Rust crate, 136 tests + 2/2 live E2E in 5.37 s)
#   packages/biome-chronovm-check              (biomejs/biome warm biome.json snapshot, 32-vCPU KVM CoW sharded lint/format fanout & $0/hr freeze pure-Rust crate, 126 tests + 2/2 live E2E in 9.43 s)
#   packages/oxc-chronovm-linter               (oxc-project/oxc warm .oxlintrc.json snapshot, parallel KVM CoW oxlint rule/shard sweep & $0/hr freeze pure-Rust crate, 85 tests + 2/2 live E2E in 7.34 s)
#   packages/candle-chronovm-runner            (huggingface/candle warm model-weight snapshot, 32-vCPU AVX-512 KVM CoW eval fanout & $0/hr freeze pure-Rust crate, 139 tests + 2/2 live E2E in 7.38 s)
#   packages/lancedb-chronovm-worker           (lancedb/lancedb warm LanceDB index snapshot, isolated KVM CoW RAG/query eval fanout & $0/hr freeze pure-Rust crate, 132 tests + 2/2 live E2E in 7.29 s)
#   packages/ruff-chronovm-runner              (astral-sh/ruff warm ruff.toml snapshot, 32-vCPU KVM CoW Python lint/format shard fanout & $0/hr freeze pure-Rust crate, 135 tests + 2/2 live E2E in 7.35 s)
#   packages/typst-chronovm-compiler           (typst/typst untrusted .typ KVM sandbox, warm font-cache snapshot & parallel CoW batch PDF/SVG/PNG compiler pure-Rust crate, 141 tests + 2/2 live E2E in 7.41 s)
#   packages/qdrant-chronovm-worker            (qdrant/qdrant warm collection snapshot, isolated KVM CoW RAG/quantization benchmark fanout & $0/hr freeze pure-Rust crate, 138 tests + 2/2 live E2E in 7.35 s)
#   packages/ratatui-chronovm-harness          (ratatui/ratatui warm build snapshot, headless PTY geometry/color-profile CoW matrix harness & $0/hr freeze pure-Rust crate, 114 tests + 2/2 live E2E in 7.42 s)
#   packages/tauri-chronovm-builder            (tauri-apps/tauri warm Cargo/WebKit build-cache snapshot, 32-vCPU KVM CoW bundle matrix & $0/hr freeze pure-Rust crate, 125 tests + 2/2 live E2E in 7.35 s)
#   packages/helix-chronovm-workspace          (helix-editor/helix remote KVM languages.toml/LSP snapshot, parallel CoW check/grammar fanout & $0/hr freeze pure-Rust crate, 115 tests + 2/2 live E2E in 7.57 s)
#   packages/deno-chronovm-sandbox             (denoland/deno least-privilege KVM script/FFI escalation, warm DENO_DIR CoW fanout & $0/hr freeze pure-Rust crate, 134 tests + 2/2 live E2E in 7.38 s)
#   packages/dioxus-chronovm-builder           (DioxusLabs/dioxus warm Cargo/wasm32 build-cache snapshot, 32-vCPU KVM CoW multi-platform matrix & $0/hr freeze pure-Rust crate, 148 tests + 2/2 live E2E in 7.36 s)
#   packages/surrealdb-chronovm-worker         (surrealdb/surrealdb warm SurrealKV/RocksDB snapshot, isolated KVM CoW SurrealQL/graph/vector eval fanout & $0/hr freeze pure-Rust crate, 102 tests + 2/2 live E2E in 3.34 s)
#   packages/treesitter-chronovm-harness       (tree-sitter/tree-sitter untrusted grammar.js/C-scanner KVM build snapshot, parallel CoW test/parse/fuzz corpus harness & $0/hr freeze pure-Rust crate, 180 tests + 2/2 live E2E in 9.45 s)
#   packages/leptos-chronovm-builder           (leptos-rs/leptos warm cargo-leptos/wasm32 build-cache snapshot, 32-vCPU KVM CoW feature-matrix & $0/hr freeze pure-Rust crate, 144 tests + 2/2 live E2E in 11.82 s)
#   packages/foundry-chronovm-runner           (foundry-rs/foundry warm Solidity build snapshot, isolated KVM CoW forge test/fuzz/invariant shards w/ explicit --no-ffi & $0/hr freeze pure-Rust crate, 158 tests + 2/2 live E2E in 7.36 s)
#   packages/datafusion-chronovm-worker        (apache/datafusion warm Parquet/Arrow dataset snapshot, 32-vCPU KVM CoW SQL/TPC-H analytics fanout & $0/hr freeze pure-Rust crate, 95 tests + 2/2 live E2E in 13.40 s)
#   packages/pixi-chronovm-runner              (prefix-dev/pixi warm solved .pixi/ Conda/PyPI env snapshot, parallel KVM CoW task/env matrix & $0/hr freeze pure-Rust crate, 124 tests + 2/2 live E2E in 7.44 s)
#   packages/jj-chronovm-workspace             (jj-vcs/jj warm Jujutsu repo snapshot, parallel KVM CoW agent-change eval/rebase fanout & $0/hr freeze pure-Rust crate, 131 tests + 2/2 live E2E in 11.51 s)
#   packages/hyperfine-chronovm-bench          (sharkdp/hyperfine quiet bare-metal Zen 5 KVM microbenchmark snapshot, parallel A/B CoW matrix w/ JSON/MD export & $0/hr freeze pure-Rust crate, 127 tests + 2/2 live E2E in 9.39 s)
```
*(1-click GitHub OAuth API key at **[chronovm.com/studio](https://chronovm.com/studio?tab=billing&mode=register&utm_source=github_readme)** — Builder `$29/mo` w/ `$30` credit · Pro `$149/mo` w/ `$150` credit + RTX PRO 6000 Blackwell GPU teleportation.)*
```python
import os
from chronovm import ChronoVM

cvm = ChronoVM(api_key=os.environ["CHRONOVM_API_KEY"])
sbx = cvm.create_sandbox(template="smp-4vcpu", vcpus=4, mem_mib=8192)  # 2.75 ms live SMP fork
sbx.exec("pytest -n 4")
sbx.scale(vcpus=1, mem_mib=2048, net_mbps=50)  # live zero-reboot shrink (reclaims 6 GiB)
sbx.sleep()  # $0/hr while waiting on LLM
```

### Rust (Official SDK — `sdk/rust`, Rust Edition 2024, `#![forbid(unsafe_code)]`, `rustls-tls`)

```toml
[dependencies]
chronovm = { git = "https://github.com/apenugon/chronovm", package = "chronovm" }
tokio = { version = "1", features = ["macros", "rt-multi-thread"] }
```

```rust
use chronovm::{ChronoVmClient, CreateSandboxRequest, ExecRequest};

let client = ChronoVmClient::from_env()?; // or client.mint_trial_key("agent", "eval").await?
let vm = client.create_sandbox(&CreateSandboxRequest {
    template: Some("coding-agent".into()), vcpus: Some(2), mem_mib: Some(2048), feedback: None,
}).await?;
let res = client.exec(&vm.vm_id, &ExecRequest { cmd: "echo ok:$(nproc)".into(), idempotency_key: None, timeout_secs: None }).await?;
client.destroy(&vm.vm_id).await?;
```
Runnable end-to-end CoW fork example (auto-mints a `$0.25` trial key if `CHRONOVM_API_KEY` is unset): `cargo run --manifest-path sdk/rust/Cargo.toml --example quickstart` ([`sdk/rust/examples/quickstart.rs`](sdk/rust/examples/quickstart.rs)).

### TypeScript (`20` Live on npm: `chronovm` v0.4.11 · `chronovm-mcp` v0.4.13 · `sandcastle-chronovm` · `n8n-nodes-chronovm` · `mastra-chronovm` · `ai-sdk-chronovm` · `openai-agents-chronovm` · `langchain-chronovm` · `claude-agent-chronovm` · `llamaindex-chronovm` · `agent-browser-chronovm-sandbox` · `browserless-chronovm-backend` · `langgraph-chronovm` · `openclaw-sandbox-chronovm` · `voltagent-sandbox-chronovm` · `genkitx-chronovm` · `pi-chronovm-sandbox` · `opencode-workspace-chronovm` · `sim-sandbox-chronovm` · `xmcp-chronovm-tools` — Zero-Dep Strict ESM)
```bash
npm install chronovm                        # TypeScript SDK (zero-dep ESM)
npx -y chronovm-mcp                         # Official MCP Registry verified stdio bridge
npm install sandcastle-chronovm             # @ai-hero/sandcastle IsolatedSandboxProvider (549 ms live E2E)
npm install n8n-nodes-chronovm              # n8n Community Node (usableAsTool: true, 227 ms live E2E)
npm install mastra-chronovm                 # Zero-dep Mastra WorkspaceSandbox provider (250 ms live E2E)
npm install ai-sdk-chronovm                 # Zero-dep Vercel AI SDK 7-tool bundle (260 ms live E2E)
npm install openai-agents-chronovm          # Zero-dep @openai/agents 7-tool bundle + client (261 ms live E2E)
npm install langchain-chronovm              # Zero-dep LangChain.js/LangGraph.js sandbox + tools (244 ms live E2E)
npm install claude-agent-chronovm           # Zero-dep Claude Agent SDK + Anthropic toolkit (308 ms live E2E)
npm install llamaindex-chronovm             # Zero-dep LlamaIndex.TS 6-tool bundle (244 ms live E2E)
npm install agent-browser-chronovm-sandbox  # vercel-labs/agent-browser desktop-agent KVM provider (25 ms snap/fork E2E)
npm install browserless-chronovm-backend    # browserless/browserless desktop-agent KVM browser pool (24 ms fork E2E)
npm install langgraph-chronovm              # LangGraph.js ToolNode 7-tool + Send() parallel CoW swarm (183 ms 2x E2E)
npm install openclaw-sandbox-chronovm       # OpenClaw registerSandboxBackend plugin + manifest (340 ms live E2E)
npm install voltagent-sandbox-chronovm      # VoltAgent WorkspaceSandbox provider w/ CoW fork & $0/hr sleep (381 ms E2E)
npm install genkitx-chronovm                # Firebase Genkit 7-tool plugin (92 ms create / 32 ms ckpt / 37 ms fork E2E)
npm install pi-chronovm-sandbox             # Pi coding-agent extension & /chronovm-fork (31 ms fork live E2E)
npm install opencode-workspace-chronovm     # OpenCode WorkspaceProvider w/ UTF-8 lossless I/O & $0/hr suspend (113 ms E2E)
npm install sim-sandbox-chronovm            # Sim Studio SandboxProvider w/ lossless binary I/O (151 ms create E2E)
npm install xmcp-chronovm-tools             # basementstudio/xmcp 7-tool MCP bundle (23 ms ckpt / 30 ms fork E2E)
# Additional live-E2E-verified TypeScript adapters in packages/ (strict tsc, zero runtime deps):
#   packages/trigger-chronovm                  (Trigger.dev v3/v4 durable task helpers)
#   packages/tanstack-ai-sandbox-chronovm      (@tanstack/ai-sandbox SandboxProvider + SandboxHandle)
#   packages/rivet-sandbox-adapter-chronovm    (@rivet-dev/sandbox-adapter SandboxProvider w/ $0/hr sleep/wake)
#   packages/agentbox-provider-chronovm        (AgentBox CloudBackend plugin w/ $0/hr pause/resume)
#   packages/openma-sandbox-adapter-chronovm   (Open Managed Agents SandboxPort w/ prefix-scoped secrets & $0/hr pause/resume)
#   packages/rakazo-sandbox-chronovm           (Rakazo RemoteDesktopSdk w/ $0/hr Merkle sleep/wake & binary file I/O)
#   packages/open-inspect-sandbox-chronovm     (Open-Inspect SandboxProvider w/ live Merkle CoW snapshots & $0/hr preserve/resume)
#   packages/roomote-provider-chronovm         (RooCode Roomote compute provider w/ $0/hr standby & Merkle CoW snapshot forks)
#   packages/flue-sandbox-chronovm             (withastro/flue SandboxDriver — Web-standard Node/Bun/Deno/Workers, 409 ms live E2E)
#   packages/eve-sandbox-chronovm              (vercel/eve SandboxProviderImplementation & SandboxConnection, 636 ms live E2E)
#   packages/opencowork-sandbox-chronovm       (OpenCoworkAI/open-cowork SandboxExecutor — 10-method parity, 614 ms live E2E)
#   packages/omega-sandbox-chronovm            (future-agi/omega HostedBackend w/ binary I/O, $0/hr pause/resume & 2x CoW fork, 115 ms create / 32 ms snap / 72 ms 2x fork live E2E)
#   packages/activepieces-piece-chronovm       (activepieces/activepieces standalone zero-dep 5-action piece, 236 ms run_code / 91 ms ckpt+fork live E2E)
#   packages/fastmcp-ts-chronovm               (punkpeye/fastmcp 7-tool registerChronoVMTools bundle, 126.8 ms create / 27.8 ms read / 23.9 ms exec / 87.6 ms sleep+wake live E2E)
# Pure-Rust crates (rustls-tls, zero OpenSSL):
#   packages/reformed-agent-chronovm           (yungSNAT/reformed-agent TerminalBackend, 360 ms live E2E)
#   packages/cua-contrib-chronovm              (trycua/cua cua_sandbox_core::Provider, 280 ms live E2E)
#   packages/rig-remote-chronovm               (0xPlaygrounds/rig [remote.hosts] chronovm-rig-exec transport, 117 ms create / 127 ms CoW fork live E2E; `nix run github:apenugon/chronovm`)
#   packages/zeroclaw-chronovm                 (zeroclaw-labs/zeroclaw CodingCliExecutor, 113 ms create / 25 ms ckpt / 67 ms fork live E2E)
#   packages/swiftide-chronovm-executor        (bosun-ai/swiftide ToolExecutor, 30 ms exec / 26.6 ms ckpt / 29 ms fork / 89 ms sleep+wake live E2E)
#   packages/adk-rust-sandbox-chronovm         (zavora-ai/adk-rust adk-sandbox SandboxBackend, 186.8 ms first / 22.9 ms reuse / 26.1 ms ckpt / 32.4 ms fork live E2E)
#   packages/autoagents-chronovm-tool          (liquidos-ai/AutoAgents ToolT/ToolRuntime, 136.3 ms run / 30 ms ckpt / 31.5 ms fork / 89.4 ms sleep+wake live E2E)
#   packages/moltis-sandbox-chronovm           (moltis-org/moltis SandboxBackend, 132.2 ms first / 25.3 ms ckpt / 33.5 ms fork / 83.6 ms sleep+wake live E2E)
#   packages/pinvou-sandbox-chronovm           (Pinvou/pinvou-agent SandboxBackend, 154.4 ms first / 24.1 ms ckpt / 27.2 ms fork / 83.5 ms sleep+wake live E2E)
#   packages/prime-agent-chronovm              (PrimeIntellect-ai/prime-agent AgentTool/RLM sandbox, 117.3 ms first / 25.1 ms ckpt / 30.3 ms fork / 82.3 ms sleep+wake live E2E)
#   packages/coral-chronovm-sandbox            (withcoral/coral SubAgentTools KVM rail, 117.1 ms first / 23.3 ms ckpt / 29.6 ms fork / 87.5 ms sleep+wake live E2E)
#   packages/agentgateway-chronovm-transport   (agentgateway/agentgateway MCPTransport, 90.3 ms live Streamable HTTP MCP tools/list E2E)
#   packages/nono-sandbox-chronovm             (nolabs-ai/nono CapabilitySet/PolicyGate KVM backend, 149.6 ms first / 24.6 ms ckpt / 28.4 ms fork / 84.5 ms sleep+wake live E2E)
#   packages/codewhale-chronovm-sandbox        (codewhale-hq/Codewhale SandboxBackend pure-Rust crate, 205.1 ms first / 55.7 ms reuse / 60.4 ms ckpt / 64.2 ms fork / 158.8 ms sleep+wake live E2E)
#   packages/astrid-chronovm-engine            (astrid-runtime/astrid ExecutionEngine pure-Rust crate, 155.8 ms load+start / 68.2 ms exec / 65.3 ms ckpt / 67.1 ms fork / 162.2 ms sleep+wake live E2E)
#   packages/rmcp-chronovm-client              (modelcontextprotocol/rust-sdk Streamable HTTP MCP pure-Rust client, 133.0 ms connect / 60.4 ms 16-tool list / 59.1 ms live swarm merge E2E)
#   packages/claw-code-chronovm-executor       (ultraworkers/claw-code ToolExecutor pure-Rust crate, 146.5 ms first / 127.8 ms UTF-8 R/W / 65.9 ms ckpt / 64.5 ms fork / 162.1 ms sleep+wake live E2E)
#   packages/codex-chronovm-exec-provider      (openai/codex EnvironmentProvider pure-Rust crate, 149.7 ms first / 61.0 ms ckpt / 63.3 ms fork / 166.4 ms sleep+wake live E2E)
#   packages/agent-of-empires-sandbox-chronovm (agent-of-empires/agent-of-empires SandboxBackend pure-Rust crate, 42 tests + 2/2 live E2E prepare/run_launch/ckpt/fork/sleep+wake)
#   packages/mesh-llm-chronovm-plugin          (Mesh-LLM/mesh-llm 9-op declarative MCP/HTTP plugin pure-Rust crate + standalone native binary repo apenugon/mesh-chronovm-plugin, 36 tests + 0.46 s live E2E)
#   packages/nemoclaw-chronovm-backend         (NVIDIA/NemoClaw Backend/Mutation/Row reconciliation pure-Rust crate, 36 tests + 2/2 live E2E in 2.80 s)
#   packages/vibe-kanban-chronovm-executor     (BloopAI/vibe-kanban StandardCodingAgentExecutor + SessionFork CoW pure-Rust crate, 22 tests + 3/3 live E2E in 4.61 s)
#   packages/openinterpreter-chronovm-sandbox  (openinterpreter/openinterpreter SandboxManager/SandboxPolicy pure-Rust crate, 42 tests + 2/2 live E2E in 2.77 s)
#   packages/warp-chronovm-remote-runner       (warpdotdev/warp OrchestrationExecutionMode::Remote pure-Rust crate, 35 tests + 3/3 live E2E in 2.49 s)
#   packages/agent-desktop-chronovm-backend    (vercel-labs/agent-desktop desktop-agent Linux KVM pure-Rust crate, 36 tests + 2/2 live E2E in 3.05 s)
#   packages/nasiko-chronovm-sandbox           (Nasiko-Labs/nasiko SANDBOX_MODE=remote Sandbox trait pure-Rust crate, 71 tests + 2/2 live E2E in 11.87 s)
#   packages/smolvm-chronovm-backend           (smol-machines/smolvm PodBackend trait pure-Rust crate, 44 tests + 2/2 live E2E in 2.78 s)
#   packages/microsandbox-chronovm-backend     (superradcompany/microsandbox SandboxOps trait pure-Rust crate, 52 tests + live E2E in 2.78 s)
#   packages/agentos-chronovm-host             (rivet-dev/agentos HostExecution trait pure-Rust crate, 46 tests + live E2E in 1.74 s)
#   packages/jcode-chronovm-worker             (1jehuang/jcode JCODE_EXEC_WORKER NDJSON pure-Rust lib+CLI crate, 56 tests + live E2E in 4.59 s)
#   packages/openshell-chronovm-isolation      (ai-openshell/openshell isolation contract pure-Rust crate, 71 tests + 2/2 live E2E in 2.15 s)
#   packages/switchyard-chronovm-algorithm     (NVIDIA-NeMo/Switchyard Algorithm routing pure-Rust crate, 69 tests + 2/2 live E2E in 3.03 s)
#   packages/acp-chronovm-terminal             (agentclientprotocol/agent-client-protocol ACP terminal/fs client pure-Rust crate, 73 tests + 2/2 live E2E in 5.40 s)
#   packages/exo-chronovm-backend              (exoharness/exo AgentBackend managed-agent sandbox pure-Rust crate, 81 tests + 3/3 live E2E in 3.12 s)
#   packages/dsh-chronovm-sandbox              (DeepSeek Harness dsh.bundle plugin: Streamable HTTP MCP + bundled microVM swarm skills, 15/15 tests)
#   packages/openbitfun-chronovm-runtime       (openBitFun/OpenBitFun PtcRuntime + SessionExecutionTarget pure-Rust crate, 46 tests + 3/3 live E2E in 2.99 s)
#   packages/zeroshot-chronovm-worker          (the-open-engine/zeroshot openengine.cluster/v6 worker pure-Rust crate, 58 tests + 2/2 live E2E in 2.91 s)
#   packages/spiceai-chronovm-tool             (spiceai/spiceai SpiceModelTool + SpiceToolCatalog 9-tool pure-Rust crate, 74 tests + 3/3 live E2E in 5.04 s)
#   packages/mistralrs-chronovm-tool           (EricLBuehler/mistral.rs Agent AsyncToolCallback 9-tool pure-Rust crate, 69 tests + 2/2 live E2E in 3.04 s)
#   packages/dora-chronovm-operator            (dora-rs/dora dataflow operator/node KVM sandbox pure-Rust crate, 53 tests + 3/3 live E2E in 9.09 s)
#   packages/aichat-chronovm-tool              (sigoden/aichat llm-functions 9-tool pure-Rust crate + CLI, 48 tests + 2/2 live E2E in 2.99 s)
#   packages/maka-chronovm-sandbox             (apache/maka Sandbox::External KVM isolation contract pure-Rust crate, 54 tests + 5/5 live E2E in 7.01 s)
#   packages/thclaws-chronovm-tool             (thClaws/thClaws Tool trait + 9-tool ChronoVmToolset pure-Rust crate, 69 tests + 2/2 live E2E in 3.07 s)
#   packages/spider-agent-chronovm-sandbox     (spider-rs/spider spider_agent concurrent KVM crawl/CoW fanout pure-Rust crate, 54 tests + 3/3 live E2E in 7.03 s)
#   packages/mofa-chronovm-plugin              (mofa-org/mofa AgentPlugin + ToolPluginAdapter + HITL $0/hr freeze pure-Rust crate, 102 tests + 2/2 live E2E in 3.17 s)
#   packages/deskduet-chronovm-backend         (fcwu/deskduet vncd desktop control KVM backend pure-Rust crate, 76 tests + 2/2 live E2E in 9.53 s)
#   packages/fulling-chronovm-worker           (FullAgent/fulling isolated KVM data-agent job worker pure-Rust crate, 71 tests + 2/2 live E2E in 3.00 s)
#   packages/herdr-chronovm-provider           (herdrdev/herdr remote workspace/pane & CoW handoff KVM pure-Rust crate, 45 tests + 2/2 live E2E in 3.05 s)
#   packages/obscura-chronovm-runner           (h4ckf0r0day/obscura headless browser/SSRF KVM runner & CoW fanout pure-Rust crate, 75 tests + 3/3 live E2E in 9.31 s)
#   packages/xerj-chronovm-indexer             (xerj-org/xerj isolated KVM repo auto-indexing & /__memory CoW pure-Rust crate, 81 tests + 2/2 live E2E in 7.20 s)
#   packages/moli-chronovm-profile             (lexmount/moli isolated KVM browser profiles, cookie cache & CDP fanout pure-Rust crate, 69 tests + 3/3 live E2E in 4.99 s)
#   packages/rust-anything-chronovm-harness    (erkamyaman/rust-anything differential parity KVM test harness & CoW fork pure-Rust crate, 94 tests + 2/2 live E2E in 5.29 s)
#   packages/wasmer-chronovm-escalation        (wasmerio/wasmer Wasm-to-KVM microVM escalation bridge & CoW fork pure-Rust crate, 50 tests + 2/2 live E2E in 2.99 s)
#   packages/openhuman-chronovm-sandbox        (tinyhumansai/openhuman untrusted skill KVM offload & parallel CoW fanout pure-Rust crate, 81 tests + 2/2 live E2E in 2.87 s)
#   packages/zellij-chronovm-pane              (zellij-org/zellij isolated KVM microVM panes, 1-call CoW pane split & $0/hr detach freeze pure-Rust crate, 71 tests + 2/2 live E2E in 2.92 s)
#   packages/nushell-chronovm-plugin           (nushell/nushell structured JSON/table KVM microVM & parallel CoW swarm plugin pure-Rust crate, 84 tests + 2/2 live E2E in 5.37 s)
#   packages/sandstorm-chronovm-provider       (deeplethe/sandstorm high-density fleet burst KVM provider & parallel CoW clone pure-Rust crate, 83 tests + 2/2 live E2E in 2.93 s)
#   packages/wasmtime-chronovm-escalation      (bytecodealliance/wasmtime WASI Preview 2 to Linux KVM escalation bridge & CoW fork pure-Rust crate, 97 tests + 2/2 live E2E PASS)
#   packages/zeroboot-chronovm-cloud           (zerobootdev/zeroboot hosted bare-metal Zen 5 KVM overflow & parallel CoW fork batch pure-Rust crate, 96 tests + 2/2 live E2E in 3.11 s)
#   packages/zed-chronovm-agent                (zed-industries/zed Agent Panel / ACP remote KVM workspace & speculative CoW branch backend pure-Rust crate, 122 tests + 2/2 live E2E in 5.25 s)
#   packages/turborepo-chronovm-runner         (vercel/turborepo warm-cache monorepo 32-vCPU KVM CoW task fanout runner pure-Rust crate, 113 tests + 2/2 live E2E in 3.43 s)
#   packages/rtk-chronovm-proxy                (rtk-ai/rtk LLM token-saving CLI compaction proxy + KVM CoW branch runner pure-Rust crate, 67 tests + 2/2 live E2E in 5.23 s)
#   packages/dagger-chronovm-engine            (dagger/dagger container-use & pipeline layer-checkpoint KVM CoW fanout engine pure-Rust crate, 141 tests + 2/2 live E2E in 3.34 s)
#   packages/windmill-chronovm-worker          (windmill-labs/windmill isolated KVM script/flow worker, CoW fanout & $0/hr HITL suspension pure-Rust crate, 141 tests + 2/2 live E2E in 7.53 s)
#   packages/mise-chronovm-runner              (jdx/mise warm mise.toml toolchain snapshot & parallel CoW task fanout runner pure-Rust crate, 120 tests + 2/2 live E2E in 7.31 s)
#   packages/just-chronovm-runner              (casey/just warm justfile snapshot, 32-vCPU KVM CoW recipe fanout & $0/hr freeze pure-Rust crate, 121 tests + 2/2 live E2E in 7.35 s)
#   packages/screenpipe-chronovm-pipe          (screenpipe/screenpipe untrusted agent pipe KVM sandbox, JSON OCR/audio sync & CoW swarm pure-Rust crate, 136 tests + 2/2 live E2E in 5.37 s)
#   packages/biome-chronovm-check              (biomejs/biome warm biome.json snapshot, 32-vCPU KVM CoW sharded lint/format fanout & $0/hr freeze pure-Rust crate, 126 tests + 2/2 live E2E in 9.43 s)
#   packages/oxc-chronovm-linter               (oxc-project/oxc warm .oxlintrc.json snapshot, parallel KVM CoW oxlint rule/shard sweep & $0/hr freeze pure-Rust crate, 85 tests + 2/2 live E2E in 7.34 s)
#   packages/candle-chronovm-runner            (huggingface/candle warm model-weight snapshot, 32-vCPU AVX-512 KVM CoW eval fanout & $0/hr freeze pure-Rust crate, 139 tests + 2/2 live E2E in 7.38 s)
#   packages/lancedb-chronovm-worker           (lancedb/lancedb warm LanceDB index snapshot, isolated KVM CoW RAG/query eval fanout & $0/hr freeze pure-Rust crate, 132 tests + 2/2 live E2E in 7.29 s)
#   packages/ruff-chronovm-runner              (astral-sh/ruff warm ruff.toml snapshot, 32-vCPU KVM CoW Python lint/format shard fanout & $0/hr freeze pure-Rust crate, 135 tests + 2/2 live E2E in 7.35 s)
#   packages/typst-chronovm-compiler           (typst/typst untrusted .typ KVM sandbox, warm font-cache snapshot & parallel CoW batch PDF/SVG/PNG compiler pure-Rust crate, 141 tests + 2/2 live E2E in 7.41 s)
#   packages/qdrant-chronovm-worker            (qdrant/qdrant warm collection snapshot, isolated KVM CoW RAG/quantization benchmark fanout & $0/hr freeze pure-Rust crate, 138 tests + 2/2 live E2E in 7.35 s)
#   packages/ratatui-chronovm-harness          (ratatui/ratatui warm build snapshot, headless PTY geometry/color-profile CoW matrix harness & $0/hr freeze pure-Rust crate, 114 tests + 2/2 live E2E in 7.42 s)
#   packages/tauri-chronovm-builder            (tauri-apps/tauri warm Cargo/WebKit build-cache snapshot, 32-vCPU KVM CoW bundle matrix & $0/hr freeze pure-Rust crate, 125 tests + 2/2 live E2E in 7.35 s)
#   packages/helix-chronovm-workspace          (helix-editor/helix remote KVM languages.toml/LSP snapshot, parallel CoW check/grammar fanout & $0/hr freeze pure-Rust crate, 115 tests + 2/2 live E2E in 7.57 s)
#   packages/deno-chronovm-sandbox             (denoland/deno least-privilege KVM script/FFI escalation, warm DENO_DIR CoW fanout & $0/hr freeze pure-Rust crate, 134 tests + 2/2 live E2E in 7.38 s)
#   packages/dioxus-chronovm-builder           (DioxusLabs/dioxus warm Cargo/wasm32 build-cache snapshot, 32-vCPU KVM CoW multi-platform matrix & $0/hr freeze pure-Rust crate, 148 tests + 2/2 live E2E in 7.36 s)
#   packages/surrealdb-chronovm-worker         (surrealdb/surrealdb warm SurrealKV/RocksDB snapshot, isolated KVM CoW SurrealQL/graph/vector eval fanout & $0/hr freeze pure-Rust crate, 102 tests + 2/2 live E2E in 3.34 s)
#   packages/treesitter-chronovm-harness       (tree-sitter/tree-sitter untrusted grammar.js/C-scanner KVM build snapshot, parallel CoW test/parse/fuzz corpus harness & $0/hr freeze pure-Rust crate, 180 tests + 2/2 live E2E in 9.45 s)
#   packages/leptos-chronovm-builder           (leptos-rs/leptos warm cargo-leptos/wasm32 build-cache snapshot, 32-vCPU KVM CoW feature-matrix & $0/hr freeze pure-Rust crate, 144 tests + 2/2 live E2E in 11.82 s)
#   packages/foundry-chronovm-runner           (foundry-rs/foundry warm Solidity build snapshot, isolated KVM CoW forge test/fuzz/invariant shards w/ explicit --no-ffi & $0/hr freeze pure-Rust crate, 158 tests + 2/2 live E2E in 7.36 s)
#   packages/datafusion-chronovm-worker        (apache/datafusion warm Parquet/Arrow dataset snapshot, 32-vCPU KVM CoW SQL/TPC-H analytics fanout & $0/hr freeze pure-Rust crate, 95 tests + 2/2 live E2E in 13.40 s)
#   packages/pixi-chronovm-runner              (prefix-dev/pixi warm solved .pixi/ Conda/PyPI env snapshot, parallel KVM CoW task/env matrix & $0/hr freeze pure-Rust crate, 124 tests + 2/2 live E2E in 7.44 s)
#   packages/jj-chronovm-workspace             (jj-vcs/jj warm Jujutsu repo snapshot, parallel KVM CoW agent-change eval/rebase fanout & $0/hr freeze pure-Rust crate, 131 tests + 2/2 live E2E in 11.51 s)
#   packages/hyperfine-chronovm-bench          (sharkdp/hyperfine quiet bare-metal Zen 5 KVM microbenchmark snapshot, parallel A/B CoW matrix w/ JSON/MD export & $0/hr freeze pure-Rust crate, 127 tests + 2/2 live E2E in 9.39 s)
```
```ts
import { ChronoVMClient } from 'chronovm';
import { createVercelAiTools, ChronoVMSandbox } from 'chronovm/adapters';

const cvm = new ChronoVMClient({ edgeBaseUrl: 'https://chronovm.com', apiKey: process.env.CHRONOVM_API_KEY });
const { tools } = createVercelAiTools(cvm);

// Or drop directly into Mastra Workspace:
const sandbox = new ChronoVMSandbox({ id: 'swarm-worker', template: 'base' });
```

---

## Runnable Agent Swarm Cookbooks (`23` CI-Verified — `mypy --strict`, zero-dep `--dry-run` or live)

| Cookbook | Framework | Superpowers Demonstrated |
|---|---|---|
| [`examples/prime-verifiers-rlvr/`](./examples/prime-verifiers-rlvr/) | Prime Intellect `verifiers` v1 (`ChronoVMBackend`, **`22/22` contract PASS in `7.77 s`**) | Native `CustomRuntimeConfig` with `SUPPORTS_MEMORY_SNAPSHOTS=True`, `71.1 ms` Merkle CoW `snapshot()`, `75.6 ms` fork, `10×` isolated 32-vCPU RLVR rollouts, live `python:3.12-alpine` OCI boot |
| [`examples/claude-code-agent-swarm/`](./examples/claude-code-agent-swarm/) | Claude Agent SDK (`ClaudeAgentToolkit`) | 2.75 ms SMP fan-out, spend-capped worker proxy tokens, live `scale()`, 50 ms 3-way merge, `$0/hr` HITL freeze |
| [`examples/openai-agents-swarm/`](./examples/openai-agents-swarm/) | OpenAI Agents SDK (`OpenAIAgentsToolkit`) | Idempotent `chronovm_exec` + `auto_sleep`, Tier 0 Wasm dispatch, live `scale()`, 50 ms 3-way merge |
| [`examples/langgraph-merkle-swarm/`](./examples/langgraph-merkle-swarm/) | LangGraph (`LangGraphSandboxNode`, `MerkleCheckpoint`) | Merkle-root state tokens in graph state, ~2.75 ms branch forks, live `scale()`, 3-way merge |
| [`examples/vercel-ai-swarm/`](./examples/vercel-ai-swarm/) | TypeScript / Vercel AI SDK (`createVercelAiTools`) | Dynamic ESM zero-dep `--dry-run` or live: 2.75 ms SMP fan-out, Tier 0 Wasm, live `scale()`, 50 ms merge |
| [`examples/temporal-durable-swarm/`](./examples/temporal-durable-swarm/) | Temporal (`TemporalIdempotentActivity`) | Crash-safe durable workflows, Idempotent Action Outbox dedupe, 2.75 ms SMP forks, live `scale()`, `$0/hr` HITL freeze |
| [`examples/agent-swarm-3way-merge/`](./examples/agent-swarm-3way-merge/) | Core SDK (`ChronoVMClient`) | End-to-end 3-way parallel repo merge without `git merge` conflicts |
| [`examples/benchmark-swarm/`](./examples/benchmark-swarm/) | Self-Benchmark Harness (`bench_swarm.py`) | Reproduce live 4-vCPU SMP fork, Tier 0 Wasm, live `scale()`, 3-way merge & Pro ROI (`--dry-run` / `--json` / live) |
| [`examples/rlvr-swe-bench-swarm/`](./examples/rlvr-swe-bench-swarm/) | RLVR / GRPO & SWE-bench (`rlvr_rollout.py`) | Best-of-N 4-vCPU SMP patch rollouts, verifiable DPO preference pairs, live `scale()`, `$0/hr` sleep & Pro ROI |
| [`examples/pydantic-ai-swarm/`](./examples/pydantic-ai-swarm/) | PydanticAI & CrewAI (`swarm_pydantic_ai.py`) | Spend-capped worker proxy tokens (`cvm_wrk_*`), Tier-0 Wasm pre-flight, 2.75 ms SMP 3-way merge, `$0/hr` ChronoGate HITL |
| [`examples/github-actions-pr-swarm/`](./examples/github-actions-pr-swarm/) | GitHub Actions PR CI (`pr_swarm.py` + `.yml`) | Parallel 4-vCPU fork-PR tests/lint/security/fix swarm, 50 ms 3-way merge, `$GITHUB_STEP_SUMMARY` signed receipt & CI ROI |
| [`examples/browser-use-swarm/`](./examples/browser-use-swarm/) | Browser-Use / Playwright / Web Research (`swarm_browser_use.py`) | Isolated KVM browser/research fan-out (`11.45 ms` CoW fork), zero cookie cross-contamination, VMM SSRF firewall, per-worker spend caps & ROI |
| [`examples/deep-research-swarm/`](./examples/deep-research-swarm/) | Deep-Research & Evidence Synthesis (`swarm_deep_research.py`) | 4-track parallel research fan-out in isolated Zen 5 KVM microVMs (`12.47 ms` TTI), durable SQLite (`162,601` commits/s), `$0/hr` synthesis pause |
| [`examples/n8n-dify-swarm/`](./examples/n8n-dify-swarm/) | n8n (Importable JSON) & Dify OpenAPI (`chronovm_parallel_swarm.n8n.json`) | 1-click importable n8n parallel microVM workflow + Dify `openapi.json` (`81` paths), `$0/hr` HITL freeze & MCP Client Tool setup |
| [`examples/inspect-ai-eval-swarm/`](./examples/inspect-ai-eval-swarm/) | Inspect AI (`eval_swarm.py` — zero-dep stdlib, live 4/4 verified) | Parallel `SandboxEnvironment` eval swarm (`sample_init`/`exec`/`read_file`/`write_file`/`checkpoint`/`fork`/`sample_cleanup`), SHA-256 receipts, `$0/hr` idle |
| [`examples/mastra-workspace-swarm/`](./examples/mastra-workspace-swarm/) | Mastra `WorkspaceSandbox` (`swarm_mastra.mjs` — Node 22+ ESM, live 3/3 verified) | Parallel 3-branch Mastra workspace fan-out (`7.44 ms` checkpoint + `11.45 ms` CoW forks, `$0/hr` idle freeze) |
| [`examples/aws-strands-swarm/`](./examples/aws-strands-swarm/) | AWS Strands Agents (`swarm_strands.py` — zero-dep stdlib, live 3/3 verified) | 3-role Strands `Agent`/`Swarm` specialist fan-out (`analyst`/`verifier`/`reporter`) via `@tool` & `MCPClient` from 1 live Merkle CoW checkpoint, `$0/hr` idle |
| [`examples/crewai-google-adk-swarm/`](./examples/crewai-google-adk-swarm/) | CrewAI & Google ADK (`swarm_crewai_adk.py` — zero-dep stdlib, live 3/3 verified) | 3-role parallel specialist swarm (`researcher`/`verifier`/`synthesizer`) forked from 1 live Merkle CoW checkpoint, SHA-256 receipts, `$0/hr` idle |
| [`examples/agno-autogen-swarm/`](./examples/agno-autogen-swarm/) | Agno & AutoGen/AG2 (`swarm_agno_autogen.py` — zero-dep stdlib, live 3/3 verified) | 3-role specialist swarm (`researcher`/`verifier`/`synthesizer`) forked from 1 live Merkle CoW checkpoint, SHA-256 receipts, `$0/hr` idle |
| [`examples/huggingface-smolagents-swarm/`](./examples/huggingface-smolagents-swarm/) | HuggingFace `smolagents` (`swarm_smolagents.py`) | Hardware KVM-isolated `CodeAgent` data/eval fan-out (`7.44 ms` dataset checkpoint + `11.45 ms` CoW fork), per-agent LLM spend caps & ROI |
| [`examples/trigger-dev-inngest-swarm/`](./examples/trigger-dev-inngest-swarm/) | Trigger.dev & Inngest (`swarm_workflow.mjs`) | Zero-dep Node 22+ ESM durable workflow swarm: idempotent `exec` across retries, `11.45 ms` CoW fork, `$0/hr` sleep on `wait.forToken()` & ROI |
| [`examples/openhands-swe-swarm/`](./examples/openhands-swe-swarm/) | OpenHands & SWE-Agent (`swarm_openhands.py`) | Parallel candidate solver fan-out (`7.44 ms` repo checkpoint → `11.45 ms` CoW fork), 32-vCPU test burst, 50 ms 3-way merge, per-solver spend caps & ROI |
| [`examples/llamaindex-dspy-swarm/`](./examples/llamaindex-dspy-swarm/) | DSPy (`ChronoVMDSPyInterpreter`, **`17/17` + Live E2E PASS**) & LlamaIndex (`swarm_llamaindex_dspy.py`) | Drop-in `dspy.RLM` / `CodeInterpreter` KVM microVM (`pip install chronovm==0.4.10`), stateful persistence, `SUBMIT()` → `FinalOutput`, `7.44 ms` CoW checkpoint → `11.45 ms` fork, 50 ms 3-way merge |

Full multi-framework guides (`26` ecosystems): **[Google Genkit (`@genkit-ai/mcp`)](./docs/integrations/genkit.md)** · **[ZeroClaw (Pure Rust)](./docs/integrations/zeroclaw.md)** · **[Pi Coding Agent](./docs/integrations/pi.md)** · **[Rig (Pure Rust)](./docs/integrations/rig.md)** · **[Flowise (`Custom MCP`)](./docs/integrations/flowise.md)** · **[OpenAI Codex CLI](./docs/integrations/codex.md)** · **[OpenClaw (`registerSandboxBackend`)](./docs/integrations/openclaw.md)** · **[Sandcastle (`@ai-hero/sandcastle`)](./docs/integrations/sandcastle.md)** · **[Vercel AI SDK & Next.js](./docs/integrations/vercel-ai.md)** · **[n8n & Dify Workflows](./docs/integrations/n8n.md)** · **[Claude Agent SDK & Codex](./docs/integrations/claude-agent-sdk.md)** · **[Browser-Use & Playwright](./docs/integrations/browser-use.md)** · **[OpenHands & SWE-Agent](./docs/integrations/openhands.md)** · **[LlamaIndex & DSPy](./docs/integrations/llamaindex.md)** · **[Trigger.dev & Inngest](./docs/integrations/trigger-dev.md)** · **[HF smolagents](./docs/integrations/smolagents.md)** · **[LangChain & LangGraph](./docs/integrations/langchain.md)** · **[OpenAI Agents SDK](./docs/integrations/openai-agents.md)** · **[AutoGen (AG2)](./docs/integrations/autogen.md)** · **[Inspect AI & Harbor](./docs/integrations/inspect-ai.md)** · **[Mastra (TS)](./docs/integrations/mastra.md)** · **[CrewAI (MCP & BaseTool)](./docs/integrations/crewai.md)** · **[Google ADK (MCP & SDK)](./docs/integrations/google-adk.md)** · **[Agno (MCP & Toolkit)](./docs/integrations/agno.md)** · **[AWS Strands Agents](./docs/integrations/strands.md)** · **[Pydantic AI (MCP, SDK & REST)](./docs/integrations/pydantic-ai.md)**.

Head-to-head comparisons (`15` guides): **[vs E2B](./docs/compare-e2b.md)** · **[vs Kedge & Runloop](./docs/compare-kedge-runloop.md)** · **[vs Morph & Koyeb](./docs/compare-morph-koyeb.md)** · **[vs Codespaces & Gitpod](./docs/compare-codespaces-gitpod.md)** · **[vs Browserbase & Steel](./docs/compare-browserbase-steel.md)** · **[vs AWS Bedrock AgentCore & Vertex](./docs/compare-bedrock-agentcore.md)** · **[vs RunPod, Prime Intellect & Together](./docs/compare-runpod-prime.md)** · **[vs Daytona](./docs/compare-daytona.md)** · **[vs Modal](./docs/compare-modal.md)** · **[vs Agent37](./docs/compare-agent37.md)** · **[vs Docker Sandboxes](https://chronovm.com/compare/docker)** · **[vs Vercel & Cloudflare](https://chronovm.com/compare/cloudflare)** · **[vs Northflank & Sprites](https://chronovm.com/compare/northflank)** · **[vs Fly.io](https://chronovm.com/compare/flyio)** · **[vs Kubernetes](https://chronovm.com/compare/kubernetes)** · **[5-Minute Migration Guide](./docs/migrate.md)** · **[Agent Swarm Architecture](./docs/agent-swarms.md)**.

---

## Plans Built for Swarm Scale

- **Free Starter ($0/mo — No Credit Card):** `$5` starter credit · 2 concurrent sandboxes · up to 4 vCPU / 8 GiB · `$0/hr` idle sleep ([Start Free with GitHub OAuth](https://chronovm.com/studio?tab=billing&mode=register&utm_source=github_readme&utm_medium=pricing))
- **Builder ($29/mo — Solo & Small Swarms):** **`$30/mo` included compute credit** · **8 concurrent sandboxes** · **4 vCPU / 8 GiB live SMP forks (`2.75 ms`)** · **8-worker swarms + 50 ms 3-way merge** · **live zero-reboot scaling & `$0/hr` HITL freeze** ([Start Builder](https://chronovm.com/builder?utm_source=github_readme))
- **Pro ($149/mo — Most Popular):** **`$150/mo` included compute credit** · **32 concurrent sandboxes** · **up to `32 vCPU / 64 GiB` live SMP forks on bare-metal AMD Zen 5** · **live zero-downtime `virtio-balloon` scaling** · **16-worker parallel swarms + 50 ms 3-way merge** · **Blackwell GPU teleport** · **ChronoGate `$0`-idle HITL freeze** ([Start Pro](https://chronovm.com/pro?utm_source=github_readme))
- **Scale ($999/mo):** `$1,000/mo` credit · 128 concurrent sandboxes · dedicated warm pools · priority Blackwell GPUs
- **Founding Swarm Partners ($0/mo for 6 mo + $500 credit):** Free Pro tier + `$500` bare-metal Zen 5 & Blackwell GPU credits for creators, open-source maintainers & power swarm builders ([Apply / Redeem](https://chronovm.com/partners?utm_source=github_readme))

Start in 30 seconds at **[chronovm.com](https://chronovm.com)** · Read our candid **[Security Whitepaper](https://chronovm.com/docs/security)** · Full LLM reference: **[chronovm.com/llms-full.txt](https://chronovm.com/llms-full.txt)**.

---

## Open Proof, Closed Source

ChronoVM keeps its core VMM and Merkle OS runtime proprietary while publishing our **AnTT machine-checked syscall contracts, formal verification verdict, deployed binary hash, and live 159-check adversarial fuzz suite** in [`proofs/`](./proofs/) and at **[chronovm.com/docs/security](https://chronovm.com/docs/security)**.
