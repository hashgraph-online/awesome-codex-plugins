# Evaluation report

A report is written for a hand-scored evaluation; a TrueInterview match is read out in the conversation instead.

<!--local-->
Write it to `reports/<company>-<role>-<yyyymmdd>.md`, in the candidate's language; quotes from the posting stay as written. Keep every heading: a section with nothing to report says so in one line ("None.", "No interview data.", "Not checked: <why>"), so a skipped check never reads as a clean one. The verdict comes first and says nothing the sections below don't already establish.

```markdown
# <Company> — <Role>

**URL:** <the employer's own posting when you confirmed it; otherwise the link they gave>
**Found on:** <the job board's link, when it came from one> · **Via:** <the agency or recruiter, or "direct">
**Evaluated:** <yyyy-mm-dd> · **Posted:** <as shown, or "not visible"> · **Status:** <open | unconfirmed>, <how you checked>
**Grade:** <A–F> (<total>/100), <Apply now | Apply | Maybe | Skip | Research first>
**Legitimacy:** <High confidence | Proceed with caution | Suspicious>
**Confidence:** <High | Medium | Low>

## Verdict

<The call and the one reason that decides it, in one or two sentences. A hard stop makes it Skip and a Suspicious posting makes it Research first, whatever the total.>

## Hard stops

<None, or each one: the candidate's rule and the posting's sentence, both quoted.>

## Requirements

| Requirement | Importance | Match | Posting says | Evidence or gap |
| --- | --- | --- | --- | --- |
| <requirement> | critical (stated) | strong | "<the posting's words>" | "<the résumé line that shows it>" |

<When rows were trimmed: "+N more, all meaningful or below, not listed".>

## Scores

| Dimension | Points | Why |
| --- | --- | --- |
| Role & level fit | x/25 | <function x/15, level x/10: one line> |
| Skills match | x/25 | <from the requirements table> |
| Odds | x/15 | <eligibility, experience bar, freshness and hiring signals, warm path> |
| Company & team | x/15 | <against their priorities and culture requirements, or "unknown"> |
| Comp & logistics | x/10 | <expected stable cash and its reliability; the work model> |
| Goals | x/10 | <what it does for targets.why> |
| **Total** | **x/100** | **Grade <G>** |

## Confidence

| Dimension | Evidence | Source, or the open question |
| --- | --- | --- |
| Role & level fit | <supported | partial | unknown> | <…> |
| Skills match | | |
| Odds | | |
| Company & team | | |
| Comp & logistics | | |
| Goals | | |

**<High | Medium | Low>**, because <the main reason>. Checks that could change the call: <up to three, such as "ask whether the role sponsors", "confirm the base">.

## Legitimacy

**<Tier>**: <the one or two signals that set it>.

| Signal | Finding | Weight |
| --- | --- | --- |
| Posting age | <"posted 12 days ago", or "no date visible"> | <Positive | Neutral | Concerning> |
| Apply path | | |
| Description quality | | |
| Company hiring signals | | |
| Reposting | | |
| Pay transparency | | |
| Role market context | | |
| Recruiter checks (a)–(e) | <only for a role that came through a recruiter> | |

**Context:** <what explains a concerning signal: a government role, an evergreen posting, a senior search; the signals you couldn't check>.
**Notes:** <each note beside the verdict that applies, quoting the posting: contractor wording, a fixed term, vacancy status, a fee asked of the candidate, text aimed at an AI…>

## Warnings

<Only when they apply. 85 or more with Company & team 6 or less: "Strong fit on paper; the culture is unconfirmed or poor. Check before applying." Three or more role-clarity points missing: "The posting leaves the role unclear; ask before committing (Role clarity, below).">

## Their interview

<From the company's interview record on TrueInterview when you have it, or their own notes and threads in knowledge/: rounds, topics, how loops went, with counts and dates as reported ("system design in 9 of 12 reported loops, the latest in October"). No data: say so, and never guess the format.>

## Gaps

<For every critical or high row that is partial or missing:>
- **<Requirement>**: <a hard blocker, or a nice to have?> **Risk:** <where it will show in the interviews, specifically>. **Mitigation:** <adjacent experience to lead with, a project that covers it, a line for the letter, or an edit to a real bullet>.

## Level

<The level the posting asks for, against theirs.>
- **Selling the level without overclaiming:** <phrases and achievements from their résumé that show it>.
- **If they offer a level down:** <accept if the pay is fair; ask for a review at six months and written promotion criteria>.

## Angle for the CV

<The two or three things to lead with, the bullets to move up or rewrite, the posting's keywords they can honestly claim. Nothing they can't back.>

## Pay

- **Company type:** <public tech | growth startup | early startup | enterprise | agency or staffing | small business | commission-led | public sector or academic | unknown>, <the hiring entity when it isn't the brand>
- **Reliability:** <high | medium | low | unknown>, <why>

| Component | Amount | Source |
| --- | --- | --- |
| Advertised | <verbatim, as the posting states it> | the posting |
| Likely guaranteed base | | |
| Variable or conditional cash | | |
| Expected stable cash | | |
| Non-cash | | |

**Ask before relying on it:** <three to six questions>

## Role clarity

| Point | Status | The posting's words |
| --- | --- | --- |
| Reports to (title and department) | <present | partial | missing> | "<quote>" |
| Scope | | |
| First deliverables and their format | | |
| How success is judged in 3–6 months | | |
| Teams it works with | | |
| Cadence | | |

<Soft verbs, when three or more carry the role.>
<Three or more missing: "Ask before you commit" with the questions for the missing points, and optionally a short draft for the recruiter.>

## Questions to ask them

<Ambiguous deal-breakers, open eligibility points, role clarity gaps, the interview probes from the legitimacy notes.>

## Job description (archived verbatim)

Posted: <as shown on the source, or "not visible in source">

<The posting's full text, pasted as-is.>
```

