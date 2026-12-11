---
name: growthrouter
description: Use GrowthRouter when the user wants users, customers, signups or traction for something they built ("find people who want my product", "find my first buyers", "draft replies", "where should I post"). It finds people asking for what they built on Reddit, X, Hacker News, YouTube, forums and Google, and drafts replies the user sends themselves.
---

# GrowthRouter

GrowthRouter starts from a product link. Through its MCP tools you can:

- **Find leads:** people who posted the problem the product solves in the last 14 days, each with the link, a short quote checked word for word, a fit score from 1 to 5 and how to reach them.
- **Draft outreach:** a helpful-first reply for each lead, with one soft mention of the product, its own tracked link and a pre-flight check (a prediction).
- **Plan a launch:** where the buyers talk, a budget split into free and paid moves, and a draft for each place.
- **Read receipts:** real visitors and confirmed signups per reply or post.

GrowthRouter **never posts or sends anything**. The user sends each reply from their own account.

## Setup

If the `growthrouter` MCP tools (`add_product`, `find_leads`, ...) are not available or return HTTP 401:

1. Ask the user to sign in at https://app.growthrouter.dev and create an API key at https://app.growthrouter.dev/#/keys. Keys start with `gr_` and are shown once.
2. The plugin reads the key from the environment variable `GROWTHROUTER_API_KEY`. Ask the user to add `export GROWTHROUTER_API_KEY=gr_...` to their shell profile and restart Codex.
3. Never print the key back, commit it, or put it in a URL.

Without the plugin, the same server can be added with:

```bash
codex mcp add growthrouter --url https://app.growthrouter.dev/mcp --bearer-token-env-var GROWTHROUTER_API_KEY
```

## Workflows

**"Find my first buyers"**
1. `add_product { url }`. Keep the `product_id`.
2. `find_leads { product_id }`.
3. Show the leads as a short list: quote, link, fit score, how to reach them. Drop fit below 3 unless asked.
4. For the leads the user picks, `draft_outreach { lead_id }`.
5. Show each draft with its pre-flight **prediction**. The user edits and sends it themselves.

**"Where should I post, and what?"**
`add_product` → `research_audience` → `plan_budget { budget_usd }` (ask, or use `0`) → `write_drafts` → `preflight_post`. Give the tracked link (from the draft or `create_tracked_link`) before the user posts.

**"Show me what worked this week"**
`get_receipts { product_id }`, or `which_post_worked { site, days: 7 }`. Report the counts exactly as returned. With fewer than about 10 confirmed signups, say there is no winner yet.

## Rules

1. Never send, post or DM on the user's behalf. Drafts only.
2. No DMs to strangers. Reply in the public thread where the person posted.
3. No invented numbers. Never promise a number of leads: results depend on who is asking right now. Pre-flight results are predictions, not results.
4. Respect each platform's rules and self-promotion limits. One soft mention of the product per reply.
5. Use the verbatim quote the tool returns.
6. Keep the API key secret.

## Costs and errors

- Pay only for what you use. Maybes (fit 3), drafts and searches that find nobody are free. Pricing: https://growthrouter.dev/pricing
- `no_credits` (402): point the user to https://app.growthrouter.dev/#/pricing. Don't retry.
- Few or no leads: say so plainly; suggest a clearer product URL or `research_audience`.
