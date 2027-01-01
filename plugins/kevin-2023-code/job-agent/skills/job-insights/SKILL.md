---
name: job-insights
description: "Read the candidate's application history for what it actually says: where they get through and where they stall (by kind of role, level, company type, source and application system, grade, location), whether their grades or match scores predict replies and interviews, the skills that keep coming up missing across the roles they looked at (with where to practise each), adjacent job titles worth searching, and the gap between the pay they want, the pay advertised and the pay offered. Advisory: it suggests, the candidate decides, and a small sample is called small. Use for \"why am I not hearing back?\", \"what's working?\", \"what should I learn next?\", \"what else should I search for?\", \"is my salary target realistic?\", \"are my scores any good?\"."
---

# What the history says

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

Lead with the one finding worth acting on, and the action it suggests. Everything here is a fact about the candidate's own record, not a verdict on them or on an employer. Nothing changes (their search, their résumé, the scoring, their settings) unless they say so.

## Honest numbers

- **Read, never estimate.** Every number comes from a record; where there is none, say "no data".
- **What counts.** Sent: every application that went in. Moved forward: reached an assessment, an interview or an offer. A no: rejected by the employer. Waiting: no answer yet; it counts as sent, never as a yes or a no. Silent past the follow-ups: sent, never answered. Withdrawn by them, or closed before an answer: sent, but neither a yes nor a no. Saved, evaluated or skipped: not in the numbers.
- **Small samples.** Fewer than 5 sent: say how many there are and stop. Fewer than 15: counts, not rates, and say it's too few to read much into. A group needs at least 5 answered before you call a pattern from it; "2 of 3" stays "too few to tell". Comparing two groups ("referrals move forward twice as often") needs about 20 sent overall. A group that is all waiting is silence, not rejection: never call it weak on that.
- **Yield, not cause.** "1 of 12 sent through Workday moved forward, 4 of 6 referrals did" is a fact. "Workday's filter rejects you" is not: one tracker can't tell an application system apart from the kind of company that uses it.
- **No market comparisons** unless you have a current figure with its source; then give its year and call it directional.

## Read the history

- `list_applications`, every page, with `counts_by_status`: each row's `status`, `applied_at`, `channel`, `interview_round` and `note` (the stage a rejection came at, a withdrawal, a figure a recruiter gave). For rows with a `job_id`, `get_job` (`job_ids`, up to 10 at once) gives the location, level, stated pay and the stored `match`. Then `get_resume` for the skills already on it, `list_context_notes` for their targets and pay, and `get_my_progress` for practice.
<!--local-->
- Locally: `job-agent track stats` (`--json` for the raw numbers), `data/applications.tsv` (status, grade, link, notes), the evaluation reports in `reports/` (the six dimensions, the requirements table, pay, location), `profile/profile.yml` and `profile/cv.md`.
<!--/local-->
- A role with no grade or stored match stays ungraded: say how many. Scoring old roles to fill the gap is new work (`match_resume_to_job`): offer it, and do it when they want it.
- Old "applied" rows with no movement may be missing an update. List them and ask before reading them as silence.
- A read that fails is not "no history": say what you couldn't read.

## 1. Where it works and where it stalls

Group what was sent, one way at a time:

