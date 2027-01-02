# Run records

Every run has its own folder, written once, and two lines in the run index.

The result of `run start`, `run show` and `run compare` gives what a report
needs. Read this file when a record looks wrong, or a field there is not
clear from its name.

```text
.genesis/edd/<change>/
├── decisions.jsonl           the user's and the agent's recorded decisions
└── runs/
    ├── index.jsonl           one start and one finish line per run
    └── <run-id>/
        ├── run.json          identity and verdict of this run
        ├── compare.json      head runs and trials: each check against the baseline
        ├── code.patch        code the commit does not hold, if any
        └── <case>/
            ├── attempts.json       every attempt: its trial, status, results and times
            ├── check-results.json  each check's result, combined over the attempts
            ├── reward.json         1 when every gating check passed, else 0
            └── logs/               Harbor's job output: agent, verifier and trial logs
```

EDD writes `<case>/attempts.json`, `<case>/check-results.json` and
`<case>/reward.json`, not the verifier: each attempt as described under
Attempts, then one result per check, combined over the attempts, written only
when some attempt recorded results. The verifier's own files are under
`logs/harbor/<trial>/verifier/`, or, in a package with steps, under
`logs/harbor/<trial>/steps/<step>/verifier/` for each step. There each check
is read only from the `check-results.json` of the step its `at` names: a
result another step's verifier wrote for it never counts. What the evaluated
program wrote is in the `agent/` folder beside each `verifier/`; of the run
records, `eval review` gives a reviewer only those of the baseline, in the
light tier, before their counterexamples are proved. `eval check`
writes `attempts.json` beside each fixture too, under
`checks/<case>/<fixture>/`, with `check-results.json` and `reward.json`; of
a fixture or a probe that got what it expects it drops Harbor's `logs/`,
unless `--keep-logs`, and keeps those of one that did not. A run keeps all
of its logs. `checks/<case>/check.json` keeps `usage`, the sums over its fixtures'
attempts, and `probe`, the run of the package with Harbor's nop agent, with
the `run_digest` it ran and each check's `results`: every gating check must
be `unknown` there. It also keeps `jobs`, `ran_alone` (the reasons, when the
package's calls ran alone) and `stop_grace`, as a run's `environment_ref`
does. Each Harbor call's folder, `<case>/` of a run or `<fixture>/` of a
check, holds the `stop-grace.compose.yaml` the CLI handed Harbor after the
package's own compose file; no package or kit digest covers it.

`.genesis/edd/.gitignore` keeps `runs/`, `checks/`, `loop.json`,
`loop-start.patch` and `decisions.jsonl` out of Git: they are the evidence and
the loop state of this machine, so a fresh clone has no runs and no loop. It
also keeps out each package's `tests/genesis.sh` and `tests/shared/`, which
are copies: on a clone, `eval sync` writes them back with the same digests.
Lines you add to that file are kept. A rerun never replaces an earlier run.

## Run index

`run start` appends a `start` line to `runs/index.jsonl` before Harbor starts
and a `finish` line after `run.json` is written.

- `start`: `run_id`, `started_at`, `side`, `scope`, `selection` on a partial
  run, `role`, `loop`, `spec`, `code` (its identity and snapshot), `cases`,
  `task_digest`, `run_digest`, `build_digest` (the build digest of every
  package the run could run, so a lost run still says what it built),
  `agent`, `model`, `attempts` per case, `run_plan`, `gating` (the gating
  check ids of each case), `check_steps` for packages with steps (their
  steps and the step each check is read at, so the attempts of a run that
  never finished are read the same way), `expectations` for a baseline,
  `cost_approval` when one was given, `harbor_jobs`, `host_env`, and
  `agents_by_case` for packages with their own adapter. `cases`, `attempts`
  and `gating` name only the packages that run, so a lost partial run fails
  the gating checks of those packages and of no other.
- `finish`: `execution_status`, `verdict`, `minutes` and `run_json`, the
  digest of `run.json` as written; and `selection_check` when the run's
  selection check found a miss (see Build identity), so the miss outlives
  the run's record.

Every reader of the runs reads the index too. A run the index lists whose
folder or `run.json` is gone is **lost**: it counts as one failed attempt of
every gating check of its packages on its code, and spends the minutes its
finish line recorded. A run whose folder is there but that never finished is
**interrupted**: the attempts it completed count. `run list`, `run show`,
`eval review` (`ledger_runs_lost`, `ledger_incomplete`), `loop status` and
`loop accept` name them. The ledger state also lists indexed runs the index
no longer holds (`unindexed`), lines it cannot read (`broken_lines`) and a
`run.json` that differs from the one recorded when the run finished
(`altered`); these are disclosed, not refused. A missing index, while runs
were recorded in it, blocks `loop start` and `loop accept`
(`ledger_index_missing`, owner user, layer ledger).

## Decisions

`decisions.jsonl` beside the runs keeps each recorded decision with its time,
and `by` and `ref` when the user's: `loop_start`, `loop_end`, `loop_decline`,
`loop_budget`, `loop_review`, `loop_dispute`, `dispute_ruling`, `loop_tests`,
`change_abandon` and `cost_approval` (written by `run start
--approved-by --ref`).

## run.json

| Group | Field | Meaning |
| --- | --- | --- |
| Verdict | `execution_status` | `completed`, `blocked` (a baseline with no package that could run; a head run with none is refused and writes nothing), `error` (Harbor or the environment failed) or `not_run` (a declared unavailable baseline). Separate from any business result. A record read from the index alone is `lost` or `interrupted`. |
| Verdict | `verdict` | Head runs and trials: `pass`, `fail` or `unverified`; a trial is never `pass`, and records `trial_gating_passed: true` when it ran every package and every gating check passed; a trial that left a package out records none. `null` for a base record, which records results and decides nothing. A lost run reads as `fail`. A blocked gating check leaves a run `unverified`, and so does `live_withheld`, so such a run is never `pass`. |
| Verdict | `not_acceptance` | `true` on a head run made outside a loop. A pass there is a comparison, never an acceptance: no budget, final run or final review applies to it. |
| Verdict | `code_changed_during_run` | True when the code differed from the code at the run's start after one of its packages ran, read by content and by when each file was last written, so a file edited and put back counts too; `code_changed_during` names the packages after which it differed. A head run is then `unverified`, a base record is not a baseline, and `loop accept` refuses it. |
| Verdict | `packages_changed_during_run` | The same for a package that ran, or the project kit; `eval_snapshot.changed_during_run` names those packages. |
| Verdict | `selection_check` | Full runs that completed on code and packages that did not change during them: `judged`, the packages a run of the affected packages only would have left out of this run, and `misses`, those among them whose gating results are not the ones their reference had; see Build identity. It changes no verdict. |
| Identity | `schema_version` | `1.0`. |
| Identity | `run_id`, `side` | Start time with a suffix; `base`, `head` or `trial`. |
| Identity | `scope` | `full`, or `partial` for a run of some packages only: those `--case` names, or those `--affected` picks. A partial run never passes, is never accepted, is no iteration of a loop and is never a loop's baseline. |
| Identity | `selection` | Partial runs: how the run chose its packages, `case` (`--case`) or `affected` (`--affected`). A full run has none; a partial record without one was limited with `--case`. |
| Identity | `role` | In a loop whose plan runs a package with a live dependency more than once: `screen` for the full run of an iteration, with one attempt of each package, or `final` for the run on the code and packages of a passing screen run, which follows the plan; only a passing final run can be accepted. `trial` for a trial made inside a loop. `null` otherwise. |
| Identity | `final_of`, `run_order`, `all_packages` | Final runs: the screen run whose code they ran again, the packages in the order they ran (those whose gating checks failed in any earlier run of the export first), and whether `--all-packages` kept it going after a failure. |
| Identity | `started_at`, `finished_at` | UTC timestamps. |
| Identity | `code_version` | A commit when the tree is clean, `uncommitted` when it is not, `empty` when there is no code. |
| Identity | `spec_snapshot` | The change and the exported handoff the packages were written for. |
| Identity | `tier`, `tier_changed` | Head runs and trials: the tier of the loop the run was made in, or `null` outside a loop. `tier_changed` names the packages whose adapter reported model use in a light-tier loop; a head run or a trial that records it ends the loop. |
| Baseline | `is_baseline` | True only for a full base record that executed to the end on code and packages that did not change during it. |
| Baseline | `at_start` | True for a run on the pinned start code rebuilt outside the project (`--at-start`). |
| Baseline | `baseline`, `base_run` | Head runs and trials: the baseline compared with, and the base record compared with, a baseline or the record of an unavailable one. Inside a loop it is the loop's baseline; outside one, the latest valid baseline of the export. |
| Baseline | `loop` | Head runs and trials: `{ started_at, baseline, start_code }` of the loop the run was made in, or `null`. Only a head run that names a loop is one of its runs. |
| Baseline | `baseline_unavailable_reason` | `no_implementation`, `execution_blocked`, `incompatible_tasks` or `no_baseline` when there is no usable baseline. |
| Baseline | `baseline_expectations` | Base records that execute: the expected result of every declared check and its reason, with `declared` false for a check the expectation file left out (`any`). |
| Baseline | `baseline_mismatch` | Base records: checks whose result differs from the expectation, leaving out the unstable ones. |
| Baseline | `baseline_unstable` | Base records: checks that passed in some attempts and failed in others, each with its expectation and its `counts`. Their result before the change is not settled, so they are never a mismatch. |
| Snapshot | `code_snapshot` | The commit, the application files that differ from it with their digests, a content `digest` of the code (`digest_of` `content`), and `patch`: `code.patch` holds those differences, and the commit plus the patch restore the code. The digest covers tracked files and untracked files Git does not ignore, and leaves the commit out, so committing the same code is no code change. Files Git ignores are in neither, yet the Docker build context may hold them: keep them out of the image with `.dockerignore`. `.genesis/`, `openspec/` and the installed skills are not application code. A `.dockerignore` added or changed after `spec new` is part of the recorded code, so `eval review` lists a baseline on it as `code_changed_before_baseline` and, when the records show them, names the files that differ. |
| Snapshot | `task_digest` | Digest of each package together with the project kit, fixtures included. |
| Snapshot | `run_digest` | The same without `tests/fixtures/**` and the `fixtures` array of `checks.json`: what a run executes. Runs compare packages by it when both records have one, otherwise by `task_digest`; a new fixture changes no package a run executes. |
| Snapshot | `build_digest` | Runs that executed: the build digest of every package the run could run, those it left out included, by package; `null` when a build gave no image, the package builds nothing, or its environment takes nothing from the project. See Build identity. It takes no part in what counts as the same code or the same package. |
| Snapshot | `build_identity` | What stands behind each build digest: the images, the mounted host files, whether the identity decides, and why not. |
| Snapshot | `eval_snapshot` | As the run started: the digest of each file of every package and of the project kit. A report's Changes lists the files that differ from the run before. |
| Snapshot | `environment_ref` | Harbor version, `agent`, `model`, `attempts`, `attempts_by_case` (what each package that ran made), `agents_by_case` (packages that ran with their own adapter), `run_plan` and each case's dependencies with their mode. `run_plan` has `attempts` (the user's number, or `null`), `pass_rule` (`all`), `agent`, `model` and `source`: `confirmation` with its id, `baseline` for a base record made while no confirmation covered the packages, or `trial`. Head runs copy their base record's. A run that executed also has `jobs`, how many packages could run at the same time, with `jobs_from` (`flag` for `--jobs`, `docker` for the CPUs Docker reported, at most 4, `fallback` for 1 when Docker did not say); `ran_alone`, the packages that ran alone whatever that number was, each with its `reasons` (`live_dependency`, `host_ports`, `container_name`, `image_name`, `host_network`, `host_mount`, `volume_name`, `network_name`), empty when `jobs` is 1; and `stop_grace`, the `period` (`0s`) Harbor was told to stop every container with, and under `kept` the services of each package that set a `stop_grace_period` of their own, or take one from a service they extend, and kept it. |
| Snapshot | `checks_confirmation` | `{ id, at }` of the newest confirmation of this export whose packages are the ones this run ran, or `null`. |
| Snapshot | `judge_gating` | The judge checks the run counted as gating, as `case:then`, from the confirmation it followed. |
| Snapshot | `cost_approval` | `{ by, ref, at }` when the user approved a model-calling run before any confirmation. |
| Snapshot | `host_env` | `mode` (`all` for `--yes`, `listed` for `--allow-env`, `none`), the declared variables the user allowed (`names`), those declared and those withheld, `without`, the variables the user chose to run without (`--without-env`, only when it named any), and `declared_in`, which says for each declared name where a package names it, as paths from the package's folder: `task.toml` (Harbor resolves it, or writes the text that names it into a Compose file as it stands), `environment/docker-compose.yaml` (the package's own Compose file names it, or a file that one takes in or an env file it reads, and Compose would fill it from the environment Harbor runs it with), `environment/.env`, and the `docker-compose.yaml` or `.env` of the `tests/` folder a verifier with an environment of its own is built from. `names` says what was allowed, not what the machine held: an allowed variable with a default that is not set took its default and is still listed. A withheld one was left out of Harbor's environment, which Compose is run with, and took the default its declaration gives, or was empty or unset in the container where only the Compose file names it and gives none; a run that would withhold one a package cannot go on without, pass one of that kind that is not set, withhold one Harbor and Docker themselves run with, or go without a credential a package with a live dependency needs and that `--without-env` does not name, is refused and leaves no record. A withheld `PYTHONPATH` left the user's entries out of the one Genesis gives Harbor. |
| Snapshot | `live_withheld` | Only when a package with a live dependency ran without a credential it needs: `[{ case, names }]`. From 0.10.0 that happens only when the user named those variables with `--without-env`; a run recorded before 0.10.0 carries it for any declared variable it went without. Each of those variables took its default, or was not passed when the package does not declare it; without `access` the CLI cannot tell whether the dependency needs it. In a head run or a trial, a check of such a package that fails is recorded as blocked (`failed while it ran without NAME (--without-env)`), not as a failure of the code. The run's `warnings` say the same. A head run or a trial with it is `unverified` (`live_withheld` in `unverified_by`), and `loop accept` refuses it. |
| Snapshot | `blocked_checks` | Only when a verifier marked a check blocked: `total`, `gating` (how many of them are gating) and `checks`, each with `case`, `check`, `role`, `cause` and, over several attempts, `attempts`, how many were blocked. A blocked check counts as `unknown` whatever result it carries; it is never a failure of the code, a same-code failure or a baseline mismatch. The run's `warnings` name them. |
| Snapshot | `map_ref` | The Map recorded with the Spec, or `null`: its committed copy, `openspec/changes/<change>/business-map.json`, its mode, freshness and coverage. |
| Detail | `harbor_projects` | The compose projects Harbor ran each package's trials in, which `run cleanup` removes. |
| Detail | `usage` | `minutes` from the run's start to its end, with the image builds made before it; `identity_seconds`, the time those builds took; `attempt_minutes`, `attempts`, `reported`, and the sums `cost_usd`, `n_input_tokens`, `n_cache_tokens` and `n_output_tokens`; see Usage. |
| Detail | `indexed` | True: the run index lists this run. |
| Detail | `cases`, `skipped`, `warnings` | Per-case execution, gating counts and `usage`, with `blocked` (`[{ check, role, cause, attempts? }]`) when a check of the package was blocked; packages that did not run, with why: `awaiting_integration`, `draft_bound`, `invalid` (trials), `not_selected` (left out by `--case`), `not_affected` (left out by `--affected`, with `reference`, `build_digest`, `premise` and `earlier`; see Build identity), or `final_stopped` with `after` naming the package that failed; anything the reader should know. |

