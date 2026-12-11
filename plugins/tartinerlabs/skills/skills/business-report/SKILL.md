---
name: business-report
description: Use when writing or setting up a recurring report on how a product or business is doing, built from several systems or exported files, such as a weekly or monthly business report, weekly metrics, monthly numbers, KPI report, revenue or MRR report, "how did we do last month", the figures for an investor or board update, "pull the numbers from analytics, payments, the app store, search and support into one page", "why do these two dashboards disagree", or "what changed this week and why". Produces one sourced page with what changed, why it probably changed, what to do, and the reconciliation behind every figure. Not for test, coverage, bug, incident or engineering status reports, or for checking a finished draft.
license: MIT
allowed-tools: Read Glob Grep Write WebFetch WebSearch
compatibility: Any product or business. Works from exports and files the user already has (CSV, spreadsheet exports saved as text, pasted tables, earlier reports); connectors and CLIs for the source systems are optional extras. Needs web access only to find and read a source system's own documentation on how it counts
metadata:
  short-description: Turn exports from several systems into one sourced report.
  title: Write the regular report
  goal: run-a-business
  audience: founders, product-managers, team-leads
  illustration: a tidy desk with three small stacks of paper of different heights set around one sheet in the middle, a plain ruler beside it — many sources drawn into one page. The middle sheet is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone produce a report that comes round every week or month: figures pulled from several systems into one consistent page that says what changed, why it probably changed, and what to do about it. The reader should be able to trust it without opening a single dashboard, so every figure names its source and the reconciliation is shown, not hidden.

Be honest about what a report like this can show. It shows that a number moved and what moved alongside it. It rarely proves why. Systems also count differently, so two correct sources can disagree; the job is to explain the gap, not to make it disappear.

## 1. What the User Needs

| Request | Do |
|---|---|
| "Write this week's / this month's report" | Steps 2–6 |
| "Set up a report we can repeat" | Steps 2–3, then save the definitions sheet from Step 3 beside the report |
| "Why do these two numbers disagree?" | Step 4 only |
| "Here are the numbers, write the commentary" | Step 4 briefly, then Steps 5–6 |
| "Same as last time" | Read the last report and its definitions sheet, then Steps 4–6 with nothing redefined |

## 2. Know the Business and the Reader

Read what is already there before asking: earlier reports, a definitions or metrics file, the exports folder, the README or landing page. State in a sentence or two what the business offers and how it earns, or that it does not earn yet.

Then ask only for what the files cannot show:

- **The reader and the decision.** Who reads this, and what do they decide with it? A report for the owner differs from one for a board or a client.
- **The period.** Weekly or monthly, which day a week starts on, and which time zone counts as "the business day".
- **The sources.** Which systems hold the figures, and which exports exist now. Carry on with what is there and list what is missing.

## 3. Choose the Metrics

Read [references/metrics.md](references/metrics.md). It lists metrics by business type with plain definitions, and what to leave out.

Prefer a short list, five to eight figures, because a reader acts on a few numbers and skims a long table. Each metric gets one definition, one source of record, and one comparison (the previous period, and the same period a year ago where seasons matter). Write these down as a definitions sheet and reuse it every period; a metric whose definition drifts cannot be compared with itself. On a first report with no earlier period to hand, give the figures without a comparison and say so. Where the user wants a longer list, keep the headline short and put the rest in an appendix.

## 4. Gather and Reconcile

Read [references/reconciliation.md](references/reconciliation.md) and work through it for every figure that appears in more than one system, or that is built from more than one.

- **Read the exports as they are.** Note for each one the system, the date range, the time zone, the filters, and when it was exported.
- **Recompute, do not copy.** Total the rows yourself where the export allows, and compare with the system's own headline figure.
- **Explain each gap or leave it open.** A gap has a cause (time zone, date boundary, definition, sampling, duplicates, refunds, currency) or it is marked unexplained with its size. An unexplained gap stays in the report.

Summary exports by day or week are easier to check than raw event dumps. If an export is too large to read reliably, ask for a summarised one instead of estimating from part of it. Where a connector or CLI for a source is already set up, it can stand in for an export: only read from it, and record the same details as for a file.

## 5. Write the Commentary

Read [references/commentary.md](references/commentary.md). For each headline figure say what changed, by how much, and against what. Then give the likely reason, graded by how strong the evidence is, and keep "happened at the same time" separate from "caused". Small numbers swing on their own; say so when the change is within the usual week-to-week range. Each recommended action names an owner and what would be checked next period. Where earlier reports exist, start from the last one's actions and say what came of them.

## 6. Save and Hand Over

Write the report where earlier ones live, or ask where. Keep the definitions sheet and the reconciliation table with it so the next period starts from them. Tell the user plainly which figures are solid, which rest on an assumption, and which could not be checked.

## Report

```
## <Business> report: <period> (<time zone>)

Summary: <two or three sentences: the main change, the likely reason, the one thing to do>

| Metric | This period | Previous | Change | Year ago | Source |
|---|---|---|---|---|---|

What changed and why:
- <metric>: <change>. Likely reason: <reason> (evidence: <strong / partial / guess>)

Actions:
1. <action>, owner <who>, check <what> by <date>

Reconciliation:
| Figure | Source A | Source B | Gap | Cause | Figure used |
|---|---|---|---|---|---|

Assumptions: <each figure not taken directly from a source>
Not verified: <what could not be checked, and why>
Sources: <system, export file, range, time zone, exported on>
```

## Boundaries

- **What it cannot show.** A report built from exports shows movement and coincidence, not cause, and it is only as complete as the exports. Say so where it matters.
- **Facts change.** How a system counts, samples, or dates its data changes. Read the system's own current documentation before explaining a gap with it; the reconciliation reference links some and says how to find the rest.
- **Not tax, legal, accounting or investment advice.** Recognised revenue, tax owed, and figures for investors or lenders follow rules this skill does not cover. Flag them and point the user to an accountant or adviser; a management report is not a set of accounts.
- **Private data.** Exports often hold customer names, emails and payment details. Report totals, not people, and keep personal data out of the report and out of any web search.
- **Neighbouring work.** Checking a finished draft's numbers and sources line by line belongs to `fact-check`. Deciding how the product earns belongs to `monetisation`, what to charge to `pricing`, and whether to keep building at all to `idea-validation`. A document that asks someone for money belongs to `proposal`. Charts and dashboards belong to a data visualisation skill, where the user has one.
