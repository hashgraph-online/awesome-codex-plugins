---
name: job-run
description: "Run the candidate's job search end to end, the way they set it up: find new roles, pick the ones that fit, put picks on their to-apply list or apply to them on the company site with the right résumé, log every application and every role it couldn't do, stop at their daily cap, and send a short summary. Follows their mode (finds and applies / picks for approval / only the roles they add), who sends (their agent or them), minimum match score and applications per day, read fresh from their TrueInterview account each run (or profile.yml locally). Use for \"run my job search\", a scheduled daily run, \"work my list\", or \"apply to the roles on my list\"."
---

# Run the job search

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

One run, start to finish. Scheduled runs and "run it now" follow the same steps.

## 1. Read the settings, fresh, every run

The candidate can change them any time, so never go by an older message, including the one that set up this schedule.

- **Connected:** `get_shortlist`. Its `settings` hold `agent_mode`, `apply_by`, `min_match_score`, `max_applications_per_day` and `applications_today`; `items` is the to-apply list with each row's `approved` state, plus the roles that need the candidate; `passed_over` counts the ones set aside as not a fit or closed. Also `get_account` once per session.
- **Connected, but `get_shortlist` isn't in your tool list** (an older server): use the defaults below and keep the list in `data/apply-list.tsv` (`job-agent list`).
- **Local:** the `agent:` block in `profile/profile.yml` (`mode`, `apply_by`, `min_match_score`, `max_applications_per_day`), and `job-agent list` for the to-apply list.

| Setting | Values | Default when unset |
| --- | --- | --- |
| `agent_mode` | `auto` (find and apply), `shortlist` (find, add picks, apply only to approved ones), `list_only` (no search; only roles the candidate added) | `shortlist` |
| `apply_by` | `agent` (you submit), `me` (you prepare everything; they submit) | `me` (the server answers `agent` in `auto` when none was saved) |
| `min_match_score` | 0–100, or none | none |
| `max_applications_per_day` | a number, or none | none |

Go by `settings.apply_by` as it comes back: the server has already worked out who sends, so don't assume `me` because the mode is `auto`, or `agent` because it isn't. The "default when unset" column is for a value the settings don't carry at all. For a fully automatic run the site sets 30 applications a day and a minimum match score of 60 unless the candidate changed them, so those are the numbers they will usually see; what `settings` returns is what you follow.

If you don't know whether the candidate will need visa sponsorship and their search reaches outside mainland China, ask once and save the answer (connected: `update_application_answers` with `requires_sponsorship`; local: `profile.yml`).

On a **scheduled** run in `list_only`, do nothing else: tell the candidate this mode doesn't need the schedule and they can delete it (or switch modes), then stop.

**The daily schedule** (`auto` and `shortlist`). If your app can schedule tasks and no daily task exists for this yet, create one that runs this procedure once a day, and tell the candidate the time and how to change or delete it. One task is enough: check before you add another. On a scheduled run nobody may be there, so never wait for an answer: record what needs the candidate as could-not-apply (step 7) and go on to the next role.

## 2. Résumés

Connected: `get_resume`; its `resumes` lists every résumé the candidate keeps on TrueInterview, each with the role it is for (`track`) and whether they set that themselves (`track_set`). `prepare_application` picks for you: with no `resume` given it uses the copy tailored for that job, else the résumé the candidate marked for that kind of role, else their saved one, and says which in `resume_used` (`picked_for` names the role it matched). When `resume_used` has no `picked_for` and the list holds more than one (an older server does not pick), choose it yourself, by the posting's language and the kind of role, and pass it as `resume`. Otherwise pass `resume` only to use a different one, and say so in the summary. They mark and add résumés on https://trueinterview.io/agent/start. Local: `profile/cv.md`, plus any files in `profile/resumes/`, each with a `kind:` line at the top (for example `kind: data engineering` or `kind: 中文`). With more than one, pick per role: the posting's language, the kind of role, what it stresses. Use that one résumé for the role from here on: fit, answers and the file you attach.

## 3. Find roles (`auto` and `shortlist` only)

