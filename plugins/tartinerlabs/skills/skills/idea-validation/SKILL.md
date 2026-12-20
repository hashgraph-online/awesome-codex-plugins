---
name: idea-validation
description: Use when deciding whether a product, feature, business idea, or pivot is worth building or continuing. Covers idea validation, "is this worth building", "is this a good idea", "would anyone use this", "should I build this feature", "validate my startup, app, or side project idea", "is there demand for this", "who are my competitors", "is there already a free alternative", market or demand research for a new product, planning a landing page or waiting list test, smoke test, fake door test or concierge MVP, "should I keep going or quit", "should I pivot", setting kill criteria, shutting down or sunsetting a product, and writing a product postmortem. Not for validating forms, inputs, schemas or data, test reports, or incident postmortems, or for choosing how a product earns or what to charge. Produces a verdict with the evidence, the cheapest next test, and the conditions that would stop the work.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch
compatibility: Any product, feature, or business idea, built or not. Reads the project and any notes, interview write-ups, or analytics exports when they exist. Needs web access to look up competitors, free alternatives, and public signs of demand
metadata:
  short-description: Check an idea is worth building before building it.
  title: Test an idea
  goal: run-a-business
  audience: founders, product-managers, developers
  illustration: a simple plain model of a machine with no dials or labels, all one cobalt piece, resting on a low square plinth drawn in navy ink, beside a closed notebook with a plain blank cover and a small pair of dividers, both drawn in navy ink, all grouped compactly in the centre with wide empty margin on every side — sizing up an idea before building it. The model machine is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone decide whether a product, a feature, or a change of direction is worth building, or worth continuing. The output is a verdict the user can act on: build, test first, change, or stop, with the evidence behind it and the conditions that would reverse it.

Be honest about what this can show. Desk research and small tests can rule an idea out with some confidence; they cannot prove it will succeed. Most of the work is separating what people did from what people said, and what was observed from what was assumed. Label each assumption as one. A clear "no" reached in a week is a good result, and so is "nobody knows yet, and here is the cheapest way to find out".

## 1. What the User Needs

| Request | Do |
|---|---|
| "Is this worth building?" for a new product or a pivot | Steps 2–6 |
| "Should we build this feature?" | Steps 2–5, using the product's own users and data as the first source of evidence |
| "Who else does this?" or "Is there a free alternative?" | Steps 2–3 only |
| "How do I test demand cheaply?" | Steps 2 and 4–5 |
| "Should I keep going or stop?" on something already running | Step 2, then Steps 5–6 against the criteria already written, or written now for a future date |
| "We are shutting it down" or "write the postmortem" | Step 6 only |

## 2. State the Bet

Read what exists before asking: the README, the landing page copy, a pitch or plan, interview notes, support messages, analytics exports. Then write the idea as one sentence that could turn out to be false:

> *These people* have *this problem* often enough that they will *do this* to solve it, instead of *what they do today*.

Ask for what the files cannot show, and keep it short: who the user has already talked to, what has been spent so far in time and money, how much more they are willing to spend before deciding, and what a good outcome looks like for them. A side project and a business that must replace a salary need different amounts of evidence. If the sentence cannot be written because nobody can be named who has the problem, say so; that is the first finding.

## 3. Gather the Evidence

Read [references/evidence.md](references/evidence.md). It ranks kinds of evidence by how much they can be trusted and sets out how to read competitors and free alternatives without flattering the idea.

- **Prefer behaviour to opinion,** because people are kind about ideas and careless with predictions about themselves. What someone already does, pays for, or built by hand outranks what they say they would do.
- **Look for the alternatives a user would name,** including doing nothing, a spreadsheet, and a free tool that is good enough. Competitors are evidence of demand as well as a threat; an empty field needs explaining before it counts as an opening.
- **Record where each fact came from** and the date it was read. Do not quote market sizes, conversion rates, or other figures from memory; look them up, cite the page, or leave the figure out.
- **Say what was not seen.** Search findings are a sample, not a census, and miss private communities, sales conversations, and a competitor's real usage. State what was searched.

## 4. Pick the Cheapest Test

Read [references/demand-tests.md](references/demand-tests.md). It lists tests in order of cost, with what each one can and cannot show.

Name the riskiest assumption in the bet, the one that ends the idea if it is false, and choose the cheapest test that could prove it false. Prefer a test that asks people to give something up (time, an introduction, a commitment), because free interest overstates demand. Building the product is a test too, and usually the most expensive one; choose it when the cheaper ones have passed or cannot answer the question, and say which. For a feature in a live product, the cheapest test is often already in the data: how many users hit the problem, and what they do about it now.

## 5. Write the Kill Criteria

Read [references/kill-criteria.md](references/kill-criteria.md). Before the test runs, write down the result that would stop the work, the date it will be read, and the budget of time and money that will not be exceeded. Criteria written in advance are worth having because after the result is known, almost any number can be explained away.

When the user asks whether to keep going, read the results against the criteria as they were written. If none were written, say that the judgement is weaker for it, give the honest reading of the evidence so far, and set criteria for a near date instead of deciding on feeling. Money and time already spent are not a reason to continue. Where people plainly use the product and the doubt is whether it can pay for itself, the open question is income, not demand; say so and hand it to `monetisation`.

## 6. When the Answer Is No

Read the wind-down and postmortem sections of [references/kill-criteria.md](references/kill-criteria.md). Stopping well means telling the people affected in plain words, giving them time and a way to take their data, and keeping what is still useful. The postmortem, which has its own template there, records what was believed, what turned out to be true, and what would have to change for the idea to deserve another look.

## Report

```
## Idea validation: <idea>

Bet: <who> have <problem> often enough to <action> instead of <what they do today>
Stage: <idea / prototype / live> · Spent so far: <time, money> · Budget left to decide: <time, money>

Evidence
| Finding | Kind (did / said / inferred) | Source and date | Points to |
|---|---|---|---|
| | | | for / against |

Alternatives: <direct competitors, free options, doing nothing>, with what each leaves unsolved
Assumptions: <each claim above that has no evidence yet>
Riskiest assumption: <the one that ends the idea if false>

Next test: <test> · Cost: <time, money> · Shows: <what> · Cannot show: <what>
Kill criteria: stop if <metric> is below <threshold> by <date>, or if cost passes <budget>

Verdict: <build / test first / change / stop>, because <one or two sentences>
Confidence: <low / medium / high>, limited by <what was not seen>
Would change the verdict: <the evidence that would reverse it>
```

## Boundaries

- **It stops where money starts.** How the product earns, and whether the sums work, belong to `monetisation`; what to charge belongs to `pricing`. This skill answers whether anyone wants the thing at all.
- **Facts are looked up, not remembered.** Any figure about a market, a competitor, or a typical rate needs a source read now and its date, or it is labelled an assumption. A verdict is a judgement, not a forecast, so state its confidence and never present a small sample as proof.
- **No dark patterns.** No test that hides that the product does not exist yet, takes payment without a stated delivery date and refund, or invents scarcity, reviews, or users.
- **Not legal, tax, or investment advice.** Collecting personal data in a test, taking pre-orders, closing a product with paying customers, staff, or investors, and deciding whether to put money in all carry rules that differ by country. Flag them and point the user to a qualified professional.
- **Neighbouring work.** A recurring figures report belongs to `business-report`, checking a document's numbers to `fact-check`, and a pitch asking for money or commitment to `proposal`.
