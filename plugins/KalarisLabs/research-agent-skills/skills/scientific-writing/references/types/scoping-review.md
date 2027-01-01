# Scoping review (PRISMA-ScR)

Maps the extent, range and nature of evidence on a broad question, framed as PCC
(Population, Concept, Context). Charts data from sources; critical appraisal is
optional. Use `systematic-review-prisma` when the question is an effect estimate
(PICO) that needs risk-of-bias assessment or meta-analysis. Use `literature-review` to
run and log the searches and screening.

## Reporting guideline

PRISMA-ScR: 20 essential items plus 2 optional ones (`facts.yaml`: `prisma_scr.items`,
`prisma_scr.optional_items`). Fetch the current checklist from
https://www.prisma-statement.org/scoping and fill the "reported on page" column with
real locations. The bundled selector returns it:

```bash
python3 scripts/select_reporting_guidelines.py select --study-design scoping_review
```

Methods frameworks often cited alongside it: JBI scoping review guidance and Arksey &
O'Malley (2005). Cite the version the authors actually followed.

## Required structure (follows the checklist order)

| Section | Contract |
|---|---|
| Title | Identifies the report as a scoping review. |
| Abstract | Structured: background, objectives, eligibility, sources of evidence, charting methods, results, conclusions. |
| Introduction | Rationale and objectives stated as PCC questions. |
| Methods | Protocol and registration (or "not registered"), eligibility, information sources with dates, full search for at least one database, selection process, charting process, data items, synthesis method. |
| Results | Selection counts (flow diagram), characteristics of sources, charted results mapped to the questions. |
| Discussion | Summary of evidence, limitations, conclusions tied to objectives. |
| Funding | Sources and roles. |

## Research before writing

1. Get the protocol (OSF, JBI registry, or the user's file). If none exists, say so in
   Methods; do not invent a registration.
2. Get the search log: every database, platform, full string, date run, hits. The full
   strategy for at least one database goes in an appendix verbatim.
3. Get screening counts from the screening tool export, not from memory. Use
   `systematic-review-prisma` `prisma_flow.py` to draw the flow diagram from counts.
4. Get the charting form and the charted table; results are tabulated from it.

## Section contracts

```yaml
section: results_charting
purpose: "Reader sees what kinds of evidence exist for each PCC question"
required_moves: [selection_counts, source_characteristics_table, mapping_by_question, gaps_observed]
required_inputs: [screening_export, charting_table]
forbidden: [pooled effect estimates, "evidence shows X works", counts not in the screening export]
checks: [counts_match_flow_diagram, check_consistency]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json   # flow counts as N IDs
python3 scripts/select_reporting_guidelines.py check reporting_coverage.json
```
