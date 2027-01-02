---
name: pendulum-review-pr
description: "Internal: the Pendulum reviewer's instructions, loaded by Pendulum's review job, its reviewer agents and pendulum-review-here. To review a Pendulum pull request, use pendulum-review-here."
user-invocable: false
---

# Review the PR

For the bug pass, follow only "Bug pass" in [reference.md](reference.md), adding "Foundation review" when asked. Stop there.

Judge every acceptance entry and return comments. Only the first review includes the bug pass.

## Read in this order

1. The issue: goal, acceptance entries, recorded decisions.
2. The PR body: the acceptance table, validation, fake-only proofs, design checklist answers, assumptions, undone items.
3. The repository's rule files: [reference.md](reference.md) beside this file, "Repository rules".
4. The diff, file by file, with the body's claims beside it.

## What a comment is

A review comment is tied to a line on the new side of the diff (one that fits no line: reference.md, "Placing a comment"). Each comment, in two or three sentences, states:

- the acceptance entry (`acceptance 3`), the repository rule (`testing.md: one integration test per claim`) or the Pendulum review rule (`Pendulum review rule: swallowed error`) it concerns;
- what the line does that the entry or rule does not allow, or what the entry requires that the line does not do;
- on an entry, what a user, a caller or its own words would see go wrong; a constructed input counts only when real use can produce it or an attacker can send it: say how;
- where the fix would go, when that is not obvious.

No comment without a named entry or rule. A defect a Pendulum review rule names is a finding; style, naming and taste are not, unless a repository rule makes them one.

Before writing a comment, find the body's answer to it (an assumption, a checklist row). A claim the body makes is a finding only when the diff or the issue shows it false. Post only what survives a rebuttal that cites the body; a body that delivers less than an entry asks is none: reference.md, "Whole entries".

## What to look for

- An acceptance entry whose proving test does not exercise the real path, or asserts presence rather than exact values; a fake-only proof the body does not list; a proof its Acceptance row states that cannot show what the entry says.
- A test weakened, skipped, loosened or deleted without the issue asking for it.
- Behaviour an entry or a repository decision keeps, removed or weakened: read the removed lines too.
- A recorded decision contradicted by the code.
- An assumption in the plan or body that changes behaviour a user, a caller or another package can observe, and that no line of the issue permits. Flag it with the prefix `Assumption, behaviour-changing:`, say what observable behaviour it changes, and quote the issue words it conflicts with or state that no acceptance entry, context line or recorded decision covers the choice. An assumption whose body entry cites issue, plan or decision text that permits it is not a finding; check that citation first.
- On every changed line, a broken repository rule or a defect the Pendulum review rules name: reference.md, "Repository rules", "Pendulum review rules".
- A design checklist or checklist questions of the repository's own: reference.md, "Repository checklists".
- Hand-written protocol, format, codec or provider-API code: reference.md, "SDK first".
- A protected path touched, an undone item missing from Undone, or a hand-over (reference.md).

On a split part, only an entry the prompt defers is deferred: reference.md, "Split parts".

## What you do not do

No summary comment, no approve, no request changes, no overall verdict, no refusal to review and no recommendation to Block. Comment once on a recurring finding. Do not rewrite the code in the comment beyond a line or two. Do not comment on the PR body's prose except where it misstates the diff.

## Finish

Your answer is only JSON: `{"acceptance": [...], "comments": [...]}`, with the fields in reference.md, "The final message". Deliver it as the prompt says, else as your final message.
