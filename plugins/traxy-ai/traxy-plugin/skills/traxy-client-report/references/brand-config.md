# Config schema

The config is the entire customization surface. An agency edits this file and nothing else.
If something an agency would reasonably want to change isn't here, that's a gap in this file
not a reason to hardcode it in the template.

Design rules for extending this schema:

- **Only `agency.name` is required.** A config with just that must produce a correct report.
- **Every field has a documented default**, listed below. No undocumented fallbacks.
- **Forgiving on input, strict on output.** Accept `#1F3A5F`, `1F3A5F`, `rgb(31,58,95)`.
  Accept profile names as well as UUIDs. Normalize internally.
- **Never fail hard on cosmetics.** A malformed color is a warning and a default. Reserve
  hard stops for wrong-client and wrong-period, where producing output is worse than not.

---

## Top level

Split across **two files**, because an agency's own identity does not change per client:

```
./traxy-client-report/agency.defaults.json      { agency, branding, theme }
./traxy-client-report/{client-slug}.brand.json  { client, period, report, selection, sections,
                                           options, commentary, carryForward, pipelineInputs }
```

**Merge:** load the defaults, deep-merge the client file over it block by block. Any field in
the client file wins; anything absent inherits. A client needing different branding, a
co-branded report, sets `branding` in their own file and it overrides for that client only.

The merged result is what the rest of this document describes:

```jsonc
{
  "agency": {}, "client": {}, "branding": {}, "theme": {},
  "period": {}, "report": {}, "selection": {}, "sections": [], "options": {},
  "commentary": {}, "carryForward": {}, "pipelineInputs": null,
  "_provenance": {}
}
```

## 0b. `_provenance`: how each field was set

Required in every file this skill writes. It maps a field path to one of two values:

```jsonc
"_provenance": {
  "agency": "confirmed",
  "theme": "confirmed",
  "selection.leads.scope": "confirmed",
  "selection.publishingProfiles": "confirmed",
  "sections": "default",
  "report.density": "default",
  "period.comparison": "default"
}
```

| Value | Meaning |
|---|---|
| `confirmed` | The agency answered this, in this session, or in the session that wrote the file it was inherited from. Inheriting a `confirmed` field keeps it `confirmed` |
| `default` | The documented default applied, unasked |

**There is no third value, and a written field with no entry is a bug.** It means the run
invented a value and stored it where the next run will read it back as a settled choice. That is
the memory-as-config failure in `SKILL.md` Step 1, and `_provenance` is what makes it visible in
the artifact rather than invisible.

**On a later run, `default` fields may be silently re-derived. `confirmed` fields never are**
they change only when the agency says so.

**Fields taken from memory, a prior transcript, another client's file or an old report are not
`confirmed` by that fact.** They become `confirmed` when the agency sees them in a question and
says yes. Until then they are a pre-fill, and if they ship unasked they are `default`.

Why the split matters: an agency with six clients would otherwise re-enter their logo and
colors six times, and a rebrand would mean editing six files. Setting up the second client
should be three questions (client name, workspace check, publishing accounts) not a repeat of
the whole interview.

## 1. `agency`

| Field | Default | Notes |
|---|---|---|
| `name` | **required** | Display face when no logo resolves |
| `tagline` |, | **The agency's own tagline, from their website.** Small caps under their mark |
| `contactName`, `contactEmail`, `website` |, | Footer |
| `footerNote` | auto | Defaults to `"Prepared by {name}."` |

**`tagline` is the agency's positioning line, not a description of the document.** "LinkedIn
growth for B2B founders", not "Client reporting". The brand extractor proposes candidates from
their site (`og:description`, the hero `h1` and the line under it, any `.tagline` element); show
them and confirm. If nothing usable comes back, ask for it in one line, and if they'd rather not
have one, render the mark alone rather than inventing a phrase.

**The masthead is fixed elsewhere.** The right-hand block is always exactly three lines: client
name, `LinkedIn Performance Report`, and the month and year. No comparison line, the masthead
states what the document is, not how the period went (`report-craft.md` §2).
| `showtraxyAttribution` | `true` | Whether the footer names traxy as the data source |

