# Full evaluation report

Every part of a full evaluation, in order, with how to fill it. Written in the candidate's language; quotes from the posting stay as written.

<!--local-->
Write it to `reports/<company>-<role>-<yyyymmdd>.md`. Make the company and role part from lowercase letters, digits and hyphens only: drop accents, turn every other run of characters into one hyphen, and use the company's own romanized name when it has no Latin letters. For an agency's unnamed client, use `confidential-<agency>` as the company; if the employer is revealed later, change the title and header, never the file's name.
<!--/local-->

- **Keep every heading.** A part with nothing to report says so in one line ("None.", "No interview data.", "Not checked: <why>"), so a skipped check never reads as a clean one.
- **The verdict comes first and is written last.** It says nothing the parts below don't establish.
- **The score is one number.** With a match from TrueInterview, give its percentage, band and dimensions as returned.<!--local--> Scored by hand, use the grade and the six dimensions of `docs/scoring.md`.<!--/local--> Decide it once and copy it: never work it out again further down, and never average the parts.

## The report template

```markdown
# <Company>: <Role>

**URL:** <the employer's own posting when you confirmed it; otherwise the link they gave>
**Found on:** <the job board's link, when it came from one> · **Via:** <the agency or recruiter they confirmed, or "direct">
**Evaluated:** <yyyy-mm-dd> · **Posted:** <as shown, or "not visible"> · **Status:** <open | unconfirmed>, <how you checked>
**Kind of role:** <their target | "not one of your targets", with the closest kind or "no close match">
**Score:** <the match, "84%, strong"; or the grade, "B (76/100)">
**Call:** <Apply now | Apply | Maybe | Skip | Research first>
**Legitimacy:** <High confidence | Proceed with caution | Suspicious> · **Confidence:** <High | Medium | Low>
**Work authorization:** <Sponsors | Not needed | Unstated | No sponsorship>
**Application form:** <only when something bars it: sign-in needed, consent needed, by email only, blocked, not checked>

## Verdict

**<Call>.** <One sentence: the reason that decides it.>

## Hard stops

<None, or each one: the candidate's rule and the posting's sentence, both quoted. When they said to go on anyway, say so here.>

## Role summary

| Point | |
| --- | --- |
| Kind of role | |
| Domain | |
| Function | <build | consult | manage | deploy> |
| Seniority | |
| Work model | |
| Team size | |
| Culture check | <pass | caution | fail | unknown>, <the evidence> |
| In one sentence | |

## Requirements

<The location or sponsorship line, when one applies.>

| Requirement | Importance | Match | Posting says | Evidence or gap |
| --- | --- | --- | --- | --- |
| <requirement> | critical (stated) | strong | "<the posting's words>" | "<the résumé line that shows it>" |

<When rows were cut: "+N lower-importance requirements not listed".>

### Gaps

- **<Requirement>**: <a hard blocker, or a nice-to-have?> **Risk:** <where it will show in the interviews>. **Mitigation:** <adjacent work to lead with, a project, a line for the letter, an edit to a real bullet>.

## Scores

| Dimension | Score | Why |
| --- | --- | --- |
| <each dimension of the score> | | <one line> |
| **Total** | | <what was left out as unknown, such as pay not stated> |

**Positioning:** <challenge | target | safety net | out of scope | unknown>, <one sentence with the evidence>

## Level

<The level the posting asks for, against theirs.>
- **Selling the level without overclaiming:** <phrases and achievements from their records>
- **If they offer a level down:** <accept if the pay is fair; a review at six months; written promotion criteria>

## Pay and demand

<The demand trend, with its source.>
- **Company type:** <type>, <how sure, and the evidence>
- **Reliability:** <high | medium | low | unknown>, <why>

| | Amount | Source |
| --- | --- | --- |
| Advertised | <word for word> | the posting |

<The split and the questions, when a figure exists.>

## Their interview

<Rounds, topics and how loops went, with counts and dates as reported ("system design in 9 of 12 reported loops, the latest in October"). No data: say so, and never guess the format.>

## Changes to make

<Five for the résumé, five for LinkedIn.>

## Angle for the CV

<What to lead with, the bullets to move up or reword, what to leave out.>

## Interview plan

<The six to ten stories; the case study; the hard questions.>

## Legitimacy

**Integrity:** <clean | flagged, with what was found>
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
| Recruiter checks (a) to (e) | <only for a role that came through a recruiter> | |

**Context:** <what explains a concerning signal; the signals you couldn't check>
**Notes:** <each note that applies, quoting the posting>
**Your history with them:** <one line, only when there is something to say>

### Role clarity

| Point | Status | The posting's words |
| --- | --- | --- |
| Reports to (title and department) | <present | partial | missing> | "<quote>" |
| Scope | | |
| First deliverables and their format | | |
| How success is judged in the first 3 to 6 months | | |
| Teams it works with | | |
| Cadence | | |

<Soft verbs, when three or more carry the role.>
<Three or more missing: "Ask before you commit", and a short draft for the recruiter.>

## Warnings

<Only when they apply: a strong fit with a poor or unconfirmed culture; an unclear role.>

## Risk summary

| Signal | Status |
| --- | --- |
| Posting legitimacy | |
| Employment classification | |
| Culture check | |
| Interview red flags | |
| AI claims against foundations | |
| AI screening | |
| Fixed term | |
| Relocation and real pay | |
| Vacancy status | |
| Unpaid | |
| A fee asked of you | |
| Accommodation | |

## Evidence behind the score

| Dimension | Evidence | Source, or the open question |
| --- | --- | --- |
| <each dimension> | <supported | partial | unknown> | |

**<High | Medium | Low>**, because <the main reason>. Checks that could change the call: <up to three>.

## Questions to ask them

<Deal-breakers the posting leaves open, eligibility, role clarity, pay, the interview probes from the notes.>

## Draft answers

<Grade A, or a match of 85% or more; otherwise "Not drafted: below the line for drafts.">

## Letter draft

<The first draft, with its gaps and the posting's words to use.>

## Keywords

<15 to 20 of the posting's terms.> **Present:** <N of M: …> **Missing:** <…>

## Job description (archived verbatim)

Posted: <as shown on the source, or "not visible in source">

<The posting's full text, pasted as it is.>
```

