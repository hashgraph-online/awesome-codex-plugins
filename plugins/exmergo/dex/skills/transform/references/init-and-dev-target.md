# Bootstrapping a project and preparing the dev target

What you must and must not do is in `SKILL.md`; this file is the per-connector
detail.

## Complete setup with `init`

Use `init` through this skill's `scripts/run.py` wrapper for complete onboarding.
`init <name> --connector <c>` creates a dbt-backed Dex project.
`init <name> --mode demo` adds the local seeded DuckDB warehouse.
`init --mode adopt` adopts existing dbt without replacing its configuration or
profiles, and `init --mode explore` configures exploration without creating dbt.
A standalone semantic
setup is preserved. When several projects exist, select `--project-dir <path>`.

The repository root holds `.dex/`, the README, and agent instructions. Named dbt
projects live below it; `.` or `--in-place` uses the root. Existing configuration
changes require the returned diff to be confirmed. Reruns preserve authored
content and update only managed README/procedure sections. Initialization verifies
the connection, reports `data.readiness`, and names missing inputs and recovery
steps. It never explores data, builds models, or answers spending questions.
Installing skills does not necessarily install a `dex` executable.

### The Elementary package

`init` reads whether the selected project declares and installs the Elementary
package (`elementary-data/elementary`), from the repository alone, and reports it
under `data.elementary` with what it did about it (`install`):

- **A project `init` creates** (`--mode new` or `demo`) declares the package in
  `packages.yml` and configures it in `dbt_project.yml`, shown in init's own diff
  (`written`).
- **A project `init` adopts** without the package gets the same two edits as a
  stored `transform` plan (`planned`, with `plan_id` and `plan_diffs`). Init writes
  neither file: review the diff and run `transform apply <plan_id>`. A rerun reports
  the same unapplied plan rather than storing another. The plan is stored without
  dbt's parse, because dbt refuses to parse a project declaring a package that is
  not installed yet.
- **A project that already declares it** gets its release reported and nothing
  offered (`present`); `transform deps` where it is declared and not installed.
- `--no-elementary`, or "no" to the terminal question on an existing project,
  leaves the package out (`declined`). A file written in a form an in-place edit
  would reformat (a flow-style `packages:` list, say) offers nothing and says why
  (`not_offered`).

The two edits:

```yaml
# packages.yml (or the dependencies.yml that declares the project's packages)
packages:
  - package: elementary-data/elementary
    version: 0.26.1

# dbt_project.yml
models:
  elementary:
    +schema: "elementary"
    +enabled: "{{ target.name != 'dev' }}"
vars:
  test_sample_row_count: 0
```

The pin is the newest release the Elementary fixture runs, and above 0.20.0, the
first release that honours the per-test sample flag rendered tests carry.
`test_sample_row_count: 0` turns sampling off for every test in the project.
`+enabled` names the dev target the project builds on (`dbt_target`), so a dev
build runs none of the package's models or hooks and every other target runs it.
A second development target, such as a CI target, runs the package too until you
widen the condition by hand (`target.name not in ['dev', 'ci']`).

Dex builds only on dev, so production is yours: after `transform deps` installs
the package locally, run these once where production runs, to create the
package's tables:

```bash
dbt deps
dbt run --select elementary --target <production target>
```

From then on its hooks run on every production run and upload results, which is
work those runs did not do before. `init`'s `next_steps` list these commands.

## Legacy `transform init "<name>" --connector <c>`

The engine renders the whole skeleton (`dbt_project.yml`, `models/staging/` and
`models/marts/`, a `profiles.yml` with a single `dev` target and no secrets) and
records `connector`, `dbt_project_dir`, and `dbt_target: dev` in
`.dex/config.yml`. Init never assumes a connector: it errors rather than
defaulting, and a `connector:` already committed in `.dex/config.yml` also
counts. Init refuses if any dbt project already exists.

