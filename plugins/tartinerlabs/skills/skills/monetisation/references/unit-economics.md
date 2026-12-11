# Unit economics

The arithmetic that shows whether a model can reach the goal. Work it through with the user's own figures. Where a figure is missing, use a stated assumption and mark it.

## The three numbers

**1. Net revenue per payer.** What is left of the price after the platform or payment provider takes its share.

```
net per payer = price − platform or payment fee − sales tax collected for the state
```

For a subscription, use a period the goal is measured in (per month, usually). For an annual plan, divide by twelve.

**2. Cost per user.** What one user costs to serve in the same period: model or API calls, storage, messages sent, and a fair share of fixed hosting. Count free users too; under freemium, the payers carry them.

```
cost per payer = cost per paying user + (cost per free user × free users per payer)
```

**3. Payers needed.**

```
payers needed = (monthly goal + fixed monthly costs) ÷ (net per payer − cost per payer)
```

Then compare it with the audience:

```
conversion needed = payers needed ÷ monthly audience
```

If `net per payer − cost per payer` is zero or negative, no amount of growth fixes it. Raise the price, cap the usage, or change the model.

## Fees: look them up

Fees change and depend on country, programme, and volume. Read the current page before a figure goes into the plan, and note the date it was read.

| Where the money is taken | Read |
|---|---|
| Apple App Store | [App Store Small Business Program](https://developer.apple.com/app-store/small-business-program/) and [auto-renewable subscriptions](https://developer.apple.com/app-store/subscriptions/) |
| Google Play | [Service fees](https://support.google.com/googleplay/android-developer/answer/112622) |
| A payment processor used directly | The provider's pricing page, for example [Stripe](https://stripe.com/pricing) |
| A merchant of record, which also handles sales tax and VAT | The provider's pricing page, for example [Paddle](https://www.paddle.com/pricing) or [Lemon Squeezy](https://www.lemonsqueezy.com/pricing) |

A per-transaction fixed fee matters most at low prices: on a small one-off payment it can take a large share. Check it before settling on a price under a few units of currency.

A payment processor leaves sales tax and VAT to the seller. A merchant of record charges more and takes that work on. For a solo maker selling to many countries, that difference is usually worth more than the fee gap; flag it and let the user decide.

## Conversion: use real figures first

Conversion is the number most often guessed too high. In order of preference:

1. **The product's own data:** sign-ups, trial starts, past purchases, or replies to a price shown on a waiting list.
2. **A comparable product's published figure,** with its source and date.
3. **A current benchmark report** for the category and platform, looked up at the time and cited.
4. **A stated assumption,** chosen low.

Whatever the source, label it in the plan. This guide quotes no typical rate on purpose; the cautious case should assume a small share of the audience unless the product's own data says otherwise.

## Three cases

Build a cautious, an expected, and a hopeful case by changing only two inputs, audience and conversion. Keep price and costs fixed, so the table shows what the plan depends on.

The cautious case is the one to plan around. If it does not cover the running costs, say so, and state what would have to be true for it to do so: more audience, a higher price, or a cheaper way to serve each user.

## Recurring revenue

For a subscription, sign-ups are half the picture; the other half is how long payers stay.

```
average months a payer stays ≈ 1 ÷ monthly churn rate
lifetime value ≈ net per payer per month × average months a payer stays
```

With no churn data yet, do not invent a lifetime value. Plan on the first few months of revenue, and make measuring churn one of the gates.

Spending to acquire users (ads, paid placements) only works when lifetime value is clearly above the cost of acquiring one payer. Until both are measured, treat paid acquisition as a test with a fixed budget, not as a growth plan.
