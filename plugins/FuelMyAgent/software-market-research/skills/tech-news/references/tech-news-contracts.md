# Tech news contracts

What to send to, and read from, the Techmeme and Slashdot Actors. Paths in this file are relative to the `tech-news` skill folder. Field names are the Actors' own, read from their input and dataset schemas and READMEs on 2026-12-31. Prices are in `../app-review-analysis/references/price-table.md`; what may be shown is in `../app-review-analysis/references/software-rules.md`.

Neither Actor searches news by keyword or date. They read what a page shows now.

## Techmeme: `techmeme-scraper`

The front page, with summaries:

```json
{
  "pageUrl": "https://www.techmeme.com/",
  "maxResults": 30,
  "includeRelatedLinks": false
}
```

The River, a longer list of recent headlines without summaries:

```json
{
  "pageUrl": "https://www.techmeme.com/river",
  "maxResults": 50,
  "includeRelatedLinks": false
}
```

- The schema requires all three fields. Only these two pages are supported; other Techmeme pages may return nothing.
- `maxResults` is 1 to 200 (default 50). The homepage shows about 40 stories and the River about 160.
- **Send `includeRelatedLinks: false`.** The default adds links to posts on X, LinkedIn, Bluesky, Mastodon and forums, whose titles can name people. When the user asks how widely a story is covered, send true, and read only the `More` group (other publishers).
- To find a company or topic, read the River with a cap of 160 and filter the headlines. Say that only the headlines on that page were checked.

Read with `limit` equal to `maxResults` and (add `relatedLinks` only when asked for):

`fields`: `storyId,section,title,sourceName,articleUrl,summary,sourcePageUrl,scrapedAt`

- `section` is `Top News`, `More News` or `Earlier Picks` on the homepage, and the date heading on the River.
- `sourceName` is the publisher Techmeme credits, and `articleUrl` is the original article.
- `summary` is an excerpt. It is `null` on River rows and on almost half of the homepage stories in the README's run.
- There is no publication time.

Summary record: the README names a `SUMMARY` key-value record with the outcome, stories delivered, stop reason and warnings. The output schema does not list it. A page with no stories ends as `EMPTY`.

## Slashdot: `slashdot-scraper`

The technology section:

```json
{
  "startUrls": [{ "url": "https://technology.slashdot.org/" }],
  "maxResults": 15,
  "maxPages": 1,
  "includeStoryBody": false
}
```

Another section:

```json
{
  "sections": ["developers"],
  "maxResults": 15,
  "maxPages": 1,
  "includeStoryBody": false
}
```

- `startUrls` wins over `sections`. Send one of them: **with neither, the technology section is read, up to 50 stories, and billed.** Section names in the schema are `tech`, `news`, `science`, `yro`, `developers` and `main` (slashdot.org). The README shows a run of the technology page only.
- **Never send `searchKeywords`, a search URL or a story URL.** Slashdot refuses those pages at the moment (last seen by the Actor's author on 2026-12-26). The run ends with no stories and still costs the start fee.
- `maxResults` is 1 to 500 (default 50) and `maxPages` 1 to 50 (default 5). A page holds about 15 stories, so send `maxPages` as `maxResults` divided by 15, rounded up.
- `includeStoryBody: false` keeps the rows short; `summary` stays. Leave `requestDelayMs` out.

Read with `limit` equal to `maxResults` and:

`fields`: `storyId,title,url,sourceUrl,sourceDomain,postedAt,department,topic,commentCount,summary,tags,section,scrapedAt`

- `postedAt` is display text such as "on Wednesday December 09, 2026 @02:00PM", with no time zone.
- `commentCount`, `sourceUrl` and `sourceDomain` can be `null`. An empty count is "not shown", not zero.
- `summary` can name the reader who sent the story in. Leave the name out.
- Never read or show `author`, the Slashdot editor.
- No comment text.

Summary record: key-value store `OUTPUT`, with the stories collected, pages visited, the stop reason and warnings.
