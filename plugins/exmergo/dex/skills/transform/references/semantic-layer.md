# Authoring the semantic layer

What you must and must not do is in `SKILL.md`; this file is the detail of each
command and payload.

## dbt semantic models: `semantic define|update|plan`

`define` and `update` author and evolve semantic models (entities, dimensions,
measures, metrics) as plans. `define` refuses names that already exist; `update`
refuses names that do not. `plan` accepts a mix and reports the split as
`defined`, `updated`, `unchanged`, and `removed`. A semantic plan is applied like
any other, with `transform apply [plan-id]`.

### `--definitions-file`

A real project keeps its metrics in one shared file, so a whole-file
`--edits-file` payload means restating every definition you are not touching:
the diff and the `updated` list then describe the whole file, and every restated
line is a chance to corrupt a definition. Send only what changes:

```json
{"definitions": [{"kind": "metric", "content": "name: ...\n..."}]}
```

`kind` is `semantic_model` or `metric`, and `content` is that definition's YAML
body with no leading `- `. The name comes from the content, and `path` can be
omitted for anything the project already declares (the engine rewrites it where
it lives). A new definition can omit it too when every existing definition of
its kind lives in one file or, when none of that kind exists yet, the project's
only semantic file: it is added to that file, and the plan's `warnings` say so.
With no such file, or more than one, give it a `path`. Everything else in the
file, comments included, is preserved byte for byte. Use `--edits-file` to
move a definition between files or models, or empty a file, and when the engine
refuses a layout it will not splice into. On a file in dbt's latest spec, use
`semantic plan --edits-file`: `define` refuses the names the file already holds. To
remove a definition that way, send the file to `transform plan --edits-file` as
`schema_yml`, since a semantic edit refuses a file left with no semantics.

### In dbt's latest YAML spec

dbt 1.12 nests a semantic model in its model's own entry in `models:`, puts
entities and dimensions on the columns, and drops `type_params`. Write the content
in that spec and name the model beside it. It is placed as sent, never translated
from the older spelling:

```json
{"definitions": [
  {"kind": "semantic_model", "model": "customers",
   "content": "semantic_model: {enabled: true}\nagg_time_dimension: signed_up_at\ncolumns:\n  - {name: customer_id, entity: primary}\n  - {name: signed_up_at, granularity: day, dimension: {type: time}}\n"},
  {"kind": "metric", "model": "customers",
   "content": "name: customer_total\ntype: simple\nagg: count\nexpr: customer_id\n"}
]}
```

- **A simple metric needs `model`.** Any other type can leave it out, and then goes
  in the top-level `metrics:`, which suits one that reads metrics of several
  models. An update or a removal finds a metric by name and needs no `model`; for
  one in the top-level `metrics:`, leave it out, since naming a model there is
  refused as a move.
- **A `semantic_model` holds only its own keys:** `semantic_model`,
  `agg_time_dimension`, `primary_entity`, `derived_semantics`, and on a column
  `entity`, `dimension` and `granularity`. An update replaces that whole set, so a
  column you leave out is no longer an entity or a dimension. Descriptions and
  tests are never touched. Its name is the model's, or `semantic_model.name`;
  changing that name is a whole-file edit.
- **Removing a semantic model** leaves the model's entry. Remove its metrics in the
  same payload: dbt ignores metrics under a model with no `semantic_model`, and
  says nothing.
- **Write a time dimension as `dimension: {type: time}`.** Beside
  `dimension: time`, dbt drops the `granularity`; the plan warns.
- With `model`, `path` can be left out: the definition goes where that model's
  entry is. A model with no entry needs a `path`, and gets one there. A versioned
  model is refused, and so is one that no `.sql` or `.py` file builds in the project
  or an installed package, since dbt ignores semantics written on either.

Each key that changes is written in the lines you sent, with the comments on and
above it; one that does not change keeps the file's own.

Neither spelling is started in a file written wholly in the other, with one
exception: a definition under a model goes where that model's entry is, whatever
else the file holds. With no `path`, only files in a definition's own spelling are
candidates.

### Removing a definition

```json
{"definitions": [{"kind": "metric", "name": "doubled", "op": "delete"}]}
```

The name is declared (there is no content to read it from) and there is no
`content`. Nothing is removed for going unmentioned, so a removal and an edit can
share one payload. Use `update` or `plan`, not `define`. The envelope reports it
under `removed`.

