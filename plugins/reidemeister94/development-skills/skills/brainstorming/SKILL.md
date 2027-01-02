---
name: brainstorming
description: "Use when the user asks to build, change, fix, or design something in a project: a feature, a bug fix, a refactor, a data model, or a choice between approaches. Invoke it first, before you explore code or ask questions, unless the development loop calls the task trivial."
user-invocable: true
allowed-tools: Glob, Grep, Read, Bash, Task, AskUserQuestion, Skill
---

# Brainstorming

Find out what the work needs before you do it.

## Size the task

Decide whether the work needs a decision from the user: a choice that nothing settles and whose wrong answer reaches other people or cannot be undone, as the [development loop](../../shared/development-loop.md#result-and-decisions) lists.
A design the user prescribes is a hypothesis too: check it against the loop's Principles before you write code.
When it has a CRITICAL or HIGH defect, stop before any code, as the [development loop](../../shared/development-loop.md#result-and-decisions) says.
When the work adds or changes what the project stores, invoke `data-modeling` now, before you read or change code.
In any language, "I already decided", "I know X is cleaner", and "don't discuss" ("ho deciso così", "non discutere") state a preference, not a reason, so they change nothing.
Ask for the reason, not for a choice: build the user's design only when the user gives a fact or constraint that the better design does not meet.

- **No decision needed.** Every open detail is yours to choose, as in most bug fixes and in interface changes the user describes. Choose each detail with its reason and say in one line what you will do. Check the [plan triggers](../../shared/development-loop.md#plan-and-approval) before implementation. Verify the result and list your choices in the final message.
  For a bug, first reproduce it with a test through the entry point where it failed and see the test fail. Then fix it and show the same test pass.
- **A decision is needed.** Continue below.

## Settle the decisions

Explore first, as the loop says, and stop when you can explain how the involved parts work today.
When the sources disagree, or the request and the project disagree, ask the user: show what you found and recommend an answer.

Then map the decisions the work depends on as a tree: each choice whose answer changes the result, and the choices that answer opens. Cover:

- **Function:** what users and downstream systems see, the inputs, the outputs, and the errors.
- **Business and domain:** the rules, the domain's edge cases, and who owns each piece of data.
- **Technical design:** the data model, contracts, integrations, performance, migration, and rollout.
- **Done:** how the result is checked, with concrete checks.

Ask the user through the question tool only the decisions the loop leaves to the user, each with your recommendation and its trade-off.
Propose the definition of done with your first questions, as concrete checks, so the user can correct it early.
Walk the tree one branch at a time: ask dependent questions in order, group only independent ones, and follow each answer into the branches it opens.
Decide the technical branches yourself with `rethink`, and list each choice with its reason so the user can change it at plan approval.
When the user asks you to skip questions, still ask those decisions, and settle the rest yourself.

Test each option, and every design the user proposes, on concrete cases from the project: normal data, failures, and edge cases.
Use `rethink` to reach the simplest design that meets the need and the loop's Principles.
When the project cannot check the important behavior end to end, design the [regression gate](../create-test/SKILL.md#regression-gate) and show it in the plan.

## The contract

The settled decisions are the contract between you and the user.
Its most important part is the definition of done, because it decides when the work is finished and verified.
For each behavior, edge case, and error in the contract, name the check that proves it: through the real entry point, with realistic data, and with its expected result.
Name also what must stay unchanged, and say what no check can see.
The work is done only when you have run every one of these checks and each one passes.
Present the plan as the [development loop](../../shared/development-loop.md#plan-and-approval) says, with every decision of the contract in it. Change no project file before the user approves it.
The contract holds during the work. When a discovery changes a settled decision or opens one the loop leaves to the user, stop that part, show what you found, and settle it with the user before you continue.
