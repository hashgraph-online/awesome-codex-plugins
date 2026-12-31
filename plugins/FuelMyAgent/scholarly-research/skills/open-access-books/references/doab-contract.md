# DOAB contract

What to send to, and read from, `doab-open-access-books-scraper`. Paths in this file are relative to the `open-access-books` skill folder. Field names are the Actor's own, read from its input schema, dataset schema and README on 2026-12-31. Prices are in `../paper-search/references/price-table.md`; citing rules are in `../paper-search/references/citation-rules.md`.

DOAB is the Directory of Open Access Books. One row is one book.

## Input

By subject:

```json
{
  "query": "migration",
  "maxResults": 20,
  "maxPages": 2,
  "pageSize": 20,
  "includeMetadata": true
}
```

One book by its DOAB handle:

```json
{
  "handle": "20.500.12854/186719",
  "maxResults": 1,
  "maxPages": 1,
  "pageSize": 1,
  "includeMetadata": true
}
```

- **Always send `query` or `handle`**, never both. The default `query` is a billed "open access" search. In a handle lookup leave `query` out, as the Actor's own example does.
- `query` (up to 300 characters): plain keywords, `AND`, `OR`, `NOT`, a quoted phrase, or a DOAB field such as `dc.title:"open science"`. Ranges and wildcards may be refused.
- `handle` (up to 120 characters) looks like `20.500.12854/186719`. It is the end of a DOAB record link. It is not a DOI or an ISBN. A lookup by ISBN or DOI is not documented.
- **Always send `maxResults`** (default 25, 1 to 500). The run also stops after `maxPages` (default 3, 1 to 25) pages of `pageSize` (default 25, 1 to 50) books, so `maxPages` × `pageSize` must be at least `maxResults`.
- Keep `includeMetadata: true`. It brings the authors, publisher, subjects, languages, ISBNs, DOI and license.
- There are no year, language, publisher or license inputs. Filter the rows after the run and say how many were left out.

## Output fields to read

| Field | Meaning |
|---|---|
| `title`, `subtitle` | the book |
| `authors` | authors **or editors**; the row does not say which. Some entries end with an ORCID link: remove it |
| `publisher`, `publicationYear` | publisher and year |
| `description` | the publisher's description. Summarize it in your own words |
| `subjects`, `languages` | keywords and language codes such as `eng` |
| `isbn` | every ISBN DOAB lists, a list |
| `doi` | a bare DOI, may be null |
| `handle`, `recordUrl` | DOAB ID and record page; use `recordUrl` when there is no DOI |
| `license` | a license URL, or only the text `open access` |
| `fullTextUrl` | the PDF or landing page DOAB links to, may be null |
| `scrapedAt` | fetch time |

Summary record: `SUMMARY` (status, query, results, pages, stop reason, warnings).

- When DOAB's search service is not available, the Actor scans DOAB's public feed instead. Rows then come **in the feed's order, not by relevance**, and the search can be incomplete. The run reports it; tell the user.
- License, DOI and full-text link depend on what publishers submitted. Show "not given" when empty. `open access` as text is not a license: tell the user to check the book's own page before reusing the text.
