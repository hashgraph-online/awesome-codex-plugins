# Reading the history in depth

The full analysis behind "why am I not hearing back?": how each row counts, what to compute, how many rows a claim needs, and the report.

## How rows count

| Where the application stands | Counts as | In "sent" | In "answered" |
| --- | --- | --- | --- |
| A reply that moved it on, an assessment, an interview, an offer, hired | Moved forward | yes | yes |
| Rejected by the employer | A no | yes | yes |
| Applied, no answer yet | Waiting | yes | no |
| No answer past the last follow-up | Silent | yes | no |
| Withdrawn by them, or closed before an answer | Neither | only if it was really sent | no |
| Passed over, or evaluated and never sent | Their own filter | no | no |

- A row rejected after an interview did reach the interview: use the furthest stage in its notes and rounds, not only today's status.
- Two rates, never mixed: **of those answered, how many moved forward** (lead with it) and **of all sent, how many moved forward** (low by construction while many wait). With nothing answered the first one is "no data yet", never 0%.
- Never divide by every tracked row: evaluated and skipped roles were never sent.

## How much data a claim needs

| Claim | Needs |
| --- | --- |
| Any analysis at all | 5 sent. Fewer: "4 of 5 sent so far: not enough to read yet", and stop |
| Rates instead of counts | 15 sent |
| "This group is weak": none moved forward | At least 2 answered to mention it as an observation, 5 to call it a pattern. Name the number answered |
| An application system or an agency | 8 sent through it |
| "Aim more at this family of roles" | 20 sent in it, and at least twice the overall interview rate |
| A minimum grade or match score | 3 roles that moved forward and have a score. Otherwise report the lowest score so far as an observation |

## What to compute

1. **The funnel**: each stage with its count and its share of those sent.
2. **Score against outcome**: average, lowest, highest and count for each outcome group.
3. **Groups**: kind of role, level, company size (startup, scale-up, enterprise), and work policy in four buckets: remote anywhere, remote in a region, remote or on-site limited to a country, hybrid or on-site. For each: sent, answered, moved forward, waiting, both rates.
4. **What blocked them**: among roles with a recorded gap, how many hit a location or work-authorization limit, a stack mismatch, a level mismatch, an on-site rule. The share is of roles with a recorded gap, not of everything. A location limit at 20% or more, or a stack mismatch at 15% or more, earns a recommendation about the search.
5. **Their own reasons for passing**: pay too low, office days, stack, level, place, company size, culture, closed. When one reason keeps coming back, the search should filter it before they read the role.
6. **Skills missing** in the roles that said no or were passed over: `references/skill-gaps.md`.

### Application systems

Group by the system the link shows (Greenhouse, Lever, Ashby, Workday). Links on the employer's own address often hide the system: count those as unknown and say what share of the applications the figures cover.

Recommend a change only when a system has 8 or more sent, carries at least a quarter of their applications, and moves forward at least 10 points less often than the rest. The action is a human route: "40% of your applications go through <system> and move forward far less than the others; try a referral or a direct contact for those companies." Rejections through one shared screener may not be independent of each other (Bommasani et al., *Algorithmic Monocultures in Hiring*, FAccT 2026, arXiv:2605.27371), so more of the same through it has diminishing returns. That is about the yield of a channel. One candidate's history can't show that a system filters them or that anyone is biased: never say so.

### Agencies and recruiters

Group by the agency when the tracker names one, against direct applications. State how many rows don't say either. An agency with 8 or more sent that moves forward at least 10 points more often than the whole is worth more of their time. A weak one is an observation, not an accusation.

### Companies

For each company they applied to: when, what came back, how many follow-ups went out, and whether the same role was posted again later. No answer after 28 days counts as silent; a rejection counts as an answer. Leave facts older than a year out of the summary.