## compare.json

Written for head runs and trials. Each entry names `case`, `check`, `intent`
and `role`, with `before` (the baseline result, or `null` with
`before_unavailable_reason`), `after`, `before_counts` and `after_counts` (how
many attempts of each side passed, failed and had no evidence), the `verdict`,
the verifier's `evidence`, `flaky: true` when the check passed in some
attempts and failed in others, `blocked` with the cause when the head side
was blocked (and `blocked_attempts`, how many attempts were, when there were
several), and `then`, the THEN or AND line its check verifies. `before_unavailable_reason` is the baseline's own reason when no
baseline ran, `not_run_at_baseline` for a package the baseline did not run,
and `incompatible_tasks` for a package that changed since. Top-level `manual`
lists the lines of the packages that ran that no check verifies, each with
`case`, `then` and `reason`: the user judges them at acceptance. A package a
partial run left out has no entry: it has no result in that run.

| Verdict | Meaning |
| --- | --- |
| `holds` | Head passes and the baseline has a complete result that matches its expectation. Only a real fail to pass shows an improvement; pass to pass shows it was kept. |
| `violated` | Head has complete evidence that the requirement is not met. |
| `base_mismatch` | Head passes, but the baseline result does not match what was expected. The requirement can be met; the expected improvement is not shown. |
| `head_only` | Head passes and there is no comparable baseline. The requirement can be met; nothing is shown about the change. |
| `unverified` | Evidence is missing on the head side, or on a baseline that ran. |

