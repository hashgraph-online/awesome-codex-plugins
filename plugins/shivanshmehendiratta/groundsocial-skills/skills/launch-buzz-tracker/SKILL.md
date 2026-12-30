---
name: launch-buzz-tracker
description: Use when the user wants to know how a product launch, release, Show HN, Product Hunt day or announcement was received - Hacker News threads and comment sentiment, Reddit and Bluesky echo, GitHub stars and releases - for their own launch or a competitor's.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Launch Buzz Tracker

Measure how a launch landed: the Hacker News threads and what commenters said, the Reddit and Bluesky echo over the
same window, and the GitHub repo's releases. Ends with a one-page launch report.

## When to use

- "How did the Ladybird alpha launch go on HN and Reddit?"
- "Track the reaction to our launch this week"
- "What did people complain about in our competitor's Show HN?"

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

1. **One call for the overview (metered, usually 8 to 20 credits).**

```bash
gs /v1/prism/launch-echo --data-urlencode "query=Ladybird browser" -d repo=LadybirdBrowser/ladybird -d threads=2
gs /v1/prism/launch-echo -d query=Ghostty -d date_from=2026-11-01 -d date_to=2026-11-30
```

   Returns `hackernews` (story count, points, top threads with `top_comments` and `comment_sentiment`), `reddit` and
   `bluesky` (post count, engagement, lexicon sentiment, top posts) and `repo` (GitHub repo and latest releases;
   on its own: `gs /v1/github/repos/LadybirdBrowser/ladybird/releases`, 1 credit).
   The default window is the last 30 days.

2. **Check relevance.** Search matches the name, so a generic name pulls in unrelated posts. Use a specific
   query ("Ladybird browser", not "Ladybird") and drop rows that only mention the product in passing.

3. **Go deeper on the big threads (1 credit each).**

```bash
gs /v1/hackernews/items/<id>/comments                          # full HN comment tree
gs /v1/reddit/posts/1y3nsqm -d sort=top -d limit=100           # the Reddit launch thread
gs /v1/reddit/search/posts --data-urlencode "q=ladybird browser" -d sort=top -d t=week   # 2 credits
```

4. **Read the comments for substance.** Group into: what impressed people, objections and doubts, comparisons
   named, feature requests, and questions left unanswered (reply candidates for the launch team).

## Output

- **Scorecard:** HN stories and points, Reddit posts and engagement, Bluesky posts, GitHub stars and the release.
- **Top threads** with links, points and comment counts.
- **What people said:** 3 to 5 themes with verbatim quotes, positive and negative.
- **Follow-ups:** unanswered questions and the threads worth replying in.

## Worked example (run live on 2026-12-04, 8 credits)

`launch-echo` for "Ladybird browser" with the GitHub repo:
- **Hacker News:** 2 stories, 178 points. Ars Technica's "Ladybird browser's first downloadable alpha is
  surprisingly capable" (89 points, 95 comments, comment sentiment 18 positive / 13 negative / 49 neutral) and The
  Register's alpha story (89 points). The top comments are about the project's politics policy, not the browser.
- **Reddit:** 34 posts, 16,151 engagement; the launch thread "Ladybird Browser drops its Alpha release - now
  available on Linux" in r/linux had 1,238 upvotes and 353 comments.
- **Bluesky:** 49 posts, mostly neutral; people posting their first installs.
- **GitHub:** 70,319 stars; latest release 2026.49.0 (alpha) with passkeys, camera support and OPFS.

Note: a few Reddit rows were memes that mention the name, which is why step 2 matters.

## Cost

8 to 20 credits for the overview, 1 to 2 per extra thread or search. A full report is usually under 30 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `prism.launch_echo.get` | `prism_launch_echo_get` | `GET /v1/prism/launch-echo` | up to 20 (metered) |
| `github.repo.releases` | `github_repo_releases` | `GET /v1/github/repos/{owner}/{repo}/releases` | 1 |
| `hackernews.story.comments` | `hackernews_story_comments` | `GET /v1/hackernews/items/{id}/comments` | 1 |
| `reddit.post.get` | `reddit_post_get` | `GET /v1/reddit/posts/{id}` | 1 |
| `reddit.search.posts` | `reddit_search_posts` | `GET /v1/reddit/search/posts` | 2 |
