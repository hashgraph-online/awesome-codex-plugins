# Thesis or dissertation chapter

A chapter of a thesis: introduction or literature chapter, a research chapter (often a
paper adapted for the thesis), or a general discussion. The university's regulations
and the supervisor decide the format. For a thesis proposal or prospectus, this file is
not the right one; ask the user and use the proposal workflow instead.

## Reporting guideline

Research chapters follow their design guideline, exactly as a paper would. The thesis
regulations decide everything else.

## Required structure

| Chapter kind | Contract |
|---|---|
| General introduction | Problem, aims of the thesis, how the chapters answer them (chapter map). |
| Literature chapter | Thematic synthesis (see `narrative-review.md`), ending in the gaps the thesis addresses. |
| Research chapter | IMRaD; a linking preface that says how it fits the thesis; the publication status and co-author contribution statement where the regulations require it. |
| General discussion | Synthesis across chapters, contributions, limitations, future work. |

## Research before writing

1. Fetch the university's current thesis regulations and formatting guide; record URL
   and date. Copy word limits, required declarations and citation rules into `limits.json`.
2. For a chapter based on a published or submitted paper: check the publisher's
   copyright or licence terms for thesis reuse; record the clause. Check the regulations
   for the required statement of the candidate's contribution and co-author agreement.
3. Keep notation, abbreviations and terminology consistent across chapters: build one
   glossary table and check each chapter against it.
4. Verify every citation (`E` IDs). A thesis is often checked for text overlap; cite
   your own published text as the regulations require.

## Section contracts

```yaml
section: research_chapter_preface
purpose: "Examiner sees where this chapter fits and who did what"
required_moves: [link_to_thesis_aims, publication_status, candidate_contribution_statement]
required_inputs: [publication_record, coauthor_agreement_if_required]
forbidden: [overstated candidate contribution, publication status not confirmed by the user]
checks: [regulation_items_present]
```

## Checks

```bash
python3 scripts/section_budget.py chapter.md --limits limits.json --exclude References --json
python3 scripts/check_consistency.py consistency_manifest.json
```

Glossary consistency is a manual pass against the glossary table.
