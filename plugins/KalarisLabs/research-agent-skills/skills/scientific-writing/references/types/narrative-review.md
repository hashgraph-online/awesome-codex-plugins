# Narrative review

A thematic synthesis of a field written by people who know it, with a described (not
necessarily exhaustive) search. Not a systematic review: no protocol registration,
no dual screening, no pooled estimates. If the user wants any of those, route to
`systematic-review-prisma`. For running the searches and building the source set, use
`literature-review`; this file covers writing the article.

## Required structure

| Section | Contract |
|---|---|
| Title | Topic and scope; "a narrative review" or "review" if the venue asks for it. |
| Abstract | Scope, aims, main themes, main open questions. No invented counts. |
| Introduction | Why the topic matters to this readership now (SANRA item 1) and concrete aims or questions (item 2). |
| Search approach | Databases, date run, terms, inclusion choices (item 3). Can be a short paragraph plus a supplement. |
| Thematic sections | One heading per theme. Each paragraph synthesises several sources; no study-by-study listing. |
| Open questions / outlook | Gaps that follow from the synthesis, not a wish list. |
| Conclusion | Answers the stated aims. |

## Quality yardstick

There is no EQUATOR reporting guideline for narrative reviews. SANRA (Scale for the
Assessment of Narrative Review Articles) is an appraisal scale with six items rated
0-2; see `references/facts.yaml` keys `sanra.items` and `sanra.status`. Use it as a
self-check, never as a claim of compliance ("SANRA-compliant" is not a thing).

| SANRA item | What the draft must show |
|---|---|
| 1 Importance | Explicit reason the topic matters for this readership |
| 2 Aims | One or more concrete aims or questions |
| 3 Literature search | Search terms, sources and inclusion criteria described |
| 4 Referencing | Every key statement has a verified reference |
| 5 Scientific reasoning | Each argument names the study designs / level of evidence behind it |
| 6 Presentation of data | Effect sizes with uncertainty; absolute as well as relative measures |

## Research before writing

1. Agree scope and aims with the user in writing (two to four questions).
2. Run and log searches (`literature-review` skill): database, query string, date, hits.
3. Build the source manifest; every cited source gets an `E` ID and human verification.
4. Group sources into themes in a table (theme -> E IDs -> what they agree/disagree on)
   before drafting. A theme with one source is a note, not a section.

## Section contracts

```yaml
section: thematic_section
purpose: "Reader learns what the evidence says on this theme and how strong it is"
required_moves: [theme_claim, convergent_evidence, divergent_evidence, evidence_strength, open_question]
required_inputs: [theme_table, verified_E_ids]
forbidden: ["Smith et al. found... Jones et al. found..." chains, claims from abstracts only, uncited consensus statements]
checks: [audit_claims, every_key_statement_has_E_id]
```

## Checks

```bash
python3 scripts/audit_claims.py manuscript.md claims.csv source_manifest.json
python3 scripts/validate_manifest.py source_manifest.json --kind source --require-verified
python3 scripts/section_budget.py manuscript.md --limits limits.json --exclude References --json
```

Record a SANRA self-score per item with the paragraph that earns it; report items
scored 0 or 1 to the user as gaps.
