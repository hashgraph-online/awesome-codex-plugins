# The interview

How to build a config with someone who has never seen this skill, is not technical, and is
busy. Nearly half of agencies produce a client report in under 30 minutes; 73% in under an
hour. A long setup gets abandoned, so the default is short and the depth is opt-in.

**Use `AskUserQuestion`** for anything that fits it, real multiple-choice, not questions typed
into prose. It caps at **four options per question and four questions per call**, which two
steps below deliberately work around; follow those workarounds rather than truncating the list.

### One question surface per turn

**Never put a free-text question in prose in the same turn as an `AskUserQuestion` card.** The
card takes the whole of the person's attention, they answer it, and the prose question is
silently dropped: not refused, not deferred, just gone. You will not notice, because the card
comes back full of answers.

A free-text question has two legal shapes:

1. **Inside the card**, as a question whose expected answer is **"Other"**, the tool always
   offers it, so the options become the fallback and the typed answer is the real one. Write the
   question text to invite typing.
2. **On its own turn**, with no card in it.

`purpose` is the field this keeps costing, and it is the field these instructions say **beats
every default when they conflict** (§3, and `report-craft.md`). It is written below in shape 1,
with shape 2 as the recovery when they click an option instead of typing.

Conditional follow-ups are not an exception, but they are not the problem either: "what's the
URL?" only exists once an answer has come back, so it lands on a later turn by construction.
Never hoist one into the turn that carries the card.

**Verify the workspace before asking anything that needs traxy** (SKILL.md Step 2). The
publishing-accounts question fetches the watchlist, so the org check comes first or you risk
building the profile list from the wrong client.

### Which questions actually gate the run

Three, and no others. Everything else has a documented default and **must never hold up work**.

| Question | Status | If unanswered |
|---|---|---|
| The workspace check (Exchange 2) | **GATE** | Stop. A wrong-client report is unrecoverable |
| Publishing profiles (Exchange 4), when a content section is requested | **GATE** | Ask. There is no safe default for whose posts these are |
| Lead scope (Exchange 4) | **GATE** | Ask. Every figure stays right and every claim about them goes false |
| Q1 purpose | not a gate | The preset approximates it. Proceed on the preset |
| Q2 period | not a gate | `last-full-month`, the 69% case |
| Q2b exact window | not a gate | Only exists if Q2 was ambiguous. Resolve to the last complete period |
| Q3 recipient | not a gate | Standard depth |
| Q4 comparison | not a gate | Documented default in `brand-config.md` §6 |
| Q5 hero metric | not a gate | `qualifiedLeads` |
| Q5b density | not a gate | `balanced` |
| Q6 branding, including the website URL and the logo file | not a gate | The report is correct and neutral unbranded. Build with the agency name |

A non-gate that goes unanswered is a default plus one line at handover, never a halt. Both live
stalls were on non-gates: a website URL and a purpose sentence.

---

## Exchanges are groupings of questions, not turn boundaries

**The numbered exchanges below group questions by what they settle. They are not a
stop-and-wait protocol, and reaching the end of one is not permission to produce a turn that
does nothing but ask the next.** A numbered sequence reads like turn-taking, turn-taking reads
like halting, and halting is the failure this warning exists to prevent. `SKILL.md` holds the
rule this file has to obey: a turn that asks a question must also carry a tool call or hand
over a partial result, and a turn containing only questions is a failed turn.

Read the numbering as an ordering of *dependencies*, not of turns. Where two exchanges do not
depend on each other, they belong in the same turn as the work that is already running.

## The short path: the default

Four short exchanges. Identity first, then the workspace check, then scope and
branding in one go, then the one question that needs its own turn.

`AskUserQuestion` caps at **four options per question and four questions per call**, so the
shape below is built to fit it. Where something is free text, ask in an ordinary message
instead of forcing it into options.

---

### Exchange 1: who, and for whom (no tools, plain message)

> "Before I pull anything: what's your agency called, and which client is this report for?"

Two free-text answers. You need both before anything else, because:

- The client's name determines the config path, `./traxy-client-report/{client-slug}.brand.json`
  so you cannot save or find the file without it.
- **You cannot verify the workspace until you know which client they mean.** Checking first and
  asking afterwards means confirming a connection against nothing.

If they only give one, ask for the other. Don't guess an agency name from their email domain.

---

### Exchange 2: verify the workspace (traxy, no question)

Now `traxy_get_workspace_access`, and say it in their terms:

