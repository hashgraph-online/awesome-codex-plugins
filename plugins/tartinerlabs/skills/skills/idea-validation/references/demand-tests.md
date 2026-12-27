# Demand tests, ordered by cost

A demand test checks one assumption with real people before more is built. Run the cheapest test that could prove the riskiest assumption false, and step up only when it passes or cannot answer the question.

## The ladder

| Step | Test | Rough cost | Can show | Cannot show |
|---|---|---|---|---|
| 1 | **Read what exists.** Search for the problem, the alternatives, and past attempts (see [evidence.md](evidence.md)) | Hours | Whether the problem is talked about and how it is solved today | Whether anyone wants this solution |
| 2 | **Problem conversations.** Five to ten people who have the problem, asked about what they did last time | Days | Whether the problem is frequent and painful, and the words people use for it | Demand at scale; what strangers will do |
| 3 | **Offer in a message.** Describe the solution in a few sentences to people who have the problem and ask for a specific next step | Days | Whether the description earns a reply and a commitment | Whether the product can deliver it |
| 4 | **Landing page with a waiting list.** One page stating the problem, the solution, and that it is not built yet | A day or two, plus the effort of bringing visitors | Whether strangers who see the offer leave an address | Use, retention, or payment. Sign-ups overstate demand |
| 5 | **Fake door in a live product.** A button or menu item for the feature that leads to an honest "not built yet, tell us you want it" message | Hours to a day | Whether existing users look for the feature where it would live | Whether they would keep using it |
| 6 | **Done by hand.** Deliver the result manually for a few people, with no product behind it | Time per person | What people value, what they ask for next, and whether they come back | Whether it can be done at a workable cost once automated |
| 7 | **Prototype of the one core action.** The smallest thing that does the main job, given to a handful of people | Days to weeks | Whether people complete the job and return without being chased | Growth, and behaviour outside the early group |
| 8 | **Build and release.** The full first version | The most | Real use and retention | Nothing more cheaply than the steps above would have |

The costs are rough orders, not promises; a maker with an audience reaches step 4 in an afternoon, and one without may need weeks to bring enough visitors. Say which applies.

Skipping steps is reasonable when the answer is already known. A team with a hundred support requests for the same thing does not need step 2. Record which steps were skipped and why.

Whether people will pay is a separate question with its own tests, such as showing a price or pre-selling. Those belong to `monetisation`.

## Match the test to the assumption

| If the riskiest assumption is | Start with |
|---|---|
| The problem exists and happens often | Steps 1–2 |
| People want this kind of solution | Steps 3–4 |
| Existing users want this feature | The product's own data, then step 5 |
| The result is valuable enough to come back for | Steps 6–7 |
| The audience can be reached at all | Step 4, measuring how hard visitors were to bring, not only how many signed up |
| It can be built or delivered | A technical spike. This is a feasibility test, not a demand test; keep the two apart |

## Designing a test

Write these down before running it. The threshold and date become the kill criteria in [kill-criteria.md](kill-criteria.md).

```
Assumption:  the one belief being tested
Test:        what is done, and with whom
Audience:    who sees it and how they were found (strangers, followers, customers, friends)
Metric:      the one number watched
Threshold:   the value that counts as a pass, set before the test starts
Sample:      how many people must see it before the number is read
Date:        when it is read
Decision:    what happens on a pass, and on a miss
```

- **Set the threshold from what the idea needs,** not from a typical rate. Work back from the user's goal: the number of users it requires, the audience that can be reached, and so the share that must respond. If the user wants an outside benchmark, look one up for the same kind of test and audience, cite the page and date, and treat it as a rough guide.
- **Prefer a metric with a cost to the person.** A booked call, a completed task, or a return visit says more than a click.
- **Small samples mislead.** With a few dozen people, one response either way moves the result a long way. Either wait for more or report the result as a rough signal and say so. Formal significance testing needs more traffic than most early ideas have; do not dress up a small number with statistics.
- **Note where the audience came from.** Followers and friends respond better than strangers, and paid visitors differ from people who came looking.
- **Change one thing at a time.** If the page, the audience, and the offer all change between runs, the second result explains nothing.

## Keeping tests honest

A test that misleads people damages trust and produces worse data, because people react to the surprise instead of the offer.

- Say that the product or feature does not exist yet, on the page or straight after the click. A fake door opens onto an honest message, never an error or an endless spinner.
- Collect only what the test needs, usually an email address, say what it will be used for, and use it for nothing else. Rules on consent and personal data differ by country; flag this and point the user to a qualified professional where the audience is broad or the data sensitive.
- Do not take payment or card details in a demand test. Pre-selling has its own rules about delivery dates and refunds and is covered by `monetisation`.
- No invented scarcity, testimonials, user counts, or logos.
- Tell people what happened afterwards, including when the answer was no.
- Where a test runs inside an employer's or a client's product, check that it is allowed before it goes live.

## Reading the result

- **Pass:** move to the next step up the ladder, with new criteria. A pass means the idea survived one attempt to disprove it, not that it will work.
- **Miss:** change one thing (the audience, the wording of the problem, or the solution) and run it once more, or stop. Decide which before looking for reasons the test was unfair.
- **Unclear:** too few people saw it, or the audience was wrong. Say so; do not round it up to a pass.

Report the raw numbers with the rate: "4 of 31" is more honest than a percentage.