- the kind of role (group the titles into families yourself, and say how) and the level;
- the company type (stage or size, from the evaluation or `get_company_intel`);
- the source (`channel`: referral, company site, recruiter, job board) and the application system (from the posting's link: Greenhouse, Lever, Ashby, Workday…);
- the grade or match band; the location and work model.

For each group: sent, answered, moved forward, waiting. Quote the share of those answered first; with none answered it is "no data yet", never 0%. Lead with the biggest contrast that clears the sample bar, and one action for it: "4 of 6 referrals moved forward against 2 of 25 cold applications: put an hour a week into referrals (`job-outreach`)."

Then what blocked them: hard stops and unmet must-haves that recur across the rejected and skipped roles ("on-site only" in 5 of 9) point at a search filter or a deal-breaker to add, which is theirs to decide.

If they keep notes on their interviews<!--local--> (in `knowledge/`)<!--/local-->: where their best, most specific answers cluster, set against the kind of roles they apply to, is a targeting signal that is stronger than win or loss. Give the pattern, never an interviewer's name.

How each status counts, how many rows each claim needs, agencies and application systems, company histories, typical market rates to set their funnel beside, reading interview notes, and the report to write: `references/patterns.md`.

## 2. Do the grades predict anything?

Once about 20 applications have outcomes. One table by grade (A–F) or match band (80 and up, 60–79, under 60): sent, answered, moved forward, offers. Applications still waiting are counted beside it, not in the rates, and a band with under 5 answered gets counts only.

Then one line, comparing the highest and lowest bands with 5 or more outcomes: **separating** (the higher one reaches interviews at least 10 points more often), **inverted** (at least 10 points less often), **flat** (in between), or **too early** (fewer than two such bands). Which roles count, the table and what the verdict allows: `references/calibration.md`.

- Flat or inverted: say which dimension to reweigh, from what the misjudged rows share ("the rejected top scorers were all weak on eligibility and the experience bar: weigh those more").<!--local--> Locally the weights are in `docs/scoring.md`; the candidate edits it if they agree.<!--/local-->
- TrueInterview's percentage isn't reweighed: what the evidence can move is their own bar (the minimum match score, `min_match_score` in `get_shortlist`'s settings, which they change on TrueInterview's agent page, `/agent/start`<!--local-->; locally `targets.min_grade` and `agent.min_match_score` in `profile/profile.yml`<!--/local-->) and where they aim.
- Inverted: offer to go through the high-graded rejections together. That is a conversation, not a re-score.
- Never change a grade, a weight or a setting yourself.

## 3. Skills that keep coming up

- **Where they come from**: the `missing_skills` in the match verdicts already stored, each with a `practice_url` where the site tests it<!--local-->, and locally the requirements tables in `reports/` (Importance and Match)<!--/local-->. Where a verdict holds none, compare the role's requirements (`get_job`) with the résumé yourself, and label it your reading.
- **Order the skills by the roles that lack them**: for each role that names a skill as missing or partial, counted once, add 100 minus the role's score, since a poor fit says more about gaps than a good one. Then by how often the posting called it critical or high. Give the numbers: "Kubernetes: missing in 6 of 14 roles, critical in 4."
- **A skill on their résumé is never a gap.** When a role marked it partial anyway, the résumé undersells it: list those apart as "on your résumé, but thin", with the fix in `job-tailor`.
- **Tiers**: critical when at least half of the low-fit roles (under grade B) name it, and at least three; high at 30% and two; medium at two. Then what blocked the last 20 roles they passed on, with "learn it" or "show it" for each.
- What a requirements table can't name (domain knowledge, scope of leadership, a credential) is your reading: say so, never present it as a count.
- **Where to practise each one**: its `practice_url`, `search_questions` with the skill as `query`, or the top of `get_prep_plan`. From the web, only a resource from a search result you opened, never a link from memory; free ones first, and say when nothing free turned up; give its length only when the resource states one.
- The counting rules, the learning plan (resources searched and opened now, free first, a study direction from what they already do) and the report: `references/skill-gaps.md`.
- Keep the map<!--local--> (in `reports/insights-<yyyymmdd>.md`)<!--/local--> and next time say what closed, what's new and what's still open.
- When they add a skill to their résumé (on their word, with `update_resume`<!--local-->, or in `profile/cv.md`<!--/local-->), roles graded before may grade differently: list the evaluated ones they haven't applied to and offer to re-evaluate the ones they pick (`job-evaluate`).

## 4. Titles they aren't searching for

From the résumé alone, 5 to 10 titles, the best evidence first:

- **Lateral**: the same work under another name. The biggest win.
- **Stretch**: a level up, or more scope than their strongest evidence.
- **Pivot**: an adjacent function their record reaches.

Each one: the title as employers post it and how common or noisy it is; which of the three; the résumé line that backs it, quoted (no quote, no suggestion); what a hiring manager would question ("none" only when a lateral earns it); and a search to try (`search_jobs` with the title as `query`<!--local-->, or the web and the scan filters locally<!--/local-->).

Leave out titles their search already covers (the roles in their saved search, `profile.search` in `get_account`<!--local-->; locally `targets.roles` and the scan filters in `portals.yml`<!--/local-->), titles their deal-breakers rule out, and anything the résumé can't back. Fewer good ones beat a padded list.

On their word only:

- `update_job_search` with the roles they accept.
<!--local-->
- Locally, show the exact change to `targets.roles` in `profile/profile.yml` and to `filters.title_include` in `portals.yml`, then write it. The scan filter matches words inside a title, so a broad word floods it: "solutions architect", not "architect", which also catches data, security and enterprise architects. If they want the broad word anyway, warn once and do it.
<!--/local-->
- Taking a search term out: only when the résumé can't support the kind of role it reaches (not because the word itself isn't on the résumé), one at a time with the reason, shown beside the additions, and never the last one.

How to dedupe against the current search, turn a title into a search word, and tell a chosen list from an untouched example: `references/titles.md`.

## 5. Pay: wanted, advertised, offered

- **Wanted**: their target (what they told you, `list_context_notes`, the salary range of their saved search (`profile.search` in `get_account`) or the one in their saved answers (`get_application_checklist`)<!--local-->; `compensation` in `profile/profile.yml` locally<!--/local-->). **Advertised**: what the posting states (`get_job`'s `pay` when the employer stated it<!--local-->, or the pay line of the evaluation report<!--/local-->). **Offered**: what a recruiter said or an offer letter states, from the notes and their word.
- **Trust them in that order**: a written offer or contract, then a recruiter's figure, then the posting; a salary site's estimate last, and say it is unverified. Within one kind, the latest wins; for an offer, the contract, then the offer letter, then what a recruiter said.
- **What they already said**: a figure they gave in one round (who, when, how much) is worth showing before the next, so they don't contradict themselves by accident.
- **Like with like**: base with base, total with total, one currency at a time, no conversions. Never fill in a figure nobody stated.
- Per role, per currency and overall: advertised against wanted, offered against advertised, with how many roles each rests on. Then one line on what it suggests ("your target sits above most advertised ranges at this level: ask for the range on the first call, or aim at better-paying kinds of company"). Never suggest they misstate a figure.

## Finish

- With nobody there, give the findings and what each suggests, and change nothing.
- Five lines or fewer: the sample, the one or two findings that clear the bar, and the action each suggests.
- Save what they agree to, and say in one line what you saved: `update_job_search` for titles, places or a pay range, `save_context_note` (topic `goals`, `preferences` or `constraints`) for a decision in their words ("focus on referrals; skip on-site-only roles")<!--local-->; locally, the matching lines of `profile/profile.yml` and `portals.yml`, after showing the change<!--/local-->.
<!--local-->
- Locally, keep the readout in `reports/insights-<yyyymmdd>.md` for next time.
<!--/local-->
