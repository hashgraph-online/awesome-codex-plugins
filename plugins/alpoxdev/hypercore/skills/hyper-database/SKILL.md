---
name: hyper-database
description: "Use this skill when asked to design or review database schemas, migrations, queries, indexes or database operations. Do not use it for application code that changes no schema, query, index, or database setting."
compatibility: "Needs file read and search over the target repository and write access for `.hyper/database/`. The bundled detector needs bash 3.2+ and jq 1.6+. Running EXPLAIN, a migration linter, or a restore test needs the engine client against a local or disposable database; production access stays gated."
---

# Hyper Database

- **Purpose**: Detect repository database engines, design or review schemas/migrations/queries/DBA operations from access patterns and measured plans, and save a verified Korean report.
- **Do not use when**: Editing application code with no data-layer change, running ad-hoc dataset analytics queries, writing generic database essays, or committing existing changes.
- **Input**: Target repository or schema/query files, workload access patterns and volume constraints, and requested database goal.
- **Output**: Online-safe schema/migration/query edits (in write modes) plus `.hyper/database/<slug>/report.md`.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver the requested model, migration, tuned query, engine choice, operations plan, or review grounded in repository evidence and verified with a saved report.
</purpose>

<routing_rule>
Use this skill when the requested output is a database artifact or finding: data model or schema, DDL or migration, plan-backed index/query change, engine choice, database configuration, operations runbook, or review of any of these.

| Detected engine | Engine guide |
|---|---|
| PostgreSQL, including pgvector, PostGIS, and TimescaleDB | [engines/postgres.md](engines/postgres.md) |
| MySQL, MariaDB, Percona Server | [engines/mysql.md](engines/mysql.md) |
| SQLite, libSQL, Cloudflare D1 | [engines/sqlite.md](engines/sqlite.md) |
| Redis and Valkey | [engines/redis-valkey.md](engines/redis-valkey.md) |
| MongoDB | [engines/mongodb.md](engines/mongodb.md) |
| Amazon DynamoDB | [engines/dynamodb.md](engines/dynamodb.md) |
| Apache Cassandra and ScyllaDB | [engines/cassandra-scylla.md](engines/cassandra-scylla.md) |
| Vitess, PlanetScale, CockroachDB, TiDB, YugabyteDB, Neon, Supabase, Turso | [engines/distributed-sql.md](engines/distributed-sql.md), after the wire-protocol guide |
| ClickHouse, time-series, vector, and search engines | [engines/analytical-and-special.md](engines/analytical-and-special.md) |

Do not use it when:

- the output is application code, API handlers, or UI screens adding no table, column, index, key pattern, query shape, or database setting
- the output is a dashboard, BI report, or dataset calculation rather than how data is stored or served
- the output is a generic article or reusable skill folder about databases, or only a Git commit/push/PR
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver the requested model, migration, tuned query, engine choice, operations plan, or review grounded in repository evidence and verified with a saved report. |
| Trigger | Design or review database schemas, migrations, queries, indexes or database operations. |
| Scope | Detect engines; pick mode; read neutral rules and matching engine guides; edit only covered schema/migration/query/index/config/test files; verify; write `.hyper/database/<slug>/report.md`. Shared/staging/production execution, data deletion, and billing actions are out of scope unless explicitly requested in this run. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Target schema, migrations, queries, configs, and plans first; then this package's rules and dated engine guides. Every finding cites `file:line`, command output, or a rule ID. |
| Tools | File read, search, edit, and shell for `scripts/detect-engines.sh`, disposable engine clients, ORM migration tools, and linters. Missing runtime tools mark checks `not run`, never `passed`. |
| Loop | One bounded repair loop in `design`, `change`, and `tune` (at most two repair passes lowering failing critical/high checks with zero regressions). `review`, `choose`, and `operate` run once. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Every critical/high finding in scope is fixed and re-verified or reported with its blocker, or the run stops at a credential, non-disposable DB statement, destructive command, paid resource, or spent repair budget. |
</instruction_contract>

<activation_examples>
Accept: design or review database schemas, migrations, queries, indexes or database operations.
Reject: Editing application code with no data-layer change, running ad-hoc dataset analytics queries, writing generic database essays, or committing existing changes.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
One bounded repair loop in `design`, `change`, and `tune` (at most two repair passes lowering failing critical/high checks with zero regressions). `review`, `choose`, and `operate` run once.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/engine-detection.md](rules/engine-detection.md)
- [rules/database-workflow.md](rules/database-workflow.md)
- [rules/validation.md](rules/validation.md)

By task

- [report-template.md](references/report-template.md)
- [data-modeling.md](rules/data-modeling.md)
- [schema-changes.md](rules/schema-changes.md)
- [operations.md](rules/operations.md)
- [migration-tooling.md](references/migration-tooling.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Locate the target and prior work → `scope` | Target paths and prior state recorded | Prevents duplicate migrations or lost findings after compaction |
| 1 | `scope` | Detect each database engine → `engine` | One Korean routing line per engine with file and signal quoted | Guessing engine versions or ORMs causes invalid DDL and lock hazards |
| 2 | `engine` | Record access patterns and mode → `mode` | Mode and access-pattern inputs explicitly stated (or one question asked) | Designing schemas or indexes without access patterns optimizes the wrong queries |
| 3 | `mode` | Apply engine-specific checks → `rules` | Every finding cites rule ID, severity, `file:line`/output evidence, and fix | Memory-only reviews miss engine-specific lock and consistency traps |
| 4 | `rules` | Gate writes and assess locks → `change` | Changed files saved with lock, rewrite scope, and rollback documented | Offline table rewrites or irreversible DDL cause production outages |
| 5 | `change` | Verify on a disposable target → `verification` | All runtime checks recorded (`passed`, `failed`, or `not run`) without touching non-disposable DBs | Unmeasured tuning claims and `EXPLAIN ANALYZE` on live DBs risk false wins or writes |
| 6 | `verification` | Reconcile report with changes → `report` | Report verified on disk matching edited files and zero secrets exposed | Ensures DBA-grade traceability for downstream execution or review |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I run `detect-engines.sh` and quote the exact file and signal for every routed engine? (Yes/No) | Step 1 |
| 2 | Were access patterns, volumes, and invariants stated (or asked once) before any schema or index decision, and did `review` mode make zero edits? (Yes/No) | Step 2 |
| 3 | Does every schema change on populated data state its lock, table rewrite impact, and rollback per `rules/schema-changes.md`? (Yes/No) | Step 4 |
| 4 | Did zero unapproved statements (including `EXPLAIN ANALYZE`) run against shared/staging/production DBs, and are unrun checks marked `not run`? (Yes/No) | Step 5 |
| 5 | Does `.hyper/database/<slug>/report.md` exist on disk with rule IDs, operations impact, and zero secrets or customer rows? (Yes/No) | Step 6 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Adding `ALTER TABLE orders ADD COLUMN status TEXT NOT NULL` on a large table and calling it safe -> Good: Using `rules/schema-changes.md` expand-backfill-contract steps and documenting lock type, batch backfill, and rollback.
- Bad: Running `EXPLAIN ANALYZE DELETE ...` against a staging database -> Good: Running `EXPLAIN` (without `ANALYZE`) or testing on a local disposable instance, because `EXPLAIN ANALYZE` executes the statement.
- Bad: Marking migration verification `passed` when no DB client was available -> Good: Recording static linter results and marking runtime execution `not run` with the missing client reason.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