In the table of a loop's report, a `holds` row reads `holds (fixed)` when
the check did not pass at the baseline and passes now, and `holds (kept)`
when it passed at the baseline too; `compare.json` keeps `holds` for both.
Its Changes section lists packages whose fixtures or proofs changed while what
a run executes did not under `Fixtures added or changed (what a run executes
is unchanged)`.

Head comes first: failing evidence is `violated`, missing evidence is
`unverified`. Only for a passing head is the baseline read. A missing
baseline result never hides a failure the head run proved.

## Attempts

A package that declares a `live` dependency runs the N attempts of the run
plan at the baseline, in a loop's final run, and in a full head run outside a
loop or in a loop without final runs; a screen run makes one attempt of each
package. Every other package runs once. A partial run makes one attempt of
each package unless `--attempts` says otherwise; inside a loop `--attempts`
may only repeat the plan's number. A trial makes one attempt of each package
unless `--attempts` says otherwise.

EDD combines each check over the attempts: one failing attempt makes it
`fail`; otherwise one attempt without evidence makes it `unknown`; otherwise
it is `pass`. A check the verifier marked blocked, with evidence that starts
with `blocked:` or a `blocked` field of its own in `check-results.json`, has
no evidence whatever result it carries; its cause is kept to 200 characters.
When the combined result is `unknown`, `check-results.json` gives that check
`blocked` with the cause and, over several attempts, `blocked_attempts`; a
failure in another attempt still wins. An attempt whose agent or harness raised, such as on a rate
limit, or that Harbor left no readable result for, has no evidence: each of
its checks is `unknown`, and what its verifier recorded is kept under
`graded` and never counts. In a package with steps, an attempt in which the
agent of any one step raised is such an attempt, and names that step. Such a
run did not complete (`execution_status` `error`).

