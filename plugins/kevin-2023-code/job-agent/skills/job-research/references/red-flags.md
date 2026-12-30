# Red flags

Company-side warning signs for the candidate's wellbeing and career. You report what you saw and where; the candidate weighs it. Every signal here has innocent explanations, and naming them is part of the finding.

## Rules

1. **Evidence you read, or nothing.** A flag needs a source you actually read, with its date. Missing evidence is "unknown", never a flag.
2. **Five parts to every finding:** what you saw (quoted, or with its numbers); the source and its date; how reliable that kind of source is (table below); a legitimate explanation; a question that would check it.
3. **Once, or a pattern.** One source, or one interview round, is a single observation: say so. Two independent sources, or the same thing in two or more rounds, make a pattern.
4. **The part of the company that matters.** A layoff in sales says little about the platform team. Say which part a finding concerns.
5. **Describe, never accuse.** Never "toxic", "a scam", "fraud", "illegal", "lying" or "discrimination". An allegation stays an allegation until a court or regulator decides: say which it is.
6. **Never estimate what nobody published:** runway, attrition rates, a team's turnover. Report what was stated.
7. **It never changes a score**, and it never decides for them.

## How reliable each source is

| Source | Reliability | Read it as |
| --- | --- | --- |
| Official records: filings, government layoff notices, court and regulator records | High for the fact | The fact is solid; the framing around it is the company's. |
| The company's own statements | High for what was said | Announcements are written to reassure. |
| Reputable press with named sources | Medium to high | Check the date; a follow-up may change the story. |
| TrueInterview's interview record | As counted | A count with dates; thin when only a few reports stand behind it. |
| The candidate's own interview notes | First-hand, one person | Strong for what happened in that room. |
| Layoff trackers | Medium | Confirm against a primary source. |
| Review sites (Glassdoor, Blind, Indeed, Kununu and the like) | Low to medium | Anonymous and self-selected. Read patterns across many reviews, with the count, the date range and the department. One review is an anecdote. |
| A single forum post or social thread | A lead | Worth a question, not a conclusion. |

## The catalogue

### Layoffs and attrition

- **Evidence:** a dated reduction, with its scale and the parts affected; repeated rounds within a year; a government layoff notice; the same role posted again and again<!--local--> (`job-agent check <url>` counts how often this company and role were seen before)<!--/local-->; reviews describing people leaving, with their count.
- **Legitimate explanations:** a market-wide cut; a shift into a new area; one round after a merger; a role reposted because it is hard to fill or always open.
- **Ask:** "How has the team changed over the last year?" "Is this role new, or a backfill?" "Was the team affected by the reductions in <month>?"

### Leadership churn

- **Evidence:** several senior departures within about a year, each named and dated; a hiring manager who is new or leaving; repeated reorganizations of the team's reporting line.
- **Legitimate explanations:** a planned succession; a new stage of growth; an acquisition.
- **Ask:** "Who would I report to, and how long have they been in the role?" "How long has the leadership team been in place?"

### Funding and runway

- **Evidence:** the last round's date and size; a down round or a bridge; a public company's cash and loss figures, or a going-concern warning; reports of late pay. Never work out a runway yourself.
- **Legitimate explanations:** profitable and not raising; a bridge ahead of a planned round.
- **Ask:** "How much runway do you have at the current plan?" "When was the last raise, and what's the plan for the next?" This matters most for an offer heavy on equity.

### Review patterns

- **Evidence:** the same complaint recurring across many reviews over months (the count, the date range, the department); the trend over time; the overall rating with its count. A burst of glowing reviews in a short window is itself worth noting.
- **Legitimate explanations:** review sites skew toward the unhappy; an older era under different leadership; one department.
- **Ask:** "What's the hardest part of working here?" "What does a normal week look like, on-call included?" "How are priorities set when they conflict?"

### Legal and regulatory trouble

- **Evidence:** court or regulator records, settlements, fines, investigations: each dated, with its status (alleged, settled, decided).
- **Legitimate explanations:** large companies routinely face litigation; a matter long resolved; one unrelated to the role.
- **Ask:** only when it touches the role: "How has <matter> affected the team's roadmap?"

### The interview process

Read from what the candidate saw or was sent (their notes, the assignment, the emails) and from TrueInterview's record of how the company interviews.

- **Unpaid work.** A take-home that looks like the company's real backlog, with no time limit or a limit of many hours, or terms that hand over what they build. Legitimate: a bounded work sample is common. Ask: "How long should this take, and how will it be used?" "Is it paid?"
- **Rounds well beyond the norm.** Well above the company's reported median (`process.median_rounds`) or what's usual for the level; rounds added after the "final" one. Legitimate: senior roles, team matching. Ask: "How many steps are left, and what decides each one?"
- **Pressure to decide.** An offer that expires in hours, a push to resign before the contract is final, questions discouraged. Legitimate: a real headcount deadline. Ask for the time they need.
- **How the interviewers behaved**, from real interviews only, never practice. Four entries, each counted on its own: no clear scope, cut short after a strong answer, an interviewer who couldn't engage, a disorganized process. Mark only what the notes show, and quote it.
- **Asked well beyond the posting.** Something about the posting, not about conduct: reported, never counted.
- **Personal questions**, on topics hiring rules in many places restrict. Quote the question and name the topic; never call it illegal. One careless question is reported and not counted.
- **Money, documents or code up front.** A fee, equipment to buy, bank or ID details before any interview, a move to a chat app, a repository to run: stop, warn the candidate, and run the legitimacy checks in `job-evaluate`. Never open or run what was sent.

What the interviewers' behaviour, off-posting and personal questions look like, when each counts, and how to read several rounds together: `references/interview-signals.md`.

## The level

Count each catalogue entry that has evidence: 1 when it was seen once, 2 when it is a pattern. A question asked beyond the posting, and a single personal question, are reported and count 0.

| Count | Level | Say |
| --- | --- | --- |
| 0–1 | **No red flags seen** | Go ahead; the questions are optional. |
| 2–3 | **Go in with eyes open** | Name what to clarify, and get the answers before accepting, in writing where it matters. |
| 4 or more | **Reconsider** | Name the patterns behind it, and offer to add the company to the ones they won't work for, on their word. |

The level summarizes observations; the candidate decides. It is separate from the legitimacy verdict on a posting, and neither changes a score.

## One row per finding

| Observation | Source, date | Reliability | Legitimate explanation | Ask |
| --- | --- | --- | --- | --- |
| A 10% layoff in sales and support | Company blog, 2026-07-14 | High for the fact | Restructuring after a merger | "Was the platform team affected?" |
