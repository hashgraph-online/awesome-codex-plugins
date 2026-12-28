---
name: job-run
description: "Run the candidate's job search end to end, the way they set it up: find new roles, pick the ones that fit, put picks on their to-apply list or apply to them on the company site with the right résumé, log every application and every role it couldn't do, stop at their daily cap, and send a short summary. Follows their mode (finds and applies / picks for approval / only the roles they add), who sends (their agent or them), minimum match score and applications per day, read fresh from their TrueInterview account each run (or profile.yml locally). Use for \"run my job search\", a scheduled daily run, \"work my list\", or \"apply to the roles on my list\"."
---

# Run the job search

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

One run, start to finish. Scheduled runs and "run it now" follow the same steps.

## 1. Read the settings, fresh, every run

The candidate can change them any time, so never go by an older message, including the one that set up this schedule.

- **Connected:** `get_shortlist`. Its `how_to_work` is the run procedure for the candidate's settings, kept current by the server: follow it, and where a step below says something else, it wins. Its `settings` hold `agent_mode`, `apply_by`, `min_match_score`, `max_applications_per_day` and `applications_today`; `items` is the to-apply list with each row's `approved` state, plus the roles that need the candidate; `passed_over` counts the ones set aside as not a fit or closed. Also `get_account` once per session.
- **Connected, but `get_shortlist` isn't in your tool list** (an older server): work as with `apply_by: me` and keep the list in `data/apply-list.tsv` (`job-agent list`).
- **Local:** the `agent:` block in `profile/profile.yml` (`mode`, `apply_by`, `min_match_score`, `max_applications_per_day`), and `job-agent list` for the to-apply list.

| Setting | Values | Until they change it |
| --- | --- | --- |
| `agent_mode` | `auto` (find and apply), `shortlist` (find, add picks, apply only to approved ones), `list_only` (no search; only roles the candidate added) | `auto`<!--local-->; locally `shortlist`<!--/local--> |
| `apply_by` | `agent` (you submit), `me` (you prepare everything; they submit) | `agent`<!--local-->; locally `me`<!--/local--> |
| `min_match_score` | 0–100, or none | 60<!--local-->; locally none<!--/local--> |
| `max_applications_per_day` | a number, or none | 30<!--local-->; locally none<!--/local--> |

Go by `settings` as they come back: the server has already filled in what the candidate never set, and a cap that comes back empty is no cap. `mode_chosen` false means they never chose how you work: say in one line of the summary what is in force (with nothing set, you find roles and submit the applications yourself, at a match of 60 or more, up to 30 a day) and that they change it on https://trueinterview.io/agent/start.

If you don't know whether the candidate will need visa sponsorship and their search reaches outside mainland China, ask once and save the answer (connected: `update_application_answers` with `requires_sponsorship`; local: `profile.yml`).

**Applied before.** The tracker only knows what was logged. While it holds no application, ask once where they applied in the last few months and log each (`track_application` with `applied`<!--local-->, or `job-agent track`<!--/local-->) before applying to anything; with nobody there, go on and ask it in the summary. A role on the list whose `applied_before.same_role` is true went in already: leave it until they say otherwise. Another role at the same company is a new application. Never guess what they applied to.

**Standing instructions.** Read what the candidate asked runs to do or avoid before picking anything: their notes on TrueInterview (`list_context_notes`: goals, target companies, constraints, preferences such as "never Acme", "remote only", "apply to the Stripe role if it reopens")<!--local-->, and locally `deal_breakers`, `blocked_companies` and `culture` in `profile/profile.yml` and the open `- [ ]` lines in `data/inbox.md`<!--/local-->. A company on their do-not-apply list is never picked or applied to. When they ask in a session for something a later run should do, save it (`save_context_note` with the topic it fits<!--local-->, or locally a `- [ ]` line in `data/inbox.md`<!--/local-->), and once a run has done a one-off request, say so in its summary<!--local--> and tick the inbox line (`- [x]`)<!--/local-->.

When they ask only for the roles on their list ("apply to my list"), work only the list on that run, whatever the mode: search for nothing.

On a **scheduled** run in `list_only`, do nothing else: tell the candidate this mode doesn't need the schedule and they can delete it (or switch modes), then stop.

