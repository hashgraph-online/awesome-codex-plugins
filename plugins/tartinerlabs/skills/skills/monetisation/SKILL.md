---
name: monetisation
description: Use when deciding how a product should make money, or whether it can, such as monetisation or monetization planning, picking a business model or revenue model, subscription versus one-off purchase versus freemium versus ads or sponsorship, "should I charge for this", "how do I make money from this app, site, tool, API, extension, or open-source project", turning a side project into income, or checking whether a monetisation plan is working. Produces a plan with the model, the arithmetic, and the tests that would confirm or stop it. Not for setting the price level, plans or discounts once the model is chosen, or for whether anyone wants the product at all.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch
compatibility: Any product, such as a web app, mobile or desktop app, browser extension, API, content site, or open-source project. Reads the project when there is one; needs web access to look up current fees and comparable prices
metadata:
  short-description: Choose how a product earns and test it cheaply.
  title: Plan how to earn
  goal: run-a-business
  audience: founders, product-managers
  illustration: a compact market stall with a plain solid navy awning and a bare counter holding one plain unmarked closed cash tin, beside it a short signpost with three blank slim pointer blades with no marks facing different ways, stall and signpost drawn in navy ink, all standing on a small oval patch of ground drawn in navy ink, centred with wide empty margin on every side — choosing how a product earns. The cash tin is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone decide how a product should earn money, and how to find out cheaply whether it will. The output is a plan: who pays, for what, through which model, the arithmetic behind it, and the tests that would confirm it or stop it.

Be honest about the odds. Most products earn little, and the common failure is not a wrong price but nobody wanting to pay at all. A plan that shows this early, before the payment code is written, has done its job. Treat every number that does not come from the product's own data as an assumption, and label it as one.

## 1. What the User Needs

| Request | Do |
|---|---|
| "How should this make money?" | Steps 2–6 |
| "Subscription or one-off?", a choice between named models | Steps 2–3 briefly, then Steps 4–5 for those models only |
| "Should I charge for this at all?" | Steps 2–3, then the gates in Step 6 |
| "Is the plan working?" | Step 6 only, against the gates already set |

## 2. Know the Product

Read the project before asking: the README, the landing page copy, the manifest, and any payment, paywall, or analytics code already present. From these, state in one or two sentences what the product does and for whom.

Then ask for what the code cannot show, and keep it short:

- **Audience today:** visitors, installs, or active users per month, and where they come from.
- **Costs:** what it costs to run per month, and anything that grows with use (model calls, storage, messages, support time).
- **The goal:** covering costs, side income, or a business that replaces a salary. The target changes which models are worth the effort.
- **Constraints:** the time available, and anything the owner will not do (ads, selling data, sales calls).

Where the user has no figure yet, carry on with a stated assumption instead of stopping.

## 3. Find Who Pays, and for What

The person who uses a product is not always the one who pays for it. Name both.

- **The payer:** an individual, a team, a company, an advertiser, or a sponsor.
- **The moment of value:** the point where the product has done something the payer would miss. Charging belongs just after it, not before.
- **Evidence they pay already:** what they spend today on the same problem: a competitor, a workaround, a person's time. Existing spending is the strongest sign. Look up two or three comparable products and note their prices and models.

If no one can be named who spends money on this problem today, say so plainly. The plan then starts with the cheapest test in Step 6, not with a pricing page.

## 4. Choose the Model

Read [references/models.md](references/models.md). It lists the common models with what each needs to work and where each fails.

Prefer the model that matches how the value arrives, because a mismatch shows up as refunds and churn:

- Value that recurs suits a recurring charge. Value delivered once suits a single payment.
- A cost that grows with each use needs a price that grows with use, or a cap.
- A large audience with no intent to buy suits a sponsor or advertiser as the payer, and needs the volume to interest one.

Recommend **one** primary model and, at most, one secondary. Name the runner-up and why it lost, so the choice can be revisited. A platform's own rules may decide part of this, since app stores restrict how digital goods are sold, so check the platform section of [references/models.md](references/models.md) before settling.

## 5. Do the Arithmetic

Read [references/unit-economics.md](references/unit-economics.md) and work through it with the user's figures. Keep it to a short table that a non-accountant can follow:

- what one payer brings in after platform and payment fees,
- what one user costs to serve,
- how many payers the goal needs, and what share of today's audience that is.

Look up current fees instead of quoting them from memory; the reference lists where. Show a cautious, an expected, and a hopeful case. If the cautious case needs a conversion rate that comparable products do not reach, the model or the goal has to change. Say which.

## 6. Set the Gates

Read [references/gates.md](references/gates.md). A gate is a test with a number, a date, and a decision attached. Set the gates before building the payment flow:

- **Start with the cheapest test of willingness to pay,** one that needs no payment code.
- **Give each gate a threshold and a date** agreed in advance, so the result cannot be argued with afterwards.
- **Write the stop condition.** State what result would end the effort or change the model, and what is kept if it does.

When asked whether a plan is working, compare the results with the gates as they were written. Do not move a threshold after the fact; if it was wrong, say so and set a new gate.

## Report

```
## Monetisation plan: <Product>

Product: <what it does, for whom>
Payer: <who> · Moment of value: <when>
Paying today for: <what they spend on now, with prices>

Model: <primary> (+ <secondary>) · Runner-up: <model>, set aside because <reason>
Working price: <amount and period>, based on <comparables or the user's data>

| Case | Audience / month | Conversion | Payers | Net revenue / month | Cost / month |
|---|---|---|---|---|---|
| Cautious | | | | | |
| Expected | | | | | |
| Hopeful | | | | | |

Assumptions: <each number not from the product's own data>

Gates:
1. <test>: <metric> ≥ <threshold> by <date> → <continue / change / stop>
2. ...

Stop if: <condition> · Kept if stopped: <what remains useful>
```

## Boundaries

- **Facts change.** Platform commissions, payment fees, and store rules change. Read the current page linked in the references before a figure goes into the plan.
- **Not tax, legal or investment advice.** Sales tax, VAT, invoicing, and company structure depend on where the seller and buyers are. Flag them and point the user to an accountant or to a provider that handles them.
- **No dark patterns.** No hidden renewals, no cancellation made harder than sign-up, no fake scarcity, and no test that takes money for something that does not exist.
- **Neighbouring work.** Whether anyone wants the product at all belongs to `idea-validation`, and comes first where that is in doubt. Once the model is chosen, the price level, plans and discounts belong to `pricing`; the price in this plan is a working figure for the arithmetic. A sponsor offer or media kit belongs to `proposal`, tracking the gates period by period to `business-report`, and checking the plan's figures before it is shared to `fact-check`. Prices per country belong to a regional pricing skill, and the design of a paywall or pricing page to a UX skill, where the user has them.