`<case>/attempts.json` holds `schema_version`, `case`, `planned` and
`attempts`, one entry per attempt, numbered from 1 in the order the trials
started:

| Field | Meaning |
| --- | --- |
| `attempt` | Its number. |
| `trial` | Its folder, `logs/harbor/<trial>`, or `null` when Harbor left none. |
| `status` | `completed`; `error`, with `reason`, when its result could not be read or the agent or harness raised; `missing`, with `reason`, when Harbor left no trial for it. |
| `step` | Packages with steps, in an attempt that is an `error` because a step raised: that step. |
| `results` | Each check's `pass`, `fail` or `unknown` as the verifier recorded it, read in a package with steps from the step the check is at; every check is `unknown` in an attempt that did not complete. |
| `blocked` | Only when the verifier marked checks blocked in this attempt, and it completed: `{ <check>: cause }`. Their `results` read `unknown`. |
| `graded` | Only in an attempt that did not complete and was graded anyway: kept for its logs, never counted. |
| `reward` | The reward the verifier wrote, or `null`; in a package with steps, that of the last step that wrote one. |
| `rewards` | Packages with steps: the reward each step's verifier wrote, by step. Each is compared with the gating checks at that step, 0 for a step with none, and a reward that does not match gives a warning. |
| `started_at`, `finished_at` | As Harbor recorded them, or `null`. |
| `usage` | Reported `n_input_tokens`, `n_cache_tokens`, `n_output_tokens` and `cost_usd`. Application tokens carry `token_source: "verifier.observed.usage"`. |