- **Clean up first.** List old "applied" rows with no movement and ask whether something came back that isn't recorded. A forgotten update looks exactly like silence.
- These are facts about their own records. "No response recorded since 12 October, two follow-ups sent", never "they ghosted you". Busy inboxes, evergreen postings and reopened searches look the same.
- Several openings side by side in different places or teams are not reposts.

## The market, for calibration

Silence feels like failure, so set their funnel beside what is typical. These are recruiting-industry aggregates, mostly US and across industries: directional, always given with the year.

| Figure | Typical range | Source |
| --- | --- | --- |
| Any response per application | 2 to 13%, about 3% | HiringThing application statistics, scale.jobs, 2025 |
| Interviews per application | 2 to 4%, about 3% | HiringThing / resutrack aggregate, 2026 |
| Days to a first response, when one comes | 5 to 14 | An estimate, 2025; no published aggregate |
| Days from interview to offer | 20 to 28 | NACE, 2019: old, order of magnitude only |

- **Above the range**: say so, it's encouraging. Add that targeted applications are expected to beat mass-application averages: it speaks for their filter, not for an easy market.
- **Below it**: exactly one action, either the follow-ups that are due (`job-followup`, unless they turned reminders off) or a stricter bar on what they apply to. Never a verdict on them.
- **"Three times the market"** and similar: not under 20 sent.
- **How long each stage took**, when the dates are recorded: the median, over at least 3 completed moves. Leave out same-day catch-up entries, and always add how many are still waiting, since a median of answered applications hides the silent ones.
- For a market outside the US, say these may not fit, or use a local source you opened.

## Interviews as a signal

What they say in interviews shows the role they are really selling, with less noise than wins and losses, which also turn on pay, timing and headcount. Only when they keep notes or transcripts; with none, skip this without a word.

1. Separate their answers from the questions.
2. For each real answer, note the competency it shows: systems design, data analysis, teaching, dealing with stakeholders, leading people. A tag already in the notes wins over your reading.
3. Mark it **specific** (figures, named tools, real decisions) or **flat** (hedged, textbook).
4. Where do the specific answers cluster? Compare that with their target roles and with what they really apply to.
5. A strong cluster that is rare among their applications is a targeting correction: "Your best answers are about **X**, but you mostly apply for **Y**. Consider adding X to your search."

Read the notes where they are. Name the competency, never an interviewer or a company, and quote nothing into the report.

## The report

For a full analysis<!--local-->, saved as `reports/insights-<yyyymmdd>.md`<!--/local-->:

```markdown
# What the history says: <date>

**Applications:** <n sent>, <from> to <to> · **Outcomes:** <n> moved forward, <n> no, <n> waiting, <n> silent, <n> passed over by you

## Funnel
| Stage | Count | Share of sent |

## Score and outcome
| Outcome | Average | Lowest | Highest | Count |

## Kinds of role
| Kind | Sent | Answered | Moved forward | Of answered | Of sent |
<best and worst that clear the sample bar>

## What blocked you
<each blocker, count of roles with a recorded gap>

## Work policy
<the same columns by policy bucket>

## Channels
<systems, agencies, referrals; the share covered>

## Missing skills
<the top few, with counts>

## Minimum score
<the bar the data supports, or "too few to set one", with the reason>

## Interviews
<only when read: the strong cluster, what they apply to, the gap>

## Recommendations
1. **<High | Medium>**: <action>. <the numbers behind it>
```

In the conversation: one line with sent, answered and the share of answered that moved forward, the three strongest findings, and the link or place of the report. For example:

> 24 sent, 11 answered, 5 of those moved forward.
> - Roles limited to another country: 0 of 7 answered moved forward. Stop spending time on them.
> - Remote roles in your region: 4 of 6.
> - Nothing under a grade B has moved forward so far.

Then offer to act, each on their word: a filter for the blocked places, a minimum score (only when the sample supports it), more weight on the kind of role that works, or the kind of role their interviews point at. "All" means the ones you listed, and you still show each change before it is saved.
