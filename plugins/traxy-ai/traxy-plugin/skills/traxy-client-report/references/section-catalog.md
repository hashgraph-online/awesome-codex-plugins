# Section catalog

Every section: what it argues, its tool calls, its provenance tier, which filters apply, and
when to omit it. The agency picks from this list in the interview; the config's `sections`
array holds the result, in order.

**Default set** (monthly): `executiveSummary`, `headlines`, `funnel`, `qualifiedLeads`,
`hotLeads`, `namedAccounts`, `contentPerformance`, `recommendation`.

`methodology` is **not** in it, it ships as a separate companion document by default (see the
end of this file). `carryForward` and `changeChart` appear once there is history to show.

The agency chooses this list at setup; the default is what a first-time user gets without
having to decide.

---

## Endpoint traps: read before querying

Use the current tool contract and the following completeness rules. Historical samples
below describe observed limitations; they are not current workspace totals.

1. **Tool output has a hard size limit, and the listing endpoints blow straight through it.**
   This is the first thing that will break a large workspace, and it kills the run rather than
   skewing a figure. Measured on a 46,000-lead workspace: one `traxy_list_leads` call returned
   ~148,000 characters; `traxy_list_analytics_posts` returned ~108,000 and ~84,000. Each lead
   object carries the full profile, headline, company record and signal history, so a single
   page of 100 is enormous.

   **The pattern, always, on any workspace you have not sized:** do the pagination inside a
   subagent and have it return **tallies only**: counts, sums, averages, and at most the
   handful of named rows a section actually prints. Never let raw lead or post objects back into
   the main context. Ask for the smallest page size that still finishes, and ask for the fields
   you need rather than the whole record where the endpoint allows it.
2. **`traxy_get_analytics_dashboard` lead figures are all-time, not windowed.** It takes a
   `range` and returns a `windowStart`, which makes `leads.total` look period-scoped. It is
   not: in a 42,000-lead workspace, `range:"30d"` returns 42,000. Its `posts` counts *are*
   windowed. Use it for collection counts; never for lead counts.
3. **`traxy_get_lead_counts` and `traxy_get_lead_stats` take no parameters.** All-time only.
   Their `averageIcpMatchPercent` is a lifetime average, never present it as a period metric.
4. **`traxy_list_leads` returns no total count.** Use bounded cursor pagination,
   retaining only aggregates, deduplication IDs, and selected report rows. A truncated
   response, repeated cursor, failed page, or page budget means coverage is partial.
5. **Do not infer exhaustiveness from pagination alone.** Timestamp boundary precision
   can omit leads. Repeating the sweep at different page sizes does not repair the
   invariant or establish a total. Without an authoritative count for the exact same
   date window and filters, label retrieved breakdowns as partial and omit exact
   period totals, shares, and period-over-period comparisons. The workspace access
   summary supplies an all-time visible count only; keep that label and denominator.
6. **Account reports use opaque cursors tied to their selected sort.** Keep filters,
   sort, and sort direction unchanged between pages. Use them for ranking or selected
   accounts. A bounded selection is not a denominator. Group retrieved lead companies
   for a partial named-account selection, and fetch account detail only for the bounded
   rows that appear in the report. Do not label that partial count as all accounts.
7. **The two endpoints disagree, so one of them has to be authoritative per table.** Account
   records are dated by `latestSignalAt`; leads by `createdAt`. Against the same window they
   place roughly one account in fourteen on the other side of the boundary. **Never mix figures
   from both inside one table** unless you state the reconciliation in the methodology
   companion. Pick the lead endpoint as authoritative for anything the client will add up, and
   say in the note that reach is measured on last-signal date.
8. **The account endpoint splits companies the lead endpoint merges.** It keys on the account
   *name* as written. One company arrived twice in a live run under names differing only by a
   trailing emoji, and the two rows would have appeared as two separate customers. **Group on
   domain, falling back to a normalized name** (case-folded, trimmed of emoji, punctuation and
   legal suffixes) when no domain is present. Merge before you rank, or the ranking is wrong
   too.
9. **`traxy_get_organization_audience` has its own window and denominator.** Accepts only
   `7d`/`30d`/`90d` anchored to now, and counts observed audience profiles, which exceeds the
   lead count. Label both. It can time out, retry once before omitting.
10. **`accountId` is base64 of the company name**, not an opaque id. `U2llcnJh` → `Sierra`.
   Fine to construct for a lookup; never present it as a stable identifier.
