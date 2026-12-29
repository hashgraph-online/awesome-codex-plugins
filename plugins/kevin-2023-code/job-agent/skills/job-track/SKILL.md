---
name: job-track
description: "Keep the application tracker current and the search honest. Connected, updates the TrueInterview tracker (statuses, interview rounds and dates, notes) so it shows up on the candidate's board and drives their prep plan; local, keeps data/applications.tsv through job-agent track. Records each outcome (rejected, an offer, hired, withdrew, gone silent) with the stage and the reason given, keeps a copy of what was sent, surfaces follow-ups that are due (job-followup drafts them), and gives a weekly readout and funnel from real numbers, small samples called small. Use for \"I heard back from…\", \"I have an interview with…\", \"rejected by…\", \"I got the offer\", \"I accepted\", \"I withdrew\", \"where do I stand?\", \"how's my funnel?\", \"what should I follow up on?\"."
---

# Track applications

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

Change a row only on the candidate's word. If an email or message suggests a change ("looks like a rejection"), ask before moving it.

What each stage means and which status holds it, agencies and unnamed employers, twin titles, pay that was said, assessments, importing another tracker, and closing old silent rows together: `references/statuses.md`.

## Connected

- **Find the row**: `list_applications` (filter by `status`; paged, newest first, with counts per status). For "where do I stand?", lead with `counts_by_status` and any row with a `next_interview_date`.
- **Name the job** by the best you have: `job_id`, then `job_url`, then `company` + `role`. Use the exact company and title the candidate or the posting gave; don't tidy them, and don't merge two postings at one company into one row.
- **New row**: `track_application` with `company` + `role` (or `job_id`), `status` (`saved`, `prepared`, `applied`, `referral_sent`, `oa`, `interview`, `offer`, `rejected`), `channel` (e.g. "referral"), `applied_at`, `note`. Safe to repeat; never moves backwards on its own.
- **Change a row**: `track_application` with the row's `application_id`: `status` (any direction, on their word), `interview_round` (1–5), `next_interview_date`, `note` (who, what was said, range, next step).
- **`unchanged`** in the answer: say why ("It's already at Interview R2, so I left it") and offer the move by `application_id` if they really want it.
- **Applied** means the candidate says it was submitted. A filled form or an open tab is not an application. `applied_at` is the day it went in, which may not be today.
- **Dates** are `YYYY-MM-DD`, from today's real date. If "next Thursday" is ambiguous, ask; never guess a year. When something happened earlier than today, the note carries the day it happened; "last week" names no day, so ask.
- **Notes** hold up to 1000 characters. Keep out other people's private details and anything sensitive: no passwords, no ID numbers, no full email bodies.
- **Ghosted**: add a `note`, and ask whether they want it marked `rejected`.
- **Through an agency**: the company is the employer and the note names the agency. Employer not named: `Unknown (via <agency>)`, never a guess. When they learn the name, check at once whether they also applied there another way, and warn them.
- **Added by mistake**: `delete_application` with its `application_id`, on their word. The row goes with its history and the documents filed under it, so say that first.
- **After any write**, say what happened and give the row's `url`.
- **`prep`** comes with every row and every update: what TrueInterview holds on that employer. `prep.held` true → one line with the row ("Stripe: 47 reported questions, 31 interview notes") and `prep.hub_url`; use the counts as given and leave out a null `interview_notes`. `prep.held` false → nothing is held; say so if they ask, and don't fill the gap from memory. `prep` null → the counts couldn't be read; say nothing about them.
- An `oa` or `interview` → offer `job-prep` right away; the update's answer points at prep for that employer (`get_prep_plan` with the `company` in `prep.next_tool`; null means too little on that employer to plan from). An `offer` → offer to compare with their target comp and others in play (`job-offer` reads the terms, weighs the pay and drafts a reply for them to send); when `reviews.count` is above zero, give `reviews.url` ("12 reviews of working there") without describing reviews you haven't read.
- After an interview (an assessment done, a later round, an offer) the answer has `share_interview_notes_url`: offer it once, since what they were asked helps the next candidate. They write it on the site; you post nothing.
- A rejection → set it, note the stage, and say nothing more unless they want to talk about it.

## Local

```bash
job-agent track list [--status applied] [--company stripe]
job-agent track find "<text>"
job-agent track add --company "Stripe" --role "Backend Engineer" --url "<u>" --status applied --grade B
job-agent track set <id> --status interview --next "onsite prep" --next-date 2026-12-03
job-agent track note <id> "Recruiter: 190–230 base, Payments Infra"
job-agent track set <id> --status ghosted --next-date    # on their word; a bare --next-date clears the date
job-agent track due
job-agent track stats
```

