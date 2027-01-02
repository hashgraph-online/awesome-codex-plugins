# Declarations: what a model means

A declaration is a structured statement of what a model means: what one row is,
which rows are in, what each column is, and what was assumed. It travels in the
same payload as the edits, beside them, and works on `transform plan` and on
`semantic define|update|plan`. What you must and must not do is in `SKILL.md`;
this file is the payload's shape and what each field becomes.

## The payload

```json
{"edits": [...],
 "declarations": [
   {"model": "fct_orders",
    "description": "One row per order placed through the web store.",
    "grain": ["order_id"],
    "population": {
      "rule": "Completed and shipped orders; cancelled and returned orders are excluded.",
      "filters": [{"column": "status", "excludes": ["cancelled", "returned"]}]
    },
    "columns": {
      "order_id":    {"role": "key", "description": "..."},
      "customer_id": {"role": "foreign_key", "references": "dim_customers.customer_id", "null_rule": "never"},
      "ordered_at":  {"role": "time", "description": "..."},
      "order_total": {"role": "measure", "aggregation": "sum", "additivity": "additive", "unit": "currency:USD"},
      "share_of_day":{"role": "measure", "aggregation": "sum", "additivity": "non_additive", "unit": "fraction"}
    },
    "assumptions": [
      {"decision": "Which order statuses count as revenue",
       "chosen": "completed and shipped",
       "evidence": "precedent",
       "detail": "every model reading stg_orders.status excludes cancelled and returned"}
    ]}
 ]}
```

`edits` may be left out when the payload only declares models that already
exist.

## Fields