> "The connected traxy workspace has 12,480 visible leads across 14 monitored profiles, is
> that Northwind Labs?"

Wrong client → stop, tell them to switch connections. Right → record `workspaceOrgId` and go on.
Full rules in SKILL.md Step 2.

---

### Exchange 3: scope, then look and branding (**two** `AskUserQuestion` cards, six questions)

Six questions do not fit one card: the tool caps at four per call. So this is two cards, and the
split is fixed here rather than improvised per run.

| | Card | Questions | What it settles |
|---|---|---|---|
| **Card 1** | what the report argues, and who it is for | Q1 purpose · Q2 period · Q3 reader · Q4 comparison | the content |
| **Card 2** | how it reads, and whose it is | Q2b exact window *(only if Q2 was ambiguous)* · Q5 hero metric · Q5b density · Q6 branding | the presentation |

**Count card two before you send card one, then say the shape in one sentence.** The count
varies: Q2b drops when the period was unambiguous, and Q6 drops for any agency that already has
`agency.defaults.json`, so card two is anywhere from two to four questions. Say the real number.

> "Four questions here, then three more on how it looks and how it's branded."

For a returning agency it is often: *"Four here, then two on how it reads. Branding I already
have."*

That sentence is the entire fix for the failure this split exists to prevent. An agency that
answered card one without knowing card two was coming did not simply miss a question; at the
moment they chose, that question **did not exist for them**, so their answers were made without
knowing what else was on the table. When they later looked for the density question they
concluded the skill had never asked it, and about the thing that mattered they were right.
**Nobody minds a second card they were told about. Everybody minds one they were not.**

**Question numbers are stable across the split.** Q5 is Q5 whichever card it lands on, so the
file, the run and the agency can all refer to the same thing.

**Card 2 has four questions or three, never a filler.** Q2b exists only when Q2 came back
ambiguous. If the period was unambiguous, drop that slot and send three. Do not invent a
question to fill the space.

#### The period is settled here. Start pulling.

**The moment the window is known, start the lead pull, in the same turn as the next question.**
Q2 settles it on card 1 unless the answer was ambiguous, in which case Q2b settles it on card 2.
Either way the pull is unblocked well before setup ends.

It is the slowest step in the whole run, and it depends on **nothing else that is still
outstanding**: not purpose, not branding, not density, not the hero metric, not the recipient.
Those shape how the report reads and what goes on the page. They do not change which leads come
back.

So card 2 does not go out on its own. It goes out alongside the pull, and by the time the
answers land, the counts are in hand and the build starts immediately. The same is true of the
purpose recovery turn and of Exchange 4: **the question rides on top of work that is already
running.** A turn that carries only a question, once the period is known, is the stall described
in `SKILL.md`.


---

#### Card 1: what the report argues, and who it is for

**Q1 · What does this report need to prove?** The typed answer is what you are after; the four
options are the fallback. Word the question so typing is the obvious move:

> "What does this report need to prove? Best answer is a couple of sentences in your own
> words, who reads it at {client}, what you need them to walk away believing, anything I
> should keep out. Or pick the closest below."

- *That the retainer is producing pipeline* → `pipeline-defense`
- *That we're building their presence with the right people* → `awareness-and-icp`
- *A quick operational check for an engaged client* → `weekly-ops`
- *A quarterly review for their leadership* → `qbr`

**Do not also ask for the purpose in prose in this turn.** That is the dropped-question failure
above, and `purpose` is the field it costs. The card is the only question surface in this turn.

**If they typed it** (the "Other" answer), store it verbatim as `purpose`, tag it `confirmed`,
and derive the preset from what they wrote rather than asking again.

**If they clicked one of the four**, `purpose` is *not* set, a preset is a category, not a
purpose. Ask for it **on its own turn**, after the card's answers come back and before Exchange
3b, with nothing else in the message:

> "One more, and it shapes the report more than anything else you've told me: in a couple of
> sentences, who reads this at {client} and what do you need them to walk away believing?
> Anything I should keep out?"

If they skip that too, leave `purpose` null, tag it `default`, let the preset govern, and say in
one line at handover that the preset is doing the steering.

`purpose` settles what a preset can only guess: which sections earn their place, how much depth,
what the opening paragraph leads on, what to leave out. Re-read it every run. When it conflicts
with a default, **it wins**, which is exactly why it must not be the question that gets
swallowed.

