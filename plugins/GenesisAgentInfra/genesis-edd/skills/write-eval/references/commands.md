# Commands, gaps and status

The detail behind the main path of [SKILL.md](../SKILL.md): what this module
reads and writes, the CLI, every command in full, the gaps, what a running
loop holds fixed, and `workflow status`. Read the part you need.

## Inputs and outputs

Inputs are these:

- the current export of the change's Spec, or, with `eval new --draft`, a
  Spec draft that validates;
- the project kit;
- the application code, its Genesis Map copy and the handoff's `impact`,
  as evidence of where a scenario enters and what it touches.

The Spec decides what is expected. Code and the Map never add or change an
expected result.

Outputs:

| Path | What it holds | In Git |
| --- | --- | --- |
| `.genesis/edd/harness/` | The kit: `harness.json`, `PROJECT.md`, the adapter, `environment/`, `verifier/` | yes |
| `.genesis/edd/<change>/evals/<case>/` | One package per scenario ([task-package.md](task-package.md)) | yes, except `tests/genesis.sh` and `tests/shared/`, the copies `eval sync` writes |
| `.genesis/edd/<change>/spec-drafts/` | The Spec drafts packages were written against | yes |
| `.genesis/edd/<change>/review.json` | The reviewer's answers ([review.md](review.md)) | yes |
| `.genesis/edd/<change>/checks/<case>/` | What `eval check` proved, with Harbor's logs of the trials that did not get what they expect | no, this machine only |

Readiness, coverage and the tier are worked out by the CLI from these files.
An author never declares them.

## Running the CLI

Start the CLI through this skill's own launcher:
`node <absolute path of this skill>/scripts/run.mjs`. Every skill carries the
same launcher, and it runs every command. Below, `edd` stands for that
command. To keep it in a shell, define a function,
`edd() { node "<absolute path>/scripts/run.mjs" "$@"; }`: a variable that
holds the whole command is one word in zsh and does not run.
`edd --version` shows the version. The launcher finds the CLI in one of two
ways:

- through `scripts/runtime.json`, which `init` writes on every run;
- in a plugin install, from the package that holds the skill.

It never looks the CLI up on PATH or in the project. It refuses a CLI inside
the project it would judge (`runtime_inside_project`, owner user). In a
plugin install, the first run may install the pinned npm dependencies inside
the Genesis EDD package. That needs network access, and outside a sandbox it
may need the user's approval.

A plugin's first use installs those packages and then Genesis Map, a separate
and optional tool, once: the Map CLI with `uv tool install`, into uv's own
folders, and its skill into `~/.claude/skills/genesis` or
`~/.agents/skills/genesis`. Where a sandbox blocks the network or those
folders, that install fails and no command does. The result that follows
carries what happened once, under `must_show.map_tool`: tell the user its
`message`. `edd map status` shows what is installed, and `edd map install`
installs it or tries again.

Every command prints JSON and takes `--repo <app>`. A refusal prints
`{ error, code, gaps[, must_show] }` and exits 1. Each gap has these fields:
`code`, `owner` (`agent` or `user`), `layer` (`spec`, `package`, `kit`,
`confirmation`, `machine`, …), `message`, and the `case`, `path` or `digest`
involved. A gap the user owns is cleared by the user's decision. Editing a
package does not clear it. `eval review`, `eval confirm`, `eval check`, `loop status`, `loop accept` and
`workflow status` print a short shape by default, which leaves out what they
repeat or echo but nothing of `must_show`, `must_decide`, gaps or warnings;
`--full` prints the whole result. The JSON is on one line unless stdout is a
terminal.

A `LOCAL.md` beside the skill's SKILL.md, when present, holds the project's
own additions to this skill. Read it too. `init` never writes or changes it.

## The commands

