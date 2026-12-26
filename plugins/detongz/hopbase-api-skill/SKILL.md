---
name: hopbase-api-skill
description: Integrate, configure, and troubleshoot the HopBase Enterprise AI Gateway across OpenAI-compatible SDKs, native Anthropic Messages (Claude Code direct from HK/SG without VPN using root base URL without /v1), Google Gemini, DeepSeek V4.1 Flash (incl. deepseek-v4.1-flash-1017-sg), GPT Image 2.6 (gpt-image-2.6-flare / gpt-image-2.6-sunburst), Nano Banana 3 (gemini-nano-banana-3), and async video APIs (Kling 4.5 Preview kling-v4-5-preview, Kling 4.0, Seedance 2.5/2.0, Wan 3.0, MiniMax Hailuo H3). Use when connecting an app or coding agent to HopBase, discovering key-scoped models via $0 GET /v1/models, reconciling actual spend via usage.cost_usd, or fixing 401/404/429 gateway errors.
---

# HopBase API Integration Skill

Technical integration and troubleshooting reference for the **HopBase Enterprise AI Gateway** (`https://api.hop-base.com`).

> **Disclosure & requirements:** This skill is maintained by Detong Zhang, a community ecosystem partner of HopBase (a commercial AI gateway). Live API calls require your own existing HopBase account and API key; offline checks and documentation links can be read and run without signing up.

**Verification stamp (`2026-12-25`):**
- Live public pricing feed `GET https://api.hop-base.com/api/v1/models/pricing` fetched **`2026-12-25`** (`2026-12-25T00:58+08:00`).
- Official docs `https://hop-base.com/llms.txt` (`Last updated: 2026-12-17`) and `https://hop-base.com/en/llms-full.txt` re-checked **`2026-12-25`**.
- **Claude Code from Hong Kong / Singapore (HK/SG) live-tested `2026-12-25`:** connects **directly without a VPN** using root `ANTHROPIC_BASE_URL=https://api.hop-base.com` (**NO `/v1` suffix**).

> **Honest model availability (`2026-12-25`): HopBase does NOT have `Seedance 2.6` or Google `Veo`.**
> Neither `Seedance 2.6` (any `seedance-2-6` / `seedance-2.6` ID) nor Google `Veo` (any `veo-*` ID) appears in HopBase's live public pricing catalog or official model matrix as of `2026-12-25`. **Never invent or guess `seedance-2-6-*` or `veo-*` model IDs.** On HopBase today, ByteDance's latest video family is **Seedance 2.5** (`dreamina-seedance-2-5-260628`, `doubao-seedance-2-5-260628-a`, `*-flash-261115*`) and Kling's newest preview is **`kling-v4-5-preview`**. Always verify exact IDs for your key via $0 `GET https://api.hop-base.com/v1/models`.

---

## Core Rules (Read Before Editing Code)

1. **Never hardcode or log API keys.** Read credentials only from local environment variables (`HOPBASE_API_KEY`, or existing per-family vars such as `ANTHROPIC_AUTH_TOKEN`, `OPENAI_API_KEY`, `HOPBASE_CLAUDE_API_KEY`). If unset, stop and tell the user to export it locally — never ask them to paste a real key into chat, tickets, or screenshots.
2. **Always discover live models first ($0 cost).** Every HopBase key is scoped to the packages/groups selected in the console. Call **`GET https://api.hop-base.com/v1/models`** and **only use exact model IDs returned for that key**. `GET /v1/models` is read-only and bills **$0** (zero generation tokens, zero tasks). Never guess, shorten, or strip suffixes such as `-sg`, `-260628`, or `-a`.
3. **Never add `/v1` to `ANTHROPIC_BASE_URL`.** The Anthropic SDK and Claude Code append `/v1/messages` themselves. Root URL `https://api.hop-base.com` works directly from **HK / Singapore without VPN** (live-tested `2026-12-25`); `https://api.hop-base.com/v1` produces `/v1/v1/messages` (`HTTP 404`).
4. **Match protocol to model family.**
   - Claude / Claude Code → Anthropic Messages (`POST /v1/messages`, base URL has **no `/v1`**).
   - OpenAI chat / DeepSeek / Qwen / GLM / Kimi (OpenAI group) / Codex → `https://api.hop-base.com/v1` (`/chat/completions`, `/responses`).
   - **GPT Image and Gemini Banana images → OpenAI Images API** (`POST /v1/images/generations`, `/v1/images/edits` where supported). **Never send Gemini `:generateContent` payloads to image endpoints.** Async image tasks poll `GET /v1/images/tasks?task_id=...` (query parameter only, **never** `/v1/images/tasks/{id}` in path).
   - **Video (Seedance, Kling, MiniMax)** → `POST /v1/video/generate` + `GET /v1/video/tasks/{task_id}` (never parse as Chat Completions). **Wan 3.0 / HappyHorse** → root-mounted DashScope paths `/api/v1/services/aigc/video-generation/video-synthesis` + `/api/v1/tasks/{task_id}` (base URL `https://api.hop-base.com` with **no `/v1`**).
