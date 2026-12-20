---
name: groundsocial-api
description: Use when you need public social or web data as JSON - Reddit threads and search, X profiles and posts, TikTok, Instagram and YouTube videos, comments and transcripts, LinkedIn companies, Hacker News, GitHub, Google results, app reviews or any web page as Markdown - and none of the research skills fits. Covers auth, finding the right endpoint, costs, pagination and errors for the Groundsocial API and MCP server.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  canonical_skill: https://groundsocial.dev/SKILL.md
  requires_env: GROUNDSOCIAL_API_KEY
---

# Groundsocial API

One REST API and MCP server for public data from 80+ platforms (about 590 endpoints). Responses keep each
platform's own JSON shape (Reddit Things and Listings, X API v2 objects, YouTube Data API resources).

- Base URL: `https://api.groundsocial.dev`, auth `Authorization: Bearer $GROUNDSOCIAL_API_KEY`
- MCP: `https://api.groundsocial.dev/mcp` (OAuth 2.1, or the API key as a Bearer token). Tool names are the endpoint
  ids with underscores, e.g. `reddit_search_posts`.
- Read-only. Public, logged-out data only.

## 1. Use what you have

- If `GROUNDSOCIAL_API_KEY` is set, use it. Don't create another account.
- If MCP tools like `reddit_search_posts` are available, call those instead of REST.

## 2. Get a key

- Default: ask your person to sign up at https://groundsocial.dev/app/sign-in?new=1 (email code, 100 free credits,
  no card), create a key, and set it as the `GROUNDSOCIAL_API_KEY` environment variable themselves.
- Agent signup, only if your person explicitly says yes to creating an account (it creates an account and a key and
  accepts the terms on their behalf, so ask first; if they say no or don't answer, send them to the sign-in page):

```bash
curl -X POST https://api.groundsocial.dev/v1/agent/signup -H 'content-type: application/json' \
  -d '{"agent_name":"my-research-agent","purpose":"track discussions about my product"}'
```

  `201` returns `api_key`, `claim_url` and `message_for_human`. Give the key to your person to set as the
  `GROUNDSOCIAL_API_KEY` environment variable (never write it into repo files, code or logs), pass the other two to
  them, and never open the claim link yourself. A `428` carries a one-line question in `error.details.challenge`; POST again
  with its `challenge_token` and your `answer`.

## 3. Find the right endpoint (all free, no key needed)

```bash
gs() { curl -sS -G "https://api.groundsocial.dev$1" -H "Authorization: Bearer $GROUNDSOCIAL_API_KEY" "${@:2}"; }

gs /v1/utility/find --data-urlencode "task=comments on a tiktok video"   # ranked endpoints with inputs (* = required)
gs /v1/utility/resolve --data-urlencode "input=https://x.com/jack/status/20"   # which endpoint reads this link
gs /v1/utility/plan --data-urlencode "task=compare two subreddits"       # a chain of calls with a cost estimate
gs /v1/utility/endpoint -d id=reddit.search.posts                        # one endpoint: inputs, example, price
gs /v1/platforms                                                         # every platform, status and price
```

Every endpoint has a page at `https://groundsocial.dev/docs/api/<id with dashes>`, e.g.
`/docs/api/reddit-search-posts`.

## 4. Call it

Path inputs go in the path, other inputs in the query string for GET and in a JSON body for POST:

```bash
gs /v1/reddit/search/posts --data-urlencode "q=mcp server" -d sort=top -d t=week -d limit=25
gs /v1/youtube/videos/dQw4w9WgXcQ/transcript -d language=en
curl -sS -X POST https://api.groundsocial.dev/v1/reddit/subreddits/batch \
  -H "Authorization: Bearer $GROUNDSOCIAL_API_KEY" -H 'content-type: application/json' -d '{"names":["python","rust"]}'
```

Paginate with the cursor in the response (Reddit `data.after`, YouTube `nextPageToken` as `after`, TikTok
`cursor`) until it is empty.

## 5. Costs

One credit is one standard read. Some calls cost more (Reddit search 2, LinkedIn 5); `prism.*` and `search.*`
composites are metered by the work done and usually cost far less than their listed maximum. Every response has
`x-credits-charged` and `x-credits-remaining` headers. Failed calls are refunded.

## 6. Errors

`{"error": {"code", "message", "hint", "retryable", "docs_url", "request_id"}}`. Branch on `code`, use `hint` to correct the request,
retry only when `retryable` is true and after `Retry-After`. `402` means credits or a key's spend cap ran out: tell
your person instead of looking for another key. Some endpoints are `beta`; an endpoint that is
temporarily unavailable answers `503` and is not charged.

## Research skills in this repo

Discovery and trends: `viral-outlier-finder`, `trend-radar`, `tiktok-trend-scan`, `hashtag-research`,
`music-trend-tracker`, `cross-platform-digest`. Listening and research: `brand-mention-scan`,
`reddit-pain-point-miner`, `subreddit-research`, `comment-mining`, `youtube-transcript-research`,
`app-review-insights`, `launch-buzz-tracker`, `telegram-channel-monitor`. Competitors and creators:
`competitor-ad-teardown`, `competitor-social-audit`, `influencer-shortlist`, `creator-vetting`. Growth:
`lead-signals`.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `reddit.search.posts` | `reddit_search_posts` | `GET /v1/reddit/search/posts` | 2 |
| `youtube.video.transcript` | `youtube_video_transcript` | `GET /v1/youtube/videos/{id}/transcript` | 2 |
| `reddit.subreddit.batch` | `reddit_subreddit_batch` | `POST /v1/reddit/subreddits/batch` | 5 |
