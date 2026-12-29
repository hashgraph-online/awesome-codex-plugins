# Technical report or white paper

A versioned document from a lab, project, consortium or organisation: technical
specifications, evaluation results, project deliverables, internal or public reports.
For a short document aimed at decision-makers, use `policy-brief` instead.

## Reporting guideline

None for the form. Embedded studies follow their design guideline. Organisational
templates (funder deliverable templates, institutional report series) govern layout;
fetch the template.

## Required structure

| Section | Contract |
|---|---|
| Title page | Title, authors, organisation, report number or series, version, date, licence, persistent identifier if deposited. |
| Executive summary | Findings and recommendations a reader can act on without reading further; every number appears in the body. |
| Scope and audience | What the report covers and does not cover. |
| Methods / approach | Enough to reproduce or audit. |
| Results / findings | With uncertainty and data sources. |
| Recommendations (if any) | Each tied to the findings that support it. |
| Version history | Version, date, what changed. |
| Appendices | Data tables, code links, glossary. |

## Research before writing

1. Ask who commissioned the report, the audience, the template, and whether it will be
   public. Confidential reports stay local (see `references/authorship_ai_confidentiality.md`).
2. Get the data and analysis outputs; record numbers as `N` IDs.
3. Decide the version number and date with the user; never reuse a previous version
   number for changed content.
4. If deposited (institutional repository, Zenodo or similar), the user deposits it; do
   not invent a DOI before deposit.

## Section contracts

```yaml
section: executive_summary
purpose: "Decision-maker can act after reading one page"
required_moves: [purpose, key_findings_with_numbers, recommendations, main_uncertainty]
required_inputs: [final_results]
forbidden: [numbers not in the body, recommendations without supporting findings]
checks: [check_consistency]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/section_budget.py report.md --section "Executive summary<=500" --json   # use the template's limit
```
