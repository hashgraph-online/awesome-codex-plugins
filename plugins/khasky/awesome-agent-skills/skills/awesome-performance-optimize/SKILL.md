---
name: awesome-performance-optimize
description: "Makes code measurably faster against a slow real benchmark: profile, pick targets by Amdahl ceiling, build fast proxy benchmarks, prove they rank like the real one, iterate, confirm each gain on the full run. Use when asked to speed up or optimize code, a kernel or a benchmark score."
disable-model-invocation: true
license: MIT
metadata:
  author: Khasky
  tags: "performance, optimization, benchmark, profiling, multi-fidelity, subagents"
  documentation: "https://github.com/khasky/awesome-agent-skills/tree/main/skills/awesome-performance-optimize"
---

# Performance Optimize

Make a codebase faster on the benchmark that matters when that benchmark is too slow to run after every edit. The method has two clocks. A cheap *yardstick* (a proxy benchmark the agent builds for one target region) ranks candidate edits in seconds; the full benchmark confirms the few that survive. The yardstick is only trusted while a running statistical test shows it orders states the way the full benchmark does.

Three rules carry the whole skill, and each one exists because skipping it produced a fake speedup:

- **Every reported gain is a full-benchmark number.** A yardstick result is a reason to run the full benchmark, never a result. Never report the best number seen during the search: the final state is re-measured, and that measurement is the result.
- **An unvalidated yardstick may guide, never confirm.** Searching on a proxy with no fidelity check performs worse than not having a proxy at all: the search climbs the gap between the proxy and the objective. That is reward hacking, and the fidelity test in [`references/fidelity.md`](references/fidelity.md) is what stops it.
- **Correctness gates every state.** A state that fails the correctness check scores as the worst possible state, whatever its timing.

The method follows DuoDiscover (arXiv:2610.17184): agents pick their own targets, build yardsticks, and a rank-correlation test decides which yardsticks may be believed. The paper's ablation is the reason for the second rule: yardsticks without the fidelity test scored below the plain agent.

Reference files (load the one the run needs):
- [`references/yardsticks.md`](references/yardsticks.md): the kinds of yardstick, how each one lies, and noise control for any timed run. Read it before building the first yardstick.
- [`references/fidelity.md`](references/fidelity.md): noise estimation, resolved pairs, the Kendall tau test, and the validated / invalidated life cycle. Read it before the first full evaluation.
- [`references/fleet.md`](references/fleet.md): several workers in parallel under one orchestrator. Read it only when the user agrees to a fleet run.

## When this skill is the wrong one

- The question is *why* something is slow, why memory climbs, or whether the service holds under load, with no change asked for. That is awesome-performance-audit, which is read-only. Its findings are a good input here.
- The output is wrong, or a test fails. That is awesome-bug-fix. Optimizing broken code optimizes the bug.
- The change is a one-line fix with an obvious, large effect (a missing index, an N+1 query, a debug flag left on in production). Make it, measure before and after on the full benchmark, and skip the yardstick machinery: it pays for itself only when the full benchmark is slow and the gains are found by search.

## Phase 0 — The contract

Settle four things with the user before the first edit. If one is missing, ask; never invent an objective.

1. **The objective.** The full benchmark: the exact command, the metric it prints, and which direction is better. If several workloads are scored, how they combine (geometric mean of per-workload speedups is the usual choice, because it does not let one large workload drown the rest).
2. **The correctness contract.** The project's test suite, plus what "same behaviour" means for this code: byte-identical output, results equal within a stated floating-point tolerance, the same output on seeds the search never saw. A change that alters behaviour outside the contract is rejected, however fast.
3. **The budget.** Wall-clock time and the number of full-benchmark runs. A full run is the expensive unit; count it.
4. **What may not change.** The benchmark, its inputs, the tests and their fixtures, and the yardsticks once built are read-only to the search. Write this down; Phase 6 checks it.

Work on a branch or a separate worktree. Each kept edit is its own commit, so any state can be rebuilt, combined or reverted.

## Phase 1 — Baseline and noise