If a metric still reads what you remove (its input is that metric, or a measure
of the semantic model you remove), the plan is refused naming the reader; add the
reader's own delete or update to the same payload, in any order. A removal that
empties a file's top-level blocks, with no other semantics in it, is refused too:
deleting or emptying a file is a whole-file edit, done with `transform plan --edits-file` and
`"op": "delete"`.

### Validation

Layered so a plan that validates will build:

1. MetricFlow's schemas check the shape. They describe the older spelling only,
   so what a file writes in dbt's latest spec gets a structural check and a
   warning, and layer 3 is what validates it.
2. The engine resolves every metric input. Ratio and derived metrics reference
   **metrics**, not measures; a measure becomes a metric only through
   `create_metric: true`, and the error names that fix.
3. The emitted YAML is parsed by **dbt's own parser** against a throwaway copy of
   the project. A plan that fails parse is refused, not stored. Without dbt the
   parse degrades to a warning; `--no-parse` skips it explicitly.

dbt cannot parse semantic models without a MetricFlow **time spine**. The engine
warns when one is missing and defers the parse gate until one exists.

A semantic model **derived** from a declared mart (`data.semantic_proposal`, see
[declarations.md](declarations.md#derived-semantic-model-datasemantic_proposal))
passes the same three layers before it is offered or added to a plan. Its parse
is never skipped: not by `--no-parse`, and not for a missing time spine, which
the throwaway copy alone borrows so dbt can parse it.

A `cumulative` metric that omits `cumulative_type_params.period_agg` (in dbt's
latest spec, `period_agg` on the metric) plans with a warning. MetricFlow
defaults it to `first`, so at week or month grain the metric reports each
period's first day. Set `period_agg: last` for a running total.

A metric can carry a declared limit under `config.meta.dex.limit`, which
`maintain verify` holds its live value to. How to write one in every layer:
[declarations.md](declarations.md#a-limit-on-a-metric).

## Native Apache Ossie: `semantic ossie define|update|plan`

Pass `--edits-file <path|->` with whole documents whose paths are listed in
`semantic.ossie.files`. The command implies the `semantic_document` kind,
validates the complete prospective layer (your edits overlaid on the other
configured documents), and writes the accepted bytes exactly when the plan is
applied. This is a semantic-layer write surface; it does not make Ossie the
transformation project.

- Namespace guards match the dbt ones: `define` refuses a semantic-model name the
  layer already has, `update` one it does not, and `plan` accepts both. Neither
  removes a model. A configured file may be absent before `define`, so a new
  document is planned once its path is committed to config.
- There is no external parser to gate on. Dex checks the document's structure
  against the Ossie schema it pins (needs `[ossie]`), its internal consistency,
  and each SQL expression's syntax through the dialect engine (needs `[sql]`,
  which every connector extra carries). Without `[sql]` the third layer degrades
  to a named skipped-validation note, never a silent pass.
- References are checked against the exploration cache, opening no connection. A
  source relation the cached inventory positively lacks, or a column absent from
  a relation the cache profiled, refuses and stores no plan. Anything the cache
  cannot speak to is a named note instead: an unprofiled relation, a computed or
  non-SQL expression, a quoted identifier, a query-backed source.
- An unknown key is refused as incompatible with the pinned schema: it may be a
  typo or written for a newer Ossie draft. The diagnostic names the pinned spec
  version.
- A document is one semantic model, flat at its root: `version`, `name`,
  `datasets`, `relationships`, `metrics`. The earlier wrapped `semantic_model:
  [...]` shape is refused (`wrapped_document`) with the migration named: lift the
  model to the root, one document per model, each listed in
  `semantic.ossie.files`.
- Keys (`primary_key`, `unique_keys`) and a relationship's `from_columns` and
  `to_columns` name **fields** of the dataset, never source columns; one that
  names no declared field is refused. A field's expression is what names the
  column, so a field `customer_id` defined as `o_custkey` is a key on
  `o_custkey`. Write a portable expression as `sql:` (`OSSIE_SQL_2026`); any
  other dialect token is accepted and kept, and only the SQL ones are read.
- `declarations` may ride beside (or instead of) `edits`: each annotates a
  dataset the layer or the payload defines. Grain goes to `primary_key` on the
  fields exposing the grain columns (refused by name where none does), a declared
  aggregation becomes a dataset metric `<field>_<agg>`, a foreign key a
  relationship to the parent's field, and population, assumptions, unit, NULL
  rule and additivity go to `ai_context`. Only that dataset is rewritten. The
  mapping: [declarations.md](declarations.md#ossie-semanticvendor-ossie).
- On apply, Dex does not re-serialize the document, so comments, key order,
  quoting, and whitespace survive, and a configured document the payload did not
  mention is untouched. A target file that changed after planning refuses the
  whole apply unless the overwrite is confirmed deliberately.

A worked end-to-end example on a local warehouse, for a human reader:
<https://github.com/exmergo/dex/blob/main/references/ossie-walkthrough.md>.

## Cube models: `semantic cube define|update|plan`

Under `semantic.vendor: cube`, the configured Cube YAML files are the semantic
layer. Author them with
`semantic cube define|update|plan <intent> --edits-file <path|->`; never
generate them with `cube_dbt` or convert them from another format. The wrapper installs the `[cube]` extra (the dialect engine) for it.

- Each edit is one **whole plain-YAML file**, keyed exactly as
  `semantic.cube.files` lists it, relative to the repository root, and written
  byte-for-byte. Restate every cube and view the file holds; one you leave out is
  removed (and named in a warning; `define` refuses it).
- Only the listed `.yml`/`.yaml` files are writable. A path off the list, a `.js`
  model, `globals.py`, `cube.py`/`cube.js`, a file that is a Jinja template on
  disk, and content carrying Jinja or `extends` are refused by name. To add a
  file, propose `dex config set semantic.cube.files '[..., <path>]'` first (the
  user confirms the diff).
- The whole set is validated by Dex's port of Cube's model rules: unique names
  across cubes and views, join targets and `{member}` references resolving, view
  `join_path`s following declared joins, one join between a pair of cubes (give a
  second an `alias`), and no key Cube does not declare in a file you write. Every
  refusal names `file: element: [rule]`; fix that element and re-plan.
- A `[fan_out]` warning means a cube on the one side of a join sums or counts with
  no `primary_key`: declare the key dimension rather than ignoring it.
- The envelope classifies each cube and view in the edited files as `defined`,
  `updated` or `unchanged`. `define` refuses an existing name, `update` a new one.
- A file changed after planning makes `transform apply` refuse the plan; remake
  it with `semantic cube plan` against the files as they are.

**A declared mart derives its cube.** Under `vendor: cube`, `transform plan` on a
declared mart proposes `<dir>/<mart>.yml` beside the configured files
(`primary_key` on the grain dimensions, joins from foreign keys, measures named
after their column from declared aggregations, population and units in
`meta.dex`), stored as a second plan when that path is already in
`semantic.cube.files`. `semantic cube define|update|plan` also take
`declarations`, which annotate a cube the payload or the layer defines, rewriting
only that cube's entry. See [declarations.md](declarations.md#cube-semanticvendor-cube).

## Snowflake Semantic Views: `semantic snowflake define|update|plan`

Under `semantic.vendor: snowflake`, the configured Semantic View YAML files are
the semantic layer. Author them with
`semantic snowflake define|update|plan <intent> --edits-file <path|->`. The
wrapper installs the `[semantic-views]` extra (the dialect engine) for it. Dex
never deploys a view: checking it with
`SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML('<database>.<schema>', $$ <file> $$, TRUE)`
and creating it are the author's steps, outside Dex, and no authoring command
opens a Snowflake connection.

- Each edit is one **whole Semantic View YAML document** (what the procedure
  takes), keyed exactly as `semantic.snowflake.files` lists it and written
  byte-for-byte, keeping the file's mode. A view is named by its own `name`.
- Only the listed files are writable. A path off the list, a `.sql` file (the
  `CREATE SEMANTIC VIEW` DDL) and another suffix are refused by name, and so is a
  delete. To add a view, propose `dex config set semantic.snowflake.files '[...,
  <path>]'` first (the user confirms the diff).
- The whole set is validated by Dex's port of Snowflake's rules, and every error
  anywhere refuses the plan. Writing is stricter than reading: an unknown key,
  `access_modifier` on a dimension (Snowflake keeps it private, hiding it from
  every query) and `unresolved_member` refuse it. `unresolved_member` is a read
  qualified with its own table that names no member (`SUM(orders.total_price)`
  where `total_price` is not declared): declare the fact, or write the base
  column unqualified. Every refusal names `file: element: [rule]`; fix that
  element and re-plan.
- The envelope classifies each logical table (`view.table`) and derived metric
  (`view.metric`) as `defined`, `updated` or `unchanged` (reformatting is
  `unchanged`); a change only to relationships or the view's own keys lists the
  view itself as `updated`. `define` refuses an existing view and a removal,
  `update` a new view. A file changed after planning makes `transform apply`
  refuse the plan; remake it with `semantic snowflake plan`.

**A declared mart derives its logical table.** Under `vendor: snowflake`,
`transform plan` on a declared mart builds a logical table (the mart as
`base_table`, the grain as `primary_key`, dimensions, time dimensions, facts and
metrics from the roles and aggregations, a relationship per foreign key to a
parent table keyed on that column) and splices it into the configured file that
holds the tables its foreign keys reference, as a second plan beside the mart's.
Where none does, it is a view of its own, `<dir>/<mart>.yaml`, proposed with the
`dex config set` that adopts it. `base_table` needs the database and schema, so
build or compile the project (or give a sibling model a logical table) before
planning a mart. `semantic snowflake define|update|plan` also take
`declarations`, which annotate the table they name, splicing only what changes.
See [declarations.md](declarations.md#snowflake-semantic-views-semanticvendor-snowflake).

## Databricks Metric Views: `semantic databricks define|update|plan`

Under `semantic.vendor: databricks`, the configured Metric View YAML files are the
semantic layer. Author them with
`semantic databricks define|update|plan <intent> --edits-file <path|->`. The
wrapper installs the `[metric-views]` extra (the dialect engine) for it. Dex
never deploys a view: `CREATE VIEW ... WITH METRICS` is the author's step, outside
Dex, and no authoring command opens a workspace connection.

- Each edit is one **whole Metric View YAML body** (what `CREATE VIEW ... WITH
  METRICS LANGUAGE YAML` holds between its `$$` delimiters), keyed exactly as
  `semantic.databricks.files` lists it and written byte-for-byte. A file is one
  view, named after its stem.
- Only the listed files are writable. A path off the list, a `.sql` file, another
  suffix and a stem another file already names are refused by name. To add a
  view, propose `dex config set semantic.databricks.files '[..., <path>]'` first
  (the user confirms the diff).
- The whole set is validated by Dex's port of the Metric View YAML 1.1 rules.
  Writing is stricter than reading: an unknown key (`rely` included) and a view
  writing both `fields` and `dimensions` refuse the plan, because Databricks
  refuses the first on `CREATE VIEW` and silently drops `fields` for the second.
  Every refusal names `file: element: [rule]`; fix that element and re-plan.
- Never write the YAML with a YAML 1.1 library (PyYAML's `safe_dump` of a parsed
  view): it turns a join's `on:` into `true:`, which is refused naming `on:`.
  Write the text, or read and write with YAML 1.2.
- The envelope classifies each view as `defined`, `updated` or `unchanged`
  (reformatting is `unchanged`). `define` refuses an existing view, `update` a new
  one. A file changed after planning makes `transform apply` refuse the plan;
  remake it with `semantic databricks plan`.

**A declared mart derives its Metric View.** Under `vendor: databricks`,
`transform plan` on a declared mart proposes `<dir>/<mart>.yaml` beside the
configured files: the mart as `source`, every non-measure role as a field (a date
or timestamp column with `format: {type: date|date_time}`), declared aggregations
as measures `<column>_<agg>`, each foreign key a `many_to_one` join with
`rely.at_most_one_match` only where the parent declares that column as its grain,
and the description plus the population sentence as the view's `comment`. It is
stored as a second plan when the path is already in `semantic.databricks.files`.
A Metric View has no metadata key, so the NULL rule, additivity, assumptions and
grain are named under `not_carried` rather than written. `semantic databricks
define|update|plan` also take `declarations`, which annotate the view they name,
splicing only what changes. See
[declarations.md](declarations.md#databricks-metric-views-semanticvendor-databricks).

**The Ossie bridge: one layer from the other.**
`semantic databricks define|update|plan --from-ossie <file>` proposes a whole view
from an Apache Ossie document. Under `semantic.vendor: ossie`,
`semantic ossie define|update|plan --from-metric-view <file>` proposes a whole
Ossie document from a Metric View file. The source file is only read and needs no configuration. Both go through
Dex's port of the apache/ossie-converters `databricks` spoke.

- **Read the notices before applying.** Every entry of `data.bridge.conversions`
  (one per file) has its own `notices`, listing everything dropped or rewritten
  for that file; read and relay them for every entry, not only the first. Each notice is `origin: converter` (the
  converter's own words: `datatype`, `is_time`, object `ai_context` members,
  synonyms past ten, diamond and one-to-many drops) or `origin: dex` (a
  `key_only` field added for a join column, a field resolved to its column,
  `expression.sql` read, a dataset metric exported or dropped). Relay the dropped
  ones; they are not carried into the target.
- **`--fact <dataset>`** names the dataset a view is on when the Ossie graph has
  several roots (the refusal says so). **`--name <model>`** names the imported
  model and its fact dataset (default: the source table's name).
  **`--dataset-metrics`** writes each measure that reads only the fact source as
  a dataset-scoped metric. **`--into <path>`** places the output.
- **Several files at once.** Each flag takes several files. Use this when several
  new paths are configured: the layer validates every configured file together,
  so they can only be authored together.
- **Each entry's `status` says where it went.** `included`: its output is a
  configured file and is in the stored plan (`data.plan_id`), for
  `transform apply`. `proposed`: its output is not configured, no plan writes it,
  and the document is in that entry's own `content`. A batch can hold both: then
  `data.plan_id` is set for the included ones, and `data.bridge.next` names the
  `dex config set` that adopts the proposed paths (the user confirms it) and the
  command to run again. With none included, `data.plan_id` is `null`.
- **A refusal** names the converter's kind and reason (a cross or non-equi join,
  a cyclic graph, mixed cardinalities in one branch). Fix the source, or author
  the target by hand with `--edits-file`.

Every adaptation and difference from the converter is in
<https://github.com/exmergo/dex/blob/main/references/databricks-metric-views-compatibility.md#the-ossie-bridge>.

## SLayer models: `semantic slayer define|update|plan`

Under `semantic.vendor: slayer`, the configured SLayer model files are the
semantic layer and Dex authors them directly. Do not generate them with
`slayer import-dbt`: it is one-way and drops custom schemas and aliases. SLayer
sits beside a dbt project the way Ossie does: `transform plan` still authors the
models, and SLayer is the repository's one semantic layer.

### Config and the extra

```yaml
semantic:
  vendor: slayer
  slayer:
    base_dir: semantics/slayer          # SLayer's storage root, in the repository
    models:
      - models/warehouse/orders.yaml    # models/<data_source>/<name>.yaml
      - models/warehouse/customers.yaml
```

Read it with `dex config get semantic`, and change it with `dex config set`
(the user confirms the diff). The `[slayer]` extra pins one exact SLayer
release. The wrapper installs it for `semantic slayer` always, and, where the
vendor is `slayer`, for `transform apply` and every command that reads the
layer. A command that needs it and runs without it refuses with
`reason: prerequisite` and names the install: relay that line.

### The payload and the write surface

Pass `--edits-file <path|->` with whole model files; `kind` may be omitted
because the command implies `semantic_document`. Each `path` is written exactly
as `semantic.slayer.models` lists it, relative to `semantic.slayer.base_dir`:

```json
{"edits": [{"path": "models/warehouse/orders.yaml", "content": "<the whole model file>"}]}
```

- **The write surface is the configured list.** A datasource file (it carries
  connection credentials), `priority.yaml`, SLayer's search index or memories,
  an unconfigured model, a path outside the storage root, and a configured model
  symlinked anywhere but the storage root's `models/` are refused. To add a
  model, propose its path with `dex config set semantic.slayer.models ...` (the
  whole list), then `define` it: a configured file may be absent until then.
- `define` refuses an existing model, `update` a new one, `plan` takes both and
  reports them under `defined` and `updated`. Nothing here removes a model or a
  file, and rename/remove propagation and warehouse grounding are dbt-only.
- `transform apply` writes your bytes exactly, all files or none.

### What validation catches

The whole prospective set (your edits over the other configured models) is
validated with the pinned release's own `SlayerModel`, with no warehouse
connection and no SLayer storage opened. Every refusal names the file and the
element (`columns['order id'].name`, `joins[0].target_model`): fix exactly that
and re-plan.

- **The format version.** Write the pinned release's current `version` (the
  refusal names it). A lower one is refused, because SLayer would rewrite the
  file on its next save; a newer one is refused rather than read best-effort; a
  file with no `version` reads as version 1 and is stale.
- **The path.** The file sits at `models/<data_source>/<name>.yaml`, and its
  `name` and `data_source` agree with that path.
- **The set.** Names are unique; every join's `target_model` is a model in the
  set, and every join pair names a column both sides declare.
- **An edited model's own references.** `default_time_dimension` names one of
  its columns, and each saved measure's formula parses with SLayer's parser
  (another saved measure may be named bare). Without the `[sql]` extra the
  formula check is skipped with a named note.
- **An edited model's keys.** Every key, at every level (model, column and its
  `format`, saved measure, aggregation and its `params`, join), is a field the
  pinned release declares there. SLayer itself ignores any other key, so it
  would be written byte for byte and do nothing; Dex refuses it as
  `[unknown_key]`, naming the file, the element (`measures['revenue'].agg`) and
  the pinned release. Where the key is a MetricFlow habit (`entities`, `agg`,
  `agg_time_dimension`, `expr`, `create_metric`, ...), the refusal says what
  SLayer uses instead. Remove the key; there is no spelling of it that SLayer
  reads. A model the plan does not edit is only warned about, the way the
  reader warns. Every declared field is accepted, `meta` and the values SLayer
  caches on a column (`sampled`, `sampled_values`, `distinct_count`) included.

The refusal is a backstop, not a guide: the gaps below are what to write
instead.

**A declared mart derives its SLayer model.** Under `vendor: slayer`,
`transform plan` on a declared mart proposes `models/<data_source>/<mart>.yaml`
(primary key from the grain, joins from foreign keys, saved measures
`<column>_<agg>` from declared aggregations, population and units in `meta.dex`),
stored as a second plan when that path is already under `semantic.slayer.models`.
`semantic slayer define|update|plan` also take `declarations`, which annotate a
model the payload or the layer defines. See
[declarations.md](declarations.md#slayer-semanticvendor-slayer).

### What SLayer does not declare

Dex's catalog is shaped by MetricFlow; SLayer is not. Do not carry MetricFlow
habits into a SLayer file:

- **No entities.** Keys are columns flagged `primary_key: true` (several make one
  composite key) or `unique: true`; joins are `joins:` entries with
  `target_model`, `join_pairs` and, ideally, `cardinality` (`many_to_one`,
  `one_to_one`, `one_to_many`, `many_to_many`). A join with no `cardinality` is
  one `maintain grain` cannot check, so declare it when you know it.
- **No measures in MetricFlow's sense, and no aggregation on a saved measure.**
  A saved measure is `name` plus a `formula` that carries its own aggregation
  (`amount:sum`, `*:count`). There is no `agg`, `expr` or `create_metric`.
- **No per-measure time dimension.** Only the model's `default_time_dimension`,
  which every saved measure on that model is bucketed by.
- **No `model_ref`, label, or primary entity on a model.** A model sits on the
  warehouse relation `sql_table` names; write it fully qualified for the
  connector, or Dex can resolve no relation for it. A model backed by `sql` or
  `source_queries` has none either, and the schema axis skips it.

`explore semantic list` declares the same gaps in `unavailable`. Read it rather
than inferring an element kind from an empty list.

### When SLayer tooling wrote the file

**Dex owns the configured model files; SLayer tooling must not write them.**
`slayer serve`, `slayer ingest`, `slayer validate-models --persist-cardinality`
and a storage migration on open all rewrite model files. If one did after you
planned, apply refuses with a conflict that says so. Tell the user what
happened, then remake the plan against the current files with
`semantic slayer plan`. Use `--confirm` only if the user wants SLayer's change
overwritten.

A model file left in an older format (by hand, or by an older SLayer) is
refused by every reader, and `maintain` reports its definitions as removed. The
repair is `semantic slayer update` with the whole file rewritten in the current
`version`.
