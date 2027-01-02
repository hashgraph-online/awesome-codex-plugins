---
name: pendulum-deliver-pr
description: "Internal: stage 4 of 4 of a Pendulum worker run, the pull request and the answers to its review. Load only when a Pendulum task card or answer pass names it."
user-invocable: false
---

# Deliver the PR

## Write the PR

Leave the branch's history as it is, with no rebase, merge, amend, reset or fetch: Pendulum brings in the default branch itself, and its push refuses a rewritten branch.

Write the one PR to `$PENDULUM_OUT/pr.md`: its first line is the title, the goal in a few words with no issue number; the rest is the body. On a rerun, start from `$PENDULUM_IN/pr.md`. Write no `Closes`, `Fixes` or `Resolves` line, no @-mention and no HTML comment: Pendulum links the issue itself and neutralises them.

## The PR body

These sections, in this order, each under exactly this `##` heading (the reviewer and fix passes find them by name; do not number or rename them):

- `## Acceptance`: one row per acceptance entry: the entry, the change that satisfies it (files), its proof as plan.json states it, and the proving test (file and name). An entry split into a later PR says so.
- `## Validation`: each command you ran, exactly as run, each with its result and, for a failure, whether it fails identically on the base commit.
- `## Fake-only proofs`: each entry proved only against a fake or in-memory stand-in, and why the real path could not run here. Write `none` when there are none.
- `## Design checklist`: when the repository has one, each question answered with `file:line` evidence, or `n/a` with the reason.
- `## Assumptions`: the plan's list, with any item that starts with `QUESTION:` first and phrased as the question a human must answer; an answered one no longer starts with it.
- `## Undone`: anything the issue asked for that this PR does not deliver, with the reason and, for a split Objective, the plan item of a later part that delivers it. On a later part, what `$PENDULUM_IN/parts.md` shows an earlier part left for later is yours unless a plan item still open delivers it. On the PR that delivers the last items, part of an acceptance entry listed here is a `QUESTION:` (pendulum-objective-plan, the Question rule), never only a note. Not so: a hand-over's line (below), a part a recorded decision leaves out, and one an open issue takes as that rule allows; name the decision or the issue.
- `## Blocked` (only when blocked beyond recovery): what blocked you, in one paragraph.

## Hand-over

Pendulum never pushes a change on a protected path (the task card lists them), and the commit hook refuses one. When the Objective needs one, it is handed over, not forbidden: never commit it; edit it under `$PENDULUM_HANDOVER` ([reference.md](reference.md), "Hand-over").

## Reviewer comments

When the PR has review comments (`$PENDULUM_IN/review-comments.json` holds them), read [reference.md](reference.md) beside this file first: its "Reviewer comments" section says how to answer each one once, then finish the pass.

A comment or entry that rests on CI evidence (a job's timings or output on the pushed head) is settled from what Pendulum reads for you: `sh "$PENDULUM_CI/pendulum-ci" checks`, then `... log <id>` ([reference.md](reference.md), Reviewer comments). Never read GitHub yourself; your shell holds no credential.

If Pendulum's validation is red after its push, it sends you the failure; fix it and commit. Pendulum sends each red back while your fixes make progress; a pass that commits nothing, leaves the same failures or brings back an earlier red Blocks.

## Stop

Write `$PENDULUM_OUT/exit.json` last, after every command has finished, in the task card's format. `delivers` names the plan.json items this PR delivers; naming none Blocks.

Your outputs are the commits on `pendulum/<issue>` and the files in `$PENDULUM_OUT`. Anything else is noise that a human has to read.
