# Layout and commentary

How the page is laid out, and how to write about a change without claiming more than the figures show.

## Layout

Order the page by what a busy reader needs first. Someone who stops after the summary should still leave with the right picture.

| Section | Holds | Length |
|---|---|---|
| **Title** | Business, period, time zone | One line |
| **Summary** | The main change, the likely reason, the one thing to do | Two or three sentences |
| **Headline table** | Five to eight metrics with this period, the comparison, the change and the source | One table |
| **What changed and why** | A line or two for each metric that moved enough to matter | Short list |
| **Actions** | What to do, who owns it, what will be checked next period | Numbered list |
| **Reconciliation** | Each figure that had more than one source: both values, the gap, the cause, the figure used | One table |
| **Assumptions and not verified** | Anything estimated, and anything that could not be checked | Short list |
| **Sources** | System, file, range, time zone, export date | One line per source |

Keep it to one page where the business allows. A longer list of metrics goes in an appendix after the sources, so the first screen stays readable.

Keep the same layout every period. A reader who knows where to look reads faster, and a missing section is noticed. If a section has nothing in it, write "none this period" instead of removing it.

## Writing the numbers

- **Give the figure and the change together.** "Orders 212, up 18 from 194" tells more than "orders up 9%", and both together tell most.
- **Show counts beside percentages.** A percentage alone hides whether it rests on ten events or ten thousand.
- **Say what the change is measured against.** Previous period, a year ago, or plan.
- **Percentage points for rates.** A rate that moves from 4% to 5% rose by one percentage point, or by a quarter. Say which, since the two read very differently.
- **Round honestly.** Round to what the source can support, and round the same way each period. Keep unrounded values for the arithmetic.
- **One currency per column,** named in the heading.
- **Mark a partial period** in the title and in every row it affects.

## Is the change worth a comment?

Not every movement needs explaining. Before writing a reason, check whether the change is larger than the metric usually moves from one period to the next. Look at the last six to eight periods where earlier reports exist. A change inside that usual range is described as "within the normal range" and left alone. With fewer periods than that, say the history is too short to tell.

Small counts need extra care. When a metric rests on a few dozen events, one more or one fewer changes the percentage noticeably. Report the counts and avoid reading a trend into one period.

This is a rough check, not a statistical test. Where a decision with real money behind it depends on whether a change is real, say that a proper test or more periods are needed.

## Explaining why, without over-claiming

A report from exports can show what happened at the same time as a change. It can seldom show that one thing caused another. Grade each explanation by its evidence and use words that match the grade.

| Grade | Evidence | Wording |
|---|---|---|
| **Strong** | The change is arithmetic or directly recorded: a price rose, a product was out of stock, a refund batch was issued, tracking was off for three days | "because", "due to" |
| **Partial** | The timing fits, the change shows up in the segment the explanation predicts and not in others, and no rival explanation fits as well | "probably", "consistent with" |
| **Guess** | The timing fits and nothing else is known | "possibly", "one explanation is", followed by what would confirm it |
| **Unknown** | Nothing fits | "no clear reason found" |

"No clear reason found" is a proper finding. It is more useful to the reader than a confident story that turns out wrong.

Ways to move an explanation up a grade, using only the exports:

- **Split the figure.** By channel, country, platform, product, plan, or new against returning. A change that sits in one segment narrows the cause. A change spread evenly across all of them points to something general, such as a season, a holiday or a tracking change.
- **Check the dates.** Line the daily figures up against the date of the suspected cause: a release, a campaign, a price change, an outage, a mention elsewhere. A change that begins before its supposed cause was not caused by it.
- **Look upstream.** Break the figure into the parts that multiply or add up to it, and work out which part moved. For a shop that is visitors, the share who order, and order value; for a subscription it is customers at the start, new, lost, and price.
- **Look for the dull reasons first.** A different number of days or weekends in the period, a public holiday, a change in tracking or in a definition, a late or partial export, one unusually large customer or order.
- **Ask the user what happened.** They know about the campaign, the outage or the holiday; the files do not.

Things to keep out of the commentary:

- A cause stated as fact when the only evidence is timing.
- Credit for a rise taken by a change that was made, with no credit taken for the fall that followed.
- A comparison chosen because it flatters: the best week against the worst, or a start date picked to make the line go up.
- Forecasts presented as figures. Where a projection is wanted, label it as a projection and state the assumption behind it.
- Bad news softened or placed where it will not be read. If the main change is a fall, the summary leads with it.

## Actions

Each action follows from a finding and can be checked later.

```
Action:   <what will be done>
Because:  <the finding it follows from>
Owner:    <who>
Check:    <which figure, in which period, would show it worked or did not>
```

Prefer few actions, one to three, because a long list is not acted on. Where the evidence is a guess, the right action is often to find out: fix the tracking, split the data, or wait another period. Say that plainly instead of recommending a change on weak grounds.

Open each new report by reading the previous one's actions and reporting what happened to them. Actions that vanish between reports teach the reader to ignore the section.

## Tone

Write for someone outside the day-to-day detail: plain words, no internal shorthand without a definition, no dashboard jargon. State good and bad news in the same flat way. The reader should finish knowing what happened, how sure the report is, and what is being done.

## Before it goes out

- Every figure in the summary and commentary appears in the headline table or the reconciliation, with the same value.
- Every percentage can be recomputed from counts on the page.
- Every "because" has strong evidence behind it; the rest say "probably" or "possibly".
- Assumptions and unverified figures are listed, not buried.
- No customer names or personal details have been copied from the exports.

Where the report goes to investors, lenders, a board or a client, a separate line-by-line check with `fact-check` is worth the time. Figures used for tax, statutory accounts or fundraising need an accountant or adviser to review them; this report does not replace that.
