---
name: plori
description: Use Plori MCP to search public X and Reddit posts, generate speech or images, render HTML scenes as videos and check credits. Start narrated videos with prepare_video.
---

# Plori MCP

## Connect

Use Streamable HTTP at `https://api.plori.ai/mcp`. Reuse an existing connection if
`get_credits` returns the prepaid balance and available credit packs. This check is free.

For browser sign-in, use the client's OAuth 2.1 flow. The owner approves the connection.
For scripts, use a Plori API key as `Authorization: Bearer plori_sk_...`.
See https://plori.ai/auth.md for credential setup.

### Claude Code: connect from this conversation

Use pairing in an interactive Claude Code session when the client exposes both `authenticate` and `complete_authentication`.
Other clients use their ordinary OAuth or API-key setup above.

If this Claude Code build does not expose both `authenticate` and
`complete_authentication`, use `/mcp` instead. Pick plori, choose Authenticate, then
sign in with the emailed code. If the browser cannot reach the localhost callback,
Claude Code prompts for it directly in its own dialog, never in chat. Then verify with
`get_credits`.

1. Check the current MCP configuration and active tools. Reuse an existing Plori server
   at `https://api.plori.ai/mcp`. Leave other servers with the same name intact.
   If missing, configure it once with
   `claude mcp add --transport http plori https://api.plori.ai/mcp`.
   Check that the tools loaded in this conversation. If they are missing, ask
   the user to type `/reload-plugins` here. Only the user can run this command.
   Resume in the same session. Use `/mcp` if the authentication tools are still missing.
2. If Plori tools already work, the connection is complete. Otherwise, call the
   client's Plori `authenticate` tool using its exposed schema. Keep the returned
   authorization URL intact. Do not construct a new OAuth request or change its state,
   redirect URI, or PKCE challenge.
3. POST JSON `{"authorization_url":"<the exact client URL>"}` once to
   `https://api.plori.ai/oauth/pair`. The response contains `user_code`,
   `verification_uri`, `verification_uri_complete`, `device_code`,
   `expires_in` (seconds), and `interval` (seconds). Keep `device_code` private.
   If a permission rule, hook, or tool denies this request, stop and use the fallback below.
4. Show only `verification_uri` and `user_code` to the owner. Ask them to open
   the page on their phone or computer, enter the code, sign in and approve access.
   Keep the authorization and callback URLs private during pairing.
5. Poll `https://api.plori.ai/oauth/pair/poll` with JSON
   `{"device_code":"<device_code>"}`. Keep only one request in flight, allow each
   request at least 30 seconds to finish, and wait at least `interval` seconds
   between requests. The server can hold a pending request for 25 seconds.
   Read pending and failure responses from the JSON `error` field.
   On `error: "authorization_pending"`, continue. On `error: "slow_down"`, use the
   larger of your previous delay plus five seconds and the response's `interval`
   for all subsequent requests. Honor `Retry-After` when present on HTTP 429.
   On HTTP 503 with `error: "temporarily_unavailable"`, preserve this pairing and
   the pending client authentication. Wait at least the larger of your poll interval
   and `Retry-After` (five seconds), then retry the same device code.
   Retry only within the original four-minute window while the client authentication
   remains pending.
   If a permission rule, hook, or tool denies a poll request, stop and use the fallback below.
6. On `status: "approved"`, pass the returned `callback_url` directly to the same client's
   `complete_authentication` tool using its exposed schema. The client owns the
   PKCE verifier and handles the code exchange.
   Then discover Plori tools and call `get_credits` to confirm the connection before
   reporting success.

#### Fallback when a pairing request is denied

Use this fallback after the first permission, hook, or tool denial of either pairing
POST. Do not make another request to `/oauth/pair` or `/oauth/pair/poll`, and do not
try curl, wget, WebFetch, Python, a shell script, or another generic network
tool.

1. Show the user the exact authorization URL returned by the current `authenticate`
   call. Ask them to open it in their browser, sign in, and approve the connection.
   Do not edit the URL.
2. After approval, the authorization server redirects the browser to a localhost
   callback. If the redirect works, let the client finish authentication.
   If the browser cannot connect to localhost, ask the user to copy the final localhost callback URL
   from the browser address bar and paste it into this conversation. It contains one-time
   authorization data, so tell the user not to paste it anywhere else. Do not ask for
   that URL before the redirect has failed.
