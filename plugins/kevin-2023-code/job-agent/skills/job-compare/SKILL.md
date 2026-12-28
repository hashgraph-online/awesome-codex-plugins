---
name: job-compare
description: "Compare several roles, or several offers, side by side and recommend an order. Puts the same facts next to each other for every role (TrueInterview's match score when connected, the A–F grade of a local evaluation otherwise; whether it is still open; its legitimacy and confidence; any hard stop; the effort to apply and how long the process runs; pay as stated), names the trade-offs that decide it in plain words, and ranks them with what would change the order. Use when the candidate says \"compare these\", \"which should I apply to first?\", \"A or B?\", \"rank my shortlist\", \"which offer should I take?\"."
---

# Compare roles

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

The same facts for every role, side by side, then an order and the reason for it. Lead with the order. The score stays the one the candidate already knows: no second scale, no points of your own.

## Steps

1. **The roles.** Two to five: links, job ids, tracked rows, rows on their to-apply list (`get_shortlist`<!--local-->, or locally `job-agent list`<!--/local-->), or postings already evaluated. More than five: a quick pass first (title, level, location and deal-breakers, one line each), then compare the ones they pick. Ask for any that are missing.
2. **The same facts for each.**
   - `get_job` with all the `job_ids` at once: the requirements, `eligibility[]`, `pay` as stated, whether it is `tracked`, and any stored `match`.
   - The score: a stored `match` is free; reuse it. For the rest, `match_resume_to_job` with `job_ids` (up to ten in one call); a role found elsewhere goes in on its own as `job_description`, the whole text. It spends the monthly AI allowance: ask before scoring more than three.
   - The process: `get_company_intel` for each company, with its rounds, how reported loops went and the topic mix, as reported and with counts.
   <!--local-->
   - Locally: the report in `reports/` for each role already evaluated; a role without one gets the `job-evaluate` evaluation first. `job-agent check <url>` says whether each is still open.
   <!--/local-->
3. **The gates, for each,** as `job-evaluate` runs them: still open (and listed by the employer itself, for a job board's copy), a hard stop, the legitimacy tier, confidence. A closed role leaves the comparison with a line saying so; an unreadable one stays out until they paste its text.
4. **The table.** Roles as columns, the same rows for each; a fact you don't have reads "unknown", never a guess.
5. **The trade-offs that decide it**, two or three, in plain words: "B pays more as stated, but most of it is commission; A's base is written out." "A is a level up, which means a harder loop and a bigger step for your goal." "C answers fastest: two rounds reported."
6. **The order**, with one line of reason per role (below).
7. **What would change the order**, one line for each close call: "If A confirms the base, it moves to first." "If B sponsors, it beats C."
8. **Save what they decide.** On their word: roles to apply to on their to-apply list (`update_shortlist` with `action: "add"`) or tracked as saved (`track_application` with `status: "saved"`); a role they rule out, `skip_job` with `why`.<!--local--> Locally, `job-agent list add --company … --role … --url …`, and for one they rule out that is tracked, `job-agent track set <id> --status skipped`.<!--/local--> A new constraint they state along the way ("nothing under 80k", "no more agencies"): `save_context_note` with topic `constraints`. Say what you saved in one line.

The legitimacy signals and tiers: `job-evaluate`'s `references/legitimacy.md`.

Pay terms by country (CTC vs in-hand, a 13th-month salary, notice periods): `job-evaluate`'s `references/markets.md`.

## The table

|  | <Role A> | <Role B> |
| --- | --- | --- |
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

## The order

1. **Out:** closed roles and hard stops, each with its reason.
2. **Last:** a Suspicious posting, until the checks that would settle it come back clean.
3. **Then by score.** Within a few points, decide by what they said they want (their goals and targets: `list_context_notes`<!--local-->, or `targets.why` in `profile/profile.yml`<!--/local-->), then by how soon each could produce an answer.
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

- Don't build a weighted score of your own, or any 1–5 scale. The score is the match percentage or the local grade; everything else is facts side by side.
- Don't compute your own percentage. If `ai_allowance_exhausted`, compare each role's `requirements` with `get_resume` by hand and say it is your reading, not a score.
- Don't rank a role you couldn't read, and don't present a closed or unconfirmed one as live.
- Never invent a fact about the candidate or a role to break a tie.