A base and a head attempt with the same number are never paired: each side is
combined on its own.

## Usage

A run adds up its attempts in `usage`, for each case and in total; so does
`eval check` in `check.json`. `minutes` sums each attempt's time, to a tenth
of a minute; the run's own `minutes` is its wall time, with the seconds the
image builds took before it started (`identity_seconds`). `reported` counts the
attempts with any usage. `cost_usd` and each token count sum
only the attempts that reported them, and are `null` when none did: unknown is
never 0. Fixtures make no model call, so `eval check` reports none.

Harbor's `agent_result` takes precedence over step results. The CLI adds up
step values only for a missing trial figure. The adapter alone reports
`cost_usd` in US dollars. An explicit zero is retained. Input tokens include
cached tokens, so the token total adds only input and output.

For a completed single-step attempt with a selected model or model access
and no adapter token figures, the CLI can also read the verifier's
`behavior.json` at `observed.usage`. A complete pair of `prompt_tokens` and
`completion_tokens` or `input_tokens` and `output_tokens` is required. An
optional `total_tokens` must agree, and `cached_tokens` in the corresponding
input details must fit within input. Only these counters enter the report.
They do not determine the verdict, the tier, the price or the model call count.

When used, `verifier_token_attempts` counts the attempts contributing these
diagnostic counters. In those summaries `partial_fields` names any subtotals
reported by only some attempts. Always flag these as partial. A token report
without a price leaves cost unknown. The write-eval module's
`references/harbor.md` describes the adapter contract.

