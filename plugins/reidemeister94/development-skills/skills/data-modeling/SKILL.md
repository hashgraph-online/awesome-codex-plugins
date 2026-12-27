---
name: data-modeling
description: "Use before changing stored data, schemas, imports or sync jobs, or when designing or reviewing a data model."
---

# Data modeling

Use the [design principles](../../shared/development-loop.md#principles) to find the simplest model that preserves the business rules.

## Establish the facts

Inspect the existing schema, real examples, writers and queries using authorized reads.
Describe what one record represents, what identifies it and how its lifetime ends.
Check each uncertain rule with a concrete case. Can an order contain the same item twice?
Keep accepted and rejected examples for tests.
Resolve questions that can change a relationship or constraint before writing schema changes.
Keep unknown requirements out of the schema.

## Choose a model

- Give each fact one owner. Translate external records into domain concepts at import.
- Combine entities only when they share identity and rules. A shared name field alone says little.
- Store independently constrained items as related rows. For example, a string like `P1:2,P7:1` cannot enforce product references or positive quantities.
- Use keys, uniqueness, references and checks to reject invalid records at the storage boundary.
  A design that permits a forbidden record is a HIGH defect. Stop and show the failing case before writing it.
  Apply the [decision rule](../../shared/development-loop.md#result-and-decisions) even when the user insists.
- Let growth add rows. Model history as events and configurable categories as data.
- Follow project naming and migration conventions. Choose types and indexes from actual reads and writes.
  Compare query plans at representative volume before adding indexes or partitions.

## Change and prove it

Keep applied migrations intact. Check compatibility with running code, replicas, downstream consumers and rollback.
For replicated tables, check how the consumer identifies rows and handles schema changes, deletes and value limits.
Match imports on a stable key and write only changed rows. Use exact types where rounding would create false updates.

Test on the project's database engine. Apply migrations from the previous schema and check that a repeat run is safe.
Prove accepted records load, invalid records fail, repeated imports change nothing and the main query returns the agreed result.
Document relationships, writers, readers, units, missing values and constraints in the project's data model guide.
Use an entity diagram when it makes the relationships easier to follow.
