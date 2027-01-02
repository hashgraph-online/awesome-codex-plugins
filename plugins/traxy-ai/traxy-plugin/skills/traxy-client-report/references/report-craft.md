# Report craft

What makes this document work on the person who decides whether to renew. Several of these
rules are counter-intuitive and one of them is the reverse of what agencies usually do.

---

## 1. Write for the person who isn't in the room

The day-to-day contact is not the decisive reader. The decisive reader is their superior,
who sees this out of context, for about ninety seconds, in a budget meeting the agency will
never attend. The two largest self-reported causes of agency churn, budget cuts (42%) and
client-side internal changes (37%), are both decided in rooms the agency isn't in.

So the report's real job is **arming your champion for a meeting you won't attend.**

- Page one must stand alone. Verdict in plain language, not a dashboard header.
- One hero figure, and it must be the number that answers "was this worth it."
- Always generate a **champion summary**: three lines the contact can paste into an email.

  **This is handed to the agency in chat, never printed in the report**, so it costs the client
  nothing and needs no question at setup. Generate it whenever the report is going to anyone at
  the client; skip it only when the audience is internal. Whether the agency uses it is their
  call, do not ask, and do not infer from the audience answer whether forwarding will happen.

## 2. State facts. Never grade the agency.

The report is a record of what the program produced. **It is not a scorecard on the agency that
made it, and it never writes an evaluation of their performance.**

This is the most important rule in this file, and it is easy to violate by accident, because
period-over-period language slides into judgment without anyone deciding it should.

**Never write, in any section:**

- "July was a step back" · "a disappointing month" · "underperformed" · "weaker than"
- "down 31% from June" **in the hero or the opening summary**
- any sentence whose subject is the period and whose verb passes judgment on it

An agency does not send their client a document that argues against them. If the numbers
require explanation, that explanation is **the agency's own words** (`diagnosis`), added
deliberately, never prose the generator wrote on their behalf.

**Instead, lead with what exists.** Absolute achievement, in the client's terms:

- ❌ "226 qualified leads identified, down 31% from 330 in June"
- ✅ "226 qualified leads, across 224 companies"
- ✅ "1,847 qualified leads since we started"

Both are true. Only one reads as a report rather than a confession.

### Where comparison is still allowed

Period-over-period figures live **in the tables**, plainly and without adjectives, a column
headed "Last month" next to one headed "This month". A reader who wants the comparison finds
it; nobody has it announced at them as a verdict.

What is never permitted: **inventing a rise, hiding a figure the agency chose to show, or
changing which metric is the headline between periods to whichever looks best.** The report
does not editorialise against the agency, and it does not lie for them either. Those are
compatible, a factual record simply has no opinion.

## 2b. The hero metric is the agency's choice

One number, chosen by the agency at setup and held constant (`heroMetric` in the config).
Constancy matters as much as the choice: a headline that changes month to month tells a client
the agency is fishing.

Good hero metrics, all absolute, none capable of reading as a failure:

| Choice | Reads as |
|---|---|
| `qualifiedLeads` | "226 qualified leads, across 224 companies" |
| `meetingsBooked` | "9 meetings booked from LinkedIn engagement" |
| `namedAccounts` | "224 companies engaged with your content" |
| `programToDate` | A verified cumulative count over the explicitly covered dates |
| `peopleReached` | "4,180 people from your target market engaged" |

The subtitle under the hero carries **scale or context, never a delta.** "across 224 companies"
not "down 31%".

Use `programToDate` only after three distinct, verified, non-overlapping periods in the
same series satisfy `brand-config.md` §11. Reruns replace a period, and corrections can
lower totals. Do not sum per-period unique accounts or people without cross-period deduplication.

## 2c. The opening paragraph: the formula

**Read `selection.leads.scope` first. The formula branches on it, and using the wrong branch
produces a report where every figure is accurate and every claim about them is false.**

### Under `own-posts` scope

> **Your content drove {N} qualified leads in {Month} from {M} companies.** They're people who
> engaged with your posts and match the buyer profile you're targeting. **The average match was
> {P}%**, scored on {the criteria, named}.

### Under `all-monitored` scope

The leads did not come from the client's posts, so the copy cannot say they did. Lead with what
the program actually did, then give the split:

> **{N} qualified leads came out of the program in {Month}, across {M} companies.** They're
> people active in your market who match the buyer profile you're targeting: **{a} engaged with
> your own posts and {b} engaged elsewhere in the conversations we monitor for you.** The
> average match was {P}%, scored on {the criteria, named}.

**The split is required, not optional.** Two queries produce it: the same count run unscoped,
then run again with `monitoredProfileIds` set to `publishingProfiles.ids`. Reaching people
across a market who never touched the client's own posts is a real result and a good one. What
destroys the report is implying they came from the client's content.

### The claim that broke this

An earlier version of this file defended "your content drove" on the grounds that *"a qualified
lead in this system is, by definition, someone who engaged with that content."* **That is false
under `all-monitored` scope, which is the common case.** The definitional shortcut was the
error, and it let a report ship claiming 226 leads came from a client's content when 3 had.

Never reason from what a metric is called. Check what was actually queried.

### "Drove" is allowed only under `own-posts`

`data-honesty.md` §3 bans currency attribution and credit-share. Under `own-posts` scope,
"your content drove 226 qualified leads" survives that ban because the causal link is in how
the number was built.

Under `all-monitored` it does not survive, and no rewording rescues it: "your content drove"
about leads sourced from competitor posts is a false causal claim regardless of phrasing. Use
the second formula.

### Length

**Two figures beyond the hero, maximum, except the split, which always earns its place.**
Everything else belongs in the sections. If a sentence needs a semicolon to fit another number,
cut the number.

## 2c-i. Naming the match criteria: pull them, don't guess

Call `traxy_get_active_icp` and name the dimensions **that client actually has configured**.
Never write a generic list; different clients score on different things.

The response carries `people.{jobTitles, departments, industries, locations, seniorities}` and
`company.{companySizes, revenueRanges, industries, locations, fundingStages, keywords}`. Name
the populated ones, in plain words, in this order: job title, seniority, department, company
size, industry, revenue, funding stage, location. Cap at six, past that it reads as a list, not
a sentence.

**Translate the raw values.** They are enum constants and must never reach a client:

| Raw | Write |
|---|---|
| `SIZE_11_50` · `SIZE_201_500` · `SIZE_501_1000` | 11–50 · 201–500 · 501–1,000 people |
| `REV_1_5M` · `REV_50_200M` | $1–5M · $50–200M revenue |
| `Series_C_plus` · `Private_Company` | Series C or later · privately held |
| `Revenue_Operations` · `Founder_Executive` | Revenue Operations · founders and executives |
| `CXO` | C-level |

**Optionally, a fourth sentence naming the profile concretely**, worth it when the client is
senior or sceptical, because it shows the targeting is genuinely theirs:

> "That profile is VP and above in sales, marketing or revenue operations, at 11–500 person
> software and IT services companies across North America, Europe and Israel."

Use the top two or three values per dimension, not all eleven job titles. If the ICP call fails,
drop sentence three's criteria clause rather than inventing one, "the average match was 82%"
alone is still true.

## 2c-ii. No em dashes in anything the client reads

**The em dash (—) does not appear in the report, the how-to-read document, the champion
summary, or the email body.** It is the most recognizable tell that a document was machine
written, and this one carries an agency's name.

**Do not swap the character for a hyphen.** That leaves the same sentence shape, which is half
the tell. Rewrite instead, and there is almost always a better construction hiding underneath:

| Instead of | Write |
|---|---|
| "226 leads, up from 180" | "226 leads, up from 180" |
| "Volume rose, engagement fell" | "Volume rose. Engagement fell." |
| "Three accounts converted, Sierra, Plaid and Loop" | "Three accounts converted: Sierra, Plaid and Loop" |
| "The strongest month so far, by some margin" | "The strongest month so far, by some margin" |
| "This estimate, built on your inputs, is not measured" | "This estimate is built on your inputs and is not measured" |

A comma, a full stop, a colon, or a pair of parentheses covers every case. If a sentence needs
an em dash to work, it is usually trying to hold two thoughts and should be two sentences.

**En dashes in numeric ranges are fine** and are not a tell: "11-50 people", "1 - 31 July". This
rule is about the em dash used as punctuation mid-sentence.