**Q2 · What period?** Four options, because that is the tool's limit: **last full month** (the
69% case), **last 30 days**, **last quarter**, **month-to-date**. The tool's automatic "Other"
takes a custom range as free text, parse it into explicit dates.

Anything `*-to-date` gets one line back: an unfinished period compared against a complete one
always reads as a decline, so you'll either compare like-for-like elapsed windows or report the
last complete period, their call.

**If the answer is ambiguous, do not resolve it yourself, carry it to Q2b on card two.**
"Last quarter" is the common one: it can mean the last complete calendar quarter, the trailing
three months, or the current quarter so far, and those are three different reports. A typed
custom range that parses cleanly is not ambiguous, and neither is "last full month".

**Q3 · Who receives it?** Identity only, not what they do with it. What happens after it
lands is their business, and the agency can't answer it reliably anyway.

- *Our day-to-day contact* → they have the context; standard depth
- *Someone senior at the client, leadership, the budget holder* → less context and less time;
  tighten page one, cut supporting depth
- *A few people at the client* → assume mixed context; lead clearly, define terms on first use
- *Internal, just us* → drop the client-facing framing; denser is fine and the notes can be
  blunter

This calibrates **depth and assumed context, nothing else.** Don't infer anything about
forwarding, meetings, or what the reader will do next.

**Do not try to skip this based on Q1.** Q1 and Q3 ride the same card, so Q1's answer does not
exist yet when the card is built; the old instruction to drop Q3 for the quarterly-review answer
was unexecutable here. Always ask it. If Q1 then comes back as the quarterly review and Q3 says
day-to-day contact, the purpose text and Q1 win on depth, and you say so in one line rather than
re-asking.

**Q4 · Compare to last month, or just report this one?**

- *Show the comparison* → `period.comparison: true`. Tiles carry a delta under each number
  (`−31.5% vs 330 in June`), and the "what moved" chart appears.
- *Just this month* → `period.comparison: false`. **No percentage change appears anywhere in
  the report**: no deltas on tiles, no change chart, no prior-period columns in tables. Every
  figure stands on its own.

Say the trade in one line: a comparison shows momentum but commits to showing every direction;
this-month-only reads cleaner and never invites the question. Both are legitimate, it's their
client and their call.

Also worth knowing (say it only if they hesitate): with comparison off, the prior period is
never queried, so the report generates noticeably faster.

---

#### Card 2: how it reads, and whose it is

Send it straight after card one comes back, with the one-line bridge you promised:

> "Last three: how you want it to read, and how it's branded."

**One exception to "straight after":** if Q1 came back as a preset click rather than typed text,
the purpose question takes its own turn first (see Q1). Card two follows that. Do not fold the
purpose question into card two as a fifth question, and do not attach it as prose to either
card. That is the dropped-question failure, and purpose is the field it costs.

**Q2b · Which window did you mean?**, **only when Q2 was ambiguous.** Options are the readings
of what they said, with the dates spelled out so the choice is concrete, for example for "last
quarter": *1 April to 30 June* · *the last three months, 1 June to 31 August* · *this quarter so
far, 1 July to date*. Resolve to explicit `dateFrom`/`dateTo`. **Drop this question entirely
when Q2 was unambiguous** and send three questions rather than padding to four.

**Q5 · The big number.**

*"What's the one number you want at the top of every report?"*, qualified leads · meetings
booked · companies reached · total since we started. Held constant across periods; a headline
that moves month to month reads as fishing. Store as `heroMetric`.

**Q5b · How it should read.**

*"Should the report lean on charts, or on detailed numbers?"*, say what each actually gives
them, not just an adjective:

| Option | What they get | `report.density` |
|---|---|---|
| **Charts and visuals** | Trends and breakdowns drawn as graphics; tables kept short | `visual` |
| **Tables and numbers** | Full figures in tables, no charts | `data` |
| **A balance of both** | Headline numbers as visuals, supporting detail in tables below | `balanced` |

Default to **a balance**. Agencies know their client's reading style, ask rather than guess,
but don't make them think hard about it either.

**Q6 · Branding**, **skip this entire question if `./traxy-client-report/agency.defaults.json`
already exists.** The agency's identity is the same on every client report; asking a second
time is the fastest way to look like you weren't paying attention. Instead say in one line:
"Using your Windmill Growth branding, tell me if this client needs something different."

On a first run only, options: *I'll give you our website* / *I'll send a logo file* / *Just our
name is fine* / *Skip it for now*.

**The website answer needs a follow-up, ask for the URL** on the turn *after* the card comes
back, never alongside it. The option is a choice, not the value:

