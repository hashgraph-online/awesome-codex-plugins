---
name: lead-signals
description: Use when the user wants to find people who are actively looking for a product like theirs right now - "looking for a tool", "alternative to <competitor>", "recommend a ..." posts and comments on Reddit, Bluesky, Hacker News, X and Threads - as a list of warm leads with the context needed to reply helpfully.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Lead Signals

Find public posts where someone is asking for a recommendation, comparing tools or leaving a competitor, score them
by buying intent and freshness, and hand back a short list with the context for a genuinely helpful reply.

## When to use

- "Find people on Reddit looking for a Brandwatch alternative"
- "Who's asking for an invoicing tool recommendation this week?"
- "Daily list of high-intent posts for our product category"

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

1. **Write intent queries.** Combine the category or competitor with intent phrases: "alternative to X", "X vs",
   "switching from X", "recommend a <category> tool", "looking for <category>", "X too expensive". 3 to 6 queries.

2. **Search where people ask (1 to 2 credits a call).**

```bash
gs /v1/reddit/search/posts --data-urlencode "q=alternative to Brandwatch" -d sort=relevance -d t=month -d is_self=true
gs /v1/reddit/search/posts --data-urlencode "q=social listening tool" -d subreddit=SaaS -d sort=new -d match=exact   # newest first: keep sort=new inside one subreddit
gs /v1/reddit/search/comments --data-urlencode "q=brandwatch alternative" -d t=month                       # asks buried in comments
gs /v1/bluesky/search/posts --data-urlencode "q=social listening recommend" -d sort=latest -d limit=50
gs /v1/threads/search/posts --data-urlencode "q=brandwatch alternative" -d sort=recent
gs /v1/hackernews/search --data-urlencode "q=brandwatch alternative" -d sort=date
```

   Or one call across platforms: `gs /v1/search/everywhere --data-urlencode "keywords=brandwatch alternative,social listening tool" -d since=2026-11-01 -d sort=date`
   (metered, charged per platform that answered).

3. **Commenters on a competitor's posts (metered, up to 60 credits):**
   `gs /v1/prism/comment-leads --data-urlencode "query=brandwatch" -d platform=reddit` finds comments with buying or
   switching intent under posts about a topic.

4. **Score each hit.** High: asks for a tool now, names a budget or a competitor they're leaving, posted in the last
   14 days, thread still open. Medium: comparing options, no urgency. Drop: vendor posts, listicles, job posts,
   locked or archived threads.

## Output

A table sorted by score: platform, link, date, who (role or company if stated), the ask in one line (verbatim),
competitors named, intent score, and a suggested reply angle (answer the question first; mention the product only
if it fits and say you make it).

## Worked example (run live on 2026-12-04, 3 credits)

"alternative to Brandwatch", Reddit, text posts, past year, 25 results. High-intent hits included "best Brandwatch
alternative?" (r/SocialMediaSchedulers), "What is a good alternative to Brandwatch?" (r/SocialMediaScheduling, 23
comments), "What trademark and brand monitoring tools are worth using for a small business?" (r/ecommerce, Oct 15,
17 comments) and "tools for monitoring brand mentions? choosing which brand mentions you should reply to?"
(r/DigitalMarketing, Nov 4, 29 comments). Noise to drop: an opt-out guide, vendor comparison posts and a watch
subreddit that matched "brand" and "watch". Bluesky (`sort=latest`) returned mostly older recommendation posts for
"social listening", so for this category Reddit is the place to look.

## Cost

1 to 2 credits per search. A daily sweep of 5 queries on 3 platforms is about 15 to 25 credits.

## Notes

- Be a good citizen: reply only where you can help, disclose that you make the product, follow each subreddit's
  self-promotion rules (see `subreddit-research`), and never DM people who didn't ask.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `reddit.search.posts` | `reddit_search_posts` | `GET /v1/reddit/search/posts` | 2 |
| `reddit.search.comments` | `reddit_search_comments` | `GET /v1/reddit/search/comments` | 2 |
| `bluesky.search.posts` | `bluesky_search_posts` | `GET /v1/bluesky/search/posts` | 1 |
| `threads.search.posts` | `threads_search_posts` | `GET /v1/threads/search/posts` | 1 |
| `hackernews.search.stories` | `hackernews_search_stories` | `GET /v1/hackernews/search` | 1 |
| `search.everywhere.get` | `search_everywhere_get` | `GET /v1/search/everywhere` | up to 20 (metered) |
| `prism.comment_leads.get` | `prism_comment_leads_get` | `GET /v1/prism/comment-leads` | up to 60 (metered) |
