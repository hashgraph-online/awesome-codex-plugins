---
name: job-compare
description: "Compare several roles, or several offers, side by side and recommend an order. Puts the same facts next to each other for every role (TrueInterview's match score when connected, the A–F grade of a local evaluation otherwise; whether it is still open; its legitimacy and confidence; any hard stop; the effort to apply and how long the process runs; pay as stated), weighs ten dimensions against the candidate's own targets, names the trade-offs that decide it in plain words, and ranks them with what would change the order. Use when the candidate says \"compare these\", \"which should I apply to first?\", \"A or B?\", \"rank my shortlist\", \"which offer should I take?\"."
---

# Compare roles

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

The same facts for every role, side by side, then an order and the reason for it. Lead with the order. The fit score stays the one the candidate already knows. The weighing below orders these roles against each other and is never shown as a fit score.

## Steps

1. **The roles.** Two to five: links, job ids, tracked rows, rows on their to-apply list (`get_shortlist`<!--local-->, or locally `job-agent list`<!--/local-->), or postings already evaluated. More than five: a quick pass first (title, level, location and deal-breakers, one line each), then compare the ones they pick. Ask for any that are missing.
2. **The same facts for each.**
   - `get_job` with all the `job_ids` at once: the requirements, `eligibility[]`, `pay` as stated, whether it is `tracked`, and any stored `match`.
   - The score: a stored `match` is free; reuse it. For the rest, `match_resume_to_job` with `job_ids` (up to ten in one call); a role found elsewhere goes in on its own as `job_description`, the whole text.
   - The process: `get_company_intel` for each company, with its rounds, how reported loops went and the topic mix, as reported and with counts.
   <!--local-->
   - Locally: the report in `reports/` for each role already evaluated; a role without one gets the `job-evaluate` evaluation first. `job-agent check <url>` says whether each is still open.
   <!--/local-->