Adjacent tells worth avoiding for the same reason, since removing only the dashes leaves the
rest of the fingerprint: opening a sentence with "Notably," or "Importantly,"; the "It's not
just X, it's Y" construction; "delve", "leverage" as a verb, "robust", "seamless"; and closing a
section with a summarizing sentence that adds nothing.

**Check before delivery.** Grep the finished file for the character. The template's own
instruction comment is stripped at build time and does not count.

## 2d. Write for someone who has never used traxy

**The client does not have a traxy login and does not know the vocabulary.** Every internal
term is either translated or explained on first use.

| Never print | Write instead |
|---|---|
| "Priority tier" / "PRIORITY" | "strongest matches", or explain: "our top scoring band" |
| "Qualified lead" (unexplained) | "qualified lead, someone who engaged and matches the profile you're targeting" (explain once, then use freely) |
| "ICP match 82%" | "82% match to your ideal customer profile", expand the acronym on first use |
| "NURTURE / UNQUALIFIED" | omit entirely; these are internal scoring bands |
| "monitored profiles" | "the accounts we track for you" |
| "engagement signals" | "likes, comments and reposts" |
| "watchlist" | never appears in a client report |
| "measured / reported / modeled" chips | keep, but the provenance key in `methodology` explains them in plain words |

The test: **could the client's CFO read a sentence cold and know what it means?** If it needs
traxy knowledge, rewrite it.

## 3. Named accounts beat counts

This is the single strongest move available with traxy's data. A list of twelve recognizable
company names does work that "4,200 impressions" cannot: it converts an abstract activity
metric into something the client recognizes, can verify, and can act on. Report **which**
ICP-fit companies engaged, which are new this period, and which are engaging repeatedly.

Rank by conversion, not only volume. Six people engaged with four qualified beats eighteen with
one, and the default volume ranking hides exactly that.

**And check what the top row actually is before leading with it.** Under `all-monitored` scope
the highest-volume account is often a monitored competitor whose own staff engaged with their
own post. Sorted to the top under a qualified-lead hero it reads as a company in market, and it
is not one. Say so in the note or drop the row. A list of recognizable names does powerful work,
which is exactly why a wrong name in it does damage.

## 4. Every number carries a baseline

No standalone figures anywhere. Prior period at minimum; program-to-date cumulative where it
exists. A number without a baseline gives the reader nothing to judge, and "missing
baselines" is a named failure mode in agency-churn analysis.

## 5. Lock the schema across periods

Never silently change a metric definition, reorder core sections, or add or drop a headline
metric between months. When something must change, label the change in the report.

The mechanism matters: when a client finds one number they can't reconcile against last
month, confidence drops in *all* the numbers. Structural consistency is doing more work than
any individual metric.

## 6. Show the work: but gate it on the outcome

This is the counter-intuitive one, and it comes from the strongest experimental evidence in
this space.

Buell & Norton's *labor illusion* work (Management Science, five experiments) found that
making effort visible **raises perceived value with outcomes held identical**, 4.96 to 5.36
on a 7-point scale, and 62–63% of subjects preferred a slower service that showed its work.
That supports a visible effort section: profiles monitored, posts scanned, leads screened
out, collection rate.

**But the same research found the effect reverses on a bad outcome.** Transparency into
effort followed by an unfavorable result scored *significantly worse* than an opaque
service. Piling on activity evidence during a bad month actively backfires.

Therefore:

- Period result is flat or up → render the coverage/effort section in full.
- Period result is **down** → shrink it to a single line, or omit it. Do not compensate for a
  bad month by showing how hard everyone worked. It reads as excuse-making and it measurably
  lowers perceived value.

The generator makes this decision automatically from the headline delta; `config.options.
effortSectionPolicy` can override it to `always` or `never`, but the default is `auto`.

## 7. Two modes, not one length setting

**`monthly`**, what happened, and what we're changing. Metrics, named accounts, one
recommendation. No sales asks. This is the 69% case.

**`qbr`**: trajectory over quarters, cumulative account coverage, what was learned, what was
blocked, and a forward recommendation. Senior stakeholders are present for this one and not
for the monthly. **The upsell surface belongs here and only here.** A monthly report carrying
a sales ask reads as billing, not reporting.

## 8. Down periods: detection, and what to do about them

An agency with no template for a bad month delays the report or omits it, which is the worst
outcome available. So detection is mechanical and the response is prepared.

### 8.0 Skip all of this when `period.comparison` is false

