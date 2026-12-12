# Commands, gaps and status

Look up a command or a gap code when you need it.

## Running the CLI

`edd` is `node <absolute path of this skill>/scripts/run.mjs`. Every skill
carries the same launcher. In a shell, define a function,
`edd() { node "<absolute path>/scripts/run.mjs" "$@"; }`: a variable that
holds the whole command does not run in zsh. `edd --version` shows the
version. The launcher finds the CLI through `scripts/runtime.json`, which
`init` writes, or in a plugin install from the package that holds the skill.
It never uses a CLI on PATH or in the project, and refuses one inside the
project it judges (`runtime_inside_project`, owner user).

A plugin's first use installs its pinned npm dependencies
and then Genesis Map, a separate and optional tool, once: the Map CLI with
`uv tool install` and its skill in `~/.claude/skills/genesis` or
`~/.agents/skills/genesis`. It needs the network and may need the user's
approval outside a sandbox. Where it fails, no command fails. The result that
follows carries what happened once, under `must_show.map_tool`: tell the user
its `message`. `edd map status` shows what is installed; `edd map install`
tries again.

Every command prints JSON and takes `--repo <app>`. A refusal prints
`{ error, code, gaps[, must_show] }` and exits 1. Each gap has `code`,
`owner` (`agent` or `user`), `layer`, `message`, and the `case`, `path` or
`digest` involved. Only the user's decision clears a gap the user owns.
`eval review`, `eval confirm`, `eval check`, `loop status`, `loop accept` and
`workflow status` print a short shape that keeps `must_show`, `must_decide`,
gaps and warnings; `--full` prints everything.

A `LOCAL.md` beside SKILL.md holds the project's own additions. `init` never
writes it.

## The commands

