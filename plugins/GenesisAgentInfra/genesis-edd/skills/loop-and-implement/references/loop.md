# The loop: what it fixes, starting it, its runs and its status

The detail behind the main path of [SKILL.md](../SKILL.md). Read the part you
need. [review-and-accept.md](review-and-accept.md) covers the final review
and acceptance.

## The CLI

The CLI starts through this skill's own launcher,
`node <absolute path of this skill>/scripts/run.mjs`. Every skill carries the
same launcher, and it runs every command. Below, `edd` stands for that
command; `edd --version` checks it. To keep it in a shell, define a function,
`edd() { node "<absolute path>/scripts/run.mjs" "$@"; }`: a variable that
holds the whole command is one word in zsh and does not run. Use that path,
never a `genesis-edd` found on `PATH` or inside the project.
A project install names the CLI in `scripts/runtime.json` beside the
launcher, and `init` writes both again every time; a plugin install runs the
plugin's own CLI. First use installs pinned npm packages. Codex stores them
under `~/.cache/genesis-edd/installs/` to preserve the plugin fingerprint.
Setup needs network access and may need the user's permission. The launcher
reports the command if setup fails. The
launcher and the CLI both refuse to judge a project that holds the CLI itself
(`runtime_inside_project`, owner user, layer machine).

A plugin's first use installs those packages and then Genesis Map, a separate
and optional tool, once: the Map CLI with `uv tool install`, into uv's own
folders, and its skill into `~/.claude/skills/genesis` or
`~/.agents/skills/genesis`. Where a sandbox blocks the network or those
folders, that install fails and no command does. The result that follows
carries what happened once, under `must_show.map_tool`: tell the user its
`message`. `edd map status` shows what is installed, and `edd map install`
installs it or tries again.

When a `LOCAL.md` sits beside the skill's SKILL.md, read it too: it holds this
project's own additions. It may add instructions; it cannot override the Rules
at the end of SKILL.md.

Every command prints JSON and takes `--repo <app>`. A refusal prints
`{ error, code, gaps[, must_show] }` and exits 1. Each gap has a `code`, an
`owner` (`agent` or `user`), a `layer` (spec, package, kit, confirmation,
baseline, loop, ledger, machine or code), a `message` with the facts, and
often a `path`, `digest` or `case`. A result states facts and carries at most
one `suggestion`; the next step is yours to choose. A gap whose owner is the
user is cleared by the user's decision, never by editing files. `eval review`, `eval confirm`, `eval check`, `loop status`, `loop accept` and
`workflow status` print a short shape by default, which leaves out what they
repeat or echo but nothing of `must_show`, `must_decide`, gaps or warnings;
`--full` prints the whole result. The JSON is on one line unless stdout is a
terminal. A suggested
run has `host_env` when its packages declare host variables: the names, and
the ones without a default. The command never carries `--allow-env`,
`--without-env` or `--yes`; add only the names the user allowed, on every
run that should pass them, since no run keeps the allowance for the next. A run that would leave
out a variable declared without a default is refused before it starts
(`host_env_withheld`) and is no run of the loop. Inside a loop that gap is
the user's: the way on is their allowance, because giving the variable a
default changes a package the loop holds fixed and ends the loop. A
variable the user allowed that has no default and is not set on the machine
is refused the same way (`host_env_unset`). A run that leaves out a
variable with a default runs with the default and counts like any run. A
package with a live dependency is the exception: a run in which it would go
without a credential that dependency needs is refused before it starts
(`live_env_withheld`, owner user). The credentials are those its
dependencies' `access` names when every live dependency has one, else every
variable the package declares but those the CLI sets itself. The user allows them, or says to run without
them with `--without-env NAME[,NAME]`, recorded as `host_env.without`. Such
a run counts like any run, warns with the package and the names
(`live_withheld`), is `unverified`, and cannot be accepted.

