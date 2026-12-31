# Repairing an incremental model so the next run is right

An incremental model is two programs in one file. The full build selects every
row; the incremental run selects only the rows inside its `{% if is_incremental() %}`
branch and adds or merges them into what earlier runs loaded. A first build and
every `--full-refresh` run only the full program (a model with `full_refresh: false`
is not rebuilt at all; see section 3). So a full refresh that matches
the source row for row says nothing about the next incremental run, and a defect
in the branch (rows it skips, rows it loads twice) is still there afterwards.

Treat a request about rows that "never show up after the nightly run", "go
missing on incremental runs" or "appear twice" as a request about the incremental
program, and do not call it done on full-refresh evidence alone.

## 0. Read both programs before choosing a repair

Read the model's SQL and config, and write down:

| Fact | Where it is | Why it matters |
|---|---|---|
| Materialization and `incremental_strategy` | The model's `config()` or `dbt_project.yml` | `append` inserts every selected row; `merge` and `delete+insert` replace rows by `unique_key`. A strategy the adapter lacks fails at run time |
| `unique_key` | The same config | Without one, any row the branch selects twice is duplicated |
| The watermark comparison | The `is_incremental()` branch, usually `col > (select max(col) from {{ this }})` | `>` skips every row that arrives later with the current maximum value. `>=` keeps them but selects already-loaded rows again |
| What the bound does on an empty target | The same subquery | `max()` over no rows is NULL, and `col > NULL` is never true: an incremental run into an empty table loads nothing |
| Rows whose watermark column is NULL | Profile the source | No comparison with NULL is true, so only a full build ever loads them |
| `full_refresh: false` | The model's config | A `--full-refresh` leaves this model as it is |

`dex transform test --scaffold <model>` reports what it read as
`data.incremental.watermark` (`column`, `operator`, `input`, `this_column`). It is
`null` where no single comparison with a subquery over `{{ this }}` was found, and
then you read the branch yourself.

Measure what the data says with aggregates, never rows:

```bash
dex explore profile <dev namespace>.<model> --target dev --refresh --columns all
dex explore query "select max(<col>) as source_max, count(*) as rows from <source>"
dex explore query "select count(*) as on_watermark from <source> where <col> = <watermark>"
```

The profile gives the built model's `row_count`, whether the key is still a
candidate key (a repeated key drops out of `candidate_keys` and shows in
`data_quality`), and the watermark column's `max_value`: the target's watermark,
which is the bound the next run starts from. `explore query` reads the source; it
does not reach a dev relation outside the source allowlist, so take the model's
figures from the profile.

The source maximum is not the target watermark. They agree only when the target
has loaded every source row; where the strict run already missed rows, the source
maximum can be later. Count the rows on the target's watermark. Where it cannot be
read (values-free mode withholds `max_value`), count on the source maximum and
report the boundary as unresolved, naming the source maximum as what you used.
Under `>`, every row that arrives after the run that set the watermark, with the
watermark's value, is skipped forever.

## 1. Choose the repair

| Defect | Repair | What it needs |
|---|---|---|
| Rows arriving with the current maximum value are skipped | `>=` instead of `>` | A `unique_key` with `merge` or `delete+insert`, otherwise every row on the watermark loads twice |
| Rows arriving with an earlier value (late data) are skipped | A lookback: `col >= (select max(col) from {{ this }}) - <window>` | A `unique_key`, and a stated window. Rows older than the window still need a full refresh |
| An empty target loads nothing | `coalesce((select max(col) from {{ this }}), <lowest value>)` | A literal of the column's type |
| Rows load twice | A strategy that replaces rows already in the target: `merge` or `delete+insert` on a `unique_key`, or deduplication that reads the target as well as the batch | The key the grain declares. A `unique_key` under `append`, or deduplication within the selected batch alone, still inserts a row the target already holds |
| Rows with a NULL watermark never load incrementally | A policy: keep them for the full build only, coalesce to another timestamp, or exclude them | An assumption saying which |

Record each choice that changes which rows exist as an `assumptions` entry with its
evidence tier, including the horizon: "rows arriving with a value at or after the
current watermark load on the next run; rows older than that need a full refresh"
is a horizon. A lookback of three days is another. Never promise that arbitrary
backfill is handled.

## 2. Prove the incremental program with a unit test

```bash
dex transform test --scaffold <model>
```

On a model with an `is_incremental()` branch, this plans two dbt unit tests in one
file:

- `test_<model>`: the full build, with dbt's `is_incremental: false` override (dbt
  refuses a unit test on an incremental model that leaves the override out).
- `test_<model>_incremental`: `is_incremental: true` and a `this` fixture standing
  for what earlier runs loaded. Where the watermark was read, the watermark's input
  has one row before, on and after the current watermark plus one NULL, each with a
  comment naming what it probes. `this` is typed SQL (`format: sql`), so the test
  runs on a dev target where the model was never built.

Both `expect:` blocks are empty stubs that fail until you fill them in. For the
incremental test, expect the rows this run inserts or merges, not the whole table:
with `>=`, the rows on and after the watermark; with `>`, only the row after it.
Add rows for what the request is about, such as a key already in `this`: the test
then shows whether the branch selects that row again. It does not run the
warehouse's merge, so whether a selected row is merged rather than duplicated
needs the build evidence in section 3. Then plan and apply the test with the
repair, and build:

```bash
dex transform apply <plan-id>
dex transform build --target dev --verify --for-plan <plan-id>
```

The unit tests run inside the build, so a failing incremental test fails the
build: `data.completion.blockers[].message` carries dbt's diff of actual against
expected. `dex transform test --mutate <model>` measures the tests against the
full program only: it plants defects in the SQL a full build compiles, which has
no `is_incremental()` branch, so it never flips the watermark comparison. The
boundary rows in the incremental test are what pin that comparison.