> "Great, what's the URL? I'll pull your colors and logo and show you what I get before
> using anything."

Then follow `branding.md` §1 and **show the swatches (and the tagline) before writing
anything**. The extractor proposes their positioning line from the site; it goes under their
mark in the masthead, so confirm you have the right one. If they skip branding entirely, ask
for the tagline alone in one line. It is the cheapest thing that makes the report look theirs. Same for the
logo answer: ask them to attach the file, and say you'll fall back to the name if it can't be
read. Don't wait on it, if the file doesn't arrive, build with the name and offer to re-run
with the logo later.

Write whatever they confirm to `agency.defaults.json`, not the client file, and tell them it
will be reused for every client from now on. The report is correct and neutral unbranded, so
"skip" is a real answer, not a failure.

---

### Exchange 3b: sections, if they want to choose

After the preset, offer once: *"That gives you {n} sections, want to see the full list and
pick, or start there and adjust after you've seen one?"*

Most will take the default, which is why the preset exists. If they want the list, show it
grouped by argument (§ "Going deeper") with the one-line "argues" for each, an agency choosing
sections is really choosing arguments.

Mention that the how-to-read notes ship as a **separate document** by default, not inside the
client's report, and can be folded in or dropped entirely.

---

### Exchange 3c: where the finished report gets emailed

Three asks, in this order. Each is separate on purpose: the third changes what the email is,
so it must never be answered by accident. All three want an address, so all three are prose
**no card in this exchange**, and therefore nothing here can swallow the others.

**1 · Your address.** Ask directly. Do not infer the connected account or recipients, so the
authenticated address cannot be read, and trawling their sent mail to infer it would mean
reading their inbox for no good reason. Offer `agency.contactEmail` from onboarding so it is a
confirm, not a retype:

> "Once a report is built I can email it to you. I'll use bens@traxy.ai, right address?"

**2 · Anyone else at their agency.**

> "Anyone else at your agency who should get it, an account manager, whoever covers for you?"

→ `delivery.cc`.

**3 · Their client, asked separately and explicitly.** Do not fold this into question 2, and
never infer it from a config value.

> "And do you want your client on this email too? If so it stops being an internal copy, I'd
> prepare it as a draft in your Gmail so you can add a note and send it yourself, rather than
> it going out automatically."

→ `delivery.clientRecipients`. Empty by default.

**Why the third question is separate.** Answering "anyone else?" with a client address in good
faith would silently turn an internal copy into a client-facing send. Asking it on its own means
the agency chooses it knowing what changes, which is their call to make about their own client.

**4 · A link, offered once and only if this session can publish one.** The email carries a note
and never the report itself, so if they want to open it from their phone or forward it without
a file, a link is how. Say what it is before they answer.

> "The email will point you to the files rather than carrying them. If it's useful I can also
> put the report on a private page with a link, so you can open it anywhere or forward the link
> instead of the file. It's private to you until you share it, and it does name the individual
> leads, so it's yours to decide."

→ `delivery.publishLink`. `false` by default. If they decline, the files in the chat and their
folder are the delivery, which is the normal case and needs no apology.

Write all three to `agency.defaults.json`, except `clientRecipients`, which belongs in the
**client's** file since it differs per client.

Say why the email is worth having, once: it matters most for scheduled runs, which otherwise
generate a report into a session nobody opens.

---

### Exchange 4: which accounts does the client post from?

The one question you cannot skip, and the one that needs its own turn.

Call `traxy_list_watchlist_profiles`. **A real watchlist runs to dozens of profiles and will
not fit `AskUserQuestion`'s four options**, so present it as a numbered list in an ordinary
message and take numbers back as free text:

> Which of these does Northwind Labs post from? Reply with the numbers.
>
> **Tagged as teammates**
>   1. Jane Doe, Head of Growth, Acme, TEAMMATE
>   2. Sam Okafor, Founder, Acme, TEAMMATE
> **Tagged as competitors**
>   3. Alex Rivera, CEO, Rival Co, COMPETITOR *(company field says Acme)*
> **Other**
>   4. Priya Anand, Consultant, CUSTOM · ⚠ paused, not syncing

Group by `profileType`; one line each with name, headline, company and type. **Flag any row
whose `selectedCompany` disagrees with its type or headline**. Those are the mislabels worth
their attention. Mark `state: "PAUSED"` profiles: they have stopped syncing and will
under-report if selected.

