---
name: pendulum-objective-plan
description: "Internal: stage 1 of 4 of a Pendulum worker run, the plan. Load only when a Pendulum task card names it."
user-invocable: false
---

# Plan the Objective

Decide what will be built and how each acceptance entry will be proved, before any code. People read it for your choices, and Pendulum checks your delivery against it.

Read the issue (`$PENDULUM_IN/issue.md`), the recorded decisions (`$PENDULUM_IN/decisions.md`), the repository's instructions and any skill of its own that fits the work. On a rerun, start from `$PENDULUM_IN/plan.md` and `plan.json`.

## The plan

Write `$PENDULUM_OUT/plan.md` and `plan.json` (the task card gives its format), and keep both current as the work changes them. plan.md holds, in order:

1. **Goal**, in two or three sentences of your own. Where it and the issue differ, the issue wins.
2. **Checklist.** Items with an id (`i1`), each serving an acceptance entry and listing in plan.json the files it changes.
3. **Assumptions.** Each default, reading, library or name you chose that the issue leaves open, numbered, so a person can overrule it.
4. **Design note.** The repository's design checklist, if it has one. Who else uses each contract, schema or shared fixture you change: search for them and list each one you change in its item's `files`, since a missed consumer is the commonest way a correct change breaks something. For each file an item adds an entry to, follow pendulum-shared-files. For new stored state, loops, retries or jobs: who writes it, what bounds it, and which existing module already does this.

A mechanism an entry needs and the repository lacks is part of this Objective: plan it as an item, and never fake it.

## Parts

One PR is the default. Give an item a later `part` only when it cannot be built or proved until an earlier part is merged, released or deployed, its proof needs another runner (an engine, device or live service), or a recorded decision asks for it, and say which in its text. Size, budget and several packages are no reason.

## Choose or ask (the Question rule)

No one is there to answer, so choose the simplest reading that meets every entry and decision, and record it under Assumptions.

An assumption chooses how an entry is met, never how much of it. Plan all that an entry's words ask: narrowing it, refusing outright what it wants governed by a rule, or leaving part of it to later work is not yours to choose. Part of it goes to another issue only when that issue is open, a maintainer's, and asks for that part (`pendulum-ci issue <number>` prints it, where the task card names the helper).

Some choices are the owner's, because undoing them costs other people: one that breaks or changes an existing use of a public contract (an exported type, HTTP or CLI surface, schema, wire format, documented behaviour), contradicts a recorded decision, grants new access (a permission, a credential, a service newly reachable from outside), or leaves undelivered a part of an entry this Objective cannot build. Start that item under Assumptions with `QUESTION:` as its first word, take the simplest reading, and finish the rest. A person answers it without the plan: it stands on its own, and one about an entry quotes the words that would not be met and says what is built instead. Any other choice, such as an addition that leaves every existing use working or one that is easy to undo, is an assumption, never a Question.

## Needs from outside

Put each on its own line in plan.md, then why; Pendulum reads these lines. Delete one once a decision drops its need.

- `Needs-Repository: OWNER/NAME`: a change in another repository.
- `Needs-Handover: <path>`: a protected file the plan changes.
- `Needs-Host: <host>`: a host the work reaches (to install, build or test) beyond GitHub and the npm and Yarn registries.

Another repository's change, or a proof you cannot run (`unrun`, or one that needs a host the sandbox denies: try the host first), is a Question to ask now. Write plan.md, plan.json and a `question` exit record, and stop before any code, however small.

Next: pendulum-implement-split.
