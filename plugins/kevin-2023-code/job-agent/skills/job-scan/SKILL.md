---
name: job-scan
description: "Find roles worth the candidate's time. Connected, uses TrueInterview's ranked recommendations and live job search across companies, screens the best in one call, and adds new postings from the candidate's own watch list of company job boards; local, scans the public Greenhouse, Lever, Ashby and SmartRecruiters boards in portals.yml and the web. Drops what was seen, tracked or skipped, then triages. Use for \"find me jobs\", \"anything new?\", \"scan\", or a daily or weekly check."
---

# Find roles

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

## Connected

1. `list_context_notes` once per session: targets, constraints, companies.
2. **Their board first**: `search_jobs` with `for_me: true` (ranked by fit to their résumé and saved search; pass the previous `checked_at` as `new_since` for "anything new?"). For a specific ask ("staff ML infra, remote US"), `search_jobs` without `for_me`: `query`, `location`, `seniority`, `work_mode`, `posted_within_days`.
   - `for_me` is their own board order and spends nothing. If it returns `candidate_step`, do what its `in_chat` says here in the conversation (the résumé with `update_resume`, the search with `update_job_search`), then call it again; its `url` is the website's way, for a candidate who would rather. Meanwhile `search_jobs` without `for_me` works.
   - Words to filters: level goes in `seniority` ("new grad" → new-grad, "mid" → junior, the rung the ladder calls Junior / Mid, "senior" → senior, "staff" or "principal" → staff-plus, "EM" → manager); "remote" goes in `work_mode`, not `location`; "this week" is `posted_within_days: 7`; a named employer goes in `company`, not `query`.
   - Several roles or levels: one call for each, merge, and say you did.
   - If `ignored[]` is not empty, tell them "I couldn't filter on X". Don't pretend the filter applied.
<!--local-->
3. **Their watch list too**: run `job-agent scan` if `portals.yml` has companies. It catches roles at the exact companies they named, the day they go up.
<!--/local-->
4. **Screen the shortlist**: `get_job` with up to 10 `job_ids` gives each role's facts, must-haves, stored match and whether it is tracked in one call; `match_resume_to_job` with the same `job_ids` scores the ones with no match yet.<!--local--> For watch-list postings without an id, evaluate from the posting with `match_resume_to_job` (`job_description`).<!--/local-->
5. **Show them five at a time, one line each**:
   > **Senior ML Engineer, Stripe** · Remote (US) · posted 2 days ago · $210k-$280k (stated by employer) · 84% match · [work on it](board_url) · [employer page](apply_url)
   - Pay: only when `pay` is present; when `stated_by_employer` is false, say "parsed from the posting". No pay means no pay: don't estimate one.
   - Match: `match.percent` when present; when `match.judged` is false, write "about 70% (estimate)". `reason` is a good one-liner.
   - Links: `board_url` is where they rank, tailor and track; `apply_url` is the employer; `job_url` is the public page to share.
   - Say how many there are and offer the next page when `page.has_more` is true. Never say "that's everything" when it isn't.
   - "Tell me more about #2": `get_job`. Show the requirements, link `apply_url` for the prose, and don't invent a description.
6. **On their word**: `skip_job` for roles they rule out (with `why`, so similar ones stop showing up), `update_shortlist` with `action: "add"` for ones they want applied to (it puts them on their to-apply list; `track_application` with `status: "saved"` on an older server), and `job-evaluate` for the ones they want a full read on ("am I a fit?"). Say what happened after each write. "Apply" → `job-apply`.
7. **Running unattended** (a scheduled run, or "find and apply"): use `job-run` instead. It reads their mode first: in `shortlist` mode your picks go on the to-apply list with a one-line note for them to approve.

## Local

1. Check `portals.yml` exists (else run the portals step of `job-setup`).
2. `job-agent scan` (flags: `--company <name>`, `--days <n>`, `--all`, `--json`, `--dry-run`). It prints a summary, appends new matches to `data/pipeline.md`, and remembers seen ids so the next scan shows only new ones.
3. A `404` means the board name is wrong or the company moved systems: find the careers page and fix `portals.yml`.
4. With a search tool, widen beyond the list on request. Dedupe against `job-agent track find`.
5. Quick triage (title, level, location, deal-breakers) in a short table; offer full `job-evaluate` on the keeps.
6. Keeps they want applied to: `job-agent list add --company … --role … --url …` (the candidate's own adds are approved; your picks take `--by agent --note "…"` and wait for `job-agent list approve`).

## Either way

- Never sign in to a job board or scrape a page behind a login.
- Fewer good fits beat a spray. If they want to apply to 30 roles, offer to triage first; it's their call.
- Suggest a rhythm once: two or three checks a week, evaluate keeps the same day. Postings get most of their attention in the first week.
