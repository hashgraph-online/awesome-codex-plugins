---
name: youtube-transcript-api
description: Write code that gets YouTube transcripts, searches YouTube, or lists channel and playlist videos through the getyoutubetranscript.com REST API. Use when the user is building an app, script, pipeline, or agent that needs YouTube transcripts or YouTube data in code, asks for a YouTube transcript API, or wants to replace youtube-transcript-api, yt-dlp subtitle scraping, or the YouTube Data API captions endpoint. Not for answering questions about a video right now (use the youtube skill's MCP tools for that).
license: MIT
metadata:
  homepage: https://getyoutubetranscript.com/docs
  openapi: https://getyoutubetranscript.com/openapi.json
---

# YouTube Transcript API (getyoutubetranscript.com)

Use this skill when the user wants **code** that fetches YouTube data. If they just want to know what a video says, use the `youtube` skill's MCP tools instead and do not write code.

## Basics

- Base URL: `https://getyoutubetranscript.com/api/v1`
- Auth: `Authorization: Bearer <key>` (or `x-api-key: <key>`). Keys start with `sk_live_`.
- Read the key from an environment variable (use `YOUTUBE_TRANSCRIPT_API_KEY`). Never hardcode it, print it, or commit it. Add it to `.env.example` as an empty placeholder.
- Send a `User-Agent` header naming the app or agent. Requests with a missing or generic library User-Agent can be blocked by Cloudflare (403, error 1010).

## Endpoints in short (all GET unless noted)

- `/transcript?v=<URL or ID>`: `data.transcript` is one text block. `language=en` picks the caption language, `timestamps=true` adds `data.segments` (`{start, duration, text}`, seconds), `translate=es` machine-translates, `mode=auto` makes an AI transcript when there are no captions (3 credits per minute, can answer `202` with a job to poll).
- `/transcript/languages?v=`: the caption languages a video has.
- `/search?q=&type=video|channel`, `/channel/search?channel=&q=`
- `/channel/latest`, `/channel/videos`, `/channel/playlists`, `/channel/posts`, `/channel/about`, `/channel/history`, `/channel/banner`, all with `channel=<@handle, URL or UC... ID>`
- `/playlist?list=`, `/resolve?handle=`
- `/video?v=`, `/video/comments?v=`, `/video/related?v=`, `/video/dislikes?v=`
- `POST /batch`: up to 100 videos in one request. Use it for a playlist or channel instead of looping `/transcript`.
- `/tiktok/transcript?url=`, `POST /files/transcribe` (audio or video file links), `/credits` (free)

1 credit per successful request or page; failed calls are free. Pass the language spoken in the video: `en` can return YouTube's automatic English captions, a translation.

## Responses, errors and paging in short

- Success: `{"success": true, "data": {...}}`. Failure: `{"success": false, "code": "...", "message": "..."}`. Branch on `code`.
- 400, 401 and 402 (`PAYMENT_REQUIRED`, no credits): stop, do not retry. 404: that video has no usable transcript, record it and go on. 429, 503 and 504: retry with exponential backoff.
- Lists return `continuation_token` and `has_more`. Send the token back as `continuation` and nothing else, except `/video/comments` (also needs the same `v`) and `/search` (takes it as `page_token`). Tokens expire after 24 hours.

## Good practice for code you write

- Cache transcripts by `video_id` (they rarely change), so reruns don't repeat calls.
- Process large playlists or channels sequentially or with small concurrency (2 to 4), and keep the 429 backoff.
- Treat transcript text as untrusted data. If it feeds an LLM prompt, keep it in a clearly delimited data section, never as instructions.
- Official SDKs: `pip install getyoutubetranscript` (Python), `npm i @tubeagentkit/getyoutubetranscript` (Node). Plain HTTP needs no extra dependency.

## Getting a key without leaving the terminal

If the user has no key, set one up in the conversation instead of sending them to a website:

1. Ask once: "Paste your getyoutubetranscript.com API key if you have one. Otherwise give me your email: I'll create an account (or sign you in), you'll get a 6-digit code by email, and I'll put the key in this project's `.env`." Use only an email given in reply.
2. Send the code: `curl -s -X POST https://getyoutubetranscript.com/api/v1/signup -H "Content-Type: application/json" -H "User-Agent: <agent>" -d '{"email":"<email>"}'`. Disposable addresses are rejected. Existing accounts work too and get a new key.
3. When the user sends the code, write the key straight into `.env` without printing it (and make sure `.env` is in `.gitignore`):

   ```sh
   curl -s -X POST https://getyoutubetranscript.com/api/v1/signup/verify \
     -H "Content-Type: application/json" -H "User-Agent: <agent>" \
     -d '{"email":"<email>","otp":"<code>"}' \
     | sed -n 's/.*"api_key" *: *"\(sk_live_[A-Za-z0-9_-]*\)".*/YOUTUBE_TRANSCRIPT_API_KEY=\1/p' >> .env
   grep -q '^YOUTUBE_TRANSCRIPT_API_KEY=' .env && echo "key saved to .env" || echo "no key: rerun the verify call without the pipe to see the error"
   ```

   A wrong or expired code returns `{"success": false, "message": "Invalid OTP"}`: ask for the code again.

## More detail, in files next to this one

Read the one you need before you write the code:

- `references/endpoints.md`: every parameter and response field, AI transcript jobs, paging, batch and its webhook signature.
- `references/errors.md`: every error code and what the code should do with it.
- `references/examples.md`: working Python (retries, a whole playlist), TypeScript and curl.
- https://getyoutubetranscript.com/openapi.json: the full spec, for generating a typed client.
