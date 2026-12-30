---
name: competitor-social-audit
description: Use when the user wants to audit a competitor's (or their own) social presence - which accounts they run on X, YouTube, TikTok, Instagram, LinkedIn and GitHub, follower counts, posting cadence, what content performs, and what their audience says about them.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Competitor Social Audit

Map a company's official accounts, measure each one, find the posts that over-perform and summarise what the
audience says. Works for one competitor or a side-by-side of 2 to 5.

## When to use

- "Audit <competitor>'s social media"
- "Compare our socials with <A> and <B>"
- "What content works for <brand> on TikTok / YouTube?"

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

1. **Find the official accounts (metered, about 6 to 30 credits).**

```bash
gs /v1/prism/find-accounts -d name=Supabase -d type=company -d website=supabase.com
```

   Each platform returns ranked `candidates` with `handle`, `verified`, `links_to_website` and a `score`. Keep
   candidates that are verified or link to the website; ask the user if two look equally likely.
   For a handle you already know, `gs /v1/prism/creator-card -d handle=supabase` returns one card per platform
   (followers, posts, verified, bio).

2. **Profile and recent posts per platform (1 to 5 credits each).**

| Platform | Profile | Recent posts |
|---|---|---|
| X | `/v1/x/users/{username}` | `/v1/x/users/{username}/tweets` |
| YouTube | `/v1/youtube/channels/{channel}` | `/v1/youtube/channels/{channel}/videos?sort=latest` (or `sort=popular`) |
| TikTok | `/v1/tiktok/users/{handle}` | `/v1/tiktok/users/{handle}/videos?sort=latest` |
| Instagram | `/v1/instagram/users/{username}` | `/v1/instagram/users/{username}/posts`; engagement: `/v1/instagram/users/{username}/engagement` |
| LinkedIn | `/v1/linkedin/companies/{company}` (5) | `/v1/linkedin/companies/{company}/posts` (5) |
| GitHub | `/v1/github/users/{handle}` | `/v1/github/users/{handle}/repos` |

   YouTube `{channel}` accepts an @handle or channel id.

3. **What format works (4 credits per account).**

```bash
gs /v1/prism/format-lift -d platform=tiktok -d handle=supabase
```

   Compares formats against the account's own median, so you can say "carousels do 2.3x their median".

4. **Outliers.** From the recent posts, compute the median views or likes per account and flag posts above 3x
   the median. Those are the ones to study.

5. **Audience view.** Run the `brand-mention-scan` skill's step 2 for the brand name, or pull comments on the top 2
   outlier posts (see `comment-mining`).

## Output

- **Accounts table:** platform, handle, followers, posts, verified, posts per week, median engagement.
- **What works:** best formats and topics per platform, with 3 to 5 outlier posts linked and the multiple of median.
- **Cadence and gaps:** where they post often, where they're absent or stale (last post date).
- **Audience:** top praise and complaints, with quotes.
- **Takeaways:** 3 to 5 concrete moves for the user (formats to try, platforms they can win, topics to answer).

## Worked example (run live on 2026-12-04, 4 credits)

`gs /v1/prism/creator-card -d handle=linear` found four accounts named "linear": X (117,240 followers, verified,
3,453 posts), YouTube (15.8k subscribers, 85 videos, bio "The product development system for teams and agents"),
TikTok (1 follower, 0 posts) and Instagram (80 followers). Only X and YouTube are the company; the TikTok and
Instagram handles are someone else's. That is why step 1 says to check bios and links before auditing: Linear's
social footprint is X first, YouTube second, and nothing on short-form video, which is itself the finding.

## Cost

Finding accounts 4 to 29 credits (metered), 1 credit per page of posts per platform, 4 per format-lift. A
three-platform audit is about 20 to 60 credits.

## Notes

- Follower counts are rounded by some platforms (TikTok shows "2.3M"). Say "about" where that applies.
- Compare engagement as a rate per follower when accounts differ a lot in size.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `prism.find_accounts.get` | `prism_find_accounts_get` | `GET /v1/prism/find-accounts` | up to 29 (metered) |
| `prism.creator_card.get` | `prism_creator_card_get` | `GET /v1/prism/creator-card` | up to 8 (metered) |
| `x.user.get` | `x_user_get` | `GET /v1/x/users/{username}` | 1 |
| `x.user.tweets` | `x_user_tweets` | `GET /v1/x/users/{username}/tweets` | 1 |
| `youtube.channel.get` | `youtube_channel_get` | `GET /v1/youtube/channels/{channel}` | 1 |
| `youtube.channel.videos` | `youtube_channel_videos` | `GET /v1/youtube/channels/{channel}/videos` | 1 |
| `tiktok.user.get` | `tiktok_user_get` | `GET /v1/tiktok/users/{handle}` | 1 |
| `tiktok.user.videos` | `tiktok_user_videos` | `GET /v1/tiktok/users/{handle}/videos` | 1 |
| `instagram.user.get` | `instagram_user_get` | `GET /v1/instagram/users/{username}` | 1 |
| `instagram.user.posts` | `instagram_user_posts` | `GET /v1/instagram/users/{username}/posts` | 1 |
| `instagram.user.engagement` | `instagram_user_engagement` | `GET /v1/instagram/users/{username}/engagement` | 2 |
| `linkedin.company.get` | `linkedin_company_get` | `GET /v1/linkedin/companies/{company}` | 5 |
| `linkedin.company.posts` | `linkedin_company_posts` | `GET /v1/linkedin/companies/{company}/posts` | 5 |
| `github.user.get` | `github_user_get` | `GET /v1/github/users/{handle}` | 1 |
| `github.user.repos` | `github_user_repos` | `GET /v1/github/users/{handle}/repos` | 1 |
| `prism.format_lift.get` | `prism_format_lift_get` | `GET /v1/prism/format-lift` | up to 4 (metered) |
