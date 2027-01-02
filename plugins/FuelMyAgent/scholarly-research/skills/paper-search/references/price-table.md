# Price table

This is the only price list for the plugin. Every skill works out costs from this file. Paths in this file are relative to the `paper-search` skill folder; the other skills read it as `../paper-search/references/price-table.md`. The prices are Apify Store pay-per-event prices on the FREE tier, read from each Actor's public Apify record on 2026-12-31. All Actors belong to Apify user `muhammadafzal`.

Paid Apify plans pay the same or less per row. On the top tiers (GOLD and above) that is about 20 percent less for Semantic Scholar, OpenAlex, NASA, Open Targets and HGNC, about 29 percent less for Google Scholar, about 33 percent less for DOAB and 50 percent less for OpenCitations. Google Scholar and OpenCitations cost the same on FREE, BRONZE and SILVER. Start fees are the same on every tier for Google Scholar, OpenCitations and DOAB (USD 0.005) and about 20 percent lower on the top tiers for the others.

A row is charged when it is written to the dataset. Every run also charges a start event for each started GB of the Actor's memory. **The start fee column below is the total per run at the Actor's default memory**; every Actor here runs at one start event by default. A search that finds nothing normally charges only the start fee.

Always estimate as **runs × start fee + rows × price per row**. A run response can include usage or cost fields (for example `usageTotalUsd`). Those are Apify's internal platform usage, not what the run is billed at, so never report them as the cost.

## Papers and citations

| Actor (tool slug) | Source | Charged per | Price per row | Start fee per run | Result cap field (default, maximum) | Plugin default | Example |
|---|---|---|---|---|---|---|---|
| `openalex-scholarly-works-scraper` | OpenAlex | work | USD 0.003001 | USD 0.006251 | `maxResults` (25, max 1,000) | 20 works; 40 for a literature review | 20 works: about USD 0.07; 40: about USD 0.13 |
| `semantic-scholar-scraper` | Semantic Scholar | paper, author, citation or reference | USD 0.002001 | USD 0.006251 | `limit` (10, max 100) | 20 papers; 40 for a literature review; 1 for one paper; 50 for a list of citing papers | 1 paper: about USD 0.01; 20: about USD 0.05; 40: about USD 0.09; 50: about USD 0.11 |
| `google-scholar-scraper` | Google Scholar | paper | **USD 0.007** | USD 0.005 | `maxResults` (20, max 500) **per query and per author name**, up to 20 of them in a run | 20 papers for one query | 20 papers: about USD 0.15; 2 queries at 20 each: about USD 0.29 |
| `open-citations-scraper` | OpenCitations | count record, metadata record or citation link | USD 0.004 | USD 0.005 | `maxResults` (**1,000**, max 10,000, across the whole run); up to 50 identifiers | one row per identifier for `counts` and `metadata`; 50 links for one paper | 1 DOI count: about USD 0.01; 10 DOI counts: about USD 0.05; 50 links: about USD 0.21 |

## Books, NASA reports, genes and drug targets

| Actor (tool slug) | Source | Charged per | Price per row | Start fee per run | Result cap field (default, maximum) | Plugin default | Example |
|---|---|---|---|---|---|---|---|
| `doab-open-access-books-scraper` | Directory of Open Access Books (DOAB) | book | **USD 0.009** | USD 0.005 | `maxResults` (25, max 500); `maxPages` (3, max 25); `pageSize` (25, max 50) | 20 books; 1 for a handle | 20 books: about USD 0.19; 1 book: about USD 0.01 |
| `nasa-technical-reports-scraper` | NASA Technical Reports Server (NTRS) | report | USD 0.002001 | USD 0.006251 | `maxResults` (25, max 5,000) | 25 reports | 25 reports: about USD 0.06; 100: about USD 0.21 |
| `open-targets-platform-scraper` | Open Targets Platform | record | USD 0.003001 | USD 0.006251 | `maxResults` (25, max 100); one record in the detail and `metadata` modes | 10 records for a search; 1 for a detail record | 10 records: about USD 0.04; 1 record: about USD 0.01 |
| `hgnc-gene-symbols-scraper` | HGNC human gene names | gene record | USD 0.002001 | USD 0.006251 | `maxResults` (**100**, max 5,000) | 25 records for one symbol | 25 records: about USD 0.06; 100: about USD 0.21 |

