---
name: research-ideation
description: 'Brainstorm and choose research directions when you are stuck, at the beginning of a project, or unsure which question to pursue. Generate fresh ideas and angles, borrow approaches from other fields, question assumptions and trade-offs everyone takes for granted, run a structured brainstorming session with your lab or team, compare and rank candidate projects on how doable and how important they are, and challenge a decision by arguing it from several expert viewpoints with a devil''s advocate. Use when exploring a new problem, pivoting after disappointing results, running out of original ideas, preparing a group discussion or retreat, or deciding between competing options. Not for writing specific hypotheses (use hypothesis-generation), checking whether an idea is novel or already published (use novelty-prior-art-check or literature-review), or designing an experiment.'
license: MIT
compatibility: Python 3.10+ for the scoring scripts (standard library); no network needed; works in a plain chat session.
metadata:
  version: '1.0'
  category: ideation-and-design
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: research ideation, brainstorming, creativity, idea evaluation, devil's advocate, prioritization
---

# Research Ideation

One skill with four modes. Ideas are candidates, never findings: nothing here shows an idea is novel, feasible or true.

## When to use / when not
- Early-stage direction finding, pivots, or ranking a list of candidate projects.
- Not for turning an idea into a testable hypothesis (`hypothesis-generation`), nor for novelty claims (`literature-review`, `paper-lookup`), nor for study design (`experimental-design`).

## Which mode
| Situation | Mode | Read |
|---|---|---|
| Open exploration with named frameworks (problem-first vs solution-first, abstraction ladder, tension hunting, cross-pollination) | Framework ideation | `references/brainstorming-research-ideas.md` |
| Group-style session with independent generation, assumptions, scored matrix, adversarial review, decision log | Facilitated brainstorming (scripted) | `references/scientific-brainstorming.md` (+ `scientific-brainstorming/brainstorming_methods.md`, `facilitation_workflows.md`, `idea_evaluation.md`, `responsible_ai.md`) |
| Need genuinely new angles in CS/AI: bisociation, reformulation, analogy, constraint manipulation, inversion | Creativity frameworks | `references/creative-thinking-for-research.md` |
| Stuck on a decision, or want a stress test from clashing viewpoints (council, devil's advocate) | Council critique | `references/consciousness-council.md` (+ `consciousness-council/advanced-configurations.md`) |

Default path for "help me find a research direction": framework ideation (diverge), then facilitated brainstorming's scoring step (converge), then council critique on the top 3.

## Intake

| Input | Why | If missing |
|---|---|---|
| Field and subfield | Ideas are field-specific | Ask |
| Constraints: time, data, compute, skills | Filters infeasible ideas | Ask; do not assume |
| Success criteria | Needed to score ideas | Ask; propose two and confirm |
| Ideas already on the table | Avoids repeats | Default to none |

## Rules
- MUST get the field, the constraints (time, data, compute, skills) and what counts as success before generating ideas.
- MUST label every idea `candidate`; MUST NOT claim an idea is novel, unexplored or "a gap" without a literature check by `literature-review` or `paper-lookup`; say `unverified novelty`.
- MUST compute weighted scores with `scripts/scientific-brainstorming/evaluate_matrix.py`, not by hand.
- NEVER present council "expert opinions" as real experts' views; they are simulated perspectives.
- Do not cite papers, statistics or named empirical findings from memory; if a reference or idea needs a citation, send it to `paper-lookup`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Whether an idea is already published | `paper-lookup` results | run `paper-lookup`; write `unverified novelty` if skipped | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Intake: field, constraints, success criteria, existing ideas, time box. Ask if missing.
2. Choose the mode (table); read its reference fully.
3. Diverge: produce at least 10 distinct candidates, each as one sentence plus the assumption it depends on.
4. Converge: for facilitated mode run `python scripts/scientific-brainstorming/session_scaffold.py --help`, then fill the register and run `validate_register.py` and `evaluate_matrix.py` (read each `--help` first).
5. Critique the top 3 with the council reference (assign 4-6 clashing perspectives) and record the strongest objection to each.
6. Output the contract. Do not stop until the gate passes.

## Verification gate
`python scripts/scientific-brainstorming/validate_register.py session.json --output validation.json` exits 0 (when the scripted mode was used); every ranked idea has an assumption, a cheapest test, and an objection; every novelty statement is marked `unverified`. Max 2 fix loops, then report.

## Output contract
```
idea | assumption | cheapest first test | score (from script) | strongest objection | novelty: unverified/checked(source)
```
Then `Next step` (one action per top idea) and `Not checked:` (novelty, feasibility, ethics).

## Stop and escalate
| Situation | Action |
|---|---|
| Idea involves human subjects, clinical or dual-use questions | Flag for ethics/regulatory review; do not rank on feasibility alone. |
| User wants a claim of novelty or a gap | Route to literature search; report `unverified` until done. |
| User asks to pick winners for hiring, funding or people decisions | Decline; this skill ranks ideas, not people. |

## Worked example
Input: "I work on soil microbiomes and want a new direction." Intake, 12 candidates via abstraction ladder and cross-pollination, score with `evaluate_matrix.py`, council critique of top 3, table with objections.
Unverified case: "Is nobody studying idea #2?" Answer: unknown; run `paper-lookup` queries first, status `unverified novelty`.

## Known traps
- Brainstorming outputs sound confident; models tend to repeat well-known ideas, so check candidates against a literature search before treating them as new.
- The council reference is a role-play device; do not let it substitute for real peer feedback.

## Related skills
| Skill | Switch when |
|---|---|
| hypothesis-generation | an idea must become a testable hypothesis with predictions |
| literature-review | you must check what is already known |
| experimental-design | the chosen idea needs a study design |
