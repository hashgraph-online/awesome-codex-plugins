---
name: seo-quick-wins
description: Find striking distance keywords, pages with a low click-through rate, and keyword cannibalization in the user's own Search Console data, then propose specific edits. Use for "quick wins", "page two keywords", "low CTR", "what should I optimize first" or "are my pages competing with each other".
---

# SEO quick wins

Finds pages Google already ranks that are one edit away from more clicks, and says what the edit is.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`). If its tools are missing, say so and point to https://gscpap.com/integrations.

## Steps

1. `list_sites`, then pick the property the user means. Use its `site_url` exactly as returned.
2. `find_quick_wins`. Defaults: positions 5 to 20, at least 100 impressions, CTR under 5%. On a small site lower `min_impressions` to 20 and say you did; on a large one raise it until the list is workable.
3. `find_cannibalization` for the same dates. If a query from step 2 is split across two URLs, settle which URL should win before editing either.
4. Group what is left by page. Several queries pointing at one URL are one job, and usually the best one.
5. For the top 3 pages, call `get_search_by_page_query` to see every query the page earns.
6. If a page ranks 1 to 8 and still gets few clicks, call `serp_top_results` for the query. An answer box, map or video block above the result explains a low CTR that no title rewrite will fix. A feature the tool reports as unavailable is unknown, not absent.
7. If you can read the page itself, read its title, H1 and opening before suggesting changes. If you cannot, say the suggestions are based on search data only.

## Rank the work

Order by impressions, then by how short the distance is (position 11 before 19). Drop queries the page matches by accident, where the searcher would not want what it offers.

## Output

A table with page, query, impressions, position, CTR, and the change to make. Under it, for the top 3, the exact new title or section to add. Do not promise a number of extra clicks; if you give an estimate, show the arithmetic and the CTR you assumed.