**The daily schedule** (`auto` and `shortlist`). A run that a schedule started creates no schedule. Otherwise, when no daily task exists for this yet, set one up, then tell the candidate the time and how to change or delete it. One is enough: check before you add another.
- Your app schedules tasks itself (Muse, Manus, Grok, Qwen, WorkBuddy and the like): create one that runs this procedure once a day.
<!--local-->
- A command-line agent with a shell (Claude Code, Codex, Gemini CLI, Copilot CLI, OpenCode, Cursor CLI): `job-agent schedule status` shows whether one exists; `job-agent schedule install --agent <claude|codex|gemini|copilot|opencode|cursor> --time 9:00` registers it with the computer's own scheduler (launchd on a Mac, a systemd timer or cron on Linux, Task Scheduler on Windows). Each run starts you without a window, allows only the tools a run needs (TrueInterview, a browser, the workspace's files and the `job-agent` commands), and leaves its log and your summary in `runs/` in the workspace; a run missed while the computer was asleep or off catches up later that day. It runs while the computer is on and the candidate is signed in to it. Ask for the time (default 9:00), say all this in two lines, and run `job-agent schedule run --now` once if they want to see it work.
<!--/local-->
- Otherwise: runs happen when they ask ("run my job search").

On a scheduled run nobody may be there, so never wait for an answer or an approval: record what needs the candidate as could-not-apply (step 7) and go on to the next role. When the same missing answer stops three roles in a row, stop applying and put that question first in the summary: one answer unblocks them all.

## 2. Résumés

Connected: `get_resume`; its `resumes` lists every résumé the candidate keeps on TrueInterview, each with the role it is for (`track`) and whether they set that themselves (`track_set`). `prepare_application` picks for you: with no `resume` given it uses the copy tailored for that job, else the résumé the candidate marked for that kind of role, else their saved one, and says which in `resume_used` (`picked_for` names the role it matched). When `resume_used` has no `picked_for` and the list holds more than one (an older server does not pick), choose it yourself, by the posting's language and the kind of role, and pass it as `resume`. Otherwise pass `resume` only to use a different one, and say so in the summary. They mark and add résumés on https://trueinterview.io/agent/start. Local: `profile/cv.md`, plus any files in `profile/resumes/`, each with a `kind:` line at the top (for example `kind: data engineering` or `kind: 中文`). With more than one, pick per role: the posting's language, the kind of role, what it stresses. Use that one résumé for the role from here on: fit, answers and the file you attach.

## 3. Find roles (`auto` and `shortlist` only)

- Connected: `search_jobs` with `for_me: true` (and `min_match_score` when one is set and the tool takes it; never `new_since`, which hides the roles an earlier run did not get to), and `job-agent scan` for companies in `portals.yml`.
- Local: `job-agent scan`, plus the links waiting in `data/pipeline.md` (scans and links the candidate saved for later).
- Leave out what is already tracked, already on the list, or was marked could-not-apply: for 14 days when `not_a_fit` or `closed`, 7 when `required_question`, and until it is put back when `sign_in` or `other`, since a form sent with no confirmation is one of those and must not go in twice (connected, the server already leaves all of these out of the `for_me` board).
- Take every role a search returns to an outcome (applied, on the list, or could-not-apply), then search again from the first page, until it returns none you have not already worked on this run, or you reach the daily cap.

## 4. Decide fit

