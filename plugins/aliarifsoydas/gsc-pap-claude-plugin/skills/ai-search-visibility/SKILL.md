---
name: ai-search-visibility
description: Measure how a site performs in AI search, meaning clicks and impressions from Google's AI Overviews and AI Mode in Search Console, and visits from ChatGPT, Perplexity, Gemini, Claude and Copilot in GA4. Use for GEO or AEO questions, "how much traffic do I get from ChatGPT" or "are AI Overviews taking my clicks".
---

# AI search visibility

Uses the site's own first-party numbers instead of guesses from sampled prompts.

Needs the `gsc-pap` MCP server (hosted, free, read-only: `https://mcp.gscpap.com/mcp`). If its tools are missing, say so and point to https://gscpap.com/integrations.

## Google's AI features

1. `list_sites` for the exact `site_url`.
2. `get_performance_overview` with `scope="generativeAi"` gives clicks and impressions from AI Overviews and AI Mode together, and their share of all search traffic.
3. `search_analytics_query` with `scope="generativeAi"` and `dimensions=["page"]` for the pages AI features show. `country`, `device` and `date` work too.

Limits to state when they matter: data starts on 18 May 2026; Google gives no queries and no position for it; AI Overviews and AI Mode cannot be told apart. These figures are already part of the normal totals, so never add the two.

## Clicks lost to AI Overviews

`find_ai_overview_suspects` lists queries whose CTR fell while their position held. That is a pattern, not proof: ads, video blocks and seasonality do the same. Call them suspects. The SERP tools cannot see AI Overviews either, so use `serp_top_results` on the top few only to rule out the other causes (a featured snippet, a map pack, a competitor's better title).

## Visits from AI assistants

`list_ga4_properties`, then `ga4_ai_traffic` for the property: visits per assistant, compared with Google organic, and the pages they land on. The default window is 90 days, because AI traffic is small on most sites and short windows are noisy. Assistants often hide the referrer, so treat the figure as a minimum. It counts visits, not mentions without a click.

## Output

1. Two numbers with dates: AI features' share of impressions and of clicks.
2. Visits per assistant, with the change against the previous period.
3. The pages AI features and assistants favour, and what those pages have in common.
4. Suspected click losses, labelled as suspected.
