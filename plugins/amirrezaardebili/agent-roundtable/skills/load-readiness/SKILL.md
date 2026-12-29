---
name: load-readiness
description: Review capacity claims and load-test plans or observed evidence with an offline checklist; never generate live traffic.
---

# Load readiness

Use with performance-gate when scale, concurrency, high user counts, release capacity or response time materially affect the decision. A registered-user count, benchmark anecdote, or theoretical throughput is not a capacity measurement.

1. Establish scoped, separately approved isolated environment, synthetic data and non-goals. Do not start a load test, install tools, provision infrastructure or hit any host as part of this review.
2. Model total users separately from simultaneous active users, arrivals/second and HTTP requests/second; distinguish an iteration/business transaction from its component requests. Document workload mix, dataset size/shape and cache states, resource/config versions and dependencies.
3. Define agreed target p95/p99 latency, error-rate maximum and successful throughput minimum before measuring; retain a comparable baseline. Do not invent targets on behalf of an owner.
4. Plan smoke then target load, stress and sustained/soak when relevant (justify exemptions); bound duration, ramps, stops, isolation, rollback and recovery. Monitor generator headroom, dropped work, saturation, queue lag, locks, pools, CPU, memory, I/O and network as applicable, and data integrity.
5. Distinguish proposed tests from observed runs. Require measured peak concurrency, arrivals and requests per second, duration, sample count, latency, error and useful throughput, reproducibility and comparable infrastructure before a claim. Stop or mark HOLD if goals or stop criteria fail. Do not extrapolate to production from dissimilar fixtures.
6. Review evidence using the offline checker in this skill. It accepts a bounded JSON document on stdin; no network, file scan or execution. Use example.json as a fictional plan template. Code 0 = documented checklist complete, not proof or approval; 2 = incomplete; 10 = hold. Output never echoes input. Apply existing scope, security and performance gates and get separate approval before execution.

## Installed-project workflow

Invoke `$load-readiness` or `Roundtable: prepare a load test plan for this project`. Inspect only the authorized local project: manifests/lockfiles, routing and handler boundaries, architecture docs, existing test fixtures and dependency/resource definitions. Identify critical transactions, fan-out and likely constraints from those files; label inference versus observed facts. Ask only for missing materially important traffic distribution, load targets, SLOs, fixture/environment, and authorization boundaries rather than requesting data already documented. Propose a version-matched workload and test-script structure using synthetic accounts and a disposable instance with isolated queues and stores. Show the decision, scenario table, expected measurements and stop/rollback conditions before requesting separate approval for implementation or execution. No private source crosses the project boundary.

Before any execution, explicitly tell the owner this is defensive authorized validation, not an attack. Present exact proposed target/environment (isolated by default), allowed operations and test identity, workload and maximum rate/concurrency, time window, cost, impact, observer, abort criteria, rollback and whether real dependencies are involved. Ask for separate affirmative approval of this exact plan; never treat permission to analyze or prepare scripts as execution consent. No external traffic or unapproved endpoints.
