# The targeting profile

Who the candidate is to an employer: which kinds of role, what to lead with for each, at what level, why they are moving, what they ask for. Every evaluation, tailored résumé, letter, negotiation and pitch reads better with it. The résumé says what they did; this says how to use it.

## Asking for it

After the basics are saved, one optional message:

> The basics are in. I work better when I know you well, so answer any of these you like:
> - What do you do that other candidates for these roles can't?
> - What kind of work excites you, and what drains you?
> - Any deal-breakers beyond the ones you gave me? (no on-site, no company under 20 people, no Java)
> - The professional achievement you'd lead with in an interview?
> - Projects, articles, talks or case studies you've published?
> - Why are you moving, in a sentence you'd be happy to say out loud?

No answer is fine. Draft what the résumé supports and leave the rest out.

## The sections

Write each from the source named, and from nothing else. When nothing backs a section, leave it out or say so in it ("No public portfolio yet."). Never fill it with an example.

| Section | Write it from |
| --- | --- |
| **Target roles** | Their saved roles, read against the résumé: one row per kind of role, with what the work turns on and what the employer is buying ("someone who puts models in production with numbers") |
| **What to lead with** | For each kind of role: the strengths to put first, and the résumé line or project that proves each |
| **Natural level by company stage** | Years of experience and the level of recent roles. The same title means different things at 20 people and at 5,000 |
| **Why they are moving** | Their words. It frames the summary, the first form answer and the interview opener |
| **The thread** | What they said they do that others can't, or the one theme that runs through the résumé |
| **Portfolio** | Projects, demos and articles they named or the résumé lists, with the link and for which roles to offer it. A demo's password is never stored: note that they will send it |
| **Pay** | Their range, currency and floor. Market figures only from a source you opened, by role title rather than by skill |
| **Negotiation lines** | Below, with their range and currency |
| **Location** | What they can really do: days on site, travel, time-zone overlap |
| **Pitching a role** | Below; only when they want to pitch companies that haven't posted |

**Level by stage**, as a table of their own:

| Company stage | Title that fits | Evidence |
| --- | --- | --- |
| Seed to Series A | <a founding or head-of title> | <the function they built from nothing> |
| Series B to C | <a lead, senior staff or director title> | <the function they scaled> |
| Series D and later, public | <a senior or staff title on that company's ladder> | <the scope they held> |

The earlier the stage, the more the case is "I build this from nothing"; the later, the more it maps to an existing ladder. When unsure, aim one level below their ceiling: negotiating up is easier than recovering from an over-reach.

**Negotiation lines**, for them to edit:

- Expectations: "Based on market data for this role, I'm targeting <their range>. I'm flexible on structure: the whole package and the work matter most."
- A pay cut for where they live: "The roles I'm competitive for are measured on output, not location."
- An offer below target: "I'm drawn to <company> because of <their reason>. Can we explore <their target>?" A comparison with other offers only when those offers are real.

**Location, when scoring**: hybrid outside their country is a middling score for the work model, about half its points, not zero. Zero is for a posting that requires four or five days on site with no exceptions. A place where they have no right to work, or a deal-breaker, is still a hard stop.

**Pitching a role** (`job-pitch` reads it): the function they can credibly say they built, not only worked in; up to three kinds of company gap they fill, each with its proof; and any people or companies they won't approach.

## Saving it

- Show the target-roles table before saving anything, then the other sections in short.
- Save each section they accept as one short note with `save_context_note`: target roles, why they are moving and the pitching section under `goals`; what to lead with, the thread, level and location habits under `preferences`; a deal-breaker under `constraints`. A changed section replaces its old note, on their word.
- Pay goes to `update_job_search` and the saved answers. A demo or project also belongs on the résumé when it isn't there: `job-profile`.
- These notes steer. They are never a source of facts: every claim in a résumé, letter or form still traces to the résumé, saved answers or the candidate's word.
<!--local-->
- In the workspace, keep the sections in `profile/targeting.md` under the headings above, and roles, pay, places, deal-breakers and `targets.why` in `profile/profile.yml`. Rewrite only the section that changed; the rest is their text and stays letter for letter.
<!--/local-->

## When the targets change

New roles make the old target-roles table wrong, and every fit read against it. After a change to the roles, show the new table beside the current one and replace it on their yes. Offer the same for pay and location when those answers changed. Leave every other section alone.
