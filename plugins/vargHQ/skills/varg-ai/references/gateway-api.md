# varg API Reference (v2)

The varg API at `api.varg.ai/v2` is a unified REST API for generating images, videos, speech, music, and full rendered videos with a single API key. Use this for one-off asset generation without building a full TSX template, or `POST /v2/render` for cloud rendering.

## Authentication

```
Authorization: Bearer varg_xxx
```

Get your API key at https://varg.ai/dashboard/api, or sign in through the browser with `npx -y @vargai/mcp login` and send the token `VARG_API_KEY= npx -y @vargai/mcp token` prints (it lasts about an hour; run it again for a fresh one, with `VARG_API_KEY=` empty as shown, or a set value is printed back unchanged). Only `GET /v2/pricing` is public.

## Base URL

```
https://api.varg.ai/v2
```

---

## Core concepts

| Concept | Example | What it is |
|---------|---------|------------|
| **Tool** | `image`, `video`, `speech` | A capability with its own endpoint (`POST /v2/image`) |
| **Model** | `seedance_2_5`, `nano_banana_3` | The `model` field. One model can be served by multiple providers |
| **Provider** | `fal`, `elevenlabs` | Who runs the generation. varg picks automatically, or pin with `fal:flux_schnell` |

Model ids use underscores (`seedance_2_5`, `nano_banana_3`). Dashed spellings (`seedance-2-5`) are accepted and normalized. Full list: `https://varg.ai/models/llms.txt`.

---

## Recipes

Complete scripts for plain Node.js 18+ or Bun (no SDK, no install, no local ffmpeg), tested against this API's contract. Each imports `varg.mjs` from the same folder; fetch both and run `node <file>`.

| Task | Script (under `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/`) |
|---|---|
| The helper: create with an `Idempotency-Key`, wait, errors | `varg.mjs` |
| Generate an image | `01-generate-image.mjs` |
| Generate a video and get its URL | `02-generate-video.mjs` |
| Generate a video and trim it | `03-generate-and-trim-video.mjs` |
| Generate a video and add music | `04-generate-video-with-music.mjs` |
| Estimate costs before generating | `05-estimate-cost.mjs` |
| Recover from a failed job | `06-recover-from-failure.mjs` |

With curl, and the rules in one page: `https://docs.varg.ai/api/recipes`.

---

## Generation endpoints

