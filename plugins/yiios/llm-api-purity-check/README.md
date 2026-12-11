# llm-api-purity-check

[![npm version](https://img.shields.io/npm/v/llm-api-purity-check.svg)](https://www.npmjs.com/package/llm-api-purity-check)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Node.js >= 18](https://img.shields.io/badge/node-%3E%3D18.0.0-brightgreen.svg)](https://nodejs.org)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-success.svg)](package.json)

[中文文档 (README_CN.md)](./README_CN.md) | [Agent Skill (SKILL.md)](./skills/aiapipk-check/SKILL.md)

A **zero-dependency** CLI tool to audit third-party LLM API proxies, gateways, and relays **100% locally (zero API key upload)** for **hidden/conditional prompt injection (10s A/B/C single-char probe)**, **model substitution (38-model 1–355 numerical fingerprinting)**, **silent downgrade**, **fake or broken Prompt Caching**, **instruction/tools tampering**, **Anthropic Thinking cryptographic signature forgery**, **multimodal image stripping**, **fake streaming**, and **output token billing inflation** (with thinking/reasoning-model exemption).

> **Don't want to run scripts locally?**  
> Use the free, zero-storage online web verifier (38-model reference bank + 10s A/B/C conditional injection probe + Pelican/Zebra SVG visual downgrade comparison + official local Tokenizer recount) and explore the live benchmark of **400+ AI API providers** at **AIAPIPK**:  
> - Online Model & Cache Verifier: **https://www.aiapipk.com/detect/**  
> - Live Probe Arena & Pricing Radar: **https://www.aiapipk.com/**

---

## Why This Exists

When running Coding Agents (Claude Code, Codex CLI, Cursor, Antigravity, Cline) or production workloads through third-party LLM API relays, headline pricing (`$1 = ¥1`) often hides much larger real costs:

1. **Silent Prompt Caching Failure**: In automated 4-turn probe audits tracked by [AIAPIPK](https://www.aiapipk.com/), **65% (13/20)** of tested third-party relay endpoints returned **`0%` real Prompt Caching hit rate** on identical 2.5K+ token prefixes—quietly multiplying real Coding Agent bills by 5x–10x.
2. **Model Substitution / Downgrade**: Routing flagship requests (e.g. Claude Opus/Sonnet, GPT-5/6, DeepSeek, Gemini, Qwen, Kimi, GLM) to cheaper or quantized models behind the scenes.
3. **Instruction & Tools Tampering**: Silently injecting system instructions or extra tool definitions on `/v1/responses` endpoints (observed live on active relays).
4. **Fake Streaming, Forged Thinking Signatures & Output Token Inflation**: Buffering completions into a single SSE burst, stripping/forging Anthropic thinking signatures, stripping image attachments, or inflating `completion_tokens` beyond real output.

`llm-api-purity-check` has **zero npm dependencies**—you can audit the entire codebase in minutes before running it locally with a temporary test API key.

---

## Features

| Check | Flag | What It Verifies |
| :--- | :--- | :--- |
| **10s A/B/C Prompt-Injection Probe** | `inject` | Sends 3 ultra-cheap single-char (`"a"`, `max_tokens=8`) probes — bare vs. tiny system + Coding Agent `User-Agent` vs. +1 minimal neutral business tool — to classify `zero`, `micro_injection`, `conditional_injection`, and `heavy_injection`, accounting for Anthropic's native ~300-token tool preamble. |
| **Streaming, 16-Channel Signature & Billing Audit** | `stream` | Measures real SSE TTFT & TPS, detects fake-streaming bursts, classifies **16 upstream channels** from 35+ safe whitelisted headers with zero extra calls (Cloudflare AI Gateway / OpenRouter / LiteLLM / New-API / One-API / AWS Bedrock / Google Vertex AI / Azure OpenAI / Anthropic / OpenAI / DeepSeek / DashScope / Volcengine Ark / Groq / Together AI / SiliconFlow — info only, never penalizes `unknown`), diffs `/v1/responses` echoed `instructions` & `tools`, and flags gross output token inflation with **server-consistent thinking/reasoning exemption** (`reasoning_tokens`, `reasoning_content`, Anthropic `thinking_delta` + `signature_delta`). |
| **Two-Round Real Prompt Caching** | `cache` | Sends an identical randomized-domain 2.5K+ token TypeScript codebase prefix twice (with `cache_control: ephemeral` on Anthropic `/v1/messages`) and verifies real `cached_tokens` / `cache_read_input_tokens` / `prompt_cache_hit_tokens` hit rate and Round-2 TTFT drop. |
| **Anti-Downgrade Dynamic Logic Puzzle** | `logic` | Generates randomized two-shape pigeonhole problems (anti-memorization) with an exact optimal answer vs. a classic skip-step trap answer that weaker/downgraded models frequently fall into. |
| **38-Model 1–355 Numerical Fingerprinting** | `fingerprint` | Samples 3 rounds of ~300 unconstrained integers (1..355) and runs symmetric Hellinger + nuisance-projected Ordered-block attribution (`w=0.4`, `beta=5.0`) with unified relay ID normalization (`us.anthropic.`, `-v1:0`, `:thinking`, `[官转]`), degenerate-sequence rejection, 4 sibling clusters, and strict OOD fit gating against the bundled **38-model 7-family** offline bank (GPT, Claude, DeepSeek, Gemini, Qwen, Kimi, GLM). |
| **Anthropic Thinking Signature Roundtrip** *(optional)* | `--verify-signature` | Reuses Turn-1 `thinking + signature` (or runs 1 minimal extended-thinking turn) and sends 2 tiny `max_tokens=16` follow-ups (intact vs. 1-char tampered signature). Verifies real cryptographic validation (`verified`), flags forged/ignored signatures (`tampered_accepted`), and gracefully skips (`skipped`) with zero penalty when no signature is returned. |
| **4-Color 64×64 Solid PNG Multimodal Probe** *(optional)* | `--multimodal` | Dynamically generates a valid 64×64 solid RGB PNG (red/blue/green/yellow) using built-in `zlib.deflateSync` (zero deps) and verifies real vision pass-through across `openai-chat`, `openai-responses`, and `anthropic`. |

Supports **OpenAI Chat (`/v1/chat/completions`, with modern `max_completion_tokens` & automatic HTTP 400 parameter downgrade retry that preserves `stream_options`)**, **OpenAI Responses (`/v1/responses`)**, and **Anthropic Messages (`/v1/messages`)**, plus structured preflight error classification (`auth_error`, `model_not_found`, `quota_exhausted`, `rate_limited`, `waf_blocked`) and automatic secret redaction in error messages.

---

## Quick Start

Requires **Node.js >= 18** (zero dependencies — run directly via `npx` or clone the source to audit first).

```bash
# Zero-install run via npx (all 5 core checks, protocol auto-inferred from model name)
npx llm-api-purity-check \
  --base-url https://api.example.com \
  --api-key sk-your-temp-test-key \
  --model claude-sonnet-4-5

# 10-second quick check: A/B/C single-char prompt-injection probe + streaming/channel check
npx llm-api-purity-check \
  --base-url https://api.example.com \
  --api-key sk-your-temp-test-key \
  --model claude-sonnet-4-5 \
  --checks inject,stream

# Full Claude deep check + cryptographic Thinking signature roundtrip + 4-color PNG multimodal check
npx llm-api-purity-check \
  --base-url https://api.example.com \
  --api-key sk-your-temp-test-key \
  --model claude-opus-4-6 \
  --verify-signature \
  --multimodal

# Audit an OpenAI /v1/responses endpoint for injection + caching + instruction tampering + vision
npx llm-api-purity-check \
  --base-url https://api.example.com \
  --api-key sk-your-temp-test-key \
  --model gpt-5 \
  --protocol openai-responses \
  --checks inject,cache,stream \
  --multimodal

# Machine-readable JSON output (great for CI / Coding Agents)
LLM_API_KEY="sk-your-temp-test-key" npx llm-api-purity-check \
  --base-url https://api.example.com \
  --model deepseek-chat \
  --json

# Forum-ready Markdown report card (paste directly into Linux.do / V2EX / NodeSeek / GitHub Issues)
LLM_API_KEY="sk-your-temp-test-key" npx llm-api-purity-check \
  --base-url https://api.example.com \
  --model claude-sonnet-4-5 \
  --checks inject,stream,cache \
  --markdown

# List all 38 reference models bundled in the offline fingerprint bank
npx llm-api-purity-check --list-models
```

#### Sample `--markdown` Output (Secret-Redacted, Ready to Paste)

```markdown
### 🔍 LLM API 纯净度实测报告 — `api.example.com`

- **综合判定**：✅ 通过（本机实测纯净，未检出注入/降智/掉缓存）
- **测试模型**：`claude-sonnet-4-5`（`anthropic`） · **上游线索**：Anthropic Official
- **测试时间**：`2026-12-02 12:36 UTC` · **工具**：[`llm-api-purity-check`](https://github.com/yiios/llm-api-purity-check)（本机零传 Key）

| 检测维度 | 状态 | 脱敏实测指标 |
| :--- | :---: | :--- |
| 提示词注入 (A/B/C) | ✅ 通过 | `zero` · bare `10` → agent `17` (+7) → tool `365` (+355) tok |
| 流式与计费 | ✅ 通过 | TTFT `420ms` · `48.5 tok/s` · 响应模型 `claude-sonnet-4-5` |
| Prompt Caching | ✅ 通过 | 命中率 `92%` · R2 `2480/2700` tok · TTFT `1120ms → 380ms` |

> 🔗 [AIAPIPK 在线零安装复测](https://www.aiapipk.com/detect/) · [400+ 中转站实时目录](https://www.aiapipk.com/directory/)
```

Prefer inspecting every line locally before running?

```bash
git clone https://github.com/yiios/llm-api-purity-check.git
cd llm-api-purity-check
node bin/cli.mjs --base-url https://api.example.com --api-key sk-your-temp-test-key --model claude-sonnet-4-5
```

You can also pass credentials via environment variables (`LLM_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) instead of `--api-key`.

---

## Cross-Platform Agent Skill (Three-Tier Security Architecture)

Install the bundled [`aiapipk-check`](./skills/aiapipk-check/SKILL.md) skill into **Claude Code**, **Cursor**, **Codex CLI**, **Antigravity**, or any Agent Skills-compatible client. It enforces **three strict security tiers**:

| Tier | Mode | Key Handling | What It Does |
| :--- | :--- | :--- | :--- |
| **Mode 1 (Default)** | **Local Zero-Upload CLI** | **Local only** (never uploaded, never echoed) | Runs `npx -y llm-api-purity-check` locally against your target endpoint (10s quick probe, full 5-check audit, `--verify-signature`, `--multimodal`, `--markdown`, `--json`). |
| **Mode 2 (Explicit Opt-In)** | **AIAPIPK Online Full Suite** | **Browser-first**; API call strictly gated by 3 explicit checks (never reads local env/config keys) | Unlocks 4 online-only checks: Pelican/Zebra 2D SVG official side-by-side comparison, exact official Tokenizer recount, dual Candy + Dynamic anti-backtest guard, and de-identified public reports (`/detect/report/:jobId`). Also reads any pasted public report URL **without an API key**. |
| **Mode 3 (Zero-Key)** | **Online Benchmark & Provider Lookup** | **Zero key required** (read-only `GET`) | Queries live liveness across 412+ providers, Top 50 official-price multipliers, latest 30 pricing changes (`benchmark-summary.json`), and per-domain historical verdict timelines (`/api/detect/site/:domain/timeline`). |

### One-Command Installation

```bash
# Universal (skills.sh — auto-detects Claude Code, Cursor, Codex, Antigravity, etc.)
npx skills add yiios/llm-api-purity-check
```

**Claude Code Plugin Marketplace** (via [`.claude-plugin/marketplace.json`](./.claude-plugin/marketplace.json)):

```text
/plugin marketplace add yiios/llm-api-purity-check
/plugin install aiapipk-check@aiapipk-skills
```

**Manual installation** (for environments without `npx skills` — copy the entire `skills/aiapipk-check/` folder, including `references/`, into `~/.claude/skills/`, `~/.cursor/skills/`, `~/.codex/skills/`, or `~/.agents/skills/`):

```bash
# Example: quick single-file install for Antigravity (~/.agents/skills)
mkdir -p ~/.agents/skills/aiapipk-check/references && \
curl -fsSL https://raw.githubusercontent.com/yiios/llm-api-purity-check/main/skills/aiapipk-check/SKILL.md -o ~/.agents/skills/aiapipk-check/SKILL.md && \
curl -fsSL https://raw.githubusercontent.com/yiios/llm-api-purity-check/main/skills/aiapipk-check/references/online-api.md -o ~/.agents/skills/aiapipk-check/references/online-api.md && \
curl -fsSL https://raw.githubusercontent.com/yiios/llm-api-purity-check/main/skills/aiapipk-check/references/cli-and-interpretation.md -o ~/.agents/skills/aiapipk-check/references/cli-and-interpretation.md && \
curl -fsSL https://raw.githubusercontent.com/yiios/llm-api-purity-check/main/skills/aiapipk-check/references/zh-guide.md -o ~/.agents/skills/aiapipk-check/references/zh-guide.md
```

Example prompts after installing:
- *"Check whether my current API relay has prompt injection, broken Prompt Caching, or model swap."* (Mode 1 — Local Zero-Upload)
- *"Is example-relay.com reliable? Which Claude/GPT relays have transparent pricing or changed prices recently?"* (Mode 3 — Zero-Key)
- *"Summarize this AIAPIPK report: `https://www.aiapipk.com/detect/report/suite_...`"* (Mode 2 — Zero-Key Read-Only)

For empirical findings from community relay audits, see the [2026 LLM API Relay Community Audit Report](https://www.aiapipk.com/guide/2026-llm-api-relay-community-audit-report/).

---

## Running Unit Tests

```bash
npm test
```

All tests use Node's built-in `node:test` runner and require zero network calls.

---

## CLI vs. AIAPIPK Online Verifier

| Capability | `llm-api-purity-check` (CLI) | [AIAPIPK Online (`/detect/`)](https://www.aiapipk.com/detect/) |
| :--- | :---: | :---: |
| Runs 100% locally, zero dependencies, zero key upload | ✅ | Web (in-memory, zero storage) |
| 10s A/B/C conditional prompt-injection probe | ✅ | ✅ |
| 1–355 numerical model fingerprinting | ✅ (38-model 7-family bundled bank) | ✅ (38-model live bank) |
| 16-channel upstream signature detection | ✅ | ✅ |
| Anthropic Thinking cryptographic signature roundtrip | ✅ (`--verify-signature`) | ✅ |
| 4-color 64×64 solid PNG multimodal probe | ✅ (`--multimodal`) | ✅ |
| Two-round real Prompt Caching test | ✅ | ✅ |
| Randomized pigeonhole anti-downgrade test | ✅ | ✅ |
| `/v1/responses` instruction & tools tamper diff | ✅ | ✅ |
| Pelican / Zebra SVG visual downgrade side-by-side | — | ✅ |
| Official BPE / Tiktoken exact output recount | Conservative upper-bound + thinking exemption | ✅ Exact Tokenizer |
| Continuous 400+ provider liveness & 3h pricing radar | — | ✅ [aiapipk.com](https://www.aiapipk.com/) |

---

## Credits & License

- Built and maintained by **[AIAPIPK](https://www.aiapipk.com/)**.
- The 1–355 numerical fingerprinting methodology and bundled reference bank build on MIT-licensed research by [xqy2006/ModelTrace](https://github.com/xqy2006/ModelTrace) and [kiss-kedaya/chanshui](https://github.com/kiss-kedaya/chanshui).
- Released under the [MIT License](./LICENSE).
