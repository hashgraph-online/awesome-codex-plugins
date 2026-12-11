---
name: job-evaluate
description: "Decide whether one posting is worth applying to. Scores it A–F on six weighted dimensions against the candidate's goals, maps every must-have to evidence in their résumé, adds TrueInterview's match score and the company's real interview record when connected, and writes a two-minute report. Use when the candidate pastes a posting or link, asks \"is this worth applying to?\", \"am I a fit?\", or after a scan to go deeper on a shortlist."
---

# Evaluate a posting

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

## Steps

1. **The posting.** A trueinterview.io link → `get_trueinterview_resource`. A job id → `get_job`. An employer link → fetch it (a LinkedIn or Indeed listing: ask for the employer's own link too; it has the full text and the real form). Note if it looks closed or older than 60 days.
2. **Already in play?** Connected: `get_job` says `tracked` and `prepare_application` says `already_tracked`; or `list_applications`. <!--local-->Local: `job-agent track find "<company>"`.<!--/local--> If they applied or skipped it, say so first.
3. **The candidate.** Connected: `get_resume`, `list_context_notes`. <!--local-->Local: `profile/profile.yml`, `profile/cv.md`. Both: `job-agent kb search "<company>"` for their own notes, past loops or a recruiter thread.<!--/local-->
4. **The company.** Connected: `get_company_intel` (process, rounds, topic mix, how loops reported have gone). With a search tool: layoffs, funding, a freeze or reorg in the last six months. Two or three facts.
5. **Must-haves.** Each hard requirement: `met` with the résumé line that shows it, `partial`, or `missing`. Don't stretch. Separate "doesn't have it" from "has it, but the résumé doesn't show it"; read the résumé before saying they lack something.
6. **Deal-breakers.** Check theirs against the posting before anything else. On a hit, name it first.
7. **The fit, your recommendation and the next step** are in the section below<!--local--> for your mode<!--/local-->.

Never close a gap by inventing experience, and never suggest they claim something they didn't do.

## Connected

Answer one question: is this role worth the candidate's evening?

### Getting the score

Call `match_resume_to_job` with exactly one of:

1. `job_id` when it came from `search_jobs` (`job_ids` for up to ten at once: a row each, best match first; a verdict already on the board is reused).
2. `application_id` when it is already tracked.
3. `job_description` for anything else: a posting found elsewhere (read the page yourself, because the server fetches none) or an emailed JD. Pass the whole text, never a summary.

It spends the monthly AI allowance. If `get_account` shows little left, say so before scoring. Ask before scoring more than three in a row. For a longer list, use the `match` already on the board's rows (`search_jobs` with `for_me: true`), which is free, and score only the finalists.

If a stored verdict is enough (`get_job` returned `match`), use it and don't pay again, unless they changed their résumé since.

### Reading the result

Keep it to this shape:

> **84%, strong fit.** Skills and seniority line up. Gaps: no production Kubernetes, and they ask for 7+ years against your 5.
> **Fix before applying:** move the Spark migration bullet up and state its scale. Add the Terraform work, which is on your résumé but buried.
> **My take:** apply. Mention the migration in your first line.

- `percent` and `band` are the verdict. Give them as returned: use the percentage, not a second scale of your own.
- `dimensions` explain it. Mention the weakest one.
- `missing_skills[]` is what to address, with a `practice_url` where the site tests that skill. Separate "doesn't have it" from "has it, the résumé doesn't show it". Check `get_resume` before saying they lack something.
- `suggestions[]` are advice. Turn them into specific edits to their real bullets.
- When `missing_skills` is null, the skills could not be compared. Say that, and never read it as "nothing is missing".

### Giving a recommendation

Say what you would do and why, then leave it to them.

- **Strong band:** apply. Name the one edit that matters most.
- **Middle band:** worth it if they care about the company, or if the gaps are résumé gaps rather than real ones.
- **Weak band:** recommend skipping, and say what would change your mind. If `eligibility[]` on `get_job` rules them out (a clearance, no sponsorship), say that first.

If they want to apply anyway, that's their call. Don't argue twice.

### Next step

- **Apply:** hand off to `job-apply`.
- **Want a full tailored CV:** call `tailor_resume` for this job (it uses the monthly writing allowance) and show its `changes`. You can also coach bullet edits.
- **Not now:** offer `track_application` with `status: "saved"`.
- **Pass:** nothing to write. Only when they say they rule it out: `skip_job` with `why`.

### Don't

- Don't compute your own percentage. If `ai_allowance_exhausted`, compare `requirements` from `get_job` with `get_resume` by hand and say it is your reading, not a score.
- Don't invent experience to close a gap. Never suggest claiming something they didn't do.

## Local

`docs/scoring.md` (in the job-agent folder) defines the dimensions, weights and grade bands. Read it once per session.

1. **Score.** Rate the six dimensions (their points are in the report template), one line of reason each, and add them up: A 85–100 (apply now), B 70–84 (apply), C 55–69 (maybe: only if it is quick or something specific makes it worth it), D 40–54 (skip, unless they have a reason the profile doesn't show), F below 40 (skip). Any deal-breaker hit caps at D.
2. **Report.** Write the report to `reports/<company>-<role>-<yyyymmdd>.md` (template below).
3. **Record it.** `job-agent track add --company … --role … --url … --status evaluated --grade <G> --report <path>`.
4. **Answer in five lines or fewer**: grade and verdict, the two strongest reasons, the biggest gap, the next step (tailor and apply / skip / talk to someone there first via `job-outreach`). Name the one edit to their real bullets that matters most. On a skip, say what would change your mind. If they want to apply anyway, that's their call: don't argue twice.

Several at once: quick pass on title, level, location and deal-breakers first, then full reports only on the ones they pick.

Report template:

<!--local-->
```markdown
# <Company> — <Role>
<url> · evaluated <yyyy-mm-dd> · **Grade <G> (<score>/100) — <Apply now | Apply | Maybe | Skip>**

## Verdict
Two or three sentences.

## Scores
| Dimension | Score | Why
| --- | --- | ---
| Role & level fit | x/25 | …
| Skills match | x/25 | …
| Odds | x/15 | …
| Company & team | x/15 | …
| Comp & logistics | x/10 | …
| Goals | x/10 | …

## Must-haves
| Requirement | Status | Evidence
| --- | --- | ---

## Their interview
Process and rounds as reported (source), the topics that come up most. "No data" if none.

## Gaps and how to handle them
…
## Angle for the CV
…
## Red flags
…
## Questions to ask them
…
```
<!--/local-->
