# Reconciling figures from different sources

Two systems rarely agree, and usually both are right by their own rules. Reconciling means finding the rule that differs, measuring the gap, and choosing which figure the report uses. The reader sees the working, because a report that hides a mismatch loses trust the first time someone opens a dashboard and sees a different number.

## Record every source first

Before comparing anything, write one line per export. Most gaps are visible from this list alone.

```
System:        <analytics / payments / store / search / support / other>
File:          <name or path>
Date range:    <first and last day included, and whether the last day was complete>
Time zone:     <the zone the system used for the range>
Filters:       <segment, country, platform, product, test data in or out>
Counts:        <what one row is: an event, an order, a customer, a day>
Exported on:   <date and time>
```

If any line cannot be filled in, ask the user or read the system's documentation. Do not guess a time zone.

## Pick a source of record

For each metric, one system is the source of record and the others are cross-checks. A sensible default, to be overridden where the business has reason:

| Figure | Usual source of record | Why |
|---|---|---|
| Money received, refunds, fees | The payment provider or the store's sales report | It is where the money moved |
| Visits and behaviour on a site or in an app | The analytics tool | It is the only one that sees the behaviour, though it misses some |
| Search impressions and clicks | The search engine's own console | Analytics tools only see the visit after the click |
| Installs and store page views | The store's console | It counts on the store side |
| Tickets and reply times | The support tool | It holds the timestamps |
| Customers and plans | The product's own database or billing system | It decides who has access |

The cross-check is still worth doing. A payment figure and an analytics "purchase" count that move apart over time point to broken tracking, which is worth a line in the report.

## The usual causes of a gap

Work down this list in order. The early causes are the most common and the cheapest to check.

**1. Date range.** One export covers Monday to Sunday and the other the calendar week of a different locale, or one includes today's partial day. Line up the first and last day exactly. For a period still in progress, cut both sources at the same completed day.

**2. Time zone.** A day in one system is not the same 24 hours in another. Sales near midnight land on different days, and at a month boundary they land in different months. Find out which zone each system reports in, and where the system allows a choice, export both in the same one. Where it does not, state the offset and expect a boundary gap of roughly the activity in those hours.

**3. Definition.** The same word counts different things: users against sessions, orders placed against orders paid, gross against net, first-time installs against all downloads, subscriptions started against subscriptions paid. Read each system's definition of the metric and write the difference down.

**4. Timing of recognition.** A payment is taken on one day, settles on another, and is paid out on a third. A refund is dated when it was issued, not when the sale happened. A yearly plan is one payment but twelve months of service. Decide which date the report uses and apply it to every source.

**5. Late and revised data.** Many systems keep processing for hours or days, so a figure exported on the first morning after a period is lower than the same figure a week later. Record when each export was taken, and re-read the previous period's figures each time. If they changed, restate them and say so.

**6. Sampling, thresholds and limits.** Some tools estimate from a sample on large or complex queries, hide rows below a privacy threshold, or cap the number of rows in a table or export. The headline total can then differ from the sum of the rows. Look for a sampling or threshold notice on the report, prefer unsampled summary exports, and compare the sum of rows with the stated total.

**7. Duplicates.** The same order appears twice after a retry, the same person is counted as two users on two devices, an export was appended to an earlier one, or two files overlap by a day. Check for repeated identifiers and for overlapping date ranges before totalling.

**8. Filters and scope.** One source includes test transactions, internal traffic, a second product, or a country the other leaves out. Blocked trackers and declined consent banners cut what analytics sees, and automated traffic can add to it, while payments are untouched by either.

**9. Currency and tax.** One figure is in the customer's currency and the other converted, at a rate fixed on a different day. One includes sales tax or VAT collected for the state and the other does not. State the currency, the rate and its date, and whether tax is in or out.

**10. Attribution.** Two tools credit the same sale to different channels because they use different rules and look-back windows. Totals by channel will not match across tools and need not. Use one tool for channel splits and say which.

## How systems document their own counting

Read the system's current page before using it to explain a gap; these pages change. Checked on 7 December 2026:

| System | Page | What it covers |
|---|---|---|
| Google Search Console | [About Search Console data](https://support.google.com/webmasters/answer/96568?hl=en) | Which time zone days are labelled in, why some queries are not shown, and why its figures differ from other tools |
| Google Analytics | [About data sampling](https://support.google.com/analytics/answer/13331292?hl=en) | What sampling is and when a report or exploration is sampled |
| Stripe | [How report configuration works](https://docs.stripe.com/reports/options) | Date range, the choice between the account's time zone and UTC, and when report data becomes available |
| Google Play Console | [Download and export monthly reports](https://support.google.com/googleplay/android-developer/answer/6135870?hl=en) | The fields in each downloadable report, including which time zone each date field uses |
| App Store Connect | [Overview of reporting tools](https://developer.apple.com/help/app-store-connect/measure-app-performance/overview-of-reporting-tools/) | Which Apple tool reports what (App Analytics, Sales and Trends, Payments and Financial Reports), with links to each |

The table is a starting set, not a recommendation of these systems, and it covers one page for each. For any other system or metric, search its help centre for the metric name together with "definition", "time zone", "sampling" or "data freshness", and cite the page used in the report's sources line.

## Measuring and closing a gap

1. Put both figures on the same range and, where possible, the same time zone.
2. State the gap as a number and as a share of the source of record.
3. Test one cause at a time. Remove the refunds, or shift the boundary, and see how much of the gap goes.
4. Stop when the remainder is small enough not to change any decision the report feeds. Agree that tolerance with the user for each metric instead of assuming one; money usually needs a tighter tolerance than traffic.
5. Record the result in the reconciliation table: both figures, the gap, the cause or "unexplained", and the figure used.

An unexplained remainder is a normal outcome. Write its size, write "unexplained", and carry on. Do not adjust a figure to make two sources agree, and do not average them; a blended number has no source anyone can check.

## Recomputing

Where an export has rows, total them and compare with the system's headline. A mismatch here is the cheapest error to catch and usually means a filter, a row limit or a duplicate.

Arithmetic done by reading a table is dependable only for short tables. Where a spreadsheet or a tool that runs code is available in the session, total with that. Where it is not, keep to summary exports of a few dozen rows, show the addition, and list any longer total under "Not verified" until the user has confirmed it in a spreadsheet.

- Check the row count against what the system says it exported.
- Check that the first and last dates in the rows match the range asked for.
- Sum the money column per currency, never across currencies.
- Recompute every percentage in the report from its two counts, and keep the counts.

If an export is too large to read in full, ask for a daily or weekly summary from the same system. Do not total a part of a file and scale it up.

## What reconciliation cannot do

It shows that two sources agree, or why they differ. It does not show that either is complete: tracking that was broken all period looks consistent with itself. Where a figure depends on tracking the user has not verified, say so in the "Not verified" line.

Matching a management report to bank statements or statutory accounts is bookkeeping, and follows accounting rules outside this guide. Flag it and point the user to their accountant.
