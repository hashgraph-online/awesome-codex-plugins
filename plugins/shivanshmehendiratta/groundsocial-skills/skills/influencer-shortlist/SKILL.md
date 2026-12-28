---
name: influencer-shortlist
description: Use when the user wants a shortlist of creators or influencers for a niche, product or campaign across TikTok, YouTube, Instagram, X, Threads and Bluesky - finding them by topic, filtering by follower range, then checking engagement quality before outreach.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Influencer Shortlist

Find creators who actually post about a topic, filter to the follower range the user can afford, then vet the
finalists for real engagement. Ends with a ranked table ready for outreach.

## When to use

- "Find 20 sourdough creators between 10k and 500k followers"
- "Who are the micro-influencers for budgeting apps on TikTok and YouTube?"
- "Build a creator list for our launch, with engagement numbers"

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

1. **Discover by topic (metered, usually 5 to 15 credits).** Searches posts and profiles on X, Bluesky, Threads,
   YouTube and TikTok and returns creators with followers and how many matching posts they made:

```bash
gs /v1/search/creators --data-urlencode "query=sourdough baking" -d min_followers=10000 -d limit=30
gs /v1/search/creators --data-urlencode "query=budgeting app" -d sources=tiktok,youtube -d sort=followers
```

2. **Widen per platform (1 credit a page)** when the user cares about one platform:

```bash
gs /v1/tiktok/search/users --data-urlencode "q=sourdough"
gs /v1/instagram/search/profiles --data-urlencode "query=sourdough"
gs /v1/youtube/search --data-urlencode "q=sourdough tutorial" -d type=channel
gs /v1/tiktok/users/brynn_ann/similar              # lookalikes of a creator the user already likes
```

3. **Filter.** Drop brands, aggregators, inactive accounts and anyone outside the follower band. Prefer
   `matched_posts` of 2 or more: the creator posts about the topic repeatedly, not once.

4. **Vet the top 5 to 10 (metered, about 4 to 10 credits each).**

```bash
gs /v1/prism/creator-vet -d handle=brynn_ann -d platform=tiktok -d depth=2
```

   Gives engagement rate per follower, median views, posting cadence and comment-quality signals. See the
   `creator-vetting` skill for red flags.

5. **Contact routes (10 credits, only for the final list):** `gs /v1/tools/find-creator-emails -d platform=tiktok -d handle=<h>`
   returns business emails the creator lists publicly.

## Output

A table: creator, platform, link, followers, median views, engagement rate, posts per week, topic fit (1 line),
flags, and tier (micro under 100k, mid 100k to 1M, macro above). Sort by fit and engagement, not followers.

## Worked example (run live on 2026-12-04, 9 credits)

`search/creators` for "sourdough baking", 10k+ followers, returned 15 creators across TikTok and YouTube, from
@jeshastevens (TikTok, 3.5M) and Natashas_Baking (YouTube, 559k) down to @brynn_ann "TheSourdoughNerd" (TikTok,
201k) and @littleranchfamily (141k). Vetting @brynn_ann with `creator-vet` (depth 2, 4 credits): 37 recent posts,
median 15.8k views, engagement rate 0.62% per follower, about 1 post a week, posted within the last day; 39
comments read with no emoji-only, duplicate or repeat-commenter signals. Verdict: real, engaged audience, but a
low posting cadence, so a dedicated video beats a series.

## Cost

Discovery 5 to 15, each vet 4 to 10, emails 10 per creator. A 10-creator vetted shortlist is about 60 to 100
credits.

## Notes

- Follower counts are public numbers at fetch time; audience demographics are not available from public data.
- Only use contact details the creator publishes for business enquiries.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `search.creators.get` | `search_creators_get` | `GET /v1/search/creators` | up to 15 (metered) |
| `tiktok.search.users` | `tiktok_search_users` | `GET /v1/tiktok/search/users` | 1 |
| `instagram.search.profiles` | `instagram_search_profiles` | `GET /v1/instagram/search/profiles` | 1 |
| `youtube.search.videos` | `youtube_search_videos` | `GET /v1/youtube/search` | 1 |
| `tiktok.user.similar` | `tiktok_user_similar` | `GET /v1/tiktok/users/{handle}/similar` | 1 |
| `prism.creator_vet.get` | `prism_creator_vet_get` | `GET /v1/prism/creator-vet` | up to 50 (metered) |
| `tools.creator.find_emails` | `tools_creator_find_emails` | `GET /v1/tools/find-creator-emails` | up to 10 (metered) |
