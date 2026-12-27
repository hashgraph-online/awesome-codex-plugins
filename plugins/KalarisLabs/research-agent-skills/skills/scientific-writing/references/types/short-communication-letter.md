# Short communication, letter, brief report, research note

One finding, reported completely, under tight word, display and reference caps. Names
differ by venue (Letter, Brief Communication, Short Report, Research Note, Rapid
Communication). A *letter to the editor* that comments on a published paper is
`perspective-and-commentary`, not this type.

## Required structure

| Section | Contract |
|---|---|
| Title | States the single finding or object. |
| Abstract or standfirst | Often unstructured and short; copy the cap from the venue. |
| Main text | Context (2-4 sentences) -> what was done -> the one result -> what it means. Headings only if the venue allows them. |
| Methods | Often moved to an online Methods section or supplement; still complete. |
| Displays | Usually 1-4 figures/tables; copy the cap. |
| Declarations | Same as a full article. |

## Reporting guideline

The study design decides the guideline, exactly as for a full article (run
`select_reporting_guidelines.py select --study-design <design>`). A short format does
not remove checklist items; move them to Methods or the supplement and record the
location.

## Research before writing

1. Fetch the venue's page for this article type. Record: main-text word cap, what the cap
   excludes (abstract, Methods, legends, references), display cap, reference cap.
   Write them into `limits.json`. If the page gives no number, write
   `[UNVERIFIED: no limit stated on <URL>, <date>]` and ask the user.
2. Ask the user to state the one claim in one sentence. If they give two independent
   claims, stop and ask whether this should be a full article instead.
3. Pick the displays that carry that claim; everything else goes to the supplement.
4. Build the evidence record as for a full article (`references/evidence_workflow.md`).

## Section contracts

```yaml
section: main_text
limit: {source: limits.json}
purpose: "One claim, fully supported, readable in five minutes"
required_moves: [context, question, approach, key_result_with_uncertainty, meaning, main_limitation]
required_inputs: [one_sentence_claim, key_display, analysis_outputs]
forbidden: [secondary findings presented as main, results not in analysis outputs, limitation omitted to save words]
checks: [section_budget, check_consistency, audit_claims]
```

## Checks

```bash
python3 scripts/section_budget.py manuscript.md --limits limits.json --exclude References --exclude-captions --json
python3 scripts/check_consistency.py consistency_manifest.json
```

Count displays and references by hand against the copied caps; the script counts words only.
