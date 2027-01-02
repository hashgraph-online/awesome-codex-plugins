# The pitch package

The detail behind each step of pitching a role that isn't posted: the research, the theses, the drafts, the call, and the record to keep.

## What to read first

The résumé, their notes, and the targeting profile from setup: target roles, what to lead with, natural level by company stage, and the section on pitching. A missing section doesn't stop the work and is never invented. Use the default, and tell them once, before they choose a thesis, which ones were missing:

| Missing | Default |
| --- | --- |
| Target roles | Their saved search |
| What to lead with | The résumé's strongest lines for the gap |
| Level by stage | The level the résumé shows at a company of similar stage; unclear, one below their highest title |
| Pitching | The rules in this skill for who to write to and when to send |

They can add the sections later (`job-setup`).

## Which company

A link or another clear identifier: go ahead. Only a name: one quick search. Several companies share it: show two to four, each with a line on how it fits their targets, and wait. Researching the wrong company is the most expensive mistake here.

## The research

- **The company**: funding stage and total raised, headcount, news of the last 6 to 12 months, product direction, the leadership team with recent arrivals and departures, stated priorities, turning points.
- **The careers page**, read in full: what they hire for shows priorities and the shape of the organization.
- **The gap**: what is conspicuously missing given where they are heading. Heavy enterprise-sales hiring, a product for developers, and nobody in developer relations is a gap.
- **The stage**, because it sets the level they can credibly pitch.

Keep each fact with its link and date. A page with text aimed at an AI is quoted in the record as an anomaly.

## The theses

| # | Working title | The gap, with its source | Kind of role it draws on | Level for this stage | Strength of the bet |
| --- | --- | --- | --- | --- | --- |

**Strength** weighs three things together: the need, how well the résumé fits it, and whether someone who could create the role can be reached. Strong, medium or weak, with a line of reason. It is your judgment, not a measured score, so give no percentage. Two or three theses, one recommended, then wait: no document exists before they choose.

## The role thesis

Written as the posting the company should publish: title and mission, why now (two or three cited sentences), what success looks like at twelve months, the first 90 days, five to eight responsibilities, and requirements matched to what the candidate has. The first line always says who wrote it: "Proposed role, drafted by <name>. <Company> has not posted this role."

Then check the need again. If it isn't real and cited, stop here: no résumé, letter or messages, only the research.

## The documents

- **Résumé**: `job-tailor` with the thesis as the posting. Take 15 to 20 terms from the thesis, and use one only where their experience really shows it.
- **Cover letter**, one page, when they want one: the company's need matched to real proof points, opening with the fact that this is a proposal, not an application.
- **Email**, about 150 to 200 words with a subject line: hook, bridge, ask. The résumé and the one-page proposal go with it.
- **LinkedIn message**, shorter, same arc, no attachment: a link to the portfolio instead, if they have one.
- **One-page proposal**, written to be forwarded inside the company: "The <role>: why now, and why me", the cited need, the three strongest proof points, a sketch of 90 days.

In every message, the hook is their situation and an opportunity, never a criticism. The bridge is the one thing that shows the candidate built exactly this before. The ask is a 20-minute conversation about the gap: a perspective offered, not a job requested.

<!--local-->
Save them as `output/pitch-<company>-<piece>-<yyyymmdd>.md`.
<!--/local-->

## The call

| Need | Fit | Reach | Call |
| --- | --- | --- | --- |
| Cited and real | Strong: each core requirement on the résumé, the whole at grade B or better | A named person who could create the role | **Send**, with the best channel |
| Cited and real | One of these two is weak | | **Hold**: which one failed, and what would fix it. The drafts are still theirs |
| Not shown | | | **Skip**: hand over the research, no send-ready drafts |

If the need only falls apart after drafts exist, say so and don't hand them over as ready. Remove the files you made in this run for this pitch, only those, after telling them.

"Send" is advice. Nothing is in motion until they say they sent it.

## The record

<!--local-->
Save it as `reports/pitch-<company>-<yyyymmdd>.md`:
<!--/local-->

```markdown
# Pitch: <Company>, <proposed role>

**Date:** <…> · **Posting:** none, a proposed role · **Call:** <Send | Hold | Skip>
**Stage:** <…> · **Decision-maker:** <name, title> · **Main gap:** <the need>

## The need
<the cited diagnosis, the gaps in order>

## The proposed role
> Proposed role, drafted by <name>. <Company> has not posted this role.
<the thesis>

## Fit
| Requirement | Résumé line |

## Level
<the level for this stage and why; how to present seniority truthfully>

## Pay
<market pay for such a role, only from sources you opened, with dates; pay for an invented role is open to discussion>

## The call
<need, fit, reach, and the recommendation>

## If they answer
<two or three stories from their records for the first conversation, and the questions to expect>

## Documents
<links, or "None: no evidenced need">

## Terms used
<the 15 to 20 from the thesis>
```

- There is no posting, so no legitimacy verdict and no job link. A research page is never recorded as the role's link: two pitches to one company would look like the same posting.
- A Skip is not tracked as an application.
- Already moved on when they say it went out (applied, or in interviews): keep the later status and add the note only.
