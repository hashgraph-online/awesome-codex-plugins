# Gene and target contracts

What to send to, and read from, `hgnc-gene-symbols-scraper` and `open-targets-platform-scraper`. Paths in this file are relative to the `gene-target-research` skill folder. Field names are the Actors' own, read from their input schemas, dataset schemas and READMEs on 2026-12-31. Prices are in `../paper-search/references/price-table.md`; general rules are in `../paper-search/references/citation-rules.md`.

Everything here is research information, not medical advice.

## HGNC (`hgnc-gene-symbols-scraper`)

HGNC approves the official names of human genes. One row is one gene record.

```json
{
  "searchTerm": "BRCA2",
  "status": "Approved",
  "includeAliases": false,
  "maxResults": 25
}
```

- **Always send `searchTerm`**: a symbol, gene name, HGNC ID, Entrez ID, Ensembl ID or alias. The default is a billed "BRCA1" search, and an empty value lists genes from the start of the file. One term per run.
- **Always send `maxResults`** (default 100, 1 to 5,000).
- **It is a text match, not an exact match, in file order.** `BRCA2` also returns PALB2 and BCCIP. The README's search for `TP53` with aliases on and a cap of 3 returned three other genes and not TP53. So:
  1. For a current symbol, send `includeAliases: false` and a cap of 25, then keep the row whose `symbol` equals the term.
  2. If no row matches, the symbol may be old or an alias. Ask before a second run with `includeAliases: true` (cap 25), then keep rows where `previousSymbols` or `aliasSymbols` holds the exact term.
  3. If the run returned as many rows as the cap and none matches, say the gene may be beyond the cap. Never present a near match as the gene.
- `status`: `Approved` (default), `Entry withdrawn` or `All`. Use `All` to check whether a symbol was withdrawn.
- `locusGroup` and `locusType` are exact HGNC terms, for example `protein-coding gene` and `gene with protein product`. Other values are not listed; use one seen in a returned row.
- Runs in the README took 7 to 49 seconds, because the Actor reads HGNC's whole file each time.

Read: `hgncId`, `symbol`, `name`, `status`, `locusGroup`, `locusType`, `location`, `aliasSymbols`, `aliasNames`, `previousSymbols`, `previousNames`, `geneGroups`, `entrezId`, `ensemblGeneId`, `omimIds`, `uniprotIds`, `refseqAccessions`, `sourceUrl`. Empty lists mean HGNC lists none. **Rows carry no fetch time**: read `retrievedAt` in the `SUMMARY` record, which also holds the stop reason and no-match notes.

One alias can belong to several genes. When more than one row matches, show all of them and let the user choose.

## Open Targets (`open-targets-platform-scraper`)

Open Targets links genes (targets), diseases and drugs. One row is one entity.

Search:

```json
{
  "queryMode": "search",
  "query": "parkinson",
  "entityTypes": ["disease"],
  "pageIndex": 0,
  "pageSize": 10,
  "maxResults": 10
}
```

One record in detail:

```json
{
  "queryMode": "target",
  "query": "ENSG00000012048",
  "maxResults": 1
}
```

- `queryMode`: `search` (default), or a detail mode: `target`, `disease`, `drug`, `variant`, `study`, `credibleSet`. `metadata` returns the API and data release and ignores `query`.
- **Always send `query`** (1 to 500 characters). The default is a billed "cancer" search. In a detail mode it is the identifier: a target takes an Ensembl gene ID (`ENSG00000012048`, HGNC's `ensemblGeneId`), a drug takes a ChEMBL ID (`CHEMBL1201580`), a disease takes an ID such as `MONDO_0004992`. Copy it from `entityId` in a search row or from HGNC. Never build one. The ID forms for `variant`, `study` and `credibleSet` are not documented: use one the user supplies.
- **Always send `entityTypes` in a search**: `["target"]`, `["disease"]` or `["drug"]`. The default mixes all three.
- **Always send `maxResults`** (default 25, 1 to 100) and set `pageSize` (default 25, 1 to 100) to the same number. For more rows, run again with the next `pageIndex` (first page is 0).
- Leave `requestTimeoutSecs` out (default 30).

Read: `entityType`, `entityId`, `name`, `description`, `score`, `categories`, `query`, `sourceUrl`, `data`, `scrapedAt`, `warnings`.

- **`score` is a text-search relevance score. It is not evidence that a gene causes or treats a disease**, and it is not Open Targets' association score. A search for a disease name limited to targets returns targets whose text matches the words. Say exactly that. Never call the list "top targets for" or "genes associated with" the disease.
- `data` in a search row holds highlighted text matches; remove the `<em>` tags. In a `target` detail record a test run returned `approvedSymbol`, `approvedName`, `biotype`, `targetClass`, `tractability` (`label`, `modality` SM, AB, PR or OC, `value`), `geneticConstraint` (`constraintType` syn, mis or lof, `score`, `exp`, `obs`), `canonicalTranscript` and `genomicLocation`; it held no disease associations, safety or trial data. The contents for other detail modes were not tested. Report only what is there. If the user asks for association scores, safety or trial data that `data` does not hold, say it was not returned and give the `sourceUrl`.
- On search rows `sourceUrl` can be the search page rather than the entity's page.

Summary record: `OUTPUT` (status, records, `totalMatches`, `apiVersion`, stop reason). Show `apiVersion` with the results, because data releases change.

For large, systematic analyses, point the user to Open Targets' own data downloads.
