# Orchestration: a schedule derived from declarations

Dex authors the dbt project and an orchestrator runs it in production. With
`orchestration.vendor: dagster` in `.dex/config.yml`, the orchestration project
(a Dagster Components project at `orchestration.path`, default
`orchestration`) is part of what a plan writes. When a model has to be ready by a
time, declare that on the model and plan. Never write the schedule yourself.
Dex never runs production: everything below either derives files at plan time
or builds on the dev target.

## The loop

1. **Declare** freshness on the model's `role: time` column
   ([declarations.md](declarations.md#freshness-how-old-the-newest-row-may-be)).
2. **Plan.** `transform plan` derives `<orchestration.path>/dex_schedule.yml`
   from the declarations in the same plan, as an `orchestration_yml` edit, and
   loads the code location with Dagster before it stores the plan.
3. **Read `data.orchestration`** on the plan (below), then relay the entry, the
   divergences and the probe price.
4. **Apply** with `transform apply <plan-id>`.
5. **Build on dev through Dagster.** Run
   `transform build --target dev --verify --for-plan <plan-id>`, then read `data.completion.orchestration`.
6. **When it breaks**, run `maintain incidents` (Dagster is a source once
   `orchestration.instance.url` is set), `maintain diagnose`, and `maintain
   verify` (the orchestration contract). Their schedule repairs come back here as
   plans.

Several things are the person's to set: `orchestration.vendor`,
`orchestration.instance.url` and every other `orchestration.*` default
(`dex config set`, shown as a diff, written on `--confirm`). Do not set them
unasked.

## The two freshness kinds

A freshness declaration says one of two things, and neither is read as the
other. A block may state both.

| Declared | Means | Policy it derives |
|---|---|---|
| `deadline: "07:00"`, `timezone`, optional `days`, optional `lead` | by that local time on each applicable day, the column holds a value from that day | `materialized_by`: a deadline cron and a `lower_bound_delta` (the lead) |
| `max_lag: 6h` | the newest value never trails the clock by more than the lag | `materialized_within`: a `fail_window` (and, on a business basis, a `warn_window`) |

`basis` matters:

- **`capture`** means when the row landed. Put a deadline on a capture column: a
  nightly load of yesterday's events never holds a value from *today* on the
  events' own time. A deadline on a `business` column still derives, with a plan
  warning.
- **`business`** means the event's own time. A business lag derives no trigger of
  its own, since a backfill can leave it legitimately old. Its policy warns at
  the lag and fails at twice it.

A request such as "ready by 7 every morning, Rome time" is
`{"deadline": "07:00", "timezone": "Europe/Rome", "basis": "capture"}` on the
time column that records when rows landed. "Weekdays only" adds `"days": ["mon",
"tue", "wed", "thu", "fri"]`. Add `role: time` to the column if it lacks one;
`freshness` is refused on any other role.

## How each declaration becomes an entry

| Declared | Entry in `dex_schedule.yml` |
|---|---|
| a `freshness.deadline` | `trigger: on_cron` at the deadline less the lead (`freshness.lead`, else `orchestration.deadline_lead`, default `2h`), in the deadline's zone; `freshness: {kind: materialized_by, deadline_cron, lower_bound_delta}` |
| a `max_lag` on a capture basis | `trigger: on_cron` at the longest regular cadence whose largest gap plus `orchestration.lag_margin` (default `2h`) fits in the lag, in `default_schedule`'s zone; `freshness: {kind: materialized_within, fail_window, margin}` |
| a `max_lag` on a business basis | `freshness: {kind: materialized_within, fail_window: <twice the lag>, warn_window: <the lag>}`; `trigger: downstream` where a model below it has a trigger, else `on_cron` from `default_schedule` |
| nothing, with a model below that has a trigger | `trigger: downstream`, `evidence: {kind: consumer}` |
| nothing, with nothing below that has one | `trigger: on_cron` from `orchestration.default_schedule` (default `0 5 * * *`, UTC), `evidence: {kind: default}` |
| a source with a `loaded_at_field` | `trigger: observation`, `probe: {rung, column}`: a sensor observes it, and its consumers run when rows land |
| a source with none | no entry; a note names the cron its nearest consumer runs on |
| `partitions` on an incremental model | `partitions: {grain, start, column}` on its entry |

Further rules on entries:

- **One entry per model and per source.** A version is named by its label
  (`orders.v2`). Ephemeral models, seeds, snapshots, disabled models and
  package models get no entry. On Dagster, a snapshot runs with the scheduled
  models that read it, so it needs no job of its own, and no schedule loads a
  seed: load it once, and again when its CSV changes.
- **One policy per asset.** Several freshness declarations on one model carry
  the highest-ranked one: capture deadline, then business deadline, then capture
  lag, then business lag. The rest are listed under `not_carried`, with a
  warning where one would need a more frequent trigger.
- **Refusals.** The plan is refused, naming the model, for a lead that leaves a
  `lower_bound_delta` longer than a day on a daily deadline (the clocks'
  changes count), for a lag under a minute, and for a zone not spelled as the
  IANA database lists it (`europe/rome`). A lag no cadence can meet with the
  margin (`30m`, `2h`) derives anyway, with a warning.

## The schedule file, version 1

```yaml
version: 1
entries:
  - model: stg_shipments
    trigger: on_cron
    cron: "0 5 * * *"
    tz: Europe/Rome
    freshness: {kind: materialized_by, deadline_cron: "0 7 * * *", lower_bound_delta: 2h}
    evidence: {kind: declaration, field: freshness.deadline, basis: capture}
  - model: stg_orders
    trigger: downstream
    evidence: {kind: consumer}
  - source: shop.shipments
    trigger: observation
    probe: {rung: metadata, column: loaded_at}
    evidence: {kind: declaration, field: loaded_at_field}
jobs:
  - name: dex_scheduled_checks
    cron: "0 3 * * *"
    tz: UTC
    select: "tag:dex_scheduled tag:dex_monitor"
```

| Key | What it holds |
|---|---|
| `model` / `source` | a model by name or version label; a source as `<source>.<table>` |
| `trigger` | model: `on_cron`, `downstream` or `none`; source: `observation` or `none` |
| `cron`, `tz` | an `on_cron` entry's five-field cron and IANA zone (both required) |
| `freshness` | model only: `materialized_by` (`deadline_cron`, `lower_bound_delta`) or `materialized_within` (`fail_window`, optional `warn_window`, `margin`) |
| `probe` | an `observation` source's `rung` (`metadata`, `pruned`, `scan`) and `column` |
| `evidence` | `declaration` (with `field` and `basis`), `consumer` or `default` |
| `not_carried` | the declaration fields the entry could not carry |
| `partitions` | model only: `grain` (`day`, `hour`), `start` (`YYYY-MM-DD`), optional `column` |
| `jobs` | scheduled check jobs; Dex keeps its own `dex_scheduled_checks` at `orchestration.scheduled_checks_cron` |

The file refuses to load on structure alone: an unknown key or value, a key
written twice, two entries for one model, a cron outside five plain fields, a
zone that is not IANA, `freshness` or `partitions` on a source, and any `{{`. A
plan that would leave such a file is refused, and the file on disk is never
overwritten.

## Hand edits stand

The schedule is Dex's to derive and a person's to override. Each plan compares
the file on disk with what Dex last wrote:

- An entry that reads as Dex wrote it is re-derived.
- An entry edited by hand stands, byte for byte, and appears under
  `data.orchestration.divergences` with `reason: edited` and what the
  declarations would give (`derived`).
- An entry Dex wrote and a person removed stays removed (`removed`).
- An entry a person added stands (`added`, or `not_derived` with a warning when
  it names a model the derivation gives no entry).

To hand an entry back to Dex, write it as the divergence's `derived` shows it.
Never overwrite a person's edit to make the schedule match. Relay the
divergence, and let the person choose.

A payload that writes `dex_schedule.yml` itself is not derived over
(`derived: false`); its entries are judged as hand edits. Do that only when the
person asks for that exact schedule.

## What the plan shows: `data.orchestration`

| Field | Read it as |
|---|---|
| `schedule`, `derived`, `written` | the file's path, whether Dex derived it, and whether the derivation was written into the plan (a file Dex cannot splice is reported, not written) |
| `reference.kind` | what the file was compared with: `last_plan` (with `plan_id`), `tree_before_plan` or `no_file` |
| `entries` rows | one per entry, changed first, each with `status`: `added`, `changed`, `unchanged`, `hand_edit_stands`, `hand_removal_stands`, plus `carried` (the declaration the entry carries), `notes` and `warnings`. A row's fields are what the declarations give: on a `hand_edit_stands` row the file still holds the person's text, so read what it holds from the file and the matching divergence, never from the row |
| `jobs` | the scheduled check jobs, each with its `status` (`added`, `changed`, `unchanged`, `hand_edit_stands`, `hand_removal_stands`, `hand_added`, `left_behind`, `not_compared`) and its next ticks. `not_compared` is Dex's job in a schedule file the payload writes itself while `scheduled_checks_cron` names no day that exists: read as written, with no `settings`, and the setting's error in `notes`. `reached` names the other tests a job's dbt build runs beside its checks (dbt reads a check's name as a prefix, eagerly), as the component recorded them; the derived job's `price` counts them, and reads not `complete` with `price.reach.reason_code` where they were not read |
| `divergences` | `edited`, `removed`, `added`, `not_derived`, and `outside_window` (a hand-kept `on_cron` whose ticks miss its own policy on some day of the coming year, with the `day` and `detail`) |
| `orphans` | models no trigger reaches (`no_entry`, `trigger_none`, `no_scheduled_model_below`), each with the declaration that would schedule it |
| `probe_cost` | on a Dagster project, the daily price of observing sources in production (below) |
| `load`, `graph_check`, `graph_disagreements`, `held_out_check`, `job_reach` | the code-location load (below) |

### The probe price

An observed source is probed in production every
`orchestration.observation.minimum_interval` (default `15m`, so 96 ticks a day).
The plan prices it and runs nothing:

| Rung | Reads | Per tick |
|---|---|---|
| `metadata` | the relation's last-modified time in its catalog | the connector's declared cost, `0` on DuckDB and BigQuery |
| `pruned` | a counting statement filtered on the partition column | `unknown` (`rung_cost_unknown`) |
| `scan` | the same statement, unfiltered | the connector's size-based price over production's catalog sizes |

`metadata` is chosen where no model at or below the source carries a
capture-basis policy. Otherwise the rung is `pruned` where the catalog shows the
source partitioned on its `loaded_at_field`, and `scan` everywhere else, since
the rung is never guessed cheaper than the catalog shows. Each source's `cost`
is `estimated` (`per_tick`, `unit`) or `unknown` with a `reason`.
`prod_unset` means `<connector>.prod` is not set.

A source rename uses the planned relation for the probe and scheduled
tests. If the new placement needs a fresh dbt parse, relay
`placement_changed` and the incomplete total. The old table's size
does not estimate the new scan.

Relay `probe_cost.per_day`: its `estimate`, how many sources were `estimated`
and `unknown`, and `complete`. An `unknown` is unknown, never zero.

### The load check

A plan that derives the schedule or edits the orchestration project is loaded
with `dg check defs` in a throwaway copy before it is stored.

- **It needs the `[dagster]` extra.** The skill wrapper installs it where
  `orchestration.vendor` is `dagster`.
- **A load that fails refuses the plan.** The component's own refusal is shown
  by its code. Anything a team's file raised names the file, the line and the
  exception's type, with the message withheld. Fix what it names and plan
  again.
- **The graph check.** `graph_check` compares the graph Dagster loaded with Dex's
  reference index (`agree`, `disagree`, or `not_checked` with a `reason_code`
  such as `ejected`). A disagreement reached by a `downstream` entry refuses the
  plan, because the schedule would be derived on one graph and run on the other.
  Any other disagreement is a warning.
- **`held_out_check`** says whether the plan makes a held-out test
  (`dex_scheduled`, or a monitor) collide with one that runs every build.
- **`job_reach`** lists, per job, the other tests its dbt build runs beside its
  checks (`noted`), or says it read none (`clean`), or why it could not read
  them (`not_checked`). Renaming a test that shares a check's name is the
  reviewer's call; the plan names it and the derived job's price counts it.
- **A declared package not installed** refuses the plan; run `transform deps`.
- **`--no-parse`** skips the load (`load.status: not_run`, `no_parse`) and says
  so. Relay that the location was not loaded.

## Building through Dagster on the dev target

`transform build --target dev --verify --for-plan <plan-id>` on a plan that
holds an `orchestration_yml` edit builds through Dagster. It loads the code
location in the component's `dev_build` mode, on the dev target only, and
materializes the plan's models and the models whose entries it changed.

- **Refused before Dagster is imported:** a prod-looking target, `--cold-deps`,
  a missing `[dagster]` extra, an ejected project, and a project with no Dex
  component. The cost preflight prices the run as it prices a dbt build.
- **`data.completion.orchestration`** holds the mode (`dev_build`), the run's
  state, and one record per selected model: `built`, `skipped`, `failed`,
  `not_run`, `not_an_asset` (ephemeral) or `disagrees`, with each blocking check
  that failed.
- **A model it did not build leaves the change unfinished.** That covers a
  `failed` or `skipped` model, including a child of a failed blocking check, and
  reads `orchestration_not_built` in `data.completion.unverified`. Dagster and
  dbt disagreeing reads `orchestration_disagrees`. Neither is done.
- **A partitioned model is built unpartitioned here,** listed under
  `partitions_not_exercised`. The build shows it builds, not that a windowed run
  does.
- **Held-out tests do not run in the build.** The `dex_scheduled` tests and the
  monitors run in the `dex_scheduled_checks` job, not in a materialization, so
  their failure never fails the build.

## Setting up and leaving

- **`transform init --orchestrator dagster`** writes the Dagster project beside
  an existing dbt project (or with a new one), as create diffs. It proposes
  `orchestration.vendor` and `orchestration.path` as one `dex config set` under
  `data.orchestration`, which is the person's to run. `dex demo` writes a runnable
  one.
- **The deployment's dbt target.** The component's `target` is the committed
  `dbt_prod_target`, else `{{ env.DBT_TARGET }}`. Where neither names a target
  when a plan loads the location, the load is refused ("no dbt target is
  named"), since a target left to the profile's default may be the dev one.
  Relay it: the person commits `dbt_prod_target` (with that output in the
  profile) or sets `DBT_TARGET` where Dex runs. Never point the component at
  the dev target to get past it; a deployment load refuses the dev target.
- **`orchestration_yml` edits** write only `dex_schedule.yml` at the project's
  root and a `defs.yaml` under `src/<name>/defs/`
  ([edit-kinds.md](edit-kinds.md)). A component attribute (its `store`,
  `target` or `translation`) is a `defs.yaml` edit planned like any other, and
  it is never the way to schedule a model.
- **`transform orchestration eject`** writes the component out as a Python module
  the team owns, once, and is the person's choice. Relay `data.eject.not_carried`
  (the sensors and Dex's verify checks the module gives up). After apply, Dex
  still derives `dex_schedule.yml`, and the module reads it at load
  ([commands.md](commands.md)).
