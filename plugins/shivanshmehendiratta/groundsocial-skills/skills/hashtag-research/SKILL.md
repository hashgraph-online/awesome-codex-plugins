---
name: hashtag-research
description: Use when the user wants to research a hashtag or pick hashtags on TikTok, Instagram or YouTube - how big a tag is, what top posts under it look like, which tags appear alongside it, and which niche tags to use instead of the saturated ones.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Hashtag Research

Size a hashtag, read the posts that rank under it, count the tags used alongside it, and recommend a mix of broad
and niche tags for the user's next posts.

## When to use

- "Is #booktok worth using, and what else should I tag?"
- "What hashtags do top fitness reels use?"
- "Find niche hashtags for handmade jewelry on TikTok and Instagram"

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

1. **Size the tag (1 credit each).**

```bash
gs /v1/tiktok/hashtags/booktok              # challengeInfo.statsV2: videoCount, viewCount
gs /v1/tiktok/hashtags/booktok/videos       # ~30 top videos under the tag (cursor for more)
gs /v1/instagram/search/hashtag -d hashtag=booktok -d media_type=reels   # top posts (cursor for more)
gs /v1/youtube/hashtags/booktok             # YouTube videos with the tag
```

2. **Co-occurring tags.** From each post take the tags (TikTok `textExtra[].hashtagName`, Instagram caption
   `#words`, YouTube title and description) and count them. Tags that appear on many top posts are the real
   neighbours of the topic.

3. **Size the candidates.** For the 5 to 10 most common neighbours, call `/v1/tiktok/hashtags/{name}` to get
   their counts. Sort into broad (tens of millions of videos), mid and niche.

4. **What wins under the tag.** Median and top plays/likes of the posts read, posting dates (are top posts fresh or
   years old?), formats and hooks. Old top posts mean a saturated tag that's hard to rank in.

5. **Optional:** `gs /v1/tiktok/search/suggestions -d q=booktok` (1 credit) for what people type next, and the
   TikTok trending hashtags board (see `trend-radar`) to check whether a tag is rising.

## Output

- **Tag card:** videos, views, median and top engagement of top posts, date range of top posts.
- **Neighbour tags** with counts, grouped broad / mid / niche.
- **Recommended set:** 1 broad, 2 to 3 mid, 2 to 3 niche tags, with the reason.
- **What top posts do:** 3 patterns with example links.

## Worked example (run live on 2026-12-04, 3 credits)

**#booktok on TikTok:** 90.2M videos and 570B views. The 30 top videos under the tag had a median of 426k plays
(max 58.3M) and dates from 2022-09-06 to today, so the tag's top grid is crowded with old hits. Tags used with it:
#bookworm, #bookish, #bookrecommendations and #bookrecs (4 each), #fyp (3), #booktokchallenge, #thrillerbooks and
#tbr (2 each). **Instagram** `search/hashtag` for booktok returned reels whose captions pair it with #bookstagram,
#bookworm and #bookrecommendations. Recommendation for a new thriller-books account: #booktok plus
#thrillerbooks, #bookrecs and #tbr rather than #fyp.

## Cost

1 credit per tag or page. A full pass (one tag, top posts on two platforms, 8 neighbour sizes) is about 12 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `tiktok.hashtag.get` | `tiktok_hashtag_get` | `GET /v1/tiktok/hashtags/{name}` | 1 |
| `tiktok.search.hashtag` | `tiktok_search_hashtag` | `GET /v1/tiktok/hashtags/{name}/videos` | 1 |
| `instagram.search.hashtag` | `instagram_search_hashtag` | `GET /v1/instagram/search/hashtag` | 1 |
| `youtube.search.hashtag` | `youtube_search_hashtag` | `GET /v1/youtube/hashtags/{tag}` | 1 |
| `tiktok.search.suggestions` | `tiktok_search_suggestions` | `GET /v1/tiktok/search/suggestions` | 1 |