11. **Delivery state is a bounded current snapshot, not an event history.**
    `traxy_get_lead_delivery_state` accepts only an optional `leadId`, returns at most
    100 rows ordered by `updatedAt`, and has no cursor or reporting-period filter.
    Its `deliveredAt` is the stored `lastDeliveredAt`; a later redelivery can replace
    a date from the requested period. Neither a short response nor individual lead
    lookups establish historical completeness. Use only the partial current-state
    presentation described in `leadHandoff`; omit historical delivery totals.

---

## `executiveSummary`: measured

**Argues:** whether this period was worth the money.
**Tools:** `traxy_get_active_icp`, for the match criteria named in the opening paragraph.
Everything else is composed from the sections below.

Follow the opening-paragraph formula in `report-craft.md` §2c exactly, and pull the real ICP
dimensions per §2c-i rather than writing a generic list. Translate every enum value; raw
constants like `SIZE_11_50` must never reach a client.

Page one, standing alone. One hero figure, the number that answers the renewal question
plus a verdict in plain language and, when configured, the agency's own one-paragraph note.

Also generates the **champion summary**: three lines, plain text, delivered to the agency in
chat rather than printed, for pasting into an email upward.

**Omit when:** never. If nothing else survives, this and `methodology` still ship.

## `carryForward`: reported

**Argues:** the agency is running a continuous program, not filing twelve snapshots.
**Tools:** none; reads `config.carryForward` from the previous run.

Renders "last period we said we would…" with the prior recommendation and its outcome. If a
prior modeled estimate is awaiting reconciliation, show estimate vs actual and the variance.

**Omit when:** first run, or no prior recommendation stored.

## `headlines`: measured

**Argues:** the four numbers that matter, each against a baseline.
**Tools:** composed from `qualifiedLeads`, `bookedMeetings`, `contentPerformance`.

Four tiles max. Each carries a period-over-period delta **only when `period.comparison` is
true**; with it false the tile is a label and a number, and no percentage appears. Only figures counted exhaustively, a
floor never goes in a tile. Never a modeled figure in a tile.

**Omit when:** fewer than two tiles have complete data.

## `changeChart`: measured

**Argues:** direction and magnitude, before absolute values.
**Tools:** none; derived from measured figures already pulled.

Diverging bars on one shared percentage scale, sign carried by side of the zero axis. Solid
fill only, a modeled series never appears here.

**Omit when:** `period.comparison` is false, or fewer than three comparable measures.

## `funnel`: measured

**Argues:** the whole chain, in one picture, attention becoming conversations.
**Tools:** none; composed from `contentPerformance`, `qualifiedLeads`, `bookedMeetings`.

Stages, in order: **people engaged → qualified → priority → meetings booked.** Only stages
whose data survived; the chain must stay monotonically decreasing.

**Do not size the bars by count.** Stages span three orders of magnitude, in a real shape,
1,284 engaged → 184 qualified → 21 priority → 9 meetings, so a width-proportional bar renders
Priority at 1.6% and Meetings at 0.7% of the track: invisible, exactly where the reader should
be looking. Instead:

- **Count is printed as a figure**, right-aligned, at its true magnitude.
- **The bar encodes stage-to-stage conversion (0–100%)**, which is comparable across stages and
  is the number that carries the insight. Conversion often *rises* down the funnel, which a
  size-proportional funnel actively hides.
- Ordinal ramp, darkening with depth, deeper stage, higher intent.

`leadHandoff` is **not** a funnel stage. Current delivery-state rows do not establish a
period's delivered-lead count or conversion rate. Keep their partial, latest-state selection
separate from period totals and never use it as a stage, headline, or comparison.

**Omit when:** fewer than three stages have data; the chain is not monotonically decreasing
(which means a stage is being mis-mapped, investigate rather than render); or
`report.density` is `data`. At that density, omit the whole section at generation time
hiding only the rows leaves an orphaned heading, which reads to a client as a broken report.

## `qualifiedLeads`: measured

**Argues:** the program produced qualified demand, and it moved.
**Tools:** `traxy_list_leads`, using bounded pages with stable filters and opaque
cursors. See completeness rules above: label retrieved rows as a partial selection unless
an authoritative count for the same cohort reconciles the result. Do not present a
partial breakdown as an exact period total or use it for a percentage change.

