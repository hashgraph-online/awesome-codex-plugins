# Sources: what each covers, how the script calls it, how it fails

All rate limits and access terms below are keyed in `facts.yaml`; re-check them there.
Observed dates are in brackets.

| Source id | Covers | Endpoint used by `search_sources.py` | Credential | Quiet failure modes |
|---|---|---|---|---|
| `openalex` | Papers, all fields | `GET api.openalex.org/works?search=` | `OPENALEX_API_KEY` optional | Keyless calls share a small daily budget per IP; when it runs out results stop. `search` matches title, abstract and full text, so counts are large and loose [2026-12-18]. |
| `s2` | Papers, strong in CS/biomed | `GET api.semanticscholar.org/graph/v1/paper/search` | `S2_API_KEY` optional | Keyless pool often returns 429 on the first call [2026-12-18]. The log records `error`; re-run with a key or accept the gap and say so. |
| `arxiv` | Preprints (physics, math, CS, q-bio, stats, econ, EESS) | `GET export.arxiv.org/api/query` | none | Malformed query returns HTTP 200 with one entry titled `Error`; the script raises on it. Unknown field prefixes are silently rewritten. One request per 3 s. |
| `reporter` | NIH-funded projects | `POST api.reporter.nih.gov/v2/projects/search` (advanced_text_search over title, terms, abstract) | none | Returns one row per fiscal-year award, so the same project appears several times with different `project_num` suffixes. |
| `nsf` | NSF awards | `GET api.nsf.gov/services/v1/awards.json?keyword=` | none | Bare words are ORed (e.g. 74 + 127 hits gave 192) [2026-12-18]; the script ANDs words unless the query already has AND/OR/NOT. Planned downtime on weekends. |
| `cordis` | EU-funded projects (FP4-Horizon Europe) | `GET cordis.europa.eu/search?q=contenttype='project' AND 'w1' AND 'w2'&format=json` | none | This is the website's search with `format=json`, not the documented DET API; it can change without notice. If it errors, search the CORDIS website manually and log it. |
| `ctgov` | Registered clinical trials | `GET clinicaltrials.gov/api/v2/studies?query.term=` | none | No official rate figure found; pace about 1 req/s. Registration status is not a result: a trial "COMPLETED" may have no publication. |
| `lens` | Patents (and scholarly works) | `POST api.lens.org/patent/search` with Bearer token | `LENS_API_TOKEN` required | Without a token the row is `skipped` and the run exits 1. Response field shapes (`invention_title` as a list of `{text, lang}`) are parsed defensively. |

## Manual searches (no open API)

`search_sources.py` writes `manual_searches` links for every query:
- Google Patents (`patents.google.com/?q=`): no documented public search API found
  [UNVERIFIED, 2026-12-18]. Open the link, read the top 10, and add a log row by hand:
  `{"source": "google_patents", "query": ..., "status": "ok|empty", "n": ..., "at": ..., "manual": true}`.
- Lens web search: same, when you have no API token.

Never scrape these pages with a script; that breaks their terms of use.

## Where the script stops and other skills start

- Need full text, citation graph, or a database not listed here (PubMed, Europe PMC, bioRxiv)?
  Use the **paper-lookup** skill; then add its result IDs to the overlap matrix by hand and note the source.
- Need to prove the closest-prior-work citations are real and not retracted? Run
  **citation-verification** on them before you write the report.
- Need funding calls (open opportunities) rather than funded awards? Use **research-grants**.
