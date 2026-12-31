---
name: spork-run
description: "Connect your AI agent to Spork MCP (https://mcp.spork.run/mcp or zero-auth /try sandbox) or integrate Spork's 8 web & media APIs (background removal, image transform, HTML/URL to PDF, website screenshots, webpage/document Markdown, structured JSON extraction, zero-retention Whisper transcription, and FLUX.2 image generation) via official SDKs, CLI, REST, or webhooks."
maintainer: Spork
---

# Spork API Integration Guide & Gotchas

Spork gives you 8 web and media utility tools sharing one credit wallet (**1 credit = 1 standard call = $0.005**). Start with 1,000 free trial credits across all 8 tools (no card), or try immediately without an account (10 free credits/week). Failures and anti-bot challenges are automatically refunded.

Keep the user's original request throughout. Do not ask them to restate a goal they have already given.

- **Canonical Agent Skill:** `https://spork.run/SKILL.md`
- **Hosted MCP (OAuth 2.1 / API Key):** `https://mcp.spork.run/mcp`
- **Zero-Auth MCP Sandbox (10 free credits/week):** `https://mcp.spork.run/try`
- **REST Base URL:** `https://api.spork.run`
- **OpenAPI 3.1 Spec:** `https://api.spork.run/openapi.json`

## 0. Connect Your Agent (4 Steps)

### Step 1: Use what's already connected
If Spork MCP tools (`screenshot_website`, `url_to_markdown`, `url_to_json`, `html_to_pdf`, `remove_background`, `image_transform`, `transcribe_audio`, `generate_image`, `get_balance`, `estimate_cost`) are already available in this session, skip setup and go straight to Step 4.

### Step 2: Connect one way
Pick the first route that fits this environment and request. Once one works, stop trying the others.

**Option A — Zero-account instant try (10 free credits/week, no sign-in or API key):**
Add the zero-auth remote MCP server `https://mcp.spork.run/try` (Streamable HTTP) or call `POST https://api.spork.run/v1/try/*` directly (covers 7 tools: screenshots, Markdown, PDF, background removal, image transforms, Whisper audio up to 2 MB, and FLUX.2 `klein-4b`).

**Option B — Hosted chat assistants (Claude, ChatGPT, Perplexity, Grok, etc.):**
Ask the user to add a remote MCP connector pointing to `https://mcp.spork.run/mcp`, sign in via OAuth 2.1 (1,000 free trial credits, per-call and daily credit caps), and wait until Spork's tools appear in this session. Full per-agent guides: `https://spork.run/agents`.

**Option C — Local coding & autonomous agents (Streamable HTTP MCP):**
Add `https://mcp.spork.run/mcp` (full account via OAuth 2.1 or scoped `spork_live_*` Bearer key) or `https://mcp.spork.run/try` (no-account sandbox). Nothing installs locally.

| Client | Add Spork MCP |
| :--- | :--- |
| Claude Code | `claude mcp add --transport http spork https://mcp.spork.run/mcp` (add `--scope user` for all projects) |
| Codex | `codex mcp add spork --url https://mcp.spork.run/mcp` |
| Antigravity | Add `"spork": { "url": "https://mcp.spork.run/mcp" }` under `mcpServers` in `~/.gemini/config/mcp_config.json` (or run `agy mcp add --type http spork https://mcp.spork.run/mcp`) |
| Cursor | Add `"spork": { "url": "https://mcp.spork.run/mcp" }` under `mcpServers` in `~/.cursor/mcp.json` (or `.cursor/mcp.json`) |
| VS Code | Run **MCP: Add Server** -> choose **HTTP** -> enter `https://mcp.spork.run/mcp` with server ID `spork` |
| Windsurf | Add `"spork": { "serverUrl": "https://mcp.spork.run/mcp" }` in `~/.codeium/windsurf/mcp_config.json` |
| OpenClaw | `openclaw mcp add spork --url https://mcp.spork.run/mcp --transport streamable-http` (`--transport streamable-http` is required) |
| Hermes | `hermes mcp add spork --url https://mcp.spork.run/mcp` |

