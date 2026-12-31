---
name: varg-ai
description: >-
  Generate AI videos, images, voiceovers and music with one varg API key.
  Text- and image-to-video on Seedance 2.6, Kling 4.5, Muse Video 2 and Wan 3;
  images and edits on Nano Banana 3, GPT Image 2.6 and FLUX 3.1; lip sync
  and talking avatars; ElevenLabs v4 voices; Lyria and Mureka music;
  captions and multi-scene renders to MP4. Use when someone asks to make or
  render a video, animate a photo, generate an image, create a UGC ad,
  product video, slideshow or talking head, add voiceover (text to speech),
  music, lip sync or captions, or mentions varg. Cloud mode needs only curl;
  local mode runs on bun + ffmpeg.
license: MIT
metadata:
  author: vargHQ
  version: "2.2.19"
  openclaw:
    requires:
      env:
        - VARG_API_KEY
      anyBins:
        - curl
        - bun
    primaryEnv: VARG_API_KEY
    homepage: https://varg.ai
compatibility: >-
  Requires VARG_API_KEY (get at https://varg.ai/dashboard/api), or a varg
  browser sign-in on the person's computer (npx -y @vargai/mcp login).
  Cloud mode: curl only (zero dependencies).
  Local mode: bun runtime + ffmpeg.
allowed-tools: Bash(bun:*) Bash(bunx:*) Bash(npx:*) Bash(curl:*) Bash(mkdir:*) Bash(echo:*) Bash(chmod:*) Bash(grep:*) Bash(head:*) Bash(cut:*) Bash(tr:*) Bash(printf:*) Read Write Edit
---

## TSX/JSX videos are deprecated

varg's TSX/JSX composition (`vargai/react`: `<Render>`, `<Clip>`, `Video({...})`) is deprecated and gets no new features. The `vargai` CLI no longer renders it: `vargai render`, `preview`, `frame`, `storyboard`, `studio` and `hello` were removed from vargai 0.4.0-alpha125 and from the standalone binary (0.17.1).

- **New videos**: make each clip with the generate tools (`vargai generate_video`, `generate_image`, `generate_speech`, `generate_music`, or the varg MCP / `POST /v2/{video,image,speech,music}`), then cut, join, mix and caption them with the ffmpeg tool (`vargai get_tool ffmpeg`, `vargai call_tool '{"tool":"ffmpeg","input":<its input>}'`, or `POST /v2/ffmpeg`).
- **Existing TSX** still renders: cloud via `POST /v2/render`, local via the pinned `bunx vargai@0.4.0-alpha124 render` (the last release with the command). Use the TSX sections below only for that.

## Updates

This skill is version **2.2.18**. Never fetch this file from the network to replace what you are reading. If the person wants the newest skills, tell them how to update their own install: `npx skills update` (skills CLI) or `claude plugin update varg@varg` (Claude Code plugin).

## Setup (REQUIRED before first use)

Before generating anything, find an API key, check the balance and pick how to make it.
**Do NOT run the old interactive commands** `bunx vargai init` or `bunx vargai login`: they wait for typed input, which agents cannot provide, and their email (OTP) login is disabled server-side (`/api/auth/cli/send-otp` returns 403, so don't call it). varg's browser sign-in, `npx -y @vargai/mcp login` (step 1a), is a different command and needs no typing in the terminal.

### 1. Find an API key (before asking the user anything)

Most users already have a key or a varg sign-in somewhere. Look for it yourself first -- this checks the environment, then `~/.varg/credentials` (a saved key, or a browser sign-in, whose token `npx -y @vargai/mcp token` renews), then the project's `.env` / `.env.local`, and loads the first key it finds into `$VARG_API_KEY` without printing it:

```bash
[ -n "${VARG_API_KEY:-}" ] || VARG_API_KEY=$(grep -o '"api_key"[^,}]*' ~/.varg/credentials 2>/dev/null | head -1 | cut -d'"' -f4)
[ -z "${VARG_API_KEY:-}" ] && grep -q '"oauth"' ~/.varg/credentials 2>/dev/null && VARG_API_KEY=$(VARG_API_KEY= npx -y @vargai/mcp token 2>/dev/null)
[ -n "${VARG_API_KEY:-}" ] || VARG_API_KEY=$(grep -hE '^(export )?VARG_API_KEY=' .env .env.local 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' \r")
export VARG_API_KEY
if [ -n "$VARG_API_KEY" ]; then
  curl -s -o /dev/null -w "key found -- HTTP %{http_code} (200 = valid, 401 = invalid)\n" -H "Authorization: Bearer $VARG_API_KEY" https://api.varg.ai/v2/billing/balance
else
  echo "no key found"
fi
```

- **200** -- the key works. Save it (step 1c) and continue to the balance check.
- **401** -- the key was revoked or mistyped. Tell the user, then do step 1a.
- **no key found** -- do step 1a.

Some agent shells don't keep variables between commands. If `$VARG_API_KEY` is empty in a later command, start that command with:

```bash
[ -n "${VARG_API_KEY:-}" ] || export VARG_API_KEY=$(grep -o '"api_key"[^,}]*' ~/.varg/credentials 2>/dev/null | head -1 | cut -d'"' -f4)
[ -n "${VARG_API_KEY:-}" ] || export VARG_API_KEY=$(VARG_API_KEY= npx -y @vargai/mcp token 2>/dev/null)
```

### 1a. No key: sign in through the browser

When you run on the person's own computer (their terminal, not a cloud sandbox), sign them in with varg's browser sign-in: no key to make, copy or paste. Tell them in one line what is about to happen:

> A varg sign-in page is opening in your browser: sign in, or create an account (a new one gets $2.00 (200 credits) free once you add a card, about forty stills or a short clip; saving the card charges nothing), then click **Connect vargai CLI**.

Then run the command below. It opens that page, waits up to 5 minutes for them to approve, and saves the sign-in to `~/.varg/credentials`, where the step 1 block, the varg CLI and the varg MCP server find it. Give the command a timeout of at least 5 minutes, or run it in the background and wait for it to finish:

```bash
VARG_API_KEY= npx -y @vargai/mcp login
```

If no browser opens, it prints the link: give that link to the person. When it prints `Logged in`, load its token, even if `$VARG_API_KEY` already holds a key that was refused (the empty `VARG_API_KEY=` makes the CLI read the new sign-in, not that value), and check it:

```bash
VARG_API_KEY=$(VARG_API_KEY= npx -y @vargai/mcp token) && export VARG_API_KEY && curl -s -o /dev/null -w "HTTP %{http_code}\n" -H "Authorization: Bearer $VARG_API_KEY" https://api.varg.ai/v2/billing/balance
```

The token lasts about an hour and renews itself: when a request returns 401 later in the session, run that line again.

If you run in a cloud sandbox (the browser's answer goes to the person's own computer, not to you), the command fails, or the person would rather use an API key, do step 1b.

### 1b. Or an API key: one message to the user

Ask once, with everything in a single message -- don't first ask whether they have a key, the steps are the same either way. Send them:

> To generate with varg I need an API key:
> 1. Open **https://varg.ai/dashboard/api** and sign in (or create an account: a new one gets $2.00 (200 credits) free once you add a card, about forty stills or a short clip; saving the card charges nothing).
> 2. Generate an API key and copy it.
> 3. Run this in your terminal and paste the key when prompted -- it stays out of this chat and your shell history:
>    ```bash
>    mkdir -p ~/.varg && printf 'varg API key: ' && read -rs K && echo && (umask 077 && printf '{"api_key":"%s"}\n' "$K" > ~/.varg/credentials) && unset K
>    ```
> Tell me when it's done.

When they reply, re-run the step 1 block. Do NOT ask the user to paste the raw key into the chat, and don't ask them to `export` it -- an `export` in their terminal doesn't reach your already-running shell, but the credentials file does.

### 1c. Save the key for next time

A browser sign-in is already saved: skip this step for it, and keep its token out of `.env` (it expires within the hour). If the key came from the environment or `.env`, save it to `~/.varg/credentials` so future sessions find it (skipped if the file already exists). Always reference `$VARG_API_KEY` -- never the raw value:

```bash
[ -f ~/.varg/credentials ] || (mkdir -p ~/.varg && umask 077 && printf '{"api_key":"%s"}\n' "$VARG_API_KEY" > ~/.varg/credentials)
```

For local render (bun auto-loads `.env`), also add it to the project `.env` -- only if that file exists, is gitignored, and has no key yet:

```bash
[ -f .env ] && git check-ignore -q .env 2>/dev/null && ! grep -q '^VARG_API_KEY=' .env && echo "VARG_API_KEY=$VARG_API_KEY" >> .env
```

**Check balance and add credits**

```bash
curl -s -H "Authorization: Bearer $VARG_API_KEY" https://api.varg.ai/v2/billing/balance
```

You should get `{"available": ..., "total_balance": ..., ...}` (values in credits; 1 credit is $0.01). A new account gets $2.00 (200 credits) free once it adds a card; saving the card charges nothing.

**Make something with what is there before asking for money.** Price the request first with `POST /v2/estimate` (the same body as the generation call; nothing is created or charged). Then:

- **It fits `available`**: say the price and go, within the [Spend rules](#spend-rules).
- **It costs more than `available`**: don't stop at "top up first". In one message, offer what the balance covers now and say what the rest costs, make that part on the person's yes, show it, then give the top-up link. Often the whole job fits on a cheaper model: on a new account's $2.00, a 15-second video of three 5-second `wan_3` clips (~50 credits each at 720p), a voiceover (`eleven_v4`, a line is 1-2 credits) and the ffmpeg join (~5) comes to about 160 credits. Drafts on `minimax_h3_max_turbo` are ~20 per 5 seconds, stills 3 each on `flux_3_1_image` and 5-7 on `nano_banana_3`. One 5-second `seedance_2_5` clip at 720p is ~212, more than a new account has: keep it for after a top-up, and never swap models without asking (see the Spend rules).
- **`available` is 0**: say what the request costs and give the top-up link.

There are no fixed credit packs any more: the user tops up any amount from $5 at **https://varg.ai/devs/billing**, at 1 credit = $0.01 plus a platform fee shown at checkout (5.5% with an 80¢ minimum, 8% for a team workspace). Say what the rest of the task costs and what is available, suggest a top-up that covers the difference, then re-check the balance after they pay. Quote amounts in dollars first, credits in brackets: "$2.12 (212 credits)".

A job the balance cannot cover is refused at submission with a 402 and is not charged. The 402's `error.details.top_up_url` signs the user in and opens the top-up for the right account with the shortfall filled in: give them that link, next to the same request on a model the balance does cover: `error.details.alternatives` lists up to three (`model`, `name`, `credits`, `usd`), priced for this very request. Offer them and run one only if the person picks it. A cloud render can also stop later with `insufficient_balance` (status `failed`, no link) when a step is not covered: the steps that already ran are charged and kept. Have the user top up at https://varg.ai/devs/billing, then `POST /v2/jobs/JOB_ID/retry` (cached steps are reused for free).

### 2. Pick how to make it

curl is enough for all of it: no bun or ffmpeg needed on the machine.

| The request | How |
|---|---|
| One image, clip, voiceover or song | One call to `POST /v2/{image,video,speech,music}` (see the [Quick Start](#quick-start)) |
| A video of several shots (ad, short, slideshow, music video) | Generate each shot, the voice and the music as separate calls, then cut, join, mix and caption them with `POST /v2/ffmpeg` ([Quick Start](#a-video-from-several-clips)) |
| Existing TSX/JSX code (`<Render>`, `<Clip>`) | The legacy TSX render, cloud ([cloud-render.md](references/cloud-render.md)) or local with bun + ffmpeg ([local-render.md](references/local-render.md)). Don't write new TSX |

## Critical Rules

Everything you know about varg is likely outdated. Always verify against this skill and its references before writing code.

1. **Never guess model IDs** -- consult [models.md](references/models.md) for current models, pricing, and constraints. If the user names a model that is not there, read `https://varg.ai/models/llms.txt`, then that model's spec at `https://varg.ai/models/<id>.md`. `sora_2*` is discontinued.
2. **Existing TSX only: function calls for media, JSX for composition** -- `Image({...})` creates media, `<Clip>` composes timeline. Never write `<Image prompt="..." />`.
3. **Cache is sacred** -- identical prompt + params = instant cache hit that costs 0 credits. When iterating, keep unchanged prompts EXACTLY the same. Never clear cache.
4. **Images in Video** -- ONE image in `Video({ prompt: { images: [img] } })` is the first frame (image-to-video). Several images are *references*, and only models that take references accept them (`seedance_2_5`, `seedance_2_6`, `wan_3`, `happy_wan`, `muse_video_2`, `pixverse_v7`, `flux_3_1_video`, `kling_v4`, `omni_flash_1_1`, `grok_imagine_1_5`, `minimax_h3_max`). Other models fail.
5. **Duration constraints differ by model** -- seedance_2_5 and seedance_2_6: integer 4-30s. wan_3: 2-30s. happy_wan: 2-45s. kling_v4: 3-30s. kling_v4_5: 3-45s. muse_video_2: 4-30s. pixverse_v7: 3-60s. flux_3_1_video: 5-20s. veo_3_1: only 4, 6 or 8. kling_v2_5: ONLY 5 or 10. Check [models.md](references/models.md).
6. **Native audio = `audio: "native"`** on `Video()` (existing TSX). Over REST it is a boolean: `"audio": true` in the `POST /v2/video` body. Provider options must be **namespaced by provider**: `providerOptions: { varg: { fal: { ... } } }`. A flat `providerOptions: { varg: { generate_audio: true } }` is silently dropped by the API, and you get a silent video.
7. **Videos cost credits** -- three 5-second clips at 720p plus a voiceover, music and the join cost ~180 credits on `wan_3` and ~670 on `seedance_2_5`. Iterate with cheap draft models (`minimax_h3_max_turbo`, `grok_imagine_1_5_lite`) and 720p. Render 1080p only for the final. Follow the [Spend rules](#spend-rules).
8. **API key hygiene** -- Never write a raw API key value into a bash command. Load keys into `$VARG_API_KEY` with the setup snippets (from env, `~/.varg/credentials`, or `.env`) and use `$VARG_API_KEY` in all subsequent commands -- never `echo` or `cat` the key itself. This prevents keys from leaking into conversation context and terminal history.

### Default Models (December 2026)

Ranks are from the Artificial Analysis arenas, read 2026-12-30. Details and alternatives: [models.md](references/models.md).

| Need | Use | ~Credits |
|---|---|---|
| Video, hero shots (T2V/I2V, refs, 4-30s, native audio) | `seedance_2_5` | 210 per 5s 720p |
| Video, silent or with sound at 480p-1080p, refs, 2-30s (#8 T2V) | `wan_3` | ~50 per 5s 720p |
| Video, longest in one take (up to 45 s with sound, ≤50 image refs, edits) | `happy_wan` (`happy_wan_prime` faster, 1.4×) | 50 per 5s 720p |
| Video, long multi-shot (up to 30s) | `kling_v4` | 82 per 5s 720p |
| Video, top of both boards (#1 T2V, #1 I2V; text, or a first and last frame, 3-45 s with sound at 1080p) | `kling_v4_5` | 99 per 5s 1080p, 25 per 5s 480p draft |
| Video, newest Seedance (4-30 s, native audio, up to native 4K, image + video + audio refs; no 480p) | `seedance_2_6` | 246 per 5s 720p |
| Video, best value with sound (#2 T2V; 720p, 4-30 s, multi-shot, ≤20 image refs) | `muse_video_2` | 40 per 5s |
| Video drafts | `minimax_h3_max_turbo` | ~20 per 5s (42 at 1080P) |
| Image, generation and editing / character consistency (default; lettering, transparent PNGs, up to 8K) | `nano_banana_3` (`nano_banana_2_1` the previous default) | 5 (1K) / 7 (2K) / 15 (4K) / 41 (8K) |
| Image, top quality / dense text | `gpt_image_2_6` | 3-6 |
| Image, fastest (~3 s), one-change edits, up to 10 refs | `flux_3_1_image` (`flux_3_1_image_fast` half price) | 3 / 2 |
| Speech | `eleven_v4` (or `eleven_v4_turbo`, #1 and half price) | 8 / 4 per 1,000 characters (a line is 1-2) |
| Background music (instrumental) | `mureka_9_5` | 25 |
| Song with vocals | `lyria_3_5` | 11 |
| Talking head (image + audio) | `veed_fabric_1_0` | 160-470 |

## Quick Start

Every generation call answers at once with a job (`{"id": "job_xxx", "status": "queued", ...}`). Wait for it with `GET /v2/jobs/JOB_ID?wait=30`: the request is held until the job is final or the 30 seconds are up, then answers with the job. Repeat it until `status` is `completed` (the file is at `output.outputs[0].url`), `failed` or `cancelled`. An image takes seconds, a 5-second clip 30 seconds to 6 minutes depending on the model.

Three rules for every paid call:

- **Send an `Idempotency-Key`** header (any unique string per request). The same key returns the same job instead of starting, and charging, a second one. A create that got no answer is sent again with the same key.
- **Bound the wait, pause after a fast answer.** If a read answers in under 2 seconds and the job is still running, sleep 3 seconds before the next read. Stop after about 15 minutes and keep the job id.
- **Never resubmit a job because a read failed or the wait ran out.** It is still running and will be charged. Read the same job id again later.

### One asset

```bash
JOB_ID=$(curl -s -X POST https://api.varg.ai/v2/image \
  -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: cabin-sunset-$(date +%s)" \
  -d '{"model": "nano_banana_3", "prompt": "a cabin in the mountains at sunset", "aspect_ratio": "16:9"}' | jq -r '.id')

# Wait: each read is held up to 30 s. Stops after 15 minutes without resubmitting.
DEADLINE=$((SECONDS + 900))
while [ "$SECONDS" -lt "$DEADLINE" ]; do
  JOB=$(curl -s "https://api.varg.ai/v2/jobs/$JOB_ID?wait=30" -H "Authorization: Bearer $VARG_API_KEY")
  case "$(echo "$JOB" | jq -r '.status')" in completed|failed|cancelled) break ;; esac
  sleep 3
done
echo "$JOB" | jq '{status, error, url: .output.outputs[0].url, credits: .actual_cost_cents}'
```

Without `jq`: the id is `grep -o '"id":"job_[^"]*"' | head -1 | cut -d'"' -f4`, the status `grep -o '"status":"[a-z_]*"' | head -1 | cut -d'"' -f4`, and the output URL `grep -o '"outputs":\[{"url":"[^"]*"' | cut -d'"' -f6`.

Video, speech and music work the same way: `POST /v2/video` (`model`, `prompt`, `duration`, `aspect_ratio`, a start frame in `files`), `POST /v2/speech` (`model`, `text`, `voice`) and `POST /v2/music` (`model`, `prompt`, `duration`). Bodies: [gateway-api.md](references/gateway-api.md). Models and limits: [models.md](references/models.md).

### Recipes: complete, tested scripts

Six runnable scripts for plain Node.js 18+ or Bun (no SDK, no install, no local ffmpeg), each tested against the API contract. Fetch the one that fits and `varg.mjs`, the helper they import, into the same folder, then run `node <file>`:

| Task | Script |
|---|---|
| The helper: create, wait, errors | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/varg.mjs` |
| Generate an image | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/01-generate-image.mjs` |
| Generate a video and get its URL | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/02-generate-video.mjs` |
| Generate a video and trim it | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/03-generate-and-trim-video.mjs` |
| Generate a video and add music | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/04-generate-video-with-music.mjs` |
| Estimate costs before generating | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/05-estimate-cost.mjs` |
| Recover from a failed job | `https://raw.githubusercontent.com/vargHQ/sdk/main/examples/api/06-recover-from-failure.mjs` |

The same with curl: `https://docs.varg.ai/api/recipes`.

The two requests that go wrong most often, both to `POST /v2/ffmpeg` (5 credits, $0.05, each). The inputs are URLs, normally the `output.outputs[0].url` of the job before: nothing is downloaded and no local ffmpeg runs.

Trim a video to its first 3 seconds (the model id is `trim`, the field is `url`):

```json
{"model": "trim", "url": "VIDEO_URL", "start": 0, "end": 3}
```

Put a music track on a video (the model id is `ffmpeg`; every `{{placeholder}}` needs a key in `input_files` or `output_files`):

```json
{"model": "ffmpeg",
 "command": "-i {{in_1}} -i {{in_2}} -map 0:v -map 1:a -c:v copy -c:a aac -shortest {{out_1}}",
 "input_files": {"in_1": "VIDEO_URL", "in_2": "MUSIC_URL"},
 "output_files": {"out_1": "with_music.mp4"}}
```

The ffmpeg tool's model ids are exactly `ffmpeg`, `trim`, `resize` and `slice`.

### A video from several clips

1. Make each clip as its own job, the same way: for example `{"model": "wan_3", "prompt": "...", "duration": 5, "aspect_ratio": "16:9"}` to `POST /v2/video`, and the voiceover with `POST /v2/speech`. Wait until each is `completed`.
2. Join them with the ffmpeg tool, one more job (5 credits, $0.05). This one scales two 5-second clips to 1280x720, joins them and lays the voiceover under the picture:

```bash
curl -s -X POST https://api.varg.ai/v2/ffmpeg \
  -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "ffmpeg",
       "command": "-i {{in_1}} -i {{in_2}} -i {{in_3}} -filter_complex \"[0:v]scale=1280:720,setsar=1,fps=24[a];[1:v]scale=1280:720,setsar=1,fps=24[b];[a][b]concat=n=2:v=1:a=0[v]\" -map \"[v]\" -map 2:a -c:v libx264 -c:a aac -t 10 {{out_1}}",
       "input_files": {"in_1": "CLIP_1_URL", "in_2": "CLIP_2_URL", "in_3": "VOICE_URL"},
       "output_files": {"out_1": "video.mp4"}}'
```

Use your clips' size in `scale=` (720:1280 for 9:16). Add clips as more `-i` inputs and `[n:v]` chains (`concat=n=` counts them), and point `-map` at the voice's own input: inputs count from 0, so with three clips before it the voice is `3:a`. `-t` is the length of the joined clips (two 5-second clips: `-t 10`), so the video keeps its full length whether the voiceover is shorter or longer. Don't end it with `-shortest`: a voiceover is usually shorter than the picture, and `-shortest` cuts the video to the voice (a 15-second video with a 7-second line comes out 7 seconds long). `GET /v2/tools/ffmpeg` returns the full input schema; trims, crops, music under a voice and captions are in the FFmpeg recipes on varg how to (`https://varg.ai/how-to/api/search?q=ffmpeg`).

## Existing TSX code (legacy)

Only for a project that already has TSX/JSX video code (`<Render>`, `<Clip>`). Never start a new video this way.

### Cloud Render (existing TSX)

```bash
# Submit TSX code to the render service — returns a job: {"id": "job_xxx", "status": "queued", ...}
curl -s -X POST https://api.varg.ai/v2/render \
  -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"code": "const img = Image({ model: varg.imageModel(\"nano_banana_3\"), prompt: \"a cabin in mountains at sunset\", aspectRatio: \"16:9\" });\nexport default (<Render width={1920} height={1080}><Clip duration={3}>{img}</Clip></Render>);"}'

# Wait for the result (repeat until "completed" or "failed"; video at output.outputs[0].url)
curl -s "https://api.varg.ai/v2/jobs/JOB_ID?wait=30" \
  -H "Authorization: Bearer $VARG_API_KEY"
```

Full details: [cloud-render.md](references/cloud-render.md)

### Local Render (existing TSX, bun + ffmpeg)

```tsx
/** @jsxImportSource vargai */
import { Render, Clip, Image } from "vargai/react"
import { createVarg } from "vargai/ai"

const varg = createVarg({ apiKey: process.env.VARG_API_KEY! })

const img = Image({
  model: varg.imageModel("nano_banana_3"),
  prompt: "a cabin in mountains at sunset",
  aspectRatio: "16:9"
})

export default (
  <Render width={1920} height={1080}>
    <Clip duration={3}>{img}</Clip>
  </Render>
)
```

```bash
bunx vargai@0.4.0-alpha124 render video.tsx --preview   # free preview
bunx vargai@0.4.0-alpha124 render video.tsx --verbose   # full render (costs credits)
```

Full details: [local-render.md](references/local-render.md)

## How TSX Video Code Works (existing TSX only)

Video code has two layers: **media generation** (function calls) and **composition** (JSX).

```tsx
// 1. GENERATE media via function calls
const img = Image({ model: ..., prompt: "..." })
const vid = Video({ model: ..., prompt: { text: "...", images: [img] }, duration: 5 })
const voice = Speech({ model: ..., voice: "rachel", children: "Hello!" })

// 2. COMPOSE via JSX tree
export default (
  <Render width={1080} height={1920}>
    <Music model={...} prompt="upbeat electronic" duration={10} volume={0.3} />
    <Clip duration={5}>
      {vid}
      <Title position="bottom">Welcome</Title>
    </Clip>
    <Captions src={voice} style="tiktok" withAudio />
  </Render>
)
```

### Component Summary

| Component | Type | Purpose |
|-----------|------|---------|
| `Image()` | Function call | Generate still image |
| `Video()` | Function call | Generate video (text-to-video or image-to-video) |
| `Speech()` | Function call | Text-to-speech audio |
| `<Render>` | JSX | Root container -- sets width, height, fps |
| `<Clip>` | JSX | Timeline segment -- duration, transitions |
| `<Music>` | JSX | Background audio (always set `duration`!) |
| `<Captions>` | JSX | Subtitle track from Speech |
| `<Title>` | JSX | Text overlay |
| `<Overlay>` | JSX | Positioned layer |
| `<Split>` / `<Grid>` | JSX | Layout helpers |

Full props: [components.md](references/components.md)

### Provider Differences (Cloud vs Local)

Both modes use `varg.*` for all models. The only difference is imports:

| Cloud Render | Local Render |
|---|---|
| No imports needed (globals are auto-injected) | `import { ... } from "vargai/react"` + `import { createVarg } from "vargai/ai"` |
| `varg.imageModel("nano_banana_3")` | `varg.imageModel("nano_banana_3")` |
| `varg.videoModel("seedance_2_5")` | `varg.videoModel("seedance_2_5")` |
| `varg.speechModel("eleven_v4")` | `varg.speechModel("eleven_v4")` |

**Always use `varg.*Model()`** with `VARG_API_KEY`. It handles routing, caching, billing, and works with a single key. BYOK via the API is not available in v2 — see [byok.md](references/byok.md) for what works (local-render direct provider modules only).

## Cost & Iteration

- **Prices are in credits.** Typical prices: nano_banana_3 image ≈ 5-7 (41 at 8K), gpt_image_2_6 (high) ≈ 6, seedance_2_5 5s 720p ≈ 212, wan_3 5s 720p ≈ 50, eleven_v4 ≈ 8 per 1,000 characters (a line is 1-2), mureka_9_5 track ≈ 23, an ffmpeg step ≈ 5. Live catalog: `GET https://api.varg.ai/v2/pricing` (no auth). Every model spec: `https://varg.ai/models/llms.txt`. Estimate any request: `POST /v2/estimate`.
- **Cache saves credits.** Keep unchanged prompts character-for-character identical across iterations.
- **Preview first** (local mode only): `--preview` generates free placeholders to validate structure.
- Full pricing: [models.md](references/models.md)

### Spend rules

Without a ceiling and a model list, agents spend quietly. A 36-minute agent film cost $200+ because the agent used a video model nobody asked for (Veo 3.1) plus a lot of image generation, and none of the video model clips made it into the final cut ([post](https://x.com/LLMJunky/status/2106411941497389342)). A one-minute collage short made from one prompt that said "max OpenRouter spend is $10" cost $3.21 in model fees ([post](https://www.reddit.com/r/ClaudeAI/comments/1wogab3/made_entirely_with_opus_55_321_of_openrouter_api/)).

1. **Hard cap in the brief.** Before the first paid call, get a cap from the person and write it at the top of the brief: "max spend N credits". A cap in money converts directly: "max $10" is 1,000 credits. Keep a running total and stop to ask before any call that would cross the cap.
2. **Approved models only.** List the models the person approved, per job (stills, video, voice, music), and use only those. Never switch to another model without asking, above all to a video model: a failed call or a "better" option is a reason to ask, not to switch. A shot that code, a still or a slideshow can carry does not need a video model.
3. **Estimate before every paid call.** `POST /v2/estimate` (same body as the generation, no job created) or `estimate_cost` on the varg MCP; `plan_batch` for many calls at once. Say the estimate, the total so far and the cap, in credits, and wait for a go when the step is new or large.
4. **Report the billed cost after.** Read `actual_cost_cents` on the finished job (credits; 0 on a cache hit), `GET /v2/jobs/{id}/price` or `get_job_cost` on the MCP. At the end, give the total billed against the cap (`GET /v2/billing/usage` for the session's records).

## References

Load these on demand based on what you need:

| Need | Reference | When to load |
|------|-----------|-------------|
| TSX render via API | [cloud-render.md](references/cloud-render.md) | Existing TSX code only |
| TSX render locally | [local-render.md](references/local-render.md) | Existing TSX code only (bun + ffmpeg) |
| Patterns & workflows | [recipes.md](references/recipes.md) | Talking head, character consistency, slideshow, lipsync |
| Model selection | [models.md](references/models.md) | Choosing models, checking prices, duration constraints |
| Component props | [components.md](references/components.md) | Need detailed props for any component |
| Better prompts | [prompting.md](references/prompting.md) | User wants cinematic / high-quality results |
| REST API | [gateway-api.md](references/gateway-api.md) | Every generation call, ffmpeg, jobs, estimates, files |
| Debugging | [common-errors.md](references/common-errors.md) | Something failed or produced unexpected results |
| Full examples | [templates.md](references/templates.md) | Need complete copy-paste-ready templates |
| BYOK keys | [byok.md](references/byok.md) | Own provider API keys (BYOK): not available in v2 |