With no prior window there is no up or down. Do not classify, do not warn, do not insert a
diagnosis, and render `coverage` at full size. The whole of §8 assumes a comparison the agency
asked for.

### 8.1 Pick the headline metric

First available of: **meetings booked → qualified + priority leads → qualified leads.**
Everything below judges that one metric. Announce which one you used.

### 8.2 Classify

| Condition | Class |
|---|---|
| delta > +5% | `up` |
| −5% to +5% | `flat` |
| delta < −5% | `down` |

**Small-base guard.** If the prior value is under 5, do not print a percentage, 2 → 1 is
"−50%" and means almost nothing. Report the absolute change and say the base is small.
Percentages on tiny bases are the most common way a good month reads as a catastrophe.

### 8.3 The partial-period guard: check this first

**A period the data does not fully cover, compared against one it does, is always "down".** This
is the single largest cause of a spurious bad month, and it is entirely an artifact.

**Do not test this against the calendar.** Checking that `dateTo` is not in the future was the
original rule and it is not executable, because it misses the case that actually occurs: the
window has ended, the calendar says the month is complete, and the *data* stops days early.
Ingestion lag, a paused sync and a quiet weekend all produce it.

**Derive coverage from the data, then match the comparison window to it.** Two extra values,
taken from the same paginated pull the counts came from:

- the earliest `createdAt` in the window
- the latest `createdAt` in the window

Those two dates are the period the report can actually speak for. Compare them against
`dateFrom` and `dateTo`:

1. **Both inside by less than a day**: full coverage. Classify normally.
2. **The last record lands materially before `dateTo`**: the window is short. Cut the reported
   period back to the covered days, cut the prior window to the *same number of elapsed days*,
   and label the comparison with the real dates.
3. **The first record lands materially after `dateFrom`**: the same treatment at the other end,
   and worth telling the agency, because it usually means the sync was down.

This is not a rounding exercise. In a live run the leads stopped two days before the window
closed, and those two dead days dragged a like-for-like **+27% against July 1–29** down into a
misleading **+16% against a full July**, from exactly the same data. The corrected figure was
both more accurate and better news.

Also still verify the current and prior windows are the same length, and that a calendar-month
report is not being run before the month ends.

**When coverage is short: do not classify, and do not print the comparison as-is.** Either
report on the last complete period, or compare like-for-like elapsed windows and label the
period with the dates the data actually covers. Tell the agency which you did, and put the real
covered range in the methodology companion. Never let an agency send a client a "down" month
that is only down because the data stopped early.

### 8.4 A `down` classification changes NOTHING in the client's copy

**The report reads the same whether the period was up or down.** No "step back", no delta in the
hero, no editorial. Classification exists to tell **the agency**, privately, in chat, never to
change the tone of a document they are about to put their name on.

The only thing that can appear in the report about a soft period is text **the agency wrote
themselves** (`diagnosis`), and only if they chose to add it. If they decline, the report simply
reports the period's figures without comment, which is not dishonest, a factual record is
allowed to have no opinion.

### 8.4b What to tell the agency: alongside the finished report, not instead of it

**This is a note, not a gate.** Since a down classification changes nothing in the client's
copy (§8.4), there is nothing here for the agency to decide before the report can be built
so build it, hand it over, and say this in a couple of lines with the file. Never pause the run
to deliver it.

Keep it brief and in their terms. Do not recite the reasoning behind any of it:

1. **Which metric is down**, by how much, and against which window.
2. **What is still up.** Down months are rarely down on everything, and the other movements
   are real, not spin.
3. **Program-to-date position**, if `carryForward.history` has three verified, distinct,
   non-overlapping periods in one series under `brand-config.md` §11. A weak
   month inside a rising quarter is a different fact from a declining program, and the
   cumulative view is the honest way to show it.
4. **What the report will do**: insert the `diagnosis` section, shrink `coverage` (§6), and
   and offer them two fields to add, offered after the report exists, not required before it.
5. **What they can do now that they have it**: add a diagnosis in their own words and
   regenerate, change the comparison window, or send as-is. Offered after the file exists
   never a menu they have to answer before you will build anything.

### 8.5 The down-month report requires two agency-authored fields

- **Diagnosis**: what happened, one paragraph.
- **Corrective action**: what specifically changes next period.

