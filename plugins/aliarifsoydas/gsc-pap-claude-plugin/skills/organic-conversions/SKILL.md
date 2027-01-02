---
name: organic-conversions
description: Connect Google rankings to business results by joining Search Console clicks to GA4 sessions, conversions and revenue per landing page. Use for "which pages bring customers", "SEO ROI", "organic conversions" or "pages with traffic but no conversions".
---

# Organic conversions

Shows which search pages earn money and which only earn visits.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`) with Google Analytics 4 connected. If its tools are missing, say so and point to https://gscpap.com/integrations.

## Steps

1. `list_sites` for the `site_url`, `list_ga4_properties` for the `property_id`. Confirm the two belong to the same website.
2. `correlate_gsc_to_ga4` for the last 28 days: clicks per page next to sessions, conversions and revenue for the same page.
3. If every conversion is zero, do not report "SEO brings no conversions" yet. Check with `ga4_events_by_name` that key events are set up and firing.
4. `ga4_conversions_by_source` puts organic search next to the other channels. Read the rate from `sessionKeyEventRate` and show the `key_events` breakdown beside it: a property can mark anything as a key event, add-to-cart and logins included. For a shop, prefer `transactions` and `purchaseRevenue`.
5. For each page worth acting on, `get_search_by_page_query` shows what the visitors searched for.

## Sort pages into four groups

- **Many clicks, converts**: protect. Check it with `find_content_decay`.
- **Many clicks, does not convert**: compare the queries with the offer. Informational queries need a next step on the page, not a harder sell.
- **Few clicks, converts well**: the best place for SEO work. Look for it in `find_quick_wins`.
- **Few clicks, does not convert**: leave alone.

## Caveats to state

Clicks and sessions never match exactly: consent banners, ad blockers, time zones and redirects all differ. Compare ratios, not single visits. With fewer than about 100 sessions a page's conversion rate says very little; show the counts next to the rate.
