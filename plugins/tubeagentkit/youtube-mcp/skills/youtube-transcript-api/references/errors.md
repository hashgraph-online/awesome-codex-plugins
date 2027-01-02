# Responses and errors

Success: `{"success": true, "data": {...}}`. Failure: `{"success": false, "code": "...", "message": "..."}`. Branch on `code`, not on `message`.

| HTTP | Typical `code` | What the code should do |
|---|---|---|
| 400 | `BAD_REQUEST`, `INVALID_URL` | Bug in the request. Do not retry. |
| 400 | `CURSOR_EXPIRED` | The page cursor is older than 24 hours. Restart from the first page. |
| 401 | `MISSING_API_KEY`, `INVALID_API_KEY` | Missing, wrong, or revoked key. Stop and surface it. |
| 402 | `PAYMENT_REQUIRED` | The account has no credits left (for an AI transcript, `credits_required` says how many it needs). Stop the batch and tell the user. Do not retry. |
| 404 | `JOB_NOT_FOUND` | No AI transcript job with this id for this account. Start a new request. |
| 422 | `LIVE_STREAM`, `TOO_LONG`, `AUDIO_UNAVAILABLE` | AI transcript refused: live or upcoming stream, over 4 hours, or the audio can't be read. Not charged. Do not retry. |
| 429 | `TOO_MANY_JOBS` | 5 AI transcripts already in progress, or too many failed today. Wait for one to finish. |
| 502 | `AI_FAILED` | The AI transcript could not be made; credits were refunded. Retry once later. |
| 404 | `TRANSCRIPT_NOT_FOUND`, `TRANSCRIPT_DISABLED`, `VIDEO_UNAVAILABLE`, `LANGUAGE_NOT_AVAILABLE` | That video has no usable transcript. Record it and move on to the next video. `VIDEO_UNAVAILABLE` may add `reason`: `private`, `age_restricted`, `members_only` or `removed`. |
| 429 | `RATE_LIMITED` | Too many requests this minute. Back off (wait, then retry with exponential delay). |
| 429 | `UPSTREAM_RATE_LIMITED` | Temporary capacity limit on our side, not the key's plan limit. Retry with backoff (no `Retry-After` header). Not charged. |
| 429 | `TOO_MANY_BATCHES` | 5 batches still running. Wait for one to complete before submitting another. |
| 503 | `UPSTREAM_UNAVAILABLE` | Temporary problem reaching YouTube. Retry a few times with backoff (no `Retry-After` header). Not charged. From `/transcript/jobs` it means the AI job failed and credits were refunded; start a new job later. |
| 504 | `UPSTREAM_TIMEOUT` | YouTube did not answer within 25 seconds. Retry a few times with backoff. Not charged. |
