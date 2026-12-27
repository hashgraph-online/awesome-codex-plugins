---
name: verify-citations
version: 0.1.0
description: Verify academic DOIs, detect retracted papers, audit Markdown/LaTeX/BibTeX references for author and year drift, and format APA 7th, IEEE, and BibTeX citations against Crossref and OpenAlex.
author:
  name: Lewis Muguna
  url: https://github.com/lewis-hue
---

# Verify Citations Skill

Use the `the-eye-citation` MCP server tools before accepting or exporting academic references.

## Tools

- `verify_doi`: Check a single DOI against live Crossref and OpenAlex APIs and report status (`VERIFIED`, `RETRACTED`, `NOT_FOUND`, or `ERROR`) plus canonical title, authors, year, and venue.
- `audit_citations_text`: Extract DOIs and BibTeX entries from Markdown, LaTeX, or BibTeX text and flag fabricated DOIs, retracted papers, and author/year metadata drift.
- `format_citation_from_doi`: Resolve canonical registry metadata for a DOI and render verified APA 7th, IEEE, or BibTeX reference strings.

## Workflow

1. Run `audit_citations_text` on the draft section or `.bib` file.
2. Inspect every `NOT_FOUND`, `RETRACTED`, and `MISMATCH` finding with the user before rewriting any citation.
3. Use `format_citation_from_doi` to generate clean replacement entries only from verified DOIs.