```jsonc
{ "dateFrom": "<period.dateFrom>", "dateTo": "<period.dateTo>",
  "leadTiers": "<selection.leads.tiers>",
  "dispositions": "<selection.leads.dispositions>",
  "minIcpMatchPercent": "<selection.leads.minIcpMatchPercent>",
  "monitoredProfileIds": "<resolved ids>", "limit": 100 }
```

Pass `page.nextCursor` back **verbatim**, never re-encode it. Tally tiers yourself and verify
unique ids across pages; duplicate or skipped pages are the usual cause of a count that looks
slightly off.

**Omit when:** neither period completed a full count.

## `hotLeads`: measured

**Argues:** here are the actual people, by name, that the client can go and check.
**Tools:** the pages already fetched for `qualifiedLeads`. No extra calls.

Columns: name, condensed headline, company, ICP match, intent, **and a LinkedIn profile
link**. The link is the point, it converts a row from a claim into something verifiable and
actionable in one click, and it is what makes this section the one clients actually use.

- URL source: `profile.profileUrl`, falling back to
  `https://www.linkedin.com/in/{linkedinUsername}`. Some profileUrls are opaque
  `ACoAAA…` member ids, those resolve fine in a browser; use them as-is.
- Print mode: the link is on the name, and the section note tells the reader the names are
  clickable in the HTML version. Do not print raw URLs inline, they wreck the layout.
- Controlled by `options.includeLinkedInUrls` (default true).
- **Never** print `contact.workEmail`, `personalEmail`, or `contactPhone` unless
  `options.includeContactDetails` is true. These fields are present in the payload; excluding
  them is an active step. Grep the finished HTML for `@` before delivering.
- Condense headlines to ~60 characters. Condensing is fine; rewriting into a claim the person
  did not make is not.

**Omit when:** no leads survive filtering.

## `bookedMeetings`: measured · **PLACEHOLDER, not yet available**

**Argues:** the strongest claim in the report, engagement became a conversation.

**Status as of this writing: the traxy MCP surface does not expose booked meetings.** A sweep
of all 36 tools found no meetings tool, no calendar integration type (available types are
HEYREACH, ZAPIER, N8N, SLACK, WEBHOOK), no meeting disposition, and no meeting signal type.
The feature is expected imminently.

**Until it lands:** omit the section and state that booked-meeting data is unavailable when
it was requested or is needed to interpret the report. Do not substitute an estimate, and do not ask
the client's agency to type meeting counts in as if they were measured, if they supply them,
that is `reported` provenance and belongs in `pipelineScenario`.

**When it lands, this is the intended shape.** Verify against the real schema before use:

```jsonc
// expected: a meetings list scoped by date, joined to leads
{ "dateFrom": "...", "dateTo": "...", "limit": 100 }
// per record, the fields this section needs:
//   meetingId, leadId, scheduledAt, status (booked|held|no_show|canceled),
//   source integration, and the lead join for name/company/ICP
```

Rendering, once available:

- Count of meetings booked, and held, both against the prior period.
- A named table: person, company, date, the most client-verifiable rows in the entire report.
- **The status column renders only when statuses actually differ.** When every row reads the
  same, the column is dead weight: put the breakdown in the section subhead instead
  "9 booked · 7 held · 2 upcoming", and drop the column. Render it when there is variance
  worth seeing, and always when any meeting was a no-show or cancellation. That case is the
  reason the field exists: an agency reporting 14 booked when 6 no-showed will be caught by
  the client's own calendar, and that one discrepancy discredits every other number.
- For each, the **documented contact count in a disclosed window before the booking**:
  *"engaged 6 times in the 90 days before booking."* That is a permitted influence claim.
  Never a percentage of credit, never a currency figure. See `data-honesty.md` §3.
- Meetings become the hero figure and the lead tile when present.

**Omit when:** the API does not expose it or the integration isn't configured; disclose the
missing coverage. If a supported source confirms zero meetings for the period, report zero.

## `leadHandoff`: measured current state

**Shows:** a partial selection of the latest known delivery states for visible leads.
**Tools:** `traxy_get_lead_delivery_state`, `traxy_get_integrations_status`.

The delivery-state tool returns at most 100 rows, without a cursor. It accepts only an
optional `leadId`, not a date range. Each row's `deliveredAt` is the latest stored success
for that lead/destination state, not an immutable delivery event; `updatedAt` is the
state's update time, not a substitute delivery time. Integration status describes the
current connection, not whether deliveries occurred during a historical period.

