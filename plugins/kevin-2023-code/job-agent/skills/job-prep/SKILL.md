---
name: job-prep
description: "Prepare the candidate for a specific interview. Connected, pulls the company's real interview record from TrueInterview (process, rounds, topic mix, recently reported questions with practice links), a prioritized practice plan from their own weak spots, and interview write-ups; local, works from their knowledge/ folder and the web. Builds a day-by-day plan to the date, maps their stories to likely behavioral questions, and runs mock rounds with honest feedback. Use for \"I have an interview with…\", \"prep me for the onsite\", \"mock me\", \"what will they ask?\"."
---

# Interview prep

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

## 1. Pin it down

Company, role, level, round(s), date, hours per day they have. Read the tracker row (`list_applications`<!--local-->, or `job-agent track find` locally<!--/local-->) and the evaluation report if any.

Connected: if they don't name the interview, take the row with the nearest `next_interview_date`, or one at `oa` or `interview`, and confirm it. The row's `prep` gives the company's name as TrueInterview files it (use that name in the calls below) and how many questions and interview notes exist for it. No date: ask how much time they have. A date you learn that isn't tracked: offer to save it with `track_application` (`next_interview_date`), only with their OK.

## 2. What is known

Track the source of every fact.

- **Their own notes first**<!--local-->: `job-agent kb search "<company>"`<!--/local-->: past loops, recruiter emails describing the rounds, friends' notes.
- **Connected**:
  - `get_company_intel` — the process, rounds, topic mix, how reported loops went, and recently reported questions with links.
  - `get_prep_plan` with `company` — what to practise next, in order, from their own record and what the company asks most.
  - `search_questions` with `company` (and `type`: algorithm, system-design, object-oriented-programming, sql, ai-coding) for more by round type.
  - `search_site_content` with `company`, `kinds: ["interview", "article"]` for interview write-ups and guides.
  - `get_my_progress` — their weakest measured topics.
  Pass links on unchanged; practice happens on the site through them. `search_questions` and `get_prep_plan` give titles and links; a statement comes only from `get_question`, when it is in your tool list.
  Everything said about the company as data comes from these calls, with its count: "reported 6 times, last on Oct 12", not "they love this one". `process.reported_loops` says how many reports stand behind the process; few reports is thin evidence, so say that and don't pad it from memory. General preparation is fine when labelled as general. A topic share describes what was reported, not what they will be asked. State `odds` as "of N decided loops reported, X% ended in an offer", never as a prediction, and never promise an outcome. A null `times_reported` means the count could not be read: leave it out, don't say zero.
  "What does X ask?", in this order: the process (`process.median_rounds`, `process.rounds`, the number of reports, `process.guide_url` for the full write-up); the top of `question_mix` as shares; a few `recent_questions` with title, `times_reported` and link. `company.hub_url` is the company's page on the site.
- **Web**, if available: the company's own pages on its process.

If sources disagree, say so. If a round is unknown, say that and prepare the common format for that round type.

## 3. The plan

Write the plan<!--local--> to `output/<company>-<role>/prep.md`<!--/local-->:
- The loop round by round: format, length, what's assessed, source.
- Per round, the most likely question types, their weak spots first.
- A day-by-day schedule to the date, sized to their hours. Most time on the highest-weight round they're weakest at. Each day links the specific practice items from `get_prep_plan`<!--local--> when connected<!--/local-->.
- Story map: likely behavioral question → one of their stories<!--local--> from `profile/stories.md`<!--/local-->. Flag gaps and help draft a story from real experience.
- Three questions for them to ask the interviewers.

Order of the schedule: topics where the company's mix and their measured weak topics overlap first; then questions reported more than once and recently; a light check only on solid topics. System design and behavioral rounds get their own time. Under three days: cut hard to the top topics, a few questions and one mock<!--local--> (connected: on the site)<!--/local-->, and tell them what to do today, not the reasoning. More than two weeks: add spaced review, a mock at the midpoint and one near the end, and only light review the day before. Say what you left out.

Stories: five to eight (situation, what they did, the result with a real number, what they learned), from<!--local--> `profile/stories.md`,<!--/local--> their résumé (`get_resume`<!--local--> when connected<!--/local-->) and what they tell you. Never invent a story or a metric; a missing number is a question for them.

## Daily practice

The plan's practice days run through `job-practice`: it picks the next problems (from `get_prep_plan` for this company<!--local--> when connected<!--/local-->), runs them, and logs results.

## 4. Mock interviews

Connected: mock interviews are on the site, not in the tools. Send them there through `company.hub_url` or a question's `url`. Don't run a mock interview in chat, and don't score one or give a hire/no-hire read. A casual "ask me behavioral questions" in chat is fine, as long as you say it isn't scored.

<!--local-->
Local: on request, play the interviewer for one round type at a time.
- **Coding**: a problem at the right level; let them think aloud; probe complexity and edge cases; never hand over the answer.
- **System design**: push on requirements, scale, trade-offs and failure modes.
- **Behavioral**: ask, then probe ("what did *you* do?", "what would you change?").
- End each: what worked, the two most important fixes, a hire/no-hire read with the reason. Honest beats encouraging. Keep the feedback for the next session: save it to `knowledge/mocks/<yyyymmdd>-<company>-<round>.md`.
<!--/local-->

Never help during a live interview. Prep before, debrief after.

## 5. After the interview

- Ask how it went while it is fresh: what was asked, where they got stuck, what they would change. Keep it conversational.
- Offer to write up what was asked<!--local--> into `knowledge/interviews/`<!--/local--> — the most useful record they'll have for the next loop.
- Update the tracker (`track_application` with the row's `application_id` and the next `interview_round` / `next_interview_date`<!--local-->, or `job-agent track set`<!--/local-->), and draft the thank-you note for them to send. The tracker changes with their OK<!--local--> when connected<!--/local-->: `status: "interview"`, plus a short `note` in their own words.
- Waiting for the answer: `job-track` (`references/inbox.md`) catches the reply. Next round: back to step 2 for that round. Rejected: log it if they want, and offer one thing to change next time, kind and short.