A loop's budget adds up the full runs and the run minutes of its head runs,
its trials and its lost or interrupted runs, and, with a cost cap, the cost
their attempts reported; time between runs does not count. A partial run is
no full run of the budget, and its minutes and cost count. So two counts of
runs stand side by side: `loop.used.iterations` is the full runs the budget
counts, and `loop.usage.runs` every run whose minutes and attempts are
summed, with `full_runs` and `partial_runs` saying how many of them ran
every package and how many only some (`runs` is their sum).
`must_show.usage`, the `usage` of `accepted.json` and `pre_loop` (the runs
made outside a loop before it) give the same three counts. At acceptance
`must_show.usage_of_change` stands beside `must_show.usage` with the same
fields (`runs`, `full_runs`, `partial_runs`, `minutes`, `cost_usd`,
`tokens`) for every run of this Spec export, the loop's included, and under
`outside_loop` the same fields again for the runs the loop's usage leaves
out, named as `base_records` (the baseline among them), `head_runs` and
`trials`: those made outside a loop or in an earlier one. A base record
that ran nothing is no run there, a run of an earlier export of the change
is not in it, and neither is `eval check`, which calls no model.
`unknown_attempts`, which counts attempts on the accepted code, gives
`full_runs` and `partial_runs` for the runs those attempts are of; its
`runs` is no count but the list of the runs that left an attempt unknown.
A report names its run by its place among the full runs the budget counts
(`full run 2 of 5`): a full trial made in the loop before it and a full run
whose record is lost count in that place, as they do in
`loop.used.iterations`. The `partial_runs` at the top of `loop status`
counts the loop's partial head runs only, those `partial_since_full` is
taken from; `loop.usage.partial_runs` also counts the partial trials made
in the loop and its partial runs whose record is lost or that were
interrupted, since the budget counts their minutes.
Every loop has
its own budget, and a new loop takes nothing an earlier one left: at
confirmation `eval review` says so (`run_plan.budget_scope` `new_loop`) with
what the earlier loops of the change used (`run_plan.earlier_loops`).
`loop status` estimates the next runs in `loop.estimate`: `screen`, `final`
and `full`, from the baseline's attempts, else the last `eval check`, else
the baseline's whole run, and from the loop's own attempts once every ready
package has some; `basis` says which, and `remaining` what the budget has
left. When the final run's estimate does not fit what is left, the loop
stops on its budget (`stop_budget` with `budget_reason`
`final_run_does_not_fit` and the estimate). `eval review` gives `run_plan.estimate` for 1, 3 and 5 attempts,
from the recorded baseline's attempts as `loop start` does, else from
`eval check`; `estimate_missing` names packages it could not estimate.
No fixture and no probe calls a live dependency, so while a package that
declares one is estimated from `eval check` alone, `run_plan.live_unmeasured`
names it (`packages`, `basis` `eval_check`, and a `message`): the estimate
leaves out the time of every call to the dependency, which is known only
after a run that makes them, such as the baseline. When the baseline the
estimate rests on ran such a package without a host variable it declares
(with `--without-env`, or before 0.10.0), `run_plan.live_withheld` names it (`packages`, `variables` by package, the
`baseline`, and a `message`): if the dependency needs that variable, the
baseline did not reach it either. `run_plan.cost_basis`,
in a plan whose runs call a model or a live dependency, says where a cost
comes from: only from what the adapter reports for an attempt, which a run
then shows; without that a run shows the tokens the adapter reports, if
any, and no cost. The estimate's own `cost_usd` is `null` in every plan,
whatever a run reported. `run_plan.open_network` names the packages that are not
sealed, under `packages`, or under `allowlist` when their `task.toml` sets
`network_mode = "allowlist"`, with a `message` that gives for each what the
CLI read that leaves it open: during a trial such a package can reach any
host the machine can reach, not only the live dependency it declares,
through the program's own service, another service or something the CLI
could not read; the CLI limits and records none of that, and
it checks nothing of an allowlist. It is absent when every package is
sealed. The
budget charges each run its wall time, which is more than its attempts take.
So an estimate from attempts adds to each run the baseline's per-run
overhead: its `usage.minutes` less the time of its attempts, never below 0.
When its packages ran at the same time, that time is its waves one after
another, each as long as its longest package, taken from the attempt times as
recorded. `run_overhead` gives it, with the baseline it came from.
`per_attempt` gives each package's minutes to a hundredth. The overhead is
rounded once, together with the attempts, so a run of one attempt of each
package is never estimated above the baseline it is read from.