**Render only as "Latest known delivery states"**, with selected leads, destinations,
latest stored delivery dates, and the retrieval timestamp. Label it inline as a partial
current-state selection, separate from the reporting-period metrics. Null dates mean no
successful delivery is established by that row. Do not label them as zero deliveries.
A lead can appear for several destinations; these rows are states, not delivery-event
counts. A per-lead lookup can clarify a selected row but cannot reconstruct its history.

**Never derive historical totals from these states.** Omit counts of leads delivered in
the reporting period, delivery-event totals, redelivery counts, period comparisons, and
handoff conversion rates until an exhaustive delivery-event source for the same period
and scope is available. Deduplication, client-side date filtering, or repeated queries
cannot recover overwritten delivery dates or rows outside the 100-row snapshot.

**Example:** a lead delivered on July 10 and redelivered on August 3 now has
`deliveredAt: August 3`. A July report cannot conclude zero deliveries, and an August
report can show only that latest known date in the labeled selection. Neither report
can claim a complete historical delivery count from this state.

**Omit when:** the tool is unavailable or returns no suitable rows. Disclose missing
historical coverage when requested or material. No rows, no enabled integration today,
or no latest dates inside the reporting window is not evidence of zero deliveries.

## `namedAccounts`: measured

**Argues:** recognizable companies have people active in the client's market.
**Tools:** the period's leads from `traxy_list_leads` under a tier filter, grouped by company;
then `traxy_get_account_report` once per surviving row for the all-tier reach column.
`traxy_list_account_reports` supports bounded, sort-aware cursor pagination. A partial
selection is for discovery and ranking, never an exact denominator (trap 6). Group companies on domain with a normalized-name fallback
before ranking (trap 8), and take every figure a client could add up from the lead side, not
the account side (trap 7).

**Heading: "Companies whose people are engaging."** Not "companies engaging with your content"
unless `selection.leads.scope` is `own-posts`. Under `all-monitored` the engagement happened
across the monitored set, much of it on other people's posts, and the old heading asserted
something the data does not support.

**Columns, and the distinction that has to survive:**

| Column | What it is |
|---|---|
| Account | Company name |
| People engaged (any level) | `leadCount`. Includes every tier, nurture and unqualified included |
| Of those, qualified or better | The subset that cleared the bar |
| Avg match | Average ICP match |

`leadCount` and qualified count are **different numbers and must never share a column or a
label.** Placing an all-tier count under a qualified-lead hero reads as eleven qualified people
at that company when the truth may be eleven people at nurture level.

**Required lead-in, above the table:** state that most engagement sits below the qualified bar,
so a large number in the first column is reach and not intent. One sentence, before the rows.

**Render zero as "none", never as a dash.** A dash reads as "not measured" when the truth is
measured, and zero. That distinction is the whole point of the second column.

Other rules:

- Apply `excludePlaceholders`. Self-reported non-companies routinely top the raw list; in one
  workspace "Stealth Startup" showed 110 engaged people, more than the next five named accounts
  combined. **List what was excluded, with counts**, in the methodology companion.
- Say a tail exists rather than implying the list is complete.

### The top row is often not a buying signal

Default sort is by engagement volume, and under `all-monitored` scope the highest-volume
account is frequently **a competitor whose own staff engaged with their own post**. One live
report surfaced eleven people at a named company, one of them that company's own Head of
Marketing, who sits in the monitored set as a competitor. All eleven were nurture-band.

Sorted to the top, under a qualified-lead hero, that row reads as a company in market. It is
not. When the top row is a monitored competitor's own people, **say so in the note** or drop it.
Do not let sort order make an argument the data does not.

## `contentPerformance`: measured

**Argues:** what the client's team published, and what it earned.
**Tools:** `traxy_list_analytics_posts`, once per period.

**Requires `selection.publishingProfiles.confirmed: true`.** The watchlist mixes the client's
people with competitors, influencers and often the agency's own staff, and `profileType` does
not reliably separate them, a live workspace had a `COMPETITOR`-tagged profile whose
`selectedCompany` was the workspace owner's own company. Querying by type alone can attribute
a competitor's posting volume to the client, with nothing in the output to reveal it. If the
declaration is missing, **omit this section** and offer to run the picker.

Query by the declared `monitoredProfileIds`, not by `profileType`.

```jsonc
{ "dateFrom": "...", "dateTo": "...",
  "monitoredProfileIds": "<selection.publishingProfiles.ids>",   // declared, never inferred
  "sort": "engagement", "sortDirection": "desc", "limit": 100 }
```

