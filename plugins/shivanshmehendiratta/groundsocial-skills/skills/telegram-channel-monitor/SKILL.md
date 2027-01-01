---
name: telegram-channel-monitor
description: Use when the user wants to monitor or research public Telegram channels - subscriber counts, posting cadence, views per post, keyword search inside a channel, comments on posts - for crypto and news monitoring, competitor channels, community research or OSINT on public channels.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Telegram Channel Monitor

Read public Telegram channels without an account: channel stats, recent posts with view counts, keyword search
inside a channel and post comments. Builds a channel scorecard or a keyword watch across several channels.

## When to use

- "How big is this Telegram channel and how active is it?"
- "Watch these 5 crypto channels for mentions of our token"
- "Which posts in @channel got the most views this month?"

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

1. **Channel card (1 credit).**

```bash
gs /v1/telegram/channels/durov       # title, description, subscriber_count, is_verified, is_scam, is_fake, counters
```

2. **Recent posts (1 credit per page of 20).** Page with `pagination.next_cursor` as `after`.

```bash
gs /v1/telegram/channels/durov/posts
gs /v1/telegram/channels/durov/posts -d since=2026-11-01 -d until=2026-11-30
gs /v1/telegram/channels/durov/posts --data-urlencode "q=TON"      # search inside the channel
```

   Each message has `message_id`, `date_iso`, `text`, `views`, media and forward info.

3. **Comments on a post (1 credit)** when the channel has a discussion group:
   `gs /v1/telegram/posts/comments -d url=https://t.me/durov/559`

4. **Compute.** Posts per week, median views, view rate (median views / subscribers), the top posts by views, and
   for a watch list, every post matching the keywords with link and views.

## Output

- **Scorecard** per channel: subscribers, verified/scam flags, posts per week, median views, view rate, last post.
- **Top posts** by views with links and dates.
- **Keyword hits** (for a watch): channel, date, views, the matching line, link.

## Worked example (run live on 2026-12-04, 2 credits)

@durov: 9,810,701 subscribers, verified, not flagged scam or fake. The latest 20 posts span 18 days (about 7.6 posts
a week) with a median of 2.33M views, a view rate of about 24% of subscribers per post; the most viewed recent
post had 2.96M views.

## Cost

1 credit per call. A weekly scorecard for 10 channels (card plus one page each) is 20 credits.

## Notes

- Public channels only. Private groups and chats are not readable.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `telegram.channel.get` | `telegram_channel_get` | `GET /v1/telegram/channels/{handle}` | 1 |
| `telegram.channel.posts` | `telegram_channel_posts` | `GET /v1/telegram/channels/{handle}/posts` | 1 |
| `telegram.post.comments` | `telegram_post_comments` | `GET /v1/telegram/posts/comments` | 1 |
