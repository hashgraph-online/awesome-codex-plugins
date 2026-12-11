# Gates

A gate is a test with a number, a date, and a decision attached. Gates keep a plan honest: the threshold is agreed before the result is known, so a weak result cannot be explained away afterwards.

## Order the tests by cost

Run the cheapest test that could change the plan first. Each step up costs more to build, so it should only happen after the one before it passes.

| Step | Test | Costs | Shows |
|---|---|---|---|
| 1 | **Ask for the existing spend.** Talk to five to ten people in the audience about what they pay for today and what they tried | A few hours | Whether the problem is one people spend money on at all |
| 2 | **Show the price.** Put the plan and its price on the landing page or a waiting list, clearly marked as coming soon | A day | Whether interest survives seeing the price |
| 3 | **Pre-sell.** Offer early access or a founding price and take real payment, with a clear refund promise | A few days, using a hosted checkout | Whether anyone pays |
| 4 | **Sell it by hand.** Deliver the paid tier manually to the first few payers before automating it | Time per customer | What payers value, and what they ask for next |
| 5 | **Build the payment flow.** In-app purchase, subscriptions, entitlements, receipts | The most work | Conversion and retention at real scale |

For a sponsor or advertiser model, the equivalent first test is to write the one-page offer (audience, size, price) and send it to five likely sponsors. A reply with a question about price is a stronger signal than any traffic figure. Writing the offer itself belongs to `proposal`.

Skipping steps is reasonable when the answer is already known: a product with paying customers on another platform does not need step 1. Say which steps were skipped and why.

## Keep the tests honest

- A "coming soon" price must say so. Do not show a buy button that leads nowhere without telling the visitor, and never take a card for something that does not exist yet without stating when it will and how to get the money back.
- Taking payment before delivery carries rules on delivery dates, refunds and cancellation that differ by country. Flag this before a pre-sale opens and point the user to a qualified professional where the sums or the audience are large.
- Interest is not payment. Sign-ups to a waiting list overstate demand; count them as a reason to run the next test, not as revenue.
- Friends and existing followers convert better than strangers. Note where the test audience came from.

## Writing a gate

Each gate has five parts:

```
Test:       what is done
Metric:     the one number watched
Threshold:  the value that counts as a pass, set in advance
Date:       when it is read, with enough traffic or time to mean something
Decision:   what happens on a pass, and what happens on a miss
```

Example shape, with the figures left for the plan to fill in:

```
Test:       price shown on the waiting-list page
Metric:     share of visitors who join after seeing the price
Threshold:  the share the cautious case needs
Date:       after <N> visitors or <N> weeks, whichever comes first
Decision:   pass → pre-sell (step 3) · miss → test a second price once, then revisit the model
```

Take the threshold from the arithmetic: it is the conversion the cautious case needs. A threshold picked because it feels reachable tests nothing.

Small numbers mislead. With a few dozen visitors, one sign-up more or less swings the result. Either wait for enough volume or treat the result as a rough signal and say so.

## Stop conditions

Decide in advance what would end the effort. Good stop conditions are specific and tied to a date:

- no one pays at step 3 after the offer has reached the agreed number of people,
- a cheaper or free alternative covers the main use, and the paid difference did not interest anyone asked,
- the cost to serve a user stays above what a payer brings in after one attempt to fix it,
- the time the product needs exceeds what the owner set aside in Step 2.

A miss does not always mean stop. The options are to change the price, change the payer, change the model, or stop. Allow one change per gate, then read it again; changing several things at once makes the next result unreadable.

When a plan stops, record why, what was learned about the audience, and what remains useful: the product kept free as a portfolio piece or a source of audience, the code reused, the list of people who showed interest. Record what would have to change for the idea to be worth another look, so the same ground is not covered twice. Closing a product people rely on, and the full postmortem, belong to `idea-validation`.
