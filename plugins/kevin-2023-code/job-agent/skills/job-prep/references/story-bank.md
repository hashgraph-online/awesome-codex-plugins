# Story bank

Five to eight true stories answer most behavioral questions. This is how each one is written, and the rule that keeps their numbers honest.

## The format

Situation, Task, Action, Result, and a Reflection: what they would do differently. The reflection is what separates a senior answer from a rehearsed one. One heading per story, tags for what it shows, then a `Figures:` line with every number and scope claim in it and where each came from:

  ```markdown
  ## Payments outage on launch night
  Tags: incident, ownership, pressure, communication
  Figures: "a third of card payments failing" (stated by candidate 2026-11-20) · "recovered in 40 minutes" (source: résumé) · "saved about $200k in lost sales" (unverified)

  - **Situation:** Launch night of the new checkout; a third of card payments started failing.
  - **Task:** I was on call and owned the payment service.
  - **Action:** Rolled back the config change, kept support posted every ten minutes, wrote the incident timeline that night.
  - **Result:** Payments recovered in 40 minutes, and the config change moved behind a flag.
  - **What I'd do differently:** Push back in review: I had flagged the risk and let it go.
  ```

- **Action is what they did**: "I", not "we". When it was a team effort, say what their part was.
- **Two minutes aloud**, the result in the first sentence or two when told in an interview (the headline, why it mattered, the trade-off, then what they did).
- **Tags** by what interviewers ask about: leadership, influence without authority, conflict, failure, ambiguity, technical depth, deadline, customer, changing their mind.
- **Cover the set**: a success, a failure, a conflict, leading without authority, a decision with too little information, a technical deep dive, a time they were wrong. One story answering three questions is a thin set.

## Where the numbers come from

Stories are accumulated, not authored the way the résumé is. They are built up from prep for one posting, from debriefs and from conversations, and a figure shaped once to fit a posting's emphasis can turn into a standalone "fact" by being reused, drifting further each time, with nothing pulling it back to the résumé. So:

- A story may supply narrative and phrasing freely.
- **Every number, scale figure or scope claim** in it (a percentage, money, users, team size, "led", "owned", "the whole platform") must trace to the résumé or the profile, or carry a mark:

| Mark | Means |
| --- | --- |
| `source: résumé` | The same figure is on the résumé or in the profile |
| `stated by candidate <date>` | They said it, on that date |
| `unverified` | Neither: from a prep note, an earlier draft, or nobody knows where |
| `candidate can't confirm` | They were asked and don't know: for good |

- **No mark means `unverified`.** A confident tone, repetition or an appearance in three prep notes changes nothing.
- **An unverified figure is never restated as settled**: not in a CV, a cover letter, a form answer, a note to a recruiter, or an interview answer you coach. Tell the story without the number until it is settled.
- **Close is not the same.** The résumé describes the same work without the number, or with another one: the story is plausible and the figure is still unverified. A figure counts as on the résumé only when the same number counts the same thing there; for a range, both ends.
- **`candidate can't confirm` is permanent.** It never becomes verified by repetition, by turning up in a later prep note, or by a later check. Every use treats that figure as narrative only, never as a quantified claim in anything interview-facing.
- The résumé and a story disagree: the résumé wins, and the story is flagged until they settle it.
- A figure they confirm that belongs on the résumé: offer to add it there through `job-profile`, on their word.

## Settling a figure

Never lead with the number as if yes and no were the only answers ("was it $200k?"): that invites a guess, and a confirmed guess is worse than an honest unknown, because it turns the guess into a "verified" fact. Say which story, what the figure measures and where it came from, then offer four answers:

> Your "payments outage" story lists a figure: the fix saved about $200k in lost sales. That figure isn't on your résumé; it first appears in your prep notes for one company. Which fits?
> 1. It's right as written.
> 2. The real figure is different: tell me.
> 3. Leave the number out; the story works without it.
> 4. I don't know.

1. Right as written → `stated by candidate <date>`.
2. A different figure → replace it, `stated by candidate <date>`.
3. Leave it out → rewrite the line without the number. It is narrative now, not a claim.
4. "I don't know" → `candidate can't confirm`, for good.

Ask a few at a time, the figures with the most at stake first: the ones a CV, a letter or the next interview would use. Check a story's figures when it is added, before anything uses it, and when a debrief brings one up.

## Mapping stories to questions

One table for the whole loop, one row per likely question, grouped by who asks it. The same story can serve a recruiter and a peer, told differently.

| # | Who asks | Likely question | Best story | Fit | Gap |
| --- | --- | --- | --- | --- | --- |
| 1 | Recruiter | <question> | <story> | strong, partial or none | |
| 2 | Hiring manager | <question> | <story> | partial | figure unverified: "<figure>" |

- **Fit is about the narrative**: strong answers the question directly, partial needs reframing, none is a gap.
- **Figures are a separate check**, made before you fill the table. A story with an unverified figure says so in the Gap column, and is told without it or settled first. A story marked `candidate can't confirm` maps on its narrative only.
- **Never write an unverified figure into a prep document as if it were settled.** That is how a guess comes back later as a fact.
- **For each gap**: "You need a story about <topic>. <A specific experience on their résumé> could become one." Offer to draft it with them, in the format above.

## Claims they have dropped

When they agree that a claim doesn't hold under pressure, offer to keep it on a list, so no answer, letter or story uses it again. Add it only on their yes: the claim, where it was used, the reason in a line, and the right way to say it if there is one.

- It is a hard stop: a dropped claim never goes into a suggested answer, a talking point or a story, even when they say it again. Flag it instead: "That's on your list of claims you can't defend. Here's a version that doesn't depend on it."
- It holds their own claims only. A wrong fact about the company or the role is corrected in the prep.
<!--local-->
- It lives at the end of `profile/stories.md`, under `## Dropped claims`: `- "<claim>" (<where it was used>, <date>). Reason: <one line, and the correct framing>.`
<!--/local-->

## Where the stories live

<!--local-->
Locally, in `profile/stories.md`: marks are edited there, on their word. Stories stay in the workspace; they are never uploaded.
<!--/local-->
With only the TrueInterview tools there is no place for stories: keep the marks and any dropped claims in the stories as you write them out for the candidate, and treat any figure that isn't on `get_resume` and that they haven't stated in this conversation as unverified.
