# Record format

How paper rows are normalized, shown and saved. Paths in this file are relative to the `paper-search` skill folder; the other skills read it as `../paper-search/references/record-format.md`. What may be claimed about a work is in `references/citation-rules.md`.

## Columns

One row per work, in this order. Leave out a column that is empty for every row.

| Column | OpenAlex | Semantic Scholar | Google Scholar |
|---|---|---|---|
| Title | `title` | `title` | `title` |
| Authors (first three, then "and others") | `authors[].displayName` | `authors[].name` | `authors` (may already be cut by Google) |
| Year | `publicationYear` | `year` | `year` |
| Venue | `sourceName` | `venue` | `publicationInfo` (holds the year too; long names may be cut) |
| Type | `workType` | `publicationTypes` | `sourceType` is a link label (`HTML`, `PDF`, `BOOK`, `CITATION`), not a work type |
| DOI | `doi` (a full URL) | `externalIds.DOI` | not returned |
| Link | `landingPageUrl`, else `openAlexId` | `url` | `paperUrl` |
| Open copy | `pdfUrl` | `openAccessPdf.url` | `pdfUrl` |
| Citations | `citedByCount` | `citationCount` | `citationCount` |
| Retracted | `isRetracted` | not returned | not returned |
| Text available | `abstract` | `abstract` | `abstract` is a **snippet** |
| Fetched | `scrapedAt` | not in the row: use the run's finish time | `scrapedAt` |

Books, NASA reports and gene records have their own columns in their skills.

## Normalize

- **DOI**: compare without the `https://doi.org/` or `doi:` prefix, in lowercase; show as a full link.
- **Empty values** stay empty. Never fill one from another paper or from memory. Merged records may take a missing field from the matching row of another source; note which source gave the abstract.
- **Off-topic rows**: drop rows that clearly do not match the question, and say how many and why. Do not drop a row only because its conclusion differs from the others.
- **Order**: the source's own order for a relevance search. For "most cited", sort by one source's count.
- **Languages**: keep the original title. Mark a translation as yours.

## Layout in chat

```
## Papers on <topic>
<N> papers from <source(s)>, <filters>, sorted by <order>. <M> duplicates merged, <K> off-topic rows dropped.

| # | Title | Authors | Year | Venue | Citations (<source>) | DOI or link | Open copy |
|---|---|---|---|---|---|---|---|

**In short**: two to four sentences drawn from the abstracts, each claim with its [#].

Based on abstracts; full texts were not read. Citation counts are <source>'s on <date>.
Fetched <time and zone> (<source>).
Not searched: <sources not used>.
Apify cost: about USD X for N rows in M runs, billed to your Apify account.
```

Show the first 15 papers in chat and offer the rest as a file. In a table, `|` inside a title becomes `/`.

## CSV

Columns, in this order: `id`, `title`, `authors`, `year`, `venue`, `type`, `doi`, `link`, `open_copy`, `citations_openalex`, `citations_semantic_scholar`, `citations_google_scholar`, `citations_opencitations`, `retracted_openalex`, `text_basis` (`abstract`, `snippet` or `none`), `sources`, `fetched_at`.

- UTF-8, quotes around text that holds a comma, a quote or a line break. A cell that starts with `=`, `+`, `-` or `@` gets a leading apostrophe, so a spreadsheet does not run it as a formula.
- Leave abstracts out unless the user asks for them for private use.

## BibTeX and other reference formats

Write BibTeX, RIS or a styled reference list only when asked, and only from fetched fields:

- Leave out a field the source did not return. Do not add volume, issue or pages from memory. OpenCitations `metadata` returns them for a DOI when it has them (one paid row per DOI).
- Use `@misc` when the type is not known.
- Author lists that Google Scholar cut end with `and others`.
- Tell the user which entries are incomplete, and to check the list against the publishers' pages before submitting it.
