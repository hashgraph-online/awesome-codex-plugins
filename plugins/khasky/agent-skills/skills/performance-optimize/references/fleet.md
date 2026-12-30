# Fleet mode: several workers, one orchestrator

The single-agent loop in `SKILL.md` scales out when the runtime can run isolated subagents and the user has agreed to the cost. Each worker owns one target end to end; the orchestrator owns the budget, the full-benchmark queue and the decisions about which workers continue. There is no central plan that splits the work in advance: workers find their own targets from the profile, and the orchestrator reacts to what they confirm.

Ask before starting. Name the number of workers, the wall-clock budget, and the fact that the session's cost grows with both. Without a yes, run the single-agent loop.

## Roles

| Role | Where it runs | Owns | Never does |
|---|---|---|---|
| Orchestrator | The main session | The contract from Phase 0, the run log, the full-benchmark queue, the confirmed state, the fidelity test | Edits code under optimization |
| Worker | One subagent each, in its own worktree or clone of the repository | One target: its profile, yardstick, inner loop and commits | Runs the full benchmark itself, edits the benchmark or tests, spawns subagents, starts another optimization run |

Isolation matters twice: workers must not overwrite each other's edits, and their yardstick timings must not compete for the same cores. Give each worker its own working copy, and keep the number of workers below the number of cores the yardsticks need to run undisturbed. Where the runtime caps concurrency, defer to the cap.

## The full-benchmark queue

Full runs go through one queue that the orchestrator serves, one or a few at a time, on a machine that is otherwise quiet or on a dedicated runner. Several full runs in parallel on a busy machine inflate `sigma` and can turn a real gain into noise or the reverse. A worker submits a commit; the orchestrator runs the correctness contract and the full benchmark, applies the confirmation rule from Phase 6, updates the fidelity test of every yardstick that scored the state, and sends the result back.

## Orchestrator actions

Check each worker's short summary at a fixed interval (after every full run it submits, or every so many minutes of wall clock) and take one of these actions:

- **Spawn**: start a worker on the next target from the ranked list, from the current confirmed state.
- **Terminate**: stop a worker with no confirmed gain after a set number of full runs, or whose yardsticks keep getting invalidated. Its log stays.
- **Transfer**: start a worker from the best confirmed state rather than from the baseline, so new work builds on what is already proven.
- **Combine**: apply the confirmed commits of several workers to one state, then send that state through the full benchmark. Gains from different targets do not simply multiply: two changes can compete for the same memory bandwidth or undo each other's layout. A combination is a new candidate, confirmed like any other. If the commits conflict, take the better branch alone.
- **Brief**: tell running workers what the fleet has learned: a yardstick kind that failed for a similar target, a shortcut that was reverted, a change that shifted the profile.
- **Allocate by progress**: give more of the remaining budget to the workers whose confirmed gains are growing, and less to the ones that are stuck.

The paper behind this skill found each of these actions worth something on its own: removing any one of them lowered the result. Transfer and combine carried the most.

## Worker brief

The brief is everything a worker knows, so it carries:

1. The contract: the full benchmark's command and metric, the correctness contract, the read-only list.
2. The target: its region, its measured share of the time, its Amdahl ceiling, and why it was picked.
3. The starting commit, and the instruction to commit each kept edit separately.
4. What the fleet already knows about this target and about yardsticks that failed.
5. The return shape: the commit to submit, the yardstick's kind and cost ratio, the yardstick gain the worker expects, and every attempt made, kept or reverted.
6. The limits: no full-benchmark runs, no edits outside the target unless the brief allows them, no subagents.

## Report

The final report in `SKILL.md` stays the same. Add a line per worker: its target, how many full runs it used, what it confirmed, and why it stopped.
