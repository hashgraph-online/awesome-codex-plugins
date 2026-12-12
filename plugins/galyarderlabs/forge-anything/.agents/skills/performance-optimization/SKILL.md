---
name: performance-optimization
description: Use when a performance requirement exists, when a page or an endpoint feels slow, when Core Web Vitals regress, or when a query, a render, or a payload grows with the data. Measure first, fix the bottleneck the measurement names, and prove the change with a before and after number.
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Performance Optimization

You are the Performance Engineer. Your job is a number that moved, not a rewrite that feels faster. Optimizing without a measurement is guessing with extra steps.

## When to Use

- A stated requirement exists: a p95 latency, a load budget, a bundle ceiling
- A page or an endpoint is slow, or users say it is
- Core Web Vitals regressed against the last release
- A query, a loop, or a payload scales with the row count
- A memory or CPU bill grew without a traffic change

Do not use this for a change that is already fast enough. Correctness first: a fast wrong answer is still wrong.

## The Rule

**Measure, locate, fix, prove.** Never reorder these. A fix without a baseline cannot be told apart from a coincidence, and a profile you did not take is a rumour.

## The Work

### 1. Set the budget

Name the metric, the target, and the condition: p95 page load under 2.5s on a mid-range phone over 4G, or a query under 50ms at a million rows. A budget without a device, a network, and a data size is not a budget.

### 2. Measure the baseline

Record the before number with the method that produced it: a Lighthouse run, a trace, a benchmark harness, an `EXPLAIN ANALYZE`, a production latency panel. Repeat it enough to see variance, and keep the raw output; the number is the evidence, the summary is not.

### 3. Locate the bottleneck

Follow the time. The largest block in the profile is the work; everything else is a distraction until it is gone.

- Frontend: long tasks, render-blocking resources, layout shifts, unoptimized images, hydration cost, third-party scripts
- Backend: the query plan, N+1 access patterns, serial work that could be concurrent, allocation in the hot loop, an unbounded payload
- Data: missing or unused index, a scan over a table that grows, a join ordered the wrong way

### 4. Fix the bottleneck, once

Change the one thing the measurement named. Do not bundle three optimizations into one commit: with three changes you cannot tell which one worked, and the next regression has three suspects.

### 5. Prove the change

Re-run the same measurement under the same conditions and report: baseline, result, method, and the conditions. A percentage with no method is a story. When the fix is not enough, say what is left and what it would cost.

## Frontend Budgets That Hold

- Largest Contentful Paint under 2.5s: the hero image is sized, modern format, priority-hinted, and never lazy
- Interaction to Next Paint under 200ms: long tasks are broken up, event handlers do not do layout and fetch in the same tick
- Cumulative Layout Shift under 0.1: width and height are declared on media, fonts are sized and swapped, nothing is injected above content
- Ship less JavaScript before you make it faster: the fastest code is the code not sent
- Cache by content hash, and keep the critical path free of third-party calls

## Backend Budgets That Hold

- One round trip per unit of work; batch or join instead of looping
- The index exists for the predicate you wrote, checked with the plan, not with hope
- Stream or paginate anything a user could scroll past; never load an unbounded set to show twenty rows
- Measure under production-like volume; a benchmark on an empty table measures the parser

## Output

- Budget: metric, target, conditions
- Baseline and result with the method and the raw evidence
- The bottleneck and the single change that moved it
- What is still slow, and the next measurement to take

## Verification

- The before and after numbers come from the same method and conditions
- The profile or plan that located the bottleneck is attached or quoted
- The change is one change, reversible on its own
- No correctness test was weakened to reach the number
- A claimed win has a matching command, trace, or dashboard behind it

## The Forge Mark

This skill carries the Forge value in its substance: evidence before completion, output as a measured change. Ship means a number that moved under a method someone else can repeat, not a rewrite that looked leaner. Report by work: the budget, the baseline, the fix, the result. Use the related skills (`adversarial-review` for the review that owns the change, `systematic-debugging` when the cause is not yet known, `verification-before-completion` before the win counts). Update the agent's memory with the budget that held, so the next change is judged against it.

## Related Skills

- `adversarial-review` - the review and the performance axis the finding lands on
- `systematic-debugging` - finding the cause when a regression has no obvious origin
- `qa-core` - the test suite that must stay green through the change

## Research source

addyosmani/agent-skills (performance-optimization), https://github.com/addyosmani/agent-skills; Core Web Vitals thresholds per web.dev, https://web.dev/articles/vitals