All return `202 Accepted` with a job. Send an `Idempotency-Key` header with each one, then wait with `GET /v2/jobs/{id}?wait=30` until the status is final ([Wait for the result](#wait-for-the-result)).

### Generate Image

```bash
POST /v2/image
```

```json
{
  "model": "nano_banana_3",
  "prompt": "a sunset over mountains, cinematic, golden hour",
  "aspect_ratio": "16:9"
}
```

Image editing: send a source image in `files` with `nano_banana_3` (the default) or `gpt_image_2_6` (both edit when `files` are present). Upscaling: `clarity_upscaler`, `aura_sr`, `topaz`.

### Generate Video

```bash
POST /v2/video
```

```json
{
  "model": "seedance_2_5",
  "prompt": "a bird soaring over mountains, aerial shot",
  "duration": 5,
  "aspect_ratio": "16:9"
}
```

Image-to-video (start frame in `files` — varg routes to the model's i2v variant automatically):
```json
{
  "model": "seedance_2_5",
  "prompt": "person starts walking forward",
  "files": [{ "url": "https://s3.varg.ai/files/acc_x/character.png" }],
  "duration": 5
}
```

Lipsync (image or video + audio in `files`): `veed_fabric_1_0`, `minimax_h3_max_lipsync`, `sync_v3`, `omnihuman_v2`. Video upscale: `topaz_video`, `seedvr_video`.

### Generate Speech

```bash
POST /v2/speech
```

```json
{
  "model": "eleven_v4",
  "text": "Welcome to our product showcase.",
  "voice": "rachel"
}
```

### Generate Music

```bash
POST /v2/music
```

```json
{
  "model": "mureka_9_5",
  "prompt": "upbeat electronic, rising energy",
  "duration": 15
}
```

### Transcribe Audio

```bash
POST /v2/transcription
```

```json
{
  "model": "whisper",
  "audio_url": "https://example.com/audio.mp3"
}
```

### FFmpeg operations

One endpoint, operation selected by `model`:

```bash
POST /v2/ffmpeg
```

| Model | Operation | Key fields |
|-------|-----------|------------|
| `trim` | Trim | `url`, `start`, `end` or `duration`, `precise` |
| `resize` | Resize | `url`, `width`/`height`, `fit` (cover/contain/stretch) |
| `slice` | Slice into segments | `video_url`, `every`/`at`/`count`/`ranges`, `thumbnails` |
| `ffmpeg` | Generic command | `command` with `{{in_1}}`/`{{out_1}}`, `input_files`, `output_files` |

The model ids are exactly `ffmpeg`, `trim`, `resize` and `slice`. Inputs are public http(s) URLs, normally the `output.outputs[0].url` of an earlier job: nothing is downloaded and no local ffmpeg runs.

Trim a video to its first 3 seconds:

```json
{
  "model": "trim",
  "url": "VIDEO_URL",
  "start": 0,
  "end": 3
}
```

`duration` works in place of `end`; `"precise": true` re-encodes for a frame-exact cut. Keep `start` and `end` inside the clip's length.

Put a music track on a video (picture from the first input, sound from the second, cut at the end of the video):

```json
{
  "model": "ffmpeg",
  "command": "-i {{in_1}} -i {{in_2}} -map 0:v -map 1:a -c:v copy -c:a aac -shortest {{out_1}}",
  "input_files": { "in_1": "VIDEO_URL", "in_2": "MUSIC_URL" },
  "output_files": { "out_1": "with_music.mp4" }
}
```

Every `{{placeholder}}` in `command` needs a key of the same name in `input_files` or `output_files`.

Each ffmpeg run costs 5 credits ($0.05). To probe media metadata (dimensions, duration) synchronously without a job, use `POST /v2/files/probe` with `{"url": "..."}`.

### Render (cloud video composition)

```bash
POST /v2/render
```

```json
{
  "code": "<TSX code string with export default>",
  "mode": "strict",
  "output": "video",
  "verbose": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `code` | `string` | Yes | TSX code with `export default` returning a `<Render>` element |
| `mode` | `"strict" \| "preview"` | No | `"preview"` uses placeholders for failed generations |
| `output` | `"video" \| "frames"` | No | `"frames"` skips stitching for image-only renders |
| `verbose` | `boolean` | No | Detailed logging (default: false) |

Render is a regular job — poll `GET /v2/jobs/{id}`, final video at `output.outputs[0].url`. Billing: flat ~5 credit stitching fee + each AI sub-generation billed as its own job. See [cloud-render.md](cloud-render.md) for the full workflow and TSX format.

### Upload File

```bash
POST /v2/files
Content-Type: image/jpeg        # the file's media type
X-Filename: photo.jpg           # optional
X-Content-Hash: sha256:<hex>    # optional, enables dedup
```

Raw binary body. **Max 200MB.** Returns `{"file_id": "file_xxx", "url": "https://s3.varg.ai/...", ...}`.

Import by URL instead of uploading bytes:

```bash
POST /v2/files/import
{"url": "https://example.com/photo.jpg"}
```

Dedup pre-check before uploading: `GET /v2/files/check?hash=sha256:<hex>`.

---

## Job Lifecycle

```
queued → submitting → running → completed | failed | cancelled
```

All generation endpoints return `202 Accepted` with a job:

```json
{
  "id": "job_a1b2c3d4e5f6",
  "status": "queued",
  "tool": "video",
  "input": { "model": "seedance_2_5", "prompt": "..." },
  "estimated_cost_cents": 221,
  "pricing": { "estimated": 221, "billing": "metered" },
  "urls": {
    "self": "https://api.varg.ai/v2/jobs/job_a1b2c3d4e5f6",
    "status": "https://api.varg.ai/v2/jobs/job_a1b2c3d4e5f6/status",
    "cancel": "https://api.varg.ai/v2/jobs/job_a1b2c3d4e5f6/cancel",
    "retry": "https://api.varg.ai/v2/jobs/job_a1b2c3d4e5f6/retry"
  }
}
```

### Wait for the result

```bash
GET /v2/jobs/{id}?wait=30
```

With `wait` (1 to 50 seconds) the request is held until the job is final or the time is up, then answers with the job as usual. Call it in a loop until `status` is `completed`, `failed` or `cancelled`:

```bash
DEADLINE=$((SECONDS + 900))
while [ "$SECONDS" -lt "$DEADLINE" ]; do
  JOB=$(curl -s "https://api.varg.ai/v2/jobs/$JOB_ID?wait=30" -H "Authorization: Bearer $VARG_API_KEY")
  case "$(echo "$JOB" | jq -r '.status')" in completed|failed|cancelled) break ;; esac
  sleep 3
done
```

- The `sleep 3` covers an API version that ignores `wait` and answers at once: without a pause the loop would send hundreds of requests.
- A read that fails (network error, `429`, `5xx`) is not a failed job: read again. Only `401`, `403` and `404` mean the key or the job id is wrong.
- **Never create the job again because a read failed or the loop ran out.** The job is still running and will be charged when it completes. Keep its id and read it later. A clip on `seedance_2_5` takes 3 to 6 minutes.
- `awaiting_confirmation` is a paused multi-step job: it waits for `POST /v2/jobs/{id}/confirm`.

When `status: "completed"`, the result is in `output.outputs[]`:

```json
{
  "id": "job_a1b2c3d4e5f6",
  "status": "completed",
  "output": {
    "version": "v1",
    "outputs": [
      {
        "url": "https://s3.varg.ai/files/acc_x/file_abc.mp4",
        "file_id": "file_abc123",
        "media_type": "video/mp4",
        "thumbnail_url": "https://s3.varg.ai/thumbs/file_abc123.jpg"
      }
    ]
  },
  "actual_cost_cents": 221
}
```

A lighter read (includes `progress` 0..1 and `progress_message`; takes `?wait=` too):

```bash
GET /v2/jobs/{id}/status
```

There is **no SSE stream** — wait with `?wait=`, or use webhooks.

### Webhooks (instead of waiting)

Add `options.webhook_url` to any generation request. When the job reaches a terminal status, varg POSTs the job snapshot to your URL, signed with `X-Varg-Signature: v1=<hmac-sha256>`, with 8 retries.

```json
{
  "model": "seedance_2_5",
  "prompt": "...",
  "options": { "webhook_url": "https://example.com/varg-hook" }
}
```

### Job actions

```bash
POST /v2/jobs/{id}/cancel    # abort a running job (409 if terminal)
POST /v2/jobs/{id}/retry     # re-run a failed or cancelled job under the same id (never a completed one)
POST /v2/jobs/{id}/refresh   # force re-poll of the provider
GET  /v2/jobs/{id}/price     # pricing breakdown (estimated/actual/billed_units)
GET  /v2/jobs                # list your jobs
```

### When a job fails

A failed job was not charged (`actual_cost_cents` is 0). Its `attempts[]` say why, one entry per provider route tried: `{ "n": 1, "status": "failed", "reason": "…", "reason_code": "provider_error" }`.

| `reason_code` | What to do |
|---|---|
| `provider_error`, `timeout`, `rate_limit`, `quota`, `model_unavailable`, `expired` | `POST /v2/jobs/{id}/retry`, once or twice. Same job id, no new create |
| `content_policy`, `content_privacy`, `prompt_too_long` | The same request fails again. Change the prompt or the inputs and create a new job with a new `Idempotency-Key` |

### Idempotency

Pass `Idempotency-Key: <a unique string per request>` on every job-creating POST. The same key returns the existing job (`200`) instead of creating and charging a new one (`202`). Without it, two identical requests sent while the first is still running start two paid jobs. When a create gets no answer (dropped connection, timeout, `5xx`), send it again with the same key.

---

## Tools discovery (for agents)

Discover the API surface at runtime without docs:

```bash
GET  /v2/tools                          # list all tools
GET  /v2/tools/{tool_key}               # input JSON Schema + output shape + worked example
GET  /v2/tools/{tool_key}?model=X       # explicit per-provider options for model X
POST /v2/tools/{tool_key}/call          # generic call (same as POST /v2/{tool_key})
```

---

## Cache Behavior

Identical requests (same model + prompt + parameters) return a completed job instantly with `actual_cost_cents: 0` and `pricing.cached: true`. **Cache hits are free.**

---

## Pricing & Billing

The `*_cost_cents` fields count credits (1 = 1 credit). Flow: **reserve** estimated cost at creation (402 if insufficient) → **commit** on completion → **release** on failure.

```bash
GET  /v2/pricing              # public model catalog with prices (no auth)
POST /v2/estimate             # price a request WITHOUT creating a job (same body as generation)
GET  /v2/billing/balance      # balance breakdown
GET  /v2/billing/usage        # usage records (?from=&to=)
GET  /v2/billing/transactions # ledger (spend/topup history)
```

A whole plan in one call: `{"items": [{"tool": "video", "model": "wan_3", "params": {"prompt": "...", "duration": 5}}, {"tool": "ffmpeg", "model": "trim", "params": {"url": "https://example.com/video.mp4", "start": 0, "end": 3}}]}` answers `{"items": [{"capability", "model", "credits", "usd"}], "total_credits", "total_usd"}`. An item with `"valid": false` could not be priced; it is not free.

Balance response:

```json
{
  "available": 8200,
  "reserved": 300,
  "total_balance": 8500,
  "subscription_balance": 5000,
  "rollover_balance": 2000,
  "onetime_balance": 1500
}
```

`available` = total − reserved (what you can spend right now).

---

## BYOK

**BYOK via the API is not available in v2.** The v1 `X-Provider-Key-*` headers were not ported. All API requests bill varg credits. For local rendering with your own provider keys (env `FAL_KEY`, etc.), see [byok.md](byok.md).

---

## TypeScript Client

For programmatic access from TypeScript:

```typescript
import { createVarg } from "vargai/ai"

const varg = createVarg({ apiKey: process.env.VARG_API_KEY! })

// Use as Vercel AI SDK provider
import { generateImage } from "ai"

const result = await generateImage({
  model: varg.imageModel("nano_banana_3"),
  prompt: "a sunset over mountains"
})
```

The `vargai/ai` package implements the Vercel AI SDK `ProviderV3` interface, exposing:
- `varg.imageModel(id)` -- returns `ImageModelV3`
- `varg.videoModel(id)` -- returns `VideoModelV3`
- `varg.speechModel(id)` -- returns `SpeechModelV3`
- `varg.musicModel(id)` -- returns `MusicModelV3`

---

## Error Responses

All errors use one envelope:

```json
{
  "error": {
    "code": "insufficient_balance",
    "message": "Insufficient balance to run this job"
  }
}
```

| Status | Code | Meaning |
|--------|------|---------|
| 400 | `invalid_request`, `invalid_json` | Malformed body |
| 401 | `unauthorized` | Invalid or missing API key |
| 402 | `insufficient_balance` | Balance too low to reserve estimated cost; nothing charged. `details.top_up_url` is the link where the user adds the shortfall; `details.alternatives` lists up to three lower-cost models that fit this request (image, video, music) |
| 404 | `model_not_found`, `tool_not_found`, `job_not_found`, `file_not_found` | Unknown resource |
| 409 | — | Job already terminal (cancel/refresh) |
| 413 | `file_too_large` | Upload over 200MB |
| 422 | `invalid_request` | Body failed schema validation |
| 429 | `rate_limited` | Too many requests — honor `Retry-After` |
| 503 | `no_pricing`, `model_unavailable` | Model temporarily has no active pricing or no route that takes requests — honor `Retry-After`, or use another model |

Rate limiting is a sliding window per API key; responses carry `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.

---

## Migrating from v1

| v1 | v2 |
|----|----|
| `api.varg.ai/v1` | `api.varg.ai/v2` |
| `job_id` field | `id` field |
| `output.url` (single) | `output.outputs[]` (array, each with `file_id`) |
| `GET /jobs/{id}/stream` (SSE) | Removed — poll or `options.webhook_url` |
| `DELETE /jobs/{id}` | `POST /jobs/{id}/cancel` |
| `GET /balance` | `GET /billing/balance` |
| `GET /usage` | `GET /billing/usage` |
| `POST /ffmpeg/trim` etc. | Single `POST /ffmpeg`, op selected by `model` |
| `POST /ffmpeg/probe` | `POST /files/probe` |
| `GET /voices` | Not ported — pass `voice` by name |
| `render.varg.ai/api/render` | `POST api.varg.ai/v2/render` |
| `X-Provider-Key-*` BYOK headers | Removed |
| Files max 50MB | Max 200MB |
| Flat error shape | `{"error": {"code", "message"}}` envelope |
