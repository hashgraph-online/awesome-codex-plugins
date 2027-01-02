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

- `edd eval design <change> [--draft]` reads the offline brief. Supply
  `--case-file case.json --write` to save the shared journey in
  `.genesis/edd/<change>/design.json`. Omit `--write` for a dry run.
  Compare `scenario_scope.total` with `scenario_scope.success_path`.
  `branch_scenarios` lists the examples a success journey would exclude.
  When each example needs its own input, follow `scenario_scope.independent_command`
  if offered. For a Workflow use [independent Workflow scenarios](#independent-workflow-scenarios).
  A proposed HTTPS origin on a browser need describes a required destination.
  Only the project owner can authorize it. A missing page can remain pending.
  Missing stages, API requirements and invalid bindings still need correction.
  In executable inputs, lookups, stages and receipt selectors, `{{item_id}}`
  denotes an unresolved design slot. This syntax prevents packaging. Resolve
  the value from independent evidence and repeat validation. The CLI never
  expands such strings into commands. See [input bindings](#input-bindings)
  for later JSON records. Keep ordinary examples in `world` or `expected`.
- `edd eval environment <change> [--draft] [--env docker|instabox|cloud]` checks the
  saved design against the current Spec and kit. Omit the backend to reuse this change’s selection
  or see the two choices when unset. The cloud check reads catalog metadata only. Unresolved
  prerequisites return `environment_pending` and exit 1. A result of
  `bindings_checked` leaves sign-in, initial data, proof and user decisions
  outstanding. For a compatible private browser, explicit `--env instabox`
  also reads session status. Neither command signs in or runs the application.
  Reuse the saved design as `--case-file` with `eval new --journey`.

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
  `--case-brief` returns success scenario IDs, launch contract and [service capabilities](#service-capabilities) without creating a package.
  For a strict diagnostic only, add `--preflight` to the brief to reject missing browser pages before cloud discovery. The error lists the sites and scenarios. Omit this flag to inspect the complete brief during kit setup. The case-file preflight still checks exact routes, stages and the chosen backend.
  With `--journey --case-file case.json`, bind the exact caller input, world and result at creation. For example:
  ```json
  {"instruction":"Find the current status of reservation R7.","world":"R7 is in the reservations service.","expected":"Return the status recorded for R7.","services":["reservations"],"stages":[{"covers":["status-s1"],"record":1,"needs":[{"service":"reservations","route":"GET /reservations/{id}","evidence":"requests"}]}]}
  ```
  Use the kit's public instruction format. List all needed services under `services`. Optional fields include `desktop` (true to capture the candidate display). Reusing the same case is idempotent. All authors share it.
- `edd eval lint-part <change> --part <number|world>` checks the named draft without touching another author's files. For a shared case with stand-ins, the environment author writes only `parts/world.json`, in the form `{"seed":{"service":{"collection":[records]}}}`. Numbered parts contain assertions and manual judgments. The lead runs sync on the final set before combining review.
- `edd eval new <change> [--draft] [--trace-input PATH]`, without
  `--journey`, writes one package per scenario that no package names, with
  one gating check per line, a sealed compose file (`main` with
  `network_mode: none`), an `instruction.md` and a `tests/test.sh` template.
  It never rewrites a package or renames a folder. With `--draft` the
  packages bind to a valid Spec draft (kept under `spec-drafts/`): they can
  be validated and proved, never confirmed or run.
  These packages use checks.json 1.1. Read `package_format` at creation and
  each package's `evidence_map` in `eval plan`. It maps check IDs to marked
  Spec evidence and reply fields. Use those fields in the verifier and test
  it against the positive fixture. Keep the original THEN lines. The 1.2
  fields `rule`, `recipe`, `evidence` and `reply_fields` are invalid on 1.1
  checks. Leave the version unchanged and run `edd eval validate <change>`.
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
- `edd eval check <change> [--env instabox|cloud|docker] [--authorize-upload] [--case <id>]... [--timeout <minutes>] [--jobs <n>] [--keep-logs]`
  proves each package through Harbor on the selected backend: each fixture in the
  agent's place, then the verifier; the probe with Harbor's nop agent, which
  must leave every gating check but a code test `unknown`; and, for each
  rule that passed on a fixture, the generated near misses, which must get
  what they expect (`near_miss_failed`, one gap per check, names the
  fixture and mutations). Proofs that still hold are kept (`already_proved`);
  `--case` runs that package's fixtures again. The result lists what failed
  (`probe_judged`, `probe_errored`, `fixture_failed`,
  `package_changed_during_check`) and keeps Harbor's logs only for those.
  `live_not_contacted` says the program did not run, so it called no live
  dependency. Cloud requires approval for the batch and `--authorize-upload` on its executing invocation, not a new question for each fixture. It never falls back to local Docker. Reuse only proofs
  for the selected provider. Legacy untagged records are local. Local proof
  needs Docker and Harbor (`docker_unavailable`, `harbor_missing`). On Docker,
  host variables pass only with `--yes` or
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


## Service capabilities

Use `edd eval catalog` to inspect project definitions and the shipped library.
A project definition takes precedence. Select details with `--service <id>`.
Add `--cloud` for a read-only GET against the configured runner. It uses
the existing Genesis Cloud session and sends no application data. Missing access,
an unavailable runner and an invalid catalog are separate from unsupported
capabilities. Local discovery works offline without private repository access.
A cloud provider still needs a compatible project or library definition.
Services without a hosted provider may run on the sealed VM with the kit
when the client permits it. Hosted-only handlers cannot run in local Docker.

`edd eval new <change> --journey --case-file case.json --preflight` checks
the proposed path without writing a package. Add `--cloud` to also check
the selected provider and route fingerprints. The preflight status covers
the shared bindings. Check `local.status` and `cloud.status` for each backend.
Only `checked` establishes that the declarations fit. Verify that the author
interpreted each WHEN correctly and that the requests return suitable data.

Each stage names `covers` (frozen success IDs), `needs` and a one-based
`record`. For a lines adapter each nonempty line is a separate input.
Otherwise use one input. Every input must be covered in order. A need names
a service and one or more of `route` (HTTP method and path with no query),
`operation` (named recipe), `collection`, `interface` (http, mcp or browser).
Use `evidence` for required requests or state. A custom service requires
its normal kit definition before binding. A recipe list can be empty even
when a service has HTTP routes.

A frozen `human browser library archive` observation requires `desktop: true`
and a page for each site on the stage covering that scenario. For a simulated
site, list its ID in `services` and bind a concrete path without a query,
such as `{"service":"library","interface":"browser","route":"GET /books"}`.
The first matching route must serve HTML. Check the adapter's allowed
origins and initial page contents separately.

For a site in the case brief's `live_browser_pages`, use the project's
[live browser binding](harbor-live.md#live-browser-pages). A checked
preflight leaves access unverified. Keep the observation in manual review.
Compare recorded navigation with the selected page and resulting actions.
An isolated test site cannot establish a visit to the real site.

Use [callback inputs](callbacks.md) for an installed driver in `adapter_events`. Use `record` on effects and non-effects to check each transition in its own invocation.

For an unavailable environment-generated event replace `record` with `after` and
`event`, for example `{"covers":["notify-s1"],"after":1,"event":{"service":"reservations","name":"reservation_ready"},"needs":[]}`.
Literal input alone cannot drive callbacks. Report the missing
trigger, including for a human-judged line. Never move it out of scope.
Pre-existing packages without stage bindings are marked unassessed unless
the frozen Spec requires browser evidence. In that case, bind the stages
before proceeding.
The runner checks the selected backend again before it creates a machine.

## Input bindings

### Cloud CLI thread inputs

For a generated `stdin-json` CLI with `desktop: false`, use a single journey
and one JSON object per line. For example, a caller creates a draft, then
asks to send the approved draft in a separate invocation:

```jsonl
{"action":"prepare"}
{"action":"send","approval_thread_ts":"{{ts}}"}
```

Declare Slack and the first record's `POST /chat.postMessage` need. Add this
**top-level** field to the raw case, then use `eval design --write`, check
`eval environment` with `--env instabox` and pass the saved design to `eval new`:

```json
{"input_bindings":[{"record":2,"path":["approval_thread_ts"],"field":"ts","type":"string","from":{"record":1,"channel":"service","source":"slack","action":"POST /chat.postMessage"}}]}
```

`service_receipt_required` is resolved only during the hosted attempt. The
source must issue one successful JSON parent post to the official Slack Twin.
Use a whole string slot in `ts`, `thread_ts`, `thread_id` or `approval_thread_ts`
at the top level. A missing, mistyped or ambiguous receipt stops the next call.
No stdout, fixed thread timestamp, browser, local Docker, or authorization
fields. Schedule the human reply separately with `thread_reply` or an external
event. Verify the approver, thread, timing and downstream effects independently.
Other slots still block execution.

### Browser selections

Use optional top-level `input_bindings` in a raw `eval design` case when a
later JSON input depends on browser discovery. For a JSON-lines adapter,
this example needs the title of the observed book and its existing hold ID.
Use your Spec's scenario IDs and the [declared site](harbor-live.md#live-browser-pages).

```json
{
  "instruction": "{\"task\":\"Find the book on hold\"}\n{\"book\":\"{{title}}\",\"id\":\"{{ticket}}\"}",
  "world": "One catalog book has an existing hold.",
  "expected": "Show the status of that hold.",
  "desktop": true,
  "services": [],
  "stages": [
    {"record":1,"covers":["find-s1"],"needs":[{"service":"library","interface":"browser","origin":"https://books.example","route":"GET /books"}]},
    {"record":2,"covers":["hold-s1"],"needs":[{"service":"library","interface":"browser","origin":"https://books.example","route":"GET /holds"}]}
  ],
  "input_bindings": [
    {"record":2,"path":["book"],"field":"title","type":"string","from":{"record":1,"channel":"browser","source":"library","action":"GET /books"}},
    {"record":2,"path":["id"],"field":"ticket","type":"integer","from":"initial"}
  ]
}
```

- Count records from 1. Give each field at each destination one declaration.
  `path` uses JSON keys and zero-based array indices. The flat `field` name
  matches the slot. Use `string`, `integer` or `boolean`. Only strings can appear
  inside longer text or an event's `$event.contains` selector.
- Bind an earlier browser page first. In `from`, match a prior record and its
  declared service and action exactly. Use `browser` for a GET page, `service`
  for an API route or operation, or `interaction` for an event name. A service
  request cannot establish a browser visit or a user's decision.
- Use `"initial"` for one string or integer ID verified before the trial.
  Join the observed subject to exactly one original row by a stable key.
  Never infer an existing ID from a later write. Keep credentials, commands,
  URLs, actors and permissions out of bindings.

Read `input_plan` in the design and environment reports. `initial_required`
flags a starting prerequisite, including first-record data.
`observation_required` needs independent evidence from an earlier record.
`unbound` lacks a declaration and `unsupported` marks an ineligible location.
The browser plan is advisory. Neither a saved session nor a binding supplies a
value. Every remaining slot blocks `eval new`. If the caller can legitimately
provide a concrete value, remove its binding, save the revised case and
repeat preflight. If the choice can only be known during the trial, keep
the design pending. Never hardcode the candidate's choice.

## Control audit

Run `edd eval audit NAME --case-file FILE` on the saved design or the original shared case.
The CLI rebuilds the frozen outcomes from the current export and returns a
`design_digest` and one target per THEN or AND, including manual review.
A target needs an evidence source and a concrete field or endpoint where applicable.
Resolve missing targets before measuring verifier quality.

An independent provider may supply `--controls FILE` with the same
`design_digest`, a `positive` list and a `negatives` list. Use the scorer's
actual results from an isolated positive fixture and mutated copies of its
observations. Never write the grades by hand. A complete grade is a list
of `{scenario,line,status,reason}` entries, one per outcome, numbered from 1
within the scenario. Allowed statuses are `pass`, `fail`, `unknown` and
`manual`. A manual target cannot receive automatic credit. Every mutation
has a unique `name`, the targeted `scenario` and `line`, and a complete
`checks` grade. Optionally supply one separate `trial` grade.

Change a real fact such as recipient, ordering or the final stored record.
A targeted failure shows the verifier caught the change. Removing an
observation can test whether missing evidence becomes unknown. An unrelated
failure cannot cover the target. Each automatic outcome needs at least
one targeted failure. Unknown-only evidence and a missed mutation leave
the controls pending even if another mutation was caught. A manual
outcome stays open. `controls_covered` describes the supplied
grades only. The command cannot authenticate a log, run an evaluator,
approve a desktop review or replace `eval check`. It grants no access and
does not create a package or change workflow state.

With controls supplied, read the three results independently.

- `environment` and `environment_gaps` describe the design. Verify execution
  support with preflight on the selected backend.
- `follow_up.controls` groups missing coverage, unknown-only detections and
  missed mutations by outcome and evidence source. Repair each listed rule
  against the frozen inputs. Run the full control set again.
- `follow_up.trial` is null without a trial. Otherwise it lists every
  failed, unknown or manual outcome in plan order. Match each scenario and
  one-based line to its original grade for the reason. An empty list
  grants no acceptance verdict.

## Evidence proposals

Use a top-level `evidence_proposals` list in the raw input to `eval design`
for outcomes without a frozen evidence marker. Give the scenario ID and
one-based position in its `then` list. For example, a later write may need
to match an earlier authorized action.

```json
{"evidence_proposals":[{"scenario":"reserve-s1","line":1,"source":"library","observe":"Match the successful reservation receipt to the chosen book and reader. Verify exactly one write, after approval, in the same trial."}]}
```

Use a bound service with a concrete API target on that stage, `reply`,
`human`, `desktop` (recorded display) or `runner` (independent execution
metadata). For a proposed reply, include `"reply_fields":["booking.id"]`
with paths relative to the returned JSON. Describe any cross-checks. Keep actual
observations and credentials out of the proposal. Save the design first,
then use its path when creating the package. These notes guide the author
during packaging and review. They cannot alter the Spec, supply evidence,
authorize a run or replace an implemented rule.


The environment report's `observations` lists unassigned targets,
unproved rules and pending manual reviews. Check the trigger and effect
records in `handoffs` separately when an event precedes a later worker call.
`requests_without_state` names services with explicit request evidence and
no state evidence. Determine whether the outcome needs a state read or an
independent effect receipt. A successful request alone need not establish
that the change took effect. This review does not change the run verdict.

## Independent Workflow scenarios

When a send cannot succeed and time out in the same attempt, prepare a separate
case file per trigger. Do not fork the Spec, hide a failed outcome as a branch,
or replace the original design. Use a fresh evals directory. The manifest is:

```json
{"scenario_version":1,"spec":"<current Spec digest>","scenarios":[
  {"id":"delivered","trigger":"Provider accepts","outcomes":{"send":[1]},"case_file":"success.json"},
  {"id":"timeout","trigger":"Provider times out","outcomes":{"send":[2]},"case_file":"timeout.json"}
]}
```

Each `case_file` resolves from the project root and contains a normal shared
case with real caller input, initial world and ordered stage bindings. Use
one-based EXPECTED bullet numbers per stage ID, in ascending order. Bind the
final stage for global constraints even on a short path. For selected outcomes,
include the earlier stages that produce their USES values. Keep prerequisite
identities and triggers observable; a trigger label alone is not proof. The
union must cover every EXPECTED line. Every package retains the constraints.
Run `edd eval new <change> --journey --case-file scenarios.json --preflight`
(add `--cloud` when appropriate), then repeat without `--preflight`. Run
`eval plan`, work through every returned group, sync and validate together.
Do not run the single-case finish script on a set.

## Cloud proof batches

`edd eval check <change> --env cloud --plan-upload` inventories local portable
inputs without creating jobs. Complete independent reviews and combine the
answers before preview. Repeat `--case ID` for an intentional recheck; omit
it to reuse valid fixtures and probes. Counts exclude reused proofs. Sizes
are before compression. The read-only quota query sends only the number of
starts with normal authentication. Quota is not reserved or part of consent;
execution checks it again. Wait until `retry_at` or split oversized batches.
If quota cannot be read, check login and runner compatibility. If a batch
pauses, let the current wave finish and preview the remaining work again.
After the user approves that plan replace `--plan-upload` with
`--approved-plan <plan.digest> --authorize-upload`. By default do not re-use consent for
an edited plan or an additional batch. Do not authorize actual model usage or
formal runs this way. Leave transport recovery to the client.

For `outcome_unknown` or an interrupted job, keep the check directory and
run `--plan-upload` yourself. Preview checks admission using GET, including
when a job ID was lost. Each `recover_existing` entry reuses its original
job and consumes no new start. A completed worker can still have an
interrupted download (`result_unavailable`). Keep its original logs, even
if the server already confirmed cleanup. Preview again in the same project
without `--case`. Check both the recovery entries and `max_jobs`. When all
remaining work is recovery, the reviewed Check command still takes the
approval flags and only retrieves existing results. It verifies the
expected fixture or probe before recording a proof. For older records
missing local proof metadata (`proof_required`), use this Check path so EDD
can rebuild the original request. Stop if the package or job binding differs.

A closed, never-accepted request is recorded
in `confirmed_unaccepted` with source `cloud`. Recheck `admission_pending`
after the admission window (up to two minutes). Never retry manually or ask
the user to transfer job files, IDs or digests. Never infer non-acceptance
from a missing ID or quota reset. Changed plans still require approval.
Only for legacy unguarded inputs already confirmed never accepted by the
operator, pass `--confirmed-unaccepted INPUT_SHA256` on preview and execution.
Confirmed records are archived under `checks/.reconciled/` on execution.


### Bounded seed repairs

Before approval, fix `twin_seed_invalid` locally. Check Notion database/data-source
links and an active Slack channel's explicit `members`, including the app and
the external human actor. No `is_member` shortcut. Review the updated inputs.

For **one** hosted package without custom services, optional `--seed-repairs 1`
on both preview and execution includes one additional synthetic data revision
(1–3 allowed). Ask for it explicitly, e.g. “Check uses two Cloud jobs. May I
also fix Slack/Notion synthetic records once in the next hour, up to four jobs
total? No model or production service.” Use the actual `seed_allowance` values.
If declined, preview without this flag. A revision is not a second check of
unchanged inputs, permission to add services, or an authorization for Run Eval.

Only after a recorded failed proof, correct the allowed synthetic collections
(max 64 KiB per seed), sync and review again. Do not include real data. Replace
`--seed-repairs N` with `--repair-of ORIGINAL_PLAN_DIGEST` for the new preview.
Proceed only when `plan.seed_revision` confirms coverage. Keep `--repair-of`,
replace `--plan-upload` with `--approved-plan NEW_DIGEST --authorize-upload`.
New code, events, rules, fixtures, app/kit, job limits, outstanding recovery,
expired allowance or changed scope require a separate decision. Never retry
unknown submissions. A slot is spent before execution, even on interruption.