Do **not** pre-filter to `TEAMMATE`, and do not offer "all teammates" as a shortcut. In a live
workspace, `TEAMMATE` included the agency's own staff, and a `COMPETITOR`-tagged profile
carried the workspace owner's company as its `selectedCompany`. Guessing here silently credits
a competitor's posting volume to the client, and nothing in the finished report would show it.

Use `AskUserQuestion` multi-select only when four or fewer profiles are plausible candidates.

Write the result to `selection.publishingProfiles` with `confirmed: true`. Until that is set,
content sections are omitted rather than guessed.

**Then ask the scope question, in the same turn.** It has no default and it decides what the
report is allowed to claim:

> "And should the lead numbers count only people who engaged with {client}'s own posts, or
> everyone who came out of the program across all the accounts we monitor for them?"

- *Only their own posts* → `selection.leads.scope: "own-posts"`
- *Everyone across the monitored set* → `selection.leads.scope: "all-monitored"`

Most lead-finding programs are `all-monitored`, and that is fine. It changes how page one is
written, not whether the leads count: under `all-monitored` the report leads with the program
rather than their content, and states the split between the two. Say that in one line so the
choice is informed rather than a coin flip.

---

Then: write **both** files, `agency.defaults.json` if it didn't exist, and
`{client-slug}.brand.json`: show them, invite corrections, and say where they are and which is
which. Make the split explicit: "your branding lives in the first one and applies to every
client; this client's settings live in the second."

**On a re-run, or a second client:** state what you loaded and inherited in one line, then go.
No interview beyond the client name, the workspace check, and the publishing accounts.

**Cadence and the `pipelineScenario` opt-in come later**, after they have seen a report they
like. See §4.

## Going deeper

Show the full catalog when they ask, answer Q1 ambiguously, say "I'm not sure what's
available", or ask to change an existing report.

Present sections grouped by the argument they make, not alphabetically:

**Proof of outcome**: `bookedMeetings` (when available), `qualifiedLeads`, `hotLeads`,
`leadHandoff`, `pipelineScenario`
**Proof of relevance**, `namedAccounts`, `audience`
**Proof of work**, `contentPerformance`, `coverage`
**The narrative**: `executiveSummary`, `carryForward`, `programToDate`, `changeChart`,
`recommendation`, `diagnosis`, `methodology`

For each, give the one-line "argues" from `section-catalog.md`. An agency choosing sections
is really choosing arguments; naming the argument makes the choice fast.

Flag four things while they choose:

- **If they ask how to show value, point at `programToDate`.** Cumulative reach since the
  program began: it only rises, needs no input, and is the strongest renewal argument
  available. Do **not** offer goal tracking or a cost-per-lead figure: both create something
  the agency can fall short of in a document they produced themselves (`report-craft.md` §8b).
  `pipelineScenario` is available if they want it, and it is the one section that needs a
  deliberate yes, see below.
- `coverage` shrinks automatically in a down month, on purpose.
- `funnel` needs three stages with data; sparklines need three periods of history, so early
  reports won't have them.
- `methodology` can't be removed. Offer to shorten it instead.

**The `pipelineScenario` opt-in.** Offered once, at the end of the first run, alongside the
cadence question in §4, **not** during setup. They should have seen a real report before
deciding whether to add a forecast to it. Never enable it later just because inputs turned up.
Say what it is and what it costs, in plain terms:

> "I can add a projected-pipeline estimate. It needs your client's average deal value and
> close rate, it renders as a clearly labeled range rather than a measured figure, and next
> month's report will compare it against what actually happened. Some agencies want that;
> some would rather not put a forecast in front of a client. Your call, it's off by default."

If yes, record `pipelineInputs.optedIn: true` with who chose it. If they hesitate, point at
`programToDate` and move on. Do not talk anyone into this.

**Density.** Already asked in Exchange 3, don't ask again. If they're revisiting the
catalog and want to change it: *tables and numbers* (`data`), *a balance* (`balanced`), or
*charts and visuals* (`visual`). It changes how much of the page is charts versus numbers,
never which figures appear.

---

## 2. Presets

### `pipeline-defense`: the default
For the renewal conversation. Leads with outcome.

`executiveSummary, carryForward, headlines, funnel, changeChart, bookedMeetings,
qualifiedLeads, hotLeads, namedAccounts, leadHandoff, recommendation, methodology`

### `awareness-and-icp`
For an earlier-stage program where meetings are thin but the right people are arriving.

