# Book chapter (edited volume or handbook)

A chapter commissioned by volume editors. The publisher's author brief and the editors'
instructions govern length, structure, reference style and figure rules.

## Reporting guideline

None for the chapter form. Reviews inside a chapter follow `narrative-review.md`;
primary data inside a chapter follow its design guideline.

## Required structure

Get it from the editors' brief. Common elements: title, abstract and keywords (for
indexing), chapter sections, summary or key points box, references in the volume's
style, figure permissions log.

## Research before writing

1. Get the author brief and the contract terms the user agreed to (length, deadline,
   style, copyright or licence, whether preprints are allowed). Copy numbers into
   `limits.json`; if the brief is silent, ask the editors through the user.
2. Ask which other chapters cover nearby topics, so the chapter does not duplicate them.
3. Build a permissions log for every figure or table reused from elsewhere: source,
   rights holder, licence or permission reference, status (requested/granted/denied).
   A figure without granted status cannot go in the final file.
4. Verify every citation (`E` IDs) as for a review.

## Section contracts

```yaml
section: chapter_body
purpose: "Reader gets an authoritative, self-contained treatment within the volume's scope"
required_moves: [scope_statement, organised_sections, key_points, further_reading]
required_inputs: [editor_brief, outline_approved_by_editors]
forbidden: [text reused from the authors' published papers without permission or citation, reproduced figures without granted permission]
checks: [section_budget, permissions_log_complete, audit_claims]
```

## Checks

```bash
python3 scripts/section_budget.py chapter.md --limits limits.json --exclude References --json
python3 scripts/audit_claims.py chapter.md claims.csv source_manifest.json
```
