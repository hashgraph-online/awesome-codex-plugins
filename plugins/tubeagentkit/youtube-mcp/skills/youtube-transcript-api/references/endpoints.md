# All endpoints

Base URL `https://getyoutubetranscript.com/api/v1`.

## Endpoints (all GET unless noted)

| Endpoint | Query params | Returns |
|---|---|---|
| `/transcript` | `v` (video URL or 11-char ID, required), `language` (e.g. `en`), `timestamps` (`true` to add `segments`), `translate` (machine-translate into a language code such as `es`; adds `translated_to`), `mode` (`native` default, `auto`, `generate`: see AI transcripts below) | `video_id`, `title`, `author_name`, `transcript` (one text block), `word_count`, `language_code` + `requested_language`, `caption_type` (`manual`/`auto`/`ai`/`null`), `cached`, `fetched_at`, plus `segments` when `timestamps=true`; AI transcripts add `source: "ai"` and `duration_seconds` |
| `/transcript/jobs` | `id` (the `job_id`), `timestamps` | an AI transcript job: `202` while it runs, `200` with `data` + `job` when done, or the job's error; free |
| `/transcript/languages` | `v` | `default_language_code` + `languages` (`language_code`, `name`, `caption_type`); 1 credit; empty list when captions are off |
| `POST /batch` | body `{"videos": [up to 100], "language", "timestamps", "webhook_url"}`, optional `Idempotency-Key` header | `batch_id` right away (202); 1 credit per video that returns a transcript, failures free |
| `/batch` | `id`, `offset`, `limit` (max 50) | `status` (`queued`/`processing`/`completed`), counts, `credits_charged`, `items` (transcript fields or `error_code`), `next_offset` |
| `/search` | `q`, `type` (`video` or `channel`), `limit`, `country`, `language`; or `page_token` alone for the next page | `video_results` plus `continuation_token` (send it back as `page_token`) |
| `/channel/latest` | `channel` (@handle, URL, or `UC...` ID) | channel metadata and its newest uploads |
| `/channel/videos` | `channel` or `continuation`; optional `tab` (`videos`, `shorts`, `streams`) and `sort` (`latest`, `popular`, `oldest`) on a first page | a channel's uploads, Shorts or live streams, paginated |
| `/channel/playlists` | `channel` or `continuation` | the channel's playlists (`id`, `title`, `video_count`), paginated |
| `/channel/posts` | `channel` or `continuation` | the channel's community posts, paginated |
| `/channel/banner` | `channel` | `banner` (`original`, `largest`, `sizes`), `avatar`, `has_banner` |
| `/channel/about` | `channel` | `channel_id`, `handle`, `subscribers`, `total_views` (exact), `videos` (exact), `joined_date` (`YYYY-MM-DD`, UTC), `joined_text`, `country`, `links`; numbers `null` when hidden; 404 for an unknown channel (not charged) |
| `/channel/history` | `channel`, `days` (1-3650, default 365) | `tracking_since` and `points` (`date`, `subscribers`, `total_views`, `videos`), one per UTC day, oldest first; for a channel not tracked before, this call records today's numbers as the first point and starts tracking it |
| `/video/related` | `v` | `related`: the videos YouTube suggests next to the video |
| `/video/dislikes` | `v` | estimated `likes`, `dislikes`, `rating`, `view_count` (`estimated` is always true) |
| `/video` | `v` | `title`, `description`, `channel`, `views` (exact), `likes` (rounded label), `upload_date`, `duration`, `thumbnails`, `keywords` |
| `/video/comments` | `v`, plus `continuation` (with the same `v`) for later pages | `comments` (`text`, `channel.handle`, `likes`, `replies`, `published_date`), `has_more`, `continuation_token`; 1 credit per page; 404 `COMMENTS_DISABLED` when comments are off |
| `/tiktok/transcript` | `url` (TikTok video URL, short link, or numeric ID) | `video_id`, `author`, `description`, `language`, `auto_generated`, `segments` (`start`, `text`); 404 `TRANSCRIPT_NOT_FOUND` when it has no captions (not charged) |
| `POST /files/transcribe` | body `{"url"}` (direct https audio or video file link; not a web page or YouTube), optional `title`, `language`, `callback_url` (Zapier only) | 202 `transcript_id`, `status` `queued`; speech-to-text runs in the background; 3 credits per minute of audio, charged when finished, failed ones free |
| `/files/transcript` | `id`, optional `format` (`text`, `timestamps`, `srt`, `vtt`) | `status` (`queued`/`running`/`done`/`failed`, or `awaiting_upload`/`uploading` for a website or MCP upload in progress), `title`, `language`, `duration_seconds`, `credits_charged`, `error` (`code`, `message`), `text` once done; free |
| `/files` | optional `status=done`, `limit` (1-100), `include_text=true` (limit 10) | `transcripts`, same records; with `status=done` most recently finished first; free |
| `/channel/search` | `channel` + `q`, or `continuation` | videos inside one channel matching `q` |
| `/playlist` | `list` (playlist ID or URL) or `continuation` | `videos`, `has_more`, `continuation_token` |
| `/resolve` | `handle` | channel ID for an @handle or URL |
| `/credits` | none | remaining credit balance for the key |
| `POST /signup` | body `{"email"}` | emails a 6-digit code (no key needed) |
| `POST /signup/verify` | body `{"email","otp"}` | returns a new API key |