| Connector | Dev target and auth |
|---|---|
| DuckDB | needs a warehouse path (`--path`, or `duckdb.path` in config) |
| BigQuery | needs a GCP project (usually `bigquery.project`; confirm it with the user); builds go to `bigquery.dev` (default `dbt_dev`; accepted alias: `dev_dataset`); auth is Application Default Credentials (`gcloud auth application-default login`) |
| Snowflake | builds go to `snowflake.dev` (`DATABASE.SCHEMA`) on the pinned warehouse (accepted aliases: `dev_database`, `dev_schema`) |
| Databricks | builds go to `databricks.dev` (`catalog.schema`) on the pinned SQL warehouse (accepted aliases: `dev_catalog`, `dev_schema`); missing credentials: `databricks auth login` |
| Postgres | builds go to `postgres.dev` (default `dbt_dev`; accepted alias: `dev_schema`); the password reaches dbt only through `PGPASSWORD` |
| Redshift | builds go to `redshift.dev` (default `dbt_dev`; accepted alias: `dev_schema`); with `redshift.workgroup` pinned the profile renders IAM auth (temporary credentials from the AWS chain), otherwise the password reaches dbt only through `REDSHIFT_PASSWORD` |
| ClickHouse | builds go to `clickhouse.dev` (default `dbt_dev`; accepted alias: `dev_database`), rendered as the profile's `schema:` because dbt-clickhouse has no `database:` key; the password reaches dbt only through `CLICKHOUSE_PASSWORD`; the profile's `custom_settings` block turns the confirmed budget into a per-statement server-side cap |
| Trino | builds go to `trino.dev` (`catalog.schema`, default schema `dbt_dev`; accepted aliases: `dev_catalog`, `dev_schema`); dbt creates the schema but never the catalog, so the catalog must exist and be writable (a `tpch`, `tpcds`, `jmx`, `system` or `faker` catalog is refused; `memory` and `blackhole` warn); the user, password or token reach dbt only through `TRINO_USER`, `TRINO_PASSWORD` or `TRINO_JWT_TOKEN`; the profile's `session_properties` block turns the confirmed budget into a per-statement server-side cap |

Every connector discovers its connection and refuses with the fix named when
none resolves.

### `--in-place`

The default layout scaffolds into a `<name>/` subdirectory. Pass `--in-place` to
scaffold directly into the current directory instead (useful when the repository
root is itself the dbt project).

### `--layered-schemas`

When the user wants staging, intermediate, and marts isolated in their own
datasets or schemas (common when the warehouse is shared with unrelated work),
`--layered-schemas` also scaffolds `models/intermediate/`, a
`generate_schema_name` override, and per-folder `+schema:` config, so builds land
in `staging_dev`, `intermediate_dev`, and `marts_dev`. An existing project can
adopt it later with `transform macro generate_schema_name`. dbt warns about
"unused configuration paths" until the first model lands in each layer folder;
that resolves itself.

### `--orchestrator dagster`

Writes a Dagster Components project around the dbt project, under
`orchestration.path` (`orchestration` by default), as create diffs: a `dg`
`pyproject.toml`, the package `dg dev` loads, the Dex component's `defs.yaml`
over the dbt project, and an empty `dex_schedule.yml`. With a name it writes
both projects in one command; on a repository that already has a dbt project,
run the flag alone, `transform init --orchestrator dagster`, which refuses
`--layered-schemas` and `--in-place` (they shape a new dbt project) and an
unknown `--connector`. Only `dagster` is accepted.

It never overwrites. An existing `dg` project at the path is refused, naming
the adoption route: commit its folder as `orchestration.path` and run the
command again, which then writes the component's `defs.yaml` and nothing else.
It writes no config either: relay `data.orchestration.config.command`, the
`dex config set` for `orchestration.vendor` and `orchestration.path`, which
writes only once run with `--confirm`, and every warning (an unpinned engine,
no committed connector, no `dbt_prod_target`, so the target is read from
`DBT_TARGET`). `dex init` lists the same command as an optional next step and
writes none of it; scaffold only when the user asks for orchestration.

### The namespace warning

Init checks, free and metadata-only, whether each namespace the project would
build into already holds content, and warns naming the namespace and a few
object names. A "could not check" note means no connection was reachable at init
time.

## Naming production

Dex never builds in production, and never runs dbt there. A plan still has to
say what production will do (what a generated test costs per run there, for
example), so production is named once, in committed config, the way the dev
target is:

```yaml
dbt_target: dev              # the dbt target dex builds on
dbt_prod_target: prod        # the dbt target production runs use
bigquery:
  dev: dbt_dev               # where dev builds write (accepted alias: dev_dataset)
  prod: analytics            # where the project's models build in production
```