- `edd eval new <change> [--draft] [--trace-input PATH]` writes one package for each scenario that
  no package names. A new package gets these:
  - one gating check per THEN or AND line, whose `then` is the line and whose
    `expect` starts as its text;
  - a sealed `environment/docker-compose.yaml` (`main` with
    `network_mode: none`, and no image yet);
  - an `instruction.md` template;
  - a `tests/test.sh` template;
  - the shipped helper and a copy of the kit's `verifier/`.

  Supply `--trace-input /path/in/container.json` when the caller supplies a
  trusted JSON object read-only at that container path. New packages get a
  sealed Python environment, an instruction from the scenario's WHEN, a
  verifier entry point and an editable `tests/assess.py`. Implement
  `evaluate(trace)` there, returning each Spec check ID mapped to
  `(result, evidence)`. The runner reads `tests/checks.json` for the ordered
  checks and writes EDD's `check-results.json` and `reward.json` plus
  `business.json` and `reward.txt` in the verifier output directory.
  `eval sync` restores the shipped `tests/test.sh` launcher and
  `tests/trace.py` runner if either is missing or changed. Only
  `tests/assess.py` implements the scenario's grading rules.
  Supply evidence in a verifier-controlled path outside `/logs/agent` and `/logs/verifier`.
  Live-agent integration still requires a separately configured adapter.

  It starts the kit's `PROJECT.md` when there is none. It never rewrites an
  existing package and never renames a folder: a scenario inserted before
  another one takes the next free number. While a folder's `checks.json`
  cannot be read or names no scenario, no package is written for the
  scenarios of the requirement its name starts with (`skipped`). With
  `--draft`, the packages are bound to the Spec draft by the digest its
  export would have, and the draft is kept under `spec-drafts/`. You can
  validate and prove them; nothing confirms, baselines or runs them.
- `edd eval validate <change>` is read-only. It exits 1 when the packages, or
  the Spec they are read against, are invalid. It returns `cases[]`, each
  with its status, its integration (`missing` and `detail`), `sealed`,
  `live`, its adapter, dependencies, steps, code tests, judges (each with its
  `case`), `code_patches` (the fixtures that are code patches) and digests.
  A package with steps also gives `check_at`, the step each check is read
  at. It also returns `coverage`, `then_lines`, `tier`, `gaps` and
  `warnings`.
- `edd eval rebind <change>` binds packages written for an earlier export, or
  a draft, to the current export when their requirement text and every line
  of their scenario read the same, and every line they name still exists. It
  records `rebound` in `checks.json` and keeps the proofs of the fixtures and
  the probe, and the verdicts: a reviewer's verdict carries over only while
  the check and its line read the same. A proof by the baseline is of one
  export: the baseline of the new export proves the line again. It
  lists the others as `stale`, with why, and exits 1 while there are any. A
  re-binding is shown to the user at confirmation (`package_rebound`),
  unless the package is carried over: its scenario reads the same in both
  exports, and its THEN lines and content, fixtures included, are as the
  confirmation of the earlier export recorded them, so `eval review` lists
  it under `must_show.carried`, with its verdicts and where they came from,
  and only new or changed packages need new verdicts.
- `edd eval sync <change> [--case <id>]...` writes the shipped helper and the
  kit's `verifier/` into packages where they differ or are missing, and
  removes copies under a step's `tests/`. A package whose `checks.json` lists
  `shared` gets only those modules (see the `shared` field in
  [task-package.md](task-package.md)). It changes those packages. Git does
  not hold these copies, so a clone runs it once: the packages then have the
  digests their records name, as long as the installed release ships the
  same helper.
