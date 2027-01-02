---
name: indexing-audit
description: Audit which pages Google has indexed and why the others are not, using sitemaps, URL Inspection and Search Console data. Use for "why isn't my page indexed", "crawled - currently not indexed", "discovered - currently not indexed", sitemap problems or indexing checks after a launch or migration.
---

# Indexing audit

Rebuilds the Page Indexing report, which Google has no API for, and turns it into a short list of fixes.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`). If its tools are missing, say so and point to https://gscpap.com/integrations.

## One page

`inspect_url` with the exact URL. Read, in this order: verdict and coverage state, robots.txt and noindex, Google's canonical against the declared one, last crawl date. The first of these that is wrong is normally the answer.

## A whole site

1. `list_sites`, then `list_sitemaps`. A sitemap with errors, or one Google has not fetched for weeks, comes first: fix it before anything else.
2. `audit_index_coverage`. It groups sitemap URLs by why they are or are not indexed. Pages with impressions count as indexed without an inspection, and the rest use the daily inspection quota. On a big site one call does not finish; call again while `pending` is above 0 to carry on, and report how much is covered so far. Results are kept for 7 days.
3. Take two or three examples from each large group and confirm them with `batch_inspect_urls`. If a fix is already live, `check_live_urls` shows it before Google crawls the page again.
4. `find_new_pages` shows whether recent pages are being picked up.

## What the reasons mean

- **Crawled, currently not indexed**: Google read it and passed. Look at thin, near-duplicate or off-topic content, not at technical settings.
- **Discovered, currently not indexed**: Google knows the URL and has not fetched it. Look at internal links and at how many low-value URLs the site exposes.
- **Unknown to Google**: not found yet. Check it is in a sitemap and linked from a page that is indexed.
- **Duplicate, Google chose a different canonical**: compare both URLs. Often correct, sometimes a template fault.
- **Excluded by noindex, blocked by robots.txt**: confirm it is intended. After a launch, a leftover staging rule is common.

## Output

A table of reason, number of URLs, two examples and the fix, largest group first. State how many URLs were checked out of how many. These tools only read: they cannot request indexing or submit a sitemap, so tell the user where to do it in Search Console.