**Never invent a diagnosis.** But do not block on getting one either: build and deliver the
report without the section, then offer it, "want to add a line on what happened and what
changes? I'll drop it in." A finished report they can improve beats a stalled run waiting for
prose they haven't written yet.

### 8.6 Reframing: the line

Some reframing is legitimate and makes the report *more* accurate, not less:

- **Permitted:** program-to-date cumulative alongside the period figure; naming leading
  indicators that rose; using a comparison window the agency deliberately chose **and the
  report states**; noting a small base; correcting a partial-period artifact.
- **Not permitted:** silently selecting whichever window flatters; dropping a metric because it
  fell; changing the headline metric between periods to whichever looks best; quietly widening
  a filter.

The test is simple. **Every framing choice is stated in the report.** A client who later learns
the comparison window was chosen to flatter them stops believing every number in every report
that came before it, and that costs the agency the account far more reliably than one bad
month ever would. Consistency is the asset; §5 exists for the same reason.

## 8b. Never create a commitment the agency can fail against

traxy is an add-on that makes an agency's existing work visible. It is not the yardstick the
agency is measured by, and the report must not quietly turn it into one.

So the report contains **no targets, no fees, and no forecasts presented as promises.**

- **No goal or target tracking.** A target is a promise. An agency that had no need to make one
  now has a scoreboard it can lose on, in a document it produced itself. All downside.
- **No agency fee, and nothing derived from it.** No cost per lead, no cost per meeting, no
  ROI multiple. Naming the retainer invites the client into cost-benefit arithmetic mid-report
  a negotiation the agency did not ask for and cannot control the answer to.
- **No projection the client can hold them to later.** A forecast becomes a commitment the
  moment a client remembers it.

What the report does instead: shows what happened, what it accumulated (`programToDate`), who
it reached by name, and what the agency plans next in its own words. Every one of those is
either a fact or the agency's own voluntary statement. None of them can be missed.

**The one exception is `pipelineScenario`, and it proves the rule.** It is a forecast, so it
*can* be fallen short of, which is why it requires an explicit setup-time opt-in
(`pipelineInputs.optedIn`), why supplying the numbers is not treated as consent, and why the
agency is told before enabling it that next period's report will reconcile the estimate
against actuals. The distinction is not "no risk" but **no risk the agency did not knowingly
choose**. Nothing else in the report gets to make that trade, and nothing gets to make it
silently.

This principle has been reached three separate times by deletion, cost-per-meeting, then
goals, then targets generally. If a future change proposes any metric the agency could fall
short of *without having chosen it*, that is the same mistake wearing a new name.

## 9. Recommendations carry forward

This is the gap nobody in the reporting-tool market fills, and it is cheap for us.

Each report carries a **"last period we said we would…"** block: the prior recommendation,
and what happened. `config.carryForward` holds the previous period's recommendation and any
modeled estimate awaiting reconciliation.

The effect is that the report stops being twelve disconnected snapshots and becomes a
continuous argument that the agency is running a program. That is the thing a renewal
conversation actually needs.

## 10. Data freshness is on the report

Print "data current as of {timestamp}", and check sync state before generating. If monitored
profiles have stale syncs or the collection rate has dropped, **warn the agency before they
send it**. Silently shipping a client a report built on broken collection is this market's
unaddressed fear and it is trivially cheap for us to prevent.

## 11. Section commentary

Every section accepts an optional agency-authored note that renders inline. Agencies need to
explain a specific number in their own voice. Do not generate this text and present it as
theirs, offer a draft and let them edit.

## 12. Length

One to two pages of substance beats six of widgets. Nearly half of agencies produce a client
report in under 30 minutes and 73% in under an hour: defaults must be right, because almost
nobody is composing. If a section is not carrying an argument, cut it.

---

## Sources

- AgencyAnalytics 2026 Agency Benchmarks, n=494 (churn causes, cadence, delivery preference,
  what clients want, time-per-report). Agency self-report, treat churn attribution as
  directionally useful, not neutral.
- Buell & Norton, "The Labor Illusion," *Management Science* 57(9), effort visibility, and
  its reversal on bad outcomes.
- Vendasta churn study, 100k+ accounts, engagement frequency and retention.
- Jepto, client-reporting disconnect: vocabulary mismatch, missing baselines, schema drift.
