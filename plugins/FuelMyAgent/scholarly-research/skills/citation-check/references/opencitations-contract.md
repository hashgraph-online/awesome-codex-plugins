# OpenCitations contract

What to send to, and read from, `open-citations-scraper`. Paths in this file are relative to the `citation-check` skill folder. Field names are the Actor's own, read from its input schema, dataset schema and README on 2026-12-31. Prices are in `../paper-search/references/price-table.md`; how counts are shown is in `../paper-search/references/citation-rules.md`.

OpenCitations is an open index of citation links. It works from identifiers the user already has. It cannot search by title, keyword or author, and it returns no abstracts.

## Input

Counts for a list of papers:

```json
{
  "operation": "counts",
  "identifiers": ["10.7717/peerj-cs.421"],
  "maxResults": 1
}
```

Papers that cite one work:

```json
{
  "operation": "citations",
  "identifiers": ["10.7717/peerj-cs.421"],
  "maxResults": 50
}
```

- **`operation` and `identifiers` are required.** `operation` is `counts` (totals), `metadata` (title, authors, venue and so on), `citations` (works that cite the input), `references` (works the input cites) or `both`. One run does one operation.
- `identifiers`: 1 to 50 per run. DOIs (bare, with `doi:`, or as `https://doi.org/` links), PMIDs as `pmid:33817056`, or OpenCitations IDs as `omid:br/06101801781`. Duplicates are removed.
- **Always send `maxResults`.** The default is 1,000 (1 to 10,000), and it covers the whole run. For `counts` and `metadata`, send the number of identifiers. For `citations` and `references`, send 50 and run **one identifier per run**: with several, the first much-cited paper can use up the cap.
- Leave `requestTimeoutSeconds` out (default 30).

## Output fields to read

| Operation | Fields |
|---|---|
| all | `recordType` (`counts`, `metadata`, `citation`), `operation`, `queryIdentifier` (your identifier, normalized, for example `doi:10.7717/peerj-cs.421`), `sourceUrl`, `scrapedAt` |
| `counts` | `citationCount` (works that cite it), `referenceCount` (works it cites) |
| `metadata` | `title`, `authors`, `publicationDate`, `venue`, `volume`, `issue`, `pages`, `workType`, `publisher`, `workIdentifiers` |
| `citations`, `references`, `both` | `citingDoi`, `citedDoi`, `citingIdentifiers`, `citedIdentifiers`, `creationDate` (date of the citing work), `timespan` (gap between the two works, for example `P1Y`), `journalSelfCitation`, `authorSelfCitation`, `oci` |

- Fields of the other operations are null or empty. **A `counts` row has no title.** Join `counts` and `metadata` on `queryIdentifier`.
- **Citation links have no titles.** For titles, use Semantic Scholar `getCitations`, or a `metadata` run on the citing DOIs (up to 50 per run, one paid row each).
- `venue`, `publisher` and `authors` carry identifiers in square brackets (`PeerJ Computer Science [issn:2167-9843]`). Remove the brackets; never show an ORCID.
- The order of citation links is not documented. A capped list is not "the latest" or "the most important".

Summary record: `SUMMARY`, with the outcome `DATA`, `EMPTY`, `BLOCKED`, `FAILED` or `REJECTED`, the identifiers requested and normalized, failed requests and warnings.

- `EMPTY` or a missing row: OpenCitations returned nothing for that identifier. Say "no record returned", not "0 citations".
- `BLOCKED` or `FAILED`: the check was not done.
- `REJECTED`: read the message; an identifier may be malformed. Do not repair a DOI by guessing.

## What the count means

OpenCitations counts are usually lower than Google Scholar's, because OpenCitations indexes open citation data from publishers and other open sources, not every web page. Compare works only within one source.