## Filling it in

- **The call.** Apply now for a grade A, or a match of 85% or more; Apply from 70; Maybe from 55, worth it only when it is quick or something specific makes it so: name that, or ask. Below 55, Skip, and recommend against it. A hard stop makes it Skip and a Suspicious posting makes it Research first, and neither changes the number. The sentence after it adds no new evidence and doesn't hedge.
- **Two warnings.** Strong fit (85 or more) with the culture check failed or unknown: "Strong fit on paper; the culture is unconfirmed or poor. Check before applying." Three or more role-clarity points missing: "The posting leaves the role unclear; ask before committing."
- **Role clarity.** Judge each point from the posting's words, and quote them:

| Point | Present when | Partial when |
| --- | --- | --- |
| Reports to | It names a real title they report to, and the department or team. "Reports to: TBD" is not one | Only one of the two |
| Scope | Two or more things they will own, lead or be responsible for | One; or a list of duties with nothing owned |
| Deliverables | Something they will produce, and its form (a report, a system, a plan) | One without the form |
| Success | One statement that ties a measure to the first months | A measure and a period that aren't connected, or only one of them |
| Teams | The work with others, naming the team or people | "Cross-functional" with nobody named |
| Cadence | A rhythm of delivery (weekly releases, monthly reports, sprints) | "Regular", "fast-paced", "tight deadlines", or a rhythm of something else |

  Present means the wording is there, not that it is good enough: read the quote. Advisory only: it moves no score, tier or verdict.
