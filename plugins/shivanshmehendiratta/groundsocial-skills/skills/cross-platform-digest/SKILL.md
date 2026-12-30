---
name: cross-platform-digest
description: Use when the user wants one digest of what is being said about a topic everywhere at once - Reddit, X, Bluesky, Threads, TikTok, YouTube, Hacker News, Pinterest and more - for a weekly roundup, newsletter research, market scan or "catch me up on <topic>".
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Cross-Platform Digest

Run one search across many platforms, merge the results into one ranked list with engagement, and write a digest:
the biggest posts, the themes, and what each platform's crowd thinks.

## When to use

- "Catch me up on Claude Code skills this week"
- "Weekly digest of what people say about Rust in 2026"
- "Research pack for my newsletter on AI agents"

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

1. **One merged search (metered, charged per platform that answered at its own price, usually 6 to 20 credits).**

```bash
gs /v1/search/everywhere --data-urlencode "query=claude code skills" \
  -d platforms=reddit,bluesky,threads,youtube,hackernews,tiktok -d since=2026-11-20 -d limit=40 -d max_per_platform=6
gs /v1/search/everywhere --data-urlencode "keywords=claude code skills,agent skills,skills.sh" -d sort=engagement   # up to 5 queries in one call
```

   Each row has `platform`, `url`, `title`/`text`, `author`, `created_at`, `likes`, `comments`, `shares`, `views`.
   `by_platform` gives counts; a slow platform is listed in `timed_out` and not charged. `include=native` adds each
   platform's own object. X is supported too; add it when the user needs it.

2. **Discussion with comments (metered, up to 10):**
   `gs /v1/search/forums --data-urlencode "query=claude code skills" -d timeframe=week -d comments=5` returns Reddit,
   HN and Stack Overflow threads with their top comments.

3. **Open the 3 to 5 biggest items** for substance: Reddit thread (`/v1/reddit/posts/{id}`, 1 credit), YouTube
   transcript (`/v1/youtube/videos/{id}/transcript`, 2 credits), TikTok transcript (1 credit).

4. **Write the digest.** Group by theme, not by platform. Note where platforms disagree (developers on HN vs
   creators on TikTok).

## Output

- **Top items:** 10 rows: platform, title or first line, engagement, date, link.
- **Themes:** 3 to 5, each with 2 linked examples from different platforms.
- **By platform:** one line each on the tone and who is talking.
- **Worth reading in full:** 2 or 3 links.

## Worked example (run live on 2026-12-04, 7 credits)

"claude code skills" since Nov 20 on six platforms: 108 results (Reddit 18, Bluesky 25, Threads 6, YouTube 22, HN
22, TikTok 15). Themes:
- **Curated skill lists:** "10 Claude Code skills and repos I keep coming back to" (r/ClaudeCode, 102 upvotes),
  "What is that God-tier Claude skill that you would reinstall" (r/ClaudeAI, 227 upvotes, 33 comments), YouTube "The
  25 Best Free Claude Plugins" (60k views).
- **Design skills** to stop sites looking vibe-coded: YouTube (22k views), a Threads post (327 likes), TikTok.
- **Skills delivered over MCP:** several Bluesky and Threads posts on MCP servers being able to bundle skills.
- **Biggest single item:** a TikTok on Claude Code plugins and token limits (366k views, 22.4k likes).

## Cost

Usually 6 to 20 credits per merged search, plus 1 to 2 per item opened. A weekly digest is about 20 to 30 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `search.everywhere.get` | `search_everywhere_get` | `GET /v1/search/everywhere` | up to 20 (metered) |
| `search.forums.get` | `search_forums_get` | `GET /v1/search/forums` | up to 10 (metered) |
| `reddit.post.get` | `reddit_post_get` | `GET /v1/reddit/posts/{id}` | 1 |
| `youtube.video.transcript` | `youtube_video_transcript` | `GET /v1/youtube/videos/{id}/transcript` | 2 |