- `edd eval check <change> [--case <id>]... [--timeout <minutes>] [--jobs <n>] [--keep-logs]`
  proves each package through Harbor in local Docker, with up to `--jobs`
  Harbor calls at the same time (by default the CPUs Docker reports, at most
  4):
  - it runs each fixture in the agent's place, then the real verifier;
  - in both tiers it also runs the probe, with Harbor's nop agent;
  - a fixture `eval validate` lists in `code_patches` is applied to a copy
    of the code outside the project, and only such a fixture is.

  A package missing only `check`, or `review`, is checked. A fixture or probe
  whose record still holds is kept, and `already_proved` lists packages that
  need nothing. `--case` names a package and may be given more than once:
  each package named is checked, a ready one included, and all its fixtures
  run again; its probe is kept while it holds. A package that cannot be
  checked is listed under `skipped` with why, and the others go on. A
  package that changes while it is checked keeps no proof
  (`package_changed_during_check`). A package whose shared code differs is
  refused, with one `shared_code_mismatch` gap for that package. The result
  says what did not hold: `failed.probe_judged`, `probe_errored`,
  `fixture_failed` and `package_changed_during_check`. A fixture or probe
  that got what it expects keeps its results and drops Harbor's logs; one
  that did not keeps them, and `--keep-logs` keeps all. Each package is one
  entry of `cases`: `passed`, `recorded`, the fixtures that ran (`ran`) and
  were kept (`kept`), only those that did not get what they expect
  (`failed`, with `expect`, `got` and `execution`), `probe` as `{ ok: true }`
  unless it did not hold, and `usage` without empty fields; `--full` gives
  each package as `check.json` records it. When a checked package has a
  live dependency, `live_not_contacted` names those packages (`cases`) and
  its `message` says that the check ran the fixtures, not the program, so
  the program did not call the dependency. Whether it can be reached with
  the credentials the user allows shows only in a run. A judge or a fixture
  script that calls a service itself is not covered by that statement. It needs Docker and
  Harbor (`docker_unavailable`, `harbor_missing`, layer machine). It exits 1 unless every checked package passed. Host variables
  that a package declares, in `task.toml` or by naming them in a file
  Compose fills ([harbor-live.md](harbor-live.md#host-variables)), are passed only with `--yes`, which passes all
  of them, or `--allow-env NAME[,NAME]`, which passes the named ones. One
  that is not passed takes the default its declaration gives
  (`${NAME:-default}`, an empty one included), so a package whose fixtures
  and probe stand in for a dependency is proved with no key. `eval check`
  never refuses for a live dependency's missing key; `run start` does
  (`live_env_withheld`). One declared
  without a default and not passed is refused before any fixture runs
  (`host_env_withheld`, which names the variables and their packages): the
  user allows it, or the package gives it a default. One the user allowed
  that has no default and is not set on the machine is refused as
  `host_env_unset`. Harbor reads no other form there: `${NAME-word}` is
  refused as `host_env_unread`, and a `task.toml` that cannot be read as
  TOML and holds a `$` as `host_env_unparsed`. A declared variable that
  Harbor and Docker run with themselves, such as `PATH`, is refused until
  the user allows it (`host_env_in_use`).
- `edd eval review <change> [--template <file>]` is read-only but for the
  template file. It gives the reviewer's brief and answer template (written
  to the file `--template` names, which must be outside the project), `must_decide` and `must_show`: the data the user must see
  before confirming. See [review.md](review.md).

Each Harbor call of `eval check` adds a few seconds to what its fixture
takes, and calls run at the same time. An image that has to build first can
take minutes. `eval check` prints only its final JSON on stdout, and
progress on stderr. Keep its host task handle and wait for completion,
including across tool yields; give progress updates without starting
duplicate checks. Read redirected output only after the process exits.
After an interruption, inspect the original task before retrying: proved packages are
kept. A stopped check can leave Harbor's containers running. Their compose
project names start with the package id, cut to 32 characters.
`docker compose ls --all` lists them, and
`docker compose -p <project> down` removes one.

To see how a package behaves with the real adapter before it is proved, use
a trial run (`run start --trial`). It is recorded, it counts its failures,
and it is never a baseline, a proof or an accepted run. Trials made before
the first baseline are shown to the user at confirmation. A trial that calls
a model before any confirmation needs the user's cost approval
(`--approved-by`, `--ref`).

In the light tier, none of the steps before the baseline runs the adapter or
starts the program through it. The probe uses Harbor's nop agent, and a
fixture runs a script in the adapter's place. So a broken adapter first
shows at the baseline. A baseline that ends in an execution error is not a
baseline (`is_baseline: false`): fix what failed, usually the adapter, and
run the baseline again. An edit to the adapter keeps the proofs. To check a
new adapter before the baseline, use `run start --trial`. The user then sees
that trial at confirmation (`trial_before_baseline`).

## Gaps

| Gap | Owner, layer | Meaning | Refused by |
| --- | --- | --- | --- |
| `cases_missing`, `scenario_uncovered` | agent, package | A scenario has no package | `eval confirm` |
| `case_invalid` | agent, package | A package file is wrong; the message says what and, for a `then`, lists the lines to copy. Also a package naming a scenario the Spec no longer has, or a requirement the Spec leaves out. | `eval confirm`; `eval check` and runs skip it |
| `expected_results_exposed` | agent, package | The environment can hand the program expected results or the verifier: a build context, mount, config, secret or COPY that reaches `.genesis/edd`, the project root or a `checks.json` | as `case_invalid` |
| `then_uncovered` | agent, package | No gating check of the scenario's packages verifies the line, and none lists it in `scenario.manual`. A diagnostic check covers no line. | `eval confirm` |
| `then_conflict` | agent, package | One package checks a line that another leaves to the user | `eval confirm` |
| `requirement_uncovered` | agent, package | An accepted requirement has no gating check anywhere | `eval confirm` |
| `case_stale` | agent, package | The package is bound to another export or draft than the one read now | `eval confirm`; `eval check` and runs skip it |
| `draft_bound` | agent, package | The package is bound to the current Spec draft | `eval confirm`, runs |
| `case_draft` | user, spec | `status: draft`: an expectation the Spec does not state | `eval confirm` |
| `integration_pending` | agent, package (kit when only the adapter is missing) | Not runnable yet. `missing` lists `instruction`, `environment`, `verifier`, `kit`, `fixtures` and `review` (full tier), or `check`. | runs skip the package |
| `shared_code_mismatch` | agent, package | `tests/genesis.sh` or `tests/shared/` differs from the shipped helper or the kit's `verifier/`, or is missing, as on a clone. One gap per package, naming the files. | `eval check`, `eval confirm`, `run start` |
| `network_undeclared` | agent, package | Not sealed, and no live dependency declared | `eval confirm` |
| `credentials_undeclared` | agent, package | A dependency's `access` names a `credentials` or `browser_state` variable the package does not declare in `task.toml` `[environment.env]` or the file Compose fills. `variables` lists `case`, `dependency` and `names`. Declare each as `NAME = "${NAME:-}"`. | `eval confirm` |
| `line_unproven` | agent, package | Light tier: a gating line with neither a real failure before the change nor a proved counterexample. Either tier: a line whose judge check the user made gating, with no such proof. | `eval confirm`, `loop accept` |
| `then_unbound` | agent, package | A package still in `checks.json` 1.0 | `eval confirm`, `loop start` |
| `gating_missing` | user | Every line of the change is left to the user, so no run can pass | `loop start` |
| `handoff_missing`, `handoff_invalid` and other Spec gaps | spec | No current export to read. `eval new --draft` still works on a valid draft. | `eval new` without `--draft`, `eval check` except of draft-bound packages, `eval review`, `eval confirm`, `eval rebind` |

What the codes never permit:

- A `then` is copied from the Spec. Deleting a check, or making it
  diagnostic, uncovers its line again.
- A requirement is never dropped to clear `requirement_uncovered`.
- `case_stale` is never cleared by carrying an old expectation over unread.
  For a package whose scenario changed, update its checks against the current
  scenario before binding it. Set `spec_ref.sha256` to the current export and
  remove `spec_ref.scenario_sha256`. Or delete the package and let `eval new`
  write it again.
- `case_draft` is never cleared by setting `status` to `confirmed`. That is
  the user's decision, settled in the Spec.

## While a loop runs

A loop holds its packages and kit fixed. Changing either ends the loop
(`packages_changed`): a check, the input, the verifier, the environment, the
adapter, a stand-in, an `eval sync`, an `eval rebind`. Adding or editing a
fixture does not. `workflow status` shows this as
`packages.editing_ends_loop`, and as `effect: ends_loop` on the actions. A
new loop needs the user's go-ahead, a checks confirmation of the changed
packages, and a baseline that ran them. Once the user has accepted a loop, a
package change no longer ends it; tell the user what changed and why.

Finish packages before the baseline. A package changed after a baseline makes
that baseline compare nothing with it.

## Where a change stands

`edd workflow status <change> --repo <app>` is read-only, optional and always
exits 0. Its `packages` layer gives these facts:

- what the packages are read against (`read_against`: the export or a draft);
- validity and readiness, and each case's integration, sealing and adapter;
- coverage and the tier;
- unpackaged scenarios and unnamed folders;
- packages that are stale, draft-bound, out of line with the kit, or waiting
  for `eval check`;
- whether editing ends a running loop.

Its `actions` list every allowed command with `blocked_by`, `needs` and
`effect`. At most one `suggestion` comes with them. The order is yours.