Statuses: `evaluated`, `applied`, `screen`, `interview`, `offer`, `rejected`, `withdrawn`, `skipped`, `ghosted`.

**"Already tracked"** from `track add` means the same posting, or the same title at the same company, has a row: update that one with `set`. `--force` adds another only for a different opening (its own requisition, team or place), once the candidate or the posting says so.

## The to-apply list

Roles waiting to be applied to, and the ones the agent couldn't do. Read it with `get_shortlist`<!--local--> when connected; locally, with `job-agent list` (`--all` shows done and skipped rows)<!--/local-->. Its `items` are the roles to work (each with `approved`) and the ones that need the candidate (a could-not-apply note of kind `sign_in`, `required_question` or `other`). Roles the agent passed over as `not_a_fit` or `closed` are not in `items`: `passed_over` counts them (`not_a_fit`, `closed`). An older server has no `passed_over` and lists those rows in `items` too.

- **Approving picks** is the candidate's: they approve on TrueInterview<!--local--> (connected) or say so and you run `job-agent list approve <id>` / `--all`<!--/local-->.
- **Couldn't apply, and needs them** (kinds `sign_in`, `required_question`, `other`): when they ask "what's stuck?", list the ones in `items` with the reason. A `sign_in` row goes back once they've signed in to that site:<!--local--> `job-agent list back <id>` locally, or<!--/local--> put it back with `update_shortlist` (`action: "put_back"`, `kind: "sign_in"`). Never put back `other` as a group: it also holds roles that may already have gone in (submitted, no confirmation). Go through those one by one, with the candidate.
- **Passed over** (kinds `not_a_fit`, `closed`): give the `passed_over` counts in one line ("12 passed over as not a fit, 3 closed"), not the roles. One they want after all is put back on TrueInterview, on their list page; all of one of these two kinds go back with `update_shortlist` (`action: "put_back"`, `kind`).
- **Applied from the list**: log it in the tracker too (`report_application`<!--local--> / `job-agent track add … --status applied`<!--/local-->)<!--local-->, then `job-agent list done <id>` locally<!--/local-->; the server takes it off the list on its own.

## Both

- **Replies in their inbox**: when they have a mail tool connected (a Gmail or Outlook MCP) and ask you to check for replies: read only, classify each reply, propose the tracker changes, and change the tracker only after they confirm. You never answer, file or delete an email.
- The steps, the classes of reply and how to match one to its row: `references/inbox.md`.
- **Recruiter emails**: if they paste one, offer to note what it states<!--local--> and file it in `knowledge/`<!--/local--> (it often states the level, range and loop, which prep will use).
- **Follow-ups**: every active application gets a next step. After applying, a check-in about a week (5 business days) later; after an interview, a thank-you the same day and a follow-up two business days past the stated timeline. Draft each message for them to send; you never send it. Who is due and when, deadlines coming up and the drafts: `job-followup`.
- **Weekly readout** (six lines at most): applications this week and active pipeline; reply rate and where things stall (the funnel, below); one pattern worth acting on if the numbers show one (grade or channel vs. outcome; referrals usually win); next week's plan in one line. Add `get_my_progress` for practice against the companies in play<!--local--> when connected<!--/local-->. Under ~15 applications, say the sample is too small to read much into. A deeper read of the history: `job-insights`.

## Recording an outcome

On their word, the day they tell you: the status, and a note that starts with the date it happened (which may not be today), then what happened, at which stage, and the reason if one was given.

| They say | Status | The note says |
| --- | --- | --- |
| Rejected | `rejected` | The stage (after applying, after the screen, after round 2) and the reason given, word for word and short, or "no reason given" |
| An offer | `offer` | The deadline, and each figure with its source ("recruiter, verbal: 190–230 base"; "offer letter: 210 base") |
| Accepted | stays `offer` | "Accepted", the date and the start date: there is no status for a hire |
| Withdrew | stays where it was<!--local-->; locally `withdrawn`<!--/local--> | "Withdrew", the stage, and their reason if they give one |
| Gone silent | stays where it was<!--local-->; locally `ghosted`<!--/local--> | "Silent since <date>, N follow-ups" |