Name the counted profiles in `methodology` so the client can check the basis. Flag any
`PAUSED` profile among them. It has stopped syncing and will under-report.

- **Default to `TEAMMATE` only.** Competitor and influencer posts routinely outperform a
  client's own by 50×, in one workspace a single monitored influencer post drew 7,226
  reactions against 1,416 across all 71 client posts. Including them inflates every figure
  while measuring content the client did not write.
- Report volume and engagement separately, and compute engagements-per-post. Rising volume
  with flat engagement is the most common real pattern and means something different from
  rising engagement. Say which happened.
- **Paraphrase posts, don't quote at length.** One clause on what it was about.
- Link each top post to its `postUrl` on the date, when `options.includePostUrls` is true.
- Authors with a confirmed zero posts render `0`; unavailable coverage is labeled unavailable.

**Omit when:** no posts from selected profiles in either period.

## `audience`: measured

**Argues:** the right kind of people are engaging.
**Tools:** `traxy_get_organization_audience` per dimension: `title`, `companySize`, `industry`.

- **Accepts no profile or account scoping.** If `selection` narrows the report, say so here
  this section covers the whole workspace while the others don't.
- Label the window and denominator; both differ from the report period.
- Seniority and company size are *ordinal*, use the one-hue ramp so bars darken along the
  ladder. Industry is *nominal*, every bar the same hue, length does the comparing.
- Drop zero-count segments. Render `Other`/unclassified in the de-emphasis gray and state
  that it reflects profiles where LinkedIn exposes no structured field, not a targeting gap.

**Omit when:** the endpoint fails twice, or every dimension returns a single `Other` bucket.

## `coverage`: measured · **outcome-gated**

**Argues:** the machine ran, and ran well.
**Tools:** `traxy_get_watchlist_summary`, `traxy_get_analytics_dashboard` (posts only),
`traxy_get_latest_qualification_run`, `traxy_get_sync_status`.

Also requires `publishingProfiles.confirmed`, "profiles monitored for you" means something
different depending on whose accounts they are.

Monitored profiles by type, collection rate, last successful run, data freshness.

**This section is gated on the period's outcome**, see `report-craft.md` §6. Headline flat or
up: render in full. Headline **down**: shrink to one line or omit. Showing effort after a bad
result measurably lowers perceived value.

Report the collection rate as measured; don't round 99.98% to 100%. Surface a stale sync or
failed run **to the agency in chat** before they send.

**Omit when:** policy says so, or no tool returns.

## `programToDate`: measured

**Argues:** the scale of what this relationship has built, not just this month.

**Tools:** none; reads the effective, verified entries in `carryForward.history`
under `brand-config.md` §11, never its separate revision log.

**This is the report's answer to "was it worth it".** Cumulative totals since the program
began, where complete history supports that claim. Use one workspace, cohort and metric
definition with non-overlapping date windows. Sum only additive measured counts; unique
people or accounts require deduplication across the complete combined window. Period
averages, rates, all-time snapshots and partial selections cannot supply cumulative totals.

Three reasons it carries that job:

- It shows verified accumulated activity. Regeneration replaces a period rather than
  duplicating it; corrections can lower totals and must not be hidden.
- It puts one weak month in proportion. A soft period inside a rising cumulative line is a
  different fact from a declining program, and this is the honest way to show it
  (`report-craft.md` §8.4).
- It answers "what has this amounted to" in the client's own terms, reach into their market,
  conversations created, without naming a number they can divide by a fee.

Lead with it in a renewal conversation. Six months of accumulated reach is a stronger argument
than any single month's delta, and it is the one a client is least able to dismiss.

**Omit when:** fewer than three distinct, verified, non-overlapping periods in the same
series, or no metric supports an exact cumulative count. Three reruns of one month do not
qualify. Never combine quarterly and monthly totals covering the same dates.

## `pipelineScenario`: modeled · opt-in only

**Argues:** what this could be worth, on the agency's own stated assumptions.
**Tools:** none. Computed entirely from `pipelineInputs`.

**Requires an explicit opt-in recorded as `pipelineInputs.optedIn: true`**, offered once after
the agency has seen a real report (`interview.md` §4), not during setup, where they have no
idea yet what they'd be adding it to. Supplying the
numbers is not consent. Never enable this because inputs happen to be present, the agency
must have been offered it, told what it commits them to, and said yes. It is the one section
that can create something they might later fall short of, which is exactly why the choice has
to be deliberate rather than inferred (`report-craft.md` §8b).

