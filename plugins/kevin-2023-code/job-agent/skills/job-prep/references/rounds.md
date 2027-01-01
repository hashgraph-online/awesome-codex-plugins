# Research and round packs

How to research one company's interviews, classify each round by who runs it, and prepare a pack for each of them. The output is a working document, not a pep talk.

## Labels

Every question, figure and claim carries where it came from. Don't mix the labels.

| Label | Use it for |
| --- | --- |
| **reported** | A question or fact a candidate or the company stated: the source, its link, its date, and the count when there is one |
| **from the posting** | A question you derived from a requirement: name the requirement |
| **general** | The usual for that kind of round, with no report behind it |
| **inferred** | Who runs a round, or what a later round will cover, when nobody said |

- "They asked about distributed systems" is reported as that. Never turn it into a specific distributed systems question.
- Never make up a rating, a difficulty score, an offer rate or a number of reviews. A field with too little behind it says "unknown: not enough data".
- A missing or outdated piece of the candidate's record (no pay target, no work authorization on file) is named where it matters ("pay target unknown: ask for the band") and the prep goes on. Partial and honest beats blocked.

## What to research, by who will be in the room

Most processes start with a recruiter, not a technical panel, so research both. Start with TrueInterview's record and the candidate's own notes, then use web search, if you have it, for what they don't cover. Pull out structured facts, not summaries, and keep the link and date of each. Pages behind a login are skipped, never worked around.

| For | Search | Take from it |
| --- | --- | --- |
| Recruiter | "<company> <role> salary" on levels.fyi, then the same on Glassdoor's salary pages (two searches: an OR inside a quoted phrase is read literally) | Base, equity and bonus ranges by level |
| Recruiter | "<company> interview process" on Glassdoor, keeping only the reviews that describe the recruiter or HR screen | The timeline, what the screen checks, common questions |
| Recruiter | "<company>" with negotiation or offer on Blind | What recruiters push back on |
| Recruiter | "<company> careers", "<company> benefits" | The official wording on benefits, visas and location |
| Hiring manager | "<company> engineering blog", "<company> <team> blog" | The team's recent work, its priorities, the challenges it names |
| Hiring manager | "<company>" with news, launch or roadmap, last 12 months | Milestones, public bets, why they are hiring |
| Hiring manager | "<company> <role> interview process" | How the manager round runs and what it weighs |
| Peers | "<company> <role> interview questions" on Glassdoor | Questions, difficulty, experience rating, number of rounds, offers against rejections |
| Peers | "<company> <role> interview" in LeetCode's discussions | Coding and design topics, round structure |
| Peers | "<company> interview process" on Blind, keeping only the threads about technical rounds | The bar, recent data points |

- **Few results** (a small or little-known company): search for the same kind of role at companies of a similar stage, and say the information is thin. Do the recruiter searches even then: pay and logistics data exists for almost every company.
- **The role has no evaluation**: take from the posting's page its title, level, key requirements, team and stack, and prepare from those. A posting you read without a browser is marked "posting text unconfirmed". A closed or unreadable one (only a header and footer, "no longer accepting applications", an error, a sign-in wall): ask them to paste the text or to send the employer's own link for the same role, and write no prep until the real text is there. Prep from a link changes nothing in the tracker.
- **An evaluation exists**: it is the authority on fit. Reuse its gaps, its doubts and its legitimacy verdict, and the hiring manager's read of their résumé when there is one: who the likely reviewer is, on what sources, and which lines that reviewer would have cut. Skip a criticism they already acted on.

## The process at a glance

Open the prep with this, each field sourced or marked unknown:

- **Rounds**: how many, and how long end to end.
- **Format**: for example recruiter screen, technical phone, take-home, four-part onsite, hiring manager.
- **Platform**: the call medium, which is not the format. Read it from the invite: a meeting link first (Zoom, Microsoft Teams, Google Meet), a phone number second. Nothing there: "not stated in the invite, confirm before the call".
- **Difficulty** and **share of positive experiences**, only as a source states them, with the number of reviews.
- **Known quirks**: pair programming instead of a whiteboard, no puzzle questions, a four-hour take-home.
- **Sources**: the links.

### Rules in the invite

Read the invite for each of these and list the ones it states, quoted:

- AI tools not allowed: practise with you beforehand, and use no AI tool during the interview.
- The session is recorded, or recording and screenshots are forbidden.
- Camera required throughout.
- Test the link or the setup beforehand.
- Identification required.
- The names of two or more interviewers (build the panel table below).
- No length stated: a question for the recruiter.

### An AI interviewer, or a recorded one