Runs need Docker with the Compose plugin and Harbor 0.27.0, on `PATH` or
named as a JSON array in `GENESIS_EDD_HARBOR`, such as
`'["uvx","--from","harbor==0.27.0","harbor"]'`. A run adds a few seconds per
package to what the program itself takes, once its image is built, and
packages run at the same time. The first build of an image, a slow program or
a model call takes longer. Progress goes to stderr, and stdout holds only the
final JSON. Keep the host task handle and wait for it to exit, using the
host's wait operation across tool yields. Give progress updates while
waiting; do not launch repeated status commands or duplicate runs. Read
redirected output as complete only after the process exits.
A stopped run can leave containers behind; `edd run cleanup <change>
--run <id>` removes only that run's.

## What a loop fixes, and what ends it

`loop start` fixes the Spec export, the baseline, the start code, the packages
and kit (by `run_digest`, so a new fixture changes nothing), the plan, the
tier, the budget and whether a stuck loop stops. A loop ends for one of these
reasons, each with its layer and owner:

| Reason | Layer, owner | What happened |
| --- | --- | --- |
| `spec_exported` | spec, user | The Spec was exported again; also after an acceptance (`ended.accepted`). |
| `packages_changed` | package, agent | A package or kit file differs from the loop's confirmation; the message names the files. Putting them back lifts the end. |
| `confirmation_changed` | confirmation, user | A newer confirmation of the export has another plan, tier or other packages. |
| `baseline_missing` | baseline, agent | The loop's baseline record is gone from `runs/`. Restoring it lifts the end. |
| `tier_changed` | confirmation, user | A head run or a trial of a light-tier loop reported tokens or cost: a model was called. |
| `stop_unstable` | code, user | Without final runs, a gating check passed and failed on the code and packages of one run; with final runs, two final runs failed, or a check failed on the code of a final run that passed. |
| `stop_incomplete` | loop, user | Two final runs of the same code found no failure but left checks unknown; a blocked check counts as unknown. |
| `stop_no_gating` | package, user | No gating check is left: the user judges every line, so no run can pass. |
| `stop_stuck` | code, user | The same gating checks failed in the last two full runs on different code, and the user's confirmation asked to stop then (`--stop-on-stuck`). Otherwise this is only a warning (`stuck`). |
| `stop_budget` | loop, user | The budget is used up (`budget_used_up`), or the final run's estimate does not fit what is left (`final_run_does_not_fit`). `loop budget` can lift it. |
| `loop_end`, `loop_decline`, `change_abandon` | loop, user | Recorded with `loop end`, `loop decline` or `change abandon`. |
| `loop_record_missing` | ledger, user | `loop.json` is missing or unreadable; the loop known from its runs counts as ended. |

An end that comes from a changed input lasts while the input differs. A stop
holds for good, since the runs it rests on no longer change, except a budget
stop the user lifts with `loop budget`. A recorded end is final.

