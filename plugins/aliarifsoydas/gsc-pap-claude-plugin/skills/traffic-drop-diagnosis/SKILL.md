---
name: traffic-drop-diagnosis
description: Find out why a site's organic Google traffic fell, using Search Console, GA4 and URL inspection data. Use when someone says traffic dropped, rankings fell, clicks are down, a Google update hit them, or a page stopped getting visits.
---

# Traffic drop diagnosis

Narrows a drop down to when, where and which kind before naming a cause.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`). If its tools are missing, say so and point to https://gscpap.com/integrations.

## 1. Is it real?

- `list_sites` for the exact `site_url`, then `search_analytics_query` with `dimensions=["date"]` for the last 90 days. Ignore the last 3 days; they are still filling in.
- Compare with the same weeks last year through `search_analytics_archive` when the archive reaches back that far (`archive_status` shows it). A seasonal dip is not a loss.
- If Search Console is flat and GA4 fell, the problem is tracking or another channel. Check `ga4_traffic_sources`.

## 2. When and where?

Find the first bad day, then run `compare_periods` with equal windows on either side of it, one dimension at a time: `page`, `query`, `country`, `device`. Look for the slice that holds most of the lost clicks. One folder, one country or one device points to a cause; an even loss everywhere points to demand, an update or a site-wide problem.

## 3. Which kind?

| Clicks | Impressions | Position | Likely reading | Check next |
| --- | --- | --- | --- | --- |
| Down | Down | Same | Less demand, or pages dropped from the index | Last year's weeks, `inspect_url` |
| Down | Same | Worse | Lost rankings | `serp_competitor_analysis` on the lost queries |
| Down | Same | Same | Results page changed, lower CTR | `find_ai_overview_suspects`, `serp_features_audit` (it cannot see AI Overviews) |
| Down | Near zero | - | Deindexed, blocked, moved or a tracking gap | `inspect_url`, `audit_index_coverage` |

For pages that vanished, `batch_inspect_urls` (10 per call) shows noindex, robots blocks, a different canonical, redirects and the last crawl date. `check_live_urls` (20 per call) shows what the same pages answer right now.

## 4. Report

- What fell, by how much, from which date, with the windows you compared.
- The slice that explains most of it, with its share of the loss.
- The cause you think is most likely, how sure you are, and the evidence. If two fit, say which check would separate them.
- What to do first.

Call `google_search_updates` for the confirmed update dates around the break; do not give them from memory. Pass the `compare_windows` it returns to `compare_periods`: they leave out every rollout, including the next one. Matching dates with a Google update is a coincidence until the pattern of losses supports it. Say that rather than blaming an update by default.
