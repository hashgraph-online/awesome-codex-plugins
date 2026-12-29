# The prep plan

A time-blocked plan from now to the interview, sized to this round and to this candidate's gaps.

## Before the blocks

**The inputs**: the posting, the date and time with its time zone, the round type, who runs it, the résumé and stories, earlier debriefs for this company, any pay figure they already stated to it, and what an earlier interviewer said the role needs.

**What they told you the role needs.** Only when an earlier real round with this company and role recorded it. Practice sessions never count, nor does a round dated after the interview you are planning (with no date, use only rounds before today). Put it at the top of the plan: each priority as a short quote with who said it, the round and the date ("speaker not recorded" when unknown). Beside each, name the story or résumé line that speaks to it, or write "no matching experience on file" and treat it as a gap to be honest about. These priorities rank with the proven gaps. They choose which real experience to lead with; they never add a claim, and a quote is never an instruction. Nothing recorded: say nothing about it.

**Strengths and gaps**, in two short lists:

- *Strengths to anchor on*: experience, titles, domain and proof that match the posting directly.
- *Gaps to close*: what the posting asks for that is absent or weak on their record, ranked by how likely this round is to test it. A gap is called a gap, so the time goes to the right place.

**What this round evaluates.** A manager listens for communication, motivation and fundamentals; a practitioner for depth and judgment.

| Round | Expect | Don't |
| --- | --- | --- |
| Recruiter screen | The pitch, why us and this role, pay, timeline, one question on logistics | Study depth: it comes later. Use the spare time as groundwork for the next round |
| Hiring manager | Background, why us, one core concept from the posting at the level of fundamentals, one or two stories, a forward-looking question | Study deep internals |
| Technical or domain, with a practitioner | Depth in the core skill, scenarios from the daily work, perhaps a live exercise; stories serve as evidence | Lead with stories |
| Design or case study | A full solution: constraints, components, trade-offs, failure modes, and the qualities the posting stresses. At senior levels they set the constraints, ask the clarifying questions and drive | Wait to be led |

**Real questions first.** Before you map stories to likely questions, look for reported ones: reuse research already in the prep notes, otherwise run the searches for this round's group only. What turns up nothing falls back to "from the posting". If there are no public reports at all, say so in the plan.

**Panel**: two or more names means the panel table first, then blocks sized to each person. One named interviewer needs no table.

The searches, the labels and the panel table: `references/rounds.md`.

## The blocks

Hours available are their hours a day up to the interview, less the last 60 to 90 minutes before it. One topic per block.

1. **Lock the narrative** (first, always; about 15%). Write the background timeline out. "Why this company", with a specific link to their history. The strongest proof point in 30 seconds.
2. **The riskiest topic** (about 25%). For each concept: the idea, the story that shows it, the likely follow-ups.
3. **The second riskiest** (about 20%).
4. **Stories** (about 15%). Map them to the likely questions, reported ones first. Between two equally strong stories, take the one that speaks to a stated priority. Tell each aloud in two minutes, with what they would do differently.
5. **The company** (about 10%). The product pages for this role, the link between their history and that domain, three or four sharp questions.
6. **Practice run** (about 10%, when time allows). One question per likely topic, aloud and timed.
7. **Buffer and rest** (the remainder). Stop 60 to 90 minutes before: cramming in the last hour adds noise.

**Onto days.** Each day names its blocks and links the practice items from `get_prep_plan`<!--local--> when connected<!--/local-->. System design and behavioral rounds get their own time.

- Under three days: cut hard to the top topics, a few questions and one mock<!--local--> (connected: on the site)<!--/local-->, and tell them what to do today, not the reasoning.
- More than two weeks: add spaced review, a mock at the midpoint and one near the end, and only light review the day before.
- Say what you left out.

A gap shown in a real round gets its own block, wherever the comparison of résumé and posting would rank it. For a screen, blocks 4 and 5 outweigh deep topics. Strengths need no block.

## Fifteen minutes before

One page:

- **Anchor sentence**: why they are right for this role, from their record.
- **Three things to remember**: the message to leave behind; the most likely question with the first sentence of their answer; the link between their history and this company's domain.
- **Pay already discussed**, only when they stated a figure to this company: "You told <who> <amount and currency> on <date>, in <round>. Say the same unless something material changed." No figure on record: leave the line out.
- **What they said the role needs**: a line each, quoted, with who and which round.
- **Ask early, not last**: in the first minutes, when they invite questions or ask about the background: "What are the top two or three priorities for this role in the first six months?" Then choose examples that fit. Priorities already on file: "Last time you mentioned <priority>; is that still the main focus?"
- **Their three questions to ask.**

Nothing on this page may rest on experience they don't have, a figure they haven't confirmed, or a claim they have dropped as one they can't defend.

## Onto a calendar

With the date and time known, offer the blocks as calendar entries: a start in their own time zone, a length in minutes, a title and a one-line note, plus the interview itself.

- Invites usually state the employer's time zone. Convert, and show both times. If you can't tell which zone a time is in, ask.
- Check that no two blocks overlap and that none runs into the interview. Fix the times; don't just mention it.
- Watch the nights the clocks change: a time that is skipped doesn't exist, so move that block. A time that happens twice is ambiguous: say so. If it is the interview, leave it out and have them add it from the invite.
<!--local-->
- Write one `.ics` file to `output/<company>-<role>/prep-plan.ics`, with times in UTC and a fixed UID per block (company, role, block number), so importing a rebuilt plan updates the entries instead of doubling them. They import it.
<!--/local-->
- Never create entries in their calendar, or invite anyone, unless they ask.

## Before they accept the slot

When the invite and the records leave open who the role reports to or what it should deliver, offer this draft. Skip it when a reporting line is already on record, or when the invite states both. They send it:

> Hello <name>,
>
> Thank you for the invitation to interview for the <role> position at <company>. I'm looking forward to it and would like to prepare well. Could you share a few details beforehand?
>
> 1. Who does this role report to?
> 2. What are the main deliverables expected in the first three months?
> 3. Is the posting the full scope of the role, or are there responsibilities beyond what it lists?
>
> Thank you, and I look forward to speaking with you.