Once a loop ended, `run start` refuses its head runs and trials (gap
`loop_ended`, or the stop code) and `loop accept` refuses it. Unless the user's
acceptance still covers the code, the change is locked (`change_locked`, owner
user, beside the end's own gap): no head run or trial of the application code
runs until the user agrees to a new loop, revises the budget of a loop that
ended only on its budget, or abandons the change; a new Spec export does not
lift it. When the code moved past a run the user accepted, the lock names that
acceptance as outdated. `loop status`
gives `ended` with the facts, `code_files` (application files changed since
the start code), `start_code`, and `new_loop` with its gates (a confirmation
of the packages as they are, a baseline on the start code, the user's
consent) and the consents it needs. Its `must_show` then holds `end`, `usage`,
`budget`, `disputes` and `lost_runs`: put them in front of the user.

## Starting a loop

```sh
edd loop start <change> --repo <app> [--by <name> --ref <where they said so>] \
  [--max-iterations N] [--max-minutes M] [--max-cost USD]
```

Starting a loop is the user's decision. `--by` and `--ref` record it, unless
the latest confirmation of the export, which covers the packages as they
are, was made with `--start-loop` and no loop started since; then that
confirmation is the consent. The `loop start` action of `workflow status`
reads that consent the same way, and names the confirmation in `needs`. The
budget is the confirmed one; flags replace it, and a budget above the
confirmed one needs `--by` and `--ref` too. When earlier attempts show the runs may not fit the
budget, `loop start` warns (`budget_unfit`); the budget still stops the loop.

`loop start` refuses with `LOOP_INPUT_BLOCKED`:

| Gap | Owner, layer | Meaning |
| --- | --- | --- |
| `loop_consent_missing`, `budget_over_confirmed` | user, loop | The user's consent to the loop, or to a bigger budget, is not recorded. |
| `loop_running` | agent, loop | A loop of this export is live. One loop runs at a time. |
| `baseline_missing`, `baseline_mismatch`, `baseline_packages_differ`, `baseline_plan_differs`, `baseline_not_at_start` | agent, baseline | No baseline of this export (the latest full base record counts), or one that did not behave as declared, ran other packages or another plan than confirmed, or ran on other code than the pinned start code. |
| `start_code_unknown`, `start_code_unrecoverable` | agent, baseline | The baseline's code has no content digest, or its commit or patch is gone, so the start code cannot be rebuilt. |
| `light_baseline_required` | agent, baseline | A light-tier loop in an existing project needs a baseline that ran. |
| `checks_unconfirmed` | user, confirmation | The user has not confirmed the packages as they are. |
| `confirmation_invalid`, `confirmation_unreadable`, `confirmation_newer` | agent, confirmation | `confirmed.json` was edited by hand, cannot be read, or comes from a newer release. |
| `attempts_undecided` | user, confirmation | A package declares a live dependency and the baseline fixed no number of attempts. |
| `tier_light_unfit` | user, confirmation | The user confirmed the light tier, and the change no longer qualifies for it. |
| `then_unbound` and the gaps `eval validate` reports | agent, package | A package is still in checks.json 1.0, whose checks name no line, or the packages are not valid as they are. |
| `gating_missing` | user, package | Every line is in `scenario.manual`: no run can pass. |
| `ledger_index_missing` | user, ledger | `runs/index.jsonl` is gone though runs were recorded in it. |
| `git_missing` | user, machine | The project is not a Git repository. |

The start code is the code the baseline ran on: its commit plus
`loop-start.patch`. Until a loop of the change is accepted or the user
abandons the change, every new loop keeps the start code of the change's first
unaccepted loop (`start_from: pinned`), and every base record goes there;
`run start --baseline --at-start` records one there without touching the
working directory. Once a loop is accepted the start code is no longer
pinned: a new loop of the same export may start with the user's consent, on
the latest baseline of the export wherever it ran, and records the loop it
follows.

The working directory may already hold the change. `loop.json` then records
`worktree_moved` and the files that moved; those edits are part of the loop's
change, and the user sees them at acceptance. Runs of the export made outside
a loop before it are recorded as `pre_loop`, and what earlier loops of the
change used as `earlier_loops`, each with how and when it ended (`ended`,
`ended_at`) and the user's decline of it (`declined`). That usage is
reported, not charged to the new loop: its budget is its own, and
`eval review` says so at confirmation (`run_plan.budget_scope` `new_loop`,
`run_plan.earlier_loops`).

Nothing has to be committed: every run stores its code as a commit plus
`code.patch`. Commit on a branch only if the user wants it. If `.git` is
read-only, as in some sandboxes, carry on without commits. When a patch cannot
be written, `run start` warns that the code cannot be restored: keep a copy of
the uncommitted files before you change them. To go back to the code of a run,
check out its `code_snapshot.commit` and `git apply` its `code.patch`, with
your own changes set aside first.

## Runs of a loop

`edd run start <change> --repo <app>` makes a full head run of the loop. The
plan is the loop's: `--attempts`, `--agent` or `--model` with another value is
refused (`run_plan_fixed`); the same value is accepted.

- **Screen and final runs.** When the plan runs a package with a live
  dependency more than once, each iteration's full run is a screen run, with
  one attempt of each package. Once a screen run passed on the code as it is
  now, and that code never failed a gating check, the next full run of it is
  its final run (`final_run_due`): the plan's attempts, the packages that
  failed before first, starting no further package once one has failed unless
  `--all-packages` is given. A final review is not waited for before it, only
  before acceptance. Only a passing final run can be accepted. One failed
  final run means that code can never be accepted; a second one stops the
  loop.
- **Light tier.** Each package runs once, there are no screen or final runs,
  and a head run or a trial whose adapter reports tokens or cost ends the
  loop (`tier_changed`).
- **Partial runs** give a quick look at some packages: `--case <id>` names
  them, and `--affected` runs those whose build identity (the images Docker
  builds for a package and the host files it mounts) does not decide or has
  no earlier run with complete results. They never pass, are never accepted
  and are no iteration; their minutes count toward the budget, and their
  failures count for their code. A package `--affected` leaves out
  (`not_run`) gets no result from that run: the run it names as the
  package's reference holds results of the code that run ran, which is this
  code only where `same_code` is `true`. `--affected` is refused after a
  full run of the loop, a full trial made in it included, recorded a miss
  (`affected_miss`), and for a head run when the final run is due
  (`affected_final_run`); when no package or every ready package is affected
  it runs nothing and says so. A package with a live dependency is affected
  every time, since what the dependency answers is part of no build: in a
  change whose packages all call a model `--affected` runs nothing, and
  `--case` is what runs fewer. The run-eval module's
  `references/build-identity.md` says how to read its result.
- **Trials** (`--trial`) made during a loop spend its budget, and are never
  one of its runs.
- **Reports.** Each full head run writes `reports/<run>.md` with Result and
  Changes from the records. Result also names the packages that ran without
  credentials a live dependency needs (`--without-env`), and lists each
  check an outside service blocked with its cause: fix the access, not the
  code. Notes are yours: the cause of an open check, what
  was tried, anything the user should read. `edd loop report <change> --run
  <id>` writes a missing one. A report gates nothing.
- **Budget.** It counts full runs, run minutes (the Docker time of the loop's
  head runs, trials and lost runs, with the image builds the CLI makes before
  each run to record the packages' build identity) and, with a cap, the cost
  adapters reported. Once it is used up, `run start` refuses head runs and
  trials (`stop_budget`); a passing run can still be reviewed and accepted.
- **Project tests.** `edd loop tests <change> --command <text> --exit-code
  <n> [--summary <text>]` records a run of the project's own tests on the
  code as it is; acceptance shows it as your record. Run them with an
  interpreter or toolchain the project supports, such as its declared Python
  version, its lockfile or its CI (for example `uv run`), and name it in
  `--command` or `--summary`, so the record says what ran.

`edd loop status <change> --repo <app>` is read-only:

- `phase`: `live`, `closing` (the budget is used up, or a stop applies, and
  only the review and acceptance of a passing run are left), `ended` or
  `done` (the user's acceptance covers the loop). Without `loop.json` and the
  run records, as in a fresh clone, a committed `accepted.json` of the current
  export gives a read-only `done`: `situation.local_records` is false,
  `code_matches` says whether the code is the accepted code, and `checks`,
  `strength`, `tests` and `confirmation` come from the committed records.
- `situation.code`: `open` (gating checks still fail), `regression` (a check
  that passed now fails), `code_moved` (the code changed after the latest
  run), `run_not_settled` (the code or packages changed during it),
  `execution_incomplete` (it did not complete; a gating failure in a completed
  attempt still counts), `screen_burned` (a screen run passed on code that
  already failed), `final_failed`, `final_run_due`, `eval_blocked` (something
  outside the packages refuses every run, such as `.dockerignore`),
  `spec_invalid` (the Spec files differ from the loop's export, or no longer
  validate), `acceptable`, `accepted` or `ended` with its reason.
- `final`, `checks`, `regressions`, `lost_progress`, `stuck`, `unstable`,
  `loop` (plan, tier, budget, `used`, `exhausted`, `estimate`, `usage`,
  `trials`, `lost_runs`), `review`, `disputes`, `tests`, `acceptance`.
  By default `checks` lists only the checks that did not pass in a run of
  the loop or at the baseline, and `checks_omitted` counts the others;
  `--all` (or `--full`) lists every check.
  `used.iterations` counts the full runs the budget counts. `usage.runs`
  counts every run whose minutes and attempts the loop sums, partial runs
  too: `usage.full_runs` and `usage.partial_runs` say how many of each,
  the trials made in the loop and its lost or interrupted runs among them.
- `partial_runs`, the number of partial head runs of the loop, and
  `partial_since_full`, those made after its latest full run: each with its
  `run_id`, its `selection` (`case` or `affected`), the `cases` it ran and
  `checks`, how many gating checks got a result there. None of them stands
  for a full run: the full run is still what the loop waits for. A partial
  trial is no run of the loop: `loop.trials` names it, and it counts in
  `usage.partial_runs` and not in `partial_runs`.
- `selection`: `misses`, the packages whose result changed in a full run of
  the loop although their build identity did not (each with its `run_id`,
  `reference` and `checks`; `trial: true` for a miss of a full trial made in
  the loop, `lost: true` for one of a run whose record is gone, which the
  run index keeps), and `blocked_by`, which names `affected_miss` once there
  is one: from then on this loop refuses `--affected`, after its acceptance
  too, until a new loop starts or the user abandons the change. A miss
  stops nothing else.
- `same_build_failures`: failures of gating checks on other code than the
  loop's latest full run ran, in a run of this export whose package, agent,
  model and build identity are that run's. A check that latest full run
  failed itself, in any of its attempts, is not listed: the run shows that
  failure already. Each has `case`, `check`,
  `run_id`, `started_at`, `attempt` and `files`, the files that differ
  between the two codes, or `null` when that cannot be told; `lost: true`
  marks the failure a run whose record is lost counts as, whatever it found.
  A package whose build identity in that run left a part of its environment
  unread, such as a mounted path that could not be read, is not listed: its
  build digest does not cover that part.
  A failure counts for the code it ran on, which can be the code as it is
  now. Here they gate nothing; the user sees them before accepting.
- `map_scope`, when the Spec recorded a Map: whether a Genesis review from
  it covers the whole project or, for the Map of a Genesis change review,
  only the flows that review analyzed (`scope_limited: true`, with
  `scope_note`).
- `gates`: the gaps the CLI would refuse a head run (`head_run`) or an
  acceptance (`accept`) with now.
- `obligations`: what the CLI cannot check itself, such as a final review's
  content, what the user must be shown, and the user's consent.
- `must_show`, `warnings` and at most one `suggestion`.

## Declining, ending, budget, abandoning

- `edd loop decline <change> --by <name> --ref <ref> [--reason <text>]`: the
  user declines the loop; a running loop ends. Record it as soon as the user
  says no to a passing run, before anything else that ends the loop: a new
  Spec export ends it too, but records nobody's decision. A decline recorded
  after the loop ended names its latest passing run.
- `edd loop end <change> --reason <text> [--by <name> --ref <ref>]`: ends
  the running loop, with the user's name when it is their call. The change
  is then locked until the user agrees to a new loop, so tell them why.
- `edd loop budget <change> [--max-iterations N] [--max-technical-runs T] [--max-minutes M]
  [--max-cost USD] --by <name> --ref <ref>`: the user revises the budget of
  a running loop, or lets a loop that ended only on its budget go on. Every
  revision is kept and shown at acceptance.
- `edd change abandon <change> --by <name> --ref <ref> --reason <text>`: the
  user abandons the change as it is: a running loop ends, and the pinned start
  code and the lock are released, so the next baseline may be recorded on any
  code.

When a loop stops or ends, or the user must decide, tell them the reason and
what changed, what passes, what still fails and why, what was tried, and what
you would try next.

## Where a change stands

`edd workflow status <change> --repo <app>` is read-only and optional. It
gives the facts of every layer (spec, packages, confirmation, baseline, loop,
ledger, machine), every gap, the `must_show` of any decision pending now, and
every action the CLI would take now, each with who takes it (`by`), the rules
it is about (`satisfies`, whose text `rules` gives with `--full`), the consent it needs (`needs`),
whether it ends a running loop (`effect`), and the gaps that would refuse it
(`blocked_by`). Each command still enforces its own gates.