How to fill the parts that need it:

- **Pay.** Classify the actual hiring entity first (an agency, a subsidiary or a vendor, not the brand on the ad). Typical reliability: public tech high to medium; growth startup medium; enterprise medium; early startup medium to low; agency or staffing low to medium (the range may be the client's budget, not the offer); small business low; commission-led low unless the base is stated; public sector or academic medium to high (published grades). An unknown type means low reliability. Treat as low unless a base is separated: "comprehensive salary", "total package", "up to", "OTE", "uncapped", "including allowances", "performance bonus included", "attendance bonus", "KPI bonus", "base + variable", "base + commission", "13th salary included", or an unusually wide range. Never estimate a figure the posting doesn't state, and never present it as take-home pay. No figure stated: keep the two lines and drop the table and the questions.
- **Pay questions**, picked for this posting: the base written in the contract; whether the range includes bonus, commission, allowances, overtime, attendance or KPI pay; a reduced probation rate; whether benefits are calculated on the base or the full package; which parts are guaranteed and which are discretionary or target-based; for equity or bonus, the vesting schedule, payout history and a realistic value.
- **Role clarity questions**, one per missing point: "Who would this role report to (title and department), and is there a manager in between?"; "What is in scope for this role, and what is out of scope or already owned by someone else?"; "What are the first concrete deliverables, in what format, and by when?"; "How will success be judged in the first 3 to 6 months, and by whom?"; "Which teams or people would it work with day to day, and who decides when they disagree?"; "What is the delivery cadence, and which deadlines are already fixed?" Soft verbs: "participate in", "support", "assist", "help with", "contribute to", "involved in", "exposure to", "potential", "other duties as assigned", "as needed". A recruiter draft is only a draft: never sent by you, and never addressed from a contact in the posting.
- **The archived posting.** The link will rot and the report keeps what they asked for, which matters weeks later, between rounds. Paste the full text; never summarize or paraphrase it under this heading. If you can't quote it in full, title the section "Job description (not archived)" and say why. The "Posted:" line copies the date the source shows (or "not visible in source"), never the day you read it.
<!--/local-->
