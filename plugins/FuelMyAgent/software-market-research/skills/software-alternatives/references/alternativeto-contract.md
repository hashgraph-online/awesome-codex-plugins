# AlternativeTo contract

What to send to, and read from, `alternativeto-scraper`. Paths in this file are relative to the `software-alternatives` skill folder. Field names are the Actor's own, read from its input and dataset schemas and README on 2026-12-31. Prices are in `../app-review-analysis/references/price-table.md`; what may be shown is in `../app-review-analysis/references/software-rules.md`.

The Actor reads the public alternatives list of a product on AlternativeTo. One row is one alternative.

## Input

One product:

```json
{
  "softwareSlugs": ["slack"],
  "maxResults": 20,
  "maxPagesPerSoftware": 2,
  "includeSponsored": false
}
```

Several products compared, with about the same number of rows each:

```json
{
  "softwareSlugs": ["slack", "trello", "notion"],
  "maxResults": 36,
  "maxPagesPerSoftware": 1,
  "includeSponsored": false
}
```

- `softwareSlugs` takes up to 20 slugs. The slug is the part of the address after `/software/`: `slack` in `https://alternativeto.net/software/slack/`. `startUrls` takes up to 20 such pages as objects, for example `[{"url": "https://alternativeto.net/software/slack/"}]`. Only `/software/<slug>/` pages are accepted. Always send one of the two: an empty input is not documented.
- `maxResults` (1 to 500, default 20) is the **total for the run**, not per product. How it is shared is not documented, and two products are read at a time. When comparing, send `maxPagesPerSoftware: 1` and 12 rows per product, so each product gives one page.
- `maxPagesPerSoftware` is 1 to 25 (default 3). A page normally holds about 12 alternatives.
- `includeSponsored` stays false. Sponsored listings are paid placements; if the user asks for them, label each one with its `sponsored` flag.
- Leave `maxConcurrency` out.

## Finding the slug

There is no search. In this order:

1. The user gives the AlternativeTo page or slug: use it.
2. The name is one of the README's examples (`slack`, `notion`, `trello`, `canva`): use it.
3. Otherwise the plain product name in lower case with hyphens is only a **guess**. Many slugs differ: Element is `element-app` and Zulip is `zulip-chat-server`. Say in the cost message which slug you will try, and that the user can paste the page address instead.

After the run, check `sourceSoftware` on the rows. If it is another product, say so, leave those rows out and ask for the page address. What an unknown slug returns is not documented.

## Output fields to read

Read with `limit` equal to `maxResults` and:

`fields`: `sourceSoftware,sourceSlug,position,name,slug,aboutUrl,description,likes,alternativeCount,licenses,applicationTypes,platforms,origin,sponsored,scrapedAt`

| Field | Meaning |
|---|---|
| `position` | place on AlternativeTo's list for that product, sponsored listings left out |
| `name`, `aboutUrl`, `description` | the alternative, its page and short description |
| `likes` | likes on AlternativeTo, or `null` |
| `licenses` | cost and license labels, for example `Free Personal`, `Open Source (AGPL-3.0)` |
| `applicationTypes` | app categories |
| `platforms` | up to 10 entries, for example `Windows`, `Linux`, `Online`, `Self-Hosted`, then an entry such as `+5 more` |
| `origin` | country the software comes from, or `null` |
| `alternativeCount` | how many alternatives that product has itself |

- There is no license or platform filter. Filter the rows after the run; all rows are charged. If `platforms` ends with a `+N more` entry, a missing platform may just be hidden: say "not shown in the list" and link `aboutUrl`.
- No prices in numbers, no user reviews or comments, and no vendor website.

Summary record: key-value store `SUMMARY`, with the pages requested, processed, blocked and failed, the records returned, the stop reason and warnings. A run whose pages were all blocked ends as failed and costs only the start fee.
