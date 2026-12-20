---
name: viral-outlier-finder
description: Use when the user wants the posts or videos that beat an account's own normal performance on TikTok, YouTube, Instagram, X, Threads or Bluesky - outlier posts, breakout videos, "what went viral for @x", a swipe file of hooks - judged against that account's median, not raw view counts.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Viral Outlier Finder

Pull an account's recent posts, compute its own baseline (median views or engagement), and list the posts that beat
it by 3x or more. Then explain what the outliers have in common so the user can repeat it.

## When to use

- "Which of @duolingo's TikToks went viral this month, and why?"
- "Find MKBHD's outlier videos from the last 30 uploads"
- "Build me a swipe file of hooks from my competitor's best posts"
- Comparing several creators on how often they break out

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

1. **Get one page of recent posts per account (1 credit a page).** Aim for 20 to 40 posts; page with the cursor.

| Platform | Feed | Cursor | Primary metric |
|---|---|---|---|
| TikTok | `gs /v1/tiktok/users/{handle}/videos` | `cursor` | `stats.playCount` |
| YouTube | `gs /v1/youtube/channels/@{handle}/videos -d sort=latest` (Shorts: `/shorts`) | `after` = `nextPageToken` | `statistics.viewCount` |
| Instagram | `gs /v1/instagram/users/{username}/reels` | `cursor` | `play_count`, else `like_count` |
| X | `gs /v1/x/users/{username}/tweets` | `/tweets/next` (2 credits) | likes + replies + reposts |
| Threads | `gs /v1/threads/users/{username}/posts` | `cursor` | likes + replies |
| Bluesky | `gs /v1/bluesky/profiles/{actor}/posts -d limit=50` | `after` | likes + reposts + replies |

2. **Clean the sample.** Drop pinned posts (`isPinnedItem` on TikTok), posts under 48 hours old (still growing) and
   reposts. Keep the URL of every post for citations.

3. **Baseline and lift.** `lift = metric / median(metric)` over the cleaned sample. Outlier = lift 3x or more (use
   2x for big accounts with steady numbers). Use the median, never the mean: one viral hit drags the mean up.

4. **Optional: format lift (4 credits per account).** Groundsocial groups the same page by hook type, caption length
   and video length and reports each bucket's median against the account median:

```bash
gs /v1/prism/format-lift -d platform=tiktok -d handle=duolingo
```

5. **Look inside the top 3 to 5.** Transcript (`/v1/tiktok/videos/{id}/transcript`, 1 credit;
   `/v1/youtube/videos/{id}/transcript`, 2 credits) for the first 3 seconds of the hook, and top comments
   (`/v1/tiktok/videos/{id}/comments` or `/v1/youtube/videos/{id}/comments -d order=top`, 1 credit) for what viewers
   reacted to.

## Output

- **Outlier table:** post, date, metric, lift vs median, link. Sorted by lift.
- **Patterns:** what 2 or more outliers share (topic, hook wording, format, length, collab, sound, posting day).
- **Hooks to steal:** the opening line of each outlier, verbatim.
- **Baseline note:** sample size, median, and the date range covered, so the user knows how solid the call is.

## Worked example (run live on 2026-12-04, 2 credits)

`gs /v1/tiktok/users/duolingo/videos` returned 36 videos (2026-10-22 to 2026-12-03, median 963k plays).
Top lifts:

| Video | Plays | Lift |
|---|---|---|
| "the birthday girl is muy bonita" (Nov 11) | 17.0M | 17.6x |
| "move over stolas the og dancing owl is here" (Nov 3) | 9.9M | 10.3x |
| "so close eddy, you're a pink lafufu" (Oct 22) | 8.6M | 8.9x |
| "streak freeze? no, u freeze @ILLIT" (Nov 10) | 6.1M | 6.3x |

Pattern: the outliers ride a pop-culture moment (a meme character, a K-pop collab) with the owl mascot in it; the
product barely appears. `gs /v1/youtube/channels/@mkbhd/videos -d sort=latest` (30 videos, median 6.65M views) had
one clear outlier, "iPhone 18 Pro/Duo Impressions" at 28M (4.2x); everything else sat under 2.3x.

## Cost

About 1 credit per 30 posts per account, plus 4 for format lift and 1 to 2 per transcript or comment page. A
five-account comparison with transcripts for the top 3 of each is roughly 30 to 50 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `tiktok.user.videos` | `tiktok_user_videos` | `GET /v1/tiktok/users/{handle}/videos` | 1 |
| `youtube.channel.videos` | `youtube_channel_videos` | `GET /v1/youtube/channels/{channel}/videos` | 1 |
| `instagram.user.reels` | `instagram_user_reels` | `GET /v1/instagram/users/{username}/reels` | 1 |
| `x.user.tweets` | `x_user_tweets` | `GET /v1/x/users/{username}/tweets` | 1 |
| `threads.user.posts` | `threads_user_posts` | `GET /v1/threads/users/{username}/posts` | 1 |
| `bluesky.user.posts` | `bluesky_user_posts` | `GET /v1/bluesky/profiles/{actor}/posts` | 1 |
| `prism.format_lift.get` | `prism_format_lift_get` | `GET /v1/prism/format-lift` | up to 4 (metered) |
| `tiktok.video.transcript` | `tiktok_video_transcript` | `GET /v1/tiktok/videos/{id}/transcript` | 1 |
| `youtube.video.transcript` | `youtube_video_transcript` | `GET /v1/youtube/videos/{id}/transcript` | 2 |
| `tiktok.video.comments` | `tiktok_video_comments` | `GET /v1/tiktok/videos/{id}/comments` | 1 |
| `youtube.video.comments` | `youtube_video_comments` | `GET /v1/youtube/videos/{id}/comments` | 1 |