- `edd eval new <change> --journey` writes the journey package,
  `evals/journey`, and never rewrites it: `checks.json` 1.2 with one gating
  check per THEN or AND line (`then` the line, `expect` its text); a sealed
  compose skeleton; an `instruction.md` template; a `tests/test.sh`
  skeleton; and the shipped copies. When the handoff carries the Spec's
  markers, `journey` holds the scenarios with `path` `success` or none, in
  Spec order, `out_of_scope` those with `branch` (reason `"branch"`), each
  check carries its line's `evidence` (with `reply <path> ...`, `evidence`
  `reply` and those paths as `reply_fields`), and a line marked `human` is in
  `journey[].manual` instead of a check. Without markers every scenario is in
  `journey`: move each branch scenario to `out_of_scope`, delete its checks
  and give each check `evidence`
  ([task-package.md](task-package.md#the-journey-package)).
  `--case-brief` returns the success lines, launch contract and available services without creating a package.
  With `--journey --case-file case.json`, bind the exact caller input, world and result at creation. For example:
  ```json
  {"instruction":"Find the current status of reservation R7.","world":"R7 is in the reservations service.","expected":"Return the status recorded for R7."}
  ```
  Use the kit's public instruction format. Optional fields are `services` (an array of additional stand-in names) and `desktop` (true to capture the candidate display). Reusing the same case is idempotent. All authors share it.
- `edd eval lint-part <change> --part <number|world>` checks the named draft without touching another author's files. For a shared case with stand-ins, the environment author writes only `parts/world.json`, in the form `{"seed":{"service":{"collection":[records]}}}`. Numbered parts contain assertions and manual judgments. The lead runs sync on the final set before combining review.
- `edd eval new <change> [--draft] [--trace-input PATH]`, without
  `--journey`, writes one package per scenario that no package names, with
  one gating check per line, a sealed compose file (`main` with
  `network_mode: none`), an `instruction.md` and a `tests/test.sh` template.
  It never rewrites a package or renames a folder. With `--draft` the
  packages bind to a valid Spec draft (kept under `spec-drafts/`): they can
  be validated and proved, never confirmed or run.
  - `--trace-input /path/in/container.json`: the caller supplies a JSON
    object read-only at that path. Implement `evaluate(trace)` in
    `tests/assess.py`, returning each check id mapped to
    `(result, evidence)`; the shipped `tests/test.sh` and `tests/trace.py`
    do the rest, and `eval sync` restores them. Keep the trace outside
    `/logs/agent` and `/logs/verifier`.
- `edd eval plan <change> [--group-size <n>]` needs the current export and
  at least one package.
  - Kit: for each service a check's `evidence` (or the Spec's EVIDENCE for
    its line) names without a kit config, it copies the shipped library
    config into `.genesis/edd/harness/standins/`, never over an existing one
    (`kit_copied`). `kit_missing` lists the services the library has no
    config for, and `errors` two kit configs with the same `url_env`; then
    it stops there, with no compose file, briefs or agents: write or fix
    the configs ([environment.md](environment.md#stand-in-services)) and
    run `eval plan` again. With `errors` it exits 1.
  - Per package it writes `environment/docker-compose.yaml` when it is
    absent, still `eval new`'s skeleton, or starts with
    `# written by eval plan` (any other compose file is kept): `main` built
    from the project with the kit's Dockerfile, `<SVC>_URL` and
    `<SVC>_TOKEN` for each stand-in; one `standin.py` service per kit config
    on `standin_image`, with the package's seed file when present; the
    `/evidence/services` volume (read-only in `main`); an internal network.
    It writes `tests/test.sh` while it is `eval new`'s template, and the
    kit's `PROJECT.md` and the package's `Task.md` from the kit and
    `checks.json` while each is missing, still a template, or starts with
    the line `<!-- written by eval plan: ... -->` (remove it to keep your
    edits); `notes` lists them.
  - Groups: the journey's scenarios in journey order, each whole, in
    groups holding up to `<n>` (1) lines with checks (a scenario with more
    is a group of its own; one with none joins its neighbour), counted from
    1. Per group
    `.genesis/edd/<change>/briefs/worker-<n>.md` (its scenarios with check
    ids and evidence, the kit adapter's own account of how it starts the
    program from `instruction.md`, the operations and one sample item of its
    services, how the stand-in updates an item, the rule table, its parts
    file, the seed id prefix `g<n>-` and what done means), `briefs/review-<n>.md`
    (the same scenarios, services, adapter account, rule table and part form,
    with a section where `eval sync` writes the part and the checks it gives
    as merged, each time it merges the part), and the
    answer file `.genesis/edd/<change>/review/<n>.json`, a template of that
    group's lines inside the project (each with `verdict` and `note`; the
    reviewer amends the part of a line it judges not faithful and answers
    for the rules as it leaves them). A line without evidence shows
    "evidence: not given", and its worker sees every kit service. `groups`
    lists each group's scenarios, checks and parts file. Running `eval plan`
    again keeps the verdicts in `review/<n>.json`, even of lines that moved
    to another group.
  - Once a gating check has a rule, it writes the generated fixture as
    `eval sync` does (`generated`).
  - It prints `agents`, one entry per worker and reviewer:
    `{ "role": "worker" | "reviewer", "group", "brief", "answer", "start":
    "now" | "after_worker", "model": { "claude": "haiku" | "main", "codex":
    "luna" | "main" }, "effort": "low" | "medium", "prompt" }`, `effort` the
    reasoning effort to start it at, `prompt` the one line to start it with
    (its brief, which names the project); `now` starts with the plan, `after_worker` as soon
    as that group's worker has reported and `eval sync` merged its part
    without problems, whatever the other groups are doing. Also `packages` (each with `written` and `kept`), `briefs`,
    `standins`, `kit_copied`, `kit_missing`, `errors` and `warnings`: no or
    a non-local `standin_image`, no kit stand-in configs, no kit
    `standin.py` (`eval sync` copies it) or Dockerfile, an unreadable
    config.
- `edd eval sync <change> [--case <id>]... [--part <n>]` copies into each package the
  shipped `tests/genesis.sh`, `tests/checks.py` (1.2 packages) and the kit's
  `verifier/` as `tests/shared/` (only the modules `shared` lists); when the
  kit has `standins/`, it copies `standin.py` to
  `.genesis/edd/harness/environment/`. Git holds none of these copies, so a
  clone runs it once. In the journey package it then:
  - merges `evals/journey/parts/<n>.json` in group order
    ([checks.md](checks.md#parts-files)): rules and recipes into the checks,
    manual entries into `journey[].manual`, seed items into
    `environment/standins/<svc>.json` (an item two parts give alike, same
    key and content, is kept once; the same key with other content is a
    problem), instructions into `instruction.md` (each non-empty line must
    match the kit's `harness.json` `instruction_line`, when it gives one).
    Parts stay the source, and merging again changes nothing. Each part
    merged, with the checks it gives as merged, goes into its group's
    `briefs/review-<n>.md`, for the reviewer. `merged` says
    what each part set, and its `rule_problems` what `eval validate` reports
    of each rule a part gives (part, check, text); `problems` lists a bad
    part with its file and check, and then `eval sync` exits 1: that part
    is left out of the merge (`merged`'s `left_out`) and the others merge,
    unless a problem belongs to no one part, which merges nothing; with
    `--part N` it prints only what it found of `parts/N.json` (`ok`, its
    `problems`, the `rule_problems` of its rules, its checks under
    `unsatisfied` or `waiting`, `package_unsatisfied`,
    `other_parts_with_problems`) and exits 1 when that part is not `ok`;
  - writes each check's `rule` from its `recipe` and the kit config's
    `operations` ([checks.md](checks.md#recipes)); a check without `recipe`
    keeps its rule;
  - when the package has no steps and no author fixture of its own, writes
    `tests/fixtures/journey.sh` and its `fixtures` entry `journey` (origin
    `author`, note "generated from the rules", `pass` for every gating
    check): for each rule a request that satisfies it, to `$<url_env>` with
    `$<token_env>`, and a recorded reply for a `reply` rule. It first runs
    the requests against `standin.py` and has `checks.py` judge them;
    `generated` lists what it wrote, under `unsatisfied` each gating
    check they did not pass, with the evidence, and under `waiting` the
    gating checks no part gives a rule yet. To write that part by hand,
    edit `journey.sh` and give the entry a note of your own: the fixture is
    then the author's, and no command rewrites it.
- `edd eval validate <change>` is read-only and exits 1 when a package or the
  Spec is invalid. It checks each rule's shape: a known type, its fields,
  services that have a kit config, and paths that match a route (a warning
  otherwise), recipes and parts not yet merged (`case_invalid`).
  `rule_field_unknown`, a warning, names a `where` field of a request
  matcher (`body.*`, `query.*`, `response.*`) or a state rule that no route,
  operation, sample or seed item of the service has: usually an invented
  field name. A warning also names a check whose rule reads other services
  than its `evidence`. It returns `cases[]`, `coverage`, `then_lines`,
  `tier`, `gaps` and `warnings`.
- `edd eval check <change> [--case <id>]... [--timeout <minutes>] [--jobs <n>] [--keep-logs]`
  proves each package through Harbor in local Docker: each fixture in the
  agent's place, then the verifier; the probe with Harbor's nop agent, which
  must leave every gating check but a code test `unknown`; and, for each
  rule that passed on a fixture, the generated near misses, which must get
  what they expect (`near_miss_failed`, one gap per check, names the
  fixture and mutations). Proofs that still hold are kept (`already_proved`);
  `--case` runs that package's fixtures again. The result lists what failed
  (`probe_judged`, `probe_errored`, `fixture_failed`,
  `package_changed_during_check`) and keeps Harbor's logs only for those.
  `live_not_contacted` says the program did not run, so it called no live
  dependency. It needs Docker and Harbor (`docker_unavailable`,
  `harbor_missing`). Host variables pass only with `--yes` or
  `--allow-env NAME[,NAME]`; one not passed takes its default
  ([harbor-live.md](harbor-live.md#host-variables) has the refusals).
- `edd eval rebind <change>` binds packages written for an earlier export or
  a draft to the current export when their scenario reads the same. It keeps
  their proofs and the verdicts whose check and line read the same, and
  lists the rest as `stale`.
- `edd eval review <change> [--template <file>]` is read-only but for the
  template, which must be outside the project. It gives the reviewer's brief,
  the answer template, `must_decide` and `must_show` ([review.md](review.md)).
  `edd eval review <change> --combine` merges the reviewers' answer files,
  `.genesis/edd/<change>/review/*.json`, into
  `.genesis/edd/<change>/review.json`, with each package's current
  `run_digest` where an answer gives none, and prints `file`, `lines`,
  `answered`, `unanswered` (package and line), `origin`, `warnings` and
  `must_decide` as the combined verdicts leave it (each item's `code`,
  `package`, `then` and `why`); `suggestion` gives
  `eval confirm` once every line is answered.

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

`run start --trial` shows how a package behaves with the real adapter. It is
recorded and never a proof or baseline; one before the first baseline is
shown to the user, and one that calls a model before any confirmation needs
the user's cost approval (`--approved-by`, `--ref`). `eval check` never runs
the adapter, so a broken adapter first shows in a trial or baseline.

## Outputs

| Path | Holds | In Git |
| --- | --- | --- |
| `.genesis/edd/harness/` | The kit: `harness.json`, `PROJECT.md`, the adapter, `environment/`, `standins/`, `verifier/` | yes |
| `.genesis/edd/<change>/evals/<case>/` | A package ([task-package.md](task-package.md)) | yes, except the copies `eval sync` writes |
| `.genesis/edd/<change>/briefs/` | The briefs `eval plan` writes, one worker and one reviewer per group | yes |
| `.genesis/edd/<change>/evals/journey/parts/` | The workers' parts, merged by `eval sync` | yes |
| `.genesis/edd/<change>/review/` | One reviewer's answers per group | yes |
| `.genesis/edd/<change>/review.json` | The combined answers ([review.md](review.md)) | yes |
| `.genesis/edd/<change>/checks/<case>/` | What `eval check` proved, with logs of what failed | no |

## Gaps

| Gap | Owner, layer | Meaning | Refused by |
| --- | --- | --- | --- |
| `cases_missing`, `scenario_uncovered` | agent, package | A scenario is in no package; a scenario in `out_of_scope` is covered | `eval confirm` |
| `case_invalid` | agent, package | A package file is wrong; the message says what, and for a `then` lists the lines to copy. Also a scenario `journey` and `out_of_scope` name twice, name nowhere or do not know, a bad rule, a recipe with an unknown operation or a missing or unknown argument, and a rule service with no kit config | `eval confirm`; checks and runs skip it |
| `expected_results_exposed` | agent, package | An environment file can hand the program expected results: a build context, mount, config, secret or COPY reaching `.genesis/edd`, the project root or a `checks.json` | as `case_invalid` |
| `then_uncovered` | agent, package | A line has no gating check and is not manual | `eval confirm` |
| `then_conflict` | agent, package | One package checks a line another leaves to the user | `eval confirm` |
| `requirement_uncovered` | agent, package | An accepted requirement has no gating check and not every scenario of it is out of scope | `eval confirm` |
| `case_stale` | agent, package | Bound to another export or draft | `eval confirm`; checks and runs skip it |
| `draft_bound` | agent, package | Bound to the current Spec draft | `eval confirm`, runs |
| `case_draft` | user, spec | `status: draft`: an expectation the Spec does not state | `eval confirm` |
| `integration_pending` | agent, package | Not runnable; `missing` lists `instruction`, `environment`, `verifier`, `kit`, `fixtures`, `review` or `check` | runs skip it |
| `shared_code_mismatch` | agent, package (kit for `environment/standin.py`) | A copy `eval sync` writes (`tests/genesis.sh`, `tests/checks.py`, `tests/shared/`, the kit's `standin.py`) differs or is missing; run `eval sync` | `eval check`, `eval confirm`, `run start` |
| `network_undeclared` | agent, package | Not sealed and no live dependency declared | `eval confirm` |
| `credentials_undeclared` | agent, package | `access` names a variable the package does not declare; declare `NAME = "${NAME:-}"` | `eval confirm` |
| `near_miss_failed` | agent, package | A generated near miss of a rule did not get what it expects: the rule is too loose or too strict | `eval check` |
| `line_unproven` | agent, package | A gating line with no proof that it can fail: no failure before the change, no proved near miss of a rule, no reviewer's counterexample | `eval confirm`, `loop accept` |
| `then_unbound` | agent, package | A package still in `checks.json` 1.0 | `eval confirm`, `loop start` |
| `gating_missing` | user | Every line is left to the user, so no run can pass | `loop start` |
| `handoff_missing`, `handoff_invalid` | spec | No current export; `eval new --draft` still works | most eval commands |

Never clear a gap by deleting a check, making it diagnostic, dropping a
requirement, setting `status` to `confirmed`, or carrying an old expectation
over unread. For a stale package whose scenario changed, update its checks,
set `spec_ref.sha256` to the current export and remove
`spec_ref.scenario_sha256`, or delete it and run `eval new` again.

## While a loop runs

A loop holds its packages and kit fixed: a change to a check, input,
verifier, environment, adapter, stand-in, `eval sync` or `eval rebind` ends
it (`packages_changed`); a fixture does not. Finish packages before the
baseline.

## Where a change stands

`edd workflow status <change>` is read-only and always exits 0. Its
`packages` layer gives what they are read against, validity, coverage, tier,
unpackaged scenarios, and stale or unchecked packages. Its `actions` list
every allowed command with `blocked_by`, `needs` and `effect`.