## 3. Rebuild the history, then run the incremental program

1. `dex transform build --target dev --select <model> --full-refresh --verify`
   rewrites what the old logic loaded. It is evidence about the full program only,
   and `obligations.incremental_replay` reads `full_refresh_only` unless the
   incremental unit test passed in the same build.
   Read `data.full_refresh.not_refreshed` first: a model listed there has
   `full_refresh: false`, so dbt ran it incrementally and kept what the old logic
   wrote. Its history is not repaired; report that part incomplete, or change the
   config in a plan if the request allows it.
2. Build again without `--full-refresh`. Nothing new arrived, so the second run has
   to change nothing: the row count holds and no key repeats. A declared grain (a
   `unique` test or `"grain"` in the declaration) makes `--verify` count the
   duplicates; `maintain verify` skips the row-population comparison for an
   incremental model, so the grain is the check that applies.
3. Where the project owns the input (a seed it loads), a second batch is fair
   evidence: change the seed in a plan, build without `--full-refresh`, and check
   the rows on the watermark arrived and nothing repeated.

## 4. What each piece of evidence shows

| Evidence | Shows | Does not show |
|---|---|---|
| A green `--full-refresh` build, row parity with the source | The full refresh holds the same row population as today's source, for a model not in `not_refreshed` | That the values are right (check them with `explore profile`), or anything about the next incremental run |
| The incremental unit test passing | The branch selects the rows the expectation names, for the fixture's boundary cases | That the strategy merges correctly in the warehouse |
| A second plain build changing nothing, grain held | Re-running the branch on loaded data duplicates nothing | That new rows on the watermark are picked up |
| A second batch through a project-owned input | The whole incremental path on real data | Late rows outside the stated horizon |

Report which of these you have. A repair backed only by the first row is incomplete.

A `--for-plan` build says which you have for each incremental model the plan
edited, under `data.completion.obligations.incremental_replay`:
`satisfied` when a unit test overriding `is_incremental` to true passed in that
build, `contradicted` (`incremental_test_failed`) when it failed, and otherwise
`unchecked` with `full_refresh_only` (the build only full-refreshed the model) or
`no_incremental_test`. The outcome stays `validated` either way, since an
obligation is listed, never a status; an `unchecked` entry is the repair still
owing its proof. A unit test runs in a build that selects its model, so build
with the test in the selection (a plain `--select <model>` includes it).

## 4a. A partitioned model: three programs

A model declaring `partitions` carries the partition window in its branch
(see `declarations.md`): a run passed `min_date` and `max_date` filters on the
window, a run passed neither takes the watermark. That is three programs, the
full build, one partition's window and the watermark, and
`dex transform test --scaffold <model>` writes a test of each:

- `test_<model>`, `is_incremental: false`, the full build;
- `test_<model>_incremental`, `is_incremental: true` and no vars, the
  watermark, with its boundary rows as above;
- `test_<model>_window`, `is_incremental: true` and `overrides: vars:` passing a
  window (`2024-01-02` to `2024-01-03` at a day grain, `03:00:00` to
  `04:00:00` that day at an hour grain), with a row just before `min_date`, one
  on it, one just before `max_date` and one on it (a second apart on a
  timestamp, a day on a date), plus a NULL. dbt refuses an incremental unit
  test without a `this` input, so it carries one even where the window arm
  reads none. Its `expect` is the window's rows: the one on `min_date` and the
  one just before `max_date`.

`data.incremental.window` names the column, its input, the vars and whether the
edge rows were `placed` (on a date or timestamp column) or `not_placed`. Any
other nesting in the branch is refused, as before.

For a partitioned model `obligations.incremental_replay` reads a unit test by
its `overrides.vars`: both window vars set is a window test, neither is a
watermark test, and only one is neither run (a run with one var takes the
watermark arm, but the test is not counted as either). A var the test does not
override is the project's, as dbt reads it: where `dbt_project.yml` sets both,
a test that says nothing runs the window arm, so the scaffold's watermark test
states `min_date: null` and `max_date: null`. It is `satisfied` only
where a window test and a watermark test both passed in the build,
`contradicted` where any incremental test failed, and otherwise `unchecked`
with `no_window_test` or `no_watermark_test` (`full_refresh_only` where the
build ran none and full-refreshed the model). Other models read as above.

The obligation follows the declaration, not only the SQL: a plan that adds,
changes or removes a model's `partitions` owes it even where it writes no SQL,
because the model already reads both window vars and only its YAML changes.
A removed `partitions` reads as an unpartitioned model. A YAML edit that leaves
`partitions` as they were owes nothing. The plan records these models from the
files it pins. For a plan document, or a stored plan that did not record them,
the build reads each YAML file's state before the plan from the file itself
while the plan is unapplied, else from git `HEAD`, wherever that text matches
the preimage the plan recorded. Where neither does, every model the plan's YAML
names is listed, since a removal cannot be told from no `partitions` at all,
and a deleted YAML file adds every model left with no YAML entry. The
obligation is listed even where the plan's other edits require other models.

`transform test --mutate` compiles each mutant with the project's own vars, so
the window arm compiles out of every mutant: it plants defects in the watermark
arm only, and the window test is the only check of the window.

## 5. A source the project does not own

Never insert, update or delete rows in a loader's source to manufacture a second
batch, through `explore query`, a raw database client or a hand-edited database
file. Dex is read-only against data. The unit test is the evidence available
there; say that no real second batch was run, and state the horizon the repair
supports.
