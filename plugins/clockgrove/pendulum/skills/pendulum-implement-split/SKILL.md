---
name: pendulum-implement-split
description: "Internal: stage 2 of 4 of a Pendulum worker run, the build. Load only when a Pendulum task card names it."
user-invocable: false
---

# Implement the plan

Build the plan's lowest open part, and end with one integrated tree that does what its items say.

## When to use sub-agents

You may write the code yourself or hand items to the job's `implementer` sub-agent. Delegate for what it gives you:

- **A small context.** Every call you make re-reads your whole conversation, so long reading, editing and test output is cheaper in a sub-agent that reports back in a few lines.
- **Work side by side.** Items that share no file, and do not need each other's result, can run at the same time.

A small change is quicker to make yourself.

An implementer sees only its brief: give it the item, the files it owns, the consumers and design-note answers that matter, the entries it serves, and one focused command that proves it. Read its diff before you accept it. If it fails again after you clarified the brief, the item is wrong: re-scope it in the plan. Its definition, a protected path, sets its model where there is one to set, so pass none and do not edit it. Where the harness does not know the type, start an untyped sub-agent with that definition's instructions (`.claude/agents/implementer.md`, `.codex/agents/implementer.toml`, `.github/agents/implementer.agent.md`). Collect every report before you integrate. Claude Code runs implementers in the background: end your turn, and each report wakes you.

## What the change should be

- Use the official SDK or a maintained library whose licence fits for a protocol, file format, codec or provider's API. Write it by hand only when none fits, and say why under Assumptions.
- Speed matters as much as cost, but tune it only where an entry asks or a measurement shows it is too slow to use or holds up other work: a cache for a cost nobody has measured is more to maintain. Plain waste is never fine: work done again on input that has not changed, one request per item where one brings them all, independent reads one after another, a fixed wait where there is an event to wait for.
- Leave out scaffolding: temporary tests, debug output, answered TODOs.
- Comment code only where it cannot explain itself.
- Run the repository's formatter on the integrated tree, then the tests of what you built.
- Commit as you go on `pendulum/<issue>`, naming the checklist item.

## Making something faster

When an entry asks for speed or lower cost, climb towards one number and keep it to the end:

1. **Pick what somebody waits or pays for**, and one command that measures it on input of real size. Use processor time or a count only where a profile shows it is the wait.
2. **Measure first**, several times: the spread is the smallest gain you can claim. List what must not get worse: results, tests, memory, other waits.
3. **Profile, then change one thing**, the biggest first.
4. **Measure as often again** and compare medians. Commit a change that gains more than the spread with nothing listed worse; else take it out. Note every try.
5. **Repeat** from the profile. Stop at the entry's limit, when the next gain is not worth its code, or while the budget still covers the proof: pr.md names what is left, no later part does.

Never win by measuring less (smaller input, skipped tests, a warm cache). Check the result on input you did not tune on. Keep the measuring command in the repository, never as a time limit in a test; pr.md gives the first number, the last and the tries.

## Parts

Your PR delivers exactly the lowest open part's items, and stands alone: green, with nothing left broken for the next part. `$PENDULUM_IN/parts.md` describes the merged parts; fix each `Finding:` line in the design note, in this part's code and theirs. Pendulum starts the next part once this one merges. If this part cannot finish within the task card's budget, move its unfinished items to a later part in plan.json.

Next: pendulum-prove-acceptance.
