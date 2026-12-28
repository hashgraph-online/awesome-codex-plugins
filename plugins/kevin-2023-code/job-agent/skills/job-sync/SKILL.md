---
name: job-sync
description: "Upload the candidate's changes to their TrueInterview account so every agent, the website and the next application form see them: an edited résumé file, new or changed job-search preferences, form answers, goals and deal-breakers, and tracker updates. Finds what changed locally with job-agent changed, uploads with the matching tool, and reports what was saved. Use for \"sync my profile\", \"I updated my resume\", \"I changed my mind about…\", \"update my preferences\", or when job-agent changed lists files."
---

# Sync to TrueInterview

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

Every other skill already uploads its own changes as its last step. This one is for catching up: after the candidate edits files by hand, says something new, or asks for a sync.

## Steps

1. **Connected?** `get_account`. Not signed in → the one sign-in step for their agent, then continue.<!--local--> Local mode by choice (`apply.data_source: local`) → nothing to upload; say so.<!--/local-->
<!--local-->
2. **What changed locally**: `job-agent changed`. A line that starts with `!` names what is still the example person's (an email, a link, a target): leave that part out, and ask for the candidate's own.
   - `profile/cv.md` → `update_resume` with the whole file text as `text`. Show the few lines that changed in the parse.
   - `profile/profile.yml` → map it:
     - `targets.roles`, `targets.level`, `location_prefs`, `compensation` → `update_job_search`
     - `work_authorization`, `links`, `phone`, `location`, `saved_answers`, `apply.cover_letter`, `apply.voluntary_disclosures` → `update_application_answers` (fields it doesn't have stay local)
     - `targets.why`, `deal_breakers`, `blocked_companies`, `culture`, `targets.industries`, `company_stage`, `follow_ups` → `save_context_note` with the right topic (`blocked_companies` under `constraints`; `culture` and `follow_ups` under `preferences`), unless an identical note exists (`list_context_notes`)
   - Then `job-agent changed --mark`.
<!--/local-->
3. **What they said in this conversation**: anything that isn't saved yet (a new deal-breaker, a different salary floor, a new target company, a start date): save it with the matching tool (`update_job_search`, `update_application_answers`, `save_context_note`)<!--local-->; the full table is in `AGENTS.md`<!--/local-->.
<!--local-->
4. **Tracker**: if the local tracker (`job-agent track list`) has rows the account lacks (`list_applications`), add them with `track_application` (company, role, status, `applied_at`, `channel`, note). Ask once before bulk-adding more than ten.
<!--/local-->
5. **Report**: a short list of what was uploaded<!--local-->, and of anything left local (stories, knowledge, reports never upload)<!--/local-->.

## The résumé

Connected: the saved résumé is their master copy, read with `get_resume` and changed with `update_resume`. Don't bend it toward one job unless they ask; a résumé for one posting is `job-tailor`.

**A file they edit** (a Markdown, Word or PDF file<!--local-->, or `profile/cv.md`<!--/local-->):
- Use only a file the candidate pointed you to. Remember its path for the session; ask once in a new one.
- Their own edit is their own words: sync it without asking again. Their agent may still ask them to approve the call; never skip that.
- After each edit (theirs, or yours on their word), send the whole file as `text` with its `filename`. For a PDF or Word file, send the text you extracted, never the file's bytes. A small change you made in one section: send that section instead.
- The answer has `resume_file`, the saved résumé as a PDF, linked for an hour. Offer to save it next to their file, or use it for the upload in progress.
- Say in one line: synced, what became of the old version (`previous`, `note`), and what is left of `writing_allowance`.

**A change asked for in chat** (a new job, a corrected date, a sharper headline):
1. `get_resume` first: `update_resume` replaces a whole section, so you need it as it is now.
2. Every fact comes from the candidate, said here or already on the résumé. Ask for what is missing (dates, exact title, what they built). Never invent or embellish a title, date, metric, project or team.
3. Show the section as it will read, only that section; for a long one, show what is added, removed and reworded. Wait for their yes.
4. One `update_resume` call with every section that changes, each sent complete (all of `experience`, not only the new role). Sections left out stay as they are. `contact` merges field by field, so it can carry just the changed field.
5. Name the sections in `updated`. When `previous` is `kept`, say the old version is in their library on the site. Give `editor_url` for fine-tuning there, and `resume_file` when they need the PDF.

- No résumé saved yet: ask for their file or pasted text and save it as `text`; with no file, `update_resume` creates one from the sections they tell you. Uploading on the website (`links.setup` from `get_account`) is the other way. With no job search saved, a whole-file save also returns `suggested_search`: put it to them in one line and save their answer with `update_job_search`.
- Edits suggested by `match_resume_to_job` are suggestions. Save one only after the candidate agrees and gives the real fact behind it.
- If the read or a call fails, nothing was saved. Say so and offer to retry.

## Never upload

Self-identification answers, ID or card numbers, passwords or tokens,<!--local--> `knowledge/` files,<!--/local--> interview notes, or anything about another person.
