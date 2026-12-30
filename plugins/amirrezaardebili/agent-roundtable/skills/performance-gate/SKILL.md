---
name: performance-gate
description: Review performance hypotheses and repeatable measurements without accessing production.
---

# performance-gate

Define workload, latency percentiles, throughput, error rates, resources and baseline. Compare same fixture/cold-warm conditions using approved local environment; avoid real private traffic. Report raw method, variance and uncertainty. Never infer speedup from code change alone. Escalate production testing for separate authorization.

## Evidence-based optimization checklist

1. Set a user-relevant target or budget (do not invent an agreed SLO). Define request mix, concurrency, dataset scale, runtime version, hardware, cache and warm-up conditions.
2. Establish the baseline or explicitly report that measurement is missing. Compare per-operation and end-to-end latency (including tail latency where meaningful), throughput, errors, CPU, memory, I/O, network, database calls and cost as applicable.
3. Identify bottlenecks from scoped evidence, not fashionable tools. Compare no change, the smallest reversible change and any justified larger alternative; articulate expected mechanism, risk, maintenance and cost.
4. Define representative isolated measurement and regression tests in the same conditions, repeated trials and stop/rollback criteria. Preserve correctness, security, privacy, accessibility, data integrity and reliability. No weakening validation, authorization or durability for a benchmark score.
5. Present measured results as measured, expectations as hypotheses and missing evidence as unknown. Do not claim a percentage improvement without a comparable baseline. Avoid unneeded dependencies, rewrites and premature optimization; verify supported stable versions and compatibility from official evidence where authorized.

Review only by default. Separate approval is required to run tests, benchmarks, install tools, change files or access live environments.
