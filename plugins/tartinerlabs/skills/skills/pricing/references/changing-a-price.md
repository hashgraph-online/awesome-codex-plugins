# Changing a price safely

A price change is a test with real customers in it. Plan it so the result can be read and the people affected are treated fairly.

## Before the change

**Do the break-even arithmetic.** It shows how much volume the change can lose, or must gain, before it stops paying. Let `m` be the share of the current price left after the cost to serve and fees, and `p` the size of the change, both as fractions of the current price.

```
price rise:  sales can fall by up to  p ÷ (m + p)  before profit drops
price cut:   sales must grow by at least  p ÷ (m − p)  before profit rises
```

An illustration with made-up figures: where 60% of the price is left after costs (`m` = 0.6), a 10% rise (`p` = 0.1) still pays unless sales fall by more than 0.1 ÷ 0.7, about 14%, and a 10% cut pays only if sales grow by more than 0.1 ÷ 0.5, which is 20%.

Worked through with the user's own figures, this gives the threshold for Step 6. It assumes the cost to serve one customer stays the same in money terms and ignores effects on retention and referrals, so say so. A fee charged as a percentage of the sale moves with the price, which makes the result approximate; recompute `m` at the new price where the fee is large. A cut where `p` is as large as `m` cannot pay back at any volume.

A first price has no current price to compare with. Take the threshold from the plan instead: the number of sales, or the revenue per visitor, that the cautious case needs to cover the cost floor and the owner's aim.

**Change one thing.** A new price, new plans and a new page launched together cannot be told apart afterwards. Where several must change, say that the result will be read as a whole.

**Record the baseline.** Note the current figures for the measures in the last section, with their counts and dates, over a period long enough to include a normal cycle of the business, such as a full billing period or a full season for seasonal work.

## New customers first

Changing the price for new customers only is the lower-risk route: nobody who already pays is affected, and it can be reversed without a notice to anyone. Prefer it as the first move, and run it long enough to read before deciding about existing customers.

Options, from least to most disruptive:

| Option | What happens | Suits |
|---|---|---|
| New customers only | Existing customers keep their price indefinitely | A first test, or a small loyal base |
| Keep the old price for a set time | Existing customers move at a stated later date | Most increases; it gives time to plan |
| New plan alongside the old | The old plan closes to new sign-ups and stays for current ones | Changes to what a plan includes |
| Everyone moves | All customers pay the new price from a date | Rising costs that make the old price a loss |

Keeping old prices forever has a cost of its own: several price lists to maintain, and long-standing customers paying far less than new ones. State how long the old price will last, even if the answer is "until further notice".

## Raising a price for existing customers

Check the rules before the plan is written.

- **Contracts and terms.** Read what the customer agreed to: fixed terms, renewal clauses, and any notice the terms promise.
- **Platform rules.** App stores and some billing providers set their own rules for subscription increases, including when a subscriber has to agree to the new price. Read the platform's current documentation and note the date.
- **Local law.** Consumer rules on notice, consent and cancellation rights differ by country. Flag this for a lawyer; this guide does not state them.

Then plan the change around the customer:

- **Give notice well ahead,** longer than any legal or contractual minimum where possible, and before the renewal that carries the new price.
- **Say it plainly.** The old price, the new price, the date, and what the customer needs to do, in the first lines of the message.
- **Give the reason honestly.** Higher costs, more in the product, or a price that was set too low. Do not present an increase as a benefit.
- **Offer a choice where it can be afforded:** lock the old price by moving to an annual term, move to a smaller plan, or cancel easily with no penalty.
- **Keep leaving as easy as it was.** No increase should come with a harder cancellation.
- **Prepare for replies.** Decide in advance what support may offer, and to whom.

A notice has this shape:

```
Subject: <Product> price change from <date>

From <date>, <plan> will cost <new price> per <period>, up from <old price>.
Your next payment at the new price is on <date>.

Why: <the honest reason, in a sentence or two>
What you can do: <keep the plan / lock the current price with an annual term by <date> / change plan / cancel, with the link>
Questions: <contact>
```

Send it through the channel customers read, more than once before the date, and show the new price inside the product or account page as well.

## Lowering a price

A cut raises a fairness question the other way. Decide whether existing customers move to the lower price automatically; leaving them on the higher one tends to be noticed. Check the break-even arithmetic first, and consider whether a smaller plan would reach the same buyers without lowering the price for everyone.

## Measuring whether it worked

Write this down before the change, so the result cannot be argued with afterwards.

```
Change:      what moved, for whom, on what date
Metric:      the one number that decides it
Threshold:   the value that counts as success, from the break-even arithmetic
Read on:     after <N> buyers or <N> weeks, whichever comes later
If met:      keep, and the next step
If missed:   revert, adjust once, or stop
```

**What to watch**

- **Revenue per visitor, lead or quote sent,** which combines conversion and price. This is the deciding number for a change to new customers.
- **Conversion,** read beside revenue and never alone.
- **Which plan people choose,** and the split between monthly and annual.
- **Refunds, and cancellations in the first periods.** A price that sells and then loses the customer has not worked.
- **For existing customers:** cancellations and downgrades in the weeks after the notice and after the first charge at the new price, compared with the baseline, plus the number and tone of support messages.

**How to compare**

- A split test, where visitors are shown different prices at the same time, gives the cleanest answer where traffic allows. Showing different prices to similar people at once can feel unfair and may be restricted; some sellers test different plans or packaging instead. Check the platform's rules and flag the legal question.
- Before and after is the usual method for small sellers. It cannot separate the price from everything else that changed, such as season, a launch or a mention elsewhere. List what else changed in the period.
- A group left unchanged, such as one plan or one channel, gives a reference where one exists.

**What the numbers cannot show**

- With few buyers, one sale more or less swings the result. Report the counts, not only the percentages, and call a small-sample result a rough signal.
- Early figures show the first purchase. Retention and referrals take months, so set a second date to read them.
- A result holds for the audience that saw it. New channels bring different buyers.

If the threshold is missed, change one thing and read again, or revert. Reverting a price for new customers is cheap. Reverting an increase for existing customers is awkward, and usually still better than defending one that did not work. Record what was tried, the result, and the date for the next review; reviewing a price on a regular schedule, such as once a year, keeps any single change small.
