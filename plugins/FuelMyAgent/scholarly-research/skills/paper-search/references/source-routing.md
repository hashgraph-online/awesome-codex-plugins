# Source routing

Which source to use for which question. Paths in this file are relative to the `paper-search` skill folder; the other skills read it as `../paper-search/references/source-routing.md`. Prices are in `references/price-table.md`. The routing choices are this plugin's own.

## Papers

| The user wants | Use | Why |
|---|---|---|
| Papers on a topic, with filters (years, type, open access, journal, minimum citations) | OpenAlex | DOI, abstract when indexed, retraction flag, most filters, sorts the whole search by citations |
| The most cited papers on a topic | OpenAlex with `sort: "-citedByCount"` | the only source here that sorts by citations |
| Papers with abstracts and short summaries, or a second source | Semantic Scholar | cheapest per row, DOI and arXiv IDs, `tldr` |
| One paper by DOI or arXiv ID, with its abstract | Semantic Scholar `getPaper` | accepts prefixed IDs |
| Papers that cite a work, or that a work cites, with titles | Semantic Scholar `getCitations` / `getReferences` | rows carry the title, venue and year |
| "On Google Scholar", Google Scholar's "Cited by" count, or wide coverage beyond journals | Google Scholar | costs more per row, returns snippets and no DOI, usually stops after 20 to 40 results per query |
| Papers by a named author | Google Scholar `authorUrls` (a name search), or Semantic Scholar `searchAuthors` to find the right person first | OpenAlex takes only an OpenAlex author ID |
| Newest papers | OpenAlex with `sort: "-publicationDate"` | Google Scholar's date sort shows only papers added in the last year |

Default for a topic search: OpenAlex alone. Add Semantic Scholar when the user wants more coverage. Add Google Scholar when the user names it or accepts the higher price.

## Everything else

| The user wants | Skill | Source |
|---|---|---|
| A citation count, a check of a DOI list, or who cites a DOI | `citation-check` | OpenCitations, Semantic Scholar |
| A written overview of the research on a question | `literature-review` | several sources together |
| Free academic books | `open-access-books` | DOAB |
| NASA reports, memorandums, presentations | `nasa-report-search` | NTRS |
| Gene symbols, gene IDs, diseases, drugs, targets, variants | `gene-target-research` | HGNC, Open Targets |
| What a search will cost | `scholarly-cost-estimate` | the price table |

## Not covered

Say so instead of guessing:

- Full texts and paywalled papers. The Actors return metadata and links.
- Google Scholar author profiles, alerts and library pages.
- Scopus, Web of Science, a direct PubMed search, journal impact factors, patents and clinical trial registries.
- Checking whether a paper's findings are right.
- Gene names of species other than human, gene sequences, expression data and clinical interpretation.