5. **Reconcile actual billing with `usage.cost_usd`, never pre-run estimates alone.** `usage.cost_usd` is the actual USD deducted from balance (`usage.cost` is the same charge in CNY, `currency: "CNY"`). It is present on **non-streaming** chat/image/Anthropic bodies (also `X-HopBase-Cost-USD` header) and on **terminal** async task queries (**absent while running**). **Streaming (SSE) responses omit `usage.cost_usd` and `X-HopBase-Cost-USD`** — reconcile streaming spend via Console → Usage CSV export (`official cost × discount ÷ exchange rate = charged amount`). Group-specific rates/multipliers can apply on top of official list prices; check the console.
6. **Prevent double-billing and protect result URLs.** Persist every returned `task_id` before polling so retries/refreshes never resubmit a paid job. Video `outputs` links expire after **24 hours** (`410` after) — download promptly. Async image `result_content` Markdown URLs are relative paths (`/assets-runtime/...`) that open **without a key** — never share them publicly and save outputs to your own storage soon.
7. **Make minimal, reversible edits and smoke-test deliberately.** Preserve other providers and unrelated app behavior. Prefer the **$0** `GET /v1/models` preflight first; only run a minimal paid smoke test (`max_tokens` small, low quality/size tier for images, short duration for video) when the user expects a live call. Report changed files, exact model ID, endpoint, HTTP status, and actual `usage.cost_usd` when returned.

---

## Step 1: Discover Active Models & Verify Environment ($0 Preflight)

Run the bundled read-only checker (Python 3.8+ stdlib only; prints redacted key prefix only, checks base URL traps and DeepSeek peak/off-peak status, lists scope for the 2026-12-25 spotlight models, and reminds you of `usage.cost_usd` rules):

```bash
python3 scripts/verify_hopbase_env.py
# Environment-variable trap check only — makes ZERO network requests:
python3 scripts/verify_hopbase_env.py --offline
```

Or call **`GET /v1/models`** directly (**$0**, read-only; an unauthenticated request returns `401 missing_api_key`, also at $0):

```python
import json, os, urllib.request

api_key = os.environ.get("HOPBASE_API_KEY", "").strip()
if not api_key:
    raise SystemExit("Export HOPBASE_API_KEY locally first (never paste keys into chat).")

req = urllib.request.Request(
    "https://api.hop-base.com/v1/models",
    headers={"Authorization": "Bearer " + api_key, "Accept": "application/json"},
    method="GET",
)
with urllib.request.urlopen(req, timeout=15) as resp:
    payload = json.loads(resp.read().decode("utf-8"))
ids = sorted(m["id"] for m in payload.get("data", []) if m.get("id"))
print("Models enabled for this key ($0 check):", len(ids))
print("Spotlight scope:", {k: (k in ids) for k in [
    "kling-v4-5-preview",
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
    "gemini-nano-banana-3",
    "deepseek-v4.1-flash-1017-sg",
]})
print("Cost note: GET /v1/models bills $0. For paid calls reconcile actual spend via usage.cost_usd.")
```

cURL equivalent (`bash`):

```bash
curl -sS https://api.hop-base.com/v1/models -H "Authorization: Bearer $HOPBASE_API_KEY"
```

---

## Step 2: Copy-Paste Integration Recipes

### 2.1 OpenAI-Compatible SDK (`/v1` — Chat Completions, Responses & Codex)

- **Base URL**: `https://api.hop-base.com/v1` (**includes `/v1`**)
- **Auth**: `Authorization: Bearer $HOPBASE_API_KEY` (SDK `api_key` option)
- **Endpoints**: `POST /v1/chat/completions` · `POST /v1/responses` (Codex / OpenAI Responses)
- **Cost audit**: non-streaming responses include `usage.cost_usd` / `usage.cost` in body and `X-HopBase-Cost-USD` header; streaming omits them (use Console Usage CSV).

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HOPBASE_API_KEY"],
    base_url="https://api.hop-base.com/v1",
)

resp = client.chat.completions.create(
    model="deepseek-v4.1-flash-1017-sg",  # example — confirm exact ID in GET /v1/models first
    messages=[{"role": "user", "content": "Reply with exactly: ok"}],
    max_tokens=64,
)
print(resp.choices[0].message.content)
print("usage.cost_usd:", getattr(resp.usage, "cost_usd", None))
```

```ts
import OpenAI from "openai";

const client = new OpenAI({
  apiKey: process.env.HOPBASE_API_KEY,
  baseURL: "https://api.hop-base.com/v1",
});