- **Role clarity questions**, when three or more points are missing, one for each point that is missing or partial: "Who would this role report to (title and department), and is there a manager in between?"; "What is in scope for this role, and what is out of scope or already owned by someone else?"; "What are the first concrete deliverables, in what format, and by when?"; "How will success be judged in the first 3 to 6 months, and by whom?"; "Which teams or people would it work with day to day, and who decides when they disagree?"; "What is the delivery cadence, and which deadlines are already fixed?" The recruiter draft asks them in a short, polite message. It is only a draft: never sent by you, and never addressed from a contact in the posting.
- **Soft verbs:** "participate in", "support", "assist", "help with", "contribute to", "involved in", "exposure to", "potential" (as in "potential implementation"), "other duties as assigned", "as needed". Three or more uses, counted each time: list them with their sentences.
- **The risk summary** repeats what the parts above found. It judges nothing again; a row that looks wrong is fixed where it came from. Every row is there, and each has a clear result, a finding with its reason, or **not checked**, so that a clean list can be trusted:

| Row | Write |
| --- | --- |
| Posting legitimacy | The tier, with one line of reason when it isn't High confidence |
| Employment classification | "clear", or: contractor wording, "<phrase>" |
| Culture check | pass, caution or fail with the evidence; "not checked" with no requirements to check |
| Interview red flags | The level from their red-flag check of this company (`job-research`), when real interviews stand behind it. "No interviews yet" when there is none. "Not checked" when only practice sessions stand behind it: never show its level |
| AI claims against foundations | "consistent", or the finding |
| AI screening | "disclosed", or "<place> requires disclosure; the posting is silent", or "no rule on file for <place>" |
| Fixed term | "none stated", or: fixed term, "<phrase>" |
| Relocation and real pay | The two figures side by side; "no rule on file" only when a place has no row; otherwise "not checked" |
| Vacancy status | "existing vacancy" or "no existing vacancy" with the phrase; or "<place> requires the statement; the posting is silent"; or "no rule on file for <place>" |
| Unpaid | "states unpaid" or "school placement" with the phrase; otherwise "nothing stated" |
| A fee asked of you | "asks you to pay", with the phrase; otherwise "nothing stated" |
| Accommodation | "stated", with the sentence; or "<place> requires the notice; the posting is silent"; or "no rule on file for <place>" |

  A silent posting older than the rule is "not checked". None of these rows says that a law was kept or broken.
- **The archived posting.** The link will rot, and the text matters weeks later, between rounds. Paste it in full, without hidden text; never summarize or paraphrase it under that heading. If you can't quote it in full, title the section "Job description (not archived)" and say why.<!--local--> When your fetch tool limits quotes, save the page's text to a file with your browser or shell instead, and put only the line "Full text: <path>" under the heading.<!--/local--> The "Posted:" line copies what the source shows, a screenshot included: never the day you read it, and never a file's date.

The kind of role, the checks before the table, the requirements, the gaps, the level and the band: `references/fit.md`.

Pay and demand: `references/pay.md`.

The changes, keywords, stories, letter draft and draft answers: `references/application-plan.md`.

The signals, the recruiter checks and the notes: `references/legitimacy.md`.

## Reading a match out

Keep it to this shape:

> **84%, strong fit.** Skills and seniority line up. Gaps: no production Kubernetes, and they ask for 7+ years against your 5.
> **Fix before applying:** move the Spark migration bullet up and state its scale. Add the Terraform work, which is on your résumé but buried.
> **The posting:** on their own careers page, posted 5 days ago.
> **My take:** apply. Mention the migration in your first line.

- `percent` and `band` are the verdict. Give them as returned: use the percentage, not a second scale of your own.
- `dimensions` explain it. Mention the weakest one.
- `missing_skills[]` is what to address, with a `practice_url` where the site tests that skill. Separate "doesn't have it" from "has it, the résumé doesn't show it". Check `get_resume` before saying they lack something. For a must-have they truly lack, name the interview risk in a line (where it will show) and how to meet it: adjacent work to lead with, a small project, a sentence for the letter.
- `suggestions[]` are advice. Turn them into specific edits to their real bullets.
- When `missing_skills` is null, the skills could not be compared. Say that, and never read it as "nothing is missing".
- **The posting** gets its own line, never folded into the percentage: whether it is confirmed open and where, its age, and the legitimacy tier with its main reason when it isn't High confidence.
- Say what the score can't see: a sponsorship question still open, a description you only had in part, a level a step above or below theirs (a stretch to sell without overclaiming, or a downlevel to weigh). Pay only as the posting states it, and say when it is "up to", OTE or commission-led money rather than base.