By default the transcript is one block of plain text. Add `timestamps=true` to also get `data.segments`, an array of `{start, duration, text}` with `start` and `duration` in seconds. Same credit cost.

## AI transcripts (videos with no captions)

`mode=auto` returns captions when the video has any (1 credit), otherwise an AI speech-to-text transcript of the audio; `mode=generate` always makes one. An AI transcript costs 3 credits per minute of video, rounded up, minimum 3, for videos up to 4 hours; live and upcoming streams are refused. The `X-Credits-Charged` response header says what each call cost. Re-reading your own AI transcript within 24 hours costs 0, and credits are refunded automatically if generation fails. With these modes `language` is the language spoken (leave it out to use the video's own audio language) and `translate` is rejected.

If generation takes longer than about 20 seconds the answer is `202` with `"data": null` and a `job` (`job_id`, `status`, `poll_interval_seconds`). Poll `GET /transcript/jobs?id=<job_id>` every 5 seconds (free) until it answers `200` with the transcript, or an error if it failed. Handle the 202 explicitly: `success` is `true` but `data` is `null`. Jobs are kept 7 days and only the account that started one can read it.

## Pagination

`/playlist`, `/channel/videos`, `/channel/playlists`, `/channel/posts`, and `/channel/search` return `continuation_token`. Pass it back as `continuation` (and nothing else) to get the next page, until `has_more` is false. `/search` uses the same token but takes it as `page_token`. Tokens are short opaque handles (`c_...`) that expire after 24 hours: never build or edit one, and don't store them for later runs.

If the requested `language` has no captions, `/transcript` may fall back to another available language: `language_code` then differs from `requested_language`, so check it before assuming you got the one you asked for. For a video in another language, pass that language (e.g. `ja`): `en` can return YouTube's automatic English captions, a translation of what was said. `caption_type: "auto"` means YouTube speech recognition (names and terms can be misheard).

## Many videos: use `/batch`

For a playlist, channel or list of more than a handful of videos, list the IDs first, then `POST /batch` in chunks of 100 instead of looping `/transcript`. Poll `GET /batch?id=` every few seconds until `status` is `completed`, then page through `items` with `next_offset`. At most 5 unfinished batches per account (429 `TOO_MANY_BATCHES`). For a webhook instead of polling, pass `webhook_url` (public https) and verify the `X-GYT-Signature` header (`t=<unix>,v1=<hex HMAC-SHA256 of "<t>.<raw body>" with webhook_secret>`). The official SDKs wrap all of this: Python `create_batch` / `wait_for_batch` / `verify_webhook_signature` (`pip install getyoutubetranscript`), Node `createBatch` / `waitForBatch` / `verifyWebhookSignature` (`npm i @tubeagentkit/getyoutubetranscript`).