- **`<connector>.prod`** is spelled in the connector's own namespace vocabulary,
  as its dev namespace is: `dataset` or `project.dataset` on BigQuery,
  `DATABASE.SCHEMA` on Snowflake, `catalog.schema` on Databricks and Trino, a
  schema on Postgres, Redshift and DuckDB, a database on ClickHouse. It can
  never equal the dev namespace.
- **It is not a source allowlist.** Setting it never narrows or widens what
  explore reads, it may overlap the allowlist (it usually does), and `--scope`
  neither reaches nor drops it. Dex reads only its catalog metadata (names, row
  counts, bytes), never a row, which is what committing it authorizes.
- **`dbt_prod_target`** is never passed to dbt. Every guarded dbt call
  (`transform build`, `compare`, `test --mutate`, `explore --target`,
  `maintain verify --target`) refuses it by name, so a production target called
  something that looks like nothing production (`analytics`) is refused as
  `prod` is. It can never equal `dbt_target` or `dev`. Dex reads it where
  production's naming uses the target name (the layered schemas
  `<layer>_<target name>`).

`dex config set bigquery.prod analytics` shows the diff and writes it on
`--confirm`.

When `dex init` adopts a project and `dbt_prod_target` is not set, it reads the
profile's output names (never an output's fields) and proposes one: where
exactly one output beside the dev target has a name `transform build` refuses
as production (`prod`, `production`, `prd`, `live`, `release`, `main`, any
case), `data.prod_target` is `proposed` with the
`dex config set dbt_prod_target ... --comment` that sets it; where several do,
each is listed and none chosen.
Run the command as given, show the diff, and confirm only when the user agrees.

## Preparing the dev target

Before the cost gate, and for free, `transform build` refuses two things and
names the fix for each, so both surface on the unconfirmed call.

**Config that has drifted from the profile.** `transform init` renders
`.dex/config.yml` into `profiles.yml`, and dbt reads only the profile from then
on. If a later config edit never reached it (a retargeted `dev_database`, a
different warehouse), the build refuses and names both values and both files.
The engine never rewrites `profiles.yml`, which may legitimately be hand-edited.
Retarget the config side with `dex config set snowflake.dev <name>` (or
the connector's own dev key, with old keys accepted as aliases), which shows
the diff before writing; the profile still has to be changed to match.

**A dev target that does not exist.**

- Snowflake: dbt creates schemas but never databases, so a missing
  `dev_database` is refused with the `CREATE DATABASE` statement to run.
- Postgres, Redshift, ClickHouse: dbt creates the dev namespace only if the
  profile's user may, so the missing privilege is refused with the
  `CREATE SCHEMA` / `GRANT` statement to run. On ClickHouse the check can come
  back with no verdict when the server hides another user's grants; it then warns
  and the build proceeds with dbt's own error as the backstop.
- Trino: dbt creates the dev schema but never the catalog, so a missing
  `dev_catalog`, or one whose connector cannot be written, is refused before
  dbt runs. Write permission is not checked: Trino exposes no grant table, so
  dbt's own error is the backstop.
- DuckDB: the dev target is a database file, and dbt would create an empty one,
  then fail every `source()` relation with a confusing catalog error. Copy the
  shared source warehouse to the dev target path (for example
  `cp shared/f1.duckdb <project>/dev.duckdb`), or point the dev target at an
  existing file. A project without sources just gets a warning and an empty
  database, which is fine for model-only builds.
- MotherDuck: dbt builds on MotherDuck, into `motherduck.dev` of
  `motherduck.database`, priced and confirmed like any billed read.
  `transform init <name>` under `connector: motherduck` writes the profile for
  it (`type: duckdb`, `path: "md:<database>"`, `schema: <motherduck.dev>`, and
  `motherduck_token` under `settings` as `{{ env_var('MOTHERDUCK_TOKEN') }}`,
  never a value); it needs `motherduck.database` in `.dex/config.yml` first and
  takes no `--path`. The preflight refuses a profile whose path is not
  `md:<motherduck.database>` or whose schema is not `motherduck.dev` (naming the
  output to write), a build with no token or a read-scaling one, a database the
  token cannot open (dbt creates the schema, never the database), and a path
  that is the local mirror. No `dex mirror` is needed. dbt-duckdb has no
  statement timeout, so Dex holds dbt to the confirmed budget on the clock: at
  the deadline it interrupts dbt's statement on MotherDuck, then stops dbt, and
  the build is refused naming what it settled at. Read a built model with
  `explore query --target dev`, which is live and priced.
