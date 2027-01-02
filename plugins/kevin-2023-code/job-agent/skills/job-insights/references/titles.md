# Titles worth adding, and words worth dropping

One job ships under many names: solutions architect, forward deployed engineer, customer engineer. A search written from the titles the candidate knows is narrower than their résumé justifies. This works from day one, with no application history.

Needs the résumé, their targets and their deal-breakers. Without a résumé, or with deal-breakers you couldn't read, stop and say what is missing: a list made without them can suggest exactly what they ruled out.

## Each suggestion

| Part | What it says |
| --- | --- |
| **Title** | As employers really post it, never an invented mix |
| **Kind** | Lateral, stretch or pivot |
| **Evidence** | One or two résumé lines, quoted. No quote, no suggestion |
| **Gap** | What a hiring manager would question. "None" only for a lateral that earns it |
| **In the market** | How common it is, where it tends to be posted, whether it skews senior, how noisy it is. From a search you ran, or marked as your reading |

Five to ten, laterals first, fewer if fewer are good. When at least 5 applications have moved past evaluation, say which suggestions their own history supports.

## Before showing them

1. **Already covered**: drop a title that a current search word already finds. Upper and lower case, accents and spacing don't matter; a short word such as "VP" counts only as a whole word.
2. **Ruled out**: drop titles their deal-breakers exclude ("no people management" excludes engineering manager, "no on-site" excludes field roles) and titles they already told the search to leave out.
3. **Unsupported**: evidence that isn't on the résumé is a question for them, not a reason to stretch a quote.

## From a title to a search word

- The shortest phrase that still names the family: "forward deployed" finds the engineer, the architect and the lead.
- Warn about a broad word once ("architect" also finds data, enterprise and security architects), then do as they say.
- Skip a word that adds nothing to what is there.

## Taking a word out

A list that only grows keeps whatever it started with. So look at the current words too, and propose removals under one rule: **the résumé shows no work that would make them a plausible candidate for a posting with this word.**

- That is about the capability, never about whether the word itself is on the résumé. "Compiler" and "deep learning" can be right for someone whose résumé speaks of "graph-level optimization of model inference". Testing for the word alone would delete most of a good list.
- "Looks unrelated" and "seems broad" are not reasons. If you can't say what is missing, keep it.
- One at a time, each with its reason. In doubt, keep it: a wrong word costs some noise, a wrongly removed one costs a job they never see.
- Never remove a word they added or confirmed, an exclusion, or the last word left. If none is supported, say so and stop.
<!--local-->
- `title_include` in `portals.yml` still exactly as the example ships it (software engineer, machine learning, ml engineer, backend, infrastructure): probably nobody chose it. Say that as a guess they can correct, and propose the full list from their résumé with the unsupported example words out. If they claim even one of them as theirs, treat the whole list as chosen.
- The file doesn't record who added a word, so never argue that one must be the example's.
<!--/local-->

## Saving

1. Show additions and removals in one view under two headings, so they see what narrows next to what widens.
2. Wait for a clear yes. "Show me the change" isn't one, and neither is silence. A yes to the additions is not a yes to the removals.
3. Save the roles they accepted with `update_job_search`.
<!--local-->
4. In `portals.yml`, change `filters.title_include` and nothing else: the companies and the other filters stay as they are. `targets.roles` in `profile/profile.yml` is a separate change with its own yes, because it also moves every later evaluation.
5. No `title_include` at all, or an empty one, matches every posting: offer a list drawn from the résumé first, and the example's list only to someone who would rather start from a shape.
<!--/local-->

Then: look for roles with the wider search (`job-scan`), and for a stretch title they liked, map what is missing for it (`references/skill-gaps.md`).
