# NASA NTRS contract

What to send to, and read from, `nasa-technical-reports-scraper`. Paths in this file are relative to the `nasa-report-search` skill folder. Field names are the Actor's own, read from its input schema, dataset schema and README on 2026-12-31. Prices are in `../paper-search/references/price-table.md`; citing rules are in `../paper-search/references/citation-rules.md`.

NTRS is the NASA Technical Reports Server. One row is one public record: a report, technical memorandum, conference paper, presentation or similar.

## Input

A topic search:

```json
{
  "query": "propulsion",
  "documentType": "Technical Memorandum (TM)",
  "publicationDateFrom": "2015-01-01",
  "sortBy": "relevance",
  "maxResults": 25
}
```

Known records:

```json
{
  "query": "",
  "citationIds": ["20230002992"],
  "maxResults": 1
}
```

- **Always send `query`** (up to 500 characters). The default is a billed "Artemis" search. Send `query: ""` only with `citationIds` or filters.
- **Always send `maxResults`** (default 25, 1 to 5,000).
- `citationIds` are the numbers in an NTRS page address (`20230002992`). They are not DOIs or report numbers. Up to 1,000.
- `reportNumbers` are the formal numbers printed on a report, for example `NASA/TM-2019-220352`.
- Text filters: `title`, `abstract`. List filters: `authors` (names as NASA stores them; several narrow the search), `organizations`, `centers` (a code or name, for example `LaRC` or `Ames Research Center`), `subjectCategories` (NASA's own category text), `keywords` (stricter than `query`), `fundingNumbers`.
- `documentType` is NASA's label, for example `Technical Memorandum (TM)`, `Presentation` or `Conference Paper`. Other labels are not listed in the contract: read `documentTypeDetails` in a first result instead of guessing.
- `publicationDateFrom` and `publicationDateTo` use `YYYY-MM-DD`. Some records have no publication date; whether a date filter drops them is not documented, so say that undated records may be missing.
- `sortBy`: `relevance`, `newest`, `oldest` or `modified`.
- Leave `maxRequestRetries` out (default 2).

## Output fields to read

| Field | Meaning |
|---|---|
| `nasaId`, `recordUrl` | NTRS citation ID and record page, the link to cite |
| `title`, `abstract` | `abstract` is null when NASA has none |
| `authors`, `organizations`, `center` (`code`, `name`) | who wrote it and where |
| `documentTypeDetails` | the readable type, for example `Presentation` |
| `publicationDate` | can be null. Never use `createdAt` in its place: that is when the database record was made |
| `publicationNames` | journal or proceedings |
| `reportNumbers`, `fundingNumbers` | can be empty |
| `subjectCategories`, `keywords` | NASA's own indexing |
| `disseminated` | whether NASA shares the document or the metadata only |
| `downloadsAvailable`, `pdfUrl`, `downloads` | links to NASA's public files; nothing is downloaded |
| `fetchedAt` | fetch time |

There is **no DOI field and no citation count**. Cite the report number and the `recordUrl`.

## When NASA's service is down

On 2026-12-31 `ntrs.nasa.gov` did not answer at all, and the Actor behaved in two ways:

- A search ended as `FAILED` after about 35 seconds, with no rows and no `SUMMARY` record.
- A lookup by `citationIds` ended as `SUCCEEDED` with 0 rows and the message "no matching public records", while `SUMMARY.warnings` said `Citation <id>: fetch failed`. **That is an outage, not a missing record.** Read the warnings before you say that a report does not exist.

In both cases say that NASA's server did not answer, do not repeat the run at once (each attempt pays the start fee), and offer to try later.

Summary record: `SUMMARY` (status, records delivered and matched, warnings, whether the budget limited the run). Its estimated cost figure is not the bill; use the price table.

Only public records are searched. NTRS metadata is public, but some documents carry their own copyright: say so when the user plans to reuse one.