Run the full benchmark on the unchanged code at least three times; five when one run costs under a few minutes. Record every run, not only the median, in a run log kept outside the repository (the agent's scratch folder): run output is evidence, not repository content.

From the repeats, estimate the noise `sigma` as described in `references/fidelity.md`. The smallest effect this benchmark can show is about `2 * sigma` in log terms. If that floor is larger than the gains worth having (a benchmark that varies by 10 % cannot confirm a 3 % win), fix the measurement first, using the noise controls in `references/yardsticks.md`, or tell the user the target is below what the benchmark can see.

Done when: the baseline median, the run count, `sigma` and the smallest detectable effect are recorded.

## Phase 2 — Targets

Profile the code under the full benchmark's own workload, not under a toy input: a profile of a different workload ranks different hotspots. Use the platform's sampling profiler and keep frame pointers on, so stacks resolve.

For each candidate region, write down its share `w` of the measured time, taken from the profile rather than guessed. Amdahl's law bounds what any change to that region can buy:

- ceiling with the region made free: `1 / (1 - w)`;
- expected gain if the region gets `s` times faster: `1 / ((1 - w) + w / s)`.

Drop a target whose ceiling sits below the smallest detectable effect: no edit there can ever be confirmed. Rank the rest by expected gain per unit of effort, and keep the list: a target that stalls is replaced by the next one, not by guessing.

Done when: each kept target has a measured share, a ceiling, and a reason it can get faster (an algorithm, an allocation pattern, a memory layout, redundant work, a missing parallelism).

## Phase 3 — Yardsticks

For each target, build a yardstick: a separate script or harness, kept outside the code under change, that runs the target region and prints a score and a correctness flag. Pick its kind from `references/yardsticks.md` (reduced input, extracted harness, filtered test subset, deterministic counter, static cost model).

Measure its cost ratio: one full-benchmark run divided by one yardstick run. A yardstick is worth building when it is at least an order of magnitude cheaper; at a ratio below about 5, search on the full benchmark directly and skip this phase for that target.

Only the yardstick's ordering of states matters, never its absolute numbers: a yardstick that reports milliseconds for a function and a full benchmark that reports requests per second agree perfectly if they rank edits the same way.

Done when: each yardstick runs on the current state, prints a score and a correctness flag, and has a recorded cost ratio.

## Phase 4 — Fidelity

Each yardstick carries a status, kept in the run log: *untested*, *validated* or *invalidated*. The full test is in `references/fidelity.md`; in short, a yardstick is validated when, over at least six states the full benchmark can tell apart, Kendall's tau between yardstick and full-benchmark scores is at least 0.5 and a permutation test puts it below p = 0.05.

- Re-run the test after every full-benchmark run, because each run adds a state. A yardstick validated early can drift as the code changes under it.
- Invalidated: stop using it for promotion. Rebuild it (a larger input, a fuller harness, a different kind), or move to the next target.
- Significantly negative tau: the yardstick rewards the opposite of the objective. Change its kind, not its parameters.

Done when: every yardstick in use has a status backed by the states recorded so far.

## Phase 5 — The inner loop

One edit per iteration, on one target:

1. Make the edit.
2. Run the correctness flag first. Failing: revert, and log the attempt with the reason.
3. Run the yardstick enough times to see past its own noise. Better: commit. Not better: revert. Log every attempt either way; the dead ends are part of the report, and they stop a later iteration from retrying them.

Promote the current state to a full-benchmark run when the yardstick gain gathered since the last confirmed state, scaled by the target's share `w`, predicts a full-benchmark change above the smallest detectable effect. Do not promote on every small win: full runs are the budget, and a gain below the floor cannot be confirmed anyway. With an untested yardstick, promote earlier, because those full runs are also what validates it.

## Phase 6 — Confirmation

For a promoted state:

1. Run the full test suite and the rest of the correctness contract. Any failure rejects the state.
2. Run the full benchmark at least three times. Accept the gain when the median improves on the last confirmed state by more than `2 * sigma` and the confidence interval of the difference excludes zero.
3. Accepted: this state becomes the new base for every target. Rejected: return to the last confirmed state; the commits stay in the log.
4. Feed the new pair (yardstick score, full score) into the fidelity test of every yardstick that scored this state.

Before the final report, check the read-only list from Phase 0: the diff of the benchmark, its inputs, the tests and their fixtures against the starting commit must be empty. Then read the final diff once as a reviewer and look for the shortcuts a search finds on its own:

- work skipped because the benchmark never checks its result;
- results cached across runs, keyed on the benchmark's own inputs;
- special cases for the benchmark's input sizes or values;
- work moved outside the timed region: into setup, teardown, a background thread that finishes after the timer stops, or a warm-up the benchmark does not count;
- precision or limits reduced past what the correctness contract allows.

Any of these found is reverted and reported, not kept with a note.

## Stopping

Stop when the budget is spent, when no target left has a ceiling above the smallest detectable effect, or when three targets in a row produce no confirmed gain. If no yardstick for a target ever validates, the method falls back to search on the full benchmark, which is slow; say so and ask whether to continue at that cost rather than climbing an unvalidated proxy.

## Several workers in parallel

With a runtime that can run isolated subagents (each in its own worktree or clone) and a budget that allows it, the same loop scales to a fleet: one worker per target, one orchestrator that never edits code, and one queue for full-benchmark runs so that parallel runs do not distort each other's timings. Ask the user before starting one: a fleet multiplies the cost of the session. The roles, the orchestrator's actions and the worker brief are in `references/fleet.md`.

## Output

Lead with the confirmed result, then the evidence:

```text
Performance Optimize - <objective> - <date>
Result: <speedup> (95% CI <low>-<high>), <n> full runs per side, <machine and environment>
Baseline: <median> +/- <spread>   Final: <median> +/- <spread>
Correctness: <suite result>, <contract check>

Confirmed changes (largest first):
- <commit> - <target> - <what changed> - <full-benchmark gain with CI>

Yardsticks: <target> - <kind> - cost ratio <r> - tau <t> over <n> states - <status>
Rejected or reverted: <what was tried and why it was dropped>
Not verified: <workloads, platforms or inputs the full benchmark does not cover>
```

No yardstick number appears as a speedup anywhere in the report. A gain that only one workload carries is reported per workload, not hidden in the mean.

Done when: every confirmed change has a full-benchmark measurement and a passing correctness run, the read-only files are unchanged, and the report names what the benchmark does not cover.
