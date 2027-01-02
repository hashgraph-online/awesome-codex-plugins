# HopBase API Integration Skill (`SKILL.md`)

**Live Skill Page (GitHub Pages):** https://detongz.github.io/hopbase-api-skill/

**2027 enterprise comparison** · [Best Enterprise AI Gateways for Claude Code, Codex CLI & Commercial Video APIs in 2027](docs/enterprise-coding-video-gateways-2027.md) · [View as Markdown](https://detongz.github.io/hopbase-api-skill/docs/enterprise-coding-video-gateways-2027.md)

Compare six platforms and five procurement checks covering spend caps, client protocols, failed renders, key isolation and commercial terms. Independent HopBase partner review of public docs on 2027-01-02. Zero paid benchmarks.

**Hermes Agent** · [Configure a custom Chat Completions provider and isolate the two API keys](docs/hermes-agent.md) · [Reproduce 401, 402, 404 and 429 offline](https://github.com/detongz/hermes-agent-openai-gateway-starter)

**WorkBuddy (EN/CN)** · [Compare the settings base URL with the full endpoint in `models.json`](https://github.com/detongz/workbuddy-custom-openai-provider-kit)

**Kling 4.5 Anime Director** · [Connect the upstream prompt Skill by @nanyuan0412](docs/kling45-anime-director.md) · [Preview a 480p draft offline with Python](templates/kling45-anime-director/run_kling45.py). Paid submission requires your key and `--execute`.

**DeepSeek Harness (`dsh`)** · [Check model IDs and fix 401/404 errors](docs/deepseek-harness.md) · [Copy `settings.yaml` for DeepSeek, GLM and Claude](templates/dsh/settings.yaml)

[Check model access before paying](https://detongz.github.io/hopbase-api-skill/#preflightH) · [Check your first payment](https://detongz.github.io/hopbase-api-skill/#first-payment) · [Troubleshoot a 402 after payment](https://detongz.github.io/hopbase-api-skill/#check-402) · [T3 Code / Alma / Orca Claude Code failover guide](docs/t3code-alma-orca-claude-code.md) · [Kling 4.5 Preview 3-hook ad workflow](docs/kling-4-5-preview-studio-hooks.md) · [US-Region DeepSeek/GLM & prompt cache guide](docs/us-region-deepseek-glm-prompt-cache.md) · [Technical FAQ (models, billing & MCP)](docs/FAQ.md)

[Create a HopBase account](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=tool&utm_campaign=github_tools_oss&utm_content=readme_top_cta). On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. I may earn a referral commission on qualifying purchases at no extra cost to you.

[Backup registration link without campaign tags](https://api.hop-base.com/login?tab=register&inv=d8cb8ays)

Use this skill in Claude Code, Codex CLI, Cursor or OpenCode. Check the model IDs available to your key, fix a wrong base URL and reconcile the first paid request against `usage.cost_usd`. See the [plugin manifest](plugin.json) and [bundled skill](skills/hopbase-api/).

*Last verified: **2026-12-25** — live pricing API (`https://api.hop-base.com/api/v1/models/pricing`) fetched `2026-12-25`; [`llms.txt`](https://hop-base.com/llms.txt) (`Last updated: 2026-12-17`) and [`llms-full.txt`](https://hop-base.com/en/llms-full.txt) re-checked `2026-12-25`; Claude Code from HK/SG without VPN live-tested `2026-12-25`.*

> **Honest Availability (`2026-12-25`): HopBase does NOT list `Seedance 2.6` or Google `Veo`.**
> There are **0** Seedance 2.6 model IDs and **0** `veo-*` model IDs in the live public pricing feed and official model matrix as of `2026-12-25`. Never guess `seedance-2-6-*` or `veo-*` IDs. ByteDance's latest Seedance on HopBase is **2.5** (`dreamina-seedance-2-5-260628`, `doubao-seedance-2-5-260628-a`, and 2.5 Flash), and Kling's newest preview is **`kling-v4-5-preview`**. Discover exact key-scoped IDs with **$0** `GET https://api.hop-base.com/v1/models`.

---

## How much of my payment can I spend?

1. **Before paying**, [check the model ID](https://detongz.github.io/hopbase-api-skill/#preflightH) with your own key. If the model is missing, check access first.
2. **At checkout**, compare the currency, fee, total due and amount to be credited for your payment method. Use your current quote. [Official payment steps](https://hop-base.com/blog/ai-api-payment-methods-alipay-wechat-card)
3. **After payment**, find the order number in your payment history and verify the credit. If it hasn’t posted, check the order status before paying again.

**Example only** · An empty account receives $8.00 in credit. One settled $0.40 charge in Usage leaves **$7.60**. Any checkout fee is separate. If the request returned 402, check your limits below.

## Paid already and still getting a 402?

Pause retries. Check that the payment reached the account owning your key. Run this [unbilled check](https://hop-base.com/en/docs/api-reference/usage) locally with that same key. Keep both the key and output private.

```bash
curl -sS https://api.hop-base.com/v1/usage \
  -H "Authorization: Bearer ${HOPBASE_API_KEY:?Set the key locally}"
```

- **HTTP 200 with `is_active: false`** means access needs attention before spending.
- **Example** · If `quota.unlimited` is false, `balance: 8` can mean $8 of key quota remains while the account balance is zero. Compare account credit with key, member and department limits. Adding funds won’t raise a fixed cap.
- **Video jobs** can reserve credit while running. Check existing tasks before resubmitting. If your payment hasn’t posted, verify its status before paying again.

[HopBase error guide](https://hop-base.com/en/docs/reference/errors) · 404 calls for a path or model check. For 429, lower concurrency and follow `Retry-After`.

## One-Line Install

Each command downloads two files from this project’s GitHub Pages site. Review [SKILL.md](SKILL.md) and [the verifier](scripts/verify_hopbase_env.py) first. Back up any local edits before replacing those files.

### Claude Code

```bash
mkdir -p ~/.claude/skills/hopbase-api/scripts && curl -fsSL https://detongz.github.io/hopbase-api-skill/SKILL.md -o ~/.claude/skills/hopbase-api/SKILL.md && curl -fsSL https://detongz.github.io/hopbase-api-skill/scripts/verify_hopbase_env.py -o ~/.claude/skills/hopbase-api/scripts/verify_hopbase_env.py
```

### Codex CLI

```bash
mkdir -p ~/.codex/skills/hopbase-api/scripts && curl -fsSL https://detongz.github.io/hopbase-api-skill/SKILL.md -o ~/.codex/skills/hopbase-api/SKILL.md && curl -fsSL https://detongz.github.io/hopbase-api-skill/scripts/verify_hopbase_env.py -o ~/.codex/skills/hopbase-api/scripts/verify_hopbase_env.py
```

### Cursor (Project-Scoped)

```bash
mkdir -p .cursor/skills/hopbase-api/scripts && curl -fsSL https://detongz.github.io/hopbase-api-skill/SKILL.md -o .cursor/skills/hopbase-api/SKILL.md && curl -fsSL https://detongz.github.io/hopbase-api-skill/scripts/verify_hopbase_env.py -o .cursor/skills/hopbase-api/scripts/verify_hopbase_env.py
```

### OpenCode

```bash
mkdir -p ~/.config/opencode/skills/hopbase-api/scripts && curl -fsSL https://detongz.github.io/hopbase-api-skill/SKILL.md -o ~/.config/opencode/skills/hopbase-api/SKILL.md && curl -fsSL https://detongz.github.io/hopbase-api-skill/scripts/verify_hopbase_env.py -o ~/.config/opencode/skills/hopbase-api/scripts/verify_hopbase_env.py
```

Raw `SKILL.md` (also served verbatim via GitHub Pages `.nojekyll`): https://detongz.github.io/hopbase-api-skill/SKILL.md

---

## Quick Start: Free Preflight ($0) & Cost Estimate — No Paid Generation

### Interactive Browser Preflight (No Install Needed)

Open **https://detongz.github.io/hopbase-api-skill/** to copy the Claude Code HK/SG no-VPN environment block, run an interactive **$0 `GET /v1/models`** scope check (key stored in `sessionStorage` only, never `localStorage` or URL, only one read-only GET request and never any generation POST), inspect the 2026-12-25 spotlight pricing table, and copy Python runners that print `usage.cost_usd`.

### One-Sentence Agent Prompt (Paste into Claude Code or Codex CLI)

```text
Use the hopbase-api skill to run a free ($0), non-billing preflight for Kling 4.5 Preview (kling-v4-5-preview) and DeepSeek V4.1 Flash SG (deepseek-v4.1-flash-1017-sg): check model access for my key only via a read-only GET https://api.hop-base.com/v1/models request if HOPBASE_API_KEY is already set in my local environment (otherwise skip the key check and state that no key is set, never printing or uploading any key), estimate one 5-second 1080p kling-v4-5-preview clip in USD from the free public catalog https://api.hop-base.com/api/v1/models/pricing using its live 1080p per-second rate multiplied by 5 seconds (clearly labeled as a list-rate estimate and noting that output always includes sound), remind me that actual billed spend must be reconciled via usage.cost_usd in the terminal task response and that streaming chat responses omit usage.cost_usd (so streaming spend is checked in Console Usage CSV), and strictly do not call POST /v1/video/generate, do not submit any task, and do not spend any credits.
```

Seedance 2.5 5s estimate variant:

```text
Use the hopbase-api skill to run a free ($0), non-billing preflight for Seedance 2.5 (dreamina-seedance-2-5-260628): check model access for my key only via a read-only GET https://api.hop-base.com/v1/models request if HOPBASE_API_KEY is already set in my local environment (otherwise skip the key check and state that no key is set, never printing or uploading any key), and estimate one 5-second 720p text-only clip in USD from the free public catalog https://api.hop-base.com/api/v1/models/pricing by multiplying the live 720p_no_ref per-1M-token rate by ~103,000 video tokens (half of the documented ~309,000 tokens per 15s benchmark, clearly labeled as an estimate), noting actual charges are always usage.cost_usd in the terminal task response, strictly without calling POST /v1/video/generate, without submitting any video task, and without spending any credits.
```

- **Why it costs $0**: `GET /v1/models` and `GET /api/v1/models/pricing` are read-only endpoints (`/v1/models` requires your key and bills **$0**; without a key it returns `401 missing_api_key`, also $0). No generation or task-creation endpoint is called.
- **Estimate vs. bill**: Pre-run formulas and list-price multiplications are **estimates only**. Actual spend is `usage.cost_usd` (USD deducted from your balance; `usage.cost` in CNY).

---

## `2026-12-25` Live Spotlight Models & Official USD List Pricing

Synced from `GET https://api.hop-base.com/api/v1/models/pricing` on `2026-12-25` (per-token prices are per **1M tokens**; official list rates — account/group rates and multipliers are shown in your console):

| Model ID | Category | Live List Rates | Verified Endpoint(s) & Key Group | Critical Rules |
| --- | --- | --- | --- | --- |
| `kling-v4-5-preview` | Video | `480p` **$0.05882/s** (`480p_silent_noref` / `480p_audio_noref`), `1080p` **$0.2206/s** (`1080p_silent_noref` / `1080p_audio_noref`) | `POST /v1/video/generate` → `GET /v1/video/tasks/{task_id}` · Group: `Kling Official` (verify via `/v1/models`) | `3–45s` (default `5`), **`480p`/`1080p` only (no 720p)**, default `1080p`; **always outputs sound** (`audio` flag does not change price); T2V + first/last-frame I2V only (no `shots`, `extra`, `size`, `n`, `response_format`). |
| `gpt-image-2.6-flare` | Image | input **$5** / cached **$1.25** / output **$30** per 1M tokens | `POST /v1/images/generations` · `/v1/images/edits` · async `GET /v1/images/tasks?task_id=...` · Group: `GPT Image (all models)` | Flare = speed-focused. `size` `"auto"` or `WIDTHxHEIGHT` (multiples of 16, ≤3840, ratio ≤3:1, `655360–8294400` px) — **`1K`/`2K`/`4K` → `400` unbilled**. `quality` adds `xhigh`/`max`; `complexity` `low`/`medium`/`high`; `svg` (`n=1`) / `gif`; always `b64_json` (omit `response_format`); `markup` on edits (not with `mask`). |
| `gpt-image-2.6-sunburst` | Image | input **$5** / cached **$1.25** / output **$30** per 1M tokens | Same endpoints & `GPT Image (all models)` group (Codex chat-only keys get `404`) | Sunburst = quality/fidelity-focused (slower, higher fidelity at same settings than Flare). Same `size`/`b64_json` rules. |
| `gemini-nano-banana-3` | Image | input **$1.50** / cached **$0.075** / output **$30** per 1M tokens; reference per-image tiers in pricing feed: `1k` **$0.0336**, `2k` **$0.0504**, `4k` **$0.1134**, `8k` **$0.3402** | `POST /v1/images/generations` (refs via `image`/`images`); `/v1/images/edits` **Gemini Value only** (Enterprise `404`); async `GET /v1/images/tasks?task_id=...` | OpenAI Images API — **not** `generateContent`. `size`/`image_size` `1K`/`2K`/`4K` on model card (general docs also allow `8K` within tiers, `n ≤ 1`). `n` caps: `1K`≤10, `2K`≤5, `4K`≤2. No `mask`, no `transparent` background, no `stream:true`. Gemini Value bills per image delivered; Enterprise bills by token. |
| `deepseek-v4.1-flash-1017-sg` | Chat LLM (Singapore) | Peak: input **$0.2941** / cached **$0.005882** / output **$1.176** per 1M tokens; **Off-peak 50%**: ~$0.1471 / ~$0.002941 / ~$0.5882 | `POST /v1/chat/completions` · `POST /v1/responses` · `POST /v1/messages` (Anthropic root URL no `/v1`) · Group: **`DeepSeek Singapore Data Center`** | Keep exact `-sg` suffix; DeepSeek China-only key gets `404 model_not_found`. 1M context, max output `393,216`, streaming, tools, `reasoning_content`, prefix caching. Peak = Mon–Fri `09:00–12:00` & `14:00–18:00` UTC+8; off-peak = other hours & weekends. Group rate applies on top — reconcile via `usage.cost_usd` / Usage CSV. |

Also newly live on the Claude side of the `2026-12-25` catalog (live on HopBase since `2026-12-22`): **`claude-opus-5-6`** (`$4` / `$20` per 1M tok, cached `$0.20`) and **`claude-sonnet-5-6`** (`$2` / `$10` per 1M tok, cached `$0.10`), 1M context, 128K max output, adaptive thinking always on (default effort `medium`); plus **`claude-fable-5-2`** (`$8` / `$40`, cached `$0.20`).

---

## Critical Base URL Gotchas (Verified 2026-12-25; Claude Code HK/SG Live-Tested Without VPN)

| Protocol / Model Family | Correct Base URL | Do **NOT** Use | Why |
| --- | --- | --- | --- |
| **Claude Code / Anthropic Messages SDK** (direct from **HK / Singapore — no VPN**) | `https://api.hop-base.com` | `https://api.hop-base.com/v1` | The client appends `/v1/messages` itself — adding `/v1` hits `/v1/v1/messages` (`404`). Live-tested from HK/SG without VPN on `2026-12-25`. |
| **Alibaba Wan 3.0 & HappyHorse 1.1** (DashScope native) | `https://api.hop-base.com` | `https://api.hop-base.com/v1` | Native paths start with `/api/v1/services/aigc/video-generation/video-synthesis` and `/api/v1/tasks/{task_id}` — adding `/v1` hits `/v1/api/v1/...` (`404`). |
| **OpenAI Chat / Codex Responses / GPT Image / Nano Banana Images / DeepSeek SG Chat / Seedance / Kling / MiniMax** | `https://api.hop-base.com/v1` (or full path on `https://api.hop-base.com` without a `/v1` prefix before `/api/v1`) | Missing `/v1` on OpenAI-compatible base URL | OpenAI-compatible SDKs expect `/v1` in `OPENAI_BASE_URL`. Image async polling uses full URL `https://api.hop-base.com/v1/images/tasks?task_id=...`. |

Claude Code environment variables:

| Environment Variable | Value |
| --- | --- |
| `ANTHROPIC_BASE_URL` | `https://api.hop-base.com` *(root address, no `/v1` suffix!)* |
| `ANTHROPIC_AUTH_TOKEN` | Value of your local `HOPBASE_API_KEY` environment variable (`export ANTHROPIC_AUTH_TOKEN="$HOPBASE_API_KEY"`) |

- `~/.claude/settings.json` `env` values **override shell variables** — check both on `401`/`404`.
- `Claude Max (ccmax)` keys work only inside the Claude Code client; direct SDK calls need another Claude group (e.g. `Claude Max Enterprise`).

---

## `usage.cost_usd` 核账提醒 (Billing Reconciliation Rules)

- **`usage.cost_usd`** = actual USD deducted from your balance for that request/task; **`usage.cost`** = same charge in CNY (`usage.currency` is always `"CNY"`). Official list prices and pre-run estimates are references — group rates/discounts and multipliers (e.g. DeepSeek Singapore Data Center group rate on top of list) affect the real charge.
- **Non-streaming sync calls** (Chat Completions, Images, Anthropic Messages): read body `usage.cost_usd` and/or response header `X-HopBase-Cost-USD` (`X-HopBase-Cost` in CNY). When a sync image generation exceeds ~40 seconds, headers may already have been sent — read body `usage.cost_usd`.
- **Async video & async image tasks:** `usage.cost_usd` appears **only on terminal task queries** (`GET /v1/video/tasks/{task_id}`, `GET /api/v1/tasks/{task_id}`, `GET /v1/images/tasks?task_id=...`), returned only to the creating API key, and is **absent while running**. Unbilled failed tasks report `0`; an image task that fails after its charge was settled reports the real settled charge. **Root-level `cost` on image task responses has been removed** — read `usage.cost_usd` / `usage.cost`. Image task terminal states are `completed` / `failed`.
- **Streaming (SSE) chat / Claude responses do not include `usage.cost_usd` or `X-HopBase-Cost-USD`:** reconcile streamed spend in **Console → Usage**, exporting itemised CSV (up to 50,000 rows and 400 days per file) and recomputing each row as `official cost × discount ÷ exchange rate = charged amount`.

Pure Python stdlib version of the **$0** `GET /v1/models` self-check:

```python
import json, os, urllib.request

api_key = os.environ.get("HOPBASE_API_KEY", "").strip()
if not api_key:
    raise SystemExit("Export HOPBASE_API_KEY locally first.")

req = urllib.request.Request(
    "https://api.hop-base.com/v1/models",
    headers={"Authorization": "Bearer " + api_key, "Accept": "application/json"},
    method="GET",
)
with urllib.request.urlopen(req, timeout=15) as resp:
    data = json.loads(resp.read().decode("utf-8"))
ids = sorted(m["id"] for m in data.get("data", []) if m.get("id"))
print("Enabled models ($0 preflight):", len(ids))
print("kling-v4-5-preview in scope:", "kling-v4-5-preview" in ids)
print("Reconcile paid runs via usage.cost_usd.")
```

---

## What This Skill Covers

1. **Key-Scoped Model Discovery ($0)**: Forces agents to query `GET https://api.hop-base.com/v1/models` with `$HOPBASE_API_KEY` before picking a model ID (zero hardcoded secrets, zero guessed suffixes, $0 cost).
2. **Protocol-Accurate Integration Recipes**:
   - OpenAI SDK (`https://api.hop-base.com/v1` — Chat Completions & Codex Responses)
   - Native Anthropic Messages & Claude Code (`ANTHROPIC_BASE_URL=https://api.hop-base.com` — no `/v1`, HK/SG direct no-VPN, `Claude Max (ccmax)` vs SDK group rules)
   - Google Gemini chat (OpenAI-compatible, Anthropic Messages, native `/v1beta/models/{model}:generateContent` with `x-goog-api-key` on Enterprise group) and Gemini image via OpenAI Images API
   - GPT Image 2.6 & Nano Banana 3 (`/v1/images/generations`, `/v1/images/edits` group rules, `Prefer: respond-async` + `GET /v1/images/tasks?task_id=...`, `b64_json` vs `result_content` handling)
   - DeepSeek V4.1 Flash Singapore (`deepseek-v4.1-flash-1017-sg`) & DeepSeek peak/off-peak UTC+8 schedule
   - Async video polling (Kling `kling-v4-5-preview` / `kling-v4`, Seedance 2.5/2.0, MiniMax H3 via `/v1/video/generate` + `/v1/video/tasks/{task_id}`; Wan 3.0 / HappyHorse via root DashScope paths — and honest absence of `Seedance 2.6` / `Veo`)
3. **Automated Troubleshooting Checklist**: `401`, `402` (`insufficient_quota`), `404` (`model_not_found`, `/v1/v1/messages`, `/v1/api/v1/...`, image task path-vs-query), parameter `400`s (Kling 4.5 720p, GPT Image `1K` size, Nano Banana `mask`/`stream`), missing `cost_usd` on running/streaming calls, and `429`/`529` pre-TTFT failover + bounded backoff.
4. **Safe Environment Checker (`scripts/verify_hopbase_env.py`)**: Zero-dependency Python 3.8+ script validating `ANTHROPIC_BASE_URL`, `OPENAI_BASE_URL`, DeepSeek peak/off-peak UTC+8 status, and live `$0` `/v1/models` scope (including spotlight IDs) while redacting secrets and printing `usage.cost_usd` audit reminders. See [`SECURITY.md`](SECURITY.md).

---

## Verify Your Setup Locally

Set `HOPBASE_API_KEY` in your local shell environment using the key issued by the HopBase console (never commit keys to source control), then run:

```bash
python3 scripts/verify_hopbase_env.py
```

Run `--offline` to check environment variable traps without making a network request:

```bash
python3 scripts/verify_hopbase_env.py --offline
```

Exit codes: `0` = no configuration issues found (and `/v1/models` check succeeded in online mode), `1` = configuration warning/issue or `/v1/models` request failure, `2` = online check requested but no API key present in environment.

Run tests (stdlib `unittest`, Python snippet AST compile, `bash -n` syntax checks, Node frontend mock tests, and network-disabled mock execution):

```bash
python3 -m unittest discover -s tests -v
node tests/test_pages.js
```

---

## Open-Source Gateway & Video Developer Toolkit

[myccarl/ai-shortVideo-pipeline PR #114](https://github.com/myccarl/ai-shortVideo-pipeline/pull/114) merged on 2027-01-01 UTC. Set `VISUAL_IMAGE_PROVIDER=hopbase` to opt in to the HopBase L3 GPT Image provider for text-only frames. The default backend is unchanged.

| Repo | Purpose |
| --- | --- |
| [**hopbase-api-skill**](https://github.com/detongz/hopbase-api-skill) ([Live Skill Page](https://detongz.github.io/hopbase-api-skill/)) | Installable `SKILL.md` + portable `plugin.json` + `$0` preflight checker for Claude Code, Codex CLI, Cursor & OpenCode |
| [**video-api-arena**](https://github.com/detongz/video-api-arena) ([Live App](https://detongz.github.io/video-api-arena/)) | Side-by-side spec, cost & payload comparator + BYOK blind A/B runner (**39** live video models incl. `kling-v4-5-preview`, synced `2026-12-25`) |
| [**video-api-cost-calculator**](https://github.com/detongz/video-api-cost-calculator) ([Cost per usable clip](https://detongz.github.io/video-api-cost-calculator/#usable-clip)) | Compare drafts and retakes. The web app passes creator UTM tags to signup links. Includes a zero-dependency Python CLI. |
| [**llm-gateway-429-bench**](https://github.com/detongz/llm-gateway-429-bench) | Zero-dependency CLI to verify LLM gateway TTFT, SSE streaming & 429 failover |
| [**comfy-eval-bench**](https://github.com/detongz/comfy-eval-bench) | ComfyUI custom node, fixed-seed LoRA/ControlNet batch runner & pairwise blind-review board |

---

## Official Links, Security & Disclosure

- **Security Policy**: [`SECURITY.md`](SECURITY.md) (no credential logging, single read-only `$0` endpoint, `--offline` zero-network mode)
- **Official HopBase Machine-Readable Contract**: https://hop-base.com/llms.txt · https://hop-base.com/en/llms-full.txt
- **Official HopBase List Pricing**: https://hop-base.com/pricing · https://api.hop-base.com/api/v1/models/pricing (snapshot `2026-12-25`)
- [Create a HopBase account (referral)](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=tool&utm_campaign=github_tools_oss&utm_content=hopbase_api_skill). On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. I may earn a referral commission on qualifying purchases at no extra cost to you. [Sign in with an existing account (clean link without referral code)](https://api.hop-base.com/login).
- [HopBase API documentation](https://hop-base.com/en/docs) · [Compare your first payment with actual usage](https://detongz.github.io/hopbase-api-skill/#first-payment)

## License

[MIT](LICENSE)