Read each posting against the chosen résumé and the candidate's targets and deal-breakers.
- **Open and real first**, before a match check or an application. Closed (`get_job` answers, or refuses `not_found`, with `hiring: stopped`<!--local-->, `job-agent check <url>` answers `closed`<!--/local-->, or the posting's own page says it no longer takes applications): could-not-apply with kind `closed`. `maybe_stopped` or no answer is not closed: look at the page. A listing on a job board or aggregator that you can't find on the employer's own careers site or application system is probably filled or never real: kind `closed`, note "not on the employer's site". A red flag that the posting isn't genuine (a fee asked of the candidate, a recruiter moving the conversation to a chat app or sending code to run, an employer you can't identify, a description that contradicts itself) is never applied to on a run: kind `other`, note "posting looks suspicious: <the signal>", and the candidate decides<!--local--> (`job-evaluate` has the full legitimacy check)<!--/local-->. An old posting is not suspicious by itself: `get_job`'s `legitimacy` tier reads age alone, so a `suspicious` tier means confirm the role on the employer's own site before applying, not a red flag about the employer.
- `min_match_score` set: the match is the test. Only roles whose match (`match_resume_to_job`, with `job_ids` for several at once, or `docs/scoring.md` locally) reaches it, and every one that does, unless something rules the candidate out: a closed posting, their present employer (unless they approved the role), or a licence, clearance or right to work it requires and they do not have (a posting that says nothing about sponsorship rules out nobody). A skill or a year of experience the résumé lacks is already in the match.
- Not set: judge it yourself, and take a role when the résumé covers most of what it requires; use a match check only when unsure. Pass over their present employer, unless they approved the role.
- Every role you look at and pass on: mark it could-not-apply (step 7) with kind `not_a_fit` and the reason, so the next runs leave it out for 14 days. A role from a wider search that is clearly another field was never a candidate: don't record it. (`skip_job` is the candidate's own "not interested" on the board; don't use it for this.)

## 5. Act by mode

- **`shortlist`:** add each pick with a one-line note in the candidate's language (what fits, any risk): `update_shortlist` with `action: "add"` (connected) or `job-agent list add --by agent --note "…"`.<!--local--> "Not added" means it is on the list already, or was applied to or set aside, or may have been: leave it, and never use `--force` on a run.<!--/local--> The server refuses past 40 picks waiting or past the daily cap; stop adding when it does. Then apply only to rows that are `approved`.
- **`list_only`:** only the list's rows (all of them were added or approved by the candidate). Don't search.
- **`auto`:** start with the to-apply list: a row with `approved` true that isn't marked could-not-apply is the candidate's own yes. Then apply to every role that passed step 4.

## 6. Apply, one role at a time

Follow `job-apply` for each role, with the résumé from step 2. Take each one to its outcome before the next: never prepare several ahead, and never end a run with a prepared role that has none.
- `apply_by: agent`: fill the form and press Submit yourself once every required field has an honest answer. Required fields only; an optional question nobody told you the answer to can stay empty. For a required question with no answer on file, pick the neutral option the form offers (for example "Prefer not to say" or "N/A") rather than drop the role; never state a fact about the candidate that isn't on record.
- `apply_by: me`: get the role ready (résumé file, every answer, the link) and hand it over; don't submit. Then mark it could-not-apply (step 7) with kind `other` and the note "ready for you to send", so the next run does not prepare it again.
- The résumé file: download it to a local file and upload that in the form (connected, `prepare_application`'s `resume_file` link lasts an hour; ask for it again when it has run out; if it can't be opened from where you run, `get_application_file` returns the same PDF in its answer).<!--local--> `job-agent download '<resume_file.url>'` saves it in the workspace and prints the path; a browser tool may read no other folder.<!--/local--> Upload it under exactly the filename returned (`First_Last_Resume.pdf`): the employer sees it. If your browser can't upload a file, don't submit without it: hand the role over with kind `other` and the note "needs the résumé uploaded".
- A sign-in, account creation, email code, CAPTCHA, or your own app asking for permission to go on: you don't do these. Ask the candidate to take over, then carry on; if they don't answer, or this is a scheduled run with nobody there, mark the role as could-not-apply with kind `sign_in` and move on.
- After each submission: `report_application` with `submitted: true` (connected; its answer says when the daily cap is reached), or `job-agent track add … --status applied` and `job-agent list done <id>` locally. Stop applying when `max_applications_per_day` is reached.
- No confirmation after you pressed Submit: it may have gone in, so don't submit it again. Mark the role could-not-apply (step 7) with kind `other` and the note "submitted, no confirmation shown", not as applied.

## 7. Roles you couldn't apply to

Mark them, with a kind and a short reason: `update_shortlist` with `action: "could_not_apply"` and a note that starts with the kind (connected; a role not on the list is put on it), or locally `job-agent list skip <id> --kind <kind> --note "…"` (a role that isn't on the list yet: `--company C --role R --url U` in place of the id). Kinds: `sign_in`, `not_a_fit`, `required_question`, `closed`, `other`.

In the summary, name each site that needs the candidate once, not every role. When they say they signed in (or allowed it), put those roles back and work them again: `update_shortlist` with `action: "put_back"` and `kind: "sign_in"` (connected).

## 8. Summary

End every run with a short message in the candidate's language: applied (role, company), prepared for them to send, picks waiting for approval, could not apply and why, how many applications are left today, and anything they should look at (a tailored résumé, an answer you chose for them, a résumé other than the one the server picked, a posting set aside as suspicious). If most of the fitting roles are of a kind, or in a language, that none of their résumés is for, say so in one line. Under ten lines.<!--local--> On a run that `job-agent schedule` started, this summary is saved in `runs/` and shown as a notification, so make its first line the one that matters most.<!--/local-->

**The daily record.** When `get_shortlist` returns `history`, it holds the last days' counts: applied, could not apply by kind, passed over, picks added. The counts come from the list as it is now, so when `history_complete` is false older days may be low: say so. Open the summary with the day before from it ("yesterday: 4 applied, 1 needs your sign-in"), and answer from it when the candidate asks how the runs went. It is null when it could not be read, and an older server has none: say you have no record of earlier runs, never that nothing happened.

**Where to prepare.** An application is the start of an interview loop. For each company you applied to on this run, once per company: connected, `get_company_intel` with the company, and put its `company.hub_url` beside that application as where to practise the questions candidates reported there. Leave it out for a company it holds nothing on, and never describe the questions yourself. Local: one line offering `job-prep` for the roles they care most about. These links don't count toward the ten lines.
