---
name: job-track
description: "Keep the application tracker current and the search honest. Connected, updates the TrueInterview tracker (statuses, interview rounds and dates, notes) so it shows up on the candidate's board and drives their prep plan; local, keeps data/applications.tsv through job-agent track. Surfaces follow-ups that are due, drafts them, and gives a weekly readout from real numbers. Use for \"I heard back from…\", \"I have an interview with…\", \"rejected by…\", \"where do I stand?\", \"what should I follow up on?\"."
---

# Track applications

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

Change a row only on the candidate's word. If an email or message suggests a change ("looks like a rejection"), ask before moving it.

## Connected

- **Find the row**: `list_applications` (filter by `status`; paged, newest first, with counts per status). For "where do I stand?", lead with `counts_by_status` and any row with a `next_interview_date`.
- **Name the job** by the best you have: `job_id`, then `job_url`, then `company` + `role`. Use the exact company and title the candidate or the posting gave; don't tidy them, and don't merge two postings at one company into one row.
- **New row**: `track_application` with `company` + `role` (or `job_id`), `status` (`saved`, `prepared`, `applied`, `referral_sent`, `oa`, `interview`, `offer`, `rejected`), `channel` (e.g. "referral"), `applied_at`, `note`. Safe to repeat; never moves backwards on its own.
- **Change a row**: `track_application` with the row's `application_id`: `status` (any direction, on their word), `interview_round` (1–5), `next_interview_date`, `note` (who, what was said, range, next step).
- **`unchanged`** in the answer: say why ("It's already at Interview R2, so I left it") and offer the move by `application_id` if they really want it.
- **Applied** means the candidate says it was submitted. A filled form or an open tab is not an application. `applied_at` is the day it went in, which may not be today.
- **Dates** are `YYYY-MM-DD`, from today's real date. If "next Thursday" is ambiguous, ask; never guess a year.
- **Notes** hold up to 1000 characters. Keep out other people's private details and anything sensitive: no passwords, no ID numbers, no full email bodies.
- **Ghosted**: add a `note`, and ask whether they want it marked `rejected`.
- **Added by mistake**: `delete_application` with its `application_id`, on their word. The row goes with its history and the documents filed under it, so say that first.
- **After any write**, say what happened and give the row's `url`.
- **`prep`** comes with every row and every update: what TrueInterview holds on that employer. `prep.held` true → one line with the row ("Stripe: 47 reported questions, 31 interview notes") and `prep.hub_url`; use the counts as given and leave out a null `interview_notes`. `prep.held` false → nothing is held; say so if they ask, and don't fill the gap from memory. `prep` null → the counts couldn't be read; say nothing about them.
- An `oa` or `interview` → offer `job-prep` right away; the update's answer points at prep for that employer (`get_prep_plan` with the `company` in `prep.next_tool`; null means too little on that employer to plan from). An `offer` → offer to compare with their target comp and others in play; when `reviews.count` is above zero, give `reviews.url` ("12 reviews of working there") without describing reviews you haven't read.
- After an interview (an assessment done, a later round, an offer) the answer has `share_interview_notes_url`: offer it once, since what they were asked helps the next candidate. They write it on the site; you post nothing.
- A rejection → set it, note the stage, and say nothing more unless they want to talk about it.

## Local

```bash
job-agent track list [--status applied] [--company stripe]
job-agent track find "<text>"
job-agent track add --company "Stripe" --role "Backend Engineer" --url "<u>" --status applied --grade B
job-agent track set <id> --status interview --next "onsite prep" --next-date 2026-12-03
job-agent track note <id> "Recruiter: 190–230 base, Payments Infra"
job-agent track due
job-agent track stats
```

Statuses: `evaluated`, `applied`, `screen`, `interview`, `offer`, `rejected`, `withdrawn`, `skipped`, `ghosted`.

## The to-apply list

Roles waiting to be applied to, and the ones the agent couldn't do. Read it with `get_shortlist`<!--local--> when connected; locally, with `job-agent list` (`--all` shows done and skipped rows)<!--/local-->. Its `items` are the roles to work (each with `approved`) and the ones that need the candidate (a could-not-apply note of kind `sign_in`, `required_question` or `other`). Roles the agent passed over as `not_a_fit` or `closed` are not in `items`: `passed_over` counts them (`not_a_fit`, `closed`). An older server has no `passed_over` and lists those rows in `items` too.

- **Approving picks** is the candidate's: they approve on TrueInterview<!--local--> (connected) or say so and you run `job-agent list approve <id>` / `--all`<!--/local-->.
- **Couldn't apply, and needs them** (kinds `sign_in`, `required_question`, `other`): when they ask "what's stuck?", list the ones in `items` with the reason. A `sign_in` row goes back once they've signed in to that site:<!--local--> `job-agent list back <id>` locally, or<!--/local--> put it back with `update_shortlist` (`action: "put_back"`, `kind: "sign_in"`).
- **Passed over** (kinds `not_a_fit`, `closed`): give the `passed_over` counts in one line ("12 passed over as not a fit, 3 closed"), not the roles. One they want after all is put back on TrueInterview, on their list page; all of one kind go back with `update_shortlist` (`action: "put_back"`, `kind`).
- **Applied from the list**: log it in the tracker too (`report_application`<!--local--> / `job-agent track add … --status applied`<!--/local-->)<!--local-->, then `job-agent list done <id>` locally<!--/local-->; the server takes it off the list on its own.

## Both

- **Replies in their inbox**: when they have a mail tool connected (a Gmail or Outlook MCP) and ask you to check for replies, follow `references/inbox.md`: read only, classify, propose, and change the tracker after they confirm.
- **Recruiter emails**: if they paste one, offer to note what it states<!--local--> and file it in `knowledge/`<!--/local--> (it often states the level, range and loop, which prep will use).
- **Follow-ups**: every active application gets a next step. After applying, check in after 7–10 days; after an interview, a thank-you the same day and a follow-up two business days past the stated timeline. Draft each message for them to send; you never send it.
- **Weekly readout** (six lines at most): applications this week and active pipeline; reply rate and where things stall; one pattern worth acting on if the numbers show one (grade or channel vs. outcome; referrals usually win); next week's plan in one line. Add `get_my_progress` for practice against the companies in play<!--local--> when connected<!--/local-->. Under ~15 applications, say the sample is too small to read much into.