| Field | Values |
|---|---|
| `role` | `key`, `foreign_key`, `dimension`, `time`, `measure`, `attribute` |
| `additivity` | `additive`; `semi_additive` (does not add across time: a balance, a running or season-to-date total); `non_additive` (a ratio, a share, a distinct count) |
| `unit` | `currency:<ISO code>`, `fraction` (0 to 1), `percent` (0 to 100), `count`, or a plain unit such as `days` |
| `date_format` | on a text column that holds dates: the one format they are written in, such as `YYYY-MM-DD` or `YYYY-MM-DDTHH:MI:SS.FF3Z` ([the tokens](#dex_date_format-a-text-columns-date-format)) |
| `null_rule` | `never`, or a sentence saying what NULL means in this column |
| `freshness` | on the column with role `time` only: `{"max_lag": "<n><unit>", "deadline": "HH:MM", "timezone": "<IANA zone>", "days": [...], "lead": "<n><unit>", "basis": "business" \| "capture"}`, how far the column's newest value may trail the warehouse's clock, by when each day it must hold that day's data, or both ([below](#freshness-how-old-the-newest-row-may-be)). `max_lag` is a whole number and one of `s`, `m`, `h`, `d`, `w` (`30m`, `6h`, `2d`), written back in its largest unit (`360m` is `6h`); `deadline` is a 24-hour time of day (`07:00`), `timezone` is required with it, and `days` (`mon` to `sun`, or the full names) limits it to those weekdays; `lead` (with a `deadline` only, a minute or more and under a day) is how long before the deadline the model's run is triggered where it is not `orchestration.deadline_lead`, the lead `maintain reconcile` proposes for a deadline at risk; a block states a `max_lag`, a `deadline`, or both; `basis` is `business` where the column is the event's own time and `capture` where it is when the row was loaded |
| `continuity` | on the column with role `time` only: `{"grain": "<grain>", "by": ["<column>", ...]}`, that the column has no gap ([below](#continuity-no-gap-in-the-time-column)). `grain` is `second`, `minute`, `hour`, `day` (the default), `week` (ISO, starting Monday), `month`, `quarter` or `year`; `by` names the key columns gaps are searched per value of, and is empty by default (the whole model) |
| `not_future` | on the column with role `time` only: `true`, or `{"timezone": "<IANA zone>", "tolerance": "<n><unit>"}` with either or both, that no value is later than the warehouse's clock ([below](#not-in-the-future-no-value-ahead-of-the-clock)). `timezone` is the zone the column's values are written in, required on a date column; `tolerance` is written as `max_lag` is (`30s`, `5m`) and is none by default |
| `partitions` | model-level, on an incremental model only: `{"grain": "day" \| "hour", "start": "YYYY-MM-DD", "column": "<time column>"}`, that an orchestrator builds the model in UTC time partitions from `start`'s midnight ([below](#partitions-an-incremental-model-built-in-time-windows)). `column` names the `role: time` column the window is cut on, and may be left out where the model has one |
| `references` | `<model>.<column>`, a model, seed or snapshot the project has, or one an installed package has (a package's staging model, say) where the project defines none of that name |
| `population.parent` | `{"model": <model, seed or snapshot, the project's or an installed package's>, "key": {<output column>: <parent column>, ...}}`: the entity the model holds one row per. Use it when every parent should be in the model (a parent with no children included), so verification counts the parents missing from it, and the plan warns when the SQL is driven from a relation unrelated to it (`check: population_parent`). A population that only has a `rule` is `prose` under `population_contract`: nothing can run it |
| `evidence` | `request` (what the request settles), `contract` (what the project's declared columns, tests or metric filters settle), `precedent` (how sibling models decide the same thing), `data` (what profiling showed about the data, never the intended population or NULL policy), `default` (the conventional analytics-engineering choice, including a reasonable choice where wording leaves the question open). Name `request` or `contract` only when that source settles the choice: "per account" alone does not say whether accounts without events belong, so that choice is a `default` |

| `assumptions[].column` | optional: the output or source column the decision governs. `data.identifier_conversions` reads it: a conversion that drops, merges or respells identifiers of a column an assumption names is `declared` rather than `undeclared`. Use it when a repair excludes identifiers of a second scheme or merges `7` and `007` on purpose, with the evidence that settles it. Join coverage reads it too: on an INNER join used as a filter, an assumption naming the driving key column (or a `population.filters` entry on it) says the unmatched rows are meant to be dropped, so the join is `satisfied` rather than `join_orphans`, unless the key declares a `references` to the joined relation, which requires every non-null key to match whatever an assumption says |

A field Dex does not know is refused by name, so a typo cannot silently drop
part of a declaration.

## What it renders into

The declaration is written into the model's **existing** YAML entry, wherever in
the project it lives. A model with no entry gets one beside its SQL, named for
it, which is where the scaffold puts one. Dex never writes a second entry for a
model, which dbt refuses.

One model has no entry to write into: a project override of a package model the
package documents (`prerequisite-repairs.md`). dbt gives the package's entry to
the override, so any project entry is a second one. The declaration is refused,
naming the package's file and the project's, and the override owes none: declare
the models that read it.

| Declared | Written as |
|---|---|
| `description` (model or column) | dbt's own `description` |
| a single-column `grain` | `unique` and `not_null` tests on that column |
| `null_rule: never` | `not_null` on that column |
| `references`, whatever the `role` | a `relationships` test (`arguments: {to, field}`): every non-null value exists in the parent, and `maintain verify` holds a join the model makes into that parent to the same claim, on a LEFT join too |
| a fact a generated test checks, where `declarations.render_tests` turns it on | that generated test, tagged with its cadence ([below](#generated-tests-an-opt-in-switch-and-a-cadence-tag)) |
| `grain`, `population`, `assumptions` | model `config.meta.dex` |
| `role`, `null_rule`, `aggregation`, `additivity`, `unit`, `date_format`, `references`, `freshness`, `continuity`, `not_future` | column `config.meta.dex` |

A PII stamp is not a declaration field and never needs one: on a model the plan
creates, every column that carries a flagged input through gets
`config.meta.contains_pii` and `pii_category`, and the model `contains_pii`,
whether or not the plan declares anything, in the same entry the declaration
writes. That covers a column carried unchanged or under an alias, and one
passed through a function that keeps its value (a cast, `lower`/`upper`/`trim`,
`coalesce`, `min`/`max`, `any_value`, `lag`). A measuring aggregate
(`measured`) and a constant standing in for a flagged column (`redacted`) are
not stamped; a hash or any other expression is `unresolved`, warned about and
left to a person. A hand-written mark is kept,
and one saying the column is not PII is reported as a `disagreement` rather than
overwritten. A model that already exists is reported under `data.pii_metadata`
and its YAML is not written.

Every test Dex renders carries `config: {meta: {disable_test_samples: true}}`,
as does a `not_null` or `unique` that `maintain reconcile` adds,
so where the Elementary package's test materialization runs (0.20.0 and later)
it keeps no sample of the test's failing rows, which are key values. Without
Elementary the flag does nothing; remove it in review to keep samples on a
test. A test the column already lists is kept as written (apart from a
changed `references`, below), under the key it already uses, so it gains no
flag.

The rendered `unique`, `not_null` and `relationships` are dbt's own tests, kept
under their own names because dbt, its packages and tools such as
dbt_project_evaluator recognise a primary key by them. On failure they return
the failing values. So on a column marked as personal data (`contains_pii`,
`pii`, `is_pii` or `pii_category` under its `config.meta`, including the mark a
plan stamps on a model it creates), each one the plan adds also carries
`config: {store_failures: false, store_failures_as: ephemeral}`. dbt applies
`store_failures_as` last, over `store_failures` at every level, so the test's own
`ephemeral` is what beats a project's `+store_failures_as: table`, its
`store_failures` setting and dbt's `--store-failures` flag: no failing value is
copied into an audit table. A `not_null` or `unique` that the scaffold or
`maintain reconcile` adds to such a column gets the same setting. Two copies
stay out of reach: Elementary's samples on a release before 0.20.0, which
ignores the flag above (the plan warns), and the temporary table Elementary's
test materialization builds while the test runs. The generated tests below
return counts only, so neither copy holds a value. Declaring again merges: a key the new declaration states replaces the old
one, and a key it leaves out is kept. `population` merges one level further, so
adding a `parent` keeps the `rule` and `filters` declared earlier. Every byte outside the keys above, comments
included, stays where it was.

A project that declared its models before the flag was added has bare
`not_null`, `unique` and `relationships` tests. Dex cannot tell those from tests
a person wrote, so declaring again leaves them bare, and they get neither the
flag nor a claim. To bring one up to date, delete the test and declare again:
Dex renders it with the flag and its claim. Or add the flag by hand under the
test's `config.meta`, as above, and the next declaration adds the claim,
provided the test is otherwise exactly what Dex renders. Do not
write it as a top-level `meta`: Dex reads that as your own configuration, and
`maintain reconcile` then no longer removes that `not_null` when the column
starts accepting NULLs.

### The claim each test checks

Each test a declaration renders names the declared fact it checks, the
**claim**, at `config.meta.dex.claim`, beside the Elementary flag:

```yaml
- unique:
    config:
      meta:
        disable_test_samples: true
        dex:
          claim: 20bd854de99db020
```

A test's name and dbt's `unique_id` are built from the model, the column, the
test and its arguments, so they change when any of those do. The claim id does
not. Use it to name the fact a test checks across runs: one incident while a
test keeps failing, and the last run in which a claim was checked and passed.

| Declared | Claim | Test |
|---|---|---|
| a single-column `grain` | `grain`, the column, `check: unique` | `unique` |
| a single-column `grain` | `grain`, the column, `check: not_null` | `not_null` |
| `null_rule: never` | `null_rule`, the column | `not_null` |
| `references` | `references`, the column, the parent it names | `relationships` |

- **How the id is made.** It is the first 16 hex characters of a SHA-256 over
  the claim: the model's label (`dim_teams.v2` for a version), the declared
  field, its columns and its parameters, with names folded to lower case. It is
  never made from the test's name. Two facts on one column get two ids,
  including the two tests of one grain, since either can fail alone. A grain
  column also declared `null_rule: never` has one `not_null`. It carries the
  claim of the fact rendered first: the null rule's when both are declared
  together, and the grain's when the null rule is declared after it.
- **After the first render, the file holds the id.** A test the column already
  lists by name is left as written. Renaming the test (`name:`), declaring the
  same fact again or editing the rest of the declaration leaves its claim alone,
  and a plan shows no diff on it. Read the id from the file, not by recomputing
  it. A model renamed with `transform rename` keeps its tests' ids, since the
  rename does not touch them. A new model that later takes the old name and
  declares the same facts derives the same ids, so a history kept across a
  rename should key on the claim and the tested node, not the claim alone.
- **A changed `references` moves Dex's own test.** Declaring the column again
  with another parent rewrites the listed `relationships` test whose claim is
  the claim of the parent it replaced: its `to:`, its `field:` and its claim
  change in the same `schema_yml` edit, and everything else on the test (a
  `name:`, a `severity`, the Elementary flag) stays. The old parent is the one
  the column's YAML stated, or the one the test's own `to:` and `field:` name.
  A `relationships` test with no claim, with the claim of any other fact, with
  arguments other than `to` and `field`, or whose YAML another test aliases is
  someone's: it stays as written, and the plan warns that the column declares
  one parent while its test checks another, so the build would test the wrong
  one. Point that test at the declared parent, or delete it and declare again.
  A stale render beside a test that already checks the new parent also stays,
  since dbt would read two tests of one name, and the plan warns you to remove
  it.
  Declaring the same parent again changes no byte. A respelling that differs
  only in case is the same fact: the test stays as it is, and only the
  column's `references:` takes the new spelling.
- **Tests Dex rendered before claims.** A test that is exactly what Dex
  rendered earlier (the flag, the same arguments, nothing else) gets its claim
  the next time the declaration renders, and that one key is the only change. A
  bare `not_null` or `unique` could have been written by a person, so it stays
  bare, as does a test with any other config or a claim already, a test
  whose YAML is an anchor another test aliases, and a version's inherited test,
  which only a declaration of the shared entry claims.
- **Tests that check no declared fact carry no claim.** The scaffold's tests
  and the `not_null` or `unique` that `maintain reconcile` adds are not
  declarations. `maintain reconcile` still treats a claimed `not_null` as Dex's
  own, and removes it when the column starts accepting NULLs.
- Neither dbt nor Elementary reads a `dex` key in a test's `meta`. Elementary
  copies a test's `meta` into its `dbt_tests` table, so the claim is also there.

### Generated tests: an opt-in switch and a cadence tag

The three tests above are the **built-ins**. They always render. A **generated
test** is one Dex writes for a declared fact the built-ins cannot check: a
composite grain, a population filter, a parent's population, a fraction's range,
a declared range, a text column's date format, an INNER join's coverage, a
referenced key's uniqueness, a history's measures, a time column's freshness, its
continuity, and that it does not lie in the future. This release renders twelve,
[`dex_unique_combination`](#dex_unique_combination-a-composite-grain),
[`dex_population_filter`](#dex_population_filter-a-population-filter),
[`dex_parent_population`](#dex_parent_population-a-parents-population),
[`dex_unit_range`](#dex_unit_range-a-fraction),
[`dex_range`](#declaring-numeric-and-date-ranges),
[`dex_date_format`](#dex_date_format-a-text-columns-date-format),
[`dex_join_coverage`](#dex_join_coverage-a-join-a-references-requires),
[`dex_referenced_key`](#dex_referenced_key-a-key-a-references-names),
[`dex_temporal_contract`](#dex_temporal_contract-a-historys-measures),
[`dex_freshness`](#dex_freshness-a-time-columns-freshness),
[`dex_not_future`](#dex_not_future-a-time-column-not-in-the-future) and
[`dex_continuity`](#dex_continuity-gaps-in-a-time-column). The switch
and the tag below are what every kind follows. Generated tests run in the
project's production runs. Dex does not run those and the project pays for them,
so two rules hold:

- **They are opt-in.** `declarations.render_tests` in `.dex/config.yml` turns
  them on. It is off by default.

  | Setting | Renders |
  |---|---|
  | `false` (default) | the built-ins only |
  | `true` | every generated test this release renders, kinds a later release adds included |
  | `[dex_every_run]` | the generated tests of that cadence, to start with the cheap ones |
  | `[dex_unique_combination, ...]` | the kinds it names, and no kind a later release adds |

  A list can mix test names and cadences. A name this release does not render
  turns nothing on: `dex config validate` reports it as `unknown_test_kind`, and
  the file still loads, so a config written for a later release works on an
  earlier one. `dex config set declarations.render_tests '[dex_every_run]'`
  shows the diff and writes it on `--confirm`. Turning tests on is the
  project's decision, not the agent's.
- **Each carries a cadence tag**, written as a dbt tag beside the sampling flag
  and the claim:

  ```yaml
  data_tests:
    - dex_unique_combination:
        arguments:
          columns: [order_id, line_number]
        config:
          tags: [dex_every_run]
          meta:
            disable_test_samples: true
            dex:
              claim: c52a973cba4cda23
  ```

  `dex_every_run` marks a test cheap enough for every production run, and
  `dex_scheduled` one that scans whole tables (an anti-join, a gap search). The
  tag is fixed per kind, never chosen per project. An orchestrator runs them
  apart: `dbt build --exclude tag:dex_scheduled` on every run, and
  `dbt build --select tag:dex_scheduled` on its own schedule. The Dex
  component does this for a Dagster project: each materialization leaves the
  `dex_scheduled` tests and the monitors out, by `tag:dex_scheduled
  tag:dex_monitor`, and the `dex_scheduled_checks`
  job `transform plan` derives runs them on
  `orchestration.scheduled_checks_cron`. The built-ins
  carry no cadence tag, so they run with every build. Keep the cadence tags
  on tests: a model, seed, snapshot or source carrying one is dropped by such
  an exclude together with its tests, so where the component materializes
  that node, or runs a test reading it, it falls back to one selector per
  test, which fails above 200 resources. A plan that puts the tag on a model,
  seed or snapshot the component materializes is refused; any other such
  node is noted.

A generated test checks the declaration as the entry states it once the plan's
declaration is merged in, not only the facts the payload restates. Declaring a
description alone renders the generated tests for a grain declared earlier, and
on a project that turns the switch on after declaring its models,
`transform declare` proposes the tests their declared facts imply (under the
proposal's `fields.generated_tests`), with no fact restated.

A generated test sits on the model entry (`data_tests:` beside `columns:`, or
in the version's own item for a version label) or under the column it checks.
Its claim tells two tests of one kind apart, so a model with two population
filters gets two tests. A generated test already listed is left as written. It
is matched by its claim, so a `name:` added by hand does not make Dex render it
again, or by the same test with the same arguments, which dbt would build into
the same node. A changed parameter is a new claim and renders a second test
beside the first: remove the old one in review, except a `dex_freshness`,
`dex_not_future` or `dex_continuity`, which the plan retires itself (see their sections).

Turning the switch off, or leaving a kind out of the list, renders no new
generated test and **removes none**: a test in the YAML is the file's.
Remove one by deleting it from the YAML.

**`data.generated_tests`** on the plan (and on `transform declare`) lists every
generated test the plan's declarations give, rendered or not:

| Field | Meaning |
|---|---|
| `render_tests` | the setting as the plan read it |
| `counts` | how many tests have each status |
| `tests[]` | per test: `model`, `column` (`null` on the model entry), `test`, `cadence`, `claim`, `variant` where a kind renders several tests on one model (`includes` or `excludes` for a population filter, `missing` or `unexpected` for a parent), `status` |

`status` is `added` (rendered by this plan), `already_listed` (already in the
YAML, so nothing changed), `not_rendered` (with `reason`: `render_tests_off`,
`kind_not_enabled` where a list leaves its kind out, `dialect_unsupported`
where the kind is on but not proved on the configured connector, or
`column_not_output` for a test reading a column the model's SQL provably does
not output: the column it sits under, or a model-level test's grain or parent
key), or
`listed_while_off` (in the YAML although the setting leaves its kind off; it
stays), `stale` (in the YAML, and its claim is one the declaration no longer
gives: it still runs as written; with `reason`, and on a freshness,
not-future or continuity test `kept`), or `retired` (a superseded
`dex_freshness`, `dex_not_future` or `dex_continuity` this plan removes, with `reason` and `replaced_by`, the claim
of the test that checks the column now). The key is absent when the
declarations give no generated test.

Each generated test states the connectors it supports: every connector
`maintain verify` runs the matching check on. On any other connector it renders
nothing, rather than a test whose answer nothing has held to `maintain verify`'s,
and the plan says `dialect_unsupported`; `maintain verify` still checks the fact
there.

#### What a generated test costs per production run

A generated test runs where Dex never connects, so the plan says what each one
costs per production run before anyone applies it. Every test the YAML holds
once the plan lands (`added`, `already_listed` and `listed_while_off`) gets a
`cost`, and so does a `stale` one, which stays in the YAML and runs as written
(unknown, `stale_test`, so its cadence total stays partial). A `retired` test
leaves the YAML with the plan and is not priced. A listed test is
priced from the arguments it keeps in the YAML, not the declaration's:

```json
{"status": "estimated", "estimate": 52428800.0,
 "relations": ["my-project.analytics.fct_orders"]}
```

or, where a size cannot be read, `{"status": "unknown", "reason": ..., "relation": ...}`.
The estimate is built from the relations the test reads (the model it sits on,
plus a parent, a snapshot or a join's two inputs for the kinds that read them)
and their sizes in production's catalog. The connector prices one statement
over those sizes the way it prices any statement: bytes on BigQuery, seconds
on the compute-time and database-load connectors, nothing on DuckDB.

Production is the connector's `prod` namespace, `<connector>.prod` in
`.dex/config.yml` (see [Naming production](init-and-dev-target.md#naming-production)).
Each model is read as its alias there. Its custom schema is named as dbt names
it in production: `<prod>_<custom>` under dbt's default, and `<custom>_<target>`
under the override `transform init --layered-schemas` scaffolds, which needs
`dbt_prod_target`. A source is read where it is declared, and only where the
source allowlist reaches. A view, and an ephemeral model, keeps no size: a test
over one scans what it reads, so it is followed through the compiled
manifest's lineage down to tables, and the views it passed through are listed
under the row's `through`. That lineage is what `ref()` and `source()` name, so
a view is followed only where its compiled SQL reads nothing else. A model the
compiled manifest does not hold is never named by guess, and
`ref('package', 'model')` resolves in that package only. A relation outside
prod's namespaces (a snapshot's literal `target_schema`, a model's own
`database`) is read only where the source allowlist reaches it. Dex reads
catalog metadata only (row counts and bytes), never a row.

`data.generated_tests.cost` gives the basis and the totals:

| Field | Meaning |
|---|---|
| `prod` | the production namespace the plan read |
| `paradigm`, `unit` | the connector's cost paradigm and the estimate's unit (`bytes`, `seconds`, or `null` on DuckDB) |
| `note` | what the number bounds: an upper bound on BigQuery, which bills only the columns read; a heuristic at the pinned warehouse's scan rate elsewhere |
| `read_at` | when the sizes were read |
| `lineage_parsed_for` | whether the manifest a view's lineage came from was parsed for `production` or `another target` (a view whose SQL branches on `target.name` can read other relations in production) |
| `relations[]` | each relation read: `relation`, `kind`, `object_type`, `rows`, `bytes`, or its `reason` |
| `per_run` | per cadence, `dex_every_run` and `dex_scheduled` apart: `tests`, `estimated`, `unknown`, `estimate` (the sum of the estimated ones) and `complete` |

A total with `complete: false` leaves out the tests it could not price, so it is
a floor. An unknown estimate says why, and Dex never guesses one:

| `reason` | Meaning |
|---|---|
| `prod_unset` | `<connector>.prod` is not set, so Dex does not know where production is |
| `relation_not_found` | production's catalog has no such relation (a model this plan creates, not yet deployed) |
| `no_size_in_metadata` | the catalog keeps no byte size: a view whose lineage the manifest does not hold, or Databricks, whose sizes only a billed `DESCRIBE DETAIL` reads |
| `custom_schema_naming` | the project's own `generate_schema_name` decides production's schema, and Dex does not run it |
| `prod_target_unset` | the layered naming needs the production target's name: set `dbt_prod_target` |
| `outside_allowlist` | a source outside the source allowlist; `prod` authorizes only where the project's models build |
| `not_in_manifest` | the compiled manifest does not hold the model (one this plan creates, or a project dbt has not parsed since), so its production name is not known |
| `untracked_input`, `lineage_unverified` | a view whose compiled SQL reads a relation its lineage does not name, or one dbt has not compiled, so its inputs are not all known (a dev build compiles it) |
| `placement_changed` | this plan changes where the model builds (its alias, schema or database, or `dbt_project.yml`), or changes a source whose new placement cannot be resolved from its YAML. A fully named source is priced at its new location |
| `stale_test` | a listed test the declaration no longer gives, which still runs as written |
| `relation_unnamed`, `relation_unresolved` | an input the plan could not name, or a source the compiled manifest does not hold |
| `metadata_read_billed` | the catalog read itself bills (Redshift Serverless wakes its workgroup), so a plan does not read it unasked |
| `metadata_unreadable`, `connection_unavailable`, `no_size_estimator`, `estimate_failed`, `lineage_too_deep` | the read or the price failed (its exception type in `detail`), no connection opened, the connector prices nothing from sizes, or the views ran more than 12 deep |

Reading the catalog is free on DuckDB, BigQuery (the table API), Snowflake
(`SHOW`), Postgres, Redshift provisioned, ClickHouse and Trino. Databricks'
free listing carries no size, and Redshift Serverless bills a wake, so both
report the estimate unknown rather than spend. A Serverless endpoint is told apart
before any connection, from `redshift.workgroup` or the endpoint host, and a
Redshift connection a host supplies, whose compute Dex cannot tell, is not
opened either.

#### `dex_unique_combination`: a composite grain

A declared `grain` of two or more columns (`grain: [order_id, line_number]`)
renders `dex_unique_combination` on the model entry, tagged `dex_every_run`, on
every connector. (A one-column grain renders dbt's `unique` and `not_null`
instead.) It fails when two rows share the grain, and it agrees with
`maintain verify`'s `grain_broken`:

- **The same count.** dbt's `failures` is the number of rows beyond the first
  of each grain value, which is `grain_broken`'s `duplicate_count`.
- **NULL is a value.** Two rows `(1, NULL)` share the grain on both sides, as
  `SELECT DISTINCT` and `GROUP BY` treat them.
- **Counts only.** The test returns one row holding that count, never a key
  value, so Elementary's sampling of failing rows has no key to keep even
  where the per-test flag is ignored.

The test needs its generic test macro in the project. The plan that first
renders it adds `macros/dex_unique_combination.sql` (the
[shipped macro](macros.md#dex_unique_combination)) as a `macro_sql` diff where
neither the project nor the plan defines `{% test dex_unique_combination(`. A
copy the project already has is left alone; `transform macro
dex_unique_combination` diffs it against the shipped one.

#### `dex_population_filter`: a population filter

Each list a `population.filters` entry declares renders `dex_population_filter`
under that filter's column, tagged `dex_every_run`, on every connector:

```yaml
columns:
  - name: status
    data_tests:
      - dex_population_filter:
          arguments:
            excludes: [cancelled]
          config:
            tags: [dex_every_run]
            meta:
              disable_test_samples: true
              dex:
                claim: 6f0c2d1e9a4b7c35
```

One test per list: a filter stating both `includes` and `excludes` renders two,
each its own claim, and so does a second filter. The values go into the claim
as written, so `Paid` and `paid` are two claims. It fails when a row breaks the
filter, and it agrees with `maintain verify`'s `population_contradicted`:

- **`excludes`**: a row whose column holds an excluded value breaks it. A NULL
  holds no value, so it never breaks an `excludes` list.
- **`includes`**: a row whose column holds a value outside the list breaks it,
  and a NULL counts as outside. The finding states those NULLs apart, as
  `null_rows`, inside `contradicting_rows`.
- **The same count.** dbt's `failures` is the number of rows that break the
  filter, the finding's `contradicting_rows`.
- **The same comparison.** Where any listed value is text, or the column is a
  text column, both sides compare as text: the column cast to the warehouse's
  string type and booleans written `true` and `false`. Otherwise the values are
  compared as written. Only where every value is a number or a boolean does the
  test read the column's type, from the relation's metadata; where that finds
  nothing (an ephemeral model, a `transform test --mutate` mutant), it compares
  as written.
- **Counts only.** The test returns the count, never a value from the column.

A filter on a column the model's SQL provably does not output (a rollup that
groups the column away, whose filter `maintain verify` reports unchecked)
renders no test and no column entry, and the plan lists it `not_rendered` with
`reason: column_not_output`. Where Dex cannot tell (a `select *`, Jinja in the
select list, a set operation), it renders the test.

Its macro reaches the project as `dex_unique_combination`'s does:
`macros/dex_population_filter.sql` (the
[shipped macro](macros.md#dex_population_filter)) as a `macro_sql` diff where
neither the project nor the plan defines the test.

#### `dex_parent_population`: a parent's population

A declared `population.parent` (`{model: dim_customers, key: {customer_id:
customer_id}}`) makes two claims, and each renders as its own
`dex_parent_population` test on the model entry, told apart by `direction`,
tagged `dex_scheduled`, on every connector:

```yaml
data_tests:
  - dex_parent_population:
      arguments:
        parent: ref('dim_customers')
        key: {customer_id: customer_id}
        direction: missing
        filters:
          - column: status
            excludes: [churned]
      config:
        tags: [dex_scheduled]
        meta:
          disable_test_samples: true
          dex:
            claim: 9e42f60ca3504a9b
  - dex_parent_population:
      arguments:
        parent: ref('dim_customers')
        key: {customer_id: customer_id}
        direction: unexpected
      config:
        tags: [dex_scheduled]
        meta:
          disable_test_samples: true
          dex:
            claim: 5791377c25b05705
```

Two tests rather than one with a summed count, so each `failures` is the count
of one `maintain verify` finding, a repair of one direction is not hidden by
the other, and Elementary keeps each direction's history apart. One entry in
`render_tests` (`dex_parent_population`, or `dex_scheduled`) turns both on. Both
are anti-joins over the model and the parent whole, hence the scheduled
cadence. They agree with `maintain verify`:

- **`missing`**: an eligible parent key with no row in the model. dbt's
  `failures` is `parent_population_missing`'s `missing_parents`.
- **`unexpected`**: a key in the model the parent does not have. dbt's
  `failures` is `parent_population_unexpected`'s `unexpected_keys`.
- **Distinct keys.** Both count keys, not rows: a key the model holds twice is
  one key. A key with a NULL component is no key on either side.
- **The eligible parents.** The declaration's `population.filters` scope which
  parent keys are owed, as `maintain verify` scopes them: each filter applies
  to the parent where the parent has its column, with the comparison
  `dex_population_filter` makes (an `excludes` list keeps a parent whose column
  is NULL, an `includes` list does not). The `unexpected` direction reads every
  parent key, since a key the whole parent lacks is unexpected whatever a filter
  says, so the filters ride on the `missing` test only.
- **A filter the parent cannot evaluate is skipped.** Where the parent has no
  column of the filter's name (read from the parent's metadata when the test
  runs), the filter does not apply, as in `maintain verify`. There the finding
  drops to `medium` and says some missing parents may be exclusions the count
  cannot see; the test has no severity to lower, so it fails with the same
  count. Declare the filter on a column the parent carries, or bring the column
  into the parent. Where the metadata read finds nothing (an ephemeral parent),
  every filter applies.
- **Counts only.** Each test returns its count, never a key.

The parent is written as a `ref()` (`ref('dim_customers', v=2)` for a version
label), so dbt orders the test after the parent and resolves a seed, a snapshot
or an installed package's model as it resolves any ref. A key column the
model's SQL provably does not output renders neither test (`column_not_output`);
a plan writing such a model is already refused for the key. Its macro reaches
the project as the others' do: `macros/dex_parent_population.sql` (the
[shipped macro](macros.md#dex_parent_population)) as a `macro_sql` diff where
neither the project nor the plan defines the test. A parent drafted by Dex
(`drafted.population_parent`) is never written, so it renders no test.

#### `dex_unit_range`: a fraction

A column declared `unit: fraction` renders `dex_unit_range` under it, tagged
`dex_every_run`, with no arguments: the range is the unit's own.

```yaml
columns:
  - name: discount_rate
    data_tests:
      - dex_unit_range:
          config:
            tags: [dex_every_run]
            meta:
              disable_test_samples: true
              dex: {claim: <id>}
```

It fails with the count of rows whose value sits below 0 or above 1, the
`out_of_range_rows` that `maintain verify`'s `unit_out_of_range` states, and it
agrees with that finding on every connector:

- **A NULL is no value.** It never counts, and a column holding only NULLs
  passes, where `maintain verify` notes it as not checked.
- **A column that is not a number is checked by neither.** Text, a boolean, a
  date, a UUID, JSON: `maintain verify` names it in a note, and the test, reading
  the column's type from the relation's metadata, compiles to a count of
  nothing. Where that read finds nothing (an ephemeral model), the column is
  compared as it is.
- **Counts only.** The test returns the count, never a value.

**A percent renders no test.** A column declared `unit: percent` is listed
under `data.generated_tests` as `not_rendered` with `reason: heuristic_only`.
`maintain verify` flags a percent whose every value sits within 0 to 1, which is
what a fraction stored as a percent looks like, and also what a column of
genuinely small percentages looks like: the finding is a question, and a test
that failed a production run on it would fail correct data. Run
`maintain verify` (or `transform build --verify`) to ask it.

A column the model's SQL provably does not output renders no test
(`column_not_output`). Its macro reaches the project as the others' do:
`macros/dex_unit_range.sql` (the [shipped macro](macros.md#dex_unit_range)) as
a `macro_sql` diff where neither the project nor the plan defines the test; a
plan declaring only percent columns writes none.

#### `dex_date_format`: a text column's date format

A text column declaring `date_format` renders `dex_date_format` under it, tagged
`dex_every_run`:

```json
{"model": "stg_orders", "columns": {"ordered_on": {"date_format": "YYYY-MM-DD"}}}
```

```yaml
columns:
  - name: ordered_on
    data_tests:
      - dex_date_format:
          name: dex_date_format_<id>
          arguments: {format: YYYY-MM-DD}
          config:
            tags: [dex_every_run]
            meta:
              disable_test_samples: true
              dex: {claim: <id>}
```

The format is written in capitals from these tokens, whatever the warehouse:

| Token | Text it accepts |
|---|---|
| `YYYY`, `MM`, `DD` | a date the calendar has, years 0001 to 9999; each token once, in any order |
| `-`, `/`, `.`, a space, or nothing | itself, between two date tokens |
| `HH`, `MI`, `SS` | 00 to 23, 00 to 59, 00 to 59; after the date and a space, a `T` or nothing. `HH` needs `MI`, `SS` is optional, and the `:` may be left out |
| `FF1` to `FF9` | exactly that many digits, after `SS` and an optional `.` |
| `Z` | itself, last, after a time |

A month name, a two-digit year, a 12-hour clock and a numeric offset (`+02:00`)
are refused when the plan is made. `MI` is minutes; `MM` is always the month.

The test fails with the count of non-NULL values that are not written that way,
the `mismatched_rows` that `maintain verify`'s `date_format_mismatch` states, and
it agrees with that finding on every connector:

- **One strictness everywhere.** Warehouses' own date parsers disagree on
  `2026-2-3` or a leading space, so neither side calls one. Both compare the
  text with the calendar, so `2026-02-30`, `2026-2-3`, a space around the date
  and a time the format does not state all fail on every warehouse.
- **A NULL is no value** and never counts; declare `null_rule: never` for that.
  An empty string is a value, and fails.
- **Text only.** A column known to hold another type is refused when the plan is
  made. Where the plan cannot read the type it warns, the test errors on a
  column that turns out not to be text, and `maintain verify` reports it not
  checked. To check a column a model casts, declare the format on the text
  column upstream of the cast.
- **Counts only.** The test returns the count, its name carries the claim id
  rather than its arguments, and no output carries the text that failed.

A `date_format` that changes retires the test Dex rendered for the old one, or
keeps it `stale` (`date_format_changed`) where someone customized it. A column
the model's SQL provably does not output renders no test (`column_not_output`).
Its macro reaches the project as the others' do: `macros/dex_date_format.sql`
(the [shipped macro](macros.md#dex_date_format)) as a `macro_sql` diff where
neither the project nor the plan defines the test.

#### `dex_join_coverage`: a join a `references` requires

A column that carries a model's join key and declares a `references` naming the
joined model makes that join required: every eligible row of the join's driving
input must find a parent row. `maintain verify` holds the join to that claim at
threshold zero (`join_orphans`, `join_zero_overlap`, `join_no_match`,
`threshold_source: contract`). Where the join is an INNER join, or a LEFT
join to a parent the model filters first, the model
renders `dex_join_coverage` on its entry, tagged `dex_scheduled`, since it
anti-joins two inputs whole:

```yaml
models:
  - name: fct_orders
    data_tests:
      - dex_join_coverage:
          arguments:
            child: ref('stg_orders')
            child_columns: [customer_id]
            parent: ref('dim_customers')
            parent_columns: [customer_id]
            child_where: status <> 'cancelled'
          config:
            tags: [dex_scheduled]
            meta:
              disable_test_samples: true
              dex: {claim: <id>}
```

**It reads the join's inputs, not the model's output.** An INNER join drops the
rows it cannot match, so the model never holds an orphan and the
`relationships` test on its output always passes. The plan reads the join from
the model's SQL as it leaves it, with the same readers `maintain verify` uses on
the compiled SQL (each `ref()` and `source()` stands for its relation), and
writes the two inputs into the test: `child` and `child_columns`, the relation
the key is read from and its key columns in order, `parent` and
`parent_columns`, the joined relation and its key, and `child_where` and
`parent_where`, the row filters the model applies to each side before joining
it (a staging CTE's `WHERE`), written in the connector's dialect. A filter is
part of the input: a row the model never joins is counted by neither side.

It fails with the eligible driving rows that find no parent row, the
`unmatched_rows` `maintain verify` states, and agrees with that finding on every
connector:

- **A NULL key is a missing reference.** A row with a NULL key component is
  left out, as `relationships` and `maintain verify` leave it. Where the key
  column is also declared `null_rule: never`, `maintain verify` counts those rows
  as unmatched, and so does the test (`null_keys: unmatched`).
- **A duplicated parent key multiplies nothing.** The parent's keys are read
  `DISTINCT`, so each driving row counts once.
- **Counts only.** The test returns the count, never a key.

**What renders nothing**, listed under `data.generated_tests` as
`not_rendered` with the reason, while `maintain verify` still judges the join:

| Reason | When |
|---|---|
| `covered_by_builtin` | The required join is a LEFT join to the whole parent. It keeps every unmatched row, so the `relationships` test the `references` renders counts the same rows on the output, and a second, scheduled scan would only cost. A LEFT join to a parent the model filters first (a CTE's `WHERE`) renders the test: `relationships` reads the whole parent, so a child whose only parent row the filter drops passes it. |
| `join_shape_unsupported` | A key compared through a conversion (`cast`, `try_cast`), a side read through a `GROUP BY`, a RIGHT or FULL join, a side that reads neither a `ref()` nor a `source()`, or a filter that does not carry into the dialect. |
| `join_unread` | The plan could not read the model's joins: its SQL holds Jinja other than `ref()`, `source()` and `config()` (a macro, a loop, a conditional, a versioned `ref(..., v=2)`), or does not parse. Listed once per declared `references`. |

**The test describes the join as the SQL wrote it.** Its claim is the join's
two inputs, keys and filters, so a plan that changes the join renders a new
test with a new claim. The old one is never removed (nothing generated is), and
the plan lists it under `data.generated_tests` as `stale` with
`reason: join_not_in_model` and a warning: remove it from the YAML in the same
review.

Its macro reaches the project as the others' do: `macros/dex_join_coverage.sql`
(the [shipped macro](macros.md#dex_join_coverage)) as a `macro_sql` diff where
neither the project nor the plan defines the test; a plan whose required joins
are all LEFT joins to whole parents writes none.

#### `dex_referenced_key`: a key a `references` names

A column declared `references: dim_customers.customer_id` assumes
`customer_id` is unique in `dim_customers`: a join to a key that repeats
multiplies the rows of the model that joins it. The claim is about the
**parent**, so the test renders into the parent's YAML entry, under the column,
tagged `dex_every_run`:

```yaml
models:
  - name: dim_customers
    columns:
      - name: customer_id
        data_tests:
          - dex_referenced_key:
              config:
                tags: [dex_every_run]
                meta:
                  disable_test_samples: true
                  dex: {claim: <id>}
```

- **Which references.** Every `references` in the project as the plan leaves it
  whose child or parent the plan declares. Declaring the child renders it, and
  `transform declare dim_customers` renders it for references declared before
  the switch was on. One test per parent column, however many children name it;
  its row under `data.generated_tests` names the parent as `model` and the
  children under `referenced_by`.
- **What it counts.** The rows repeating a non-NULL key, beyond the first of
  each. A NULL is no key (it never matches a join), so NULLs never count, as
  dbt's `unique` ignores them. Counts only: the test returns the count, never a
  key.
- **How it relates to `maintain verify`.** Verify does not check the parent's
  key; it reports the consequence on the child, `row_fanout`. A repeated key
  fans out a child that joins it, but a fan-out has other causes, so the two
  agree in that direction only, and no count is compared.
- **A failure stops the children in `dbt build`.** dbt skips every model
  downstream of a failed test, as it does for a grain's `unique`; that is the
  point of checking the key before the join runs.

**What renders nothing**, listed under `data.generated_tests` as
`not_rendered` with the reason:

| Reason | When |
|---|---|
| `covered_by_builtin` | The parent declares that one column as its `grain` (which renders `unique`), or the column already lists an enabled `unique` with no `where`. A composite grain holding the column, or a `unique` filtered by `where` (dbt applies it first), does not cover it. |
| `parent_undeclared` | The parent has no YAML entry under `models:` (a model nobody documented, a seed, a snapshot). Dex does not create an entry to hold a test: declare the parent, or write its entry, and plan again. |
| `parent_in_package` | The parent is an installed package's model, or a project override of one its package documents. Dex never edits a package's YAML. |
| `column_not_output` | The parent's SQL provably no longer outputs the column (a `references` a later edit left behind). |

A version label (`dim_teams.v2.team_id`) renders into that version's item; a
bare versioned name (`dim_teams.team_id`) is the version an unversioned `ref()`
reads, its `latest_version`, and renders into that item alone, never on the
shared entry every version would inherit. A test
whose `references` later goes away is never removed (nothing generated is).

Its macro reaches the project as the others' do: `macros/dex_referenced_key.sql`
(the [shipped macro](macros.md#dex_referenced_key)) as a `macro_sql` diff where
neither the project nor the plan defines the test.

#### `dex_temporal_contract`: a history's measures

A declared [`history`](#temporal-contracts-history) says how the model reads its
snapshot. Each measure it names renders its own model-level test, told apart by
`measure`, tagged `dex_scheduled`:

```yaml
models:
  - name: host_history
    data_tests:
      - dex_temporal_contract:
          name: dex_temporal_contract_<claim>
          arguments:
            snapshot: ref('hosts_snapshot')
            entity: {host_id: host_id}
            status_column: is_superhost
            target: true
            measure: transition_count
            measure_column: status_change_count
            initial_observation: baseline
            null_status: ignore
            time_column: dbt_valid_from
            provenance: capture
          config:
            tags: [dex_scheduled]
            meta: {disable_test_samples: true, dex: {claim: <id>}}
```

- **What it counts.** The entities whose column disagrees with the value the
  snapshot's versions and the declared policy give, derived as `maintain verify`
  derives it, never from the model's SQL. Each measure's count is the
  `mismatched_entities` of one finding: `transition_count` is
  `temporal_transition_count_mismatch`, `latest_target_transition_at`
  `temporal_latest_transition_mismatch`, `first_target_at`
  `temporal_first_attainment_mismatch`. One test per measure, so each failure
  count is one finding's and each measure keeps its own history.
- **The same exclusions.** Entities verify excludes are excluded here by the same
  rules: versions sharing one validity time (`ambiguous_version_order`), and under
  a `business` time a status change whose timestamp runs backwards
  (`business_order_conflict`); the time measures also skip an entity whose
  business timestamp is NULL or stands still at a change. A model key that
  repeats is compared once per row, as verify compares it.
- **Counts only.** The test returns the count, never a key or a value.
- **Why `dex_scheduled`.** It scans the whole snapshot twice (a window over each
  entity's versions, and its distinct entities) and the whole model, once per
  measure: three measures are three such scans per scheduled run.
- **The `population` and `time_provenance` assertions** render no test. The
  population is the parent-population question in another shape, and provenance
  is a fact about the snapshot's config; both stay with `maintain verify`.
- A snapshot that renames its validity column (`snapshot_meta_column_names`)
  passes the new name as `order_column`.
- **Named by its claim.** Each test carries `name: dex_temporal_contract_<claim>`
  rather than the name dbt builds from its arguments, which would put the status
  target in the node name and give two claims whose arguments read alike (a
  target of `1` and of `"1"`) one name, which dbt refuses.
- **Names resolved as verify resolves them.** Each column the test reads is
  matched against the relation's columns, case folded, and its physical spelling
  quoted, so a declaration spelled `Status` reads a column created as `"Status"`.

**What renders nothing**, listed under `data.generated_tests` as `not_rendered`
with the reason, which is `maintain verify`'s reason for leaving the same measure
unchecked (checked in this order):

| Reason | When |
|---|---|
| `snapshot_not_ancestor` | The model's `ref()` lineage, as the plan leaves the project, does not reach the declared snapshot. |
| `lineage_unavailable` | Something on the way could hide it: a `ref()` dex cannot resolve, a macro call that may read a relation, a node the `ref()` graph cannot read. |
| `hard_delete_records` | The snapshot's `hard_deletes` is `new_record`, read from its `config()`, its YAML entry or `dbt_project.yml`. |
| `snapshot_config_unread` | The plan's own reason: the snapshot's `hard_deletes` or `snapshot_meta_column_names` is an expression (a `var()`, Jinja) no static read settles. |
| `policy_missing` | The declaration leaves out a policy the measure depends on: `initial_observation` and `null_status` for `transition_count`, those and `time.provenance` for `latest_target_transition_at`, `time.provenance` for `first_target_at`. |
| `column_not_output` | The model's SQL provably does not output the entity key or the measure column. |

What only a run can tell never reads as a pass: a snapshot that failed to build
makes `dbt build` **skip** the test (look at the snapshot, not the test), and a
column the history names that a relation lacks makes the test run and **error**. A test the plan rendered is never
removed (nothing generated is). Where the history changes (a policy, the snapshot,
a measure or its column, or the history removed), each listed test the new
history no longer gives is reported `stale` (`reason: history_changed`, its
measure as `variant`) with a warning, beside the test the new claim renders:
remove it from the YAML. Where only verify's reading changes (the model stops
reading the snapshot), a listed test is `listed_while_off`, and `maintain verify`
reports the contract unchecked while the test keeps running, so remove it by
hand.

Its macro reaches the project as the others' do: `macros/dex_temporal_contract.sql`
(the [shipped macro](macros.md#dex_temporal_contract)) as a `macro_sql` diff where
neither the project nor the plan defines the test.

#### `dex_freshness`: a time column's freshness

A column declaring [`freshness`](#freshness-how-old-the-newest-row-may-be)
renders `dex_freshness` under it, tagged `dex_every_run`, with the lag in
seconds as its one argument:

```yaml
columns:
  - name: loaded_at
    config:
      meta:
        dex:
          role: time
          freshness: {max_lag: 6h, basis: capture}
    data_tests:
      - dex_freshness:
          arguments: {max_lag_seconds: 21600}
          config:
            tags: [dex_every_run]
            meta: {disable_test_samples: true, dex: {claim: <id>}}
```

It fails with one row when the column's newest value trails the warehouse's
clock by more than `max_lag`, and when the column holds no value at all, and it
agrees with `maintain verify`'s `freshness_exceeded` on every connector:

- **The warehouse's clock**, read in the same statement as the newest value,
  never the clock of the machine running dbt.
- **The limit is inclusive.** Each side is whole epoch seconds, floored, so a
  value exactly `max_lag` behind the clock passes.
- **No rows is not fresh.** An empty model, or a column NULL on every row, fails.
- **A column that is no date or timestamp errors** rather than passing: no lag
  can be read from text.
- **Counts only.** The test counts the rows within the limit and never computes
  the newest value or the lag, which would disclose it, so a stored failing row
  (`store_failures`) keeps nothing from the column. The failing row holds `1`
  and the limit; dbt's `failures` is `1`.
- **`basis` is in the claim, not the arguments.** The test fails alike on both;
  `maintain verify` reads the basis to say how loud a stale column is.

Where a column's `max_lag` changes, the listed test for the old lag keeps
failing on it, so the plan retires it: the same `schema_yml` edit that renders
the new test removes the old one, reported `retired`
(`reason: freshness_changed`, `replaced_by` the new claim) with a warning
naming both claims. Dex retires only what is provably its own and replaced:

- the old test is exactly what Dex renders, its claim and nothing a person
  added (a `severity`, a `where`, another tag or meta key, a `name`), with
  the arguments its claim was derived from (an edited `max_lag_seconds` under
  the old claim is someone's check);
- the column lists the test the declaration gives now, and it runs (not
  `enabled: false`, nor an `enabled` dbt renders per target).

Anything else stays listed and is reported `stale` with `kept` saying why:
`customized` (configured by someone, or carrying no claim), `no_replacement`
(the kind is off, the column is not output, or the `max_lag` was dropped for a
`deadline`, so nothing generated checks the column once it goes),
`shared_yaml` (the test is shared with another entry through a YAML alias) or
`unspliceable`. A test with no cadence tag is hand-written and never stale.
A change of `basis` alone keeps the listed test, which behaves the same, and
reports nothing.

A version that overrides an inherited column carries the shared entry's tests
into its own entry, so the copy of the old test it carried is retired there,
and the shared entry, which the other versions inherit, keeps its own. A plan
that changed the lag before this release left both tests listed: declaring the
column again, or `transform declare <model>` (under the proposal's
`fields.retired_tests`), retires the old one. A repeat plan after the
retirement changes nothing. A column the model's SQL provably does not output renders no test
(`column_not_output`). Its macro reaches the project as the others' do:
`macros/dex_freshness.sql` (the [shipped macro](macros.md#dex_freshness)) as a
`macro_sql` diff where neither the project nor the plan defines the test.

#### `dex_not_future`: a time column not in the future

A column declaring [`not_future`](#not-in-the-future-no-value-ahead-of-the-clock)
renders `dex_not_future` under it, tagged `dex_every_run`, with the zone and the
tolerance in seconds as its arguments, each only where the declaration states
it:

```yaml
columns:
  - name: event_date
    config:
      meta:
        dex:
          role: time
          not_future: {timezone: Europe/Rome, tolerance: 5m}
    data_tests:
      - dex_not_future:
          arguments: {timezone: Europe/Rome, tolerance_seconds: 300}
          config:
            tags: [dex_every_run]
            meta: {disable_test_samples: true, dex: {claim: <id>}}
```

dbt's `failures` is the number of rows later than the limit, the `future_rows`
of `maintain verify`'s `future_values`, and the test returns that count and
never a value. A date column with no `timezone`, a column that is no date or
timestamp, and a column whose type cannot be read (an ephemeral model builds no
relation to read it from) error rather than passing.

Where the zone or the tolerance changes, the plan retires the listed test for
the old rule beside the new one, `retired` (`reason: not_future_changed`), on
the same terms as a changed freshness lag. Its macro reaches the project as the
others' do: `macros/dex_not_future.sql` (the
[shipped macro](macros.md#dex_not_future)) as a `macro_sql` diff where neither
the project nor the plan defines the test.

#### `dex_continuity`: gaps in a time column

A column declaring [`continuity`](#continuity-no-gap-in-the-time-column) renders
`dex_continuity` under it, tagged `dex_scheduled`, with the grain and the keys as
its arguments:

```yaml
columns:
  - name: ordered_at
    config:
      meta:
        dex:
          role: time
          continuity: {grain: day, by: [region]}
    data_tests:
      - dex_continuity:
          arguments: {grain: day, by: [region]}
          config:
            tags: [dex_scheduled]
            meta: {disable_test_samples: true, dex: {claim: <id>}}
```

It fails with the number of gaps, and returns that count and never a date or a
key. It has no `maintain verify` twin: the parity harness holds it to its own
fixture pairs on every connector instead, each stating the exact failure count.

- **Scheduled**, because the search reads every row: one scan of the model and a
  sort over its distinct (key, bucket) pairs. No date spine is built.
- **A key the model's SQL provably does not output** renders no test
  (`column_not_output`), as does the time column itself.
- **A column that is no date or timestamp errors** rather than passing, and so
  does a grain finer than a day on a date column.

Where a column's `grain` or `by` changes, the listed test for the old ones
keeps searching the old buckets, so the plan retires it beside the new one,
`retired` (`reason: continuity_changed`), on the same terms as a changed
freshness lag: kept `stale` with `kept` where it is not exactly Dex's render
or nothing replaces it. Its
macro reaches the project as the others' do: `macros/dex_continuity.sql` (the
[shipped macro](macros.md#dex_continuity)) as a `macro_sql` diff where neither
the project nor the plan defines the test.

### Elementary monitors from a declaration

A declaration also says what an observability vendor's monitors need. With
`monitors.vendor` set in `.dex/config.yml`, a plan that renders a declaration
writes the vendor's own tests into the same YAML entry, in the same plan and
the same diff, and dbt parses them before the plan is stored. `elementary` is
the one vendor. Unset (the default), a plan writes no monitor and the envelope
carries no `data.monitors`. `dex config set monitors.vendor elementary` shows
the diff and writes it on `--confirm`. Turning monitors on is the project's
decision, not the agent's.

| Declared | Written |
|---|---|
| one column with role `time` | `elementary.volume_anomalies` and `elementary.freshness_anomalies`, each with that column as `timestamp_column` |
| several columns with role `time` | `elementary.freshness_anomalies` on each; no `volume_anomalies` (`ambiguous_time_column`), since it takes one timestamp column |
| no column with role `time` | neither (`no_time_column`): `freshness_anomalies` cannot run without one, and `volume_anomalies` without one is a different monitor (one total per run, trained only on run history) |
| a column with role `dimension` whose cached domain is at most 20 distinct values, on a model with one `time` column | `elementary.dimension_anomalies` with `dimensions: [<column>]` and that `timestamp_column`, one test per such column |
| a `dimension` column over 20 values, with no cached count, or flagged as personal data | no `dimension_anomalies` (`domain_too_large`, `not_profiled` or `profile_ambiguous`, `pii_flagged`) |
| a `dimension` column on a model with no `time` column, or several | no `dimension_anomalies` (`no_time_column`, `ambiguous_time_column`), for the same reason as `volume_anomalies` |
| a column with `unit: fraction` or `unit: percent`, on a model with one `time` column | `elementary.column_anomalies` under that column, `column_anomalies: [min, max]` and that `timestamp_column` |
| a column with role `measure` and `additivity: additive` | `elementary.column_anomalies` with `[zero_count, average, sum]` |
| a `measure` with `additivity: semi_additive` | `elementary.column_anomalies` with `[min, max, average]`, never `sum` |
| a `measure` with `additivity: non_additive` | `elementary.column_anomalies` with `[average]`, never `sum` |
| a `time` column whose `freshness` declares a `deadline` | `elementary.data_freshness_sla` on the model with that `timestamp_column`, `sla_time` (the deadline), `timezone`, and, where `days` limits it, `day_of_week` as Elementary's full day names (`[Monday, Friday]`), one per such column |
| a `freshness` with a `max_lag` and no `deadline` | no `data_freshness_sla`: a lag is not a deadline |
| a `deadline` with Elementary older than 0.23.1 installed | no `data_freshness_sla` (`release_unsupported`): the test ships from 0.23.1 |
| a `deadline` on a model whose `population.filters` hold a value with a quote, on BigQuery, Snowflake, Databricks or Redshift | no `data_freshness_sla` (`sla_filter_quote`), with a warning: the package repeats the `where_expression` inside its own result message, re-escaping each quote, which closes the `\'` these connectors take, so the test cannot compile; the other monitors are written, and `maintain verify` still checks the deadline |
| a column both rows reach (a `fraction` that is an `additive` measure) | one `column_anomalies` whose list is the union, `[min, max, zero_count, average, sum]` |
| any other unit (`count`, `currency:<code>`, ...), no unit, a `measure` with no `additivity`, or an `additivity` on a column that is not a `measure` | no `column_anomalies`: Dex does not guess |

```yaml
models:
  - name: fct_orders
    data_tests:
      - elementary.volume_anomalies:
          arguments:
            timestamp_column: ordered_at
          config:
            tags: [dex_monitor]
            meta:
              disable_test_samples: true
              dex:
                monitor: {vendor: elementary, from: "columns.ordered_at.role: time"}
```

- **The population is the filter.** A declared `population.filters`
  is written as the `where_expression` of every monitor the model gets, so the
  monitors measure the rows the model promises, and a row outside them bends
  no training history:

  | Declared | `where_expression` |
  |---|---|
  | `includes: [placed, shipped]` | `status in ('placed', 'shipped')` (a NULL row is outside it, as it is outside the declaration) |
  | `excludes: [cancelled]` | `(status not in ('cancelled') or status is null)`, since `not in` drops the NULL rows an `excludes` keeps |
  | the same on a column declaring `null_rule: never` | `status not in ('cancelled')` |
  | several filters | each as above, joined with `and` |
  | none | no `where_expression` |

  Each part holding an `or` is parenthesised: with a `timestamp_column`,
  Elementary's table monitors read the expression as `where <timestamp> >=
  <bucket start> and <where_expression>`, appended with no parentheses of its
  own (`table_monitoring_query.sql`). Values are the declaration's authored
  text, typed as declared and never cast: text as a string literal, escaped as
  the `dex_population_filter_literal` macro escapes it (a quote doubled where a
  backslash is ordinary, on DuckDB, Postgres and Trino; written `\'` with a
  backslash doubled where it starts an escape, on BigQuery, Snowflake,
  Databricks and Redshift; both doubled on ClickHouse), numbers and booleans
  as written. `maintain verify` and the `dex_population_filter` test read the
  column's type when they run and cast it to text where they must; a
  `where_expression` is text fixed at plan time, so write the values in the
  column's type (`includes: ['1', '2']` for a text column of codes). A list in
  another type can fail in the warehouse or, where the warehouse converts
  implicitly, change which rows the monitor counts: DuckDB matches a text
  `'01'` against `1`. The column is written as declared, as dbt names it, and
  quoted the way the adapter quotes it (backticks on BigQuery, Databricks and
  ClickHouse, double quotes elsewhere) only where it must be: the entry marks
  it `quote: true`, it is a reserved word, or it is not a plain identifier.
  BigQuery reads its own reserved words (`range`, `partition`, `interval`,
  `rows`, ...), from its lexical reference. Snowflake folds an unquoted name
  to upper case, so there only its own reserved words count, and a column
  spelled as one is written only with `quote: true`, since the case it was
  created in is unknowable. A filter Dex cannot write withholds every monitor
  of the model rather than writing it unfiltered: `filter_column_not_output`
  (the model does not output the column) or `filter_unwritable` (a list mixes
  text with numbers or booleans, a value or the column holds a Jinja
  delimiter dbt would render, a value holds a line break, which BigQuery's
  single-quoted strings cannot hold, a number is not finite, a Snowflake
  reserved word lacks `quote: true`, or the column or a value needs a
  connector's rule and none is configured). The monitor's marker gains `filter:
  population.filters`, and its `data.decisions` entry names the
  `where_expression` in `chosen`.
- **A small-domain dimension is watched per value.** A column declared
  `role: dimension` becomes the one `dimensions` entry of an
  `elementary.dimension_anomalies`, which tracks the model's row count per
  value of the column, where the column's domain is small: at most 20
  distinct values by the exploration cache's `distinct_count` for the model's
  built relation. The bound is inclusive and fixed. Each such test is
  written with `max_distinct: 20` in its marker, and its `data.decisions`
  entry names the bound, so a reviewer sees why the column was in. A larger
  domain is that many series, most too thin to train, and a wider scan on
  every run, so it is `domain_too_large`, with the count. The domain is read,
  never measured: a column the cache holds no count for is `not_profiled`,
  and the row and one plan warning name the `explore profile` that would
  supply one (on a model the plan creates, `transform build --target dev`
  first). A model name the cache holds several relations for is
  `profile_ambiguous`. Declare again once it is profiled. A version reads
  the relation dbt builds it as (its `alias`, else `<model>_v<N>`), and a
  versioned model's shared entry, whose tests every version inherits, is
  read on every version: flagged on any is flagged, unread on any is
  unread, and the count is the largest.

  ```yaml
      - elementary.dimension_anomalies:
          arguments:
            dimensions: [status]
            timestamp_column: ordered_at
          config:
            tags: [dex_monitor]
            meta:
              disable_test_samples: true
              dex:
                monitor:
                  vendor: elementary
                  from: "columns.status.role: dimension"
                  max_distinct: 20
  ```

  One test per column, never one listing several: the package joins a
  `dimensions` list into one combined value
  (`dimension_monitoring_query.sql`), so `[status, channel, region]` at 20
  values each is up to 8,000 series. A column flagged as personal data is
  never a dimension here, at any domain size, since the test groups by its
  values: one the cached profile flags at any confidence (a `pii_overrides`
  entry clears that), or one the model's YAML marks (`contains_pii` or any key
  a reader accepts). Its count is never reported. The time column follows the
  `volume_anomalies` rule: one `time` column is the `timestamp_column`, and
  with none or several no dimension monitor is written. The population's
  `where_expression` is carried as on every monitor.
- **A unit or a measure's additivity is watched on its column.** A column
  declared `unit: fraction` or `unit: percent` gets an
  `elementary.column_anomalies` listed under the column itself (the package
  reads it as `column_name`), with the monitors `min` and `max`. The hard
  bound, 0 to 1 or 0 to 100, is the generated `dex_unit_range` test's; these
  two watch the column's minimum and maximum shift inside it, a share that
  sat near 0.3 jumping to 0.9. A column declared `role: measure` gets one
  with the monitors its `additivity` makes meaningful: `sum`, `average` and
  `zero_count` for `additive`, since a per-bucket total means something;
  `min`, `max` and `average` for `semi_additive`, a balance, whose per-bucket
  sum means nothing; `average` alone for `non_additive`, a ratio or a
  distinct count. A measure with no `additivity` gets none. The list is
  always written, since without one the package runs its defaults, some of
  which mean nothing for some columns. A column both rows reach gets one test
  whose list is the union, in the package's own monitor order, never two.

  ```yaml
      columns:
        - name: discount_share
          data_tests:
            - elementary.column_anomalies:
                arguments:
                  column_anomalies: [min, max, zero_count, average, sum]
                  timestamp_column: ordered_at
                config:
                  tags: [dex_monitor]
                  meta:
                    disable_test_samples: true
                    dex:
                      monitor:
                        vendor: elementary
                        from: "columns.discount_share.unit: fraction"
                        sources:
                          "columns.discount_share.unit: fraction": [min, max]
                          "columns.discount_share.additivity: additive": [sum, average, zero_count]
  ```

  `sources` names each declaration field and the monitors it gave, and the
  `data.decisions` entry names every field (`field` the first, `fields` all of
  them where there are several). The time column follows the
  `volume_anomalies` rule: with a `timestamp_column` the package buckets the
  monitors by time, which a per-bucket `sum` needs, so with no `time` column
  or several none is written. A column the model does not output, or one
  flagged as personal data (the YAML mark, the cached profile at any
  confidence after `pii_overrides`, on any relation the model's name matches
  where the cache holds several, or an unprofiled name the detector flags
  outright), or one whose cached profile types it as non-numeric
  (`not_numeric`), or a numeric type Elementary does not list for the
  connector (`type_not_monitored`), gets none (`column_not_output`,
  `pii_flagged`, `not_numeric`, `type_not_monitored`): the monitors store the
  column's minimum, maximum and sum.
- **Dex chooses no statistic.** Only `timestamp_column`, `dimensions`, a
  column monitor's list, a deadline's `sla_time`, `timezone` and
  `day_of_week`, and the population's `where_expression` are written.
  Sensitivity, `days_back`, seasonality and every other training setting stay
  the package's defaults, unless you add them to the test yourself.
- **Only where the package is installed.** Installed under the packages
  install path, or declared by the same plan's `packages_yml` edit. A plan that
  declares a package not yet installed is still refused before dbt parses it,
  so plan the install on its own, apply it, run `transform deps`, then declare.
  Otherwise every monitor is `not_rendered` with `package_not_installed`.
- **Only where it will run.** A monitor runs where production runs, so the
  repository's `dbt_project.yml` (as the plan leaves it) is read for
  `models: elementary: +enabled` at the package root, else `+enabled` at the
  root of `models:`, which dbt applies to a package's models too:

  | `+enabled` | Production |
  |---|---|
  | absent | `enabled` (`not_set`, dbt's default) |
  | `true` or `false` | as written (`literal`) |
  | a test of `target.name` (`==`, `!=`, `in`, `not in` against literals, the form `dex init` writes) | evaluated with `dbt_prod_target` (`target_expression`); with no `dbt_prod_target` committed, `unknown` (`prod_target_unset`) |
  | any other Jinja | `unknown` (`expression_unread`), never guessed |

  Disabled or unknown, no monitor is written: each is `not_rendered` with
  `production_disabled` or `production_unknown`, and one warning names the fix.
  No production target is ever named to dbt, and no connection is opened.
- **A hand-written monitor is never touched.** A listed test of the same name
  (with or without the `elementary.` namespace) is `hand_written` and left
  exactly as written: any `volume_anomalies` on the model, since a second one
  would count its rows twice, and a `freshness_anomalies` on the same
  `timestamp_column`, whatever `where_expression` it carries, and a
  `dimension_anomalies` whose `dimensions` is the same one column (compared
  without case), whatever else it sets, and a `column_anomalies` under the
  same column with the same `timestamp_column`, whatever monitor list and
  `where_expression` it carries, and a `data_freshness_sla` on the same
  `timestamp_column`, whatever deadline it states. One on another column, a
  `dimension_anomalies` grouping by several columns at once, or a
  `column_anomalies` with another `timestamp_column` (or none), is another
  monitor, so Dex adds its own beside it.
- **A monitor is never removed.** One Dex wrote whose time column the
  declaration no longer names, or whose `where_expression` the population no
  longer gives, is `stale` (`declaration_changed`), with a note, for a
  reviewer to remove; Dex writes the current one beside it. Where the current
  one is not written (a closed gate), the note says why and asks to keep the
  stale one until it can be. A `dimension_anomalies` Dex wrote on a column
  that no longer qualifies (declared another role, its cached domain now over
  20, now flagged as personal data, or no longer output) is `stale` with
  `changed: dimensions` and its `cause`. One whose column the cache no longer
  counts stays `already_listed`: an empty cache is no evidence the domain
  changed. A `column_anomalies` Dex wrote is `stale` with `changed: column`
  and its `cause` where the column no longer gives one (`not_declared`: its
  unit and additivity give no monitor; `pii_flagged`; `column_not_output`;
  `not_numeric`; `type_not_monitored`),
  and with `changed: column_anomalies` and the current `monitors` where the
  unit or the additivity changed the list, beside its `replacement`. A
  `data_freshness_sla` Dex wrote is `stale` with `changed: deadline` where the
  declared `deadline`, `timezone` or `days` moved or was removed.
  Unsetting `monitors.vendor` removes nothing.
- **A deadline on a business time warns.** Elementary's `data_freshness_sla`
  passes only once the column holds a value from today in the deadline's zone,
  so on a `basis: business` column a load of the previous day's events fails
  it every day. The plan writes it and warns; declare a load deadline on the
  time rows were loaded (`basis: capture`).
- **Monitors are not generated tests.** `declarations.render_tests` does not
  govern them, they carry no cadence tag, and `data.generated_tests` neither
  lists nor prices them. The tag `dex_monitor` lets an orchestrator select or
  exclude them. On a build, the package's anomaly tests judge the run against
  history Dex does not measure, so `data.completion.assurance.unchecked_tests`
  lists them (`history_unmeasured`, or `package_disabled` on a dev target that
  disables the package) and they never make a model `asserted`.

`data.monitors` is present whenever `monitors.vendor` is set and the plan
renders a declaration:

| Field | Meaning |
|---|---|
| `vendor` | `elementary` |
| `package` | `status` (`installed`, `added_by_plan`, `not_installed`) and the installed `release` |
| `production` | `status` (`enabled`, `disabled`, `unknown`), `reason` (see the table above), `prod_target`, and the `expression` read where it was Jinja |
| `counts` | rows per status |
| `monitors[]` | `model`, `test`, `column` (the timestamp column, on a `dimension_anomalies` the dimension column, on a `column_anomalies` the column it is listed under), `arguments`, `field` (the declaration field it comes from, such as `columns.ordered_at.role: time`), `status` (`added`, `already_listed`, `hand_written`, `stale`, `not_rendered`), where not written, `reason`, and on a stale row what `changed` (`timestamp_column`, `dimensions` or `column` with its `cause`, `column_anomalies` with the current `monitors`, `deadline` on a `data_freshness_sla` whose deadline moved, or `where_expression` where only the population moved, with the current monitor's `replacement` `status` and `reason`). A `data_freshness_sla` row also carries the column's `basis`. A `column_anomalies` row also carries `sources`, each declaration `field` with the `monitors` it gave. A `dimension_anomalies` row also carries `bound` (20), `distinct_count` and `distinct_count_exact` where the cache counted the column (never for a column flagged as personal data), `profile` (the cached relation's `identifier` and `profiled_at`), and, where the cache could not say, the `command` that would and a `detail` |

`transform declare` writes the monitors an earlier declaration owes: a model
declared before `monitors.vendor` was set, a dimension column profiled
since it was declared, or a column whose unit, additivity or deadline was
declared before, is proposed with a `monitors` field listing them.

### Elementary's PII tag on personal-data columns

The Elementary package keeps a sample of a failing test's rows in
`test_result_rows`. It does not read Dex's `contains_pii` mark; it reads tags.
With `monitors.vendor: elementary` and the package installed (or added by the
plan), every plan tags the models it writes (their SQL, their declaration, or
their YAML entry) so the project's own tests keep no sample of personal data:

- **The column.** Each column the model's YAML marks as PII (`contains_pii`,
  `pii`, `is_pii` or `pii_category`, at any confidence) gets the tag in
  `config.meta.tags`, appended to any tags already there. A `false` under a
  flag wins over a `pii_category` beside it. A tag already in `tags`,
  `config.tags`, `meta.tags` or `config.meta.tags`, in any case, is
  `already_tagged`. A column whose metadata sits under a top-level `meta` is
  `not_written` (`top_level_meta`), since a `config.meta` beside it is a dbt
  parse error.
- **The model.** A model with such a column gets the tag in `config.tags`.
  Elementary then keeps no sample for any test on the model, a test on one of
  its unmarked columns included. Without the model tag, the column tag alone
  still keeps none for a test whose query names that column or selects `*`.
- **The switch.** The plan adds `disable_samples_on_pii_tags: true` under
  `vars:` in `dbt_project.yml`, as a `project_yml` edit. A value the project
  sets is kept and warned. A plan that rewrites an existing model's SQL gets
  the tags without the switch (`withheld`): a `dbt_project.yml` edit would stop
  that rewrite's refactor comparison and downstream impact check. Apply it,
  then `transform declare <model>` adds the switch in a plan of its own.
- **The tag.** `pii`, Elementary's default, or the first entry of the
  project's own `pii_tags`. Elementary reads both vars while it runs the
  project's test, so a block keyed by the root project's name wins over the
  global one and a block keyed `elementary` is not read. Write `pii_tags` as a
  list: some releases, 0.23.0 among them, match a model's tags against a single
  string's characters, and a plan warns where it is one.

A warning states the trade on every plan that tags a model. The release
matters: before 0.19.2 the package has no such rule, and 0.19.2 to 0.19.4 read
a model's tags but no column's `config.meta.tags`.

| Field of `data.pii_tags` | Meaning |
|---|---|
| `tag`, `tag_source` | the tag written; `default` or `pii_tags` |
| `switch` | `var`, `path`, `status` (`added`, `already_on`, `set_off_by_project`, `unread`, `withheld`, `not_written`) |
| `release`, `rule` | the installed release and what it does with the tags: `none`, `model_tags_only`, `model_and_column_tags`, `unknown` |
| `sampling` | the sentence the warning states |
| `counts` | columns per status |
| `models[]` | `model`, `path`, `model_tag`, and `columns[]` (`column`, `version`, `status`: `added`, `already_tagged`, `not_written`, with a `reason`) |

`transform declare` proposes a model whose marks predate the tag with a
`pii_tags` field naming the columns.

### A versioned model

A model with native dbt versions has one YAML entry with a `versions:` list.
Name one version by its label, `"model": "dim_teams.v2"`. The declaration then
renders into that item of `versions:`:

- the description and model facts go to the version's `description` and
  `config.meta.dex`;
- the column facts go to the version's own column entries.

The bare `"model": "dim_teams"` renders into the shared top-level entry, which
every version inherits. A version's file stem (`dim_teams_v2`) is refused,
naming the label, because a declaration under that name would add a second,
plain entry.

Two dbt rules decide what the version holds:

- **Lists concatenate.** dbt merges a version's `config` into the shared one,
  concatenating lists and merging mappings. A model-level fact (`grain`,
  `population`, `assumptions`, `history`, `partitions`) stated at both levels would be read
  back as neither, so one stated at the other level is refused, naming the move.
- **An inherited column is replaced, not merged.** A version's own column entry
  replaces the inherited one wholesale. A fact about an inherited column is
  therefore written as an override: the column joins the version's `exclude`
  list, and the version gets its own entry, carrying the inherited description
  and tests forward. A plan warning names each one. A fact the inherited entry
  already states changes nothing.

A `references` to `dim_teams.v2.team_id` renders `to: ref('dim_teams', v=2)`.
Every reader below reads a version as dbt builds it, under its label. The
workflow is in `model-versions.md`.

## A parent from an installed package

Most marts read a package's staging models (Fivetran's, the dbt-labs
packages'), and the entity a mart holds one row per is usually one of them.
`population.parent` and `references` name it by its model name, as `ref()` does,
and the declaration lives on the project's own model: nothing under the packages
directory is written.

- **The project wins.** The project's models, seeds and snapshots are looked up
  first, so a project override of a package model is the parent, as it is for
  `ref()` and for `transform references`.
- **Columns.** The parent column is checked against the package model's SQL,
  then against the compiled SQL in the project's manifest. A staging model that
  lists its columns through a macro, with no compiled manifest yet, cannot be
  read: the column is a warning naming the package, not a refusal, and
  `transform build --verify` reads the built relation. A column the package
  model provably lacks is refused, naming the package and its file.
- **The plan-time driver check** (`check: population_parent`) walks the
  package's own `ref()` lineage, so a mart driven from the package's parts table
  under a declared package conversations parent is `contradicted`. Column-only
  macros (`fill_staging_columns`, `dbt_utils.star`, the cross-database type and
  date macros) do not hide a relation; any other macro in the lineage, such as a
  `union_data` that reads relations itself, makes the check `unchecked`.
- **At build time** the parent population is measured on the package model's
  relation. A package that sets `+schema` builds into `<dev schema>_<name>`, and
  `--verify` reads those namespaces too, since the dev target wrote them.

## What is checked

Refused, with the fix named:

- a model the project and the plan do not have;
- a declared column or grain column the model's SELECT list does not produce
  (skipped, with a warning, when the SELECT list cannot be read statically);
- a `references` target that is not `<model>.<column>`, names nothing, or names
  a column the target does not produce;
- an unknown `role`, `additivity` or `evidence`, or an unknown field;
- a population filter listing values on a column that looks like personal data;
- a `population.parent` naming no model, seed or snapshot of the project or an
  installed package, naming the model itself, mapping an output column the
  model does not produce, or a parent column the parent does not produce. A
  source is not a parent: name the staging model that selects from it (the
  refusal says so where the name is a source table);
- a `population.parent` or `references` naming a package model the project's
  `dbt_project.yml` disables with no project model of that name;
- a declaration on a project override of a package model the package documents,
  naming both files. A hand-written `schema_yml` entry for that model is refused
  the same way, before dbt parses.

Warned, never refused: a `population.parent` key that is not the declared
grain, a missing description, grain, population, assumptions or
column role (one warning per missing field), a measure without its aggregation,
additivity or unit, an assumption missing its decision, chosen value or evidence,
and a model the plan writes SQL for with no declaration at all (except an
override of a package-documented model, which can take none). Where the SQL
already implies the decision, the warning names it: `fct_orders declares no
population rule; its SQL filters on status`.

A plan carrying declarations or `schema_yml` edits is parsed by dbt against a
throwaway copy of the post-change project before it is stored, and degrades to a
named warning where dbt is not installed.

## `data.declarations`: drafted, declared, missing

For every model a plan creates, edits or declares, the plan envelope carries
`data.declarations.<model>` with three parts. It is computed from the `.dex/`
cache and the post-change repository only, so it scans nothing and costs nothing
on any connector.

```json
{"drafted": {
   "grain": {"value": ["order_id"],
             "evidence": "order_id is a proven unique key of raw_orders, carried through unchanged"},
   "columns": {
     "customer_id": {"from": "raw_orders.customer_id",
                     "role": {"value": "foreign_key", "evidence": "the join ... was verified, no orphans"},
                     "references": {"value": "customers.customer_id", "evidence": "..."},
                     "nullable": {"value": false, "evidence": "..."}},
     "region": {"from": "customers.region",
                "nullable": {"value": true, "evidence": "it comes from the outer side of the left join ..."}},
     "discount_rate": {"from": "raw_orders.discount_rate",
                       "unit": {"value": "fraction", "evidence": "... a hypothesis about the unit, not a certified one"}}},
   "domains": [{"column": "raw_orders.status", "used_in": ["where"],
                "values": ["shipped", "cancelled"], "elided": 0, "complete": true}],
   "precedent": [{"column": "raw_orders.status",
                  "this_model": [{"usage": "where", "expression": "status <> 'cancelled'"}],
                  "readers": 5,
                  "groups": [{"usage": "where", "expression": "NOT status IN ('cancelled', 'returned')",
                              "count": 4, "models": ["fct_revenue", "..."], "elided_models": 0},
                             {"usage": "none", "count": 1, "models": ["fct_gross_orders"], "elided_models": 0}],
                  "elided_groups": 0, "completeness": "complete", "limits": []}],
   "inputs": [{"relation": "raw_orders", "profiled": true, "identifier": "shop.main.raw_orders"}],
   "incomplete": []},
 "declared": {"description": "...", "grain": ["order_id"], "population": {...}, "columns": {...}},
 "missing": ["assumptions", "columns.amount.unit"]}
```

`transform plan` never writes `drafted` into the project; only `transform declare`
does, and only the subset described under "Declaring models that already exist".
Each fact carries the `evidence` it rests on, and a fact the cache cannot support is left out rather than guessed:

| Drafted | When |
|---|---|
| `grain` | the `GROUP BY` keys when the model aggregates; otherwise a key the driving relation's profile *proved* unique, selected unchanged, with every join an equality on a key proven unique on its joined side. Any other join, a right or full join, a set operation or an `UNNEST` gives `{"value": null, "withheld": "<why>"}` |
| `columns.<c>.from` | the upstream `relation.column` a column passes through from unchanged, followed through CTEs |
| `columns.<c>.role` | `key` for a single-column drafted grain; `foreign_key`, with `references`, for a column carrying a join `explore relationships --verify` measured with no orphans. A join measured with orphans would fail the `relationships` test a `references` renders, so it is `references: {"value": null, "withheld": "<the orphan rate>"}` instead. Where the column joins cleanly to several relations (the raw table, its staging model, a dimension), a parent whose column is not unique and the model itself are passed over, a model of this project wins over a seed or snapshot and those over a raw table, and the model nearest this one in the project tree breaks a tie; `evidence` names the other clean parents. A warehouse that reports `STG_CUSTOMERS` resolves to the project's `stg_customers`. The joins read are the input column's; where those reach only raw tables (a staging model over a source, on a warehouse whose build lives in another schema) and the model is already built and profiled, the built relation's own clean joins are read instead, so `stg_orders.customer_id` references `stg_customers` |
| `columns.<c>.pii` | the upstream column's PII flag, category and confidence. On a model the plan creates, the category (never the confidence) is also written as the column's `contains_pii` and `pii_category` stamp; see `data.pii_metadata` |
| `columns.<c>.nullable` | `true` on the outer side of a left, right or full join whatever the upstream NULL rate; otherwise from the upstream NULL fraction |
| `columns.<c>.additivity` | `semi_additive` where `explore profile --check-cumulative` found the upstream column never decreasing |
| `columns.<c>.unit` | `fraction` for a non-integer column profiled entirely in 0 to 1; `percent` for one named like a percentage profiled in 0 to 100. A hypothesis, never a certified unit |
| `domains` | the cached value domain of each column the SQL filters (`where`, `having`, `qualify`) or branches on (`case`), capped by `profile_value_domain_cap` with the rest counted in `elided`. A PII-flagged column's values are never drafted: `values` is null and `withheld` says why |
| `precedent` | for each upstream column the SQL filters, branches on or aggregates, what the project's other models reading the same relation do with it: `this_model` (this model's own uses), then `groups`, one per filter conjunct (`where`, `having`, `qualify`), `CASE` condition (`case`) or aggregation (`aggregation`), with `count` and `models`, and `usage: none` for readers that keep every value. See below |
| `inputs` | every relation the SQL reads; one the cache has not profiled is `profiled: false` with the `command` that would profile it |
| `population_parent` | for a model that declares no `population.parent`, the entity dex drafts it is about, with `evidence`, `supported_by`, `detail`, `alternatives`, `driving_relation` and `drives_from_parent`; `{"value": null, "withheld": "<why>"}` where nothing qualifies. See "A drafted parent" below |
| `incomplete` | why part of the SQL was not read: a macro or jinja block, a set operation, an unqualified column in a multi-relation select |

`declared` is what the model's YAML entry says once the plan lands: this
payload's declaration merged over whatever the entry already carried. `missing`
names each intent field nobody has supplied (`description`, `grain`,
`population`, `assumptions`, `columns.<c>.role`, and a measure's `aggregation`,
`additivity` and `unit`), and each is also a warning. Where the drafted grain and
the declared one disagree, a warning says so. An override of a package model the
package documents owes nothing: its `missing` is empty, and `package_documented`
names the `package` and its `package_entry`, the YAML file that documents it.

### Precedent

Precedent is evidence, not a rule. Every group is listed, conflicting ones
included, and none is called the majority: four models excluding cancelled orders
and one keeping them is the case worth reading before writing a sixth. Decide,
then record the decision in the declaration with `evidence: precedent`, naming the
models you followed.

- A column is the same column only where the SQL resolves to it through its
  aliases and CTEs. `status` on another relation is not precedent.
- Readers are the models that `ref()` or `source()` the relation directly. A
  model reading a downstream model built from it is not counted.
- Groups are by sqlglot's rendering of each fragment, not by logical
  equivalence: `status not in ('a', 'b')` and `status <> 'a' and status <> 'b'`
  are two groups.
- `completeness` uses the `transform references` vocabulary. It is `incomplete`
  when a reader could not be read statically (a macro, a jinja block), when a
  `ref()` could not be resolved, or when a use of the column could not be traced;
  each reason is in `limits`, and such a reader is never counted as one that
  keeps every value.
- Capped at 10 groups and 5 model names per group, with the rest counted in
  `elided_groups` and `elided_models`.
  `transform references <model.column> --usage --full` returns the same answer
  uncapped, before any SQL is written.

### Literals the column never holds

Where the SQL compares a column directly to literals (`=`, `<>`, `IN`, `NOT IN`)
and the cache holds that column's complete value domain, a literal the domain does
not contain is a warning, naming any value that matches it ignoring case and
whitespace ("compares stg_orders.status to 'Cancelled', which none of its 3
profiled values is; 'cancelled' matches it ignoring case and whitespace"). It is
silent when the domain was capped (`elided` above 0), when the column carries a
PII flag at any confidence, when the comparison wraps the column in a function,
and when the literal's type differs from the column's values. Never a refusal: a
filter on a value that does not exist yet is sometimes the intent.

### Contradictions

On a model that already exists, `data.declarations.<model>.contradictions` lists
each declared rule this plan's SQL and the post-change declaration disagree on.
Each entry is also a warning. A new model has no prior to compare, so only
`population_parent` applies to it and it carries the key only when that rule
reports something; an empty list means nothing was contradicted.

```json
{"check": "population", "status": "contradicted",
 "rule": "population.filters status excludes ['cancelled']", "column": "status",
 "stale": "sql", "prior": "status <> 'cancelled'", "preexisting": false,
 "row_delta": 2}
```

| `check` | Fires when |
|---|---|
| `population` | the predicate implementing a declared `population.filters` entry is removed or changes the values it keeps. `excludes` is met by `<>`/`NOT IN` on exactly those values, or by an `IN` list that leaves them out; `includes` by `=`/`IN` on exactly those values |
| `population_parent` | the model declares `population.parent` and the relation driving it has no `ref()` lineage to that parent, in either direction. Fires on a new model too. A RIGHT, FULL or CROSS join that keeps the parent's rows is silent. `authored` names the driver and `parent` the parent. A package parent or driver is read through the package's own `ref()` lineage. A driver or lineage dex cannot read (a macro that may read a relation, `{% if %}`, a set operation, a literal name, packages not installed) is `unchecked` |
| `grain` | the drafted grain (the `GROUP BY` keys, or a carried key) differs from the declared grain, or a declared grain column leaves the SELECT list |
| `columns` | a column whose declaration states a role, unit, additivity or another `config.meta.dex` field leaves the SELECT list. It names what the column was declared as, beside the plain `schema.yml` divergence warning |
| `additivity` | the model takes `SUM` of an upstream column its own model declares `semi_additive` or `non_additive`, or `AVG` of one declared `non_additive` with a `fraction` or `percent` unit. `declared_on` names that upstream model. A running total the cumulative check found and nothing declares fires too, without `declared_on`; a column declared `additive` never does |

Three states are compared: the prior SQL and declaration, the authored SQL and
the post-change declaration, and what this plan changed between them.

| What the plan did | `stale` |
|---|---|
| changed the SQL, left the declaration, and they now disagree | `sql` |
| changed the declaration, left the SQL, and they now disagree | `declaration` (or the plan is half done) |
| changed both, and they still disagree | `either` |
| changed both, and they agree | nothing reported |
| touched neither side of a rule that already disagreed | nothing reported |

`preexisting: true` marks a rule that already disagreed before this plan and
that this edit touches. `status: unchecked` (with `reason`, and no `stale`) is a
rule the plan touched that Dex could not read the SQL for: a macro or jinja
predicate, a function around the column (`lower(status) <> 'x'`), a subquery, a
set operation, or a grain no key proves. It never claims the rule was removed.
Comparison is on sqlglot's reading of the SQL, so a reformat, an alias rename,
`!=` for `<>`, and `NOT IN ('a', 'b')` for `<> 'a' AND <> 'b'` are silent.

A contradicted population is paired with row attribution's report of the same
predicate. Where attribution measured it (DuckDB, or `--attribute-rows` with the
cost handshake on a billed connector), `row_delta` is its delta and the warning
cites it; where it did not, the warning carries attribution's reason. Nothing
here runs a query of its own, refuses a plan, or blocks apply.

### A drafted parent

Most models declare no `population.parent`, so the population checks above
would never run on them. For each such model the plan drafts one, keyed
by the model's grain (the declared grain, else a uniqueness test on the model,
else the grain the SQL proves; a `GROUP BY` proves one with no cache), from four
kinds of evidence, strongest first:

| `evidence` | The candidate |
|---|---|
| `unique_key` | a model, seed or snapshot of the project or an installed package whose `unique` or combination test, declared grain, or profiled key is the grain, column for column |
| `relationship` | the parent a `relationships` test, a declared `references` or a verified orphan-free join names for each grain column, on this model or on the column the grain is carried from |
| `description` | the noun after "one row per" in the description names the candidate, which carries the grain columns |
| `driving` | the relation that drives the SQL, when the grain is carried from it unchanged and the model does not aggregate it |

A source is never a candidate (it is the raw table under a staging model), nor
is the model itself, anything downstream of it, or a time spine or model
generated in SQL. The best tier wins, then the most tiers agreeing, then
an ancestor of the model, then the candidate the others descend from;
`alternatives` lists the runners-up. A declared `population.parent` always wins
and is never drafted over.

```json
"population_parent": {
  "value": {"model": "stg_conversations", "key": {"conversation_id": "conversation_id"}},
  "evidence": "unique_key", "supported_by": ["unique_key", "relationship"],
  "detail": "conversation_id is unique on stg_conversations (a unique test); ...",
  "drafted": true, "driving_relation": "stg_parts", "drives_from_parent": false}
```

A warning names the draft. `drives_from_parent: false` means the rows come from
a relation outside the parent's lineage (the child table), so the model holds
whatever keys that table holds. The draft is never written into the project.
`transform build --verify` measures the built model against it; see
"Measured against a drafted parent" below.

### Change scope

`data.change_scope` is what an edit to an existing model changes beside
its request, read from both versions with no query: whether the row population
moves, and which outputs are removed, retyped, re-aggregated or re-NULLed. It is
held to the assumptions above, not to a new field: a change is `declared` where
an assumption's `column` names a column it governs, and `undeclared` (a warning)
otherwise. So the scope of a repair is stated with what already exists:

- a broad filter: an assumption naming the filter column on each model it
  changes, and a population `rule` (or `filters` on a column the model carries)
  on a roster it deliberately keeps or drops. `data.change_scope.population`
  lists the models whose population changed and the ones kept;
- a coverage repair (missing days or accounts): the spine or parent it joins
  is a population change (`join_added`, often `group_by_changed`), settled by an
  assumption naming the grain column (`visit_date`: every day in the range).
  `count(*)` over a left join counts one on an empty row, so moving to
  `count(<child key>)` is an `aggregate_changed` to record on the count column
  (an empty window counts zero, as before), and a `coalesce` added to an average
  is a `null_handling_changed` that changes what NULL meant;
- an inferred default stays `default`: retaining parents without children,
  keeping a roster whole when the request names only metrics. The assumption's
  `detail` says why in one line and travels in `data.decisions`;
- re-driving a model: the relations its rows come from change, or its
  declared `population.parent` is removed or replaced. That is a `redriven`
  population change (`reason: redriven`), judged against the applied model or,
  for a model only an earlier unapplied plan wrote, that plan (`against:
  earlier_plan`). It is `declared` only by an assumption on the model at
  `request` or `contract` tier; a `precedent`, `data` or `default` one leaves it
  `undeclared`, since which entity a model is about is never settled by
  observed counts. NULL aggregates on a parent-driven model point at the join
  key, not at a new driving relation.

The full record is in `commands.md` under `transform plan`.

## Declaring models that already exist: `transform declare`

A plan declares the models it creates or edits. Models written before
declarations existed have none, and dex never adds them unasked. To adopt them,
select some and let one plan propose what dex already measured:

```bash
dex transform declare stg_orders,stg_customers fct_orders
dex transform declare --edits-file intent.json   # every model, with intent
```

The selector is the one `maintain verify` takes: model names, repeatable and
comma-separated, case-insensitive, and none for every model. It is read from the
repository, so nothing is compiled. A versioned model is selected by version:
`dim_teams.v2` (or its file stem `dim_teams_v2`) selects one, and the bare
`dim_teams` selects every version. Each is proposed into its own `versions:` item.

**What is proposed.** Per model, only the fields its YAML does not already state:

| Drafted fact | Written as | Only when |
| --- | --- | --- |
| `grain` | `config.meta.dex.grain`, plus `unique` and `not_null` on a single column | no grain is declared |
| `role: key` | the column's `role` | the column has no role |
| `role: foreign_key` | the column's `role` | the column has no role |
| `references` | `references` and a `relationships` test | the column's role is absent or `foreign_key`, and the parent is a model, seed or snapshot of this project or of an installed package (a join verified to a raw table stays in `drafted`) |
| `additivity: semi_additive` | the column's `additivity` | no additivity is declared |

The unit shape, NULL facts, PII flags and value domains are evidence, not
declarations. They stay in `data.declarations.<model>.drafted` and are never
written. Intent (`description`, `population`, `assumptions`) is never drafted.

**Supplied intent.** The payload is the `transform plan` payload with
`declarations` only (`edits` are refused; SQL changes go through `transform plan`).
A supplied declaration wins over the draft field by field, and its model is
considered first. A supplied model the selector does not select is refused, and
so is a malformed one, exactly as in `transform plan`.

**Each model is accounted for.** `data.proposed` lists each model in the plan with
`fields` (every drafted fact written, with its evidence) and `supplied` (the
paths the payload stated). `data.skipped` lists every other selected model:

| `reason` | Meaning |
| --- | --- |
| `not_a_model` | no `.sql` model of that name under the model paths |
| `python_model` | a Python model; dex drafts from SQL only |
| `sql_unreadable` | the SQL could not be read statically (`detail` says why) |
| `unprofiled_inputs` | the cache has not profiled what it reads; `commands` holds an `explore profile` call that can reach each one: `explore profile <dev namespace>.<model> --target dev` for a project model whose dev namespace the source allowlist does not reach, and none (the reason says why) for a name that matches several profiled relations, which no profile run settles. Nothing is scanned |
| `nothing_drafted` | the cache proves no key, verified join or running total for it |
| `complete` | it already declares every fact dex can draft |
| `not_writable` | its YAML cannot be spliced predictably (a flow-style entry), or a drafted fact does not fit the SELECT list; the rest of the batch still plans |
| `package_documented` | it overrides a package model the package documents; dbt gives the package's entry to the override and allows it none of its own (`detail` names the file), so it takes no declaration |

Where present, `missing` lists the intent a skipped model still owes; a
`package_documented` model owes none and carries it empty.

**The cap.** At most 25 models are proposed per plan; `--limit N` narrows that and
never widens it. Skipped models do not count. The models left over are counted in
`data.elided_count` and in `notes`. Apply the plan and run the same command again:
the models just declared are now `complete`, so the next batch is proposed.

**Nothing to propose** returns `ok` with `plan_id: null`, no diff, and a note.

Otherwise the declarations go through the same path as a `transform plan`
declaration: rendered into the existing entry (shared files included, every
other byte kept), gated by dbt's parse, and drafted, with `data.declarations`,
`data.decisions` and, for a declared mart, `data.semantic_proposal`. Free on
every connector: it reads the repository and the cache and opens no connection.

## Checked against the built relation

`transform build --verify` and `maintain verify` hold each declaration to the
relation dbt built, with aggregate-only statements (no row leaves the
warehouse):

| Declared | Finding | Severity |
|---|---|---|
| `grain` | `grain_broken`, `data.source: declaration`, with the duplicate count | high (low below `maintain.grain_min_rows`) |
| `unit: fraction` with a value outside 0 to 1 | `unit_out_of_range`, with the observed `min` and `max` | medium |
| `unit: percent` with every value within 0 to 1 | `unit_out_of_range`; a question rather than proof, since small percentages land here too | medium |
| `date_format` with non-NULL text that is not a date in that format | `date_format_mismatch`, with `mismatched_rows` and `non_null_count`, never the text | medium |
| `additivity: additive` on a running total | `additivity_contradicted`, with the entity, the ordering column and the decrease fraction | medium |
| `population.filters` value still present | `population_contradicted`, with the count of contradicting rows, never the rows | high |
| `population.parent`, eligible parent keys absent from the model | `parent_population_missing`, distinct-key counts, `excluded_by_filters` for parents a declared filter rules out | high (medium when a declared filter's column is not on the parent) |
| `population.parent`, model keys the parent does not have | `parent_population_unexpected`; these keys are never the population | high |
| `history`, a measure disagreeing with the declared policy | `temporal_transition_count_mismatch`, `temporal_latest_transition_mismatch`, `temporal_first_attainment_mismatch`; entity counts, never values | high |
| `history`, entities differing from its `population` | `temporal_population_missing`, `temporal_population_unexpected` | high |
| `history.time.provenance` its column and the snapshot's strategy cannot satisfy | `temporal_provenance_contradicted` | medium |
| `freshness` on a time column whose newest value trails the warehouse's clock by more than `max_lag`, or that holds no value | `freshness_exceeded`, with `lag_seconds` (`null` and a `reason` of `no_rows` or `all_null` where there is no newest value), `max_lag_seconds` and `basis` | high on a `capture` basis, medium on `business` |
| `freshness.deadline` passed today (in its `timezone`, on a day `days` includes) with no value from today in the column | `deadline_missed`, with the `deadline`, `timezone`, `days`, `basis`, the `target_date` judged and a `reason` of `not_today`, `no_rows` or `all_null`; counts, never a value | high on a `capture` basis, medium on `business` |
| `not_future` on a time column holding values later than the warehouse's clock plus the `tolerance` | `future_values`, with `future_rows`, `non_null_count`, `timezone` and `tolerance`; `freshness_declared: true` where the column declares a `freshness` too; counts, never a value | medium |

A `population.filters` entry stating both `includes` and `excludes` is judged as
two rules, one per list, each with its own `population_contradicted`.

`null_rule: never` needs no check of its own: it renders as a `not_null` test,
which the build runs. A single-column `grain` renders as a `unique` test, so the
build path leaves it to that test; `maintain verify` ranks the declared grain
first among its grain sources, so one model's grain is checked once.

The additivity probe orders the column by the declaration's own entity and time
columns: a composite grain naming both, else the `foreign_key` (or `key`) and
`time` roles, else the relation's first id-shaped and temporal columns. Declare
the roles where that guess would be wrong.

Each declared parent also gets a record under `data.parent_population`: the
declaration, the counts and a `status` (`satisfied`, `contradicted`,
`not_applicable` when the parent and the model are both empty, or `unchecked`
with a `reason_code`). A column a join supplies is judged by its `null_rule`
too (`join_field_all_null`), with the join's coverage beside it; see the
maintain skill's `axes.md`, "Join contract".

A model derived from a dbt snapshot's status history declares its temporal
contract in `history`; see "Temporal contracts: `history`" below.

### Freshness: how old the newest row may be

A model's time column may say how fresh its data should be, as a lag, a
daily deadline, or both:

```json
"columns": {"loaded_at": {"role": "time",
                          "freshness": {"max_lag": "6h", "basis": "capture"}}}
```

```json
"columns": {"loaded_at": {"role": "time",
                          "freshness": {"deadline": "07:00",
                                        "timezone": "America/Chicago",
                                        "days": ["mon", "tue", "wed", "thu", "fri"],
                                        "basis": "capture"}}}
```

- **On the time column only.** A `freshness` on a column whose role, in the
  declaration or already in the model's YAML, is anything but `time` is refused,
  naming the fix. Several time columns may each declare one.
- **`basis`** says what the column is. `capture` is when the row was loaded: a
  stale capture time means loading stopped, and nothing excuses it (`high`).
  `business` is the event's own time: a quiet period, late-arriving events or a
  backfill can leave it legitimately old (`medium`, and the finding says to
  check the load before the source). The verdict is the same on both.
- **The clock is the warehouse's**, read in the same statement as the newest
  value, by `maintain verify` and by the generated test alike, so the two agree
  and neither depends on the machine running them. A timestamp with no time zone
  is read as UTC, as dbt's source freshness reads one; a date is read as its UTC
  midnight, so give a date column a lag of a day or more. A newest value ahead of
  the clock passes, and its record says `ahead_of_clock`. On Redshift the clock
  is `getdate()`, which reads the session's time zone: UTC unless a user or
  session sets another, so keep the dbt and Dex sessions on UTC there.
- **No rows is not fresh.** An empty model, or a column NULL on every row, is
  `freshness_exceeded` with `reason: no_rows` or `all_null`.
- **A lag is not a deadline.** `max_lag` says how far behind the clock the
  newest value may be at any moment; `deadline` says that by a time of day the
  column must hold a value from that day. "No more than six hours behind" is not
  "updated by 07:00", so neither is ever read as the other, and a block may
  state both.
- **A deadline is read in its `timezone`.** `deadline` is 24-hour `HH:MM`,
  written back zero-padded (`7:00` is `07:00`); quote it in YAML, which reads an
  unquoted `10:00` as the number 600 (refused, naming the fix). `timezone` is
  required with it, an IANA name (`America/Chicago`, `Europe/London`), checked
  when the declaration is written. `days` limits the check to those weekdays,
  read in the same zone, stored as `mon` to `sun`, Monday first; without it
  every day is checked. `timezone` or `days` without a `deadline` is refused.
- **What a deadline checks.** On a day it applies, once the deadline has passed
  on the warehouse's clock, the column's newest value must fall on or after
  that day's local midnight (the column read as UTC, as above). Before the
  deadline, and on a day `days` leaves out, there is nothing to judge
  (`not_applicable`, `before_deadline` or `not_scheduled`). The day is read
  from the clock of the machine running the check, in the declared zone, as
  Elementary's `data_freshness_sla` reads it when it compiles. It is
  `deadline_missed` when the deadline has passed with no value from today, no
  rows or no value (`reason: not_today`, `no_rows`, `all_null`).
- **Put a load deadline on a capture time.** The check needs a value from
  *today*. A business time holds the events' own times, so a nightly load of
  the previous day's events never meets a same-day deadline on it, whenever it
  lands. A deadline on a `business` column is still written, with a warning,
  and is `medium` when missed; on a `capture` column it is `high`.
- **No schema version.** `config.meta.dex` keys are not versioned: `deadline`,
  `timezone` and `days` are added to `freshness` beside `max_lag`, which is
  now optional. An older engine's schema for `freshness` requires `max_lag`
  and knows no other key, so upgrade every engine that reads the project
  before declaring a deadline.
- **Why a declaration field and not dbt's `freshness`.** dbt's `freshness`
  block covers sources only: `dbt source freshness` reads a source's
  `loaded_at_field`, and nothing in dbt checks a model's own data. A model is
  where a stale load shows up for the people reading it, and a declaration is
  what `maintain verify` already holds to the built relation.

Each check a declared freshness states gets a record under `data.freshness`
(`maintain verify`, and `data.verification.freshness` on `transform build
--verify`), with `check: max_lag` or `check: deadline`, so a column declaring
both has two. A lag's record carries the column,
`max_lag`, `max_lag_seconds`, `basis`, the `rows` and `lag_seconds` measured, and
a `status` of `satisfied`, `contradicted` (with `finding: freshness_exceeded`) or
`unchecked` with a `reason_code` (`not_temporal` for a column that is no date or
timestamp, `column_missing`, `lag_unreadable` where the column holds values but
the warehouse returns no lag for them, `probe_refused`, `scan_offered`). The lag
is the clock minus the newest value, so on a column that looks like personal
data the verdict stands and the lag is withheld (`lag_withheld: true`), and the
newest value is never computed: the check counts the rows within `max_lag`, as a
unit's range is, unless a person cleared the column in `pii_overrides`. A
deadline's record carries the column, `deadline`, `timezone`, `days`, `basis`,
the `target_date` judged and the `rows`, with a `status` of `satisfied`,
`contradicted` (with `finding: deadline_missed`), `not_applicable`
(`before_deadline`, `not_scheduled`) or `unchecked` with the reasons above. It
counts the rows on or after the day's local midnight and never computes a
value, on a column that looks like personal data too. The check is one
statement per model, a `MAX` and a `COUNT` per declared lag and two `COUNT`s per
declared deadline, priced with the other declared facts on a metered
connector. With `declarations.render_tests` on a lag also renders
[`dex_freshness`](#dex_freshness-a-time-columns-freshness) (a deadline alone
renders none, and a `dex_freshness` left listed on a column whose lag was
dropped is reported `stale`); with `monitors.vendor: elementary` a deadline
renders Elementary's `data_freshness_sla`
([below](#elementary-monitors-from-a-declaration)). `maintain semantic` reports a
changed `freshness` as high-severity declaration drift, since a looser lag or a
later deadline silences an alert with the SQL untouched.

### Not in the future: no value ahead of the clock

Freshness limits how old the newest value may be, not how far ahead a value may
lie, and one future value makes a stale table look fresh. A model's time column
may say that none does:

```json
"columns": {"loaded_at": {"role": "time", "not_future": true},
            "event_date": {"role": "time",
                           "not_future": {"timezone": "Europe/Rome",
                                          "tolerance": "5m"}}}
```

- **The limit is the warehouse's clock**, read by `maintain verify` and by the
  generated test alike. A later value fails, a value equal to it passes, and NULL
  never fails (`null_rule: never` covers NULLs).
- **`timezone` is the zone the column's values are written in.** A date is held
  to that zone's date, so it **needs** one: the plan refuses a date column with no
  `timezone`, or warns where it could not read the type. A timestamp carrying no
  zone is held to that zone's wall clock, and is read as UTC with none, as
  `freshness` reads it: declare the zone where the column holds local times, or
  rows from an hour ago in Rome read as future. A timestamp that carries its zone
  is an instant, which `timezone` does not change.
- **`tolerance`** moves the limit ahead of the clock, for source clocks that run
  slightly fast. On a date it moves the clock before the date is taken, so `5m`
  admits tomorrow's date in the last five minutes of the day.
- **Leave it off a column that holds the future on purpose**: a due date, a
  booking, or an end date whose open rows hold `9999-12-31`.
- **With `freshness`**, the two stay separate verdicts. A future row can leave
  `freshness` `satisfied` on a stale table, so `future_values` carries
  `freshness_declared: true` and says the freshness verdict cannot be relied on
  until those rows are fixed. A `deadline` is affected the same way.
- **On the time column only**, as freshness. `false` and an empty mapping are
  refused: to drop the rule, remove it from the model's YAML.
- **On Redshift the clock has whole seconds** (`getdate()`), so a row written in
  the same second can read as future. Declare a `tolerance` of a second or more
  where a check runs right after the load.

Each declared rule gets a record under `data.not_future` (`maintain verify`, and
`data.verification.not_future` on `transform build --verify`): the column, its
`timezone` and `tolerance`, `rows`, `non_null_count`, `future_rows`, and a
`status` of `satisfied`, `contradicted` (with `finding: future_values`),
`not_applicable` (`no_rows` or `all_null`: no value to judge) or `unchecked` with
a `reason_code` (`timezone_missing` for a date with no zone, `type_unread`, `not_temporal`,
`column_missing`, `probe_refused`, `scan_offered`). The check is two `COUNT`s per
declared column, on a column that looks like personal data too. With
`declarations.render_tests` on, the rule also renders
[`dex_not_future`](#dex_not_future-a-time-column-not-in-the-future).
`maintain coverage` credits that test only at the declared zone and tolerance,
and `maintain semantic` reports a changed `not_future` as high-severity
declaration drift, since a wider tolerance silences the check with the SQL
untouched.

### Continuity: no gap in the time column

A table can be fresh and still miss whole days, or miss one key on some days. A
model's time column may say it has no gap:

```json
"columns": {"ordered_at": {"role": "time",
                           "continuity": {"grain": "day", "by": ["region"]}}}
```

- **A gap is a run of empty buckets between two buckets holding rows.** With
  `by`, the search runs per value of those columns, so a region missing the 2nd
  that the other regions have is a gap for that region. Five empty days in a row
  are one gap; the count is of runs, not of empty buckets.
- **An edge is never a gap.** Data that starts late or stops early has no gap
  there, so the answer never depends on today's date. Whether data stopped too
  long ago is [freshness](#freshness-how-old-the-newest-row-may-be)'s question:
  declare both on the column for both answers.
- **Declared, never assumed.** A time column with no `continuity` renders no
  test: plenty of correct models have empty days (no orders on a Sunday), so
  the field is the author's claim that this one does not.
- **Buckets are read in UTC.** A timestamp with no time zone is read as UTC and a
  date as its UTC midnight, as freshness reads them. Each bucket is a whole
  number computed from the value's epoch seconds (calendar grains through its UTC
  day's civil date), so no warehouse's session time zone or week-start setting
  changes the answer; `week` is the ISO week, starting Monday. A grain finer
  than a day on a date column is an error.
- **NULL times are left out**; a NULL `by` value is a key of its own.
- **On the time column only**, as freshness: a `continuity` on a column whose
  role is anything but `time` is refused naming the fix, and so is a `by` naming
  the time column.

Nothing in `maintain verify` checks it: the generated test,
[`dex_continuity`](#dex_continuity-gaps-in-a-time-column), is the only check, so
it is listed in `maintain coverage` as `dbt_test` where the column carries one at
the declared grain and keys, else `none`. `maintain semantic` reports a changed
`continuity` as high-severity declaration drift, since a coarser grain or fewer
keys stops a gap failing with the SQL untouched.

### Partitions: an incremental model built in time windows

"Rebuild March" on an incremental model is one window, not 31 runs. A model
dbt materializes `incremental` may declare that an orchestrator builds it in
time partitions:

```json
{"model": "fct_events",
 "partitions": {"grain": "day", "start": "2026-01-01"},
 "columns": {"occurred_at": {"role": "time"}}}
```

- **Incremental only.** A table or a view is rebuilt whole by every run, so a
  run of one window would leave only that window: `partitions` on any other
  materialization is refused, naming the field and the materialization read
  from the files as the plan leaves them (the model's `config()` call, else
  its YAML `config`, else `dbt_project.yml`'s folder config).
- **Cut on the time column.** The model needs a column with role `time`, in
  this declaration or its YAML. With several, `column` names the one; a named
  column whose role is not `time` is refused.
- **An hour grain needs a timestamp**. An hour's window
  (`YYYY-MM-DD HH:MM:SS`) compared with a date reads as that date, so every
  hour's window would select no row. `grain: hour` is refused where the time
  column is known to be a date: its YAML `data_type`, a cast the model's SQL
  writes for it, or the exploration cache's profile of the model (or of the
  one input a bare column passes through from). Where none of them types it,
  the plan warns.
- **UTC, from `start`.** A partition is a UTC day or hour; the first begins at
  `start`'s midnight.
- **What a run receives.** The orchestrator passes each run's window to dbt as
  the vars `min_date` (inclusive) and `max_date` (exclusive), so a filter reads
  `>= '{{ var("min_date") }}'` and `< '{{ var("max_date") }}'` on both a date
  and a timestamp column: `YYYY-MM-DD` at a day grain (the partition of
  2026-03-05 passes `2026-03-05` and `2026-03-06`), `YYYY-MM-DD HH:MM:SS` at
  an hour grain. A backfill of many partitions is one run and one dbt
  invocation, passed the whole range.
- **Where it lands.** The plan writes it to `config.meta.dex.partitions`, and,
  with orchestration on, to the model's `dex_schedule.yml` entry, which the
  Dex component builds as its own partitioned assets.
- **The window in the model's SQL**. The same plan writes the window
  into the model's one `{% if is_incremental() %}` branch, with the branch
  kept, verbatim, as the fallback a run with no partition takes:

  ```sql
  {% if is_incremental() %}{% if var('min_date', none) is not none and var('max_date', none) is not none %}
  where (loaded_at >= '{{ var("min_date") }}' and loaded_at < '{{ var("max_date") }}')
  {% else %}
  where loaded_at > (select max(loaded_at) from {{ this }})
  {% endif %}{% endif %}
  ```

  The window arm is the branch with its one watermark comparison (a column
  compared with a subquery over `{{ this }}`) replaced where it sits, so every
  other predicate of the branch stays in both arms, on the comparison's own
  column as the branch spells it. It is never one `OR` of a test of the vars
  with the watermark, which a warehouse may not prune partitions through.
  `transform compare` compiles the model with `is_incremental()` false and
  never sees this branch, so the plan holds the rewrite instead, whoever wrote
  it: the fallback arm is the original branch verbatim, and the full build
  (every byte outside the branch, its tags and any `{% else %}`) is
  unchanged. The window arm is read too: one `WHERE` filtering the model's
  rows has to AND `<column> >= min_date` and `<column> < max_date` on the
  partitions' column (the input column the model outputs it from, where it
  renames it), each a condition of its own whose bound is the date itself
  (either side of the operator, under a cast or beside other predicates), so
  `where 1=1`, a closed `<=`, a shifted bound or bounds inside an `EXISTS`
  are refused. CRLF
  and LF read as one line ending. A rewrite that fails a check, Dex's or one
  in the payload's own `model_sql` edit, is refused, naming the model; make
  any other change to the model in a plan of its own. An edit to a model that
  already carries the window is held to the same checks against the branch as
  it read before the window: it may change the window arm alone. To change
  the fallback or the full build, write the model without the window and
  declare `partitions` again in the same plan, which writes it.
  The window's own tags carry no whitespace control (`{%-`, `-%}`), which
  would change the fallback as dbt renders it.
- **Where the window cannot be written,** `partitions` is refused, naming why:
  no `{% if is_incremental() %}` branch, more than one, any other jinja
  statement beside it (a `{% set %}`, a `for`, another or a nested `if`), a
  `{{ this }}` outside it, no single watermark comparison in it (two, or one
  on an expression such as `coalesce(loaded_at, ...)`), a watermark under an
  `OR`, a `NOT` or a `CASE` (the window in its place would not select one
  partition's rows: it has to be a condition the `WHERE` ANDs), a watermark
  on another clock than the partitions' column (the model's column has to
  pass the compared column through, as it is, renamed, cast or under a bare
  `select *` that does not replace, rename or exclude it, and both have to
  trace to one input relation; a computed one is refused), or a watermark that
  reads another column from `{{ this }}` than the one the partitions are cut
  on. The partition column is followed along its whole path, through every
  CTE, subquery and `*` modifier, and the watermark's column is read in the
  SELECT that compares it: a CTE that shifts the clock under its own name is
  refused, and a join that also outputs the other relation's clock under
  another name is not. A model whose SQL already reads both vars is accepted
  as written, with no rewrite, under the replay rule below. It is refused where it reads them
  only outside its `{% if is_incremental() %}` branch: its incremental run
  then keeps the branch's own filter, and a backfill of an old window skips
  that window's rows. A model with no such branch reads them on every run.
  One that reads only one of them for its own purpose is rewritten, with a
  warning that a partitioned run sets it too. A
  `partitions` the model's YAML already holds, which this declaration does
  not state, writes nothing. The rewrite carries jinja control flow, so a
  `--no-parse` plan refuses it (only dbt's compile checks a model's control
  flow).
- **Replaying a window.** The window selects its whole range on every run, so
  a partition run again loads it again. The rewrite, and a model accepted as
  written, is refused, naming
  `incremental_strategy` and `unique_key`, where that would add its rows
  twice: an effective strategy of `append`, or `merge` or `delete+insert`
  (ClickHouse's `delete_insert`) with no `unique_key` (an empty list is
  none; an explicit `incremental_strategy: default` is the adapter's
  default). Both are read as dbt reads them: the model's `config()`, its YAML
  `config`, then `dbt_project.yml`'s folder config. Unset, the strategy is the
  connector's adapter default at the version Dex pins:

  | Adapter | Default with a `unique_key` | Without one |
  |---|---|---|
  | DuckDB (and MotherDuck) | `delete+insert` | `delete+insert` (refused) |
  | Postgres, Redshift | `delete+insert` | `append` (refused) |
  | ClickHouse | `delete_insert` or `legacy` (both by key) | `append` (refused) |
  | Snowflake, BigQuery, Databricks | `merge` | `merge` (refused) |
  | Trino | `append` (refused) | `append` (refused) |

  A strategy or a key jinja decides (an `{% if target.name %}`, a `var()`, a
  `{{ }}` in YAML) is a warning, never a refusal, and so is `insert_overwrite`
  where it overwrites the whole table (Snowflake, and Databricks with no
  `partition_by`), so each partition run would leave only its window. The
  refusal names where the strategy is set. Rows deleted upstream inside a
  window stay: replacing by key removes nothing.
- **The window's literals carry no time zone.** `min_date` and `max_date` are
  UTC text, compared as written: on a timestamp with a time zone (Postgres or
  DuckDB `timestamptz`, Snowflake `TIMESTAMP_LTZ` or `_TZ`) the warehouse reads
  them in the session's zone, so a window shifts by that zone's offset. The
  partitions still tile, but one partition's run reads its window shifted; set
  the session to UTC, or cast the column in the model.
- **The first run.** dbt's first run of an incremental model loads its whole
  history while the orchestrator records only the partitions selected, so a
  partitioned Dagster run of a model never built fails before dbt, naming the
  run config `full_refresh: true` and the range to select: the definition's
  first through latest partition, the only range the flag is honoured on.
  The run reads whether the model's relation exists with the shipped
  macro `dex_relations_exist` (catalog metadata only), which the plan writing
  the `partitions` entry into `dex_schedule.yml` adds to the project's macro
  paths where the project defines none. A plan that also edits model SQL
  other than a window rewrite leaves it out, with a warning naming
  `dex transform macro dex_relations_exist`, so the downstream impact check still measures that
  edit. A run with no partition, a job of
  checks, reads no relation and takes no flag.

`maintain semantic` reports a changed `partitions` as high-severity declaration
drift. Nothing in `maintain verify` checks it.

### Measured against a drafted parent

`transform build --verify` also measures each built model that declares no
parent against the one drafted for it, with the declared-parent
statement plus one count. With `--for-plan` only the plan's models are drafted,
and one no parent could be drafted for gets an `unchecked` record
(`no_parent_drafted`); without a plan, up to 25 built models are, the rest
counted in a note. `maintain verify` measures declared parents only. Each gets
a record under `data.verification.population_delta`:

| Count | Meaning |
|---|---|
| `orphan_keys` | the model's distinct keys the drafted parent does not have |
| `missing_parents` | the parent's keys (after any declared `population.filters` the parent can evaluate) with no row in the model |
| `empty_rows`, `empty_columns`, `empty_share` | rows whose child columns (the aggregates, else the columns from a join's outer side) are all NULL or zero: a signal of parents kept with no children to investigate, not proof, since children whose amounts sum to zero read the same |

`status` is `satisfied` (no orphans, no missing parent, `empty_share` at most
0.05), `needs_decision`, `settled`, `not_applicable` (both sides empty) or
`unchecked` with a `reason_code`. `needs_decision` raises a `population_delta`
finding (`high` with orphans, `medium` with missing parents, `low` for empty
rows alone) and is listed under `data.completion.obligations.needs_decision`.
It asks which rows the model is for; dex never picks. Answer it with
`population.parent` (then the declared check governs), or with an assumption
naming the key `column` at `request`, `contract` or `precedent` tier, which
makes the record `settled` with `settled_by`. Every key an orphan says the join
or the parent is suspect, not that the model should be driven from the child
table. Counts and key column names only: no key value is reported. A drafted
parent never appears under `parent_population` or `suppressed`.

A check that could not run is named in `data.suppressed` (`unit`, `additivity`,
`population`, `parent_population`, `temporal`, and `grain` on the build path) with the reason: nothing in scope
declares it, the relation is empty, the column is all NULL, the column was
aggregated away (a rollup cannot carry its population rule's column, so the rule
is checked upstream or not at all), too few observations, or the scan is offered.
A population filter's values are compared as text when the declared values and
the column's type disagree. A unit's range is withheld for a column that looks
like personal data.

### Temporal contracts: `history`

A snapshot can build and hold the right rows while a model over it disagrees
about what the history means. Its own tests adopt its own conventions, so they
cannot settle that. A `history` block states the conventions, and verification
derives each entity's expected values from the snapshot's versions and that policy
alone, without reading the model's SQL:

```json
"history": {
  "snapshot": "hosts_snapshot",
  "entity": {"host_id": "host_id"},
  "status": {"column": "is_superhost", "target": true},
  "initial_observation": "baseline",
  "null_status": "ignore",
  "population": "ever_target",
  "time": {"column": "dbt_valid_from", "provenance": "capture"},
  "measures": {"transition_count": "status_change_count",
               "latest_target_transition_at": "last_status_change_at",
               "first_target_at": "first_superhost_at"}
}
```

| Field | Values | Meaning |
|---|---|---|
| `snapshot` | a snapshot of this project | where the versions come from; a SQL block or a YAML-defined snapshot |
| `entity` | `{<output column>: <snapshot column>}` | the key the model holds one row per |
| `status` | `{column, target}` | the status column of the snapshot, and the value of interest. The target is committed to git, so a column that looks like personal data is refused |
| `initial_observation` | `baseline` | the first observation establishes a starting point and is not a transition |
| | `transition` | a first observation at the target counts as one. This assumes a prior non-target state, so select it only when that is the intent |
| `null_status` | `ignore` | a NULL version is not an observation: true, NULL, true is no change |
| | `state` | NULL is a state: true, NULL, true is two changes |
| `population` | `ever_target`, `all_observed` | the entities the model holds |
| `time` | `{column, provenance}` | the snapshot column the time fields read. `provenance` is `business` (the source recorded it) or `capture` (the snapshot observed it) |
| `measures` | `transition_count`, `latest_target_transition_at`, `first_target_at` | the output columns each expected value is compared with |

`snapshot`, `entity` and `status` are required. A status change is the status
value differing between consecutive versions, ordered by the snapshot's own
validity column, so an edit to another attribute is never a transition. A policy
left out is a plan warning, and whatever rests on it is reported as
`policy_missing`: Dex assumes none. `first_target_at` rests only on `time`.
A `transition_count` needs `initial_observation` and `null_status`, and
`latest_target_transition_at` needs those and `time`.

Under the `timestamp` strategy dbt copies the source's `updated_at` into its
validity column, so that column is source time. Under `check` it is the time the
snapshot ran. `temporal_provenance_contradicted` reports a declaration that says
otherwise, and a column dbt does not write declared as `capture`.

With `declarations.render_tests` on, each measure also renders a
[`dex_temporal_contract`](#dex_temporal_contract-a-historys-measures) test that
agrees with these findings count for count.

`transform plan` also warns when a model refs a snapshot and walks its versions
(`lag`, `lead`, `row_number`, `dbt_valid_from`, `dbt_updated_at`) with no `history`
declared. It is a text heuristic, and only ever a warning.

Each contract gets one record under `data.temporal_contracts`
(`data.verification.temporal_contracts` on a build), keeping three things apart:

- `snapshot_execution`: dbt's status for the snapshot and its strategy. A snapshot
  that built establishes nothing about what a model made of its versions.
- `assertions`: per measure, `population` and `time_provenance`, each with its own
  status and, for a measure, `compared` and `mismatched_entities`.
- `unchecked`: what was not established, with a count of the entities it covers.

| `status` | Means |
|---|---|
| `satisfied` | every assertion held, and at least one entity made a transition |
| `contradicted` | a finding to fix |
| `not_applicable` | `no_history_observed` (the columns agree, and no entity made a transition, so transitions were not exercised), or `empty_input` |
| `unchecked` | not clean; `reason_code` says why |

| `reason_code` | Why it is unchecked |
|---|---|
| `policy_missing` | the declaration leaves out a policy this assertion rests on |
| `business_order_conflict` | a declared business timestamp runs backwards across a status change, so business and capture order give different sequences. Those entities are excluded from every comparison and counted, never guessed |
| `business_timestamp_unreliable` | a declared business timestamp is NULL or stands still at a status change. Those entities' time fields are not compared; their counts are, since capture order is intact |
| `ambiguous_version_order` | an entity's versions share one validity timestamp |
| `hard_delete_records` | the snapshot uses `hard_deletes: new_record`, whose records are versions that do not observe the status |
| `snapshot_not_ancestor` | the manifest does not show the model descending from the declared snapshot, directly or through other models, so nothing was compared. `reason` names the snapshot and any other snapshot the model descends from. Correct `history.snapshot`, or read the snapshot through `ref()`: the manifest cannot see a hard-coded relation. This is reachability, not column lineage: a snapshot reached only through an unrelated join passes it |
| `lineage_unavailable` | the manifest cannot say whether the model descends from the snapshot (no recorded dependencies, or a parent it does not hold), so nothing was compared |
| `snapshot_not_built` | the snapshot failed or was skipped in the last run |
| `malformed_declaration` | a hand-written block does not parse |
| `column_missing`, `relation_not_found`, `probe_refused`, `scan_offered`, `no_entity_comparable`, `nothing_to_compare` | the check could not reach or compare what it needs |

**Limits.** One snapshot, one status column, one output row per entity. Not a
general SCD verifier: history built on anything but a dbt snapshot, a model holding
one row per period, and any policy not listed here are out of scope, and no policy
is inferred. Nothing here repairs a snapshot or a model. A source timestamp that
merely equals a creation timestamp is not evidence either way, so it is not flagged;
only a failure observed at a status change is. `semantic ossie|slayer|cube` refuse
it, and a derived semantic definition lists it under `not_carried`.

The statements are aggregate-only, priced with `(declared facts)`, and go through
the same handshake and session ceiling. They return counts, never a row or a value.

## A source table that is an append-only raw log

Many raw tables are logs: every version of every record is a row, and nothing is
updated. Reading one takes facts the table does not state, so state them on the
source table, under `config.meta.dex.raw_log`, as an ordinary `schema_yml` edit:

```yaml
sources:
  - name: shop_raw
    tables:
      - name: orders
        config:
          meta:
            dex:
              raw_log:
                key: _dex_key
                payload: _dex_payload
                operation: _dex_op
                order:
                  - {payload_path: updated_at, type: timestamp}
                  - _dex_observed_at
                  - _dex_seq
                observed_at: _dex_observed_at
                load: _dex_run_id
                loads:
                  relation: source('shop_raw_ledger', 'runs')
                  id: run_id
                  match: {stream: shop.orders}
                  started_at: started_at
                  complete: {event: committed, complete: true}
                  full: {refresh: full}
                  window: slice
                deletes: absent_from_full
                freshness: {max_lag: 26h}
```

Every column name is an argument, so any loader's log can be declared. Only `key`,
`order` and `deletes` are always required.

| Field | States |
|---|---|
| `key` | the column that identifies a record, or a list of them |
| `order` | which version of a record is newest, the strongest first, each greatest first: a column, or `{payload_path, type}` with `type` one of `timestamp`, `date`, `integer`, `number`, `string` |
| `deletes` | what a reader may conclude from absence: see below |
| `payload` | the column holding the record as JSON text |
| `operation` | the column marking what a row did. A name alone means the value `delete` marks a deletion; `{column: op, delete: [D, removed]}` names other markers |
| `observed_at` | the timestamp column saying when the loader saw the row. `order` cannot say it, since its first column may be the source's own version time. With it, the staging model of a log whose keys are never dropped is incremental |
| `load` | the column holding the id of the load that wrote the row; required with `loads` |
| `loads` | the relation with one row per load, or per event of one |
| `freshness.max_lag` | how old the latest complete load may be |

| `deletes` | A key is gone when | Needs |
|---|---|---|
| `none` | never, as in an event log | |
| `tombstone` | its newest row is a delete | `operation` |
| `absent_from_full` | it was not seen since the latest complete full load started | `loads.full` |
| `absent_from_slice` | its row is not in the latest complete load of its window | `loads.window` |

In `loads`, `relation` is `source('<source>', '<table>')` or `ref('<model>')`, `id`
holds the value `load` holds, and `started_at` is a date or timestamp. The rest are
conditions, a column to the value or values it must hold, all of them together:

- `match` picks out this log's loads. Where several logs share the relation, each one
  has to state it. Write `match: {}` where every load writes this log.
- `complete` says a load read all it set out to. A column name alone means that column
  is true.
- `full` says a load read everything; `full: true` where every load does.

### What a plan refuses

`transform plan` refuses a declaration it cannot read, naming the file, the table and
the path of the key, with `data.reason_code`: `unknown_key`, `invalid_value`,
`misplaced` (stated on a source, a column or a model), `loads_required`,
`loads_required_for_freshness`, `load_required`, `full_required`, `window_required`,
`operation_required`, `payload_required` or `loads_not_separated`. One already on disk
stops nothing: `explore` reports it `unreadable` and `maintain verify` leaves it
`unchecked`, each with the same code.

### A log nothing declares yet

`explore inventory`, `profile` and `map` recognize one layout by its seven column names
(the ones above, with `_dex_stream`) and read each log's contract from the ledger beside
it. `transform plan "<intent>" --scaffold <table>` then writes the declaration for you,
with the ledger's `runs` as a source, and the staging model that follows from it, in one
plan. `data.staging_recipes[].declaration_written` names the file.

- **Read the declaration in the diff.** It says what the ledger says. No `freshness` is
  written, since the ledger states no limit: add `max_lag` where the log has one.
- **A source the project already lists is extended where it stands**, comments and all.
  A shape that cannot be extended in place (flow style, anchors) is refused with the
  block to paste.
- **The scaffold reads the `.dex/` cache.** Where the ledger was not read, it is refused
  and names the `explore profile` to run.
- **With no contract to be found**, the table is scaffolded as any other and a warning
  says the model keeps every version. Declare the log by hand, then scaffold again.

Once written, the declaration is what every command reads, and the ledger's word no
longer counts: change the declaration when the log's contract changes.

### What reads it

- `explore profile` and `explore map` with `--use-project` add a `raw_log` block with
  the declaration and `latest_complete_load`: `found` with `age_seconds`, `none`, or
  `unchecked` with a `reason_code`. A record key that repeats is no longer reported as
  a broken key, and a missing key is not reported at all.
- `maintain verify` holds it to the warehouse: see
  [the raw log checks](../../maintain/references/axes.md#maintain-verify-selector-is-the-project-right-now).
- `maintain semantic` reports a changed field as `declaration_changed` with
  `data.layer: source`, and `maintain grain` holds no measured key of the log to
  uniqueness.

No report carries a literal from `match`, `complete`, `full` or `operation`: they are
values of the data, so only their columns are named. The staging model does carry
them, as the SQL that reads the log.

### The staging model it calls for

`transform plan "<intent>" --scaffold <table>` reads the declaration, one written in
the same payload included, and writes the staging model its delete rule calls for.
The key and the order come from the declaration; Dex infers neither.

| `deletes` | Recipe | Rows | Built as |
|---|---|---|---|
| `none`, `tombstone` | `newest_version` | the newest version of each key. A deleted key stays, with `is_deleted` true | incremental with `observed_at`, else a table |
| `absent_from_full`, `full: true` | `latest_load` | the latest complete load, one row per key | a table |
| `absent_from_full`, `full` a condition | `still_present` | the newest version of each key seen since the latest complete full load started; every key until there is one | a table |
| `absent_from_slice` | `latest_slices` | the latest complete load of each window, one row per window and key | incremental, with a post-hook |

What to know before editing one:

- **Filter on the deleted flag** to count records that exist, where
  `data.staging_recipes[].deleted_flag` names one: `is_deleted`, or `is_deleted_2`
  where the log has a column of that name. The key stays because an older version that
  lands late would otherwise bring it back.
- **`lookback_days`** (3) is how far behind its newest row an incremental
  `newest_version` reads again. It has to be longer than a row can take to land after
  it was observed. A row later than that is read by a `--full-refresh` only.
- **A delete often has no payload**, so no version of its own where `order` starts with
  a `payload_path`. It takes the newest version seen before it. The model keeps that
  value as `version_<path>`, and the next run reads it back: leave it in.
- **Keep the log's columns** in an incremental model, for the same reason. To add or
  drop one, change the macro's `columns` list and the final select together, then
  build once with `--full-refresh`. `maintain reconcile` says so and writes no edit.
- **Keep the post-hook** of `latest_slices`. The merge alone never removes a row that a
  later read of its window no longer has. DuckDB, Postgres and Redshift run the two in
  one transaction. On the others a query between them sees both versions. A load that
  completes while the model builds is taken by the next run, and until then its window
  keeps the rows it had.
- **A load reads one window.** Where one load id carries two, every row of the load
  counts in both.

The payload is parsed beside its text as `<payload>_json` (`<payload>_json_2` where the
log has that column: read the name in the model), and the `dex_payload_parsed`
test fails where a row's payload did not parse. Mapping its paths to typed columns is
yours to finish: where the payload's shape is pinned (below), each path holding one
type is written as a column and the rest are listed in a comment. Otherwise the model
shows one example of `dex_payload_value`.

The plan also declares the model: its grain, and the records it holds as a `contract`
assumption from the delete rule. A declaration of yours for the model replaces that. An
incremental model comes with a unit test of its next run.

`data.staging_recipes` holds one entry per log: `table`, `model`, `recipe`,
`materialized`, `unique_key`, `macros`, `payload_columns`, `payload_paths_unmapped`,
`payload_shape` (`baseline` or `not_pinned`) and `incremental_unit_test` (`written`,
`owed` where a column's type has no example Dex can write, or `not_applicable`).

A declaration the recipes cannot serve is refused and nothing is planned, with
`data.reason_code`: `declaration_unreadable`, `declared_column_missing`,
`payload_path_unsupported` (it has to name one value, by keys that hold no double quote
or backslash), `column_name_reserved` (a column is named as the macros name theirs, such
as `dex_version`), `source_relation_unresolved` (its schema is known once dbt has parsed
the project), `loads_relation_undeclared` or `loads_not_separated`.

Where the project already has a YAML entry for the model, the scaffold writes no second
one: the payload's test comes as `tests/<model>_payload_parsed.sql`, and the unit test in
a file of its own.

**Per connector.** The recipes return the same rows on every connector.

| Connector | Replaces rows with | A parsed payload is | Needs |
|---|---|---|---|
| DuckDB, MotherDuck | `delete+insert` | JSON | |
| BigQuery | `merge` | JSON | |
| Snowflake | `merge` | VARIANT | |
| Databricks | `merge` | VARIANT | a runtime or SQL warehouse with VARIANT |
| Redshift | `delete+insert` | the checked text | an empty string at a path reads as NULL |
| Postgres | `delete+insert` | jsonb | version 16 |
| ClickHouse | `delete_insert` | the checked text | |
| Trino | `merge` | the checked text | for an incremental recipe, a catalog that can merge and delete, such as Iceberg. Elsewhere build it as a table and drop the post-hook |

`latest_load`, `still_present` and `latest_slices` read the whole log on each run on a
warehouse that bills bytes. An incremental `newest_version` reads the partitions of its
window where the log is partitioned on `observed_at`.

## A JSON column whose shape is watched

A column that holds JSON documents can be declared so on the column itself, of a source
table or of a model, as an ordinary `schema_yml` edit:

```yaml
sources:
  - name: shop_raw
    tables:
      - name: events
        columns:
          - name: payload
            config:
              meta:
                dex:
                  payload: true
```

`maintain snapshot` then pins the shape of its documents (paths, types and counts, never
a value) and `maintain shape` reports what moved:
[shape drift](../../maintain/references/axes.md#maintain-shape-objects-shape-drift-of-a-json-column).

- Instead of `true`, a mapping sets the limits it is read with: `depth` (6), `max_paths`
  (500) and `map_keys` (100), as `explore shape` takes them. Lower `map_keys` where an
  object is keyed by names a person typed, so its keys are counted and not listed. The
  baseline is a committed file, and listed keys are in it.
- A source declared a raw log already names its payload, which is watched with no second
  statement. State `payload` on the column as well only to set limits.
- It authorizes no spend. On a billed connector every read still asks.
- A plan refuses a key or a limit it does not take, and one stated on a source, a table,
  a model, a seed or a snapshot (`invalid_declaration`).

## Read back by `explore --use-project`

`explore profile` and `explore map` with `--use-project` return each declared
model's declaration as `declaration` on the relation it builds: grain (with
`grain_status` comparing it with the measured keys), population (a declared
`parent` as `model`, `columns` and `parent_columns`), history (under
`--values-free` or on PII-flagged status columns, `status.target` is withheld
and named in `withheld_fields`), and each column's role, unit, additivity and
`references`. A `references` is also a declared join,
`declared_by: declaration <model>.<column>`. It is read from the YAML on every
run and never cached, so a later session reads the rule the project records
rather than one remembered from the conversation that wrote it.

A native layer is read back the same way, so `semantic ossie|slayer|cube plan`
with `declarations` reaches `explore --use-project` with no dbt project present.
The grain comes from the layer's own `primary_key`, and the rest from the `dex`
metadata below. A definition with a primary key and no metadata still reports
`declaration`, with its grain. A document annotated by an earlier release stored
no `role` or `references`, so it reports neither until it is annotated again.
Where a dbt model and a layer declare one relation, the dbt declaration is
reported whole, since the layer's was derived from it, and `notes` says so.

## Derived semantic model: `data.semantic_proposal`

When `transform plan`, `transform declare` or `semantic define|update|plan` creates,
edits or declares a model under `transform.marts_paths` (`.dex/config.yml`, default
`[models/marts]`, relative to the dbt project, subfolders included) and the model's
post-change YAML carries a declaration, the engine derives the semantic definition
the declaration already states, **in whichever semantic layer the repository
reads** (`semantic.vendor`). Every vendor sits behind one hook
(`SemanticDerivationSource`), so the envelope has one shape with a `vendor` field:

| `semantic.vendor` | What a declared mart gets |
| --- | --- |
| `dbt` (default) | a MetricFlow semantic model, spliced into the dbt plan |
| `slayer` | a SLayer model file, stored as a plan of its own beside the dbt plan |
| `cube` | a Cube model file, stored as a plan of its own beside the dbt plan |
| `ossie` | an Ossie dataset, appended to the configured document holding its parents and stored as a plan of its own beside the dbt plan |

Three rules hold for every vendor. Metrics are never derived: a measure is what a
column holds, a metric is a business definition, and it stays the author's. Nothing
is guessed or renamed: an aggregation with no equivalent, a composite grain a layer
cannot key on, a name already declared are each named. And **a population is
metadata, never a filter**: the derived definition sits on the mart, whose SQL
already enforces the population, so a filter would apply the rule twice and diverge
silently the day the two disagree. It is carried structured under the vendor's
metadata key `dex`, and as one sentence at the end of the description
(`Population: <rule>; status is one of 'paid' or 'shipped'.`), where an agent
reading the catalog meets it.

Per model, `carried` lists every declared field that reached the definition
(`grain`, `population`, `columns.amount.unit`) and `not_carried` names every one
that did not, with why. A declared field never disappears without a word.

### MetricFlow (`semantic.vendor: dbt`)

| Declaration | Semantic model |
| --- | --- |
| a single-column `grain` | the primary entity (`order_id` becomes entity `order`) |
| a composite `grain`, or none | no primary entity, and none guessed: MetricFlow needs one for any dimension or measure, so the derivation is `failed` with the limitation named. Add `primary_entity:` and pass it to `semantic plan` yourself |
| a column named for a time granularity (`year`, `month`, `day` and the rest, in any case) | nothing: MetricFlow reserves those names, so the derivation is `failed`, naming the column and the fix: rename the output column, or name the element `<model>_<column>` with `expr: <column>` (pointing `defaults.agg_time_dimension` and any `non_additive_dimension` at it when it is the default time dimension) and pass it to `semantic plan --definitions-file` |
| `foreign_key` | a foreign entity. With `references`, it takes the entity name the referenced model's semantic model already gives that column, so the join resolves; otherwise the column's name less `_id`, with a note |
| `dimension` | a categorical dimension |
| `time` | a time dimension: `day` for a date, `day` for a timestamp (noted, since finer is the author's choice), the truncated grain where the SQL truncates (`date_trunc('month', ...)`), `day` with a note where the type cannot be read. A column whose type is known not to be temporal is left out. The first time column is `defaults.agg_time_dimension`, and a note names the others |
| `measure` with `aggregation` | a measure: `sum`, `count`, `count_distinct`, `min`, `max`, `average` (`avg`, `mean`), `median`, `sum_boolean`. Anything else (`percentile` needs parameters a declaration does not carry), a missing aggregation, or `non_additive` with a summing aggregation is left out and named. A model with no time column carries no measure, since MetricFlow aggregates over one |
| `semi_additive` | `non_additive_dimension: {name: <default time dimension>, window_choice: max}`: each period reports its last value, which suits a balance or a season-to-date total. MetricFlow's own default is `min`; the note asks you to confirm |
| `non_additive` | `config.meta.dex.additivity: non_additive` on the measure, since MetricFlow reads any measure as one it may add up |
| `description` | carried onto the semantic model, dimensions and measures (MetricFlow's schema has no entity description, and `not_carried` says so) |
| `population`, `assumptions` | the semantic model's `config.meta.dex`, and the population sentence in its description |
| `unit`, `null_rule` | the entity's, dimension's or measure's `config.meta.dex` |

What happens to the derivation depends on the project:

- **With a dbt semantic layer** (a semantic model is declared and a time spine
  is present), a derivation that passes every check is added to the same plan,
  spliced into the project's one semantic-model file (or
  `<mart folder>/<model>_semantic.yml` where there is none, or several) with
  every other byte untouched. `mode` is `included`, and a warning names the file.
- **Without one**, nothing is added. `mode` is `proposed`, `time_spine` says
  whether a spine exists, and `definitions` holds each derivation ready to pass:
  save the whole `data.semantic_proposal` object as a file and run
  `semantic plan --definitions-file <file>`. Adopting MetricFlow and a time spine
  is the project owner's decision, so the engine never bootstraps either.

Before a derivation is offered or included it passes MetricFlow's schemas, the
metric-input check, and dbt's parse of a throwaway copy of the project. In a
project with no time spine, that copy alone gets a temporary spine so dbt can
parse it at all; the project never sees it. The parse runs for a derivation even
under `semantic plan --no-parse`, which still applies to the rest of the plan,
because a semantic YAML dbt cannot parse breaks every dbt command in the project.

```json
"semantic_proposal": {
  "vendor": "dbt",
  "mode": "proposed",
  "time_spine": "missing",
  "definitions": [{"kind": "semantic_model", "path": "models/marts/fct_orders_semantic.yml", "content": "name: fct_orders\n..."}],
  "models": {
    "fct_orders": {
      "status": "proposed",
      "semantic_model": "fct_orders",
      "path": "models/marts/fct_orders_semantic.yml",
      "content": "name: fct_orders\n...",
      "validation": {"schema": {"result": "passed"}, "references": {"result": "passed"}, "parse": {"result": "passed", "detail": "parsed with a throwaway time spine in the copy only; the project has none"}},
      "notes": ["..."],
      "limitations": [],
      "carried": ["description", "grain", "population", "columns.order_total.unit"],
      "not_carried": {}
    }
  },
  "next": "save this object as a file and pass it to `semantic plan --definitions-file <file>` ...",
  "notes": ["the project has no dbt semantic layer and no MetricFlow time spine ..."]
}
```

### SLayer (`semantic.vendor: slayer`)

One model file per mart, `models/<data_source>/<mart>.yaml` under
`semantic.slayer.base_dir`:

| Declaration | SLayer model |
| --- | --- |
| `grain` | `primary_key: true` on each grain column, a composite grain included |
| any role | a column, typed from the SQL's casts or the cache's profile (`INT`, `DOUBLE`, `BOOLEAN`, `DATE`, `TIMESTAMP`, `TEXT`); a summed measure of unknown type is `DOUBLE`, with a note. A list type (`VARCHAR[]`, `text[]`, `ARRAY<STRING>`, Snowflake `ARRAY`) is `type: ARRAY` with the `element_type` its element names, `UNKNOWN` for a list of lists or structs or a semi-structured `ARRAY` |
| the first `time` column | `default_time_dimension` (only where its type is known to be a date or a timestamp) |
| `foreign_key` with `references` | a `many_to_one` join to the SLayer model already sitting on the parent's table; where none does, no join and a note |
| `measure` with `aggregation` | a saved measure named `<column>_<agg>`, formula `<column>:<agg>`: `sum`, `avg` (`average`, `mean`), `min`, `max`, `count`, `count_distinct`, `median`. SLayer keeps columns and measures in one namespace, so a name a column already holds fails the derivation rather than being renamed |
| `semi_additive` | no saved measure, named in `limitations`: SLayer's `last` reports one row's value on the last period, not the total across entities on it, so `<column>:last` is the author's call |
| `description` | the model's and each column's `description` |
| `population`, `assumptions` | the model's `meta.dex`, and the population sentence in its description |
| `unit`, `null_rule`, `additivity`, `role`, `references` | the column's `meta.dex`, beside any native construct a role or a reference also renders |

`data_source` is the one the configured models share; models over more than one
are not guessed between (`failed`). `sql_table` is, in order: the `database.schema`
that the SLayer models on this dbt project's other models already read (so a mart
lands where its siblings do); else the relation the compiled manifest names, with a
note, since that is whatever target last compiled the project (often dev); else the
bare table name, as a limitation, since dex's catalog then claims no relation. A
model already on the mart's table is `skipped`; one holding its name on another
table is `failed`.

Whether it is included depends on the write surface:

- **The path is already listed under `semantic.slayer.models`**: the model is
  validated by exactly the checks `semantic slayer define` runs, read back through
  the SLayer catalog, and stored as **a plan of its own** on the SLayer layer,
  beside the dbt plan, because a plan holds one edit target. `mode` is `included`,
  `plan_id` names that plan, and the hint names both:
  `transform apply <dbt plan>` and `transform apply <plan_id>`. A bare
  `transform apply` takes only the latest, which is the SLayer one.
- **It is not**: `mode` is `proposed`, after the same checks. Listing a file is a
  configuration change with its own confirmation, so `next` names it:
  `dex config set semantic.slayer.models '[..., models/wh/fct_orders.yaml]'`, then
  pass `data.semantic_proposal.definitions` (an edits payload) to
  `semantic slayer define --edits-file`, or re-run the plan to include it.

### Cube (`semantic.vendor: cube`)

One file per mart, `<dir>/<mart>.yml`, where `<dir>` is the one directory the
configured YAML files share (`model/cubes` where they share none):

| Declaration | Cube |
| --- | --- |
| `grain` | `primary_key: true` on each grain dimension, a composite grain included |
| any role but `measure` | a dimension, `sql: "{CUBE}.<column>"`, typed `time`, `number`, `boolean` or `string` from the SQL's casts or the cache's profile; a `time` role is always `time` (with a note where the type could not be read) |
| `measure` with `aggregation` | a measure named after the column, `sql: "{CUBE}.<column>"`: `sum`, `avg` (`average`, `mean`), `min`, `max`, `count`, `count_distinct`. The column is not also a dimension, as MetricFlow does not make it one |
| `median`, `semi_additive` | no measure, named in `limitations` and `not_carried`: Cube has no median type, and no measure that sums across entities but not across time |
| `foreign_key` with `references` | a `many_to_one` join, `{CUBE}.<column> = {<parent>}.<parent column>`, to the cube already on the parent's table; none, or a second key to the same cube, means no join and a note |
| `description` | the cube's and each member's `description` |
| `population`, `assumptions` | the cube's `meta.dex`, and the population sentence in its description; never a measure filter or a segment |
| `unit`, `null_rule`, `additivity`, `role`, `references` | the member's `meta.dex`, beside any native construct a role or a reference also renders |

`sql_table` follows the SLayer order (the siblings' `database.schema`, else the
manifest relation, else the bare name as a limitation), and `data_source` is
written only where `semantic.cube.data_source` is not `default`. A cube already on
the mart's table is `skipped`; a cube or view holding its name is `failed`.
Included and proposed work as for SLayer, against `semantic.cube.files`: listed
paths are stored as a plan of their own (`plan_id`; apply both), others are
proposed with the `dex config set semantic.cube.files '[...]'` that adds them.

### Databricks Metric Views (`semantic.vendor: databricks`)

One file per mart, `<dir>/<mart>.yaml` (the one directory and suffix the
configured files share, `metric_views/` and `.yaml` where they share none). A
Metric View has **no metadata key**: Databricks refuses any key its
specification does not list, so a fact with no native construct is named in
`not_carried` rather than written.

| Declaration | Metric View |
| --- | --- |
| the mart's relation | `source` (the siblings' `catalog.schema`, else the manifest relation, else the bare name as a limitation) |
| any role but `measure` | a field, `expr: <column>`; a date or timestamp column (from the SQL, the cache or a `time` role) gets `format: {type: date, date_format: year_month_day}` or `{type: date_time, date_format: year_month_day, time_format: locale_hour_minute_second}` (Databricks refuses either without its formats), the only way a Metric View marks a field temporal |
| `measure` with `aggregation` | a measure `<column>_<agg>`: `SUM`, `AVG` (`average`, `mean`), `MIN`, `MAX`, `MEDIAN`, `COUNT`, `COUNT(DISTINCT ...)`. Fields and measures share one namespace, so the suffix keeps the measure from shadowing its column |
| `semi_additive` | no measure, named in `limitations`: a window measure (`semiadditive: last`) needs an ordering field and a range, which is the author's call |
| `unit` | `currency:<code>` as `format: {type: currency, currency_code: <code>}`, `fraction` as `format: {type: percentage}` (Databricks displays it multiplied by 100); `percent` and any unit on a count are not carried |
| `foreign_key` with `references` | a `many_to_one` join named after the parent, `on: source.<column> = <parent>.<parent column>`, on the parent's relation; `rely: {at_most_one_match: true}` only where the parent's own declaration states that column as its whole grain |
| `description`, `population` | the view's `comment`, the population as its last sentence; never a `filter`. The catalog withholds that sentence, as every native catalog does |
| a column's `description` | the member's `comment` |
| `grain`, `null_rule`, `additivity`, `assumptions` | not carried: a view declares no key on its own source, and there is no metadata key |

A view already on the mart's table is `skipped`; a file whose stem is the mart's
name on another source is `failed`. Included and proposed work as for SLayer,
against `semantic.databricks.files`. A join's `source` is the source of the view
already on the parent's table where one is configured. A derived join is declared
for exploration and `maintain grain`; a Metric View exposes only its fields, so
add a field that reads it (`<parent>.<column>`) to query through it.

### Snowflake Semantic Views (`semantic.vendor: snowflake`)

One logical table per mart, named after it. A Semantic View has **no free-form
metadata key**, so a fact with no native construct is named in `not_carried`,
never written into `custom_instructions` (Cortex Analyst's prompt).

| Declaration | Semantic View |
| --- | --- |
| the mart's relation | `base_table: {database, schema, table}` (the siblings' `database.schema`, else the manifest relation). A bare name is refused by the reader, so a mart neither names is `failed`: build or compile the project first |
| `grain` | `primary_key: {columns: [...]}`, a composite grain included |
| `time` role | a `time_dimension`, `expr: <column>` |
| any other role but `measure` | a `dimension`, `expr: <column>` |
| `measure` | a `fact` of the same name, the row-level value |
| `measure` with `aggregation` | also a table metric `<column>_<agg>` over the fact (`SUM(<mart>.<column>)`): `SUM`, `AVG` (`average`, `mean`), `MIN`, `MAX`, `MEDIAN`, `COUNT`, `COUNT(DISTINCT ...)`. Members share one namespace per table, so the suffix keeps it from shadowing the fact |
| `semi_additive` | the metric's `non_additive_dimensions` on the table's first time dimension, `sort_direction: ascending` with `null_order: first`, so it reads the rows of the latest date only and is never summed across time (Snowflake reads the last value in the stated order: descending would read the earliest date, and NULLs last an undated row); with no time dimension, no metric and a reason |
| `foreign_key` with `references` | a relationship `<mart>_to_<parent>` to the parent's logical table in the same view, only where that table declares the column as its `primary_key` or a `unique_keys` entry (Snowflake relates a table only to a key) |
| `description`, `population` | the table's `description`, the population as its last sentence; never a filter. The catalog withholds that sentence |
| a column's `description` | the member's (and its metric's) `description` |
| `unit`, `null_rule`, `assumptions`, any other `additivity` | not carried |

Relationships join the tables of one view, so where it goes follows the foreign
keys: the configured file holding the tables they reference, or, with no foreign
key and one configured file, that one. It is spliced in, so every other byte
stays, and stored as a plan of its own (`plan_id`; apply both). Where the parents
span files or none holds them, it is a view of its own, `<dir>/<mart>.yaml` (the
directory and suffix the configured files share, `semantic_views/` and `.yaml`
where they share none), included where that path is configured and `proposed`
otherwise. A table already on the mart's relation is `skipped`; a table or view
of the mart's name is `failed`. Declarations carry no label, so no `synonyms` are
derived.

### Ossie (`semantic.vendor: ossie`)

One dataset per mart, appended as a new list item to a configured document:

| Declaration | Ossie dataset |
| --- | --- |
| each declared column | a field of the same name, `expression: {sql: <column>}` |
| a column's type, where the SQL or the cache knows it | the field's `datatype` (`Integer`, `Decimal`, `Float`, `Boolean`, `Date`, `DateTime`, `DateTimeTz`, `Time`, `String`) |
| `time` role | `dimension: {is_time: true}` |
| `grain` | `primary_key`, every grain field, a composite grain included |
| `foreign_key` with `references` | a relationship `<mart>_to_<parent>` to the dataset in the same document whose field exposes the referenced column; none means no relationship and a note |
| `measure` with `aggregation` | a dataset-scoped metric `<column>_<agg>`: `SUM`, `AVG` (`average`, `mean`), `MIN`, `MAX`, `COUNT`, `COUNT(DISTINCT ...)`. A measure is also a field, since a dataset metric aggregates its dataset's fields |
| `median`, `semi_additive` | no metric, named in `limitations` and `not_carried` |
| `description` | the dataset's and each field's `description` |
| `population`, `assumptions` | the dataset's `ai_context`: the population sentence as `instructions`, and the declaration under a structured `dex` key; the sentence also closes the description. Never a filter, and never `custom_extensions`, whose opaque string a diff cannot review |
| `unit`, `null_rule`, `additivity`, `role`, `references` | the field's `ai_context.dex`, beside any native construct a role or a reference also renders |

A relationship joins datasets of one model, and a model is one document, so where
it goes follows the foreign keys: the configured document holding the datasets
they reference, or, with no foreign key and one configured document, that one. It
is spliced in, so every other byte of the document stays, and stored as a plan of
its own on the Ossie layer (`plan_id`; apply both). Where the parents span
documents or none holds them, it is `proposed` as a document of its own,
`<dir>/<mart>.ossie.yaml`, with the `dex config set semantic.ossie.files '[...]'`
that adopts it. `source` follows the SLayer order (the siblings' `database.schema`,
else the manifest relation, else the bare name as a limitation). A dataset already
on the mart's table is `skipped`; one holding its name in the target document is
`failed`.

### Declarations on `semantic slayer`, `semantic cube`, `semantic ossie`, `semantic databricks` and `semantic snowflake`

`semantic slayer define|update|plan` take the same `declarations` key beside
`edits`. There a declaration **annotates** a SLayer model the payload's edits or
the layer already define (`model` is the SLayer model's name): the declared grain
becomes `primary_key`, descriptions and the population sentence are written, a
`references` adds a `many_to_one` join where none to that model exists, a declared
aggregation adds its `<column>_<agg>` saved measure, and `population`,
`assumptions`, `unit`, `null_rule` and `additivity` land in `meta.dex`. The
declaration wins field by field and nothing else moves; a declaration naming no
defined model is refused. `edits` may be omitted. The result is validated by the
layer's own checks before the plan is stored. `semantic cube` does the same for a
cube (`model` is the cube's name; a view is refused, since it has no table of its
own): grain to `primary_key` on its dimensions, a declared aggregation adds a
measure named after the column, a `references` adds a `many_to_one` join, and
only that cube's entry in its file is rewritten, so every other cube, view and
comment keeps its bytes. `semantic ossie` does the same for a dataset (`model` is
the dataset's name): the grain becomes `primary_key` on the **fields** exposing the
grain columns (a grain column no field exposes is refused by name, since a key
names fields; author the field first), a declared aggregation adds a dataset
metric `<field>_<agg>`, a `references` adds a relationship to the parent dataset's
field in the same document, and the rest lands in `ai_context` as above. Only that
dataset's list item is rewritten, and a relationship is appended, so every other
byte of the document is kept.
`semantic databricks` does the same for a view (`model` is the file's stem): the
description and population sentence become the root `comment`, a column's
description and unit become its member's `comment` and `format`, a declared
aggregation with no member adds a measure `<column>_<agg>`, and a `references`
naming another configured view adds a join on that view's `source` (with no
`rely`, since the native route reads no parent declaration). Only those parts are
spliced, read and written as YAML 1.2, so every other byte, comment and `on:` key
is kept; the grain, NULL rule, additivity and assumptions are named in
`not_carried`.
`semantic snowflake` does the same for a logical table (`model` is `view.table`,
or a table name unique across the layer; one two views share is refused naming
both): the description and population sentence become the table's
`description`, a column's description its member's `description`, a declared
aggregation with no metric adds a metric `<column>_<agg>` (over the member where
one exists, else the base column; with `non_additive_dimensions` for a
`semi_additive` one), and a `references` naming another logical table of the same
view, keyed on that column, adds a relationship. Only those lines are rewritten,
inside the table too, so every other byte and comment is kept. A grain other than
the table's own `primary_key` is not rewritten, an aggregation an authored metric
contradicts is named rather than rewritten, and units, NULL rules, assumptions and
other additivity are named in `not_carried`.

Per model, `status` is one of:

| `status` | Meaning |
| --- | --- |
| `included` | in this plan, or for a native layer in the plan named by `plan_id` |
| `proposed` | passed every check; in `definitions` |
| `failed` | a check failed, the grain is composite (MetricFlow), a name is already declared (renaming is yours, never the engine's), or the data source is ambiguous (SLayer); `reason` or `validation` says which. `content` is kept for you to fix, never offered |
| `unvalidated` | a check could not run (dbt absent, or the plan's own edits do not parse), so it is neither offered nor included |
| `skipped` | an authored definition already sits on the mart (never overwritten), or the declaration names nothing a definition carries |

The key is absent when the plan touches no declared mart. Under a vendor whose
layer does not implement the hook nothing is derived and a warning says so.

## `data.decisions`

The plan, apply and build envelopes carry `data.decisions`: every assumption
declared on the models the command touched, as `{model, decision, chosen,
evidence}`, plus `column` and `detail` where the assumption states them. It is read back from the project's YAML, so the three commands report
the same list. An empty list means the touched models declare no assumption.

Each Elementary monitor Dex wrote from a declaration is an entry too, read from
the test's own `config.meta.dex.monitor`: `decision` (`Monitor
elementary.freshness_anomalies`), `chosen` (`timestamp_column: ordered_at`),
`evidence: contract`, a `detail`, the `monitor` and the declaration `field` it
came from. It carries no `column`, because it records where a monitor came
from, not an assumption, so it settles no population change in
`data.change_scope`. A monitor written by hand is no entry.

### A limit on a metric

A metric can declare the limit its value is held to. This is a fact Dex adds to
the metric, not one the semantic layer defines, and `maintain verify` checks it.
It is not part of a model's declaration: write it on the metric itself.

```yaml
limit:
  max: 0.05                 # min, max or both; min_inclusive, max_inclusive
  period: {grain: month}    # the last complete month
  group_by: [order__region] # optional: every group is held to the limit
```

- `period` is required. `{grain: day, last: 30}` is one value over the last 30
  complete days, and `all` is all time. `grain` is `day`, `week` (from Monday),
  `month`, `quarter` or `year`. The period in progress is never judged.
- `min` and `max` are numbers, inclusive unless `min_inclusive` or
  `max_inclusive` is false, as on a column's `range`.
- `time` names the time dimension the period is cut on, where the layer has no
  default one.
- A cumulative, rolling or offset metric has one value per period. On dbt it takes
  a single period (`last` left out); the other layers report it as unchecked.
  Over a period coarser than its finest grain, a cumulative dbt metric gives the
  value its `period_agg` picks: `first`, the default, `last` or `average`.

| `semantic.vendor` | Where `limit` goes | `time` |
| --- | --- | --- |
| `dbt` | the metric's `config.meta.dex` | `metric_time` unless named |
| `slayer` | the measure's `meta.dex` | the model's `default_time_dimension` unless named |
| `cube` | the measure's `meta.dex` | the cube's only time dimension, else required |
| `ossie` | the metric's `ai_context.dex` | never checked: Ossie has no query runtime |
| `databricks`, `snowflake` | a companion file beside the view | required |

Databricks and Snowflake refuse a key their format does not list, so the limit sits
in a **companion file** beside the view: `views/orders.yaml` takes
`views/orders.dex.yaml`. Name each metric as `explore semantic list` does. Dex
finds the file by its name, so it is never listed under `semantic.<vendor>.files`,
and deploying the view does not involve it.

```yaml
version: 1
metrics:
  orders.late_share:
    limit: {max: 0.05, period: {grain: month}, time: orders.filed_at}
```

Write either with the layer's own command: `semantic define|update|plan` for dbt,
`semantic <vendor> update|plan` for the rest, a companion being one more edit in
the payload. A malformed limit, or a companion entry naming no metric of its view,
refuses the plan. Renaming or removing a metric takes its companion entry in the
same plan. `explore semantic list` shows each limit under `annotations`, and a
changed limit is `definition_changed` on `maintain semantic`.

### Declaring numeric and date ranges

State one or both bounds under a column's `range`. For example, this rule
accepts zero and excludes 100.

```json
{"model":"scores","columns":{"score":{"range":{"min":0,"max":100,"max_inclusive":false}},"day":{"range":{"min":"2024-02-29"}}}}
```

Each endpoint is inclusive unless its `min_inclusive` or `max_inclusive`
flag is false. Use finite numbers on numeric columns and quoted YYYY-MM-DD
calendar dates on DATE columns. Project timestamps to the intended date first.
NULLs never violate a range. Use `null_rule: never` separately. A fraction
retains its own 0 through 1 check and explicit bounds must stay inside it.

Planning rejects reversed, empty, mixed or incompatible bounds. Unknown
output types warn and are checked at runtime. State the complete range when
changing it. The opt-in `dex_range` test runs at `dex_every_run` cadence.
For example, set `declarations.render_tests` to `[dex_range, dex_unit_range]`.
Verification also checks ranges when test rendering is off.