- **Alex (formerly Apriora, links on alex.com)** usually means an AI interviewer. It is a strong hint, not proof: the same product also schedules rounds that people run. Tell them to confirm the format with the recruiter.
- **HireVue** hosts recorded one-way answers, live interviews with people, and a separate AI-led interview, and the invite rarely says which. Say the format is unconfirmed, tell them to ask, and note that camera, light and a quiet room matter in all three. Don't give the AI-interviewer advice as if it were settled.
- **If an AI runs it**: there is no rapport to build or room to read, so eye contact with the camera and a steady pace matter more. Its follow-ups are built from the literal words of the answer, so vague answers are probed harder and specifics beat generalities. Reading from a script produces odd follow-ups. A glitch (a wrong transcription, a repeated or looping question) is a known problem of such platforms, not a sign they did something wrong: stay calm and keep answering.

## Who runs each round

Put every round in exactly one group. It decides what to prepare.

| Group | Typical round | What it decides |
| --- | --- | --- |
| Recruiter screen | The first call, 15 to 30 minutes, with a recruiter, HR or talent acquisition | Fit: motivation, pay, location and visa, timeline |
| Hiring manager | The manager or their manager, 30 to 45 minutes | Why this role, scope, leadership |
| Peer or technical | Live coding, system design, a take-home review | Depth and collaboration on the actual stack |
| Mixed panel | An onsite or loop with several kinds of interviewer | All of the above |

When nobody said who runs it, infer from the length, the position and the posting, and mark it inferred:

- Round one, 15 to 30 minutes: almost always a recruiter.
- Round two: no default. "Technical screen", or a coding or design part, is a peer round. A conversation with a manager or a leader is the hiring manager. Can't tell: mark it mixed, inferred, and prepare both packs.
- A deep technical block: peer. Several rounds back to back: mixed panel.

## One block per round

- **Length**, **who runs it** (peer, manager, recruiter, unknown), **platform** for this round.
- **What it assesses**: the specific skills or traits.
- **Reported questions**: each with its source, count and date.
- **How to prepare**: one or two concrete actions. Add one line of logistics when the platform is known: for video, check camera, light and background in advance; for a phone call, a quiet place and good signal; for a likely AI interviewer, a pointer to the note above.
- Structure unknown: say so, and give what a company of this size and stage usually does for this level, labelled general.

## The packs

Group questions by who asks them, not by type. Draft each answer from their real record, in this order: the **headline** (the result, decision or point), the **effect** (why it mattered to the business, users, system or team), the **reason** (the trade-off or constraint behind the choice), the **work** (what they did, with enough detail to be credible). Recruiter answers can be shorter, but still start with the point.

### Recruiter screen

A gate on fit, not a skills test. A vague pay answer, a fuzzy reason or missing logistics ends the process before any technical signal. Cover at least:

- **"Walk me through your background" and "why are you looking?"**: 60 to 90 seconds, built on their own story and this kind of role.
- **Pay**: a concrete range from their stated target, checked against the pay data you found and cited. With thin data, or no other offer, defer: "I'm calibrating to the market for this level; can you share the band for this role?" Never invent a market figure.
- **Why this company**: two or three sentences on something real (a launch, the team's work, a stated value). No generic praise.
- **Location, remote, visa**: from what is on file and the role's stated policy. Name a deal-breaker early, so the recruiter can route them.
- **Timeline, availability, notice period**: numbers and dates.
- **Other processes**: how to say it truthfully. Never suggest a lie or an offer that doesn't exist.
- **Gaps, switches, anything unusual on the résumé**: honest, specific, forward-looking, never defensive.

Volunteer: motivation, location and visa fit, timeline. Hold back: a hard pay number while their leverage is unclear, details of other processes, opinions on layoffs or bad press. Use the company's own words for its benefits and policies. What the recruiter screens for: a visa surprise, a pay mismatch, someone applying everywhere.

### Hiring manager

They trust the recruiter's check on logistics and ask whether this person would own the work. Cover at least:

- **"Why this role, why now?"**: their last one or two roles, tied to a challenge the team has named.
- **"What would your first 90 days look like?"**: from the posting's scope and the team's recent work.
- **The doubts**: list the strongest likely doubts first (the stack, the level, the domain, logistics, a generic application), each with the proof on their record that answers it. Proof, not enthusiasm. A doubt the record can't answer is said honestly.
- **Leadership and collaboration**: mapped to their stories.
- **Two or three sharp questions back**, each tied to something the team recently shipped or wrote.

Lead with the link between their story and the team's challenge. Use the terms the company uses for itself, taken from pages you read.

### Peer or technical

- **Technical questions** (coding, design, architecture, domain): the question, its source, and what a strong answer looks like for this candidate, naming their own proof points.
- **Questions on the role**: which requirement each maps to, why they would ask it, and their best angle.
- **Questions back**: on-call, how code review works, how often they deploy, what surprised them when they joined.

Lead with proof on the same stack. Avoid what reports of this company's interviews flag as going badly.

### Mixed panel

There is no time to change gear between slots, so decide beforehand what goes where.

**The panel table, whenever two or more people are named.** Use only what the candidate gives you (the invite, a pasted profile, a screenshot they describe): no profile lookups. The names stay in this prep.

| Name | Role | Read |
| --- | --- | --- |
| <name> | <title, tenure, reporting line if shown> | <what their background suggests they will ask, and how much their view weighs> |

- **Who decides**: compare the posting's reporting line with the names. The person it points to is the likely decision-maker: say so and give that pack the most time.
- **What their path says**: someone who held this exact role for years before managing it asks sharper, more concrete, scenario questions. Someone from an adjacent function, such as HR, is more likely there for process, culture or compliance.
- **What the title says**, as a first guess. Take the first row that fits, and correct it when the invite or the candidate says otherwise:

| Title mentions | Prepare for |
| --- | --- |
| Privacy, compliance, legal, risk, information security | Handling confidential information: real examples, and an honest line between what they have done and what they would do |
| Recruiter, talent, HR, people | Fit, motivation, logistics, pay, timeline; a crisp pitch and a specific "why us" |
| Chief, president, VP, founder, general manager | Strategy and business impact: a concise story, and how the role moves a company-level result |
| Director, head, manager, principal, supervisor | Delivery and judgment: outcomes they owned, how they prioritize, one or two stories with results |
| Engineer, architect, developer, scientist, analyst, specialist | Depth in the core skill: worked examples, trade-offs, a real project walked through |
| Lead, senior, staff, consultant, designer, coordinator | Daily collaboration: hand-offs, feedback, ambiguity |
| None of these | Ask the recruiter what this person owns, and prepare the general pitch |

- **Then put each person in one of the three groups** and use that pack.
- **One closing question per person** where their path offers one. For someone promoted out of this role: "What do you wish you'd known walking into this role that isn't in the posting?" Put their name beside it, so the candidate knows which slot it is for.
- **A slot with no name**: prepare all three packs, at most three to five items from each.
- **What not to repeat**: the same proof told the same way twice sounds scripted. Give the recruiter the headline number, the manager the effect on the team, the peers the technical detail.
- **Energy**: a four-hour onsite wears people down. Mark the slot most likely to test depth (usually a peer round) and keep their freshest material for it.
- **One framing for everyone**: two sentences, their story plus the team's challenge, then let each interviewer steer. Impact and scope while leadership is in the room; architecture, trade-offs and on-call with engineers only.
- **No contradictions** between slots on pay, timeline or motivation: interviewers compare notes.

## A chat with someone inside

Only when they have notes from such a conversation. If they don't, skip this without a word: not everyone does these, and nobody has to. Compare the notes with the posting, the named interviewers, the process above and any earlier round:

| What the contact said | Compared with | Read |
| --- | --- | --- |
| <the point> | <a line of the posting, an interviewer, an earlier round> | Lines up, because… / Contradicts, because… |

One conversation is one data point: "this is consistent with", never "confirmed", until a second independent source says the same. A contradiction matters as much as a match: say it plainly, and suggest how to probe it. Don't quietly trust one side.

## The technical checklist

At most ten topics, in order of how often they were reported and how much the role needs them. Each says why: "in 4 of 9 recent reports", "their engineering blog suggests it matters", "the posting's second requirement". Nothing generic.

<!--local-->
## The prep file

`output/<company>-<role>/prep.md` opens with this header, then the sections above in order, the plan, the story map and the questions to ask:

```markdown
# Interview prep: <Company>, <Role>

Posting: <link, or "none: came through a recruiter"> (<read in a browser | unconfirmed | pasted>)
Legitimacy: <from the evaluation, or "not checked">
Evaluation: <path, or "none">
Researched: <yyyy-mm-dd>
Sources: <n> TrueInterview reports, <n> Glassdoor reviews, <n> Blind threads, <n> other
Rounds covered: <recruiter, hiring manager, peer, panel>
```

If the file exists, update its sections in place. Never write a second prep file for the same role.
<!--/local-->

## When it is done

1. Offer to draft a story for each gap in the story map.
2. With a date on file, say how many days are left and what to do today.
3. Research on the company itself was thin: offer `job-research`.