Then renders only when `pipelineInputs` supplies every required field with a named source. Renders
as low/base/high, in the assumptions style, with every input visible beside the result, and
hatched fill in any chart. Never in a tile, never in the hero, never in the headline.

Read `data-honesty.md` §1–§3 before building this. It is the section most capable of damaging
a customer's client relationship.

**Expect this to omit.** It needs the client's average deal value and close rate, which most
agencies do not have to hand. Do not push for them.

**Never propose a cost-per-lead or cost-per-meeting figure as the alternative.** Putting the
agency's fee in a client report invites the client to do cost-benefit arithmetic on the spot,
and that is a negotiation the agency does not control the answer to. Offer `programToDate`
instead, it answers "was this worth it" as accumulated scale, with no currency in it and
nothing the agency can fall short of.

**And do not substitute goal tracking either.** A target is a promise the agency did not need
to make, in a document they produced themselves. See `report-craft.md` §8b.

### What the agency is opting into: read this out before enabling

1. It is a **forecast**, not a measurement, and it will be labeled `modeled` throughout.
2. **Next period's report will compare it against what actually happened** and show the
   variance (`data-honesty.md` §9). An estimate that comes in high becomes a visible miss in
   a document they produced. That reconciliation is not optional. It is what keeps the
   forecast honest, and it is part of the deal.
3. A client may remember the number and treat it as a promise, whatever the label says.

If any of that gives them pause, the answer is `programToDate` instead. Do not talk them into
this section; it exists for agencies who want it with their eyes open.

**Omit when:** `optedIn` is not `true`; inputs are absent or incomplete. Never partially
estimate, and never enable it on the agency's behalf.

## `diagnosis`: reported · bad-month only

**Argues:** we know what happened and we're not hiding it.
**Tools:** none; agency-authored.

Auto-inserted when the headline metric is classified `down`, see `report-craft.md` §8 for the
detection rules, including the partial-period guard that prevents an unfinished month reading
as a decline. Requires a stated cause and a specific corrective action.
**Prompt the agency; never invent a diagnosis.** If they decline, tell them
plainly that a down month with no explanation is the version most likely to cost the account.

## `recommendation`: reported

**Argues:** here is what we're doing about it.
**Tools:** none; agency-authored, may be drafted for their edit.

One recommendation, specific, for next period. Stored into `config.carryForward` so the next
report can show what happened. In `qbr` mode this expands to a forward plan and is the only
place an upsell belongs.

## `methodology`: a separate companion document, not part of the report

`options.methodology` decides where this goes: `"separate"` (default), `"inline"`, or `"off"`.

**Default is a second file** (`{client-slug}-how-to-read-{period-stamp}.html`) handed to the
agency alongside the report. They send it only if a client asks how the numbers are produced,
or if they want to show their working. It is not part of the document the client receives.

Why: an appendix explaining vocabulary is the least-read part of the least-read document, and
it makes a client report look defensive. **A report that needs a glossary is badly written.**
The fix is `report-craft.md` §2d: plain language, terms explained where they appear, nothing
in the report that a client's CFO couldn't read cold.

`"inline"` appends it as a final section, for agencies whose clients are technical or who like
showing rigour. `"off"` produces neither.

### Inline captions are NOT the methodology, and they never turn off

A disclosure that changes how a *specific* number reads stays with that number as a one-line
caption, at every setting including `"off"`:

- audience section → the window and denominator differ from the report period
- content figures → which profiles they cover
- accounts table → what was excluded as a placeholder, with counts
- any modeled figure → its assumptions, beside it

These are labels, not an appendix. Removing them would make a number mean something it doesn't.

### What the companion document contains

1. What each term means, in plain words: qualified lead, match score, the tiers.
2. That both periods were measured independently, not derived.
3. Every filter applied, with reasons for exclusions.
4. Anything omitted for incompleteness, and why.
5. Any metric whose window or denominator differs.
6. That the tool measures engagement and qualification: not meetings-in-CRM, opportunities,
   or revenue.
7. Whether competitor and influencer content was included.
8. That contact details are withheld by design.

Written for the client, not the agency. Use plain sentences and vendor-neutral wording while
preserving every material uncertainty and coverage limit. Inline disclosures stay in the main
report even when the companion is disabled or not shared.
