---
name: perspective-and-commentary
description: Write a perspective, commentary, opinion piece, editorial, correspondence or ML position paper as an argument map in which every factual premise has a verified source, opinions are labelled, and a real counter-argument is answered. Use when the user says "perspective article", "commentary", "opinion piece", "viewpoint", "letter to the editor", "correspondence", "position paper", "NeurIPS position track", or "write a Comment for Nature". Runs argument_map_check.py. Not for reviews of the literature; use scientific-writing (narrative-review) instead. Not for policy briefs for non-academic readers; use policy-brief instead. Not for original findings; use scientific-writing instead.
license: MIT
compatibility: Python 3.9+ standard library. Offline. Venue limits differ by journal and year and must be fetched from the venue; facts.yaml holds only the ones checked on 2026-12-22.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: perspective, commentary, opinion, viewpoint, editorial, correspondence, position paper, argument
---

# Perspective and commentary

An opinion piece is judged on the strength of its argument and the honesty of its
evidence. Opinion is allowed; invented evidence and invented consensus are not.

## When to use / when not

- Use for pieces whose main product is a stated viewpoint with supporting evidence.
- Use `scientific-writing` (`narrative-review`, `position-paper` types) when the user wants a review or a general argued paper without a specific journal format. This skill adds the argument-map gate for opinion pieces.
- Use `policy-brief` when the readers are policymakers, not researchers.
- Use `ml-paper-writing` for the rest of NeurIPS or ICML submission mechanics.
- Use `cover-letter-to-editor` for a presubmission enquiry or pitch letter.

## Intake

| Input | Why | If missing |
|---|---|---|
| The position in the user's words | Must be the author's, not yours | Ask; do not propose one |
| Target outlet and article type | Length, structure, solicitation and peer review differ | Ask; write `[UNVERIFIED]` for limits until the guide is opened |
| Evidence the user has (papers, data, DOIs) | Premises need sources | Ask. No source means the premise stays `[INPUT NEEDED]` |
| The strongest opposing view the user knows | The counter-argument must be real | Ask; if none, search and cite one, then ask the user to confirm it is fair |
| COI, funding, AI-use disclosures | Required at most outlets | Ask |

## Rules

- MUST write the position as one to three sentences before drafting; the user approves it.
- MUST keep opinion and evidence apart. Premises carry a DOI, URL, PMID or ledger ID; opinions are marked as opinion in the argument map and phrased as such ("I argue", "we propose").
- MUST answer at least one named, cited counter-argument, not a vague "critics may say".
- NEVER write "studies show", "it is well known", "the consensus is" without naming the studies. NEVER invent a consensus, quote, statistic or survey result.
- NEVER include new unpublished results in a non-primary article type unless the outlet's guide allows it.
- Do not state outlet word limits, reference limits, solicitation rules or AI policies from memory; read `references/facts.yaml`, open the venue's guide, and re-check. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Is the piece commission-only? | The outlet's article-types page | Open it | `nature.comment.unsolicited` (example) |
| Word, reference and display limits | Same page, this journal | Open it; limits differ between sister journals | `nature_family.limits_vary` |
| May the piece contain new results? | Same page | Open it | `nature.nonprimary.no_new_results` |
| ML position track rules | Current NeurIPS (or other) call | Open it | `neurips2026.position.*` |
| AI-use policy | The call or author guide | Open it; tracks within one venue can differ | `neurips2026.position.ai_policy` |

## Procedure

1. **Fix the position.** Write it in up to 3 sentences in `position.md`. Done when the user approves.
2. **Fetch the venue's rules** (limits, structure, solicitation, AI policy) from the outlet; record URL and date in `limits.json` as `{"section": words}`. If the piece needs an invitation, tell the user and stop drafting.
3. **Build `argument_map.csv`** (see `assets/argument_map_example.csv`): one position row, premise rows with sources, opinion rows, at least one counter row with a source and a reply row. Sources come from the user's materials or verified lookups (`paper-lookup`, `citation-verification`).
4. **Run the gate.** `python scripts/argument_map_check.py argument_map.csv --json`. Expect exit 0. Fix errors and rerun; do not stop until it passes (max 2 loops, then report).
5. **Draft** following the structure for the type in `references/structures.md`. Every factual sentence traces to a premise id; write the id in a comment.
6. **Check length.** Use the `scientific-writing` skill's `section_budget.py draft.md --limits limits.json --json`. Exit 0 required.
7. **Citations.** Run the `citation-verification` skill's `verify_citations.py` on the `.bib`; no `mismatch` or `not-found` remains.
8. **Report** per the Output contract.

## Verification gate

`argument_map_check.py` exits 0; `section_budget.py` exits 0 against limits fetched from the venue; citation verification has no unresolved entries. Max 2 fix-and-rerun loops.

## Output contract

```
Position: <1-3 sentences> (approved by user: yes/no)
Venue and type: <name> (rules from <URL>, checked <date>)
Argument map: <rows>, errors <n>, warnings <n>
Counter-arguments answered: <list with sources>
Disclosures: COI <text|missing>, funding <text|missing>, AI use <text|missing>
Claims: | id | claim | source | status verified/unverified/missing |
Not checked: soundness of the reasoning, fairness of the counter-argument, whether the venue will accept an unsolicited piece
```

## Stop and escalate

| Situation | Action |
|---|---|
| Outlet is commission-only | Stop; tell the user to pitch the editor (`cover-letter-to-editor`) |
| The user's position rests on a claim with no source | Mark `[INPUT NEEDED]`; do not search for convenient support and present it as the user's evidence |
| User asks for an invented quote or survey result | Refuse; offer to describe what a survey would need to show |
| The piece needs new data to be convincing | Route to a research article type |
| The position concerns named individuals' conduct | Stop; ask for the user's institutional or legal review before drafting |

## Worked example

User: "Write a Comment that funders should check data sharing at final report." Position approved (1 sentence). The user supplies two DOIs. Map: P1 and C1 each cite a DOI; opinion P2 is labelled. Gate: first run exit 1 `counter-unanswered` -> add reply R1 -> exit 0. Draft cites P1, C1 only. Limits from the outlet page: 1,000-2,000 words; `section_budget.py` exit 0.

Case with no answer: "Add a line that 90% of researchers support this." No source -> refuse, write `[INPUT NEEDED: source for researcher support]`.

## Known traps

- Sister journals under one publisher set different limits for the same article name; do not reuse one journal's numbers (observed 2026-12-22, Nature vs Nature Physics vs Nature Cancer).
- Tracks within one conference may have different LLM policies (the NeurIPS position track's policy differs from the main track's, 2026-12-22).
- A "balanced" counter-section that attacks a strawman fails the spirit of the gate even when the script passes.

## Related skills

| Skill | Switch when |
|---|---|
| `scientific-writing` | Review, original article or generic position paper |
| `policy-brief` | Audience is policymakers |
| `ml-paper-writing` | Full ML conference submission |
| `cover-letter-to-editor` | Pitch or presubmission enquiry |
| `unslop-academic-writing` | Final prose polish (`--claims` pass) |
