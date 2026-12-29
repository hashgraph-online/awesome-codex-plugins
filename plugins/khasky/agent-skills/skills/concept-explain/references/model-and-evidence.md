# The model and its evidence

A simulation can be consistent with itself and still be wrong about the world. Two separate questions are answered here: does the model do what its author meant, and is what the author meant true?

## The model

- It takes the control values, the preset and the time, and returns everything the page shows: positions, states, quantities, labels, outcomes. The page reads those values and computes none of its own.
- The same inputs always give the same output. Randomness takes a seed that is part of the input.
- It has no gaps inside the range of the controls: no missing value, no infinity, no negative quantity where none can exist.
- Units are written next to each quantity, and conversions happen in one place. A slip of a thousand between two prefixes survives every visual check.
- It is as simple as the question allows. Each thing left out goes on the list of limits, with the condition under which leaving it out starts to matter.
- A formula used as an approximation is named as one on the page. The word "exact" is kept for a result that was counted or proved.

Choose the starting values so that the interesting cases really happen, and test that they do. A preset in which the effect never shows up teaches that there is no effect.

## Reference cases

A case is a set of inputs, an expected result, and the reason that result is expected. The reason may not be "the model says so".

| Source of the expected result | Good for |
| --- | --- |
| Worked by hand from the rule | Algorithms, protocols, counting |
| A worked example printed in a source | Physics, engineering, finance |
| A second implementation by another method | Anything with many states |
| A conservation rule: nothing created, nothing lost | Flows, energy, queues, money |
| A limit with a known answer: zero, full, equal, very large | Every model |

- Cover both ends of every control, every preset, and the moment the behavior changes.
- For each success the page announces, keep one accepted case and one rejected case that lies close to it.
- Where parts touch, such as gears, belts and valves, test that both sides of each contact move together and in the right directions. Still frames of a gear turning backwards look perfect.
- Small state spaces are run in full. Large ones are sampled at the edges and at seeded points, and the report says it was a sample.
- The model with a deliberate fault in it must fail. Record which fault was tried.

## Kinds of claim

Each statement in the narration, labels, readouts and messages, and each relationship the figure implies, is one of these.

| Kind | What it owes the reader |
| --- | --- |
| Sourced | The exact place: section, table, page or line, not only the document |
| Derived | The calculation and its inputs |
| Simulated | The model's name and the conditions it ran under |
| Estimated | The assumption and the likely error |
| Illustrative | What was chosen for clarity, such as a gap drawn wider than it is |
| Analogy | What corresponds to what, and where the likeness ends |
| Disputed | Both positions with a source each, and which one the page uses and why |
| Unknown | A plain statement that it was not established, with no filler in its place |

A sentence with two claims in it is split and checked twice. A source's own hedge is kept: "may" does not become "does".

## Reading a source

- Read the paragraphs around the passage, the table's headings, the units, the exceptions and any published correction.
- Note the revision or the date read. A standard, a product or a record changes, and the page says which edition it describes.
- Check that the passage supports the claim, not merely the topic. A matching number in a neighboring row is the usual mistake.
- A quotation on the page is short and exact.
- When only a secondary source can be reached, say so next to the claim.

## What the reader sees

An evidence panel opens from every step, and pauses any motion. It lists the claims of that step, the kind and basis of each, the links, and the limits of the model. The page stays readable without opening it. A limit that changes the answer inside the range of the controls is shown on the step itself, not only in the panel.