Packages that run at the same time take less than the sum of their attempts.
An estimate from attempts therefore divides the time of the packages that can
overlap by how many of them run at once, and counts in full the ones that run
alone. It takes that number and those packages from the records it rests on:
the loop's latest run, else the baseline, else the last `eval check`. `jobs`
(`value`, `from`, `alone`) says so whenever the number is above 1. This is the
least such a run takes: a later run with fewer jobs takes longer, and the
budget counts each run's wall minutes whatever the estimate said.

## Same code

Results add up across runs. Every result of one Spec export counts with the
others of the same code (`code_snapshot.digest`), package (`run_digest`, else
`task_digest`), agent and model: base and head runs, trials, full and partial
runs, in every loop of the export or outside one. Each attempt counts on its
own. A lost run counts as one failure of every gating check of its packages on
its code; an interrupted run counts the attempts it completed. A run during
which the code or a package changed, one that did not execute, and one whose
code cannot be known add nothing. A pass or a failure counts only from an
attempt that completed, and `unknown` never counts.

One failure among them is never cancelled. `loop accept` refuses a run when a
gating check failed on its code, packages, agent and model in any other run
(`unstable`). In a loop without final runs, `loop status` stops the loop
(`stop_unstable`) when a gating check passed and failed on the code and
packages of one of its runs. In a loop with final runs, one failed final run
means that code can never be accepted, and the loop stops with the second
failed final run, or with a failure on the code of a final run that passed. A
changed package, agent or model starts a new count; a changed fixture does
not. The records are in `runs/`, which Git ignores, so the count covers this
machine's runs.

The build identity of a package is no part of that key. Results never add up
by build digest: a failure counts for the code it ran on, and for no other
code that shares its build. It is shown: `loop status` lists the failures of
gating checks on other code than its latest full run ran, with that run's
build identity, under `same_build_failures` (`lost: true` marks the failure
a run whose record is lost counts as), and the user sees them before
accepting. A check the latest full run failed itself, in any of its
attempts, is not listed: that run shows the failure already. A check it
passed or left unknown is. A package whose identity in that run left a part
of its environment unread is not listed there (see Build identity).

## Build identity

Before a run that executes anything gets its folder, the CLI builds every
image the packages it could run declare and reads the host files their
environments hand the containers. How it does that, what `run.json` keeps
under `build_identity`, `build_digest` and `identity`, every reason code a
build identity that does not decide gives, and how `--affected` and the
selection check use it, are in [build-identity.md](build-identity.md).

## Verdict of a run

- `fail`: a gating check has failing evidence from an attempt that completed,
  and neither the code nor a package changed during the run. A final run
  starts no further package once a package's gating checks failed, unless
  `--all-packages` was given, and skips the rest; a package that ran beside
  the one that failed finishes and is recorded.
- `pass`: a full head run that completed on code and packages that did not
  change during it, ran every package, and every gating check passed. A
  light-tier run in which an attempt reported tokens or cost cannot pass, and
  a trial never passes.
- `unverified`: no proven failure, but something was skipped, blocked or
  unknown (a gating check an outside service blocked among them), the code
  or a package changed during the run, the run went without a live
  dependency's credential (`live_withheld`), or the run was a trial.

Report the comparison beside the verdict: improved, kept, baseline mismatch or
head only. A pass outside a loop is a comparison, not an acceptance.