`executiveSummary, headlines, changeChart, namedAccounts, audience, qualifiedLeads, hotLeads,
contentPerformance, recommendation, methodology`

### `weekly-ops`
Short, for an engaged contact who wants the week's movement. No narrative overhead.

`headlines, hotLeads, namedAccounts, leadHandoff, methodology`

### `qbr`
Quarterly, for leadership. Trajectory over snapshot. The only preset where an upsell belongs.

`executiveSummary, carryForward, headlines, funnel, changeChart, bookedMeetings,
qualifiedLeads, namedAccounts, audience, contentPerformance, coverage, programToDate,
recommendation, methodology`

(`pipelineScenario` is deliberately not here, it needs inputs most agencies lack and would
usually omit. Add it only when they say they have the client's deal value and close rate.)

Sets `period.mode: "qbr"` and a quarter-length window.

---

## 3. Resolving what they said into config

**Profile names → ids.** `traxy_list_watchlist_profiles`, then map. If a name matches nothing
or matches more than one, **ask**, never guess, never silently drop. A dropped profile
shrinks every content figure with no visible trace.

**Color.** Accept `#1F3A5F`, `1F3A5F`, `rgb(…)`, or a plain word. Run the contrast check in
`brand-config.md` §4 and tell them in one line if you moved the color off text.

**Logo.** Base64-inline it. If unreadable, fall back to the agency name and **say so**, a
broken image on a client deliverable is worse than no image.

**Everything unasked takes its documented default.** A config with only an agency name must
still produce a correct report.

---

## 4. After the first report: cadence, and the one optional extra

Both of these come after they've seen a report they like, never during setup.

**Cadence.** If `delivery.emailToAgency` is on, this is the moment it earns its place, say
that a scheduled run reaches them by email rather than sitting in a session they'd have to
remember to open. The email points at the files, and at the link when `publishLink` is
on. If Gmail isn't connected wherever the task runs, it can't email; warn them.


> "Want this to run on a schedule? Monthly is what most agencies do, it'd generate on the
> 1st and be ready to review and forward in your connected assistant."

If yes, use a persistent scheduler supported by the current host, only after an explicit
request. If unavailable, explain the limitation and provide a reusable prompt. Do not
assume a scheduler tool name or create session-local cron jobs.

State the limits without being asked:

- It generates the report; **it does not email their client.**
- It only fires where the task runs.
- True unattended delivery straight to a client is a traxy-side scheduler, they should ask
  traxy for it.

Pin the config path and the client `workspaceOrgId` in the task prompt. A recurring task
reporting on the wrong client is the worst failure this skill has.

---

## 5. Re-runs and additional clients

**Check `./traxy-report/` too before deciding there is no file.** That was the folder's old
name, and a config sitting there is a real config from a real setup, not a first run.

**What licenses the short path is the file, not the knowledge.** `agency.defaults.json` exists
on disk, and it was written from answers this agency gave. That is the whole permission. It is
**not** licensed by the answers merely being known: from memory, from an earlier transcript,
from another client's config, or from a report you can see. **With no file, this is a first run,
whatever else is available.** See `SKILL.md` Step 1.

**Same client again:** the client's own config file is on disk. Say in one line what you
loaded (agency, client, period, section count) and go. No interview. Confirm the period,
since it moves.

**A new client for an existing agency:** `agency.defaults.json` is on disk, so their identity,
branding and theme are settled and inherited. Only three things are unknown, the client's name,
whether the connected workspace is theirs, and which profiles that client posts from. Ask those,
inherit the rest, and say you did. This is the path an agency walks most often; it should feel
like three questions, not a setup wizard. Confirm the period each time, since it moves:
"reporting on September, comparing against August, right?"

Anything you happen to know about this new client from another source is a **default inside a
question**, never an answer on their behalf. Every field written for the new client is tagged
`confirmed` or `default` in `_provenance`, and the `default` ones are named in one line when you
hand the report over.

Upsert verified headline figures in `carryForward.history` before finishing using the
workspace/cohort/metric-definition/date-window identity in `brand-config.md` §11. A rerun
replaces that period's effective entry; it does not add another period. Only three distinct,
verified, non-overlapping periods in one series can unlock the program-to-date view.
Keep revision history separate from the entries used in charts and totals.

Offer the catalog again only if they ask to change something, or if a section they've
enabled has newly become available (`bookedMeetings` is the one to watch: when the API starts
exposing meetings, tell them it can now be turned on).
