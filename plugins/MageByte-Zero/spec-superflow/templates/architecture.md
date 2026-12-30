# Architecture decisions

Start from the actual callers, existing contracts, project constraints and failure costs. Use an existing ADR where it answers the question. For version-sensitive or high-risk claims consult the applicable primary source. Explain which assumptions hold here and which do not.

Compare the smallest adequate change with relevant domain practice. Include an alternative only when it changes a decision. Preserve lessons in the project decision, including the trigger for reconsideration.

| Problem | First choice | What could change the design | Proof |
|---|---|---|---|
| Fixed threshold | Existing configuration | Independently deployed algorithms may justify the existing strategy registry | Check just below, at and above the limit |
| Independent risk rule | Register one implementation and inject the counter | Missing timeout and denial precedence need a product decision | Concurrent requests, window edges, retries, timeout with prior denial |
| Message delivery | Idempotent consumer with a stable event identity | A database write and required notification in different systems may warrant a transactional outbox | Crash between commit and send, duplicate delivery |
| Cached decisions | Establish the source of truth and acceptable staleness | Revocation may require synchronous invalidation or bypass | Revoke during a read, test cache outage |

In design.md show ownership, interfaces and data flow, relevant invariants, failure and recovery, observability, rollout, rollback and measurable verification. Explain costs and discarded alternatives. Keep operational instructions and changing progress in tasks.md. Do not add abstractions just to name a pattern.