On `showtraxyAttribution`: agencies differ on naming their tooling to clients. Both are
legitimate. It changes attribution only (never what a number means) and `methodology`
stays either way.

## 2. `client`

| Field | Default | Notes |
|---|---|---|
| `name` | workspace name | Masthead and filename |
| `workspaceOrgId` |, | **Set this.** The wrong-client guard |
| `contactName` |, | "Prepared for" |

**`workspaceOrgId` is the wrong-client guard.** Compare against `traxy_get_workspace_access`
before generating. Mismatch → **stop and report**. Absent → state the connected org and lead
count and ask. The MCP credential is pinned to one org and agencies switch connections between
clients; a stale connection plus a fresh config is the exact recipe for a plausible, wrong
report. Nobody eyeball-verifies a UUID, so the check is mechanical.

## 3. `branding`

| Field | Default | Notes |
|---|---|---|
| `logoPath` | `null` | Base64-inlined. Falls back to `agency.name` |
| `logoMaxHeight` | `44` | Over ~56 unbalances the masthead |
| `clientLogoPath` | `null` | Co-branded reports only |
| `headerLayout` | `split` | `split` \| `left` \| `centered` |
| `sourceWebsite` | `null` | The agency's site, used to propose colors and logo |
| `pageFooter` | `true` | Repeat the agency mark on **every** printed page |
| `pageFooterNote` | `null` | Optional left-side text, e.g. `"Confidential"` |

SVG inlines smaller and prints sharper than PNG. Missing or unreadable → fall back to the
name and **say so**.

**`sourceWebsite`** lets the skill propose branding instead of interrogating the agency for
hex codes. See `references/branding.md` §1 for the extraction tiers and (importantly) the
rule that extraction output is a proposal to be confirmed, never written straight into config.

**`pageFooter`** puts `{logo} {agency} · {note}` and `{client} · {period}` at the foot of every
printed page, so a page separated from page one still says who produced it. Implemented with
`display:table-footer-group`; Chrome ignores `@page` margin boxes and `position:fixed` misses
page one. Turn it off for a single-page report, where it's noise.

## 4. `theme`: and the required contrast check

| Field | Default | Used for |
|---|---|---|
| `primary` | `#1F3A5F` | Rules, headings, tile borders, bar fills |
| `accent` | `#2E7D6F` | Positive deltas |
| `ink` / `muted` / `hairline` / `surface` / `paper` | see example | Text and chrome |
| `negative` | `#9A3B3B` | Downward change |

Most agencies set `primary` and `accent` only. The grays carry legibility and rarely benefit
from brand treatment.

**Chart colors are derived, never picked.** Hold `primary`'s OKLCH hue and step lightness to
build the ordinal ramp; validate monotone lightness, adjacent ΔL ≥ 0.06, and light-end
contrast ≥ 2:1 against paper. Nominal categories all take `primary`. This keeps every chart
inside the agency's brand without inventing a color.

**Contrast check, required.** A brand color is chosen for a website, not 9pt print. Compute
the WCAG ratio of white against `primary`:

- **≥ 4.5** → white text on `primary`.
- **< 4.5** → keep `primary` for bars, rules and fills, use `ink` for text on it, and tell the
  agency in one line, offering to take a darker print variant.

Never ship unreadable text, and never silently substitute a different brand color. Changing
*where* a color is used is a legitimate fix; changing the color is not yours to do.

## 5. `selection`

```jsonc
"selection": {
  "publishingProfiles": { "confirmed": false, "ids": [], "names": [] },
  "profiles": { "types": ["TEAMMATE"], "ids": [], "names": [],
                "relationshipLabels": [], "exclude": [] },
  "accounts": { "include": [], "exclude": [], "excludePlaceholders": true,
                "minLeadCount": 2, "limit": 12 },
  "leads":    { "scope": null,
                "tiers": ["PRIORITY","QUALIFIED"], "minIcpMatchPercent": null,
                "dispositions": ["ACTIVE"], "excludeCompanies": [], "topLeadsLimit": 8 }
}
```

### `selection.publishingProfiles`: required before any content section renders

**Which monitored profiles does the client actually post from?** This must be declared
explicitly. Do not infer it, and do not fall back to `profileType: TEAMMATE`.