const resp = await client.chat.completions.create({
  model: "deepseek-v4.1-flash-1017-sg", // confirm via GET /v1/models
  messages: [{ role: "user", content: "Reply with exactly: ok" }],
  max_tokens: 64,
  stream: false,
});
console.log(resp.choices[0].message.content);
console.log("cost_usd:", (resp.usage as any)?.cost_usd);
```

### 2.2 Claude Code & Anthropic Messages — HK/SG No-VPN, Root URL (NO `/v1`)

> **Live-tested from Hong Kong and Singapore on `2026-12-25`: direct connection to HopBase with NO VPN.**
> `ANTHROPIC_BASE_URL` must be `https://api.hop-base.com` (**root URL, NO `/v1`**). Always pass `max_tokens` explicitly (omitted defaults to `4096` and truncates long answers). Claude models do **not** work on `/v1/responses` (returns `404`).

```bash
export ANTHROPIC_BASE_URL="https://api.hop-base.com"
export ANTHROPIC_AUTH_TOKEN="$HOPBASE_API_KEY"
claude
```

| Item | Verified Value / Rule |
| --- | --- |
| `ANTHROPIC_BASE_URL` | `https://api.hop-base.com` *(root address — no `/v1` suffix)* |
| `ANTHROPIC_AUTH_TOKEN` | Your local HopBase key value (`$HOPBASE_API_KEY` if already exported); sent as `x-api-key` / Bearer by Claude Code |
| Network from HK / SG | **No VPN required** — live-tested `2026-12-25` |
| Config precedence trap | `~/.claude/settings.json` `env` block **overrides** shell variables — check both on `401`/`404` (one-click console setup writes here after backing up to `settings.json.bak.<timestamp>`) |
| Key group scope | `Claude Max (ccmax)` keys work **only inside the Claude Code client** (raw SDK/HTTP calls are rejected). SDK/API calls require another Claude group (e.g. `Claude Max Enterprise` or `Claude Max (Official, Full Quota) - Limited-Time Offer`). |

**Claude IDs & list prices live on `2026-12-25` catalog (confirm via `GET /v1/models`):**
- `claude-opus-5-6` (live on HopBase since 2026-12-22): `$4` input / `$20` output per 1M tokens, cached input `$0.20`; 1M context, 128K max output, adaptive thinking always on (default effort `medium`).
- `claude-sonnet-5-6` (live since 2026-12-22): `$2` / `$10` per 1M tokens, cached `$0.10`; 1M context, 128K max output, adaptive thinking always on (default effort `medium`).
- `claude-fable-5-2`: `$8` / `$40` per 1M tokens, cached `$0.20`. `claude-sonnet-5` (recommended general default only when returned by `/v1/models`), `claude-haiku-5-5` (tiered by prompt length), and others are in the live catalog.
- On `claude-opus-5-5`: thinking is always on — `thinking: {"type": "disabled"}` or `budget_tokens` returns `400`; control depth with `output_config.effort` (default `medium`), use `tool_choice: "auto"` (`any`/`tool` return `400`), and do not use assistant prefill.

**Anthropic Python SDK (non-streaming — reads actual charge header and `usage.cost_usd`):**

```python
import os
import anthropic

client = anthropic.Anthropic(
    api_key=os.environ["HOPBASE_API_KEY"],
    base_url="https://api.hop-base.com",  # NO /v1 suffix! Root URL, direct from HK/SG without VPN.
)

raw = client.messages.with_raw_response.create(
    model="claude-sonnet-5-6",  # pick an ID returned by GET /v1/models for your key
    max_tokens=1024,
    messages=[{"role": "user", "content": "Reply with exactly: ok"}],
)
print("X-HopBase-Cost-USD header:", raw.headers.get("x-hopbase-cost-usd"))
msg = raw.parse()
print("Reply:", msg.content[0].text)
print("usage.cost_usd:", getattr(msg.usage, "cost_usd", None))
print("Reminder: streaming responses omit cost fields — check Console Usage CSV for streamed spend.")
```

### 2.3 Google Gemini Chat (OpenAI-Compatible, Anthropic Messages, Native `/v1beta`)

- **OpenAI Chat / Responses / Anthropic Messages**: both *Gemini Value (AI Studio / Vertex)* and *Gemini Official Direct (Enterprise)* groups support them (Anthropic Messages uses root base URL without `/v1`).
- **Native Gemini protocol** (*Gemini Official Direct (Enterprise)* group only; *Gemini Value* does not):
  - Base URL `https://api.hop-base.com` (`GOOGLE_GEMINI_BASE_URL`), endpoint `POST /v1beta/models/{model}:generateContent` (or `:streamGenerateContent?alt=sse`, `:countTokens`), auth `x-goog-api-key: $HOPBASE_API_KEY` (or `?key=`).
  - Never send this native `contents`/`parts` shape to `/v1/images/generations` — see section 2.5 for image models.