Universal `mcpServers` JSON entry (merge beside existing servers; do not replace the file):
```json
{
  "mcpServers": {
    "spork": {
      "type": "http",
      "url": "https://mcp.spork.run/mcp"
    }
  }
}
```

**Option D — Writing application code or scripting local files on disk:**
Run `npx -y @spork-run/cli login` (RFC 8628 browser login, no manual key copy) or install one of the 6 zero-dependency SDKs in Section 2 below.

Do not retry in a loop or work around sign-in/permission prompts. If connection fails, report the exact error and give one concrete next step.

### Step 3: Confirm it's ready
Added is not ready. Many clients load newly added MCP servers only on a reload or new session.
- If Spork's tools are not visible yet, tell the user to reload or start a new session and give them a short resume prompt that preserves their original goal (without tokens or secrets), then stop.
- Never burn credits just to test the connection: call `get_balance` (0 credits) or `estimate_cost` (0 credits) to verify readiness.

### Step 4: Continue the user's request
Carry out the user's original request using Spork's tools under the account's spend caps. For batch jobs, call `estimate_cost` first. Report actual outputs, download URLs, and any partial or blocked results; never invent URLs or completed actions.

## 1. Credit Rates, Packs & Monthly Plans

| Tool | Endpoint | Credits | Base USD | Notes |
| :--- | :--- | :---: | :---: | :--- |
| Background removal (BiRefNet) | `POST /v1/bg-remove` | 1 | $0.005 | Supports `bg_color`, `bg_image_url`, `crop`, `crop_margin`, PNG/WebP/JPEG, multipart & JSON |
| Image transform & upscale | `POST /v1/image` | 1 | $0.005 | Resize, crop, rotate, AVIF/WebP/PNG/JPEG, `upscale: true` (ESRGAN), and watermarks |
| HTML / URL to PDF | `POST /v1/pdf` | 1 | $0.005 | Pass `url` OR `html`; headers/footers, margins, custom size, cookies, headers, CSS injection |
| Website screenshot | `POST /v1/screenshot` | 1 | $0.005 | `viewport_preset: "desktop"|"mobile"|"og"`, `full_page`, CSS `selector`, `clip`, `hide_selectors`, `block_banners`, `block_ads`, `store: false` |
| Webpage / Document to Markdown | `POST /v1/markdown` | 1 | $0.005 | Full JS rendering via headless Chromium (`only_main_content`, `hide_selectors`), plus direct PDF/DOCX/XLSX/XLS/ODS/ODT/CSV document URLs |
| Structured JSON extraction | `POST /v1/extract` | 5 | $0.025 | JS-rendered webpage extraction into your JSON Schema + optional `instructions` |
| Whisper transcription | `POST /v1/transcribe` | 1/min | $0.30/hr | Zero retention, `timestamps: "segment"|"word"`, `response_format: "srt"|"vtt"`, `prompt` hints, <=12 MB |
| FLUX.2 `klein-4b` | `POST /v1/image-generate` | 2 | $0.010 | Fast 4-step generation (+1 cr/ref image; available in `/v1/try/image-generate`) |
| FLUX.2 `klein-9b` (HD) | `POST /v1/image-generate` | 10 | $0.050 | Sharp HD generation (+2 cr/ref image) |
| FLUX.2 `dev` (Pro) | `POST /v1/image-generate` | 20 | $0.100 | Tunable 4-50 steps (+10 cr/ref image) |

**Prepaid Packs** (valid 365 days; every top-up extends the full balance +365 days):

| Pack | Price | Credits | Per Credit | Discount | Concurrency & RPM |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **2K Pack** (`2k`) | $10 | 2,000 | $0.0050 | Base | 16 (8 browser) · 300 RPM |
| **11K Pack** (`11k`) | $50 | 11,000 | $0.0045 | 9% off | 16 (8 browser) · 300 RPM |
| **25K Pack** (`25k`) | $100 | 25,000 | $0.0040 | 20% off | 25 (12 browser) · 600 RPM |
| **150K Pack** (`150k`) | $500 | 150,000 | $0.0033 | 33% off | 40 (16 browser) · 1,000 RPM |

