---
name: app-review-insights
description: Use when the user wants to know what users say about a mobile app in App Store and Google Play reviews - complaints, praise, bugs after an update, pricing anger, feature requests, rating trends - for their own app or a competitor's.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# App Review Insights

Pull recent reviews from the App Store and Google Play, split them by stars, and turn the 1 and 2 star reviews into
a ranked list of problems (with quotes) and the 4 and 5 star ones into what to protect.

## When to use

- "What are people complaining about in Duolingo's reviews?"
- "Did our last update break something? Check the reviews"
- "Compare reviews of our app and <competitor>"
- Finding feature requests and pricing objections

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

1. **Get the store ids.** Ask, or look them up (2 credits each):

```bash
gs /v1/appstore/apps/search --data-urlencode "query=duolingo"      # trackId, e.g. 570060128
gs /v1/googleplay/apps/search --data-urlencode "query=duolingo"    # package, e.g. com.duolingo
```

   Pick the main app, not a sister app from the same developer (Duolingo has several).

2. **Pull reviews (2 credits per call, up to 500 reviews).**

```bash
gs /v1/appstore/apps/570060128/reviews -d depth=100 -d country=US
gs /v1/googleplay/apps/com.duolingo/reviews -d depth=100
gs /v1/appstore/apps/570060128/reviews -d rating=1 -d depth=100        # only 1-star
gs /v1/googleplay/apps/com.duolingo/reviews -d since=2026-11-20        # since an update
```

   App Store rows: `rating`, `title`, `content`, `updated`. Google Play rows: `score`, `text`, `at`,
   `reviewCreatedVersion`, `thumbsUpCount`, `replyText` (whether the developer answered).

3. **Optional summary (metered, 4 to 15 credits):** `gs /v1/prism/app-reviews -d app_store_id=570060128 -d google_play_id=com.duolingo`
   returns per-store average, star distribution and weekly velocity. Pass ids rather than `title`, so it doesn't
   pick a sister app.

4. **Code the reviews.** Tag each low-star review with one issue (bug/crash, pricing/paywall, ads, billing/trial,
   UX change, missing feature, content). Count per tag, note app versions on Google Play, keep the best quote.

## Output

- **Rating mix** per store for the sample (and the date range).
- **Top problems** ranked by count, each with 1 or 2 verbatim quotes and the store.
- **Since the last update:** anything new in the newest version.
- **What people love:** 3 themes from 5-star reviews.
- **Fix list:** the 3 changes that would move the most 1-star reviews.

## Worked example (run live on 2026-12-04, 4 credits)

Duolingo, US, 60 newest reviews per store. App Store: 27 five-star, 14 one-star. Google Play: 44 five-star, 3
one-star (Play skews positive). The 1 and 2 star reviews cluster into:
- **Billing and trials:** "Canceled my 7 day free trial, but didn't go through. Was charged for an entire year."
  and "Free trial with a reminder before you are charged did not happen." (both stores)
- **Gamification fatigue:** "I want to practice Spanish, not sift through countless screens about chests and xp
  and timer boosts", "Too much fluff".
- **Latest update won't open** (several App Store reviews, one in Russian about iPad).
- **Price and ads:** "$16.99 a month? Couldn't be me", "ads popping up after every lesson".
- **The app icon:** a surprising number of 1-star reviews are about Duolingo changing its icon.

## Cost

2 credits per store call, so 4 credits for both stores; add 2 per extra filter (1-star only, since a date).

## Notes

- The App Store no longer publishes app version or helpful votes on reviews; Google Play still does.
- Reviews are not translated; say which languages you left out.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `appstore.app_search.get` | `appstore_app_search_get` | `GET /v1/appstore/apps/search` | 2 |
| `googleplay.app_search.get` | `googleplay_app_search_get` | `GET /v1/googleplay/apps/search` | 2 |
| `appstore.app_reviews.get` | `appstore_app_reviews_get` | `GET /v1/appstore/apps/{app_id}/reviews` | 2 |
| `googleplay.app_reviews.get` | `googleplay_app_reviews_get` | `GET /v1/googleplay/apps/{app_id}/reviews` | 2 |
| `prism.app_reviews.get` | `prism_app_reviews_get` | `GET /v1/prism/app-reviews` | up to 15 (metered) |