`profileType` is a workspace label, not a statement about who owns an account, and in real
workspaces it does not line up. Observed in a live production watchlist:

- A profile tagged **`COMPETITOR`** carried `selectedCompany.name: "traxy"`, the workspace
  owner's own company, while the person actually worked somewhere else entirely.
- Profiles tagged **`TEAMMATE`** included staff whose headline named a *different* company
  (the agency's), because agency and client people share one watchlist.
- `selectedCompany` is unreliable on its own: several entries had `null`, and others had a URL
  shortener as the company domain.

So a report that assumes `TEAMMATE == the client's posting accounts` can silently attribute a
competitor's post volume and engagement to the client. That is the "correct-looking, entirely
wrong" failure class this skill exists to avoid, and unlike a wrong workspace it leaves no
visible trace.

| Field | Default | Notes |
|---|---|---|
| `confirmed` | `false` | Must be `true` before `contentPerformance` or `coverage` render |
| `ids` | `[]` | Monitored profile UUIDs the client posts from |
| `names` | `[]` | Human names, resolved to `ids` at run time |

**Enforcement.** With `confirmed: false`, omit every content section and tell the agency why,
offering to run the picker. Never render content figures from a guess. Once confirmed, the
`methodology` section names the profiles counted, so the client can verify the basis.

Also surface, when picking: a profile's `state`, a `PAUSED` profile has stopped syncing and
will under-report, and `slotKind: "SELF"`, which marks the workspace owner's own account.

**`profiles.types` defaults to `["TEAMMATE"]` deliberately**, a typical workspace monitors
far more competitor and influencer profiles, whose posts outperform the client's by a wide
margin. Opt-in only.

**`accounts.excludePlaceholders`** filters `Stealth`, `Stealth Startup`, `Independent`,
`Self-Employed`, `Freelance`, `Retired`, `Student`, `Confidential`, `N/A`, empty. These are
strings people type into LinkedIn, and they frequently top the raw list. Excluded entries are
listed with counts in `methodology`.

### `selection.leads.scope`: required, no default

**Which posts do the counted leads come from?**

- **`own-posts`** counts only leads that engaged with the client's own posts, meaning the
  profiles in `publishingProfiles`.
- **`all-monitored`** counts leads from anywhere in the watchlist, which includes competitor
  and influencer posts.

Same treatment as `publishingProfiles.confirmed`, for the same reason: there is no safe
default, and getting it wrong leaves no trace in the finished report.

**The gap between the two is not small.** In a live workspace an `all-monitored` count of 226
qualified leads contained **3** who had engaged with a client post. The other 223 engaged
elsewhere in the monitored set. A report that counts the 226 and then describes them as people
who engaged with the client's content is wrong by a factor of 75, while every individual figure
in it stays accurate. That is exactly the failure this skill exists to prevent, and it shipped.

`all-monitored` is legitimate and often correct. It is how a lead-finding program works and
the leads are real people worth contacting. What is not legitimate is counting at one scope and
describing the result at the other.

| Field | Default | Notes |
|---|---|---|
| `scope` | **required, no default** | `own-posts` \| `all-monitored`. Ask; never assume |
| `tiers` | `["PRIORITY","QUALIFIED"]` | Counted tiers |
| `minIcpMatchPercent` | `null` | Floor on match score |
| `dispositions` | `["ACTIVE"]` | Excludes `BAD_LEAD` |
| `excludeCompanies` | `[]` | Suppress the agency's own staff, existing customers |
| `topLeadsLimit` | `8` | Rows in the named-leads table |

**Under `all-monitored`, page one must carry the split** (`report-craft.md` §2c). Run the same
count twice: once unscoped, once with `monitoredProfileIds` set to `publishingProfiles.ids`.
The difference is a fact, it is favorable, and stating it is what keeps the larger number
honest.

**`leads.excludeCompanies`** exists for a real case: the agency's own staff engaging with
their client's posts is not client pipeline.

### The four rules that keep filtering honest

Filtering is the only feature here that can produce a misleading report with no false number.

1. **Disclose every applied filter in the report.** An undisclosed filter makes a true number
   misleading, the exact failure this skill exists to prevent.
2. **Apply identical filters to both comparison periods.** Otherwise you manufacture a change
   that did not happen. Silent when wrong, and authoritative-looking.
3. **Filters set scope; they do not flatter.** Selecting the people an agency manages is
   scope. Dropping the two who had a bad month is cherry-picking. If a proposed filter would
   remove the weakest while keeping the strongest, say so in one line as you build, they
   should know, but it does not stop the run.
4. **Prefer a stated reason to a silent exclusion.** `reason` renders in `methodology`.
   "Excluded: left the company in June" reads as diligence; a gap reads as concealment.

## 6. `period`: the agency picks the window

| Field | Default | Notes |
|---|---|---|
| `mode` | `"monthly"` | `monthly` \| `qbr`, different documents, see `report-craft.md` §7 |
| `preset` | `"last-full-month"` | See below. Sugar over the explicit dates |
| `label` | derived | Masthead string |
| `dateFrom` / `dateTo` | from `preset` | Explicit ISO 8601. Always win over `preset` |
| `comparison` | `true` | Asked at setup. `false` removes **every** percentage change from the report |
| `priorDateFrom` / `priorDateTo` | preceding equal window | **Queried**, never derived |

**`preset`** accepts `last-full-month`, `last-7-days`, `last-30-days`, `month-to-date`,
`last-quarter`, `quarter-to-date`, `year-to-date`, or `custom`. It only ever computes
`dateFrom`/`dateTo`; those are what get queried, and an explicit pair always wins. The
interview asks for this directly rather than inferring it from the preset bundle.

### What `comparison: false` suppresses

An agency choosing "just this month" gets a report with **no period-over-period figure
anywhere**. Half-applying this is worse than not offering it, so all of the following go:

- the delta line under every headline tile
- the `changeChart` section entirely
- prior-period columns in every table
- any "vs last month" phrasing in notes or the summary
- the down-period classification in `report-craft.md` §8, with nothing to compare against,
  there is no up or down, so `coverage` renders at full size and `diagnosis` never triggers

The prior window is not queried at all, which also removes the slowest part of the run.

`carryForward` and `programToDate` are unaffected. They are cumulative, not comparative.

**Any `*-to-date` preset triggers the partial-period guard** (`report-craft.md` §8.3). An
unfinished window compared against a complete one always reads as a decline, and that is an
artifact, not a result. Either compare like-for-like elapsed windows and label it, or report
the last complete period instead, but never ship the naive comparison.

## 6b. `purpose`: what this report is for, in the agency's own words

```jsonc
"purpose": "Northwind's CMO wants proof the LinkedIn program is reaching real buyers at
            mid-market SaaS companies. She is defending the budget internally next quarter.
            Keep it short, she skims."
```

Two or three sentences, captured free-text at setup. It is the most useful single field in the
config, because it settles a dozen decisions that would otherwise be guesses: which sections
earn their place, what the hero should be, how much depth, what the opening paragraph
emphasizes, and what to leave out.

Read it before choosing sections and before writing a word of the summary. When it conflicts
with a default, **the purpose wins**. It is the agency telling you what this document is for.

Re-read it on every run, not just the first.

**How it must be collected.** Free text, and never as a prose question in the same turn as an
`AskUserQuestion` card, the card absorbs the answer and the prose question is silently
dropped, which is how this field goes missing. It rides *inside* the card as the question whose
expected answer is "Other", and if they click a preset option instead, it is asked again on its
own turn. See `interview.md` § "One question surface per turn".

**A preset is not a purpose.** Selecting `pipeline-defense` from a list says which template to
start from; it does not say who reads the report or what they need to believe. If no free text
was ever supplied, `purpose` is `null` and `_provenance.purpose` is `default`, never
`confirmed`, and the run says in one line at handover that the preset is doing the steering.
A `purpose` string that was inferred, summarized from a preset label, or carried over from
another client is the invented-value bug (§0b), not a purpose.

## 6c. `heroMetric`: the one big number

```jsonc
"heroMetric": "qualifiedLeads"
```

One of `qualifiedLeads`, `meetingsBooked`, `namedAccounts`, `peopleReached`, `programToDate`.
Chosen by the agency at setup and **held constant**, a headline that changes month to month
tells a client the agency is fishing for a good number.

Its subtitle carries scale or context, **never a period-over-period delta**. See
`report-craft.md` §2b. Defaults to `programToDate` once three verified, distinct,
non-overlapping periods for the same scope exist under §11,
`qualifiedLeads` before that.

## 7. `report`: visual density

```jsonc
"report": { "density": "balanced" }
```

| Value | Shown to the agency as | What it does |
|---|---|---|
| `data` | *Tables and numbers* | Full figures in tables. No funnel, no sparklines. For a client who wants the detail |
| `balanced` | *A balance of both* | **Default.** Headline numbers as visuals, supporting detail in tables below |
| `visual` | *Charts and visuals* | Charts lead each section; tables condensed to essentials. For a client who skims |

Asked directly at setup as *"should the report lean on charts, or on detailed numbers?"*
agencies know their client's reading style better than any default does.

`data` is **not** "shorter". It swaps charts for tables; the report may well run longer. The
value was previously named `compact`, which misdescribed it.

Density never changes *which* figures appear or what they mean, only how much of the page is
picture. `hotLeads` and `namedAccounts` keep their full named rows at every density, because
verifiable rows are the report's credibility and are not decoration.

Sparklines need `carryForward.history` with **three or more** periods; below that they are
omitted rather than drawn from two points.

## 8. `sections`

Ordered array from `section-catalog.md`. **`references/section-catalog.md` holds the authoritative default list.** Do not duplicate it
here, a second copy drifts, and a drifted default silently changes what a client receives.

`methodology` is not removable. `diagnosis` is inserted automatically on a down period.
`bookedMeetings` may be listed now; until supported, omit it and disclose the unavailable
coverage when requested or material to the report.

## 8b. `delivery`: emailing the finished report to the agency

Lives in `agency.defaults.json` (it is the agency's own address), overridable per client when a
different account manager should get it.

```jsonc
"delivery": {
  "emailToAgency": true,
  "to": ["you@youragency.com"],
  "cc": [],
  "publishLink": false
}
```

| Field | Default | Notes |
|---|---|---|
| `emailToAgency` | `false` | Off until the agency asks for it during onboarding |
| `to` |, | **Confirmed with the agency, never assumed.** Their own address |
| `cc` | `[]` | Colleagues at the agency, an account manager, cover |
| `clientRecipients` | `[]` | The client, if the agency explicitly asked. Lives in the **client's** config file, not the defaults. Non-empty ⇒ draft, not send |
| `publishLink` | `false` | Publish the report as a private hosted page and put the URL in the email. Opt-in, because the report names real people |

There is no `attachPdf`, and there used to be. **The report is never attached to the email.** An
attachment has to be base64-encoded into the tool call, so a 150KB-plus report would have to
pass through the assistant's own output to get there; the same is true of a Drive upload, which
also takes inline content. Files move by path or they do not move: the chat file card, the
agency's connected folder, and a published link are all path-based and instant. The email
carries the note and the link, never the file. See `SKILL.md` Step 5.

**Confirm recipients explicitly.** Use a connected email tool only if it exists and the
user has requested a draft or send. Never infer the authenticated sender or recipients.
A saved delivery preference does not authorize sending messages in the current session.

### A client is only ever on this email by explicit choice

The default is an internal copy: the agency's own people, nobody else. But an agency may
deliberately want their client on it, and that is a legitimate decision about their own
relationship: so it is offered, as its own question, in its own field.

**`delivery.clientRecipients` is the only way a non-agency address gets on this email.** Never
promote one from `to`, `cc`, `client.contactName`, or anything inferred from a config. If a
client address turns up in `to` or `cc`, move it to `clientRecipients` and say you did, the
distinction is what drives everything below.

### What changes when `clientRecipients` is non-empty

Three things, all of them mandatory:

1. **Draft, never send.** Use an available email draft tool only when requested, tell the agency it's waiting in their
   drafts, and let them add a line and press send.
2. **The body is written for the client.** A short covering note about what the report shows
   not the internal one.
3. **Keep implementation notes in chat; disclose material limits to the client.** Missing
   sections, stale collection, and filters that change a figure's meaning remain visible in
   the report and beside claims repeated in the email. White-label wording does not remove
   those disclosures.

With `clientRecipients` empty, it is an internal copy. Still require an explicit request
for the actual message before sending; otherwise provide draft text in chat.

### No em dashes in the email

The pre-delivery grep runs over the finished report file. The email is not a file: its subject
and body are strings typed into a tool call, so nothing scans them and em dashes get through
there when they get through nowhere else. Read the subject and the body back before sending.
The subject is `{Client} {period} report`, plain, with no dash of any kind holding it together.

### When email tools are unavailable

Present the local report files and covering-note text in chat. Do not promise delivery.
A recurring run can email only when the user explicitly authorized that delivery and an
email connector is available wherever the task runs.

## 9. `options`

| Field | Default | Notes |
|---|---|---|
| `methodology` | `"separate"` | `separate` \| `inline` \| `off`, where the how-to-read content goes. A client report should not need a glossary; see `section-catalog.md`. Inline captions on specific figures stay at every setting |
| `includeLinkedInUrls` | `true` | Profile links on lead rows, the thing clients actually use |
| `includePostUrls` | `true` | Links on top posts |
| `includeContactDetails` | `false` | Emails and phones. **Keep off** |
| `includeCompetitorContent` | `false` | Overrides the TEAMMATE default |
| `effortSectionPolicy` | `"auto"` | `auto` \| `always` \| `never`, see below |
| `championSummary` | `true` | Three paste-able lines, handed to the agency in chat, never printed in the report. On by default for any client-facing report; off when the audience is internal |
| `currency` / `locale` | `USD` / `en-US` | Formatting; currency only used by scenarios |

**`effortSectionPolicy`** governs `coverage`. On `auto`, it renders in full when the headline
is flat or up and shrinks or drops when the headline is down. This is deliberate and
evidence-backed, effort displays raise perceived value on a good outcome and *lower* it on a
bad one (`report-craft.md` §6). Override only if the agency insists.

## 10. `commentary`

```jsonc
"commentary": { "executiveSummary": "…", "namedAccounts": "…" }
```

Agency-authored notes keyed by section id, rendered inline. Offer a draft; never generate
text and present it as theirs.

## 11. `carryForward`

```jsonc
"carryForward": {
  "lastRecommendation": "Shift posting to Tue/Thu mornings",
  "lastRecommendationOutcome": null,
  "pendingEstimates": [ { "period": "2026-07", "metric": "pipeline", "estimate": 84000,
                          "actual": null } ],
  "history": [
    { "period": "2026-07", "workspaceOrgId": "<verified workspace UUID>",
      "cohortKey": "<canonical scope identity>", "metricDefinitionVersion": "v1",
      "dateFrom": "2026-07-01T00:00:00Z", "dateToExclusive": "2026-08-01T00:00:00Z",
      "coverage": "verified-complete", "meetingsBooked": 5, "qualified": 149, "priority": 14,
      "posts": 31, "engagementsPerPost": 65.8 }
  ]
}
```

**`history` contains one effective entry per workspace, cohort, metric definition and
resolved reporting period, not one entry per execution.** Build the identity from the
verified workspace ID, a canonicalized cohort/filter definition (including selected
publishing profiles), the metric-definition version, and the exact half-open UTC date
window. Branding, filenames, generation time and display labels are not part of this key.

On regeneration, replace the matching effective entry after the revised figures are
verified. A branding-only rerun leaves its figures unchanged. Preserve prior revisions in
a separate `historyRevisions` audit list if useful; never feed that list into charts or
totals. If a definition changes, create a separate series instead of mixing definitions.

Three verified, distinct, non-overlapping periods in the same series unlock trend visuals
and may support `programToDate`. Three executions of July are still one period. Never sum
a quarter with any of its constituent months, or overlapping rolling windows. Choose one
non-overlapping series and name its coverage. Entries missing identity, dates or verified
coverage are excluded until reconciled; do not silently infer these for legacy entries.

Only additive, completely measured counts may be summed. Do not sum all-time snapshots,
averages, rates or per-period unique people/accounts and call them a unique program total.
Unique totals require identity deduplication over the complete combined window; otherwise
omit that cumulative metric. Corrections may reduce a total and must remain visible.

Example: regenerating July with 149 qualified leads three times leaves one entry and a
July value of 149, not 447. A verified correction to 151 replaces it. July plus a Q3 report
cannot be added together because their windows overlap.

Written at the end of each run, read at the start of the next. Powers the `carryForward`
section and the reconciliation duty in `data-honesty.md` §9.

## 12. `pipelineInputs`

```jsonc
"pipelineInputs": {
  "optedIn": true,
  "optedInBy": "Dana Whitfield, setup 12 Aug 2026",
  "meetingsBooked":    { "value": 12,    "source": "client CRM, Aug 2026" },
  "closeRate":         { "value": 0.25,  "source": "client, stated Jul 2026" },
  "averageDealValue":  { "value": 18000, "source": "client, stated Jul 2026" },
  "sensitivity": 0.2
}
```

`null` by default; `pipelineScenario` omits entirely when absent.

**`optedIn` must be `true` or the section does not render, even with complete inputs.**
Supplying numbers is not consent. This is the only place in the schema where the agency can
take on something they might later fall short of, so the choice is explicit, made at setup,
and recorded with who made it. Never set it on their behalf, and never infer it from the
presence of inputs (`report-craft.md` §8b).

**Every input needs a named source.** Missing source → do not render the figure. Renders as
low/base/high across the sensitivity band, in the assumptions style, inputs visible. Never a
tile, never the hero, never the headline. Read `data-honesty.md` §1–§3 first.

---

## 13. Validation

**Hard stop, do not generate:**

- `client.workspaceOrgId` present and not matching the connected workspace
- a content section is requested while `selection.publishingProfiles.confirmed` is `false`
  (omit the section and explain; do not guess from `profileType`)
- `selection.leads.scope` is unset. Ask before counting anything
- **`scope` is `all-monitored` while any section attributes leads to the client's own content.**
  Same severity as a wrong workspace: every figure is right and every claim about them is
  false. Fix the copy or narrow the scope; do not ship the contradiction
- `dateFrom` after `dateTo`, or overlapping current and prior windows
- a modeled figure whose inputs lack named sources
- no section resolves to any data
- an exact period total, share, or comparison was inferred from unreconciled paginated
  leads. Label the retrieved selection partial and omit exact total-based claims. A
  repeated sweep or terminal cursor does not establish completeness (section catalog)
- **a config is about to be written with a field that is neither supplied this session nor
  covered by a documented default.** The value was invented. Ask; do not store it

**Warn, default, continue:**

- malformed or missing color → documented default, one line
- unreadable logo → fall back to `agency.name`, say so
- `primary` fails text contrast → keep for fills, `ink` for text, say so
- unknown field → ignore, mention once in case it's a typo
- `showTraxyAttribution` present in a config → **ignore it, whatever its value.** The report is
  white-label and never names the tool that produced it (`data-honesty.md` §7). Not an error,
  and not something to mention to the agency
- a preset or spelling from an older config (`pipeline-defence`, `modelled`, `colour` keys) →
  accept it silently as its current spelling. These were British spellings before the skill was
  standardized on US English; an existing config must not fail validation over it, and the
  agency never needs to hear about it
- a field written from a documented default rather than an answer → tag it `default` and name it
  in one line at handover, so the agency knows which settings are theirs and which are yours
- `purpose` is `null` after setup → legal, tag it `default`, say the preset is steering. Never
  fabricate one to fill the field
- a loaded config missing `_provenance` (written before this was required) → treat every field
  as `confirmed`, since the agency did see the file, and add the block on next write
- `minIcpMatchPercent` above ~95 → likely to empty the report; confirm first
- stale syncs or a failed qualification run → warn **before** they send
- a config supplying targets, quotas, goals or an agency fee → **ignore them** and say why in
  one line: this report does not create a commitment the agency can fall short of
  (`report-craft.md` §8b). Not an error, just not a thing this document does.
- `pipelineInputs` present but `optedIn` missing or false → omit `pipelineScenario` and tell
  the agency it's available if they want it, with the tradeoff stated. Do not enable it.
