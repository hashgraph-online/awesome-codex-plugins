# Transform commands: fields and flags

Lookup detail for the transform subcommands. What you must and must not do is in
`SKILL.md`; this file says what a field means and what a flag changes.

## `transform plan "<intent>" --edits-file <path|->`

Validates the edits and returns them as diffs with a plan id; nothing is applied.
`--scaffold <table>` (repeatable) generates a staging skeleton (`stg_<table>.sql`
plus per-model YAML with key tests and PII meta) from the `.dex/` cache, instead
of or on top of hand-authored edits. A table declared a raw log gets the model its
delete rule calls for instead, reported under `data.staging_recipes`: see
[the staging model it calls for](declarations.md#the-staging-model-it-calls-for). One
that `explore` only recognizes by its column names is
[declared in the same plan](declarations.md#a-log-nothing-declares-yet).

An edit whose content is identical to the file already on disk is left out
of the plan, its diffs, `data.paths`, the comparison offer and `transform
compare`'s seed and snapshot check, and one warning names them ("N edits match
the tree and were skipped: ..."), so resending a whole feature raises nothing for
the files it did not change. A model file the payload's `declarations` name is
kept, so resending a model's SQL beside its declaration still puts the model in
the plan. A declaration whose rendered YAML is already the file is skipped the
same way, and a payload whose every edit matches stores no plan and returns
`plan_id: null`, as `transform declare` does. So a re-plan whose every
edit matches returns `plan_id: null`, `plan_path: null` and no `declarations`
block.

Model SQL with Jinja `for`/`if` control flow is compiled by dbt in a throwaway
copy containing all edits, then checked as a single read-only SELECT. dbt and a
dev profile passing the usual build preflight are required; failed or missing
compilation stores no plan. The
authored Jinja remains the reviewable edit. Compile-time SELECTs from
`run_query`, statement blocks and `adapter.execute` pass through Dex's query
firewall, scoped read-only connector, PII screening, query limits and cost guard.
`get_relation()` and `is_incremental()` use Dex's scoped inventory, and
`adapter.get_columns_in_relation()` (what `dbt_utils.star`,
`get_filtered_columns_in_relation` and Fivetran's `fill_staging_columns` call) is
answered from that inventory's column metadata: names and types, no rows, free on
every connector. Each listing counts toward `query.max_statements` and is named in
`warnings`; a relation outside the inventory is answered with no columns and named.
A raw `DESCRIBE`, `SUMMARIZE`, `SHOW`, `PRAGMA` or `information_schema` read, the
dispatched `get_columns_in_relation` macro called directly included, still
refuses, naming `adapter.get_columns_in_relation`. Direct database handles and
other unsupported adapter introspection refuse. A truncated
macro result refuses rather than producing an incomplete model.

Packages: dbt parses or compiles nothing whose declared packages are not
installed, so a plan that needs dbt's parse (a `schema_yml`, `project_yml`,
snapshot, seed or semantic edit, a declaration, a delete) or a control-flow
compile is refused first, in Dex's words, naming each missing package and
`transform deps`. The check reads the tree as the plan leaves it: a
package the plan's own `packages_yml` edit declares is checked too, and one it
stops declaring is not. A plan never installs anything, so declaring a package
and using it is two plans: the `packages_yml` edit on its own (it needs no parse,
so it is stored), applied, then `transform deps`, then the plan that uses it.

`--no-parse` (`DexEngine.plan(..., no_parse=True)`) stores the plan
without starting dbt: no parse of the post-change project, none of a declared
mart's derived semantic model, no compile, and so no package check. It is for a
host that must not run repository-controlled code where it authors and parses
the plan in a sandbox of its own. What changes in the envelope:

- a warning, `dbt parse not run: ...`, wherever a parse would have run;
- `data.model_versions.<model>.manifest` is `unchecked` with `parse_skipped`;
- a dbt (MetricFlow) derivation is `unvalidated` (parse `not_run`) in
  `data.semantic_proposal` and stays out of the plan; `mode` is `proposed` and
  `definitions` carries it, ready for `semantic plan --definitions-file` where
  dbt may parse;
- with a native semantic layer (`semantic.vendor` other than `dbt`) the
  derivation runs no dbt, so `--no-parse` does not change it: its documents are
  stored as the usual companion plan through the vendor's authoring route;
- a model with Jinja `for`/`if` is refused, since only dbt's compile can check
  it; a model that only lists columns through a macro (`dbt_utils.star`) is
  checked from its SQL, with a warning naming it;
- a `toggle` contract is refused, since its check compiles every model.

Every structural gate still runs: admission, placement, deletions, the PII and
secret guards, hash pinning and the diffs. Row attribution and identifier
conversions are warehouse reads, not dbt, and follow `--attribute-rows` as usual.

Compilation that reads no warehouse data needs no spend confirmation. For
compile-time queries on billed connectors, the first discovered work is quoted
through the existing `--confirm --budget` handshake. Its estimate is partial:
subsequent queries share the command and daily ceilings. A stopped compilation
stores no plan and reports any completed spend; re-running may repeat queries.
See the cost-controls reference for the shared budget mechanism.

- `data.refactor_comparison_offer`: present when the plan rewrites a model that
  already exists, and placed ahead of the large fields. `per_model` lists each
  rewritten model with its own `transform compare` command and
  `static_attribution`: `unattributed` (a change Dex could not isolate, such as
  macro-generated SQL), `unmeasured` (named but not counted: on a billed
  connector without `--attribute-rows`, past a cap, or a count that failed),
  `none` (row attribution reported no change that moves rows, so a value change
  is invisible to it) or `attributed`.
  `recommended_before_apply` is true unless every model is `attributed`, and
  `why` says so in one line. `data.next` names the comparison ahead of
  `transform apply`. `baseline_ready` says whether the comparison can run now:
  `false` when an upstream model's latest build attempt, ordinary or
  `--cold-deps`, left it `error` or `skipped`. Each such input is under
  `per_model[].blocked_inputs` (`model`, `status`, `owner`: `project` or
  `package`, and `package`), and `why` and `data.next` lead with the repair: a
  plan of its own, applied and built (`--cold-deps` for a package's node),
  with this plan left unapplied until it is compared. Read free from the run
  results and manifest already on disk. `mixed_with_repair` names the
  blocked inputs this plan itself repairs (it edits them, or edits the project,
  packages, the profiles or a macro while one is blocked), with a warning: such a plan's
  comparison can only read the failed build, so the repair has to be split out. If the change should keep the model's results, run it
  before applying: once applied, the plan's baseline is gone. Nothing scans at
  plan time, and nothing refuses: a change meant to alter results needs no
  comparison. The released `models` and `command` fields are unchanged.
- `data.row_attribution`: on a model that already exists, every predicate, join,
  source, and grain change is named and measured on its own against the prior
  model, alongside the whole-model net. Column expressions, aliases, and ordering
  report nothing. On DuckDB the deltas are measured automatically; on a billed
  connector the changes are named for free and measuring needs `--attribute-rows`
  plus `--confirm --budget`. `attributed: false` carries the reason (macro SQL, a
  jinja conditional, a renamed CTE, a changed `UNION`, `INTERSECT` or `EXCEPT`
  whose branches are not compared, an unprofiled parent). Advisory: nothing here
  refuses a plan.
- `data.change_scope`: on each model that already exists, what the edit
  changes beside its request, read statically from both versions with no query.
  `population` is `changed` when an authored predicate, join, driving relation,
  `DISTINCT` or `GROUP BY` can move rows (row attribution's own reading), `kept`
  when nothing can, `unchecked` when the model could not be rendered (a macro, an
  `{% if %}`) or a set operation it shares with the prior version changed (a
  `WHERE` added to one `UNION` branch), since branches are not compared. `outputs` is `changed`, `kept`, or `unchecked` where the final
  select projects a star and nothing else changed. A star with a changed CTE
  column is `changed` and still carries a `reason` saying removals and
  additions could not be read, so read `reason` whatever the state. Both states
  describe this model's own SQL: `kept` is not proof a roster kept its rows, since
  a model the plan does not edit is not listed and one reading a filtered model
  loses those rows anyway. Each entry in
  `changes` has an `axis` (`population` or `output`), a `kind` and a `scope`:
  `column_removed`, `column_added`, `type_changed` (the outer cast target),
  `aggregate_changed` (`count(*)` to `count(col)`, a changed function or
  `DISTINCT`), `null_handling_changed` (a `coalesce`, `ifnull` or `nullif` added
  or removed) and `expression_changed`, compared by output name in the final
  select and in every CTE both versions share; table aliases and formatting
  are ignored. Casts, aggregates and NULL treatment are compared after
  following a column through the top-level CTEs it reads. An aggregate that
  moved into a CTE is an `expression_changed` when its rows are produced alike
  (same filters, grouping, row DISTINCT and joins, each column read as the
  table it comes from, the same tables, no outer join, LIMIT, sample, window
  or QUALIFY on the way); any other move, and a column that cannot be
  followed, is compared as written, except that an output whose text
  is unchanged but reads a differently named CTE is compared through it, so
  a calculation changed there is still reported. A population change, a removed
  column and a changed type, aggregate or NULL treatment get a `status`:
  `declared` where an assumption's
  `column` names the output column or a column the predicate reads (the
  assumption is copied, with a note when its evidence is `default`), else
  `undeclared` and a warning. An added column and a rewritten formula are listed
  without one. `population` at the top lists the models by state, so a broad
  filter shows which rosters kept every row. Capped at 25 models and 8 changes a
  model, undeclared first, with cuts counted in `elided`. A `--for-plan` build
  carries the unsettled entries into `data.completion.obligations.change_scope`,
  with an `unread` entry (`unchecked`) for a model either axis could not read
  (`outputs_unread: true` marks a star whose removals were not read even where
  `outputs` is `changed`), and an `elided` entry (`unchecked`) for a model whose
  changes the cap cut or that `beyond_cap` names, so a capped report never reads
  as complete. A change of the relations driving a model, or a declared
  `population.parent` removed or replaced, is `kind: redriven` (`reason:
  redriven`), judged against the applied model or, for a model only an
  earlier unapplied plan wrote, that plan (the entry's `against` says which). It
  is `declared` only by an assumption at `request` or `contract` tier; any
  other leaves it `undeclared` with a `note`. `downstream` names, per
  rewritten model, the unedited models below it in the `ref()` graph (`count`
  and up to 10 `models`): what the plan can move without editing, which a
  `--verify --for-plan` build measures under `data.completion.impact`.
  `removed_tests` lists each test the plan removes, on any plan that
  removes one, whether or not it rewrites a model: a `unit_test` (by `name`,
  with the `model` it targeted), a `singular_test` (a SQL file under the test
  paths, deleted, with the `models` it `ref()`s) or a `data_test` (a generic
  test by the name its YAML gives it, on a `model`, with its `version` under
  `versions:`, a `snapshot`, a `seed` or a `source` table as
  `source.table`, and its `column` where it has one), each with the `path` it
  was read from, plus a warning naming them. Editing a unit test or a
  singular test file is not a removal, nor is a test moved to another file,
  nor a data test carried to a model the plan renames, which it reads only
  from the plan's own edits: they delete a model file named for the old model
  and create one named for the new, and the same test and column appear on
  the new name. Anything else is listed, including a renamed versioned model
  (its files are named for its versions) and any source, snapshot or seed. A YAML file that does
  not parse is left out. Keep the test, or say the request asks to drop it.
  Advisory: nothing here refuses a plan.
- `data.identifier_conversions`: each conversion the plan adds to an
  identifier column, on a new model or an edited one. A conversion is a `cast`, a
  safe cast (`try_cast`, BigQuery `safe_cast`, Snowflake `try_to_number`) or a
  `lower`, `upper` or `trim`, in a filter, a join or a projection. An identifier
  is a declared key, foreign key or grain column, a join key, a profiled grain, or
  an id-shaped name (`key_basis` says which). A conversion the prior model already
  had is the existing contract, not reported. Gated like row attribution and
  priced in its one handshake (`(identifier conversions)`). Each entry carries:
  - `measured`: aggregate counts over the rows that reach the conversion (its
    own filter removed, every other filter in the scope kept, so an intentional
    exclusion is not counted again): `input_rows`, `null_key_rows` (never a
    failure), `input_entities`, `failed_rows`/`failed_entities` (a hard cast is
    measured as its safe form), `retained_entities`, `converted_entities`,
    `collided_keys` and `colliding_source_entities` (`7` and `007` become one
    key), `representation_changed_entities` (`007` read back as `7`), and on a
    join `matched_entities` against the other side's distinct keys that pass
    its own `WHERE` and `ON` conjuncts (`partner_filters`).
    `denominator` states the population in words.
  - `own_filters`: on a join, the converted side's own filters applied
    to the rows counted: its `WHERE` conjuncts and, where the join drops its
    rows (an inner join, or the side a `LEFT` or `RIGHT` join does not keep),
    its `ON` conjuncts. On the kept side of an outer join an `ON` conjunct
    removes none of its rows and is not applied. A conjunct converting the key
    itself is the conversion's effect and stays counted.
    `scope_filters_not_applied` names, as `{filter, reason}`, each `WHERE` or
    `ON` conjunct that narrows neither side's rows in the counts because it
    reads both sides, another relation, or a column whose relation is not
    stated.
  - `later_filters_applied`: a row-by-row `WHERE` conjunct in a later
    CTE, on the one chain of scopes that read the conversion's scope as their
    `FROM`, carried back onto the rows counted, as `scope: predicate`. A
    conjunct reading the conversion's own output is its effect and stays
    counted. `later_filters_not_applied` names, as `{scope, reason}` plus
    `filter` when a specific predicate was skipped (a join, `HAVING`, `QUALIFY`
    or `LIMIT` carries none), whatever else a later scope does to those rows: a filtering join, `HAVING`,
    `QUALIFY`, `LIMIT`, a filter on the conversion's output or the join's
    other side, or a scope read twice or through a join or set operation.
  - `identity`: on an edited model, the prior and authored model's distinct keys
    in one output column, as text: `kept`, `lost`, `gained` and both row counts.
    `identity_changed` holds even when the row counts are equal.
    `identity_reason_code` says why it is absent: `new_model`, `baseline_failed`
    (the prior model does not run today), `no_shared_key_column`,
    `unprofiled_input` (the prior model reads a relation missing from the
    exploration cache, or there is no cache yet; the reason names the
    `explore profile` or `explore map` to run) and
    `unrenderable_sql` (the prior model could not be rendered or parsed).
  - `status`: `lossless`; `declared` when an assumption's `column` names the
    column (its evidence tier is under `assumption`); `undeclared`, also a
    warning listing the contract-compatible options (compare as text,
    normalize, a bridge or a namespace, or record the exclusion); or `unchecked`
    with a `reason_code`: `counting_off`, `awaiting_confirmation`,
    `unprofiled_input` (the reason names the `explore profile` to run),
    `unsupported_expression` (a rewrite such as `regexp_replace` or a regex
    filter), `unsupported_scope` (a grouped, deduplicated or windowed scope, or
    a UNION branch, subquery or nested CTE, under `scope: "(unaligned)"`),
    `no_safe_cast_on_connector` (Postgres has no cast that returns NULL; a
    cast to `smallint`, `integer` or `bigint` is measured through a guarded
    cast instead),
    `unrenderable_sql`, `probe_refused`, `probe_failed`, `cap_reached` (4
    measurable conversions per model, 8 per plan).
  - What decides the status is what the conversion itself does: identifiers it
    fails on anywhere, and merges and respellings outside a filter (in a filter
    the converted key is never an output). Join matches are reported and never
    decide it, since a key that was an orphan before is not this conversion's
    loss. The identity comparison covers the whole edit, so it decides only for
    a projection that defines the compared column. A respelling is counted only
    for a text source: a numeric source's text form differs by formatting.
  Shape alone never makes an identifier invalid or a duplicate, so nothing here
  says so. No statement projects a value, PII-flagged keys included, and a
  failed statement reports its exception type rather than the warehouse's
  message, which for a failed cast quotes the value. Never a refusal.
- `data.declarations.<model>`: for every model the plan creates, edits or
  declares, `drafted`, `declared` and `missing`. Free on every connector: it reads
  the `.dex/` cache and the repository and opens no connection. Shape in
  `declarations.md`. Absent when the plan touches no model. `drafted.precedent`
  says what the project's other models do with each column this one filters,
  branches on or aggregates, grouped and counted. `drafted.population_parent`
  is the entity dex drafts a model with no declared `population.parent` is
  about, with its evidence and whether the SQL is driven from it, and a
  warning names it; see declarations.md, "A drafted parent".
- Contradiction warnings: on a model that already exists, a declared rule the
  edit breaks, also listed under `data.declarations.<model>.contradictions`
  (`check`, `status`, `rule`, `stale`, `prior`, `authored`, `preexisting`,
  `row_delta`). Shape and states in `declarations.md`. Never a refusal.
- Literal warnings: a value compared directly to a column whose cached domain is
  complete and does not hold it, naming any case- or whitespace-insensitive
  match. Silent on a capped domain or a PII-flagged column; never a refusal.
- Shape warnings: the authored SELECT list against the columns `schema.yml`
  declares, in both directions, silent where the model declares none. A `*` is
  followed through CTEs, subqueries and joins, then to a `ref()`'d model's SQL as
  the plan leaves it, then to a cached profile, which the warning names because a
  profile can be stale. A skipped comparison says which case stopped it, such as a
  `*` over a relation with no profile (and the `explore profile` that supplies
  one), a macro standing in for a column, or a set operation.
- The resolved-key convention: a model exposing a raw foreign key where at least
  three siblings sharing its folder and layer prefix all resolve theirs, none
  passes one through, and the project holds a parent to resolve against. It names
  its precedent and its parent, judges only models the plan authors, and is the
  one check a project can decline (`conventions.resolved_keys: false`).
- `data.generated_tests`: every generated test the plan's declarations give (a
  test beyond the built-in `unique`, `not_null` and `relationships`), with its
  cadence tag (`dex_every_run` or `dex_scheduled`), its claim and whether it
  rendered. They render only where `declarations.render_tests` turns them on,
  off by default. They come from the declaration as the entry states it after
  the plan, so a model declared before the switch was on gets them from
  `transform declare` without restating a fact. Absent when the declarations
  give none. Details: `declarations.md`.
- `data.semantic_proposal`: for a declared model under `transform.marts_paths`
  (default `[models/marts]`), the semantic definition its declaration states in
  the configured layer (`vendor`). MetricFlow: added to the plan
  (`mode: included`) where the project has a dbt semantic layer and a time spine,
  offered for `semantic plan --definitions-file` (`mode: proposed`) where it does
  not, validated by MetricFlow's schemas, the metric-input check and dbt's parse
  of a throwaway copy, never skipped. SLayer: a model file stored as a second
  plan (`plan_id`; apply both) where its path is under `semantic.slayer.models`,
  proposed with the `dex config set` that adopts it otherwise. Cube: a model
  file of its own, `<dir>/<mart>.yml`, on the same terms against
  `semantic.cube.files`. Per model,
  `carried` and `not_carried` account for every declared field. Absent when no
  declared mart was touched. Shape and statuses in `declarations.md`.
- `data.model_versions`: for each native dbt versioned model the plan touches
  (its YAML entry, a version's file, or a model that refs it), each version's
  `label`, `file`, `file_source` and `relation`, the `default` an unversioned
  `ref()` resolves to before and after, every consumer's `ref` and what it
  resolves to before and after (`changed`), `relation_changes`,
  `contract_changes`, and `manifest`. dbt's parse of the post-change project
  confirms node ids, files, relations and each consumer's `depends_on`:
  `confirmed`, `contradicted` with coded `mismatches`, or `unchecked` with a
  `reason_code`. A version with no file, two versions on one file, or a plain
  entry beside a version is refused by code. A promotion and a moved relation
  are warnings. `independent_models` names a new `<model>_v<N>` copy that is not
  a version. Recipe: [model-versions.md](model-versions.md).
- `data.toggle`: present when the payload carries a `toggle` contract
  (`variable`, `on_value`, `off_value`, `columns`, `exempt_models`, `packages`,
  `assumptions`). It is the one command that takes one. Every model of the
  project is compiled in a throwaway copy at each value, and the tree before the
  plan at `on_value`. No check probes a table's rows; compiling can still query
  the warehouse where a macro does (`run_query`). Returned fields:
  - `verdict`: `satisfied`, `contradicted` or `unchecked`.
  - `completeness` and `limits`, for example a disabled model that reads the
    flag. The reference scan's "could not parse the SQL for columns" is not one:
    the compiled SQL is the judge.
  - `models`: each producer and each model with a problem, with its `branches`
    and `checks`. A model that does not compile at either value is `unchecked`
    (`compile_failed`) on its own record; the rest are still judged.
  - `macro_reads`: each read of the flag in a project macro, with the `models`
    whose compiled SQL calls it. `dynamic_reads`: each `var()` whose name is not
    a literal, with its model or callers; listed, not a limit, since the compile
    gives the flag its value wherever it is read.
  - `not_compiled`: each disabled model that reads the flag (`model`, `path`),
    which no compile reached; the verdict is incomplete for those alone.
  - `models_clean`, `contract.producers` and `package_scope`.

  The checks are `governed_column_present_when_off`,
  `governed_column_read_when_off`, `governed_column_lost_when_on`,
  `ungoverned_column_lost`, `ungoverned_columns_differ`,
  `branch_compile_failed`, `governed_column_tested_when_off` (a test on a
  producer's governed column that still runs with the flag off) and
  `governed_column_in_semantic_layer` (a dimension, measure or entity over one;
  `metrics` names the metrics on a measure, directly or through other metrics,
  and is empty for a dimension or entity, even one a metric filters on), each
  also a warning. The last two carry the `path` and `line` they name; a semantic
  `expr` the index cannot resolve is a limit. A plan whose tree never reads the
  variable is refused. Recipe: [feature-toggles.md](feature-toggles.md).
- **`data.orchestration`**, where `orchestration.vendor` is set and the plan
  edits the dbt project or the orchestration project: the `dex_schedule.yml`
  the declarations derive, written into the same plan, each entry's `status`,
  the `divergences` a person's hand edits leave, the `orphans`, the probe price
  (`probe_cost`), and the code-location load the plan passed before it was
  stored. A load that fails refuses the plan. Recipe:
  [orchestration.md](orchestration.md).

## `transform apply [plan-id]` and `transform plans`

`apply` writes a plan into the dbt project: the latest unapplied plan of any kind
when no id is given. If a human edited a file after planning, nothing is written
and the divergence comes back as diffs with `needs_confirmation`. `plans` lists
stored plans, pending and applied, newest first.

When no id is given, the envelope names the plan it picked:
`data.resolved_plan` is `{plan_id, intent, created_at, resolved_from:
"latest_unapplied"}`, and a `warnings` line names the same plan, on a refusal
after the pick too. Check that it is the plan you meant. `export`, `ground`, `classify` and `compare` take the same
default and report it the same way. An id that is given but empty (`apply ""`,
which is what `apply "$(dex transform plan ...)"` passes when the plan failed) is
refused with `reason: request`, as are an empty `--plan-file`, `--for-plan` and
`--for-plan-file`. An unquoted empty substitution leaves no argument at all, so
it still means "latest": take the id from the plan's envelope, or quote the
substitution.

An apply that wrote at least one file returns `data.commit_trailer`, the line
`Co-authored-by: Dex <dex@exmergo.com>`. End the message of the commit that
carries those files with it, after a blank line: the forge credits Dex as a
co-author through it. An apply that wrote nothing, or stopped at
`needs_confirmation`, returns no trailer, because there is nothing of Dex's to
commit.

A plan that rewrote existing models also returns `data.refactor_comparison`: one
entry per rewritten model with its `static_attribution`, and per model compared on
the plan (a downstream mart counts), with the last `transform compare` verdict
recorded (`status`, `reason_code`, `compared_at`, and `inputs_built_by`: the
invocation, time and kind of the latest build among the compared model's
upstream models), or
`status: not_compared`. It is reported, never enforced. A `notes` line names the rewrites when nothing on the
plan was compared and static attribution established nothing, and any model whose
last comparison was `different` or `not_checked`, so a refactor that went in
unverified says so in the envelope rather than in nobody's memory.

Apply records each model file it replaces or deletes, as it read just before
the write, on the stored plan as `baseline_sources`, outside the digest: the
pre-plan SQL a `--verify --for-plan` build re-executes to measure what the plan
did to the models below its edits.

A stored plan whose `change_scope` holds an `undeclared` population change (an
added or changed predicate, join, driving relation, `DISTINCT` or `GROUP BY`, or
a re-drive, with no assumption naming its `column`) is refused with `reason:
request`, nothing written, and each change under
`data.undeclared_population_changes` as `{model, kind, column, reason}`.
A general filter changes aggregates; whether a roster or lookup also loses
those rows is a decision to record, never a side effect. Settle it one of two
ways:

- Record an assumption naming the `column` it governs (a re-driven model needs
  one at `request` or `contract` tier), plan again, and apply the new plan. Or
  undo the change.
- Where the request settles it, re-run with `--accept-population-change
  "<reason>"`. The reason, the time and the changes it covers are recorded on
  the plan as `population_acceptance` (outside its digest), returned under
  `data.population_acceptance`, and a `--for-plan` build lists each change as
  `accepted`. A blank reason is refused, and an acceptance with nothing to
  accept is a warning that records nothing.

A plan document carries no change scope, so `--plan-file` refuses the flag and
applies without the gate.

## `transform references <name> [more...] [--kind <k>] [--full] [--usage]`

Where each name is used across model SQL, `schema.yml`, `dbt_project.yml`,
macros, semantic YAML, seed headers, and installed packages. Repo-only and free.

- `--kind` narrows to `model`, `source`, `seed`, `snapshot`, `macro`, `var`,
  `column`, `semantic_model`, `metric`, `entity`, `dimension`, or `measure`.
  Leave it off when unsure what the project calls the thing; the answer will
  say. A semantic model and a metric may share a name (`orders` is often
  both), and each is reported under its own kind.
- `data.completeness` is `complete` only when every reason to doubt the answer is
  ruled out; `data.limits` names each remaining one, and `data.indeterminate`
  lists the call sites Dex could not resolve (for example
  `{{ ref(var('x')) }}`), each with a file and a line.
- A bare column name is matched project-wide (`scope: name_matched`); a qualified
  `model.column` is resolved through the `ref()` graph, and same-named columns
  outside that lineage are marked `same_name_elsewhere`.
- A versioned model is named by its base name, which selects every version
  (`dim_teams.team_label`), or by a version's label, which selects one
  (`dim_teams.v2.team_label`). The target lists the selected `versions`, and
  each occurrence names the versions it belongs to: a version's file and its
  own `versions:` entry that version, a top-level column entry every version
  that inherits it through `include`, and a consumer the version its
  `ref('dim_teams')` or `ref('dim_teams', v=N)` resolves to. Names in an
  `include` or `exclude` list are reported as `yaml_version_include` and
  `yaml_version_exclude`. A label alone (`dim_teams.v2`) is answered as that
  version: its file and the `ref()` calls that resolve to it. A `ref()` that
  pins its version with an expression (`v=var('x')`) is a limit, and `rename`
  and `remove` refuse while it stands.
- Capped at 200 occurrences across 50 files; `--full` lifts both.
- `--usage` also reports how other models use each qualified `model.column`
  (or `source_table.column`): each target gains `usage`, the same `readers`,
  `groups` and `elided_groups` as `drafted.precedent`, and its limits fold into
  `data.completeness`. Ask it before writing a filter. A bare column name is
  refused, because a column of the same name on another relation is a different
  column. `--full` lifts its caps too.

## `transform orchestration eject [--component <folder>]`

The Dex Dagster component written out as Python, once, for a team that needs run
logic the component cannot express. One stored plan: delete the component's
`defs.yaml`, write `dex_dbt_assets.py` beside it (`@dbt_assets` with a translator
reading `dex_schedule.yml`), write `dex_ejected.yml` at the orchestration
project's root. Apply it with `transform apply <plan-id>`; after that the module
is the team's own and a second eject is refused. Repo-only and free.

- `data.eject` leads: the `component`, the file `removed`, the `module`, the
  `marker`, the `schedule` as the component names it, the `environment`
  variables the module reads, and what is `carried`
  and `not_carried` (diagnosis and observation sensors, Dex verify asset
  checks, graph file, values-free engine, template rule) with why. Relay `not_carried` to the person: the eject gives them up.
- A refusal carries `data.code`: `several_components` asks for `--component
  <folder>` (relative to the orchestration project); `unsupported_attribute`
  names a component attribute the eject cannot write as the same Python. That
  one is the person's to settle, not yours: they may take the attribute out of
  `defs.yaml` themselves, eject, and write its behaviour into the module
  afterwards. `dev_target`, `no_target` and `no_schedule` are a component that
  would not load. Do not edit `defs.yaml` or write the module yourself to get
  past any refusal.
- The eject kind (`orchestration_eject`) is admitted on this route only:
  `transform plan` refuses it.

The module, once applied, is the team's own: Dex no longer writes it. It reads
`dex_schedule.yml` at load, and that file stays Dex's: each plan still derives
it from the declarations, so a changed declaration reaches the ejected assets at
their next load. What the module gives up (the sensors, Dex's verify checks) is
under `data.eject.not_carried`.

## `transform graph-check [--graph-file <f>] [--full]`

The reference index compared with the graph that runs. The index (what
`references`, `rename` and a plan's `change_scope.downstream` read) answers for a
plan not yet applied; the manifest answers for what dbt runs; run this where
something derived on the first is run on the second. Repo-only and free: it opens
no connection and runs no dbt.

- With no flag it reads the manifest on disk. Run `dbt parse` first when the
  project changed: a project file newer than the manifest is a `data.limits` line.
- `--graph-file` reads a graph file an orchestrator wrote instead: JSON with
  `schema: dex.project_graph`, `schema_version: 1`, `writer`, `generated_at`,
  an optional `project`, and `nodes[]`, each an `id`, a `kind` (`model`, `seed`,
  `snapshot` or `source`) and its `depends_on` ids. A model id may be its label
  (`dim_customers.v2`), unique id, file stem or warehouse relation; a source is
  `source_name.table` or its unique id, never an asset key such as `raw/orders`.
  Write a version as its label or unique id: dagster-dbt's `<name>_v<N>` key is
  no file stem when `defined_in` builds the version. A file Dex cannot vouch
  for, another `schema_version` included, is refused.
- `data.status` is `agree` or `disagree`, and `data.counts` leads with the totals.
- `data.disagreements[]`: each edge on one side only, `only_in_index` or
  `only_in_graph`. `reason: child_disabled` means the manifest disables the
  model (often `config(enabled=var(...))`, which the index cannot evaluate).
  `reason: child_unresolved_in_index` pairs with an `indeterminate_ref` entry,
  such as a `ref(var('x'))`.
- Against the manifest, the semantic layer is compared too: each semantic model
  (`semantic_model:<name>`) and metric (`metric:<name>`) is a node, and each edge
  into one (a semantic model's `model:`, a simple, cumulative or conversion
  metric's measures through the semantic model that owns them, a ratio or
  derived metric's input metrics) is an edge. A graph file holds no semantic
  node, so against one those edges are counted in `out_of_scope`.
- `data.nodes`: models, seeds, snapshots, semantic models and metrics one side
  lists and the other lacks, and under `kind_differs` an id the two list as
  different kinds.
- `data.unresolved[]`: an endpoint that names no node. `bare_name` is a versioned
  model's base name, which the check never reads as the latest version.
  `undeclared_input` is a metric input (measure or metric) nothing declares;
  `unread_metric_type` is a metric whose type Dex does not read inputs for.
- `data.contracted`: ephemeral models taken out of the index's graph, because the
  graph file (like dagster-dbt's asset graph) does not list them.
- Capped at 100 entries per list; `--full` lifts the cap.

## `transform rename <kind> <old> <new> [--edits-file <f>]`

Generates every edit a rename needs (the definition, every model that selects
it, every `schema.yml` that documents or tests it, every semantic reference, and
a seed header) and stores them as one plan. Kinds: `column`, `var`, `model`,
`seed`, `snapshot`, `macro`, `source`. Repo-only and free.

- A bare column name is refused, and the refusal lists the models defining a
  column of that name. A report may be imprecise; a rewrite may not.
- On a versioned model, `dim_teams.<column>` renames every version that has the
  column (its file selects it or its YAML declares it) and that version's
  consumers; `dim_teams.v2.<column>` renames v2 and its consumers only. A
  top-level column entry other versions still inherit is kept for them: the
  renamed version excludes it and declares its own entry under the new name,
  and `notes` says so. A version that has its own entry of that name and also
  includes the top-level one still uses it where it has tests, because dbt runs
  those tests on that version too. Renaming the column on that version alone is
  refused while another version uses the top-level entry; the message says what
  to write instead. A version that excludes the top-level entry does not run its
  tests, and its own entry is renamed in place. A rename on one version is
  refused when that version already has its own entry for the new name. A
  model-level test shared with a version the rename does not reach is refused.
  `transform remove column` takes the same names.
- It refuses on a reference it could not resolve statically, a name an installed
  package also defines, a column handed to a macro as a literal string, and a
  SELECT list it cannot read.
- A bare `select *` is not a refusal: it carries the column through under the new
  name, and `notes` says so.
- A semantic dimension or entity named after the column keeps its name, which
  `agg_time_dimension` and metric filters read, and gets an `expr` with the new
  column.
- In dbt's latest semantic-layer spec, a bare `expr` in a nested simple metric
  or a `derived_semantics` dimension or entity is renamed with its column. A
  computed `expr` naming the column, and a simple metric with no `expr` whose
  name is the column, are refused with each line named. An `entity` or
  `dimension` on a column with no `name:` of its own keeps the column's old
  name explicitly, so `agg_time_dimension` and `primary_entity` still name it.
- SQL is rewritten by splicing only the identifiers, so comments and formatting
  survive.
- `data.sites` counts occurrences per reference form, in the same vocabulary as
  `transform references`.

## `transform remove <kind> <name> [--edits-file <f>]`

Removes the definition and refuses while any read survives, naming each with a
file and a line. Same kinds and refusals as `rename`, except that its checks on
the new name do not apply: a column is removed from a version that has its own
entry even while another version uses the top-level one. Hand-authored read edits
passed with `--edits-file` are validated and stored in the same plan, so the
removal stays atomic. A YAML entry is removed with the comment lines written
directly above it at its own indent; a comment set apart by a blank line stays.

On `var`, a `retirement` key in the payload states which behavior survives the
flag, and the plan, `transform compare` and `build --verify --for-plan` hold the
change to it: [feature-retirement.md](feature-retirement.md). Stars over untouched
models, seeds and profiled sources are resolved with the toggle check's catalog
. A reference scan whose only limits are column parses runs the full
contract: `data.retirement.column_reads` reports how far
`removed_column_still_read` reached (`complete`, `partial` with the `unchecked`
files, or `not_applicable`), reading unparsed files from compiled SQL where it
can. Where the scan cannot finish for another reason (unread YAML, an unreadable
package, a dynamic `var()` read), `"scope": "authored"` in that contract keeps
the output and metric checks and reports discovery as `unchecked` under
`data.retirement.discovery`. `transform rename` and every other `remove` kind
still refuse on any limit.

## `transform place <column> --targets <a,b> --expr "<sql>" [--explain]`

Finds the lowest model in the `ref()` graph that every target descends from and
that already projects the inputs `--expr` reads, defines the column there, and
threads it down every chain, with a `schema.yml` entry at the ancestor and at each
target. The inputs are parsed from `--expr`. `data.reasoning` names the ancestor,
why it is the lowest, which targets descend from it, and the chain. `--explain`
returns the reasoning and stores no plan.

`data.strategy` is `per_target` when there is no common ancestor, the lowest one
lacks an input, or two candidates tie. Dex will not go further upstream to pull
an input down, because that turns one placement into an unbounded rewrite. The
fallback duplicates the derivation in each target, and those copies will drift.

## `transform declare [<model>...] [--edits-file <f>] [--limit N] [--intent "<text>"]`

Proposes declarations for models that already exist, as one plan. Each selected
model gets only the measured facts its YAML does not state, plus any intent the
payload's `declarations` supply. Every model not proposed is listed in
`data.skipped` with the reason. The plan is capped at 25 models (`--limit` only
narrows), and a second run after apply moves to the next batch. A versioned
model is selected by version (`dim_teams.v2`, or every version with
`dim_teams`) and proposed into that version's `versions:` item. Fields, skip
reasons and the cap: `declarations.md`, "Declaring models that already exist".

## `transform repair <node> [<node>...]`

Drafts the project override that repairs each package model whose latest build
attempt failed, and stores them as one ordinary plan. Nothing is applied.
Name every failed package model in one call: each override disables its node in
the same `dbt_project.yml`, so separate plans would conflict when applied.
Run it when a blocker's `next` (in `data.completion.blockers[]` or
`data.prerequisites[]`) names it, after `explore profile` on the input it reads.

The draft restates the package's SQL (`raw_code` from the latest manifest) as
`<model path>/overrides/<node>.sql` and adds `+enabled: false` at the node's
path under `models:` in `dbt_project.yml`, written in place. On the way it:

- qualifies each unqualified call to a macro the package defines
  (`get_task_columns()` becomes `asana_source.get_task_columns()`);
- resolves each `var()` the SQL reads to what the package node saw: a
  relation-valued `{{ var('task') }}` is inlined (which removes the cycle when the
  project's own `task` reads the overridden model), any other value becomes the
  read's default, and a var a package macro reads by a name the SQL passes as a
  string (`fill_pass_through_columns('task_pass_through_columns')`) is added
  under `vars.<project>`;
- restates the package node's resolved `materialized`, `schema` and `alias`;
- converts, inside the calls the error names and nowhere else, each column of
  the offending type, where the input's cached profile settles what it holds.

It then compiles the draft and binds it on dev reading no row (DuckDB
`limit 0`, BigQuery's free dry run). A bind that reveals another typing error is
one more failure to convert, up to four, as successive builds would reveal them.

`data.repair` leads the payload after the plan id: `status` (`unresolved` if any
node is, else `unbound` if any node is, else `resolved`), `plan_id`, `compiled` (whether dbt compiled the drafts),
`next`, and `nodes[]`, one record per model:

| `nodes[]` field | What it says |
|---|---|
| `node`, `package`, `unique_id` | the package model the override replaces |
| `status` | `resolved` when every failure read was converted and the draft binds on dev; `unbound` when every failure was converted but nothing could bind it (dbt absent, no connection, or a connector with no free, row-free check: `bind_check.reason` says which), so the build is the first check of its types; otherwise `unresolved` |
| `errors[]` | each failure read: `source` (`build` or `bind_check`), `function`, `types`, `offending_type`, `target_type`, or `recognized: false` |
| `conversions[]` | per column: `call`, `relation`, `from_type`, `to_type`, `kind`, `expression`, `meaning_changing`, `evidence` (`data`), `detail`, `sites`; or `status: unresolved` with `reason_code` and, where a profile would settle it, `next` |
| `bind_check` | `bound`, `failed` (with the masked `detail`), or `not_checked` with the `reason` |
| `restated` | `macros_qualified`, `vars` (`inlined`, `defaulted`, `literal`, `project_default`), `config` |
| `override` | the override's `path` and the setting it `disables` |
| `population` | `kept`: the draft rewrites expressions, macro names, var reads and config, never a filter, join or grouping. The package's own filters stand, so the override holds the rows the package would have, which can be fewer than the raw source (a Fivetran model drops `_fivetran_deleted` rows) |

Conversions, by what the profile shows:

| Evidence | `kind` | `meaning_changing` |
|---|---|---|
| every value NULL (or no rows) | `null_cast`: through text, `cast(cast(c as varchar) as timestamp)` | false |
| the epoch-seconds note | `epoch_seconds`: DuckDB `epoch_ms(cast(c as bigint) * 1000)`, BigQuery `timestamp_seconds(...)` | true |
| the epoch-milliseconds note | `epoch_millis` | true |
| the ISO date or datetime note on text | `iso_parse`: `cast(c as timestamp)` | false |

Anything else stays as the package wrote it, `unresolved`: `unprofiled_input`
(with the `explore profile` command), `stale_profile`, `ambiguous_content`,
`pii_flagged`, `site_not_found`, `unsupported_on_connector`. A failure Dex does
not recognise as a type error is restated with no conversion. The error texts
read are DuckDB's and BigQuery's.

Refused (`reason: request`): no build has run; the node's latest attempt did not
fail; the project owns the node (fix it with `transform plan`); the override
route is refused (`ref('pkg', 'model')` readers, a versioned or Python model, a
node that is not a model); the project already has a file of that name; the
draft does not compile.

After `transform apply`, build it with
`transform build --target dev --verify --for-plan <id> --cold-deps`.
`data.completion.obligations.repair` holds each override to `repair_built`,
`repair_tests` (the package's own tests, which dbt runs on the override),
`repair_cold_deps` (only a `--cold-deps` build that lost no installed edit
satisfies it), `repair_row_count` (no `row_loss` or `row_fanout` on the
override, whose draft moves no rows) and `repair_conversion` while a conversion
is unresolved, or while an `unbound` draft has not built. A model whose every check holds is one
`{"kind": "repair", "status": "satisfied"}` entry; an open one lists only the
checks that are open, so the bounded block names every repaired model.
Recipe: `prerequisite-repairs.md`.

## `transform build --target dev [--select <s>] [--full-refresh] [--verify] [--for-plan <id>] [--no-install-deps]`

Runs `dbt build` against a dev target, with a cost preflight first. A plan
that holds an `orchestration_yml` edit builds through Dagster instead, in the
component's `dev_build` mode on the same dev target, and reports what Dagster
built under `data.completion.orchestration`
([orchestration.md](orchestration.md#building-through-dagster-on-the-dev-target)).

- dbt has no dry-run, so the engine compiles the project and prices each node
  itself. On BigQuery the first unconfirmed call returns `needs_confirmation`
  with `estimated_bytes` and a `per_table_bytes` breakdown; each statement is then
  capped server-side by the profile's `maximum_bytes_billed`, and billed bytes are
  reported afterward.
- `data.upper_bounds` names the `per_table_bytes` lines that are upper bounds:
  incremental models whose batch filter is a watermark subquery, which a dry run
  cannot prune on and the job does. They will likely bill less. An over-ceiling
  refusal names them too, so tell the user how much of the estimate they are
  before they choose a budget. Inside committed `budget.ceiling` and
  `budget.session_ceiling`, a build is confirmed with `--confirm` alone and needs
  no number from anyone.
- `cost.unpriced` also names the build's own gaps: `build_nodes` where a
  compiled node could not be priced (on a cold dev target, the tests and models
  whose inputs the build has not created yet), and `verification` where a
  `--verify` phase could not be priced before the build. `cost.estimate_quality`
  follows: while the list is not empty, `exact` becomes `approximate` (an
  `unknown` stays `unknown`), and a total of zero becomes `unknown`. With the
  list empty the connector's own verdict stands, a zero included, so `exact`
  means nothing was left out. Whenever the list is not empty, tell the user the
  estimate leaves that work out. It is a floor unless `data.upper_bounds` names
  lines that overstate it; a warm rebuild prices what the cold one could not.
- `cost.unpriced` says the estimate leaves work out: where the Elementary
  package runs its hooks (`elementary_hooks`), its monitoring tests
  (`elementary_monitoring_tests`, each with the `days_back` window it reads) or
  its test materialization's failed-row count and sample query
  (`elementary_test_extras`), none of which a compiled node shows. `data.unpriced`
  holds the record and a warning per kind names the work. On an Elementary
  release outside the range from the oldest release the fixture runs to the
  newest, or one Dex cannot read, its
  `release_reason_code` (`elementary_release_untested` or
  `elementary_release_unknown`) says each kind is counted wherever it
  may run, and a warning names the release and the newest tested. Tell the user the
  estimate leaves that work out before they choose a budget (a floor, unless
  `data.upper_bounds` names lines that overstate it): `budget.ceiling` admits the
  build against the estimate, and the profile's per-statement cap bounds each
  query, but nothing bounds the run's total, so the unpriced work can bill
  beyond the ceiling.
- A refusal over the ceiling carries a calibration line from `.dex/spend.jsonl`.
  Builds over-estimate most on a partitioned or clustered warehouse.
- dbt runs with its working directory pinned to the project dir, so relative
  paths in `profiles.yml` resolve against the project. When packages are declared
  and `dbt_packages/` is missing, the engine runs `dbt deps` first;
  `--no-install-deps` refuses instead.
- A failed node gets a `data.prerequisites` entry naming its owner, its relation
  to the plan and the repairs dbt supports. `--cold-deps` reinstalls packages into
  an isolated copy and builds from it, to prove a repair survives. See
  [prerequisite-repairs.md](prerequisite-repairs.md).
- On DuckDB, a seed whose CSV header no longer matches its table in the dev
  target (a column added, dropped or reordered), or whose declared
  `+column_types` no longer match the table's column types, is rebuilt with
  `dbt seed --full-refresh` before the build, only when the build selects it.
  Without it, a reload keeps the type the table was first built with.
  Removing a previously applied type declaration restores CSV inference with
  the same refresh. Successful-load history survives pricing, narrow selections
  and cold builds; use `--full-refresh` explicitly if that history is unavailable.
  `data.full_refresh` names it and a warning says why, so no `dbt seed` step
  is needed by hand.
- Each node in `data.nodes` carries dbt's `unique_id` beside a readable `name`.
- `data.outcome` says what the run established: `empty_selection`, `unrelated`,
  `partial`, `skipped`, `indeterminate` (nothing failed, but a node reported a
  status dex does not recognize, such as `partial success`), `stale`, `failed`,
  `built_unverified` (every deliverable built, and part of the change is still
  open: see `unverified` below) or `validated`. `data.evidence.outcome`
  keeps what the dbt evidence alone establishes, so it reads `validated` where
  `data.outcome` reads `built_unverified`. `data.evidence.generated` lists only the relations this run's
  successful nodes produced. `--for-plan <id>` adds `coverage`; an empty one is
  refused rather than read as absent.
- `data.completion` is the first key of `data`: a bounded summary of all of the
  above. Read it first. See below.

### `data.completion`

`data.nodes` and `data.evidence.nodes` hold one entry per node, so on a project
of a few hundred models they push everything else past the point where a
truncated read stops. `data.completion` comes first and is held to 4096 bytes
serialized (`COMPLETION_BUDGET_BYTES`), so the answer survives `head -c 4096`.
It is derived from the evidence, the verification sweep and the manifest, and it
changes no status: `success` is still dbt's exit. Its `outcome` is the evidence's,
except that `validated` becomes `built_unverified` where `unverified` names
something still open. The
failed-build envelope carries it too, and Python callers get the same typed
`BuildCompletion` on `BuildResult.completion`.

| Field | What it says |
|---|---|
| `outcome` | `data.outcome`, repeated so the block stands alone |
| `unverified` | why a build that validated is `built_unverified`: per model, `comparison_not_run` (a rewrite applied with no `transform compare` verdict while its baseline was ready, as apply read it; a comparison of another rewrite excuses it only when that one held), `comparison_contradicted` (a recorded `different` or `unexpected` verdict), `undeclared_population_change` (with its `detail`, the change-scope kind, unless apply accepted it), `introduced_high_finding` (with the finding code), `unattributed_high_finding` (a high finding on a model the plan edited that no baseline places before the plan) or `downstream_population_changed` (an unedited model below the plan's edits whose rows or keys moved with nothing recording that population, with `detail` its rows before and after). Absent when nothing is open. It is not done: settle each one and build again |
| `process` | dbt's own `success`, `returncode` and `node_counts` by status. A process result, not a check |
| `change` | the `plan_id` and `source` (`for_plan`, `for_plan_file`) the build was asked to validate, and the `selector` (cut at 200 characters; the whole one is in `data.evidence.selection`) |
| `deliverables` | `coverage`: `known`, `unknown` (no plan named, so nothing says what the build was for) or `undetermined` (the plan's edits name no buildable node). Then `required`, and `built`, `failed`, `skipped`, `missing` and `stale` as `{count, names, elided}`. `blocked` names each required deliverable that did not build and the node that `cause`d it, walked back through skipped parents, a failing data test on a parent included. A skipped or failed deliverable is never counted as built: whatever relation it has in dev predates this run, and `note` says so |
| `blockers` | the failed nodes, with the ones that stopped a deliverable first, and dbt's message cut to 160 characters (the whole message is in `data.evidence.nodes`). `next` is the one command that repairs it: `repair: dex transform repair <node>` for a package model the project can override, `repair: transform plan on <path>` for the project's own |
| `assurance` | over the required deliverables, or over every built model with no plan: `asserted` (a passing data test reads it, or a verification record judged it `satisfied`), `failed_checks` (a data test on it failed or warned, or a record was `contradicted`; `checks` lists each failure with its `kind`, `data_test` with the test's `name` or the record list such as `join_coverage` with its `finding` and `join`, so a join measured against a default threshold is not read as a failed test) and `build_only` (it built and nothing checked its rows; a unit test reads fixtures, so it does not count). `unchecked_tests`, present only when there is one, lists, at most five with the rest counted under `elided`, each passing test on a model the assurance covers whose pass is not counted, with its `models` and `reason_code`, and its pass makes no model `asserted`: an Elementary test whose compiled SQL is the package's no-results query (`package_disabled` where the package's models are disabled for the target, `compiled_to_no_results` where they are not, as `collect_metrics` always is), or, with the package enabled, an anomaly test, `schema_changes`, `volume_threshold`, `metric_stability` or `execution_sla`, which judge the run against history earlier runs stored and pass where it is missing (`history_unmeasured`, whenever the package is enabled: dex does not count that history, so the code says the pass is not counted, not that the test read no rows). A failing one still counts as a failed check. dbt's own tests are never listed; on a release the fixture runs, the `*_with_context` tests are not either, and `json_schema`, `schema_changes_from_baseline` and `data_freshness_sla` are never `history_unmeasured`, though like any Elementary test they are listed where they compiled to the no-results query. Where the installed Elementary release is outside the releases the fixture runs (from the oldest to the newest, a patch above the newest included), every Elementary test, those included, whose compiled SQL is not the no-results query is `elementary_release_untested`, and `elementary_release_unknown` where Dex cannot read the release; a warning names the release read and the newest tested |
| `verification` | `ran` (and `reason` when it did not), on a `--for-plan` build `introduced` (the first five findings the plan introduced, ahead of everything else) and `by_attribution` (every finding counted as `introduced`, `unattributed` or `existing`), `finding_count` including the ones past the 50-finding cap (`findings_dropped`), `acknowledged` (how many findings the config accepts as intended, in none of the other counts; absent at zero), `by_severity`, the `top` five as `{code, identifier, severity}` (with `attribution` on a `--for-plan` build, introduced first), the `suppressed` class names, and `offered` when the sweep's scan was offered rather than run |
| `impact` | with `--verify` and a plan named, what the plan did to the models it rewrote and the unedited models below them: `ran` (and `reason_code` when nothing could be measured), `measured`, `changed` and `unchecked` counts, `top`, the changed models largest first (`model`, `role`, `rows` as `before -> after`, `keys_removed`, `keys_added`, `columns_changed` on a mart, `upstream`, `finding`, `settled`), and `unchecked_reasons` counted by code. The records are under `data.verification.impact` |
| `obligations` | the declared contracts the sweep held the build to (`join_coverage`, `parent_population`, `temporal_contracts`, `population_delta`, and the column contract's unchecked models), counted `by_status`, with the `contradicted` ones named with their `finding`, the `unchecked` ones with their `reason_code`, and a drafted population that asks which rows belong under `needs_decision`, and the models that declare no columns under `no_declared_columns`. `checked: false` when the sweep did not run. An empty `by_status` from a sweep that ran means nothing declared a contract it could hold the build to, which is not the same as every contract holding |
| `obligations.identifier_conversions`, `obligations.change_scope` | the plan's identifier conversions and change-scope entries that are not settled, on the required models. A population change `transform apply --accept-population-change` accepted is listed as `accepted` |
| `obligations.incremental_replay` | each required incremental model the plan edited, or whose declared `partitions` it added, changed or removed in YAML alone: `satisfied` when a unit test overriding `is_incremental` to true passed in this build, `contradicted` (`incremental_test_failed`) when one failed, otherwise `unchecked` with `full_refresh_only` (the build only full-refreshed it, which never runs the next incremental run) or `no_incremental_test`. A model declaring `partitions` is `satisfied` only where a window test (both `min_date` and `max_date` in its `overrides.vars`) and a watermark test (neither) both passed, otherwise `unchecked` with `no_window_test` or `no_watermark_test`. A model whose `partitions` the plan removed reads as an unpartitioned one. Absent when the plan edits no incremental model and changes no `partitions` |
| `obligations.comparison` | with `--for-plan`, each required model the plan rewrote, held to its recorded `transform compare` verdict: `equivalent` or `as_expected` is `satisfied`, `different` or `unexpected` is `contradicted`, and no verdict is `unchecked` with `not_compared` (or `compared_elsewhere` where another rewrite in the plan was compared), as is a `not_checked` verdict with its own code. A `--for-plan-file` build carries none, since verdicts are recorded on the stored plan |
| `obligations.repair` | with `--for-plan` on a plan `transform repair` drafted, per override: one `repair: satisfied` entry when every check holds, otherwise each open one of `repair_built`, `repair_tests`, `repair_cold_deps`, `repair_row_count` and `repair_conversion`, `contradicted` (with its `finding`) or `unchecked` (with its `reason_code`) |
| `refactor_comparison` | with `--for-plan`, each model the plan rewrote and any model compared on it (a downstream mart included), with its recorded `transform compare` verdict, or `not_compared` |
| `details` | where the full evidence is, in reading order |
| `elided` | every cut the budget forced, counted. Counts are never cut, and each unfinished list keeps at least one name |

A complete result (one required mart, built, its test passed, one class
suppressed):

```json
{"outcome": "validated", "process": {"success": true, "returncode": 0, "node_counts": {"pass": 1, "success": 1}},
 "change": {"plan_id": "p7c1e", "source": "for_plan"},
 "deliverables": {"coverage": "known", "required": 1, "built": {"count": 1, "names": ["fct_orders"], "elided": 0}, "...": "...", "blocked": []},
 "blockers": [], "assurance": {"basis": "required", "asserted": {"count": 1, "names": ["fct_orders"], "elided": 0}, "...": "..."},
 "verification": {"ran": true, "finding_count": 0, "suppressed": ["temporal"], "...": "..."},
 "obligations": {"checked": true, "by_status": {"satisfied": 1}, "...": "..."},
 "details": ["data.evidence", "data.verification", "data.nodes"], "elided": {}}
```

An incomplete build (300 staging models succeeded, a prerequisite errored, and
the report the plan changed was skipped):

```json
{"outcome": "failed", "process": {"success": false, "returncode": 1, "node_counts": {"error": 1, "skipped": 1, "success": 300}},
 "change": {"plan_id": "p3f9a", "source": "for_plan"},
 "deliverables": {"coverage": "known", "required": 1, "built": {"count": 0, "names": [], "elided": 0},
   "skipped": {"count": 1, "names": ["rpt_team_activity"], "elided": 0}, "...": "...",
   "blocked": [{"deliverable": "rpt_team_activity", "status": "skipped", "cause": "int_team_members"}],
   "note": "not rebuilt by this run; any relation it has in the dev target predates this run and was not verified by it"},
 "blockers": [{"node": "int_team_members", "status": "error", "message": "Runtime Error in model int_team_members: Conversion Error: ..."}],
 "verification": {"ran": false, "reason": "not requested; re-run with --verify to sweep", "...": "..."},
 "obligations": {"checked": false, "...": "..."}, "...": "..."}
```

Unknown coverage (no `--for-plan`, so the block cannot say whether the change's
deliverables were built, and nothing checked the rows of the three models that
did):

```json
{"outcome": "validated", "change": {},
 "deliverables": {"coverage": "unknown", "required": 0, "...": "...",
   "note": "no plan was named, so nothing says which nodes this build was for; pass --for-plan <id> (or --for-plan-file) to learn whether the change's deliverables were built"},
 "assurance": {"basis": "built_models", "asserted": {"count": 0, "names": [], "elided": 0},
   "build_only": {"count": 3, "names": ["stg_source_000", "stg_source_001", "stg_source_002"], "elided": 0}},
 "...": "..."}
```

`"...": "..."` marks fields left out here; the real block always carries every
field.

### `--full-refresh`

Passes dbt's `--full-refresh`, which drops and rebuilds each selected
incremental model and seed instead of adding to it. Use it after you change an
incremental model's logic: an incremental run only adds or merges new rows, so
the rows the old logic wrote stay in the dev table until the model is rebuilt.
It is not a routine build. A full rebuild scans the model's whole history.

A full refresh runs only the model's full program, never its
`{% if is_incremental() %}` branch. When the defect is in what the next
incremental run skips or duplicates, a green full refresh is not the evidence:
test the branch with the incremental unit test `transform test --scaffold`
writes, and build again without the flag. Recipe:
[incremental-repairs.md](incremental-repairs.md).

- Name the model with `--select`. With no `--select`, every incremental model
  and seed dbt's default selection reaches is rebuilt: the whole project, unless
  the project defines a default selector, which narrows it. A warning gives the
  count of what this build actually selected.
- The cost preflight compiles with `--full-refresh`, so each rebuilt incremental
  model is priced as the full rebuild that runs, not as a batch. On BigQuery its
  line is therefore not an upper bound. A model whose `full_refresh: false` keeps
  its incremental branch keeps its watermark filter too, and its line is still
  named under `data.upper_bounds`.
- `data.full_refresh` is `{requested, models, seeds, not_refreshed, success}`.
  `not_refreshed` names models whose own `full_refresh: false` config makes dbt
  ignore the flag, so their old rows stay.
- `data.evidence.invocation.full_refresh` is `true`.
- Dev target only, like every build. `--verify` also compares the rows of each
  incremental model in `data.full_refresh.models` with its driving parent, so
  `row_loss` and `row_fanout` apply to it as to a table, and the parent's count
  is in the upfront estimate. Three kinds of model keep the skip, named in
  `warnings`: an incremental model this build did not rebuild, one in
  `not_refreshed`, and a microbatch model, which rebuilds only from its `begin`.
  These are row counts, and a model with a filter or an aggregate is never
  reported for loss, so a green verification does not show the rebuilt rows are
  right: check values with `explore profile <relation> --target dev --refresh`.
- The DuckDB stale-seed rebuild above is skipped, because the build already
  rebuilds every seed it selects.

### Carrying document evidence into lineage

Build with `--for-plan-file plan.json` after applying the exported edits.
Keep `dex_node_runs.json` beside the dbt artifacts for
`explore lineage --for-plan-file plan.json`. The record links each attempted
node to the verified digest and invocation. A matching verification sweep
also lets lineage report `verified_for_plan` for models in its scope.

### Where the build writes dbt's artifacts

Every dbt invocation Dex runs on the project writes to one artifact directory,
resolved once per command by `transform.artifacts` in `.dex/config.yml`. That
covers the build, the compile that prices it, and the seed check.

- `isolated` (the default) writes to `<target-path>/dex/<dbt-version>/`, for
  example `target/dex/dbt-1.12.5/`. The project's own `target/` is never
  written. A CI image, a teammate's install or a grader running another dbt
  version therefore never trips on artifacts Dex's dbt left behind. One case
  this prevents: dbt 1.12 leaves a snapshot's compiled `.sql` path as a
  directory, and dbt 1.10 fails opening it as a file.
- `shared` writes the project's own target path, for tooling that reads
  artifacts there. Dex first refuses (`reason: guard`) when that directory holds
  a snapshot path another runtime left as a directory, or a `manifest.json` from
  a different dbt minor version. The refusal names the recovery (`dbt clean`
  with that runtime, or unset the setting). Dex deletes nothing.
- The target path resolves the way dbt resolves it: `DBT_ENGINE_TARGET_PATH`
  (dbt 1.12's spelling), then `DBT_TARGET_PATH`, then `target-path` in
  `dbt_project.yml`, then `target`. Dex cannot render a `target-path` written
  with Jinja and falls back to `target` for it; set `DBT_TARGET_PATH` to the
  rendered path so readers, and the `shared` policy, use the directory dbt
  does.
- `data.artifact_directory` names the directory the build wrote, as a
  path relative to the dbt project directory (the directory that holds
  `dbt_project.yml`), not to the repository root or the process working
  directory. `data.artifact_directory_relative_to` is `dbt_project` and
  names that base. When the artifacts sit outside the dbt project
  (for example a `DBT_TARGET_PATH` that is not under it), only the
  final directory name is published and
  `data.artifact_directory_relative_to` is `directory_name`, because
  the full path is withheld, so that label is a display name and cannot be
  joined to anything. When the base is `dbt_project`, join the label with the
  dbt project directory, not with the repository root: a project at
  `analytics/` writes `target/dex/dbt-1.12.5`, which is
  `analytics/target/dex/dbt-1.12.5` from the repository root. Readers such
  as `maintain verify`, local `explore semantic`, `transform ground` and
  `--use-project` take the newer of Dex's directory and the project's own, so
  they read a Dex build right after it, and your own `dbt parse` after that.
  A build's own `--verify` sweep reads only the directory it wrote and only its
  own invocation's run results.
- If the `run_results.json` on disk names a different dbt invocation than the
  run's own log, its nodes are dropped and the build is reported as failed, not
  successful.

### `--verify`

Sweeps the nodes this build touched with the `maintain verify` checks and
reports under `data.verification`. A green build says dbt executed; it does not
say the model holds the rows it should. An inner join written where a left join
was meant loses rows, raises nothing, and passes every uniqueness and not-null
test over the smaller result.

- `ran` is always present. When it ran, `findings` is ranked as `maintain verify`
  ranks it, `scope` names the models covered, and `suppressed` names each class
  that could not run and why.
- With `--for-plan` or `--for-plan-file`, every finding carries `attribution`
  and `attribution_basis`, and `findings` lists the `introduced` ones
  first, then `unattributed`, then `existing`, each class in its own ranking, so
  the 50-finding cap cuts inherited findings before new ones.
  `data.verification.introduced` names the introduced ones, and
  `data.verification.attribution` says what they were judged against:

  | `attribution_basis` | Means |
  |---|---|
  | `new_model` (`introduced`) | the plan created the model, so it has no history to inherit |
  | `baseline` (`introduced`) | the last `--verify` build before the plan was applied swept the model with that check running, and did not report it |
  | `baseline` (`existing`) | that build reported the same finding |
  | `lineage` (`existing`) | no edit in the plan reaches the node in the manifest's lineage |
  | `baseline_suppressed` (`unattributed`) | the baseline swept the model with that check suppressed |
  | `no_baseline` (`unattributed`) | no baseline swept the model |

  The baseline is the latest `--verify` build of the same target recorded
  before the plan's `applied_at` (its `created_at` while unapplied), kept as one fingerprint per finding (axis,
  code, model, column, join; never a count or a value) in
  `dex_verify_history.json` beside the build artifacts, ten builds deep. A check the baseline left `unchecked` on one model (a join it could not probe, a column contract it could not read) is recorded too, so a finding from it on that model is `baseline_suppressed`, not `introduced`. A
  `--for-plan-file` build has no apply time, so it attributes by lineage and new
  models only. `attribution.baseline_reason` says why there was no baseline;
  build with `--verify` before applying the next plan to give it one.
  `attribution.lineage` is `unbounded` where an edit (a macro, the project
  config, packages, a semantic YAML, a delete) can reach any model.
- With a plan named, `data.verification.impact` measures what the plan did to
  the models it rewrote and to every unedited model below them, the
  repair at staging that moves a mart nobody edited. Nothing before the plan
  survives a build, so the baseline is re-executed: each side compiles in a
  throwaway copy, the baseline with the edited files as they read before the
  plan (`baseline_sources`, recorded by `transform apply`, else the git `HEAD`
  blob whose hash the plan recorded; `baseline` says which), the proposal as
  the tree stands. The edited models, every model on the path, and the measured
  model are made ephemeral in both, so both statements read only relations the
  plan does not change, and nothing is written. Per model, nearest first and at
  most 25:

  | Field | What it says |
  |---|---|
  | `role`, `upstream` | `edited` or `descendant`, and the edited models that reach a descendant |
  | `key`, `key_source` | the declared grain (`declaration`), else a `unique` or `unique_combination_of_columns` test (`unique_test`), else an outer `GROUP BY` or `SELECT DISTINCT` of plain columns (`drafted`); none means rows only. Keys are compared as text, so a key whose type the plan changed still matches |
  | `rows` | `baseline`, `proposed`, `delta` |
  | `keys` | distinct keys per side, `kept`, `removed`, `added`, and keys held more than once per side |
  | `columns` | on a mart (`transform.marts_paths`) whose key is unique on both sides: per column, the kept keys it `changed` on, and the columns `added`, `removed` or `type_changed`; names and counts only |
  | `change`, `population`, `size` | whether anything moved, whether rows or keys did (`moved` or `kept`), and the ordering weight (largest first) |
  | `finding`, `settled_by` | `downstream_population_changed` on a descendant whose rows or keys moved (high when it lost keys or rows, medium when it only gained; it names the edit upstream and is attributed `introduced`, `measured`), unless the model's declaration records the population as an assumption naming a key `column` at `request` or `contract` tier |

  A model not measured is `status: unchecked` with a `reason_code`:
  `not_inlinable` (a snapshot, Python or package model on the way, or a
  `sql_header`), `cap`, `cost` (its own estimate is above a quarter of the
  command ceiling, or the phase did not fit the budget and is offered),
  `baseline_not_compilable`, `proposed_not_compilable`,
  `nondeterministic_expression`, `statement_failed` (the class name only),
  `not_priced`. Nothing is measured, with `ran: false` and a plan-wide
  `reason_code`, for a plan that edits a macro, the project config or packages
  (`global_edit`), a seed or snapshot (`inputs_unsynchronized`), no existing
  model (`no_rewritten_model`), one whose pre-plan SQL is neither recorded nor at
  git `HEAD` (`no_baseline_source`), or a build that failed (`build_failed`).
  On a billed connector the statements are priced with the build as
  `(downstream impact)`. `data.completion.impact` is the bounded summary.
- Findings never enter `errors` and never change the status; a pointer line in
  `warnings` names the count.
- A failed build still reports which node failed and which were skipped because
  of it, usually a faster read than the dbt log.
- It also checks what each built model declares: `unit_out_of_range`,
  `additivity_contradicted`, `population_contradicted`, the declared parent
  (`parent_population_missing`, `parent_population_unexpected`), a declared
  `history` temporal contract (`temporal_*`, with one record per contract under
  `data.verification.temporal_contracts`), a time column's `not_future`
  (`future_values`, with one record per column under
  `data.verification.not_future`), and a declared grain no `unique` test
  in the build covers (`grain_broken`, `source: declaration`). See
  declarations.md, "Checked against the built relation".
- A built model that declares no parent is measured against the one dex drafts
  for it: `data.verification.population_delta` holds one record per
  model with `orphan_keys`, `missing_parents` and `empty_rows` (rows whose
  child columns are all NULL, or zero where numeric: a sign of parents kept with
  no children, not proof, since children can sum to zero), and a `status` of `satisfied`, `needs_decision` (a
  `population_delta` finding, and `obligations.needs_decision`), `settled` (an
  assumption naming the key at `request`, `contract` or `precedent` tier),
  `not_applicable` or `unchecked`. With `--for-plan` only the plan's models are
  drafted; without, up to 25. The statements are priced with the declared facts.
  See declarations.md, "Measured against a drafted parent".
- It reads the dev namespace, and the namespaces dbt derived from it for this
  build's manifest (`<dev schema>_<name>`, where a package or a folder sets
  `+schema`), so a package parent or a joined package model built there is
  judged rather than reported unbuilt. `notes` names each one read.
- It measures the coverage of every equality join the built models write, as
  `maintain verify` does: `data.verification.join_coverage` holds one record
  per join, and `join_no_match`, `join_orphans`, `join_zero_overlap`,
  `join_field_all_null` and `join_field_newly_null` are its findings.
- With `--for-plan` or `--for-plan-file`, it holds each versioned model the
  plan touches to the manifest this build wrote, with no statement:
  `data.verification.model_versions` has one record per version (`check:
  version`, its `unique_id` and `build_status`), per default (`check: default`)
  and per consumer (`check: ref`, its `depends_on`), each `satisfied`,
  `contradicted` (`version_missing`, `version_not_built`,
  `version_file_mismatch`, `version_default_contradicted`,
  `version_ref_misresolved`) or `unchecked`, and each reaches
  `data.completion.obligations`. Deliverables name versions by label, so one
  version building never answers for another.
- With a plan carrying a `toggle`, `data.verification.toggle` judges the built
  relations' columns from metadata at the value this build gave the flag, read
  from `dbt_project.yml` or the default every read states. An empty table is
  judged the same way.
  - Built off: every model, with finding `toggle_column_present_when_off` (high).
  - Built on: every producer, with finding `toggle_column_missing_when_on` (high).
  - The other value: one record per producer, `unchecked` with
    `branch_not_built`.
  - `value_unknown` where the value could not be read.

  On an off build, a `column_missing` for a governed column that `schema.yml`
  documents is the toggle working and is not reported. Each record reaches
  `data.completion.obligations`.
- It compares each built model's columns with its `schema.yml`, using the
  detector `maintain verify` runs: `column_missing`, `column_undeclared` and
  `column_type_mismatch`. This reads metadata only, so it adds no statement and no
  estimate line. `data.verification.column_contract` says what it reached, because
  no findings over no comparison is not a clean contract:

  ```json
  {"checked": ["fct_orders"],
   "no_declared_columns": ["stg_events"],
   "unchecked": [{"model": "fct_returns", "reason_code": "not_built"}]}
  ```

  `reason_code` is `not_built` (it failed or was skipped, so any relation there is
  an earlier run's), `no_relation` (the manifest names none), `relation_not_found` (none or
  several in Dex's read scope, as with a custom schema) or `metadata_unreadable`.
  When nothing could be compared, `suppressed` names it:
  `"column_contract": "no model this build ran declares columns in schema.yml"`.
- On a billed connector the sweep's row counts are a `(row counts)` line in the
  build's estimate, the declared-fact statements a `(declared facts)` line, and
  the join coverage statements a `(join overlap probes)` line.
  A cold dev target that cannot be priced upfront is priced again after the
  build, against the reservation it already holds.

## `transform compare [plan-id] [--model <m>] [--map old=new] [--key <column>] [--accept-type <column>] [--expect <json> | --expect-file <f>] [--target dev]`

Whether a stored plan keeps one model's results, or, with `--expect`, whether it
changes them only as stated (see [below](#an-intended-change---expect)). Use it on a refactor, after
`transform plan` and before `transform apply`: `data.refactor_comparison_offer` on
the plan names the command. A green build and a matching row count do not establish
this, since a join rewrite can keep both and still change a measure.

Each verdict except `awaiting_confirmation`, `plan_applied`, `invalid_expectation`
and `dev_target_locked` is recorded on the stored plan, keyed by model, so
`transform apply` and a `transform build --for-plan` report whether each rewrite
was compared and what came back. The
latest comparison of a model replaces the earlier one. Recording moves no plan
digest: the portable document carries the edits alone.

With no plan id, `compare` uses the latest unapplied plan and names it in
`data.resolved_plan` and a `warnings` line on every verdict; an empty id is
refused.

Before compiling anything, it reads, per upstream model, the latest build that
attempted it: an ordinary build's `run_results.json` or a `--cold-deps` build's
(written apart, under `cold/`), whichever ran last, with the manifest of the
newest. A compile is not an attempt. A parent that latest attempt left `error` or
`skipped` is `inputs_unsynchronized`, naming the parent, its status and, for a
package's model, its package. Its dev relation is older than its SQL, and both
sides would read it, so a verdict would hold only for inputs the project no
longer produces. The detail names the order that clears it: the repair in a plan
of its own, applied and built (`--cold-deps` for a package's model), then this
plan compared, still unapplied. A model the plan itself rewrites is compiled
inline and not judged this way, and no run results at all changes nothing.

A verdict carries `inputs_built_by` (`invocation_id`, `generated_at`, `cold`) where
an upstream build exists (`null` where no build attempted the compared model's
upstream models; not set on `awaiting_confirmation` or `plan_applied`, which are
never recorded): the latest build among those models, so an `equivalent`
can be tied to the repaired state it read. It names one run: other inputs may
come from earlier builds, so `cold: true` does not mean every input came from a
cold build. It is recorded on the plan with the verdict.

A verdict also carries `baseline_never_built` where an input changed after the
compared model's last build: the baseline is then the current SQL on
today's inputs, a state no build wrote, and the verdict is computed against it.
It holds `model_built_at` (`null` when the latest run did not build the model)
and the evidence: `rebuilt_after`, the untouched upstream models a later run
rebuilt, and on DuckDB `row_count` (`last_build`, `baseline`), where the built
relation's exact count differs from the baseline's, which also sees a source
reloaded outside dbt. A `warnings` line says the same. It is absent otherwise,
and never set for a view. The verdict itself is unchanged: read an `unexpected`
or `different` beside it before calling it a defect of the change.

- Read `data.status`, then `data.reason_code`. `equivalent` holds for
  `data.input_scope` at `data.compared_at`, on the dev relations as they stand. Say
  that when you report it. It is not a proof for future inputs.
- `different` with `schemas_differ`: read `data.schema`. A rename is a difference
  until `--map old=new` states it. Types are compared exactly, so `INTEGER` to
  `BIGINT` is a difference too, and the rows are then not compared. If the change
  is intended, `--accept-type <column>` states it: within one family (text, exact
  numeric, float) the rows are then compared and the change is reported under
  `accepted_type_changes`. Across families it is `invalid_type_acceptance`, since a
  common type could make unequal values equal. A blank-padded `CHAR` is in no family.
- `different` with `rows_differ`: `data.multiset` counts excess rows on each side,
  so equal distinct rows with different duplicates still show. `data.keyed` adds
  keys missing, added and changed, when `--key` or the declared grain is unique on
  both sides; otherwise `keyed_reason` is `key_not_unique`.
- `not_checked` is not a pass. Fix what the code names:

| `reason_code` | What to do |
|---|---|
| `plan_applied`, `plan_stale` | plan the change again against the tree as it is |
| `baseline_not_compilable`, `proposed_not_compilable` | the model does not compile on that side; `detail` quotes a compile error, and a connection failure says to run `dbt compile` |
| `dev_target_locked` | the dev DuckDB file is locked by another open connection, so dbt could not open it to compile: another process (the duckdb CLI, a notebook), or another `DexEngine` in this process that still holds its handle. Close it (`engine.close()` on that engine) and compare again. On DuckDB, `transform build` releases the engine's handle when it finishes, with or without `--verify`; an engine that ran another command (`explore`, `transform plan`, `transform repair`, `transform test`) holds its handle until it is closed. `detail` is fixed text, with no path or PID, and the verdict is not recorded on the plan, since it says nothing about the model |
| `inputs_unsynchronized` | build the named parents on dev; one the last build left `error` or `skipped` needs its failure repaired first, in a plan of its own, applied and built (`--cold-deps` where a package owns it). A cold build counts. A plan that changes a seed or snapshot the proposed model reads (through any upstream model; one that does not read it compares as usual), or a macro or project setting that changes how an untouched parent compiles, cannot be compared, because dev holds the old rows. For a seed or snapshot, plan it on its own, apply and build it, then plan the model edits again and compare them. This plan stays uncompared: once it is applied the baseline is gone (`plan_applied`). After applying and building, a further change needs its own new, unapplied plan to compare |
| `nondeterministic_expression` | the model calls a random, uuid or current-time function, or samples, so two runs can differ on their own |
| `unsupported_type` | the named column cannot be grouped on this connector; `detail` names it and its type |
| `baseline_refused`, `proposed_refused` | before anything reaches the warehouse, that side's compiled SQL is not a single SELECT; fix the model |
| `firewall_refused` | the firewall refused the generated comparison, which can happen to a valid model, for example over a relation with no usable profile; `explore profile --target dev` the relations it names, then compare again |
| `baseline_not_executable`, `proposed_not_executable` | reading that side's output schema failed, so the warehouse would not plan it, or it returns no columns; `detail` is an exception class or a message Dex wrote, never warehouse text. Run the model on dev |
| `comparison_unreadable` | pricing or running the comparison failed, or its result could not be read as counts, or an output column uses a name the comparison reserves; `detail` is an exception class or a message Dex wrote, never warehouse text. A reserved name needs an alias; otherwise compare again, and if it persists, run the statement's model on dev |
| `invalid_mapping`, `invalid_key`, `invalid_type_acceptance`, `duplicate_output_name` | fix the flag, or give the model unique output names |
| `awaiting_confirmation` | the priced ask, as on any metered command |
| `comparison_unsupported_on_connector` | this connector has no `describe_query` |

What counts as one value is the warehouse's own grouping, measured on every
connector: NULL groups with NULL and not with `''` or `0`; NaN groups with NaN;
`-0.0` groups with `0.0`, so a change in zero's sign is not reported; `'a'` differs
from `'a '` and from `'A'` on these connectors with their default collation for
`VARCHAR`. A case-insensitive collation or a blank-padded `CHAR` column on your
warehouse applies its own equality here. Floats have no tolerance.

Column names in `--key` and `--map` match case-insensitively when that names one
column, so `--key team_id` works on Snowflake, which reports `TEAM_ID`. On ClickHouse
a joined `select t.id` builds a column named `t.id`, so a rewrite that changes the
join can report a real rename; alias the column.

The nondeterminism check knows built-in functions only. A nondeterministic UDF or
an unordered `LIMIT` can show as `different` with no real change, so compare again
if a `rows_differ` looks unexplained.

A plan with a `toggle` compiles both sides at its `on_value`, named in
`data.baseline_vars` and `data.proposed_vars`, so `equivalent` means "with the
feature on, the proposal returns today's results". The off value is
`data.toggle`'s to judge.

A plan that changes a macro, the profiles or project configuration compiles both
sides through their ancestors, and is compared when no untouched parent's SQL moved. Refused in
values-free mode.

### An intended change: `--expect`

Most repairs are meant to change rows: backfill missing days, drop archived
entities, pick up late arrivals. Compared without an expectation they read
`different`, which says nothing about whether only the intended rows moved.
`--expect '<json>'` (or `--expect-file <f>`, `-` for stdin) states the change,
and the verdict becomes `as_expected` (`matches_expected_change`) or `unexpected`
(`unexpected_change`):

```json
{"added":   "none" | "any" | {"where": "<predicate>"},
 "removed": "none" | "any" | {"where": "<predicate>"},
 "changed_columns": ["<column>", "..."],
 "key": "unchanged"}
```

A complete one, as `--expect-file` reads it:

```json
{"added": {"where": "region = 'emea'"}, "removed": "none",
 "changed_columns": ["amount"], "key": "unchanged"}
```

- Every field is optional: `added` and `removed` default to `"none"`,
  `changed_columns` to none, and `key` to `"unchanged"` (`"any"` lets the key
  stop being unique). `{"expected_change": {...}}` is accepted too.
- `added.where` is read on each added row of the proposal, `removed.where` on
  each removed row of the baseline. A predicate names output columns (either
  side's spelling of a `--map` rename) and must be a deterministic row-by-row
  condition: comparisons, `IN` over literals, `BETWEEN`, `LIKE`, `IS`, boolean
  logic, `coalesce`, casts, `lower`/`upper`/`trim`. No arithmetic, function or
  aggregate. A predicate that is NULL on a row does not match it.
- An exclusion is usually stated by a column the model does not output, so one
  subquery shape is allowed: `<column> IN (SELECT <column> FROM <relation>
  [WHERE <row predicate>])`, one relation, no join, grouping or limit.
  `ref('<model>')` names a relation either side reads. The relation is read once
  as a distinct list (profiled on demand like an input) and does not join the
  compared `input_scope`.
- With a key (`--key`, else the declared grain) unique on the baseline, the
  counts are keys: added, removed, and changed (a key on both sides whose row
  moved), each `{total, matching, unexpected}`; `columns` names each column that
  changed on how many keys and whether `changed_columns` allows it; `grain` says
  whether the key `holds` on the proposal and how many keys repeat. With no key,
  or one that repeats on the baseline, the counts are rows (excess
  multiplicity), a changed row reads as one removed and one added, and
  `changed_columns` is refused without a key.
- `findings` names each failed clause: `unexpected_added`, `unexpected_removed`,
  `unexpected_changed_column`, `grain_not_held` (a backfill that crosses days
  with another dimension repeats the day), or `schema_changed` (state a rename
  with `--map`, a type change with `--accept-type`).
- `unexpected_keys` names up to five keys per failed class (`added`, `removed`,
  `changed`): key columns only, read through the query firewall, so a key whose
  column is flagged as PII is withheld (`samples_withheld: firewall_refused`) and
  the counts stand. It is the one place `transform compare` returns values, and
  the command stays refused in values-free mode.
- An expectation that does not fit (a column that is not an output, a
  `changed_columns` naming a key column, a predicate outside the whitelist) is
  `not_checked` with `invalid_expectation` and `detail` naming the field, and is
  not recorded. Malformed JSON is refused before anything compiles.
- On a metered connector the expectation's statements (rows, keys and the key
  sample) are priced into the same single ask, as `(expected change rows)`,
  `(expected change keys)` and `(expected change key sample)`; the sample runs
  only when a class failed.
- The verdict is recorded on the plan with a digest of the expectation, and a
  `--for-plan` build reads it into `obligations.comparison`: `as_expected` is
  `satisfied` and `unexpected` is `contradicted` (`unexpected_change`).
- With no key compared, the report says `key: "unchanged"` was not judged (a
  note, and `grain.holds: null`); pass `--key` to have it checked. A key column
  whose name reads like a credential's (`token_count`) withholds the sample
  (`samples_withheld: key_name_withheld`), since the envelope refuses such a
  name.

## `transform test --scaffold <model>`

Plans a `unit_tests:` skeleton: a `given` block per `ref()`/`source()` input
carrying only the columns the model reads, typed from the cache, and an `expect:`
stub that fails until filled in.

- A `RANGE` frame with a day or week interval bound, ordered by a date or
  timestamp column of one input, gets boundary rows for that input: the current
  day, the last day the window includes, the first it excludes, and a gap a
  row-count frame would cross. The partition is held constant and the aggregated
  column is numbered 1, 10, 100, 1000. `data.window_boundaries` says what each
  date tests; you still write `expect:`.
- A window it cannot reach (an ordering expression other than a whole-day
  function of a date column, a month unit, a non-temporal column, or a
  bare-number `RANGE` bound over an arbitrary expression) is a warning with a
  reason code, and the input keeps one example row.
- The full loop, with a worked example: `${CLAUDE_SKILL_DIR}/references/test-strength.md`.

On a model whose only jinja control flow is `{% if is_incremental() %}` (with an
optional `{% else %}`), it plans two tests in the one file:

- `test_<model>`, the full build, with dbt's `is_incremental: false` override,
  which dbt requires on every unit test of an incremental model.
- `test_<model>_incremental`, with `is_incremental: true` and a `this` fixture
  written as typed SQL (`format: sql`), so it runs before the model was ever
  built. A `this` column is typed from the input column the full build passes
  through to it, then from the cached profile of the model's own relation;
  otherwise the scaffold refuses and names the `explore profile ... --target dev`
  that would type it.

`data.incremental` is `{tests, watermark}`, and absent for any other model.
`watermark` is `{column, operator, input, this_column}` where the branch compares
one column with a subquery over `{{ this }}` (`operator` as read with the column
on the left), or `null`. Where it is read, the watermark's input gets one row
before, on and after the current watermark plus one NULL, each commented with
what it probes. Where it is not, or where Dex cannot place the boundary (more
than one input reads the watermark column, or the column is text or boolean),
the input gets the single example row the full test has: read the fixture, and
add the boundary rows yourself. Recipe: [incremental-repairs.md](incremental-repairs.md).

On a model whose branch holds the partition window (the shape the plan
that declares `partitions` writes), the branch is two runs, and the scaffold
plans three tests: the two above, the watermark one passing no vars, and
`test_<model>_window`, with `overrides: vars:` passing a window at the grain
the model's `partitions` declares and, on the window column's input, a row just
before `min_date`, on it, just before `max_date` and on it, plus a NULL. It
carries a `this` input, which dbt requires on an incremental test.
`data.incremental` adds `window`: `{column, input, vars, edges}`, `edges`
`placed` or `not_placed`. Any other nesting in the branch is refused as before.

## `transform test --mutate <model> [--max-mutants <n>] [--check-equivalence|--no-check-equivalence] [--downstream|--no-downstream]`

Plants one standard analytics defect at a time in the model's compiled SQL (a
flipped boundary, a dropped or negated filter, a swapped join type, a removed
`CASE` branch, an inverted ratio, a shifted window frame, `sum` for `max`), runs
the model's own tests against each, and reports which defects nothing caught.

- A versioned model is measured one version at a time: name it `<model>.v<N>`,
  as `transform declare` does. The bare name measures the version an
  unversioned `ref()` resolves to (`latest_version`), with a warning, and
  `data.model` names the version measured; its record and its downstream
  routing are that version's alone.
- Read `data.counts`, then the survivors, listed first. Each carries `defect` (what
  would now be wrong) and `suggested_test` (the test that would catch it).
- Each survivor's `equivalence.status` says which test to suggest, and
  `suggested_test` already follows it. `distinguishable` changes the model's
  output on the dev data, so an assertion over that data would catch it today;
  these are listed first. `equivalent` produces exactly the model's rows there,
  so only a unit test fixture that reaches the case can catch it. The comparison
  is four counts, never a row. It runs on its own on DuckDB; on BigQuery or
  Snowflake it needs `--check-equivalence` and joins the same single estimate;
  other connectors report `not_checked`, which carries a `reason`.
- `score` is a ratio of two small integers over one model.
- A run that decided a mutant is recorded per model in `.dex/` (scores, counts
  and digests, never SQL or a row), named in `data.record`. `maintain coverage`
  reads it as the model's `strength`, `fresh` or `stale` against the project as
  it stands. A run that decided nothing records nothing. A refusal because the
  model has no SQL to plant a defect in is recorded without a score
  (`refused: no_mutable_sql`), so coverage reads it `untestable` until the
  model or its tests change; any other refusal records nothing.
- A window frame bound moves one step wider. An interval bound also moves one
  unit narrower, and each window mutant carries `frame`: `last_included` and
  `first_excluded` are the offsets a boundary fixture needs rows at, in `unit`.
- `data.unsupported_sites` lists the frame bounds no mutant moved, each with a
  `reason_code` (a column or expression offset, a fraction, a compound
  interval, the frame's other bound). Their boundaries are untested; say so.
- `--downstream` also runs the tests of the models that read this one, against
  each mutant (on by default on DuckDB, opt-in and priced into the same estimate
  elsewhere). A defect only those caught is `caught_downstream`, named in
  `caught_downstream_by`: it could not ship, but the model's own suite missed it,
  so `score` still counts it as a miss and `score_with_downstream` counts it as
  caught. `data.downstream` lists the routed models, the tests that ran, the ones
  excluded (a unit test on a downstream model, a test that also reads a relation
  the mutant cannot reach) and why, and a `reason` when it was off.
- `baseline.excluded` names tests already failing against the unmutated model;
  every verdict is relative to the tests that passed. It also names the
  Elementary monitoring tests kept out of every run, with status `not_run` and a
  `reason_code` (`elementary_disabled` or `elementary_history`): with the
  package installed, the copy strips its run hooks, disables its models where
  nothing else refers to them (and otherwise has dbt run the tests under its own
  test materialization, refusing where a project materialization still hands
  them to Elementary's), and keeps these tests out, so the run writes nothing to
  the dev target. A project's own test that wraps one of them is kept
  out too. A model whose only tests are these is refused, since nothing would
  measure it, and none of them counts as a test of an incremental model's full
  build. A run where a package installed outside the project (an absolute
  `packages-install-path`) declares a run hook is refused, since the copy
  cannot strip it.
- An incremental model's `{% if is_incremental() %}` branch is compiled a second
  time with the branch taken, and its own comparisons and filters are planted
  there. Only unit tests overriding `is_incremental` to true run against
  them. `data.incremental` holds the branch's `mutants`, `counts`, `score`,
  `baseline`, `tests` and `cap` share, apart from the full build's; with no such
  test every branch mutant survives and `suggested_test` names one.
- Capped at 20 mutants (`--max-mutants` narrows, never widens), sampled across
  defect classes; `cap.elided` reports the cut.
- Mutants build as ephemeral models in a throwaway copy, so nothing is written
  and no relation is created or replaced. Dev-target only. On a billed connector
  the batch is one estimate and one `--confirm`; a budget that runs out leaves
  the rest `not_run`.
- Refused for free when the model has no tests (its own, or downstream ones when
  `--downstream` is on), is a Python model, belongs to a package, or has no
  mutable SQL.

## `transform deps`

Installs or refreshes dbt packages. No confirmation needed: it writes only inside
the project and never touches the warehouse. It installs the packages the project
already declares in `packages.yml`, at the versions `package-lock.yml` pins where
the lockfile matches it (dbt resolves them again where it does not): that is
not installing or upgrading a tool, and a request not to update tools does not rule
it out.
It is the step between a plan that declares a package and a plan that uses it,
since `transform plan` installs nothing.