**Monthly subscriptions** (credits are added every paid month and roll over like any other credits; an account can hold more than one and buy packs on top; cancel any time in the billing portal):

| Plan | Per month | Credits a month | Per Credit | Concurrency & RPM |
| :--- | :---: | :---: | :---: | :--- |
| **Starter** (`starter`) | $9 | 2,000 | $0.0045 | 16 (8 browser) · 300 RPM |
| **Builder** (`builder`) | $45 | 11,000 | $0.0041 | 16 (8 browser) · 300 RPM |
| **Growth** (`growth`) | $90 | 25,000 | $0.0036 | 25 (12 browser) · 600 RPM |
| **Scale** (`scale`) | $449 | 150,000 | $0.0030 | 40 (16 browser) · 1,000 RPM |

- **No account:** 10 free credits/week via `https://mcp.spork.run/try` or `POST https://api.spork.run/v1/try/*` (7 tools: `bg_remove`, `image_transform`, `html_to_pdf`, `screenshot` viewport, `url_to_markdown`, `transcribe`, and `image_generate` `klein-4b` at 2 cr). Sandbox limits are stricter than authenticated calls: **2 MB audio** (inline JSON only), **5 MB images**, **256 KB HTML**, **`klein-4b` up to 1024x1024**, 15-min URLs, 20s timeout (30s for FLUX.2). Cloud/datacenter IPs share a separate daily pool.
- **Free trial account:** 1,000 free credits (30-day expiry, no card; all 8 tools with full 12 MB audio / 20 MB image / 2 MB HTML limits, FLUX.2 `klein-4b`/`klein-9b`/`dev`, reference images, and `/v1/extract`).

## 2. Official SDKs, CLI & Quickstart Snippets

All 7 official SDKs share the same design: typed OpenAPI-synced models/constants, `SPORK_API_KEY` env fallback (or explicit `apiKey` / `api_key` for Cloudflare Workers / edge runtimes), safe `429`/`502`/`503`/`504` retries on `GET` or idempotent calls, `SporkApiError` properties (`isRetryable`, `isRateLimited`, `isInsufficientCredits`, `retryAfterSeconds`, `status`, `code`, `requestId` in TS; snake_case in Python/Rust), binary helpers (`*Binary` returning `BinaryResult` with `.bytes` in TS or `.data` in Python), multipart file upload helpers (`removeBackgroundFile*`, `imageTransformFile*`, `transcribeFile*`), raw SRT/VTT captions (`transcribeRaw` / `transcribeFileRaw` returning `RawTextResult` with `.text`), constant-time `verifyWebhookSignature` / `constructWebhookEvent`, and zero third-party runtime dependencies (pure-Rust `rustls-ring` in Rust). Request payload fields are `snake_case` matching OpenAPI; TypeScript SDK client/call options are `camelCase`.

