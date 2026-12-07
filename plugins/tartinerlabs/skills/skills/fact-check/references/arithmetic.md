# Checking arithmetic and units

How to recompute a figure and the errors worth looking for. Show the working for every figure checked, so the author can follow it and disagree with a step if it is wrong.

## How to recompute

1. **Find the inputs.** The two or more numbers the figure was made from, and where they live: a table in the draft, a spreadsheet, an export, a dashboard screenshot. Note the file and the cell, row, or line.
2. **Write the formula in words** before using it, for example "change = (new − old) ÷ old". Many errors are a correct calculation of the wrong thing.
3. **Work it out and keep full precision** until the last step. Round once, at the end.
4. **Compare with the draft** at the precision the draft uses. Note the difference, not only whether there is one.
5. **Check the figure wherever it is repeated.** The summary, the body, a chart label, and a caption should all agree.

Work carefully and write each step down. Long sums done in the head go wrong, so where the host offers a way to run a calculation, prefer it, and still show the inputs and the result. Where it does not, break the sum into steps small enough to check by eye.

When the underlying data is not available, a figure can only be checked for internal consistency. Record that as the basis; it is weaker than recomputing from data.

## Percentages

| Check | What goes wrong |
|---|---|
| **Percent or percentage points** | A rate that moves from 4% to 6% rose by 2 percentage points, and by 50 percent. Both are true and they are not interchangeable. Check which one the sentence means and that the wording says it |
| **The base** | "Up 20%" needs a base. Change is measured against the old value, a share against the whole. A common slip is dividing by the new value, or by a subtotal |
| **Reversal** | A fall of 50% is undone by a rise of 100%, not 50%. Check any sentence that reverses or chains changes |
| **"Times" and "more than"** | "Three times as many" and "three times more" are read differently by different people. "A 200% increase" means three times the original. Suggest wording that cannot be misread |
| **Averaging percentages** | The average of several rates is rarely the overall rate. Recompute the overall rate from the totals, not from the rates |
| **Shares that should sum** | Parts of a whole should add to 100% within rounding. If they do not, either a category is missing or respondents could pick more than one answer; the draft should say which |
| **Small bases** | A percentage of a very small number is true and misleading. Where the base is small, suggest giving the counts as well ("3 of 12") |

## Totals, averages, and counts

- **Totals against their parts.** Add every column and row again. Check that subtotals are not also counted in the total.
- **Mean or median.** "Average" usually means the mean, which a few large values pull upwards. If the draft says "typical", check which measure was used and whether it supports the word.
- **Double counting.** A customer in two segments, a sale in two periods, a user counted once per device. Ask how the count was made if the draft does not say.
- **Units of count.** Users, accounts, sessions, orders, and visits are different things. A sentence that starts with one and ends with another needs a second look.
- **Order of magnitude.** Thousands against millions, and a decimal point one place out. A quick sense check (does revenue ÷ customers give a believable figure per customer?) catches most of these.

## Rounding and precision

- A total built from rounded parts can differ from the rounded total. That is not an error, but a note ("figures may not sum due to rounding") saves a reader's doubt.
- Check that rounding has not changed the story: 4.4% and 4.6% become "4%" and "5%".
- Precision should match the data. A survey of forty people does not support "37.5% of customers".
- "Nearly", "over", "almost", and "around" are claims too. "Nearly half" for 41% is a stretch; say what the number is and let the author choose the word.

## Dates and periods

- **Like for like.** A comparison needs two periods of the same length and the same kind: a full month against a full month, not a part month against a whole one.
- **Inclusive or exclusive.** Count the days in a stated range and check both ends. "1 to 31 March" and "the 30 days to 31 March" are different ranges.
- **Seasonality.** Month on month and year on year answer different questions. Check that the comparison named is the one calculated.
- **Calendar or financial year, and time zone.** Exports from different systems often cut the day or the year at different points. Where two systems disagree by a small amount, this is a likely cause; say it is a possibility unless it has been confirmed.
- **"To date", "last year", "recently".** Relative dates go stale once the draft is published. Suggest the actual date.
- **Growth over several periods.** Total growth over three years is not three times the yearly rate. Check which one the sentence states and how a compound rate, if used, was worked out.

## Currency and money

- **Name the currency.** A bare symbol can stand for more than one currency. Check that every amount says which, and that amounts being added or compared share one.
- **Conversion.** A converted figure needs the rate and the date of the rate. Do not supply a rate from memory; ask where it came from or look it up at a source the user accepts, and record the date.
- **Gross or net.** Before or after tax, fees, refunds, and discounts. Two figures that should match and do not are often one of each.
- **Real or nominal.** Comparisons across years may or may not be adjusted for inflation. The draft should say which.
- **Recurring or one-off.** Monthly against annual amounts, and booked against received.

Questions about how an amount should be treated for tax or accounts are outside a fact-check. Flag them and point the author to an accountant.

## Units and measures

- Check the unit on every number, and that conversions (hours to days, kilobytes to megabytes, metric to imperial) were done the right way round.
- Rates need both halves: per month, per user, per thousand.
- Chart axes are claims. Check the labels, the units, whether the axis starts at zero, and that the plotted values match the table.

## What this cannot show

Recomputing proves the sum, not the inputs. If the export was filtered wrongly or the tracking missed events, every figure can reconcile and still be wrong. Where there is reason to doubt the inputs (two systems disagree, a number changed suddenly with no explanation), say so in the report's limits and suggest who could confirm the data.