```python
import json, os, urllib.request

model = "gemini-3.8-flash"  # replace only with an ID returned by GET /v1/models on this key's group
url = "https://api.hop-base.com/v1beta/models/" + model + ":generateContent"
payload = json.dumps(
    {"contents": [{"role": "user", "parts": [{"text": "Reply with exactly: ok"}]}]}
).encode("utf-8")
req = urllib.request.Request(
    url,
    data=payload,
    headers={
        "x-goog-api-key": os.environ["HOPBASE_API_KEY"],
        "Content-Type": "application/json",
    },
    method="POST",
)
with urllib.request.urlopen(req, timeout=30) as resp:
    cost_header = resp.headers.get("X-HopBase-Cost-USD")
    data = json.loads(resp.read().decode("utf-8"))
print("Response candidates:", len(data.get("candidates") or []))
print("X-HopBase-Cost-USD header (if present):", cost_header)
usage = data.get("usage") or {}
print("usage.cost_usd (body, if present):", usage.get("cost_usd"))
print("Reconcile native/Gemini charges via console Usage records if cost_usd is not in body.")
```

### 2.4 Async Video Generation & Polling (`kling-v4-5-preview`, Kling 4.0, Seedance 2.5/2.0, MiniMax H3, Wan 3.0)

All video models are **asynchronous**: submit → persist `task_id` → poll until terminal. Completed `outputs` are signed URLs valid for **24 hours** (`410` after — download promptly). Terminal task queries carry top-level `usage.cost_usd` (actual USD deducted) and `usage.cost` (CNY) once the task is `completed`/`succeeded`/`failed`/`cancelled` — **absent while running**.