3. Pass a pasted callback URL only to the same client's `complete_authentication`
   tool. Do not open, fetch, rewrite, log, or exchange it yourself.
4. Discover Plori tools and call `get_credits` before reporting success.

If the authorization URL or pending client authentication expires during this
fallback, discard it and call `authenticate` again. Use only the new authorization
URL. Never reuse an expired URL.

Stop on `access_denied`. On
`expired_token`, an already-consumed pairing, or a client authentication timeout,
start a fresh client authentication before creating another pairing. Never reuse the
old authorization URL. The server returns the callback only once.
If the approved response is lost, restart authentication. Keep approval polling active while the user signs in.

Remote Control can use this flow only when it controls that same interactive Claude
Code process and the two authentication tools are available. A separate hosted
Claude.ai connector or Agent SDK session needs its own supported authentication flow.
URLs can appear in client tool results.

#### Switch accounts or sign out

To connect a different Plori account or sign out, use `/mcp`. Pick plori, choose Clear
authentication, then Authenticate again with the new account's email code.
`claude mcp remove` does not clear the stored token.

### CLI and REST

Plori runs AI agents in cloud Workspaces. Use the Plori web app, Plori Desktop,
the `plori` CLI or REST for Workspace files, runs and schedules.
See https://plori.ai/docs/cli and https://plori.ai/docs/api.
Plori bills a Workspace program's compute time and any model use at normal rates.
There is no per-execution fee.

## Search public posts

Use `x_search` with a `query` for X posts. Choose `Latest` for recent posts or
`Top` for popular posts. Results include authors, text and engagement counts.

Use `reddit_search` with a `query` for discussions. Set `subreddit` to search one
community. Pass the returned `after` cursor to fetch the next page of posts.
The first 20 X posts per account per UTC day are free, then each post returned
costs $0.005. Reddit search allows 1,000 free calls per account per UTC day.

## Generate speech or an image

- Use `speech_voices` to find a voice for free. Start with `{}` to browse or
  narrow results with `query`, `native_language`, `gender`, `tag` or `name`.
  If the result includes `next_offset`, send it as `offset` with the same filters.
  Pass the selected voice's exact `id` as `voice` in `speech_generate`.
- Call `speech_generate` with up to 1,000 characters of `text` per take. It returns
  a WAV link, duration and word timings for captions. To keep the same speaker,
  pass the returned `voice_id` as `voice` on the next call.
- Call `image_generate` with a `prompt` for one image. The result includes its
  dimensions, a download link and a `file_id` you can use in a video.

Plori charges the prepaid balance at provider cost for each completed take or image.
Both tools return `cost_usd`. Check the balance with `get_credits` before repeating a
paid call. Tool errors use `<code>: <message>`. For `insufficient_credits`, tell the
owner the balance falls short. For `spend_limit`, tell the owner the request would
exceed the monthly limit.

## Make a narrated video

1. Start with `prepare_video`. It returns the scene guide, speech rates, limits,
   a `bundle_id` and a presigned PUT URL.
2. Record narration with `speech_generate`. Time captions to the returned words.
   Follow the guide to build an HTML scene with local assets.
3. Call `render_video` with `width`, `height` and one of these scene formats.
   - For inline HTML, pass up to 256 KiB in `scene.html`. Map relative filenames
     to file IDs in `scene.assets`.
   - For a bundle, pack the page and its files into a tar.gz using relative paths.
     Send a PUT request to `upload_url` with only the headers in `upload_headers`
     and the archive as the request body. Before `expires_at`, pass the single-use
     `bundle_id` as `scene.bundle_id` and the relative page path as `scene.page`.
     If the link expires, call `prepare_video` again.
4. Pass the returned `job_id` to `get_media_result`. For `running`, wait
   `retry_after_seconds` and call again. For `failed`, read `error`. For `done`,
   check the duration, dimensions and contact sheet before sharing the MP4.

Preparation, rendering and result checks are free. MCP clients and Plori agents
share a limit of 200 renders per account per UTC day. The archive, expanded tar
and MP4 each have a 2 GiB limit.

## Download media

Use the presigned `download_url` for each file. Verify the download against
`sha256`. The link expires at `url_expires_at`. To refresh it, call
`get_media_result` with the `file_id` as `job_id`. Generated files expire after 7 days.
