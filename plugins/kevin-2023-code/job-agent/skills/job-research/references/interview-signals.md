# What the interviews showed

A read of how a company's interviewers behaved, across every round the candidate had there. It answers one question: even if they win this process, what should they clear up before joining? Use it before they accept an offer, after two or more rounds, or before they apply there again. It reads the interviewers, not the candidate: how the candidate's answers went is `job-prep`'s debrief.

## 1. The rounds that count

Only real interviews: a transcript, a debrief, or what the candidate tells you now. At least one round.

- **Practice doesn't count.** In a mock or practice session the questions were not the company's. Skip those records entirely, even when they carry the company's name: no signals, no personal-question observations, no place in the number of rounds.
- **Nothing on file**: ask them to tell you about the rounds (the debrief in `job-prep`), or say there is nothing to read yet.
- **Only practice on file**: say so. "Red flags come from how a real interviewer behaved, and practice doesn't show that. Come back after a real round."
- Group the rounds by company. Note how many there are, their dates, and the roles they were for: one company can have rounds for several roles.
- One role's posting is compared only with that role's rounds (step 3).
<!--local-->
- The records are in `knowledge/interviews/`. Skip any that say `source: practice` or `source: mock`, and everything in `knowledge/mocks/`. A record with no `source` line counts as a real interview.
- **An older report resting on practice.** For each `reports/<company>-redflags.md` whose company now has only practice records, tell the candidate it may have been built from practice, and offer to delete it. Delete only on a clear yes. Otherwise add one line under its title, once: "Unverified: this may rest on practice sessions, and no real interview with this company is on file. Don't treat its level as evidence." Until a real round replaces it, no other skill uses its level.
<!--/local-->

## 2. Four signals, round by round

Read the interviewer's turns only. Mark each signal present or absent for the round. Present means you can point at it in the record: quote the words. Never infer. Once in a round is enough to mark it; the next steps sort noise from pattern.

| Signal | What it looks like |
| --- | --- |
| **No clear scope** | Questions with nothing to measure an answer by ("just talk us through whatever you think is relevant"); no idea of what a good answer is; the role described in circles, or differently by each interviewer |
| **Cut short after a strong answer** | The interviewer shortens, redirects or ends the session right after a complete answer, with no follow-up |
| **An interviewer who couldn't engage** | Silence, a non sequitur or a change of topic after a correct answer in the candidate's field; a senior interviewer whose framing shows they don't know that field |
| **A disorganized process** | Criteria that contradict each other between interviewers; no structured follow-up in any round; interviewers unaware of the round before; criteria that change mid-session |

From memory rather than a transcript, a signal rests on what the candidate reports: say so, and mark the quote "(recalled)".

## 3. Asked well beyond the posting

A separate finding about the posting and its pay, not about conduct. It never counts towards the level. Run it only with the original posting's text, and only on rounds for the role that posting describes. Can't confirm the role matches: skip that round, and don't guess.

All of these must hold for one round:

1. **Off the posting**: the interviewer asked about a specific skill, tool or responsibility that appears nowhere in the text, not even reworded or implied. Put the question and the closest line of the posting side by side before you say so.
2. **A junior role with an explicit pay benchmark**: the posting labels the role entry level, junior, associate or coordinator, **and** either states a specific pay figure beside that label, or the candidate's own notes call the pay below market for that title. Report a stated figure as stated, without calling it low yourself. Never estimate the market. With neither, this finding doesn't apply.

Give each qualifying round its own entry, the latest first: the round and date, the topic, the posting's label and pay as stated (or the candidate's note, quoted), and one or two neutral sentences. Then the strength:

- "One instance: a data point, not a pattern. An open question, not a conclusion."
- Or, when an independent source agrees (a chat with someone inside, another report): "Matched by <source>: this reads as something the company screens for, not a tangent."

It can't help in the round it came from. It is worth reading before a later round, or before applying there again.

## 4. Personal questions

A question that touches a topic the hiring rules where the candidate lives protect, or list as not to be asked. Match by topic, not by exact words, in whichever language it was asked. Record the topic, the question word for word, and the round. Say nothing about what the interviewer meant.

- **Look for a legitimate context first**: confirming they can legally work in the country (not probing citizenship or immigration history), a genuine requirement of the job, an accommodation conversation the employer opens for everyone, a check after a conditional offer. If one plausibly applies, name it. The question is then listed but not flagged, and never counts.
- **One question in a round** is a low-confidence observation: report it, count nothing. Such questions are often careless small talk, and the candidate may not have noticed at the time.
- **The signal is present for the round** when the interviewer kept probing one topic, or touched two or more topics.
- Say: "This question touches <topic>", then the quote. Add what a rule says only from the checked table, with its citation. Never "illegal", "broke the law" or "discrimination". Close with: whether any line was crossed depends on intent, the requirements of the job and the stage of the process, which a record of the conversation can't show; this is not legal advice.
- Never draft a complaint or contact anyone about it unasked.

The topics and the checked rules for three places: `references/protected-topics.md`.

## 5. The level

Count the four signals of step 2, plus personal questions where present as defined in step 4: 1 for a signal seen in one round, 2 when it was seen in two or more. The most possible is 10.

| Count | Level |
| --- | --- |
| 0–1 | **No red flags seen** |
| 2–3 | **Go in with eyes open** |
| 4 or more | **Reconsider** |

This level covers the interviews alone. In a full research brief, the interviews' entries join the rest of the catalogue, counted once each.

## 6. The answer

> **Acme Robotics, from your 3 rounds (2026-11-20 to 2026-12-08).** Go in with eyes open.
> - No clear scope: 2 of 3 rounds (a pattern)
> - Personal questions: 1 round, one question, not counted
>
> Before accepting, get the on-call lead part of the role in writing.

Then, in this order:

1. **Signals**: each one with the number of rounds out of the total, once or a pattern, and the quotes. Beside each, a legitimate explanation.
2. **What this means**: one to three plain sentences. What the interviewers did, and what it may predict for the job. If it suggests they would absorb undefined responsibility, say so.
3. **What to do**, one of: nothing needed, go ahead; before accepting, get <this scope> in writing; before accepting, ask <these questions>; reconsider, because the pattern across <n> rounds suggests <this risk>.
4. **Asked beyond the posting** and **personal questions**, each only when there is something to show.
5. "Based on how the interviewers behaved, nothing else. The decision is yours."

At **Reconsider**, offer the company for the list of companies they won't work for, with a one-line reason that names the patterns ("two rounds: cut short after strong answers, couldn't engage"). Add it only on their word. Several companies at once: a table of company, rounds and level first.

Keep the interviewers' names out of the report: their role is enough.
<!--local-->

Write it to `reports/<company>-redflags.md`, one file per company across all its roles, replacing the old one:

```markdown
# Interview signals: <Company>

Roles: <roles> · Rounds: <n>, <first date> to <last date>
Level: <level>

## Signals

| Signal | Rounds | Once or a pattern |
| --- | --- | --- |
| No clear scope | <n>/<total> | |
| Cut short after a strong answer | <n>/<total> | |
| An interviewer who couldn't engage | <n>/<total> | |
| A disorganized process | <n>/<total> | |
| Personal questions | <n>/<total> | |

## What this means
## What to do
## Asked beyond the posting
## Personal questions
```

It changes nothing else: not the tracker, the watch list, the profile or the companies they won't work for.
<!--/local-->
