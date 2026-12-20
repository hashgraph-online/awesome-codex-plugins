---
name: competitor-ad-teardown
description: Use when the user wants to see a competitor's or brand's live ads and what they say - Meta (Facebook and Instagram) Ad Library, Google Ads Transparency Center and the LinkedIn Ad Library - to pull hooks, offers, CTAs, formats, how long ads have run and what to test next.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Competitor Ad Teardown

Pull a brand's active ads from three public ad libraries, group them by message, and turn them into a brief: the
angles they keep paying for, the offers and CTAs, the formats, and test ideas for the user's own ads.

## When to use

- "What ads is Notion running right now?"
- "Tear down our competitor's Meta and Google ads"
- "Which ad angles has <brand> been running the longest?" (long-running ads are usually the profitable ones)
- Searching all ads that mention a keyword ("AI notetaker")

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

1. **Meta Ad Library (2 credits a page of ~30 ads).**

```bash
gs /v1/facebook/ads/company -d company_name=Notion -d country=US -d status=active      # or -d page=<page id or url>
gs /v1/facebook/ads/search --data-urlencode "q=ai notetaker" -d country=US -d status=active   # every advertiser, by keyword
gs /v1/facebook/ads/advertisers/search -d q=notion                                      # find the right page (1 credit)
```

   Each ad has `start_date`, `is_active`, `publisher_platform`, `collation_count` (how many variants share the
   creative) and a `snapshot` with `body.text`, `title`, `cta_text`, `display_format` (IMAGE, VIDEO, DCO,
   CAROUSEL) and `link_url`. Page with `after`.

2. **Google Ads Transparency (2 credits a page).**

```bash
gs /v1/googleads/ads -d domain=notion.com -d region=US
gs /v1/googleads/advertisers/search -d q=notion          # advertiser id, 1 credit
gs /v1/googleads/ads/CR11719091401286221825 -d advertiser_id=AR13309761427309854721   # one creative, 2 credits
```

   Rows carry `format` (text, image, video), `first_shown`, `last_shown` and a preview link.

3. **LinkedIn Ad Library (5 credits a page).**

```bash
gs /v1/linkedin/ads -d advertiser=Notion
gs /v1/linkedin/ads -d keyword="meeting notes" -d countries=US
```

4. **Analyse.** De-duplicate near-identical variants, then group ads by angle (pain, outcome, social proof,
   feature, offer). For each group note how many ads, the oldest `start_date` still running, the formats and CTAs.
   An angle with many variants still live after 30+ days is one they are scaling.

## Output

- **Snapshot:** active ad counts per library, formats, platforms, countries.
- **Angles:** 3 to 6 groups, each with a verbatim headline and body, ad count, longest-running date, CTA.
- **Offers and proof:** trials, discounts, stats and logos they lead with.
- **What's new:** ads started in the last 14 days (new tests).
- **Test ideas:** 3 to 5 for the user, each tied to a gap or a proven angle.

## Worked example (run live on 2026-12-04, 9 credits)

Notion, US. **Meta:** 30 active ads, started Nov 7 to Nov 30. Most are one dynamic-creative (DCO) ad, "Knowledge
and work. Connected." / "The AI workspace enterprise teams already trust. See why 98% of Forbes Cloud 100 teams use
Notion.", CTA Learn more; plus a video ad "Meet Your AI-Powered Workspace" and two newer image ads, "Solve Work with
Notion" (Sign up, from Nov 24) and "Get started with Notion Notetaker today" (Install now, from Nov 30).
**Google:** 100 to 200 creatives for notion.com (text, image and video), some live since April.
**LinkedIn:** 5,866 ads on record; the first page is almost all Notion Notetaker ("Be present. Let Notion take the
notes.", "Get perfect notes after every call."). Read: enterprise trust on Meta, a separate AI notetaker push on
LinkedIn, and the notetaker angle only just reaching Meta.

## Cost

Meta 2 and Google 2 per page, LinkedIn 5 per page. One page from each is about 9 credits; a deep pull of 100+ ads
per library is 20 to 40.

## Notes

- Ad libraries show what runs, not spend or results (Meta shows spend only for political ads).
- Quote ad copy exactly; it is public, but don't reuse a competitor's creative.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `facebook.ads.company` | `facebook_ads_company` | `GET /v1/facebook/ads/company` | 2 |
| `facebook.ads.search` | `facebook_ads_search` | `GET /v1/facebook/ads/search` | 2 |
| `facebook.ads.search_advertisers` | `facebook_ads_search_advertisers` | `GET /v1/facebook/ads/advertisers/search` | 1 |
| `googleads.ads.list` | `googleads_ads_list` | `GET /v1/googleads/ads` | 2 |
| `googleads.advertisers.search` | `googleads_advertisers_search` | `GET /v1/googleads/advertisers/search` | 1 |
| `googleads.ad.get` | `googleads_ad_get` | `GET /v1/googleads/ads/{creative}` | 2 |
| `linkedin.ads.search` | `linkedin_ads_search` | `GET /v1/linkedin/ads` | 5 |