| Language | Package | Install | Markdown Spec |
| :--- | :--- | :--- | :--- |
| TypeScript / JS | `@spork-run/sdk` | `npm install @spork-run/sdk` | `https://spork.run/sdk/typescript.md` |
| Python (sync + async) | `spork-run` | `pip install spork-run` | `https://spork.run/sdk/python.md` |
| Go | `github.com/spork-run/spork-go` | `go get github.com/spork-run/spork-go` | `https://spork.run/sdk/go.md` |
| PHP | `spork-run/spork-php` | `composer require spork-run/spork-php` | `https://spork.run/sdk/php.md` |
| Ruby | `spork-run` | `gem install spork-run` | `https://spork.run/sdk/ruby.md` |
| Rust | `spork-run` | `cargo add spork-run` | `https://spork.run/sdk/rust.md` |
| .NET (C#) | `Spork.Run` | `dotnet add package Spork.Run` | `https://spork.run/sdk/dotnet.md` |
| CLI | `@spork-run/cli` | `npm install -g @spork-run/cli` | `https://spork.run/sdk/cli.md` |

### Try Without an Account (10 Free Credits)
```bash
curl -X POST https://api.spork.run/v1/try/markdown \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","only_main_content":true}'
```

### TypeScript / Node / Cloudflare Workers (`@spork-run/sdk`)
```ts
import { SporkApiError, SporkClient } from '@spork-run/sdk';

// Reads SPORK_API_KEY from env on Node/Bun/Deno; pass apiKey explicitly in Cloudflare Workers
const spork = new SporkClient({ apiKey: process.env.SPORK_API_KEY, autoIdempotencyKey: true });

// 1. Estimate a multi-tool workload (0 credits) -> { credits, usd, items, recommended_pack }
const quote = await spork.estimateCost({
  items: [
    { tool: 'bg_remove', quantity: 500 },
    { tool: 'url_to_json', quantity: 100 },
  ],
});
console.log(quote.credits, quote.usd);

// 2. Zero-storage binary screenshot (store: false -> nothing written to storage)
try {
  const shot = await spork.screenshotBinary(
    { url: 'https://stripe.com', viewport_preset: 'desktop', block_banners: true, store: false },
    { idempotencyKey: 'stripe-desktop-v1' }
  );
  // shot.bytes is a Uint8Array; shot.contentType is "image/png"
  console.log(shot.bytes.byteLength, shot.creditsCharged);
} catch (err) {
  if (err instanceof SporkApiError) {
    if (err.isInsufficientCredits) { /* HTTP 402: top up credits */ }
    if (err.isRetryable) { /* requeue after err.retryAfterSeconds */ }
  }
}
```

### Python Sync & Async (`spork-run`)
```python
from pathlib import Path
from spork_run import AsyncSporkClient, SporkApiError, SporkClient

# Sync: local file upload -> raw SRT captions (RawTextResult.text)
with SporkClient(auto_idempotency_key=True) as spork:
    srt = spork.transcribe_file_raw(Path("clip.mp3"), response_format="srt")
    print(srt.text)

# Async (FastAPI / LangGraph): zero-storage cutout -> BinaryResult.data (bytes)
async with AsyncSporkClient(auto_idempotency_key=True) as spork:
    try:
        cutout = await spork.remove_background_file_binary(
            Path("product.jpg"), crop=True, store=False
        )
        png_bytes = cutout.data
    except SporkApiError as err:
        if err.is_insufficient_credits:  # HTTP 402
            pass
        elif err.is_retryable:  # HTTP 429 / 5xx; wait err.retry_after_seconds
            pass
```

### CLI (`@spork-run/cli`)
```bash
# Sign in once via browser (RFC 8628 device flow), or set SPORK_API_KEY="spork_live_..."
npx -y @spork-run/cli login
spork screenshot https://example.com -o shot.png --preset desktop
spork bg-remove ./product.jpg -o cutout.png --crop
spork transcribe ./clip.mp3 --format srt -o clip.srt
```

### Migrating from `remove.bg`
Keep your existing `X-Api-Key` header and `image_url` / `image_file_b64` / multipart `image_file` payload (including `bg_color`, `crop`, and `crop_margin`), and send it to `POST https://api.spork.run/v1/bg-remove` with `Accept: image/png` (or `response=binary`) for raw PNG bytes:
```
POST https://api.spork.run/v1/bg-remove
```

### Verifying Signed Job Webhooks (Standard Webhooks)
Pass `webhook_url: "https://your-app.com/webhooks/spork"` (and optional `webhook_format`: `auto`, `spork`, `slack`, `discord`, `telegram`, `teams`, `google_chat`, `mattermost`, `ntfy`) on any authenticated tool call (Spork still returns the synchronous HTTP response and pushes a signed `POST` on completion; event types are `"job.succeeded"` and `"webhook.test"`). Envelope JSON: `{ "id": "dlv_...", "event": "job.succeeded", "timestamp": "...", "data": { "tool": "...", "job_id": "...", "status": "succeeded", "url": "...", "credits_used": 1 } }`. Spork signs `${id}.${ts}.${rawBody}` using Standard Webhooks headers (`webhook-id`, `webhook-timestamp`, `webhook-signature: v1,<base64>`) with your account secret (`whsec_<base64>` from `GET /v1/webhooks/secret`). Every SDK (and any `standardwebhooks` / Svix verifier) supports rotated multi-`v1` headers + a 300s replay window:
```ts
import { constructWebhookEvent } from '@spork-run/sdk';

// Works in Node 20+ and Cloudflare Workers; throws SporkError on invalid signature
const delivery = await constructWebhookEvent(
  rawBody,
  request.headers,
  env.SPORK_WEBHOOK_SECRET
);
console.log(delivery.event, delivery.data);
```
Python equivalent: `from spork_run import construct_webhook_event, verify_webhook_signature`.

## 3. Critical Gotchas & Best Practices

1. **Signed download URLs expire in 24 hours** (15 minutes in `/try` sandbox). For zero storage retention, pass `store: false` together with `response: "binary"` (or SDK `*Binary` methods) so output bytes stream directly back with nothing written to storage. Otherwise fetch the result within 24h of the job, with its signed URL or a fresh link via `GET /v1/jobs/{jobId}` (0 credits).
2. **Always pass `Idempotency-Key` (8-128 chars)** on backend retries. Reusing the same key with the same payload replays the cached result for 0 extra credits (returns `410 result_not_stored` if the original call used `store: false`); reusing it with a *different* payload returns `422 idempotency_key_reuse`.
3. **Closed schemas everywhere (`additionalProperties: false`).** Unknown JSON keys are strictly rejected with `400` so typos (like `preset` instead of `viewport_preset`) never silently bill wrong defaults.
4. **Chaining stays internal.** Pass any Spork signed `url` directly into `bg_remove` / `POST /v1/bg-remove` (`image_url`), `image_transform` / `POST /v1/image` (`image_url`), or `image_generate` / `POST /v1/image-generate` (`reference_image_urls`); Spork fetches it internally with zero extra download hops.
5. **Failures & anti-bot blocks are never billed.** Insufficient credits returns HTTP `402`. If a target webpage throws a Cloudflare/CAPTCHA interstitial (`422`) or an upstream provider errors (`502`), credits are automatically refunded.
6. **Hard input limits (authenticated vs `/try` sandbox):**
   - `bg_remove` & `image_transform`: up to **20 MB** URL/multipart (**15 MB** base64 JSON), **12,000 px** max side, **100 MP** max area (**5 MB** in `/try` sandbox).
   - `html_to_pdf` & `screenshot`: pass `url` OR `html` up to **2 MB** (**256 KB** in `/try` sandbox), never both. Default `block_banners` is `true` on screenshots and `false` on PDFs.
   - `transcribe` (MCP tool `transcribe_audio`): up to **12 MB** authenticated (~12 to 25 min compressed MP3/M4A; split longer files into chunks), or **2 MB** in the `/try` sandbox (inline JSON only, zero storage).
   - `image_generate` (MCP tool `generate_image`): works in `/v1/try/image-generate` (`klein-4b`, <=1024x1024, 2 cr) and across all 3 models on free trial & paid accounts; up to 4 `reference_image_urls` (<=1024x1024 each); `steps` only applies when `model="dev"`.
7. **MCP vs REST separation:** Use `https://mcp.spork.run/mcp` (OAuth 2.1 with per-call/daily spend caps) for interactive agent tasks; use REST API keys (`spork_live_*`) with webhooks & `Idempotency-Key` for high-volume backend pipelines.
8. **Rate limits & concurrency:** Paid accounts scale from 16 concurrent (8 browser, 300 RPM) up to 40 concurrent (16 browser, 1,000 RPM) on 150K/Scale. Check live limits via `GET /v1/balance` (`limits` field), bound client worker pools to your tier, honor `Retry-After` with jitter on `429`, and pass `Idempotency-Key`. Full guide: `https://spork.run/docs/rate-limits-and-concurrency.md`.
