---
name: policy-brief
description: Turn research evidence into a policy brief, white paper summary, executive summary or technical report for non-academic readers (policymakers, funders, industry), choosing impartial or advocacy mode and checking sources, plain language and length with brief_check.py. Use when the user says "policy brief", "white paper", "executive summary for decision-makers", "briefing note", "POSTnote style", "technical report for the ministry", "evidence summary for policymakers", or "key messages". Not for journal opinion pieces; use perspective-and-commentary instead. Not for lay-audience press releases or blog posts. Not for grant proposals; use research-grants instead.
license: MIT
compatibility: Python 3.9+ standard library. Offline. The length and format of a brief are set by the commissioning body and must be taken from it.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: policy brief, white paper, executive summary, briefing, evidence summary, plain language, technical report
---

# Policy brief

A brief serves a reader who has minutes, no specialist background and a decision to make.
The agent's job is to compress verified evidence, not to add persuasion or invented figures.

## When to use / when not

- Use for briefs, white papers, evidence summaries and executive summaries aimed at non-academic decision-makers.
- Use `perspective-and-commentary` for opinion pieces aimed at researchers.
- Use `scientific-writing` (`technical-report` type) for a versioned lab or project report.
- Use `abstract-and-title` for a lay summary of a single paper.
- Use `research-grants` for funder-facing proposals and impact statements.

## Intake

| Input | Why | If missing |
|---|---|---|
| Audience and decision (who decides what, by when) | Sets content and tone | Ask; do not guess |
| Mode: impartial (describe evidence and options) or advocacy (recommend) | Different rules; see Rules | Ask. Default to impartial if the user cannot say |
| Commissioning body's template and length limit | Limits vary by body | `[UNVERIFIED: no limit given]`; do not invent one |
| Evidence base: papers, datasets, reports (with IDs or DOIs) | Every number needs a source | Ask; run the literature skills only if the user asks |
| Who is affected and who must act | Recommendations need actors | `[ACTOR: ?]` in the draft |
| Disclosures: funder, conflicts, review status | Credibility | Ask; `[INPUT NEEDED]` |

## Rules

- MUST decide the mode first. Impartial: no recommendations, no opinions, show balance and uncertainty. Advocacy: recommendations must be explicit, numbered, and each names the actor who should act.
- MUST give every sentence with a number a source tag ([S1], DOI, URL). The tag points to a row in `sources.csv` that the agent opened.
- MUST state uncertainty and evidence gaps in plain words. NEVER round a range into a point, or "may" into "will".
- NEVER invent statistics, cost figures, quotes from officials, case studies or stakeholder views. NEVER describe a source's finding more strongly than the source does.
- Do not state a brief's length, format, template or review process from memory; get them from the commissioning body or `references/facts.yaml`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Length and format | Commissioning body's guidance | Ask the user for it or open it | none: no universal limit |
| Impartial-briefing conventions | UK POST guidance (an example of the impartial style) | Open `source` | `post.*` |
| Every statistic | The cited source | Open it; record page or table in `sources.csv` | none |

## Procedure

1. **Set mode and limits.** Write `brief_spec.md`: audience, decision, mode, max words, template. Done when the user confirms.
2. **Build `sources.csv`** (`id,citation,url_or_doi,pages,status`). Verify each source with the `citation-verification` skill's `verify_citations.py` when it has a DOI. Status is verified only when opened.
3. **Write the claim list**: one line per claim: text, source id, strength (strong / mixed / weak evidence). Drop claims with no source.
4. **Outline** with these headings: Key messages (top), Context, What the evidence shows, Uncertainties and gaps, then Options (impartial) or Recommendations (advocacy). Optional boxes for definitions and cases.
5. **Draft** at a plain reading level: short sentences, active voice, define acronyms at first use, one idea per paragraph. Tag every number.
6. **Check.** Run `python scripts/brief_check.py brief.md --mode <advocacy|impartial> --max-words <N> --json`. Expect exit 0. Fix errors and rerun; do not stop until it passes (max 2 loops, then report).
7. **Source fidelity pass.** For each tagged sentence, re-open the source and confirm it says that. List mismatches as `unverified`.
8. **Report** per the Output contract. The agent never sends the brief.

## Verification gate

`brief_check.py` exits 0 with the right `--mode` and the limit from the commissioning body; step 7 done; no `[UNVERIFIED]` markers remain in the final text unless reported. Max 2 fix-and-rerun loops.

## Output contract

```
Audience/decision: <...>   Mode: <impartial|advocacy>   Limit: <N words, from X | unverified>
Gate: brief_check.py -> exit <n>, errors <n>, warnings <n>, grade ~<g>
Claims: | claim | source id | evidence strength | status verified/unverified/missing |
Recommendations (advocacy): | # | action | actor | source ids |
Not checked: political feasibility, cost estimates, stakeholder views, legal review, whether sources were peer reviewed
```

## Stop and escalate

| Situation | Action |
|---|---|
| User asks for advocacy using evidence that only partly supports the ask | Write what the evidence supports; flag the gap; do not stretch it |
| A cost or impact number has no source | `[INPUT NEEDED]`; offer to compute it only from supplied data with a script |
| The brief names a government, company or person critically | Stop; recommend legal or communications review before circulation |
| Commissioning body sets no limit and no template | Ask; if unavailable, write `Limit: unverified` and keep the draft short |
| Sources contradict each other | Present both with their strength; do not pick one silently |

## Worked example

Input: "Two-page brief for the city council on cooling centres; advocacy." Sources: 3 DOIs from the user. Draft has Key messages first; recommendation 1 "The city council should open cooling centres when forecast heat exceeds the local alert threshold [S2]" names the council. `brief_check.py` -> exit 1 `number-no-source` on a sentence with "30%": add [S1] after opening S1 and confirming the figure, rerun -> exit 0.

Case with no answer: "How many lives would this save?" No source gives it; output `[INPUT NEEDED: source or model for lives saved]` and the claim is not written.

## Known traps

- Impartial briefs from bodies such as UK POST do not make recommendations; adding them changes the product (checked 2026-12-22).
- POSTnotes may exceed four pages since 2022 but keep a word limit; do not assume "two pages" applies elsewhere.
- Flesch-Kincaid grade is a rough indicator; domain terms raise it legitimately.

## Related skills

| Skill | Switch when |
|---|---|
| `perspective-and-commentary` | Opinion for researchers |
| `scientific-writing` | Technical report or paper |
| `citation-verification` | Verify sources |
| `abstract-and-title` | Lay summary of one paper |