- Connected: `search_jobs` with `for_me: true` (on a scheduled run, pass `last_run_at` from `get_shortlist` as `new_since`; leave it out when it is empty), and `job-agent scan` for companies in `portals.yml`.
- Local: `job-agent scan`.
- Leave out what is already tracked, already on the list, or was marked could-not-apply in the last 7 days (connected, the server already leaves those out of the `for_me` board).

## 4. Decide fit

Read each posting against the chosen résumé and the candidate's targets and deal-breakers.
- `min_match_score` set: only roles whose match (`match_resume_to_job`, with `job_ids` for several at once, or `docs/scoring.md` locally) reaches it.
- Not set: judge it yourself; use a match check only when unsure.
- Every role you look at and pass on: mark it could-not-apply (step 7) with kind `not_a_fit` and the reason, so the next runs leave it out for 7 days. (`skip_job` is the candidate's own "not interested" on the board; don't use it for this.)

## 5. Act by mode

- **`shortlist`:** add each pick with a one-line note in the candidate's language (what fits, any risk): `update_shortlist` with `action: "add"` (connected) or `job-agent list add --by agent --note "…"`. The server refuses past 40 picks waiting or past the daily cap; stop adding when it does. Then apply only to rows that are `approved`.
- **`list_only`:** only the list's rows (all of them were added or approved by the candidate). Don't search.
- **`auto`:** apply to every role that passed step 4. Work the to-apply list only when the candidate asks you to.

## 6. Apply, one role at a time

Follow `job-apply` for each role, with the résumé from step 2.
- `apply_by: agent`: fill the form and press Submit yourself once every required field has an honest answer. Required fields only; an optional question nobody told you the answer to can stay empty. For a required question with no answer on file, pick the neutral option the form offers (for example "Prefer not to say" or "N/A") rather than drop the role; never state a fact about the candidate that isn't on record.
- `apply_by: me`: get the role ready (résumé file, every answer, the link) and hand it over; don't submit.
- The résumé file: download it to a local file and upload that in the form (connected, `prepare_application`'s `resume_file` link expires within minutes; ask for it again when it has). If your browser can't upload a file, don't submit without it: hand the role over with kind `other` and the note "needs the résumé uploaded".
- A sign-in, account creation, email code, CAPTCHA, or your own app asking for permission to go on: you don't do these. Ask the candidate to take over, then carry on; if they don't answer, or this is a scheduled run with nobody there, mark the role as could-not-apply with kind `sign_in` and move on.
- After each submission: `report_application` with `submitted: true` (connected; its answer says when the daily cap is reached), or `job-agent track add … --status applied` and `job-agent list done <id>` locally. Stop applying when `max_applications_per_day` is reached.

## 7. Roles you couldn't apply to

Mark them, with a kind and a short reason: `update_shortlist` with `action: "could_not_apply"` and a note that starts with the kind (connected; a role not on the list is put on it), or locally `job-agent list add --company C --role R --url U --by agent` first when the role is not on the list yet, then `job-agent list skip <id> --kind <kind> --note "…"`. Kinds: `sign_in`, `not_a_fit`, `required_question`, `closed`, `other`.

In the summary, name each site that needs the candidate once, not every role. When they say they signed in (or allowed it), put those roles back and work them again: `update_shortlist` with `action: "put_back"` and `kind: "sign_in"` (connected).

## 8. Summary

End every run with a short message in the candidate's language: applied (role, company), prepared for them to send, picks waiting for approval, could not apply and why, how many applications are left today, and anything they should look at (a tailored résumé, an answer you chose for them, a résumé other than the one the server picked). Under ten lines.

**The daily record.** When `get_shortlist` returns `history`, it holds the last days' counts: applied, could not apply by kind, passed over, picks added. The counts come from the list as it is now, so when `history_complete` is false older days may be low: say so. Open the summary with the day before from it ("yesterday: 4 applied, 1 needs your sign-in"), and answer from it when the candidate asks how the runs went. It is null when it could not be read, and an older server has none: say you have no record of earlier runs, never that nothing happened.

**Where to prepare.** An application is the start of an interview loop. For each company you applied to on this run, once per company: connected, `get_company_intel` with the company, and put its `company.hub_url` beside that application as where to practise the questions candidates reported there. Leave it out for a company it holds nothing on, and never describe the questions yourself. Local: one line offering `job-prep` for the roles they care most about. These links don't count toward the ten lines.