3. **The gates, for each,** as `job-evaluate` runs them: still open (and listed by the employer itself, for a job board's copy), a hard stop, the legitimacy tier, confidence. One that came through an agency they haven't confirmed waits for their answer; with nobody there, compare it and say so. A closed role leaves the comparison with a line saying so; an unreadable one stays out until they paste its text.
4. **The table.** Roles as columns, the same rows for each; a fact you don't have reads "unknown", never a guess. Every role shows its link and its legitimacy.
5. **The weighing:** ten dimensions, each against what this candidate wants (below).
6. **The trade-offs that decide it**, two or three, in plain words: "B pays more as stated, but most of it is commission; A's base is written out." "A is a level up, which means a harder loop and a bigger step for your goal." "C answers fastest: two rounds reported."
7. **The order**, with one line of reason per role (below).
8. **What would change the order**, one line for each close call: "If A confirms the base, it moves to first." "If B sponsors, it beats C."
9. **Save what they decide.** On their word: roles to apply to on their to-apply list (`update_shortlist` with `action: "add"`) or tracked as saved (`track_application` with `status: "saved"`); a role they rule out, `skip_job` with `why`.<!--local--> Locally, `job-agent list add --company … --role … --url …`, and for one they rule out that is tracked, `job-agent track set <id> --status skipped`.<!--/local--> A new constraint they state along the way ("nothing under 80k", "no more agencies"): `save_context_note` with topic `constraints`. Say what you saved in one line.

The legitimacy signals and tiers: `job-evaluate`'s `references/legitimacy.md`.

Pay terms by country (CTC vs in-hand, a 13th-month salary, notice periods): `job-evaluate`'s `references/markets.md`.

## The table

|  | <Role A> | <Role B> |
| --- | --- | --- |
| **Link** | <the employer's own posting when confirmed> | |
| **Score** | <84%, strong; or B (76/100)> | |
| **Weakest part** | <the weakest dimension, in a few words> | |
| **Open** | <confirmed at the employer, posted 5 days ago> | |
| **Legitimacy** | <tier, and the signal behind it when it isn't High confidence> | |
| **Confidence** | <High, Medium or Low, from a local evaluation; else what is still open> | |
| **Hard stops** | <none, or the rule and the posting's sentence> | |
| **Level** | <theirs, one up, one down> | |
| **Biggest gap** | <a real gap, or a résumé gap that an edit fixes> | |
| **Pay as stated** | <verbatim, with what it includes ("base", "OTE", "up to"), or "not stated"> | |
| **Work model** | <remote, hybrid with days, on-site; the location> | |
| **Effort to apply** | <a tailored CV, a letter, a long form, a take-home> | |
| **Process** | <rounds as reported; any timing reported> | |

Compare like with like: all match percentages, or all local grades. If one role only has the other kind, say so; never convert one into the other.

## The weighing

Points out of 100, for ordering these roles only. Judge each one against the candidate's own targets, level, pay, places and culture requirements (`list_context_notes`, and their search settings<!--local-->, or locally `profile/profile.yml`<!--/local-->), never against a typical candidate. Where they have set nothing, judge it against the market for the role.

| Dimension | Points | Full points | In between | Fewest points |
| --- | --- | --- | --- | --- |
| Their target role | 25 | exactly a role they target | 20, 15, 10 | 5: unrelated, or it matches none of their targets |
| Match with the résumé | 15 | 90% or more | 12, 9, 6 | 3: under 40% |
| Level | 15 | the level they want | 9: one step from it | 3: far from it, up or down |
| Pay | 10 | at or above the top of their range | 6: inside it; 4: below it | 2: below their minimum |
| Growth | 10 | a clear path to the next level | 8, 6, 4 | 2: a dead end |
| Location | 5 | fits what they accept | 4, 3, 2 | 1: conflicts with it |
| Company's reputation | 5 | a top employer | 4, 3, 2 | 1: red flags |
| Technology | 5 | current and well supported for their target roles | 4, 3, 2 | 1: legacy or end of life |
| Speed to an offer | 5 | a fast process | 4, 3, 2 | 1: six months or more |
| Culture | 5 | meets their culture requirements | 4, 3, 2 | 1: contradicts them |

- **Their target role:** with no targets set, the default kinds of role count as targets (`job-evaluate`).
- **Match** is the percentage or the grade's total they already have, never a new one.
- **Pay with no range set:** 10 for the top quarter of the market for the role, 2 for below the market or below their minimum. Use the stable cash the posting supports, not the top of an "up to" range.
- **Culture with no requirements set:** company size, remote policy and stability, when stated.
- **A fact nobody has** is "unknown", never a middle score. Leave that dimension out for every role, so the totals stay comparable, and say so ("out of 90: neither states pay").
- One line of reason per cell that decides the order. Show the total as "weighing", beside the fit score and never in its place. The weighing doesn't see legitimacy, a closed role or a hard stop: those come first in the order.

The culture check and the default kinds of role: `job-evaluate`'s `references/fit.md`.

## The order

1. **Out:** closed roles and hard stops, each with its reason.
2. **Last:** a Suspicious posting, until the checks that would settle it come back clean.
3. **Then by the weighing.** Within about five points it is a tie: decide by what they said they want (their goals and targets: `list_context_notes`<!--local-->, or `targets.why` in `profile/profile.yml`<!--/local-->), then by how soon each could produce an answer. When the weighing and the fit score disagree on the order, say which dimensions make the difference.
4. **Timing.** Fast processes give an answer, and a data point, sooner. When they want offers to land together, so they can compare them, start the longest processes first.

Below their bar (grade C by default, or their `min_match_score`): say so for that role and recommend against it. If they want it anyway, that's their call.

## Offers

Two or more offers in hand: read each one with `job-offer` first (its clauses and its pay, part by part), then set them side by side here:

|  | <Offer A> | <Offer B> |
| --- | --- | --- |
| **Guaranteed cash** | <base and guaranteed parts, as the offer states them> | |
| **Variable cash** | <bonus or commission, target or guaranteed, and its history if stated> | |
| **Equity** | <amount, vesting, and what it is worth as they hold it, or "unknown"> | |
| **Level and scope** | | |
| **For their goals** | <what it does for the direction they want> | |
| **Team and culture** | <signals, each with its source> | |
| **Work model and location** | | |
| **Start date, notice** | | |
| **Answer due by** | | |

- Numbers only as the offers state them. Never estimate a figure an offer doesn't give, and never work out take-home pay.
- Deadlines first. An offer that expires before another can be decided needs a plan: asking for more time, or speeding up the slower process. Any message to an employer is a draft for them to send.
- The decision is theirs. Recommend, give the trade-off in a line, and stop. Negotiation drafts and tracker moves for an offer belong to `job-offer`.

## Don't

- Don't present the weighing as a fit score, change its weights without their word, or use it for a single role. The fit score is the match percentage<!--local--> or the local grade<!--/local-->.
- Don't compute your own percentage. If `ai_allowance_exhausted`, compare each role's `requirements` with `get_resume` by hand and say it is your reading, not a score.
- Don't rank a role you couldn't read, and don't present a closed or unconfirmed one as live.
- Never invent a fact about the candidate or a role to break a tie.
