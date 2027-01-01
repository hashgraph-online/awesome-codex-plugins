---
name: web-research-apis
description: 'Paid web search and extraction APIs for research: Exa (semantic search, research-paper category, URL content extraction) and Parallel (`parallel-cli` search, URL/PDF extraction, deep research reports, data enrichment, FindAll entity discovery, monitors). Use when you want current web information beyond built-in search, structured extraction from URLs or PDFs, or a sourced deep-research report. Find recent papers and published findings using academic sources and arXiv preprints. Extract text from accessible PDF links and journal pages, or enrich table rows with web data. Covers the former exa-search and parallel-web skills. Not for finding scholarly papers by DOI/title (use paper-lookup), full-text paper acquisition (use fulltext-acquisition), writing a review (use literature-review), searches of Paperclip’s indexed sources (use paperclip), or page scraping. For the hosted paper index, use firecrawl-research-index.'
license: MIT
compatibility: Python 3.10+ and uv; needs an Exa API key (`EXA_API_KEY`) or an authenticated `parallel-cli`; network and paid usage.
metadata:
  version: '1.0'
  category: literature-review
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: web search, Exa, Parallel, deep research, URL extraction, data enrichment
---

# Web Research APIs

Both services are paid and send your query to a third party. Search results are leads, not verified facts.

## When to use / when not
- You need up-to-date web material, page text from URLs, or a sourced research report.
- Not for scholarly metadata lookups (`paper-lookup`), not for full-text paper retrieval (`fulltext-acquisition`).

## Which tool
| Situation | Tool | Read or run |
|---|---|---|
| Semantic web search, academic-domain or research-paper filtering, URL content extraction | Exa | `references/exa-search.md` (+ `exa-search/web-search.md`, `web-extract.md`); `uv run --with exa-py python scripts/exa-search/exa_search.py --help` and `exa_extract.py --help` |
| Deep research reports, PDF/URL extraction, enrich a table of rows, entity discovery (FindAll), recurring monitors | Parallel (`parallel-cli`) | `references/parallel-web.md` (+ `parallel-web/deep-research.md`, `web-extract.md`, `web-search.md`, `data-enrichment.md`, `findall.md`, `monitor.md`) |

## Intake

| Input | Why | If missing |
|---|---|---|
| Question and freshness need | Chooses the tool | Ask |
| Allowed domains | Limits sources | Ask; default to none excluded |
| Budget | Calls are billed | Ask; default to one small query first |
| Any sensitive input? | Queries leave the machine | Stop and ask; default to no sensitive text |

## Rules
- MUST ask before sending queries or rows that contain private, unpublished, patient or participant information to either service.
- MUST get the API key from the environment (`EXA_API_KEY` for Exa) or an authenticated CLI; never print keys or write them to files.
- MUST confirm cost-heavy actions (deep research, enrichment of many rows, monitors) with the user first; tell them it is billed to their account. Pricing is `unverified`; do not quote it.
- MUST record every source URL and retrieval date; claims from web results are `unverified` until a primary source is checked. Prefer primary literature and institutional pages for scientific claims.
- Versions per `references/facts.yaml` (verified 2026-12-22); check `--help` for flags. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Credentials present (not their values) | environment | Check for a nonempty `EXA_API_KEY` or use `parallel-cli` auth status | - |
| exa py: latest | https://pypi.org/pypi/exa-py/json | re-open the source; recorded value `2.31.0 (2026-12-18)` (verified 2026-12-22) | `web_research_apis.exa_py.latest` |
| parallel web: latest | https://pypi.org/pypi/parallel-web/json | re-open the source; recorded value `1.10.0 (2026-12-18)` (verified 2026-12-22) | `web_research_apis.parallel_web.latest` |

## Procedure
1. Ask: question, freshness need, allowed domains, budget, whether any input is sensitive.
2. Choose the tool; read its reference.
3. For Exa, pause if `EXA_API_KEY` is missing or empty so the user can configure it outside chat. For Parallel, check the CLI auth status.
4. Run one small query; inspect results and URLs.
5. Scale only if the first results are relevant; run the gate.

## Verification gate
Every claim in the answer has a URL from the results and the page text (or snippet) supports it: for each claim, search the extracted text for the key phrase or number (script or `grep`); unsupported claims are removed or marked `unverified`. Max 2 fix loops, then report.

## Output contract
```
claim | source URL | retrieval date | supported by text (yes/no) | status (verified|unverified)
Tool + version | queries used | cost-bearing calls made
Not checked: pages behind paywalls, content changed since retrieval
```

## Stop and escalate
| Situation | Action |
|---|---|
| Paywalled or login-only page | Report it; do not try to bypass. |
| Large enrichment or monitor requested | State scope and that it is billed; ask first. |
| Results conflict with a primary source | Prefer the primary source; report the conflict. |

## Worked example
Input: "What is the current guidance on X from agency Y?" Exa search restricted to the agency domain, extract the page, quote the exact sentence with URL and date, gate-check the phrase.
Unverified case: "How much did this cost?" Answer: not known from the tools; check the provider dashboard.

## Known traps
- Semantic search can return confident but irrelevant pages; check each URL.
- Extracted text can drop tables and footnotes; verify numbers on the page.

## Related skills
| Skill | Switch when |
|---|---|
| paper-lookup | you need scholarly records, DOIs, citations |
| fulltext-acquisition | you need the legal full text of a paper |
| document-to-text | you already have the files and need conversion |
