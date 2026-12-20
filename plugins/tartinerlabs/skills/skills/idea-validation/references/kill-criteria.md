# Kill criteria, wind-down, and postmortem

Kill criteria are the results, agreed in advance, that would stop the work. They exist because the person closest to an idea is the worst placed to judge a weak result after seeing it.

## Writing kill criteria

Write them before the test or the next stretch of building starts, and keep them somewhere dated, such as a file in the project or a note sent to someone else.

```
Stop if:      <metric> is below <threshold>
Read on:      <date>, or after <sample size>, whichever comes first
Budget:       no more than <time> and <money> before the reading
Owner:        who reads the result and makes the call
On a miss:    stop, or make one named change and read once more on <date>
On a pass:    the next step, and the criteria that will apply to it
```

Good criteria are:

- **Specific.** A number and a date, not "if it is not getting traction".
- **Tied to behaviour.** Completed tasks, return visits, or commitments, in preference to sign-ups or praise.
- **Taken from what the idea needs.** The threshold is the least that would make continuing worthwhile for this user's goal, not a figure that feels reachable. Do not borrow a benchmark from memory; if one is used, look it up and cite it.
- **Few.** One to three. A long list always has one item that passed.
- **Bounded by a budget.** A limit on time and money ends tests that never produce a clean result.

Other conditions worth writing down where they apply:

- a free or bundled alternative appears that covers the main use,
- the platform, data source, or rule the idea depends on changes,
- the audience turns out to be unreachable at a cost the user can bear,
- the user no longer has the time or the wish to do the work. This is a legitimate reason and better stated than hidden.

## Reading against the criteria

- Compare the result with the criteria as written. If a threshold was wrong, say so and set a new one for a future date; do not move it to fit the result.
- Allow one change per miss, named in advance where possible, then read again. Several changes at once make the next result unreadable.
- Ignore what has already been spent. The question is whether the next unit of time or money is better used here than elsewhere.
- Watch for the common ways a miss is explained away: "the test was too short", "the wrong people saw it", "it will work once the next feature ships". Each can be true once. The second time, it is the answer.
- A result that is good in one group and poor overall is a reason to narrow the idea to that group and test it again, not to declare a pass.

When no criteria were written and the user asks whether to continue, give an honest reading of the evidence, say that judging afterwards is less reliable, and set criteria for a date a few weeks out. Where other people's money or jobs depend on the decision, the choice is the user's to make with their advisers; this is not investment advice.

## Options short of stopping

A miss does not always mean the end. Name which of these is being chosen, and write new criteria for it.

| Option | Fits when |
|---|---|
| **Narrow** | One group responded well and the rest did not |
| **Change the solution** | The problem is confirmed, the answer to it is not |
| **Change the audience** | The solution works, for people other than those expected |
| **Pause** | The idea depends on something outside the user's control that has a date |
| **Maintain without investing** | It serves a few people at little cost, and the user accepts it will not grow |
| **Hand over or open up** | Someone else wants to run it, or the code is useful to others |
| **Stop** | None of the above holds |

For a feature, the equivalent choices are to remove it, hide it behind a setting, or leave it unmaintained. Unused features carry a cost in upkeep and clutter, so removal is often the kinder choice for the product.

## An honest wind-down

The aim is that nobody who relied on the product is surprised or left stranded.

- **Tell people in plain words.** What is ending, on what date, why in a sentence or two, and what they need to do. No euphemisms, and no announcement buried in a changelog.
- **Give time in proportion to reliance.** Something people built work around needs a longer notice than a weekend experiment. Check any terms, contracts, or platform rules that set a minimum.
- **Let people take their data.** Offer an export in a format other tools can read, and say when stored data will be deleted. Then delete it when promised.
- **Stop taking new sign-ups and new payments** as soon as the decision is made. Recurring charges, refunds for unused periods, and obligations to customers, staff, suppliers, or investors are legal and accounting matters; flag them and point the user to a qualified professional.
- **Point to alternatives** where good ones exist, including competitors.
- **Tidy up.** Cancel paid services, revoke keys and access, archive the repository with a note at the top of the README, and either keep the domain pointing at an explanation or let it go deliberately. A lapsed domain can be picked up by someone else and used to mislead former users.
- **Keep what is useful.** Reusable code, the list of people who asked to hear about future work (only if they agreed to that), what was learned about the audience, and the relationships.

A short message is enough:

```
<Product> will close on <date>.

Why: <one or two honest sentences>.
What happens to your data: export it from <where> until <date>; after that it is deleted.
What you need to do: <action, or "nothing">.
If you paid: <what happens, as confirmed for your situation>.
Alternatives: <options>.
Questions: <contact>, answered until <date>.

Thank you for using it.
```

## Postmortem

Write it within a few weeks, while the detail is fresh. Its purpose is to stop the same ground being covered twice, not to assign blame. Keep to what the record shows; mark anything reconstructed from memory.

```
## Postmortem: <idea>

Dates: <start> to <stop> · Spent: <time, money>
The bet: <the sentence from the start>

What we believed, and what turned out
| Assumption | Evidence at the start | What happened | Source |
|---|---|---|---|

Tests run: <test, result as raw numbers, date>
Kill criteria: <as written> · Result: <figure> · Read on: <date>
Decision: <stop / narrow / change / pause>, made by <who>

What worked: <worth repeating>
What we would do differently: <specific, about the method, not hindsight about the outcome>
Signals we saw and discounted: <and why they were discounted at the time>
What luck or timing explains: <the part no method would have changed>

Kept: <code, audience, knowledge, relationships>
Would reopen if: <the change in the world that would make this worth another look>
Still unknown: <what the evidence never settled>
```

Be careful with the lessons. One failed idea is a single case, and a tidy story about why it failed is easy to write and hard to verify. Separate what the evidence shows from what is suspected, and say which lessons are guesses.
