# Developer question contracts

What to send to, and read from, the Stack Overflow and devRant Actors. Paths in this file are relative to the `developer-questions` skill folder. Field names are the Actors' own, read from their input and dataset schemas and READMEs on 2026-12-31. Prices are in `../app-review-analysis/references/price-table.md`; what may be shown is in `../app-review-analysis/references/software-rules.md`.

## Stack Overflow: `stack-overflow-questions-scraper`

Search by words, with or without tags:

```json
{
  "searchQuery": "docker compose",
  "tags": ["docker"],
  "sort": "votes",
  "includeBody": false,
  "maxResults": 20
}
```

Browse a tag without words:

```json
{
  "searchQuery": "",
  "tags": ["next.js"],
  "sort": "creation",
  "fromDate": "2026-10-01",
  "includeBody": false,
  "maxResults": 20
}
```

- **Always send `searchQuery`.** The schema requires it and fills in "typescript" when it is missing, which is billed. For a tag browse or a URL lookup send an empty string.
- `tags` takes up to 5 exact tag names, and a question must carry all of them. For "react or vue", run twice.
- `sort` is `relevance` (default), `activity`, `creation` or `votes`. Relevance needs words: a tag browse uses one of the other three.
- `minScore` (-100 to 100,000) does not work with `relevance`.
- `fromDate` and `toDate` limit the date the question was asked, as `YYYY-MM-DD` in UTC.
- `startUrls` reads exact questions, for example `[{"url": "https://stackoverflow.com/questions/37233735/interfaces-vs-types-in-typescript"}]`. Set `maxResults` to the number of URLs.
- `includeBody` true adds the question text at no extra charge. Turn it on only when the titles are not enough to find themes.
- `maxResults` is 1 to 500 (default 25), at one of the higher prices per row in this plugin.
- **There is no "unanswered" switch.** Use `sort: "creation"`, then keep rows with `answerCount` 0. All rows are charged: say how many were left.

Read with `limit` equal to `maxResults` and (leave `bodyText` out when `includeBody` is false):

`fields`: `questionId,title,url,tags,score,viewCount,answerCount,isAnswered,acceptedAnswerId,creationDate,lastActivityDate,closedDate,closedReason,contentLicense,bodyText,scrapedAt`

- `isAnswered` is Stack Overflow's own flag, and `acceptedAnswerId` is `null` when no answer was accepted. A question can have answers and still not count as answered: show `answerCount` beside it.
- Never read or show `authorName`, `authorId` or `authorReputation`.
- Questions only: no answers or comments. Never write "the answer is" from this data. Link the question.

Summary record: key-value store `OUTPUT`, with the status (`data`, `empty`, `rejected`, `blocked` or `failed`), the stop reason, the remaining request quota and warnings. `blocked` means the daily request limit ran out or access was throttled. That is a check that was not done, not "no questions found". No question is charged; try again later.

## devRant: `devrant-scraper`

```json
{
  "query": "deadline",
  "sort": "top",
  "range": "all",
  "maxResults": 20,
  "includeLinks": false
}
```

- `query` (up to 100 characters) keeps rants whose text, tags **or author name** contain the word. It filters the feed page by page and is not a site search. Use one plain word. Never send a person's user name. Drop rows where neither the text nor the tags contain the word.
- `sort` is `top` (default), `recent` or `algo` (Recommended). `range` is `day`, `week`, `month` or `all` (default), for `top` and `algo`.
- `top` with `all` is the archive, where the volume is, and many of its rants are years old: always show dates. `recent` can hold only a few rants (4 in the README's run).
- A rare word is slow, because the Actor reads the archive until it has enough: "burn" took about 163 seconds for 15 rants. The run stops after 300 seconds. Ask for fewer rows with a rare word.
- An empty `query` returns the whole feed, which is right only when the user wants the top rants.
- `maxResults` is 1 to 500 (default 25). Leave `pageSize` and `requestDelayMs` out.

Read with `limit` equal to `maxResults` and:

`fields`: `id,url,text,score,createdAt,tags,commentsCount,sort,range,query,scrapedAt`

- Never read or show `author` or `attachedImageUrl`. `upvotes` and `downvotes` are always `null`; `score` is the net score.
- There is a comment count but no comment text.
- `text` can be cut off and end in "...", and `tags` can hold the literal word `undefined`: do not show that as a tag.
- Rants are jokes and venting. Do not treat them as survey answers or facts about a company or person.

Summary record: key-value store `OUTPUT`, with the outcome, rants delivered, feed settings and warnings.
