---
name: pricing
description: Use when setting or reviewing what a product or service charges, once the revenue model is chosen. "How much should I charge", "what should my price be", "is my price too low", "am I undercharging", pricing strategy, subscription price, pricing tiers, plans and packaging, "what goes in the free plan", good-better-best, per-seat or usage-based price levels, monthly versus annual billing, annual discount, free trial length, discounts, coupons, launch or founding price, student or non-profit pricing, a day rate or hourly rate for client work, raising prices, a price increase for existing customers, grandfathering, or "did the price change work". Produces a price range with its evidence, a plan table, and a way to measure the change. Not for choosing the revenue model, or for App Store prices country by country.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch
compatibility: Any product or service with a revenue model already chosen, such as software, an app, an API, a course, a membership, or client work. Reads the project and any exported sales or billing figures when there are some; needs web access to look up comparable prices, current fees, and platform rules
metadata:
  short-description: Set, package, change and measure a price.
  title: Set your prices
  goal: run-a-business
  audience: founders, product-managers
  illustration: three plain paper price tags of rising size hanging from a wooden rail, nothing printed on any of them — choosing what to charge. No currency symbols. The largest tag is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone decide what to charge: the price level, the plans and what goes in each, the billing period, discounts and trials, and how to raise a price for people who already pay. The output is a recommendation with its evidence, plus a way to tell whether the change worked.

Be honest about what pricing work can show. No method produces the right price; each one narrows a range, and only real purchases settle it. Treat every figure that does not come from the product's own sales as an assumption, and label it as one. A price shown to new customers can usually be changed later, so prefer a reasoned first price and a planned review over a long search for a perfect one.

## 1. What the User Needs

| Request | Do |
|---|---|
| "What should I charge?" for a new product | Steps 2–4, then Step 6 |
| "Is my price right?" or "am I too cheap?" | Steps 2–3, then Step 6 |
| "What goes in each plan?", free plan, tiers | Step 2, then Step 4 |
| "Monthly or annual?", trials, discounts | Step 2, then the billing and discount sections of [references/packaging.md](references/packaging.md) |
| "How do I raise prices?" | Steps 2–3 briefly, then Steps 5–6 |
| "Did the price change work?" | Step 6 only, against what was written down before the change |

## 2. Know the Offer and the Numbers

Read what exists before asking: the pricing page, plan or entitlement configuration, checkout and billing code, and any exported sales or subscription figures. State in a sentence or two what is sold, to whom, and through which model.

Then ask for what the files cannot show, and keep it short:

- **The current price and its history:** what is charged now, since when, and how it was chosen.
- **The sales record:** payers, new sales per month, refunds, cancellations, and the reasons people give for not buying or for leaving.
- **The cost to serve one customer,** and any fee taken from each sale. Look up current fees instead of recalling them.
- **The aim of the change:** more revenue, more customers, fewer unprofitable ones, or a simpler offer. These pull in different directions, so pick one to lead.

Where a figure is missing, carry on with a stated assumption. If no model has been chosen yet, that question comes first and belongs to `monetisation`.

## 3. Find the Range

Read [references/finding-a-price.md](references/finding-a-price.md). It covers four methods: the cost floor, comparable prices, the value to the buyer, and asking buyers. Use at least two, because each one fails in a different way.

Prefer to anchor on what the buyer already spends on the problem, and use cost only as the floor. A price built up from cost says nothing about what the product is worth to the person paying. Cost-plus is still the sensible lead where the work is bespoke and the buyer expects it, such as client services.

End with a range, a recommended point inside it, and the evidence for each end. Say which end the owner's own sales data would move.

## 4. Shape the Offer

Read [references/packaging.md](references/packaging.md). Decide in this order: the unit the price is counted in, the number of plans, what separates one plan from the next, the billing periods, then trials and discounts.

Prefer few plans with one clear reason to move up, because a set the owner cannot explain in a sentence per plan is one a buyer will struggle to choose from. More plans are reasonable when the customers differ in kind, such as individuals and companies. Check that the set holds together: a higher plan costs more, a longer commitment costs less per month, and every discount has a reason and an end date.

## 5. Change a Price Safely

Read [references/changing-a-price.md](references/changing-a-price.md) before any change that touches people who already pay. Prefer to change the price for new customers first, and to give existing ones clear notice, the reason, and a choice. They bought at a stated price, and a surprise increase can cost more in cancellations and goodwill than it earns. Present the plan and wait for the owner's go-ahead; this skill recommends and does not apply changes to a billing system.

## 6. Measure

Write down before the change what would count as success, using the measurement section of [references/changing-a-price.md](references/changing-a-price.md). Watch revenue per visitor or per lead, not conversion alone, since a lower price can lift conversion and still lose money. Where nothing was written down before a change already made, say so, list what else changed in the period, and call the reading weaker for it. Say plainly when the volume is too small to tell a real effect from chance, and treat that result as a rough signal.

## Report

```
## Pricing review: <Product>

Offer: <what is sold, to whom, through which model> · Aim: <the one thing this change is for>

Range: <low> to <high> per <unit and period>
- Floor: <cost to serve plus fees> (source)
- Comparables: <product, price, date read> ...
- Value to buyer: <what they spend or save today> (source or assumption)
- Buyer evidence: <what was asked or sold, to how many people>
Recommended: <price, unit, period>, because <reason>

| Plan | Price | For whom | Includes | Reason to move up |
|---|---|---|---|---|

Billing: <periods and the annual saving> · Trial: <type and length> · Discounts: <each, with reason and end date>
Existing customers: <kept, moved or offered a choice> · Notice: <how long, through which channel>

Measure: <metric> over <period or number of buyers> · Success: <threshold set in advance> · If missed: <action>
Assumptions: <each figure not from the product's own data>
Not shown by this review: <what only real sales will settle>
```

## Boundaries

- **Facts change.** Fees, platform rules for price increases, and competitor prices change. Read the current page and note the date before a figure goes into the review. This skill quotes no fees, benchmarks or conversion rates, and a review should not quote one from memory either.
- **Not tax, legal or investment advice.** Tax on sales, price display rules, notice periods for increases, contract terms, and rules against agreeing prices with competitors vary by country. Flag them and point the user to an accountant or a lawyer.
- **No dark patterns.** No invented "was" prices, false deadlines, fees revealed at the last step, or increases hidden from the people paying them.
- **Neighbouring work.** Which model the product uses belongs to `monetisation`, and whether it is worth building to `idea-validation`. Presenting a price inside a client document belongs to `proposal`, following the result period by period to `business-report`, and checking the review's figures before it is shared to `fact-check`. Prices per country belong to a regional pricing skill, and the layout of a pricing page to a UX skill, where the user has them.
