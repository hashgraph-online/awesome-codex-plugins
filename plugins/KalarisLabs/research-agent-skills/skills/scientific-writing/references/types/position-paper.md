# Position paper

Argues that a field should change what it believes or does, with evidence and against
the strongest counter-position. Examples: position tracks at ML conferences, society
position statements, "call to action" articles. Shorter opinion pieces (comment,
perspective, editorial, news and views) belong to `perspective-and-commentary`, which
also owns the claim-balance check used here.

## Reporting guideline

None. Venue rules govern: for a conference position track, fetch that track's call
(it is separate from the main track and has its own reviewing criteria). See
`ml-paper-writing` for ML venues.

## Required structure

| Section | Contract |
|---|---|
| Position statement | One sentence the paper defends, in the title or first paragraph. |
| Context | Why the question is open now, with verified sources. |
| Arguments | Each argument: claim, evidence (`E` IDs or the user's data), and what would weaken it. |
| Strongest counter-position | Stated fairly, in the form its proponents would accept, with citations. |
| Response | Why the position holds despite the counter-position, or where it concedes. |
| Call to action | Specific actors and actions. |
| Limitations | Scope of the argument. |

## Research before writing

1. Ask the user for the position in one sentence and the two or three main arguments.
2. Find and verify the best published statements of the opposing view; quote them with
   locators. A straw man is a review failure.
3. Build an argument map (claims typed as fact, opinion or prediction, each fact with
   evidence) and check it with `perspective-and-commentary`'s `claim_balance.py`.

## Section contracts

```yaml
section: counter_position
purpose: "A proponent of the other view would recognise their argument"
required_moves: [counter_claim_quoted_with_locator, its_best_evidence, response_or_concession]
required_inputs: [verified_E_ids_for_opposing_view]
forbidden: [unattributed "some argue", invented consensus, opinions presented as facts]
checks: [claim_balance, audit_claims]
```

## Checks

```bash
python3 scripts/audit_claims.py paper.md claims.csv source_manifest.json
python3 scripts/section_budget.py paper.md --limits limits.json --exclude References --json
```
