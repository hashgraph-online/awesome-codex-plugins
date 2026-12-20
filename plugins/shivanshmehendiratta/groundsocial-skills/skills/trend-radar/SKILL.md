---
name: trend-radar
description: Use when the user wants to know what is trending right now across platforms - Google Trends daily searches, TikTok hashtags, YouTube trending, Bluesky and X trends - or whether a specific topic is rising, peaking or fading, for content planning, newsjacking or market timing.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Trend Radar

One pass over the trend boards of Google, TikTok, YouTube, Bluesky and X, merged into a short list of what is
moving today, plus a direction check (rising, peaking, fading) for any topic the user cares about.

## When to use

- "What's trending in the US today?"
- "Give me a morning trend brief for content ideas"
- "Is 'Spotify Wrapped' still rising or already over?"
- "Is this topic early on TikTok compared with Google?"

## Setup

This skill reads public data through the [Groundsocial](https://groundsocial.dev) API.

- **MCP connected?** If tools named like `reddit_search_posts` or `prism_mentions_get` are available, the
  Groundsocial MCP server (`https://api.groundsocial.dev/mcp`) is connected. Call the MCP tool listed for each
  call in the Endpoints table at the end, with the same parameters.
- **Otherwise use REST.** Needs `GROUNDSOCIAL_API_KEY` (100 free credits at
  https://groundsocial.dev/app/sign-in?new=1), set by the user as an environment variable, never in repo files.
  Agent signup only with the user's explicit OK; see the `groundsocial-api` skill. Define:

```bash
gs() { curl -sS -G "https://api.groundsocial.dev$1" -H "Authorization: Bearer $GROUNDSOCIAL_API_KEY" "${@:2}"; }
# usage: gs /v1/reddit/search/posts --data-urlencode "q=my product" -d sort=top -d t=week
```

Errors come back as `{"error": {"code", "message", "hint", "retryable"}}`. Use the `hint` to correct the request;
failed calls are not charged. Tell the user before a run that will cost more than about 200 credits.

## Workflow

1. **Pull the boards (about 8 credits for all five).**

```bash
gs /v1/googletrends/trending -d location=US -d hours=24 -d limit=20     # 3 credits: search_volume, increase_percentage, trend_breakdown
gs /v1/tiktok/trending/hashtags -d country=US -d period=7               # 1 credit: publishCnt, views, 7-day popularityCurve
gs /v1/youtube/trending/videos -d region=US                             # 2 credits (category= for gaming, music...)
gs /v1/bluesky/trends -d limit=15                                       # 1 credit: postCount, status hot/cooling/stale
gs /v1/x/trends/tweets                                                  # 1 credit
```

   Optional: `gs /v1/prism/trend-board -d country_code=US -d period=7` (metered, up to 30) merges TikTok hashtags,
   songs and creators into one board.

2. **Merge and de-duplicate.** The same story shows up under different names ("monterrey vs guadalajara",
   "chivas"). Group by story, list which boards it appears on, and keep the best scale number per board.

3. **Direction for a topic (3 credits each).**

```bash
gs /v1/googletrends/explore --data-urlencode "keywords=spotify wrapped,apple music replay" -d location=US -d timeframe=past_30_days  # 0-100 interest
gs /v1/googletrends/rising --data-urlencode "keyword=spotify wrapped" -d location=US           # rising related queries
gs /v1/prism/earliness --data-urlencode "term=spotify wrapped"                   # which platform picked it up first (metered, up to 25)
```

   TikTok's `popularityCurve` (0 to 100 over 7 days) shows direction without any extra call.

4. **Filter for the user.** Keep the trends that fit their niche or audience; drop sports scores and news they
   can't credibly join.

## Output

- **Top moves today:** 5 to 10 stories, each with the boards it is on, scale, direction and one link.
- **For your niche:** 2 to 4 trends the user can act on, with an angle each.
- **Watch list:** early signals on one board only.
- Date, time (UTC) and country of the snapshot.

## Worked example (run live on 2026-12-04 around 06:30 UTC, US, 7 credits)

- **Google Trends (24h):** sports dominated: "monterrey - guadalajara" (200k searches, +1000%), "kc standings nfl"
  (500k), "lil wayne" (100k), "supreme court vaccines" (20k).
- **TikTok hashtags (7 days):** #spotifywrapped at #1 (124k posts, 207M views) with its curve going 1, 0, 1, 5, 16,
  39, 100 over the week, so still climbing; #lunchinmycity at #2 (117k posts).
- **Bluesky:** "Bluesky Wrapped 2026" (8,798 posts) and "Avengers: Doomsday surprise characters reported" (3,061).
- **YouTube trending (default category):** official music videos, e.g. "Mollie Elizabeth - Kiss The Ring" (1.3M).

Read: year-end "Wrapped" content is the cross-platform moment this week; it was peaking on TikTok and Bluesky at
the same time.

## Cost

About 8 credits for the five boards; 3 per Google Trends topic check. A daily brief with three topic checks is
about 17 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `googletrends.trending.get` | `googletrends_trending_get` | `GET /v1/googletrends/trending` | 3 |
| `tiktok.hashtags.popular` | `tiktok_hashtags_popular` | `GET /v1/tiktok/trending/hashtags` | 1 |
| `youtube.videos.trending` | `youtube_videos_trending` | `GET /v1/youtube/trending/videos` | 2 |
| `bluesky.trends.get` | `bluesky_trends_get` | `GET /v1/bluesky/trends` | 1 |
| `x.trends.tweets` | `x_trends_tweets` | `GET /v1/x/trends/tweets` | 1 |
| `prism.trend_board.get` | `prism_trend_board_get` | `GET /v1/prism/trend-board` | up to 30 (metered) |
| `googletrends.explore.get` | `googletrends_explore_get` | `GET /v1/googletrends/explore` | 3 |
| `googletrends.rising.get` | `googletrends_rising_get` | `GET /v1/googletrends/rising` | 3 |
| `prism.earliness.get` | `prism_earliness_get` | `GET /v1/prism/earliness` | up to 25 (metered) |