The plugin defaults in the tables are this plugin's own choices, not the Actors' defaults; the skills always send them.

## Typical jobs

- Find 20 papers on a topic: Semantic Scholar about USD 0.05, OpenAlex about USD 0.07, Google Scholar about USD 0.15, OpenAlex and Semantic Scholar together about USD 0.11.
- Look up one paper by DOI or arXiv ID on Semantic Scholar: about USD 0.01.
- Citation count for one DOI on OpenCitations with the paper's title to confirm it (two runs, `counts` and `metadata`): about USD 0.02. Ten DOIs the same way: about USD 0.09.
- The papers that cite a work, 50 rows: Semantic Scholar (with titles) about USD 0.11, OpenCitations (links and identifiers only) about USD 0.21.
- Standard literature review: OpenAlex 40 and Semantic Scholar 40: about USD 0.21.
- Wide literature review: the same plus Google Scholar 20 and the reference lists of 2 key papers at 25 rows each (5 runs, 150 rows): about USD 0.47.
- 20 open access books on a subject: about USD 0.19.
- 25 NASA reports: about USD 0.06.
- One gene: HGNC 25 records and one Open Targets target record: about USD 0.07.
- One disease: an Open Targets search of 10 records and one detail record: about USD 0.05.

## Defaults that cost money

Every Actor here falls back to a sample input when its search field is missing, and the rows are billed. Always send the field and the cap:

| Actor | Field left out | What runs | Cost of the default |
|---|---|---|---|
| `google-scholar-scraper` | `searchQueries` | "urban heat island", 20 papers. The field keeps this default in an author search too, so send `searchQueries: []` with `authorUrls` | about USD 0.15 |
| `semantic-scholar-scraper` | `query` | "machine learning", 10 papers | about USD 0.03 |
| `semantic-scholar-scraper` | `paperId` in `getPaper`, `getCitations` or `getReferences` | a sample paper (`649def34f8be52c8b66281af98ae884c09aef38b`) | about USD 0.01 to 0.03 |
| `openalex-scholarly-works-scraper` | `searchQuery` | "machine learning", 25 works. A search by filters alone needs `searchQuery: ""` | about USD 0.08 |
| `open-citations-scraper` | `maxResults` | up to **1,000** citation links for a much-cited paper | up to about USD 4.01 |
| `open-citations-scraper` | `operation` | `citations` (a list of links, not a count). The schema marks `operation` and `identifiers` as required | up to about USD 4.01 |
| `doab-open-access-books-scraper` | `query` | "open access", 25 books | about USD 0.23 |
| `nasa-technical-reports-scraper` | `query` | "Artemis", 25 reports. A search by filters or citation IDs alone needs `query: ""` | about USD 0.06 |
| `open-targets-platform-scraper` | `query` | "cancer" across targets, diseases and drugs, 25 records | about USD 0.08 |
| `hgnc-gene-symbols-scraper` | `searchTerm` | "BRCA1", up to 100 records. An empty `searchTerm` lists genes from the start of the HGNC file | up to about USD 0.21 |

Other ways to spend more than planned:

- Google Scholar's `maxResults` is per query and per author name, not per run: 5 queries at 20 are up to 100 papers, about USD 0.71.
- OpenCitations `both` returns two lists (citing and cited works) under one cap.
- Each page fetched with `offset` (Semantic Scholar) or `pageIndex` (Open Targets) is a new run with its own start fee.

## Smallest spending cap per run

If the app lets you set a maximum charge for a run (`maxTotalChargeUsd`), these Actors' price records state a minimum for it: DOAB and HGNC USD 0.01; OpenAlex and Open Targets USD 0.009252; Semantic Scholar and NASA USD 0.008252; OpenCitations USD 0.00065. Google Scholar states none. A 1-row HGNC run is billed USD 0.008252 but still needs a cap of at least USD 0.01.