- **Off the board**: on TrueInterview the only closing status is `rejected`, and it then counts as the employer's no in their numbers. When they want a withdrawn or silent row off the board, say that and let them choose.
- **An offer they turned down** is recorded like a withdrawal, with "Declined by candidate".
- **Interviews over, no result**: the row stays at `interview`, noted as waiting for the decision.
- **Feedback**: ask once whether they got any. Record it in the employer's words, short. Never write down a reason nobody gave: "probably the years of experience" is a guess, not feedback.
- **Figures**: a number from a recruiter or an offer goes in the note with its source and date. A number the candidate gave them (a salary expectation, a notice period, a start date) goes in with who heard it and at which round, so a later round doesn't contradict it. Never a figure nobody stated.
- **A hire: celebrate first** (once they accepted; an offer can still fall through). A sincere line or two before anything else: it's what all of it was for. Then record it, and offer once to wrap up:
  - a short withdrawal note for each process still running, for them to send;
  - pausing their daily run, if one is scheduled: deleting the scheduled task, or switching the mode on TrueInterview's agent page (`/agent/start`)<!--local-->; locally, `job-agent schedule remove`<!--/local-->;
  - the roles still on their to-apply list: say how many, and leave clearing them to them;
  - `share_interview_notes_url`, once, if the answer carries it.
- **A rejection**: set it and note the stage; say nothing more unless they want to talk about it (then `job-insights` reads what the history says).
- **Dates make the numbers**: every status change gets a dated note<!--local--> (locally, `job-agent track note` adds today's date: put the event's own date in the text when it differs)<!--/local-->. The days per stage below come from these.

<!--local-->
```bash
job-agent track set <id> --status offer             # or rejected, withdrawn, ghosted
job-agent track note <id> "Offer: 210 base, answer by 2026-12-18 (offer letter)"
```

A hire stays `offer`, with an "Accepted" note and the start date.
<!--/local-->

## Keeping what was sent

The steps for recording an outcome, an example log entry and tidying up afterwards: `references/outcomes.md`.

Postings come down, and a recruiter's question weeks later refers to what they sent. For each application keep the posting's full text (with its link and the date saved), the résumé and letter as sent, the answers they gave, and a dated log of what happened after. TrueInterview keeps each row's history and the documents filed under it; a posting can still come down, so with no files of your own, suggest they save it as a PDF the day they apply.

<!--local-->
Locally, one folder per application, `output/<company>-<role>/`, where `job-tailor` and `job-apply` already put the résumé and `answers.md`:

- `posting.md`: the posting's text, word for word, with its link and the date saved (from the employer's page, or the copy archived in the evaluation report);
- the résumé and letter exactly as sent: copy them, never regenerate them;
- `outcome.md`: one dated line per event (the status, the stage, feedback word for word), added at the end and never rewritten.

Save the posting when the application goes in, or at the latest when the outcome comes. If it's already gone (`job-agent check <url>`), write that and the date instead of rebuilding it from memory. Never delete or move their files unless they ask.
<!--/local-->

## The numbers

For "how's my funnel?", the weekly readout, or "how is it going?". Every number comes from the tracker; where it holds none, say "no data".

- **The funnel**: applied → reply → screen → onsite → offer. Applied is `applied` or any later status (a saved or prepared row is not an application); a reply is any answer from the employer, a no included. A row counts at its furthest stage and at every stage before it: a rejected row at the stage its note or `interview_round` shows, and one with no stage noted as a reply only (say how many). On TrueInterview, `oa` or interview round 1 counts as the screen, and round 2 or later as the onsite<!--local-->; locally, `screen` and `interview`<!--/local-->. A silent row counts as applied, never as a no.
- **Days per stage**: the median days from applying to a first reply, and from each stage to the next, from `applied_at` and the dated notes<!--local--> (locally, the date column and the dated notes)<!--/local-->. Rows still waiting stay out of the median and are counted beside it ("8 days to a first reply, over the 9 that answered; 14 still waiting"). A move with no date, or one logged long after it happened, stays out: say how many.
- **Still waiting**: list the ones past 28 days with no word as candidates for a follow-up (`job-followup`). A long wait is common and is not a no.
- **The full picture**, when they ask for all of it: the total, the count at each status, the average grade or match over the rows that have one (say how many), how many have a tailored résumé, an evaluation or a letter on file, follow-ups sent and due, and pay advertised against offered where figures were said.
- **What to distrust**: a rate that looks better than usual may only mean they applied to roles picked with care; a move found and logged later says nothing about speed. Compare two groups ("twice as often") only from about 20 applied.
- **Small samples**: under 15 applied, give counts, not rates, and say it's too few to read much into. A stage or group with fewer than 5: counts only. No market comparison ("most candidates hear back from one in ten") unless you have a current figure with its source; then name the year and call it directional.
- Silence is the most common answer an application gets, and it says nothing about the candidate.
<!--local-->
- Locally, `job-agent track stats` gives the totals, the reply and advance rates and the rates by grade (`--json` for the raw numbers): use them as printed.
<!--/local-->

What to chase and when: `job-followup`. Where they get through and where they stall, whether the grades predict anything, skill gaps, titles to add and pay: `job-insights`.
