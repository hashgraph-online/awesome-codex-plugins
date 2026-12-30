---
name: job-practice
description: "Practise for technical interviews every day: picks what to solve next (due revision, the companies in the candidate's pipeline, their weakest topics), by company, type (algorithm, system design, OOP, SQL, AI coding) or difficulty, with practice links into TrueInterview's question bank when connected; coaches without giving answers away, runs timed mock coding and design rounds, reviews their solution, and keeps a log of what they got wrong so the next session targets it. Use for \"give me a problem\", \"what should I practise?\", \"daily practice\", \"drill me on graphs\", \"practise Stripe questions\", \"review my solution\", \"mock coding round\"."
---

# Practice

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

The aim is steady, targeted practice: a little every day on what they're weakest at and what their next interviews ask, not random problems.

## 1. What to practise

- **Connected**:
  - `get_prep_plan` — the next items in order: due revision, prep for employers in their pipeline, weak-topic practice. With `company`, that employer's picks first. Each has a link and a reason. Show them in the order returned, each with its `reason`. `provenance` says what the order rests on: when it says there is no practice history yet, say that instead of a diagnosis, and start with an easier item in the company's top topic.
  - `search_questions` — by `company`, `type` (`algorithm`, `system-design`, `object-oriented-programming`, `sql`, `ai-coding`), `difficulty`, or `query` ("sliding window", "rate limiter"). `locked: true` means their plan can't open the full text.
  - `get_my_progress` — solved count, mastery, weakest measured topics, recent review scores, and per active application how much of that company's list is done. "How am I doing?": lead with one finding (solved count and where, the weakest measured topic, the last review scores). Only topics in `weakest_topics` are measured; a topic missing from it is unknown, not weak. `active_applications` comes nearest interview first, each with `solved_at_company` out of `prep.questions` (null means not counted, not zero) and `prep.interview_notes_url` for what other candidates wrote.
  - `search_site_content` with `kinds: ["lesson", "article"]` — the lesson or guide for a topic they keep missing.
  - `get_company_intel` — the topic mix and recently reported questions for a company.
- **Local**: their practice log (`knowledge/practice/log.md`), mock feedback in `knowledge/mocks/`, interview notes, and the tracker for upcoming interviews. Pick the weakest topic that their next interview is likely to test.

Offer three to five items with one line each on why, sized to the time they have today.

## 2. Solving

- **A TrueInterview question**: `search_questions` and `get_prep_plan` return titles and links; `get_question`, when it is in your tool list, returns the statement, hints and starter code. The server never returns a solution or a rubric, so don't supply one from memory, and link to the question on the site rather than restating it: a question you remember may not be the one they would get. Send them the link to solve it on the site (the editor, tests and AI review are there). Coach in chat if they paste their approach or code: hints, not answers.
- **A problem you set** (<!--local-->local mode, or <!--/local-->when they want one in chat): write an original problem at the right level for the topic, with examples and constraints. Don't reproduce a company's question from memory.
- **Coaching rules**: ask for their approach before any code; give hints in steps (a nudge, then the pattern, then the key insight), never the full solution unless they ask after a real attempt. When they finish: correctness, complexity, edge cases they missed, and a cleaner version only if it teaches something.
- **Review my solution**: read their code like an interviewer: does it work, complexity, edge cases, naming and structure, what an interviewer would push on next.

## 3. Mock interviews

Connected: mock interviews are on the site, not in the tools. Send them there through the company's `hub_url` (from `get_company_intel`) or a question's `url`. Don't run a mock interview in chat, and don't score one or give a hire/no-hire read.

<!--local-->
Local: timed mock rounds, one at a time, in chat:
- **Coding (45 min)**: a problem at their level, on the topics the target company is known to ask; the problem itself is yours. Let them think aloud; ask follow-ups on complexity and variations.
- **System design (45–60 min)**: a prompt matching the level; push on requirements, estimates, data model, scaling, failure modes and trade-offs.
- **OOP / low-level design, SQL, AI coding**: the same, for that format.
End each with what worked, the two fixes that matter most, and a hire / no-hire read with the reason. Honest beats encouraging.
<!--/local-->

## 4. Keep score

After each session, add to the practice log<!--local--> (`knowledge/practice/log.md`)<!--/local-->: date, items, outcome (solved / hint / stuck), the mistake pattern in a few words ("off-by-one in window shrink", "forgot capacity estimate").<!--local--> Keep mock feedback too, in `knowledge/mocks/<yyyymmdd>-<topic>.md`.<!--/local--> Progress on site items is recorded by the site itself<!--local--> when connected<!--/local-->; `get_my_progress` shows it.

Start the next session from the log and `get_my_progress`: repeat the patterns they got wrong until they stop getting them wrong. Before judging how it went, call `get_my_progress` again<!--local--> when connected<!--/local-->: what got done, what scored low. Don't praise or criticise from guesswork.

## Rhythm

If they ask for a routine: 45–90 minutes a day; one revision item, one or two new items on the weakest topic, and one item for the nearest interview. A mock<!--local--> round (connected: a mock interview on the site)<!--/local--> every few days once an interview is booked.
