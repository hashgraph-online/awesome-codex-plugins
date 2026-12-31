# Paper source contracts

What to send to, and read from, the three paper-search Actors. Paths in this file are relative to the `paper-search` skill folder; the other skills read it as `../paper-search/references/paper-contracts.md`. Field names are the Actors' own, read from their input schemas, dataset schemas and READMEs on 2026-12-31. Prices are in `references/price-table.md`.

Send only the fields listed here. Never ask for, accept in chat or send an API key or an email address: the Actors work without them.

## OpenAlex (`openalex-scholarly-works-scraper`)

One row is one scholarly work (article, book, dataset, preprint and others).

```json
{
  "searchQuery": "CRISPR gene editing",
  "workTypes": ["review"],
  "publicationYearFrom": 2020,
  "sort": "-citedByCount",
  "maxResults": 20,
  "responseFormat": "detailed"
}
```

- **Always send `searchQuery`** (up to 500 characters; the default is a billed "machine learning" search). For a search by filters alone, send `searchQuery: ""`. It is a text search over titles, abstracts and other indexed text, not a DOI lookup. `exactSearch: true` turns off word stemming; put a phrase in quotes for a phrase match.
- **Always send `maxResults`** (default 25, 1 to 1,000).
- `sort`: `relevance` (default), `citedByCount`, `-citedByCount`, `publicationDate`, `-publicationDate`. The leading `-` means highest or newest first. Sorting by citations drops relevance: a test for "CRISPR gene editing" reviews put a nanoparticle drug delivery review first. Read the title and abstract, leave out papers that only mention the words, and say that you did.
- `responseFormat`: `detailed` (default) for abstracts and fuller author details; `concise` for smaller records. What `concise` cuts is not listed, so send `detailed` when you need abstracts.
- Filters, all optional: `publicationYearFrom`, `publicationYearTo`, `workTypes` (for example `article`, `book`, `dataset`, `dissertation`, `preprint`, `report`, `review`; several mean "any of these"), `openAccessOnly`, `minCitations`, `hasAbstract` (`true` keeps works with an indexed abstract, `false` keeps those without, left out ignores it), `countryCode` (two letters, the country of an author's institution).
- `authorId`, `institutionId` and `sourceId` take OpenAlex IDs only (`A5023888391`, `I27837315`, `S137773608`), not names, ORCIDs or ISSNs. The user can find them on openalex.org. Never guess one.
- `advancedFilter` (up to 1,000 characters) adds an OpenAlex filter expression, for example `type:article,has_abstract:true,language:en`.
- Never send `openAlexApiKey` (a secret) or `contactEmail`. Without a key, runs share a small free daily budget; when it is used up the run stops and asks for a key. Then use Semantic Scholar or try again the next day. A user who has a key can run the Actor with it in Apify Console, where the field is stored as a secret.

Read: `openAlexId`, `doi` (a URL), `title`, `publicationYear`, `publicationDate`, `workType`, `language`, `citedByCount`, `isRetracted`, `isOpenAccess`, `landingPageUrl`, `pdfUrl`, `sourceName`, `sourceIssn`, `authors` (`displayName`, `institutions`), `topics`, `abstract` (null when OpenAlex has none, may be truncated), `referencedWorksCount`, `appliedFilter`, `scrapedAt`.

Summary record: `OUTPUT` (outcome, stop reason, access mode, works, pages, query and filter, warnings).

## Semantic Scholar (`semantic-scholar-scraper`)

One row is one paper, author, citing paper or referenced paper.

Topic search:

```json
{
  "operation": "searchPapers",
  "query": "retrieval augmented generation",
  "year": "2023-2025",
  "minCitationCount": 0,
  "openAccessPdfOnly": false,
  "limit": 20
}
```

One paper, its citing papers or its references:

```json
{
  "operation": "getCitations",
  "query": "",
  "paperId": "ARXIV:1706.03762",
  "limit": 50
}
```

- **Always send `operation`**: `searchPapers`, `getPaper`, `searchAuthors`, `getAuthor`, `getCitations` or `getReferences`.
- **Always send `query`** for the two search operations (default "machine learning") and **`paperId`** for `getPaper`, `getCitations` and `getReferences` (the default is a sample paper). Write `DOI:10.1038/s41586-020-2649-2`, `ARXIV:1706.03762` or a Semantic Scholar paper ID. Other prefixes are mentioned in the README but not listed.
- `authorId` is for `getAuthor` only. Find it with `searchAuthors`.
- **Always send `limit`** (default 10, 1 to 100). For more rows, run again with `offset` (up to 10,000); each page is a new run.
- `year` takes `2023` or `2020-2024`. `year`, `minCitationCount` and `openAccessPdfOnly` apply to `searchPapers` only.
- There is **no sort field**. For the most cited papers use OpenAlex, or raise `minCitationCount` and say the order is among the rows returned.
- Leave `fields` out: its default holds everything read below.

Read: `recordType` (`paper`, `author`, `citation`, `reference`), `paperId`, `title` (the author's name on author rows), `abstract`, `tldr`, `authors` (`name`), `venue`, `year`, `publicationDate`, `citationCount`, `referenceCount`, `influentialCitationCount`, `externalIds` (`DOI` and others), `url`, `openAccessPdf` (`url`, `license`), `fieldsOfStudy`, `publicationTypes`, `relation`; on author rows also `authorId`, `hIndex`, `paperCount`. Abstract, summary, date and PDF are null for some papers. **Rows carry no fetch time**: use the run's finish time.

Summary record: `OUTPUT` (outcome, operation, records, total available, `accessPath`, warnings). Two cases to report:

- `outcome` is `blocked`: Semantic Scholar's shared request pool was busy. No rows were charged. Say the search was not done, and offer to retry later or to use OpenAlex.
- `accessPath` is `title-suggestions`: the search endpoint was busy, and the rows are title suggestions. Whether the filters applied is not documented, so check `year` and `citationCount` on every row, and tell the user.

## Google Scholar (`google-scholar-scraper`)

One row is one Google Scholar result.

Topic search:

```json
{
  "searchQueries": ["soil carbon sequestration"],
  "authorUrls": [],
  "maxResults": 20,
  "sortBy": "relevance",
  "articlesOnly": true
}
```

Author search:

```json
{
  "searchQueries": [],
  "authorUrls": ["Geoffrey Hinton"],
  "maxResults": 20,
  "sortBy": "relevance",
  "articlesOnly": true
}
```

- **Always send both `searchQueries` and `authorUrls`**, one of them as `[]`. `searchQueries` defaults to a billed "urban heat island" search, so leaving it out of an author search can add 20 papers nobody asked for.
- `authorUrls` takes **names**, not URLs. Profile links are not supported.
- **`maxResults` is per query and per name** (default 20, 1 to 500), with up to 20 queries and names in a run. Rows to expect = `maxResults` × number of queries and names. Use that number as the `limit` when you fetch the dataset.
- **Google Scholar usually stops after the first 20 to 40 results of a query.** Do not send more than 40 (this plugin's own limit). For more coverage, use narrower queries or split by `yearLow` and `yearHigh` (1900 to 2100); each split is its own run, because one year range applies to the whole run.
- `sortBy`: `relevance` or `date`. `date` shows only papers added in the last year.
- `articlesOnly: true` (the default) leaves out citation-only entries that have no linked document.

Read: `resultId`, `rank`, `title`, `authors`, `publicationInfo`, `publisher`, `abstract` (a snippet), `citationCount`, `versionsCount`, `paperUrl`, `pdfUrl`, `sourceType`, `year`, `citationsUrl`, `relatedUrl`, `searchQuery`, `scrapedAt`. **There is no DOI field.** Match a row to the other sources by title and year.

Summary record: `OUTPUT` (outcome, papers delivered, duplicates skipped, status per query, stop reason, warnings). A query marked `PARTIAL` stopped early; say how many papers came back. Only delivered papers are charged.
