---
name: database-gate
description: Use when designing a database, ERD, relational schema, SQL query, index, migration, data integrity, tenant isolation, backup or database performance change.
---
# Database engineering gate

Use project-specific rules first. Confirm intended engine and exact version, workload/access paths, scope, data classification, tenant model, invariants, traffic/size estimates, and allowed environment. Unknowns stay unknown; ask before material changes. No DB connection, production diagnostics, migrations, destructive commands, exports, credential reads or external transmission without separate explicit authorization. Review source or supplied sanitized artifacts. Never treat a skill as permission.

## Deliverables and responsibilities
- Database architect: conceptual/logical/physical model, Mermaid ERD, cardinality, PK/FK/unique/check/not-null constraints, ownership, types/timezones/collation, normalization, retention and workload-specific index candidates. Specify business invariants and negative tests. Explain alternatives and tradeoffs, not a generic schema.
- Engine specialist: version-specific semantics, plan/row-count evidence, SQL/ORM N+1, transaction isolation, lock ordering, indexes, and write/storage cost. Compare comparable fixtures at two scales. No assumed performance gains; EXPLAIN ANALYZE actually executes the statement.
- Migration reviewer: exact proposed diff, compatibility with old/new app versions, expand/backfill/validate/contract where appropriate, lock/disk/time budgets, bounded resumable batches, stop triggers, recovery and restore evidence. No automatic DDL. PostgreSQL concurrent index operations and MySQL online DDL require engine/version-specific checks.
- Reliability: RPO/RTO, capacity, pooling, replication lag, failover/fencing, restore rehearsal and observability.
- Security and integrity: parameterized SQL, allowlisted dynamic identifiers, least privilege, tenant isolation, audit/retention, idempotency, concurrent write/retry tests. No secrets or real customer data.
- Reuse existing database reviewer, integrity reviewer, security gate and QA; author never approves their own diff. Separate migration from application release approvals.

## Evidence harness
Create an explicit sanitized JSON review with engine, version, scope, change kinds (design, query, migration, reliability, security), and independent checks. Each applicable check has status pass/hold/unknown and a nonempty evidence description with exact artifact or synthetic test reference. See example.json. Run `python3 scripts/check-review.py < review.json` from this skill directory. Exit 0 means evidence checklist complete only; 10 means HOLD; 2 means incomplete/invalid. The script reads only stdin, never executes SQL or opens a database. A checklist is not independent verification or deployment authorization.

For Laravel, inspect actual migrations, Schema builder, model relations, query builder and transactions; for Go inspect driver, context deadlines, transaction lifetime and pooling. Use separately reviewed database patterns and Laravel Boost only when relevant; verify recommendations in exact-version primary documentation. Redis is not a relational source of truth by default; justify consistency and fallback.
Primary references: https://www.postgresql.org/docs/ ; https://dev.mysql.com/doc/refman/ ; https://laravel.com/docs ; https://go.dev/doc/database/ .
