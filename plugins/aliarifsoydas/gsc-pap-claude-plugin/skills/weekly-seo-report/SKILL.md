---
name: weekly-seo-report
description: Build a weekly or monthly SEO report from the user's own Google Search Console and GA4 data. Use when someone asks for a weekly SEO report, a Search Console summary, an SEO health check, a client report, or "what changed on my site this week".
---

# Weekly SEO report

Turns the last complete week of Search Console data into a short report: what moved, why, and what to do next. Every figure comes from a tool call; never estimate one.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`). If its tools are missing, say so and point to https://gscpap.com/integrations.

## Before you start

1. Call `list_sites` and match the site the user named. If several could match, ask which one. Use the `site_url` exactly as returned (`sc-domain:example.com` and `https://example.com/` are different properties).
2. Set the window: the 7 days ending 3 days before today, against the 7 days before them. Newer Search Console days are still filling in and look like a drop. For a monthly report use 28 days against the prior 28.

## Collect

Run these in parallel where the client allows it:

| Section | Tool | Notes |
| --- | --- | --- |
| Headline numbers | `get_performance_overview`, once per window | Clicks, impressions, CTR, position |
| Movers | `compare_periods` with `dimensions=["query"]`, then `["page"]` | Sort by change in clicks, not percent |
| Quick wins | `find_quick_wins` | Keep the top 5 by impressions |
| Decay | `find_content_decay` | Use a longer window here (28 days or more); a week is too noisy |
| AI features | `get_performance_overview` with `scope="generativeAi"` | Clicks and impressions only; there is no position |
| Organic conversions | `ga4_conversions_by_source` | Only if `list_ga4_properties` has a property for the site |
| Speed | `pagespeed_field_data` for the top 3 pages | "No data" means too little Chrome traffic, not a problem |

## Read it

- Position is an average. Clicks down with position flat usually means less demand or a changed results page; clicks down with position worse is a ranking loss.
- On a small site, a page going from 2 clicks to 0 is noise. Say so instead of reporting "-100%".
- Query rows never add up to the site total, because Google hides rare queries. Take totals from `get_performance_overview`.

## Write it

1. One or two sentences: did anything happen that needs action this week?
2. A table of headline numbers with both windows and the change. State the exact dates.
3. Movers: up to 5 gains and 5 losses, with the page or query and the numbers.
4. Up to 3 actions, each tied to one page or query and the figure that justifies it.
5. Anything that could not be checked, and why.