| Family | Exact IDs (2026-12-25) | Duration & Resolution Rules | Request Shape (`POST ...`) |
| --- | --- | --- | --- |
| **Kling 4.5 Preview** | `kling-v4-5-preview` | **`3–45s`** (default `5`), **`480p` / `1080p`** only (**no 720p**; model default `1080p`). List: `480p` `$0.05882/s`, `1080p` `$0.2206/s` (`audio`/`silent` keys same price). **Always has sound** even with `audio=false` (`audio` doesn't change price). T2V + first/last-frame I2V only — **no `shots`, no reference images/videos, no `subjects`, no `extra`**. `aspect_ratio`: `16:9`/`9:16`/`1:1`/`21:9`/`4:3`/`3:4`. | `POST /v1/video/generate` body `{"model", "prompt", "duration", "resolution", "aspect_ratio", "audio"}` → poll `GET /v1/video/tasks/{task_id}` |
| **Kling 4.0 / 3.0 / 2.6** | `kling-v4`, `kling-v4-flash`, `kling-v3`, `kling-v3-omni`, `kling-v3-turbo`, `kling-v2-6`, ... | `kling-v4`: `3–30s`, `720p`/`1080p`, always has sound (`audio` price-invariant). `kling-v3`/`v3-omni`: `3–15s`, support `shots` multi-shot storyboard (`kling-v3-turbo` rejects `shots`). Kling request bodies reject unknown fields (`400` unbilled) — never send `size`, `n`, `response_format`, or top-level `image_url`. | `POST /v1/video/generate` → `GET /v1/video/tasks/{task_id}` |
| **Seedance 2.5 / 2.0** (latest Seedance on HopBase — **no Seedance 2.6**) | `dreamina-seedance-2-5-260628`, `doubao-seedance-2-5-260628-a`, `*-flash-261115*`, `dreamina-seedance-2-0-260128`, `doubao-seedance-2-0-260128-a`, etc. | Seedance 2.5: `4–30s` or `-1`, `480p`/`720p`/`1080p`/`4k` (Flash: `480p`/`720p` only, `1080p`/`4K` rejected). Token-billed per 1M video tokens (no-ref vs with-video-input tiers). | `{"model", "content": [{"type":"text","text":"..."}], "duration", "resolution", "ratio", "generate_audio", "watermark"}` |
| **MiniMax Hailuo H3** | `MiniMax-H3`, `MiniMax-H3-Max`, `MiniMax-H3-SelfHosted`, `MiniMax-H3-SelfHosted-Lite` | `MiniMax-H3`: `4–15s`, `768P`/`2K` (case-insensitive resolution, uppercase recommended), T2V needs explicit non-`adaptive` `ratio`. Billing only on succeeded tasks (output seconds + billable ref inputs). | `{"model", "content": [{"type":"text","text":"..."}], "duration", "resolution", "ratio"}` |
| **Alibaba Wan 3.0 / HappyHorse 1.1** | `wan3.0-video`, `wan3.0-video-prime`, `happywan`, `happywan-prime`, `happyhorse-1.1-t2v` / `-i2v` / `-r2v` | Native DashScope paths at domain **root**. Poll `GET /api/v1/tasks/{task_id}` until `output.task_status` is `SUCCEEDED` (`FAILED` on failure). | `POST /api/v1/services/aigc/video-generation/video-synthesis` body `{"model", "input": {"prompt": "..."}, "parameters": {"resolution": "1080P", "duration": 5}}` |

> **DashScope / Wan Base URL Trap (NO `/v1` suffix):** Point base URL to `https://api.hop-base.com` (without `/v1`) so requests go to `/api/v1/services/...` — adding `/v1` hits `/v1/api/v1/...` (`404`).
>
> **Seedance reference media & honesty rules:** Seedance 2.0 real-person reference images must be uploaded via `POST /v1/sd/assets` → poll `GET /v1/sd/assets/{asset_id}` until `Active` → pass `asset://<id>` (inline real-person URLs/base64 can fail with synchronous `input_sensitive`, which is **not billed**). Seedance 2.5 has **no** asset route and uses public HTTP(S) URLs only. **HopBase does NOT list `Seedance 2.6` or Google `Veo` (`veo-*`)** — never submit those IDs; `POST /v1/video/generate` also rejects image model IDs (`kling-image-*`, `gpt-image-*`) with `400`.

**Python Async Video Polling Recipe (Kling 4.5 Preview; stdlib only):**

```python
import json, os, time, urllib.request

API_KEY = os.environ["HOPBASE_API_KEY"]
HEADERS = {"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"}


def req_json(url, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=HEADERS, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


# Confirm "kling-v4-5-preview" in GET /v1/models first. Supports 480p (draft) / 1080p (no 720p); always has sound.
submit = req_json(
    "https://api.hop-base.com/v1/video/generate",
    {
        "model": "kling-v4-5-preview",
        "prompt": "An orange cat running across a sunny meadow, cinematic tracking shot",
        "duration": 5,
        "resolution": "1080p",
        "aspect_ratio": "16:9",
        "audio": True,
    },
)
task_id = submit.get("id") or (submit.get("task") or {}).get("id") or submit.get("task_id")
if not task_id:
    raise SystemExit("Submit returned HTTP 200 without task_id — do not retry blindly.")

print("Submitted task_id (persist before polling to avoid double billing):", task_id)
while True:
    task = req_json("https://api.hop-base.com/v1/video/tasks/" + str(task_id))
    status = (task.get("status") or "").lower()
    if status in ("completed", "failed", "cancelled", "canceled"):
        usage = task.get("usage") or {}
        print("Status:", status, "| usage.cost_usd:", usage.get("cost_usd"), "| usage.cost (CNY):", usage.get("cost"))
        print("Outputs (download within 24h):", task.get("outputs"))
        print("Reconcile billing via usage.cost_usd (0 for unbilled failed tasks); pre-run estimates are not invoices.")
        break
    time.sleep(5)
```

For Seedance 2.5, swap `model` to `dreamina-seedance-2-5-260628` and use body `{"model": ..., "content": [{"type": "text", "text": prompt}], "duration": 5, "resolution": "720p", "ratio": "16:9", "generate_audio": False, "watermark": False}` on the **same** submit/poll paths (`task.id` on submit; `status` `completed`/`failed` on poll; read terminal `usage.cost_usd`). For Wan 3.0 / HappyHorse, read `task_id` from `output.task_id`, poll `GET /api/v1/tasks/{task_id}`, and check `output.task_status == "SUCCEEDED"` plus top-level `usage.cost_usd`.

### 2.5 Image Generation — GPT Image 2.6 & Nano Banana 3 (OpenAI Images API)

Both families use **OpenAI Images-compatible endpoints** on base URL `https://api.hop-base.com/v1`, and return **Base64 synchronously by default**:

| Model | Official USD List Price (per 1M tokens unless noted) | Endpoint(s) & Key Group | Verified Parameters & Hard Gotchas |
| --- | --- | --- | --- |
| `gpt-image-2.6-flare` | input `$5`, cached input `$1.25`, output `$30` | `POST /v1/images/generations` · `POST /v1/images/edits` · async `GET /v1/images/tasks?task_id=...` · Group: **`GPT Image (all models)`** | Flare = speed-focused. `size`: `"auto"` or `WIDTHxHEIGHT` (sides multiple of 16, ≤ `3840`, ratio ≤ `3:1`, total pixels `655360–8294400`); **`1K`/`2K`/`4K` shorthands → `400` (unbilled)**. `quality`: `auto`/`low`/`medium`/`high`/`xhigh`/`max`. `complexity` (`2.6` only): `low`/`medium`/`high` (default `high`, no extra fee). `output_format`: `png`/`jpeg`/`webp`/`svg`/`gif` (`svg` needs `n=1`; `gif` uses `frame_count` 2–16 & `frame_duration_ms` 20–2000; for `gif` use `auto` or small `size` like `512x512`). **Always returns `b64_json` — omit `response_format`** (`url` is never returned). `n` 1–10 (some groups only `1`). Edits: `image` (1–16 refs, JSON URL/Data URL or multipart `image`/`image[]`), `mask`, or 2.6-only `markup` (`markup` **cannot** be combined with `mask`). |
| `gpt-image-2.6-sunburst` | input `$5`, cached input `$1.25`, output `$30` (same list price as Flare) | Same endpoints & `GPT Image (all models)` group | Sunburst = quality/fidelity-focused (slower at same settings than Flare). Same `size`/`quality`/`complexity`/`b64_json` rules. Chat-only groups like Codex Plus/Pro get `404` on `gpt-image-*` — key must include `GPT Image (all models)` (only `gpt-image-2.5-flare`/`sunburst` also overlap with GPT Official Direct (Azure), not documented for 2.6). |
| `gemini-nano-banana-3` | input `$1.50`, cached `$0.075`, image output `$30` per 1M tokens (token-billed on actual usage on Enterprise); pricing-feed per-image reference tiers: `1k` `$0.0336`, `2k` `$0.0504`, `4k` `$0.1134`, `8k` `$0.3402` | `POST /v1/images/generations` (references via `image`/`images`); `POST /v1/images/edits` **only on Gemini Value (AI Studio)** (Enterprise → `404`); async `GET /v1/images/tasks?task_id=...` · Group: `Gemini Value (AI Studio)` or `Gemini Official Direct (Enterprise)` (check `/v1/models`) | Uses **OpenAI Images JSON** (`prompt`), **NOT** `generateContent`. `size` / `image_size`: model card lists `1K`/`2K`/`4K` (general Gemini docs also allow `8K` within model tiers with `n ≤ 1`; `WIDTHxHEIGHT` maps to nearest ratio and caps tier at model max). `aspect_ratio`: `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, `21:9`. `n` tier caps: `1K` ≤ 10, `2K` ≤ 5, `4K` ≤ 2, `8K` ≤ 1 (exceeding → `400`). **No `mask`, no `background: "transparent"`, no `stream: true`** (`400` on Enterprise). Billing differs by group: **Gemini Value** bills per image delivered; **Gemini Official Direct (Enterprise)** bills by token. Reconcile real spend via `usage.cost_usd` / Usage records. |

**Sync image generation (`gpt-image-2.6-flare`) — decode `b64_json` and audit `usage.cost_usd`:**

```python
import base64, json, os, urllib.request

payload = {
    "model": "gpt-image-2.6-flare",  # verify in GET /v1/models first
    "prompt": "A clean minimalist vector icon of a paper crane, studio lighting",
    "size": "1024x1024",             # GPT Image 2.6 wants WIDTHxHEIGHT or 'auto', never '1K'
    "quality": "low",
    "n": 1,
    "output_format": "png",
    # Omit response_format: GPT Image always returns b64_json.
}

req = urllib.request.Request(
    "https://api.hop-base.com/v1/images/generations",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Authorization": "Bearer " + os.environ["HOPBASE_API_KEY"], "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=120) as resp:
    header_cost = resp.headers.get("X-HopBase-Cost-USD")
    res = json.loads(resp.read().decode("utf-8"))

items = res.get("data") or []
usage = res.get("usage") or {}
print("Images returned:", len(items))
if items and items[0].get("b64_json"):
    print("Decoded image bytes:", len(base64.b64decode(items[0]["b64_json"])))
print("usage.cost_usd (body):", usage.get("cost_usd"), "| X-HopBase-Cost-USD header:", header_cost)
print("Note: for >~40s sync calls headers may be sent early — always trust body usage.cost_usd.")
```

**Async image generation (`gemini-nano-banana-3`) — `Prefer: respond-async` header + query-param polling:**

Use async mode for 2K/4K output or high concurrency (avoids edge timeouts). Header is `Prefer: respond-async` (**an HTTP header, not a JSON field**). Returns `202` with `task_id`. Poll `GET /v1/images/tasks?task_id=...` — the task ID **must go in the `task_id` query parameter, never in the path**. Statuses: `pending`/`processing`/`retrying` → terminal `completed`/`failed`.

```python
import json, os, time, urllib.parse, urllib.request

BASE = "https://api.hop-base.com"
API_KEY = os.environ["HOPBASE_API_KEY"]
BODY = {
    "model": "gemini-nano-banana-3",  # confirm in GET /v1/models for your key
    "prompt": "A product photo of a ceramic coffee cup on a wooden table, soft morning light",
    "size": "1K",
    "aspect_ratio": "1:1",
    "n": 1,
}

submit_req = urllib.request.Request(
    BASE + "/v1/images/generations",
    data=json.dumps(BODY).encode("utf-8"),
    headers={
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json",
        "Prefer": "respond-async",
    },
    method="POST",
)
with urllib.request.urlopen(submit_req, timeout=30) as resp:
    submit = json.loads(resp.read().decode("utf-8"))

task_id = submit.get("task_id") or submit.get("id") or (submit.get("task") or {}).get("id")
if not task_id:
    raise SystemExit("Async image submit did not return task_id.")

while True:
    poll_url = BASE + "/v1/images/tasks?task_id=" + urllib.parse.quote(str(task_id), safe="")
    poll_req = urllib.request.Request(poll_url, headers={"Authorization": "Bearer " + API_KEY}, method="GET")
    with urllib.request.urlopen(poll_req, timeout=30) as resp:
        task = json.loads(resp.read().decode("utf-8"))
    status = (task.get("status") or "").lower()
    if status in ("completed", "failed"):
        usage = task.get("usage") or {}
        print("Status:", status, "| usage.cost_usd:", usage.get("cost_usd"), "| usage.cost (CNY):", usage.get("cost"))
        print("result_content (prepend https://api.hop-base.com to relative /assets-runtime paths):", task.get("result_content"))
        print("Security & billing: result URLs open WITHOUT a key — never share publicly, download soon. Failed unbilled tasks report 0; settled image charges are reported as charged. Never read a root-level 'cost' field (removed).")
        break
    time.sleep(5)
```

*(Note: Kling and Midjourney **image** models do not use `/v1/images/tasks`; their image tasks poll `GET /v1/video/tasks/{task_id}` — and for GPT Image 2.6 sync responses `usage.cost_usd` is already in the response body.)*

### 2.6 DeepSeek V4.1 Flash — Singapore (`deepseek-v4.1-flash-1017-sg`) & Peak/Off-Peak

- **Exact ID**: `deepseek-v4.1-flash-1017-sg` — the `-sg` suffix is part of the model ID (Singapore data center, 2026-10-17 release). Never strip or add it.
- **Required group**: **`DeepSeek Singapore Data Center`** (open to all users to add in console → API Keys). A key with only `DeepSeek China Data Center` / generic DeepSeek group gets **`404 model_not_found`**. Group's own rate applies on top of official list price — check console pricing.
- **Endpoints**: `POST /v1/chat/completions` and `POST /v1/responses` (base URL `https://api.hop-base.com/v1`) and `POST /v1/messages` (Anthropic Messages, base URL `https://api.hop-base.com` **no `/v1`**).
- **Specs**: 1M context window, up to `393,216` max output tokens, streaming, tool calling, thinking (`reasoning_content`), automatic prefix caching.
- **Official list price & peak/off-peak (UTC+8 Beijing time)** — listed rates are **peak** rates:
  - **Peak**: Monday–Friday `09:00–12:00` and `14:00–18:00` UTC+8 → input `$0.2941` (`0.294117...`), cached input `$0.005882`, output `$1.176` per 1M tokens (CNY list ¥2 / ¥0.04 / ¥8 at FX `6.8`).
  - **Off-peak (50%)**: all other weekday hours **and all weekend hours** → ~`$0.1471` input / ~`$0.002941` cached / ~`$0.5882` output per 1M tokens, determined by request completion timestamp.
  - Applies to `deepseek-v4.1-flash-1017-sg`, `deepseek-v4.1-flash-1214`, `deepseek-v4.1-flash-1017`, and `deepseek-v4.1-flash`. (`deepseek-v4-pro*` and `deepseek-v4-flash*` are flat all-day rates and do not follow off-peak; `deepseek-v4-flash` legacy alias is retired.)

```bash
# Non-streaming so body usage.cost_usd and X-HopBase-Cost-USD header are returned; -D - prints response headers.
curl -sS -D - https://api.hop-base.com/v1/chat/completions \
  -H "Authorization: Bearer $HOPBASE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4.1-flash-1017-sg","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":32,"stream":false}'
```

Using `deepseek-v4.1-flash-1017-sg` inside **Claude Code** (Anthropic Messages): set `ANTHROPIC_BASE_URL="https://api.hop-base.com"` (no `/v1`), `ANTHROPIC_AUTH_TOKEN` to a key that includes **DeepSeek Singapore Data Center**, `ANTHROPIC_MODEL="deepseek-v4.1-flash-1017-sg"` (and map `ANTHROPIC_DEFAULT_HAIKU_MODEL` to a model ID in the same key scope), plus `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1000000` so Claude Code does not compact at its default 200K assumption for unknown IDs. `cache_control` breakpoints are stripped on DeepSeek Messages routing (automatic prefix caching still works).

---

## Step 3: Automated Troubleshooting Checklist

Always branch on **HTTP status + machine error code** (`error.code` on OpenAI-compatible routes; `error.type` on Anthropic `/v1/messages`), never on localized `error.message` text.

| Symptom / Status | Root Cause | Action |
| --- | --- | --- |
| **`401` `missing_api_key` / `invalid_api_key`** | Env var unset, whitespace/quotes in key, wrong header, key revoked, or `~/.claude/settings.json` overriding shell `ANTHROPIC_AUTH_TOKEN`. | Run `python3 scripts/verify_hopbase_env.py` ($0 read-only). Confirm key starts with `sk-` and check `~/.claude/settings.json` `env` block for stale overrides. |
| **`402` `insufficient_quota`** | Account balance depleted **or** per-key spend cap reached. | Check both account balance and per-key quota in the console at `https://api.hop-base.com/login` and via `GET /v1/usage`; stop retrying until the quota or billing limit is resolved. |
| **`404` on `/v1/v1/messages`** | **`/v1` suffix trap on Claude Code / Anthropic:** `ANTHROPIC_BASE_URL` set to `https://api.hop-base.com/v1`. | Set `ANTHROPIC_BASE_URL=https://api.hop-base.com` (root URL). Works directly from HK/SG without VPN. |
| **`404` on `/v1/api/v1/services/...`** | Base URL with `/v1` used for DashScope-native Wan 3.0 / HappyHorse paths. | Use base URL `https://api.hop-base.com` (no `/v1`) with `/api/v1/services/aigc/video-generation/video-synthesis`. |
| **`404` `model_not_found`** | Model ID not in groups attached to this key, suffix stripped (`deepseek-v4.1-flash-1017` instead of `-1017-sg`), or protocol/group mismatch (Codex-only key calling `gpt-image-*`; DeepSeek China-only key calling `-sg`; Claude key calling `/v1/responses`; guessing `Seedance 2.6` or `Veo`). | Re-run **$0** `GET /v1/models` and pick an exact returned ID; add required group in console (`DeepSeek Singapore Data Center`, `GPT Image (all models)`, etc.); match endpoint to protocol. Never invent `seedance-2-6` or `veo-*` IDs. |
| **`400` on `kling-v4-5-preview` video submit** | Sent `720p` (unsupported — only `480p`/`1080p`), unsupported `shots`/`extra`/`size`/`n` field, or duration outside `3–45s`. | Use `resolution` `480p` or `1080p`, `duration` `3–45` (or omit for default `5`), and only documented Kling fields (`model`, `prompt`, `duration`, `resolution`, `aspect_ratio`, `audio`, `images` first/last frame). `400` before task creation is unbilled. |
| **`400` on `gpt-image-2.6-*` `size`** | Passed `"1K"`/`"2K"`/`"4K"` shorthand or non-multiple-of-16 dimensions. | Pass `"auto"` or `WIDTHxHEIGHT` (sides multiple of 16, ≤ `3840`, ratio ≤ `3:1`, `655360–8294400` px). Invalid size returns `400` unbilled. Omit `response_format` (`b64_json` only); never combine `markup` with `mask` on edits. |
| **`400` on Nano Banana 3 image request** | Sent `mask`, `background: "transparent"`, `stream: true`, over-cap `n` (`4K` > 2), or Gemini `generateContent` body. | Use OpenAI Images fields on `/v1/images/generations`, `size` `1K`/`2K`/`4K` (within model tiers), tier-capped `n`, describe edits in prompt instead of `mask`. For `Enterprise` group edits pass `image`/`images` on generations (`/v1/images/edits` is `404` there). |
| **`404` when polling image task** | Put task ID in URL path (`/v1/images/tasks/{id}`) instead of query parameter. | Poll `GET /v1/images/tasks?task_id=<task_id>` (Kling/Midjourney images use `/v1/video/tasks/{task_id}` instead). |
| **Missing `usage.cost_usd` / `cost_usd` not matching estimate** | Task still running (`usage.cost_usd` only appears at terminal state); or response was **streaming SSE** (never carries `usage.cost_usd` or `X-HopBase-Cost-USD`); or group discount/multiplier differs from list rate. | Keep polling existing `task_id` (do not resubmit!). For streaming or group rates, export Console → Usage CSV (up to 50,000 rows / 400 days) and recompute `official cost × discount ÷ exchange rate = charged amount`. Unbilled failed tasks report `0`; failed-after-settlement image tasks show the settled charge. |
| **`429` / `529` (`user_concurrency_limit`, `apikey_concurrency_limit`, upstream overload)** | Concurrency cap or upstream pressure. HopBase runs **pre-TTFT failover** across pooled redundant capacity and replays original error code if retries exhaust; requests failing before output are **not billed**. | Bounded exponential backoff with jitter (`1s, 2s, 4s, 8s`, max 3–4 retries) on idempotent calls; inspect per-key concurrency limits; reuse persisted `task_id` for async polls. |

---

## Official References & Disclosure

- Machine-readable documentation: https://hop-base.com/llms.txt (`Last updated: 2026-12-17`, re-checked `2026-12-25`) · https://hop-base.com/en/llms-full.txt (checked `2026-12-25`)
- Official documentation: https://hop-base.com/en/docs · Claude Code setup: https://hop-base.com/en/docs/tools/claude-code · Error codes: https://hop-base.com/en/docs/reference/errors · Rate limits: https://hop-base.com/en/docs/reference/limits
- Console sign-in (standard URL, no referral parameters): https://api.hop-base.com/login
- Execution and data boundary: [SECURITY.md](SECURITY.md)

**Affiliation disclosure:** The author of this skill is a community ecosystem partner of HopBase (a commercial enterprise AI gateway). This skill contains only documentation, source, and standard console links, with neutral technical guidance derived from HopBase's official docs and public API responses.
