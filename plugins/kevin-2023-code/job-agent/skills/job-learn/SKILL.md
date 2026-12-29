---
name: job-learn
description: "Decide whether a course, certification or portfolio project is worth the candidate's time, and what to build to close a gap. Weighs a course or cert against their targets and what postings for those roles actually ask for, its cost and time, whether hiring managers recognise it, and a cheaper path to the same skill; scores a project on a fixed matrix (relevance to their target roles, novelty against tutorial clones, demo-ability, the evidence it produces, scope to finish, what an interviewer would ask) mapped to the A–F grades; and turns a posting's skill gaps into a few small, buildable project ideas and courses, each unbuilt until the candidate builds it. Points to TrueInterview practice for skills the site can drill. Use for \"is this course worth it?\", \"should I get the AWS cert?\", \"is this a good portfolio project?\", \"what should I build to get this job?\", \"how do I close this gap?\"."
---

# Courses, certifications and projects

> Connected vs local mode, the workspace, the `job-agent <command>` scripts and the rules: the `job-agent` skill (or `AGENTS.md`). Read it once per session.

One question: does this move the candidate toward the roles they want faster than anything else they could do with the same hours? Lead with the verdict, then the reasons.

## Ground rules

- **Targets first.** Their roles and level come from their saved search (`get_account` reads it back), their goals from `list_context_notes` and their background from `get_resume`<!--local-->, or from `targets` in `profile/profile.yml` and `profile/cv.md`<!--/local-->. With no targets on record, ask before judging anything.
- **Demand from postings, not memory.** What their target roles ask for comes from real postings: `search_jobs` with a target title as `query`, `get_job` for the requirements (up to ten `job_ids` at once), and the `missing_skills[]` in their match verdicts<!--local-->, and, locally, the requirements tables in `reports/`<!--/local-->. Say how many postings it rests on. Which skills keep coming up missing across all their roles: `job-insights`.
- **A skill on their résumé is not a gap.** When a posting marked it partial anyway, the fix is a résumé edit (`job-tailor`), not a course.
- **A course's facts come from its own page**: name, provider, fee, length and format, opened before you quote them. An unverified fee reads "paid (check the current fee)"; with no verified link, name the provider and leave the link out. Whether hiring managers look for it is your reading unless postings name it: say which.
- **Nothing is claimed until it is built.** A course in progress, an idea or half a project never goes on the résumé, in a form answer or in an interview story. Once it is real, it goes in through `job-profile`.

## A course or certification

Answer each, a line apiece:

| Question | What to look at |
| --- | --- |
| Toward their targets? | Does it build a skill their target postings ask for, and in how many of them? |
| What a hiring manager sees | Named in postings, a provider they know, or nothing anyone screens for |
| Time | Weeks × hours a week, from the course page |
| Cost, and a cheaper path | The fee; the free route to the same skill (an audit track, the official docs, a free lab); what the paid certificate adds over it |
| Opportunity cost | What else those hours buy: practice for interviews already booked, a project, applications |
| Risks | Out of date, a weak brand, too basic for their level |
| What it leaves behind | Something to show (a project, a verifiable certificate), or only a line on the résumé |

Then one verdict:

- **Do**: a plan of four to twelve weeks, a deliverable each week, and a scoreboard of what "done" looks like.
- **Don't**: the better path, and why.
- **Do it with a timebox**: at most so many weeks, the essentials only.

Several on the table: the ones that close the biggest gaps between their résumé and their targets come first. Take the order from the gap map in `job-insights` (it needs five scored roles); without one, from the gaps between their résumé and the postings for their target roles that you read. For someone aiming at production AI platform roles, that might read: evaluating and testing models, then observability, cost against reliability, governance and safety, enterprise architecture.

The condensed plan for a timebox names what to skip, not only what to do, and the week they stop whatever the state.

## A portfolio project

Score it out of 100, each dimension from its full points down to zero:

| Dimension | Points | Full points | Zero |
| --- | --- | --- | --- |
| Relevance to target roles | 25 | Shows a skill their target postings ask for, directly | Unrelated to their targets |
| Novelty | 20 | Nobody has built this one, or it goes well past the tutorials | A tutorial clone (a course capstone, another to-do app) |
| Demo-ability | 20 | A live demo in two minutes | Code only, nothing to show |
| Evidence it produces | 15 | Clear numbers: latency, cost, accuracy | Nothing to measure |
| Scope to finish | 10 | An MVP in a week | Three months or more |
| What an interviewer would ask | 10 | A story with trade-offs to defend | Implementation only |

The total reads on the usual grade bands: A 85–100, B 70–84, C 55–69, D 40–54, F below 40. Give a line of reason per dimension; the weakest one names the fix.

- **Build** (B or better), with a milestone for each week: week one, an MVP with its core metric; week two, polish and an interview pack: a one-pager (the product, the architecture, the metrics and the plan for evaluating it), a live link or a two-minute walkthrough, and a short postmortem (what worked, what didn't, how each problem was handled, what they would change).
- **Pivot** to a variant that scores a grade higher: name it and score it.
- **Skip** (D or F, with no better variant): say why, and what to do with the time instead.
- A C with no better variant: worth it only if it is quick or they have a reason.

## Ideas from a posting's gaps

For "what should I build to get this job?":

1. **The gaps**, from a real check, never from memory: `match_resume_to_job`'s `missing_skills[]` for the posting (or the stored `match` from `get_job`), most important first<!--local-->, or the rows marked missing or partial in its requirements table when you evaluated it from their files<!--/local-->. No gaps found means "none found by that check", never "full coverage"; a null `missing_skills` means the skills couldn't be compared.
2. **Projects**: one or two per gap, five at most (more gaps than that: the top five, one each). Small: an honest time to an MVP over two weeks means cut it down or drop it. Each: the gap it closes, a one-line pitch phrased as a proposal ("Build a…"), its score with its strongest and weakest dimensions, and its time to an MVP.
3. **Courses or certifications**: three to five in all, each tied to a gap: name and provider, a free version and a paid one with verified links ("none" only when you confirmed there isn't one), and why it helps for these roles.
4. **What the caps left out**: name the gaps that got no idea.

What to check before the list, how each idea and course is shown, and what to write when a fee or link can't be verified: `references/project-ideas.md`.

Every idea is **unbuilt**. Nothing on the list goes on their résumé, in a form or in a story until they have built it and added it through `job-profile`.

## Skills TrueInterview can drill

Algorithms, system design, SQL and other interview topics usually need practice more than a course:

- `get_prep_plan`: the next items in order, with `company` when one is in view.
- `search_questions` with the skill as `query`, or a `type` (`algorithm`, `system-design`, `object-oriented-programming`, `sql`, `ai-coding`).
- `get_my_progress`: their weakest measured topics. A topic missing from it is unknown, not weak.
- `search_site_content` with `kinds: ["lesson", "article"]`: the lesson or guide for the topic.
- The `practice_url` on a `missing_skills[]` item, where the site tests that skill.

Pass the links on unchanged; the practice itself runs through `job-practice`.

## Finish

- Five lines or fewer: the verdict, the two strongest reasons and the first step.
- Save what they commit to, on their word: a learning goal or plan with `save_context_note` (topic `goals`), such as "cloud certification by March, six hours a week"<!--local-->; locally, keep the plan in `output/learn-<topic>-<yyyymmdd>.md`<!--/local-->. Say in one line what you saved.
- When they finish something real, `job-profile` adds it to their résumé, and roles graded before may grade differently (`job-evaluate`).
